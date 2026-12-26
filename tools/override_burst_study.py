"""Read-only study (Dec 26 2026): the two-hour radar override and the burst-preserving hourly estimate, against the gauge.

    python -m tools.override_burst_study DATA_DIR [OUT.md]

Nothing here changes a forecast. Every number comes from what was archived when each forecast was issued:
  data/forecasts/*.jsonl  hourly radar, ensemble, HRRR, NBM values and heavy shares (one record per clock hour)
  data/shading/*.jsonl    A (hourly median) and B (burst-preserving, probability-matched) over each wet stretch
  data/obs_raw.json       the Mint gauge, filed by rainwatch/verify.py (readings at :43)
Truth is an hour at SFOC1. Storms are gauge rain separated by STORM_GAP dry hours; intervals resample whole storms
(and dry days), never hours, since hours of one storm are not independent.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import verify  # noqa: E402
from rainwatch.config import Config  # noqa: E402

H = timedelta(hours=1)
HEAVY, MOD, P = 0.20, 0.10, 0.20          # the card's heavy hour, moderate line, and Rain boots share: unchanged
STORM_GAP, WIN, BOOT = 6, 6, 4000
cfg = Config.load("config.toml")
SITE = cfg.site


def load(root: Path):
    truth = {datetime.fromisoformat(k): v for k, v in verify.hourly(json.loads((root / "obs_raw.json").read_text())["SFOC1"])[0].items()}
    sh = {}
    for p in sorted((root / "shading").glob("*.jsonl")):
        for r in map(json.loads, p.read_text().splitlines()):
            t = datetime.fromisoformat(r["issued"]).replace(minute=0, second=0, microsecond=0)
            a, b, c = {}, {}, {}
            for s in r["stretches"]:
                t0 = datetime.fromisoformat(s["start"])
                k = s["run_total_p50"] / sum(s["B"]) if sum(s["B"]) else 1.0
                for i in range(s["hours"]):
                    a[t0 + i * H], b[t0 + i * H], c[t0 + i * H] = s["A"][i], s["B"][i], s["B"][i] * k
            sh.setdefault(t, (a, b, c))
    fc = {}
    for p in sorted((root / "forecasts").glob("*.jsonl")):
        for r in map(json.loads, p.read_text().splitlines()):
            t = datetime.fromisoformat(r["issued"])
            h0 = t.replace(minute=0, second=0, microsecond=0)
            fc.setdefault(h0, {"issued": t, "h": {datetime.fromisoformat(k): v for k, v in r["hours"].items()}})
    return truth, fc, sh


def storms(truth):
    wet, out = sorted(t for t, v in truth.items() if v > 0), []
    for t in wet:
        if out and t - out[-1][-1] <= STORM_GAP * H:
            out[-1].append(t)
        else:
            out.append([t])
    return out


def unit_of(truth, ss):
    """Resampling unit of each hour: its storm (padded by the gap), else its UTC day."""
    u = {}
    for t in truth:
        u[t] = t.date().isoformat()
    for i, s in enumerate(ss):
        t = s[0] - STORM_GAP * H
        while t <= s[-1] + STORM_GAP * H:
            if t in u:
                u[t] = f"storm{i}"
            t += H
    return u


def boot(units, stat, seed=1):
    """95% interval of stat(list of rows) resampling whole units."""
    rng, ks = np.random.default_rng(seed), sorted(units)
    v = []
    for _ in range(BOOT):
        rows = [r for k in rng.choice(len(ks), len(ks)) for r in units[ks[k]]]
        x = stat(rows)
        if x is not None and np.isfinite(x):
            v.append(x)
    return (np.percentile(v, 2.5), np.percentile(v, 97.5)) if v else (None, None)


def group(rows, key):
    g = {}
    for r in rows:
        g.setdefault(r[key], []).append(r)
    return g


def part_a(truth, fc, units):
    """The hour itself (lead 0) and the next (lead 1): the two hours radar leads."""
    out = {}
    for lead in (0, 1):
        rows = []
        for h0, f in fc.items():
            t = h0 + lead * H
            x = f["h"].get(t)
            if t not in truth or not x or "radar" not in x or "ens" not in x:
                continue
            r, e = x["radar"], x["ens"]
            d = {k: (x.get(k) or {}).get("v") for k in ("hrrr", "nbm")}
            rows.append({"u": units[t], "t": t, "obs": truth[t], "min": f["issued"].minute,
                         "radar": (r["v"], r["p"]), "models": (e["v"], e["p"]),
                         "either": (max(r["v"], e["v"]), max(r["p"], e["p"])),
                         "average": ((r["v"] + e["v"]) / 2, (r["p"] + e["p"]) / 2), "hrrr": d["hrrr"], "nbm": d["nbm"]})
        out[lead] = rows
    return out


def scores(rows, k, near=None):
    o = np.array([r["obs"] for r in rows])
    v, p = np.array([r[k][0] for r in rows]), np.array([r[k][1] for r in rows])
    yes, hv = p >= P, o >= HEAVY
    wet = o >= 0.05
    return {"mae_wet": float(np.abs(v - o)[wet].mean()), "bias_wet": float((v - o)[wet].mean()), "brier": float(((p - hv) ** 2).mean()),
            "hit": int((yes & hv).sum()), "miss": int((~yes & hv).sum()), "fa": int((yes & ~hv).sum()), "fa_dry": int((yes & (o < 0.05)).sum()),
            "vhit": int(((v >= HEAVY) & hv).sum()), "vfa": int(((v >= HEAVY) & ~hv).sum()), "n": len(rows), "wet": int(wet.sum())}


def consequential(x):
    """The site's own drainage levels on an hourly sequence (levels.py 'behind' or worse), or a heavy hour."""
    s = SITE
    n = len(x)
    return any(x[i] >= HEAVY or (i + 1 < n and x[i] >= s.behind_run_in and x[i + 1] >= s.behind_run_in)
               or (i + 2 < n and sum(x[i:i + 3]) >= s.behind_3h_in) for i in range(n))


