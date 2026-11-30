"""Read-only: how far ahead each source actually reaches, and at what time step, for the 72-hour hourly and seven-day
requirements (Nov 30 product architecture). Fetches with forecast_days=9; reports, per source, the last hour with a
value, the share of members present per local day, and the spacing between non-null values after day 4."""
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch.config import Config  # noqa: E402
from rainwatch.net import get_json, session  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402

cfg = Config.load("config.toml")
s = session(cfg.contact)
tz = ZoneInfo(cfg.tz)
now = datetime.now(timezone.utc)
day_end = lambda k: (now.astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=k)).astimezone(timezone.utc)
print(f"# Source coverage probe ({now:%Y-%m-%d %H:%M} UTC)\n")
print("Local days: day 1 = today. Seven-day target ends", day_end(7).astimezone(tz).strftime("%a %b %-d midnight"), "; 72 h ends",
      (now + timedelta(hours=72)).astimezone(tz).strftime("%a %-I %p"), "\n")


def summarise(name, times, cols):
    ts = [datetime.fromtimestamp(t, timezone.utc) for t in times]
    last = max((t for i, t in enumerate(ts) if any(c[i] is not None for c in cols)), default=None)
    per_day = []
    for k in range(1, 9):
        a, b = day_end(k - 1), day_end(k)
        idx = [i for i, t in enumerate(ts) if a <= t < b and t >= now - timedelta(hours=1)]
        if not idx:
            per_day.append("—"); continue
        have = sum(1 for i in idx for c in cols if c[i] is not None)
        per_day.append(f"{100 * have / (len(idx) * len(cols)):.0f}%")
    gaps = Counter()
    for c in cols[:3]:
        nn = [ts[i] for i, v in enumerate(c) if v is not None and ts[i] >= day_end(4)]
        gaps.update(int((b - a).total_seconds() // 3600) for a, b in zip(nn, nn[1:]))
    print(f"| {name} | {len(cols)} | {last.astimezone(tz):%a %b %-d %-I %p} | " + " | ".join(per_day) + f" | {dict(sorted(gaps.items()))} |"
          if last else f"| {name} | {len(cols)} | none | | | | | | | | | |")


print("| Source | Series | Last hour with a value (local) | Day 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Spacing after day 4 (h: count) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in cfg.ensemble_models:
    try:
        j = get_json(s, openmeteo.ENS, **openmeteo._params(cfg.lat, cfg.lon, m, days=9))
        h = j["hourly"]
        cols = [h[k] for k in h if k.startswith("precipitation")]
        summarise(f"ensemble {m}", h["time"], cols)
    except Exception as e:  # noqa: BLE001
        print(f"| ensemble {m} | error {str(e)[:80]} |")
for label, ms in cfg.deterministic_models.items():
    for m in ms:
        try:
            j = get_json(s, openmeteo.FC, **openmeteo._params(cfg.lat, cfg.lon, m, days=9))
            summarise(f"deterministic {label} ({m})", j["hourly"]["time"], [j["hourly"]["precipitation"]])
        except Exception as e:  # noqa: BLE001
            print(f"| deterministic {label} | error {str(e)[:80]} |")
# conditions: temperature and weather code (the card's sky and temperatures)
try:
    j = get_json(s, openmeteo.FC, latitude=cfg.lat, longitude=cfg.lon, hourly="temperature_2m,weather_code",
                 timeformat="unixtime", timezone="GMT", forecast_days=9)
    summarise("conditions temperature_2m (best match)", j["hourly"]["time"], [j["hourly"]["temperature_2m"]])
    summarise("conditions weather_code (best match)", j["hourly"]["time"], [j["hourly"]["weather_code"]])
except Exception as e:  # noqa: BLE001
    print(f"| conditions | error {str(e)[:80]} |")
# NWS gridpoint QPF and PoP
try:
    pt = get_json(s, f"https://api.weather.gov/points/{cfg.lat},{cfg.lon}")
    g = get_json(s, pt["properties"]["forecastGridData"])["properties"]
    for k in ("quantitativePrecipitation", "probabilityOfPrecipitation", "temperature"):
        vs = g[k]["values"]
        end = max(datetime.fromisoformat(v["validTime"].split("/")[0]) for v in vs)
        print(f"| NWS gridpoint {k} | {len(vs)} periods | last period starts {end.astimezone(tz):%a %b %-d %-I %p} | | | | | | | | | |")
except Exception as e:  # noqa: BLE001
    print(f"| NWS gridpoint | error {str(e)[:80]} |")
print(f"\nThe engine currently fetches ensembles with ENS_DAYS = {openmeteo.ENS_DAYS} and deterministic runs with 2 days.")
