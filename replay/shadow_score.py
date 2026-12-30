"""Score shadow nowcast records (replay.shadow_base for the baseline; data/shadow later) by predictor and lead.

Predictors, from the same records, scored on the replay's own definitions (replay/score.py: MRMS at the block, wet
>= 0.02 in/h, heavy >= 0.20 in/h, a forecast says yes when its chance is >= 50%):
  radar           the extrapolation's member shares
  blend           radar to 60 min, model interval from 90 min, linear between
  model interval  the ensemble's native interval shares (interval-average rate >= measurable / heavy), the same value
                  at every lead inside the interval; independent of radar
  model hourly    the ensemble's hourly member shares (finer, less native; independent of radar)
  hrrr            HRRR's hourly value (deterministic: yes or no), independent of radar
An issue counts for a predictor only when the predictor has a value at every lead (else it is left out, and counted).
Radar unavailable (no frame, stale) is never scored as a dry forecast: those issues have no radar value.

Warning time for an event (arrival of rain; heavy onset = "intensify": under 0.10 to >= 0.20 in/h within 30 min) uses
replay.score.recognition: "stable" = from the earliest issue after which every issue agreed. Issues are keyed by the
radar frame time, so warning counts from the moment the frame was taken. Usable warning subtracts the measured
frame-to-published time of live runs (replay/data/latency.json: median and p90).

    python -m replay.shadow_score parts*.json [--truth replay/data/truth.json] [--latency replay/data/latency.json]
                                  [--md out.md] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime, timedelta
from pathlib import Path

from . import score as S
from .storms import STORMS

PREDICTORS = ("radar", "blend", "model interval", "model hourly", "hrrr")
LEADS = list(range(0, 125, 5))
LAT = Path(__file__).parent / "data" / "latency.json"


def series(rec: dict, pred: str, heavy: float):
    """-> (pw, ph, md) over every lead, or None when the predictor is missing at any lead."""
    pw, ph, md = [], [], []
    ivs = rec.get("intervals") or []
    for lead, rad, iv, ens, hrrr, _nbm, _w, blend in rec["leads"]:
        if pred == "radar":
            v = None if rad is None else (rad[3], rad[4], rad[1])
        elif pred == "blend":
            v = None if blend is None or blend[0] is None or blend[1] is None or blend[2] is None else (blend[1], blend[2], blend[0])
        elif pred == "model interval":
            x = None if iv is None else ivs[iv]
            v = None if x is None or x.get("pWet") is None or x.get("pHeavy") is None else (x["pWet"], x["pHeavy"], x.get("rate") or 0.0)
        elif pred == "model hourly":
            v = None if not ens or ens[1] is None or ens[2] is None else (ens[2], ens[1], ens[0] or 0.0)
        else:
            v = None if hrrr is None else (1.0 if hrrr >= S.WET else 0.0, 1.0 if hrrr >= heavy else 0.0, hrrr)
        if v is None:
            return None
        pw.append(v[0]); ph.append(v[1]); md.append(v[2])
    return pw, ph, md


def issues_for(storm: dict, pred: str) -> tuple[dict, int]:
    out, missing = {}, 0
    for rec in storm["records"].values():
        s = series(rec, pred, rec.get("heavyRate", S.HEAVY))
        if s is None:
            missing += 1
            continue
        r = rec.get("radar") or {}
        m = [bool(r.get("known")), r.get("source", "none"), r.get("confidence", "low"), r.get("speedKmh", 0.0), r.get("towardDeg", 0), r.get("frames", 0)]
        key = rec["frameTime"] if (rec.get("radar") and rec.get("frameTime")) else rec.get("issue", rec["generated"])
        out[datetime.fromisoformat(key).isoformat()] = {"pw": s[0], "ph": s[1], "md": s[2], "m": m}
    return out, missing


def warnings(storms: list[dict], truth: dict, iss_by: dict) -> dict:
    out = {"arrival": [], "intensify": []}
    for s in storms:
        tr = S.truth_series(truth[s["name"]]["mrms"])
        E = S.events(tr)
        for kind in out:
            for T in E[kind]:
                first, stable = S.recognition(iss_by[s["name"]], T, kind, LEADS)
                out[kind].append({"storm": s["name"], "t": T.isoformat(),
                                  "first": None if first is None else (T - first).total_seconds() / 60,
                                  "stable": None if stable is None else (T - stable).total_seconds() / 60})
    return out


def usable(ws: list[dict], lat: dict) -> dict:
    st = [w["stable"] for w in ws if w["stable"] is not None]
    med = lambda xs: None if not xs else round(statistics.median(xs), 1)  # noqa: E731
    lm, l90 = lat["frame_to_published"]["median"], lat["frame_to_published"]["p90"]
    return {"events": len(ws), "warned": len(st), "never": len(ws) - len(st), "median_stable_min": med(st),
            "median_usable_min": med([max(0.0, x - lm) for x in st]), "median_usable_p90_latency_min": med([max(0.0, x - l90) for x in st]),
            "usable_15min_plus": sum(x - lm >= 15 for x in st), "usable_none": sum(x - lm <= 0 for x in st)}


def run(parts: list[dict], truth: dict, lat: dict) -> dict:
    storms = {}
    for p in parts:
        storms.update(p["storms"])
    order = [n for n, *_ in STORMS if n in storms]
    res = {"latency": {k: lat[k] for k in ("runs", "frame_to_generated", "generated_to_published", "frame_to_published")},
           "radar_status": {}, "predictors": {}}
    for n in order:
        cnt = {}
        for r in storms[n]["records"].values():
            cnt[r["radarStatus"]] = cnt.get(r["radarStatus"], 0) + 1
        res["radar_status"][n] = cnt
    for pred in PREDICTORS:
        iss_by, miss = {}, {}
        for n in order:
            iss_by[n], miss[n] = issues_for(storms[n], pred)
        sets = [{"name": n, "role": storms[n]["role"], "issues": iss_by[n]} for n in order]
        all_ = S.score_set(sets, truth, LEADS)
        per = {s["name"]: S.score_set([s], truth, LEADS)["lead"] for s in sets}
        w = warnings(sets, truth, iss_by)
        res["predictors"][pred] = {"issues": {n: len(iss_by[n]) for n in order}, "missing": miss,
                                   "lead": all_["lead"], "by_storm": per,
                                   "warning": {k: usable(v, lat) for k, v in w.items()}, "events": w}
    return res


def md(res: dict) -> str:
    L = ["## Shadow nowcast baseline: ten archived storms", "",
         "Truth: MRMS at the block (replay/score.py definitions). Heavy = 0.20 in/h at an instant; a forecast says "
         "yes at >= 50%. Usable warning subtracts live frame-to-published time "
         f"(median {res['latency']['frame_to_published']['median']} min, p90 {res['latency']['frame_to_published']['p90']} min, "
         f"{res['latency']['runs']} runs).", "", "Radar status by storm: " +
         "; ".join(f"{n}: " + ", ".join(f"{k} {v}" for k, v in c.items()) for n, c in res["radar_status"].items()), ""]
    for kind, title in (("heavy", "Heavy rain by lead (all storms): POD / FAR / Brier"), ("wet", "Rain (wet) by lead: POD / FAR / Brier")):
        L += [f"### {title}", "", "| predictor | " + " | ".join(f"{x} min" for x in S.LEADS) + " |", "|---" * (len(S.LEADS) + 1) + "|"]
        for p, v in res["predictors"].items():
            cells = []
            for x in S.LEADS:
                c = v["lead"][str(x)][kind]
                cells.append("–" if not c["n"] else f"{c['pod'] if c['pod'] is not None else '–'} / {c['far'] if c['far'] is not None else '–'} / {c['brier']}")
            L.append(f"| {p} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["### Warning time (minutes before the event; usable = after live publishing latency)", "",
          "| predictor | event | events | warned | median stable | median usable | usable (p90 latency) | usable ≥15 min | none usable |",
          "|---|---|---|---|---|---|---|---|---|"]
    for p, v in res["predictors"].items():
        for k, u in v["warning"].items():
            L.append(f"| {p} | {'heavy onset' if k == 'intensify' else 'rain arrival'} | {u['events']} | {u['warned']} | {u['median_stable_min']} | "
                     f"{u['median_usable_min']} | {u['median_usable_p90_latency_min']} | {u['usable_15min_plus']} | {u['usable_none']} |")
    L += ["", "### Heavy rain by storm and lead: hits / misses / false (radar · blend · model interval · model hourly · hrrr)", "",
          "| storm | " + " | ".join(f"{x} min" for x in (15, 30, 60, 90, 120)) + " |", "|---" * 6 + "|"]
    for n in res["radar_status"]:
        cells = []
        for x in (15, 30, 60, 90, 120):
            parts = []
            for p in PREDICTORS:
                c = res["predictors"][p]["by_storm"].get(n, {}).get(str(x), {}).get("heavy", {})
                parts.append("–" if not c.get("n") else f"{c['hits']}/{c['misses']}/{c['false']}")
            cells.append(" · ".join(parts))
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    L += ["", "Issues left out per predictor (value missing at some lead): " +
          "; ".join(f"{p}: {sum(v['missing'].values())}" for p, v in res["predictors"].items()), ""]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--truth", default=str(S.TRUTH))
    ap.add_argument("--latency", default=str(LAT))
    ap.add_argument("--md", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    parts = [json.loads(Path(p).read_text()) for p in a.parts]
    res = run(parts, json.loads(Path(a.truth).read_text())["storms"], json.loads(Path(a.latency).read_text()))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=str))
    text = md(res)
    if a.md:
        Path(a.md).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
