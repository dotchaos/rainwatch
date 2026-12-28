"""Observed rain at the gauge for the card (rainwatch/observed.py)."""
from datetime import datetime, timedelta, timezone

from rainwatch.observed import observed

UTC = timezone.utc
NOW = datetime(2026, 12, 28, 20, 30, tzinfo=UTC)          # 12:30 PM PST


def hist(days: dict[int, list[float]]):
    """Hourly totals for local days before today (k days back), each a list of hourly values from local midnight."""
    out = {}
    for k, vals in days.items():
        start = datetime(2026, 12, 28, 8, tzinfo=UTC) - timedelta(days=k)   # local midnight, k days back
        for i, v in enumerate(vals):
            out[(start + timedelta(hours=i)).isoformat()] = v
    return {"SFOC1": out}


def test_wet_dry_unknown_days_and_today_so_far():
    h = hist({3: [0.0] * 24, 2: [0.02] + [0.0] * 23, 1: [0.0] * 10, 0: [0.1, 0.2] + [0.0] * 2})
    o = observed(h, [], "SFOC1", "America/Los_Angeles", NOW, 0.01)
    assert [d["wet"] for d in o["recentDays"]] == [False, True, None]       # 10 hours reported and dry: unknown
    assert o["observedToday"]["in"] == 0.3 and o["observedToday"]["hours"] == 4


def test_no_station_or_history():
    assert observed({}, [], None, "America/Los_Angeles", NOW, 0.01) == {}
    o = observed({}, [], "SFOC1", "America/Los_Angeles", NOW, 0.01)
    assert all(d["wet"] is None for d in o["recentDays"]) and "observedToday" not in o
