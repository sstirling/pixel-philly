"""The shared classical parts in pixelphilly.landmark_parts (Phase 3)."""

import math

import numpy as np
import pytest
from shapely.geometry import Polygon

from pixelphilly import landmark_parts as lp


def _plan(b):
    return Polygon(b["polys"][0][0])


def test_colonnade_spaces_columns_end_to_end_and_pushes_them_out():
    P = lp.Parts("t")
    cs = lp.colonnade(P, (0, 0), (20, 0), 5, 1.0, 1.0, 9.0, [200, 200, 200], offset=2.0)
    assert len(P.buildings) == 5 and len(cs) == 5
    xs = sorted(c[0] for c in cs)
    assert xs[0] == pytest.approx(0.5) and xs[-1] == pytest.approx(19.5)
    assert np.allclose(np.diff(xs), 4.75)
    # to the right of a -> b (east-going edge): south, y = -2
    assert all(c[1] == pytest.approx(-2.0) for c in cs)
    assert all(b["z0"] == 1.0 and b["h"] == 9.0 for b in P.buildings)


def test_arc_colonnade_sits_on_its_circle():
    P = lp.Parts("t")
    cs = lp.arc_colonnade(P, (10, 10), 5.0, 0, 180, 7, 0.8, 0, 8, [1, 2, 3])
    assert len(cs) == 7
    assert all(math.hypot(c[0] - 10, c[1] - 10) == pytest.approx(5.0) for c in cs)
    assert cs[0][1] == pytest.approx(15.0) and cs[-1][1] == pytest.approx(5.0)  # north, then south


def test_pediment_rises_by_its_slope_with_a_tympanum_in_front():
    P = lp.Parts("t")
    apex = lp.pediment(P, (0, 0), (10, 0), (0, 8), 12.0, 0.3, [9, 9, 9], [5, 5, 5])
    assert apex == pytest.approx(13.5)
    tym = [f for f in P.facets if f["c"] == [5, 5, 5]]
    assert len(tym) == 1 and max(p[2] for p in tym[0]["t"][0]) == pytest.approx(13.5)
    assert all(p[1] == pytest.approx(0.0) for p in tym[0]["t"][0])  # on the front edge


def test_cornice_slab_projects_by_its_depth_as_a_ring():
    P = lp.Parts("t")
    ring = [(0, 0), (10, 0), (10, 6), (0, 6)]
    lp.cornice_slab(P, ring, 20.0, 0.8, 1.0, [7, 7, 7])
    b = P.buildings[0]
    g = _plan(b)
    assert g.bounds == pytest.approx((-0.8, -0.8, 10.8, 6.8))
    assert len(b["polys"][0]) == 2, "a ring: the slab has the wall's outline as its hole"
    assert b["z0"] == 19.0 and b["h"] == 20.0


def test_paint_facade_paints_window_rows_only_on_camera_walls():
    P = lp.Parts("t")
    ring = [(0, 0), (30, 0), (30, 30), (0, 30)]  # ccw; south and west walls face the camera
    spec = {"bay": 5.0, "window": [10, 10, 10], "rows": [[2.0, 5.0, "rect", 1.5], [8.0, 11.0, "arch", 1.5]],
            "bands": [[0.0, 1.0, [50, 50, 50]]], "surround": [0.3, [240, 240, 240]], "pilasters": [0.8, [230, 230, 230]],
            "shadow": [90, 90, 90]}
    assert lp.paint_facade(P, ring, 0.0, 14.0, spec) == 2
    P.finish()
    win = [t for f in P.facets if f["c"] == [10, 10, 10] for t in f["t"]]
    zs = [p[2] for t in win for p in t]
    assert min(zs) == pytest.approx(2.0) and max(zs) == pytest.approx(11.0)
    # 6 bays per wall, 2 rows, 2 walls; every window on the south (y=0) or west (x=0) wall
    for t in win:
        m = np.mean(np.asarray(t), axis=0)
        assert m[1] < 0.2 or m[0] < 0.2


