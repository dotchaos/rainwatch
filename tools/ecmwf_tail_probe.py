"""Read-only: the ECMWF ensemble coverage discrepancy (PR #54). What Open-Meteo reports about the ECMWF IFS 0.25°
ensemble run, and where the served series ends, compared with ECMWF's documented horizon for that run
(00/12 UTC: 360 h; 06/18 UTC: 144 h).

    python tools/ecmwf_tail_probe.py > ecmwf_tail_probe.md
"""
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rainwatch.config import Config  # noqa: E402
from rainwatch.net import get_json, session  # noqa: E402

ENS = "https://ensemble-api.open-meteo.com/v1/ensemble"
META = "https://ensemble-api.open-meteo.com/data/ecmwf_ifs025_ensemble/static/meta.json"


def main():
    cfg = Config.load()
    s = session(cfg.contact)
    now = datetime.now(UTC)
    meta = get_json(s, META)
    print(f"# ECMWF ensemble tail probe, {now:%Y-%m-%d %H:%M} UTC\n")
    print("## Open-Meteo metadata (ecmwf_ifs025_ensemble), as served\n\n```\n" + json.dumps(meta, indent=1) + "\n```\n")
    init = datetime.fromtimestamp(int(meta["last_run_initialisation_time"]), UTC)
    doc_h = 360 if init.hour in (0, 12) else 144
    h = get_json(s, ENS, latitude=cfg.lat, longitude=cfg.lon, hourly="precipitation", models="ecmwf_ifs025",
                 precipitation_unit="inch", timeformat="unixtime", timezone="GMT", forecast_days=16)["hourly"]
    times = [datetime.fromtimestamp(t, UTC) - timedelta(hours=1) for t in h["time"]]
    cols = [k for k in h if k.startswith("precipitation")]
    have = [t for i, t in enumerate(times) if all(h[c][i] is not None for c in cols)]
    any_ = [t for i, t in enumerate(times) if any(h[c][i] is not None for c in cols)]
    end = max(have) + timedelta(hours=1)
    doc_end = init + timedelta(hours=doc_h)
    print("## Served series\n")
    print(f"- Reported run: {init:%Y-%m-%d %H} UTC; ECMWF documented horizon for that run: {doc_h} h, to {doc_end:%Y-%m-%d %H} UTC")
    print(f"- Served values (all {len(cols)} members) end: {end:%Y-%m-%d %H} UTC = run + {int((end - init).total_seconds() // 3600)} h; any member: "
          f"{max(any_) + timedelta(hours=1):%Y-%m-%d %H} UTC")
    tail = [t for t in have if t >= doc_end]
    print(f"- Hours served beyond the documented horizon: {len(tail)}")
    if tail:
        # step structure of the tail (flat runs of equal values per member): consistent with 6-hourly steps?
        idx = {t: i for i, t in enumerate(times)}
        flat6 = all(len({round(h[c][idx[t0 + timedelta(hours=k)]], 6) for k in range(6)}) == 1
                    for c in cols for t0 in tail if t0.hour % 6 == 0 and all(t0 + timedelta(hours=k) in idx for k in range(6)))
        print(f"- Tail values flat within 6-hour UTC steps (all members): {flat6}")
        print(f"- Tail runs from {min(tail):%Y-%m-%d %H} UTC to {max(tail) + timedelta(hours=1):%Y-%m-%d %H} UTC "
              f"({(max(tail) - min(tail)).total_seconds() / 3600 + 1:.0f} h)")
    print("\nThe Ensemble API has no run parameter, so the run behind the tail cannot be requested or confirmed.")


if __name__ == "__main__":
    main()
