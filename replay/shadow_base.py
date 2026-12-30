"""Baseline for the shadow nowcast (plan step 4): the ten archived storms through `rainwatch.shadow.record`, the same
code the live shadow step runs, one 5-minute frame at a time.

Each issue sees only what production would have had: the newest frames at or before it (as replay.gate), the steering
wind for its hour, and the newest archived full-run forecast issued at or before it (data/forecasts: one snapshot per
clock hour, so the model can be up to an hour staler than live, where full runs come every ~15-20 min).

Model inputs from the archive, independent of radar:
  native intervals   Dec 1 onward (calc 0.29): the ensemble's own intervals with pRate shares; the interval median
                     rate is medianIn / hours. Not archived before Dec 1, so Nov storms have no native-interval model.
  hourly ensemble    all storms: the archived ens figure [median, share of member hours >= heavy, >= measurable]
  hrrr, nbm          archived hourly values (first ~12 h of each record)

    python -m replay.shadow_base --storm "Dec 26" --forecasts f11.jsonl f12.jsonl --out shadow_dec26.json
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path

from rainwatch import shadow
from rainwatch.config import Config
from rainwatch.model import hour_floor

from . import cache
from .storms import by_name, t_of


def model_from_archive(fc: dict, cfg) -> dict:
    ivs = [{"start": v["start"], "end": v["end"], "hours": v["hours"], "members": v.get("members"),
            "pWet": (v.get("pRate") or {}).get(f"{cfg.any_in:.2f}"), "pHeavy": (v.get("pRate") or {}).get(f"{cfg.heavy_in:.2f}"),
            "rate": round(v["medianIn"] / v["hours"], 3) if v.get("medianIn") is not None else None,
            "pMeasurable": v.get("pMeasurable")} for v in fc.get("intervals") or []]
    hrs = {}
    for k, e in fc["hours"].items():
        h = {}
        if isinstance(e.get("ens"), dict):
            x = e["ens"]
            h["ens"] = [x.get("v"), x.get("p"), x.get("pa")]
        for d in ("hrrr", "nbm"):
            if isinstance(e.get(d), dict) and e[d].get("v") is not None:
                h[d] = e[d]["v"]
        if h:
            hrs[datetime.fromisoformat(k).isoformat()] = h
    return {"generated": fc["issued"], "intervals": ivs, "hours": hrs}


def run_storm(name: str, forecasts: list[dict], cache_dir: str = str(cache.CACHE)) -> dict:
    cfg = Config()
    frames, steer = cache.load(name, Path(cache_dir))
    _, a, b, role = by_name(name)
    fcs = sorted(forecasts, key=lambda f: f["issued"])
    issued = [datetime.fromisoformat(f["issued"]) for f in fcs]
    times = sorted(frames)
    out = {}
    t, end = t_of(a), t_of(b)
    while t <= end:
        win = [frames[x] for x in times if t - timedelta(minutes=cfg.radar_span_min) <= x <= t][-cfg.radar_frames:]
        k = max((i for i, x in enumerate(issued) if x <= t), default=None)
        model = model_from_archive(fcs[k], cfg) if k is not None and t - issued[k] <= shadow.MODEL_MAX_AGE else None
        rec = shadow.record(win, cfg, t, model, steer.get(hour_floor(t)))
        rec["issue"] = t.isoformat()
        out[t.isoformat()] = rec
        t += timedelta(minutes=5)
    return {"name": name, "role": role, "frames": len(frames), "records": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storm", required=True)
    ap.add_argument("--forecasts", nargs="+", required=True)
    ap.add_argument("--cache", default=str(cache.CACHE))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _, sa, sb, _ = by_name(a.storm)
    lo, hi = t_of(sa) - timedelta(hours=4), t_of(sb)
    fcs = [json.loads(x) for f in a.forecasts for x in open(f) if x.strip()]
    fcs = [f for f in fcs if lo <= datetime.fromisoformat(f["issued"]) <= hi]
    res = run_storm(a.storm, fcs, a.cache)
    Path(a.out).write_text(json.dumps({"storms": {a.storm: res}}, separators=(",", ":")))
    n = len(res["records"])
    st = {}
    for r in res["records"].values():
        st[r["radarStatus"]] = st.get(r["radarStatus"], 0) + 1
    print(f"{a.storm}: {n} issues, radar {st}, with model {sum(r['modelRun'] is not None for r in res['records'].values())}")


if __name__ == "__main__":
    main()