def test_tholos_stacks_drum_columns_cornice_and_dome():
    P = lp.Parts("t")
    top = lp.tholos(P, (0, 0), 20.0, 7.0, 2.0, 4.5, 6, 0.5, 6.0, 6.0, 1.0, 2.0, [200, 200, 200], [120, 120, 120])
    assert top == pytest.approx(31.0)
    cols = [b for b in P.buildings if "-lantern-" in b["id"]]
    assert len(cols) == 6 and all(b["z0"] == 22.0 and b["h"] == 28.0 for b in cols)
    assert max(p[2] for f in P.facets for t in f["t"] for p in t) == pytest.approx(31.0)


# --- build_parts: a dossier's parts list (pixelphilly.landmarks3d) ---

def _rec(v, unit="m"):
    return {"value": v, "unit": unit, "estimate": True, "reason": "A synthetic test value."}


def _temple(**over):
    from pixelphilly import landmarks3d as lm
    lon, lat = -75.15, 39.95
    dx, dy = 40 / (111320 * math.cos(math.radians(lat))), 25 / 110540  # a 40 m x 25 m block
    d = {"slug": "test_temple", "kit": "colonnade_portico", "dims": {},
         "footprint": {"polygon": [[lon, lat], [lon + dx, lat], [lon + dx, lat + dy], [lon, lat + dy], [lon, lat]]},
         "colors": {k: {"rgb": c} for k, c in {"marble": [200, 200, 205], "roof": [90, 90, 95], "tymp": [150, 150, 155],
                                                "glass": [30, 30, 40], "slate": [60, 70, 80],
                                                "shade": [120, 120, 125], "cap": [70, 60, 50]}.items()},
         "kit_params": {"parts": [
             {"type": "block", "outline": "footprint", "eave_m": _rec(14.0), "wall_color": "marble",
              "roof": {"form": "gable", "ridge_m": _rec(18.0), "axis": "long", "color": "roof", "gable_color": "tymp"},
              "cornice": {"depth_m": _rec(0.8), "thick_m": _rec(1.0), "color": "marble"},
              "facade": {"bay_m": _rec(4.0), "window_color": "glass",
                         "rows": [{"t0_m": _rec(2.0), "t1_m": _rec(5.0), "width_m": _rec(1.5)}]}},
             {"type": "portico", "block": 0, "face_deg": _rec(180.0, "degrees"), "width_m": _rec(20.0), "depth_m": _rec(4.0),
              "columns": _rec(6, "count"), "column_d_m": _rec(1.2), "z0_m": _rec(1.0), "column_top_m": _rec(11.0),
              "entablature_m": _rec(2.0), "pediment_slope": _rec(0.25, "rise per run"), "color": "marble",
              "roof_color": "roof", "tympanum_color": "tymp"},
             {"type": "dome", "center": _rec([lon + dx / 2, lat + dy / 2], "lon, lat"), "z0_m": _rec(18.0),
              "base_d_m": _rec(10.0), "top_d_m": _rec(2.0), "height_m": _rec(6.0), "drum_m": _rec(3.0), "color": "roof"},
         ]}}
    d["kit_params"]["parts"][0]["roof"].update(over.get("roof", {}))
    d["kit_params"]["parts"] += over.get("extra", [])
    frame = __import__("pixelphilly.projection", fromlist=["LocalFrame"]).LocalFrame((lon - 0.01, lat - 0.01, lon + 0.01, lat + 0.01))
    P = lm.Parts("test_temple")
    lm.build_parts(lm.Dossier(d), frame, P)
    P.finish()
    return d, P


