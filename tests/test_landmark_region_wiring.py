"""v19 landmarks Phase 4 (Nov. 30): the region flags the landmark spots never
ran with, made to leave the modeled landmark bridges alone.

- "bridge_shadows" (scripts/05_build_scene.py) fills dark river near motorway
  bridge spans. The landmark bridges keep the photo's shadow on purpose
  (bridges.photo_shadow), so their spans are left out and the fill zone
  stays off their painted-out decks.
- The water-level bridge bands and deck masks (bridges.lines_for) assume a
  deck at y = 0. On a landmark bridge the photo deck has been painted out to
  river, so its lines are clipped out there, as the v18 structures' are."""

import importlib.util

from shapely.geometry import LineString, Point, box

from pixelphilly import bridges
from pixelphilly.projection import REPO_ROOT, load_config, local_frame


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build_scene = _load("build_scene_p4", "05_build_scene.py")


def test_shadow_zone_leaves_out_landmark_spans_and_their_decks():
    water = box(-2000, -500, 2000, 500)
    corr = box(0, 0, 0, 0)
    ours = LineString([(-1500, -400), (-1500, 400)])      # a v18 bridge's span: filled
    theirs = LineString([(1500, -400), (1500, 400)])      # a landmark bridge's span: left alone
    skip = theirs.buffer(20)                              # its painted-out deck plan
    zone = build_scene.shadow_zone([ours, theirs], water, corr, skip)
    assert zone.contains(Point(-1450, 0))
    assert not zone.intersects(Point(1450, 0)) and not zone.intersects(Point(1500, 0))
    # without landmarks the zone is what it was: both spans
    both = build_scene.shadow_zone([ours, theirs], water, corr)
    assert both.contains(Point(1450, 0)) and both.contains(Point(-1450, 0))
    assert build_scene.shadow_zone([theirs], water, corr, skip) is None


def test_landmark_corridor_is_empty_without_the_flag():
    cfg = load_config("atlas_lm_platt_bridge")
    frame = local_frame(cfg)
    assert bridges.landmark_corridor_for({**cfg, "landmarks3d": []}, frame).is_empty
    plan = bridges.landmark_corridor_for(cfg, frame)
    assert not plan.is_empty


def test_band_lines_skip_the_landmark_bridges_painted_out_deck():
    cfg = load_config("atlas_lm_platt_bridge")
    frame = local_frame(cfg)
    plan = bridges.landmark_corridor_for(cfg, frame)
    inner = plan.buffer(-0.5)
    lines = bridges.lines_for(cfg, frame)
    assert lines, "the spot has street and bridge lines"
    assert not any(ln.intersects(inner) for ln, _ in lines)
    # without the flag the photo deck's lines are there
    bare = bridges.lines_for({**cfg, "landmarks3d": []}, frame)
    assert any(ln.intersects(inner) for ln, _ in bare)


def test_tiled_build_keeps_every_landmark_facet_and_tube_that_meets_a_tile():
    # Regions build in render tiles (main_tiled); each tile takes the facets
    # and tubes within its reach. A landmark cut by a reach edge must keep
    # every piece that crosses into it. facets_in_reach tests vertices, so a
    # facet triangle crossing a reach narrower than itself would be missed;
    # real reaches are a 4 x 4 frame tile grown 360 m (TILE_REACH_M), over a
    # kilometer across with rounded corners, against deck triangles of tens
    # of meters, so the reaches here are half the landmark and a 400 m band.
    from shapely.geometry import MultiPoint, Polygon

    from pixelphilly import landmarks3d

    cfg = load_config("south_lidar")
    frame = local_frame(cfg)
    for slug in ("girard_point_bridge", "betsy_ross_bridge"):
        res = landmarks3d.built_for({"name": f"t_tiles_{slug}", "landmarks3d": [slug]}, frame)[slug]
        x0, y0, x1, y1 = MultiPoint([p[:2] for f in res["facets"] for t in f["t"] for p in t]).bounds
        cx = (x0 + x1) / 2
        for reach in (box(x0 - 10, y0 - 10, cx, y1 + 10), box(cx, y0 - 10, x1 + 10, y1 + 10),
                      box(cx - 200, y0 - 10, cx + 200, y1 + 10)):  # a band across the middle
            kept = {id(f) for f in build_scene.facets_in_reach(res["facets"], reach)}
            for f in res["facets"]:
                meets = any(Polygon([p[:2] for p in t]).buffer(0).intersects(reach) for t in f["t"])
                assert not meets or id(f) in kept, slug
            kept_t = {id(t) for t in build_scene.tubes_in_reach(res["tubes"], reach)}
            for t in res["tubes"]:
                if LineString([p[:2] for p in t["pts"]]).buffer(t["r"]).intersects(reach):
                    assert id(t) in kept_t, slug
