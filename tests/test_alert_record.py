"""Triggered, delivered and undelivered alerts are recorded apart (#71). On Dec 29 2026 push was off, and the state
still said the 7:03 PM heavy-rain alert was `sent`."""
import json
from datetime import datetime, timedelta

from rainwatch import alerts, archive
from rainwatch.config import Config
from rainwatch.model import UTC

NOW = datetime(2026, 12, 30, 3, 3, tzinfo=UTC)
PEAK = datetime(2026, 12, 30, 3, 0, tzinfo=UTC)


class Post:
    def __init__(self, fail=False):
        self.fail, self.n = fail, 0

    def post(self, *a, **k):
        self.n += 1
        if self.fail:
            raise ConnectionError("topic secret-topic unreachable")
        return self

    def raise_for_status(self):
        pass


def report(p=0.85, ids=("urn:1",)):
    return {"rows": [{"t": PEAK.isoformat(), "p_heavy": p, "mid": 0.31, "tier": "Heavy", "label": "Tue 7 PM", "basis": "Radar"}],
            "total": {"mid": 2.05, "lo": 1.5, "hi": 2.6, "through": "Fri 8 PM"},
            "alerts": [{"id": i, "event": "Flood Advisory", "headline": "x"} for i in ids]}


def run(cfg, session, state=None, now=NOW):
    st, ev = {} if state is None else state, []
    alerts.send(alerts.decide(report(), st, now, cfg), st, now, cfg, session, ev)
    return st, ev


def cfg_with(topic):
    c = Config(); c.ntfy_topic = topic
    return c


def test_push_off_is_triggered_but_never_delivered():
    s = Post(); st, ev = run(cfg_with(None), s)
    assert s.n == 0 and {e["kind"] for e in ev} == {"heavy", "nws"}
    assert all(e["outcome"] == "disabled" and e["delivered"] is None and e["triggered"] == NOW.isoformat() for e in ev)
    assert st["heavy"]["triggered"] == NOW.isoformat() and st["heavy"]["delivered"] is None and "sent" not in st["heavy"]


def test_delivered_and_failed_are_distinct_and_only_failure_retries():
    cfg = cfg_with("secret-topic")
    st, ev = run(cfg, Post())
    assert all(e["outcome"] == "delivered" and e["delivered"] for e in ev) and st["heavy"]["delivered"]
    assert run(cfg, Post(), st, NOW + timedelta(minutes=15))[1] == []           # deduplicated, as before
    st, ev = run(cfg, Post(fail=True))
    assert all(e["outcome"] == "failed" and e["delivered"] is None for e in ev) and "heavy" not in st
    assert "secret-topic" not in json.dumps(ev)                                 # the archive is public
    assert len(run(cfg, Post(), st, NOW + timedelta(minutes=15))[1]) == 2       # tried again


def test_old_state_still_deduplicates():
    st = {"heavy": {"peak": PEAK.isoformat(), "p": 0.85, "sent": (NOW - timedelta(minutes=15)).isoformat()}, "nws_seen": ["urn:1"]}
    assert alerts.decide(report(), st, NOW, Config()) == []


def test_archive_appends_one_line_per_alert(tmp_path):
    arc = archive.Archive(tmp_path)
    arc.record_alerts([], NOW)
    assert not (tmp_path / "alerts").exists()
    _, ev = run(cfg_with(None), Post())
    arc.record_alerts(ev, NOW); arc.record_alerts(ev, NOW)
    rows = [json.loads(x) for x in (tmp_path / "alerts" / "2026-12.jsonl").read_text().splitlines()]
    assert len(rows) == 4 and {r["outcome"] for r in rows} == {"disabled"}
