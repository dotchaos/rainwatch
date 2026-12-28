"""Current conditions carry a one-tap link to a live radar loop centred on the forecast's own location (step 1)."""
import base64
import json
from urllib.parse import parse_qs, urlparse

from rainwatch.config import Config
from rainwatch.sources.nws import radar_loop_url


def _settings(url: str) -> dict:
    u = urlparse(url)
    assert (u.scheme, u.netloc, u.path) == ("https", "radar.weather.gov", "/")
    v = parse_qs(u.query)["settings"][0]
    assert v.startswith("v1_")
    return json.loads(base64.b64decode(v[3:]))


def test_loop_is_centred_on_the_place_animating_at_neighbourhood_scale():
    cfg = Config()
    s = _settings(radar_loop_url(cfg.lat, cfg.lon))
    a = s["agenda"]
    assert a["center"] == a["location"] == [cfg.lon, cfg.lat]      # GeoJSON order: lon, lat; the pin is the place
    assert a["id"] == "weather"                                      # not "local", which recentres on the radar site
    assert a["layer"] == "bref_qcd" and a["zoom"] == 10
    assert s["animating"] is True


def test_another_place_gets_its_own_centre():
    a = _settings(radar_loop_url(40.0, -105.25))["agenda"]
    assert a["center"] == [-105.25, 40.0]


def test_only_the_site_profile_carries_the_link():
    """General locations run no radar here, and the NWS mosaic covers only the contiguous US: no link off-site."""
    import json as _j
    from tests.test_equivalence import LOC_DIR
    from tests.batch_run import GOLDEN
    assert "radarUrl" in _j.loads((GOLDEN / "live.json").read_text())["current"]
    for rec in LOC_DIR.glob("*.json"):
        assert "radarUrl" not in _j.loads(rec.read_text())["current"], rec.name