def test_parts_build_a_temple_block_portico_and_dome():
    d, P = _temple()
    ids = [b["id"] for b in P.buildings]
    assert sum("-block-" in i for i in ids) == 1 and sum("-cornice-" in i for i in ids) == 1
    cols = [b for b in P.buildings if "-column-" in b["id"]]
    assert len(cols) == 6 and all(b["z0"] == 1.0 and b["h"] == 11.0 for b in cols)
    # the portico stands south of the block (face 180), out to its depth
    block = _plan([b for b in P.buildings if "-block-" in b["id"]][0])
    ymin = block.bounds[1]
    assert all(_plan(b).centroid.y < ymin and _plan(b).centroid.y > ymin - 4.5 for b in cols)
    # pediment apex: entablature top (13) + 0.25 x 10 m half width
    assert max(p[2] for f in P.facets if f["c"] == [150, 150, 155] for t in f["t"] for p in t) == pytest.approx(18.0, abs=0.01)
    # the dome tops out at z0 + drum + height
    assert max(p[2] for f in P.facets if f["c"] == [90, 90, 95] for t in f["t"] for p in t) == pytest.approx(27.0, abs=0.01)
    # windows only on the camera-facing (south, west) walls
    assert [f for f in P.facets if f["c"] == [30, 30, 40]]


def test_parts_peristyle_rings_the_block():
    d, P = _temple(extra=[{"type": "peristyle", "block": 0, "offset_m": _rec(4.0), "columns_end": _rec(8, "count"),
                           "columns_side": _rec(11, "count"), "column_d_m": _rec(1.6), "z0_m": _rec(2.0),
                           "column_top_m": _rec(12.0), "entablature_m": _rec(2.0), "color": "marble"}])
    cols = [b for b in P.buildings if "-column-" in b["id"]]
    assert len(cols) == 6 + 2 * (8 - 1) + 2 * (11 - 1), "corner columns are shared by two sides"
    ent = [b for b in P.buildings if "-entablature-" in b["id"]]
    assert any(len(b["polys"][0]) == 2 and b["h"] == 14.0 for b in ent), "a ring over the peristyle"


# --- Roofs (Phase 3 fixes, Nov. 28) ---

def _normal(t):
    a, b, c = (np.asarray(p, float) for p in t)
    n = np.cross(b - a, c - a)
    return n / np.linalg.norm(n)


def test_hip_rect_is_four_planes_at_one_pitch_with_the_ridge_inset_half_the_width():
    r4 = lp.rect((0, 0), (1, 0), 20.0, 6.0)  # 40 x 12 m
    tris = lp.hip_rect(r4, 10.0, 13.0)
    assert all(_normal(t)[2] > 0 for t in tris)
    normals = {tuple(np.round(_normal(t), 3)) for t in tris}
    assert len(normals) == 4, "two long faces and two hipped ends"
    assert len({round(n[2], 3) for n in normals}) == 1, "one pitch all around"
    ridge = [p for t in tris for p in t if p[2] == pytest.approx(13.0)]
    assert min(p[0] for p in ridge) == pytest.approx(-14.0) and max(p[0] for p in ridge) == pytest.approx(14.0)
    # a square gives a pyramid, with no zero-area triangles
    sq = lp.hip_rect(lp.rect((0, 0), (1, 0), 5.0, 5.0), 0.0, 4.0)
    assert len(sq) == 4 and all(lp._area(t) > 1e-6 for t in sq)


def test_paint_roof_lines_the_camera_slope_and_the_camera_gable_end():
    P = lp.Parts("t")
    r4 = lp.rect((0, 0), (1, 0), 20.0, 10.0)  # ridge east-west; south slope and west end face the camera
    lp.paint_roof(P, r4, 20.0, 23.0, "gable", {"ridge": [1.0, [1, 1, 1]], "eave": [1.0, [2, 2, 2]],
                                                 "rake": [1.0, [3, 3, 3]]})
    P.finish()
    by = {tuple(f["c"]): [p for t in f["t"] for p in t] for f in P.facets}
    # at 45 degrees up the camera sees both slopes of a low roof
    assert max(p[2] for p in by[(1, 1, 1)]) == pytest.approx(23.0, abs=0.05)
    assert min(p[2] for p in by[(1, 1, 1)]) == pytest.approx(22.7, abs=0.05), "a 1 m band down the slope"
    assert min(p[1] for p in by[(2, 2, 2)]) == pytest.approx(-10.0, abs=0.1) and min(p[2] for p in by[(2, 2, 2)]) == pytest.approx(20.0, abs=0.05)
    rake = by[(3, 3, 3)]
    assert all(p[0] == pytest.approx(-20.0, abs=0.1) for p in rake), "only the west (camera) gable end"
    assert max(p[2] for p in rake) == pytest.approx(23.0, abs=0.05) and min(p[2] for p in rake) == pytest.approx(20.0, abs=0.05)


