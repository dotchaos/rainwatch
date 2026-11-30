"""Read-only: native precipitation step and alignment per ensemble, relative to the model's own run (init) time.

Init: Open-Meteo ensemble metadata (several candidate dataset names are tried); otherwise inferred from where the run
ends (ICON-EPS: +180 h; documented). Values are keyed by hour start (Open-Meteo stamps the end of each hour; the
engine shifts the same way, openmeteo._times). For each 6-hour lead bucket from init, each candidate step k in
{1, 2, 3, 6} and alignment offset o, the share of wet member-windows (aligned (lead - o) % k == 0) whose k hourly values
are identical. The inferred step is the largest k that is >= 98% flat at some offset. Inferred = from repeated API
values; it is not proof of native output (documented steps are listed separately in the report).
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

cfg = Config.load("config.toml"); s = session(cfg.contact); tz = ZoneInfo(cfg.tz)
META = ["https://ensemble-api.open-meteo.com/data/{n}/static/meta.json", "https://api.open-meteo.com/data/{n}/static/meta.json"]
NAMES = {"ecmwf_ifs025": ["ecmwf_ifs025_ensemble", "ecmwf_ifs025", "ecmwf_ifs025_ens"],
         "gfs_seamless": ["ncep_gefs025", "ncep_gefs05", "gfs025_ensemble", "ncep_gefs_seamless"],
         "icon_seamless": ["dwd_icon_eps", "dwd_icon_global_eps", "icon_global_eps"]}
print(f"# Native step relative to init ({datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC)\n")
for m in cfg.ensemble_models:
    inits = {}
    for n in NAMES[m]:
        for u in META:
            try:
                t = get_json(s, u.format(n=n)).get("last_run_initialisation_time")
                if t: inits[n] = datetime.fromtimestamp(int(t), timezone.utc); break
            except Exception:  # noqa: BLE001
                pass
    j = get_json(s, openmeteo.ENS, **openmeteo._params(cfg.lat, cfg.lon, m, days=10))
    h = j["hourly"]; ts = [datetime.fromtimestamp(t, timezone.utc) - timedelta(hours=1) for t in h["time"]]
    cols = [v for k, v in h.items() if k.startswith("precipitation")]
    last = max(ts[i] for i in range(len(ts)) if any(c[i] is not None for c in cols))
    init = next(iter(inits.values()), None)
    how = f"metadata ({next(iter(inits))})" if init else None
    if not init and m == "icon_seamless":
        init = last + timedelta(hours=1) - timedelta(hours=180); how = "inferred: last value + 1 h - 180 h"
    if not init:
        init = ts[0].replace(hour=ts[0].hour - ts[0].hour % 6); how = "unknown: leads from the first hour served"
    print(f"## {m}\nInit {init:%Y-%m-%d %H UTC} ({how}); last value {last:%Y-%m-%d %H} UTC = lead {int((last - init).total_seconds() // 3600)} h; members {len(cols)}.\n")
    idx = {t: i for i, t in enumerate(ts)}
    res = defaultdict(dict)
    for k in (1, 2, 3, 6):
        for o in range(k):
            acc = defaultdict(lambda: [0, 0])
            for i, t in enumerate(ts):
                lead = int((t - init).total_seconds() // 3600)
                if lead < 0 or (lead - o) % k: continue
                w = [idx.get(t + timedelta(hours=q)) for q in range(k)]
                if None in w: continue
                b = (lead // 6) * 6
                for c in cols:
                    v = [c[q] for q in w]
                    if None in v or max(v) < 0.0005: continue
                    acc[b][1] += 1
                    if max(v) - min(v) < 1e-9: acc[b][0] += 1
            for b, (f, n) in acc.items():
                res[b][(k, o)] = (f / n if n else None, n)
    print("| Lead (h from init) | wet windows | inferred step | alignment (lead mod step) | flat share at that step |")
    print("|---|---|---|---|---|")
    for b in sorted(res):
        best = (1, 0, 1.0, 0)
        for (k, o), (sh, n) in res[b].items():
            if sh is not None and sh >= 0.98 and k >= best[0] and n >= 3: best = (k, o, sh, n)
        n1 = res[b].get((1, 0), (None, 0))[1]
        print(f"| {b:03d}–{b + 6:03d} | {n1} | {best[0]} h | {best[1]} | {best[2]:.2f} |" if n1 else f"| {b:03d}–{b + 6:03d} | 0 | — | — | — |")
    print()