METHODS = {   # hourly sequence for leads 0..WIN-1 from (radar, A median, B burst, C burst scaled to the median total, ens)
    "Radar 2 h, then median (amounts today)": lambda i, r, a, b, c: r if i < 2 and r is not None else a,
    "Radar 2 h, then burst": lambda i, r, a, b, c: r if i < 2 and r is not None else b,
    "Radar 2 h, then burst scaled (strip today)": lambda i, r, a, b, c: r if i < 2 and r is not None else c,
    "Radar 1 h, then median": lambda i, r, a, b, c: r if i < 1 and r is not None else a,
    "Radar 1 h, then burst": lambda i, r, a, b, c: r if i < 1 and r is not None else b,
    "Higher of radar and median 2 h, then burst": lambda i, r, a, b, c: max(r or 0, a) if i < 2 else b,
    "No radar, median": lambda i, r, a, b, c: a,
    "No radar, burst": lambda i, r, a, b, c: b,
}


def part_b(truth, fc, sh, units):
    """Each issue hour: the next WIN hours as a sequence, for every method, against the gauge."""
    rows = []
    for h0, f in sorted(fc.items()):
        if h0 not in sh:
            continue
        hrs = [h0 + i * H for i in range(WIN)]
        if any(t not in truth for t in hrs) or any(t not in f["h"] for t in hrs):
            continue
        a, b, c = sh[h0]
        obs = [truth[t] for t in hrs]
        row = {"u": max((units[t] for t in hrs), key=lambda u: u.startswith("storm")), "h0": h0, "obs": obs}
        for m, fn in METHODS.items():
            row[m] = [fn(i, (f["h"][t].get("radar") or {}).get("v"), a.get(t, (f["h"][t].get("ens") or {}).get("v", 0.0)),
                         b.get(t, (f["h"][t].get("ens") or {}).get("v", 0.0)), c.get(t, (f["h"][t].get("ens") or {}).get("v", 0.0)))
                      for i, t in enumerate(hrs)]
        rows.append(row)
    return rows


def window_scores(rows, m):
    wet = [r for r in rows if max(r["obs"]) >= MOD]
    ratio = [max(r[m]) / max(r["obs"]) for r in wet]
    err = [abs(int(np.argmax(r[m])) - int(np.argmax(r["obs"]))) for r in wet]
    perr = [abs(max(r[m]) - max(r["obs"])) for r in wet]
    co = [(consequential(r[m]), consequential(r["obs"])) for r in rows]
    return {"n": len(wet), "ratio": float(np.median(ratio)), "perr": float(np.mean(perr)), "terr": float(np.mean(err)), "within1": float(np.mean([e <= 1 for e in err])),
            "hit": sum(a and b for a, b in co), "miss": sum(b and not a for a, b in co), "fa": sum(a and not b for a, b in co)}