def test_parts_gable_roof_paint_from_the_dossier():
    d, P = _temple(roof={"paint": {"ridge": {"w_m": _rec(1.0), "color": "cap"},
                                   "rake": {"w_m": _rec(0.8), "color": "shade"}}})
    cap = [p for f in P.facets if f["c"] == [70, 60, 50] for t in f["t"] for p in t]
    shade = [p for f in P.facets if f["c"] == [120, 120, 125] for t in f["t"] for p in t]
    assert cap and max(p[2] for p in cap) == pytest.approx(18.0, abs=0.05)
    assert shade and min(p[2] for p in shade) == pytest.approx(14.0, abs=0.05)


def test_parts_roof_only_part_and_cone():
    lon, lat = -75.15, 39.95
    dx = 40 / (111320 * math.cos(math.radians(lat)))
    d, P = _temple(extra=[
        {"type": "roof", "outline": "footprint", "eave_m": _rec(14.0),
         "roof": {"form": "hip_rect", "ridge_m": _rec(20.0), "color": "slate"}},
        {"type": "cone", "center": _rec([lon + dx, lat], "lon, lat"), "z0_m": _rec(14.0), "base_d_m": _rec(10.0),
         "top_d_m": _rec(4.0), "top_m": _rec(17.0), "color": "cap"}])
    assert sum("-block-" in b["id"] for b in P.buildings) == 1, "a roof part adds no walls"
    slate = [t for f in P.facets if f["c"] == [60, 70, 80] for t in f["t"]]
    assert max(p[2] for t in slate for p in t) == pytest.approx(20.0, abs=0.01)
    assert len({tuple(np.round(_normal(t), 3)) for t in slate}) == 4
    cone = [p for f in P.facets if f["c"] == [70, 60, 50] for t in f["t"] for p in t]
    assert max(p[2] for p in cone) == pytest.approx(17.0, abs=0.01)
    assert min(p[2] for p in cone) == pytest.approx(14.0, abs=0.01)


def test_hip_rect_with_a_short_run_is_a_mansard_with_a_flat_top():
    r4 = lp.rect((0, 0), (1, 0), 20.0, 10.0)  # 40 x 20 m
    tris = lp.hip_rect(r4, 10.0, 14.0, run=3.0)
    top = [t for t in tris if all(p[2] == pytest.approx(14.0) for p in t)]
    assert top and sum(lp._area(t) for t in top) == pytest.approx((40 - 6) * (20 - 6))
    slopes = [t for t in tris if t not in top]
    assert len({tuple(np.round(_normal(t), 3)) for t in slopes}) == 4
    assert len({round(_normal(t)[2], 3) for t in slopes}) == 1


def test_parts_block_with_a_curtain_wall_gets_the_glass_facade_record():
    from pixelphilly.facades import BAND_GLASS
    d, P = _temple(extra=[{"type": "block", "outline": "footprint", "z0_m": _rec(14.0), "eave_m": _rec(60.0),
                           "wall_color": "glass", "roof": {"form": "flat", "color": "slate"},
                           "curtain": {"glass_color": "glass", "mullion_color": "shade", "floor_m": _rec(4.0),
                                       "module_m": _rec(1.5)}}])
    tower = [b for b in P.buildings if "-block-" in b["id"] and b.get("z0") == 14.0]
    assert len(tower) == 1
    f = tower[0]["facade"]
    assert f["g"] == [30, 30, 40] and f["w"] == [120, 120, 125] and f["f"] == 4.0 and f["p"] == 1.5 and f["b"] == BAND_GLASS
    assert all("facade" not in b for b in P.buildings if b is not tower[0])


