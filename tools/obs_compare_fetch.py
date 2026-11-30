"""Inputs for the observation-rule comparison (read-only). John, Nov 30 2026. Run via tools/obs_compare_p<k>.py.

For each evaluation time t this records exactly what a Rainwatch run at t could have read, nothing later:
  - N0Q (IEM national mosaic, the engine's own source): the newest 5-minute frame whose file was already published
    at t (HTTP Last-Modified <= t), searched back from floor5(t) for 20 minutes, the engine's RADAR_FRESH_MIN.
    Recorded: frame valid time, publish time, max dBZ in the engine's 5x5-pixel box (pixel centres within +/-0.01 deg;
    footprint +/-0.0125 deg), the point pixel, and how many box pixels hold data.
  - MRMS PrecipRate_00.00 (NOAA's public AWS bucket noaa-mrms-pds, 2-minute product, mm/h): the newest three files
    published by t (S3 LastModified <= t) with valid time within 10 minutes of t. Recorded per file: valid time,
    publish time, max rate over the same footprint (cells whose centres lie within +/-0.0125 deg), the nearest cell,
    and whether every cell was missing (MRMS codes no coverage as negative values).
  - Where the AWS listing lacks a day, IEM's mtarchive copy is used with its own Last-Modified (marked "src").
Evaluation grid: every 10 minutes, at offsets cycling 1, 3, 5, 7, 9 minutes past the 10-minute mark (so no rule is
favoured by a fixed phase against the 5-minute radar and 2-minute MRMS cycles). Part 6 also replays Nov 30
6:31-9:29 AM PST every 2 minutes.
Writes archive/obs_compare/raw_p<k>.json. Nothing in the engine is used except the radar URL and crop geometry.
"""
import gzip
import io
import json
import re
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch.model import UTC  # noqa: E402
from rainwatch.sources import radar  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
LAT, LON = 37.761, -122.415
HALF = 0.0125                     # footprint half-width (deg) = the engine's 5x5 N0Q box incl. pixel edges
T0 = datetime(2026, 11, 1, 0, 0, tzinfo=UTC)
T_END = datetime(2026, 11, 30, 19, 0, tzinfo=UTC)
AWS = "https://noaa-mrms-pds.s3.amazonaws.com"
MTA = "https://mtarchive.geol.iastate.edu/{t:%Y/%m/%d}/mrms/ncep/PrecipRate/PrecipRate_00.00_{t:%Y%m%d-%H%M}00.grib2.gz"
RADAR_FRESH = timedelta(minutes=20)
MRMS_FRESH = timedelta(minutes=10)
UA = {"User-Agent": "rainwatch obs_compare (read-only research)"}


def sess():
    s = requests.Session()
    s.headers.update(UA)
    return s


