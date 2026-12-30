"""Plan step 4, in shadow: nowcast by lead time, radar-to-model handover, place names. Nothing here reaches the card."""
import json
from datetime import datetime, timedelta

import numpy as np

from rainwatch import now as N
from rainwatch import places, shadow
from rainwatch.config import Config
from rainwatch.model import UTC
from rainwatch.nowcast import KM_PER_DEG
from rainwatch.sources import radar

LAT, LON = 37.761, -122.415
T = datetime(2026, 12, 29, 21, 40, tzinfo=UTC)
COS = np.cos(np.radians(LAT))


def frame(t, cells):
    """A production-sized crop with square cells of reflectivity at (km north, km east)."""
    n = int(round(2 * 1.4 / radar.DX)) + 1
    f = radar.Frame(time=t, dbz=np.full((n, n), np.nan, dtype=np.float32), west=LON - 1.4, north=LAT + 1.4)
    for kn, ke, dbz, size in cells:
        r, c = f.rc(LAT + kn / KM_PER_DEG, LON + ke / (KM_PER_DEG * COS))
        r, c = int(round(r)), int(round(c))
        f.dbz[r - size:r + size + 1, c - size:c + size + 1] = dbz
    return f


def approaching(n=5, speed_kmh=36.0):
    """A broad band 30 km south-southwest moving north-northeast toward the block, five frames 5 min apart."""
    step = speed_kmh * 5 / 60
    out = []
    for i in range(n):
        t = T - timedelta(minutes=5 * (n - 1 - i))
        d = 30 + step * (n - 1 - i)
        out.append(frame(t, [(-d, -d * 0.3, 42, 20), (-d - 25, -d * 0.3 - 5, 25, 20)]))
    return out


def report(rate=0.05, p=0.6, ph=0.1):
    """Model inputs as the full run writes them: 3-hour native intervals and hourly values."""
    h0 = T.replace(minute=0, hour=21)
    ivs = [{"start": (h0 + timedelta(hours=3 * i)).isoformat(), "end": (h0 + timedelta(hours=3 * i + 3)).isoformat(),
            "hours": 3, "members": 122, "pWet": p, "pHeavy": ph, "rate": rate, "pMeasurable": 0.9} for i in range(3)]
    hrs = {(h0 + timedelta(hours=i)).isoformat(): {"ens": [rate, 0.2, 0.7], "hrrr": 0.3, "nbm": 0.1} for i in range(9)}
    return {"generated": (T - timedelta(minutes=12)).isoformat(), "intervals": ivs, "hours": hrs}


def test_radar_weight_hands_over_between_60_and_90_minutes():
    assert [shadow.radar_weight(x) for x in (0, 30, 60, 70, 75, 85, 90, 120)] == [1, 1, 1, 0.667, 0.5, 0.167, 0, 0]


def test_record_has_every_five_minute_lead_and_both_versions():
    cfg = Config.load("config.toml")
    rec = shadow.record(approaching(), cfg, T, report(), None)
    assert [x[0] for x in rec["leads"]] == list(range(0, 125, 5))
    assert rec["radar"]["extrapolated"] and rec["radarStatus"] == "ok"
    assert len(rec["intervals"]) == 1 and rec["intervals"][0]["hours"] == 3          # native 3-hour interval, once
    for lead, rad, iv, ens, hrrr, nbm, w, blend in rec["leads"]:
        assert len(rad) == 5 and rad[0] <= rad[1] <= rad[2]                          # p10 <= p50 <= p90
        assert iv == 0 and ens == [0.05, 0.2, 0.7] and hrrr == 0.3 and nbm == 0.1    # model kept apart from radar
        if lead <= 60:
            assert blend[:3] == [rad[1], rad[3], rad[4]]                              # radar alone
        elif lead >= 90:
            assert blend[:3] == [0.05, 0.6, 0.1]                                      # model interval alone
        else:
            assert min(rad[4], 0.1) - 1e-9 <= blend[2] <= max(rad[4], 0.1) + 1e-9    # heavy chance blended
    json.dumps(rec)


def test_model_heavy_chance_is_kept_when_radar_is_unavailable():
    cfg = Config.load("config.toml")
    old = [frame(T - timedelta(minutes=50), [(0, 0, 40, 5)])]                        # newest frame 50 min old
    rec = shadow.record(old, cfg, T, report(ph=0.4), None)
    assert rec["radarStatus"] == "stale" and rec["frameAgeMin"] == 50
    assert all(x[1] is None for x in rec["leads"])                                    # not zero: unknown
    assert rec["leads"][0][7] == [0.05, 0.6, 0.4, "model only (radar stale)"]
    rec = shadow.record([], cfg, T, report(), None)
    assert rec["radarStatus"] == "unavailable" and rec["leads"][3][7][3] == "model only (radar unavailable)"


def test_no_echo_is_zero_but_an_empty_crop_is_flagged():
    cfg = Config.load("config.toml")
    clear = [frame(T - timedelta(minutes=5 * i), [(60, 60, 5, 2)]) for i in (1, 0)]   # clear-air return far away
    rec = shadow.record(clear, cfg, T, report(), None)
    assert rec["radarStatus"] == "ok" and rec["radar"]["noEcho"] and rec["leads"][4][1] == [0, 0, 0, 0, 0]
    blank = [frame(T - timedelta(minutes=5 * i), []) for i in (1, 0)]                  # not a single return
    assert shadow.record(blank, cfg, T, report(), None)["radarStatus"] == "empty"


