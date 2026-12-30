"""Shadow baseline scoring (plan step 4): predictors read apart from one another; usable warning after latency."""
from replay import shadow_score as SS

IV = [{"pWet": 0.9, "pHeavy": 0.3, "rate": 0.12}]


def rec(rad=(0.0, 0.1, 0.3, 0.6, 0.2), iv=0, ens=(0.1, 0.4, 0.8), hrrr=0.25, blend=(0.1, 0.6, 0.2, "blend")):
    return {"intervals": IV, "leads": [[L, list(rad) if rad else None, iv, list(ens) if ens else None, hrrr, None, 1.0,
                                        list(blend) if blend else None] for L in SS.LEADS]}


def test_each_predictor_reads_its_own_figures():
    r = rec()
    assert SS.series(r, "radar", 0.2)[1][0] == 0.2 and SS.series(r, "radar", 0.2)[0][0] == 0.6
    assert SS.series(r, "model interval", 0.2)[:2] == ([0.9] * 25, [0.3] * 25)       # native interval, every lead
    assert SS.series(r, "model hourly", 0.2)[1][0] == 0.4
    assert SS.series(r, "hrrr", 0.2)[1][0] == 1.0                                     # deterministic: yes / no
    assert SS.series(r, "blend", 0.2)[1][0] == 0.2


def test_unavailable_radar_is_missing_not_dry():
    assert SS.series(rec(rad=None), "radar", 0.2) is None
    assert SS.series(rec(rad=None), "model interval", 0.2) is not None             # the model still counts


def test_usable_warning_subtracts_publishing_latency():
    lat = {"frame_to_published": {"median": 3.2, "p90": 6.9}}
    ws = [{"stable": 30.0}, {"stable": 10.0}, {"stable": 2.0}, {"stable": None}]
    u = SS.usable(ws, lat)
    assert u["events"] == 4 and u["warned"] == 3 and u["never"] == 1
    assert u["median_usable_min"] == 6.8 and u["usable_15min_plus"] == 1 and u["usable_none"] == 1