def test_paint_facade_text_draws_block_letters_centered_on_camera_walls():
    P = lp.Parts("t")
    ring = [(0, 0), (40, 0), (40, 2), (0, 2)]  # the south face (40 m) faces the camera
    spec = {"bay": 40.0, "window": [9, 9, 9], "rows": [],
            "text": [["PSFS", 1.0, 9.0, 5.0, 11.0, [250, 250, 250]]], "min_len": 30.0}
    assert lp.paint_facade(P, ring, 0.0, 10.0, spec) == 1
    P.finish()
    pts = [p for f in P.facets if f["c"] == [250, 250, 250] for t in f["t"] for p in t]
    xs, zs = [p[0] for p in pts], [p[2] for p in pts]
    # four letters 5 m wide at 11 m pitch, centered: 3 x 11 + 5 = 38 m from x = 1 to 39
    assert min(xs) == pytest.approx(1.0, abs=0.01) and max(xs) == pytest.approx(39.0, abs=0.01)
    assert min(zs) == pytest.approx(1.0, abs=0.01) and max(zs) == pytest.approx(9.0, abs=0.01)
    assert all(p[1] < 0 for p in pts), "on the south face only"
    assert set(lp.BLOCK_FONT) >= set("PSF")


def test_parts_mansard_top_color():
    d, P = _temple(extra=[{"type": "roof", "outline": "footprint", "eave_m": _rec(14.0),
                           "roof": {"form": "hip_rect", "ridge_m": _rec(17.0), "run_m": _rec(2.0), "color": "slate", "top_color": "cap"}}])
    top = [t for f in P.facets if f["c"] == [70, 60, 50] for t in f["t"]]
    slope = [t for f in P.facets if f["c"] == [60, 70, 80] for t in f["t"]]
    assert top and all(p[2] == pytest.approx(17.0) for t in top for p in t)
    assert slope and all(min(p[2] for p in t) < 17.0 for t in slope)


def _clusters(vals, gap=1.0):
    vals = sorted(vals)
    return 1 + sum(1 for a, b in zip(vals, vals[1:]) if b - a > gap) if vals else 0


def test_paint_roof_dormers_on_the_camera_slopes_of_a_mansard():
    P = lp.Parts("t")
    r4 = lp.rect((0, 0), (1, 0), 20.0, 10.0)  # 40 x 20 m; the south and west slopes face the camera
    # rise 4 over run 3: slopes 5 m long; dormers 2 m wide, 3 m up the slope, every 6 m
    lp.paint_roof(P, r4, 10.0, 14.0, "hip_rect",
                  {"dormer": [2.0, 3.0, 6.0, [5, 5, 5], [6, 6, 6], "arch"]}, run=3.0)
    P.finish()
    opening = [t for f in P.facets if f["c"] == [6, 6, 6] for t in f["t"]]
    frame = [t for f in P.facets if f["c"] == [5, 5, 5] for t in f["t"]]
    assert opening and frame
    south = [p for t in opening for p in t if _normal(t)[1] < -0.3]
    west = [p for t in opening for p in t if _normal(t)[0] < -0.3]
    assert len(south) + len(west) == 3 * len(opening), "only the south and west slopes"
    # the south slope: 40 m at the eave, the hips pull in 0.6 m per meter up it,
    # so six dormers fit at 6 m; the 20 m west slope takes three
    assert _clusters([p[0] for p in south]) == 6
    assert _clusters([p[1] for p in west]) == 3
    z = [p[2] for t in opening for p in t]
    assert min(z) > 10.0 and max(z) < 14.0, "within the slope, clear of the eave and the flat top"


def test_parts_shed_roof_rises_toward_its_bearing():
    d, P = _temple(extra=[{"type": "roof", "outline": "footprint", "eave_m": _rec(14.0),
                           "roof": {"form": "shed", "ridge_m": _rec(16.0), "rise_deg": _rec(0.0, "degrees"), "color": "slate"}}])
    slate = [t for f in P.facets if f["c"] == [60, 70, 80] for t in f["t"]]
    pts = [p for t in slate if abs(_normal(t)[2]) > 0.05 for p in t]  # the sloped plane, not its end walls
    assert pts and len(pts) < sum(len(t) for t in slate), "with vertical walls closing the sides and the high edge"
    hi = [p for p in pts if p[2] == pytest.approx(16.0, abs=0.01)]
    lo = [p for p in pts if p[2] == pytest.approx(14.0, abs=0.01)]
    assert hi and lo and len(hi) + len(lo) == len(pts), "one plane from the eave to the ridge"
    assert min(p[1] for p in hi) - max(p[1] for p in lo) == pytest.approx(25.0, abs=0.25), "high along the north edge"


