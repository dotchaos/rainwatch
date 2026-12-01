"""Native precipitation resolution and the common intervals the ensemble is pooled over (Nov 30, native-resolution
correction; decisions in card/DECISIONS.md, "Native-resolution correction").

Each ensemble reports precipitation at its own native step. Open-Meteo serves every model hourly, spreading a 3- or
6-hour amount evenly over its hours, so one pooled hour can mix a genuine hourly value (ICON's first day) with a
third of a 3-hour amount (ECMWF, GFS). The engine therefore pools members over common intervals instead of hours.

Schedules (fixed, source-specific; never inferred from the values of an individual run). Leads are hours from the
model's run (initialisation) time; every run starts at 00, 06, 12 or 18 UTC, so all steps fall on the same UTC hours.
  ECMWF ensemble   3-hourly to 144 h, then 6-hourly                     verified: ECMWF documentation and the data
  GFS ensemble     3-hourly to 240 h                                    confirmed in the data to 216 h; the
                                                                        documentation is indirect (NOAA file lead
                                                                        times; the 3-hourly statement is third-party)
  ICON ensemble    hourly, then 6-hourly (00/06/12/18 UTC) from 30 h    6-hourly verified (DWD documentation and the
                                                                        data); the 30 h switch is an assumption: the
                                                                        actual switch lies between 30 and 48 h, and
                                                                        30 h is the earliest (coarser sooner)
Run times: Open-Meteo metadata (ECMWF, GFS); ICON's metadata is stale, so its run time is the end of its run minus
180 h. Where a run time is unknown, the oldest plausible run (now - FALLBACK_AGE_H) is assumed: switches to a coarser
step then come as early as they could, never later.

Common intervals: an hour is a boundary when it is a native boundary of every model with data there. A member's
total over an interval is the sum of its native amounts (Open-Meteo's spread hours add back up exactly); no native
amount is ever split and none is counted twice. Per interval:
  occurrence    P(total >= measurable): measurable rain at some time in the interval. Sets the class.
  average rate  P(total / hours >= r): the interval's average rate. Sets intensity and the Rain boots test. Never a
                peak hourly rate.
  amounts       median and 10th-90th percentile of the members' totals over the whole interval.
  coverage      only members of models that cover the whole interval; a missing member is never counted as dry.
                Contributing models and member counts are recorded; fewer models than configured is reduced coverage,
                not missing data. No contributing model: the interval is unknown.
An interval's probability belongs to the interval: hours refer to it and never carry it as an hourly probability.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np

FALLBACK_AGE_H = 18          # oldest plausible run age when a run time is unknown (Open-Meteo updates each model
                             # at least every 12 h; 18 h allows for a late run)
ICON_RUN_HOURS = 180         # DWD ICON-EPS 00/12 UTC runs (used to date the run from its end)

# family -> segments [(from lead h, step h)], evidence status, note
SCHEDULES = {
    "ecmwf": {"segments": [(0, 3), (144, 6)], "status": "verified",
              "note": "ECMWF: 0-144 h by 3, 150-360 h by 6 (00/12 UTC runs); 06/18 UTC runs end at 144 h"},
    "gfs": {"segments": [(0, 3), (240, 6)], "status": "empirical",
            "note": "3-hourly confirmed in the data to 216 h; documentary support indirect"},
    "icon": {"segments": [(0, 1), (30, 6)], "status": "assumed-switch",
             "note": "6-hourly from 30 h assumed (actual switch 30-48 h); 6-hourly product documented by DWD"},
}
LABELS = {"ecmwf": "ECMWF", "gfs": "GFS", "icon": "ICON"}

# Documented run lengths by run hour (UTC), where a model's runs differ (PR #54). ECMWF's 06/18 UTC ensemble runs end at
# 144 h (ECMWF open data: "For times 06z & 18z: 0 to 144 by 3"). Open-Meteo's Ensemble API serves ECMWF values past that
# end (Dec 1 probe, tools/ecmwf_tail_probe.py: a 06 UTC run reported, values to 06 UTC + 354 h, ending exactly where the
# 00 UTC run's 360 h would; the metadata's data_end_time is the 06 UTC run's end). No documented run-combination
# mechanism covers the Ensemble API and it has no run parameter, so the tail's provenance is unresolved: it is not pooled.
RUN_HOURS = {"ecmwf": {0: 360, 6: 144, 12: 360, 18: 144}}


def documented_end(part, now: datetime) -> datetime | None:
    """The end of the run the series reports, by its documented length; None when the model's runs don't differ.
    With an unknown run time, the oldest plausible run is assumed, and its length if it were a short run."""
    f = family(part.key)
    if f not in RUN_HOURS:
        return None
    init = init_of(part, now)
    h = RUN_HOURS[f].get(init.hour, 144) if getattr(part, "init", None) is not None else min(RUN_HOURS[f].values())
    return init + timedelta(hours=h)


def trim_to_run(part, now: datetime) -> None:
    """Drop hours past the reported run's documented end from the members the engine pools (the series' as-served
    values stay in `raw` for the archive). The hours become uncovered for that model: intervals and days it no longer
    covers are pooled from the other models (reduced coverage), never read as dry or missing."""
    end = documented_end(part, now)
    if end is None:
        return
    cut = [t for t in part.members if t >= end]
    for t in cut:
        part.members.pop(t, None)
        part.values.pop(t, None)
    part.trimmed = {"after": end.isoformat(), "hours": len(cut),
                    "reason": "past the reported run's documented end; provenance of later values unresolved"} if cut else None


def family(key: str) -> str | None:
    f = key.removeprefix("ens:").split("_")[0]
    return f if f in SCHEDULES else None


def model_name(key: str) -> str:
    f = family(key)
    return LABELS.get(f, key.removeprefix("ens:")) if f else key.removeprefix("ens:")


def init_of(part, now: datetime) -> datetime:
    """The run time used for the schedule: the series' own (`init`), else the oldest plausible run."""
    t = getattr(part, "init", None)
    if t is not None:
        return t
    old = now - timedelta(hours=FALLBACK_AGE_H)
    return old.replace(hour=old.hour - old.hour % 6, minute=0, second=0, microsecond=0)


