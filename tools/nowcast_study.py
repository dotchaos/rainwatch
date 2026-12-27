"""Radar and nowcasting research, data pass (read-only). John, Dec 27 2026.

Replays the production radar nowcast (rainwatch.nowcast: estimate_motion, check_steering, the 49-position x 5 timing
x 3 intensity member set) every 5 minutes through archived storms, and records what it said at every lead from 0 to
120 minutes in 5-minute steps, next to what was then observed at the block. Nothing here changes production.

Inputs, all historical and all as production would have had them:
  radar     IEM N0Q mosaic every 5 min (the engine's input), cropped as production crops it (+-1.4 deg).
  steering  700 hPa wind, GFS via Open-Meteo's historical-forecast API (production uses the live equivalent).
  truth     MRMS PrecipRate (NCEP, via the IEM mtarchive), at the block: 1 km neighbourhood mean and nearest cell, every
            5 min. A second, independently processed radar analysis; it is NOT a rain gauge. N0Q observed rate at the
            block (same Z-R as the forecast) is recorded too, to separate motion error from Z-R error.
  latency   HTTP Last-Modified of each N0Q frame against its valid time (when IEM published it).

Output: nowcast_study.json, one entry per storm: obs (5-min truth), fc (per issue time: motion, and per lead
P(wet), P(heavy), median rate), latency. Storms already present are skipped, so the analysis workflow can be rerun
until every storm is done (each run stops before the 90-minute job limit). Analysis happens offline on this file.
"""
import gzip
import io
import json
import math
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import nowcast  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import UTC, hour_floor  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import radar  # noqa: E402

OUT = Path("nowcast_study.json")
PRIOR = Path("data/nowcast_study.json")
MT = "https://mtarchive.geol.iastate.edu"
HIST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
BUDGET_S = 70 * 60
NBHD_KM = 1.0
WET, HEAVY = 0.02, 0.20        # in/h, instantaneous
LEADS = list(range(0, 125, 5))  # minutes after the latest frame

# Storm windows (UTC): the Mint gauge's wet hours, 3 h either side. Issue times run A..B; truth runs to B + 2 h.
STORMS = [
    ("Nov 13", "2026-11-13T05:00", "2026-11-14T17:00"),
    ("Nov 15", "2026-11-15T18:00", "2026-11-16T11:00"),
    ("Nov 18", "2026-11-18T06:00", "2026-11-19T21:00"),
    ("Nov 24", "2026-11-25T03:00", "2026-11-25T11:00"),
    ("Nov 29", "2026-11-29T12:00", "2026-11-30T06:00"),
    ("Dec 1", "2026-11-30T22:00", "2026-12-01T13:00"),
    ("Dec 3", "2026-12-03T10:00", "2026-12-04T00:00"),
    ("Dec 20", "2026-12-20T16:00", "2026-12-21T21:00"),
    ("Dec 24", "2026-12-24T21:00", "2026-12-25T17:00"),
    ("Dec 26", "2026-12-26T06:00", "2026-12-27T08:00"),
]


def t_of(s):
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


def fetch_n0q(s, t, cfg):
    for attempt in range(3):
        try:
            r = s.get(radar.URL.format(t=t), timeout=(10, 60))
            if r.status_code == 404:
                return t, None, None
            r.raise_for_status()
            lm = r.headers.get("Last-Modified")
            lag = (parsedate_to_datetime(lm) - t).total_seconds() if lm else None
            idx = np.asarray(Image.open(io.BytesIO(r.content)))
            fr = radar.crop(idx, cfg.lat, cfg.lon, cfg.radar_box_deg, t)
            return t, fr, lag
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (attempt + 1))
    print(f"<!-- n0q {t:%m-%d %H:%M}: {err} -->")
    return t, None, None


