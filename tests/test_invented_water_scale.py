"""Invented-water review holds at another scale (v19, Dec. 1).

config/invented_water_holds.json boxes were reviewed in each region's v18
mosaic px (0.293 m/px). At v19's 0.2 m/px the same mosaic px is different
ground, so the reviewed holds missed their blobs: northwest's estate garden
pond (held Nov. 4) was erased to an outline in the v19 pilot repaint
(frame_14_16). load_holds converts each box to the config's own mosaic."""

import importlib.util
import json

import pytest

from pixelphilly.projection import REPO_ROOT, V18_MPP, area_setup, load_config

HOLDS = json.loads((REPO_ROOT / "config" / "invented_water_holds.json").read_text())


def _script():
    spec = importlib.util.spec_from_file_location("repaint", REPO_ROOT / "scripts" / "10_repaint_water.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _at(cfg, mpp):
    return {**cfg, "camera": {**cfg["camera"], "meters_per_pixel": mpp}}


def test_holds_record_the_scale_they_were_reviewed_at():
    assert HOLDS["_meters_per_pixel"] == V18_MPP


def test_holds_are_unchanged_at_the_review_scale():
    rp = _script()
    for area in ("northwest", "roxborough", "south_lidar"):
        got = rp.load_holds(_at(load_config(area), V18_MPP))
        assert [h["bbox"] for h in got] == [h["bbox"] for h in HOLDS[area]], area
        assert [h["reason"] for h in got] == [h["reason"] for h in HOLDS[area]]


def test_estate_pond_hold_covers_the_v19_blob():
    # The v19 pilot's blob over the pond, northwest mosaic px at 0.2:
    # bbox [14377, 16771, 14513, 16857] (report.json, Dec. 1)
    rp = _script()
    cfg = _at(load_config("northwest"), 0.2)
    pond = [h for h in rp.load_holds(cfg) if "garden pond" in h["reason"]]
    assert len(pond) == 1
    x0, y0, x1, y1 = pond[0]["bbox"]
    cx, cy = (14377 + 14513) / 2, (16771 + 16857) / 2
    assert x0 <= cx <= x1 and y0 <= cy <= y1


@pytest.mark.parametrize("area", ["northwest", "south_lidar", "upper_northeast"])
def test_hold_boxes_cover_the_same_ground(area):
    # A box's corners land on the same ground point at both scales
    rp = _script()
    old, new = _at(load_config(area), V18_MPP), _at(load_config(area), 0.2)
    if not HOLDS.get(area):
        pytest.skip("no holds")
    fo, co, fr_o = area_setup(old)
    fn, cn, fr_n = area_setup(new)
    from pixelphilly.regions import mosaic_origin

    oo, on = mosaic_origin(fr_o), mosaic_origin(fr_n)
    for h_old, h_new in zip(HOLDS[area], rp.load_holds(new)):
        for (xo, yo), (xn, yn) in zip(((h_old["bbox"][0], h_old["bbox"][1]), (h_old["bbox"][2], h_old["bbox"][3])),
                                      ((h_new["bbox"][0], h_new["bbox"][1]), (h_new["bbox"][2], h_new["bbox"][3]))):
            eo, no = co.screen_to_ground(xo + oo[0], yo + oo[1])
            en, nn = cn.screen_to_ground(xn + on[0], yn + on[1])
            # integer px at 0.2 m/px: within one pixel of ground
            assert abs(float(eo) - float(en)) < 0.4 and abs(float(no) - float(nn)) < 0.4
