"""Native-interval pooling: current vs proposed on the saved Nov 30 forecast (read-only). John, Nov 30 2026.

    python tools/native_compare.py RUNS_JSONL CARD_JSON OUT_PREFIX

Inputs are archived only: the three ensemble runs the 12:08 PM forecast referenced (data/runs: ECMWF and GFS stored as
verified 3-hour totals, ICON as hourly values) and the 12:38 PM published card (same runs, same hour 0 = 20 UTC).

Current rule (card.signal_state on the pooled ensemble, hour by hour): each member's hourly value (a 3- or 6-hour
amount spread evenly by Open-Meteo); measurable when >= 50% of pooled members have >= 0.01" in the hour; possible when
> 20% do or the pooled median is >= 0.01"; else dry.

Proposed rule (option A, native-compatible common intervals):
  native steps   ECMWF and GFS: 3-hourly, aligned to their 12 UTC run (documented; verified flat in the data).
                 ICON: hourly up to the end of the last init-aligned 6-hour window that shows hourly variation in a
                 wet member; 6-hourly (aligned 00/06/12/18 UTC) after that (data-verified; DWD documents 6-hourly).
  intervals      the common partition: boundaries that are boundaries of every pooled model (no native amount is
                 split, none counted twice); 3 h where ICON is hourly, 6 h where ICON is 6-hourly.
  members        per interval, every member of every model whose data covers the whole interval; a missing member is
                 never zero; the count and models are recorded.
  occurrence     P(X >= 0.01") with X the member's total over the interval: measurable rain falls at some time in it.
  classes        the existing thresholds on that interval probability: measurable >= 0.50; possible > 0.20 or pooled
                 median >= 0.01"; dry otherwise. Every hour of the interval takes the interval's class.
  amounts        pooled median (10th, 90th percentiles) of X over the whole interval.
  average rate   P(X / d >= r) for the rate thresholds (reported only; gear is out of scope here).
  daily totals   local days on the common boundary nearest local midnight; a member counts only if its model covers
                 the whole day window; the window is reported.
Radar-led hours (the first two) keep the published state: the near-term radar treatment is unchanged.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import provenance  # noqa: E402

TZ = ZoneInfo("America/Los_Angeles")
ANY, WET_P, DRY_P = 0.01, 0.5, 0.2
SHAS = {"ECMWF": "f78f18413344122ffc51ca32049f10d5b02b5798a4730dc708a74a13d8027736",
        "GFS": "073f30f2aa07c626a08f2d5b579eb888cca2e2b66aa692e9f564be894da9eadb",
        "ICON": "b9afb940d668cca6243aca1ceeb0cd0f1f23b3184e24b9ed1b4737dd54a3211a"}
INIT = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def load(path):
    out = {}
    for line in open(path):
        for fam, sha in SHAS.items():
            if sha in line[:120]:
                rec = json.loads(line)
                times, cols = provenance.expand(rec)
                out[fam] = (times, np.array([cols[c] for c in cols], dtype=float))   # members x hours
    return out


def icon_switch(times, M):
    """Start of ICON's 6-hourly region: the end of the last init-aligned 6-h window with hourly variation in a wet member."""
    last = None
    for i, t in enumerate(times):
        if (t - INIT).total_seconds() % 21600 or i + 6 > len(times):
            continue
        w = M[:, i:i + 6]
        wet = np.nanmax(w, axis=1) >= 0.0005
        if (wet & (np.nanmax(w, axis=1) - np.nanmin(w, axis=1) > 1e-9)).any():
            last = t + timedelta(hours=6)
    return last


def state(p, med):
    return "measurable" if p >= WET_P else "possible" if p > DRY_P or med >= ANY else "dry"


