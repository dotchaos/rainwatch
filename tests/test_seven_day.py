"""Seven-day coverage: daily rows and Next rain through the seventh local day, with native resolution, explicit
source coverage and calendar-day boundaries; the hourly (72 h), protection (6 h) and hazard horizons unchanged."""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from rainwatch import card, native
from tests.test_native import CFG, H0, INIT, NOW, _card, dry, model

LOCAL_END = datetime(2026, 12, 7, 8, tzinfo=H0.tzinfo)       # end of the seventh local day (Sun Dec 6, PST)


def _rain_on(day: int, inches=0.3):
    """inches over the 12-18 UTC native step (4-10 AM PST) of Dec `day`, for every member."""
    return lambda m, s0, d: inches if (s0.day == day and s0.hour == 12) else 0.0


def test_seven_daily_rows_through_the_seventh_local_day():
    parts = [model("ens:ecmwf_ifs025", 4, _rain_on(6), hours=200), model("ens:gfs_seamless", 3, _rain_on(6), hours=200),
             model("ens:icon_seamless", 2, _rain_on(6), hours=200)]
    rep, c = _card(parts)
    assert c["stripDays"] == 7 and len(c["days"]) == 7
    assert [d["label"] for d in c["days"]][:2] == ["Today", "Tomorrow"] and c["days"][6]["label"] == "Sunday"
    end = int((LOCAL_END - H0).total_seconds() // 3600)
    assert max(r["endHour"] for r in c["rainHours"]) <= end
    assert c["days"][6]["rainIn"] == 0.3 and c["days"][6]["description"].startswith("Rain")
    assert c["days"][6]["coverage"] == {"models": ["ECMWF", "GFS", "ICON"], "runs": 9, "configuredModels": 3, "reducedCoverage": False}
    # day 7 lies in the 6-hour region: its intervals are 6 hours, and the rain is one whole native step
    sunday = [v for v in rep["intervals"] if datetime.fromisoformat(v["start"]) >= datetime(2026, 12, 6, 8, tzinfo=H0.tzinfo)]
    assert sunday and {v["hours"] for v in sunday} == {6}


def test_horizons_unchanged_by_the_seven_days():
    # rain only on day 7: no gear hour, no hazard, the six-hour window untouched; Next rain finds it
    parts = [model("ens:ecmwf_ifs025", 4, _rain_on(6), hours=200), model("ens:gfs_seamless", 3, _rain_on(6), hours=200)]
    rep, c = _card(parts)
    assert c["hazard"] == "none"
    assert all(x["endHour"] <= 72 for x in (c.get("timeline") or {}).get("intervals", []))           # the gear timeline stays 72 hours
    assert len(c["protection"]) == card.PROTECT_STARTS and all(p["toHour"] - p["fromHour"] <= 6 for p in c["protection"])
    assert c["protection"][0]["rainJacket"] is None                                # no Rain jacket in the next six hours


def test_a_run_that_ends_inside_the_week_is_reduced_coverage_not_missing():
    # an ECMWF 06/18 UTC run ends at 144 h (here Dec 6 12 UTC, Sun 4 AM PST): Sunday's total cannot include it
    e = model("ens:ecmwf_ifs025", 4, _rain_on(6), hours=144)
    g = model("ens:gfs_seamless", 3, _rain_on(6), hours=200)
    rep, c = _card([e, g])
    sun = c["days"][6]
    assert sun["coverage"]["models"] == ["GFS"] and sun["coverage"]["reducedCoverage"] and sun["coverage"]["runs"] == 3
    assert sun["rainIn"] == 0.3                                                     # GFS alone, never ECMWF as dry
    late = [v for v in rep["intervals"] if datetime.fromisoformat(v["start"]) >= INIT + timedelta(hours=144)]
    assert late and all(v["models"] == {"GFS": 3} and v["reducedCoverage"] for v in late)
    assert not c.get("unknownHours")                                                # reduced coverage is not missing


def test_an_incomplete_final_day_is_unknown_never_dry():
    # every run ends at 06 UTC Dec 7 (162 h; 10 PM Sun PST): the last two hours of day 7 have no forecast
    parts = [model("ens:ecmwf_ifs025", 4, dry, hours=162), model("ens:gfs_seamless", 3, dry, hours=162)]
    rep, c = _card(parts)
    last = c["days"][6]
    assert last["description"] == "Rain forecast incomplete" and "rainIn" not in last
    gaps = c["unknownHours"]
    end = int((LOCAL_END - H0).total_seconds() // 3600)
    assert gaps[-1]["endHour"] == end and gaps[-1]["startHour"] == end - 2
    assert c["days"][5]["description"] != "Rain forecast incomplete" and c["days"][5].get("rainIn") is not None


def test_calendar_day_allocation_on_day_seven():
    # 6-hour ICON step 06-12 UTC Dec 6 straddles local midnight (Sat 10 PM-Sun 4 AM): 4/6 of it is Sunday's
    i = model("ens:icon_seamless", 2, lambda m, s0, d: 0.6 if (s0.day == 6 and s0.hour == 6) else 0.0, hours=200)
    g = model("ens:gfs_seamless", 2, dry, hours=200)
    rep, c = _card([i, g])
    sun = next(x for x in rep["strip_days"] if x["date"] == "2026-12-06")
    shares = {(a["model"], a["start"]): a["shareInDay"] for a in sun["allocation"]}
    assert shares[("ICON", "2026-12-06T06:00:00+00:00")] == pytest.approx(0.667, abs=1e-3)
    assert sun["total"]["p50"] == pytest.approx(0.2)                               # median of 0.4 (ICON) and 0 (GFS)
