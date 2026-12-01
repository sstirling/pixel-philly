"""Landmark dossiers (config/landmarks/<slug>.json), Phase 0 step 4 of
docs/landmarks_plan.md.

Every number a v19 landmark model uses is written down in its dossier with a
source URL, or marked an estimate with a reason: the rule the v18 bridges
follow (tests/test_bridges.py, test_every_bridge_structure_value_...). These
tests enforce it on every dossier in config/landmarks/, check the dossier
against config/landmarks/index.json, and cover the measurement helpers in
pixelphilly.landmark_dossier that scripts/50_landmark_measure.py uses on the
2022 LiDAR and the 2024 aerial.
"""

import json

import numpy as np
import pytest

from pixelphilly import landmark_dossier as ld
from pixelphilly.projection import REPO_ROOT

PILOT = ["city_hall", "liberty_place", "lincoln_financial_field", "citizens_bank_park", "xfinity_mobile_arena",
         "art_museum", "boathouse_row", "tacony_palmyra_bridge"]


def _index():
    return {e["slug"]: e for e in json.loads((REPO_ROOT / "config" / "landmarks" / "index.json").read_text())["entries"]}


def _good(**over):
    d = {
        "slug": "test_hall", "name": "Test Hall", "wikidata": "Q1", "kit": "tower_stages",
        "about": "A synthetic dossier for the schema tests.",
        "footprint": {"polygon": [[-75.1, 39.9], [-75.0999, 39.9], [-75.0999, 39.9001], [-75.1, 39.9001], [-75.1, 39.9]],
                      "source": "https://opendataphilly.org/datasets/li-building-footprints/",
                      "replaces": {"li_footprint_ids": [1], "osm_ways": []}},
        "dims": {"height_total_m": {"value": 100.0, "unit": "m", "source": "https://example.org/a"},
                 "roof_height_m": {"value": 90.0, "unit": "m", "estimate": True, "reason": "Read off the LiDAR by eye."}},
        "colors": {"wall": {"rgb": [120, 110, 100], "source": "https://example.org/b", "method": "aerial median"}},
        "kit_params": {"stages": [{"name": "base", "top_m": {"value": 30.0, "unit": "m", "source": "https://example.org/c"}}],
                       "spire": True},
        "credits": ["Test"],
    }
    d.update(over)
    return d


_ENTRY = {"slug": "test_hall", "kit": "tower_stages", "lon": -75.09995, "lat": 39.90005}


# --- The validator on synthetic dossiers ---

def test_a_good_dossier_has_no_errors():
    assert ld.check(_good(), _ENTRY) == []


def test_a_value_without_source_or_estimate_is_an_error():
    d = _good()
    d["dims"]["height_total_m"] = {"value": 100.0, "unit": "m"}
    assert any("height_total_m" in e for e in ld.check(d, _ENTRY))


def test_a_source_must_be_a_url():
    d = _good()
    d["dims"]["height_total_m"]["source"] = "Wikipedia"
    assert ld.check(d, _ENTRY)


def test_an_estimate_needs_a_reason():
    d = _good()
    d["dims"]["roof_height_m"]["reason"] = "eh"
    assert any("roof_height_m" in e for e in ld.check(d, _ENTRY))


def test_a_bare_number_anywhere_in_dims_or_kit_params_is_an_error():
    d = _good()
    d["kit_params"]["stages"][0]["width_m"] = 12.0
    errs = ld.check(d, _ENTRY)
    assert any("width_m" in e for e in errs), errs


def test_kit_params_may_name_dims_but_the_names_must_exist():
    d = _good()
    d["kit_params"]["stages"][0]["z1_m"] = "height_total_m"
    assert ld.check(d, _ENTRY) == []
    d["kit_params"]["stages"][0]["z1_m"] = "height_totl_m"
    assert any("height_totl_m" in e for e in ld.check(d, _ENTRY))