def eval_times(part):
    a = T0 + timedelta(days=5 * (part - 1))
    b = min(T0 + timedelta(days=5 * part), T_END) if part < 6 else T_END
    out, k = [], int((a - T0).total_seconds() // 600)
    t = a
    while t < b:
        out.append(("grid", T0 + timedelta(minutes=10 * k + (1, 3, 5, 7, 9)[k % 5])))
        k += 1
        t = T0 + timedelta(minutes=10 * k)
    if part == 6:
        t = datetime(2026, 11, 30, 14, 31, tzinfo=UTC)
        while t <= datetime(2026, 11, 30, 17, 29, tzinfo=UTC):
            out.append(("replay", t))
            t += timedelta(minutes=2)
    return out


def head_lm(s, url):
    for i in range(4):
        try:
            r = s.head(url, timeout=30, allow_redirects=True)
            if r.status_code == 404:
                return None
            if r.status_code == 200 and r.headers.get("Last-Modified"):
                return parsedate_to_datetime(r.headers["Last-Modified"]).astimezone(UTC)
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    return "error"


def aws_listing(day):
    s = sess()
    out, token = {}, None
    while True:
        p = {"list-type": "2", "prefix": f"CONUS/PrecipRate_00.00/{day:%Y%m%d}/"}
        if token:
            p["continuation-token"] = token
        r = s.get(AWS + "/", params=p, timeout=60)
        r.raise_for_status()
        x = r.text
        for key, lm in re.findall(r"<Key>([^<]+)</Key>.*?<LastModified>([^<]+)</LastModified>", x, re.S):
            m = re.search(r"_(\d{8}-\d{6})\.grib2\.gz$", key)
            if m:
                v = datetime.strptime(m.group(1), "%Y%m%d-%H%M%S").replace(tzinfo=UTC)
                out[v] = (f"{AWS}/{key}", datetime.fromisoformat(lm.replace("Z", "+00:00")), "aws")
        t = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not t:
            break
        token = t.group(1)
    return out


def decode_n0q(v):
    s = sess()
    for i in range(4):
        try:
            r = s.get(radar.URL.format(t=v), timeout=90)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content))
            f = radar.crop(np.asarray(img), LAT, LON, 0.05, v)
            r0, c0 = f.rc(LAT, LON)
            ri, ci = int(round(r0)), int(round(c0))
            box = f.dbz[ri - 2:ri + 3, ci - 2:ci + 3]
            pt = f.dbz[ri, ci]
            return v.isoformat(), {"max": float(np.nanmax(box)) if np.isfinite(box).any() else None,
                                   "pt": None if np.isnan(pt) else float(pt), "filled": int(np.isfinite(box).sum()),
                                   "bytes": len(r.content)}
        except Exception as e:  # noqa: BLE001
            err = str(e)[:120]
            time.sleep(3 * (i + 1))
    return v.isoformat(), {"error": err}


def decode_mrms(args):
    v, url = args
    import pygrib
    s = sess()
    for i in range(4):
        try:
            r = s.get(url, timeout=90)
            r.raise_for_status()
            with tempfile.NamedTemporaryFile(suffix=".grib2") as tf:
                tf.write(gzip.decompress(r.content)); tf.flush()
                g = pygrib.open(tf.name).message(1)
                vals, la, lo = g.data(lat1=LAT - 0.03, lat2=LAT + 0.03, lon1=LON - 0.03 + 360, lon2=LON + 0.03 + 360)
            lo = np.where(lo > 180, lo - 360, lo)
            a = np.ma.filled(vals.astype(float), np.nan)
            inbox = (np.abs(la - LAT) <= HALF) & (np.abs(lo - LON) <= HALF)
            box = a[inbox]
            ok = box[np.isfinite(box) & (box >= 0)]
            near = a.flat[int(np.argmin(np.hypot(la - LAT, (lo - LON) * 0.79)))]
            return v.isoformat(), {"max": float(ok.max()) if ok.size else None, "cells": int(inbox.sum()),
                                   "valid_cells": int(ok.size),
                                   "pt": None if (not np.isfinite(near) or near < 0) else float(near),
                                   "bytes": len(r.content)}
        except Exception as e:  # noqa: BLE001
            err = str(e)[:120]
            time.sleep(3 * (i + 1))
    return v.isoformat(), {"error": err}


