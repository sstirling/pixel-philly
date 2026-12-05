"""scripts/37_vehicle_sprites.py --set city: City service vehicles (Dec. 5, 2026).

A separate sheet beside the transit one: three kinds (trash, broom, plow),
each drawn as a few boxes, in the same sprites.json format.
"""

import importlib.util
import math

import numpy as np
import pytest

from pixelphilly.projection import REPO_ROOT

_spec = importlib.util.spec_from_file_location("sprites", REPO_ROOT / "scripts" / "37_vehicle_sprites.py")
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

CAM19 = sp.camera("v19")


@pytest.fixture(scope="module")
def city19():
    return sp.build(CAM19, "city")


def test_city_sheet_has_its_three_kinds_and_every_heading(city19):
    sheet, meta = city19
    assert set(meta["kinds"]) == {"trash", "broom", "plow"}
    for name, kind in meta["kinds"].items():
        assert kind["cars"] == 1
        assert kind["length_m"] == sp.CITY_VEHICLES[name]["size"][0]
        assert len(kind["trucks"]) == 2 and 0 < kind["trucks"][0] < kind["trucks"][1] < 1
        assert [s["bearing"] for s in kind["sprites"]] == [i * 360 / sp.HEADINGS for i in range(sp.HEADINGS)]
        for s in kind["sprites"]:
            cell = np.asarray(sheet.crop((s["x"], s["y"], s["x"] + s["w"], s["y"] + s["h"])))
            assert cell[..., 3].any()
            assert 0 <= s["ax"] < s["w"] and 0 <= s["ay"] < s["h"]
            # The ground center is under the vehicle's own pixels
            assert cell[int(round(s["ay"])), int(round(s["ax"])), 3] > 0
            # Pixel art: every pixel is fully opaque or fully clear
            assert set(np.unique(cell[..., 3])) <= {0, 255}


def test_city_sheet_does_not_change_the_transit_set():
    assert set(sp.SETS["transit"][0]) == {"bus", "trolley", "el", "rail"}
    _, meta = sp.build(CAM19)  # default set is still transit
    assert set(meta["kinds"]) == {"bus", "trolley", "el", "rail"}


def test_city_output_paths():
    assert sp.out_dir("v19", "city") == REPO_ROOT / "output" / "philly" / "city" / "v19"
    assert sp.out_dir("v18", "city") == REPO_ROOT / "output" / "philly" / "city" / "v18"
    # Transit paths unchanged, with or without the argument
    assert sp.out_dir("v18") == sp.out_dir("v18", "transit") == REPO_ROOT / "output" / "philly" / "transit"
    assert sp.out_dir("v19", "transit") == REPO_ROOT / "output" / "philly" / "transit" / "v19"


def test_city_sheet_is_at_the_maps_scale(city19):
    _, meta = city19
    assert meta["meters_per_pixel"] == pytest.approx(0.2)
    A = np.array(meta["ground_to_px"])
    for e, n in [(1, 0), (0, 1), (3.5, -2)]:
        assert A @ [e, n] == pytest.approx(CAM19.world_to_screen(e, n, 0.0), abs=1e-9)
    for name, kind in meta["kinds"].items():
        L = sp.CITY_VEHICLES[name]["size"][0]
        for s in kind["sprites"]:
            # Length on screen: foreshortened by the 45° tilt, never longer than true size
            assert L / 0.2 * 0.7 < s["len_px"] <= L / 0.2 + 1e-6


@pytest.mark.parametrize("kind", ["trash", "broom", "plow"])
@pytest.mark.parametrize("bearing", [0, 90, 202.5])
def test_city_sprite_points_where_the_camera_puts_that_compass_direction(kind, bearing):
    _, _, angle, _ = sp.draw_vehicle(CAM19, kind, bearing, sp.CITY_VEHICLES)
    b = math.radians(bearing)
    sx, sy = CAM19.world_to_screen(math.sin(b), math.cos(b), 0.0)
    assert angle == pytest.approx(math.atan2(sy, sx), abs=1e-9)


def test_kinds_have_their_distinguishing_parts():
    trash, broom, plow = (sp.CITY_VEHICLES[k] for k in ("trash", "broom", "plow"))
    # The rear loader's tailgate steps down to the rear: its rearmost box is
    # lower than the one ahead of it, which is the tallest part of the truck,
    # and the rearmost box has a loading opening on its back face only
    by_x = sorted(trash["boxes"], key=lambda b: b["x"][0])
    assert by_x[0]["z"][1] < by_x[1]["z"][1] == max(b["z"][1] for b in trash["boxes"])
    assert by_x[0]["back"] and not any(b.get("back") for b in by_x[1:])
    # The sweeper has a broom on each side, outside the body's width, and
    # drawn wider than life (0.7 m out, the real ones about 0.3 m; docstring)
    W = broom["size"][1]
    brooms = [b for b in broom["boxes"] if b["z"][1] < 0.5]
    assert sorted(np.sign(b["y"][0]) for b in brooms) == [-1, 1]
    assert all(min(abs(y) for y in b["y"]) >= W / 2 - 1e-9 for b in brooms)
    assert all(max(abs(y) for y in b["y"]) == pytest.approx(W / 2 + 0.7) for b in brooms)
    # and a dark main-broom housing across its rear
    assert min(broom["boxes"], key=lambda b: b["x"][0])["z"][1] <= 1.0
    # The plow's blade is angled, at the very front, wider than the truck
    blade = next(b for b in plow["boxes"] if "quad" in b)
    xs, ys = zip(*blade["quad"])
    assert max(xs) == pytest.approx(plow["size"][0] / 2, abs=1e-9)
    assert max(ys) - min(ys) > plow["size"][1]
    assert max(xs) - min(xs) > 1.0  # angled, so it's deep as well as wide
    # Every box fits inside its envelope's length
    for v in sp.CITY_VEHICLES.values():
        L = v["size"][0]
        for b in v["boxes"]:
            (x0, x1), _ = sp._extent(b)
            assert -L / 2 - 1e-9 <= x0 < x1 <= L / 2 + 1e-9


@pytest.mark.parametrize("bearing", range(0, 360, 5))
def test_paint_order_puts_far_boxes_first(bearing):
    # Two boxes side by side across the vehicle: whichever is farther from the
    # camera must be drawn first, at every heading
    left = dict(x=(-1, 1), y=(-2, -1), z=(0, 1))
    right = dict(x=(-1, 1), y=(1, 2), z=(0, 1))
    b = math.radians(bearing)
    f = np.array([math.sin(b), math.cos(b), 0.0])
    r = np.array([math.cos(b), -math.sin(b), 0.0])
    view = CAM19.basis[0]
    first, second = sp._paint_order([left, right], f, r, view)
    depth = lambda box: float(np.dot(r * np.mean(box["y"]), view))
    if abs(np.dot(r, view)) > 1e-6:
        assert depth(first) > depth(second)


def test_built_city_sheets_exist_and_match_the_code():
    """The v19 sheet on disk is the city set at v19 scale (after a build)."""
    import json

    from PIL import Image

    out = sp.out_dir("v19", "city")
    if not (out / "sprites.json").exists():
        pytest.skip("run: uv run python scripts/37_vehicle_sprites.py --set city --version v19")
    meta = json.loads((out / "sprites.json").read_text())
    assert set(meta["kinds"]) == {"trash", "broom", "plow"}
    assert meta["meters_per_pixel"] == pytest.approx(0.2)
    with Image.open(out / "sprites.png") as im:
        assert im.width == sp.SHEET_WIDTH
        assert im.height == max(s["y"] + s["h"] for k in meta["kinds"].values() for s in k["sprites"])