def test_a_value_needs_a_unit():
    d = _good()
    del d["dims"]["height_total_m"]["unit"]
    assert ld.check(d, _ENTRY)


def test_colors_need_three_bytes_and_a_source():
    d = _good()
    d["colors"]["wall"]["rgb"] = [300, 0]
    assert ld.check(d, _ENTRY)
    d = _good()
    del d["colors"]["wall"]["source"]
    assert ld.check(d, _ENTRY)


def test_parts_name_colors_that_exist_and_stand_in_for_the_kit_requirements():
    # Phase 3: a dossier may describe its structure as a "parts" list
    # (block, portico, peristyle, ...); its color names must exist, and the
    # parts replace the kit's fixed required keys
    d = _good(kit="colonnade_portico")
    d["dims"] = {k: v for k, v in d["dims"].items()}
    d["kit_params"] = {"parts": [{"type": "block", "outline": "footprint", "eave_m": "roof_height_m",
                                  "wall_color": "wall", "roof": {"form": "flat"}}]}
    entry = dict(_ENTRY, kit="colonnade_portico")
    assert ld.check(d, entry) == []
    d["kit_params"]["parts"][0]["wall_color"] = "marble"
    assert any("marble" in e for e in ld.check(d, entry))


def test_the_kit_must_match_the_index():
    assert ld.check(_good(kit="church"), _ENTRY)


def test_the_footprint_must_be_closed_valid_and_near_the_landmark():
    d = _good()
    d["footprint"]["polygon"] = d["footprint"]["polygon"][:-1]
    assert ld.check(d, _ENTRY)
    d = _good()
    d["footprint"]["polygon"] = [[-75.1, 39.9], [-75.0999, 39.9001], [-75.0999, 39.9], [-75.1, 39.9001], [-75.1, 39.9]]
    assert ld.check(d, _ENTRY), "a bow-tie is invalid"
    far = dict(_ENTRY, lon=-75.05)  # ~4 km away
    assert any("footprint" in e for e in ld.check(_good(), far))


def test_a_kit_missing_its_required_values_is_an_error():
    d = _good()
    del d["dims"]["height_total_m"]
    assert any("height_total_m" in e for e in ld.check(d, _ENTRY))


def test_a_footprint_may_be_several_polygons():
    d = _good()
    ring = d["footprint"]["polygon"]
    d["footprint"] = {"polygons": [ring, [[x + 0.001, y] for x, y in ring]], "source": d["footprint"]["source"],
                      "replaces": d["footprint"]["replaces"]}
    assert ld.check(d, _ENTRY) == []


# --- The real dossiers ---

def _dossiers():
    return sorted(p for p in (REPO_ROOT / "config" / "landmarks").glob("*.json")
                  if p.stem not in ("index", "selection", "batches"))


def test_the_pilot_dossiers_exist():
    have = {p.stem for p in _dossiers()}
    assert set(PILOT) <= have, sorted(set(PILOT) - have)


@pytest.mark.parametrize("path", _dossiers(), ids=lambda p: p.stem)
def test_every_dossier_value_is_sourced_or_an_estimate_with_a_reason(path):
    d = json.loads(path.read_text())
    idx = _index()
    assert d["slug"] == path.stem
    assert d["slug"] in idx, "dossier for a structure not in index.json"
    assert idx[d["slug"]]["kit"] not in ("suspension", "context")
    assert ld.check(d, idx[d["slug"]]) == []


# --- Measurement helpers ---

def test_height_stats_measure_above_the_ground_ring():
    # 0.5 m grid, origin (0, 100); ground 10 m everywhere, a 20 x 20 m block
    # 30 m tall (top 40 m) at x 40-60, y 40-60, with a 2 m mast cell at 60 m
    res = 0.5
    dsm = np.full((200, 200), 10.0, np.float32)
    dsm[80:120, 80:120] = 40.0
    dsm[99, 99] = 70.0
    grid = {"dsm": dsm, "origin": (0.0, 100.0), "res": res}
    poly = [(40.0, 40.0), (60.0, 40.0), (60.0, 60.0), (40.0, 60.0)]
    s = ld.height_stats(grid, poly)
    assert abs(s["ground_m"] - 10.0) < 1e-6
    assert abs(s["p50_m"] - 30.0) < 1e-6
    assert abs(s["max_m"] - 60.0) < 1e-6
    assert s["cells"] == 1600


