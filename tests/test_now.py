"""Five-minute cycle (plan step 3): observed conditions now, and the radar frame cache."""
import io
import json
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

from rainwatch import now as N
from rainwatch.model import UTC
from rainwatch.nowcast import KM_PER_DEG
from rainwatch.sources import radar

LAT, LON, HEAVY = 37.761, -122.415, 0.20
T = datetime(2026, 12, 26, 19, 40, tzinfo=UTC)


def frame(fill=np.nan):
    """A 1.4-degree crop centred on the block, like production's."""
    n = int(round(2 * 1.4 / radar.DX)) + 1
    d = np.full((n, n), fill, dtype=np.float32)
    return radar.Frame(time=T, dbz=d, west=LON - 1.4, north=LAT + 1.4)


def put(f, km_north, km_east, dbz, size=2):
    r, c = f.rc(LAT + km_north / KM_PER_DEG, LON + km_east / (KM_PER_DEG * np.cos(np.radians(LAT))))
    r, c = int(round(r)), int(round(c))
    f.dbz[r - size:r + size + 1, c - size:c + size + 1] = dbz


def test_bands_use_existing_scales():
    b = N.band_index(np.array([np.nan, 10, 20, 30, 33, 40]), HEAVY)
    # below the 15 dBZ echo line: none; Marshall-Palmer: 30 dBZ ~0.11"/h (moderate), 40 dBZ ~0.45"/h (heavy)
    assert [N.BANDS[x] for x in b] == ["none", "none", "light", "moderate", "moderate", "heavy"]


def test_light_at_block_heavier_south():
    f = frame()
    put(f, 0, 0, 22)                 # light at the block
    put(f, -8, 0, 42)                # heavy 8 km south
    o = N.observe(f, LAT, LON, HEAVY)
    assert o["block"]["band"] == "light"
    assert o["nearby"]["band"] == "heavy" and o["nearby"]["dir"] == "south" and 6 <= o["nearby"]["km"] <= 8


def test_no_echo_and_single_speckle_ignored():
    f = frame()
    put(f, 5, 5, 45, size=0)         # one pixel: radar speckle, not rain
    o = N.observe(f, LAT, LON, HEAVY)
    assert o["block"]["band"] == "none" and o["nearby"] is None


def test_nothing_stronger_than_the_block_is_not_reported():
    f = frame()
    put(f, 0, 0, 30)                 # moderate at the block
    put(f, 0, 10, 22)                # light to the east: not stronger
    assert N.observe(f, LAT, LON, HEAVY)["nearby"] is None


def test_beyond_reach_not_reported():
    f = frame()
    put(f, 0, 40, 45)                # heavy 40 km east: beyond NEAR_KM
    assert N.observe(f, LAT, LON, HEAVY)["nearby"] is None


class FakeSession:
    """Serves a full-size palette mosaic for any frame time; counts downloads."""
    def __init__(self):
        self.n = 0
        idx = np.zeros(radar.SHAPE, dtype=np.uint8)
        r, c = int(round((radar.NORTH0 - LAT) / radar.DX)), int(round((LON - radar.WEST0) / radar.DX))
        idx[r - 3:r + 4, c - 3:c + 4] = 110                       # 22.5 dBZ at the block
        img = Image.fromarray(idx, mode="P")
        img.putpalette([0, 0, 0] * 256)
        b = io.BytesIO(); img.save(b, format="PNG"); self.png = b.getvalue()

    def get(self, url, timeout=None):
        self.n += 1
        png = self.png
        return type("R", (), {"status_code": 200, "content": png, "raise_for_status": lambda self: None})()


def test_cache_downloads_only_new_frames_and_returns_identical_frames(tmp_path):
    s = FakeSession()
    a, _ = radar.fetch_frames(s, LAT, LON, 1.4, T, 5, 30, cache=tmp_path)
    assert s.n == 5
    st = {}
    b, _ = radar.fetch_frames(s, LAT, LON, 1.4, T + timedelta(minutes=5), 5, 30, cache=tmp_path, stats=st)
    assert s.n == 6 and st == {"downloaded": 1, "cached": 4}                  # one new frame
    for x, y in zip(a[1:], b[:-1]):
        assert x.time == y.time and x.west == y.west and x.north == y.north
        assert np.array_equal(np.nan_to_num(x.dbz, nan=-999), np.nan_to_num(y.dbz, nan=-999))
    radar.prune_cache(tmp_path, T + timedelta(hours=2), 45)
    assert not list(tmp_path.glob("*.npz"))


def test_log_archived_in_one_batch(tmp_path):
    log = tmp_path / "now-log.jsonl"
    for k in range(3):
        N.write({"generated": f"2026-12-28T17:{k:02d}:00+00:00", "x": k}, tmp_path / "site", log)
    assert json.loads((tmp_path / "site" / "now.json").read_text())["x"] == 2
    assert N.flush_log(log, tmp_path / "data") == 3 and not log.exists()
    assert len((tmp_path / "data" / "now" / "2026-12.jsonl").read_text().splitlines()) == 3


def test_heavy_cell_beside_the_block_is_nearby_not_at_the_block():
    f = frame()
    put(f, 0, 1.2, 45, size=2)        # a heavy cell centred 1.2 km east: its edge reaches the block's 5x5 window
    o = N.observe(f, LAT, LON, HEAVY)
    assert o["block"]["band"] == "none"
    assert o["nearby"]["band"] == "heavy" and o["nearby"]["km"] <= 2 and o["nearby"]["dir"] == "east"
