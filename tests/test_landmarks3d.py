"""Hand-modeled landmarks (pixelphilly.landmarks3d), Phase 1 of
docs/landmarks_plan.md: geometry primitives, part replacement, the kits on
the real pilot dossiers, the field decal and the no-op without the flag."""

import json
import math

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from pixelphilly import landmarks3d as lm
from pixelphilly.projection import REPO_ROOT, LocalFrame

PILOT = ["city_hall", "liberty_place", "lincoln_financial_field", "citizens_bank_park", "xfinity_mobile_arena",
         "art_museum", "boathouse_row", "tacony_palmyra_bridge"]
# Every dossier, the pilot's and Phase 3's: the generic kit tests run on all
ALL = sorted(p.stem for p in (REPO_ROOT / "config" / "landmarks").glob("*.json")
             if p.stem not in ("index", "selection", "batches"))


def _normal(tri):
    a, b, c = (np.asarray(p, float) for p in tri)
    return np.cross(b - a, c - a)


# --- Primitives ---

def test_rect_is_ccw_and_sized():
    r = lm.rect((10.0, 20.0), (1.0, 0.0), 5.0, 2.0)
    p = Polygon(r)
    assert p.exterior.is_ccw and p.area == pytest.approx(40.0)


def test_pyramid_faces_point_up_and_reach_the_apex():
    tris = lm.pyramid(lm.rect((0, 0), (1, 0), 4, 4), 10.0, (0.0, 0.0), 16.0)
    assert len(tris) == 4
    assert all(_normal(t)[2] > 0 for t in tris)
    assert max(p[2] for t in tris for p in t) == pytest.approx(16.0)


def test_roof_field_slopes_from_the_eave_and_flattens_at_the_top():
    # 40 x 20 m block, eave 10 m, top 14 m, run 4 m: a mansard with a flat top
    poly = Polygon(lm.rect((0, 0), (1, 0), 20, 10))
    slope, flat = lm.roof_field(poly, 10.0, 14.0, 4.0)
    zs = [p[2] for t in slope + flat for p in t]
    assert min(zs) == pytest.approx(10.0) and max(zs) == pytest.approx(14.0)
    assert all(abs(p[2] - 14.0) < 1e-6 for t in flat for p in t)
    assert sum(Polygon([p[:2] for p in t]).area for t in slope + flat) == pytest.approx(poly.area, rel=0.02)
    assert all(_normal(t)[2] > 0 for t in slope + flat)


def test_roof_field_on_a_polygon_with_a_hole_slopes_toward_both_edges():
    outer = Polygon(lm.rect((0, 0), (1, 0), 30, 30), [lm.rect((0, 0), (1, 0), 10, 10)])
    slope, flat = lm.roof_field(outer, 0.0, 5.0, 5.0)
    tri_area = sum(Polygon([p[:2] for p in t]).area for t in slope + flat)
    assert tri_area == pytest.approx(outer.area, rel=0.02), "no triangles over the courtyard"


def test_gable_has_a_ridge_along_the_long_axis_and_vertical_ends():
    tris = lm.gable(lm.rect((0, 0), (1, 0), 10, 4), 6.0, 9.0)
    ridge = [p for t in tris for p in t if abs(p[2] - 9.0) < 1e-9]
    assert {round(p[0], 6) for p in ridge} == {-10.0, 10.0} and {round(p[1], 6) for p in ridge} == {0.0}
    assert len(tris) == 6


def test_dome_narrows_upward():
    tris = lm.dome((0, 0), 8.0, 1.5, 100.0, 130.0, n=8, bands=4)
    top = [np.hypot(p[0], p[1]) for t in tris for p in t if abs(p[2] - 130.0) < 1e-6]
    base = [np.hypot(p[0], p[1]) for t in tris for p in t if abs(p[2] - 100.0) < 1e-6]
    assert max(top) == pytest.approx(1.5) and min(base) == pytest.approx(8.0)


def test_disc_on_wall_sits_off_the_wall_facing_out():
    tris = lm.disc((0.0, 5.0), (0.0, 1.0), 50.0, 4.0, n=12)
    assert all(abs(p[1] - 5.0) < 0.05 for t in tris for p in t)
    assert max(p[2] for t in tris for p in t) == pytest.approx(54.0, abs=0.01)


def test_parabola_ends_and_crown():
    pts = lm.parabola((0.0, 0.0), (100.0, 0.0), 20.0, 56.0, n=11)
    assert pts[0][2] == pytest.approx(20.0) and pts[-1][2] == pytest.approx(20.0)
    assert pts[5][2] == pytest.approx(56.0) and pts[5][0] == pytest.approx(50.0)


# --- Parts and ids ---

def test_parts_box_has_fixed_color_roof_and_no_facade():
    P = lm.Parts("x")
    P.box("wall", lm.rect((0, 0), (1, 0), 2, 2), 0.0, 10.0, [1, 2, 3], [4, 5, 6])
    b = P.buildings[0]
    assert b["id"] == "lm-x-wall-0" and b["fixed_color"] == [1, 2, 3] and b["roof_rgb"] == [4, 5, 6]
    assert "facade" not in b and b["h"] == 10.0 and "z0" not in b
    P.box("deck", lm.rect((0, 0), (1, 0), 2, 2), 5.0, 6.0, [1, 2, 3])
    assert P.buildings[1]["z0"] == 5.0 and P.buildings[1]["roof_rgb"] == [1, 2, 3], "top cap never takes the aerial"
    assert Polygon(P.buildings[0]["polys"][0][0]).exterior.is_ccw


# --- Replacing the parts a model covers ---

def _sq(cx, cy, s=5.0):
    return [[[cx - s, cy - s], [cx + s, cy - s], [cx + s, cy + s], [cx - s, cy + s]]]


def test_replace_drops_listed_footprints_and_parts_inside_the_model():
    buildings = [{"id": 100, "polys": [_sq(0, 0)], "h": 10},
                 {"id": "100-3", "polys": [_sq(0, 0)], "h": 30},
                 {"id": "1000-1", "polys": [_sq(200, 0)], "h": 9},        # neighbor with a prefix-like id
                 {"id": "sx-4", "polys": [_sq(2, 0, 2)], "h": 40},         # LiDAR structure inside the plan
                 {"id": "55-0", "polys": [_sq(9, 0, 5)], "h": 12}]         # half outside
    plan = Polygon([(-10, -10), (10, -10), (10, 10), (-10, 10)])
    kept, removed = lm.replace(buildings, plan, [100])
    assert {b["id"] for b in kept} == {"1000-1"}
    assert set(removed) == {100, "100-3", "sx-4", "55-0"}


def test_replace_inside_model_only_keeps_the_rest_of_the_footprint():
    buildings = [{"id": "7-1", "polys": [_sq(0, 0)], "h": 30}, {"id": "7-2", "polys": [_sq(40, 0)], "h": 9}]
    plan = Polygon([(-10, -10), (10, -10), (10, 10), (-10, 10)])
    kept, removed = lm.replace(buildings, plan, [7], whole_footprints=False)
    assert [b["id"] for b in kept] == ["7-2"] and removed == ["7-1"]


# --- The no-op ---

def test_no_flag_no_change():
    buildings, tubes = [{"id": 1, "polys": [_sq(0, 0)], "h": 3}], []
    facets, qa = lm.add_landmarks({"name": "t"}, None, buildings, tubes)
    assert facets == [] and qa == {} and len(buildings) == 1 and tubes == []
    facets, qa = lm.add_landmarks({"name": "t", "landmarks3d": []}, None, buildings, tubes)
    assert facets == [] and qa == {}


# --- The kits on the real pilot dossiers ---

def _frame_at(slug):
    e = {x["slug"]: x for x in json.loads((REPO_ROOT / "config/landmarks/index.json").read_text())["entries"]}[slug]
    d = 0.01
    return LocalFrame((e["lon"] - d, e["lat"] - d, e["lon"] + d, e["lat"] + d))


@pytest.fixture(scope="module", params=ALL)
def built(request):
    slug = request.param
    frame = _frame_at(slug)
    return slug, frame, lm.build_one(slug, frame)


def test_kit_builds_parts_with_prefixed_unique_ids_and_no_facades(built):
    slug, frame, out = built
    assert out["buildings"] or out["facets"]
    ids = [b["id"] for b in out["buildings"]] + [t["id"] for t in out["tubes"]]
    assert all(i.startswith(f"lm-{slug}-") for i in ids) and len(ids) == len(set(ids))
    # No window shader, except glass curtain walls (One Liberty's, Nov. 27;
    # parts lists' "curtain", Nov. 28)
    from pixelphilly.facades import BAND_GLASS
    assert all(b.get("fixed_color") for b in out["buildings"])
    curtains = slug == "liberty_place" or any(p.get("curtain") for p in lm.load(slug).kp.get("parts", []))
    assert all("facade" not in b or (curtains and b["facade"]["b"] == BAND_GLASS) for b in out["buildings"])
    # Every top has a fixed color except bridge decks, which keep the aerial's road
    assert all(b.get("roof_rgb") or "-deck-" in b["id"] for b in out["buildings"])
    for f in out["facets"]:
        assert len(f["c"]) == 3 and all(len(t) == 3 for t in f["t"])


def test_kit_stays_near_its_footprint(built):
    slug, frame, out = built
    d = lm.load(slug)
    fp = lm.footprint_local(d, frame)
    pts = [p for b in out["buildings"] for p in b["polys"][0][0]]
    pts += [p[:2] for f in out["facets"] for t in f["t"] for p in t]
    pts += [p[:2] for t in out["tubes"] for p in t["pts"]]
    from shapely.geometry import MultiPoint
    assert fp.buffer(60.0).contains(MultiPoint(pts)), "parts strayed more than 60 m outside the footprint"


def test_kit_tops_match_the_dossier(built):
    slug, frame, out = built
    d = lm.load(slug)
    top = max([b["h"] for b in out["buildings"]] + [p[2] for f in out["facets"] for t in f["t"] for p in t]
               + [p[2] for t in out["tubes"] for p in t["pts"]])
    expect = {"city_hall": "height_total_m", "liberty_place": "height_total_m",
              "xfinity_mobile_arena": "roof_top_height_m", "art_museum": "roof_peak_m"}
    if slug in expect:
        assert top == pytest.approx(d.v(expect[slug]), abs=0.05)
    if slug == "lincoln_financial_field":
        assert top == pytest.approx(d.v("bowl_rim_height_m"), abs=3.0)
    if slug == "tacony_palmyra_bridge":
        assert top == pytest.approx(d.v("arch_crown_navd88_m") - lm.delaware_datum(), abs=0.05)
    if slug == "boathouse_row":
        ridges = [h["ridge_m"]["value"] for h in d.kp["houses"]]
        assert top == pytest.approx(max(ridges), abs=0.05)


def test_city_hall_has_four_clock_faces_and_the_statue(built):
    slug, frame, out = built
    if slug != "city_hall":
        pytest.skip("City Hall only")
    d = lm.load(slug)
    clock = [f for f in out["facets"] if f["c"] == d.color("clock_face_day")]
    assert len(clock) == 4
    zc = [np.mean([p[2] for t in f["t"] for p in t]) for f in clock]
    assert all(abs(z - d.v("clock_center_height_m")) < 0.1 for z in zc)
    # Penn as a figure (legs, coat, shoulders, arm, head, hat), not a post
    statue = [b for b in out["buildings"] if "-statue-" in b["id"]]
    assert len(statue) >= 5
    assert min(b["z0"] for b in statue) == pytest.approx(d.v("statue_base_m"), abs=0.01)
    assert max(b["h"] for b in statue) == pytest.approx(d.v("height_total_m"), abs=0.01)


