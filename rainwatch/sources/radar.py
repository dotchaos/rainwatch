"""NEXRAD reflectivity from the Iowa Environmental Mesonet N0Q national mosaic.

Mosaic facts (IEM docs): 12200x5400 PNG, EPSG:4326, 0.005 deg pixels, upper-left pixel centre
at (-126.0, 50.0), every 5 minutes, UTC archive at
  https://mesonet.agron.iastate.edu/archive/data/%Y/%m/%d/GIS/uscomp/n0q_%Y%m%d%H%M.png
Pixel index 0 = no data; otherwise dBZ = index * 0.5 - 32.5 (-32 .. 90 dBZ in 0.5 steps).
Since 2022 it is built from N0B (~250 m) so it includes KMUX at full mosaic resolution.
"""
from __future__ import annotations

import io
import time
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

from ..model import UTC

Image.MAX_IMAGE_PIXELS = None

URL = "https://mesonet.agron.iastate.edu/archive/data/{t:%Y/%m/%d}/GIS/uscomp/n0q_{t:%Y%m%d%H%M}.png"
WEST0, NORTH0, DX = -126.0, 50.0, 0.005
SHAPE = (5400, 12200)


@dataclass
class Frame:
    time: datetime
    dbz: np.ndarray        # float32, NaN = no data / no echo
    west: float            # lon of centre of column 0
    north: float           # lat of centre of row 0
    dx: float = DX

    def rc(self, lat: float, lon: float) -> tuple[float, float]:
        return (self.north - lat) / self.dx, (lon - self.west) / self.dx

    def latlon(self, r: float, c: float) -> tuple[float, float]:
        return self.north - r * self.dx, self.west + c * self.dx


def decode(idx: np.ndarray) -> np.ndarray:
    d = idx.astype(np.float32) * 0.5 - 32.5
    d[idx == 0] = np.nan
    return d


def crop(full_idx: np.ndarray, lat: float, lon: float, half_deg: float, t: datetime) -> Frame:
    if full_idx.shape != SHAPE:
        raise ValueError(f"unexpected mosaic shape {full_idx.shape}; georeference may have changed")
    r0 = int(round((NORTH0 - (lat + half_deg)) / DX))
    r1 = int(round((NORTH0 - (lat - half_deg)) / DX)) + 1
    c0 = int(round(((lon - half_deg) - WEST0) / DX))
    c1 = int(round(((lon + half_deg) - WEST0) / DX)) + 1
    sub = full_idx[r0:r1, c0:c1]
    return Frame(time=t, dbz=decode(sub), west=WEST0 + c0 * DX, north=NORTH0 - r0 * DX)


def encode(dbz: np.ndarray) -> np.ndarray:
    """The mosaic's own palette index back from decoded dBZ (exact: dBZ = index * 0.5 - 32.5, NaN = 0)."""
    idx = np.rint((np.nan_to_num(dbz, nan=-32.5) + 32.5) * 2.0)
    return np.clip(idx, 0, 255).astype(np.uint8)


def _cache_path(cache: Path, t: datetime, lat: float, lon: float, half_deg: float) -> Path:
    return cache / f"n0q_{t:%Y%m%d%H%M}_{lat:.4f}_{lon:.4f}_{half_deg:.3f}.npz"


def _cached(cache: Path | None, t: datetime, lat: float, lon: float, half_deg: float) -> Frame | None:
    if cache is None:
        return None
    p = _cache_path(cache, t, lat, lon, half_deg)
    try:
        z = np.load(p)
        return Frame(time=t, dbz=decode(z["idx"]), west=float(z["west"]), north=float(z["north"]))
    except Exception:
        return None


def _store(cache: Path | None, f: Frame, lat: float, lon: float, half_deg: float) -> None:
    if cache is None:
        return
    try:
        cache.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(_cache_path(cache, f.time, lat, lon, half_deg), idx=encode(f.dbz), west=f.west, north=f.north)
    except Exception:
        pass


def prune_cache(cache: Path, now: datetime, keep_min: int) -> None:
    """Drop cached frames older than `keep_min` minutes."""
    if not cache.is_dir():
        return
    cut = now.astimezone(UTC) - timedelta(minutes=keep_min)
    for p in cache.glob("n0q_*.npz"):
        try:
            t = datetime.strptime(p.name[4:16], "%Y%m%d%H%M").replace(tzinfo=UTC)
        except ValueError:
            continue
        if t < cut:
            p.unlink(missing_ok=True)


def cached_frames(cache: Path, lat: float, lon: float, half_deg: float, now: datetime, want: int,
                  span_min: int) -> list[Frame]:
    """The newest `want` cached frames within `span_min` minutes before `now`, oldest-first; never downloads (the
    shadow nowcast reads what the live cycle already fetched)."""
    if not cache.is_dir():
        return []
    cut = now.astimezone(UTC) - timedelta(minutes=span_min)
    times = []
    for p in cache.glob(f"n0q_*_{lat:.4f}_{lon:.4f}_{half_deg:.3f}.npz"):
        try:
            t = datetime.strptime(p.name[4:16], "%Y%m%d%H%M").replace(tzinfo=UTC)
        except ValueError:
            continue
        if cut <= t <= now:
            times.append(t)
    out = [f for t in sorted(times)[-want:] if (f := _cached(cache, t, lat, lon, half_deg)) is not None]
    return out


def fetch_frames(s, lat: float, lon: float, half_deg: float, now: datetime,
                 want: int, span_min: int, budget_s: float = 120.0,
                 clock=time.monotonic, cache: Path | None = None,
                 stats: dict | None = None) -> tuple[list[Frame], list[str]]:
    """Newest-first search back `span_min` minutes; returns frames oldest-first.

    `budget_s` caps the whole search: when IEM stalls on connect, each frame used to cost minutes of retries and
    the update job hit its time limit before publishing anything (Dec 21). Past the budget we stop with whatever
    frames we have; no frames is the existing no-radar path.

    `cache` (five-minute cycle, step 3): cropped frames already downloaded by an earlier run are read from disk, so a
    run downloads only the frames it has not seen (about one). A cached frame is the same crop of the same mosaic, so
    the frames returned are identical either way. `stats` counts downloads and cache hits."""
    t = now.astimezone(UTC).replace(second=0, microsecond=0)
    t -= timedelta(minutes=t.minute % 5)
    frames, errs = [], []
    t0 = clock()
    for k in range(span_min // 5 + 1):
        if len(frames) >= want:
            break
        if clock() - t0 > budget_s:
            errs.append(f"gave up after {budget_s:.0f} s (IEM slow or unreachable)")
            break
        tt = t - timedelta(minutes=5 * k)
        hit = _cached(cache, tt, lat, lon, half_deg)
        if hit is not None:
            frames.append(hit)
            if stats is not None:
                stats["cached"] = stats.get("cached", 0) + 1
            continue
        url = URL.format(t=tt)
        try:
            r = s.get(url, timeout=(10, 40))
            if r.status_code == 404:
                continue
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content))
            if img.mode != "P":
                raise ValueError(f"mode {img.mode}, expected palette PNG")
            f = crop(np.asarray(img), lat, lon, half_deg, tt)
            frames.append(f)
            _store(cache, f, lat, lon, half_deg)
            if stats is not None:
                stats["downloaded"] = stats.get("downloaded", 0) + 1
        except Exception as e:
            errs.append(f"{tt:%H:%M}Z: {e}")
    return sorted(frames, key=lambda f: f.time), errs