def step_at(part, t: datetime, now: datetime) -> tuple[datetime, int]:
    """(start, length in hours) of the native step of `part` that contains hour `t`."""
    f = family(part.key)
    if f is None:                       # a model without a schedule: as served (hourly), never assumed coarser
        return t, 1
    init = init_of(part, now)
    lead = int((t - init).total_seconds() // 3600)
    seg0, step = SCHEDULES[f]["segments"][0]
    for a, s in SCHEDULES[f]["segments"]:
        if lead >= a:
            seg0, step = a, s
    if step == 1:
        return t, 1
    if lead < 0:                        # before the run: aligned on the UTC clock like the rest of the run
        return t.replace(hour=t.hour - t.hour % step), step
    k = (lead - seg0) % step
    return t - timedelta(hours=k), step


def is_boundary(part, t: datetime, now: datetime) -> bool:
    return step_at(part, t, now)[0] == t


def _has(part, t: datetime) -> bool:
    return bool(part.members.get(t))


def boundaries(parts: list, a: datetime, b: datetime, now: datetime) -> list[datetime]:
    """Common boundaries from the last one at or before `a` to the first at or after `b`."""
    def common(t):
        on = [p for p in parts if _has(p, t) or _has(p, t - timedelta(hours=1))]
        return all(is_boundary(p, t, now) for p in on)
    start = a
    for _ in range(12):
        if common(start):
            break
        start -= timedelta(hours=1)
    out, t = [start], start + timedelta(hours=1)
    while out[-1] < b:
        if common(t):
            out.append(t)
        t += timedelta(hours=1)
    return out


def member_totals(part, a: datetime, b: datetime) -> np.ndarray | None:
    """Each member's total over [a, b), or None when the model does not cover every hour of it."""
    hrs = [a + timedelta(hours=k) for k in range(int((b - a).total_seconds() // 3600))]
    cols = [part.members.get(t) for t in hrs]
    if not hrs or not all(cols) or len({len(c) for c in cols}) != 1:
        return None
    return np.sum(np.array(cols, dtype=float), axis=0)


def intervals(parts: list, hrs: list[datetime], cfg, now: datetime, rates=()) -> list[dict]:
    """The common intervals covering `hrs`, with their statistics (module notes). `_X` keeps each contributing
    model's member totals for window statistics (never serialised)."""
    if not parts or not hrs:
        return []
    configured = {p.key: max((len(v) for v in p.members.values()), default=0) for p in parts}
    out = []
    bs = boundaries(parts, hrs[0], hrs[-1] + timedelta(hours=1), now)
    for a, b in zip(bs, bs[1:]):
        d = int((b - a).total_seconds() // 3600)
        X = {}
        for p in parts:
            x = member_totals(p, a, b)
            if x is not None:
                X[p.key] = x
        allx = np.concatenate(list(X.values())) if X else np.zeros(0)
        iv = {"start": a, "end": b, "hours": d,
              "models": {model_name(k): int(len(v)) for k, v in X.items()},
              "members": int(allx.size), "configuredMembers": int(sum(configured.values())),
              "configuredModels": len(parts), "reducedCoverage": 0 < len(X) < len(parts),
              "steps": {model_name(p.key): step_at(p, a, now)[1] for p in parts if p.key in X},
              "_X": X}
        if allx.size:
            iv.update({"pMeasurable": float((allx >= cfg.any_in).mean()),
                       "pRate": {f"{r:.2f}": float((allx / d >= r).mean()) for r in sorted({cfg.any_in, cfg.heavy_in, *rates})},
                       "medianIn": float(np.median(allx)), "p10In": float(np.percentile(allx, 10)),
                       "p90In": float(np.percentile(allx, 90)),
                       "rate": [float(np.percentile(allx / d, q)) for q in (25, 50, 75)]})
        out.append(iv)
    return out


def public(v: dict) -> dict:
    """The interval as written out: no member arrays, times as ISO strings, rounded figures."""
    out = {k: v[k] for k in v if k != "_X"}
    out["start"], out["end"] = v["start"].isoformat(), v["end"].isoformat()
    for k in ("pMeasurable", "medianIn", "p10In", "p90In"):
        if k in out:
            out[k] = round(out[k], 3)
    if "pRate" in out:
        out["pRate"] = {k: round(x, 3) for k, x in out["pRate"].items()}
    if "rate" in out:
        out["rate"] = [round(x, 3) for x in out["rate"]]
    return out


def index(ivs: list[dict]) -> dict[datetime, int]:
    """Hour -> interval index."""
    out = {}
    for i, v in enumerate(ivs):
        t = v["start"]
        while t < v["end"]:
            out[t] = i
            t += timedelta(hours=1)
    return out


def union_share(ivs: list[dict], sel: list[int], thresh: float, rate: bool = False) -> tuple[float | None, int, str]:
    """Share of members with measurable rain (or an average rate >= thresh) in at least one of the selected intervals.
    Members count only when their model covers every selected interval (one consistent run each). When no model
    covers them all, the largest single-interval share is used instead and the basis says so."""
    if not sel:
        return 0.0, 0, "none"
    keys = set.intersection(*[set(ivs[i]["_X"]) for i in sel])
    if keys:
        hit = []
        for k in keys:
            m = np.vstack([ivs[i]["_X"][k] / (ivs[i]["hours"] if rate else 1) for i in sel])
            hit.append((m >= thresh).any(axis=0))
        h = np.concatenate(hit)
        return float(h.mean()), int(h.size), "members"
    vals = [ivs[i]["pRate"].get(f"{thresh:.2f}") if rate else ivs[i].get("pMeasurable") for i in sel]
    vals = [v for v in vals if v is not None]
    return (max(vals) if vals else None), 0, "largest interval"


def crossing(parts: list, a: datetime, b: datetime, now: datetime, kinds: tuple[str, str] = ("midnight", "midnight")) -> list[dict]:
    """Native steps that straddle `a` or `b` (a calendar day's midnights; for today, `a` may be now), per model, with
    the share of each that falls inside [a, b). `kinds` names each edge ("midnight", "now"; None: not an edge). Day totals give such a step that share of its amount (proportional allocation, a documented
    approximation for calendar-day totals only; never used for timing)."""
    out = []
    for p in parts:
        seen = set()
        for edge, kind in zip((a, b), kinds):
            if kind is None:
                continue
            s0, d = step_at(p, edge, now)
            if s0 == edge or (p.key, s0) in seen or d == 1:
                continue
            seen.add((p.key, s0))
            inside = sum(1 for k in range(d) if a <= s0 + timedelta(hours=k) < b)
            out.append({"model": model_name(p.key), "start": s0.isoformat(), "hours": d, "shareInDay": round(inside / d, 3),
                        "edge": kind})
    return out


def schedule_notes(parts: list, now: datetime) -> list[dict]:
    """What the schedule rests on, per model (evidence)."""
    out = []
    for p in parts:
        f = family(p.key)
        if not f:
            out.append({"model": model_name(p.key), "status": "no schedule: as served (hourly)"})
            continue
        out.append({"model": model_name(p.key), "segments": SCHEDULES[f]["segments"], "status": SCHEDULES[f]["status"],
                    "note": SCHEDULES[f]["note"], "run": init_of(p, now).isoformat(),
                    "runBasis": getattr(p, "init_basis", None) or f"unknown: oldest plausible run ({FALLBACK_AGE_H} h)",
                    **({"usedUntil": p.trimmed["after"], "excludedHours": p.trimmed["hours"], "excludedReason": p.trimmed["reason"]}
                       if getattr(p, "trimmed", None) else {})})
    return out