def test_linc_canopies_only_on_the_sidelines(built):
    slug, frame, out = built
    if slug != "lincoln_financial_field":
        pytest.skip("Linc only")
    d = lm.load(slug)
    # The canopies are the white top of the sideline rake (facets since the
    # raked stands, Nov. 27)
    canopy = [t for f in out["facets"] if f["c"] == d.color("canopy") for t in f["t"]]
    assert canopy, "the sideline canopies are white"
    assert min(p[2] for t in canopy for p in t) >= (d.v("bowl_rim_height_m") + d.v("end_rim_height_m")) / 2 - 1e-6
    c = np.array(frame.to_local(*d.v("field_center")))
    b = np.radians(d.v("field_bearing_deg"))
    u = np.array([np.sin(b), np.cos(b)])
    for x in canopy:
        p = np.mean(np.array([q[:2] for q in x]), axis=0) - c
        # Not past the end zones (within 20 degrees of the axis); the LiDAR
        # shows the canopies reaching the corners, so corners are allowed
        assert abs(np.dot(p, u)) < np.linalg.norm(p) * np.cos(np.radians(20.0)), "no canopy beyond the end zones"


# --- The field decal ---

def test_nfl_decal_lines_at_five_yard_spacing():
    W = H = 400
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (60, 120, 60)
    # 0.5 m per px, local (0,0) at the image center, north up
    to_px = lambda e, n: (np.asarray(e) / 0.5 + W / 2, -np.asarray(n) / 0.5 + H / 2)
    spec = {"center": (0.0, 0.0), "bearing_deg": 0.0, "length_m": 109.728, "width_m": 48.768,
            "end_zone_m": 9.144, "border_m": 1.829, "hash_m": 21.565, "line_m": 0.1016, "rgb": [255, 255, 255]}
    out = lm.paint_field(img, to_px, spec)
    col = out[:, W // 2 + 10]   # a north-south pixel column inside the field
    white = np.nonzero((col == 255).all(axis=1))[0]
    assert white.size > 0
    # Lines run east-west every 4.572 m (9.144 px); consecutive runs ~9 px apart in the playing field
    runs = np.split(white, np.nonzero(np.diff(white) > 1)[0] + 1)
    mids = np.array([r.mean() for r in runs])
    gaps = np.diff(mids)
    assert np.median(gaps) == pytest.approx(9.144, abs=1.0)
    assert (out[:5] == (60, 120, 60)).all(), "nothing painted outside the field and border"


# --- Repaint protection ---

def test_landmark_zones_cover_the_model_and_are_empty_without_the_flag():
    from pixelphilly.projection import IsoCamera

    cam = IsoCamera(view_bearing_deg=54, elevation_deg=45, meters_per_pixel=0.2)
    frame = _frame_at("boathouse_row")
    assert lm.landmark_zones({"name": "t"}, frame, cam, 0.0, 0.0) == (None, None)
    solid, members = lm.landmark_zones({"name": "t_zones", "landmarks3d": ["boathouse_row"]}, frame, cam, 0.0, 0.0)
    out = lm.build_one("boathouse_row", frame)
    b = out["buildings"][0]
    p = np.asarray(b["polys"][0][0], float).mean(axis=0)
    x, y = cam.world_to_screen(np.array([p[0]]), np.array([p[1]]), b["h"] / 2)
    from shapely.geometry import Point
    assert solid.contains(Point(float(x[0]), float(y[0])))


def test_repaint_unions_landmark_zones_only_with_the_flag():
    import importlib.util

    from pixelphilly.projection import IsoCamera

    spec = importlib.util.spec_from_file_location("rw", REPO_ROOT / "scripts" / "10_repaint_water.py")
    rw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rw)
    cam = IsoCamera(view_bearing_deg=54, elevation_deg=45, meters_per_pixel=0.2)
    frame = _frame_at("boathouse_row")
    s0, m0 = rw.structure_zones_for({"name": "t2"}, frame, cam, 0.0, 0.0)
    assert s0.is_empty and m0.is_empty
    s1, _ = rw.structure_zones_for({"name": "t2", "landmarks3d": ["boathouse_row"]}, frame, cam, 0.0, 0.0)
    assert s1.area > 0
    assert rw.structures_for({"name": "t2", "landmarks3d": ["boathouse_row"]}, frame, cam, 0.0, 0.0).area >= s1.area