def test_height_stats_ignore_nan_and_report_none_when_empty():
    dsm = np.full((10, 10), np.nan, np.float32)
    s = ld.height_stats({"dsm": dsm, "origin": (0.0, 5.0), "res": 0.5}, [(0, 0), (5, 0), (5, 5), (0, 5)])
    assert s["cells"] == 0 and s["p50_m"] is None


def test_polygon_rgb_takes_the_median_of_lit_pixels_inside():
    img = np.zeros((100, 100, 3), np.uint8)
    img[:, :] = (200, 100, 50)
    img[:, :20] = (10, 10, 10)  # shadow strip inside the polygon
    img[:, 80:] = (0, 255, 0)   # outside
    poly_px = [(0, 0), (80, 0), (80, 100), (0, 100)]
    out = ld.polygon_rgb(img, poly_px, drop_dark=0.3)
    assert out["rgb"] == [200, 100, 50]
    assert out["pixels"] > 0


def test_merc_px_round_trips_and_matches_the_tile_grid():
    lon, lat = -75.163894, 39.952247  # City Hall
    px, py = ld.merc_px(np.array([lon]), np.array([lat]), 19)
    lon2, lat2 = ld.merc_lonlat(px, py, 19)
    assert abs(lon2[0] - lon) < 1e-9 and abs(lat2[0] - lat) < 1e-9
    # The cached City Hall atlas tiles span x 152666-152694, y 198561-198588
    # (data/raw/MANIFEST.json); City Hall sits inside that range
    assert 152666 <= px[0] // 256 <= 152694 and 198561 <= py[0] // 256 <= 198588


@pytest.mark.parametrize("path", _dossiers(), ids=lambda p: p.stem)
def test_sampled_colors_reproduce_from_their_photo_or_the_measure_output(path):
    # A color read from a photo names the file and box; one read from the
    # aerial names the outline in output/landmarks/measure/<slug>.json.
    # Recompute both where the inputs are on disk (they aren't in git).
    d = json.loads(path.read_text())
    measure_path = REPO_ROOT / "output" / "landmarks" / "measure" / f"{d['slug']}.json"
    measure = json.loads(measure_path.read_text()) if measure_path.exists() else None
    for name, c in d["colors"].items():
        if "photo" in c:
            f = REPO_ROOT / c["photo"]["file"]
            if f.exists():
                got = ld.photo_rgb(f, c["photo"]["box"], c["photo"].get("drop_dark", 0.25))
                assert max(abs(a - b) for a, b in zip(got, c["rgb"])) <= 1, (name, got)
        if "aerial" in c and "ring" in c["aerial"]:
            got = _aerial_ring_rgb(c["aerial"]["ring"])
            if got is not None:  # None: the tiles aren't cached here
                assert max(abs(a - b) for a, b in zip(got["rgb"], c["rgb"])) <= 1, (name, got)
        elif "aerial" in c and measure is not None:
            got = ld.aerial_rgb_of(measure, c["aerial"]["outline"])
            assert got is not None and max(abs(a - b) for a, b in zip(got, c["rgb"])) <= 1, (name, got)


