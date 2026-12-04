"""Build the building-occlusion pyramid the live transit layer uses to hide
vehicles behind buildings (viewer/transit.js), for one map version.

Every frame was also rendered in "mask" mode (scripts/06_render.py --mode
mask): buildings and bridge cables white, everything else black, with the
map's own camera. Vehicles run at street level, so wherever a building pixel
covers the spot a vehicle is on, that building is in front of it: the viewer
draws the vehicles, then erases them wherever this mask is white.

The masks are joined exactly as the version's illustration was (the same
regions in the same precedence order, from output/philly/FROZEN_<version>.json,
on the lattice at that version's meters per pixel), so a mask pixel lines up
with the map pixel it describes. The result goes in its own folder,
output/philly/overlays/<version>/; the frozen tiles are not touched.

Which masks (verified Dec. 3 by frame names and counts against each region's
lattice, not assumed):
- v18: output/<region>_v18/ (the v19 rebuild moved v18's working folders
  there on Dec. 1). Landmark Phase 4 (Nov. 30) re-rendered a few v18 masks
  with the new landmarks and kept the originals in masks_pre_landmarks/;
  those originals are what the frozen v18 drawing shows, so they win.
- v19 (and any version whose folders weren't archived): output/<region>/masks/.
Each region's mask folder must hold exactly its lattice's frames at the
version's scale, so a folder from the other version is refused even though
frame names like frame_06_10 exist in both.

Output: output/philly/overlays/<version>/occlusion.dzi + occlusion_files/<level>/<col>_<row>.png
  1-bit PNG, 512 px tiles. Only the top KEEP_LEVELS levels are kept: below
  that, vehicles are drawn as dots, which aren't hidden.

Usage: uv run python scripts/36_build_occlusion.py [--version v18] [--dry-run]
"""

import argparse
import importlib.util
import json
import shutil
import time

import pyvips
from PIL import Image

from pixelphilly import versions
from pixelphilly.projection import REPO_ROOT, area_setup, load_config
from pixelphilly.regions import union_lattice

_spec = importlib.util.spec_from_file_location("build_tiles", REPO_ROOT / "scripts" / "16_build_tiles.py")
build_tiles = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_tiles)

DEFAULT_VERSION = "v18"
KEEP_LEVELS = 3  # full, 1/2 and 1/4 resolution


def paths(version):
    return {"frozen": versions.frozen_json(version), "map_json": versions.map_json(version),
            "out": versions.overlays_dir(version)}


# v18's paths, as before --version existed
_V18 = paths(DEFAULT_VERSION)
FROZEN, MAP_JSON, OUT = _V18["frozen"], _V18["map_json"], _V18["out"]


def mask_dirs(area, version):
    """Folders to look in for a frame's mask, first match wins."""
    folder = versions.working_dir(REPO_ROOT / "output", area, version)
    dirs = [folder / "masks"]
    # Only v18 predates the landmarks; a later version's masks include them
    if version == "v18" and (folder / "masks_pre_landmarks").is_dir():
        dirs.insert(0, folder / "masks_pre_landmarks")
    return dirs


def mask_path(area, frame, version=DEFAULT_VERSION):
    dirs = mask_dirs(area, version)
    for d in dirs:
        p = d / f"{frame.name}.png"
        if p.exists():
            return p
    return dirs[-1] / f"{frame.name}.png"


