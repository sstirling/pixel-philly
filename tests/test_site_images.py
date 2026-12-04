"""scripts/34_site_images.py at each map's scale (Dec. 4).

The crops (the social preview's skyline, City Hall's tower for the icons) were
picked by eye on v18, in v18 map px: a pixel offset from the aim point to the
spire and map px per output px. On v19 (0.2 m/px) the same ground is 1.465
times as many px, so the crops scale with the map to show the same view."""

import importlib.util

import pytest

from pixelphilly.projection import REPO_ROOT

_spec = importlib.util.spec_from_file_location("site_images", REPO_ROOT / "scripts" / "34_site_images.py")
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)


def test_v18_crops_are_unchanged():
    c = site.crops(0.293)
    assert c["social"]["offset"] == (0, 0) and c["social"]["scale"] == 3
    assert c["tower"]["offset"] == (-92, -20)
    assert c["favicon_scale"] == 4 and c["touch_scale"] == 1


def test_v19_crops_cover_the_same_ground():
    k = 0.293 / 0.2
    c = site.crops(0.2)
    assert c["social"]["scale"] == pytest.approx(3 * k)
    assert c["tower"]["offset"] == pytest.approx((-92 * k, -20 * k))
    assert c["favicon_scale"] == pytest.approx(4 * k)
    assert c["touch_scale"] == pytest.approx(k)
    # aim points are lon/lat and meters: scale-free
    assert c["tower"]["lonlat"] == site.TOWER["lonlat"] and c["tower"]["z"] == site.TOWER["z"]


def test_v19_tower_uses_its_by_eye_offset():
    # v19's City Hall is the landmark model; its offset was re-picked by eye
    assert site.crops(0.2, "v19")["tower"]["offset"] == (-115, -69)
    assert site.crops(0.293, "v18")["tower"]["offset"] == (-92, -20)