def run(part):
    ev = eval_times(part)
    tmin = min(t for _, t in ev) - timedelta(minutes=30)
    tmax = max(t for _, t in ev)
    # --- MRMS availability: S3 listings (publish = LastModified)
    days = sorted({(tmin + timedelta(days=d)).date() for d in range((tmax.date() - tmin.date()).days + 1)})
    mrms = {}
    with ThreadPoolExecutor(8) as ex:
        for d, lst in zip(days, ex.map(lambda d: aws_listing(datetime(d.year, d.month, d.day, tzinfo=UTC)), days)):
            mrms.update(lst)
    covered = {v.date() for v in mrms}
    gaps = [d for d in days if d not in covered]
    if gaps:  # fall back to IEM's copy, HEAD for its Last-Modified
        s = sess()
        cand = []
        for d in gaps:
            t = datetime(d.year, d.month, d.day, tzinfo=UTC)
            while t.date() == d:
                cand.append(t)
                t += timedelta(minutes=2)
        with ThreadPoolExecutor(16) as ex:
            for t, lm in zip(cand, ex.map(lambda t: head_lm(s, MTA.format(t=t)), cand)):
                if isinstance(lm, datetime):
                    mrms[t] = (MTA.format(t=t), lm, "mtarchive")
    mv = sorted(mrms)

    # --- N0Q availability: HEAD Last-Modified on IEM's archive (the URL the engine itself reads)
    s = sess()
    need = sorted({t.replace(second=0) - timedelta(minutes=t.minute % 5) - timedelta(minutes=5 * j)
                   for _, t in ev for j in range(5)})
    with ThreadPoolExecutor(16) as ex:
        n0q_lm = dict(zip(need, ex.map(lambda v: head_lm(s, radar.URL.format(t=v)), need)))

    recs, want_r, want_m = [], set(), set()
    for kind, t in ev:
        f5 = t - timedelta(minutes=t.minute % 5)
        rsel, why = None, "no frame published within 20 min"
        for j in range(5):
            v = f5 - timedelta(minutes=5 * j)
            lm = n0q_lm.get(v)
            if lm == "error":
                why = "HEAD error"
                continue
            if isinstance(lm, datetime) and lm <= t and t - v <= RADAR_FRESH:
                rsel = {"v": v.isoformat(), "pub": lm.isoformat()}
                want_r.add(v)
                break
        pub = [v for v in mv if mrms[v][1] <= t and t - v <= MRMS_FRESH and v <= t]
        msel = [{"v": v.isoformat(), "pub": mrms[v][1].isoformat(), "src": mrms[v][2]} for v in pub[-3:]][::-1]
        want_m.update(pub[-3:])
        recs.append({"kind": kind, "t": t.isoformat(), "radar": rsel, "radar_why": None if rsel else why, "mrms": msel})

    with ProcessPoolExecutor(4) as ex:
        rad = dict(ex.map(decode_n0q, sorted(want_r), chunksize=4))
        mr = dict(ex.map(decode_mrms, [(v, mrms[v][0]) for v in sorted(want_m)], chunksize=4))

    lat_r = sorted((lm - v).total_seconds() / 60 for v, lm in n0q_lm.items() if isinstance(lm, datetime))
    lat_m = sorted((mrms[v][1] - v).total_seconds() / 60 for v in mv)
    out = {"part": part, "evals": recs, "n0q": rad, "mrms": mr,
           "n0q_latency_min": lat_r, "mrms_latency_min": lat_m,
           "mrms_sources": {k: sum(1 for v in mv if mrms[v][2] == k) for k in ("aws", "mtarchive")},
           "mrms_listing_gaps": [str(d) for d in gaps]}
    Path("archive/obs_compare").mkdir(parents=True, exist_ok=True)
    Path(f"archive/obs_compare/raw_p{part}.json").write_text(json.dumps(out))
    q = lambda a, p: round(a[int(p * (len(a) - 1))], 1) if a else None  # noqa: E731
    print(f"# obs_compare inputs, part {part}\n")
    print(f"Evaluations: {len(recs)} ({sum(r['kind'] == 'replay' for r in recs)} replay)")
    print(f"N0Q frames decoded: {len(rad)}, errors {sum('error' in x for x in rad.values())}; "
          f"publish latency min median p90 max: {q(lat_r, 0)} {q(lat_r, .5)} {q(lat_r, .9)} {q(lat_r, 1)}")
    print(f"MRMS files decoded: {len(mr)}, errors {sum('error' in x for x in mr.values())}; sources {out['mrms_sources']}; "
          f"listing gaps {gaps}; latency min median p90 max: {q(lat_m, 0)} {q(lat_m, .5)} {q(lat_m, .9)} {q(lat_m, 1)}")
    print(f"Evaluations with no radar frame: {sum(r['radar'] is None for r in recs)}; "
          f"with no MRMS file: {sum(not r['mrms'] for r in recs)}")
