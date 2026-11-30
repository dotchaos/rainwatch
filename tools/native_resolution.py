"""Read-only: the native precipitation time step of each ensemble at each lead time (seven-day coverage, PR after #47).

Open-Meteo returns hourly values for every model; a coarser native step shows up as an amount spread evenly over its
hours (identical values in every hour of the step, per member). For each model and each aligned UTC 6-hour window,
per member, the window is classified:
  dry      every hour < 0.0005"
  6h-flat  all six hours equal and > 0 (one 6-hour amount spread evenly)
  3h-flat  each 3-hour half constant, halves differ (two 3-hour amounts)
  hourly   anything else (genuine hourly variation)
Shares are over non-dry member-windows, by lead time from the model's run (init) time. Also: members present per hour
and the last hour every member has a value. Changes nothing.
"""
import sys
from collections import defaultdict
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
EPS = 1e-6
print(f"# Native precipitation step by lead time ({now:%Y-%m-%d %H:%M} UTC)\n")
for m in cfg.ensemble_models:
    j = get_json(s, openmeteo.ENS, **openmeteo._params(cfg.lat, cfg.lon, m, days=10))
    h = j["hourly"]
    ts = [datetime.fromtimestamp(t, timezone.utc) - timedelta(hours=1) for t in h["time"]]   # hour-start keys, as the engine (openmeteo._times)
    cols = {k: v for k, v in h.items() if k.startswith("precipitation")}
    try:
        init = openmeteo.run_time(s, m)
    except Exception:  # noqa: BLE001
        init = None
    ref = init or ts[0]
    # per-hour member counts
    present = [sum(1 for c in cols.values() if c[i] is not None) for i in range(len(ts))]
    full_last = max((ts[i] for i in range(len(ts)) if present[i] == len(cols)), default=None)
    any_last = max((ts[i] for i in range(len(ts)) if present[i] > 0), default=None)
    stats = defaultdict(lambda: defaultdict(int))
    idx = {t: i for i, t in enumerate(ts)}
    for i, t in enumerate(ts):
        if t.hour % 6 or t < ref:
            continue
        w = [idx.get(t + timedelta(hours=k)) for k in range(6)]
        if None in w:
            continue
        lead = int((t - ref).total_seconds() // 3600)
        b = f"{(lead // 24) * 24:03d}-{(lead // 24) * 24 + 24:03d} h"
        for c in cols.values():
            v = [c[k] for k in w]
            if any(x is None for x in v):
                stats[b]["missing"] += 1
                continue
            if max(v) < 0.0005:
                stats[b]["dry"] += 1
            elif max(v) - min(v) < EPS:
                stats[b]["6h-flat"] += 1
            elif max(v[:3]) - min(v[:3]) < EPS and max(v[3:]) - min(v[3:]) < EPS:
                stats[b]["3h-flat"] += 1
            else:
                stats[b]["hourly"] += 1
    ff = openmeteo.parse_ensemble(j, m) if hasattr(openmeteo, "parse_ensemble") else None
    from rainwatch import intervals
    fflat = intervals.first_flat(ff) if ff else None
    print(f"## {m}: {len(cols)} members; run {init:%Y-%m-%d %H} UTC" if init else f"## {m}: {len(cols)} members; run time unknown")
    print(f"Every member present through {full_last.astimezone(tz):%a %b %-d %-I %p} local; any member through "
          f"{any_last.astimezone(tz):%a %b %-d %-I %p}. Engine first_flat (start of 3-hour spreading): "
          f"{fflat.astimezone(tz).strftime('%a %-I %p') if fflat else 'none'}.\n")
    print("| Lead (from run) | wet member-windows | hourly | 3h-flat | 6h-flat | missing |")
    print("|---|---|---|---|---|---|")
    for b in sorted(stats):
        d = stats[b]; wet = d["hourly"] + d["3h-flat"] + d["6h-flat"]
        pc = lambda k: f"{100 * d[k] / wet:.0f}%" if wet else "—"  # noqa: E731
        print(f"| {b} | {wet} | {pc('hourly')} | {pc('3h-flat')} | {pc('6h-flat')} | {d['missing']} |")
    print()
