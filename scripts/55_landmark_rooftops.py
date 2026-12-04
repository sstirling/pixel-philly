"""Measure the rooftop structures and parapets on each landmark model's flat
roofs from the 2022 LiDAR (v19 landmarks, Dec. 1).

For each landmark this builds the bare model (landmarks3d.build_one with
rooftops=False, so earlier results don't feed back), finds its flat roofs
(pixelphilly.landmark_rooftops.flat_caps: fixed-color tops of 150 m2 or more
left exposed, bridge decks excluded) and reads the area's 0.5 m LiDAR grid
(data/processed/<area>_lidar_grid.npz, PASDA 7154) over each:
  - structures: cells more than 1.5 m above the roof's own height, 1.5 m or
    more in from its edge and from anything the model already stands on it,
    as polygons of 8 m2 or more with their median height above the roof
    (landmark_rooftops.structures). Masses too big or tall to be rooftop
    boxes are listed as "skipped" for review, not added;
  - parapets: the rise of the roof's edge band over the roof
    (landmark_rooftops.parapet_rise), kept from 0.5 to 3 m.

Writes output/landmarks/measure/<slug>_rooftops.json. The dossier scripts
(scripts/dossiers/<slug>.py, through dossier_lib.write) put the results in
the config's "rooftops" block; landmarks3d.build_one adds them to the model.
Raw files are only read.

Usage: uv run python scripts/55_landmark_rooftops.py [slug ...]   (default: every modeled landmark)
"""

import argparse
import json
import sys
from datetime import datetime, timezone

import numpy as np

from pixelphilly import landmark_rooftops as rt
from pixelphilly import landmarks3d as lm
from pixelphilly.bridges import npz_window
from pixelphilly.projection import REPO_ROOT, load_config, local_frame

MEASURE = REPO_ROOT / "output" / "landmarks" / "measure"
PAD_M = 4.0


def lonlat_ring(frame, poly):
    lon, lat = frame.to_wgs84(*np.asarray(poly.exterior.coords).T)
    return [[round(float(a), 7), round(float(b), 7)] for a, b in zip(lon, lat)]


def measure(slug) -> dict:
    m = json.loads((MEASURE / f"{slug}.json").read_text())
    area = m["area"]
    frame = local_frame(load_config(area))
    grid = REPO_ROOT / "data" / "processed" / f"{area}_lidar_grid.npz"
    built = lm.build_one(slug, frame, rooftops=False)
    caps = rt.flat_caps(built["buildings"], built["facets"])
    out = {"slug": slug, "area": area, "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "source": "https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154",
           "method": __doc__.split("Writes")[0].strip(), "caps": [], "structures": [], "parapets": [],
           "skipped": []}
    for cap in caps:
        minx, miny, maxx, maxy = cap["outline"].bounds
        w = npz_window(grid, "dsm", (minx - PAD_M, miny - PAD_M, maxx + PAD_M, maxy + PAD_M), 0.5)
        if w is None:
            continue
        dsm, origin = w["dsm"].astype(np.float32), w["origin"]
        got, skipped = rt.structures(cap["poly"], dsm, origin, 0.5)
        par = rt.parapet_rise(cap["outline"], dsm, origin, 0.5)
        pt = cap["poly"].representative_point()
        at = [round(float(c), 7) for c in frame.to_wgs84(pt.x, pt.y)]
        out["caps"].append({"id": cap["id"], "z_m": cap["z"], "exposed_m2": round(cap["poly"].area, 1),
                            "at": at, "structures": len(got), "parapet_m": None if par is None else round(par, 2)})
        for poly, h, a in got:
            out["structures"].append({"cap": cap["id"], "ring": lonlat_ring(frame, poly), "h_m": round(h, 2),
                                      "area_m2": round(a, 1)})
        if par is not None:
            out["parapets"].append({"cap": cap["id"], "at": at, "h_m": round(par, 2)})
        for s in skipped:
            out["skipped"].append({"cap": cap["id"], "ring": lonlat_ring(frame, s["poly"]), "h_m": round(s["h"], 2),
                                   "area_m2": round(s["area"], 1), "reason": s["reason"]})
    MEASURE.mkdir(parents=True, exist_ok=True)
    (MEASURE / f"{slug}_rooftops.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{slug}: {len(caps)} flat roofs, {len(out['structures'])} structures, "
          f"{len(out['parapets'])} parapets, {len(out['skipped'])} skipped", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    args = ap.parse_args()
    if args.slugs:
        slugs = args.slugs
    else:
        batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
        slugs = [s for v in batches.values() for s in v]
    bad = []
    for slug in slugs:
        try:
            measure(slug)
        except Exception as e:  # one landmark's failure shouldn't stop the rest; reported at the end
            bad.append((slug, repr(e)))
            print(f"{slug}: FAILED {e!r}", file=sys.stderr, flush=True)
    if bad:
        raise SystemExit(f"{len(bad)} failed: {', '.join(s for s, _ in bad)}")


if __name__ == "__main__":
    main()