def test_arrival_is_timed_and_placed_on_the_motion_track():
    cfg = Config.load("config.toml")
    rec = shadow.record(approaching(), cfg, T, report(), None)
    a = rec["arrival"]["heavy"]
    assert 20 <= a["leadMin"] <= 75                                       # ~30 km at ~36 km/h
    assert a["dir"] in ("south", "southwest") and a["km"] >= 15
    assert rec["arrival"]["wet"]["leadMin"] <= a["leadMin"]


def test_nearest_any_intensity_and_strongest_are_both_reported():
    cfg = Config.load("config.toml")
    f = frame(T, [(-35, -2, 22, 3), (-60, 0, 45, 3)])                   # light 35 km south; heavy 60 km south
    rec = shadow.record([f], cfg, T, report(), None)
    assert rec["nearest"]["km"] in range(33, 38) and rec["nearest"]["dir"] == "south"
    assert rec["strongest"]["band"] == "heavy" and rec["strongest"]["km"] in range(58, 63)
    assert rec["radar"] is None                                           # one frame: no motion, no extrapolation
    assert all(x[1] is None and x[7][3] == "model only (radar without motion)" for x in rec["leads"])


def test_no_frames_and_no_model():
    cfg = Config.load("config.toml")
    rec = shadow.record([], cfg, T, None, None)
    assert rec["frameTime"] is None and all(x[7] is None for x in rec["leads"])


def test_place_names():
    home = (LAT, LON)
    assert places.describe(37.47, -122.44, home)["text"] == "near Half Moon Bay"
    assert places.describe(LAT - 0.02, LON - 0.02, home)["text"].startswith("about 3 km southwest")
    far = places.describe(37.60, -122.75, home)
    assert far["place"] and " of " in far["text"] or far["text"].startswith("near ")


def test_inputs_round_trip_and_age(tmp_path):
    shadow.write_inputs(tmp_path, T, (240.0, 30.0), report())
    assert shadow.read_steering(tmp_path / "steering.json", T + timedelta(hours=1)) == (240.0, 30.0)
    assert shadow.read_steering(tmp_path / "steering.json", T + timedelta(hours=4)) is None
    assert shadow.read_model(tmp_path / "shadow-model.json", T)["intervals"][0]["pHeavy"] == 0.1
    assert shadow.read_model(tmp_path / "shadow-model.json", T + timedelta(hours=4)) is None
    assert shadow.read_steering(tmp_path / "missing.json", T) is None


def test_model_inputs_from_a_full_run():
    from rainwatch.model import Series
    cfg = Config.load("config.toml")
    h = T.replace(minute=0)
    ens = Series(key="ens", label="Ensemble", issued=None, values={h: 0.1}, members={h: [0.0, 0.1, 0.25, 0.3]})
    hr = Series(key="hrrr", label="HRRR", issued=None, values={h: 0.22})
    rep = {"intervals": [{"start": h.isoformat(), "end": (h + timedelta(hours=3)).isoformat(), "hours": 3, "members": 4,
                          "pRate": {"0.01": 0.75, "0.20": 0.25}, "rate": [0.0, 0.08, 0.2], "pMeasurable": 0.75}]}
    m = shadow.model_inputs(rep, ens, [hr], cfg, T)
    assert m["intervals"][0]["pHeavy"] == 0.25 and m["intervals"][0]["rate"] == 0.08
    assert m["hours"][h.isoformat()] == {"ens": [0.1, 0.5, 0.75], "hrrr": 0.22}
    # a run at 14:00:39 keeps the 13:00 hour: the next fast tick's frame (13:50) lies in it (first live record)
    late = shadow.model_inputs(rep, ens, [hr], cfg, h + timedelta(hours=1, seconds=39))
    assert h.isoformat() in late["hours"]


def test_shadow_step_reads_cache_only_and_archives(tmp_path, monkeypatch):
    cfg = Config.load("config.toml")
    cache = tmp_path / "frames"
    for f in approaching():
        radar._store(cache, f, cfg.lat, cfg.lon, cfg.radar_box_deg)
    shadow.write_inputs(tmp_path, T, None, report())
    monkeypatch.setattr(shadow, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: T),
                                                           "fromisoformat": staticmethod(datetime.fromisoformat)}))
    monkeypatch.setattr(radar, "fetch_frames", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no downloads")))
    log = tmp_path / "shadow-log.jsonl"
    assert shadow.main(["--frames", str(cache), "--state", str(tmp_path), "--log", str(log), "--archive", str(tmp_path / "data")]) == 0
    rec = json.loads((tmp_path / "data" / "shadow" / "2026-12.jsonl").read_text())
    assert rec["schema"] == "shadow-2" and rec["radar"]["frames"] == 5 and rec["arrival"]["heavy"]["text"] == "near Pacifica"
    assert rec["run"]["seconds"] < 10 and not log.exists()
