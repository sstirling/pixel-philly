"""src/pixelphilly/versions.py: which files and which scale belong to a map version."""

import pytest

from pixelphilly import versions as ver
from pixelphilly.projection import REPO_ROOT, V18_MPP

PHILLY = REPO_ROOT / "output" / "philly"


def test_paths_follow_the_version():
    assert ver.map_json("v18") == PHILLY / "tiles" / "v18" / "map.json"
    assert ver.frozen_json("v18") == PHILLY / "FROZEN_v18.json"
    assert ver.overlays_dir("v18") == PHILLY / "overlays" / "v18"
    assert ver.map_json("v19") == PHILLY / "tiles" / "v19" / "map.json"
    assert ver.frozen_json("v19") == PHILLY / "FROZEN_v19.json"
    assert ver.overlays_dir("v19") == PHILLY / "overlays" / "v19"


def test_archived_working_folder_is_used_when_it_exists(tmp_path):
    (tmp_path / "south_lidar_v18").mkdir()
    (tmp_path / "south_lidar").mkdir()
    assert ver.working_dir(tmp_path, "south_lidar", "v18") == tmp_path / "south_lidar_v18"
    # No archived folder for the newest version: its files are in the plain folder
    assert ver.working_dir(tmp_path, "south_lidar", "v19") == tmp_path / "south_lidar"


@pytest.mark.skipif(not ver.map_json("v18").exists(), reason="v18 map not on this machine")
def test_v18_scale():
    assert ver.map_mpp("v18") == V18_MPP


@pytest.mark.skipif(not (ver.map_json("v19").exists() and ver.map_json("v18").exists()),
                    reason="v18 and v19 maps not on this machine")
def test_v19_scale_from_configs_agrees_with_the_map_itself():
    # The configs say 0.2; map_mpp also checks that against the two maps' own
    # lon/lat fits, so a later config change can't silently relabel v19
    assert ver.map_mpp("v19") == 0.2
    assert ver.measured_mpp("v19") == pytest.approx(0.2, rel=1e-3)
    assert ver.measured_mpp("v18") == pytest.approx(V18_MPP, rel=1e-9)