def lead_table(truth, sh, units):
    """A, B, C hour by hour at 2-6 h ahead (beyond radar): one verdict per gauge hour, the latest forecast in the bucket."""
    best = {}
    for h0, (a, b, c) in sorted(sh.items()):
        for L in range(2, 6):
            t = h0 + L * H
            if t in truth:
                best[t] = (a.get(t, 0.0), b.get(t, 0.0), c.get(t, 0.0))
    return [{"u": units[t], "t": t, "obs": truth[t], "A": x[0], "B": x[1], "C": x[2]} for t, x in sorted(best.items())]


def main():
    root = Path(sys.argv[1])
    truth, fc, sh = load(root)
    ss = storms(truth)
    units = unit_of(truth, ss)
    L = []
    pr = L.append
    big = [(i, s) for i, s in enumerate(ss) if max(truth[t] for t in s) >= MOD]
    pr(f"Gauge hours {len(truth)}, {min(truth):%b %-d} to {max(truth):%b %-d}; storms (gap {STORM_GAP} h) {len(ss)}; with an hour of 0.10\"+: {len(big)}; "
       f"hours 0.20\"+: {sum(v >= HEAVY for v in truth.values())} in {len([1 for i, s in big if max(truth[t] for t in s) >= HEAVY])} storms\n")
    for i, s in big:
        pr(f"- storm{i}: {s[0]:%b %-d %H} to {s[-1]:%b %-d %H}Z, {sum(truth[t] for t in s):.2f}\", wettest hour {max(truth[t] for t in s):.2f}\"")
    A = part_a(truth, fc, units)
    for lead in (0, 1):
        pr(f"\n## Radar override, lead {lead} ({'the hour in progress' if lead == 0 else 'the next full hour'}), n={len(A[lead])}, hours of 0.05\"+: {scores(A[lead], 'radar')['wet']}\n")
        pr("| | MAE on 0.05\"+ hours | bias | heavy Brier | heavy by share: hit/miss/false | false with <0.05\" | heavy by amount: hit/false |\n|---|---|---|---|---|---|---|")
        g = group(A[lead], "u")
        for k in ("radar", "models", "either", "average"):
            s = scores(A[lead], k)
            pr(f"| {k} | {s['mae_wet']:.3f} | {s['bias_wet']:+.3f} | {s['brier']:.4f} | {s['hit']}/{s['miss']}/{s['fa']} | {s['fa_dry']} | {s['vhit']}/{s['vfa']} |")
        wetd = lambda rows: (np.mean([abs(r["radar"][0] - r["obs"]) - abs(r["models"][0] - r["obs"]) for r in rows if r["obs"] >= 0.05])
                             if any(r["obs"] >= 0.05 for r in rows) else None)
        bd = lambda rows: np.mean([(r["radar"][1] - (r["obs"] >= HEAVY)) ** 2 - (r["models"][1] - (r["obs"] >= HEAVY)) ** 2 for r in rows])
        lo, hi = boot(g, wetd)
        pr(f"\nRadar minus models, MAE on 0.05\"+ hours: {wetd(A[lead]):+.3f} (95% {lo:+.3f} to {hi:+.3f}); heavy Brier: {bd(A[lead]):+.4f} (95% {boot(g, bd)[0]:+.4f} to {boot(g, bd)[1]:+.4f})")
        # the Dec 26 pattern: radar well below models that carry real rain
        sup = [r for r in A[lead] if r["models"][0] >= 0.05 and r["radar"][0] <= r["models"][0] / 3]
        ovr = [r for r in A[lead] if r["radar"][0] >= 0.10 and r["models"][0] <= r["radar"][0] / 3]
        for name, x in (("Radar cuts the models to a third or less (models 0.05\"+)", sup), ("Radar at 0.10\"+, models a third or less", ovr)):
            if x:
                rc = sum(abs(r["radar"][0] - r["obs"]) < abs(r["models"][0] - r["obs"]) for r in x)
                pr(f"\n{name}: {len(x)} hours in {len(set(r['u'] for r in x))} storms/days; radar closer in {rc}; mean radar {np.mean([r['radar'][0] for r in x]):.3f}, "
                   f"models {np.mean([r['models'][0] for r in x]):.3f}, gauge {np.mean([r['obs'] for r in x]):.3f}; gauge 0.10\"+ in {sum(r['obs'] >= MOD for r in x)}")
                pr("  " + "; ".join(f"{r['t'] - 8 * H:%b %-d %-I%p} radar {r['radar'][0]:.2f} models {r['models'][0]:.2f} gauge {r['obs']:.2f}" for r in sorted(x, key=lambda r: r["t"])))
    B = lead_table(truth, sh, units)
    pr(f"\n## Burst-preserving hourly values, 2-6 h ahead, n={len(B)}\n")
    pr("| | MAE 0.05\"+ hours | bias | 0.20\"+: hit/miss/false (exact hour) | 0.20\"+ within 1 h | 0.10\"+: hit/miss/false | 0.10\"+ within 1 h |\n|---|---|---|---|---|---|---|")
    by = {r["t"]: r for r in B}
    for k, name in (("A", "median"), ("B", "burst"), ("C", "burst, scaled to median total")):
        o = np.array([r["obs"] for r in B])
        v = np.array([r[k] for r in B])
        w = o >= 0.05
        cell = []
        for th in (HEAVY, MOD):
            cell.append(f"{((v >= th) & (o >= th)).sum()}/{((v < th) & (o >= th)).sum()}/{((v >= th) & (o < th)).sum()}")
            nb = lambda t, key, x: any((by.get(t + d * H) or {key: 0})[key] >= x for d in (-1, 0, 1))
            hit = sum(r["obs"] >= th and nb(r["t"], k, th) for r in B)
            fa = sum(r[k] >= th and not nb(r["t"], "obs", th) for r in B)
            cell.append(f"{hit}/{(o >= th).sum() - hit}/{fa}")
        pr(f"| {name} | {np.abs(v - o)[w].mean():.3f} | {(v - o)[w].mean():+.3f} | {cell[0]} | {cell[1]} | {cell[2]} | {cell[3]} |")
    f = lambda rows: (np.mean([abs(r["B"] - r["obs"]) - abs(r["A"] - r["obs"]) for r in rows if r["obs"] >= 0.05]) if any(r["obs"] >= 0.05 for r in rows) else None)
    lo, hi = boot(group(B, "u"), f)
    pr(f"\nBurst minus median, MAE on 0.05\"+ hours: {f(B):+.3f} (95% {lo:+.3f} to {hi:+.3f})")
    W = part_b(truth, fc, sh, units)
    g = group(W, "u")
    nw = [r for r in W if max(r["obs"]) >= MOD]
    pr(f"\n## The next {WIN} hours as a whole: {len(W)} issue hours, {len(nw)} with a 0.10\"+ hour ahead (in {len(set(r['u'] for r in nw))} storms), "
       f"{sum(consequential(r['obs']) for r in W)} with consequential rain (0.20\" hour, or the site's drains-falling-behind level)\n")
    pr("| Method | peak ÷ gauge (median) | peak error (in) | peak timing error (h) | within 1 h | consequential: hit/miss/false windows | false in storms/days |\n|---|---|---|---|---|---|---|")
    base = "Radar 2 h, then median (amounts today)"
    for m in METHODS:
        s = window_scores(W, m)
        fu = len({r["u"] for r in W if consequential(r[m]) and not consequential(r["obs"])})
        pr(f"| {m} | {s['ratio']:.2f} | {s['perr']:.3f} | {s['terr']:.2f} | {s['within1']:.0%} | {s['hit']}/{s['miss']}/{s['fa']} | {fu} |")
    pr("")
    for m in list(METHODS)[1:]:
        def d(rows, q):
            w = [r for r in rows if max(r["obs"]) >= MOD]
            if not w:
                return None
            if q == "peak":
                return np.mean([abs(max(r[m]) - max(r["obs"])) - abs(max(r[base]) - max(r["obs"])) for r in w])
            return np.mean([abs(np.argmax(r[m]) - np.argmax(r["obs"])) - abs(np.argmax(r[base]) - np.argmax(r["obs"])) for r in w])
        p, t = (boot(g, lambda rows, q=q: d(rows, q)) for q in ("peak", "time"))
        # leave out the one big storm
        top = max(big, key=lambda x: sum(truth[t] for t in x[1]))[0]
        rest = [r for r in W if r["u"] != f"storm{top}"]
        pr(f"- {m} vs today: peak error {d(W, 'peak'):+.3f}\" (95% {p[0]:+.3f} to {p[1]:+.3f}; without storm{top} {d(rest, 'peak'):+.3f}), "
           f"timing {d(W, 'time'):+.2f} h (95% {t[0]:+.2f} to {t[1]:+.2f}; without storm{top} {d(rest, 'time'):+.2f})")
    out = "\n".join(L)
    print(out)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out + "\n")


if __name__ == "__main__":
    main()
