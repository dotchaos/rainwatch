"""Prospective shadow scoring of two near-term alternatives against production (protocol: docs/shadow/PROTOCOL.md).

    python -m tools.shadow_score DATA_DIR OUT_DIR [--development]

Read-only on DATA_DIR, and nothing in rainwatch/ imports this: production forecasts cannot change. Each alternative is
rebuilt from what production archived with its own forecast (data/forecasts, calc 0.29): its published hours, which
hours radar led, and the ensemble intervals it would have used without radar.
  control   production as published
  radar_h0  radar for the hour in progress only; the next hour is the ensemble's own (interval average rate)
  max_p     the next hour's heavy chance is the higher of production's and the ensemble's; the amount stays production's
Definitions, thresholds and START are frozen; change them only by starting a new protocol.
--development scores forecasts issued before START: a check of the pipeline, never evidence for a decision.
"""
import hashlib
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import archive, levels, provenance, verify  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import Series  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402
from tools.override_burst_study import boot, group, storms, unit_of  # noqa: E402

START = datetime.fromisoformat("2026-12-26T19:00:00+00:00")      # first eligible issue time (11 AM PST)
METHODS = ("control", "radar_h0", "max_p")
HEAVY, P, WET, MOD, WIN = 0.20, 0.20, 0.05, 0.10, 6
BINS = (0.0, 0.05, 0.20, 0.40, 0.60, 1.0001)
CALC = "0.29"
H = timedelta(hours=1)
STATION = "SFOC1"
DRIVE_P = 0.10          # the card's own share for the driveway level (SANDBAGS_P); provisional, not validated flooding
MILESTONE = (10, 5)     # heavy hours, storms: when to review, never an adoption rule
ts = datetime.fromisoformat


def candidates(rec: dict) -> dict | None:
    """{method: [(amount, heavy chance)] * WIN} for leads 0..WIN-1, or None when any hour or method lacks a value."""
    if str(rec.get("calc")) != CALC:
        return None
    h0 = ts(rec["issued"]).replace(minute=0, second=0, microsecond=0)
    hrs = {ts(k): v for k, v in rec["hours"].items()}
    base, led = [], []
    for i in range(WIN):
        w = (hrs.get(h0 + i * H) or {}).get("rainwatch")
        if not w or w.get("p") is None or w.get("v") is None:
            return None
        base.append((w["v"], w["p"]))
        led.append(w.get("src") == "radar")
    t1 = h0 + H
    iv = next((v for v in rec.get("intervals", []) if ts(v["start"]) <= t1 < ts(v["end"]) and v.get("members")), None)
    if iv is None:
        return None
    ens = (round(iv["medianIn"] / iv["hours"], 2), iv["pRate"][f"{HEAVY:.2f}"]) if led[1] else base[1]
    alt = {"control": list(base), "radar_h0": list(base), "max_p": list(base)}
    alt["radar_h0"][1] = ens
    alt["max_p"][1] = (base[1][0], max(base[1][1], ens[1]))
    return {"h0": h0, "led": led, "ens1": ens, "m": alt}


def ensemble_driveway(rec: dict, runs: dict, cfg) -> float | None:
    """The ensemble's own share at the driveway level in the next hour, from the archived members through the engine's
    levels.hour_levels: what production publishes when radar does not lead. None when a run was not archived."""
    parts = []
    for ref in ((rec.get("prov") or {}).get("ensembles") or {}).values():
        if ref.get("sha") not in runs:
            return None
        times, cols = provenance.expand(runs[ref["sha"]])
        end = ts(ref["used_until"]) if ref.get("used_until") else None
        mem = {t: [cols[c][i] for c in cols] for i, t in enumerate(times)
               if all(i < len(cols[c]) and cols[c][i] is not None for c in cols) and (end is None or t < end)}
        parts.append(Series(key=f"ens:{ref['model']}", label=ref["model"], issued=None, members=mem,
                            smoothed=ref["interval_h"] > 1, init=ts(ref["init"])))
    if not parts:
        return None
    t1 = ts(rec["issued"]).replace(minute=0, second=0, microsecond=0) + H
    x = levels.hour_levels(openmeteo.pooled(parts), t1, cfg)
    return x["driveway"] if x else None