def fetch_mrms(s, t, lat, lon):
    """mm/h at the block: (1 km neighbourhood mean, nearest cell). MRMS files are every 2 min at even minutes; a
    5-minute time at :x5 uses the file 1 minute earlier."""
    import pygrib
    tt = t - timedelta(minutes=t.minute % 2)
    url = f"{MT}/{tt:%Y/%m/%d}/mrms/ncep/PrecipRate/PrecipRate_00.00_{tt:%Y%m%d-%H%M%S}.grib2.gz"
    for attempt in range(3):
        try:
            r = s.get(url, timeout=(10, 120))
            if r.status_code == 404:
                return t, None
            r.raise_for_status()
            with tempfile.NamedTemporaryFile(suffix=".grib2") as f:
                f.write(gzip.decompress(r.content)); f.flush()
                g = pygrib.open(f.name).message(1)
                v, la, lo = g.data(lat1=lat - 0.05, lat2=lat + 0.05, lon1=(lon % 360) - 0.05, lon2=(lon % 360) + 0.05)
            v = np.ma.filled(np.ma.masked_less(v, 0), np.nan)
            la = np.asarray(la); lo = np.asarray(lo); lo = np.where(lo > 180, lo - 360, lo)
            d = np.hypot((la - lat) * 111.0, (lo - lon) * 111.0 * math.cos(math.radians(lat)))
            i = np.unravel_index(np.argmin(d), d.shape)
            nb = v[d <= NBHD_KM]
            return t, (float(np.nanmean(nb)) if np.isfinite(nb).any() else 0.0, float(v[i]) if np.isfinite(v[i]) else 0.0)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (attempt + 1))
    print(f"<!-- mrms {t:%m-%d %H:%M}: {err} -->")
    return t, None


def n0q_at_block(fr, lat, lon):
    """in/h from the engine's Z-R: (1 km neighbourhood mean, nearest cell)."""
    rate = np.nan_to_num(nowcast.rate_in_per_hr(fr.dbz), nan=0.0)
    r0, c0 = fr.rc(lat, lon)
    rad = int(math.ceil(NBHD_KM / (fr.dx * nowcast.KM_PER_DEG * math.cos(math.radians(lat))))) + 1
    ri, ci = int(round(r0)), int(round(c0))
    sub = rate[ri - rad:ri + rad + 1, ci - rad:ci + rad + 1]
    yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    km = np.hypot(yy * fr.dx * 111.2, xx * fr.dx * 111.2 * math.cos(math.radians(lat)))
    return float(sub[km <= NBHD_KM].mean()), float(rate[ri, ci])


