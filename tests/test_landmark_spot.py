"""scripts/53_landmark_spot.py reproduces the hand-written pilot spots."""

import importlib.util
import json
import math

import pytest

from pixelphilly.projection import REPO_ROOT

spec = importlib.util.spec_from_file_location("spot", REPO_ROOT / "scripts" / "53_landmark_spot.py")
spot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(spot)

PILOT = {"art_museum": 500, "boathouse_row": 500, "citizens_bank_park": 500, "city_hall": 500, "liberty_place": 500,
         "lincoln_financial_field": 500, "tacony_palmyra_bridge": 900, "xfinity_mobile_arena": 500}


def _center(b):
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


@pytest.mark.parametrize("slug,size", PILOT.items())
def test_generated_spot_matches_the_pilot_spot(slug, size):
    hand = json.loads((REPO_ROOT / "config" / f"atlas_lm_{slug}.json").read_text())
    gen = spot.spot_config(slug, size)
    assert set(gen) - {"label"} == set(hand) - {"label"}
    for k in gen:
        if k not in ("label", "bbox_wgs84"):
            assert gen[k] == hand[k], k
    # Same size, and centered within 50 m of the hand-placed spot
    (x0, y0), (x1, y1) = _center(gen["bbox_wgs84"]), _center(hand["bbox_wgs84"])
    lat = math.radians(y1)
    assert math.hypot((x0 - x1) * 111320 * math.cos(lat), (y0 - y1) * 110540) < 50
    for a, b in ((gen["bbox_wgs84"][2] - gen["bbox_wgs84"][0], hand["bbox_wgs84"][2] - hand["bbox_wgs84"][0]),
                 (gen["bbox_wgs84"][3] - gen["bbox_wgs84"][1], hand["bbox_wgs84"][3] - hand["bbox_wgs84"][1])):
        assert a == pytest.approx(b, rel=0.01)


def test_a_landmark_without_a_dossier_uses_its_index_point():
    gen = spot.spot_config("second_bank")
    e = spot.index_entry("second_bank")
    x, y = _center(gen["bbox_wgs84"])
    assert x == pytest.approx(e["lon"], abs=1e-4) and y == pytest.approx(e["lat"], abs=1e-4)
    assert gen["max_height_m"] == 80 and gen["landmarks3d"] == ["second_bank"]