def driveway(rec: dict, runs: dict, cfg) -> dict | None:
    """Each method's next-hour share at the driveway level, or None for all."""
    t1 = ts(rec["issued"]).replace(minute=0, second=0, microsecond=0) + H
    w = (rec["hours"].get(t1.isoformat()) or {}).get("rainwatch") or {}
    pub = (w.get("lv") or {}).get("d")
    ens = ensemble_driveway(rec, runs, cfg)
    if pub is None or ens is None:
        return None
    alt = ens if w.get("src") == "radar" else pub
    return {"control": pub, "radar_h0": alt, "max_p": max(pub, alt), "ensemble": ens}


def driveway_fell(truth: dict, t: datetime, cfg) -> bool | None:
    """Whether the gauge's rain reached the site's driveway level at hour t (the levels the card uses, applied to what
    fell). None unless the hour before and the two after, which the level looks at, were all measured."""
    if any(truth.get(t + i * H) is None for i in (-1, 0, 1, 2)):
        return None
    return "driveway" in levels.deterministic_flags(truth, t, cfg)


def load(root: Path, development: bool = False) -> tuple[list[dict], dict, dict]:
    raw = json.loads((root / "obs_raw.json").read_text())[STATION]
    truth = {ts(k): v for k, v in verify.hourly(raw)[0].items()}
    units = unit_of(truth, storms(truth))
    out, seen, n = [], set(), {"issued": 0, "incomplete": 0}
    cfg, runs = Config.load("config.toml"), archive.Archive(root).run_records() if (root / "runs").exists() else {}
    for p in sorted((root / "forecasts").glob("*.jsonl")):
        for line in p.read_text().splitlines():
            rec = json.loads(line)
            t = ts(rec["issued"])
            if (t < START) != development or str(rec.get("calc")) != CALC:
                continue
            n["issued"] += 1
            c = candidates(rec)
            if c is None or c["h0"] in seen:
                n["incomplete"] += 1
                continue
            seen.add(c["h0"])
            out.append({**c, "issued": rec["issued"], "sha256": hashlib.sha256(line.encode()).hexdigest(),
                        "drive": driveway(rec, runs, cfg), "drive_obs": driveway_fell(truth, c["h0"] + H, cfg),
                        "obs": [truth.get(c["h0"] + i * H) for i in range(WIN)]})
    return out, {"truth": truth, "units": units}, n


def lead_rows(recs: list[dict], ctx: dict, lead: int) -> list[dict]:
    """One row per verified hour: the same hours for every method."""
    return [{"t": r["h0"] + lead * H, "u": ctx["units"][r["h0"] + lead * H], "obs": r["obs"][lead], "led": r["led"][lead],
             "drive": r["drive"] if lead == 1 else None, "drive_obs": r["drive_obs"] if lead == 1 else None,
             **{m: r["m"][m][lead] for m in METHODS}} for r in recs if r["obs"][lead] is not None]


def hour_scores(rows: list[dict], m: str, truth: dict) -> dict:
    o = np.array([r["obs"] for r in rows])
    v, p = np.array([r[m][0] for r in rows]), np.array([r[m][1] for r in rows])
    hv, yes, wet = o >= HEAVY, p >= P, o >= WET
    said = {r["t"] for r, y in zip(rows, yes) if y}
    near = lambda t: any(t + d * H in said for d in (-1, 0, 1))      # noqa: E731
    fell = lambda t: any((truth.get(t + d * H) or 0) >= HEAVY for d in (-1, 0, 1))      # noqa: E731
    heavy_u, said_u = {r["u"] for r, x in zip(rows, hv) if x}, {r["u"] for r, y in zip(rows, yes) if y}
    mean = lambda x: float(np.mean(x)) if len(x) else None      # noqa: E731
    return {"n": len(rows), "heavy": int(hv.sum()), "hit": int((yes & hv).sum()), "false": int((yes & ~hv).sum()),
            "hit1": sum(near(r["t"]) for r, x in zip(rows, hv) if x), "false1": sum(not fell(t) for t in said),
            "storm_hit": len(heavy_u & said_u), "storm_n": len(heavy_u), "storm_false": len(said_u - heavy_u),
            "amount_hit": int(((v >= HEAVY) & hv).sum()), "amount_false": int(((v >= HEAVY) & ~hv).sum()),
            "wet": int(wet.sum()), "mae": mean(np.abs(v - o)), "mae_wet": mean(np.abs(v - o)[wet]), "bias_wet": mean((v - o)[wet]),
            "brier": mean((p - hv) ** 2), "brier0": mean((np.where(p <= 0.02, 0, p) - hv) ** 2), "p_sum": float(p.sum()),
            "bins": [(int(x.sum()), mean(p[x]), int(hv[x].sum())) for a, b in zip(BINS, BINS[1:]) for x in [(p >= a) & (p < b)]]}


