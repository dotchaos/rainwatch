"""What the radar shows now at the block and nearby: observed conditions only (five-minute cycle, plan step 3).

`now.json` describes the latest radar frame and nothing else: no prediction, no motion, no rate in in/h on the card.
Intensity is named by band, using the engine's existing scales and no new thresholds:
  no echo   below the engine's echo line (ECHO_DBZ, 15 dBZ)
  light     Marshall-Palmer rate under 0.10"/h   (the card's existing intensity scale, card.py)
  moderate  0.10"/h up to the heavy hour
  heavy     the config's heavy hour (heavy_in, 0.20"/h) and up
The radar can't see all drizzle, so "no echo" is said as no radar echo, never as dry.

Fast mode (`python -m rainwatch.now`): reuse cached frames, download the newest, write site/now.json and append the
record to a log that the next full run archives in one batch (no commit per fast run).
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from .config import Config
from .engine import ECHO_DBZ, RADAR_FRESH_MIN
from .model import UTC
from .nowcast import KM_PER_DEG, rate_in_per_hr
from .sources import radar
from .net import session

NEAR_KM = 25.0          # how far around the block "nearby" rain is reported (display reach, not a forecast setting)
MIN_PIXELS = 5          # a nearby band needs this many pixels of it or stronger in a 3x3 patch (no single speckles)
BANDS = ("none", "light", "moderate", "heavy")
DIRS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
LIGHT_MAX_IN = 0.10     # the card's light/moderate break (card.py, five-day rows)


def band_index(dbz: np.ndarray, heavy_in: float) -> np.ndarray:
    """0 none, 1 light, 2 moderate, 3 heavy, per pixel."""
    d = np.nan_to_num(np.asarray(dbz, dtype=np.float64), nan=-99.0)
    r = rate_in_per_hr(d)
    out = np.where(r >= heavy_in, 3, np.where(r >= LIGHT_MAX_IN, 2, 1))
    return np.where(d >= ECHO_DBZ, out, 0).astype(np.int8)


def _patch_count(mask: np.ndarray) -> np.ndarray:
    """How many pixels of `mask` are in each pixel's 3x3 patch."""
    m = np.pad(mask.astype(np.int16), 1)
    h, w = mask.shape
    return sum(m[1 + dr:1 + dr + h, 1 + dc:1 + dc + w] for dr in (-1, 0, 1) for dc in (-1, 0, 1))