def test_frustum_to_a_point_is_a_clean_spire():
    tris = lp.frustum((0.0, 0.0), 3.0, 0.0, 20.0, 35.0, n=8)
    assert len(tris) == 8, "eight faces meeting at the apex, no slivers or cap"
    assert all(lp._area(t) > 1e-6 for t in tris)
    assert max(p[2] for t in tris for p in t) == pytest.approx(35.0)


def test_parts_cone_sides_and_face_bearing():
    lon, lat = -75.15, 39.95
    d, P = _temple(extra=[{"type": "cone", "center": _rec([lon, lat], "lon, lat"), "z0_m": _rec(14.0),
                           "base_d_m": _rec(6.0), "top_d_m": _rec(0.0), "top_m": _rec(24.0), "color": "cap",
                           "sides": _rec(4, "count"), "face_deg": _rec(180.0, "degrees")}])
    spire = [t for f in P.facets if f["c"] == [70, 60, 50] for t in f["t"]]
    assert len(spire) == 4
    normals = sorted(tuple(np.round(_normal(t)[:2] / np.linalg.norm(_normal(t)[:2]), 2)) for t in spire)
    assert (0.0, -1.0) in normals and (1.0, 0.0) in normals, "faces square to the compass, one facing south"


def test_paint_facade_clock_dial_centered_on_camera_walls():
    P = lp.Parts("t")
    ring = [(0, 0), (8, 0), (8, 8), (0, 8)]  # a square tower stage; south and west face the camera
    spec = {"bay": 8.0, "window": [9, 9, 9], "rows": [], "clock": [[3.0, 5.0, [240, 240, 230]]], "min_len": 4.0}
    assert lp.paint_facade(P, ring, 20.0, 30.0, spec) == 2
    P.finish()
    pts = [p for f in P.facets if f["c"] == [240, 240, 230] for t in f["t"] for p in t]
    south = [p for p in pts if p[1] < 0.5]
    west = [p for p in pts if p[0] < 0.5]
    assert south and west and len(south) + len(west) == len(pts)
    assert min(p[0] for p in south) == pytest.approx(2.5, abs=0.05) and max(p[0] for p in south) == pytest.approx(5.5, abs=0.05)
    assert min(p[2] for p in south) == pytest.approx(23.5, abs=0.05) and max(p[2] for p in south) == pytest.approx(26.5, abs=0.05)


def test_gable_with_a_short_run_has_a_flat_deck_and_trapezoid_ends():
    r4 = lp.rect((0, 0), (1, 0), 16.0, 7.0)  # 32 x 14 m, ridge east-west
    tris = lp.gable(r4, 12.0, 15.0, run=5.0)  # slopes rise 3 m over 5 m, then a 4 m deck
    deck = [t for t in tris if all(p[2] == pytest.approx(15.0) for p in t)]
    assert deck and sum(lp._area(t) for t in deck) == pytest.approx(32 * 4)
    slopes = [t for t in tris if t not in deck and abs(_normal(t)[2]) > 0.05]
    assert len({tuple(np.round(_normal(t), 3)) for t in slopes}) == 2
    assert all(abs(_normal(t)[2] - math.cos(math.atan2(3, 5))) < 1e-3 for t in slopes)
    ends = [t for t in tris if abs(_normal(t)[2]) <= 0.05]
    assert sum(lp._area(t) for t in ends) == pytest.approx(2 * (14 + 4) / 2 * 3), "two trapezoid gable ends"
    assert lp.gable(r4, 12.0, 15.0) == lp.gable(r4, 12.0, 15.0, run=None)


