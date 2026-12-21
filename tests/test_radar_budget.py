"""Radar fetch time budget (Dec 21 2026): IEM stalled on connect, each frame cost minutes of retries, and four
update runs hit the 12-minute job limit before publishing (three in a row during rain). The search must stop at its
budget and hand back an error, so the run continues on the existing no-radar path."""
from datetime import datetime

import requests

from rainwatch.model import UTC
from rainwatch.sources import radar

NOW = datetime(2026, 12, 21, 16, 2, tzinfo=UTC)


class StalledSession:
    """Every GET 'takes' 50 s on a fake clock and then fails to connect."""

    def __init__(self, clock):
        self.clock, self.calls = clock, []

    def get(self, url, timeout=None):
        self.calls.append((url, timeout))
        self.clock.t += 50
        raise requests.ConnectionError("connect timed out")


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_stops_at_budget_and_reports_it():
    clock = Clock()
    s = StalledSession(clock)
    frames, errs = radar.fetch_frames(s, 37.761, -122.415, 1.4, NOW, want=5, span_min=30,
                                      budget_s=120, clock=clock)
    assert frames == []
    assert len(s.calls) == 3                     # 0, 50, 100 s started; 150 s > budget stops the search
    assert errs[-1].startswith("gave up after 120 s")
    assert all(to[0] <= 10 for _, to in s.calls)  # short connect timeout
