"""Native-interval pooling, revised rules: calendar-day totals and the six-hour protection window (read-only).

    python tools/native_compare2.py RUNS_JSONL CARD_JSON OUT_PREFIX

Reuses native_compare's archived inputs and its common intervals, with ICON's switch fixed at lead 30 h (no per-run
detection). Adds:
  calendar days  local midnight to midnight. Each member's day total = whole native intervals inside the day plus a
                 proportional (hours-in-day / interval hours) share of an interval crossing midnight. Members count only
                 when their model covers the whole day. Sensitivity bounds: crossing intervals wholly excluded / included.
  protection     the six-hour window [now, now + 6 h). Radar-led hours keep the radar treatment. For the model-led
                 part, per member: measurable rain (>= 0.01") in any interval wholly inside the window (P_inside), or in
                 any interval touching it (P_touching). Average-rate heavy (>= 0.20"/h over the interval) as today.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_compare as nc  # noqa: E402

TZ = ZoneInfo("America/Los_Angeles")
ICON_SWITCH_LEAD = 30   # fixed, conservative: ICON treated as 6-hourly from lead 30 h


def main():
    runs = nc.load(sys.argv[1])
    card = json.loads(Path(sys.argv[2]).read_text())
    t0 = datetime.fromisoformat(card["provenance"]["generated"]).replace(minute=0, second=0, microsecond=0)
    H = len(card["rainSignals"]["hours"])
    idx = {f: {t: i for i, t in enumerate(tt)} for f, (tt, _) in runs.items()}
    S = nc.INIT + timedelta(hours=ICON_SWITCH_LEAD)
    detected = nc.icon_switch(*runs["ICON"])

    def is_b(t):
        return t.hour % 3 == 0 and (t < S or t.hour % 6 == 0)
    bounds, t = [], t0 - timedelta(hours=6)
    while t <= t0 + timedelta(hours=H + 12):
        if is_b(t):
            bounds.append(t)
        t += timedelta(hours=1)
    ivs = list(zip(bounds, bounds[1:]))

    def member_totals(a, b):
        """Per-model member totals over [a, b) for models covering it whole; None for models that don't."""
        span = [a + timedelta(hours=k) for k in range(int((b - a).total_seconds() // 3600))]
        out = {}
        for f, (tt, M) in runs.items():
            if all(x in idx[f] for x in span):
                cols = M[:, [idx[f][x] for x in span]]
                out[f] = np.where(np.isnan(cols).any(axis=1), np.nan, cols.sum(axis=1))
        return out

    # ---------------- calendar days: allocation at each model's own native step (not the common interval)
    def native_step(f, t):
        """Fixed schedule: start and length (h) of model f's native step containing hour t."""
        lead = int((t - nc.INIT).total_seconds() // 3600)
        if f == "ICON" and lead >= ICON_SWITCH_LEAD:
            a = t.replace(hour=t.hour - t.hour % 6); return a, 6
        if f == "ECMWF" and lead >= 144:
            return nc.INIT + timedelta(hours=lead - lead % 6), 6
        if f == "ICON":
            return t, 1
        return nc.INIT + timedelta(hours=lead - lead % 3), 3
    local0 = t0.astimezone(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    days, flat_bad = [], 0
    for k in range(1, 5):
        da = (local0 + timedelta(days=k)).astimezone(timezone.utc)
        db = (local0 + timedelta(days=k + 1)).astimezone(timezone.utc)
        res = {"alloc": [], "excl": [], "incl": []}
        fams, split = [], set()
        for f, (tt, M) in runs.items():
            steps = {}
            t = da
            while t < db:
                a, d = native_step(f, t); steps[a] = d; t += timedelta(hours=1)
            span = [a + timedelta(hours=q) for a, d in steps.items() for q in range(d)]
            if not all(x in idx[f] for x in span):
                continue                          # model does not cover the whole day: its members are not counted
            fams.append(f)
            tot = {m: np.zeros(M.shape[0]) for m in res}
            for a, d in steps.items():
                cols = M[:, [idx[f][a + timedelta(hours=q)] for q in range(d)]]
                if d > 1 and np.nanmax(np.nanmax(cols, axis=1) - np.nanmin(cols, axis=1)) > 1e-9:
                    flat_bad += 1
                amt = cols.sum(axis=1)
                w = sum(1 for q in range(d) if da <= a + timedelta(hours=q) < db) / d
                if w < 1:
                    split.add(f"{f} {a.astimezone(TZ):%-I %p}+{d}h ({w:.0%})")
                tot["alloc"] += amt * w
                tot["excl"] += amt * (w == 1)
                tot["incl"] += amt
            for m in res:
                res[m].append(tot[m])
        X, lo, hi = (np.concatenate(res[m]) for m in ("alloc", "excl", "incl"))
        X, lo, hi = X[~np.isnan(X)], lo[~np.isnan(lo)], hi[~np.isnan(hi)]
        days.append({"day": (local0 + timedelta(days=k)).strftime("%a"), "split": sorted(split),
                     "models": fams, "n": int(X.size), "med": float(np.median(X)),
                     "p10": float(np.percentile(X, 10)), "p90": float(np.percentile(X, 90)),
                     "excl": float(np.median(lo)), "incl": float(np.median(hi)), "published": card["days"][k].get("rainIn"),
                     "p_meas": float((X >= 0.01).mean())})

    # ---------------- six-hour protection window
    hrs = card["rainSignals"]["hours"]
    w0, w1 = t0, t0 + timedelta(hours=6)
    model_hours = [t0 + timedelta(hours=h) for h in range(6) if hrs[h]["primary"] != "radar"]
    radar_hours = [f"{(t0 + timedelta(hours=h)).astimezone(TZ):%-I %p}: {hrs[h]['state']}" for h in range(6) if hrs[h]["primary"] == "radar"]
    touch = [(a, b) for a, b in ivs if any(a <= x < b for x in model_hours)]
    inside = [(a, b) for a, b in touch if a >= w0 and b <= w1]

    def p_union(sel, rate=None):
        if not sel:
            return 0.0, 0
        hit = []
        for f in runs:
            per = [member_totals(a, b).get(f) for a, b in sel]
            if any(p is None for p in per):
                continue
            m = np.vstack([p / ((b - a).total_seconds() / 3600) if rate else p for p, (a, b) in zip(per, sel)])
            hit.append((m >= (rate or 0.01)).any(axis=0))
        hit = np.concatenate(hit)
        return float(hit.mean()), int(hit.size)
    pin, n_in = p_union(inside)
    pt, n_t = p_union(touch)
    hin, _ = p_union(inside, rate=0.20)
    ht, _ = p_union(touch, rate=0.20)
    per_iv = []
    for a, b in touch:
        p, n = p_union([(a, b)])
        per_iv.append({"interval": f"{a.astimezone(TZ):%-I %p}–{b.astimezone(TZ):%-I %p}",
                       "in_window_h": int((min(b, w1) - max(a, w0)).total_seconds() // 3600), "hours": int((b - a).total_seconds() // 3600),
                       "p_occ": p, "n": n})
    prot = {"window": f"{w0.astimezone(TZ):%-I %p}–{w1.astimezone(TZ):%-I %p}", "radar_hours": radar_hours,
            "intervals": per_iv, "P_inside": pin, "P_touching": pt, "P_heavy_inside": hin, "P_heavy_touching": ht,
            "n": n_t, "published": [hrs[h]["state"] for h in range(6)]}

    out = {"icon_switch_fixed": S.isoformat(), "icon_switch_detected": detected.isoformat() if detected else None,
           "days": days, "protection": prot}
    Path(sys.argv[3] + ".json").write_text(json.dumps(out, indent=1))

    print(f"ICON 6-hourly from lead {ICON_SWITCH_LEAD} h (fixed; detection in this run gave "
          f"{int((detected - nc.INIT).total_seconds() // 3600) if detected else '—'} h)\n")
    print("## Calendar-day totals (local midnight to midnight)\n")
    print("| Day | members | median (10–90%) | P(≥0.01\") | crossing intervals, share allocated | median if crossing excluded / included | published |")
    print("|---|---|---|---|---|---|---|")
    for d in days:
        print(f"| {d['day']} | {d['n']} ({'+'.join(d['models'])}) | {d['med']:.3f} ({d['p10']:.3f}–{d['p90']:.3f}) | {d['p_meas']:.2f} | "
              f"{'; '.join(d['split'])} | {d['excl']:.3f} / {d['incl']:.3f} | {d['published']} |")
    print(f"\nNative steps not flat in the stored data: {flat_bad}")
    print(f"\n## Six-hour protection window {prot['window']}\n")
    print("Radar-led hours: " + ", ".join(radar_hours))
    print("\n| Interval | hours in window / interval | P(≥0.01\" in interval) | members |\n|---|---|---|---|")
    for v in per_iv:
        print(f"| {v['interval']} | {v['in_window_h']} / {v['hours']} | {v['p_occ']:.2f} | {v['n']} |")
    print(f"\nP(encounter measurable rain): inside-only {pin:.2f}; touching {pt:.2f}. "
          f"P(heavy average rate): inside-only {hin:.2f}; touching {ht:.2f}. Published hourly states: {prot['published']}")


if __name__ == "__main__":
    main()