def test_parts_parapet_is_a_thin_wall_on_the_eave():
    """A parapet was a zero-depth slab, which Parts.box drops: none was ever
    drawn (found Nov. 28). It is a thin wall ring standing on the eave."""
    d, P = _temple(extra=[{"type": "block", "outline": "footprint", "eave_m": _rec(20.0), "wall_color": "marble",
                           "roof": {"form": "flat", "color": "roof"},
                           "parapet": {"height_m": _rec(1.2), "color": "cap"}}])
    par = [b for b in P.buildings if "-parapet-" in b["id"]]
    assert len(par) == 1
    b = par[0]
    assert b["z0"] == pytest.approx(20.0) and b["h"] == pytest.approx(21.2), "h is the top"
    outer = _plan(b)
    assert outer.area == pytest.approx(40 * 25, rel=0.02), "flush with the walls"
    assert b["polys"][0][1:], "a ring: the roof shows inside it"


def test_barrel_vault_is_flat_strips_on_a_circular_arc_with_arched_ends():
    r4 = lp.rect((0, 0), (1, 0), 50.0, 40.0)  # 100 m long, 80 m span, ridge east-west
    tris, ends = lp.barrel(r4, 20.0, 40.0, segments=12)
    assert len({tuple(np.round(_normal(t), 3)) for t in tris}) == 12, "one flat strip per segment"
    zs = [p[2] for t in tris for p in t]
    assert min(zs) == pytest.approx(20.0) and max(zs) == pytest.approx(40.0)
    # a circular arc through the eaves and the crown: rise 20 over half-span 40
    R = (40 ** 2 + 20 ** 2) / (2 * 20)
    for t in tris:
        for x, y, z in t:
            assert math.hypot(y, z - (40.0 - R)) == pytest.approx(R, abs=1e-6)
    assert all(abs(_normal(t)[0]) > 0.99 for t in ends), "vertical end walls facing along the vault"
    end_area = sum(lp._area(t) for t in ends) / 2
    seg = R ** 2 * math.asin(40 / R) - 40 * (R - 20)  # the circular segment's area
    assert end_area == pytest.approx(seg, rel=0.02)


def test_parts_barrel_roof_with_painted_ribs():
    d, P = _temple(extra=[{"type": "roof", "outline": "footprint", "eave_m": _rec(14.0),
                           "roof": {"form": "barrel", "ridge_m": _rec(22.0), "color": "slate", "gable_color": "glass",
                                    "ribs": {"spacing_m": _rec(5.0), "w_m": _rec(1.0), "color": "cap"}}}])
    ribs = [p for f in P.facets if f["c"] == [70, 60, 50] for t in f["t"] for p in t]
    assert ribs, "rib lines on the camera-facing half of the vault"
    xs = sorted({round(p[0]) for p in ribs})
    assert len(xs) >= 8, "ribs every 5 m along the 40 m vault"


def test_parts_wall_rings_an_outline_at_its_thickness():
    d, P = _temple(extra=[{"type": "wall", "outline": "footprint", "thick_m": _rec(1.5), "top_m": _rec(9.0), "color": "shade"}])
    w = [b for b in P.buildings if "-wall-" in b["id"]]
    assert len(w) == 1 and w[0]["h"] == pytest.approx(9.0) and "z0" not in w[0]
    ring = Polygon(w[0]["polys"][0][0], w[0]["polys"][0][1:])
    assert ring.area == pytest.approx(40 * 25 - 37 * 22, rel=0.03)


def test_paint_roof_dormers_limited_to_slopes_facing_given_bearings():
    P = lp.Parts("t")
    r4 = lp.rect((0, 0), (1, 0), 10.0, 4.0)  # a gable along x; both slopes show at 45 degrees
    lp.paint_roof(P, r4, 8.0, 11.0, "gable", {"dormer": [1.4, 2.0, 3.0, [5, 5, 5], [6, 6, 6], "rect"],
                                               "dormer_faces": [180.0]})
    P.finish()
    pts = [p for f in P.facets if f["c"] == [6, 6, 6] for t in f["t"] for p in t]
    assert pts and all(p[1] < 0 for p in pts), "only the south slope"
