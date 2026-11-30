"""Read-only diagnostic for native_resolution: raw member values and the engine's own _native check, for the
engine's fetch (ENS_DAYS) and a 10-day fetch."""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch.config import Config  # noqa: E402
from rainwatch.net import get_json, session  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402
from rainwatch import provenance  # noqa: E402

cfg = Config.load("config.toml"); s = session(cfg.contact)
for m in cfg.ensemble_models:
    for days in (openmeteo.ENS_DAYS, 10):
        j = get_json(s, openmeteo.ENS, **openmeteo._params(cfg.lat, cfg.lon, m, days=days))
        h = j["hourly"]; ts = [datetime.fromtimestamp(t, timezone.utc) for t in h["time"]]
        cols = {k: v for k, v in h.items() if k.startswith("precipitation")}
        step, t0, _ = provenance._native(ts, cols, m.split("_")[0] in ("gfs", "ecmwf"))
        # first wet triple of the control member, and where triples stop being flat (any member)
        firstbad = None
        for i in range(len(ts) - 2):
            if ts[i].hour % 3: continue
            for c in cols.values():
                tri = c[i:i + 3]
                if None in tri: continue
                if max(tri) - min(tri) > 1e-9: firstbad = (ts[i], tri); break
            if firstbad: break
        print(f"{m} days={days}: engine _native step={step}; hours={len(ts)}; first non-flat triple: {firstbad}")
        k = next(iter(cols)); wet = [(ts[i].strftime('%m-%d %H'), cols[k][i]) for i in range(len(ts)) if cols[k][i]][:9]
        print("   control wet hours:", wet)
