"""Observed-rain check: how the engine's "raining now" flag behaves over a month (read-only). John, Nov 30 2026.

Questions (from the Nov 30 7:53 AM verification event):
  1. What does observedNow.rainingNow establish? The engine's rule (engine.observed_now + nowcast.run): latest N0Q
     frame no older than 20 min; the MAX reflectivity in a 5x5-pixel window (+/-2 px = about +/-1.1 km N-S,
     +/-0.9 km E-W) centred on the point; raining when that max >= 15 dBZ. If every pixel in the window is
     "no data" (index 0, which is also how the mosaic encodes "no echo"), the flag is None, never False.
  2. Would the same rule have flagged rain during dry periods (false detections)?
  3. Does it catch the hours the Mint gauge (SFOC1, ~1.5 km) measured rain?
  4. Could MRMS PrecipRate corroborate light rain?

Sampling: N0Q every 10 minutes, MRMS PrecipRate every 30 minutes, Nov 1 00Z to Nov 30 16Z 2026.
Truth: SFOC1 accumulator intervals (about hourly at :43; 0.01" resolution) and KSFO present-weather codes (16 km away,
secondary). Dry frame = SFOC1 shows 0.00 in its interval and both neighbours AND KSFO reports no precipitation within
60 minutes. Dry-day frame = whole local day 0.00 at SFOC1 and no KSFO precipitation all day.
A dry frame flagged as rain may still be real drizzle below the gauge's 0.01" resolution: the counts are upper bounds.
Writes obs_backtest.json; prints the markdown report. Changes nothing in the engine.
"""
import csv
import gzip
import io
import json
import math
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch.model import UTC  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import radar  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
LAT, LON = 37.761, -122.415
TZ = ZoneInfo("America/Los_Angeles")
T0 = datetime(2026, 11, 1, 0, 0, tzinfo=UTC)
T1 = datetime(2026, 11, 30, 16, 0, tzinfo=UTC)
IEM = "https://mesonet.agron.iastate.edu"
KM_LAT = 111.2
KM_LON = 111.2 * math.cos(math.radians(LAT))
WET_WX = ("RA", "DZ", "SH", "UP", "TS")


def radar_one(t):
    s = session("rainwatch backtest")
    try:
        r = s.get(radar.URL.format(t=t), timeout=60)
        if r.status_code != 200:
            return {"t": t.isoformat(), "http": r.status_code}
        img = Image.open(io.BytesIO(r.content))
        f = radar.crop(np.asarray(img), LAT, LON, 0.12, t)
    except Exception as e:  # noqa: BLE001
        return {"t": t.isoformat(), "error": str(e)[:120]}
    r0, c0 = f.rc(LAT, LON)
    ri, ci = int(round(r0)), int(round(c0))
    d = f.dbz
    win = lambda k: d[ri - k:ri + k + 1, ci - k:ci + k + 1]  # noqa: E731
    mx = lambda a: float(np.nanmax(a)) if np.isfinite(a).any() else None  # noqa: E731
    rr, cc = np.mgrid[0:d.shape[0], 0:d.shape[1]]
    dist = np.hypot((rr - r0) * 0.005 * KM_LAT, (cc - c0) * 0.005 * KM_LON)
    ech = np.nan_to_num(d, nan=-99) >= 15
    near = float(dist[ech].min()) if ech.any() else None
    return {"t": t.isoformat(), "pt": mx(d[ri:ri + 1, ci:ci + 1]), "w3": mx(win(1)), "w5": mx(win(2)),
            "r3km": mx(d[dist <= 3]), "share2km": float(ech[dist <= 2].mean()), "near_km": near}


def mrms_one(t):
    s = session("rainwatch backtest")
    url = f"https://mtarchive.geol.iastate.edu/{t:%Y/%m/%d}/mrms/ncep/PrecipRate/PrecipRate_00.00_{t:%Y%m%d-%H%M}00.grib2.gz"
    try:
        import pygrib
        r = s.get(url, timeout=60)
        if r.status_code != 200:
            return {"t": t.isoformat(), "http": r.status_code}
        with tempfile.NamedTemporaryFile(suffix=".grib2") as tf:
            tf.write(gzip.decompress(r.content)); tf.flush()
            g = pygrib.open(tf.name).message(1)
            vals, la, lo = g.data(lat1=LAT - 0.04, lat2=LAT + 0.04, lon1=LON - 0.05 + 360, lon2=LON + 0.05 + 360)
        lo = np.where(lo > 180, lo - 360, lo)
        d = np.hypot((la - LAT) * KM_LAT, (lo - LON) * KM_LON)
        v = np.ma.filled(vals.astype(float), np.nan)
        v[v < 0] = np.nan
        w1 = v[d <= 1.2]
        return {"t": t.isoformat(), "pt": float(v.flat[int(np.argmin(d))]),
                "max1km": float(np.nanmax(w1)) if np.isfinite(w1).any() else None}
    except Exception as e:  # noqa: BLE001
        return {"t": t.isoformat(), "error": str(e)[:120]}