def test_landmark_fit_compares_each_prism_only_where_it_is_on_top(tmp_path):
    # A 10 m podium under a 100 m tower: with the LiDAR showing exactly that,
    # the fit is perfect; the podium isn't blamed for the tower above it
    res = 0.5
    n = 200
    x = (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(x, 100.0 - x)
    dsm = np.full((n, n), 5.0, np.float32)
    dsm[(X > 20) & (X < 80) & (Y > 20) & (Y < 80)] = 15.0
    dsm[(X > 40) & (X < 60) & (Y > 40) & (Y < 60)] = 105.0
    grid = tmp_path / "t_lidar_grid.npz"
    np.savez_compressed(grid, dsm=dsm, ground=dsm, origin=np.array([0.0, 100.0]))
    sq = lambda a, b: [[a, a], [b, a], [b, b], [a, b]]
    built = {"x": {"dossier": lm.Dossier({"slug": "x", "kit": "k", "dims": {"ground_navd88_m": {"value": 5.0}},
                                           "kit_params": {}}),
                   "buildings": [{"id": "p", "polys": [[sq(20.0, 80.0)]], "h": 10.0},
                                 {"id": "t", "polys": [[sq(40.0, 60.0)]], "h": 100.0}],
                   "plan": Polygon(sq(20.0, 80.0))}}
    fit = lm.landmark_fit_grid(grid, built)
    assert fit["x"]["rms_m"] < 0.5 and abs(fit["x"]["worst_m"]) < 0.5


def test_stand_table_reads_through_noise_clusters():
    # Citizens Bank Park: a 134 m noise cell among 15-22 m stands
    rows = [[18.0] * 24 for _ in range(5)]
    rows[2][18] = 134.5
    rows[2][19] = 131.0
    rows[4][5] = None
    table = {"band_m": 4.0, "sectors": 24, "p90_m": rows}
    assert lm.stand_height(table, 2, 18) == pytest.approx(18.0)
    assert lm.stand_height(table, 4, 5) is None, "no LiDAR there: no stand"
    assert lm.stand_height(table, 0, 0) == pytest.approx(18.0), "wraps around north"


def test_stand_heights_climb_to_the_rim_then_follow_the_lidar():
    # Within a sector, seating only climbs toward the rim: concourse dips on
    # the way up are filled; past the highest band (plazas, ramps) the
    # measured heights stay
    col = [3.0, 9.0, 6.0, 14.0, 12.0, 30.0, 8.0, 5.0]
    table = {"band_m": 4.0, "sectors": 24, "p90_m": [[h] * 24 for h in col]}
    got = lm.stand_heights(table, smooth=False)
    assert [got[k][0] for k in range(len(col))] == [3.0, 9.0, 9.0, 14.0, 14.0, 30.0, 8.0, 5.0]


def test_env_switch_turns_the_models_off_for_baseline_drawings(monkeypatch):
    # Phase 2 draws each spot without its model for comparison:
    # PP_LANDMARKS3D=off makes every hook a no-op while the config keeps its list
    from pixelphilly.projection import IsoCamera

    monkeypatch.setenv("PP_LANDMARKS3D", "off")
    cfg = {"name": "t_off", "landmarks3d": ["boathouse_row"]}
    buildings, tubes = [{"id": 1, "polys": [_sq(0, 0)], "h": 3}], []
    assert lm.add_landmarks(cfg, _frame_at("boathouse_row"), buildings, tubes) == ([], {})
    assert len(buildings) == 1
    cam = IsoCamera(view_bearing_deg=54, elevation_deg=45, meters_per_pixel=0.2)
    assert lm.landmark_zones(cfg, _frame_at("boathouse_row"), cam, 0.0, 0.0) == (None, None)
    assert lm.paint_ground(cfg, _frame_at("boathouse_row"), {"ground": None}) == {}


# --- Painted detail (bespoke paint, Nov. 27) ---

def test_wall_plane_points_sit_just_outside_the_wall():
    # A counterclockwise ring's south edge runs west to east; outward is south
    w = lm.wall_plane((0.0, 0.0), (10.0, 0.0), 2.0, 12.0)
    assert w.length == pytest.approx(10.0) and w.height == pytest.approx(10.0)
    assert w.pt(5.0, 3.0) == pytest.approx([5.0, -lm.DETAIL_OFFSET_M, 5.0])


def test_slope_plane_rises_inward_and_faces_out_and_up():
    s = lm.slope_plane((0.0, 0.0), (10.0, 0.0), 20.0, 26.0, 4.0)
    top = s.pt(0.0, s.height)
    assert top[1] == pytest.approx(4.0, abs=0.05) and top[2] == pytest.approx(26.0, abs=0.05)
    assert s.n[1] < 0 and s.n[2] > 0


def test_only_walls_facing_the_southwest_camera_are_painted():
    sq = lm.rect((0, 0), (1, 0), 10, 10)  # CCW: south, east, north, west walls
    walls = lm.ring_walls(sq, 0.0, 10.0)
    seen = {tuple(np.round(w.n[:2], 3)): lm.faces_camera(w) for w in walls}
    assert seen[(0.0, -1.0)] and seen[(-1.0, 0.0)], "south and west walls face the camera"
    assert not seen[(0.0, 1.0)] and not seen[(1.0, 0.0)], "north and east walls face away"
    P = lm.Parts("t")
    assert sum(P.paint(w, [(lm.st_rect(1, 2, 1, 2), (1, 2, 3))]) for w in walls) == 2
    P.finish()
    assert len(P.facets) == 1 and len(P.facets[0]["t"]) == 4


def test_bays_fill_the_wall_evenly():
    w = lm.wall_plane((0, 0), (41.0, 0), 0, 10)
    c = lm.bays(w, 4.0)
    assert len(c) == 10 and c[0] == pytest.approx(2.05) and c[-1] == pytest.approx(41.0 - 2.05)
    assert lm.bays(lm.wall_plane((0, 0), (1.0, 0), 0, 10), 4.0) == []


def test_arch_is_inside_its_box_and_round_at_the_top():
    a = lm.st_arch(0.0, 2.0, 0.0, 5.0)
    assert Polygon(a).is_valid and Polygon(a).convex_hull.area == pytest.approx(Polygon(a).area)
    assert max(t for _, t in a) == pytest.approx(5.0) and min(s for s, _ in a) == pytest.approx(0.0)
    assert (1.0, 5.0) in [(round(s, 6), round(t, 6)) for s, t in a]


def test_liberty_shaft_is_a_glass_curtain_wall():
    from pixelphilly.facades import BAND_GLASS

    out = lm.build_one("liberty_place", _frame_at("liberty_place"))
    d = lm.load("liberty_place")
    # the shaft's stages, not the rooftop pass's parapets and boxes on their setbacks (Dec. 1)
    shafts = [b for b in out["buildings"] if b["h"] > 100 and "-roofparapet-" not in b["id"]
              and "-rooftop-" not in b["id"]]
    assert shafts and all(b.get("facade") and b["facade"]["b"] & BAND_GLASS for b in shafts)
    cw = d.kp["curtain_wall"]
    for b in shafts:
        f = b["facade"]
        assert f["g"] == d.color(cw["glass"]) and f["w"] == d.color(cw["mullion"])
        assert f["f"] == pytest.approx(d.val(cw["floor_m"])) and f["p"] == pytest.approx(d.val(cw["module_m"]))


@pytest.mark.parametrize("slug", ["lincoln_financial_field", "citizens_bank_park"])
def test_stands_are_a_raked_surface_with_no_boxes_inside_the_bowl(slug):
    frame = _frame_at(slug)
    d = lm.load(slug)
    out = lm.build_one(slug, frame)
    field = Polygon(lm.ring_local(frame, d.v("field_outline"))).buffer(0)
    inner = field.buffer(12.0)
    for b in out["buildings"]:
        assert not Polygon(b["polys"][0][0]).buffer(-0.1).intersects(inner), f"{b['id']} is a box in the bowl"
    # Seats are one color with a thin darker row line every ROW_PERIOD_M
    # (Nov. 27, second pass: the 50/50 stripes read as zebra, "abstract art")
    seat, line = d.color("seats"), lm.shade(d.color("seats"), lm.ROW_LINE_SHADE)
    area = lambda c: sum(np.linalg.norm(_normal(t)) / 2 for f in out["facets"] if f["c"] == c for t in f["t"])
    assert area(seat) > 0 and 0 < area(line) < 0.4 * area(seat)
    stand = [t for f in out["facets"] if f["c"] in (seat, line) for t in f["t"]]
    rim = d.v("bowl_rim_height_m")
    for t in stand:
        n = _normal(t)
        assert abs(n[2]) > 0.05 * np.linalg.norm(n), "the seating rake has no vertical faces"
        assert max(p[2] for p in t) <= rim + 0.05
    # Along every ray the rake only climbs, from the field edge to the rim
    S = _stands(slug)
    profiles = [r.pts for r in S.rays if r.pts]
    assert len(profiles) > 0.4 * len(S.rays)
    for p in profiles:
        z = [q[2] for q in p]
        assert z[0] == 0.0 and all(b >= a - 1e-9 for a, b in zip(z, z[1:]))


def _stands(slug):
    frame = _frame_at(slug)
    d = lm.load(slug)
    fp = lm.footprint_local(d, frame)
    field = Polygon(lm.ring_local(frame, d.v("field_outline"))).buffer(0)
    c = lm.to_local(frame, d.v("field_center"))
    return lm.stand_layout(fp, field, c, d.val(d.kp["stands"]["table"]), d.v("bowl_rim_height_m"))


@pytest.mark.parametrize("slug", ["lincoln_financial_field", "citizens_bank_park"])
def test_stand_rows_run_parallel_on_a_rounded_base(slug):
    S = _stands(slug)
    # The base is convex (the LiDAR field outline is jagged; rows offset
    # from it wobbled in plan)
    assert S.base.convex_hull.area == pytest.approx(S.base.area, rel=1e-3)
    from shapely.geometry import Point
    for r in S.rays:
        if not r.pts:
            continue
        for p, o in zip(r.pts, r.offs):
            assert S.base.exterior.distance(Point(p[:2])) == pytest.approx(o, abs=0.3)


@pytest.mark.parametrize("slug", ["lincoln_financial_field", "citizens_bank_park"])
def test_each_side_of_the_bowl_has_one_profile_of_flat_decks_and_vertical_fronts(slug):
    S = _stands(slug)
    core = {}
    for r in S.rays:
        if r.pts and r.blend == 0.0:
            core.setdefault(r.side, []).append(r)
    assert core, "rays away from the corners"
    for side, rays in core.items():
        # Every ray on a side climbs the same profile
        n = min(len(r.pts) for r in rays) - 1
        for r in rays[1:]:
            for i in range(n):
                assert r.pts[i][2] == pytest.approx(rays[0].pts[i][2], abs=0.1)
        for r in rays:
            slopes, deck = [], []
            for i, k in enumerate(r.kinds):
                p, q = np.asarray(r.pts[i]), np.asarray(r.pts[i + 1])
                run = np.linalg.norm(q[:2] - p[:2])
                if k == "step":
                    # Deck fronts are vertical: both ends over the same spot
                    assert run < 0.05 and q[2] > p[2]
                    slopes.append(deck)
                    deck = []
                elif r.offs[i + 1] - r.offs[i] > 0.3:
                    # rise per meter out from the field (a ray crosses the
                    # rows at a slant, so per meter along the ray varies)
                    deck.append((q[2] - p[2]) / (r.offs[i + 1] - r.offs[i]))
            slopes.append(deck)
            # Each deck is one plane (one rake), flat only where it tops out
            for deck in slopes:
                rakes = [s for s in deck if s > 1e-3]
                if rakes:
                    assert max(rakes) - min(rakes) < 0.03, f"{slug} side {side}: a deck bends"


@pytest.mark.parametrize("slug,aisle", [("lincoln_financial_field", "aisle"), ("citizens_bank_park", "aisle")])
def test_stands_have_aisles_at_the_section_spacing(slug, aisle):
    frame = _frame_at(slug)
    d = lm.load(slug)
    out = lm.build_one(slug, frame)
    tris = [t for f in out["facets"] if f["c"] == d.color(aisle) for t in f["t"]]
    assert tris, "light aisles divide the seats into sections"
    S = _stands(slug)
    # Aisle strips start on the base outline, one per section along it
    from shapely.geometry import Point
    starts = {tuple(np.round(np.mean(np.asarray(t)[:, :2], axis=0), 0)) for t in tris
              if S.base.exterior.distance(Point(np.mean(np.asarray(t)[:, :2], axis=0))) < 2.0}
    section = d.val(d.kp["paint"]["aisles"]["section_m"])
    assert len(starts) >= 0.25 * S.base.length / section
    # They lie on the rake, just above it
    assert all(p[2] > 0.0 for t in tris for p in t)


def test_linc_suite_level_under_the_upper_deck_front():
    frame = _frame_at("lincoln_financial_field")
    d = lm.load("lincoln_financial_field")
    out = lm.build_one("lincoln_financial_field", frame)
    suite = [t for f in out["facets"] if f["c"] == d.color("suite_level") for t in f["t"]]
    assert suite, "the tall deck fronts show the suite level"
    for t in suite:
        n = _normal(t)
        assert abs(n[2]) < 0.05 * np.linalg.norm(n), "the suite level is a vertical face"


def test_city_hall_paint_has_windows_portals_and_dormers_on_the_camera_sides():
    frame = _frame_at("city_hall")
    d = lm.load("city_hall")
    out = lm.build_one("city_hall", frame)
    by = {tuple(f["c"]): f["t"] for f in out["facets"]}
    win = by.get(tuple(d.color("window")))
    assert win, "dark window openings are painted"
    portal = by.get(tuple(d.color("portal")))
    assert portal, "entrance arches are painted"
    # Two fronts face the southwest camera (south and west), one arch each
    zs = [p[2] for t in portal for p in t]
    assert min(zs) == pytest.approx(0.0, abs=0.01) and max(zs) == pytest.approx(d.v("portal_height_m"), abs=0.05)
    fp = lm.footprint_local(d, frame)
    # Every window on the main block's stories is on the camera side (the
    # pavilions and tower above the roof show faces on every side)
    from shapely.geometry import LineString, Point
    c, u, _, _ = lm.axes(fp)
    L, W = sorted([d.v("main_block_ns_m"), d.v("main_block_ew_m")], reverse=True)
    outer = lm.rect(c, u, L / 2, W / 2)
    walls = [lm.wall_plane(outer[k], outer[(k + 1) % 4], 0, 1) for k in range(4)]
    edges = [LineString([outer[k], outer[(k + 1) % 4]]) for k in range(4)]
    # and the courtyard fronts (Nov. 27, second pass), facing into the court
    hole = lm.rect(c, u, d.v("courtyard_side_m") / 2, d.v("courtyard_side_m") / 2)
    walls += [lm.wall_plane(hole[(k + 1) % 4], hole[k], 0, 1) for k in range(4)]
    edges += [LineString([hole[(k + 1) % 4], hole[k]]) for k in range(4)]
    for t in win:
        m = np.mean(np.asarray(t), axis=0)
        if m[2] < d.v("cornice_height_m"):
            k = int(np.argmin([e.distance(Point(m[:2])) for e in edges]))
            assert edges[k].distance(Point(m[:2])) < 0.1 and lm.faces_camera(walls[k])
    # Dormers: light surrounds on the mansard, between the cornice and the ridge
    cor, rid = d.v("cornice_height_m"), d.v("main_block_height_m")
    lit = by.get(tuple(d.color("marble_lit")), [])
    on_roof = [t for t in lit if all(cor - 0.01 <= p[2] <= rid + 0.01 for p in t)]
    assert len(on_roof) >= 20


@pytest.mark.parametrize("slug,color", [("lincoln_financial_field", "x_brace"), ("citizens_bank_park", "window")])
def test_stadium_exteriors_are_painted_on_the_camera_side(slug, color):
    frame = _frame_at(slug)
    d = lm.load(slug)
    out = lm.build_one(slug, frame)
    marks = [t for f in out["facets"] if f["c"] == d.color(color) for t in f["t"]]
    assert len(marks) > 20
    # Painted marks stand on walls: vertical triangles, from the ground up
    # (within 3 degrees of vertical: coordinates are rounded to the centimeter)
    assert all(abs(_normal(t)[2]) <= 0.05 * np.linalg.norm(_normal(t)) for t in marks)
    assert min(p[2] for t in marks for p in t) >= -0.01


def test_linc_deck_fronts_are_the_light_fascia():
    frame = _frame_at("lincoln_financial_field")
    d = lm.load("lincoln_financial_field")
    out = lm.build_one("lincoln_financial_field", frame)
    fascia = [t for f in out["facets"] if f["c"] == d.color("fascia") for t in f["t"]]
    assert fascia, "the steep steps between decks are the fascia color"
    for t in fascia:
        n = _normal(t)
        assert abs(n[2]) < np.linalg.norm(n) * np.cos(np.radians(lm.FASCIA_MIN_DEG)) + 1e-9


# --- City Hall, second pass (Nov. 27): the tower and the main block ---

@pytest.fixture(scope="module")
def city_hall():
    frame = _frame_at("city_hall")
    return lm.load("city_hall"), frame, lm.build_one("city_hall", frame)


def _parts(out, name):
    return [b for b in out["buildings"] if f"-{name}-" in b["id"]]


def _plan(b):
    return Polygon(b["polys"][0][0])


def test_city_hall_tower_steps_in_under_projecting_cornices(city_hall):
    d, frame, out = city_hall
    td = d.kp["tower_detail"]
    stages = sorted(_parts(out, "tower"), key=lambda b: b.get("z0", 0.0))
    assert len(stages) == 3
    widths = [np.sqrt(_plan(b).area) for b in stages]
    assert widths == sorted(widths, reverse=True), "each stage falls off"
    assert widths[0] == pytest.approx(d.v("tower_base_width_m"), abs=0.05)
    assert stages[-1]["h"] == pytest.approx(d.v("tower_masonry_top_m"), abs=0.01)
    depth = d.val(td["cornice_depth_m"])
    cornices = _parts(out, "tower_cornice")
    assert len(cornices) >= 4
    for c in cornices:
        under = [b for b in stages + _parts(out, "clock_story") if b.get("z0", 0.0) < c["h"] - 0.01 <= b["h"] + 0.01]
        assert under, "a cornice caps a stage"
        w = max(np.sqrt(_plan(b).area) for b in under)
        assert np.sqrt(_plan(c).area) >= w + 1.5 * depth - 0.3
    # The balconies: one per face on the middle stage and on the top stage
    zs = sorted({round(b["h"], 1) for b in _parts(out, "balcony")})
    assert len(_parts(out, "balcony")) == 8 and len(zs) == 2
    assert zs[1] == pytest.approx(d.val(td["upper_balcony_m"]), abs=0.05)


def test_city_hall_clock_story_is_light_metal_with_columns_and_dials(city_hall):
    d, frame, out = city_hall
    metal = d.color("tower_metal")
    clock = _parts(out, "clock_story")
    assert clock and all(b["fixed_color"] == metal for b in clock)
    # Chamfered corners (the recessed corner drums): an octagon in plan
    assert len(clock[0]["polys"][0][0]) == 8
    cols = _parts(out, "tower_column")
    assert len(cols) >= 8, "paired columns on the camera-facing faces"
    # Hands on the dials: bronze strokes around the dial centers
    zc = d.v("clock_center_height_m")
    r = d.v("clock_diameter_m") / 2
    hands = [t for f in out["facets"] if f["c"] == d.color("statue") for t in f["t"]
             if all(abs(p[2] - zc) <= r for p in t)]
    assert hands


def test_city_hall_eagles_and_corner_groups(city_hall):
    d, frame, out = city_hall
    td = d.kp["tower_detail"]
    eagles = _parts(out, "eagle")
    assert len(eagles) == 4
    groups = _parts(out, "group")
    assert len(groups) == 4
    top = d.v("tower_masonry_top_m") + d.v("clock_story_height_m")
    for g in groups:
        assert g["fixed_color"] == d.color("statue")
        assert g["h"] - g["z0"] == pytest.approx(d.val(td["group_height_m"]), abs=0.05)
        assert g["z0"] >= top - 0.01
    # One group near each corner of the clock story
    tc = lm.to_local(frame, d.val(d.kp["tower_center"]))
    ang = sorted(np.degrees(np.arctan2(*(np.asarray(_plan(g).centroid.coords[0]) - tc)[::-1])) % 360 for g in groups)
    gaps = np.diff(ang + [ang[0] + 360])
    assert all(abs(g - 90) < 5 for g in gaps)


def test_city_hall_pavilion_columns_only_on_camera_fronts(city_hall):
    d, frame, out = city_hall
    cols = _parts(out, "column")
    assert len(cols) >= 40
    fp = lm.footprint_local(d, frame)
    c, u, _, _ = lm.axes(fp)
    L, W = sorted([d.v("main_block_ns_m"), d.v("main_block_ew_m")], reverse=True)
    outer = lm.rect(c, u, L / 2, W / 2)
    from shapely.geometry import LineString, Point
    edges = [LineString([outer[k], outer[(k + 1) % 4]]) for k in range(4)]
    for b in cols:
        p = Point(_plan(b).centroid)
        k = int(np.argmin([e.distance(p) for e in edges]))
        # each column stands just outside an outer wall the camera sees
        assert edges[k].distance(p) < 1.5
        assert lm.faces_camera(lm.wall_plane(outer[k], outer[(k + 1) % 4], 0, 1)), "a column on a front the camera can't see"


def test_city_hall_main_cornice_projects_and_roof_has_no_light_slivers(city_hall):
    d, frame, out = city_hall
    cor = _parts(out, "cornice")
    assert cor and any(abs(b["h"] - d.v("cornice_height_m")) < 0.05 for b in cor)
    # Light terrace color only on real flat roof, not thin slivers on the hips
    from shapely.ops import unary_union
    terrace = [Polygon([p[:2] for p in t]) for f in out["facets"] if f["c"] == d.color("roof_terrace") for t in f["t"]
               if all(p[2] > d.v("cornice_height_m") + 1 for p in t)
               and abs(_normal(t)[2]) > 0.5 * np.linalg.norm(_normal(t))]  # roof, not painted bands on walls
    u_ = unary_union([t.buffer(0.01) for t in terrace])
    for g in getattr(u_, "geoms", [u_]):
        if g.is_empty:
            continue
        r = g.minimum_rotated_rectangle
        e = np.asarray(r.exterior.coords)
        assert min(np.linalg.norm(e[1] - e[0]), np.linalg.norm(e[2] - e[1])) >= 3.0, "a light sliver on the roof"


# --- Paint on the other three pilots (Nov. 27) ---

def _vertical(t):
    n = _normal(t)
    return abs(n[2]) <= 0.05 * np.linalg.norm(n)


def test_art_museum_wing_walls_have_windows_pilasters_and_a_cornice():
    frame = _frame_at("art_museum")
    d = lm.load("art_museum")
    out = lm.build_one("art_museum", frame)
    win = [t for f in out["facets"] if f["c"] == d.color("window") for t in f["t"]]
    assert len(win) > 40, "two rows of windows on the camera-facing walls"
    assert all(_vertical(t) for t in win)
    eave = d.v("main_height_m")
    pp = d.kp["paint"]
    lo, hi = d.val(pp["lower_window_share"]), d.val(pp["upper_window_share"])
    zs = [p[2] for t in win for p in t]
    assert min(zs) == pytest.approx(lo[0] * eave, abs=0.1) and max(zs) == pytest.approx(hi[1] * eave, abs=0.1)
    # every window faces the camera
    fwd = lm.view_forward()
    for t in win:
        n = _normal(t)
        n = n / np.linalg.norm(n)
        assert abs(float(np.dot(n, -fwd))) >= lm.FACE_MIN - 1e-6
    assert [b for b in out["buildings"] if "-cornice-" in b["id"]], "a projecting cornice"
    assert [f for f in out["facets"] if f["c"] == d.color("stone_lit")], "light pilasters and frieze"


def test_boathouses_have_trim_windows_and_half_timbering():
    frame = _frame_at("boathouse_row")
    d = lm.load("boathouse_row")
    out = lm.build_one("boathouse_row", frame)
    by = {tuple(f["c"]): f["t"] for f in out["facets"]}
    assert len(by.get(tuple(d.color("trim")), [])) > 30, "white trim on eaves and frames"
    win = by.get(tuple(d.color("window")), [])
    assert len([t for t in win if _vertical(t)]) > 20, "windows on the walls (dormer windows sit on the slopes)"
    assert by.get(tuple(d.color("timber"))), "half-timbering on the half-timbered houses"


def test_tacony_arch_rib_is_a_truss():
    frame = _frame_at("tacony_palmyra_bridge")
    d = lm.load("tacony_palmyra_bridge")
    out = lm.build_one("tacony_palmyra_bridge", frame)
    upper = [t for t in out["tubes"] if "-rib-" in t["id"]]
    lower = [t for t in out["tubes"] if "-rib_lower-" in t["id"]]
    web = [t for t in out["tubes"] if "-rib_web-" in t["id"]]
    assert len(upper) == 2 and len(lower) == 2 and len(web) > 20
    top_u = max(p[2] for t in upper for p in t["pts"])
    top_l = max(p[2] for t in lower for p in t["pts"])
    assert top_u - top_l == pytest.approx(d.val(d.kp["paint"]["rib_crown_depth_m"]), abs=0.3)


# --- Phase 3, batch "classical": each landmark's defining feature ---

CLASSICAL_COLUMNS = {
    "second_bank": 16,              # two eight-column Doric porticos (HABS)
    "girard_college": 34,           # the peristyle, 8 + 11 + 8 + 11 (HABS plan)
    "parkway_central_library": 20,  # 12 in the center screen, 4 per pavilion (HABS)
    "rodin_museum": 2,              # the loggia's two Doric columns
    "merchants_exchange": 12,       # 8 on the curve, 4 on the west front (HABS)
    "30th_street_station": 12,      # six across each portico's front
    "franklin_institute": 12,       # two six-column porticos
    "fairmount_water_works": 40,    # the Central Pavilion's 26 (6 and 9 a side, corners shared), the Engine House's 10, the Caretaker's 4
}


@pytest.mark.parametrize("slug,n", CLASSICAL_COLUMNS.items())
def test_classical_landmarks_have_their_columns(slug, n):
    frame = _frame_at(slug)
    out = lm.build_one(slug, frame)
    cols = [b for b in out["buildings"] if "-column-" in b["id"]]
    assert len(cols) == n


def test_merchants_exchange_has_its_lantern_over_the_half_round():
    frame = _frame_at("merchants_exchange")
    d = lm.load("merchants_exchange")
    out = lm.build_one("merchants_exchange", frame)
    lantern = [b for b in out["buildings"] if "-lantern-" in b["id"]]
    assert len(lantern) == 6
    top = max(p[2] for f in out["facets"] for t in f["t"] for p in t)
    assert top == pytest.approx(d.v("lantern_top_m"), abs=3.0), "the lantern reaches about the LiDAR's top"


# --- The classical batch's weak spots (Nov. 28) ---

def _blocks(out):
    return [Polygon(b["polys"][0][0]) for b in out["buildings"] if "-block-" in b["id"]]


def test_franklin_hall_block_stands_behind_the_east_portico():
    """The Memorial's hall block is on the east (Logan Square) side; a sign
    slip had put it on the west, over the Mandell Center."""
    out = lm.build_one("franklin_institute", _frame_at("franklin_institute"))
    main, hall = sorted(_blocks(out), key=lambda g: -g.area)[:2]
    assert hall.centroid.x > main.centroid.x + 20.0


def _unit_normal(t):
    a, b, c = (np.asarray(p, float) for p in t)
    n = np.cross(b - a, c - a)
    return n / np.linalg.norm(n)


def test_merchants_exchange_roof_is_a_clean_hip_and_a_half_cone():
    """The hipped roof drew patchy as a distance-field roof over the curved
    outline; it is now four planes over the rectangle and a cone over the
    half-round, rising to the lantern."""
    d = lm.load("merchants_exchange")
    out = lm.build_one("merchants_exchange", _frame_at("merchants_exchange"))
    roof = [t for f in out["facets"] if f["c"] == d.color("roof") for t in f["t"]]
    roof_parts = [b for b in out["buildings"] if b.get("roof_rgb") == d.color("roof")]
    assert roof
    frame = _frame_at("merchants_exchange")
    c = np.asarray(lm.to_local(frame, d.val(d.kp["parts"][[p["type"] for p in d.kp["parts"]].index("cone")]["center"])))
    r = d.val(d.kp["parts"][[p["type"] for p in d.kp["parts"]].index("cone")]["base_d_m"]) / 2
    hip_part = next(p for p in d.kp["parts"] if p["type"] == "roof")
    hip_plan = Polygon(lm.ring_local(frame, d.val(hip_part["outline"]))).buffer(-0.1)
    from shapely.geometry import Point
    hip = [t for t in roof if np.linalg.norm(np.mean(np.asarray(t)[:, :2], axis=0) - c) > r + 0.5
           and hip_plan.contains(Point(*np.mean(np.asarray(t)[:, :2], axis=0)))]  # not the west pediment
    assert hip and len({tuple(np.round(_unit_normal(t), 2)) for t in hip}) <= 4
    cone_top = max(p[2] for t in roof if np.linalg.norm(np.mean(np.asarray(t)[:, :2], axis=0) - c) <= r for p in t)
    assert cone_top <= d.v("lantern_top_m")
    assert roof_parts, "the walls' block keeps a flat top under the roofs"


def test_girard_roof_reads_as_a_gable_with_a_pediment():
    """The roof drew as a flat roof with boxes: the model mixed the HABS
    cornice (above the steps' base) with the LiDAR ridge (above a ground
    ring about 3 m higher), a 2.5 m rise. Now the LiDAR's own 5.6 m rise,
    plus a ridge line and a shadow line under the pediment's cornices."""
    d = lm.load("girard_college")
    out = lm.build_one("girard_college", _frame_at("girard_college"))
    roof = d.kp["parts"][0]["roof"]
    eave, ridge = d.v("main_height_m"), d.val(roof["ridge_m"])
    half = d.v("portico_floor_width_m") / 2
    assert ridge - eave >= half * math.tan(math.radians(10)), "about 13 degrees (LiDAR rise, HABS drawing), not near flat"
    paint = roof["paint"]
    ridge_pts = [p for f in out["facets"] if f["c"] == d.color(paint["ridge"]["color"]) for t in f["t"] for p in t]
    rake_pts = [p for f in out["facets"] if f["c"] == d.color(paint["rake"]["color"]) for t in f["t"] for p in t
                if p[2] > eave + 0.05]
    assert ridge_pts and max(p[2] for p in ridge_pts) == pytest.approx(ridge, abs=0.1)
    assert rake_pts, "the pediment's shadow line sits above the eave, on the gable end"


def test_penn_museum_wings_have_pitched_tile_roofs():
    """The wings drew as flat slabs: LiDAR height tiers cut each low tile
    roof into stripes. The wings the LiDAR shows as clean ranges are now
    rectangles with hipped roofs (eave and ridge from each wing's profile),
    and the south range's lean-to aisles slope up to its nave."""
    d = lm.load("penn_museum")
    parts = d.kp["parts"]
    pitched = [p for p in parts if p.get("roof", {}).get("form") == "hip_rect"]
    assert len(pitched) >= 8
    for p in pitched:
        assert d.val(p["roof"]["ridge_m"]) - d.val(p["eave_m"]) >= 1.5, "a pitched roof, not a flat one"
    sheds = [p for p in parts if p.get("roof", {}).get("form") == "shed"]
    assert len(sheds) == 2
    assert all(d.val(p["roof"]["ridge_m"]) > d.val(p["eave_m"]) for p in sheds)
    out = lm.build_one("penn_museum", _frame_at("penn_museum"))
    tile = d.color("roof")
    slopes = [t for f in out["facets"] if f["c"] == tile for t in f["t"] if 0.2 < abs(_unit_normal(t)[2]) < 0.97]
    assert len(slopes) >= 30, "sloped tile planes in the scene"


def test_union_league_mansards_have_their_dormers():
    d = lm.load("union_league")
    roofs = [p for p in d.kp["parts"] if p["type"] == "roof"]
    assert len(roofs) == 2 and all(r["roof"].get("paint", {}).get("dormer") for r in roofs)
    out = lm.build_one("union_league", _frame_at("union_league"))
    dm = roofs[0]["roof"]["paint"]["dormer"]
    opening = [p for f in out["facets"] if f["c"] == d.color(dm["opening_color"]) for t in f["t"] for p in t
               if p[2] > d.v("cornice_m")]
    assert opening and max(p[2] for p in opening) < d.v("height_total_m")


STEEPLES_CHURCHES = ["independence_hall", "carpenters_hall", "christ_church", "cathedral_basilica", "college_hall",
                     "fisher_fine_arts_library", "barbelin_hall", "gloria_dei", "baptist_temple", "old_st_josephs"]


@pytest.mark.parametrize("slug", STEEPLES_CHURCHES)
def test_steeples_churches_reach_their_recorded_top(slug):
    """Batch 3: each model tops out at its dossier's height_total_m (a
    spire tip, a cross, a tower), the figure its sources or the LiDAR give."""
    d = lm.load(slug)
    # the kit's own top: the rooftop pass (Dec. 1) adds the LiDAR's rooftop
    # structures above the recorded roof plane, so it's left out here
    out = lm.build_one(slug, _frame_at(slug), rooftops=False)
    top = max([p[2] for f in out["facets"] for t in f["t"] for p in t] + [b["h"] for b in out["buildings"]])
    assert top == pytest.approx(d.v("height_total_m"), abs=0.3)


def test_independence_hall_steeple_has_clock_dials_and_a_deck_roof():
    d = lm.load("independence_hall")
    main = d.kp["parts"][0]["roof"]
    assert main["form"] == "gable" and main.get("run_m") and main.get("top_color"), "the gable cut off by its copper deck"
    clocks = [p for p in d.kp["parts"] if p.get("facade", {}).get("clock")]
    assert clocks, "the clock stage's dials"


def test_cathedral_has_its_portico_columns():
    out = lm.build_one("cathedral_basilica", _frame_at("cathedral_basilica"))
    assert sum("-column-" in b["id"] for b in out["buildings"]) == 4


@pytest.mark.parametrize("slug,n", [("christ_church", 2), ("baptist_temple", 2)])
def test_basilica_sections_have_lean_to_aisles(slug, n):
    d = lm.load(slug)
    sheds = [p for p in d.kp["parts"] if p.get("roof", {}).get("form") == "shed"]
    assert len(sheds) == n


SHEDS_WALLS_ROWS = ["reading_terminal", "convention_center", "eastern_state", "elfreths_alley"]


@pytest.mark.parametrize("slug", SHEDS_WALLS_ROWS)
def test_sheds_walls_rows_reach_their_recorded_top(slug):
    d = lm.load(slug)
    # the kit's own top: the rooftop pass (Dec. 1) adds the LiDAR's rooftop
    # structures above the recorded roof plane, so it's left out here
    out = lm.build_one(slug, _frame_at(slug), rooftops=False)
    top = max([p[2] for f in out["facets"] for t in f["t"] for p in t] + [b["h"] for b in out["buildings"]])
    assert top == pytest.approx(d.v("height_total_m"), abs=0.3)


def test_reading_terminal_shed_is_a_barrel_vault():
    d = lm.load("reading_terminal")
    vaults = [p for p in d.kp["parts"] if p.get("roof", {}).get("form") == "barrel"]
    assert vaults
    span = max(d.val(p["roof"]["ridge_m"]) - d.val(p["eave_m"]) for p in vaults)
    assert span > 12, "the shed's tall arch, not a flat roof"


def test_convention_center_has_its_row_of_vaults():
    d = lm.load("convention_center")
    assert sum(p.get("roof", {}).get("form") == "barrel" for p in d.kp["parts"]) >= 7


def test_eastern_state_wall_is_thirty_feet():
    out = lm.build_one("eastern_state", _frame_at("eastern_state"))
    walls = [b for b in out["buildings"] if "-wall-" in b["id"]]
    assert walls and all(b["h"] == pytest.approx(9.14, abs=0.05) for b in walls)


def test_elfreths_alley_is_a_row_of_houses():
    d = lm.load("elfreths_alley")
    assert sum(p["type"] == "block" for p in d.kp["parts"]) >= 25


# --- bridge_spans (batch 5): one kit for truss, arch, stone-arch and bascule bridges ---

class _MeterFrame:
    """A frame whose 'lon, lat' are already local meters."""

    def to_local(self, x, y):
        return x, y


def _bridge(spans, piers=(), boxes=(), path=((0.0, 0.0), (300.0, 0.0)), knots=((0.0, 21.0), (300.0, 21.0)),
            levels=(), ground=None, deck_extra=None):
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    kp = {"path": E([list(p) for p in path]), "datum_navd88_m": E(1.0),
          "deck": {"s0_m": E(0.0), "s1_m": E(300.0), "width_m": E(10.0), "thickness_m": E(1.0),
                   "knots": E([list(k) for k in knots]), "step_m": E(10.0), "levels": list(levels)},
          **({"ground_knots": E([list(g) for g in ground])} if ground else {}),
          "piers": list(piers), "spans": list(spans), "boxes": list(boxes)}
    kp["deck"].update(deck_extra or {})
    d = {"slug": "test_bridge", "kit": "bridge_spans", "dims": {}, "kit_params": kp,
         "colors": {"steel": {"rgb": [120, 140, 130]}, "stone": {"rgb": [150, 140, 120]},
                    "shade": {"rgb": [60, 60, 60]}, "asphalt": {"rgb": [74, 74, 78]},
                    "paint": {"rgb": [230, 230, 225]}}}
    P = lm.Parts("test_bridge")
    lm.kit_bridge_spans(lm.Dossier(d), _MeterFrame(), P)
    P.finish()  # as build_one does: triangles added with P.add become facets
    return P


def _of(items, part):
    return [x for x in items if f"-{part}-" in x["id"]]


def test_bridge_spans_deck_follows_knots_above_the_datum_with_aerial_top():
    P = _bridge([], knots=((0.0, 11.0), (300.0, 31.0)))
    deck = _of(P.buildings, "deck")
    assert len(deck) == 30
    assert all("roof_rgb" not in b for b in deck)  # the aerial's road surface stays on top
    mid = min(deck, key=lambda b: abs(np.mean([p[0] for p in b["polys"][0][0]]) - 155.0))
    assert mid["h"] == pytest.approx(11.0 + 20.0 * 155.0 / 300.0 - 1.0, abs=0.01)  # bin centered at 155 m
    assert mid["z0"] == pytest.approx(mid["h"] - 1.0, abs=0.01)


def test_bridge_spans_deck_follows_a_curved_path():
    P = _bridge([], path=((0.0, 0.0), (150.0, 0.0), (150.0, 150.0)))
    deck = _of(P.buildings, "deck")
    xs = [np.mean([p[0] for p in b["polys"][0][0]]) for b in deck]
    ys = [np.mean([p[1] for p in b["polys"][0][0]]) for b in deck]
    assert max(ys) > 140.0 and min(abs(x - 150.0) for x, y in zip(xs, ys) if y > 50) < 1.0


def test_bridge_spans_truss_top_chord_follows_its_knots():
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    span = {"type": "truss", "s0_m": E(50.0), "s1_m": E(250.0), "panels": E(10), "pattern": "warren_v",
            "top_knots": E([[50.0, 8.0], [150.0, 17.0], [250.0, 8.0]]), "bottom_knots": E([[50.0, -3.0], [250.0, -3.0]]),
            "color": "steel", "chord_r_m": E(0.4), "web_r_m": E(0.25), "top_struts": True}
    P = _bridge([span])
    chords = _of(P.tubes, "truss_top")
    assert len(chords) == 2  # one per side
    zmax = max(p[2] for p in chords[0]["pts"])
    assert zmax == pytest.approx(21.0 + 17.0 - 1.0, abs=0.01)
    bots = _of(P.tubes, "truss_bottom")
    assert all(p[2] == pytest.approx(21.0 - 3.0 - 1.0, abs=0.01) for p in bots[0]["pts"])
    # warren with verticals: a diagonal and a vertical per panel, per side
    assert len(_of(P.tubes, "truss_web")) == 2 * (10 + 11)
    assert _of(P.tubes, "truss_strut")


def test_bridge_spans_deck_arch_ribs_reach_the_crown():
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    span = {"type": "deck_arch", "s0_m": E(50.0), "s1_m": E(110.0), "rib_offsets_m": E([-4.0, 0.0, 4.0]),
            "spring_navd88_m": E(9.0), "rise_m": E(12.0), "rib_depth_m": E(1.8), "post_spacing_m": E(5.0),
            "color": "steel"}
    P = _bridge([span])
    ribs = _of(P.tubes, "arch_rib")
    assert len(ribs) == 3
    assert max(p[2] for p in ribs[0]["pts"]) == pytest.approx(9.0 + 12.0 - 1.0, abs=0.01)
    assert min(p[2] for p in ribs[0]["pts"]) == pytest.approx(9.0 - 1.0, abs=0.01)
    assert _of(P.tubes, "arch_post")


def test_bridge_spans_solid_arches_leave_openings_and_solid_piers():
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    span = {"type": "solid_arch", "s0_m": E(40.0), "s1_m": E(200.0), "color": "stone", "step_m": E(2.0),
            "arches": E([[50.0, 100.0, 4.0, 10.0], [110.0, 160.0, 4.0, 10.0]])}
    P = _bridge([span])
    sl = _of(P.buildings, "arch_solid")
    cx = lambda b: np.mean([p[0] for p in b["polys"][0][0]])
    crown = min(sl, key=lambda b: abs(cx(b) - 75.0))
    assert crown["z0"] == pytest.approx(4.0 + 10.0 - 1.0, abs=0.2)
    pier = min(sl, key=lambda b: abs(cx(b) - 105.0))
    assert "z0" not in pier  # the pier between the arches stands on the ground
    assert crown["h"] == pytest.approx(21.0 - 1.0 - 1.0, abs=0.01)  # up to the deck's underside


def test_bridge_spans_piers_and_boxes():
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    piers = [{"s_m": E([100.0, 200.0]), "along_m": E(4.0), "across_m": E(12.0), "color": "stone"}]
    boxes = [{"s_m": E(150.0), "offset_m": E(9.0), "along_m": E(8.0), "across_m": E(8.0),
              "z0_navd88_m": E(1.0), "z1_navd88_m": E(33.0), "color": "stone"}]
    P = _bridge([], piers=piers, boxes=boxes)
    pr = _of(P.buildings, "pier")
    assert len(pr) == 2 and all(b["h"] == pytest.approx(21.0 - 1.0 - 1.0, abs=0.01) for b in pr)
    bx = _of(P.buildings, "tower")
    assert len(bx) == 1 and bx[0]["h"] == pytest.approx(32.0, abs=0.01)
    assert np.mean([p[1] for p in bx[0]["polys"][0][0]]) == pytest.approx(9.0, abs=0.01)


def test_bridge_spans_lower_deck_level():
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    P = _bridge([], levels=[{"dz_m": E(-9.0), "color": "shade"}])
    low = _of(P.buildings, "deck_lower")
    assert len(low) == 30 and low[0]["h"] == pytest.approx(21.0 - 9.0 - 1.0, abs=0.01)


def test_bridge_spans_measure_from_local_ground_on_land():
    """On land the scene's zero is the local ground, not the river: with
    ground_knots, a deck 21 m NAVD88 over a bank at 15 m stands 6 m up there,
    and 20 m (above the 1 m datum) over the river, where the ground falls
    below the datum."""
    P = _bridge([], ground=((0.0, 15.0), (40.0, 15.0), (60.0, -2.0), (240.0, -2.0), (260.0, 15.0), (300.0, 15.0)))
    deck = _of(P.buildings, "deck")
    cx = lambda b: np.mean([p[0] for p in b["polys"][0][0]])
    bank = min(deck, key=lambda b: abs(cx(b) - 15.0))
    river = min(deck, key=lambda b: abs(cx(b) - 155.0))
    assert bank["h"] == pytest.approx(21.0 - 15.0, abs=0.01)
    assert river["h"] == pytest.approx(21.0 - 1.0, abs=0.01)


BRIDGES5 = ["betsy_ross_bridge", "girard_point_bridge", "platt_bridge", "university_ave_bridge",
            "strawberry_mansion_bridge", "falls_bridge", "connecting_railroad_bridge"]


def _bridge5(slug):
    out = lm.build_one(slug, _frame_at(slug))
    return out, out["dossier"]


def test_bridges_approaches_reach_grade():
    """The raised bridges' approaches are carried down to grade (Nov. 29):
    every approach deck that ends where the road is back at grade (the walk's
    "at grade" stop, or Betsy Ross's estimated New Jersey grade) ends within
    1 m of its ground, and all five decks that met the roads badly have a
    smooth top. Their decks had stopped 28-41 m up, beside a photo road."""
    for slug in ("betsy_ross_bridge", "girard_point_bridge", "platt_bridge"):
        out, d = _bridge5(slug)
        aps = d.kp.get("approaches") or []
        assert aps, slug
        ending = [a for a in aps if "back within 1 m of the ground" in str(a["s1_m"].get("note", ""))
                  or "meets the last measured ground" in str(a["s1_m"].get("reason", ""))]
        assert ending, slug
        for a in ending:
            k, g = d.val(a["knots"]), d.val(a["ground_knots"])
            assert k[-1][1] - g[-1][1] <= 1.0 + 1e-6, (slug, k[-1], g[-1])
        assert _of(out["buildings"], "approach_pier")
    for slug in ("betsy_ross_bridge", "girard_point_bridge", "platt_bridge", "university_ave_bridge",
                 "strawberry_mansion_bridge"):
        out, d = _bridge5(slug)
        assert d.kp["deck"].get("smooth_top"), slug


def test_bridges_batch_defining_features():
    """Each batch 5 bridge's defining feature, from its dossier's sources."""
    span_types = lambda d: [sp["type"] for sp in d.kp["spans"]]
    tops = lambda out: [p[2] for t in out["tubes"] if "-truss_top-" in t["id"] for p in t["pts"]]
    # Betsy Ross: the truss top 215 ft above mean high water (the scene's datum)
    out, d = _bridge5("betsy_ross_bridge")
    assert max(tops(out)) == pytest.approx(215 * 0.3048, abs=1.0)
    # Girard Point: double deck along the whole modeled length
    out, d = _bridge5("girard_point_bridge")
    # (the lower deck runs under every main deck box; the approach decks,
    # also "deck" parts, have none)
    dk = d.kp["deck"]
    assert len([b for b in out["buildings"] if "-deck_lower-" in b["id"]]) == \
        max(1, int(round((d.val(dk["s1_m"]) - d.val(dk["s0_m"])) / d.val(dk["step_m"]))))
    # Platt: three truss spans (cantilever through truss) humping over the deck
    out, d = _bridge5("platt_bridge")
    assert span_types(d).count("truss") == 3
    deck_top = max(b["h"] for b in out["buildings"] if "-deck-" in b["id"])
    assert max(tops(out)) - deck_top > 12.0
    # ...with chords and webs at least 1 m thick and a blue paint, so the truss
    # reads over the dark asphalt deck (the pale 2010 tone and thin members
    # vanished in the deck-fix drawing)
    tr = [sp for sp in d.kp["spans"] if sp["type"] == "truss"]
    assert all(2 * d.val(sp["chord_r_m"]) >= 1.6 and 2 * d.val(sp["web_r_m"]) >= 1.0 for sp in tr)
    r, g, b = d.color("steel")
    assert b > r + 40 and b > g
    # University Avenue: a bascule drawn closed, no truss, with its towers
    out, d = _bridge5("university_ave_bridge")
    assert "truss" not in span_types(d) and any("-tower-" in b["id"] for b in out["buildings"])
    # Strawberry Mansion: four deck arches on three ribs each
    out, d = _bridge5("strawberry_mansion_bridge")
    assert span_types(d).count("deck_arch") == 4
    assert len([t for t in out["tubes"] if "-arch_rib-" in t["id"]]) == 12
    # Falls: three 180 ft through-truss spans, chords 30 ft apart
    out, d = _bridge5("falls_bridge")
    trusses = [sp for sp in d.kp["spans"] if sp["type"] == "truss"]
    assert len(trusses) == 3
    assert all(d.val(sp["s1_m"]) - d.val(sp["s0_m"]) == pytest.approx(180 * 0.3048, abs=1.0) for sp in trusses)
    # Connecting Railway: nine stone arches (four west, two over the river, three east)
    out, d = _bridge5("connecting_railroad_bridge")
    sa = [sp for sp in d.kp["spans"] if sp["type"] == "solid_arch"]
    assert sum(len(d.val(sp["arches"])) for sp in sa) == 9
    # ...carrying today's four main tracks and two crossovers along their OSM
    # lines, rails on crosswise ties, inside a stone parapet
    tk = d.kp["deck"]["tracks"]
    assert len(d.val(tk["lines"])) == 6 and d.val(tk["tie_spacing_m"]) > 0
    assert d.kp["deck"].get("parapet") and d.kp["deck"].get("smooth_top")
    assert d.val(tk["bed_width_m"]) > d.val(tk["tie_width_m"])
    # ...plus the 1915 bridge's fifth track as a labeled stylization (a bed
    # alone in its strip drew with cars, Nov. 29)
    assert len(d.val(tk["extra_lines"])) == 1 and tk["extra_lines"].get("estimate")
    assert not tk.get("bed_lines")
    # ...under catenary portals at the LiDAR's five peaks (a rail deck with no
    # overhead structure drew as a highway with cars, Nov. 29)
    assert len(_of(out["tubes"], "catenary_beam")) == 10 and len(_of(out["tubes"], "catenary_pole")) == 10
    assert out["facets"]


def test_bridge_spans_flat_deck_top_with_lane_lines():
    """deck.top_color gives the deck a flat road color instead of the aerial
    (whose photo deck is painted out of the ground under a modeled deck, so
    an aerial top would read river), and deck.lanes draws v18-style lines:
    solid edges and dashes between lanes, just above the deck top."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    lanes = {"count": E(2), "roadway_width_m": E(8.0), "line_width_m": E(0.4), "line_height_m": E(0.1),
             "dash_m": E(3.0), "gap_m": E(9.0), "color": "paint"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "lanes": lanes})
    deck = _of(P.buildings, "deck")
    assert all(b["roof_rgb"] == [74, 74, 78] for b in deck)
    lines = _of(P.buildings, "lane")
    assert lines and all(b["z0"] == pytest.approx(20.0, abs=0.01) and b["h"] == pytest.approx(20.1, abs=0.01)
                         for b in lines)
    ys = sorted({round(np.mean([p[1] for p in b["polys"][0][0]]), 1) for b in lines})
    assert ys == [-3.8, 0.0, 3.8]  # two edges (inset half a line) and the center dashes
    edge = [b for b in lines if abs(np.mean([p[1] for p in b["polys"][0][0]]) + 3.8) < 0.05]
    dash = [b for b in lines if abs(np.mean([p[1] for p in b["polys"][0][0]])) < 0.05]
    assert len(edge) == 30 and len(dash) == 25  # one edge piece per 10 m deck box; a whole dash every 12 m


def test_bridge_spans_smooth_top_lanes_lie_on_the_surface():
    """With smooth_top, lane lines lie on the sloped surface (triangles split
    at the box edges, as the tracks do) instead of each box's flat top: the
    boxes' steps showed in the lines where a deck ran down to grade
    (University Avenue, Strawberry Mansion, Nov. 29)."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    lanes = {"count": E(2), "roadway_width_m": E(8.0), "line_width_m": E(0.4), "line_height_m": E(0.1),
             "dash_m": E(3.0), "gap_m": E(9.0), "color": "paint"}
    P = _bridge([], knots=((0.0, 21.0), (300.0, 6.0)),
                deck_extra={"top_color": "asphalt", "smooth_top": True, "lanes": lanes})
    assert not _of(P.buildings, "lane")
    pts = [p for f in P.facets if f["c"] == [230, 230, 225] for t in f["t"] for p in t]
    assert pts
    # the surface falls linearly from 20 to 5 m; every lane point sits 0.1 m above it
    assert all(p[2] == pytest.approx(20.0 - 15.0 * p[0] / 300.0 + 0.1, abs=0.011) for p in pts)
    ys = sorted({round(p[1], 1) for p in pts})
    assert ys == [-4.0, -3.6, -0.2, 0.2, 3.6, 4.0]


