"""Replay gate (five-minute awareness, step 1): the gate scores production's own numbers, carries state between
frames, and its scoring matches the research definitions. The full ten-storm run needs the radar cache and runs in
.github/workflows/replay.yml; these tests run anywhere."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import numpy as np

from rainwatch import nowcast
from rainwatch.model import hour_floor
from rainwatch.sources import radar
from replay import cache, gate, score, storms
from tests.fakes import LAT, LON, blob_frames

UTC = timezone.utc
NOW = datetime(2026, 12, 26, 19, 40, tzinfo=UTC)


def test_gate_sees_exactly_the_numbers_production_publishes():
    """nowcast.run sums Steps.rates into clock hours; summing them here must give its members exactly."""
    frames = blob_frames(NOW)
    nc = nowcast.run(frames, LAT, LON, 2.0, (270.0, 45.0))
    st = nowcast.steps(frames, LAT, LON, 2.0, (270.0, 45.0))
    assert st.extrapolated and st.motion.describe() == nc.motion.describe()
    acc = {}
    for k in range(st.n_steps):
        hk = hour_floor(st.t0 + timedelta(minutes=k * nowcast.STEP_MIN))
        idx = np.clip(k - np.array(nowcast.TIME_SHIFTS_MIN) // nowcast.STEP_MIN, 0, st.R.shape[0] - 1)
        acc[hk] = acc.get(hk, 0) + (np.array(nowcast.INTENSITY_FACTORS)[:, None, None] * (st.R[idx] * nowcast.STEP_MIN / 60)[None]).ravel()
    for hk, members in nc.series.members.items():
        assert [float(x) for x in acc[hk]] == members
    # and the per-lead rates are those members before the hourly sum
    assert np.allclose(sum(st.rates(k) for k in range(st.n_steps) if hour_floor(st.t0 + timedelta(minutes=5 * k)) == hk)
                       * nowcast.STEP_MIN / 60, members)


def test_cached_frames_decode_to_the_identical_array():
    codes = np.random.default_rng(1).integers(0, 256, (60, 60), dtype=np.uint8)
    assert (cache.encode(radar.decode(codes)) == codes).all()


def test_replay_carries_state_from_one_frame_to_the_next(tmp_path):
    frames = blob_frames(NOW, n=10)
    np.savez_compressed(tmp_path / "dec26.npz", times=np.array([int(f.time.timestamp()) for f in frames]),
                        codes=np.stack([cache.encode(f.dbz) for f in frames]),
                        west=np.array([f.west for f in frames]), north=np.array([f.north for f in frames]),
                        steering=np.array(json.dumps({NOW.replace(minute=0).isoformat(): [270.0, 45.0]})))
    out = gate.replay_storm("Dec 26", str(tmp_path))
    assert out["role"] == "regression" and out["frames"] == 10
    assert set(out["variants"]) == {"production"} and out["issues"] == out["variants"]["production"]
    prod = out["variants"]["production"]
    assert len(prod) == 10 + 6          # frames every 5 min, then 30 min of lookback after the last
    rec = prod[NOW.isoformat()]
    assert len(rec["pw"]) == 25 and rec["m"][0] is True and rec["c"][0] is True
    # production: each frame on its own, so the motion used is the frame's own estimate
    assert all(r["m"][:5] == r["c"] for r in prod.values())
    # the comparison grid carries motion between frames (gate-only): a steady band is refined, not replaced
    grid = gate.replay_storm("Dec 26", str(tmp_path), grid=True)["variants"]["a45-w-mid"]
    ks = sorted(grid)
    assert any(grid[k]["m"][3] != grid[k]["c"][3] for k in ks[1:10])


def test_roles_keep_regression_scenarios_out_of_tuning_and_holdout():
    roles = {n: r for n, _, _, r in storms.STORMS}
    assert {n for n, r in roles.items() if r == "regression"} == {"Nov 18", "Dec 26"}
    assert {n for n, r in roles.items() if r == "holdout"} == {"Dec 20", "Dec 24"}
    assert set(roles.values()) == set(storms.ROLES)


def _synthetic(perfect: bool):
    """A storm with rain 60-150 min and 220-300 min after the start; perfect or always-dry forecasts."""
    t0 = datetime(2026, 12, 26, 17, tzinfo=UTC)
    leads = list(range(0, 125, 5))
    wet = lambda t: 60 <= (t - t0).total_seconds() / 60 < 150 or 220 <= (t - t0).total_seconds() / 60 < 300  # noqa: E731
    mrms = {(t0 + timedelta(minutes=5 * k)).isoformat(): [0.15 if wet(t0 + timedelta(minutes=5 * k)) else 0.0] * 2
            for k in range(-10, 100)}
    iss = {}
    for k in range(70):
        t = t0 + timedelta(minutes=5 * k)
        pw = [1.0 if perfect and wet(t + timedelta(minutes=L)) else 0.0 for L in leads]
        iss[t.isoformat()] = {"m": [True, "radar", "high", 20.0, 90, 5], "pw": pw, "ph": [0.0] * 25, "md": [0.0] * 25}
    return {"leads_min": leads, "storms": {"Dec 26": {"name": "Dec 26", "role": "regression", "frames": 70, "issues": iss}}}, \
        {"Dec 26": {"mrms": mrms, "mint": {}}}


def test_scoring_definitions():
    rep, truth = _synthetic(True)
    S = score.score(rep, truth)["sets"]["regression"]
    assert S["lead"]["30"]["wet"]["far"] == 0.0 and S["lead"]["30"]["wet"]["pod"] >= 0.85   # 15-min smoothing blurs the edges
    assert S["transitions"]["arrival"]["n"] == 2 and S["transitions"]["arrival"]["never"] == 0
    assert S["transitions"]["cessation"]["n"] == 2 and S["dry_windows"] == {"n": 1, "foreseen": 1}
    assert S["stability"]["motion_jump"] == 0.0
    rep, truth = _synthetic(False)
    S = score.score(rep, truth)["sets"]["regression"]
    assert S["lead"]["30"]["wet"]["pod"] == 0.0 and S["transitions"]["arrival"]["never"] == 2


def test_baseline_and_fixtures_are_recorded():
    """The frozen numbers later steps compare against: today's production, all roles, and both regression sequences."""
    from pathlib import Path
    root = Path(score.__file__).parent
    b = json.loads((root / "baseline.json").read_text())
    assert set(b["sets"]) == {"tune", "holdout", "regression", "all"}
    assert b["sets"]["all"]["lead"]["60"]["wet"]["brier"] == 0.171            # the research report's number
    assert b["sets"]["all"]["stability"]["motion_jump"] == 0.274
    for f in ("dec26", "nov18"):
        rows = json.loads((root / "fixtures" / f"{f}.json").read_text())
        assert rows and all({"t", "m", "dbz"} <= set(r) for r in rows)
