"""Which v18 regions draw each modeled landmark, and which of their frames it
touches (pixelphilly.landmark_regions; v19 landmarks Phase 4, Nov. 30).

A landmark belongs in every region whose kept frame lattice holds any frame
its model reaches on screen: its prisms, tubes and roof facets, plus the
ground it changes (its plan, and the bridge decks' photo paint-out). The
lattices reach past each region's bbox, so a bbox test isn't enough."""

import json

import pytest
from shapely.geometry import box

from pixelphilly import landmark_regions as lr
from pixelphilly.projection import REPO_ROOT, Frame

INDEX = REPO_ROOT / "config" / "landmarks" / "index.json"


def test_frames_touching_lists_frames_whose_box_meets_the_shape():
    frames = [Frame(0, 0, 0, 0, 100), Frame(1, 0, 100, 0, 100), Frame(2, 0, 200, 0, 100)]
    shape = box(150, 10, 160, 20)
    assert lr.frames_touching(shape, frames) == ["frame_01_00"]
    assert lr.frames_touching(box(90, 10, 110, 20), frames) == ["frame_00_00", "frame_01_00"]
    assert lr.frames_touching(box(400, 0, 500, 10), frames) == []


@pytest.fixture(scope="module")
def owners():
    return {s: lr.regions_for(s) for s in ("connecting_railroad_bridge", "tacony_palmyra_bridge",
                                            "girard_point_bridge", "city_hall", "falls_bridge")}


def test_straddling_bridges_belong_to_both_regions(owners):
    assert {"south_lidar", "north_lidar"} <= set(owners["connecting_railroad_bridge"])
    assert {"south_lidar", "southwest"} <= set(owners["girard_point_bridge"])
    # Scale-dependent: at v18's 0.293 m/px Tacony-Palmyra also reached an
    # east_riverfront frame; at v19's 0.2 the finer lattice keeps it in
    # lower_northeast alone (Dec. 1)
    assert "lower_northeast" in owners["tacony_palmyra_bridge"]


def test_each_region_lists_the_frames_the_model_reaches(owners):
    frames = owners["city_hall"]["south_lidar"]
    assert frames and all(f.startswith("frame_") for f in frames)
    assert len(frames) < 12, "City Hall reaches a handful of frames, not a whole region"


def test_the_v18_point_owner_is_always_an_owner(owners):
    idx = {e["slug"]: e for e in json.loads(INDEX.read_text())["entries"]}
    for slug, regs in owners.items():
        assert idx[slug]["region"] in regs, slug


def test_index_records_every_modeled_landmarks_regions():
    batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
    modeled = {s for b in batches.values() for s in b}
    idx = {e["slug"]: e for e in json.loads(INDEX.read_text())["entries"]}
    assert len(modeled) == 47
    for slug in modeled:
        assert idx[slug].get("regions"), f"{slug}: no regions in the index"
        assert idx[slug]["region"] in idx[slug]["regions"]


def test_region_configs_list_exactly_their_landmarks():
    # The configs and the index can't drift apart: a region lists every
    # modeled landmark the index gives it, and nothing else
    from pixelphilly.projection import load_config

    batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
    modeled = {s for b in batches.values() for s in b}
    want = {}
    for e in json.loads(INDEX.read_text())["entries"]:
        if e["slug"] in modeled:
            for r in e["regions"]:
                want.setdefault(r, set()).add(e["slug"])
    for region in lr.region_names():
        got = set(load_config(region).get("landmarks3d") or [])
        assert got == want.get(region, set()), region


def test_control_ring_is_the_unlisted_neighbors():
    frames = [Frame(c, r, c * 100, r * 100, 100) for c in range(4) for r in range(4)]
    ring = lr.control_ring(["frame_01_01"], frames)
    assert "frame_01_01" not in ring and len(ring) == 8
    assert set(lr.control_ring(["frame_00_00", "frame_01_00"], frames)) == \
        {"frame_02_00", "frame_00_01", "frame_01_01", "frame_02_01"}


def test_frames_by_region_unions_each_regions_landmarks():
    out = lr.frames_by_region(["connecting_railroad_bridge", "city_hall"])
    assert set(out["south_lidar"]) >= set(lr.regions_for("city_hall")["south_lidar"])
    assert set(out["north_lidar"]) == set(lr.regions_for("connecting_railroad_bridge")["north_lidar"])