def observe(f: radar.Frame, lat: float, lon: float, heavy_in: float, near_km: float = NEAR_KM) -> dict:
    """The block and the nearest stronger rain. The block is the radar right over it: the median of the 3x3 pixels
    around the point (about 1.6 km across; one speckle can't set it), not the strongest pixel of a wider window, so a
    heavy cell passing a kilometre or two away is reported as nearby, never as "at your block" (Dec 28 review)."""
    ri, ci = (int(round(x)) for x in f.rc(lat, lon))
    h, w = f.dbz.shape
    block = None
    if 0 <= ri < h and 0 <= ci < w:
        win = f.dbz[max(ri - 1, 0):ri + 2, max(ci - 1, 0):ci + 2]
        dbz = float(np.median(np.nan_to_num(win, nan=-32.5)))
        dbz = dbz if dbz > -32.5 else None
        b = int(band_index(np.array([dbz if dbz is not None else np.nan]), heavy_in)[0])
        block = {"dbz": None if dbz is None else round(dbz, 1), "band": BANDS[b]}
    nearby = None
    if block is not None and block["band"] != "heavy":
        bands = band_index(f.dbz, heavy_in)
        here = BANDS.index(block["band"])
        rr, cc = np.mgrid[0:h, 0:w]
        dn = (ri - rr) * f.dx * KM_PER_DEG                                    # km north of the block
        de = (cc - ci) * f.dx * KM_PER_DEG * math.cos(math.radians(lat))     # km east
        dist = np.hypot(dn, de)
        for b in (3, 2, 1):                       # the strongest band within reach that is stronger than the block
            if b <= here:
                break
            ok = (bands >= b) & (_patch_count(bands >= b) >= MIN_PIXELS) & (dist <= near_km)
            if ok.any():
                k = np.argmin(np.where(ok, dist, np.inf))
                y, x = np.unravel_index(k, dist.shape)
                km = float(dist[y, x])
                ang = (math.degrees(math.atan2(de[y, x], dn[y, x])) + 360) % 360
                nearby = {"band": BANDS[b], "km": max(1, int(round(km))), "dir": DIRS[int((ang + 22.5) // 45) % 8]}
                break
    return {"block": block, "nearby": nearby}


def now_record(frames: list[radar.Frame], cfg, now: datetime, stats: dict | None = None) -> dict:
    rec: dict = {"generated": now.isoformat(), "frameTime": None, "fresh": False, "block": None, "nearby": None,
                 "nearKm": NEAR_KM, "source": "NEXRAD mosaic (IEM N0Q)"}
    if frames:
        f = frames[-1]
        rec.update(frameTime=f.time.isoformat(), fresh=(now - f.time).total_seconds() <= RADAR_FRESH_MIN * 60,
                   **observe(f, cfg.lat, cfg.lon, cfg.heavy_in))
    if stats is not None:
        rec["frames"] = {"downloaded": stats.get("downloaded", 0), "cached": stats.get("cached", 0)}
    return rec


def write(rec: dict, out: Path, log: Path | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "now.json").write_text(json.dumps(rec))
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")


def flush_log(log: Path, data: Path, sub: str = "now") -> int:
    """Archive the fast-cycle records in one batch (data/<sub>/YYYY-MM.jsonl: now, or shadow for the shadow nowcast);
    the log is emptied. Returns the count."""
    if not log.is_file():
        return 0
    lines = [x for x in log.read_text().splitlines() if x.strip()]
    by_month: dict[str, list[str]] = {}
    for x in lines:
        try:
            by_month.setdefault(json.loads(x)["generated"][:7], []).append(x)
        except Exception:
            continue
    for m, xs in by_month.items():
        p = data / sub / f"{m}.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a") as fh:
            fh.write("\n".join(xs) + "\n")
    log.unlink()
    return len(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rainwatch.now", description="Fast cycle: observed radar now -> now.json")
    ap.add_argument("--out", default="site")
    ap.add_argument("--frames", default=None, help="frame cache directory")
    ap.add_argument("--log", default=None, help="fast-cycle record log, archived by the next full run")
    ap.add_argument("--shadow", default=None, help="shadow nowcast log (plan step 4), archived by the next full run")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = Config.load(a.config)
    now = datetime.now(UTC)
    cache = Path(a.frames) if a.frames else None
    stats: dict = {}
    # the shadow nowcast needs the motion frames: cached ones are reused, so normally only the newest is downloaded
    frames, errs = radar.fetch_frames(session(cfg.contact), cfg.lat, cfg.lon, cfg.radar_box_deg, now,
                                      cfg.radar_frames if a.shadow else 1, cfg.radar_span_min, budget_s=90.0,
                                      cache=cache, stats=stats)
    if cache:
        radar.prune_cache(cache, now, cfg.radar_span_min + 15)
    rec = now_record(frames, cfg, now, stats)
    if errs and not frames:
        rec["errors"] = errs[:3]
    write(rec, Path(a.out), Path(a.log) if a.log else None)
    print("now:", json.dumps({k: rec[k] for k in ("frameTime", "fresh", "block", "nearby", "frames")}))
    if a.shadow:   # plan step 4, never shown: nowcast by lead time, archived by the next full run
        from . import shadow
        try:
            rep_p = Path(a.out) / "latest.json"
            report = json.loads(rep_p.read_text()) if rep_p.is_file() else None
            steer = shadow.read_steering(cache.parent / "steering.json", now) if cache else None
            sh = shadow.record(frames, cfg, now, report, steer)
            shadow.append(sh, Path(a.shadow))
            print("shadow:", json.dumps({"radar": sh["radar"], "arrival": sh["arrival"], "nearest": sh.get("nearest")}))
        except Exception as e:  # noqa: BLE001 - shadow work never affects now.json
            print("shadow nowcast:", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