def _aerial_ring_rgb(ring):
    """scripts/50_landmark_measure.py's aerial_rgb over a traced ring
    (dossier_lib.aerial_ring_color), loaded by path (its name starts with a
    digit)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("measure50", REPO_ROOT / "scripts" / "50_landmark_measure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.aerial_rgb(ring)


def test_photo_rgb_reads_a_box(tmp_path):
    from PIL import Image

    a = np.zeros((20, 20, 3), np.uint8)
    a[5:15, 5:15] = (90, 80, 70)
    Image.fromarray(a).save(tmp_path / "p.png")
    assert ld.photo_rgb(tmp_path / "p.png", (5, 5, 15, 15), 0.0) == [90, 80, 70]


def _bowl_grid():
    # 0.5 m grid, 300 x 300 m, origin (0, 300); ground 5 m. A stadium:
    # outline 40-260 x 60-240, field 100 x 50 m centered on (150, 150) with
    # its long side rotated 30 degrees from east, at 4 m (1 m below street),
    # stands at 25 m, and one 45 m canopy sector on the field's north side.
    res = 0.5
    n = 600
    x = (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(x, 300.0 - x)
    dsm = np.full((n, n), 5.0, np.float32)
    out = (X >= 40) & (X <= 260) & (Y >= 60) & (Y <= 240)
    dsm[out] = 25.0
    t = np.radians(30.0)
    u = (X - 150) * np.cos(t) + (Y - 150) * np.sin(t)
    v = -(X - 150) * np.sin(t) + (Y - 150) * np.cos(t)
    field = (np.abs(u) <= 50) & (np.abs(v) <= 25)
    dsm[field] = 4.0
    dsm[out & ~field & (v > 40) & (np.abs(u) < 30)] = 45.0
    poly = [(40.0, 60.0), (260.0, 60.0), (260.0, 240.0), (40.0, 240.0)]
    return {"dsm": dsm, "origin": (0.0, 300.0), "res": res}, poly


def test_bowl_stats_find_the_field_rectangle_and_the_stands():
    grid, poly = _bowl_grid()
    b = ld.bowl_stats(grid, poly, ground_m=5.0, field_max_m=2.0)
    f = b["field"]
    assert abs(f["length_m"] - 100) < 1.5 and abs(f["width_m"] - 50) < 1.5
    assert abs((f["bearing_deg"] % 180) - 60) < 1.0, "compass bearing of the long axis: 30 deg north of east = 60 deg"
    assert abs(f["center_local"][0] - 150) < 0.5 and abs(f["center_local"][1] - 150) < 0.5
    assert abs(f["level_m"] - (-1.0)) < 0.01
    tops = [s["p95_m"] for s in b["sectors"]]
    assert max(tops) == pytest.approx(40.0, abs=0.01) and min(tops) == pytest.approx(20.0, abs=0.01)
    assert set(b["profiles"]) == {"long_pos", "long_neg", "short_pos", "short_neg"}


def test_dome_stats_measure_the_roof_eave_crown_and_axis():
    # 0.5 m grid; ground 0; an oval-ish roof: a 120 x 80 m box rotated 20
    # degrees, eave 30 m, rising as a parabola across the short axis to 38 m,
    # plus a 10 m annex beside it that isn't roof
    res, n = 0.5, 500
    x = (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(x, 250.0 - x)
    t = np.radians(20.0)
    u = (X - 125) * np.cos(t) + (Y - 125) * np.sin(t)
    v = -(X - 125) * np.sin(t) + (Y - 125) * np.cos(t)
    dsm = np.zeros((n, n), np.float32)
    roof = (np.abs(u) <= 60) & (np.abs(v) <= 40)
    dsm[roof] = (38.0 - 8.0 * (v / 40.0) ** 2)[roof]
    dsm[(np.abs(u) <= 60) & (v < -40) & (v > -60)] = 10.0
    poly = [(10.0, 10.0), (240.0, 10.0), (240.0, 240.0), (10.0, 240.0)]
    d = ld.dome_stats({"dsm": dsm, "origin": (0.0, 250.0), "res": res}, poly, ground_m=0.0)
    assert abs(d["roof"]["length_m"] - 120) < 1.5 and abs(d["roof"]["width_m"] - 80) < 1.5
    assert abs((d["roof"]["bearing_deg"] % 180) - 70) < 1.0
    assert d["crown_m"] == pytest.approx(38.0, abs=0.2)
    assert d["eave_m"] == pytest.approx(30.0, abs=0.5)
    # The roof's own outline (Nov. 27): the roof cells' concave hull, not the
    # annex, and the same size as the roof
    from shapely.geometry import Polygon as _P
    ol = _P(d["outline_local"])
    assert ol.is_valid and ol.area == pytest.approx(120 * 80, rel=0.03)
    assert ol.centroid.distance(_P(poly).centroid) < 2.0


@pytest.mark.parametrize("rot", [30.0, -30.0, 75.0, 110.0, 160.0])
def test_bowl_profiles_point_along_the_reported_bearing(rot):
    # long_pos must run toward the reported bearing (0-180) so kits can tell
    # the ends apart: a field rotated rot degrees from east, with a 60 m stand
    # only past the end the bearing points to
    res, n = 0.5, 600
    x = (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(x, 300.0 - x)
    t = np.radians(rot)
    d = np.array([np.cos(t), np.sin(t)])
    if not 0.0 <= np.degrees(np.arctan2(d[0], d[1])) % 360.0 < 180.0:
        d = -d
    u = (X - 150) * d[0] + (Y - 150) * d[1]
    v = -(X - 150) * d[1] + (Y - 150) * d[0]
    dsm = np.full((n, n), 5.0, np.float32)
    out = (X >= 30) & (X <= 270) & (Y >= 30) & (Y <= 270)
    dsm[out] = 25.0
    dsm[(np.abs(u) <= 50) & (np.abs(v) <= 25)] = 4.0
    dsm[out & (u > 60) & (u < 90) & (np.abs(v) < 20)] = 65.0
    poly = [(30.0, 30.0), (270.0, 30.0), (270.0, 270.0), (30.0, 270.0)]
    b = ld.bowl_stats({"dsm": dsm, "origin": (0.0, 300.0), "res": res}, poly, ground_m=5.0, field_max_m=2.0)
    expect = np.degrees(np.arctan2(d[0], d[1])) % 180.0
    assert abs(b["field"]["bearing_deg"] - expect) < 1.0
    pos = [z for z in b["profiles"]["long_pos"]["p95_m"] if z is not None]
    neg = [z for z in b["profiles"]["long_neg"]["p95_m"] if z is not None]
    assert max(pos) == pytest.approx(60.0, abs=0.01) and max(neg) < 50.0


def test_bowl_profiles_ignore_single_cell_spikes():
    # LiDAR noise (birds, multipath) puts lone cells 100+ m up; the rake
    # profile must not follow them into a 150 m stand (Citizens Bank Park)
    grid, poly = _bowl_grid()
    dsm = grid["dsm"].copy()
    dsm[200, 300] = 160.0
    dsm[150, 200] = 160.0
    b = ld.bowl_stats({**grid, "dsm": dsm}, poly, ground_m=5.0, field_max_m=2.0)
    vals = [z for p in b["profiles"].values() for z in p["p95_m"] if z is not None]
    assert max(vals) < 41.0


def test_bowl_stats_outline_the_field_and_tabulate_the_stands():
    # The synthetic bowl: stands at 20 m all around, a 40 m canopy sector on
    # the field's north-northwest side
    grid, poly = _bowl_grid()
    b = ld.bowl_stats(grid, poly, ground_m=5.0, field_max_m=2.0)
    from shapely.geometry import Polygon
    f = Polygon(b["field_outline_local"])
    assert f.area == pytest.approx(100 * 50, rel=0.05), "the field's own shape, not a hull of the bowl"
    st = b["stands"]
    assert st["band_m"] == 4.0 and st["sectors"] == 24 and len(st["p90_m"][0]) == 24
    # Band 4 (16-20 m out) reaches the canopy, which starts 15 m past the sideline
    near = [h for h in st["p90_m"][4] if h is not None]
    assert min(near) == pytest.approx(20.0, abs=0.01) and max(near) == pytest.approx(40.0, abs=0.01)
    # The canopy is north-northwest of the field center (around 330 degrees,
    # sectors 21-22), not on the opposite side (around 150 degrees, sector 9)
    row = st["p90_m"][4]
    assert row[21] == pytest.approx(40.0) and row[22] == pytest.approx(40.0) and row[9] == pytest.approx(20.0)


def test_every_dossier_has_its_builder():
    # Dossiers are written by scripts/dossiers/<slug>.py, which keep the
    # sources and reasons in code; a hand-edited JSON would drift from them
    have = {p.stem for p in (REPO_ROOT / "scripts" / "dossiers").glob("*.py")}
    assert {p.stem for p in _dossiers()} <= have


def _measure50():
    import importlib.util
    spec = importlib.util.spec_from_file_location("measure50", REPO_ROOT / "scripts" / "50_landmark_measure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_bridge_ways_find_every_bridge_by_its_own_name():
    """50_landmark_measure profiles each bridge's OSM ways. It used to match
    only ways named "Tacony", so the batch 5 bridges got no profiles. Each
    bridge now matches its own name, and the Tacony-Palmyra keeps the same six
    ways its dossier was built from."""
    if not (REPO_ROOT / "data" / "raw" / "landmarks_osm.json").exists():
        pytest.skip("raw OSM snapshot not present")
    m = _measure50()
    idx = {e["slug"]: e for e in json.loads(m.INDEX.read_text())["entries"]}
    rad = lambda s: m.RADIUS_M.get(s, m.DEFAULT_RADIUS_M)
    tac = sorted(w["id"] for w in m.bridge_ways(idx["tacony_palmyra_bridge"], rad("tacony_palmyra_bridge"),
                                                  "tacony_palmyra_bridge"))
    assert tac == [43032037, 265732671, 265732672, 348786239, 490446589, 575990019]
    batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
    for slug in batches["bridges"]:
        ways = m.bridge_ways(idx[slug], rad(slug), slug)
        assert ways, slug
        pats = m.BRIDGE_NAMES[slug]
        for w in ways:
            t = w.get("tags", {})
            assert any(p in t.get("name", "") + t.get("bridge:name", "") for p in pats), (slug, w["id"])


def test_bridge_path_profile_follows_a_curved_way():
    """The chord profile samples a straight line between a way's two ends, so
    on a curved way (Girard Point's I-95 ramps) its middle bins read the river.
    profile_path bins along the polyline itself: on an L-shaped deck every bin
    reads the deck, and on a straight two-node way it matches the chord."""
    m = _measure50()
    res, n = 0.5, 400  # 200 m square, origin (0, 200), water at 0 m
    dsm = np.zeros((n, n), np.float32)
    x = (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(x, 200.0 - x)
    deck = ((np.abs(Y - 20) <= 4) & (X >= 20) & (X <= 180)) | ((np.abs(X - 180) <= 4) & (Y >= 20) & (Y <= 180))
    dsm[deck] = 30.0
    grid = {"dsm": dsm, "origin": (0.0, 200.0), "res": res}
    pts = [(20.0, 20.0), (180.0, 20.0), (180.0, 180.0)]
    path = m.profile_path(grid, pts)
    assert path["length_m"] == 320.0
    assert all(b["median_m"] == 30.0 for b in path["bins"]), path["bins"]
    chord = m.profile(grid, pts[0], pts[-1])
    assert any(b["median_m"] == 0.0 for b in chord["bins"])
    straight = m.profile_path(grid, pts[:2])
    assert straight["bins"] == m.profile(grid, pts[0], pts[1])["bins"]


def test_bridge_path_profile_records_the_ground():
    """profile_path given the classified-ground grid records each bin's
    median ground (None over water, where the grid has no ground)."""
    m = _measure50()
    res, n = 0.5, 200
    dsm = np.full((n, n), 25.0, np.float32)
    ground = np.full((n, n), np.nan, np.float32)
    ground[:, :40] = 12.0  # a bank along the first 20 m
    g = {"dsm": dsm, "origin": (0.0, 100.0), "res": res}
    gg = {"dsm": ground, "origin": (0.0, 100.0), "res": res}
    out = m.profile_path(g, [(0.0, 50.0), (100.0, 50.0)], ground=gg)
    assert out["bins"][0]["ground_m"] == 12.0 and out["bins"][5]["ground_m"] is None
    assert "ground_m" not in m.profile_path(g, [(0.0, 50.0), (100.0, 50.0)])["bins"][0]


def test_approach_decks_skip_bins_read_off_a_structure_overhead():
    """dossier_lib.approach_decks: where a walk's bin heights drop more than
    3 m from one bin to the next, the bins before were read off a deck
    overhead (the LiDAR surface sees the top one: a ramp under the main
    approach, a lower deck under the upper), so they're dropped and the deck
    runs straight from its start to the first bin after the drop (Betsy
    Ross's ramp RS, Girard Point's lower deck, Nov. 29)."""
    import importlib.util
    import sys

    sys.path.insert(0, str(REPO_ROOT / "scripts" / "dossiers"))
    spec = importlib.util.spec_from_file_location("dossier_lib", REPO_ROOT / "scripts" / "dossiers" / "dossier_lib.py")
    dl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dl)
    b = lambda s, med, g: {"s_m": s, "median_m": med, "max_m": med, "ground_m": g, "cells": 100}
    walk = {"end": "s0", "parent": None, "class": 9, "segments": [1], "names": ["RAMP"], "stop": "at_grade",
            "pts": [[-75.0, 40.0], [-75.001, 40.0]], "bin_m": 10.0,
            "bins": [b(5, 21.9, None), b(15, 21.8, None), b(25, 21.7, None), b(35, 6.3, 6.1), b(45, 6.2, 6.1)]}
    aps = dl.approach_decks("t", {"approaches": [walk]}, {"s0": {"width_m": 20.0, "lanes": 3, "top_navd88_m": 22.0}},
                            0.972, "concrete")
    k = aps[0]["knots"]["value"]
    assert k[0] == [0.0, 22.0] and [x[0] for x in k[1:]] == [35.0, 45.0]
    assert "overhead" in aps[0]["knots"]["note"]


def test_approach_decks_use_the_true_ground_on_an_embankment():
    # bins past an embankment's start carry ground_ref_m (the last true
    # ground, scripts/50_landmark_measure.py); the deck's ground knots use
    # it, so the deck descends with the road instead of dropping at the
    # abutment (Phase 4, Nov. 30)
    import importlib.util

    spec = importlib.util.spec_from_file_location("dl_emb", REPO_ROOT / "scripts" / "dossiers" / "dossier_lib.py")
    dl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dl)
    bins = [{"s_m": 10.0 * (k + 1), "median_m": m, "ground_m": g, "cells": 100, **({"ground_ref_m": 2.0} if k >= 2 else {})}
            for k, (m, g) in enumerate([(18.0, 2.0), (18.0, 2.0), (18.0, 17.8), (10.0, 9.8), (2.8, 2.7)])]
    walk = {"end": "s0", "parent": None, "class": 1, "segments": [1], "names": ["X"], "stop": "at_grade",
            "pts": [[-75.2, 39.9], [-75.199, 39.9]], "bins": bins, "bin_m": 10.0}
    out = dl.approach_decks("t", {"approaches": [walk]}, {"s0": {"width_m": 20.0, "lanes": 3, "top_navd88_m": 18.0}},
                            0.0, [1, 2, 3])
    gk = out[0]["ground_knots"]["value"]
    assert [g for _, g in gk] == [2.0, 2.0, 2.0, 2.0, 2.0]


def test_approach_decks_skip_an_overhead_deck_at_a_walks_end():
    # Platt's Penrose Avenue walk runs under I-95 just before it splits: its
    # last bins read the expressway 7 m overhead (a rise of more than 3 m
    # with no drop after it), and its branches then stepped down 7 m (Phase
    # 4, Nov. 30). Those bins are skipped and the parent ends at its
    # branches' first height, so parent and branches meet without a step.
    import importlib.util

    spec = importlib.util.spec_from_file_location("dl_ovh", REPO_ROOT / "scripts" / "dossiers" / "dossier_lib.py")
    dl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dl)
    mk = lambda meds, g=2.0: [{"s_m": 10.0 * k + 5.0, "median_m": m, "ground_m": g, "cells": 100} for k, m in enumerate(meds)]
    parent = {"end": "s0", "parent": None, "class": 2, "segments": [1], "names": ["P"], "stop": "diverge",
              "pts": [[-75.2, 39.9], [-75.199, 39.9]], "bins": mk([12.0, 11.6, 11.3, 17.9, 17.8, 17.6]), "bin_m": 10.0}
    kid = lambda n: {"end": "s0", "parent": 0, "class": 2, "segments": [n], "names": ["K"], "stop": "at_grade",
                     "pts": [[-75.199, 39.9], [-75.198, 39.9]], "bins": mk([10.4, 9.9, 9.5]), "bin_m": 10.0}
    out = dl.approach_decks("t", {"approaches": [parent, kid(2), kid(3)]},
                            {"s0": {"width_m": 20.0, "lanes": 3, "top_navd88_m": 12.3}}, 0.0, [1, 2, 3])
    pk = out[0]["knots"]["value"]
    assert all(z < 12.5 for _, z in pk), "the overhead bins are skipped"
    assert pk[-1] == [60.0, 10.4], "the parent ends at its branches' first height"
    assert out[1]["knots"]["value"][0][1] == 10.4


def test_ease_height_limits_the_deck_height_over_flat_ground_to_a_ramp():
    # the classified ground under an approach steps 2-4 m within 10 m at
    # fill edges and beside parallel ramps; the scene's ground is flat, so
    # the deck's height over it stepped too. ease_ground lowers the ground
    # knots where the height would change faster than 10%, keeping the ends
    import importlib.util

    spec = importlib.util.spec_from_file_location("dl_ease", REPO_ROOT / "scripts" / "dossiers" / "dossier_lib.py")
    dl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dl)
    knots = [[0.0, 20.0], [100.0, 18.0]]
    gk = [[s, 2.0 if s < 60 else 8.0] for s in range(0, 101, 10)]   # a 6 m ground step at 60 m
    out = dl.ease_ground(knots, gk, max_grade=0.10)
    ss = np.array([s for s, _ in out], float)
    h = np.interp(ss, [0, 100], [20, 18]) - np.array([g for _, g in out])
    assert np.all(np.abs(np.diff(h)) / np.diff(ss) <= 0.10 + 1e-9)
    assert out[0][1] == 2.0 and out[-1][1] == 8.0, "the ends keep their measured ground"
    # a smooth profile is left alone
    flat = [[s, 2.0] for s in range(0, 101, 10)]
    assert dl.ease_ground(knots, flat, max_grade=0.10) == flat


def test_ease_height_keeps_the_ends_when_they_need_a_steeper_ramp():
    # Betsy Ross's ramp RS must fall 19.7 m in 100 m (its bins all read the
    # deck overhead): no 10% profile joins its ends, so the limit becomes
    # the grade the ends need and the ends stay where they were measured
    import importlib.util

    spec = importlib.util.spec_from_file_location("dl_ease2", REPO_ROOT / "scripts" / "dossiers" / "dossier_lib.py")
    dl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dl)
    knots = [[0.0, 25.0], [100.0, 6.0]]
    gk = [[s, 5.0 if s < 50 else 3.0] for s in range(0, 101, 10)]
    out = dl.ease_ground(knots, gk, max_grade=0.10)
    assert out[0][1] == 5.0 and out[-1][1] == 3.0