def test_bridge_spans_approaches_are_extra_decks_down_to_grade():
    """kit_params.approaches: extra decks, each along its own path with its
    own knots, ground and width, built like the main deck (smooth top,
    lanes), with piers every pier_spacing_m from the ground up to its
    underside. They carry a bridge's raised approach roads down to grade,
    where the photo road takes over; the decks had stopped in midair
    (Betsy Ross, Girard Point, Platt, Nov. 29)."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    ap = {"path": E([[300.0, 0.0], [300.0, 200.0]]), "s0_m": E(0.0), "s1_m": E(200.0), "width_m": E(8.0),
          "thickness_m": E(1.0), "step_m": E(10.0), "knots": E([[0.0, 21.0], [200.0, 6.0]]),
          "ground_knots": E([[0.0, 1.0], [200.0, 6.0]]), "top_color": "asphalt", "smooth_top": True,
          "pier_spacing_m": E(50.0), "pier_along_m": E(2.0), "pier_across_m": E(6.0), "pier_color": "stone"}
    P = _bridge([], deck_extra={"top_color": "asphalt"})
    main_decks = len(_of(P.buildings, "deck"))
    E2 = dict(ap)
    P2 = lm.Parts("test_bridge")
    d = {"slug": "test_bridge", "kit": "bridge_spans", "dims": {},
         "kit_params": {"path": E([[0.0, 0.0], [300.0, 0.0]]), "datum_navd88_m": E(1.0),
                        "deck": {"s0_m": E(0.0), "s1_m": E(300.0), "width_m": E(10.0), "thickness_m": E(1.0),
                                 "knots": E([[0.0, 21.0], [300.0, 21.0]]), "step_m": E(10.0), "top_color": "asphalt"},
                        "piers": [], "spans": [], "boxes": [], "approaches": [E2]},
         "colors": {"stone": {"rgb": [150, 140, 120]}, "asphalt": {"rgb": [74, 74, 78]}, "paint": {"rgb": [230, 230, 225]}}}
    lm.kit_bridge_spans(lm.Dossier(d), _MeterFrame(), P2)
    P2.finish()
    decks = _of(P2.buildings, "deck")
    assert len(decks) == main_decks + 20
    extra = [b for b in decks if min(p[0] for p in b["polys"][0][0]) > 295.0]   # 8 m wide around x = 300
    assert len(extra) == 20
    # the approach's top runs from 20 m (21 - datum 1) down to 0 m at grade (6 - ground 6)
    tri = [p for f in P2.facets if f["c"] == [74, 74, 78] for t in f["t"] for p in t if p[0] > 295.0]
    assert max(p[2] for p in tri) == pytest.approx(20.0, abs=0.01) and min(p[2] for p in tri) == pytest.approx(0.0, abs=0.01)
    piers = _of(P2.buildings, "approach_pier")
    assert [round(np.mean([p[1] for p in b["polys"][0][0]])) for b in piers] == [50, 100, 150]
    assert all(b.get("z0", 0.0) == 0.0 for b in piers)


def test_bridge_deck_plan_covers_approach_decks_until_grade():
    """The paint-out takes the approach decks' photo too, down to where the
    deck is within BRIDGE_PAINT_MIN_H_M of the ground: from there the photo
    road is at its true height and the model meets it."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    ap = {"path": E([[300.0, 0.0], [300.0, 200.0]]), "s0_m": E(0.0), "s1_m": E(200.0), "width_m": E(8.0),
          "thickness_m": E(1.0), "step_m": E(10.0), "knots": E([[0.0, 21.0], [200.0, 6.0]]),
          "ground_knots": E([[0.0, 1.0], [200.0, 6.0]]), "top_color": "asphalt", "smooth_top": True}
    d = {"slug": "test_bridge", "kit": "bridge_spans", "dims": {},
         "kit_params": {"path": E([[0.0, 0.0], [300.0, 0.0]]), "datum_navd88_m": E(1.0),
                        "deck": {"s0_m": E(0.0), "s1_m": E(300.0), "width_m": E(10.0), "thickness_m": E(1.0),
                                 "knots": E([[0.0, 21.0], [300.0, 21.0]]), "step_m": E(10.0), "top_color": "asphalt"},
                        "piers": [], "spans": [], "boxes": [], "approaches": [ap]},
         "colors": {"asphalt": {"rgb": [74, 74, 78]}}}
    P = lm.Parts("test_bridge")
    lm.kit_bridge_spans(lm.Dossier(d), _MeterFrame(), P)
    P.finish()
    res = {"test_bridge": {"buildings": P.buildings, "dossier": type("D", (), {"kit": "bridge_spans"})()}}
    plan = lm.bridge_deck_plan(res, margin_m=1.0, relief=0.0)
    assert plan.contains(Point(300, 100))          # top 10 m up
    assert not plan.contains(Point(300, 195))      # the last box, about 0.4 m up: at grade


