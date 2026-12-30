"""Nowcast by lead time, in shadow (plan step 4). Nothing here reaches the card, now.json or live.json.

Runs as its own workflow step after the page is published (`python -m rainwatch.shadow`), from files the live cycle
already wrote: cached radar frames (no downloads), and the full run's model inputs (`.rw/shadow-model.json`, written
by rainwatch/__main__.py; no model requests). Errors and time limits cannot affect the published update.

Each record (data/shadow/YYYY-MM.jsonl, one per 5-minute tick) keeps, for leads 0–120 min in 5-minute steps:
  radar   the production extrapolation (nowcast.steps members), as rates: [p10, p50, p90, pWet, pHeavy] in/h and
          the shares of members at or above WET_RATE and cfg.heavy_in. None when radar is unavailable (no frame, or
          the newest is stale): unavailable is never recorded as zero. Zeros only when fresh frames show no echo.
  model   independent of radar, at native resolution:
            iv    index into `intervals`: the ensemble's own native intervals (3 h or 6 h, coarsest common step),
                  with the shares of members whose interval-average rate reaches measurable and heavy (pRate)
            ens   the pooled ensemble's hourly figure: [median, share of member hours >= heavy, >= measurable]
                  (hourly member values; 3-hourly models' totals are spread over their hours, so this is a finer
                  but less native figure than the interval, kept beside it, never instead of it)
            hrrr, nbm   the deterministic hourly values (both native hourly)
  w       radar weight: 1 to 60 min, 0 from 90 min, linear between (the approved 60–90 min handover)
  blend   [rate, pWet, pHeavy]: w x radar + (1 - w) x the model interval; radar alone or model alone when the other
          is missing (basis recorded)
plus radar status and age, nearest / strongest rain with place names, arrival time and place on the motion track,
and timing: when the frame was taken, when this record was made, the workflow run (for publish time), and how long
the shadow step took.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from . import nowcast, places
from .config import Config
from .model import UTC, hour_floor

LEADS_MIN = list(range(0, 125, nowcast.STEP_MIN))      # 0, 5, ... 120
BLEND_FROM_MIN, BLEND_TO_MIN = 60, 90                  # radar weight 1 until 60 min, 0 from 90 min (approved plan)
WET_RATE = 0.02                                        # in/h at an instant: the replay research's wet definition
SCHEMA = "shadow-2"
STEERING_MAX_AGE = timedelta(hours=3)
MODEL_MAX_AGE = timedelta(hours=3)


def radar_weight(lead_min: float) -> float:
    if lead_min <= BLEND_FROM_MIN:
        return 1.0
    if lead_min >= BLEND_TO_MIN:
        return 0.0
    return round((BLEND_TO_MIN - lead_min) / (BLEND_TO_MIN - BLEND_FROM_MIN), 3)


# ---------- model inputs, written by the full run ----------
def model_inputs(report: dict, ens, det: list, cfg, now: datetime, hours: int = 6) -> dict:
    """What the shadow needs from a full run, independent of radar: native intervals and hourly model values."""
    end = now + timedelta(hours=hours)
    first = hour_floor(now) - timedelta(hours=1)   # a fast tick's frame can lie in the previous clock hour
    ivs = [{"start": v["start"], "end": v["end"], "hours": v["hours"], "members": v.get("members"),
            "pWet": (v.get("pRate") or {}).get(f"{cfg.any_in:.2f}"), "pHeavy": (v.get("pRate") or {}).get(f"{cfg.heavy_in:.2f}"),
            "rate": (v.get("rate") or [None, None, None])[1], "pMeasurable": v.get("pMeasurable")}
           for v in report.get("intervals") or []
           if datetime.fromisoformat(v["end"]) > now - timedelta(hours=1) and datetime.fromisoformat(v["start"]) < end]
    hrs: dict[str, dict] = {}
    for t in sorted(ens.values) if ens else []:
        if first <= t < end:
            ph, pa = ens.p_exceed(t, cfg.heavy_in), ens.p_exceed(t, cfg.any_in)
            hrs[t.isoformat()] = {"ens": [round(ens.values[t], 3), None if ph is None else round(ph, 3),
                                          None if pa is None else round(pa, 3)]}
    for d in det or []:
        if d.key in ("hrrr", "nbm"):
            for t, v in d.values.items():
                if first <= t < end:
                    hrs.setdefault(t.isoformat(), {})[d.key] = round(v, 3)
    return {"generated": now.isoformat(), "intervals": ivs, "hours": hrs}


def write_inputs(state: Path, now: datetime, steering, model: dict | None) -> None:
    state.mkdir(parents=True, exist_ok=True)
    (state / "steering.json").write_text(json.dumps({"fetched": now.isoformat(), "steering": list(steering) if steering else None}))
    if model is not None:
        (state / "shadow-model.json").write_text(json.dumps(model, separators=(",", ":")))


def read_steering(path: Path, now: datetime) -> tuple[float, float] | None:
    try:
        d = json.loads(path.read_text())
        if now - datetime.fromisoformat(d["fetched"]) <= STEERING_MAX_AGE and d.get("steering"):
            return tuple(d["steering"])
    except Exception:
        pass
    return None


def read_model(path: Path, now: datetime) -> dict | None:
    try:
        d = json.loads(path.read_text())
        return d if now - datetime.fromisoformat(d["generated"]) <= MODEL_MAX_AGE else None
    except Exception:
        return None


# ---------- radar features ----------
def _feature(f, lat: float, lon: float, mask: np.ndarray) -> dict | None:
    from .now import MIN_PIXELS, _patch_count
    ok = mask & (_patch_count(mask) >= MIN_PIXELS)
    if not ok.any():
        return None
    r0, c0 = f.rc(lat, lon)
    h, w = f.dbz.shape
    rr, cc = np.mgrid[0:h, 0:w]
    dist = np.hypot(rr - r0, (cc - c0) * np.cos(np.radians(lat)))
    k = int(np.argmin(np.where(ok, dist, np.inf)))
    y, x = np.unravel_index(k, dist.shape)
    plat, plon = f.latlon(float(y), float(x))
    return places.describe(plat, plon, (lat, lon))


def features(f, lat: float, lon: float, heavy_in: float) -> dict:
    from .now import BANDS, band_index
    bands = band_index(f.dbz, heavy_in)
    near = _feature(f, lat, lon, bands >= 1)
    top = int(bands.max()) if bands.size else 0
    strong = _feature(f, lat, lon, bands >= top) if top >= 1 else None
    return {"nearest": {**near, "band": "light or heavier"} if near else None,
            "strongest": {**strong, "band": BANDS[top]} if strong else None}


def radar_status(frames: list, now: datetime, span_min: int) -> tuple[str, float | None]:
    """unavailable (no frame) / stale (newest older than the frame search span) / empty (the whole crop has no
    return at all, not even clear-air echo: a possible mosaic gap, kept apart from 'no echo') / ok."""
    if not frames:
        return "unavailable", None
    age = (now - frames[-1].time).total_seconds() / 60
    if age > span_min:
        return "stale", round(age, 1)
    if not np.isfinite(frames[-1].dbz).any():
        return "empty", round(age, 1)
    return "ok", round(age, 1)


# ---------- the record ----------
def record(frames: list, cfg, now: datetime, model: dict | None, steering: tuple[float, float] | None) -> dict:
    status, age = radar_status(frames, now, cfg.radar_span_min)
    rec: dict = {"schema": SCHEMA, "generated": now.isoformat(), "frameTime": frames[-1].time.isoformat() if frames else None,
                 "frameAgeMin": age, "radarStatus": status, "radar": None, "leads": [],
                 "blend": [BLEND_FROM_MIN, BLEND_TO_MIN], "wetRate": WET_RATE, "heavyRate": cfg.heavy_in,
                 "modelRun": (model or {}).get("generated"), "intervals": [], "nearest": None, "strongest": None}
    st = None
    usable = status in ("ok", "empty")
    if frames and usable:
        f = frames[-1]
        rec.update(features(f, cfg.lat, cfg.lon, cfg.heavy_in))
        if len(frames) >= 2:
            st = nowcast.steps(frames, cfg.lat, cfg.lon, LEADS_MIN[-1] / 60, steering)
            m = st.motion
            rec["radar"] = {"frames": len(frames), "motion": m.describe(), "known": m.known, "confidence": m.confidence,
                            "source": m.source, "speedKmh": round(m.speed_kmh, 1), "towardDeg": round(m.toward_deg),
                            "noEcho": st.no_echo, "extrapolated": st.extrapolated}
    t0 = st.t0 if st else (frames[-1].time if frames and usable else now)   # leads count from the frame, or from now
    ivs = (model or {}).get("intervals") or []
    hrs = (model or {}).get("hours") or {}
    used: dict[int, int] = {}
    arrival: dict = {}
    for lead in LEADS_MIN:
        t = t0 + timedelta(minutes=lead)
        k = lead // nowcast.STEP_MIN
        rad = None
        if st is not None and (st.extrapolated or st.no_echo):
            r = st.rates(k) if st.extrapolated else np.zeros(1)
            rad = [round(float(x), 3) for x in np.percentile(r, [10, 50, 90])] + [
                round(float((r >= WET_RATE).mean()), 3), round(float((r >= cfg.heavy_in).mean()), 3)]
            for name, thr in (("wet", WET_RATE), ("heavy", cfg.heavy_in)):
                if name not in arrival and rad[1] >= thr:
                    a = {"leadMin": lead, "time": t.isoformat()}
                    if st.extrapolated and k < len(st.centre):
                        lat, lon = frames[-1].latlon(*st.centre[k])
                        a.update(places.describe(lat, lon, (cfg.lat, cfg.lon)))
                    arrival[name] = a
        ii = next((i for i, v in enumerate(ivs) if datetime.fromisoformat(v["start"]) <= t < datetime.fromisoformat(v["end"])), None)
        iv = None
        if ii is not None:
            iv = used.setdefault(ii, len(used))
        h = hrs.get(hour_floor(t).isoformat()) or {}
        w = radar_weight(lead)
        mv = ivs[ii] if ii is not None else None
        mod = None if mv is None or mv.get("rate") is None else [mv["rate"], mv.get("pWet"), mv.get("pHeavy")]
        if rad is not None and mod is not None:
            mix = lambda a, b: None if a is None or b is None else round(w * a + (1 - w) * b, 3)  # noqa: E731
            blend = [mix(rad[1], mod[0]), mix(rad[3], mod[1]), mix(rad[4], mod[2]), "blend"]
        elif rad is not None:
            blend = [rad[1], rad[3], rad[4], "radar only (no model interval)"]
        elif mod is not None:
            blend = [*mod, f"model only (radar {status})" if status != "ok" else "model only (radar without motion)"]
        else:
            blend = None
        rec["leads"].append([lead, rad, iv, h.get("ens"), h.get("hrrr"), h.get("nbm"), w, blend])
    rec["intervals"] = [ivs[i] for i, _ in sorted(used.items(), key=lambda x: x[1])]
    rec["arrival"] = arrival
    return rec


def append(rec: dict, log: Path) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as fh:
        fh.write(json.dumps(rec, separators=(",", ":")) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Shadow nowcast record (never displayed)")
    ap.add_argument("--frames", required=True, help="the live cycle's radar frame cache (read only)")
    ap.add_argument("--state", required=True, help="folder with steering.json and shadow-model.json from the full run")
    ap.add_argument("--log", required=True)
    ap.add_argument("--archive", default=None, help="data folder: move the log into data/shadow/YYYY-MM.jsonl")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    t_start = time.monotonic()
    from .sources import radar
    cfg = Config.load(a.config)
    now = datetime.now(UTC)
    state = Path(a.state)
    frames = radar.cached_frames(Path(a.frames), cfg.lat, cfg.lon, cfg.radar_box_deg, now, cfg.radar_frames, cfg.radar_span_min)
    rec = record(frames, cfg, now, read_model(state / "shadow-model.json", now), read_steering(state / "steering.json", now))
    rec["run"] = {"id": os.environ.get("GITHUB_RUN_ID"), "mode": os.environ.get("RAINWATCH_MODE"),
                  "seconds": round(time.monotonic() - t_start, 2)}
    append(rec, Path(a.log))
    print("shadow:", json.dumps({k: rec[k] for k in ("radarStatus", "frameAgeMin", "arrival", "nearest", "run")}))
    if a.archive:
        from .now import flush_log
        print("shadow records archived:", flush_log(Path(a.log), Path(a.archive), "shadow"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
