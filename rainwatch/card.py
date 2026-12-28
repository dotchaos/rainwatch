"""Build the live card (same contract as the weather-system scenario fixtures) from the forecast.

Accepted rules (John, Nov 14 2026):
* Rain levels use the wetter end of the model runs, because models run low in SF (storm replay):
    Rain jacket = measurable rain likely (>= half of runs)
    Rain boots  = an hour at the .20" threshold is plausible (>= 20% of runs, or drains-falling-behind plausible)
    Sandbags    = the driveway level from the 4 past floods is plausible (>= 10% of runs); only with a flood site
* Every interval's timing is 'unknown' (dashed) until calibrated forecast skill exists.
* Heat levels: Hot >= 80F, Very hot >= 90F, Extreme >= 100F (simple start; NWS HeatRisk later).
Only forecast data and advice without times go into the card; all times and windows are derived by the app.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
from zoneinfo import ZoneInfo

from . import intervals, native, shading
from .sources.conditions import PRECIP_ICONS, Conditions, describe, precip_type
from .sources.nws import radar_loop_url

HORIZON = 72
RAIN_ANY_P, RAIN_BOOTS_P, SANDBAGS_P = 0.5, 0.20, 0.10
HEAT_F = (80, 90, 100)
# v0.19: the top rung says nothing about intensity beyond heavy (it is a local flood level, not a rain type)
RAIN_WORDS = {1: ("rain", "Rain"), 2: ("heavy-rain", "Heavy rain"), 3: ("heavy-rain", "Heavy rain")}
# Share of model runs at or above which heavy rain is worded as expected rather than possible (v0.19). Runs are not
# independent, calibrated probabilities: this is a wording convention, not a 50% chance. Same value as the card's LIKELY_P.
LIKELY_P = 0.5
TYPE_WORDS = {"snow": "Snow", "freezing-rain": "Freezing rain", "hail": "Hail"}
HOURLY_N = 24    # the Next hours row: consecutive hours from the current one
HOURLY_EXT = True   # v0.26: ...extended through the five-day rows' hours, with rain amounts (rainwatch/intervals.py)
# Five-day rows (v0.13). Rain intensity is a separate scale from the gear rungs: light < 0.10"/h, moderate < the
# config's heavy hour (0.20"), heavy above. Breakpoints provisional (John, Nov 15 2026). Shading: hybrid B, a
# controlled trial (John, Nov 15 2026): the engine decides which hours are wet; how hard each is comes from the
# probability-matched values of the runs over its wet stretch (rainwatch/shading.py), never lighter than light.
STRIP_DAYS = 8      # daily rows: today (hidden on the card) and seven future local days (was 5)
NEXT_RAIN_DAYS = STRIP_DAYS  # Next rain searches through the last visible day: the same endpoint as Looking ahead
# Rainfall reconciliation (v0.16). Event totals take each event's own share of the runs' rain: its wet hours plus
# the forecast-dry hours around it, up to halfway to the neighbouring event or the local day boundary, never into
# missing data. The strip is shaded within each local day (not across a multi-day event), still scaled to the
# runs' rain in the forecast's wet hours, so the intensity scale itself is unchanged. RECONCILE=False gives v0.15.
RECONCILE = True


def catchment(a: int, b: int, spans: list[tuple[int, int]], hours: list, tz, known: list[bool]) -> tuple[int, int]:
    """Hours [L, R) whose rain belongs to the event [a, b): out to halfway to the neighbouring events, never past the
    local day boundaries on either side of the event, never into hours without data."""
    day = [t.astimezone(tz).date() for t in hours]
    lo = next(i for i in range(a, -1, -1) if i == 0 or day[i - 1] != day[a])            # start of a's local day
    hi = next(i for i in range(b, len(hours) + 1) if i == len(hours) or day[i] != day[b - 1])   # end of last day
    prev = max((e for s, e in spans if e <= a), default=None)
    nxt = min((s for s, e in spans if s >= b), default=None)
    if prev is not None:
        lo = max(lo, prev + (a - prev) // 2)
    if nxt is not None:
        hi = min(hi, b + (nxt - b) // 2)
    L, R = a, b
    while L > lo and known[L - 1]:
        L -= 1
    while R < hi and known[R]:
        R += 1
    return L, R


def wet_icon(level: int, code: int | None) -> tuple[str, str]:
    """A forecast wet hour: the rain pipeline decides *that* it is wet; the sky model only its type."""
    t = precip_type(code)
    return (t, TYPE_WORDS[t]) if t else RAIN_WORDS[level]
HEAT_WORDS = {1: "Hot", 2: "Very hot", 3: "Extreme heat"}
# Dry breaks (accepted Nov 15 2026): only a *forecast-dry* stretch splits rain. An hour is forecast dry when at
# least 80% of runs are dry and the typical amount is below measurable; in-between hours are "uncertain" and never
# create a break. A meaningful break is MIN_BREAK_H+ consecutive forecast-dry hours.
DRY_P, MIN_BREAK_H = 0.2, 2
# Steady vs on-and-off from the runs themselves: a rain period is intermittent when at least half of the runs
# that rain in it show their own dry break (MIN_BREAK_H+ dry hours between wet hours) inside the period.
BREAK_SHARE = 0.5


def rain_level(row: dict, cfg) -> int:
    if row.get("missing"):
        return 0
    lv = row.get("levels") or {}
    if cfg.flood_site and lv.get("driveway", 0) >= SANDBAGS_P:
        return 3
    if (row.get("p_heavy") or 0) >= RAIN_BOOTS_P or lv.get("behind", 0) >= RAIN_BOOTS_P:
        return 2
    if (row.get("p_any") or 0) >= RAIN_ANY_P:
        return 1
    return 0


def heat_level(temp: float | None) -> int:
    if temp is None:
        return 0
    return 3 if temp >= HEAT_F[2] else 2 if temp >= HEAT_F[1] else 1 if temp >= HEAT_F[0] else 0


def hour_class(row: dict | None) -> str:
    """'wet', 'dry' (forecast dry), 'uncertain', or 'unknown' (no forecast for this hour at all)."""
    if not row or row.get("missing"):
        return "unknown"
    pa = row.get("p_any") or 0
    if pa >= RAIN_ANY_P:
        return "wet"
    if pa <= DRY_P and (row.get("mid") or 0) < 0.01:
        return "dry"
    return "uncertain"


SIGNAL_KEYS = ("radar", "ensemble")    # probabilistic signals that may classify an hour (NWS PoP and single runs: evidence only)


def signal_state(row: dict | None, echo_now: bool, cfg, occurrence: bool = False) -> tuple[str, list[str]]:
    """Near-term rain state of one hour (v0.27), from each probabilistic signal on its own. Thresholds are the
    existing ones: any_in (measurable), RAIN_ANY_P (wet) and DRY_P (dry), as in rain_level and hour_class.
      measurable  the primary source says wet (unchanged: the same test that sets gear)
      possible    any available signal is not dry, or (current hour) radar shows rain over the point now
      dry         every available signal is dry
      unknown     no row, or no probabilistic signal covers the hour (a missing source is never read as zero)
    Two readings of the ensemble (calc 0.29, Nov 30): by default its interval average rate (p, mid: the hourly state,
    the same statistic as before at native resolution); with `occurrence`, the interval's chance of measurable rain at
    some time in it (p_occ, mid_total: the state of the period, for Next rain and the daily descriptions). Radar and
    NWS hours read the same either way."""
    if not row or row.get("missing"):
        return "unknown", []
    sig = {k: v for k, v in (row.get("sig") or {}).items() if k in SIGNAL_KEYS}
    occ = occurrence and row.get("primary") == "ens" and row.get("p_occ") is not None
    if row.get("primary") in ("radar", "ens") and ((row.get("p_occ") if occ else row.get("p_any")) or 0) >= RAIN_ANY_P:
        return "measurable", [row["primary"].replace("ens", "ensemble")]
    def wet(k, v):
        if occurrence and k == "ensemble" and "p_occ" in v:
            return v["p_occ"] > DRY_P or v["mid_total"] >= cfg.any_in
        return v["p"] > DRY_P or v["mid"] >= cfg.any_in
    reasons = [k for k, v in sig.items() if wet(k, v)]
    if echo_now:
        reasons.append("echoOverPoint")
    if reasons:
        return "possible", reasons
    return ("dry", []) if sig else ("unknown", [])


def rain_signals(rows_by_t: dict, hours: list, report: dict, cfg) -> dict:
    """The additive `rainSignals` block: each hour's state with its reasons and per-signal figures, the radar's
    'raining over the point now' check (engine.observed_now: ECHO_DBZ, RADAR_FRESH_MIN) and dryUntilHour.
    `hours` runs through the Looking ahead horizon when the card has one (Nov 30): the same signal_state, thresholds
    and per-signal figures for every hour. dryUntilHour is still found within the graph's HORIZON hours only."""
    now_obs = report.get("now_obs") or {}
    echo = bool(now_obs.get("raining_now"))
    civ, cmap = card_intervals(report, hours, cfg)
    out_h, states = [], []
    for i, t in enumerate(hours):
        row = rows_by_t.get(t.isoformat())
        st, why = signal_state(row, echo and i == 0, cfg)
        occ, _ = signal_state(row, echo and i == 0, cfg, occurrence=True)
        states.append(st)
        # radar is genuinely hourly; the ensemble's figures belong to its interval and are given there only (Nov 30)
        sig = {k: ({"interval": cmap[v["iv"]]} if "iv" in v else {"pMeasurable": v["p"], "medianIn": v["mid"]})
               for k, v in ((row or {}).get("sig") or {}).items() if "iv" not in v or v["iv"] in cmap}
        if "radar" in sig and i == 0:
            sig["radar"]["window"] = "latest frame to end of hour"
        nws = ((row or {}).get("sources") or {})
        if "nws" in nws or "nws_pop" in nws:
            sig["nws"] = {"qpfIn": nws.get("nws"), "pop": nws.get("nws_pop"), "classifies": False}
        # state: the hour, from the interval's average rate (hourly icons, strips, gear); occurrence: the state of the
        # period the hour lies in, from the chance of measurable rain at some time in it (Next rain, daily words).
        # Given only where the ensemble's interval is a signal; elsewhere the two are the same.
        out_h.append({"hour": i, "state": st, **({"occurrence": occ} if "ensemble" in ((row or {}).get("sig") or {}) else {}),
                      "reasons": why,
                      "primary": (row or {}).get("primary"), "signals": sig,
                      "unavailable": (row or {}).get("sig_missing", [])})
    # dry until the first hour that is not dry, claimed only when that hour holds possible or measurable rain
    dry_until = None
    graph = states[:HORIZON]
    if graph and graph[0] == "dry":
        k = next((i for i, s in enumerate(graph) if s != "dry"), None)
        if k is not None and graph[k] in ("possible", "measurable"):
            dry_until = k
    return {"measurableIn": cfg.any_in, "dryP": DRY_P, "wetP": RAIN_ANY_P,
            "radar": {"rainingNow": now_obs.get("raining_now"), "dbz": now_obs.get("dbz"), "frameTime": now_obs.get("radar_at"),
                      "minDbz": now_obs.get("echo_dbz"), "horizonHours": cfg.nowcast_max_h},
            "hours": out_h, "dryUntilHour": dry_until,
            **({"intervals": civ} if civ else {})}


