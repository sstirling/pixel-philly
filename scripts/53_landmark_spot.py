"""Write a 0.2 m/px landmark spot config, config/atlas_lm_<slug>.json
(Phase 3 of docs/landmarks_phase3_plan.md; the pilot spots were written by
hand and this reproduces them).

A spot is a square about 500 m on a side (--size) centered on the
landmark: the centroid of its dossier footprint (config/landmarks/<slug>.json)
or, before there is a dossier, its point in config/landmarks/index.json.
The building settings (shapes, facades, imagery zoom, ground filter, wall
tint, default height, outlier ratio) are copied from the region that owns
the landmark (index.json "region"), so the spot draws like the map around
it; the camera is the map's at 0.2 m/px. max_height_m is 80 m, or for
towers the dossier's total height rounded up to the next 20 m (City Hall
167 m -> 180, One Liberty 297 m -> 300, as in the pilot).

Usage: uv run python scripts/53_landmark_spot.py second_bank            # print
       uv run python scripts/53_landmark_spot.py --write second_bank ...  # write
       uv run python scripts/53_landmark_spot.py --write --size 900 girard_point_bridge
       uv run python scripts/53_landmark_spot.py --write --top 220 psfs   # taller neighbors
"""

import argparse
import json
import math
import sys

from shapely.geometry import MultiPolygon, Polygon

from pixelphilly.projection import REPO_ROOT

SPOT_M = 500.0     # spot side, meters
MIN_TOP_M = 80.0   # max_height_m floor (the pilot spots' value for low landmarks)
TOP_STEP_M = 20.0
COPIED = ["imagery_zoom", "default_building_height_m", "ground_filter", "wall_tint", "height_outlier_ratio",
          "building_shapes", "facades"]
CAMERA = {"meters_per_pixel": 0.2, "frame_px": 1024}
M_PER_DEG_LAT = 110540.0
M_PER_DEG_LON_EQ = 111320.0


def index_entry(slug):
    entries = json.loads((REPO_ROOT / "config" / "landmarks" / "index.json").read_text())["entries"]
    return {e["slug"]: e for e in entries}[slug]


def dossier(slug):
    p = REPO_ROOT / "config" / "landmarks" / f"{slug}.json"
    return json.loads(p.read_text()) if p.exists() else None


def center_of(slug):
    """(lon, lat): the dossier footprint's centroid, else the index point."""
    d = dossier(slug)
    if d:
        fp = d["footprint"]
        rings = fp["polygons"] if "polygons" in fp else [fp["polygon"]]
        polys = [Polygon(r[0] if isinstance(r[0][0], list) else r) for r in rings]
        c = MultiPolygon(polys).centroid if len(polys) > 1 else polys[0].centroid
        return c.x, c.y
    e = index_entry(slug)
    return e["lon"], e["lat"]


def top_of(slug):
    d = dossier(slug)
    if not d or "height_total_m" not in d.get("dims", {}):
        return MIN_TOP_M
    h = d["dims"]["height_total_m"]["value"]
    return max(MIN_TOP_M, math.ceil(h / TOP_STEP_M) * TOP_STEP_M)


def spot_config(slug, size_m=SPOT_M, top_m=None):
    e = index_entry(slug)
    region = json.loads((REPO_ROOT / "config" / f"{e['region']}.json").read_text())
    lon, lat = center_of(slug)
    half_lat = size_m / 2 / M_PER_DEG_LAT
    half_lon = size_m / 2 / (M_PER_DEG_LON_EQ * math.cos(math.radians(lat)))
    cam = region["camera"]
    cfg = {
        "name": f"atlas_lm_{slug}",
        "label": f"v19 landmark spot: {e['name']} (kit {e['kit']}), Phase 3",
        "bbox_wgs84": [round(lon - half_lon, 5), round(lat - half_lat, 5), round(lon + half_lon, 5), round(lat + half_lat, 5)],
        "camera": {"view_bearing_deg": cam["view_bearing_deg"], "elevation_deg": cam["elevation_deg"], **CAMERA},
        "max_height_m": int(max(top_of(slug), top_m or 0)),
    }
    for k in COPIED:
        if k in region:
            cfg[k] = region[k]
    cfg["clip_frames_to_area"] = True
    cfg["landmarks3d"] = [slug]
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--size", type=float, default=SPOT_M, help="spot side in meters (default 500)")
    ap.add_argument("--write", action="store_true", help="write config/atlas_lm_<slug>.json")
    ap.add_argument("--force", action="store_true", help="overwrite an existing spot config")
    ap.add_argument("--top", type=float, help="raise max_height_m to at least this, for a spot with taller neighbors "
                                             "than its landmark (PSFS beside 1234 Market)")
    a = ap.parse_args()
    for slug in a.slugs:
        cfg = spot_config(slug, a.size, a.top)
        out = REPO_ROOT / "config" / f"atlas_lm_{slug}.json"
        text = json.dumps(cfg, indent=2) + "\n"
        if not a.write:
            print(text)
            continue
        if out.exists() and not a.force:
            print(f"exists, not overwritten (use --force): {out}")
            continue
        out.write_text(text)
        print("wrote", out)


if __name__ == "__main__":
    sys.exit(main())