def members_by_lead(frames, lat, lon, steering):
    """The production member set, kept at 5-minute resolution instead of summed into clock hours.
    Returns (motion, {lead_min: member rates in/h}) or (motion, None) when production would not extrapolate."""
    L = frames[-1]
    r0, c0 = L.rc(lat, lon)
    h, w = L.dbz.shape
    coverage = float((np.nan_to_num(L.dbz, nan=-99) >= 15).mean())
    motion = nowcast.estimate_motion(frames, lat)
    if coverage >= 0.0005:
        motion = nowcast.check_steering(motion, steering, lat, L.dx)
    no_echo = coverage < 0.0005
    if not motion.known and not no_echo:
        return motion, None
    rate = nowcast.rate_in_per_hr(L.dbz)
    rate = np.nan_to_num(rate, nan=0.0)
    px_km = L.dx * nowcast.KM_PER_DEG
    offs = nowcast._offsets()
    shifts = np.array(nowcast.TIME_SHIFTS_MIN) // nowcast.STEP_MIN
    mult = np.array(nowcast.INTENSITY_FACTORS)
    n_steps = len(LEADS)
    n_ext = n_steps + int(max(abs(x) for x in nowcast.TIME_SHIFTS_MIN) // nowcast.STEP_MIN)
    R = np.zeros((n_ext, len(offs)))
    vy, vx = (motion.vy, motion.vx) if motion.known else (0.0, 0.0)
    for k in range(n_ext):
        lead = k * nowcast.STEP_MIN
        rad_px = nowcast.radius_km(lead) / px_km
        rr = r0 - vy * lead + offs[:, 0] * rad_px
        cc = c0 - vx * lead + offs[:, 1] * rad_px
        rri = np.clip(np.round(rr).astype(int), 0, h - 1)
        cci = np.clip(np.round(cc).astype(int), 0, w - 1)
        inside = (rr >= 0) & (rr < h) & (cc >= 0) & (cc < w)
        R[k] = np.where(inside, rate[rri, cci], 0.0)
    out = {}
    for k, lead in enumerate(LEADS):
        idx = np.clip(k - shifts, 0, n_ext - 1)
        out[lead] = (mult[:, None, None] * R[idx][None]).ravel()
    return motion, out


def steering_for(s, cfg, a, b):
    try:
        d = s.get(HIST, params={"latitude": cfg.lat, "longitude": cfg.lon, "models": "gfs_seamless",
                                "hourly": "wind_speed_700hPa,wind_direction_700hPa", "wind_speed_unit": "kmh",
                                "start_date": f"{a:%Y-%m-%d}", "end_date": f"{b:%Y-%m-%d}", "timeformat": "unixtime"},
                  timeout=60).json()["hourly"]
        return {datetime.fromtimestamp(x, UTC): (f, sp) for x, sp, f in
                zip(d["time"], d["wind_speed_700hPa"], d["wind_direction_700hPa"]) if sp is not None}
    except Exception as e:  # noqa: BLE001
        print(f"<!-- steering: {e} -->")
        return {}


def run_storm(s, cfg, name, a, b):
    t_first, t_last = a - timedelta(minutes=30), b + timedelta(minutes=125)
    times = []
    t = t_first
    while t <= t_last:
        times.append(t)
        t += timedelta(minutes=5)
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda tt: fetch_n0q(s, tt, cfg), times))
        mr = list(ex.map(lambda tt: fetch_mrms(s, tt, cfg.lat, cfg.lon), times))
    frames = {t: fr for t, fr, _ in got if fr is not None}
    lags = [lag for _, fr, lag in got if fr is not None and lag is not None]
    steer = steering_for(s, cfg, a, b)
    obs = {}
    for (t, m), (_, fr, _) in zip(mr, got):
        q = n0q_at_block(fr, cfg.lat, cfg.lon) if fr is not None else (None, None)
        obs[t.isoformat()] = [None if m is None else round(m[0] / 25.4, 4), None if m is None else round(m[1] / 25.4, 4),
                              None if q[0] is None else round(q[0], 4), None if q[1] is None else round(q[1], 4)]
    fc = {}
    t = a
    while t <= b:
        win = [frames[x] for x in sorted(frames) if t - timedelta(minutes=30) <= x <= t][-cfg.radar_frames:]
        if win and win[-1].time == t:
            motion, mem = members_by_lead(win, cfg.lat, cfg.lon, steer.get(hour_floor(t)))
            rec = {"m": [motion.known, motion.source, motion.confidence, round(motion.speed_kmh, 1),
                         round(motion.toward_deg), len(win)]}
            if mem is not None:
                rec["pw"] = [round(float((mem[L] >= WET).mean()), 3) for L in LEADS]
                rec["ph"] = [round(float((mem[L] >= HEAVY).mean()), 3) for L in LEADS]
                rec["md"] = [round(float(np.median(mem[L])), 4) for L in LEADS]
            fc[t.isoformat()] = rec
        t += timedelta(minutes=5)
    return {"window": [a.isoformat(), b.isoformat()], "frames": len(frames), "frames_expected": len(times),
            "mrms": sum(1 for _, m in mr if m is not None), "obs": obs, "fc": fc, "n0q_lag_s": lags,
            "units": "obs: [mrms 1 km mean, mrms nearest, n0q 1 km mean, n0q nearest] in/h; fc pw/ph: share of the 735 "
                     "production members >= 0.02 / 0.20 in/h at each lead in LEADS; md: median member rate in/h"}


def main(only=None, tag="nowcast_study"):
    """only: storm names to run (default all); tag: output name, so storms can be split across parallel runs."""
    global OUT, PRIOR, STORMS
    OUT, PRIOR = Path(f"{tag}.json"), Path(f"data/{tag}.json")
    if only:
        STORMS = [x for x in STORMS if x[0] in only]
    cfg = Config()
    s = session("rainwatch nowcast research (github.com/dotchaos/rainwatch)")
    res = json.loads(PRIOR.read_text()) if PRIOR.exists() else {}
    res.setdefault("storms", {})
    res["leads_min"], res["wet_in_h"], res["heavy_in_h"] = LEADS, WET, HEAVY
    t0 = time.monotonic()
    for name, a, b in STORMS:
        if name in res["storms"]:
            continue
        if time.monotonic() - t0 > BUDGET_S - 25 * 60:
            print(f"- {name}: left for the next run (time budget)")
            continue
        st = time.monotonic()
        res["storms"][name] = run_storm(s, cfg, name, t_of(a), t_of(b))
        r = res["storms"][name]
        print(f"- {name}: {r['frames']}/{r['frames_expected']} N0Q frames, {r['mrms']} MRMS, {len(r['fc'])} issue times, "
              f"{time.monotonic() - st:.0f} s")
        OUT.write_text(json.dumps(res, separators=(",", ":")))
    OUT.write_text(json.dumps(res, separators=(",", ":")))
    left = [n for n, _, _ in STORMS if n not in res["storms"]]
    print(f"\n# nowcast_study data pass\n\nDone: {', '.join(res['storms'])}. Remaining: {', '.join(left) or 'none'}.")


if __name__ == "__main__":
    main()
