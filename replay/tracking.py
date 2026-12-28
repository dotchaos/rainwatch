"""Motion carried between runs: a step 2 experiment, gate-only (Dec 28 decision: production keeps its motion algorithm).

The replay gate showed carried motion halves motion jumps and 60-minute swings but does not improve forecast accuracy,
and costs a little arrival and heavy-rain detection (replay/tune.py; PR #61). It stays here so the gate can keep
comparing it; production never imports it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from rainwatch.nowcast import KM_PER_DEG, Motion

@dataclass(frozen=True)
class TrackParams:
    """How a run's motion estimate is combined with the motion carried from earlier runs.

    A new estimate that agrees with the carried motion (direction within `agree_deg`, speed within a factor of
    `agree_ratio`) refines it: the two are blended, the new one weighted by its confidence. One that disagrees is held
    back for one frame: if the next frame's estimate agrees with it, the storm really changed course or speed and the
    motion switches at once; if not, it was a one-frame jump and is dropped. Carried motion older than `max_age_min`
    is ignored. Tuned on the replay gate's tune storms only (replay/storms.py)."""
    agree_deg: float = 45.0
    agree_ratio: float = 1.6
    w_high: float = 0.7
    w_medium: float = 0.5
    w_low: float = 0.35
    max_age_min: float = 30.0
    confirm_within_min: float = 20.0   # a held estimate can be confirmed by the next run within this long
    slow_kmh: float = 10.0     # below this, direction is noise: two slow motions agree whatever their headings

    def weight(self, conf: str) -> float:
        return {"high": self.w_high, "medium": self.w_medium}.get(conf, self.w_low)


TRACK = TrackParams()
_CONF = ("low", "medium", "high")


def _motion_from_v(vy: float, vx: float, lat: float, dx: float, **kw) -> Motion:
    px_km = dx * KM_PER_DEG
    north, east = -vy * px_km * 60, vx * px_km * math.cos(math.radians(lat)) * 60
    kw.pop("note", None)
    return Motion(vy=vy, vx=vx, known=True, speed_kmh=math.hypot(north, east),
                  toward_deg=math.degrees(math.atan2(east, north)) % 360, **kw)


def _agree(a: dict, b: dict, p: TrackParams) -> bool:
    if a["speed"] < p.slow_kmh and b["speed"] < p.slow_kmh:
        return True
    diff = abs((a["toward"] - b["toward"] + 180) % 360 - 180)
    hi, lo = max(a["speed"], b["speed"]), max(min(a["speed"], b["speed"]), 1e-6)
    return diff <= p.agree_deg and hi / lo <= p.agree_ratio


def _rec(m: Motion, t: datetime) -> dict:
    return {"t": t.isoformat(), "vy": m.vy, "vx": m.vx, "speed": m.speed_kmh, "toward": m.toward_deg,
            "source": m.source, "confidence": m.confidence}


def track(cand: Motion, state: dict | None, t0: datetime, lat: float, dx: float,
          p: TrackParams = TRACK) -> tuple[Motion, dict | None]:
    """Combine this run's motion estimate `cand` (frame time t0) with the state carried from earlier runs.
    Returns the motion to use and the state to carry forward. The state is plain JSON."""
    prior = (state or {}).get("motion")
    if prior and datetime.fromisoformat(prior["t"]) >= t0:
        # the same frame again (two runs between frames): reuse what that frame produced, nothing new to learn
        m = (state or {}).get("used")
        return (_motion_from_v(m["vy"], m["vx"], lat, dx, confidence=m["confidence"], source=m["source"], note="")
                if m else cand), state
    if prior and (t0 - datetime.fromisoformat(prior["t"])).total_seconds() / 60 > p.max_age_min:
        prior = None
    if not cand.known:
        if not prior:
            return cand, state
        # echoes but no trackable motion this frame: keep the recent motion rather than stop forecasting
        m = _motion_from_v(prior["vy"], prior["vx"], lat, dx, confidence="low", source=prior["source"],
                           note="radar tracking failed this frame; recent motion kept")
        return m, {**(state or {}), "pending": None, "used": {**_rec(m, t0), "note": ""}}
    c = _rec(cand, t0)
    if not prior:
        return cand, {"motion": c, "pending": None, "used": c}
    if _agree(c, prior, p):
        w = p.weight(cand.confidence)
        m = _motion_from_v(w * cand.vy + (1 - w) * prior["vy"], w * cand.vx + (1 - w) * prior["vx"], lat, dx,
                           confidence=cand.confidence, source=cand.source)
        r = _rec(m, t0)
        return m, {"motion": r, "pending": None, "used": r}
    pend = (state or {}).get("pending")
    if pend and (t0 - datetime.fromisoformat(pend["t"])).total_seconds() <= p.confirm_within_min * 60 and _agree(c, pend, p):
        # two frames in a row agree on a new motion: a genuine change; switch now
        m = _motion_from_v((cand.vy + pend["vy"]) / 2, (cand.vx + pend["vx"]) / 2, lat, dx,
                           confidence=cand.confidence, source=cand.source)
        r = _rec(m, t0)
        return m, {"motion": r, "pending": None, "used": r}
    # disagrees with the carried motion and is not yet confirmed: keep the carried motion one more frame
    conf = _CONF[max(0, _CONF.index(prior["confidence"]) - 1)]
    m = _motion_from_v(prior["vy"], prior["vx"], lat, dx, confidence=conf, source=prior["source"],
                       note="a new motion estimate awaits confirmation by the next frame")
    return m, {"motion": prior, "pending": c, "used": {**_rec(m, t0), "note": ""}}


