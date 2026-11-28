"""Motion tracker: simple alternatives vs production on identical R1 samples (read-only). John, Nov 28 2026.

Same storms, windows, frames, points and Z-R as motion_replay. At each 5-minute issue time t, every method extrapolates
the latest frame's rain rate along its own motion vector; all are scored against the same radar-observed rain at the
same 9 points (the block + 8 points 5 km away). A sample counts only if EVERY method has a forecast and the
observation is complete, so the methods are compared on identical samples.

Methods
  production      nowcast.estimate_motion + check_steering, unchanged (the vector the forecast actually used)
  persistence     no motion (rain stays where it is)
  steering        0.8 x the 700 hPa wind (GFS via Open-Meteo historical forecasts), toward = from + 180
  pair_median     component-wise median of the consecutive 5-minute pair vectors production already computes
  pair_median_mv  the same, ignoring pairs under 3 km/h (near-duplicate frames / stationary lock), if >= 2 remain

Reported separately by storm, lead time (0-15, 15-30, 30-60 min accumulations), observed intensity of the 60 min
(< 0.05", 0.05-0.20", >= 0.20"), production confidence class, plus heavy (>= 0.20") hits and false alarms.
R1/R2 comparability: on R2's own samples (next clock hour, block only), production's deterministic extrapolation
over that same clock hour vs production's delivered ensemble median, both vs the same observation.
"""
import io
import json
import math
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import motion_replay as mr  # noqa: E402
from rainwatch import nowcast  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import hour_floor  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import radar  # noqa: E402

METHODS = ["production", "persistence", "steering", "pair_median", "pair_median_mv"]
CORE = METHODS[:4]          # sample set A: these four have a forecast at (nearly) every time
# sample set B: the subset of A where pair_median_mv also exists (>= 2 moving pairs); reported separately
LEADS = {"0-15": range(1, 4), "15-30": range(4, 7), "30-60": range(7, 13)}
INTENS = [("< 0.05", 0, 0.05), ("0.05-0.20", 0.05, 0.20), (">= 0.20", 0.20, 99)]


def steps(frame, pts, vy, vx, ks):
    """per point, per step k: rain (in) in that 5-min step, extrapolated along (vy, vx)."""
    rate = nowcast.rate_in_per_hr(frame.dbz)
    h, w = rate.shape
    out = np.zeros((len(pts), len(ks)))
    for i, (lat, lon) in enumerate(pts):
        r0, c0 = frame.rc(lat, lon)
        for j, k in enumerate(ks):
            rr, cc = int(round(r0 - vy * 5 * k)), int(round(c0 - vx * 5 * k))
            out[i, j] = float(np.nan_to_num(rate[rr, cc])) * 5 / 60 if 0 <= rr < h and 0 <= cc < w else 0.0
    return out


def kmh_to_px(north, east, dx, lat):
    km = dx * nowcast.KM_PER_DEG
    return -north / 60 / km, east / 60 / (km * math.cos(math.radians(lat)))


def pair_vectors(frames, lat):
    fields = [nowcast._echo_field(f) for f in frames]
    out = []
    for a, b, fa, fb in zip(frames, frames[1:], fields, fields[1:]):
        dt = (b.time - a.time).total_seconds() / 60
        if dt > 0:
            py, px, _ = nowcast.phase_shift(fa, fb)
            out.append((py / dt, px / dt, math.hypot(*mr.kmh_vec(py / dt, px / dt, a.dx, lat))))
    return out


