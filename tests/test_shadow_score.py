"""Shadow scoring (tools/shadow_score.py): the alternatives are what the protocol says, on identical hours, read-only."""
import hashlib
import json
from datetime import timedelta
from pathlib import Path

from tools import shadow_score as ss

H = timedelta(hours=1)
T0 = ss.START + 2 * H


def rec(t0=T0, radar=((0.33, 0.74), (0.02, 0.038)), ens_p=0.467, median=0.562, led=True):
    hours = {}
    for i in range(12):
        v, p = radar[i] if i < 2 else (0.19, ens_p)
        hours[(t0 + i * H).isoformat()] = {"rainwatch": {"v": v, "p": p, **({"src": "radar"} if i < 2 and led else {})}}
    return {"issued": (t0 + timedelta(minutes=2)).isoformat(), "calc": "0.29", "hours": hours,
            "intervals": [{"start": (t0 + H).isoformat(), "end": (t0 + 4 * H).isoformat(), "hours": 3, "members": 122,
                           "medianIn": median, "pRate": {"0.20": ens_p}}]}


def test_alternatives_change_only_the_next_hour():
    m = ss.candidates(rec())["m"]
    assert m["control"][:2] == [(0.33, 0.74), (0.02, 0.038)]
    assert m["radar_h0"][1] == (0.19, 0.467)            # the ensemble's own hour, as production would publish it
    assert m["max_p"][1] == (0.02, 0.467)               # the higher chance; production's amount
    for k in ("radar_h0", "max_p"):
        assert m[k][0] == m["control"][0] and m[k][2:] == m["control"][2:]


def test_max_p_keeps_radar_when_it_is_higher_and_no_radar_means_no_difference():
    assert ss.candidates(rec(radar=((0.1, 0.1), (0.5, 0.8))))["m"]["max_p"][1] == (0.5, 0.8)
    m = ss.candidates(rec(led=False))["m"]
    assert m["control"] == m["radar_h0"] == m["max_p"]


def test_a_forecast_missing_any_method_is_dropped_for_all():
    r = rec(); r["intervals"] = []
    assert ss.candidates(r) is None
    r = rec(); r["calc"] = "0.28"
    assert ss.candidates(r) is None


def _data(tmp_path, recs, rain):
    (tmp_path / "forecasts").mkdir()
    (tmp_path / "forecasts" / "x.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    acc, read = 1.0, {(T0 - 5 * H + timedelta(minutes=43)).isoformat(): 1.0}
    for i in range(-4, 20):
        acc += rain.get(i, 0.0)
        read[(T0 + i * H + timedelta(minutes=43)).isoformat()] = round(acc, 2)
    (tmp_path / "obs_raw.json").write_text(json.dumps({"SFOC1": {"code": "PCIRGZZ", "kind": "accumulator", "readings": read}}))


def test_identical_hours_start_time_and_archive_untouched(tmp_path):
    early = rec(ss.START - 3 * H)
    recs = [early] + [rec(T0 + i * H) for i in range(4)]
    _data(tmp_path, recs, {1: 0.30})
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
    got, ctx, n = ss.load(tmp_path)
    assert n == {"issued": 4, "incomplete": 0} and all(ss.ts(r["issued"]) >= ss.START for r in got)
    assert len(ss.load(tmp_path, development=True)[0]) == 1
    rows = ss.lead_rows(got, ctx, 1)
    s = {m: ss.hour_scores(rows, m, ctx["truth"]) for m in ss.METHODS}
    assert len({(x["n"], x["heavy"], x["wet"]) for x in s.values()}) == 1
    assert (s["control"]["hit"], s["radar_h0"]["hit"], s["max_p"]["hit"]) == (0, 1, 1)
    assert s["control"]["mae"] == s["max_p"]["mae"]     # max_p changes the chance, not the amount
    assert "Same 4 verified hours" in ss.report(got, ctx, n, False)
    assert before == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}


def test_ties_in_a_model_period_use_its_middle():
    assert ss.middle([0, 0.2, 0.2, 0.2]) == 2 and ss.middle([0.3, 0.1]) == 0


def test_production_never_imports_the_shadow_scorer():
    for p in Path("rainwatch").rglob("*.py"):
        assert "shadow_score" not in p.read_text(), p


def test_driveway_level_needs_its_neighbouring_hours_and_follows_the_engines_levels():
    cfg = ss.Config.load("config.toml")
    x = {T0 + i * H: v for i, v in enumerate([0.0, 0.1, 0.46, 0.1, 0.0, 0.0])}
    assert ss.driveway_fell(x, T0 + 2 * H, cfg) is True
    assert ss.driveway_fell(x, T0 + 3 * H, cfg) is False
    assert ss.driveway_fell(x, T0 + 5 * H, cfg) is None       # the hours after it are not measured yet


def test_driveway_shares_follow_each_method(monkeypatch):
    r = rec()
    t1 = (T0 + H).isoformat()
    r["hours"][t1]["rainwatch"]["lv"] = {"b": 0.0, "d": 0.02}
    monkeypatch.setattr(ss, "ensemble_driveway", lambda *a: 0.12)
    assert ss.driveway(r, {}, None) == {"control": 0.02, "radar_h0": 0.12, "max_p": 0.12, "ensemble": 0.12}
    del r["hours"][t1]["rainwatch"]["src"]                     # radar not leading: all three are production's
    d = ss.driveway(r, {}, None)
    assert d["control"] == d["radar_h0"] == d["max_p"] == 0.02
    monkeypatch.setattr(ss, "ensemble_driveway", lambda *a: None)
    assert ss.driveway(r, {}, None) is None


def test_report_lists_storms_and_treats_max_p_as_probability_only(tmp_path):
    _data(tmp_path, [rec(T0 + i * H) for i in range(4)], {1: 0.30})
    text = ss.report(*ss.load(tmp_path), False)
    assert "### By storm" in text and "### Driveway-relevant rainfall" in text
    assert text.count("| not scored |") >= 4
    assert "Reaching it starts a review; it adopts nothing." in text
