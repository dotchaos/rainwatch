"""Read-only (plan step 4): how long a radar frame takes to reach the published page, from recent live runs.

    python tools/publish_latency.py NOW_JSONL [NOW_JSONL ...] --out replay/data/latency.json [--runs 200]

Pairs each successful update run (GitHub Actions API via `gh`) with the fast-cycle record it made (data/now: frame
time and generation time; the record generated inside the run). Publish time = when the run's deploy step finished
(the retry step when the first attempt failed). Per run:
  frame -> generated    frame age when the cycle read it (IEM delivery + the frame search)
  generated -> published   the rest of the run until the page was live
  frame -> published    the total: what usable warning time must subtract
Reported as median, p75, p90 (minutes). Usable warning time in the shadow scoring is warning minus this total.
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
from datetime import datetime
from pathlib import Path

REPO = "dotchaos/rainwatch"


def gh(path: str):
    return json.loads(subprocess.check_output(["gh", "api", path]))


def pct(xs, q):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))], 1) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("now", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", type=int, default=200)
    a = ap.parse_args()
    recs = [json.loads(x) for f in a.now for x in open(f) if x.strip()]
    recs = [(datetime.fromisoformat(r["generated"]), datetime.fromisoformat(r["frameTime"]), r) for r in recs if r.get("frameTime")]
    runs, page = [], 1
    while len(runs) < a.runs:
        got = gh(f"repos/{REPO}/actions/workflows/update.yml/runs?status=success&per_page=100&page={page}")["workflow_runs"]
        if not got:
            break
        runs += got
        page += 1
    rows = []
    for run in runs[:a.runs]:
        steps = gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs")["jobs"][0]["steps"]
        by = {s["name"]: s for s in steps}
        dep = next((s for s in steps if s["name"].startswith("Retry publish") and s["conclusion"] == "success"), None) or \
            next((s for s in steps if s["name"] == "Run actions/deploy-pages@v4" and s["conclusion"] == "success"), None)
        if not dep or not dep.get("completed_at"):
            continue
        start = datetime.fromisoformat(run["run_started_at"].replace("Z", "+00:00"))
        pub = datetime.fromisoformat(dep["completed_at"].replace("Z", "+00:00"))
        mine = [(g, f) for g, f, _ in recs if start <= g <= pub]
        if not mine:
            continue
        g, f = mine[-1]
        mode = "fast" if (by.get("Fast cycle (observed radar now)") or {}).get("conclusion") == "success" else "full"
        rows.append({"run": run["id"], "mode": mode, "frame": f.isoformat(), "generated": g.isoformat(), "published": pub.isoformat(),
                     "frame_to_generated": (g - f).total_seconds() / 60, "generated_to_published": (pub - g).total_seconds() / 60,
                     "frame_to_published": (pub - f).total_seconds() / 60})
    out = {"runs": len(rows), "from": min(r["published"] for r in rows), "to": max(r["published"] for r in rows)}
    for k in ("frame_to_generated", "generated_to_published", "frame_to_published"):
        xs = [r[k] for r in rows]
        out[k] = {"median": round(statistics.median(xs), 1), "p75": pct(xs, 0.75), "p90": pct(xs, 0.9), "max": round(max(xs), 1)}
    out["by_mode"] = {m: {"runs": sum(r["mode"] == m for r in rows),
                          "frame_to_published_median": round(statistics.median([r["frame_to_published"] for r in rows if r["mode"] == m]), 1)}
                      for m in ("fast", "full") if any(r["mode"] == m for r in rows)}
    out["rows"] = rows
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