def middle(x: list[float]) -> float:
    """Position of the peak hour; the middle of tied hours, so a flat model period does not count as its first hour."""
    return float(np.mean([i for i, y in enumerate(x) if y == max(x)]))


def windows(recs: list[dict], ctx: dict) -> list[dict]:
    """Issue hours with a 0.10"+ hour in the next WIN, fully observed: peak timing by amount and by heavy chance."""
    out = []
    for r in recs:
        if any(o is None for o in r["obs"]) or max(r["obs"]) < MOD:
            continue
        pk = middle(r["obs"])
        out.append({"u": ctx["units"][r["h0"] + int(np.argmax(r["obs"])) * H], "obs": r["obs"],
                    **{m: {"amount": abs(middle([v for v, _ in r["m"][m]]) - pk), "chance": abs(middle([p for _, p in r["m"][m]]) - pk),
                           "peak": abs(max(v for v, _ in r["m"][m]) - max(r["obs"]))} for m in METHODS}})
    return out


def drive_scores(rows: list[dict], m: str) -> dict:
    p, o = np.array([r["drive"][m] for r in rows]), np.array([r["drive_obs"] for r in rows], bool)
    yes = p >= DRIVE_P
    return {"n": len(rows), "fell": int(o.sum()), "hit": int((yes & o).sum()), "false": int((yes & ~o).sum()),
            "brier": float(np.mean((p - o) ** 2)), "p_sum": float(p.sum())}


def per_storm(rows: list[dict], ctx: dict) -> list[str]:
    """One line per storm with a 0.10"+ hour or any method's heavy call; everything else together, so nothing is hidden."""
    g, L, rest = group(rows, "u"), [], []
    show = lambda x: any(r["obs"] >= MOD or any(r[m][1] >= P for m in METHODS) for r in x)      # noqa: E731
    pst = lambda t: (t - 8 * H)      # noqa: E731

    def cells(x):
        out = []
        for m in METHODS:
            s = hour_scores(x, m, ctx["truth"])
            err = "" if m == "max_p" else f"; {s['mae_wet']:.3f}\"" if s["mae_wet"] is not None else "; –"
            out.append(f"{s['hit']}/{s['heavy'] - s['hit']}/{s['false']}; {s['brier']:.4f}{err}")
        return " | ".join(out)
    L += ["Each cell: heavy hours caught/missed/false; Brier; amount error on 0.05\"+ hours (not for max_p, whose amount is the control's).", "",
          "| Storm (PST) | Verified hours | Rain | Wettest hour | Heavy hours | " + " | ".join(METHODS) + " |", "|---|---|---|---|---|" + "---|" * len(METHODS)]
    for u, x in sorted(g.items(), key=lambda q: min(r["t"] for r in q[1])):
        if not show(x):
            rest += x
            continue
        wet = [r["t"] for r in x if r["obs"] > 0] or [r["t"] for r in x]
        L.append(f"| {pst(min(wet)):%b %-d %-I %p} to {pst(max(wet) + H):%b %-d %-I %p} | {len(x)} | {sum(r['obs'] for r in x):.2f}\" | {max(r['obs'] for r in x):.2f}\" | {sum(r['obs'] >= HEAVY for r in x)} | {cells(x)} |")
    if rest:
        L.append(f"| All other hours | {len(rest)} | {sum(r['obs'] for r in rest):.2f}\" | {max(r['obs'] for r in rest):.2f}\" | {sum(r['obs'] >= HEAVY for r in rest)} | {cells(rest)} |")
    return L


