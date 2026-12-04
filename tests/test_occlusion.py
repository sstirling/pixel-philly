"""scripts/36_build_occlusion.py: the mask pyramid lines up with v18."""

import json

import numpy as np
import pytest
from PIL import Image

from pixelphilly.projection import REPO_ROOT, area_setup, load_config
from pixelphilly.regions import union_lattice

OUT = REPO_ROOT / "output" / "philly" / "overlays" / "v18"


@pytest.mark.skipif(not (OUT / "occlusion.json").exists(), reason="occlusion pyramid not built on this machine")
def test_full_resolution_tiles_match_the_mask_frames():
    info = json.loads((OUT / "occlusion.json").read_text())
    frozen = json.loads((REPO_ROOT / "output" / "philly" / "FROZEN_v18.json").read_text())
    names = frozen["regions_in_precedence_order"]
    # the v18 lattice (0.293 m/px); the region configs are at v19's 0.2 since Dec. 1
    from pixelphilly.projection import V18_MPP

    def v18(cfg):
        return {**cfg, "camera": {**cfg["camera"], "meters_per_pixel": V18_MPP}}

    u = union_lattice([(n, area_setup(v18(load_config(n)))[2]) for n in names])
    top = max(info["levels"])
    rng = np.random.default_rng(1)
    cells = list(u["cells"].items())
    checked = 0
    for i in rng.choice(len(cells), 6, replace=False):
        (c, r), (area, frame) = cells[i]
        # The pyramid was built from the v18 masks. v19 landmarks Phase 4
        # (Nov. 30) re-rendered some frames' masks with the landmarks and kept
        # the v18 ones in masks_pre_landmarks/, so compare against those.
        # v19 (Dec. 1) moved each region's v18 working folder to output/<area>_v18/
        folder = REPO_ROOT / "output" / f"{area}_v18"
        if not folder.exists():
            folder = REPO_ROOT / "output" / area
        path = folder / "masks_pre_landmarks" / f"{frame.name}.png"
        if not path.exists():
            path = folder / "masks" / f"{frame.name}.png"
        src = np.asarray(Image.open(path).convert("L")) > 127
        if not src.any():
            continue
        size = src.shape[0]
        got = np.zeros_like(src)
        per = size // info["tile_size"]
        for dy in range(per):
            for dx in range(per):
                t = Image.open(OUT / "occlusion_files" / str(top) / f"{c * per + dx}_{r * per + dy}.png").convert("L")
                got[dy * 512:(dy + 1) * 512, dx * 512:(dx + 1) * 512] = np.asarray(t) > 127
        assert (got == src).all(), (area, frame.name)
        checked += 1
    assert checked >= 3


# ---- --version (Dec. 3): v19 gets its own pyramid; v18's paths and masks stay as they were

import importlib.util

_spec = importlib.util.spec_from_file_location("build_occlusion", REPO_ROOT / "scripts" / "36_build_occlusion.py")
occ = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(occ)

PHILLY = REPO_ROOT / "output" / "philly"
HAVE_V18 = (PHILLY / "FROZEN_v18.json").exists() and (REPO_ROOT / "output" / "south_lidar_v18" / "masks").is_dir()
HAVE_V19 = (PHILLY / "FROZEN_v19.json").exists() and (PHILLY / "tiles" / "v19" / "map.json").exists()


def test_v18_defaults_are_todays_paths():
    assert occ.FROZEN == PHILLY / "FROZEN_v18.json"
    assert occ.MAP_JSON == PHILLY / "tiles" / "v18" / "map.json"
    assert occ.OUT == PHILLY / "overlays" / "v18"
    assert occ.paths("v18") == {"frozen": occ.FROZEN, "map_json": occ.MAP_JSON, "out": occ.OUT}


def test_v19_paths():
    assert occ.paths("v19") == {"frozen": PHILLY / "FROZEN_v19.json",
                                "map_json": PHILLY / "tiles" / "v19" / "map.json",
                                "out": PHILLY / "overlays" / "v19"}


def test_info_names_the_version():
    i18 = occ.info("v18", [15, 16, 17], 82944, 89088)
    assert i18["map_version"] == "v18" and "v18's region order" in i18["source"]
    i19 = occ.info("v19", [15, 16, 17], 120832, 131072)
    assert i19["map_version"] == "v19" and "v19's region order" in i19["source"]
    assert (i19["width"], i19["height"]) == (120832, 131072)


@pytest.mark.skipif(not HAVE_V18, reason="v18 working folders not on this machine")
def test_v18_reads_the_archived_v18_masks():
    # Dec. 1 moved each region's v18 folder to output/<region>_v18; the plain
    # output/<region>/masks are v19's now. Landmark Phase 4 (Nov. 30) re-rendered
    # a few v18 masks with landmarks and kept the originals, which match the
    # frozen v18 drawing, in masks_pre_landmarks/.
    dirs = occ.mask_dirs("south_lidar", "v18")
    assert dirs == [REPO_ROOT / "output" / "south_lidar_v18" / "masks_pre_landmarks",
                    REPO_ROOT / "output" / "south_lidar_v18" / "masks"]
    assert occ.mask_dirs("northwest", "v18") == [REPO_ROOT / "output" / "northwest_v18" / "masks"]


@pytest.mark.skipif(not HAVE_V19, reason="v19 not on this machine")
def test_v19_reads_the_plain_mask_folders():
    assert occ.mask_dirs("south_lidar", "v19") == [REPO_ROOT / "output" / "south_lidar" / "masks"]


@pytest.mark.skipif(not HAVE_V18, reason="v18 not on this machine")
def test_v18_plan_matches_the_v18_canvas():
    # Same checks as --dry-run: the union lattice at v18's scale is v18's
    # canvas, the cell counts are FROZEN_v18's and every mask folder holds
    # exactly its region's lattice frames (not the other version's)
    p = occ.plan("v18")
    assert (p["width"], p["height"]) == (82944, 89088)
    assert p["missing"] == []
    assert p["cells"] == sum(json.loads((PHILLY / "FROZEN_v18.json").read_text())["cells_per_region"].values())


@pytest.mark.skipif(not HAVE_V19, reason="v19 not on this machine")
def test_v19_plan_matches_the_v19_canvas():
    p = occ.plan("v19")
    assert (p["width"], p["height"]) == (120832, 131072)
    assert p["missing"] == []
    assert p["cells"] == sum(json.loads((PHILLY / "FROZEN_v19.json").read_text())["cells_per_region"].values())


@pytest.mark.skipif(not (HAVE_V18 and HAVE_V19), reason="v18 and v19 not on this machine")
def test_the_other_versions_mask_folder_is_refused(monkeypatch):
    # Frame names repeat across versions, so only the lattice match catches this
    monkeypatch.setattr(occ, "mask_dirs", lambda area, version: [REPO_ROOT / "output" / f"{area}_v18" / "masks"])
    with pytest.raises(SystemExit, match="other version's folder"):
        occ.plan("v19")
