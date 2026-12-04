"""Rooftop detail on the flat-roofed landmark models (Dec. 1): flat caps,
LiDAR rooftop structures and the roof finish (pixelphilly.landmark_rooftops)."""

import numpy as np
import pytest
from shapely.geometry import Point, Polygon, box

from pixelphilly import landmark_rooftops as rt
from pixelphilly.landmark_parts import AERIAL, Parts, rect


def _parts():
    P = Parts("t")
    # a 40 x 30 m block, flat roof at 20 m
    P.box("body", [(0, 0), (40, 0), (40, 30), (0, 30)], 0.0, 20.0, [100, 100, 100], [150, 150, 150])
    # a 6 x 6 m tower standing on it, 20 to 40 m
    P.box("tower", [(30, 20), (36, 20), (36, 26), (30, 26)], 20.0, 40.0, [90, 90, 90], [120, 120, 120])
    # a small kiosk (under 150 m2)
    P.box("kiosk", [(60, 0), (65, 0), (65, 5), (60, 5)], 0.0, 4.0, [90, 90, 90], [120, 120, 120])
    # a bridge deck keeps the aerial or a road color: never a roof
    P.box("deck", [(0, 50), (60, 50), (60, 60), (0, 60)], 8.0, 9.0, [90, 90, 90], AERIAL)
    P.box("deck", [(0, 70), (60, 70), (60, 80), (0, 80)], 8.0, 9.0, [90, 90, 90], [50, 50, 50])
    return P


def test_flat_caps_skip_small_tops_decks_and_whats_above():
    caps = rt.flat_caps(_parts().buildings, [])
    assert len(caps) == 1
    c = caps[0]
    assert c["z"] == 20.0 and c["roof_rgb"] == [150, 150, 150] and c["wall_rgb"] == [100, 100, 100]
    # the tower's plan is cut out of the exposed roof
    assert c["poly"].area == pytest.approx(40 * 30 - 36, abs=0.5)
    assert not c["poly"].contains(Polygon([(31, 21), (35, 21), (35, 25)]))


def test_flat_caps_skip_a_cornice_ring():
    P = _parts()
    P.box("cornice", [(-1.5, -1.5), (41.5, -1.5), (41.5, 31.5), (-1.5, 31.5)], 18.5, 20.0, [1, 1, 1],
          holes=[[(0, 0), (40, 0), (40, 30), (0, 30)]])
    assert [c["id"].split("-")[2] for c in rt.flat_caps(P.buildings, [])] == ["body"]


