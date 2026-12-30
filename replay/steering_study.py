"""Issue #71, research only: when the radar tracker is overruled by the 700 hPa wind, how good is the radar nowcast,
and would less radar influence have done better? Nothing here is imported by production.

    python -m replay.steering_study --storm "Dec 29" --forecasts fc_2026-11.jsonl fc_2026-12.jsonl --out part.json
    python -m replay.steering_study --merge part_*.json

Every 5-minute issue sees only the frames, steering wind and archived hourly forecast production had by then.
Motions compared from the same frames: `prod` (production's choice), `track` (the tracker's own estimate, never
overruled) and `still` (no movement). Candidate handovers, declared before any run (no tuning):
    radar      production motion, radar alone (what the engine and the shadow blend do in the first hour)
    half       half radar, half model, always
    fb-half    radar, but half model when the wind fallback is in use
    fb-model   radar, but the model alone when the wind fallback is in use
    low-half   radar, but half model whenever motion confidence is low (includes the fallback)
`mdl` is the mean of the pooled ensemble and NBM (two independent families). Target: the next full clock hour's
rain (what the card and alerts use) and the instantaneous rate at 15/30/45/60 min. Truth: MRMS at the block.
Dec 29 is a regression case. It raised the question, so it is reported apart from the other storms.
"""
from __future__ import annotations

import argparse
import copy
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from rainwatch import nowcast
from rainwatch.config import Config
from rainwatch.model import UTC, hour_floor

from . import cache, storms
from .shadow_base import run_storm

DEC29 = ("Dec 29", "2026-12-29T15:00", "2026-12-30T08:00", "regression")
if not any(x[0] == "Dec 29" for x in storms.STORMS):
    storms.STORMS.append(DEC29)
LEADS = (15, 30, 45, 60)
HEAVY, MOD, WET = 0.20, 0.10, 0.02
H = timedelta(hours=1)


def mrms_truth(name: str) -> dict:
    d = json.loads((Path(__file__).parent / "data" / "truth.json").read_text())["storms"]
    if name in d:
        return {k: v[0] for k, v in d[name]["mrms"].items() if v is not None}
    import gzip
    import math
    import tempfile
    import time
    from concurrent.futures import ThreadPoolExecutor

    import pygrib
    from rainwatch.net import session
    cfg, s = Config(), session(cache.CONTACT)
    _, a, b, _ = storms.by_name(name)

    def one(t):
        tt = t - timedelta(minutes=t.minute % 2)
        u = (f"https://mtarchive.geol.iastate.edu/{tt:%Y/%m/%d}/mrms/ncep/PrecipRate/"
             f"PrecipRate_00.00_{tt:%Y%m%d-%H%M%S}.grib2.gz")
        for k in range(3):
            try:
                r = s.get(u, timeout=(10, 120))
                if r.status_code == 404:
                    return t, None
                r.raise_for_status()
                with tempfile.NamedTemporaryFile(suffix=".grib2") as f:
                    f.write(gzip.decompress(r.content)); f.flush()
                    v, la, lo = pygrib.open(f.name).message(1).data(lat1=cfg.lat - .05, lat2=cfg.lat + .05,
                                                                   lon1=cfg.lon % 360 - .05, lon2=cfg.lon % 360 + .05)
                v = np.ma.filled(np.ma.masked_less(v, 0), np.nan)
                lo = np.where(np.asarray(lo) > 180, np.asarray(lo) - 360, lo)
                d = np.hypot((np.asarray(la) - cfg.lat) * 111, (lo - cfg.lon) * 111 * math.cos(math.radians(cfg.lat)))
                nb = v[d <= 1.0]
                return t, float(np.nanmean(nb)) / 25.4 if np.isfinite(nb).any() else 0.0
            except Exception:  # noqa: BLE001
                time.sleep(3 * (k + 1))
        return t, None
    t, ts = storms.t_of(a) - timedelta(minutes=30), []
    while t <= storms.t_of(b) + timedelta(hours=2):
        ts.append(t); t += timedelta(minutes=5)
    with ThreadPoolExecutor(6) as ex:
        return {t.isoformat(): v for t, v in ex.map(one, ts) if v is not None}


