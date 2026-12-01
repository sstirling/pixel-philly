"""The region frames the modeled landmarks change, and a ring of control
frames around them (v19 landmarks Phase 4, Nov. 30).

A region's "landmarks3d" list (config/<region>.json) changes only the frames
its models reach on screen (pixelphilly.landmark_regions: prisms, tubes,
roof facets, the replaced ground and the bridge decks' photo paint-out).
After 05_build_scene.py, those frames are the ones to render again; the
control ring (their unlisted 8-neighbors) is rendered too, as a check that
nothing else moved (the v18 rule: a frame counts as changed at 5,000 px or
more).

Writes output/landmarks/phase4/frames.json:
  {region: {"frames": [...], "controls": [...], "by_landmark": {slug: [...]}}}
and prints, per region, the comma list for 06_render.py --only.

Usage: uv run python scripts/54_landmark_frames.py [region ...]
"""

import argparse
import json

from pixelphilly import landmark_regions as lr
from pixelphilly.projection import REPO_ROOT, load_config

OUT = REPO_ROOT / "output" / "landmarks" / "phase4" / "frames.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("regions", nargs="*", help="default: every region with a landmarks3d list")
    args = ap.parse_args()
    regions = args.regions or [r for r in lr.region_names() if load_config(r).get("landmarks3d")]
    out = {}
    for region in regions:
        slugs = load_config(region).get("landmarks3d") or []
        by = {s: lr.regions_for(s).get(region, []) for s in slugs}
        frames = sorted({f for v in by.values() for f in v})
        controls = lr.control_ring(frames, lr._setup(region)[2])
        out[region] = {"frames": frames, "controls": controls, "by_landmark": by}
        print(f"{region}: {len(slugs)} landmarks, {len(frames)} frames, {len(controls)} controls")
        print(f"  --only {','.join(frames)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("->", OUT)


if __name__ == "__main__":
    main()
