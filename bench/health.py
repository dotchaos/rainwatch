"""Collection health: whether the archive is actually getting what the sources publish, judged over successive runs.

A run that executes cleanly and a source that is fresh can still be losing data every hour (issue #57: REFS f24/f48
eas/ffri/prob were rejected for four weeks while every run was green). So each run log carries, per source:

  health          healthy      collection complete this run
                  catching_up  incomplete, but for fewer than DEGRADED_AFTER_RUNS consecutive runs (normal after a
                               slow or interrupted run; the next run picks the rest up)
                  degraded     incomplete for DEGRADED_AFTER_RUNS or more consecutive runs, or published products
                               expired uncollected this run (permanently lost). Runs still succeed; this is the signal.
                  failed       the source crashed or the run was interrupted
  health_reason   plain words: why, since when, how many runs
  incomplete_runs consecutive runs, up to and including this one, with collection incomplete
  incomplete_since start of the first of those runs (None when complete; "at least" when older logs are not on disk)

and the run log's top-level `health` is the worst of them. `python -m bench.health --root <bench-data>` prints the
latest run's health as GitHub annotations and a job summary (the workflow step that does this never fails the run).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

DEGRADED_AFTER_RUNS = 3
LOOKBACK_DAYS = 3                  # earlier run logs read to measure a streak (72 hourly runs)
ORDER = ("healthy", "catching_up", "degraded", "failed")


def _incomplete(prev: dict, source: str) -> bool | None:
    """Was this source's collection incomplete in an earlier run log? None if the log says nothing about it."""
    s = (prev.get("sources") or {}).get(source)
    if s and "collection" in s:
        return s["collection"] != "complete"
    if s is not None:                                                  # collector 1.0 logs
        if source == "refs" and prev.get("refs_stopped_for_time"):
            return True
        if source == "wpc_qpf" and prev.get("wpc_qpf_stopped_for_time"):
            return True
        return s.get("status") not in (None, "ok")
    return None


def previous_runs(root: Path, now, run: str) -> list[dict]:
    """Earlier run logs, newest first (this run's own log is not on disk yet)."""
    out = []
    for d in range(LOOKBACK_DAYS + 1):
        day = root / "runs" / f"{now - timedelta(days=d):%Y/%m/%d}"
        if day.exists():
            for p in day.glob("*.json"):
                if p.stem < run:
                    try:
                        out.append(json.loads(p.read_text()))
                    except (OSError, ValueError):
                        continue
    return sorted(out, key=lambda r: r.get("run", ""), reverse=True)


def assess(log: dict, previous: list[dict], expired: dict[str, int]) -> None:
    """Add health fields to each source in `log['sources']` and the overall `log['health']`."""
    for name, s in log["sources"].items():
        if s.get("execution") in ("crashed", "interrupted"):
            s.update(health="failed", health_reason=f"source {s['execution']}", incomplete_runs=None, incomplete_since=None)
            continue
        if s.get("collection") == "complete":
            n, since, bounded = 0, None, True
        else:
            n, since, bounded = 1, log.get("started"), False
            for prev in previous:
                inc = _incomplete(prev, name)
                if inc is None:
                    continue
                if not inc:
                    bounded = True
                    break
                n, since = n + 1, prev.get("started") or prev.get("run")
            else:
                bounded = not previous
        lost = expired.get(name, 0)
        reasons = []
        if n >= DEGRADED_AFTER_RUNS:
            reasons.append(f"collection incomplete for {n}{'' if bounded else '+'} consecutive runs since "
                           f"{'' if bounded else 'at least '}{since}: {s.get('incomplete_reason')}")
        if lost:
            reasons.append(f"{lost} published product(s) expired uncollected this run (permanently lost)")
        if reasons:
            health = "degraded"
        elif n:
            health, reasons = "catching_up", [f"incomplete this run ({s.get('incomplete_reason')}); "
                                              f"{n} consecutive run(s) so far"]
        else:
            health = "healthy"
        s.update(health=health, health_reason="; ".join(reasons) or None, incomplete_runs=n,
                 incomplete_since=None if not n else (since if bounded else f"at least {since}"))
    states = [s["health"] for s in log["sources"].values()] or ["healthy"]
    log["health"] = max(states, key=ORDER.index)


def latest_run(root: Path) -> dict | None:
    logs = sorted((root / "runs").glob("*/*/*/*.json"))
    return json.loads(logs[-1].read_text()) if logs else None


def report(root: Path) -> int:
    """Print the newest run's health as GitHub annotations and write a job summary. Always returns 0."""
    log = latest_run(root)
    if log is None:
        print("::warning title=bench health::no run log found")
        return 0
    lines = [f"### Benchmark collection health: {log.get('health', 'unknown')}", "",
             f"Run `{log.get('run')}` (collector {log.get('collector_version')})", "",
             "| source | health | execution | collection | consecutive incomplete runs | reason |", "|---|---|---|---|---|---|"]
    for name, s in log.get("sources", {}).items():
        h = s.get("health", "unknown")
        lines.append(f"| {name} | {h} | {s.get('execution')} | {s.get('collection')} | {s.get('incomplete_runs')} | "
                     f"{s.get('health_reason') or ''} |")
        if h == "degraded":
            print(f"::warning title=bench {name} degraded::{s.get('health_reason')}")
        elif h == "failed":
            print(f"::error title=bench {name} failed::{s.get('health_reason')}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    sys.exit(report(Path(ap.parse_args().root)))