def main():
    runs = load(sys.argv[1])
    card = json.loads(Path(sys.argv[2]).read_text())
    t0 = datetime.fromisoformat(card["provenance"]["generated"]).replace(minute=0, second=0, microsecond=0)
    H = len(card["rainSignals"]["hours"])
    hours = [t0 + timedelta(hours=h) for h in range(H)]
    idx = {fam: {t: i for i, t in enumerate(tt)} for fam, (tt, _) in runs.items()}
    S = icon_switch(*runs["ICON"])

    # ---- current rule, hour by hour, on the same members
    cur = []
    for t in hours:
        vals = np.concatenate([M[:, idx[f][t]] for f, (tt, M) in runs.items() if t in idx[f]])
        vals = vals[~np.isnan(vals)]
        cur.append({"p": float((vals >= ANY).mean()), "med": float(np.median(vals)), "n": int(vals.size)})
    for c in cur:
        c["state"] = state(c["p"], c["med"])

    # ---- proposed: common intervals
    def is_boundary(t):
        b3 = t.hour % 3 == 0                        # ECMWF, GFS (3 h, aligned to the 12 UTC run)
        icon = True if t < S else t.hour % 6 == 0   # ICON hourly, then 6 h aligned 00/06/12/18 UTC
        return b3 and icon
    start = t0
    while not is_boundary(start):
        start -= timedelta(hours=1)
    bounds, t = [start], start + timedelta(hours=1)
    while bounds[-1] < hours[-1] + timedelta(hours=1):
        if is_boundary(t):
            bounds.append(t)
        t += timedelta(hours=1)
    ivs = []
    for a, b in zip(bounds, bounds[1:]):
        span = [a + timedelta(hours=k) for k in range(int((b - a).total_seconds() // 3600))]
        X, used = [], {}
        for f, (tt, M) in runs.items():
            if all(x in idx[f] for x in span):
                cols = M[:, [idx[f][x] for x in span]]
                ok = ~np.isnan(cols).any(axis=1)
                X.append(cols[ok].sum(axis=1)); used[f] = int(ok.sum())
        X = np.concatenate(X) if X else np.array([])
        d = len(span)
        iv = {"start": a.isoformat(), "end": b.isoformat(), "hours": d, "models": used, "n": int(X.size),
              "p_occ": float((X >= ANY).mean()) if X.size else None,
              "p_rate_any": float((X / d >= ANY).mean()) if X.size else None,
              "p_rate_heavy": float((X / d >= 0.20).mean()) if X.size else None,
              "med": float(np.median(X)) if X.size else None,
              "p10": float(np.percentile(X, 10)) if X.size else None, "p90": float(np.percentile(X, 90)) if X.size else None}
        iv["state"] = state(iv["p_occ"], iv["med"]) if X.size else "unknown"
        ivs.append(iv)

    def iv_at(t):
        return next(v for v in ivs if datetime.fromisoformat(v["start"]) <= t < datetime.fromisoformat(v["end"]))

    pub = [h["state"] for h in card["rainSignals"]["hours"]]
    prim = [h["primary"] for h in card["rainSignals"]["hours"]]
    prop = [pub[h] if prim[h] == "radar" else iv_at(hours[h])["state"] for h in range(H)]

    # ---- daily totals
    def nearest_boundary(mid):
        cands = [b for b in bounds if abs((b - mid).total_seconds()) <= 6 * 3600]
        return min(cands, key=lambda b: (abs((b - mid).total_seconds()), -b.timestamp())) if cands else None
    local0 = hours[0].astimezone(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    days = []
    for k in range(1, 5):
        a = nearest_boundary((local0 + timedelta(days=k)).astimezone(timezone.utc))
        b = nearest_boundary((local0 + timedelta(days=k + 1)).astimezone(timezone.utc))
        if not a or not b or b > hours[-1] + timedelta(hours=1):
            continue
        span = [a + timedelta(hours=q) for q in range(int((b - a).total_seconds() // 3600))]
        X, used = [], {}
        for f, (tt, M) in runs.items():
            if all(x in idx[f] for x in span):
                cols = M[:, [idx[f][x] for x in span]]
                ok = ~np.isnan(cols).any(axis=1)
                X.append(cols[ok].sum(axis=1)); used[f] = int(ok.sum())
        X = np.concatenate(X)
        # the current rule's day total: each member over the local calendar day (spread hours, splits blocks at midnight)
        lspan = [(local0 + timedelta(days=k)).astimezone(timezone.utc) + timedelta(hours=q) for q in range(24)]
        Y = np.concatenate([M[:, [idx[f][x] for x in lspan]].sum(axis=1) for f, (tt, M) in runs.items() if all(x in idx[f] for x in lspan)])
        days.append({"day": (local0 + timedelta(days=k)).strftime("%a"), "window": f"{a.astimezone(TZ):%a %-I %p}–{b.astimezone(TZ):%a %-I %p}",
                     "hours": len(span), "models": used, "n": int(X.size), "proposed_med": float(np.median(X)),
                     "proposed_p10_p90": [float(np.percentile(X, 10)), float(np.percentile(X, 90))],
                     "current_recomputed_med": float(np.median(Y)), "published": card["days"][k].get("rainIn")})

    out = {"icon_6h_from": S.isoformat(), "hours0": t0.isoformat(), "intervals": ivs, "current": cur, "published": pub,
           "proposed": prop, "days": days}
    Path(sys.argv[3] + ".json").write_text(json.dumps(out, indent=1))
    # proposed card for the TypeScript wording: states, model blocks and daily amounts replaced; everything else as published
    pc = json.loads(json.dumps(card))
    for h, st in enumerate(prop):
        pc["rainSignals"]["hours"][h]["state"] = st
    radar_blocks = [b for b in pc.get("rainBlocks", []) if b["src"] == "radar"]
    mb = []
    for v in ivs:
        a = int((datetime.fromisoformat(v["start"]) - t0).total_seconds() // 3600)
        b = int((datetime.fromisoformat(v["end"]) - t0).total_seconds() // 3600)
        lo = max(a, max([rb["endHour"] for rb in radar_blocks], default=0))
        if b <= lo or v["med"] is None:
            continue
        blk = {"startHour": lo, "endHour": min(b, H), "in": round(v["med"], 3), "res": v["hours"], "src": "model"}
        if lo != a or b > H:
            blk.update(blockStartHour=a, blockEndHour=b, partial=True)
        mb.append(blk)
    pc["rainBlocks"] = radar_blocks + mb
    for d in days:
        k = next(i for i, r in enumerate(pc["days"]) if r["label"] != "Today" and (local0 + timedelta(days=i)).strftime("%a") == d["day"])
        pc["days"][k]["rainIn"] = round(d["proposed_med"], 2)
    Path(sys.argv[3] + "_card.json").write_text(json.dumps(pc))
    Path("snapshots").mkdir(exist_ok=True)
    Path("snapshots/native_compare_card.json").write_text(json.dumps(pc))   # saved with the analysis outputs

    lt = lambda iso: datetime.fromisoformat(iso).astimezone(TZ).strftime("%a %-I %p")  # noqa: E731
    print(f"ICON 6-hourly from {lt(S.isoformat())} (lead {int((S - INIT).total_seconds() // 3600)} h from the 12 UTC run)\n")
    print("## Intervals (proposed) vs hours (current)\n")
    print("| Interval (local) | h | members | P(≥0.01\" in interval) | P(avg rate ≥0.01\"/h) | median (10–90%) | proposed | current hourly states | published |")
    print("|---|---|---|---|---|---|---|---|---|")
    for v in ivs:
        a, b = datetime.fromisoformat(v["start"]), datetime.fromisoformat(v["end"])
        hs = [h for h in range(H) if a <= hours[h] < b]
        if not hs:
            continue
        curs = "".join(c["state"][0].upper() for c in (cur[h] for h in hs))
        pubs = "".join(pub[h][0].upper() for h in hs)
        print(f"| {lt(v['start'])}–{datetime.fromisoformat(v['end']).astimezone(TZ):%-I %p} | {v['hours']} | {v['n']} "
              f"({'+'.join(v['models'])}) | {v['p_occ']:.2f} | {v['p_rate_any']:.2f} | {v['med']:.3f} ({v['p10']:.3f}–{v['p90']:.3f}) | "
              f"{v['state']} | {curs} | {pubs} |")
    print("\nStates: D dry, P possible, M measurable, U unknown; one letter per hour.\n")
    print("## Daily totals\n")
    print("| Day | proposed window (local) | h | members | proposed median (10–90%) | current rule (local midnight, recomputed) | published |")
    print("|---|---|---|---|---|---|---|")
    for d in days:
        print(f"| {d['day']} | {d['window']} | {d['hours']} | {d['n']} | {d['proposed_med']:.3f} ({d['proposed_p10_p90'][0]:.3f}–{d['proposed_p10_p90'][1]:.3f}) | "
              f"{d['current_recomputed_med']:.3f} | {d['published']} |")
    agree = sum(1 for h in range(2, H) if cur[h]["state"] == pub[h])
    print(f"\nReproduction check: the current rule on the stored members matches the published state in {agree} of {H - 2} ensemble hours.")


if __name__ == "__main__":
    main()
