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


def report(rate=0.05, p=0.6):
    h0 = T.replace(minute=0)
    return {"generated": (T - timedelta(minutes=12)).isoformat(),
            "rows": [{"t": (h0 + timedelta(hours=i)).isoformat(), "sources": {"ens": rate}, "sig": {"ensemble": {"p": p}}}
                     for i in range(-1, 6)]}


def test_radar_weight_hands_over_between_60_and_90_minutes():
    assert [shadow.radar_weight(x) for x in (0, 30, 60, 70, 75, 85, 90, 120)] == [1, 1, 1, 0.667, 0.5, 0.167, 0, 0]


def test_record_has_every_five_minute_lead_and_both_versions():
    cfg = Config.load("config.toml")
    rec = shadow.record(approaching(), cfg, T, report(), None)
    assert [x[0] for x in rec["leads"]] == list(range(0, 125, 5))
    assert rec["radar"]["extrapolated"] and rec["radar"]["known"]
    for lead, rad, mod, w, blend in rec["leads"]:
        assert len(rad) == 5 and rad[0] <= rad[1] <= rad[2]                 # p10 <= p50 <= p90
        assert mod == [0.05, 0.6]
        if lead <= 60:
            assert blend[:2] == [rad[1], rad[3]]                          # radar alone
        elif lead >= 90:
            assert blend[:2] == [0.05, 0.6]                               # model alone
        else:
            assert min(rad[1], 0.05) - 1e-9 <= blend[0] <= max(rad[1], 0.05) + 1e-9
    json.dumps(rec)


def test_arrival_is_timed_and_placed_on_the_motion_track():
    cfg = Config.load("config.toml")
    rec = shadow.record(approaching(), cfg, T, report(), None)
    a = rec["arrival"]["heavy"]
    assert 20 <= a["leadMin"] <= 75                                       # ~30 km at ~36 km/h
    assert a["dir"] in ("south", "southwest") and a["km"] >= 15
    assert rec["arrival"]["measurable"]["leadMin"] <= a["leadMin"]


def test_nearest_any_intensity_and_strongest_are_both_reported():
    cfg = Config.load("config.toml")
    f = frame(T, [(-35, -2, 22, 3), (-60, 0, 45, 3)])                   # light 35 km south; heavy 60 km south
    rec = shadow.record([f], cfg, T, report(), None)
    assert rec["nearest"]["km"] in range(33, 38) and rec["nearest"]["dir"] == "south"
    assert rec["strongest"]["band"] == "heavy" and rec["strongest"]["km"] in range(58, 63)
    assert rec["radar"] is None                                           # one frame: no motion, no extrapolation
    assert all(x[1] is None and x[4][2].startswith("model only") for x in rec["leads"])


def test_no_frames_and_no_report():
    cfg = Config.load("config.toml")
    rec = shadow.record([], cfg, T, None, None)
    assert rec["frameTime"] is None and all(x[4] is None for x in rec["leads"])


def test_place_names():
    home = (LAT, LON)
    assert places.describe(37.47, -122.44, home)["text"] == "near Half Moon Bay"
    assert places.describe(LAT - 0.02, LON - 0.02, home)["text"].startswith("about 3 km southwest")
    far = places.describe(37.60, -122.75, home)
    assert far["place"] and " of " in far["text"] or far["text"].startswith("near ")


def test_steering_round_trip_and_age(tmp_path):
    p = tmp_path / "steering.json"
    shadow.write_steering(p, (240.0, 30.0), T)
    assert shadow.read_steering(p, T + timedelta(hours=1)) == (240.0, 30.0)
    assert shadow.read_steering(p, T + timedelta(hours=4)) is None
    assert shadow.read_steering(tmp_path / "missing.json", T) is None


def test_shadow_log_is_archived_in_its_own_folder(tmp_path):
    log = tmp_path / "shadow-log.jsonl"
    shadow.append({"generated": T.isoformat(), "leads": []}, log)
    assert N.flush_log(log, tmp_path / "data", "shadow") == 1
    assert (tmp_path / "data" / "shadow" / "2026-12.jsonl").is_file() and not log.exists()


def test_fast_cycle_writes_now_json_unchanged_and_a_shadow_record(tmp_path, monkeypatch):
    frames = approaching()
    monkeypatch.setattr(radar, "fetch_frames", lambda *a, **k: (frames, []))
    monkeypatch.setattr(radar, "prune_cache", lambda *a, **k: None)
    monkeypatch.setattr(N, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: T)}))
    site = tmp_path / "site"
    site.mkdir()
    (site / "latest.json").write_text(json.dumps(report()))
    shadow.write_steering(tmp_path / "steering.json", None, T)
    assert N.main(["--out", str(site), "--frames", str(tmp_path / "frames"), "--shadow", str(tmp_path / "sh.jsonl")]) == 0
    now = json.loads((site / "now.json").read_text())
    assert set(now) >= {"block", "nearby", "frameTime"} and "leads" not in now          # the card's input is unchanged
    rec = json.loads((tmp_path / "sh.jsonl").read_text())
    assert rec["schema"] == "shadow-1" and len(rec["leads"]) == 25 and rec["arrival"]["heavy"]["text"] == "near Pacifica"