def test_bridge_spans_tracks_draw_rails_on_tie_beds():
    """deck.tracks draws railway tracks on a flat deck top: per track a tie
    bed and two rails (gauge apart), centered on the deck, in pieces of at
    most 2 m, raised just above the deck top."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"count": E(3), "spacing_m": E(4.0), "gauge_m": E(1.5), "rail_width_m": E(0.3),
              "rail_height_m": E(0.12), "tie_width_m": E(2.6), "tie_height_m": E(0.06),
              "color": "steel", "tie_color": "shade"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "tracks": tracks})
    beds, rails = _of(P.buildings, "track_bed"), _of(P.buildings, "rail")
    cy = lambda b: round(float(np.mean([p[1] for p in b["polys"][0][0]])), 2)
    assert sorted({cy(b) for b in beds}) == [-4.0, 0.0, 4.0]
    assert sorted({cy(b) for b in rails}) == [-4.75, -3.25, -0.75, 0.75, 3.25, 4.75]
    assert len(beds) == 3 * 150 and len(rails) == 6 * 150  # 2 m pieces along each track
    assert all(b["z0"] == pytest.approx(20.0, abs=0.01) and b["h"] == pytest.approx(20.06, abs=0.01) for b in beds)
    assert all(b["z0"] == pytest.approx(20.0, abs=0.01) and b["h"] == pytest.approx(20.12, abs=0.01) for b in rails)
    assert all(b["roof_rgb"] == [120, 140, 130] for b in rails) and all(b["roof_rgb"] == [60, 60, 60] for b in beds)


def test_bridge_spans_tracks_crosswise_ties():
    """With tie_spacing_m, ties are crosswise slats (tie_width_m across,
    tie_along_m along) every tie_spacing_m, under the rails: the ladder a
    railway reads as from above. Long lines along a gray deck alone drew as
    a highway's lane lines (Nov. 29)."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"count": E(2), "spacing_m": E(4.0), "gauge_m": E(1.5), "rail_width_m": E(0.3),
              "rail_height_m": E(0.12), "tie_width_m": E(2.6), "tie_height_m": E(0.06),
              "tie_along_m": E(0.5), "tie_spacing_m": E(1.5), "color": "steel", "tie_color": "shade"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "tracks": tracks})
    ties = _of(P.buildings, "track_tie")
    assert not _of(P.buildings, "track_bed")
    assert len(ties) == 2 * 200  # 300 m / 1.5 m per track
    xs = lambda b: [p[0] for p in b["polys"][0][0]]
    ys = lambda b: [p[1] for p in b["polys"][0][0]]
    assert all(max(xs(b)) - min(xs(b)) == pytest.approx(0.5, abs=0.01) for b in ties)
    assert all(max(ys(b)) - min(ys(b)) == pytest.approx(2.6, abs=0.01) for b in ties)
    assert all(b["h"] == pytest.approx(20.06, abs=0.01) for b in ties)
    assert len(_of(P.buildings, "rail")) == 4 * 150


