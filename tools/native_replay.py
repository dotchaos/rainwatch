"""Read-only: rebuild cards from archived ensemble runs, for before/after comparisons (native-resolution correction).

    python tools/native_replay.py RUNS_JSONL FORECASTS_JSONL OUT_DIR ISSUED [ISSUED ...]
    HRRR_JSONL=data/hrrr/2026-12.jsonl python tools/native_replay.py ...      (adds the archived HRRR runs)

For each forecast issued at ISSUED (a prefix of its `issued` time, e.g. 2026-11-30T20:08), the three ensemble runs it
referenced (data/runs, by sha) are rebuilt as the engine received them (provenance.expand: 3-hour records spread
evenly, exactly as Open-Meteo served them), then engine.build and card.build run with the engine version on
PYTHONPATH. The ensemble is replayed exactly; the radar nowcast's hours are rebuilt from the forecast record (its
stored median and chances of measurable and heavy rain, as 100 equivalent samples), so radar-led hours lead as they
did; NWS and gauges are left out (the same for both versions, so the comparison isolates the
ensemble pooling). Deterministic models (signal audit, Dec 29): with HRRR_JSONL set (data/hrrr), the latest HRRR run
fetched by the forecast's time is passed in full, as production passes it to the engine and the card's peak check;
NBM and ECMWF come from the forecast record's own hourly values, which cover its first hours only. Temperature and sky are neutral placeholders (rain only).
Run times are not archived: each model's is taken as the latest 00/12 UTC run at least 6 hours before the forecast
(a replay assumption; the Nov 30 12 UTC runs are confirmed by tools/native_resolution3.py).
Writes OUT_DIR/<issued>.json (the card) and OUT_DIR/<issued>.engine.json (rows and days). Changes nothing.
"""
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path.cwd()))
from rainwatch import card, engine, provenance, totals  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import UTC, Series  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402
from rainwatch.sources.conditions import Conditions  # noqa: E402


def series(rec: dict, init: datetime) -> Series:
    times, cols = provenance.expand(rec)
    members = {}
    for i, t in enumerate(times):
        v = [cols[c][i] for c in cols if i < len(cols[c]) and cols[c][i] is not None]
        if v:
            members[t] = v
    m = rec["model"]
    ser = Series(key=f"ens:{m}", label=f"{m} ensemble ({len(cols)} members)", issued=None,
                 values={t: sorted(v)[len(v) // 2] for t, v in members.items()}, members=members,
                 smoothed=m.split("_")[0] in ("gfs", "ecmwf"))
    ser.init, ser.init_basis = init, "replay assumption: latest 00/12 UTC run at least 6 h before the forecast"
    return ser


def radar_nowcast(fc: dict, cfg):
    """The radar-led hours of a forecast record, as a nowcast the engine can read (samples matching the stored chances)."""
    members, values = {}, {}
    for t, h in fc["hours"].items():
        r, rw = h.get("radar"), h.get("rainwatch") or {}
        if not r or rw.get("src") != "radar":
            continue
        n_h, n_a = round((r.get("p") or 0) * 100), round((r.get("pa") or 0) * 100)
        members[datetime.fromisoformat(t)] = [cfg.heavy_in] * n_h + [cfg.any_in] * max(0, n_a - n_h) + [0.0] * (100 - max(n_a, n_h))
        values[datetime.fromisoformat(t)] = r.get("v") or 0.0
    if not members:
        return None
    ser = Series(key="radar", label="Radar nowcast", issued=None, values=values, members=members)
    motion = SimpleNamespace(confidence="high", describe=lambda: "replayed radar hours")
    return SimpleNamespace(series=ser, basis={}, motion=motion, dbz_now=None, frames=[], status="replayed")


def main():
    runs = {}
    for line in open(sys.argv[1]):
        r = json.loads(line)
        runs[r["sha"]] = r
    fcs = [json.loads(x) for x in open(sys.argv[2])]
    hrrr = [json.loads(x) for x in open(os.environ["HRRR_JSONL"])] if os.environ.get("HRRR_JSONL") else []
    out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    cfg = Config.load("config.toml")
    tz = ZoneInfo(cfg.tz)
    for key in sys.argv[4:]:
        fc = next(f for f in fcs if f["issued"].startswith(key))
        now = datetime.fromisoformat(fc["issued"])
        x = now - timedelta(hours=6)
        init = x.replace(hour=x.hour - x.hour % 12, minute=0, second=0, microsecond=0)
        parts = [series(runs[v["sha"]], init) for v in fc["prov"]["ensembles"].values()]
        ens = openmeteo.pooled(parts)
        h0 = now.replace(minute=0, second=0, microsecond=0)
        cond = Conditions(hourly={h0 + timedelta(hours=i): {"temp": 55.0, "code": 3, "day": True} for i in range(-24, 200)},
                          daily={(now.astimezone(tz).date() + timedelta(days=k)).isoformat(): {"hi": 60.0, "lo": 50.0, "code": 3}
                                 for k in range(7)}, tz=cfg.tz)
        nc = radar_nowcast(fc, cfg)
        # the deterministic models the live run had (HRRR, NBM, ECMWF), from the archived hourly values: production
        # passes them to the engine and to the card's peak check, so the replay does too (signal audit, Dec 29)
        det = []
        hr = [r for r in hrrr if datetime.fromisoformat(r["fetched"]) <= now]
        if hr:
            r = max(hr, key=lambda r: r["fetched"])
            det.append(Series(key="hrrr", label="HRRR", issued=datetime.fromisoformat(r["run"]),
                              values={datetime.fromisoformat(k): float(v) for k, v in r["values"].items() if v is not None}))
        for dk, label in (("hrrr", "HRRR"), ("nbm", "NBM"), ("ecmwf", "ECMWF")):
            if hr and dk == "hrrr":
                continue
            vals = {datetime.fromisoformat(k): float(h[dk]["v"]) for k, h in fc["hours"].items()
                    if isinstance(h.get(dk), dict) and h[dk].get("v") is not None}
            if vals:
                det.append(Series(key=dk, label=label, issued=None, values=vals))
        rep = engine.build(cfg, now, None, ens, parts, det, nc, [], [])
        rad = nc.series if nc else None
        c = card.build(rep, cond, cfg, now, ens, used=["Open-Meteo models", "radar"],
                       total_of=lambda hs: totals.window(parts, rad, hs), parts=parts, det=det, radar=rad)
        stamp = key.replace(":", "")
        (out / f"{stamp}.json").write_text(json.dumps(c))
        (out / f"{stamp}.engine.json").write_text(json.dumps({
            "rows": [{k: r.get(k) for k in ("t", "primary", "p_any", "p_heavy", "mid", "iv")} for r in rep["rows"] + rep.get("strip_rows", [])],
            "days": [{k: d.get(k) for k in ("date", "complete", "total", "allocation")} for d in rep.get("strip_days") or rep["days"]],
            "intervals": rep.get("intervals")}, default=str))
        print(f"{key}: {c['hazard']}, {len(c['rainSignals']['hours'])} hours")


if __name__ == "__main__":
    main()
