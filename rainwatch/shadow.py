"""Nowcast by lead time, in shadow (plan step 4). Nothing here reaches the card.

Every fast cycle (5 min) this records, for leads 0–120 min in 5-minute steps:
  radar    the production extrapolation (nowcast.steps, the same members `run` sums into hours: 49 upstream positions
           x arrival -20..+20 min x intensity 0.75..1.25), as rates: p10/p50/p90 in/h and the share of members at or
           above the measurable and heavy rates (cfg.any_in, cfg.heavy_in, read as in/h)
  model    the last full run's ensemble for the clock hour the lead falls in (latest.json: the ensemble's hourly
           median, in/h, and its share at or above the measurable rate)
  blend    radar alone to 60 min, model alone from 90 min, linear between (the approved plan's 60–90 min handover)
Both versions (radar-only and blended) are archived (data/shadow/YYYY-MM.jsonl), so each can be scored by lead
against later radar frames and the gauge before either is shown.

Also, for the planned radar wording (still not shown):
  nearest    the nearest rain of any intensity in the radar view (a patch, not a speckle), with a place name
  strongest  the strongest band in view, nearest instance, with a place name
  arrival    when the extrapolated median first reaches measurable / heavy at the block, and where that rain is now
             (the upstream point on the motion track), e.g. "near Half Moon Bay, arriving about 5:45 PM"
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from . import nowcast, places
from .model import hour_floor
from .now import BANDS, MIN_PIXELS, _patch_count, band_index

LEADS_MIN = list(range(0, 125, nowcast.STEP_MIN))      # 0, 5, ... 120
BLEND_FROM_MIN, BLEND_TO_MIN = 60, 90                  # radar weight 1 until 60 min, 0 from 90 min (approved plan)
SCHEMA = "shadow-1"
STEERING_MAX_AGE = timedelta(hours=3)


def radar_weight(lead_min: float) -> float:
    if lead_min <= BLEND_FROM_MIN:
        return 1.0
    if lead_min >= BLEND_TO_MIN:
        return 0.0
    return round((BLEND_TO_MIN - lead_min) / (BLEND_TO_MIN - BLEND_FROM_MIN), 3)


def model_hours(report: dict | None) -> dict[datetime, dict]:
    """The last full run's ensemble per clock hour: hourly median rate (in/h) and its measurable share."""
    out = {}
    for r in (report or {}).get("rows", []):
        if r.get("missing"):
            continue
        ens = (r.get("sources") or {}).get("ens")
        sig = (r.get("sig") or {}).get("ensemble") or {}
        if ens is None and not sig:
            continue
        out[datetime.fromisoformat(r["t"])] = {"rate": ens, "pAny": sig.get("p")}
    return out


def _feature(f, lat: float, lon: float, mask: np.ndarray) -> dict | None:
    """The nearest pixel of a mask (patches of at least MIN_PIXELS in a 3x3, as now.py), described with a place."""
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
    bands = band_index(f.dbz, heavy_in)
    near = _feature(f, lat, lon, bands >= 1)
    top = int(bands.max()) if bands.size else 0
    strong = _feature(f, lat, lon, bands >= top) if top >= 1 else None
    return {"nearest": {**near, "band": "light or heavier"} if near else None,
            "strongest": {**strong, "band": BANDS[top]} if strong else None}


def record(frames: list, cfg, now: datetime, report: dict | None, steering: tuple[float, float] | None) -> dict:
    rec: dict = {"schema": SCHEMA, "generated": now.isoformat(), "frameTime": None, "radar": None, "leads": [],
                 "blend": [BLEND_FROM_MIN, BLEND_TO_MIN], "modelRun": (report or {}).get("generated")}
    mh = model_hours(report)
    st = None
    if frames:
        f = frames[-1]
        rec["frameTime"] = f.time.isoformat()
        rec.update(features(f, cfg.lat, cfg.lon, cfg.heavy_in))
        if len(frames) >= 2:
            st = nowcast.steps(frames, cfg.lat, cfg.lon, LEADS_MIN[-1] / 60, steering)
            m = st.motion
            rec["radar"] = {"frames": len(frames), "motion": m.describe(), "known": m.known, "confidence": m.confidence,
                            "source": m.source, "speedKmh": round(m.speed_kmh, 1), "towardDeg": round(m.toward_deg),
                            "noEcho": st.no_echo, "extrapolated": st.extrapolated}
    t0 = st.t0 if st else (frames[-1].time if frames else now)
    arrival: dict = {}
    for lead in LEADS_MIN:
        t = t0 + timedelta(minutes=lead)
        k = lead // nowcast.STEP_MIN
        rad = None
        if st is not None and (st.extrapolated or st.no_echo):
            r = st.rates(k) if st.extrapolated else np.zeros(1)
            rad = [round(float(x), 3) for x in np.percentile(r, [10, 50, 90])] + [
                round(float((r >= cfg.any_in).mean()), 3), round(float((r >= cfg.heavy_in).mean()), 3)]
            for name, thr in (("measurable", cfg.any_in), ("heavy", cfg.heavy_in)):
                if name not in arrival and rad[1] >= thr:
                    a = {"leadMin": lead, "time": t.isoformat()}
                    if st.extrapolated and k < len(st.centre):
                        lat, lon = frames[-1].latlon(*st.centre[k])
                        a.update(places.describe(lat, lon, (cfg.lat, cfg.lon)))
                    arrival[name] = a
        mod = mh.get(hour_floor(t))
        mod = None if mod is None else [mod["rate"], mod["pAny"]]
        w = radar_weight(lead)
        if rad is not None and mod is not None and mod[0] is not None:
            p = None if mod[1] is None else round(w * rad[3] + (1 - w) * mod[1], 3)
            blend = [round(w * rad[1] + (1 - w) * mod[0], 3), p, "blend"]
        elif rad is not None:
            blend = [rad[1], rad[3], "radar only (no model hour)"]
        elif mod is not None and mod[0] is not None:
            blend = [mod[0], mod[1], "model only (no radar extrapolation)"]
        else:
            blend = None
        # compact row: lead, radar [p10, p50, p90, pAny, pHeavy], model [rate, pAny], radar weight, blend [rate, pAny, basis]
        rec["leads"].append([lead, rad, mod, w, blend])
    rec["arrival"] = arrival
    return rec


def read_steering(path: Path, now: datetime) -> tuple[float, float] | None:
    """The 700 hPa wind the last full run fetched, when recent (the fast cycle makes no model requests)."""
    try:
        d = json.loads(path.read_text())
        if now - datetime.fromisoformat(d["fetched"]) <= STEERING_MAX_AGE and d.get("steering"):
            return tuple(d["steering"])
    except Exception:
        pass
    return None


def write_steering(path: Path, steering, now: datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fetched": now.isoformat(), "steering": list(steering) if steering else None}))


def append(rec: dict, log: Path) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as fh:
        fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
