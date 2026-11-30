"""Read-only verification capture: Nov 30, 2026, light shower observed at 18th & Shotwell ~7:53–7:57 AM PST.

Saves, before the short-lived ones expire, into archive/event-20261130-0753/ (append-only on the data branch):
  radar_frames.json     IEM N0Q mosaic (the engine's radar input) 15:00–16:25Z: per frame the dBZ at the point's pixel,
                        the max dBZ and echo (>=15 dBZ) pixel share within 1, 2, 5 and 10 km, nearest echo distance, and
                        whether the frame exists; plus a 0.3-degree crop of every frame (index PNG, same palette) in radar/
  mrms.json             MRMS PrecipRate / RadarOnly 1-h QPE / reflectivity at the lowest altitude, point and 2/5 km max
                        (IEM mtarchive), 15:30–16:20Z, where available
  hads_SFOC1.txt        the nearby gauge's raw report text (IEM HADS), 13:00–17:00Z
  asos_*.csv            IEM ASOS 5-minute/1-hour reports with present weather and precipitation for KSFO, KOAK, KHAF,
                        KSQL, KHWD, 13:00–17:00Z
  nws_obs_KSFO.json     api.weather.gov KSFO observations (kept about 7 days), last 24 h
  nws_gridpoint.json    api.weather.gov hourly forecast and gridpoint data for the point, as issued now
  openmeteo_now.json    Open-Meteo point forecast with 15-minute precipitation for the models the engine uses, as now
Writes event_capture.md with a summary table. Changes nothing in production.
"""
import gzip
import io
import json
import math
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch.config import Config  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import radar  # noqa: E402

UTC = timezone.utc
OUT = Path("archive/event-20261130-0753")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "radar").mkdir(exist_ok=True)
cfg = Config.load("config.toml")
LAT, LON = cfg.lat, cfg.lon
s = session(cfg.contact)
log = []


def km(dlat, dlon):
    return math.hypot(dlat * 111.2, dlon * 111.2 * math.cos(math.radians(LAT)))


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=1, default=str))


# ---- radar: the engine's own input
frames = []
t = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)
while t <= datetime(2026, 11, 30, 16, 25, tzinfo=UTC):
    url = radar.URL.format(t=t)
    rec = {"time": t.isoformat(), "url": url}
    try:
        r = s.get(url, timeout=60)
        rec["http"] = r.status_code
        if r.status_code == 200:
            img = Image.open(io.BytesIO(r.content))
            idx = np.asarray(img)
            f = radar.crop(idx, LAT, LON, 0.3, t)
            # crop kept as the original palette indices (lossless; decode: dBZ = index*0.5-32.5, 0 = no data)
            r0 = int(round((radar.NORTH0 - (LAT + 0.3)) / radar.DX)); c0 = int(round(((LON - 0.3) - radar.WEST0) / radar.DX))
            sub = idx[r0:r0 + f.dbz.shape[0], c0:c0 + f.dbz.shape[1]]
            Image.fromarray(sub.astype(np.uint8)).save(OUT / "radar" / f"n0q_{t:%Y%m%d%H%M}_crop.png")
            rr, cc = f.rc(LAT, LON)
            pr, pc = int(round(rr)), int(round(cc))
            rec["point_dbz"] = None if np.isnan(f.dbz[pr, pc]) else float(f.dbz[pr, pc])
            ys, xs = np.mgrid[0:f.dbz.shape[0], 0:f.dbz.shape[1]]
            dist = np.hypot((ys - rr) * radar.DX * 111.2, (xs - cc) * radar.DX * 111.2 * math.cos(math.radians(LAT)))
            for R in (1, 2, 5, 10):
                m = dist <= R
                v = f.dbz[m]
                rec[f"max_dbz_{R}km"] = None if np.all(np.isnan(v)) else float(np.nanmax(v))
                rec[f"echo_share_{R}km"] = float(np.mean(np.nan_to_num(v, nan=-99) >= 15))
            e = np.nan_to_num(f.dbz, nan=-99) >= 15
            rec["nearest_echo_km"] = float(dist[e].min()) if e.any() else None
            rec["mosaic_bytes"] = len(r.content)
    except Exception as ex:  # noqa: BLE001
        rec["error"] = str(ex)
    frames.append(rec)
    t += timedelta(minutes=5)
save("radar_frames.json", {"lat": LAT, "lon": LON, "echo_dbz": 15, "frames": frames})

# ---- MRMS (independent radar-derived products)
mrms = []
try:
    import pygrib
    prods = {"PrecipRate": "PrecipRate_00.00", "RadarOnly_QPE_01H": "RadarOnly_QPE_01H_00.00",
             "ReflectivityAtLowestAltitude": "ReflectivityAtLowestAltitude_00.50"}
    t = datetime(2026, 11, 30, 15, 30, tzinfo=UTC)
    while t <= datetime(2026, 11, 30, 16, 20, tzinfo=UTC):
        for name, stem in prods.items():
            if name == "RadarOnly_QPE_01H" and t.minute % 10:
                continue
            url = f"https://mtarchive.geol.iastate.edu/{t:%Y/%m/%d}/mrms/ncep/{name}/{stem}_{t:%Y%m%d-%H%M}00.grib2.gz"
            rec = {"time": t.isoformat(), "product": name, "url": url}
            try:
                r = s.get(url, timeout=60)
                rec["http"] = r.status_code
                if r.status_code == 200:
                    with tempfile.NamedTemporaryFile(suffix=".grib2") as tf:
                        tf.write(gzip.decompress(r.content)); tf.flush()
                        g = pygrib.open(tf.name).message(1)
                        vals, la, lo = g.data(lat1=LAT - 0.06, lat2=LAT + 0.06, lon1=LON - 0.08 + 360, lon2=LON + 0.08 + 360)
                        lo = np.where(lo > 180, lo - 360, lo)
                        d = np.hypot((la - LAT) * 111.2, (lo - LON) * 111.2 * math.cos(math.radians(LAT)))
                        v = np.ma.filled(vals.astype(float), np.nan)
                        rec["point"] = float(v.flat[int(np.argmin(d))])
                        for R in (2, 5):
                            w = v[d <= R]
                            rec[f"max_{R}km"] = float(np.nanmax(w)) if w.size else None
            except Exception as ex:  # noqa: BLE001
                rec["error"] = str(ex)[:200]
            mrms.append(rec)
        t += timedelta(minutes=2)
