"""Run the production nowcast through the archived storms, one 5-minute radar frame at a time.

Each issue time sees only what production would have had: the newest frames at or before it (up to
cfg.radar_frames within cfg.radar_span_min) and the steering wind for its hour. `step` is the production call; it
receives the state the previous issue returned, which today's code ignores and step 2 (motion carried between runs)
will use. Output per issue: the motion production chose and, when it extrapolated, the share of its members that are
wet (>= 0.02 in/h) and heavy (>= 0.20 in/h) and the median member rate at every 5-minute lead to 120 min.

    python -m replay.gate [--storms "Dec 26,Nov 18"] [--out replay_out.json] [--workers 4]
    python -m replay.gate --merge part1.json part2.json ... --out replay_out.json   (one file per storm, from CI)
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

import numpy as np

from rainwatch import nowcast
from rainwatch.config import Config
from rainwatch.model import hour_floor

from . import cache
from .storms import STORMS, by_name, t_of

WET, HEAVY = 0.02, 0.20   # in/h at an instant (scoring definitions, unchanged from the research)


def step(frames, steering, state, cfg):
    """Production as it stands: no state carried between runs. Step 2 replaces this with the stateful call."""
    return nowcast.steps(frames, cfg.lat, cfg.lon, cfg.nowcast_max_h, steering), state


def replay_storm(name: str, cache_dir: str = str(cache.CACHE)) -> dict:
    cfg = Config()
    frames, steer = cache.load(name, Path(cache_dir))
    _, a, b, role = by_name(name)
    t, end, state, out = t_of(a), t_of(b), None, {}
    times = sorted(frames)
    while t <= end:
        win = [frames[x] for x in times if t - timedelta(minutes=cfg.radar_span_min) <= x <= t][-cfg.radar_frames:]
        if win:
            st, state = step(win, steer.get(hour_floor(t)), state, cfg)
            m = st.motion
            rec = {"t0": st.t0.isoformat(),
                   "m": [m.known, m.source, m.confidence, round(m.speed_kmh, 1), round(m.toward_deg), len(win)],
                   "dbz": None if st.dbz_now is None else round(st.dbz_now, 1)}
            if st.extrapolated:
                rates = [st.rates(k) for k in range(st.n_steps + 1)]
                rec["pw"] = [round(float((r >= WET).mean()), 3) for r in rates]
                rec["ph"] = [round(float((r >= HEAVY).mean()), 3) for r in rates]
                rec["md"] = [round(float(np.median(r)), 4) for r in rates]
            out[t.isoformat()] = rec
        t += timedelta(minutes=5)
    return {"name": name, "role": role, "frames": len(frames), "issues": out}


def run(names: list[str], cache_dir: str = str(cache.CACHE), workers: int = 4) -> dict:
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(replay_storm, names, [cache_dir] * len(names)))
    return {"leads_min": list(range(0, int(Config().nowcast_max_h * 60) + 5, 5)),
            "definitions": {"wet_in_h": WET, "heavy_in_h": HEAVY},
            "storms": {r["name"]: r for r in res}}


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
    a = ap.parse_args()
    if a.merge:
        r = merge([json.loads(Path(f).read_text()) for f in a.merge])
        Path(a.out).write_text(json.dumps(r, separators=(",", ":")))
        raise SystemExit(print(f"{len(r['storms'])} storms -> {a.out}"))
    r = run([x.strip() for x in a.storms.split(",") if x.strip()], a.cache, a.workers)
    Path(a.out).write_text(json.dumps(r, separators=(",", ":")))
    print(f"{sum(len(s['issues']) for s in r['storms'].values())} issues -> {a.out}")
