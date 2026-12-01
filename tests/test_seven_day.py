"""Seven-day coverage (PR #54): Looking ahead shows seven future local days (the card's daily rows run from today,
hidden on the card, through the seventh future day: `stripDays` 8); Next rain searches seven local days from today
(`nextRainDays` 7). Native resolution, explicit source coverage and calendar-day boundaries as before; the hourly
(72 h), protection (6 h) and hazard horizons unchanged. ECMWF values past the reported run's documented end are not
pooled (their provenance is unresolved)."""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from rainwatch import card, native
from tests.test_native import H0, INIT, NOW, _card, dry, model

DAY8_END = datetime(2026, 12, 8, 8, tzinfo=H0.tzinfo)        # end of Mon Dec 7, the seventh future day (PST)


def _rain_on(day: int, inches=0.3):
    """inches over the 12-18 UTC native step (4-10 AM PST) of Dec `day`, for every member."""
    return lambda m, s0, d: inches if (s0.day == day and s0.hour == 12) else 0.0


def _three(amount, hours=220):
    return [model("ens:ecmwf_ifs025", 4, amount, hours=hours), model("ens:gfs_seamless", 3, amount, hours=hours),
            model("ens:icon_seamless", 2, amount, hours=hours)]


def test_seven_future_days():
    rep, c = _card(_three(_rain_on(7)))
    assert c["stripDays"] == 8 and c["nextRainDays"] == 7 and len(c["days"]) == 8
    assert [d["label"] for d in c["days"]] == ["Today", "Tomorrow", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Monday"]
    end = int((DAY8_END - H0).total_seconds() // 3600)
    assert max(r["endHour"] for r in c["rainHours"]) <= end and c["rainHours"]
    mon = c["days"][7]
    assert mon["rainIn"] == 0.3 and mon["description"].startswith("Rain")
    assert mon["coverage"] == {"models": ["ECMWF", "GFS", "ICON"], "runs": 9, "configuredModels": 3, "reducedCoverage": False}
    late = [v for v in rep["intervals"] if datetime.fromisoformat(v["start"]) >= datetime(2026, 12, 7, 8, tzinfo=H0.tzinfo)]
    assert late and {v["hours"] for v in late} == {6}                  # the seventh future day: 6-hour intervals


def test_horizons_unchanged():
    rep, c = _card(_three(_rain_on(7)))
    assert c["hazard"] == "none"
    assert all(x["endHour"] <= 72 for x in (c.get("timeline") or {}).get("intervals", []))
    assert len(c["protection"]) == card.PROTECT_STARTS and all(p["toHour"] - p["fromHour"] <= 6 for p in c["protection"])
    assert c["protection"][0]["rainJacket"] is None


def test_ecmwf_past_its_runs_documented_end_is_not_pooled():
    # a 06 UTC ECMWF run (144 h) served for 300 h: the hours past 06 UTC + 144 h are excluded from pooling
    e = model("ens:ecmwf_ifs025", 4, _rain_on(7), init=INIT - timedelta(hours=6), start=INIT - timedelta(hours=6), hours=300)
    native.trim_to_run(e, NOW)
    end = INIT - timedelta(hours=6) + timedelta(hours=144)
    assert e.trimmed["after"] == end.isoformat() and e.trimmed["hours"] == 300 - 144
    assert max(e.members) == end - timedelta(hours=1)
    g, i = model("ens:gfs_seamless", 3, _rain_on(7), hours=220), model("ens:icon_seamless", 2, _rain_on(7), hours=220)
    rep, c = _card([e, g, i])
    late = [v for v in rep["intervals"] if datetime.fromisoformat(v["start"]) >= end]
    assert late and all("ECMWF" not in v["models"] and v["reducedCoverage"] and v["members"] == 5 for v in late)
    mon = c["days"][7]
    # GFS and ICON carry the day: reduced coverage, never missing or dry
    assert mon["coverage"] == {"models": ["GFS", "ICON"], "runs": 5, "configuredModels": 3, "reducedCoverage": True}
    assert mon["rainIn"] == 0.3 and not c.get("unknownHours")
    note = next(x for x in rep["schedules"] if x["model"] == "ECMWF")
    assert note["usedUntil"] == end.isoformat() and note["excludedHours"] == 156


def test_unknown_ecmwf_run_time_is_cut_at_the_short_runs_end():
    e = model("ens:ecmwf_ifs025", 2, dry, hours=300)
    e.init = None
    native.trim_to_run(e, NOW)
    assert e.trimmed and datetime.fromisoformat(e.trimmed["after"]) == native.init_of(e, NOW) + timedelta(hours=144)


def test_other_models_are_not_trimmed():
    g = model("ens:gfs_seamless", 2, dry, hours=300)
    native.trim_to_run(g, NOW)
    assert getattr(g, "trimmed", None) is None and len(g.members) == 300


def test_an_incomplete_final_day_is_unknown_never_dry():
    # every run ends at 06 UTC Dec 8 (10 PM Mon PST): the last two hours of the seventh future day have no forecast
    rep, c = _card([model("ens:ecmwf_ifs025", 4, dry, hours=186), model("ens:gfs_seamless", 3, dry, hours=186)])
    last = c["days"][7]
    assert last["description"] == "Rain forecast incomplete" and "rainIn" not in last
    end = int((DAY8_END - H0).total_seconds() // 3600)
    assert c["unknownHours"] == [{"startHour": end - 2, "endHour": end}]
    assert c["days"][6].get("rainIn") is not None


def test_calendar_day_allocation_on_the_last_day():
    # ICON's 6-hour step 06-12 UTC Dec 7 straddles local midnight (Sun 10 PM-Mon 4 AM): 4/6 of it is Monday's
    i = model("ens:icon_seamless", 2, lambda m, s0, d: 0.6 if (s0.day == 7 and s0.hour == 6) else 0.0, hours=220)
    g = model("ens:gfs_seamless", 2, dry, hours=220)
    rep, c = _card([i, g])
    mon = next(x for x in rep["strip_days"] if x["date"] == "2026-12-07")
    shares = {(a["model"], a["start"]): a["shareInDay"] for a in mon["allocation"]}
    assert shares[("ICON", "2026-12-07T06:00:00+00:00")] == pytest.approx(0.667, abs=1e-3)
    assert mon["total"]["p50"] == pytest.approx(0.2)
