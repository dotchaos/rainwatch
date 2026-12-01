"""Native-resolution correction (Nov 30): fixed schedules, common intervals, occurrence vs average rate, coverage,
the six-hour protection window and calendar-day totals across midnight. Decisions: card/DECISIONS.md."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from rainwatch import card, engine, native, totals
from rainwatch.config import Config
from rainwatch.model import Series
from rainwatch.sources import openmeteo

UTC = timezone.utc
INIT = datetime(2026, 11, 30, 12, tzinfo=UTC)
NOW = datetime(2026, 11, 30, 20, 38, tzinfo=UTC)            # 12:38 PM PST, the Nov 30 card
H0 = NOW.replace(minute=0)
CFG = Config(lat=37.761, lon=-122.415)


def model(key, n, amount, init=INIT, hours=150, start=INIT):
    """A model as Open-Meteo serves it: each native step's amount spread evenly over its hours. amount(member, step
    start, step hours) -> inches over the step."""
    ser = Series(key=key, label=key, issued=None, smoothed=not key.startswith("ens:icon"))
    ser.init = init
    t = start
    while t < start + timedelta(hours=hours):
        s0, d = native.step_at(ser, t, NOW)
        for k in range(d):
            ser.members.setdefault(s0 + timedelta(hours=k), [amount(m, s0, d) / d for m in range(n)])
        t = s0 + timedelta(hours=d)
    ser.members = {t: v for t, v in ser.members.items() if start <= t < start + timedelta(hours=hours)}
    ser.values = {t: float(np.median(v)) for t, v in ser.members.items()}
    return ser


def dry(m, s0, d):
    return 0.0


# ---------- schedules, alignment and transitions
def test_fixed_schedules_and_transitions():
    e, g, i = (model(k, 3, dry) for k in ("ens:ecmwf_ifs025", "ens:gfs_seamless", "ens:icon_seamless"))
    assert native.step_at(e, INIT + timedelta(hours=143), NOW) == (INIT + timedelta(hours=141), 3)
    assert native.step_at(e, INIT + timedelta(hours=149), NOW) == (INIT + timedelta(hours=144), 6)     # 6-hourly from 144 h
    assert native.step_at(g, INIT + timedelta(hours=200), NOW)[1] == 3                                # 3-hourly to 240 h
    assert native.step_at(i, INIT + timedelta(hours=29), NOW) == (INIT + timedelta(hours=29), 1)      # hourly before 30 h
    assert native.step_at(i, INIT + timedelta(hours=33), NOW) == (INIT + timedelta(hours=30), 6)      # 6-hourly from 30 h
    # every step falls on the UTC clock: 3-hour steps on 00/03/..., 6-hour steps on 00/06/12/18
    for p in (e, g, i):
        for h in range(0, 150):
            s0, d = native.step_at(p, INIT + timedelta(hours=h), NOW)
            assert s0.hour % d == 0


def test_common_boundaries_are_boundaries_of_every_model():
    parts = [model(k, 3, dry) for k in ("ens:ecmwf_ifs025", "ens:gfs_seamless", "ens:icon_seamless")]
    bs = native.boundaries(parts, INIT, INIT + timedelta(hours=72), NOW)
    steps = [int((b - a).total_seconds() // 3600) for a, b in zip(bs, bs[1:])]
    switch = bs.index(INIT + timedelta(hours=30))
    assert set(steps[:switch]) == {3} and set(steps[switch:]) == {6}      # 3-hour, then 6-hour where ICON is 6-hourly
    for p in parts:
        assert all(native.is_boundary(p, b, NOW) for b in bs)


def test_unknown_run_time_switches_no_later_than_the_documented_schedule():
    """Without a run time, the oldest plausible run is assumed: coarser steps come as early as they could."""
    i = model("ens:icon_seamless", 3, dry)
    i.init = None
    assumed = native.init_of(i, NOW)
    assert assumed <= INIT and assumed.hour % 6 == 0
    assert native.step_at(i, assumed + timedelta(hours=30), NOW)[1] == 6


def test_schedule_never_read_from_the_values():
    """A model that varies hour by hour inside its documented 6-hour step is still pooled over 6 hours."""
    i = model("ens:icon_seamless", 3, dry)
    for t in list(i.members):
        i.members[t] = [0.01 * (t.hour % 5)] * 3                    # hourly variation everywhere
    assert native.step_at(i, INIT + timedelta(hours=40), NOW)[1] == 6


# ---------- conservation, occurrence vs average rate
def test_native_amounts_are_conserved_never_split_or_double_counted():
    rng = np.random.default_rng(3)
    amt = lambda m, s0, d: float(rng.choice([0, 0, 0.02, 0.15]))   # noqa: E731
    parts = [model(k, 5, amt) for k in ("ens:ecmwf_ifs025", "ens:gfs_seamless", "ens:icon_seamless")]
    hrs = [H0 + timedelta(hours=k) for k in range(100)]
    ivs = native.intervals(parts, hrs, CFG, NOW)
    a, b = ivs[0]["start"], ivs[-1]["end"]
    for p in parts:
        per_member = sum(v["_X"][p.key] for v in ivs)
        hourly = np.sum([p.members[a + timedelta(hours=k)] for k in range(int((b - a).total_seconds() // 3600))], axis=0)
        assert np.allclose(per_member, hourly)                     # every native amount once, whole
        for v in ivs:                                              # no native step crosses an interval boundary
            assert native.is_boundary(p, v["start"], NOW) and native.is_boundary(p, v["end"], NOW)


def test_occurrence_and_average_rate_are_different_statistics():
    # 0.03" in a 6-hour interval: measurable at some time (occurrence) but an average of 0.005"/h (not measurable/h)
    i = model("ens:icon_seamless", 10, lambda m, s0, d: 0.03 if m < 6 else 0.0)
    hrs = [INIT + timedelta(hours=k) for k in range(36, 48)]
    v = native.intervals([i], hrs, CFG, NOW)[0]
    assert v["hours"] == 6 and v["pMeasurable"] == 0.6 and v["pRate"]["0.01"] == 0.0
    # heavy is an average rate: 0.9" in 6 hours is 0.15"/h, below the 0.20" heavy hour, whatever the bursts were
    i2 = model("ens:icon_seamless", 10, lambda m, s0, d: 0.9)
    v2 = native.intervals([i2], hrs, CFG, NOW)[0]
    assert v2["pRate"]["0.20"] == 0.0 and v2["rate"][1] == pytest.approx(0.15)


# ---------- coverage
def test_reduced_coverage_is_not_missing_and_missing_is_never_dry():
    e = model("ens:ecmwf_ifs025", 4, lambda m, s0, d: 0.3)
    g = model("ens:gfs_seamless", 2, dry)
    for t in [t for t in g.members if t >= H0 + timedelta(hours=10)]:   # GFS stops part-way
        del g.members[t]
    hrs = [H0 + timedelta(hours=k) for k in range(24)]
    ivs = native.intervals([e, g], hrs, CFG, NOW)
    full = next(v for v in ivs if v["end"] <= H0 + timedelta(hours=9))
    cut = next(v for v in ivs if v["start"] <= H0 + timedelta(hours=10) < v["end"])
    later = next(v for v in ivs if v["start"] >= H0 + timedelta(hours=12))
    assert full["members"] == 6 and not full["reducedCoverage"] and full["pMeasurable"] == pytest.approx(4 / 6)
    # GFS covers only part of this interval: its members are left out, never counted as dry
    assert cut["models"] == {"ECMWF": 4} and cut["reducedCoverage"] and cut["pMeasurable"] == 1.0
    assert later["models"] == {"ECMWF": 4} and later["configuredMembers"] == 6
    # no model covers an interval: no figures, and the engine leaves the hours unknown
    for t in [t for t in e.members if t >= H0 + timedelta(hours=18)]:
        del e.members[t]
    ivs = native.intervals([e, g], hrs, CFG, NOW)
    assert ivs[-1]["members"] == 0 and "pMeasurable" not in ivs[-1]


def test_engine_keeps_average_rate_and_occurrence_apart():
    """p_any/p_heavy keep their meaning (a share of members at or above a rate) at native resolution: the interval's
    average rate. Occurrence (measurable at some time in the interval) is p_occ, a separate field (calc 0.29)."""
    # 0.02" in the 03-06 UTC interval for 6 of 10 ECMWF members: rain at some time, but under 0.01"/h on average
    e = model("ens:ecmwf_ifs025", 10, lambda m, s0, d: 0.02 if (m < 6 and s0.hour == 3) else 0.0)
    g = model("ens:gfs_seamless", 10, dry)
    parts = [e, g]
    rep = engine.build(CFG, NOW, None, openmeteo.pooled(parts), parts, [], None, [], [])
    rows = {datetime.fromisoformat(r["t"]): r for r in rep["rows"]}
    occ = [t for t, r in rows.items() if not r.get("missing") and (r.get("p_occ") or 0) > 0]
    assert occ and all(t.hour in (3, 4, 5) for t in occ)            # every hour of the 03-06 UTC interval, nothing else
    r = rows[occ[0]]
    assert r["p_occ"] == pytest.approx(0.3) and r["p_any"] == 0.0     # occurrence 6/20; nobody averages 0.01"/h
    assert r["sig"]["ensemble"]["iv"] == r["iv"] and r["basis_kind"] == "interval"
    assert r["sig"]["ensemble"]["p_occ"] == 0.3 and r["sig"]["ensemble"]["p"] == 0.0
    assert rep["intervals"][r["iv"]]["pMeasurable"] == pytest.approx(0.3)
    assert r["heavy_runs"] == {"k": 0, "n": 20, "basis": "interval average", "hours": 3}
    # the hourly state reads the average (dry); the period's state reads occurrence (possible)
    assert card.signal_state(r, False, CFG)[0] == "dry"
    assert card.signal_state(r, False, CFG, occurrence=True)[0] == "possible"
    assert card.rain_level(r, CFG) == 0                               # gear is unchanged by occurrence


# ---------- calendar days across midnight
def test_calendar_day_totals_allocate_midnight_steps_by_hours():
    # local midnight (PST) is 08 UTC: inside the 06-09 UTC 3-hour step (2 hours before, 1 after) and inside ICON's
    # 06-12 UTC 6-hour step (2 hours before, 4 after)
    e = model("ens:ecmwf_ifs025", 3, lambda m, s0, d: 0.3 if s0.hour == 6 else 0.0)
    i = model("ens:icon_seamless", 2, lambda m, s0, d: 0.6 if s0.hour == 6 and s0 >= INIT + timedelta(hours=30) else 0.0)
    parts = [e, i]
    rep = engine.build(CFG, NOW, None, openmeteo.pooled(parts), parts, [], None, [], [])
    d = {x["date"]: x for x in rep["strip_days"]}
    wed = d["2026-12-02"]                     # Wed local day: Wed 08 UTC to Thu 08 UTC
    assert wed["complete"]
    tots = totals.run_totals(parts, [datetime.fromisoformat(wed["from"]) + timedelta(hours=k) for k in range(24)])[0]
    # ECMWF: 1/3 of Wed 06-09 UTC + 2/3 of Thu 06-09 UTC = 0.3; ICON: 4/6 of Wed 06-12 + 2/6 of Thu 06-12 = 0.6
    assert sorted(np.round(tots, 6)) == [0.3] * 3 + [0.6] * 2
    assert wed["total"]["p50"] == 0.3
    shares = {(a["model"], a["start"]): a["shareInDay"] for a in wed["allocation"]}
    assert shares == {("ECMWF", "2026-12-02T06:00:00+00:00"): 0.333, ("ECMWF", "2026-12-03T06:00:00+00:00"): 0.667,
                      ("ICON", "2026-12-02T06:00:00+00:00"): 0.667, ("ICON", "2026-12-03T06:00:00+00:00"): 0.333}


def test_day_members_need_the_whole_day():
    e = model("ens:ecmwf_ifs025", 3, lambda m, s0, d: 0.1)
    g = model("ens:gfs_seamless", 2, lambda m, s0, d: 0.1, hours=60)       # GFS stops part-way through Wednesday
    parts = [e, g]
    rep = engine.build(CFG, NOW, None, openmeteo.pooled(parts), parts, [], None, [], [])
    tue = next(x for x in rep["strip_days"] if x["date"] == "2026-12-01")
    wed = next(x for x in rep["strip_days"] if x["date"] == "2026-12-02")
    assert tue["total"]["models"] == ["ecmwf_ifs025", "gfs_seamless"] and tue["total"]["runs"] == 5
    assert wed["total"]["models"] == ["ecmwf_ifs025"] and wed["total"]["runs"] == 3    # never a partial GFS day


# ---------- the six-hour protection window
def _window_card(amount):
    parts = [model("ens:ecmwf_ifs025", 10, amount), model("ens:gfs_seamless", 10, amount)]
    rep = engine.build(CFG, NOW, None, openmeteo.pooled(parts), parts, [], None, [], [])
    rows = rep["rows"] + rep["strip_rows"]
    by_t = {r["t"]: r for r in rows}
    hrs = [H0 + timedelta(hours=k) for k in range(72)]
    return card.protection(rep, hrs, by_t, 72, CFG)


def test_window_partial_interval_at_the_end_is_touching_only():
    # 12:38 PM: the window is 12-6 PM; 3-hour intervals 10-1, 1-4, 4-7 PM. Rain only in 4-7 PM (6 of 10 members)
    w = _window_card(lambda m, s0, d: 0.05 if (s0.hour == 0 and m < 6) else 0.0)        # 00 UTC = 4 PM PST
    e = w[0]
    assert e["insideIntervals"] == [[1, 4]] and e["partialIntervals"] == [[-2, 1], [4, 7]]
    assert e["pInside"] == 0.0 and e["pTouching"] == 0.6 and e["rainJacket"] == "touching"
    assert w[1]["insideIntervals"] == [[1, 4], [4, 7]] and w[1]["rainJacket"] == "inside"   # an hour later it is inside


def test_window_partial_interval_at_the_start_is_touching_only():
    # rain only in 10 AM-1 PM, the interval already under way at 12:38 PM
    w = _window_card(lambda m, s0, d: 0.05 if (s0.hour == 18 and s0.day == 30 and m < 6) else 0.0)
    assert w[0]["pInside"] == 0.0 and w[0]["pTouching"] == 0.6 and w[0]["rainJacket"] == "touching"
    assert w[1]["rainJacket"] is None                                    # once it has passed, it is out of the window


def test_window_chance_is_per_member_over_the_whole_window():
    # two inside intervals, different members wet in each (4 + 4 of 10): neither reaches 0.5, together they do
    w = _window_card(lambda m, s0, d: 0.05 if (s0.hour == 21 and m < 4) or (s0.hour == 0 and 4 <= m < 8) else 0.0)
    e = w[1]                                                           # from 1 PM: 1-4 and 4-7 PM inside
    assert e["pInside"] == 0.8 and e["rainJacket"] == "inside"


# ---------- near-term radar, flood levels: unchanged
def test_radar_hours_keep_the_radar_and_ignore_an_interval_already_under_way():
    from tests.fakes import blob_frames
    from rainwatch.nowcast import run as nowcast_run
    e = model("ens:ecmwf_ifs025", 10, lambda m, s0, d: 0.05 if (s0.hour == 18 and s0.day == 30 and m < 4) else 0.0)
    parts = [e]
    nc = nowcast_run(blob_frames(NOW), CFG.lat, CFG.lon, 2.0)
    rep = engine.build(CFG, NOW, None, openmeteo.pooled(parts), parts, [], nc, [], [])
    r0 = rep["rows"][0]
    assert r0["primary"] == "radar" and "iv" not in r0
    # the 10 AM-1 PM interval began before this hour: its members' rain may already have fallen, so it is no signal here
    assert "ensemble" not in r0["sig"] and r0["sig"]["radar"]["p"] == round(nc.series.p_exceed(H0, CFG.any_in), 3)


def test_flood_levels_still_read_the_hourly_members():
    from rainwatch import levels as lv
    cfg = CFG                                                  # the default config has the flood site
    assert cfg.flood_site
    e = model("ens:ecmwf_ifs025", 10, lambda m, s0, d: 0.9 if s0.hour == 3 else 0.0)
    parts = [e]
    ens = openmeteo.pooled(parts)
    rep = engine.build(cfg, NOW, None, ens, parts, [], None, [], [])
    checked = 0
    for r in rep["rows"][:30]:
        if r.get("primary") == "ens":
            assert r["levels"] == lv.hour_levels(ens, datetime.fromisoformat(r["t"]), cfg)
            checked += 1
    assert checked > 20 and any((r["levels"] or {}).get("behind") for r in rep["rows"][:30])


# ---------- downstream safeguards: heat, hazard, flood-storm extent, heavy push (calc 0.29)
def _card(parts, temp=60.0, cfg=CFG):
    from zoneinfo import ZoneInfo
    from rainwatch.sources.conditions import Conditions
    tz = ZoneInfo(cfg.tz)
    ens = openmeteo.pooled(parts)
    rep = engine.build(cfg, NOW, None, ens, parts, [], None, [], [])
    cond = Conditions(hourly={H0 + timedelta(hours=i): {"temp": temp, "code": 3, "day": True} for i in range(-24, 200)},
                      daily={(NOW.astimezone(tz).date() + timedelta(days=k)).isoformat(): {"hi": temp, "lo": temp - 10, "code": 3}
                             for k in range(9)}, tz=cfg.tz)
    c = card.build(rep, cond, cfg, NOW, ens, used=["Open-Meteo models"], total_of=lambda hs: totals.window(parts, None, hs),
                   parts=parts, det=[], radar=None)
    return rep, c


def _occurrence_only(m, s0, d):
    """Rain likely at some time (7 of 10 members, 0.02" in the 00-03 UTC interval = 4-7 PM PST), never 0.01"/h on average."""
    return 0.02 if (m < 7 and s0.hour == 0 and s0.day == 1) else 0.0


def test_heat_guidance_is_not_displaced_by_occurrence_only_rain():
    parts = [model("ens:ecmwf_ifs025", 10, _occurrence_only), model("ens:gfs_seamless", 10, _occurrence_only)]
    rep, c = _card(parts, temp=85.0)                       # heat level 1 all day (HEAT_F 80)
    assert any(r.get("p_occ", 0) >= 0.5 for r in rep["rows"])                  # rain likely at some time...
    assert max(card.rain_level(r, CFG) for r in rep["rows"][:72] if not r.get("missing")) == 0   # ...but no gear rung
    assert c["hazard"] == "heat"                           # heat 1 with no rain rung: heat guidance, as before
    assert c["days"][0]["icon"] == "heat"                  # heat words keep precedence over occurrence-only rain
    st = c["rainSignals"]["hours"]
    k = next(i for i, h in enumerate(st) if h.get("occurrence") == "measurable")
    assert st[k]["state"] in ("dry", "possible")           # the hour (average) stays below measurable


def test_hazard_and_day_words_from_occurrence_only_rain_without_heat():
    parts = [model("ens:ecmwf_ifs025", 10, _occurrence_only), model("ens:gfs_seamless", 10, _occurrence_only)]
    rep, c = _card(parts)
    assert c["hazard"] == "none"                           # no gear rung: hazard selection unchanged
    assert c["days"][0]["description"] == "Rain at times"  # the day's words follow occurrence
    p = c["protection"][0]
    assert p["pTouching"] <= 0.7 and set(p) >= {"pInside", "pTouching", "rainJacket"}


def test_flood_storm_extent_and_heavy_push_follow_the_average_rate():
    from rainwatch import alerts
    def amt(m, s0, d):
        if s0.hour == 0 and s0.day == 1:                   # 4-7 PM PST: 1.5" in 3 hours for every member (0.5"/h)
            return 1.5
        return _occurrence_only(m, s0 - timedelta(hours=3), d)   # 7-10 PM PST: occurrence-only rain after the storm
    parts = [model("ens:ecmwf_ifs025", 10, amt), model("ens:gfs_seamless", 10, amt)]
    rep, c = _card(parts)
    rows = rep["rows"][:72]
    lvl = [card.rain_level(r, CFG) if not r.get("missing") else 0 for r in rows]
    storm = [i for i, v in enumerate(lvl) if v >= 1]
    # 4-7 PM (and 3 PM, where the hourly flood levels look ahead to it: unchanged path); the occurrence-only 7-10 PM
    # period is not a rung
    assert set(storm) >= {4, 5, 6} and not set(storm) & {7, 8, 9}
    assert all((rows[i].get("p_occ") or 0) >= 0.5 for i in (7, 8, 9))
    tl = c["timeline"]["intervals"]
    assert all(x["endHour"] <= 7 for x in tl if x["severity"] > 0)
    # heavy push: eligibility reads p_heavy (the average rate), worded as the period, never a peak hour
    msgs = alerts.decide({**rep, "alerts": []}, {}, NOW, CFG)
    heavy = [m for m in msgs if m["kind"] == "heavy"]
    assert len(heavy) == 1 and "Mon 4 PM–7 PM" in heavy[0]["title"] and "in that hour" not in heavy[0]["message"]
    # flood levels are the hourly members' (unchanged path), and the card's evidence says what pHeavy is
    assert c["evidence"]["heavyBasis"][4] == "interval average" and c["evidence"]["heavyRuns"][4] == [20, 20]