def test_bridge_spans_tracks_follow_their_own_lines():
    """tracks.lines: each track (or crossover) drawn along its own lon/lat
    polyline (OSM centerlines), clipped to the deck, so the rails meet the
    photo's tracks past the deck's ends instead of jogging (Nov. 29); ties
    lie across each line's own direction."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    straight = [[-20.0, 2.0], [320.0, 2.0]]          # runs past both deck ends: clipped
    cross = [[100.0, -4.0], [108.0, 4.0]]             # a 45-degree crossover
    tracks = {"lines": E([straight, cross]), "gauge_m": E(1.5), "rail_width_m": E(0.3),
              "rail_height_m": E(0.12), "tie_width_m": E(2.6), "tie_height_m": E(0.06),
              "tie_along_m": E(0.5), "tie_spacing_m": E(2.0), "color": "steel", "tie_color": "shade"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "tracks": tracks})
    rails, ties = _of(P.buildings, "rail"), _of(P.buildings, "track_tie")
    cxy = lambda b: np.mean(np.array(b["polys"][0][0], float), axis=0)
    main = [b for b in rails if abs(cxy(b)[1] - 2.0) > 0.5 and cxy(b)[0] > 150]
    assert sorted({round(float(cxy(b)[1]), 2) for b in main}) == [1.25, 2.75]
    assert min(cxy(b)[0] for b in rails) >= 0.0 and max(cxy(b)[0] for b in rails) <= 300.0
    assert len([t for t in ties if abs(cxy(t)[1] - 2.0) < 0.01]) == 150   # 300 m / 2 m on the straight track
    # the crossover's ties are turned 45 degrees with its line
    xt = [t for t in ties if 101 < cxy(t)[0] < 107 and abs(cxy(t)[1] - 2.0) > 0.5]
    assert xt
    q = np.array(xt[0]["polys"][0][0], float)
    edges = [q[(i + 1) % 4] - q[i] for i in range(4)]
    long_edge = max(edges, key=np.linalg.norm)
    assert abs(abs(np.degrees(np.arctan2(long_edge[1], long_edge[0]))) - 135.0) < 1.0 or \
        abs(abs(np.degrees(np.arctan2(long_edge[1], long_edge[0]))) - 45.0) < 1.0


def test_bridge_spans_deck_parapet():
    """deck.parapet: a low wall along each deck edge, on every deck box."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    P = _bridge([], deck_extra={"top_color": "asphalt",
                                "parapet": {"width_m": E(0.6), "height_m": E(0.9), "color": "stone"}})
    par = _of(P.buildings, "parapet")
    assert len(par) == 2 * 30
    ys = sorted({round(float(np.mean([p[1] for p in b["polys"][0][0]])), 2) for b in par})
    assert ys == [-4.7, 4.7]
    assert all(b["z0"] == pytest.approx(20.0, abs=0.01) and b["h"] == pytest.approx(20.9, abs=0.01) for b in par)
    assert all(b["roof_rgb"] == [150, 140, 120] for b in par)