except Exception as ex:  # noqa: BLE001
    log.append(f"MRMS: {ex}")
save("mrms.json", mrms)

# ---- gauges and surface observations (all archived by IEM; captured here together with the event)
try:
    r = s.get("https://mesonet.agron.iastate.edu/cgi-bin/request/hads.py",
              params={"stations": cfg.site.hads_station, "sts": "2026-11-30T13:00Z", "ets": "2026-11-30T17:00Z"}, timeout=60)
    (OUT / f"hads_{cfg.site.hads_station}.txt").write_text(r.text)
except Exception as ex:  # noqa: BLE001
    log.append(f"HADS: {ex}")
for st in ("SFO", "OAK", "HAF", "SQL", "HWD"):
    try:
        r = s.get("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py",
                  params={"station": st, "data": ["tmpf", "p01i", "wxcodes", "metar", "skyc1", "skyl1", "vsby"],
                          "year1": 2026, "month1": 11, "day1": 30, "hour1": 13, "minute1": 0,
                          "year2": 2026, "month2": 11, "day2": 30, "hour2": 17, "minute2": 0,
                          "tz": "Etc/UTC", "format": "onlycomma", "latlon": "yes", "missing": "M", "trace": "T",
                          "report_type": [3, 4]}, timeout=60)
        (OUT / f"asos_K{st}.csv").write_text(r.text)
    except Exception as ex:  # noqa: BLE001
        log.append(f"ASOS {st}: {ex}")
try:
    r = s.get("https://api.weather.gov/stations/KSFO/observations", params={"start": "2026-11-29T16:00:00Z"}, timeout=60,
              headers={"Accept": "application/geo+json"})
    (OUT / "nws_obs_KSFO.json").write_text(r.text)
except Exception as ex:  # noqa: BLE001
    log.append(f"NWS obs: {ex}")
try:
    p = s.get(f"https://api.weather.gov/points/{LAT},{LON}", timeout=60).json()["properties"]
    out = {"points": p}
    for k in ("forecastHourly", "forecastGridData", "forecast"):
        out[k] = s.get(p[k], timeout=60).json()
    save("nws_gridpoint.json", out)
except Exception as ex:  # noqa: BLE001
    log.append(f"NWS gridpoint: {ex}")
try:
    r = s.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": LAT, "longitude": LON, "minutely_15": "precipitation,rain,showers",
        "hourly": "precipitation,precipitation_probability,showers,weather_code,cloud_cover",
        "models": "best_match,ncep_hrrr_conus,ncep_nbm_conus,gfs_seamless,ecmwf_ifs025,icon_seamless",
        "past_hours": 4, "forecast_hours": 6, "past_minutely_15": 16, "forecast_minutely_15": 24,
        "timezone": "UTC", "precipitation_unit": "inch"}, timeout=60)
    (OUT / "openmeteo_now.json").write_text(r.text)
except Exception as ex:  # noqa: BLE001
    log.append(f"Open-Meteo: {ex}")

# ---- summary
print("# Shower verification capture, Nov 30 2026 ~7:53–7:57 AM PST (15:53–15:57Z)\n")
print(f"Point {LAT}, {LON}. Radar: IEM N0Q mosaic (the engine's input), echo line 15 dBZ.\n")
print("| Frame (UTC) | PST | HTTP | Point dBZ | Max 1 km | Max 2 km | Max 5 km | Max 10 km | Echo share 5 km | Nearest echo km |")
print("|---|---|---|---|---|---|---|---|---|---|")
for f in frames:
    tt = datetime.fromisoformat(f["time"])
    print(f"| {tt:%H:%M} | {(tt - timedelta(hours=8)):%-I:%M} | {f.get('http')} | {f.get('point_dbz')} | {f.get('max_dbz_1km')} | "
          f"{f.get('max_dbz_2km')} | {f.get('max_dbz_5km')} | {f.get('max_dbz_10km')} | {f.get('echo_share_5km')} | {f.get('nearest_echo_km')} |")
print("\n## MRMS\n")
for m in mrms:
    if m.get("http") == 200:
        print(f"- {m['time'][11:16]}Z {m['product']}: point {m.get('point')}, max 2 km {m.get('max_2km')}, max 5 km {m.get('max_5km')}")
    else:
        print(f"- {m['time'][11:16]}Z {m['product']}: {m.get('http') or m.get('error')}")
print("\n## Notes\n")
for x in log:
    print(f"- {x}")
print(f"\nFiles: {', '.join(sorted(p.name for p in OUT.iterdir()))}")
