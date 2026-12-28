"""Run the production nowcast through the archived storms, one 5-minute radar frame at a time.

Each issue time sees only what production would have had: the newest frames at or before it (up to
cfg.radar_frames within cfg.radar_span_min) and the steering wind for its hour. The radar motion estimate is computed
once per frame (`nowcast.estimate`, production's code) and handed to each variant, which carries its own motion state
from one frame to the next (`nowcast.steps(state=...)`), exactly as the live system does between runs.

Variants: "production" is the code as it stands (nowcast.TRACK); "stateless" runs each frame on its own, as before
step 2. A tuning run adds the grid in `GRID`. Output per issue and variant: the motion used, the frame's own estimate
("c"), and, when it extrapolated, the share of members wet (>= 0.02 in/h) and heavy (>= 0.20 in/h) and the median
member rate at every 5-minute lead to 120 min.

    python -m replay.gate [--storms "Dec 26,Nov 18"] [--grid] [--out replay_out.json] [--workers 4]
    python -m replay.gate --merge part1.json part2.json ... --out replay_out.json   (one file per storm, from CI)
"""
from __future__ import annotations

import argparse
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path

import numpy as np

from rainwatch import nowcast
from rainwatch.config import Config
from rainwatch.model import hour_floor

from . import cache
from .storms import STORMS, by_name, t_of

WET, HEAVY = 0.02, 0.20   # in/h at an instant (scoring definitions, unchanged from the research)
PRODUCTION = "production"
VARIANTS: dict[str, nowcast.TrackParams | None] = {PRODUCTION: nowcast.TRACK, "stateless": None}
# Step 2 tuning grid, chosen before any run and scored on the tune storms only: how far an estimate may differ and
# still refine the carried motion, and how much weight a new estimate gets (by confidence: high / medium / low).
WEIGHTS = {"w-hi": (0.85, 0.7, 0.5), "w-mid": (0.7, 0.5, 0.35), "w-lo": (0.5, 0.35, 0.25)}
GRID = {f"a{deg}-{wn}": nowcast.TrackParams(agree_deg=deg, w_high=w[0], w_medium=w[1], w_low=w[2])
        for deg in (30, 45, 60) for wn, w in WEIGHTS.items()}


def _rec(m) -> list:
    return [m.known, m.source, m.confidence, round(m.speed_kmh, 1), round(m.toward_deg)]


def replay_storm(name: str, cache_dir: str = str(cache.CACHE), grid: bool = False) -> dict:
    cfg = Config()
    frames, steer = cache.load(name, Path(cache_dir))
    _, a, b, role = by_name(name)
    variants = {**VARIANTS, **(GRID if grid else {})}
    states = {v: ({} if p is not None else None) for v, p in variants.items()}
    out = {v: {} for v in variants}
    t, end = t_of(a), t_of(b)
    times = sorted(frames)
    while t <= end:
        win = [frames[x] for x in times if t - timedelta(minutes=cfg.radar_span_min) <= x <= t][-cfg.radar_frames:]
        if win:
            sw = steer.get(hour_floor(t))
            cand = nowcast.estimate(win, cfg.lat, sw, nowcast.coverage_of(win[-1]))
            for v, p in variants.items():
                st = nowcast.steps(win, cfg.lat, cfg.lon, cfg.nowcast_max_h, sw, states[v], p or nowcast.TRACK,
                                   candidate=copy.deepcopy(cand))
                states[v] = st.state
                rec = {"t0": st.t0.isoformat(), "m": _rec(st.motion) + [len(win)], "c": _rec(cand),
                       "dbz": None if st.dbz_now is None else round(st.dbz_now, 1)}
                if st.extrapolated:
                    rates = [st.rates(k) for k in range(st.n_steps + 1)]
                    rec["pw"] = [round(float((r >= WET).mean()), 3) for r in rates]
                    rec["ph"] = [round(float((r >= HEAVY).mean()), 3) for r in rates]
                    rec["md"] = [round(float(np.median(r)), 4) for r in rates]
                out[v][t.isoformat()] = rec
        t += timedelta(minutes=5)
    return {"name": name, "role": role, "frames": len(frames), "issues": out[PRODUCTION], "variants": out}


def run(names: list[str], cache_dir: str = str(cache.CACHE), workers: int = 4, grid: bool = False) -> dict:
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(replay_storm, names, [cache_dir] * len(names), [grid] * len(names)))
    return {"leads_min": list(range(0, int(Config().nowcast_max_h * 60) + 5, 5)),
            "definitions": {"wet_in_h": WET, "heavy_in_h": HEAVY},
            "params": {v: (asdict(p) if p else None) for v, p in {**VARIANTS, **(GRID if grid else {})}.items()},
            "storms": {r["name"]: r for r in res}}


def select(replay: dict, variant: str = PRODUCTION) -> dict:
    """The replay as one variant saw it (what score and scenarios read)."""
    return {**replay, "variant": variant,
            "storms": {n: {**s, "issues": s.get("variants", {}).get(variant, s["issues"])} for n, s in replay["storms"].items()}}


def merge(parts: list[dict]) -> dict:
    out = {**parts[0], "storms": {}}
    for p in parts:
        out["storms"].update(p["storms"])
    order = [n for n, *_ in STORMS]
    out["storms"] = {n: out["storms"][n] for n in order if n in out["storms"]}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", nargs="+")
    ap.add_argument("--storms", default=",".join(n for n, *_ in STORMS))
    ap.add_argument("--cache", default=str(cache.CACHE))
    ap.add_argument("--out", default="replay_out.json")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--grid", action="store_true", help="also run the step 2 tuning grid")
    a = ap.parse_args()
    if a.merge:
        r = merge([json.loads(Path(f).read_text()) for f in a.merge])
        Path(a.out).write_text(json.dumps(r, separators=(",", ":")))
        raise SystemExit(print(f"{len(r['storms'])} storms -> {a.out}"))
    r = run([x.strip() for x in a.storms.split(",") if x.strip()], a.cache, a.workers, a.grid)
    Path(a.out).write_text(json.dumps(r, separators=(",", ":")))
    print(f"{sum(len(s['issues']) for s in r['storms'].values())} issues -> {a.out}")
