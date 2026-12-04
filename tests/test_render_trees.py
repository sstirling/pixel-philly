"""Tree tints in render/render.js are stable per tree.

Each tree's tint comes from a hash of its own position, so adding or dropping
one tree (a landmark that replaces a woods tree, a fix pass, the v19 rebuild)
must leave every other tree's pixels byte-identical. Before Dec. 1, 2026, the
tints came from one shared random sequence in list order, and dropping the
first tree retinted every later one (docs/landmarks.md, "Tree tints")."""

import json
import shutil

import numpy as np
import pytest
from PIL import Image, ImageFilter

from pixelphilly.browser_render import Renderer
from pixelphilly.projection import REPO_ROOT, IsoCamera, load_config

SIZE = 256
GRAY = (128, 128, 128)
REL = "output/_test_render_trees"


@pytest.fixture(scope="module")
def root():
    """A 4 x 4 grid of trees 12 m apart on a flat gray aerial, no buildings.
    The spacing keeps canopies (radius 2 to 3 m) from overlapping on screen."""
    root = REPO_ROOT / REL
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    Image.new("RGB", (64, 64), GRAY).save(root / "ground.png")
    cfg = load_config("oldcity")
    cam = IsoCamera.from_config(cfg)
    sx, sy = cam.world_to_screen(np.array([0.0]), np.array([0.0]), 3.0)
    mpp = cfg["camera"]["meters_per_pixel"]
    half = SIZE / 2
    frame = {"name": "f", "col": 0, "row": 0,
             "left": (float(sx[0]) - half) * mpp, "right": (float(sx[0]) + half) * mpp,
             "top": -(float(sy[0]) - half) * mpp, "bottom": -(float(sy[0]) + half) * mpp}
    base = json.loads((REPO_ROOT / "data" / "processed" / "oldcity_scene.json").read_text())
    # Off-grid decimals so the hash sees positions like the real inventory's
    trees = [[-18 + 12 * i + 0.37 * j, -18 + 12 * j + 0.21 * i, 2.0 + 0.25 * ((i + j) % 4)]
             for i in range(4) for j in range(4)]
    scene = {"name": "t", "camera": base["camera"], "meters_per_pixel": mpp, "frame_px": SIZE, "frames": [frame],
             "ground": {"image": f"{REL}/ground.png", "extent_m": [-100, -100, 100, 100],
                        "uv_poly": {"u": [0.005, 0, 0.5, 0, 0, 0], "v": [0, 0.005, 0.5, 0, 0, 0]}},
             "buildings": []}
    for name, ts in {"all": trees, "drop_first": trees[1:], "only_first": trees[:1], "none": [],
                     "reversed": trees[::-1]}.items():
        (root / f"{name}.json").write_text(json.dumps({**scene, "trees": ts}))
    yield root
    shutil.rmtree(root, ignore_errors=True)


def _render(name):
    with Renderer(f"{REL}/{name}.json", SIZE) as r:
        return np.asarray(r.frame(0, "color")).astype(int)


def test_dropping_one_tree_leaves_the_others_identical(root):
    all_trees = _render("all")
    dropped = _render("drop_first")
    # The dropped tree's own footprint, from rendering it alone, plus 2 px of
    # antialiasing
    alone = np.abs(_render("only_first") - _render("none")).max(axis=2) > 0
    assert alone.sum() > 50, "the first tree is in frame"
    near = np.asarray(Image.fromarray(alone.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    diff = np.abs(all_trees - dropped).max(axis=2) > 0
    assert diff.any(), "dropping a tree changes its own pixels"
    assert not (diff & ~near).any(), f"{int((diff & ~near).sum())} px of other trees changed"


def test_tree_order_does_not_change_tints(root):
    assert np.array_equal(_render("all"), _render("reversed"))