def report(recs: list[dict], ctx: dict, n: dict, development: bool) -> str:
    L = []
    pr = L.append
    pr(f"# Shadow scoring: {'DEVELOPMENT replay, not evidence' if development else 'prospective results'}\n")
    pr(f"Protocol start {START:%Y-%m-%d %H:%M} UTC. Forecasts {'before' if development else 'since'} it: {n['issued']}; usable for all three methods: {len(recs)}"
       + (f" ({recs[0]['issued'][:16]} to {recs[-1]['issued'][:16]} UTC)" if recs else "") + ".")
    f = lambda x, d=3, s="": "–" if x is None else f"{x:{s}.{d}f}"      # noqa: E731
    verified = 0
    for lead, name in ((0, "Hour in progress (identical for all three by definition)"), (1, "Next full hour")):
        rows = lead_rows(recs, ctx, lead)
        verified += len(rows)
        if not rows:
            continue
        S = {m: hour_scores(rows, m, ctx["truth"]) for m in METHODS}
        c = S["control"]
        diff = {m: sum(any(abs(a - b) >= 0.05 for a, b in zip(r[m], r["control"])) for r in rows) for m in METHODS}
        pr(f"\n## {name}\n\nSame {c['n']} verified hours for every method; {c['heavy']} heavy (0.20\"+) in {c['storm_n']} storms, {c['wet']} at 0.05\"+; radar led {sum(r['led'] for r in rows)}.\n")
        pr("| | " + " | ".join(METHODS) + " |\n|---|" + "---|" * len(METHODS))
        line = lambda t, fn: pr(f"| {t} | " + " | ".join(fn(S[m]) for m in METHODS) + " |")      # noqa: E731
        pr("| Hours differing by 0.05 or more (amount or chance) | " + " | ".join(str(diff[m]) for m in METHODS) + " |")
        line("Heavy hours caught, exact hour", lambda s: f"{s['hit']} of {s['heavy']}")
        line("False alarms, exact hour", lambda s: str(s["false"]))
        line("Heavy hours caught, within 1 h", lambda s: f"{s['hit1']} of {s['heavy']}")
        line("False alarms, none within 1 h", lambda s: str(s["false1"]))
        line("Heavy storms caught", lambda s: f"{s['storm_hit']} of {s['storm_n']}")
        line("Storms or days with only false alarms", lambda s: str(s["storm_false"]))
        amt = lambda t, fn: pr(f"| {t} | {fn(S['control'])} | {fn(S['radar_h0'])} | not scored |")      # noqa: E731
        amt("Heavy by amount: caught / false", lambda s: f"{s['amount_hit']} / {s['amount_false']}")
        amt("Amount error, all hours (in)", lambda s: f(s["mae"], 4))
        amt("Amount error, 0.05\"+ hours (in)", lambda s: f(s["mae_wet"]))
        amt("Amount bias, 0.05\"+ hours (in)", lambda s: f(s["bias_wet"], 3, "+"))
        line("Heavy-chance Brier score", lambda s: f(s["brier"], 4))
        line("Brier, production's 2% radar floor read as 0", lambda s: f(s["brier0"], 4))
        line("Heavy hours expected / observed", lambda s: f"{s['p_sum']:.1f} / {s['heavy']}")
        if lead:
            pr("\nCalibration: hours, mean forecast chance, heavy hours observed\n\n| Chance | " + " | ".join(METHODS) + " |\n|---|" + "---|" * len(METHODS))
            for i, (a, b) in enumerate(zip(BINS, BINS[1:])):
                pr(f"| {a:.0%}–{min(b, 1):.0%} | " + " | ".join(f"{k}, {f(q, 2)}, {h}" for k, q, h in (S[m]["bins"][i] for m in METHODS)) + " |")
            g = group(rows, "u")
            pr("")
            for m in METHODS[1:]:
                br = lambda x, m=m: np.mean([(r[m][1] - (r["obs"] >= HEAVY)) ** 2 - (r["control"][1] - (r["obs"] >= HEAVY)) ** 2 for r in x])      # noqa: E731
                ae = lambda x, m=m: (lambda w: np.mean([abs(r[m][0] - r["obs"]) - abs(r["control"][0] - r["obs"]) for r in w]) if w else None)([r for r in x if r["obs"] >= WET])      # noqa: E731
                (a, b), (d, e) = boot(g, br), boot(g, ae)
                pr(f"- {m} minus control: Brier {f(br(rows), 4, '+')} (95% {f(a, 4, '+')} to {f(b, 4, '+')})" + ("" if m == "max_p" else f"; amount error on 0.05\"+ hours {f(ae(rows), 3, '+')}\" (95% {f(d, 3, '+')} to {f(e, 3, '+')})"))
            pr("\n### By storm\n")
            L.extend(per_storm(rows, ctx))
            dr = [r for r in rows if r["drive"] and r["drive_obs"] is not None]
            pr(f"\n### Driveway-relevant rainfall (separate from heavy hours)\n\nThe card's driveway level: 0.45\"+ in the hour, or 0.25\"+ more than an hour already at 0.20\"+, or 0.80\"+ in three hours. "
               f"It is provisional: rainfall reaching it is not a flood at this address. Called when the share of runs is {DRIVE_P:.0%} or more, as on the card.\n")
            if dr:
                D = {m: drive_scores(dr, m) for m in METHODS}
                pr(f"Same {len(dr)} hours for every method ({len(rows) - len(dr)} left out for all: a run or a neighbouring gauge hour missing); {D['control']['fell']} reached the level.\n")
                pr("| | " + " | ".join(METHODS) + " |\n|---|" + "---|" * len(METHODS))
                for t, fn in (("Hours caught", lambda s: f"{s['hit']} of {s['fell']}"), ("False alarms", lambda s: str(s["false"])),
                              ("Brier score", lambda s: f(s["brier"], 5)), ("Hours expected / observed", lambda s: f"{s['p_sum']:.1f} / {s['fell']}")):
                    pr(f"| {t} | " + " | ".join(fn(D[m]) for m in METHODS) + " |")
                for r in dr:
                    if r["drive_obs"] or any(r["drive"][m] >= DRIVE_P for m in METHODS):
                        pr(f"\n- {r['t'] - 8 * H:%b %-d %-I %p}: gauge {r['obs']:.2f}\", {'reached' if r['drive_obs'] else 'did not reach'} the level; shares " + ", ".join(f"{m} {r['drive'][m]:.0%}" for m in METHODS))
            if not development:
                pr(f"\nReview milestone: {c['heavy']} of {MILESTONE[0]} heavy hours, {c['storm_n']} of {MILESTONE[1]} storms. Reaching it starts a review; it adopts nothing.")
    w = windows(recs, ctx)
    if w:
        pr(f"\n## Peak in the next {WIN} hours\n\nSame {len(w)} issue hours with a 0.10\"+ hour ahead, in {len({r['u'] for r in w})} storms.\n")
        pr("| Mean error | " + " | ".join(METHODS) + " |\n|---|" + "---|" * len(METHODS))
        for k, t in (("amount", "Peak timing, by amount (h)"), ("chance", "Peak timing, by heavy chance (h)"), ("peak", "Peak amount (in)")):
            pr(f"| {t} | " + " | ".join("not scored" if m == "max_p" and k != "chance" else f"{np.mean([r[m][k] for r in w]):.{3 if k == 'peak' else 2}f}" for m in METHODS) + " |")
    if not verified:
        pr("\nNo verified hours yet.")
    return "\n".join(L) + "\n"


def main():
    dev = "--development" in sys.argv
    root, out = (Path(a) for a in [a for a in sys.argv[1:] if not a.startswith("--")][:2])
    recs, ctx, n = load(root, dev)
    out.mkdir(parents=True, exist_ok=True)
    stem = "development" if dev else "prospective"
    # every forecast exactly as scored: production's published hours, the alternatives, and the archive line's fingerprint
    (out / f"{stem}-samples.jsonl").write_text("".join(json.dumps(
        {"issued": r["issued"], "archive_sha256": r["sha256"], "radar_led": r["led"], "ensemble_next_hour": r["ens1"], "methods": r["m"], "driveway_next_hour": r["drive"], "gauge": r["obs"]}) + "\n" for r in recs))
    text = report(recs, ctx, n, dev)
    (out / f"{stem}.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
