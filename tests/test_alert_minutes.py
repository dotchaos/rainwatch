"""Official alert times keep their minutes (Dec 26 2026: a Flood Advisory until 12:30 PM was shown as "Until noon")."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from rainwatch import card

TZ = ZoneInfo("America/Los_Angeles")
T0 = datetime.fromisoformat("2026-12-26T17:00:00+00:00")


@pytest.mark.parametrize("iso, text", [
    ("2026-12-26T12:30:00-08:00", "12:30 PM"), ("2026-12-26T20:30:00+00:00", "12:30 PM"),
    ("2026-12-26T12:00:00-08:00", "noon"), ("2026-12-26T13:00:00-08:00", "1 PM"),
    ("2026-12-26T12:05:00-08:00", "12:05 PM"), ("2026-12-27T00:15:00-08:00", "12:15 AM Sun"),
    ("2026-12-27T00:00:00-08:00", "midnight Sun"), ("2026-12-26T08:23:00-08:00", "8:23 AM"), (None, None)])
def test_minutes_are_kept(iso, text):
    assert card._alert_time(iso, T0, TZ) == text


def test_the_flood_advisory_as_issued():
    a = {"event": "Flood Advisory", "onset": "2026-12-26T08:23:00-08:00", "ends": "2026-12-26T12:30:00-08:00",
         "expires": "2026-12-26T12:30:00-08:00"}
    s, = card.alert_spans({"alerts": [a]}, T0, TZ)
    assert (s["endsText"], s["expiresText"], s["ends"]) == ("12:30 PM", "12:30 PM", a["ends"])
    assert s["endHour"] == 4        # placement on the card's hours is unchanged: still in force through the noon hour
