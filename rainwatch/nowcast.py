"""Radar nowcast: estimate echo motion from successive mosaics, extrapolate the latest frame,
and turn a neighborhood of upstream pixels into a sample of possible hourly totals.

Assumptions (stated on the page): echoes keep their current intensity and motion (Lagrangian
persistence); position uncertainty grows with lead time. No growth/decay of cells.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

from .model import MM_PER_IN, Series, hour_floor
from .sources.radar import Frame

KM_PER_DEG = 111.2
STEP_MIN = 5
MIN_DBZ_RAIN = 10.0     # below this, treat as no rain (noise, drizzle-free clutter)
CAP_DBZ = 55.0          # above ~55 dBZ hail contamination inflates Z-R rates
MAX_SPEED_KMH = 130.0
# Uncertainty the extrapolation can't see on its own: front arrival/exit timing, and the
# radar-to-ground conversion (Z-R relationship, beam height, terrain shadowing). These spreads
# are starting values; the gauge scoreboard is how they get tuned.
TIME_SHIFTS_MIN = (-20, -10, 0, 10, 20)
INTENSITY_FACTORS = (0.75, 1.0, 1.25)


def rate_in_per_hr(dbz) -> np.ndarray:
    """Marshall-Palmer Z = 200 R^1.6. 35 dBZ -> 0.22"/hr, 40 -> 0.45"/hr, 30 -> 0.11"/hr."""
    d = np.nan_to_num(np.asarray(dbz, dtype=np.float64), nan=-99.0)
    d = np.minimum(d, CAP_DBZ)
    r_mm = (10 ** (d / 10.0) / 200.0) ** (1 / 1.6)
    r_mm[d < MIN_DBZ_RAIN] = 0.0
    return r_mm / MM_PER_IN


def _echo_field(f: Frame) -> np.ndarray:
    return np.nan_to_num(np.clip(f.dbz, 15, 55) - 15, nan=0.0)


def refine_shift(a: np.ndarray, b: np.ndarray, dy: float, dx: float, rad: int = 8) -> tuple[float, float]:
    """Brute-force check of integer shifts around (dy, dx): minimise mean squared difference
    over the overlapping area. Phase correlation finds the right basin; this pins the value."""
    h, w = a.shape
    best = (np.inf, dy, dx)
    cy, cx = int(round(dy)), int(round(dx))
    for sy in range(cy - rad, cy + rad + 1):
        for sx in range(cx - rad, cx + rad + 1):
            if abs(sy) >= h // 2 or abs(sx) >= w // 2:
                continue
            A = a[max(0, -sy):h - max(0, sy), max(0, -sx):w - max(0, sx)]
            B = b[max(0, sy):h - max(0, -sy), max(0, sx):w - max(0, -sx)]
            mask = (A > 0) | (B > 0)
            if mask.sum() < 50:
                continue
            err = float(((A - B)[mask] ** 2).mean())
            if err < best[0]:
                best = (err, sy, sx)
    return float(best[1]), float(best[2])


