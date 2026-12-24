"""Collection health over successive runs (issue #57): persistent partial collection is "degraded" even when every
run executes cleanly and every source is fresh."""
import json
from datetime import datetime, timedelta, timezone

from bench import health

UTC = timezone.utc
NOW = datetime(2026, 12, 24, 15, 30, tzinfo=UTC)


def runlog(t, refs="complete", execution="ok", reason="listing or retrieval failures"):
    return {"run": f"{t:%Y%m%dT%H%M%SZ}", "started": t.isoformat(), "collector_version": "1.2",
            "sources": {"refs": {"execution": execution, "collection": refs,
                                 "incomplete_reason": None if refs == "complete" else reason},
                        "wpc_qpf": {"execution": "ok", "collection": "complete", "incomplete_reason": None}}}


def write_history(root, states):
    """states: oldest first, one per hour before NOW."""
    for i, st in enumerate(states):
        t = NOW - timedelta(hours=len(states) - i)
        p = root / "runs" / f"{t:%Y/%m/%d}" / f"{t:%Y%m%dT%H%M%SZ}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(runlog(t, st)))


def assess(root, current, expired=None):
    log = runlog(NOW, current)
    health.assess(log, health.previous_runs(root, NOW, log["run"]), expired or {})
    return log


def test_persistent_partial_collection_is_degraded_although_runs_succeed(tmp_path):
    write_history(tmp_path, ["complete", "incomplete", "incomplete"])
    log = assess(tmp_path, "incomplete")
    r = log["sources"]["refs"]
    assert r["health"] == "degraded" and r["incomplete_runs"] == 3 and log["health"] == "degraded"
    assert r["incomplete_since"] == (NOW - timedelta(hours=2)).isoformat()
    assert "3 consecutive runs" in r["health_reason"] and "listing or retrieval failures" in r["health_reason"]
    assert log["sources"]["wpc_qpf"]["health"] == "healthy"


def test_short_incomplete_spell_is_catching_up_and_completion_resets(tmp_path):
    write_history(tmp_path, ["incomplete", "incomplete", "complete", "incomplete"])
    log = assess(tmp_path, "incomplete")
    assert log["sources"]["refs"]["health"] == "catching_up" and log["sources"]["refs"]["incomplete_runs"] == 2
    assert assess(tmp_path, "complete")["sources"]["refs"]["health"] == "healthy"


def test_streak_longer_than_the_logs_on_disk_says_at_least(tmp_path):
    write_history(tmp_path, ["incomplete"] * 5)
    r = assess(tmp_path, "incomplete")["sources"]["refs"]
    assert r["health"] == "degraded" and r["incomplete_runs"] == 6 and r["incomplete_since"].startswith("at least")


def test_expiry_is_degraded_even_in_a_complete_run(tmp_path):
    log = assess(tmp_path, "complete", expired={"refs": 24})
    assert log["sources"]["refs"]["health"] == "degraded" and "24 published" in log["sources"]["refs"]["health_reason"]


def test_crash_is_failed(tmp_path):
    log = runlog(NOW, "incomplete", execution="crashed")
    health.assess(log, [], {})
    assert log["sources"]["refs"]["health"] == "failed" and log["health"] == "failed"


def test_collector_1_0_logs_count_toward_the_streak(tmp_path):
    for i in (2, 1):
        t = NOW - timedelta(hours=i)
        p = tmp_path / "runs" / f"{t:%Y/%m/%d}" / f"{t:%Y%m%dT%H%M%SZ}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"run": f"{t:%Y%m%dT%H%M%SZ}", "started": t.isoformat(), "refs_stopped_for_time": True,
                                 "sources": {"refs": {"status": "ok"}}}))
    assert assess(tmp_path, "incomplete")["sources"]["refs"]["health"] == "degraded"


def test_report_annotates_degraded_and_writes_summary(tmp_path, monkeypatch, capsys):
    write_history(tmp_path, ["incomplete", "incomplete"])
    log = assess(tmp_path, "incomplete")
    p = tmp_path / "runs" / f"{NOW:%Y/%m/%d}" / f"{log['run']}.json"
    p.write_text(json.dumps(log))
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert health.report(tmp_path) == 0
    out = capsys.readouterr().out
    assert "::warning title=bench refs degraded::" in out and "health: degraded" in summary.read_text()
