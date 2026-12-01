"""#51 (Dec 1 2026): official alert authority, forecast rain severity and validated local property risk are independent.

Engine side of the correction: official NWS products reach the card whatever the forecast hazard (a Flood Warning with
dry models was dropped before, because only rain and flood cards carried alerts), the unvalidated preparation text is
conditional, and the flood safeguards (radar escalation, local flood pushes, NWS pushes) are unchanged.
"""
from datetime import timedelta

from rainwatch import alerts, card
from rainwatch.config import Config

from .fakes import LAT, LON, FakeSession
from .test_rainwatch import NOW, _cond_for, _full_report


def _dry(rep):
    return {**rep, "rows": [{**r, "p_any": 0.0, "p_heavy": 0.0, "levels": {},
                             "sig": {k: {"p": 0.0, "mid": 0.0} for k in r.get("sig", {})}} for r in rep["rows"]]}


def _alert(event, start_h=0, end_h=6, aid="urn:ffw"):
    return {"id": aid, "event": event, "headline": f"{event} issued", "severity": "Severe",
            "onset": (NOW + timedelta(hours=start_h)).isoformat(), "ends": (NOW + timedelta(hours=end_h)).isoformat(),
            "url": f"https://api.weather.gov/alerts/{aid}"}


def test_official_warning_reaches_a_calm_card_without_any_model_flood_signal():
    cfg = Config(lat=LAT, lon=LON)
    rep, *_ = _full_report(cfg, FakeSession(NOW))
    for event in ("Flood Warning", "Flash Flood Warning"):
        dry = {**_dry(rep), "alerts": [_alert(event)]}
        c = card.build(dry, _cond_for(dry, temp=65, code=0), cfg, NOW)
        assert c["hazard"] == "none" and "alert" not in c                  # no model flood signal, no property state
        ev = c["evidence"]
        assert [(a["event"], a["flood"]) for a in ev["alerts"]] == [(event, True)]
        assert ev["alerts"][0]["url"].startswith("https://api.weather.gov/alerts/") and ev["alerts"][0]["endsText"]
        assert ev["official"] == [{"event": event, "startHour": ev["alerts"][0]["startHour"], "endHour": ev["alerts"][0]["endHour"]}]
        assert "pFlood" not in ev and ev["floodValidated"] is False          # no rain evidence on a calm card
        hot = card.build(dry, _cond_for(dry, temp=101, code=0), cfg, NOW)
        assert hot["hazard"] == "heat" and hot["evidence"]["alerts"][0]["event"] == event


def test_calm_card_without_alerts_is_unchanged():
    cfg = Config(lat=LAT, lon=LON)
    rep, *_ = _full_report(cfg, FakeSession(NOW))
    dry = {**_dry(rep), "alerts": []}
    assert "evidence" not in card.build(dry, _cond_for(dry, temp=65, code=0), cfg, NOW)


def test_unvalidated_preparation_is_conditional_and_validated_drops_the_caveat():
    cfg = Config(lat=LAT, lon=LON)
    rep, *_ = _full_report(cfg, FakeSession(NOW))
    flood = {**rep, "rows": [{**r, "levels": {**(r.get("levels") or {}), "driveway": 0.6, "behind": 0.6}}
                             if not r.get("missing") and i < 12 else r for i, r in enumerate(rep["rows"])]}
    c = card.build(flood, _cond_for(flood), cfg, NOW)
    assert c["hazard"] == "flood"
    assert c["alert"]["prepare"].startswith("If your property is prone to flooding, consider preparing flood barriers")
    assert c["alert"]["context"] == "Local driveway risk isn't validated yet."
    cfg.site.flood_validated = True
    v = card.build(flood, _cond_for(flood), cfg, NOW)
    assert "context" not in v["alert"] and v["evidence"]["floodValidated"] is True


def test_pushes_unchanged_nws_on_its_own_path_local_flood_only_when_validated():
    cfg = Config(lat=LAT, lon=LON)
    cfg.ntfy_topic = "t"
    rep, *_ = _full_report(cfg, FakeSession(NOW))
    flood = {**rep, "alerts": [_alert("Flood Advisory", aid="urn:fa")],
             "rows": [{**r, "levels": {**(r.get("levels") or {}), "driveway": 0.9, "behind": 0.9}}
                      if not r.get("missing") else r for r in rep["rows"]]}
    kinds = [m["kind"] for m in alerts.decide(flood, {}, NOW, cfg)]
    assert "nws" in kinds and not any(k.startswith("block_") for k in kinds)   # flood_validated is False
    cfg.site.flood_validated = True
    kinds = [m["kind"] for m in alerts.decide(flood, {}, NOW, cfg)]
    assert "nws" in kinds and "block_driveway" in kinds
    # an official product, whatever its type, is pushed as issued, and never as a local driveway push
    dry = {**_dry(rep), "alerts": [_alert("Flash Flood Warning")]}
    cfg.site.flood_validated = False
    msgs = alerts.decide(dry, {}, NOW, cfg)
    assert [(m["kind"], m["title"]) for m in msgs] == [("nws", "Flash Flood Warning")]
