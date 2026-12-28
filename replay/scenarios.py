"""Regression scenarios: Dec 26 (the southward shift) and Nov 18 (the burst that flooded the street).

They are regression guards, not validation: their outcomes are known and named in the approved plan, so no parameter
may be chosen to reproduce them (Dec 27). Each run prints the issue-by-issue sequence for its window next to the
truth, and `fixtures/<slug>.json` keeps the sequence of the code at the time it was recorded, so a later step shows
exactly what changed. The plan's checks are listed with the step from which they apply; none applies before step 2.

    python -m replay.scenarios replay_out.json [--record]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .score import TRUTH, WET, truth_series

PST = timezone(timedelta(hours=-8))
FIX = Path(__file__).parent / "fixtures"
SCENARIOS = {
    "Dec 26": {"window": ("2026-12-26T15:00:00+00:00", "2026-12-26T23:30:00+00:00"),
               "checks": [   # (applies from step, check) — the approved plan's Dec 26 acceptance table
                   (2, "11:00 AM – 12:40 PM: motion switches between radar and steering 2 or fewer times"),
                   (5, "7:25 AM: easing enough to go outside, window ending by 8:25 or withdrawn before then"),
                   (5, "by 10:40 AM: heavy rain approaching or band strengthening (rain reached 0.20 in/h at 10:50)"),
                   (5, "by 11:47 AM: observed lighter at the block with heavier rain to the south; predicted heaviest passed"),
                   (5, "11:45 AM – 12:30 PM: the 11:40 development not reversed by one new frame"),
                   (5, "12:00 – 2:00 PM: no heavy rain approaching unless heavy echo on the track in two consecutive frames"),
                   (5, "1:10 – 2:35 PM: drizzle reported as light rain, never dry"),
                   (5, "2:40 PM: any go-outside window ends before rain returns at 4:35 PM or is withdrawn as it approaches")]},
    "Nov 18": {"window": ("2026-11-18T16:00:00+00:00", "2026-11-18T19:30:00+00:00"),
               "checks": [
                   (5, "the 9:55–10:25 AM burst flagged as heavy rain approaching at least 15 minutes ahead"),
                   (5, "no easing development standing during the burst")]},
}
SHOW = (15, 30, 60, 90)


def sequence(replay: dict, name: str) -> list[dict]:
    a, b = (datetime.fromisoformat(x) for x in SCENARIOS[name]["window"])
    leads, iss = replay["leads_min"], replay["storms"][name]["issues"]
    rows = []
    for k in sorted(iss):
        t = datetime.fromisoformat(k)
        if a <= t <= b:
            r = iss[k]
            rows.append({"t": k, "m": r["m"][:5], "dbz": r.get("dbz"),
                         **({"pw": [r["pw"][leads.index(L)] for L in SHOW], "md": [r["md"][leads.index(L)] for L in SHOW]}
                            if "pw" in r else {})})
    return rows


def markdown(replay: dict, truth: dict) -> str:
    out = []
    for name, sc in SCENARIOS.items():
        if name not in replay["storms"]:
            continue
        tr = truth_series(truth[name]["mrms"])
        base = FIX / f"{name.lower().replace(' ', '')}.json"
        old = {r["t"]: r for r in json.loads(base.read_text())} if base.exists() else {}
        out += [f"## {name}", "", "| frame (PST) | truth now (in/h) | P(wet) +15/+30/+60/+90 | median rate +15/+30 (in/h) | motion | vs fixture |",
                "|---|---|---|---|---|---|"]
        for r in sequence(replay, name):
            t = datetime.fromisoformat(r["t"])
            v = tr.get(t)
            m = r["m"]
            mv = f"{m[1]} {m[2]}, {m[3]:.0f} km/h toward {m[4]}°" if m[0] else "unknown"
            pw = " / ".join(f"{x:.2f}" for x in r["pw"]) if "pw" in r else "no extrapolation"
            md = " / ".join(f"{x:.2f}" for x in r["md"][:2]) if "md" in r else ""
            same = "" if not old else ("same" if old.get(r["t"]) == r else "**changed**")
            out.append(f"| {t.astimezone(PST):%-I:%M %p} | {'' if v is None else f'{v:.2f}'}{' wet' if v is not None and v >= WET else ''} "
                       f"| {pw} | {md} | {mv} | {same} |")
        out += ["", "Checks from the approved plan (regression guards; they apply from the step shown):", ""]
        out += [f"- step {s}: {c}" for s, c in sc["checks"]]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--record", action="store_true", help="write the current sequences as the fixtures")
    ap.add_argument("--md", default="replay_scenarios.md")
    a = ap.parse_args()
    from .gate import select
    rep = select(json.loads(Path(a.replay).read_text()))
    truth = json.loads(TRUTH.read_text())["storms"]
    if a.record:
        FIX.mkdir(exist_ok=True)
        for name in SCENARIOS:
            if name in rep["storms"]:
                (FIX / f"{name.lower().replace(' ', '')}.json").write_text(json.dumps(sequence(rep, name), indent=0))
    Path(a.md).write_text(markdown(rep, truth))
    print(Path(a.md).read_text())
