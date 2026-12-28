"""Motion carried between runs (five-minute awareness, step 2): nowcast.track's rules, one by one."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from rainwatch import nowcast
from rainwatch.nowcast import TrackParams, _motion_from_v, track

UTC = timezone.utc
T0 = datetime(2026, 12, 26, 19, 0, tzinfo=UTC)
LAT, DX = 37.761, 0.005
PX_KM = DX * nowcast.KM_PER_DEG
P = TrackParams()


def motion(toward_deg: float, kmh: float, conf="high", source="radar"):
    import math
    north, east = kmh * math.cos(math.radians(toward_deg)), kmh * math.sin(math.radians(toward_deg))
    vy = -north / 60 / PX_KM
    vx = east / 60 / (PX_KM * math.cos(math.radians(LAT)))
    return _motion_from_v(vy, vx, LAT, DX, confidence=conf, source=source)


def at(k: int) -> datetime:
    return T0 + timedelta(minutes=5 * k)


def test_first_frame_is_taken_as_is():
    m, st = track(motion(45, 40), {}, at(0), LAT, DX)
    assert round(m.toward_deg) == 45 and round(m.speed_kmh) == 40 and st["motion"]["t"] == at(0).isoformat()


def test_agreeing_estimate_refines_the_carried_motion_by_its_confidence():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m, st = track(motion(55, 44, conf="high"), st, at(1), LAT, DX)
    assert 50 < m.toward_deg < 55 and 40 < m.speed_kmh < 44 and m.note == ""
    _, st2 = track(motion(45, 40), {}, at(0), LAT, DX)
    m_low, _ = track(motion(55, 44, conf="low"), st2, at(1), LAT, DX)
    assert abs(m_low.toward_deg - 45) < abs(m.toward_deg - 45)          # low confidence moves it less


def test_a_one_frame_jump_is_held_then_dropped():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m, st = track(motion(120, 100, conf="low"), st, at(1), LAT, DX)       # implausible jump
    assert round(m.toward_deg) == 45 and "awaits confirmation" in m.note
    m, st = track(motion(48, 41), st, at(2), LAT, DX)                     # back to the old track: jump dropped
    assert 45 <= m.toward_deg <= 48 and st["pending"] is None


def test_a_genuine_change_is_followed_on_the_next_frame():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m1, st = track(motion(150, 30), st, at(1), LAT, DX)                   # new course, first frame: held
    assert round(m1.toward_deg) == 45
    m2, st = track(motion(155, 32), st, at(2), LAT, DX)                   # confirmed: switch now, no blending with old
    assert 145 <= m2.toward_deg <= 160 and m2.note == ""


def test_old_state_is_ignored():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m, _ = track(motion(200, 20), st, at(0) + timedelta(minutes=P.max_age_min + 5), LAT, DX)
    assert round(m.toward_deg) == 200


def test_rerun_on_the_same_frame_changes_nothing():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m1, st1 = track(motion(55, 44), st, at(1), LAT, DX)
    m2, st2 = track(motion(55, 44), st1, at(1), LAT, DX)
    assert (round(m1.toward_deg, 6), round(m1.speed_kmh, 6)) == (round(m2.toward_deg, 6), round(m2.speed_kmh, 6)) and st2 == st1


def test_lost_tracking_keeps_recent_motion_at_low_confidence():
    _, st = track(motion(45, 40), {}, at(0), LAT, DX)
    m, _ = track(nowcast.Motion(reason="too little echo in view to track"), st, at(1), LAT, DX)
    assert m.known and m.confidence == "low" and "tracking failed" in m.note and round(m.toward_deg) == 45


def test_no_state_means_each_run_stands_alone():
    from tests.fakes import LAT as FLAT, LON, blob_frames
    fr = blob_frames(T0)
    a, b = nowcast.steps(fr, FLAT, LON, 2.0, (270.0, 45.0)), nowcast.steps(fr, FLAT, LON, 2.0, (270.0, 45.0), state=None)
    assert a.state is None and b.state is None and a.motion.describe() == b.motion.describe()


def test_production_run_saves_the_state_and_the_next_run_reads_it(tmp_path):
    """The scheduled job writes data/nowcast_state.json; a later run starts from it; a corrupt file starts fresh."""
    import json
    from unittest import mock
    import rainwatch.__main__ as m
    from tests.batch_run import NOW
    from tests.fakes import FakeSession, blob_frames

    def once(now, extra=()):
        class FixedDT(datetime):
            @classmethod
            def now(cls, tz=None):
                return now
        seen = {}
        real = m.nowcast.run

        def spy(*a, **k):
            seen["state"] = k.get("state")
            return real(*a, **k)
        with mock.patch.object(m, "session", lambda contact: FakeSession(now)), \
                mock.patch.object(m.radar, "fetch_frames", lambda *a, **k: (blob_frames(now), [])), \
                mock.patch.object(m, "datetime", FixedDT), mock.patch.object(m.nowcast, "run", spy):
            assert m.main(["--out", f"{tmp_path}/site", "--data", f"{tmp_path}/data", "--config", "/nonexistent",
                           "--no-alerts"]) == 0
        return seen["state"], json.loads((tmp_path / "data" / "nowcast_state.json").read_text())

    first_in, first_out = once(NOW)
    assert first_in == {} and first_out["motion"]["source"] in ("radar", "steering")
    second_in, second_out = once(NOW + timedelta(minutes=5))
    assert second_in == first_out and second_out["motion"]["t"] > first_out["motion"]["t"]
    (tmp_path / "data" / "nowcast_state.json").write_text("{not json")
    third_in, _ = once(NOW + timedelta(minutes=10))
    assert third_in == {}
