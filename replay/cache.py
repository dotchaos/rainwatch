"""Build the replay cache for one storm: every IEM N0Q radar frame the replay needs, cropped exactly as production
crops it (`rainwatch.sources.radar.crop`), and the hourly 700 hPa steering wind production would have used.

Built once per storm in Actions (`.github/workflows/replay.yml` keeps it in the Actions cache) so a full gate run
takes minutes rather than downloading ~3,000 frames each time. Frames are stored as the mosaic's own 8-bit codes,
which `radar.decode` turns back into the identical dBZ array.

    python -m replay.cache --storm "Dec 26" [--out replay/.cache]
"""
from __future__ import annotations

import argparse
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from PIL import Image

from rainwatch.config import Config
from rainwatch.net import session
from rainwatch.sources import radar

from .storms import FRAME_LOOKBACK_MIN, UTC, by_name, slug, t_of

CACHE = Path(__file__).parent / ".cache"
HIST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
CONTACT = "rainwatch replay gate (github.com/dotchaos/rainwatch)"


def encode(dbz: np.ndarray) -> np.ndarray:
    """Inverse of radar.decode: 0 = no echo/no data, else (dBZ + 32.5) * 2. Exact for the mosaic's 0.5 dBZ steps."""
    c = np.zeros(dbz.shape, dtype=np.uint8)
    ok = np.isfinite(dbz)
    c[ok] = np.round((dbz[ok] + 32.5) * 2).astype(np.uint8)
    return c


def frame_times(name: str) -> list[datetime]:
    _, a, b, _ = by_name(name)
    t, end, out = t_of(a) - timedelta(minutes=FRAME_LOOKBACK_MIN), t_of(b), []
    while t <= end:
        out.append(t)
        t += timedelta(minutes=5)
    return out


def _fetch(s, t: datetime, cfg: Config):
    err = None
    for attempt in range(4):
        try:
            r = s.get(radar.URL.format(t=t), timeout=(10, 60))
            if r.status_code == 404:
                return t, None
            r.raise_for_status()
            return t, radar.crop(np.asarray(Image.open(io.BytesIO(r.content))), cfg.lat, cfg.lon, cfg.radar_box_deg, t)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (attempt + 1))
    print(f"frame {t:%Y-%m-%d %H:%M}: {err}")
    return t, None


def steering(s, cfg: Config, a: datetime, b: datetime) -> dict[str, list[float]]:
    """Hourly 700 hPa wind (from-direction, km/h) as production's steering input, from Open-Meteo's archived
    forecasts (gfs_seamless, as the research replay used)."""
    d = s.get(HIST, params={"latitude": cfg.lat, "longitude": cfg.lon, "models": "gfs_seamless",
                            "hourly": "wind_speed_700hPa,wind_direction_700hPa", "wind_speed_unit": "kmh",
                            "start_date": f"{a:%Y-%m-%d}", "end_date": f"{b:%Y-%m-%d}", "timeformat": "unixtime"},
              timeout=60).json()["hourly"]
    return {datetime.fromtimestamp(x, UTC).isoformat(): [f, sp]
            for x, sp, f in zip(d["time"], d["wind_speed_700hPa"], d["wind_direction_700hPa"]) if sp is not None and f is not None}


def build(name: str, out: Path = CACHE) -> Path:
    cfg = Config()
    s = session(CONTACT)
    times = frame_times(name)
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda t: _fetch(s, t, cfg), times))
    frames = [f for _, f in got if f is not None]
    if not frames:
        raise SystemExit(f"{name}: no radar frames")
    st = steering(s, cfg, times[0], times[-1] + timedelta(hours=1))
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{slug(name)}.npz"
    np.savez_compressed(p, times=np.array([int(f.time.timestamp()) for f in frames], dtype=np.int64),
                        codes=np.stack([encode(f.dbz) for f in frames]),
                        west=np.array([f.west for f in frames]), north=np.array([f.north for f in frames]),
                        steering=np.array(json.dumps(st)))
    print(f"{name}: {len(frames)}/{len(times)} frames, {len(st)} steering hours -> {p} ({p.stat().st_size / 1e6:.1f} MB)")
    return p


def load(name: str, cache: Path = CACHE):
    """-> ({time: Frame}, {hour start: (from-direction, km/h)})"""
    z = np.load(cache / f"{slug(name)}.npz")
    frames = {}
    for t, c, w, n in zip(z["times"], z["codes"], z["west"], z["north"]):
        tt = datetime.fromtimestamp(int(t), UTC)
        frames[tt] = radar.Frame(time=tt, dbz=radar.decode(c), west=float(w), north=float(n))
    st = {datetime.fromisoformat(k): (v[0], v[1]) for k, v in json.loads(str(z["steering"])).items()}
    return frames, st


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--storm", required=True)
    ap.add_argument("--out", default=str(CACHE))
    a = ap.parse_args()
    build(a.storm, Path(a.out))
