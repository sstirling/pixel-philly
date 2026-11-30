"""scripts/50_landmark_measure.py --approaches: walking a bridge's approach
roads out from its deck's ends along the City street centerlines, and cutting
each walk where the road reaches grade or the LiDAR ends (Nov. 29)."""

import importlib.util

import numpy as np

from pixelphilly.projection import REPO_ROOT

spec = importlib.util.spec_from_file_location("m50", REPO_ROOT / "scripts" / "50_landmark_measure.py")
m50 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m50)


def _seg(i, f, t, pts, cls=1):
    return {"id": i, "fnode": f, "tnode": t, "pts": np.array(pts, float), "cls": cls, "name": f"seg {i}"}


def test_walk_follows_connected_segments_outward_from_the_deck_end():
    # deck ends at x = 0 heading +x; a two-segment road continues, drawn
    # against the walk's direction in the data (tnode -> fnode)
    segs = [_seg(1, 10, 11, [[-50, 0], [100, 0]]), _seg(2, 12, 11, [[300, 0], [100, 0]])]
    walks = m50.walk_streets(segs, (0.0, 0.0), (1.0, 0.0), 20.0, max_m=2000.0)
    assert len(walks) == 1
    w = walks[0]
    assert w["segments"] == [1, 2] and w["stop"] == "osm_end"
    assert np.allclose(w["pts"][0], [0, 0]) and np.allclose(w["pts"][-1], [300, 0])


def test_walk_splits_where_the_road_does():
    segs = [_seg(1, 10, 11, [[-50, 0], [100, 0]]),
            _seg(2, 11, 12, [[100, 0], [300, 30]]),     # bears left, still outward
            _seg(3, 11, 13, [[100, 0], [300, -30]]),    # bears right
            _seg(4, 11, 14, [[100, 0], [100, 200]])]    # a cross street: 90 degrees, not followed
    walks = m50.walk_streets(segs, (0.0, 0.0), (1.0, 0.0), 20.0, max_m=2000.0)
    assert walks[0]["stop"] == "diverge" and walks[0]["segments"] == [1]
    kids = [w for w in walks if w.get("parent") == 0]
    assert sorted(w["segments"][0] for w in kids) == [2, 3]
    assert all(np.allclose(w["pts"][0], [100, 0]) for w in kids)


def test_walk_takes_each_carriageway_crossing_the_deck_end():
    # a divided road: two one-way centerlines 12 m apart both cross the end
    segs = [_seg(1, 10, 11, [[-50, 6], [200, 6]]), _seg(2, 20, 21, [[200, -6], [-50, -6]]),
            _seg(3, 30, 31, [[-50, 40], [200, 40]])]   # beyond the deck's half width: not a start
    walks = m50.walk_streets(segs, (0.0, 0.0), (1.0, 0.0), 20.0, max_m=2000.0)
    assert sorted(w["segments"][0] for w in walks) == [1, 2]


def test_walk_stops_at_the_cap():
    segs = [_seg(1, 10, 11, [[-50, 0], [5000, 0]])]
    w = m50.walk_streets(segs, (0.0, 0.0), (1.0, 0.0), 20.0, max_m=2000.0)[0]
    assert w["stop"] == "cap" and np.allclose(w["pts"][-1], [2000, 0])


def test_cut_at_grade_and_lidar_end():
    b = lambda med, g, cells=100: {"median_m": med, "ground_m": g, "cells": cells}
    # over water (no ground), then falling to within 1 m of the ground
    bins = [b(40, None), b(30, 5.0), b(12, 5.0), b(5.8, 5.0), b(5.2, 5.0)]
    assert m50.cut_at_grade(bins) == (3, "at_grade")
    # the LiDAR runs out (3 bins with no cells in a row)
    bins = [b(40, 5.0), b(38, 5.0), b(None, None, 0), b(None, None, 0), b(None, None, 0)]
    assert m50.cut_at_grade(bins) == (2, "lidar_end")
    # never reaches grade
    assert m50.cut_at_grade([b(40, 5.0), b(39, 5.0)]) == (None, None)


def test_walks_from_one_end_never_share_a_segment():
    # both carriageways join a shared node past the deck end (a divided road
    # merging), then split again: each segment past it belongs to one walk
    segs = [_seg(1, 10, 50, [[-50, 6], [100, 0]]), _seg(2, 20, 50, [[-50, -6], [100, 0]]),
            _seg(3, 50, 60, [[100, 0], [300, 20]]), _seg(4, 50, 70, [[100, 0], [300, -20]])]
    walks = m50.walk_streets(segs, (0.0, 0.0), (1.0, 0.0), 20.0, max_m=2000.0)
    used = [sg for w in walks for sg in w["segments"]]
    assert sorted(used) == [1, 2, 3, 4]
