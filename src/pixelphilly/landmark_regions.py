"""Which v18 regions draw each modeled landmark, and which of their frames
its model reaches (v19 landmarks Phase 4, Nov. 30).

A region config's "landmarks3d" list must hold every landmark that changes
any of its kept frames; nothing filters the list by the region's bbox
(landmarks3d.active_slugs), so a bridge crossing a region line is listed in
both regions and drawn the same in each (all regions share one projection
origin, so a shared frame sees the same model).

What a landmark changes on screen: its prisms, tubes and roof facets
(landmarks3d.landmark_zones), plus the ground it alters at z = 0: its plan
(the replaced footprints and any ground decal) and its bridge decks' photo
paint-out (landmarks3d.bridge_deck_plan). The frame lattices reach past each
region's bbox (scripts/49_landmark_index.py's Owner), so ownership is read
off the lattices, not the bboxes.

Used by scripts/49_landmark_index.py (the index's "regions"), the region
configs' test, and scripts/54_landmark_frames.py (the frames to render)."""

import json
from functools import lru_cache

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from .projection import REPO_ROOT, area_setup, load_config

FROZEN = REPO_ROOT / "output" / "philly" / "FROZEN_v18.json"


def region_names() -> list:
    """The twelve map regions, in the v18 build's precedence order."""
    return json.loads(FROZEN.read_text())["regions_in_precedence_order"]


@lru_cache(maxsize=None)
def _setup(region):
    return area_setup(load_config(region))


def _ground_to_screen(geom, cam):
    """A local-m plan at z = 0 as a screen-space polygon (union of parts)."""
    polys = getattr(geom, "geoms", [geom])
    out = []
    for p in polys:
        if p.is_empty:
            continue
        e, n = np.asarray(p.exterior.coords).T
        x, y = cam.world_to_screen(e, n, np.zeros_like(e))
        out.append(Polygon(zip(np.asarray(x), np.asarray(y))).buffer(0))
    return unary_union(out) if out else Polygon()


@lru_cache(maxsize=None)
def screen_shape(slug):
    """Everything the landmark changes on screen, in the shared screen space
    (pixels, before any region's frame offset)."""
    from . import landmarks3d

    frame, cam, _ = _setup(region_names()[0])  # one origin and camera for all regions
    cfg = {"name": f"_regions_{slug}", "landmarks3d": [slug]}
    solid, members = landmarks3d.landmark_zones(cfg, frame, cam, 0.0, 0.0)
    built = landmarks3d.built_for(cfg, frame)
    res = built[slug]
    ground = [_ground_to_screen(landmarks3d.bridge_deck_plan(built), cam)]
    plan = res.get("plan")
    if plan is not None and not plan.is_empty:
        ground.append(_ground_to_screen(plan, cam))
    parts = [g for g in [solid, members, *ground] if g is not None and not g.is_empty]
    return unary_union(parts)


def frames_touching(shape, frames) -> list:
    """Names of the frames whose screen box meets the shape, in lattice order."""
    return [f.name for f in frames if shape.intersects(box(f.x0, f.y0, f.x0 + f.size, f.y0 + f.size))]


def regions_for(slug) -> dict:
    """{region: [frame names]} for every region whose kept lattice holds a
    frame the landmark reaches, in precedence order."""
    shape = screen_shape(slug)
    out = {}
    for region in region_names():
        names = frames_touching(shape, _setup(region)[2])
        if names:
            out[region] = names
    return out


def frames_by_region(slugs) -> dict:
    """{region: sorted frame names} every listed landmark reaches."""
    out = {}
    for slug in slugs:
        for region, names in regions_for(slug).items():
            out.setdefault(region, set()).update(names)
    return {r: sorted(v) for r, v in out.items()}


def control_ring(names, frames) -> list:
    """The kept frames bordering the named ones (8-neighbors) that aren't
    named themselves: the frames a landmark build must leave unchanged,
    rendered as a check (scripts/54_landmark_frames.py)."""
    have = {(f.col, f.row): f.name for f in frames}
    named = {(f.col, f.row) for f in frames if f.name in set(names)}
    ring = {(c + dc, r + dr) for c, r in named for dc in (-1, 0, 1) for dr in (-1, 0, 1)} - named
    return sorted(have[k] for k in ring if k in have)