def hads():
    s = session("rainwatch backtest")
    r = s.get(f"{IEM}/cgi-bin/request/hads.py", params={"network": "CA_DCP", "stations": "SFOC1", "what": "txt",
              "sts": (T0 - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ"),
              "ets": (T1 + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ")}, timeout=120)
    acc = []
    for x in csv.DictReader(io.StringIO(r.text)):
        for k in [k for k in x if k and k.upper().startswith("PC")]:
            try:
                acc.append((datetime.strptime(x["utc_valid"][:16], "%Y-%m-%d %H:%M").replace(tzinfo=UTC), float(x[k])))
            except (ValueError, TypeError):
                pass
    acc = sorted(set(a for a in acc if a[1] > -9000))
    iv = []
    for (a, va), (b, vb) in zip(acc, acc[1:]):
        dv = round(vb - va, 2)
        if 0 <= dv < 5 and (b - a) <= timedelta(hours=2):
            iv.append((a, b, dv))
    return iv


def ksfo():
    s = session("rainwatch backtest")
    r = s.get(f"{IEM}/cgi-bin/request/asos.py", params={"station": "SFO", "data": "wxcodes", "tz": "Etc/UTC",
              "format": "onlycomma", "sts": (T0 - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ"),
              "ets": (T1 + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ"), "report_type": [3, 4]}, timeout=120)
    out = []
    for x in csv.DictReader(io.StringIO(r.text)):
        t = datetime.strptime(x["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
        wx = x.get("wxcodes") or ""
        out.append((t, wx not in ("", "M") and any(c in wx for c in WET_WX), wx))
    return out


def main():
    times = []
    t = T0
    while t <= T1:
        times.append(t)
        t += timedelta(minutes=10)
    with ProcessPoolExecutor(6) as ex:
        rad = list(ex.map(radar_one, times, chunksize=8))
        mr = list(ex.map(mrms_one, [x for x in times if x.minute % 30 == 0], chunksize=4))
    iv, wx = hads(), ksfo()
    mrd = {m["t"]: m for m in mr}

    def interval(tt):
        for k, (a, b, v) in enumerate(iv):
            if a < tt <= b:
                return k
        return None

    wet_days = set()
    for a, b, v in iv:
        if v > 0:
            wet_days.add(b.astimezone(TZ).date())
    for tt, w, _ in wx:
        if w:
            wet_days.add(tt.astimezone(TZ).date())

    rows = []
    for f in rad:
        if "w5" not in f:
            rows.append({**f, "label": "no frame"})
            continue
        tt = datetime.fromisoformat(f["t"])
        k = interval(tt)
        sfo_wet = any(w for x, w, _ in wx if abs((x - tt).total_seconds()) <= 3600)
        lab = "unknown"
        if k is not None:
            here = iv[k][2]
            nb = [iv[j][2] for j in (k - 1, k + 1) if 0 <= j < len(iv)]
            if here >= 0.01:
                lab = "wet"
            elif here == 0 and all(x == 0 for x in nb) and not sfo_wet:
                lab = "dry"
            if lab == "dry" and tt.astimezone(TZ).date() not in wet_days:
                lab = "dry_day"
        m = mrd.get(f["t"])
        rows.append({**f, "label": lab, "interval": k, "mrms": m})

    def flag(r, rule):
        w5, w3, pt = r.get("w5"), r.get("w3"), r.get("pt")
        m = r.get("mrms") or {}
        mm = m.get("max1km")
        return {"engine (5x5 max >= 15)": w5 is not None and w5 >= 15,
                "point pixel >= 15": pt is not None and pt >= 15,
                "3x3 max >= 15": w3 is not None and w3 >= 15,
                "5x5 max >= 20": w5 is not None and w5 >= 20,
                "MRMS rate > 0 within 1 km": mm is not None and mm > 0,
                "engine AND MRMS > 0": (w5 is not None and w5 >= 15) and mm is not None and mm > 0}[rule]

    rules = ["engine (5x5 max >= 15)", "point pixel >= 15", "3x3 max >= 15", "5x5 max >= 20",
             "MRMS rate > 0 within 1 km", "engine AND MRMS > 0"]
    by = defaultdict(list)
    for r in rows:
        by[r["label"]].append(r)
    print("# Observed-rain check: engine's \"raining now\" rule, Nov 1–30 2026 (read-only)\n")
    print("Rule under test (engine.observed_now): latest N0Q frame <= 20 min old; max dBZ in a 5x5-pixel window "
          "(about 2.2 km N-S x 1.8 km E-W) around 18th & Shotwell; raining when >= 15 dBZ. "
          "All-empty window gives None (not False).\n")
    print(f"Frames every 10 min: {len(rows)}; decoded {sum('w5' in r for r in rows)}; "
          f"labels: " + ", ".join(f"{k} {len(v)}" for k, v in sorted(by.items())) + "\n")
    print("Labels: dry = SFOC1 0.00 in its interval and both neighbours and no KSFO precipitation within 60 min; "
          "dry_day = also the whole local day dry at SFOC1 and KSFO; wet = SFOC1 >= 0.01 in the interval.\n")
    n_none = sum(1 for r in rows if "w5" in r and r["w5"] is None)
    print(f"Window all no-data/no-echo (flag would be None): {n_none} of {sum('w5' in r for r in rows)} frames.\n")

    print("## Flag rates by label (frames)\n")
    print("| Rule | dry_day | dry | wet (frames) | unknown |")
    print("|---|---|---|---|---|")
    summ = {}
    for rule in rules:
        cells = []
        for lab in ("dry_day", "dry", "wet", "unknown"):
            rs = [r for r in by.get(lab, []) if not (rule.startswith("MRMS") or "MRMS" in rule) or r.get("mrms") and "max1km" in r["mrms"]]
            n = len(rs)
            k = sum(flag(r, rule) for r in rs)
            summ[(rule, lab)] = (k, n)
            cells.append(f"{k}/{n} ({100 * k / n:.1f}%)" if n else "—")
        print(f"| {rule} | " + " | ".join(cells) + " |")

    print("\n## Wet gauge intervals detected (any frame in the interval flagged)\n")
    wet_iv = sorted({r["interval"] for r in by.get("wet", [])})
    print("| Rule | intervals detected | of which light (0.01–0.02\") |")
    print("|---|---|---|")
    for rule in rules:
        det = [k for k in wet_iv if any(flag(r, rule) for r in rows if r.get("interval") == k and r["label"] == "wet")]
        light = [k for k in wet_iv if iv[k][2] <= 0.02]
        print(f"| {rule} | {len(det)}/{len(wet_iv)} | {len([k for k in det if k in light])}/{len(light)} |")

    print("\n## Dry-period flags (engine rule), each episode\n")
    print("| Start (PST) | Frames | Max 5x5 dBZ | Point dBZ | Echo share <=2 km | MRMS max 1 km (mm/h) | Label |")
    print("|---|---|---|---|---|---|---|")
    ep = []
    cur = None
    for r in rows:
        f = r["label"] in ("dry", "dry_day") and flag(r, rules[0])
        if f:
            if cur and (datetime.fromisoformat(r["t"]) - datetime.fromisoformat(cur[-1]["t"])) <= timedelta(minutes=20):
                cur.append(r)
            else:
                cur = [r]
                ep.append(cur)
    for e in ep:
        t0 = datetime.fromisoformat(e[0]["t"]).astimezone(TZ)
        mm = [r["mrms"].get("max1km") for r in e if r.get("mrms") and r["mrms"].get("max1km") is not None]
        print(f"| {t0:%a %b %-d %-I:%M %p} | {len(e)} | {max(r['w5'] for r in e):.1f} | "
              f"{max((r['pt'] for r in e if r['pt'] is not None), default=float('nan')):.1f} | "
              f"{max(r['share2km'] for r in e):.2f} | {max(mm) if mm else '—'} | {e[0]['label']} |")
    if not ep:
        print("| none | | | | | | |")

    print("\n## Today, Nov 30 (PST)\n")
    print("| PST | 5x5 max | 3x3 | point | MRMS max 1 km | SFOC1 interval in | label |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        tt = datetime.fromisoformat(r["t"]).astimezone(TZ)
        if tt.date().isoformat() == "2026-11-30" and tt.hour >= 5:
            m = (r.get("mrms") or {}).get("max1km")
            k = r.get("interval")
            print(f"| {tt:%-I:%M %p} | {r.get('w5')} | {r.get('w3')} | {r.get('pt')} | {m if m is not None else ''} | "
                  f"{iv[k][2] if k is not None else ''} | {r['label']} |")

    Path("obs_backtest.json").write_text(json.dumps({"rows": rows, "sfoc1": [(a.isoformat(), b.isoformat(), v) for a, b, v in iv],
                                                     "ksfo_wet": [(t.isoformat(), w) for t, w, x in wx if w]}))


if __name__ == "__main__":
    main()