def plan(version):
    """The union lattice of the version's regions at its scale, checked against
    its map.json and FROZEN manifest; exits on any mismatch."""
    p = paths(version)
    frozen = json.loads(p["frozen"].read_text())
    meta = json.loads(p["map_json"].read_text())
    mpp = versions.map_mpp(version)
    names = frozen["regions_in_precedence_order"]
    # The configs carry the newest scale (0.2 since Dec. 1), so pin the camera
    # to the version's own scale before laying out its lattice
    cfgs = [load_config(n) for n in names]
    cfgs = [{**c, "camera": {**c["camera"], "meters_per_pixel": mpp}} for c in cfgs]
    lattices = [(c["name"], area_setup(c)[2]) for c in cfgs]
    u = union_lattice(lattices)
    size = cfgs[0]["camera"]["frame_px"]
    width, height = u["cols"] * size, u["rows"] * size
    # The mask must sit on exactly the version's canvas
    if [u["x0"], u["y0"]] != meta["lattice_origin_px"] or (width, height) != (meta["width"], meta["height"]):
        raise SystemExit(f"union {width}x{height} at ({u['x0']}, {u['y0']}) doesn't match {version} "
                         f"{meta['width']}x{meta['height']} at {meta['lattice_origin_px']}")
    if u["counts"] != frozen["cells_per_region"]:
        raise SystemExit(f"cells per region {u['counts']} differ from {version}'s {frozen['cells_per_region']}")
    # Each region's mask folder holds its whole lattice (every frame was
    # rendered in mask mode), and frame names repeat across versions, so
    # an exact name match is what tells the two versions' folders apart
    for name, frames in lattices:
        folder = mask_dirs(name, version)[-1]
        have = {q.stem for q in folder.glob("frame_*.png")}
        want = {f.name for f in frames}
        if have != want:
            raise SystemExit(f"{folder} has {len(have)} masks but {name}'s {version} lattice has {len(want)} "
                             f"frames ({len(want - have)} missing, {len(have - want)} not in the lattice); "
                             "is this the other version's folder?")
    missing = [(a, f.name) for a, f in u["cells"].values() if not mask_path(a, f, version).exists()]
    sample = mask_path(*next(iter(u["cells"].values())), version)
    if not missing and Image.open(sample).size != (size, size):
        raise SystemExit(f"{sample} is {Image.open(sample).size}, not {size} x {size}")
    return {"u": u, "size": size, "width": width, "height": height, "mpp": mpp, "regions": names,
            "cells": len(u["cells"]), "missing": missing}


def info(version, levels, width, height):
    return {"map_version": version, "dzi": "occlusion.dzi", "levels": levels,
            "tile_size": 512, "width": width, "height": height,
            "meaning": "white = a building (or bridge cable) is drawn here; vehicles under white are hidden",
            "source": f"output/<region>/masks/<frame>.png (06_render.py --mode mask), joined in {version}'s region order"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default=DEFAULT_VERSION, help="map version (default v18)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    version = args.version
    out = paths(version)["out"]

    p = plan(version)
    u, size, width, height, missing = p["u"], p["size"], p["width"], p["height"], p["missing"]
    folders = sorted({str(mask_dirs(a, version)[0].relative_to(REPO_ROOT)) for a in p["regions"]})
    print(f"{version} at {p['mpp']} m/px: union {width:,} x {height:,} px, {p['cells']} cells; "
          f"masks missing: {len(missing)}")
    print(f"  masks from: {', '.join(folders)}")
    print(f"  output: {out.relative_to(REPO_ROOT)}/occlusion.dzi")
    if missing:
        raise SystemExit(f"missing masks, e.g. {missing[:3]}; render them with 06_render.py --mode mask")
    if args.dry_run:
        return
    if (out / "occlusion.dzi").exists():
        raise SystemExit(f"{out} already built")
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    # Mask frames are antialiased on their edges; 50% is the boundary the
    # alignment check uses too. Cells no area provides stay black (no building).
    img = build_tiles.union_layer(u, size, lambda a, f: mask_path(a, f, version)).extract_band(0)
    binary = (img > 127).ifthenelse(255, 0).cast("uchar")
    binary.dzsave(str(out / "occlusion"), tile_size=512, overlap=0, layout="dz",
                  suffix=".png[bitdepth=1,compression=9]")
    levels = sorted(int(q.name) for q in (out / "occlusion_files").iterdir() if q.name.isdigit())
    top = levels[-1]
    for lv in levels:
        if lv <= top - KEEP_LEVELS:
            shutil.rmtree(out / "occlusion_files" / str(lv))
    files = list((out / "occlusion_files").rglob("*.png"))
    meta = info(version, list(range(top - KEEP_LEVELS + 1, top + 1)), width, height)
    (out / "occlusion.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"occlusion: levels {meta['levels']}, {len(files)} tiles, "
          f"{sum(f.stat().st_size for f in files) / 1e6:.0f} MB, {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