def card_intervals(report: dict, hours: list, cfg) -> tuple[list[dict], dict[int, int]]:
    """The ensemble's common intervals over the card's hours (rainwatch/native.py), as card hour offsets (the first
    may start before hour 0), and the map from the engine's interval index to the card's. Each carries its own
    occurrence probability, average-rate shares, amounts and coverage: interval figures, never hourly ones."""
    if not hours or not report.get("intervals"):
        return [], {}
    t0, end = hours[0], hours[-1] + timedelta(hours=1)
    off = lambda iso: int((datetime.fromisoformat(iso) - t0).total_seconds() // 3600)   # noqa: E731
    out, cmap = [], {}
    for i, v in enumerate(report["intervals"]):
        a, b = datetime.fromisoformat(v["start"]), datetime.fromisoformat(v["end"])
        if b <= t0 or a >= end:
            continue
        cmap[i] = len(out)
        x = {"startHour": off(v["start"]), "endHour": off(v["end"]), "hours": v["hours"],
             "members": v["members"], "configuredMembers": v["configuredMembers"], "models": v["models"],
             "reducedCoverage": v["reducedCoverage"], "steps": v["steps"]}
        if v["members"]:
            x.update({"pMeasurable": v["pMeasurable"], "medianIn": v["medianIn"], "p10In": v["p10In"], "p90In": v["p90In"],
                      "averageRate": {"measurable": v["pRate"][f"{cfg.any_in:.2f}"], "heavy": v["pRate"][f"{cfg.heavy_in:.2f}"],
                                      "medianInPerHour": v["rate"][1]},
                      "intensityBasis": "interval average" if v["hours"] > 1 else "hourly"})
            occ_p, av_p, av_mid = v["pMeasurable"], v["pRate"][f"{cfg.any_in:.2f}"], v["rate"][1]
            x["occurrenceClass"] = ("measurable" if occ_p >= RAIN_ANY_P else "possible" if occ_p > DRY_P or v["medianIn"] >= cfg.any_in
                                    else "dry")
            x["averageClass"] = ("measurable" if av_p >= RAIN_ANY_P else "possible" if av_p > DRY_P or av_mid >= cfg.any_in else "dry")
        out.append(x)
    return out, cmap


PROTECT_H = 6        # Going outside's decision window (card/src/lib/today.ts OUTSIDE_H)
PROTECT_STARTS = 7   # the card on the device ages up to 6 hours (derive.ts AGE_MAX_H): one entry per starting hour


def protection(report: dict, hours: list, by_t: dict, known_until: int, cfg) -> list[dict]:
    """Rain jacket evidence for the six-hour Going outside window, one entry per starting hour (Nov 30 decision).
    The chance of meeting measurable rain anywhere in the window: radar (and NWS-only) hours by the hour; model hours
    through the ensemble's intervals, per member, as the share of members with measurable rain in at least one of them.
      pInside    intervals wholly inside the window
      pTouching  adds intervals only partly inside it, at either end (one began before the window, or runs past it)
    rainJacket 'inside' when the hourly sources or pInside reach the existing threshold; 'touching' when only
    pTouching does: still Rain jacket (protection under timing uncertainty), but the timing is not known, and no onset
    is claimed from a partly overlapping interval. Not an extension of the six hours. Rain boots and the radar are
    unchanged (the timeline's rungs)."""
    ivs = report.get("_native") or []
    if not ivs:
        return []
    t0 = hours[0]
    off = lambda t: int((t - t0).total_seconds() // 3600)   # noqa: E731
    out = []
    for w in range(PROTECT_STARTS):
        a, b = w, min(w + PROTECT_H, known_until)
        if b <= a:
            break
        p_hour, touch = 0.0, []
        for h in range(a, b):
            r = by_t.get((t0 + timedelta(hours=h)).isoformat())
            if not r or r.get("missing"):
                continue
            if r.get("primary") == "ens" and r.get("iv") is not None:
                if r["iv"] not in touch:
                    touch.append(r["iv"])
            else:
                p_hour = max(p_hour, r.get("p_any") or 0)
        inside = [i for i in touch if off(ivs[i]["start"]) >= a and off(ivs[i]["end"]) <= b]
        p_in, n_in, basis_in = native.union_share(ivs, inside, cfg.any_in)
        p_t, n_t, basis_t = native.union_share(ivs, touch, cfg.any_in)
        p_in, p_t = p_in or 0.0, p_t or 0.0
        jacket = "inside" if max(p_hour, p_in) >= RAIN_ANY_P else "touching" if p_t >= RAIN_ANY_P else None
        span = lambda xs: [[off(ivs[i]["start"]), off(ivs[i]["end"])] for i in xs]   # noqa: E731
        out.append({"fromHour": a, "toHour": b, "pHourly": round(p_hour, 3), "pInside": round(p_in, 3),
                    "pTouching": round(p_t, 3), "members": n_t, "basis": basis_t, "rainJacket": jacket,
                    "insideIntervals": span(inside), "partialIntervals": span([i for i in touch if i not in inside])})
    return out


def none_headline(states: list[str], t0, tz) -> str:
    """Headline for hazard 'none' (v0.27). 'Dry for the next 3 days' only with every hour covered and dry; an hour
    the engine can't classify ends the claim there ('… through …', the incomplete-forecast wording)."""
    k = next((i for i, s in enumerate(states) if s == "unknown"), len(states))
    known = states[:k]
    slight = any(s != "dry" for s in known)
    if k >= len(states):
        return "Only a slight chance of showers" if slight else "Dry for the next 3 days"
    until = (t0 + timedelta(hours=max(k - 1, 0))).astimezone(tz)
    return (f"Only a slight chance of showers through {until:%a} {clock_word(until)}" if slight
            else f"Dry through {until:%a} {clock_word(until)}")


def _has_break(flags: list[bool]) -> bool:
    """True if a run's wet/dry hours contain MIN_BREAK_H+ dry hours between two wet hours."""
    wet = [i for i, f in enumerate(flags) if f]
    if len(wet) < 2:
        return False
    run = 0
    for f in flags[wet[0]:wet[-1] + 1]:
        run = 0 if f else run + 1
        if run >= MIN_BREAK_H:
            return True
    return False


def group_rain(rain: list[int], classes: list[str], hours: list, ens, any_in: float):
    """Bridge rain across gaps without a meaningful forecast-dry break; mark on-and-off periods.
    Returns (levels, patterns, diagnostics)."""
    rain = rain[:]
    pattern = ["steady"] * len(rain)
    wet = [i for i, v in enumerate(rain) if v]
    for a, b in zip(wet, wet[1:]):
        if b - a <= 1:
            continue
        gap, run, meaningful = classes[a + 1:b], 0, False
        if "unknown" in gap:                    # no data in between: neither a dry break nor rain
            continue
        for c in gap:
            run = run + 1 if c == "dry" else 0
            meaningful = meaningful or run >= MIN_BREAK_H
        if not meaningful:                      # uncertain hours (or a single dry hour): not a forecast break
            for k in range(a + 1, b):
                rain[k] = max(rain[k], 1)
                pattern[k] = "intermittent"
    diags, h = [], 0
    while h < len(rain):
        if not rain[h]:
            h += 1
            continue
        a = h
        while h < len(rain) and rain[h]:
            h += 1
        bridged = any(pattern[k] == "intermittent" for k in range(a, h))
        share = None
        if ens is not None and h - a >= 3:
            cols = [ens.members.get(hours[k]) for k in range(a, h)]
            n = len(cols[0]) if cols and cols[0] else 0
            if n and all(c and len(c) == n for c in cols):
                runs = [[cols[k][r] >= any_in for k in range(len(cols))] for r in range(n)]
                raining = [f for f in runs if any(f)]
                if raining:
                    share = sum(_has_break(f) for f in raining) / len(raining)
        on_off = bridged or (share is not None and share >= BREAK_SHARE)
        if on_off:
            for k in range(a, h):
                pattern[k] = "intermittent"
        diags.append({"start": a, "end": h, "bridged": bridged, "runs_with_break": share, "pattern": pattern[a]})
    return rain, pattern, diags


def clock_word(t) -> str:
    """'noon', 'midnight' or '4 PM', like the card's clockText."""
    return "noon" if t.hour == 12 else "midnight" if t.hour == 0 else t.strftime("%-I %p")


def unknown_spans(classes: list[str]) -> list[dict]:
    """Stretches with no rain forecast at all, as card hour offsets. Never shown as dry."""
    out = []
    for h, c in enumerate(classes):
        if c != "unknown":
            continue
        if out and out[-1]["endHour"] == h:
            out[-1]["endHour"] = h + 1
        else:
            out.append({"startHour": h, "endHour": h + 1})
    return out


def _runs(levels: list[int], patterns: list[str] | None = None) -> list[dict]:
    out = []
    for h, v in enumerate(levels):
        pat = patterns[h] if patterns else "steady"
        if v and out and out[-1]["severity"] == v and out[-1]["endHour"] == h and out[-1].get("pattern", "steady") == pat:
            out[-1]["endHour"] = h + 1
        elif v:
            iv = {"startHour": h, "endHour": h + 1, "severity": v, "confidence": "unknown"}
            if patterns:
                iv["pattern"] = pat
            out.append(iv)
    return out


def strip(report: dict, cond: Conditions, cfg, t0, tz, graph_rain: list[int], ens, parts=None) -> dict | None:
    """rainHours, unknownHours and day rows 4–5 for the five-day rows, through the end of the fifth local day.
    Wet hours are the engine's: inside the graph's 72 hours they are copied from the graph (so the two always
    agree); after it they come from the same rain levels and dry-break rules, run over all the hours."""
    if "strip_rows" not in report:
        return None
    rows = report["rows"] + report["strip_rows"]
    local0 = t0.astimezone(tz)
    end = datetime.combine(local0.date() + timedelta(days=STRIP_DAYS), datetime.min.time(), tz)
    n = int((end - local0.replace(minute=0, second=0, microsecond=0)).total_seconds() // 3600)
    hours = [t0 + timedelta(hours=i) for i in range(n)]
    by_t = {r["t"]: r for r in rows}
    row = [by_t.get(t.isoformat()) for t in hours]
    classes = [hour_class(r) for r in row]
    levels = [rain_level(r, cfg) if r else 0 for r in row]
    full, _, _ = group_rain(levels, classes, hours, ens, cfg.any_in)
    wet = [graph_rain[h] if h < HORIZON else full[h] for h in range(n)]
    vals = [None] * n                                     # the amount behind each wet hour's shade
    k = 0
    while k < n:
        if not wet[k] or classes[k] == "unknown":
            k += 1
            continue
        a = k
        while k < n and wet[k] and classes[k] != "unknown":
            k += 1
        ens_h = [j for j in range(a, k) if row[j].get("primary") == "ens"]
        # matched within each local day's piece of the stretch, so each day's shading uses that day's rain (v0.16)
        days = sorted({hours[j].astimezone(tz).date() for j in ens_h})
        pieces = [[j for j in ens_h if hours[j].astimezone(tz).date() == d] for d in days] if RECONCILE else [ens_h]
        B = {}
        for pc in pieces:
            M = shading.run_matrix(parts or [], [hours[j] for j in pc]) if pc else None
            if M is not None:
                B.update(zip(pc, shading.matched_to_median(M)))
        for j in range(a, k):                             # radar and NWS hours keep their own median
            vals[j] = float(B.get(j, row[j].get("mid") or 0.0))
    out = []
    for h in range(n):
        if not wet[h] or classes[h] == "unknown":
            continue
        i = max(1, shading.intensity(vals[h], cfg.heavy_in))
        if out and out[-1]["endHour"] == h and out[-1]["intensity"] == i:
            out[-1]["endHour"] = h + 1
        else:
            out.append({"startHour": h, "endHour": h + 1, "intensity": i})
    return {"n": n, "hours": hours, "rows": row, "classes": classes, "wet": wet, "vals": vals, "rainHours": out,
            "unknownHours": unknown_spans(classes)}


def strip_check(st: dict, strip_days: list[dict], tz, heavy_in: float, parts=None) -> list[dict]:
    """Do the day totals and the strip tell the same story, without the strip overstating the rain? Both come from
    the same model runs. Per day: the strip's amounts add up inside the runs' 10th–90th percentile day totals, and
    it shows no more heavy (or moderate-and-heavier) hours than three runs in four do. Flags; never changes either."""
    out = []
    for d in strip_days:
        idx = [k for k, t in enumerate(st["hours"]) if t.astimezone(tz).date().isoformat() == d["date"]]
        rs = [st["rows"][k] for k in idx]
        wet = [k for k in idx if st["wet"][k] and st["classes"][k] != "unknown"]
        top = max((max(1, shading.intensity(st["vals"][k], heavy_in)) for k in wet), default=0)
        strip_sum = round(sum(st["vals"][k] or 0 for k in wet), 2)
        n_heavy = sum(st["vals"][k] >= heavy_in for k in wet)
        n_mod = sum(st["vals"][k] >= shading.MODERATE_IN for k in wet)
        ens_idx = [k for k in idx if (st["rows"][k] or {}).get("primary") == "ens"]
        M = shading.run_matrix(parts or [], [st["hours"][k] for k in ens_idx]) if ens_idx else None
        runs_heavy = runs_mod = None
        if M is not None:
            runs_heavy = [float(np.percentile((M >= heavy_in).sum(axis=1), q)) for q in (50, 75)]
            runs_mod = [float(np.percentile((M >= shading.MODERATE_IN).sum(axis=1), q)) for q in (50, 75)]
        tot = (d.get("total") or {})
        p50 = tot.get("p50")
        sum_mid = round(sum((r or {}).get("mid") or 0 for r in rs if r and not r.get("missing")), 2)
        prim = sorted({(r or {}).get("primary") for r in rs if r and not r.get("missing")})
        flags = []
        if d.get("complete") and p50 is not None:
            if top == 3 and p50 < heavy_in:
                flags.append("a typically-heavy hour, but the day's median total is below one heavy hour")
            if p50 >= 0.1 and not wet:
                flags.append("a measurable day total with no rain hours on the strip")
            if wet and p50 < 0.01:
                flags.append("rain hours on the strip with no measurable day total")
            if wet and tot.get("p90") is not None and strip_sum > tot["p90"] + 0.01:
                flags.append("the strip adds up to more than the wettest runs' day total (overstates)")
            if wet and tot.get("p10") is not None and strip_sum < tot["p10"] - 0.01:
                flags.append("the strip adds up to less than the driest runs' day total (understates)")
        # compare like with like: the strip's model hours against the runs (radar hours have their own samples)
        e_wet = [k for k in wet if k in set(ens_idx)]
        e_heavy = sum(st["vals"][k] >= heavy_in for k in e_wet)
        e_mod = sum(st["vals"][k] >= shading.MODERATE_IN for k in e_wet)
        # per-day reconciliation (v0.16): the strip adds up to the runs' rain in the hours it shades (its own wet hours,
        # this day); the rest of the day's total is rain the runs put in hours the forecast calls dry (timing spread).
        wet_e = [k for k in wet if k in set(ens_idx)]
        Mw = shading.run_matrix(parts or [], [st["hours"][k] for k in wet_e]) if wet_e else None
        in_wet = round(float(np.median(Mw.sum(axis=1))) + sum((st["rows"][k] or {}).get("mid") or 0 for k in wet if k not in set(ens_idx)), 2) \
            if Mw is not None else None
        if in_wet is not None and abs(strip_sum - in_wet) > max(0.05, 0.15 * in_wet):
            flags.append(f"per day: the strip adds up to {strip_sum:.2f}\" but the runs put {in_wet:.2f}\" in those hours")
        if runs_heavy and e_heavy > runs_heavy[1]:
            flags.append("more heavy hours on the strip than three runs in four have (overstates)")
        if runs_mod and e_mod > runs_mod[1]:
            flags.append("more moderate-or-heavy hours on the strip than three runs in four have (overstates)")
        if any(p == "nws" for p in prim):
            flags.append("some hours come from NWS 6-hour totals spread evenly (no model runs): intensity is approximate")
        out.append({"date": d["date"], "complete": d.get("complete"), "wet_hours": len(wet), "top_intensity": top,
                    "total_p10": tot.get("p10"), "total_p50": p50, "total_p90": tot.get("p90"),
                    "sum_hourly_medians": sum_mid, "strip_sum": strip_sum, "runs_in_wet_hours": in_wet,
                    "outside_wet_hours": None if in_wet is None or p50 is None else round(p50 - in_wet, 2), "strip_heavy_hours": n_heavy,
                    "strip_moderate_plus_hours": n_mod, "runs_heavy_hours_p50_p75": runs_heavy,
                    "runs_moderate_plus_hours_p50_p75": runs_mod, "primary": prim, "flags": flags})
    return out


def provenance_note(used: list[str] | None, has_site: bool) -> str:
    """Name only the sources this forecast actually used."""
    if not used:
        return "Live forecast. Not an official warning."
    names = used[0] if len(used) == 1 else ", ".join(used[:-1]) + " and " + used[-1]
    note = f"Live forecast from {names}."
    if not has_site and "radar" not in used:
        note += " No radar or local gauge check here."
    return note + " Not an official warning."


# Official NWS flood products (v0.19). Only these, never the model frequencies, can justify action voice while the
# local flood levels are unvalidated.
FLOOD_PRODUCTS = ("Flash Flood Warning", "Flood Warning", "Flash Flood Watch", "Flood Watch", "Flood Advisory")


FLOOD_FLOOR = 0.10   # a model system "sees" the flood level in an hour when this share of its own runs reach it


PEAK_GAP_H = 2       # same as the card's: a top-rung gap this short does not split a peak


def potential_windows(rain: list[int], hours: list[datetime], parts, cfg) -> list[dict]:
    """Per top-rung peak window (the card's peaks: Sandbags hours, gaps <= PEAK_GAP_H bridged), counted per model run
    over the whole window, because runs reach a level at different hours (v0.19 exploration, flood potential):
      pBehindAny  share of all runs reaching drains-falling-behind at any hour of the window
      pFloodAny   share of all runs reaching the flood (driveway) level at any hour of the window
      systems     model systems with FLOOD_FLOOR of their own runs at the flood level in the window"""
    from . import levels as lv_mod
    wins, i = [], 0
    while i < len(rain):
        if rain[i] == 3:
            a = b = i
            while b < len(rain):
                if rain[b] == 3:
                    b += 1
                    continue
                k = b
                while k < len(rain) and rain[k] != 3 and k - b < PEAK_GAP_H and rain[k] >= 2:
                    k += 1
                if k < len(rain) and rain[k] == 3 and k - b <= PEAK_GAP_H:
                    b = k
                else:
                    break
            wins.append((a, b))
            i = b
        else:
            i += 1
    out = []
    for a, b in wins:
        beh_all, drv_all, systems = [], [], 0
        for p in parts:
            beh = drv = None
            for t in hours[a:b]:
                f = lv_mod.hour_flags(p, t, cfg)
                if f is None or (beh is not None and len(f[1]) != len(beh)):
                    continue
                beh = f[1].copy() if beh is None else beh | f[1]
                drv = f[2].copy() if drv is None else drv | f[2]
            if beh is None:
                continue
            beh_all += list(beh)
            drv_all += list(drv)
            systems += bool(drv.mean() >= FLOOD_FLOOR)
        if beh_all:
            out.append({"startHour": a, "endHour": b, "pBehindAny": round(float(np.mean(beh_all)), 2),
                        "pFloodAny": round(float(np.mean(drv_all)), 2), "systems": systems})
    return out


def evidence(rows: list[dict], hours: list[datetime], by_t: dict, report: dict, cfg, parts=None, rain=None) -> dict:
    """What the card needs to judge how strongly to speak (v0.19), per hour of the graph: the share of model runs
    with a heavy hour (p_heavy) and, with a flood site, the share reaching the driveway level; whether those levels
    are validated at the address; and official flood products in force, as hour offsets. null: no forecast."""
    def per(f):
        out = []
        for t in hours:
            r = by_t.get(t.isoformat())
            out.append(None if not r or r.get("missing") else round(f(r) or 0, 2))
        return out
    # pHeavy is a per-hour probability (radar hours floored at 2%): it drives wording strength, never shown as a count.
    # heavyRuns is the count behind the claim (v0.28): per hour, how many model-ensemble runs reach the heavy level.
    def runs(t):
        r = by_t.get(t.isoformat())
        hr = (r or {}).get("heavy_runs") if r and not r.get("missing") else None
        return [hr["k"], hr["n"]] if hr else None
    def heavy_basis(t):
        """What pHeavy is for this hour (calc 0.29): 'radar' (hourly extrapolation), 'interval average' (members whose
        native interval averages the heavy rate: never a peak hourly rate) or 'hourly'."""
        r = by_t.get(t.isoformat())
        if not r or r.get("missing") or r.get("p_heavy") is None:
            return None
        if r.get("primary") == "radar":
            return "radar"
        return "interval average" if r.get("basis_kind") == "interval" else "hourly"
    ev = {"pHeavy": per(lambda r: r.get("p_heavy")), "heavyBasis": [heavy_basis(t) for t in hours],
          "heavyRuns": [runs(t) for t in hours],
          "floodValidated": bool(cfg.site and getattr(cfg.site, "flood_validated", False))}
    if cfg.flood_site:
        ev["pFlood"] = per(lambda r: (r.get("levels") or {}).get("driveway"))
        # v0.19 exploration (flood potential): the share of runs at the drains-falling-behind level, and how many
        # model systems (not runs: one system's members are correlated) put FLOOD_FLOOR of their runs at the flood level
        ev["pBehind"] = per(lambda r: (r.get("levels") or {}).get("behind"))
        if parts and rain:
            ev["potential"] = potential_windows(rain, hours, parts, cfg)
        if parts:
            from . import levels as lv_mod
            sysn = []
            for i, t in enumerate(hours):
                if ev["pFlood"][i] is None:
                    sysn.append(None)
                    continue
                n = 0
                for p in parts:
                    lv = lv_mod.hour_levels(p, t, cfg) if t in p.members else None
                    n += bool(lv and lv["driveway"] >= FLOOD_FLOOR)
                sysn.append(n)
            ev["floodSystems"], ev["systems"] = sysn, len(parts)
    t0 = hours[0]
    # official flood products: the same spans as the alert line (one parser), so a flood product with no end time is
    # kept until further notice instead of being dropped (Nov 19 fix)
    off = [{"event": a["event"], "startHour": a["startHour"], "endHour": a["endHour"]} for a in alert_spans(report, t0) if a["flood"]]
    if off:
        ev["official"] = off
    # every active NWS alert (not only flood products), as hour offsets, for a separate "official alerts" line.
    # Passed through as issued; Rainwatch's own signals stay in their own fields.
    al = alert_spans(report, t0, ZoneInfo(cfg.tz))
    if al:
        ev["alerts"] = al
    n = report.get("near") or {}
    if n.get("agree_kind") in ("radar_only", "models_only", "amount"):
        ev["nearDisagree"] = {"kind": n["agree_kind"], "hours": n.get("agree_hours"),
                              "radarIn": n.get("agree_radar_in"), "modelsIn": n.get("agree_models_in")}
    return ev



def _alert_time(iso: str | None, t0: datetime, tz) -> str | None:
    """An NWS timestamp as the card writes times: '6 PM', or '6 PM Wed' on another local day than the card's first.
    Converted from the alert's own timestamp in the site's time zone (DST-safe), never from forecast hours."""
    if not iso:
        return None
    t, d0 = datetime.fromisoformat(iso).astimezone(tz), t0.astimezone(tz).date()
    return clock_word(t) if t.date() == d0 else f"{clock_word(t)} {t:%a}"


def alert_spans(report: dict, t0: datetime, tz=None) -> list[dict]:
    """Every active NWS alert as hour offsets from t0, for the card's official-alerts line (passed through as issued).
    An alert with no end or expiry time is in force until further notice and runs to the horizon (Nov 19 fix: these
    were dropped before, which could suppress an active official alert).

    startHour/endHour are clipped to the card's horizon: they place the alert on the card's hours (and decide which
    official flood products cover a storm), and are never shown as times. With `tz` (Nov 22 fix), each alert also
    carries its own NWS timestamps (onset, ends, expires) and their local wording, which the card shows; before,
    the card wrote the clipped endHour, so an alert running past the 72-hour window showed the window's end, which
    moved forward every hour. `ends` is the hazard's scheduled end, `expires` when the message lapses; neither is
    invented when NWS gave none."""
    al = []
    for a in report.get("alerts") or []:
        try:
            s = datetime.fromisoformat(a.get("onset") or t0.isoformat())
            end = a.get("ends") or a.get("expires")
            e = datetime.fromisoformat(end) if end else None
        except (TypeError, ValueError):
            continue
        sh = max(0, int((s - t0).total_seconds() // 3600))
        eh = HORIZON if e is None else min(HORIZON, int(-(-(e - t0).total_seconds() // 3600)))
        if eh > sh and a.get("event"):
            al.append({"event": a["event"], "startHour": sh, "endHour": eh, "flood": a["event"] in FLOOD_PRODUCTS,
                       **({"open": True} if e is None else {}),
                       **({"severity": a["severity"]} if a.get("severity") else {}),
                       **({"url": a["url"]} if isinstance(a.get("url"), str) and a["url"].startswith("https://api.weather.gov/alerts/") else {})})
            if tz is not None:
                for k in ("onset", "ends", "expires"):
                    if a.get(k):
                        al[-1][k] = a[k]
                        al[-1][f"{k}Text"] = _alert_time(a[k], t0, tz)
    return al

def build(report: dict, cond: Conditions, cfg, now: datetime, ens=None,
          used: list[str] | None = None, total_of=None, parts=None, det=None, radar=None) -> dict:
    """The card contract. `used` names the forecast sources behind it (see forecast.note_sources).
    `total_of(hours)` gives whole-run rain totals over those hours (rainwatch/totals.py)."""
    tz = ZoneInfo(cfg.tz)
    rows = report["rows"][:HORIZON]
    t0 = datetime.fromisoformat(rows[0]["t"])
    hours = [t0 + timedelta(hours=i) for i in range(HORIZON)]
    by_t = {r["t"]: r for r in rows}
    rain = [rain_level(by_t[t.isoformat()], cfg) if t.isoformat() in by_t else 0 for t in hours]
    classes = [hour_class(by_t.get(t.isoformat())) for t in hours]
    rain, patterns, rain_diag = group_rain(rain, classes, hours, ens, cfg.any_in)
    temps = [(cond.hourly.get(t) or {}).get("temp") for t in hours]
    heat = [heat_level(x) for x in temps]
    rmax, hmax = max(rain), max(heat)
    if rmax == 3:
        hazard = "flood"
    elif hmax >= 2 or (hmax >= 1 and rmax == 0):
        hazard = "heat"
    elif rmax >= 1:
        hazard = "rain"
    else:
        hazard = "none"

    unknown = unknown_spans(classes)
    known_until = unknown[0]["startHour"] if unknown else HORIZON      # forecast is complete up to here

    def sky(i: int) -> tuple[str, str]:
        """Icon and words for hour offset i. Wet or dry follows the rain pipeline, never the sky model;
        the sky model supplies cloud cover, day/night and the precipitation type."""
        c = cond.hourly.get(hours[i])
        if rain[i]:
            return wet_icon(rain[i], c["code"] if c else None)
        if classes[i] == "unknown":
            return "unknown", "No rain forecast"   # never a dry-looking sun or moon for an hour with no data
        if not c:
            return "overcast", "Conditions unavailable"
        icon, words = describe(c["code"], c["day"])
        if icon in PRECIP_ICONS:
            return "overcast", "Cloudy"       # sky model says precipitation but the rain pipeline does not: say cloudy
        return icon, words

    # Day totals: each run's own day total, then the median (engine daily_totals). Partial days get none.
    day_totals = {d["date"]: round(d["total"]["p50"], 2) for d in report.get("days", [])
                  if d.get("total") and d.get("complete")}

    local0 = t0.astimezone(tz)
    today = local0.date()
    all_by_t = {r["t"]: r for r in report["rows"] + report.get("strip_rows", [])}
    st = strip(report, cond, cfg, t0, tz, rain, ens, parts)
    n_days = STRIP_DAYS if st else 3
    day_rows = []
    labels = ["Today", "Tomorrow"] + [(local0 + timedelta(days=k)).strftime("%A") for k in range(2, n_days)]
    if st:   # day rows 4–5 read the strip's hours; rows 1–3 lie inside the graph and are built exactly as before
        s_heat = [heat_level((cond.hourly.get(t) or {}).get("temp")) for t in st["hours"]]
        day_totals.update({d["date"]: round(d["total"]["p50"], 2) for d in report.get("strip_days", [])
                           if d.get("total") and d.get("complete") and d["date"] not in day_totals})
    day_cov = {x["date"]: x["total"] for x in (report.get("days") or []) + (report.get("strip_days") or [])
               if x.get("total") and x.get("complete")}
    for k in range(n_days):
        d = today + timedelta(days=k)
        if k < 3:
            idx = [i for i, t in enumerate(hours) if t.astimezone(tz).date() == d]
            lv, hv, cl = rain, heat, classes
        else:
            idx = [i for i, t in enumerate(st["hours"]) if t.astimezone(tz).date() == d]
            lv, hv, cl = st["wet"], s_heat, st["classes"]
        dr = max((lv[i] for i in idx), default=0)
        dh = max((hv[i] for i in idx), default=0)
        dd = cond.daily.get(d.isoformat()) or {}
        gap = any(cl[i] == "unknown" for i in idx)
        # occurrence (calc 0.29): measurable rain likely at some time in an interval of this day, though no hour's
        # average rate makes it a gear hour: the day still reads "Rain at times" (rain occurring, not its duration).
        # Heat words keep precedence over occurrence-only rain, as they do over no rain (heat guidance unchanged).
        src_h = hours if k < 3 else st["hours"]
        occ_rows = [all_by_t.get(src_h[i].isoformat()) or {} for i in idx]
        occ_wet = not dr and not dh and any(x.get("primary") == "ens" and (x.get("p_occ") or 0) >= RAIN_ANY_P
                                            for x in occ_rows)
        if dr or occ_wet:
            # a day whose rain is occurrence only has no rain hour on average: its icon is possible rain, the same as its
            # hours and strip show (the card's rule: a precipitation icon needs rain hours), its words "Rain at times"
            icon = wet_icon(dr, dd.get("code"))[0] if dr else "possible-rain"
            t = precip_type(dd.get("code"))
            # v0.19: the day's words describe the expected rain, not the upper end. "Heavy rain at times" only when
            # most runs have a heavy hour that day; otherwise heavy is a possibility, not the forecast.
            src = hours if k < 3 else st["hours"]
            ph = max(((all_by_t.get(src[i].isoformat()) or {}).get("p_heavy") or 0 for i in idx), default=0)
            words = (f"{TYPE_WORDS[t]} at times" if t else "Rain at times" if dr <= 1
                     else "Heavy rain at times" if ph >= LIKELY_P else "Rain, heavy at times possible")
        elif dh:
            icon, words = "heat", HEAT_WORDS[dh]
        elif gap:
            icon, words = "unknown", "Rain forecast incomplete"
        else:
            icon, words = describe(dd.get("code", 3), True)
            if icon in PRECIP_ICONS:
                icon, words = "overcast", "Cloudy"
        row = {"label": labels[k], "description": words, "icon": icon,
               "lowF": round(dd["lo"]) if dd else None, "highF": round(dd["hi"]) if dd else None}
        tot = day_totals.get(d.isoformat())
        if tot is not None and not gap:     # never an amount for a day with hours the forecast doesn't cover
            row["rainIn"] = tot
            # seven-day coverage: which ensembles cover the whole local day (their runs make the total). Fewer than
            # configured is reduced coverage (a run that ends inside the day, an older run), never missing or dry
            dt = day_cov.get(d.isoformat())
            if dt and parts:
                names = [native.model_name("ens:" + m) for m in dt.get("models") or []]
                row["coverage"] = {"models": names, "runs": dt.get("runs"), "configuredModels": len(parts),
                                   "reducedCoverage": 0 < len(names) < len(parts)}
        day_rows.append(row)

    # Next hours: every hour from the current one, none skipped. `hour` is the offset from the card's start
    # (hour 0 is the current, partial hour); the card derives labels from it.
    hourly = []
    for i in range(HOURLY_N):
        icon, _ = sky(i)
        hourly.append({"hour": i, "temperatureF": round(temps[i]) if temps[i] is not None else None, "icon": icon})
    # v0.26: the hourly row runs on through the five-day rows' hours, same rules (the first HOURLY_N are unchanged)
    if st and HOURLY_EXT:
        for i in range(HOURLY_N, st["n"]):
            if i < HORIZON:
                icon, _ = sky(i)
            else:
                c = cond.hourly.get(st["hours"][i])
                icon = (wet_icon(st["wet"][i], c["code"] if c else None)[0] if st["wet"][i]
                        else "unknown" if st["classes"][i] == "unknown" else "overcast" if not c
                        else (lambda d: "overcast" if d[0] in PRECIP_ICONS else d[0])(describe(c["code"], c["day"])))
            tf = (cond.hourly.get(st["hours"][i]) or {}).get("temp")
            hourly.append({"hour": i, "temperatureF": round(tf) if tf is not None else None, "icon": icon})
    icon0, words0 = sky(0)
    td = cond.daily.get(today.isoformat()) or {}

    card = {
        "id": "live", "title": "Live", "season": local0.strftime("%B"),
        "location": cfg.site.card_location if cfg.site else cfg.name, "observedAt": now.astimezone(tz).strftime("%A · %-I:%M %p"),
        "startDay": local0.strftime("%a"), "startHourLocal": local0.hour, "hazard": hazard,
        "startDate": local0.date().isoformat(),     # v0.26: the local date of hour 0, so the card can name event dates
        "current": {"temperatureF": round(temps[0]) if temps[0] is not None else None, "condition": words0,
                    "icon": icon0, "highF": round(td["hi"]) if td else None, "lowF": round(td["lo"]) if td else None,
                    # one tap to the live radar loop, centred on this place (Dec 27, five-minute awareness step 1):
                    # only for the site profile, which runs the radar nowcast and lies inside the NWS mosaic
                    **({"radarUrl": radar_loop_url(cfg.lat, cfg.lon)} if cfg.site else {})},
        "hourly": hourly, "days": day_rows,
        # what is happening now (radar, gauge): words only, never the forecast (v0.17)
        **({"observedNow": {"rainingNow": report["now_obs"]["raining_now"], "recentRain": report["now_obs"]["recent_rain"]}}
           if report.get("now_obs") else {}),
        **({"unknownHours": unknown} if unknown else {}),
        # daily rows (seven, the card's `stripDays`): rain through the end of the last local day, and every hour there
        # without a forecast
        **({"stripDays": STRIP_DAYS, "nextRainDays": NEXT_RAIN_DAYS} if st else {}),
        **({"rainHours": st["rainHours"], "unknownHours": st["unknownHours"]} if st and st["unknownHours"]
           else {"rainHours": st["rainHours"]} if st else {}),
        "provenance": {"type": "live", "generated": now.isoformat(),
                       "note": provenance_note(list(used) if used else None, cfg.site is not None)},
    }
    if hazard != "none":
        card["timeline"] = {"title": {"flood": "Rain & flood outlook", "rain": "Rain outlook", "heat": "Heat outlook"}[hazard],
                            "intervals": _runs(heat) if hazard == "heat" else _runs(rain, patterns)}
    if hazard in ("rain", "flood") and total_of is not None:
        # One total per rain stretch on the chart (contiguous hours with gear). v0.16: over the stretch's catchment
        # (its share of the runs' rain, see catchment()), on the five-day hours when there are any, so an event that is
        # a day's only rain has exactly the day's total.
        stretches, a = [], None
        for i, lvl in enumerate(rain + [0]):
            if lvl and a is None:
                a = i
            elif not lvl and a is not None:
                stretches.append((a, i))
                a = None
        if st and RECONCILE:     # all five days' wet stretches are neighbours, so catchments stop halfway to them
            hrs_c, known = st["hours"], [c != "unknown" for c in st["classes"]]
            nb, j = [], 0
            while j < len(st["wet"]):
                if st["wet"][j] and known[j]:
                    s0 = j
                    while j < len(st["wet"]) and st["wet"][j] and known[j]:
                        j += 1
                    nb.append((s0, j))
                else:
                    j += 1
        else:
            hrs_c, known, nb = hours, [c != "unknown" for c in classes], stretches
        spans = []
        for a, b in stretches:
            L, R = catchment(a, b, [x for x in nb if x != (a, b) and not (x[0] < b and a < x[1])], hrs_c, tz, known) \
                if RECONCILE else (a, b)
            w = total_of(hrs_c[L:R]) if RECONCILE else total_of(hours[a:b])
            if w:
                spans.append({"startHour": a, "endHour": b, "medianIn": round(w["p50"], 2)})
                if HOURLY_EXT:   # v0.26: the exact hours the total covers (its catchment), for the hero's label
                    spans[-1].update({"fromHour": L if RECONCILE else a, "toHour": R if RECONCILE else b})
        if spans:
            card["rainTotals"] = spans
    if st and HOURLY_EXT and parts:
        card["rainBlocks"] = intervals.blocks(st["hours"], st["rows"], parts, report.get("_native"))
    if HOURLY_EXT and hazard in ("rain", "flood") and parts and card.get("rainTotals") and st:
        top = max(card["rainTotals"], key=lambda x: x["medianIn"])
        # the peak is looked for over the stretch's heavy hours (Rain boots or higher), else the whole stretch
        hv = [h for h in range(top["startHour"], min(top["endHour"], HORIZON)) if rain[h] >= 2]
        pa, pb = (hv[0], hv[-1] + 1) if hv else (top["startHour"], top["endHour"])
        chk = intervals.peak_rate(st["hours"], pa, pb, parts, det or [], radar, now)
        card["_peak_check"] = chk
        if chk["ok"]:
            card["peakRate"] = {"lo": chk["lo"], "hi": chk["hi"], "hour": chk["hour"], "hourEnd": chk["hourEnd"],
                                "systems": [s["system"] for s in chk["systems"]]}
    if hazard in ("rain", "flood"):
        card["evidence"] = evidence(rows, hours, by_t, report, cfg, parts, rain)
    else:
        # #51 (Dec 1 2026): official NWS alerts are their own signal, so a calm or heat card still carries them (a Flood
        # Warning with dry models was dropped before). Only the alert fields: no rain evidence on these cards.
        al = alert_spans(report, hours[0], ZoneInfo(cfg.tz))
        if al:
            off = [{"event": a["event"], "startHour": a["startHour"], "endHour": a["endHour"]} for a in al if a["flood"]]
            card["evidence"] = {"pHeavy": [], "floodValidated": bool(cfg.site and getattr(cfg.site, "flood_validated", False)),
                                "alerts": al, **({"official": off} if off else {})}
    if hazard == "flood":
        validated = bool(getattr(cfg.site, "flood_validated", False))
        card["alert"] = {"actionTitle": f"Driveway · {cfg.site.card_location}",
                         "action": "Consider flood barriers and moving your car to higher ground before heavy rain arrives.",
                         # #51: unvalidated preparation is conditional on the reader's property, never an instruction
                         "prepare": "If your property is prone to flooding, consider preparing flood barriers before the storm.",
                         # the calibration story lives on the details page; the card keeps one short qualification,
                         # and only while the local levels are unvalidated
                         **({} if validated else {"context": "Local driveway risk isn't validated yet."})}
    elif hazard == "heat" and hmax == 3:
        card["alert"] = {"actionTitle": "Avoid the hottest hours",
                         "action": "Plan outdoor activity for mornings, keep your home cool, and arrange access to "
                                   "air conditioning if needed."}
    # hourly states through the Looking ahead horizon (Nov 30); the graph's hours are the first HORIZON of them
    sigs = rain_signals(all_by_t, st["hours"] if st else hours, report, cfg)
    card["rainSignals"] = sigs
    prot = protection(report, hours, all_by_t, known_until, cfg)
    if prot:
        card["protection"] = prot
    if hazard == "none":
        his = [d["highF"] for d in day_rows if d["highF"] is not None]
        states = [h["state"] for h in sigs["hours"][:HORIZON]]
        head = none_headline(states, t0, tz)
        card["insight"] = {"headline": head, "detail": f"Highs {min(his)}–{max(his)}°." if his else ""}
        if " through " in head:   # never promise three dry days on partial data
            card["insight"]["detail"] = "No forecast after that yet."
    if st:
        card["_strip_check"] = strip_check(st, report.get("strip_days", []), tz, cfg.heavy_in, parts)
    card["_diagnostics"] = {"rain_periods": [{**d, "start_local": hours[d["start"]].astimezone(tz).strftime("%a %-I %p"),
                                              "end_local": hours[min(d["end"], HORIZON - 1)].astimezone(tz).strftime("%a %-I %p")}
                                             for d in rain_diag]}
    return card