def main():
    cfg = Config.load("config.toml")
    s = session(cfg.contact)
    pts = mr.points(cfg.lat, cfg.lon)
    samples, r2s = [], []
    for name, peak in mr.PEAKS.items():
        t_a, t_b = peak - timedelta(hours=mr.PAD_H), peak + timedelta(hours=6 + mr.PAD_H)
        fr = {}
        t = t_a - timedelta(minutes=cfg.radar_span_min)
        while t <= t_b + timedelta(minutes=125):
            try:
                r = s.get(radar.URL.format(t=t), timeout=60)
                if r.status_code == 200:
                    fr[t] = radar.crop(np.asarray(Image.open(io.BytesIO(r.content))), cfg.lat, cfg.lon, cfg.radar_box_deg, t)
            except Exception:  # noqa: BLE001
                pass
            t += timedelta(minutes=5)
        try:
            d = s.get(mr.HIST, params={"latitude": cfg.lat, "longitude": cfg.lon, "hourly": "wind_speed_700hPa,wind_direction_700hPa",
                                       "models": "gfs_seamless", "start_date": f"{t_a:%Y-%m-%d}", "end_date": f"{t_b:%Y-%m-%d}",
                                       "timezone": "GMT", "timeformat": "unixtime"}, timeout=60).json()["hourly"]
            from datetime import datetime, timezone
            steer = {datetime.fromtimestamp(x, timezone.utc): (f, sp) for x, sp, f in zip(d["time"], d["wind_speed_700hPa"], d["wind_direction_700hPa"]) if sp is not None}
        except Exception:  # noqa: BLE001
            steer = {}
        t = t_a
        while t <= t_b:
            frames = [fr[x] for x in sorted(fr) if t - timedelta(minutes=cfg.radar_span_min) <= x <= t][-cfg.radar_frames:]
            if not frames or frames[-1].time != t:
                t += timedelta(minutes=5)
                continue
            L = frames[-1]
            st_ = steer.get(hour_floor(t))
            cov = float((np.nan_to_num(L.dbz, nan=-99) >= 15).mean())
            m = nowcast.estimate_motion(frames, cfg.lat)
            if cov >= 0.0005:
                m = nowcast.check_steering(m, st_, cfg.lat, L.dx)
            vec = {}
            if m.known:
                vec["production"] = (m.vy, m.vx)
            vec["persistence"] = (0.0, 0.0)
            if st_:
                tw = math.radians((st_[0] + 180) % 360)
                vec["steering"] = kmh_to_px(0.8 * st_[1] * math.cos(tw), 0.8 * st_[1] * math.sin(tw), L.dx, cfg.lat)
            pv = pair_vectors(frames, cfg.lat)
            if pv:
                vec["pair_median"] = (float(np.median([p[0] for p in pv])), float(np.median([p[1] for p in pv])))
                mv = [p for p in pv if p[2] >= 3]
                if len(mv) >= 2:
                    vec["pair_median_mv"] = (float(np.median([p[0] for p in mv])), float(np.median([p[1] for p in mv])))
            obs_frames = [fr.get(t + timedelta(minutes=5 * k)) for k in range(1, 13)]
            if all(f is not None for f in obs_frames) and all(k in vec for k in CORE):
                obs = np.stack([steps(f, pts, 0, 0, [0])[:, 0] for f in obs_frames], axis=1)          # (9, 12)
                fc = {k: steps(L, pts, *vec[k], range(1, 13)) for k in METHODS if k in vec}
                samples.append({"storm": name, "t": t.isoformat(), "confidence": m.confidence, "source": m.source,
                                "obs": obs.round(5).tolist(), "fc": {k: v.round(5).tolist() for k, v in fc.items()},
                                "speed_kmh": {k: round(math.hypot(*mr.kmh_vec(*vec[k], L.dx, cfg.lat)), 1) for k in METHODS if k in vec}})
            # R1/R2 comparability: R2's own sample (next clock hour at the block)
            nc = nowcast.run(frames, cfg.lat, cfg.lon, cfg.nowcast_max_h, st_)
            hk = hour_floor(t) + timedelta(hours=1)
            hour_frames = [fr.get(hk + timedelta(minutes=5 * k)) for k in range(12)]
            if nc.series is not None and hk in nc.series.values and all(f is not None for f in hour_frames) and m.known:
                k0 = int((hk - t).total_seconds() // 300)
                det = float(steps(L, pts[:1], m.vy, m.vx, range(k0 + 1, k0 + 13)).sum())
                o = float(sum(steps(f, pts[:1], 0, 0, [0])[0, 0] for f in hour_frames))
                r2s.append({"storm": name, "delivered": nc.series.values[hk], "deterministic": det, "obs": o})
            t += timedelta(minutes=5)
    Path("motion_bench.json").write_text(json.dumps({"definition": __doc__, "samples": samples, "r2": r2s}, default=str))
    report(samples, r2s)


def score(pairs):
    wet = [(f, o) for f, o in pairs if max(f, o) >= mr.WET]
    if not wet:
        return None
    return {"n": len(wet), "mae": sum(abs(f - o) for f, o in wet) / len(wet), "bias": sum(f - o for f, o in wet) / len(wet)}


def report(all_samples, r2s):
    print("# Motion: simple alternatives vs production (identical R1 samples)\n")
    A = all_samples
    B = [x for x in all_samples if "pair_median_mv" in x["fc"]]
    _report(A, CORE, "Set A: every issue time where production, persistence, steering and pair_median all had a forecast")
    _report(B, METHODS, "Set B: the subset of A where at least 2 consecutive pairs moved >= 3 km/h, so pair_median_mv exists")
    r2_table(r2s)


def _report(samples, methods, title):
    storms = list(mr.PEAKS)
    print(f"\n# {title}\n")

    def pairs(sel, meth, lead="0-60"):
        ks = list(range(12)) if lead == "0-60" else [k - 1 for k in LEADS[lead]]
        out = []
        for smp in sel:
            for i in range(9):
                out.append((sum(smp["fc"][meth][i][k] for k in ks), sum(smp["obs"][i][k] for k in ks)))
        return out

    def fmt(x):
        return "-" if x is None else f"{x['mae']:.4f}"
    print(f"Samples: {len(samples)} issue times x 9 points where every method had a forecast and the next 60 min was observed. "
          f"Per storm: " + ", ".join(f"{s} {sum(1 for x in samples if x['storm'] == s)}" for s in storms) + ".\n")
    print("## R1: 60-min rain error, wet cases (MAE, inches; lower is better)\n")
    print("| Method | " + " | ".join(storms) + " | Pooled | Pooled bias |\n|---|" + "---|" * (len(storms) + 2))
    for meth in methods:
        row = [score(pairs([x for x in samples if x["storm"] == s], meth)) for s in storms]
        p = score(pairs(samples, meth))
        print(f"| {meth} | " + " | ".join(fmt(r) for r in row) + f" | {fmt(p)} | {p['bias']:+.4f} |")
    print("\n## By lead time (pooled MAE, wet cases)\n")
    print("| Method | " + " | ".join(LEADS) + " |\n|---|" + "---|" * len(LEADS))
    for meth in methods:
        print(f"| {meth} | " + " | ".join(fmt(score(pairs(samples, meth, ld))) for ld in LEADS) + " |")
    print("\n## By observed 60-min rain (pooled MAE; all cases in the bin)\n")
    print("| Method | " + " | ".join(b[0] for b in INTENS) + " |\n|---|" + "---|" * len(INTENS))
    for meth in methods:
        cells = []
        for lab, lo, hi in INTENS:
            ps = [(f, o) for f, o in pairs(samples, meth) if lo <= o < hi]
            cells.append(f"{sum(abs(f - o) for f, o in ps) / len(ps):.4f} (n={len(ps)})" if ps else "-")
        print(f"| {meth} | " + " | ".join(cells) + " |")
    print("\n## Heavy (>= 0.20\" in 60 min): hits / misses / false alarms, pooled\n")
    print("| Method | Hits | Misses | False alarms | CSI |\n|---|---|---|---|---|")
    for meth in methods:
        ps = pairs(samples, meth)
        h = sum(f >= 0.2 and o >= 0.2 for f, o in ps)
        mi = sum(f < 0.2 and o >= 0.2 for f, o in ps)
        fa = sum(f >= 0.2 and o < 0.2 for f, o in ps)
        print(f"| {meth} | {h} | {mi} | {fa} | {h / (h + mi + fa):.3f} |" if h + mi + fa else f"| {meth} | 0 | 0 | 0 | - |")
    print("\n## Production confidence vs its own R1 error (pooled MAE, wet cases)\n")
    print("| Confidence | Issue times | Production MAE | Persistence MAE, same samples |\n|---|---|---|---|")
    for c in ("high", "medium", "low"):
        sel = [x for x in samples if x["confidence"] == c]
        pr, pe = score(pairs(sel, "production")), score(pairs(sel, "persistence"))
        print(f"| {c} | {len(sel)} | {fmt(pr)} | {fmt(pe)} |")
    sel = [x for x in samples if x["source"] == "steering"]
    print(f"| (steering fallback used) | {len(sel)} | {fmt(score(pairs(sel, 'production')))} | {fmt(score(pairs(sel, 'persistence')))} |")


def r2_table(r2s):
    storms = list(mr.PEAKS)

    def fmt(x):
        return "-" if x is None else f"{x['mae']:.4f}"
    print("\n## R1 / R2 comparability (R2's samples: next clock hour, block only)\n")
    print("| Storm | n (wet) | Production deterministic extrapolation MAE | Production delivered (ensemble median) MAE | Delivered bias |\n|---|---|---|---|---|")
    for s in storms + ["pooled"]:
        sel = [x for x in r2s if s == "pooled" or x["storm"] == s]
        a = score([(x["deterministic"], x["obs"]) for x in sel])
        b = score([(x["delivered"], x["obs"]) for x in sel])
        print(f"| {s} | {a['n'] if a else 0} | {fmt(a)} | {fmt(b)} | {b['bias']:+.4f} |" if a and b else f"| {s} | 0 | - | - | - |")


if __name__ == "__main__":
    main()