def test_raised_roof_sections_short_of_half_the_roof_are_added():
    dsm, origin, res = _grid()
    xs = origin[0] + (np.arange(dsm.shape[1]) + 0.5) * res
    ys = origin[1] - (np.arange(dsm.shape[0]) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    dsm[(X > 20) & (X < 38) & (Y > 2) & (Y < 28)] += 4.0  # 468 m2 of a 1,200 m2 roof, 4 m up
    got, skipped = rt.structures(Polygon([(0, 0), (40, 0), (40, 30), (0, 30)]), dsm, origin, res)
    assert sorted(round(h) for _, h, _ in got) == [3, 4] and not skipped


def test_flat_caps_cut_out_facets_above_them():
    P = _parts()
    # a mansard-like facet over the west half of the block, above its roof
    facets = [{"t": [[[0, 0, 20.5], [20, 0, 25], [20, 30, 25]], [[0, 0, 20.5], [20, 30, 25], [0, 30, 20.5]]],
               "c": [1, 2, 3]}]
    c = rt.flat_caps(P.buildings, facets)[0]
    assert c["poly"].area == pytest.approx(20 * 30 - 36, abs=1.0)


def _grid(roof=30.0):
    """A 0.5 m DSM over (-10..50, -10..40) local m: ground 10 m, the block's
    roof at `roof` m NAVD88, with structures on it."""
    res, west, north = 0.5, -10.0, 40.0
    W, H = int(60 / res), int(50 / res)
    xs = west + (np.arange(W) + 0.5) * res
    ys = north - (np.arange(H) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    dsm = np.full((H, W), 10.0, np.float32)
    on = (X > 0) & (X < 40) & (Y > 0) & (Y < 30)
    dsm[on] = roof
    dsm[(X > 5) & (X < 11) & (Y > 5) & (Y < 10)] = roof + 3.0       # a 6 x 5 m bulkhead
    dsm[(X > 15) & (X < 17) & (Y > 15) & (Y < 17)] = roof + 25.0    # a 2 x 2 m mast: too small
    dsm[(X > 0) & (X < 1.2) & (Y > 12) & (Y < 18)] = roof + 2.0     # the edge return: inside the inset
    return dsm, (west, north), res


def test_structures_keep_bulkheads_drop_masts_and_edge_returns():
    dsm, origin, res = _grid()
    cap = Polygon([(0, 0), (40, 0), (40, 30), (0, 30)])
    got, skipped = rt.structures(cap, dsm, origin, res)
    assert len(got) == 1 and not skipped
    poly, h, area = got[0]
    assert h == pytest.approx(3.0, abs=0.05)
    assert area == pytest.approx(30.0, rel=0.25)
    assert poly.centroid.distance(Polygon([(5, 5), (11, 5), (11, 10), (5, 10)]).centroid) < 0.5


def test_structures_report_a_mass_the_model_misses_instead_of_adding_it():
    dsm, origin, res = _grid()
    res_ = res
    xs = origin[0] + (np.arange(dsm.shape[1]) + 0.5) * res_
    ys = origin[1] - (np.arange(dsm.shape[0]) + 0.5) * res_
    X, Y = np.meshgrid(xs, ys)
    dsm[(X > 14) & (X < 38) & (Y > 2) & (Y < 28)] += 8.0  # over half the roof 8 m taller: not a rooftop box
    got, skipped = rt.structures(Polygon([(0, 0), (40, 0), (40, 30), (0, 30)]), dsm, origin, res)
    assert len(got) == 1  # the bulkhead
    assert len(skipped) == 1 and skipped[0]["reason"].startswith("larger than")


def test_roof_reference_is_the_lidar_roof_not_the_model_cap():
    # The model's cap (20 m) and the LiDAR roof (30 m NAVD88) differ by the
    # ground: heights are read above the LiDAR roof, so the bulkhead is 3 m
    dsm, origin, res = _grid(roof=33.7)
    got, _ = rt.structures(Polygon([(0, 0), (40, 0), (40, 30), (0, 30)]), dsm, origin, res)
    assert [round(h, 1) for _, h, _ in got] == [3.0]


def test_parapet_rise_reads_a_lidar_parapet_and_ignores_a_bare_edge():
    dsm, origin, res = _grid()
    outline = Polygon([(0, 0), (40, 0), (40, 30), (0, 30)])
    assert rt.parapet_rise(outline, dsm, origin, res) is None  # no parapet in the grid
    xs = origin[0] + (np.arange(dsm.shape[1]) + 0.5) * res
    ys = origin[1] - (np.arange(dsm.shape[0]) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    ring = ((X > 0) & (X < 40) & (Y > 0) & (Y < 30)) & ~((X > 0.5) & (X < 39.5) & (Y > 0.5) & (Y < 29.5))
    dsm[ring] = 30.0 + 1.1  # a 1.1 m parapet, 0.5 m thick
    assert rt.parapet_rise(outline, dsm, origin, res) == pytest.approx(1.1, abs=0.05)


def test_apply_places_boxes_on_their_cap_and_finishes_large_flat_roofs():
    P = _parts()
    n0 = len(P.buildings)
    structs = [{"poly": Polygon([(5, 5), (11, 5), (11, 10), (5, 10)]), "h": 3.0}]
    notes = rt.apply(P, structs, parapets=[{"pt": Point(20, 15), "h": 1.1}], finish=True)
    new = P.buildings[n0:]
    boxes = [b for b in new if "-rooftop-" in b["id"]]
    assert len(boxes) == 1 and boxes[0]["z0"] == 20.0 and boxes[0]["h"] == 23.0
    assert boxes[0]["roof_rgb"] and boxes[0]["fixed_color"]
    par = [b for b in new if "-roofparapet-" in b["id"]]
    assert len(par) == 1 and par[0]["z0"] == 20.0 and par[0]["h"] == pytest.approx(21.1)
    P.finish()
    panels = [f for f in P.facets if all(abs(p[2] - 20.0) < 0.2 for t in f["t"] for p in t)]
    assert len(panels) == 2  # two alternating panel colors
    assert all(-1e-6 <= p[0] <= 40 + 1e-6 and -1e-6 <= p[1] <= 30 + 1e-6 for f in panels for t in f["t"] for p in t)
    assert notes


def test_apply_without_finish_adds_only_the_structures():
    P = _parts()
    n0 = len(P.buildings)
    rt.apply(P, [{"poly": Polygon([(5, 5), (11, 5), (11, 10), (5, 10)]), "h": 3.0}], finish=False)
    P.finish()
    assert [b["id"].split("-")[2] for b in P.buildings[n0:]] == ["rooftop"]
    assert not P.facets


def test_no_parapet_without_a_measured_one():
    P = _parts()
    n0 = len(P.buildings)
    rt.apply(P, [], finish=True)
    assert not [b for b in P.buildings[n0:] if "-roofparapet-" in b["id"]]


def test_apply_keeps_an_existing_parapet():
    P = _parts()
    P.box("parapet", [(0, 0), (40, 0), (40, 30), (0, 30)], 20.0, 21.0, [100, 100, 100],
          holes=[[(0.4, 0.4), (39.6, 0.4), (39.6, 29.6), (0.4, 29.6)]])
    n0 = len(P.buildings)
    rt.apply(P, [], parapets=[{"pt": Point(20, 15), "h": 1.1}], finish=True)
    assert not [b for b in P.buildings[n0:] if "-roofparapet-" in b["id"]]


def test_structure_off_every_cap_is_dropped():
    P = _parts()
    n0 = len(P.buildings)
    notes = rt.apply(P, [{"poly": box(100, 100, 106, 106), "h": 3.0}], finish=False)
    assert len(P.buildings) == n0 and any("no flat roof" in n for n in notes)


def test_wanamakers_gets_its_lidar_rooftops_on_its_roof():
    # The dossier's "rooftops" block (55_landmark_rooftops.py) built into the
    # model: boxes standing on the 75 m roof, beside the two hand-placed
    # penthouses, plus the roof's panels
    from pixelphilly import landmarks3d as lm
    from pixelphilly.projection import load_config, local_frame

    d = lm.load("wanamakers")
    if not (d.d.get("rooftops") or {}).get("structures"):
        pytest.skip("no rooftops block (55_landmark_rooftops.py not run)")
    out = lm.build_one("wanamakers", local_frame(load_config("atlas_lm_wanamakers")))
    boxes = [b for b in out["buildings"] if "-rooftop-" in b["id"]]
    assert boxes and all(b["z0"] == pytest.approx(d.v("roof_m")) for b in boxes)
    assert all(b["h"] - b["z0"] <= rt.MAX_RISE_M for b in boxes)
    pent = [b for b in out["buildings"] if b.get("z0") == pytest.approx(d.v("roof_m")) and "-rooftop-" not in b["id"]
            and "-roofparapet-" not in b["id"]]
    assert len(pent) == 2  # the hand-placed penthouses, untouched
    bare = lm.build_one("wanamakers", local_frame(load_config("atlas_lm_wanamakers")), rooftops=False)
    assert len(out["facets"]) > len(bare["facets"])  # the panels