def test_bridge_spans_smooth_top_has_no_steps():
    """deck.smooth_top: over sloping ground (heights count from it) a level
    deck steps from box to box, and each step's face drew as a seam across
    the deck (Nov. 29). With smooth_top the top is one continuous surface of
    triangles at the knots' height, the boxes stop under it, and the beds,
    ties, rails and parapet lie on it as triangles too."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"lines": E([[[-10.0, 0.0], [310.0, 0.0]]]), "gauge_m": E(1.5), "rail_width_m": E(0.3),
              "rail_height_m": E(0.09), "tie_width_m": E(2.6), "tie_height_m": E(0.06),
              "tie_along_m": E(0.5), "tie_spacing_m": E(2.0), "bed_width_m": E(3.6), "bed_height_m": E(0.03),
              "bed_color": "stone", "color": "steel", "tie_color": "shade"}
    par = {"width_m": E(0.6), "height_m": E(0.9), "color": "stone"}
    # ground falls from 15 m to the datum (1 m): the deck (21 m NAVD88) rises 6 -> 20 m in the scene
    P = _bridge([], ground=((0.0, 15.0), (300.0, 1.0)),
                deck_extra={"top_color": "asphalt", "smooth_top": True, "tracks": tracks, "parapet": par})
    top = lambda x: 21.0 - (15.0 - 14.0 * x / 300.0)
    deck = _of(P.buildings, "deck")
    assert len(deck) == 30
    for b in deck:
        xs = [p[0] for p in b["polys"][0][0]]
        assert b["h"] <= min(top(min(xs)), top(max(xs))) + 0.01      # each box stops under the surface
    surf = [t for f in P.facets if f["c"] == [74, 74, 78] for t in f["t"]]
    assert surf and all(p[2] == pytest.approx(top(p[0]), abs=0.02) for t in surf for p in t)
    xs = sorted({round(p[0], 2) for t in surf for p in t})
    assert xs[0] == pytest.approx(0.0) and xs[-1] == pytest.approx(300.0)
    # the thin parts are triangles, not boxes (no step faces), at their offsets above the surface
    assert not any(_of(P.buildings, k) for k in ("rail", "track_tie", "track_bed", "parapet"))
    col = lambda c: [p for f in P.facets if f["c"] == c for t in f["t"] for p in t]
    rails = col([120, 140, 130])
    assert rails and all(p[2] == pytest.approx(top(p[0]) + 0.09, abs=0.03) for p in rails)
    beds = [p for p in col([150, 140, 120]) if abs(p[1]) < 2.0]
    assert beds and all(p[2] == pytest.approx(top(p[0]) + 0.03, abs=0.03) for p in beds)
    assert {round(abs(p[1]), 2) for p in beds} == {1.8}
    ptop = [p for p in col([150, 140, 120]) if abs(p[1]) > 4.0 and p[2] > top(p[0]) + 0.5]
    assert ptop and all(p[2] == pytest.approx(top(p[0]) + 0.9, abs=0.03) for p in ptop)
    # every triangle winds counterclockwise seen from above, or stands vertical
    for f in P.facets:
        for t in f["t"]:
            (x0, y0, _), (x1, y1, _), (x2, y2, _) = t
            assert (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) >= -1e-6


def test_bridge_spans_smooth_top_thin_parts_stay_on_the_surface_at_a_bend():
    """Where the ground knots bend inside a deck box, the surface is straight
    between the box's edges; the track beds and rails sample that same
    surface, split at the edges, so they never dip under it (the surface
    showed through the beds as light breaks across every track, Nov. 29)."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"lines": E([[[-10.0, 1.0], [310.0, 1.0]]]), "gauge_m": E(1.5), "rail_width_m": E(0.3),
              "rail_height_m": E(0.09), "tie_width_m": E(2.6), "tie_height_m": E(0.06),
              "tie_along_m": E(0.5), "tie_spacing_m": E(1.7), "bed_width_m": E(3.6), "bed_height_m": E(0.03),
              "bed_color": "stone", "color": "steel", "tie_color": "shade"}
    # a sharp bend at 103 and 107 m, inside the 100-110 m deck box
    P = _bridge([], ground=((0.0, 15.0), (103.0, 15.0), (107.0, 1.0), (300.0, 1.0)),
                deck_extra={"top_color": "asphalt", "smooth_top": True, "tracks": tracks})
    surf_pts = sorted({(round(p[0], 3), p[2]) for f in P.facets if f["c"] == [74, 74, 78] for t in f["t"] for p in t})
    xs, zs = np.array([a for a, _ in surf_pts]), np.array([b for _, b in surf_pts])
    for c, dz in (([150, 140, 120], 0.03), ([120, 140, 130], 0.09), ([60, 60, 60], 0.06)):
        pts = [p for f in P.facets if f["c"] == c for t in f["t"] for p in t]
        assert pts
        assert all(p[2] == pytest.approx(np.interp(p[0], xs, zs) + dz, abs=0.011) for p in pts), c