def hour_truth(tr: dict, h: datetime):
    v = [tr.get((h + timedelta(minutes=5 * k)).isoformat()) for k in range(12)]
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if len(v) >= 10 else None


def next_hour(st, t0: datetime, h: datetime):
    """[median, share heavy] of the member totals for the clock hour starting h, as nowcast.run sums them."""
    if st is None or (st.R is None and not st.no_echo):
        return None
    if st.R is None:
        return [0.0, 0.0]
    acc, n = 0, 0
    for k in range(st.n_steps):
        if hour_floor(t0 + timedelta(minutes=5 * k)) == h:
            acc = acc + st.rates(k) * 5 / 60; n += 1
    return [float(np.median(acc)), float((acc >= HEAVY).mean())] if n == 12 else None


def study(name: str, fcs: list[dict]) -> dict:
    cfg = Config()
    if not (cache.CACHE / f"{storms.slug(name)}.npz").is_file():
        cache.build(name)
    frames, steer = cache.load(name)
    tr = mrms_truth(name)
    _, a, b, _ = storms.by_name(name)
    fcs = sorted(fcs, key=lambda f: f["issued"]); iss = [datetime.fromisoformat(f["issued"]) for f in fcs]
    times, rows = sorted(frames), []
    t, end = storms.t_of(a), storms.t_of(b)
    while t <= end:
        win = [frames[x] for x in times if t - timedelta(minutes=cfg.radar_span_min) <= x <= t][-cfg.radar_frames:]
        now, t = t, t + timedelta(minutes=5)
        if len(win) < 2:
            continue
        cov, sw = nowcast.coverage_of(win[-1]), steer.get(hour_floor(now))
        track = nowcast.estimate_motion(win, cfg.lat)
        prod = nowcast.estimate(win, cfg.lat, sw, cov)
        still = nowcast.Motion(known=True, source="still")
        t0, nh = win[-1].time, hour_floor(now) + H
        r = {"t": now.isoformat(), "frame": t0.isoformat(), "cov": round(cov, 4), "wind": sw,
             "track": [track.known, round(track.speed_kmh), round(track.toward_deg), track.confidence, track.reason],
             "prod": [prod.known, round(prod.speed_kmh), round(prod.toward_deg), prod.confidence, prod.source],
             "hour": {}, "lead": {}, "hourTruth": hour_truth(tr, nh)}
        for key, m in (("prod", prod), ("track", track), ("still", still)):
            st = nowcast.steps(win, cfg.lat, cfg.lon, cfg.nowcast_max_h, sw, candidate=copy.copy(m))
            r["hour"][key] = next_hour(st, t0, nh)
            if st.R is not None:
                r["lead"][key] = [[float(np.median(x)), float((x >= WET).mean()), float((x >= HEAVY).mean())]
                                  for x in (st.rates(L // 5) for L in LEADS)]
        k = max((i for i, x in enumerate(iss) if x <= now), default=None)
        if k is not None and now - iss[k] <= timedelta(minutes=75):
            hv = fcs[k]["hours"].get(nh.isoformat()) or {}
            for mk in ("ens", "nbm", "hrrr"):
                x = hv.get(mk)
                if isinstance(x, dict) and x.get("v") is not None:
                    r["hour"][mk] = [x["v"], x.get("p")]
            x = (fcs[k]["hours"].get(hour_floor(t0 + timedelta(minutes=60)).isoformat()) or {})
            r["m60"] = [(x.get(q) or {}).get("v") for q in ("ens", "nbm")]
        r["leadTruth"] = [tr.get((t0 + timedelta(minutes=L)).isoformat()) for L in LEADS]
        rows.append(r)
    out = {"name": name, "rows": rows}
    if name == "Dec 29":
        out["truthHours"] = {(h := storms.t_of(a) + i * H).isoformat(): hour_truth(tr, h) for i in range(18)}
        sh = run_storm(name, fcs)["records"]
        out["shadow"] = {k: {"st": v["radarStatus"], "leads": {str(x[0]): x for x in v["leads"] if x[0] in (15, 30, 60, 90)}}
                         for k, v in sh.items() if "2026-12-30T00:30" <= k <= "2026-12-30T03:20"}
    return out


# ---------- scoring ----------
def policies(r: dict) -> dict:
    h = r["hour"]
    p, e, n = h.get("prod"), h.get("ens"), h.get("nbm")
    if not p or not e or not n or r["hourTruth"] is None:
        return {}
    mdl, rad = (e[0] + n[0]) / 2, p[0]
    half, fb, low = (rad + mdl) / 2, r["prod"][4] == "steering", r["prod"][3] == "low"
    d = {"radar": rad, "ens": e[0], "nbm": n[0], "mdl": mdl, "half": half, "fb-half": half if fb else rad,
         "fb-model": mdl if fb else rad, "low-half": half if low else rad, "still": h["still"][0]}
    if h.get("track"):
        d["track"] = h["track"][0]
    return d


def state(r: dict) -> str:
    known, _, _, conf, src = r["prod"]
    return "no motion" if not known else "fallback" if src == "steering" else "tracked, low" if conf == "low" else "tracked"


def table(rows: list[dict], label: str) -> str:
    P = [(policies(r), r["hourTruth"], r["t"][:13]) for r in rows]
    P = [x for x in P if "track" in x[0]]        # same issues for every column
    if not P:
        return f"\n**{label}**: no comparable issues\n"
    hrs = {}
    for p, y, h in P:
        hrs[h] = y
    out = [f"\n**{label}**: {len(P)} issues, {len(hrs)} target hours ({sum(y >= HEAVY for y in hrs.values())} heavy, "
           f"{sum(y >= MOD for y in hrs.values())} at 0.10+)\n", "| forecast | MAE | bias | 0.10+ hit/miss/false | heavy hit/miss/false |", "|---|---|---|---|---|"]
    for k in ("radar", "track", "still", "ens", "nbm", "mdl", "half", "fb-half", "fb-model", "low-half"):
        x, y = np.array([p[k] for p, _, _ in P]), np.array([v for _, v, _ in P])
        c = lambda th: f"{int(((x >= th) & (y >= th)).sum())}/{int(((x < th) & (y >= th)).sum())}/{int(((x >= th) & (y < th)).sum())}"  # noqa: E731,B023
        out.append(f"| {k} | {np.abs(x - y).mean():.4f} | {(x - y).mean():+.4f} | {c(MOD)} | {c(HEAVY)} |")
    return "\n".join(out) + "\n"


def leads(rows: list[dict], label: str) -> str:
    out = [f"\n**{label}: instantaneous rate, Brier score wet / heavy and heavy hit/miss/false (chance >= 50%)**\n",
           "| motion | " + " | ".join(f"{x} min" for x in LEADS) + " |", "|---" * (len(LEADS) + 1) + "|"]
    ok = [r for r in rows if all(k in r["lead"] for k in ("prod", "track", "still"))]
    for k in ("prod", "track", "still"):
        cells = []
        for i in range(len(LEADS)):
            q = [(r["lead"][k][i], r["leadTruth"][i]) for r in ok if r["leadTruth"][i] is not None]
            if not q:
                cells.append("–"); continue
            bw = np.mean([(a[1] - (y >= WET)) ** 2 for a, y in q]); bh = np.mean([(a[2] - (y >= HEAVY)) ** 2 for a, y in q])
            s = [(a[2] >= .5, y >= HEAVY) for a, y in q]
            cells.append(f"{bw:.3f} / {bh:.3f}, {sum(a and b for a, b in s)}/{sum(b and not a for a, b in s)}/{sum(a and not b for a, b in s)}")
        out.append(f"| {k} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def report(parts: list[dict]) -> str:
    parts = sorted(parts, key=lambda p: p["rows"][0]["t"])
    out = ["# Steering fallback and radar influence (#71)\n", "## How often\n",
           "| storm | issues | tracked | tracked, low | fallback | no motion |", "|---|---|---|---|---|---|"]
    for p in parts:
        st = [state(r) for r in p["rows"]]
        out.append(f"| {p['name']} | {len(st)} | " + " | ".join(str(st.count(k)) for k in ("tracked", "tracked, low", "fallback", "no motion")) + " |")
    other = [r for p in parts if p["name"] != "Dec 29" for r in p["rows"]]
    d29 = [r for p in parts if p["name"] == "Dec 29" for r in p["rows"]]
    out.append("\n## Next full clock hour\n")
    for lab, rows in (("Ten earlier storms", other), ("Dec 29", d29)):
        out.append(table(rows, lab + ", all issues"))
        for s in ("tracked", "tracked, low", "fallback"):
            out.append(table([r for r in rows if state(r) == s], f"{lab}, {s}"))
    out.append("\n## Fallback issues by storm: MAE\n\n| storm | issues | radar | track | still | mdl | half |\n|---|---|---|---|---|---|---|")
    for p in parts:
        q = [(policies(r), r["hourTruth"]) for r in p["rows"] if state(r) == "fallback"]
        q = [x for x in q if "track" in x[0]]
        if q:
            out.append(f"| {p['name']} | {len(q)} | " + " | ".join(f"{np.mean([abs(a[k] - y) for a, y in q]):.4f}" for k in ("radar", "track", "still", "mdl", "half")) + " |")
    out.append("\n## By lead\n")
    for lab, rows in (("Ten earlier storms", other), ("Dec 29", d29)):
        for s in ("tracked", "fallback"):
            out.append(leads([r for r in rows if state(r) == s], f"{lab}, {s}"))
    for p in parts:
        if p["name"] != "Dec 29":
            continue
        out.append("\n## Dec 29 issue by issue (PST)\n\nMRMS clock hours: " + ", ".join(
            f"{datetime.fromisoformat(k) - 8 * H:%-I %p} {v:.2f}" for k, v in p["truthHours"].items() if v is not None))
        out.append("\n| issue | tracker | production | next hour | radar | track | still | ens | NBM | MRMS |\n|---|---|---|---|---|---|---|---|---|---|")
        f = lambda x: "–" if not x else f"{x[0]:.2f}"  # noqa: E731
        for r in p["rows"]:
            if "2026-12-30T00:30" <= r["t"] <= "2026-12-30T03:20":
                z, h = datetime.fromisoformat(r["t"]) - 8 * H, r["hour"]
                tk = f"{r['track'][1]} km/h to {r['track'][2]}° {r['track'][3]}" if r["track"][0] else r["track"][4]
                out.append(f"| {z:%-I:%M} | {tk} | {r['prod'][1]} km/h to {r['prod'][2]}° {r['prod'][4]} | {(z.replace(minute=0) + H):%-I %p} | "
                           + " | ".join(f(h.get(k)) for k in ("prod", "track", "still", "ens", "nbm")) + f" | {r['hourTruth'] if r['hourTruth'] is None else round(r['hourTruth'], 2)} |")
        out.append("\n### Shadow blend, lead rows [lead, radar p10-p50-p90-wet-heavy, interval, ens, hrrr, nbm, radar weight, blend]\n")
        for k, v in p["shadow"].items():
            if k[14:16] in ("10", "25", "40", "55"):
                out.append(f"- {datetime.fromisoformat(k) - 8 * H:%-I:%M} " + " ; ".join(json.dumps(x) for x in v["leads"].values()))
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--storm"); ap.add_argument("--forecasts", nargs="+"); ap.add_argument("--out"); ap.add_argument("--merge", nargs="+")
    a = ap.parse_args()
    if a.merge:
        print(report([json.loads(Path(x).read_text()) for x in a.merge]))
    else:
        _, sa, sb, _ = storms.by_name(a.storm)
        lo, hi = (storms.t_of(sa) - 4 * H).isoformat(), storms.t_of(sb).isoformat()
        F = [json.loads(x) for f in a.forecasts for x in open(f) if x.strip()]
        res = study(a.storm, [f for f in F if lo <= f["issued"] <= hi])
        Path(a.out).write_text(json.dumps(res)); print(a.storm, len(res["rows"]), "issues")
