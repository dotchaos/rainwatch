"""Step 2 tuning: pick the motion-tracking parameters on the tune storms only, then report the pick on the holdout
and regression storms. The rule was fixed before any tuning run (Dec 27):

  1. Forecast accuracy first: lowest mean wet Brier at 15, 30, 45 and 60 min on the tune storms.
  2. Never at the expense of what production already recognised on the tune storms: arrivals recognised
     at all, and cessations recognised stably, no fewer.
  3. Responsive to genuine changes: at least 90% of sustained changes in storm motion followed within one frame.
  4. Ties (within 0.001 Brier): fewer 60-minute swings.
Motion-vector stability (jumps) is reported, not optimised. Production (the stateless nowcast, unchanged) is eligible: if nothing
beats it, the answer is to keep it. Round 2 (estimator alternatives, E-*) was declared after round 1 and is picked by
the same rule.

    python -m replay.tune replay_grid.json [--md tune.md]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .gate import PRODUCTION, select
from .score import TRUTH, _f, score

ACC_LEADS = ("15", "30", "45", "60")
DEC26_SHIFT = ("2026-12-26T19:00:00+00:00", "2026-12-26T20:40:00+00:00")   # 11:00 AM – 12:40 PM PST


def acc(S: dict) -> float:
    return sum(S["lead"][k]["wet"]["brier"] for k in ACC_LEADS) / len(ACC_LEADS)


def source_switches(rep: dict, a: str, b: str) -> int:
    iss = rep["storms"].get("Dec 26", {}).get("issues", {})
    ks = sorted(k for k in iss if a <= k <= b)
    return sum(iss[x]["m"][1] != iss[y]["m"][1] for x, y in zip(ks, ks[1:]))


def main(path: str, md: str):
    raw = json.loads(Path(path).read_text())
    truth = json.loads(TRUTH.read_text())["storms"]
    names = list(raw["params"])
    res = {v: score(select(raw, v), truth) for v in names}
    ref = res[PRODUCTION]["sets"]["tune"]
    rows, ok = [], []
    for v in names:
        S = res[v]["sets"]["tune"]
        rp = S["responsiveness"]
        resp = rp["within_1"] / rp["changes"] if rp["changes"] else 1.0
        passes = (S["transitions"]["arrival"]["first"] >= ref["transitions"]["arrival"]["first"]
                  and S["transitions"]["cessation"]["stable"] >= ref["transitions"]["cessation"]["stable"]
                  and resp >= 0.9)
        rows.append((v, acc(S), S, resp, passes))
        if passes:
            ok.append((round(acc(S), 3), S["stability"]["swing60"], v))
    pick = min(ok)[2] if ok else None
    L = ["# Step 2 tuning (tune storms only)", "",
         "| variant | mean wet Brier 15–60 | arrivals seen / stable | cessations stable | followed within 1 frame | motion jumps | swings | eligible |",
         "|---|---|---|---|---|---|---|---|"]
    for v, a_, S, resp, passes in sorted(rows, key=lambda r: r[1]):
        tr = S["transitions"]
        L.append(f"| {'**' + v + '**' if v == pick else v} | {a_:.4f} | {tr['arrival']['first']} / {tr['arrival']['stable']} | "
                 f"{tr['cessation']['stable']} | {resp:.0%} | {_f(S['stability']['motion_jump'])} | "
                 f"{_f(S['stability']['swing60'])} | {'yes' if passes else 'no'} |")
    L += ["", f"Pick: **{pick}** {raw['params'].get(pick)}", ""]
    for v in [x for x in dict.fromkeys((PRODUCTION, pick)) if x]:
        rep = select(raw, v)
        L += [f"## {v}: all roles", "", "| set | mean wet Brier 15–60 | Brier 5 / 30 / 60 / 120 | arrivals seen / stable / never | "
              "cessations stable | heavy POD/FAR 30 | jumps | swings | changes followed within 1 |", "|---|---|---|---|---|---|---|---|---|"]
        for name, S in res[v]["sets"].items():
            b = [S["lead"][k]["wet"]["brier"] for k in ("5", "30", "60", "120")]
            tr, rp, h = S["transitions"], S["responsiveness"], S["lead"]["30"]["heavy"]
            L.append(f"| {name} | {acc(S):.4f} | {' / '.join(_f(x) for x in b)} | {tr['arrival']['first']} / "
                     f"{tr['arrival']['stable']} / {tr['arrival']['never']} | {tr['cessation']['stable']} of {tr['cessation']['n']} | "
                     f"{_f(h['pod'])} / {_f(h['far'])} | {_f(S['stability']['motion_jump'])} | {_f(S['stability']['swing60'])} | "
                     f"{rp['within_1']} of {rp['changes']} |")
        L += ["", f"Dec 26, 11:00 AM – 12:40 PM: radar/steering switches {source_switches(rep, *DEC26_SHIFT)}", ""]
    Path(md).write_text("\n".join(L) + "\n")
    print(Path(md).read_text())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--md", default="replay_tune.md")
    a = ap.parse_args()
    main(a.replay, a.md)