def test_bridge_spans_bed_lines_are_beds_without_rails():
    """tracks.bed_lines: a ballast bed with no rails or ties (a removed
    track's bed), so no strip of bare deck between tracks is wide enough to
    draw as a road lane: the Connecting Railway's empty fifth-track strip
    drew with a line of cars (Nov. 29)."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"lines": E([[[-10.0, -2.0], [310.0, -2.0]]]), "bed_lines": E([[[-10.0, 2.0], [310.0, 2.0]]]),
              "gauge_m": E(1.5), "rail_width_m": E(0.3), "rail_height_m": E(0.09), "tie_width_m": E(2.6),
              "tie_height_m": E(0.06), "tie_along_m": E(0.5), "tie_spacing_m": E(2.0), "bed_width_m": E(3.6),
              "bed_height_m": E(0.03), "bed_color": "stone", "color": "steel", "tie_color": "shade"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "smooth_top": True, "tracks": tracks})
    col = lambda c: [p for f in P.facets if f["c"] == c for t in f["t"] for p in t]
    beds = col([150, 140, 120])
    assert {round(p[1], 2) for p in beds} == {-3.8, -0.2, 0.2, 3.8}   # two beds, 3.6 m wide
    assert all(p[1] < 0 for p in col([120, 140, 130]))                 # rails only on the real track
    assert all(p[1] < 0 for p in col([60, 60, 60]))                    # ties too
    assert min(p[0] for p in beds) == pytest.approx(0.0) and max(p[0] for p in beds) == pytest.approx(300.0)


def test_bridge_spans_extra_lines_are_full_tracks():
    """tracks.extra_lines: stylized tracks (an estimate, kept apart from the
    sourced lines) drawn with rails and ties like the real ones. A bed alone
    in the Connecting Railway's fifth-track strip still drew with cars and a
    lane line (Nov. 29); only rails and ties read as railroad."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    tracks = {"lines": E([[[-10.0, -2.0], [310.0, -2.0]]]), "extra_lines": E([[[-10.0, 2.0], [310.0, 2.0]]]),
              "gauge_m": E(1.5), "rail_width_m": E(0.3), "rail_height_m": E(0.09), "tie_width_m": E(2.6),
              "tie_height_m": E(0.06), "tie_along_m": E(0.5), "tie_spacing_m": E(2.0), "bed_width_m": E(3.6),
              "bed_height_m": E(0.03), "bed_color": "stone", "color": "steel", "tie_color": "shade"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "smooth_top": True, "tracks": tracks})
    col = lambda c: [p for f in P.facets if f["c"] == c for t in f["t"] for p in t]
    rails, ties = col([120, 140, 130]), col([60, 60, 60])
    assert any(p[1] < 0 for p in rails) and any(p[1] > 0 for p in rails)   # rails on both tracks
    assert any(p[1] < 0 for p in ties) and any(p[1] > 0 for p in ties)     # ties on both
    assert {round(p[1], 2) for p in col([150, 140, 120])} == {-3.8, -0.2, 0.2, 3.8}


def test_bridge_deck_plan_covers_flat_topped_decks_only():
    """landmarks3d.bridge_deck_plan: where 05_build_scene paints the photo
    deck out of the ground: flat-topped deck boxes (upper and lower), grown
    by the margin; aerial-topped decks keep their photo."""
    flat = {"buildings": [{"id": "lm-a-deck-0", "polys": [[[[0, 0], [10, 0], [10, 4], [0, 4]]]], "h": 5, "roof_rgb": [1, 1, 1]},
                          {"id": "lm-a-deck_lower-1", "polys": [[[[20, 0], [30, 0], [30, 4], [20, 4]]]], "h": 5,
                           "roof_rgb": [1, 1, 1]},
                          {"id": "lm-a-pier-2", "polys": [[[[40, 0], [42, 0], [42, 4], [40, 4]]]], "h": 5, "roof_rgb": [1, 1, 1]}],
            "dossier": type("D", (), {"kit": "bridge_spans"})()}
    aerial = {"buildings": [{"id": "lm-b-deck-0", "polys": [[[[100, 0], [110, 0], [110, 4], [100, 4]]]], "h": 5}],
              "dossier": type("D", (), {"kit": "bridge_spans"})()}
    plan = lm.bridge_deck_plan({"a": flat, "b": aerial}, margin_m=1.0, relief=0.0)
    assert plan.contains(Polygon([(1, 1), (9, 1), (9, 3)])) and plan.contains(Polygon([(21, 1), (29, 1), (29, 3)]))
    assert plan.area == pytest.approx(2 * 12 * 6, rel=0.05)  # the two decks, grown 1 m; no pier
    assert lm.bridge_deck_plan({"b": aerial}).is_empty


def test_bridge_spans_divided_road_has_a_solid_median_line():
    """lanes.median: a divided road (Betsy Ross: six lanes split by a concrete
    barrier) draws its center line solid, one piece per deck box."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    lanes = {"count": E(4), "roadway_width_m": E(16.0), "line_width_m": E(0.4), "line_height_m": E(0.1),
             "dash_m": E(3.0), "gap_m": E(9.0), "color": "paint", "median": True}
    P = _bridge([], deck_extra={"top_color": "asphalt", "lanes": lanes})
    mid = [b for b in _of(P.buildings, "lane") if abs(np.mean([p[1] for p in b["polys"][0][0]])) < 0.05]
    assert len(mid) == 30 and all(abs(b["polys"][0][0][1][0] - b["polys"][0][0][0][0]) == pytest.approx(10.0) for b in mid)


def test_bridge_deck_plan_grows_with_deck_height():
    """The aerial isn't a true orthophoto: a deck 40 m up leans several meters
    off its place in the photo (relief displacement), and a 5 m margin left
    Platt's photo railing on the water. Each deck box grows by the larger of
    the margin and relief x its height."""
    box = lambda i, x, h: {"id": f"lm-a-deck-{i}", "polys": [[[[x, 0], [x + 10, 0], [x + 10, 4], [x, 4]]]], "h": h,
                           "roof_rgb": [1, 1, 1]}
    res = {"a": {"buildings": [box(0, 0, 4.0), box(1, 100, 40.0)], "dossier": type("D", (), {"kit": "bridge_spans"})()}}
    plan = lm.bridge_deck_plan(res, margin_m=5.0, relief=0.25)
    assert plan.contains(Point(5, 2 + 4.9)) and not plan.contains(Point(5, 2 + 7.5))      # low deck: 5 m
    assert plan.contains(Point(105, 2 + 11.9)) and not plan.contains(Point(105, 2 + 12.5))  # 40 m deck: 10 m


def test_bridge_spans_catenary_portals_span_the_deck():
    """deck.catenary: portal structures every spacing_m, a pole at each deck
    edge (inset_m in) height_m tall, and a cross beam over all the tracks at
    each of beam_heights_m above the deck top. A rail deck with no overhead structure drew as a highway
    with cars (Connecting Railway, Nov. 29); crosswise portals are something
    a road doesn't have."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    cat = {"spacing_m": E(60.0), "height_m": E(8.0), "beam_heights_m": E([5.0, 8.0]), "inset_m": E(0.5),
           "pole_r_m": E(0.3), "beam_r_m": E(0.25), "color": "steel"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "catenary": cat})
    poles, beams = _of(P.tubes, "catenary_pole"), _of(P.tubes, "catenary_beam")
    assert len(poles) == 10 and len(beams) == 10
    xs = sorted({round(t["pts"][0][0], 1) for t in beams})
    assert xs == [30.0, 90.0, 150.0, 210.0, 270.0]
    assert all(t["pts"][0][2] == pytest.approx(20.0) and t["pts"][1][2] == pytest.approx(28.0) for t in poles)
    assert {round(abs(t["pts"][0][1]), 2) for t in poles} == {4.5}
    assert all(abs(t["pts"][0][1] - t["pts"][1][1]) == pytest.approx(9.0) for t in beams)
    assert sorted({round(t["pts"][0][2], 1) for t in beams}) == [25.0, 28.0]   # beams at 5 and 8 m


def test_bridge_spans_catenary_at_measured_positions():
    """deck.catenary.s_m: portals at given positions along the path (the
    Connecting Railway's, read off the LiDAR) instead of every spacing_m;
    positions off the deck are skipped."""
    E = lambda v: {"value": v, "estimate": True, "reason": "synthetic test value"}
    cat = {"s_m": E([13.0, 109.0, 299.0, 320.0]), "height_m": E(8.0), "inset_m": E(0.5), "pole_r_m": E(0.3),
           "beam_r_m": E(0.25), "color": "steel"}
    P = _bridge([], deck_extra={"top_color": "asphalt", "catenary": cat})
    xs = sorted(round(t["pts"][0][0], 1) for t in _of(P.tubes, "catenary_beam"))
    assert xs == [13.0, 109.0, 299.0]


def test_bridge_deck_core_is_the_painted_decks_without_margin():
    """landmarks3d.bridge_deck_core: the same deck boxes bridge_deck_plan
    paints out, ungrown: inside it the photo is deck; between it and the
    plan, dark photo pixels are the bridge's shadow (bridges.photo_shadow)."""
    box = lambda i, x, h: {"id": f"lm-a-deck-{i}", "polys": [[[[x, 0], [x + 10, 0], [x + 10, 4], [x, 4]]]], "h": h,
                           "roof_rgb": [1, 1, 1]}
    res = {"a": {"buildings": [box(0, 0, 1.5), box(1, 20, 6.0)], "dossier": type("D", (), {"kit": "bridge_spans"})()}}
    core = lm.bridge_deck_core(res)
    assert core.contains(Point(25, 2)) and not core.contains(Point(25, 5)) and not core.contains(Point(5, 2))
    assert lm.bridge_deck_plan(res, margin_m=5.0).contains(Point(25, 5))


def test_bridge_deck_plan_skips_decks_at_grade():
    """A deck box less than BRIDGE_PAINT_MIN_H_M above its ground sits on its
    own photo: nothing to paint out, and painting it out (plus the margin)
    smeared the photo's tracks for 5 m past the Connecting Railway's ends, so
    the bridge didn't meet them (Nov. 29)."""
    box = lambda i, x, h: {"id": f"lm-a-deck-{i}", "polys": [[[[x, 0], [x + 10, 0], [x + 10, 4], [x, 4]]]], "h": h,
                           "roof_rgb": [1, 1, 1]}
    res = {"a": {"buildings": [box(0, 0, 1.5), box(1, 10, 2.9), box(2, 20, 6.0)],
                 "dossier": type("D", (), {"kit": "bridge_spans"})()}}
    plan = lm.bridge_deck_plan(res, margin_m=5.0, relief=0.25)
    assert lm.BRIDGE_PAINT_MIN_H_M == pytest.approx(3.0)
    assert not plan.contains(Point(5, 2)) and not plan.contains(Point(15, 2 + 3.0))
    assert plan.contains(Point(25, 2)) and plan.contains(Point(17, 2))  # the raised box's margin reaches back over its neighbor


def test_landmark_zones_follow_bent_facets_not_their_hull(monkeypatch):
    # Nov. 30: Betsy Ross's smooth-topped approach decks bend away from the
    # main deck, and one convex hull of every facet point covered the river
    # between them, so the water repaint left the drawing's tan mud there.
    # Two flat strips in an L: the zone must cover each strip, not the corner.
    from pixelphilly.projection import IsoCamera

    def strip(x0, y0, x1, y1, z=20.0):
        a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
        return {"t": [[a, b, c], [a, c, d]], "c": [90, 90, 90]}

    facets = [strip(0, 0, 200, 10), strip(190, 0, 200, 200)]
    monkeypatch.setattr(lm, "active_slugs", lambda cfg: ["l_bridge"])
    monkeypatch.setattr(lm, "built_for", lambda cfg, frame: {
        "l_bridge": {"buildings": [], "tubes": [], "facets": facets}})
    cam = IsoCamera(view_bearing_deg=0, elevation_deg=45, meters_per_pixel=1.0)
    solid, _ = lm.landmark_zones({"name": "t"}, None, cam, 0.0, 0.0)

    def at(e, n, z=20.0):
        x, y = cam.world_to_screen(np.array([e]), np.array([n]), z)
        return Point(float(x[0]), float(y[0]))

    assert solid.contains(at(100, 5)) and solid.contains(at(195, 100))
    assert not solid.contains(at(150, 60)), "inside the L's hull, off both strips"