def phase_shift(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """Displacement (dy, dx) in pixels such that b(y, x) ~ a(y - dy, x - dx), plus peak sharpness."""
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    A, B = np.fft.fft2(a * win), np.fft.fft2(b * win)
    R = B * np.conj(A)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    py, px = np.unravel_index(np.argmax(r), r.shape)

    def sub(c, m, n):  # parabolic sub-pixel refinement
        y0, y1, y2 = m[(c - 1) % n], m[c], m[(c + 1) % n]
        den = y0 - 2 * y1 + y2
        return c + (0.5 * (y0 - y2) / den if den != 0 else 0.0)

    dy = sub(py, r[:, px], h)
    dx = sub(px, r[py, :], w)
    if dy > h / 2:
        dy -= h
    if dx > w / 2:
        dx -= w
    sharp = float(r.max() / (np.abs(r).mean() + 1e-9))
    return float(dy), float(dx), sharp


@dataclass
class Motion:
    vy: float = 0.0        # rows per minute (+ = south)
    vx: float = 0.0        # cols per minute (+ = east)
    known: bool = False
    reason: str = ""
    confidence: str = "low"
    speed_kmh: float = 0.0
    toward_deg: float = 0.0
    source: str = "radar"   # "radar" tracking or "steering" (700 hPa wind fallback)
    note: str = ""          # how the motion was carried between runs (step 2): "" when it is this run's own estimate

    def describe(self) -> str:
        if not self.known:
            return f"motion unknown ({self.reason})"
        dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        d = dirs[int((self.toward_deg % 360) / 22.5 + 0.5) % 16]
        how = "" if self.source == "radar" else " (700 hPa wind; radar tracking disagreed)"
        how += f" ({self.note})" if self.note else ""
        return (f"moving toward {d} at {self.speed_kmh:.0f} km/h ({self.speed_kmh * 0.621:.0f} mph){how}, "
                f"{self.confidence} confidence")


def estimate_motion(frames: list[Frame], lat: float) -> Motion:
    if len(frames) < 2:
        return Motion(reason="only one radar frame" if frames else "no radar frames")
    fields = [_echo_field(f) for f in frames]
    if min((f > 0).mean() for f in fields) < 0.003:
        return Motion(reason="too little echo in view to track")
    first, last = frames[0], frames[-1]
    span = (last.time - first.time).total_seconds() / 60
    if span < 5:
        return Motion(reason="frames too close in time")
    dy, dx, sharp = phase_shift(fields[0], fields[-1])
    dy, dx = refine_shift(fields[0], fields[-1], dy, dx)
    vy, vx = dy / span, dx / span
    # consistency check with consecutive pairs
    pair_v = []
    for a, b, fa, fb in zip(frames, frames[1:], fields, fields[1:]):
        dt = (b.time - a.time).total_seconds() / 60
        if dt > 0:
            py, px, _ = phase_shift(fa, fb)
            pair_v.append((py / dt, px / dt))
    dx_km = first.dx * KM_PER_DEG
    cosl = math.cos(math.radians(lat))
    north_kmh = -vy * dx_km * 60
    east_kmh = vx * dx_km * cosl * 60
    speed = math.hypot(north_kmh, east_kmh)
    if speed > MAX_SPEED_KMH:
        return Motion(reason=f"implausible speed {speed:.0f} km/h")
    conf = "medium"
    if pair_v:
        spread = np.std(np.array(pair_v), axis=0).mean() * dx_km * 60
        conf = "high" if spread < 8 and sharp > 8 and len(frames) >= 4 else ("medium" if spread < 20 else "low")
    return Motion(vy=vy, vx=vx, known=True, confidence=conf, speed_kmh=speed,
                  toward_deg=math.degrees(math.atan2(east_kmh, north_kmh)) % 360)


def check_steering(m: Motion, steering: tuple[float, float] | None, lat: float, dx: float) -> Motion:
    """Compare tracked motion with the 700 hPa wind. Big disagreement usually means the tracker
    locked onto the wrong pattern (widespread rain, edges of radar coverage)."""
    if steering is None or steering[1] < 15:
        return m
    frm, spd = steering
    toward = (frm + 180) % 360
    if m.known:
        diff = abs((m.toward_deg - toward + 180) % 360 - 180)
        if diff <= 60 and 0.4 < m.speed_kmh / spd < 2.0:
            return m
        if diff <= 75:
            m.confidence = "low"
            return m
    # fall back to steering wind (cells move at roughly 0.8x the 700 hPa wind)
    return steering_motion(steering, lat, dx)


def steering_motion(steering: tuple[float, float], lat: float, dx: float) -> Motion:
    """Echo motion from the 700 hPa wind: cells move at roughly 0.8x the wind, toward where it blows."""
    frm, spd = steering
    toward = (frm + 180) % 360
    sp = 0.8 * spd
    north, east = sp * math.cos(math.radians(toward)), sp * math.sin(math.radians(toward))
    px_km = dx * KM_PER_DEG
    vy = -north / 60 / px_km
    vx = east / 60 / (px_km * math.cos(math.radians(lat)))
    return Motion(vy=vy, vx=vx, known=True, confidence="low", speed_kmh=sp, toward_deg=toward, source="steering")


def _offsets() -> np.ndarray:
    pts = [(0.0, 0.0)]
    for frac, n in ((1 / 3, 8), (2 / 3, 16), (1.0, 24)):
        pts += [(frac * math.sin(2 * math.pi * k / n), frac * math.cos(2 * math.pi * k / n)) for k in range(n)]
    return np.array(pts)


def radius_km(lead_min: float) -> float:
    return 2.0 + 0.12 * lead_min


@dataclass
class Nowcast:
    series: Series | None
    motion: Motion
    frames: list[datetime] = field(default_factory=list)
    dbz_now: float | None = None             # reflectivity over the point in the latest frame
    basis: dict[datetime, str] = field(default_factory=dict)
    status: str = ""
    coverage: float = 0.0                     # fraction of view with echoes >= 15 dBZ
    state: dict | None = None                 # motion state for the next run (step 2)


# ---------- motion carried between runs (five-minute awareness, step 2) ----------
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
        return (_motion_from_v(m["vy"], m["vx"], lat, dx, confidence=m["confidence"], source=m["source"], note=m.get("note", ""))
                if m else cand), state
    if prior and (t0 - datetime.fromisoformat(prior["t"])).total_seconds() / 60 > p.max_age_min:
        prior = None
    if not cand.known:
        if not prior:
            return cand, state
        # echoes but no trackable motion this frame: keep the recent motion rather than stop forecasting
        m = _motion_from_v(prior["vy"], prior["vx"], lat, dx, confidence="low", source=prior["source"],
                           note="radar tracking failed this frame; recent motion kept")
        return m, {**(state or {}), "pending": None, "used": {**_rec(m, t0), "note": m.note}}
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
    return m, {"motion": prior, "pending": c, "used": {**_rec(m, t0), "note": m.note}}


@dataclass
class Steps:
    """The nowcast before it is summed into clock hours: the motion, and the rain rate along each member's upstream
    sample path at every 5-minute lead. Shared by `run` (which sums it into hours) and the replay gate (which scores
    it lead by lead), so both see the same production numbers."""
    motion: Motion
    times: list[datetime]
    t0: datetime
    dbz_now: float | None
    coverage: float
    no_echo: bool
    n_steps: int = 0
    R: np.ndarray | None = None               # (n_ext, positions) rate in/h along each sample path, by 5-min lead
    centre: list[tuple[int, int]] = field(default_factory=list)   # (row, col) of the central path, first n_steps leads
    extrapolated: bool = False                # False: echoes present but motion unknown, so no forecast
    state: dict | None = None                 # motion state to carry to the next run (None: not tracking)

    def rates(self, k: int) -> np.ndarray:
        """Member rates (in/h) at lead k * STEP_MIN: positions x timing shifts x intensity factors, as `run` uses."""
        shifts = np.array(TIME_SHIFTS_MIN) // STEP_MIN
        idx = np.clip(k - shifts, 0, self.R.shape[0] - 1)
        return (np.array(INTENSITY_FACTORS)[:, None, None] * self.R[idx][None]).ravel()


def estimate(frames: list[Frame], lat: float, steering: tuple[float, float] | None, coverage: float) -> Motion:
    """This run's own motion estimate: radar tracking, checked against the 700 hPa wind when there are echoes."""
    motion = estimate_motion(frames, lat)
    if coverage >= 0.0005:
        motion = check_steering(motion, steering, lat, frames[-1].dx)
    return motion


def coverage_of(f: Frame) -> float:
    return float((np.nan_to_num(f.dbz, nan=-99) >= 15).mean())


def steps(frames: list[Frame], lat: float, lon: float, max_h: float,
          steering: tuple[float, float] | None = None, state: dict | None = None,
          params: TrackParams = TRACK, candidate: Motion | None = None) -> Steps:
    """`state`: the motion carried from earlier runs (track()); None means this run stands alone. The state to carry
    forward is returned in Steps.state."""
    L = frames[-1]
    r0, c0 = L.rc(lat, lon)
    h, w = L.dbz.shape
    ri, ci = int(round(r0)), int(round(c0))
    dbz_now = None
    if 0 <= ri < h and 0 <= ci < w:
        win = L.dbz[max(ri - 2, 0):ri + 3, max(ci - 2, 0):ci + 3]
        dbz_now = float(np.nanmax(win)) if np.isfinite(win).any() else None
    coverage = float((np.nan_to_num(L.dbz, nan=-99) >= 15).mean())
    motion = candidate if candidate is not None else estimate(frames, lat, steering, coverage)
    new_state = state
    if state is not None and coverage >= 0.0005:   # an echo-free sky carries nothing and resets nothing
        motion, new_state = track(motion, state, L.time, lat, L.dx, params)
    out = Steps(motion, [f.time for f in frames], L.time, dbz_now, coverage, coverage < 0.0005, state=new_state)
    if not motion.known and not out.no_echo:
        return out

    rate = rate_in_per_hr(L.dbz)
    px_km = L.dx * KM_PER_DEG
    offs = _offsets()
    n_steps = int(max_h * 60 / STEP_MIN)
    # Rate along each upstream sample path, extended so timing-shifted members have data.
    max_shift = max(abs(x) for x in TIME_SHIFTS_MIN) // STEP_MIN
    n_ext = n_steps + max_shift
    R = np.zeros((n_ext, len(offs)))
    centre = []
    for k in range(n_ext):
        lead = k * STEP_MIN
        rad_px = radius_km(lead) / px_km
        rr = r0 - motion.vy * lead + offs[:, 0] * rad_px
        cc = c0 - motion.vx * lead + offs[:, 1] * rad_px
        rri = np.clip(np.round(rr).astype(int), 0, h - 1)
        cci = np.clip(np.round(cc).astype(int), 0, w - 1)
        inside = (rr >= 0) & (rr < h) & (cc >= 0) & (cc < w)
        R[k] = np.where(inside, rate[rri, cci], 0.0)
        if k < n_steps:
            centre.append((int(rri[0]), int(cci[0])))
    out.n_steps, out.R, out.centre, out.extrapolated = n_steps, R, centre, True
    return out


def run(frames: list[Frame], lat: float, lon: float, max_h: float,
        steering: tuple[float, float] | None = None, state: dict | None = None) -> Nowcast:
    if not frames:
        return Nowcast(None, Motion(reason="no radar frames"), status="radar unavailable", state=state)
    st = steps(frames, lat, lon, max_h, steering, state)
    L, motion, times, t0, dbz_now, coverage, no_echo = frames[-1], st.motion, st.times, st.t0, st.dbz_now, st.coverage, st.no_echo
    if not st.extrapolated:
        return Nowcast(None, motion, times, dbz_now,
                       status=f"echoes present but {motion.describe()}; no extrapolation", coverage=coverage, state=st.state)

    n_steps, R = st.n_steps, st.R
    n_ext = R.shape[0]
    end = t0 + timedelta(minutes=n_steps * STEP_MIN)
    path_dbz: dict[datetime, list[float]] = {}
    for k, (r, c) in enumerate(st.centre):
        hk = hour_floor(t0 + timedelta(minutes=k * STEP_MIN))
        path_dbz.setdefault(hk, []).append(float(np.nan_to_num(L.dbz[r, c], nan=-99)))
    # Members = 49 positions x timing shifts x intensity factors. A positive shift means the
    # rain arrives that many minutes later than straight extrapolation says.
    shifts = np.array(TIME_SHIFTS_MIN) // STEP_MIN
    mult = np.array(INTENSITY_FACTORS)
    acc: dict[datetime, np.ndarray] = {}
    for k in range(n_steps):
        hk = hour_floor(t0 + timedelta(minutes=k * STEP_MIN))
        idx = np.clip(k - shifts, 0, n_ext - 1)              # (S,)
        step = R[idx] * STEP_MIN / 60                         # (S, J)
        contrib = (mult[:, None, None] * step[None]).ravel()  # (M*S*J,)
        acc[hk] = acc.get(hk, 0) + contrib

    members, med, basis = {}, {}, {}
    for hk, arr in acc.items():
        if hk != hour_floor(t0) and hk + timedelta(hours=1) > end:
            continue                      # partially covered future hour: don't report
        members[hk] = [float(x) for x in arr]   # probabilities from these are capped in engine
        med[hk] = float(np.median(arr))
        pd = [d for d in path_dbz[hk] if d > -99]
        if no_echo:
            basis[hk] = "Radar: no echoes within ~150 km"
        elif pd and max(pd) >= MIN_DBZ_RAIN:
            rng = f"{max(pd):.0f}" if round(min(pd)) == round(max(pd)) else f"{min(pd):.0f}–{max(pd):.0f}"
            basis[hk] = f"Radar: {rng} dBZ upstream, {motion.describe().split(',')[0]}"
        else:
            basis[hk] = "Radar: no echo on upstream track"
    s = Series(key="radar", label="Radar nowcast (KMUX via IEM N0Q mosaic)", issued=t0,
               url="https://mesonet.agron.iastate.edu/current/mcview.phtml",
               values=med, members=members,
               note="Extrapolation of the latest radar frame with ±20 min timing and ±25% intensity spread; ignores growth/decay. Current hour covers only the time from the latest frame onward.")
    status = "no echoes in view" if no_echo else motion.describe()
    return Nowcast(s, motion, times, dbz_now, basis, status, coverage, state=st.state)


# ---------- rendering ----------
_PAL = [(10, (4, 233, 231)), (15, (1, 159, 244)), (20, (2, 253, 2)), (25, (1, 197, 1)), (30, (0, 142, 0)),
        (35, (253, 248, 2)), (40, (229, 188, 0)), (45, (253, 149, 0)), (50, (253, 0, 0)), (55, (212, 0, 0)),
        (60, (188, 0, 0)), (65, (248, 0, 253))]


def overlay_png(f: Frame, path: str) -> tuple[list[float], list[float]]:
    """Transparent RGBA PNG of the frame for a Leaflet ImageOverlay. Returns SW and NE bounds."""
    d = np.nan_to_num(f.dbz, nan=-99)
    rgba = np.zeros(d.shape + (4,), dtype=np.uint8)
    for lo, col in _PAL:
        m = d >= lo
        rgba[m, :3] = col
        rgba[m, 3] = 190
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)
    h, w = d.shape
    half = f.dx / 2
    return [f.north - (h - 1) * f.dx - half, f.west - half], [f.north + half, f.west + (w - 1) * f.dx + half]


def upstream_points(nc: Nowcast, f: Frame, lat: float, lon: float) -> list[dict]:
    """Where the air over the point at +30/+60/+120 min is now (for drawing on the map)."""
    if not nc.motion.known:
        return []
    r0, c0 = f.rc(lat, lon)
    out = []
    for lead in (30, 60, 120):
        la, lo = f.latlon(r0 - nc.motion.vy * lead, c0 - nc.motion.vx * lead)
        out.append({"lead": lead, "lat": la, "lon": lo, "radius_km": radius_km(lead)})
    return out
