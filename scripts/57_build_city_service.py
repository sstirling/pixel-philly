"""Build the static files for the City service-vehicle layer (viewer/city.js).

The layer draws three kinds of City vehicles (plan and research:
docs/city_service_vehicles.md):
- trash trucks, on streets inside today's collection-day areas. Their routes
  are invented; only the area and the day come from City data.
- street sweepers, on today's SweepPHL blocks inside each block's two-hour
  window, during the season.
- plows, replaying the City's GPS log of treated segments (live/plows.json,
  written by worker/septa-live.js), looked up here by seg_id.

All three need the street network in map pixels, so this writes it once,
cut into square chunks the viewer loads only when they're on screen:

  output/philly/city/<version>/<build>/
    meta.json        chunk size, chunk list, kind codes, the service
                     calendar (config/city_service/calendar.json), credits
    streets/<cx>_<cy>.json
                     {"chunk": [cx, cy], "segs": [[seg_id, pts, fnode, tnode,
                       oneway, cls, trash, sweep], ...]}
    seg_chunks.json  {"<cx>_<cy>": [seg_id, ...]}: where to find a segment
                     the plow log names; loaded only during a snow event

Segment fields:
- pts: flat [x0, y0, x1, y1, ...] map px (integers), simplified by
  pixelphilly.transit.SIMPLIFY_PX like transit shapes
- fnode, tnode: the City's node ids at each end; segments sharing a node
  connect (the viewer walks this graph)
- oneway: 0 both ways, 1 from fnode to tnode only ("FT"), 2 tnode to fnode
  ("TF"), from the City's oneway field
- cls: the City's street class (1 expressway, 2-5 arterial to local, 6
  driveway, 9-10 ramps, 13 private); trails, walkways and the city boundary
  line (12, 14, 15, 18) aren't driven and are left out
- trash: [day, second day or null], weekdays 0 = Monday ... 5 = Saturday, from
  the collection-day polygon holding the segment's midpoint; null for
  expressways and ramps (classes 1, 9, 10), which have no curbside pickup,
  and for segments outside every polygon
- sweep: [even-side day, odd-side day, window start hour (9, 11 or 13)] from
  SweepPHL's broom routes joined on seg_id; null when not swept

A segment belongs to the chunk holding its midpoint. Vehicles the viewer
invents stay inside one chunk, so every chunk can be simulated on its own and
every viewer sees the same trucks.

Inputs (scripts/04t_fetch_city_service.py): data/raw/city_streets.geojson,
city_collection_days_{once,twice}.geojson, city_broom_routes.geojson; the
map's lon/lat -> px fit (output/philly/tiles/<version>/map.json).

Usage: uv run python scripts/57_build_city_service.py [--version v19] [--build YYYYMMDD]
Each build folder is written once; delete it to rebuild.
"""

import argparse
import json
import time
from collections import Counter, defaultdict
from datetime import date

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point, shape

from pixelphilly.projection import REPO_ROOT
from pixelphilly.sources import RAW
from pixelphilly.transit import SIMPLIFY_PX
from pixelphilly.versions import map_json, map_mpp

OUT_ROOT = REPO_ROOT / "output" / "philly" / "city"
CALENDAR = REPO_ROOT / "config" / "city_service" / "calendar.json"
# 4,096 px is 819 m at v19's 0.2 m/px: a screen or two zoomed in, and a few
# hundred segments per chunk in the denser neighborhoods
CHUNK_PX = 4096
DAYS = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5}
WINDOWS = {"9AM - 11AM": 9, "11AM - 1PM": 11, "1PM - 3PM": 13}
DRIVEN = {1, 2, 3, 4, 5, 6, 9, 10, 13}
NO_PICKUP = {1, 9, 10}  # expressways and ramps
ONEWAY = {"B": 0, "FT": 1, "TF": 2}


def window_start(text):
    """SweepPHL's Time field, e.g. "11AM - 1PM", as the window's start hour.
    Ten records read "1PM - 3PMl" (a typo in the City's data); trailing
    junk after the last "PM" is ignored rather than dropping those blocks."""
    t = (text or "").strip()
    if not t:
        return None
    if t not in WINDOWS:
        cut = t.rfind("PM")
        t = t[: cut + 2] if cut >= 0 else t
    return WINDOWS.get(t)


def day_code(text):
    return DAYS.get((text or "").strip().upper())


def collection_index(once, twice):
    """(polygons, STRtree, [(day, second day)]) for the collection-day
    layers. Twice-a-week polygons come first, so a midpoint on a shared edge
    gets the twice-a-week schedule (the stricter one)."""
    polys, days = [], []
    for layer in (twice, once):
        for f in layer["features"]:
            p = f["properties"]
            d = day_code(p.get("COLLDAY"))
            if d is None or not f.get("geometry"):
                continue
            polys.append(shape(f["geometry"]))
            days.append((d, day_code(p.get("SECONDARY_RUBBISH_DAY"))))
    return polys, STRtree(polys), days


def trash_days(lon, lat, polys, tree, days):
    pt = Point(lon, lat)
    for i in tree.query(pt):
        if polys[i].covers(pt):
            d, d2 = days[i]
            return [d, d2]
    return None


def sweep_lookup(broom):
    """seg_id -> [even day, odd day, window start]. A block listed twice (the
    City's layer has a few duplicates) keeps its first record."""
    out = {}
    for f in broom["features"]:
        p = f["properties"]
        sid = p.get("SEG_ID")
        start = window_start(p.get("Time"))
        even, odd = day_code(p.get("EVEN_SIDE_DAY")), day_code(p.get("ODD_SIDE_DAY"))
        if even is None and odd is None:
            # "Day" alone ("MON", or "TUE - THU" for split sides)
            parts = [day_code(x) for x in str(p.get("Day") or "").split("-")]
            parts = [x for x in parts if x is not None]
            if parts:
                even, odd = parts[0], parts[-1]
        if sid is None or start is None or (even is None and odd is None) or sid in out:
            continue
        out[int(sid)] = [even, odd, start]
    return out


def simplify_px(xy):
    line = LineString(xy)
    coords = np.asarray(line.simplify(SIMPLIFY_PX, preserve_topology=False).coords)
    if len(coords) < 2:
        coords = np.asarray([xy[0], xy[-1]])
    return [int(round(v)) for v in coords.ravel()]


def build_segments(streets, fit, polys, tree, days, sweeps):
    """Every driven segment as a chunk row, plus counts for the report."""
    from pixelphilly.viewer_geo import lonlat_to_px

    rows, counts = [], Counter()
    for f in streets["features"]:
        p, g = f["properties"], f.get("geometry")
        cls = p.get("class")
        if not g or g["type"] != "LineString" or cls not in DRIVEN:
            counts["skipped (not driven)"] += 1
            continue
        lonlat = np.asarray(g["coordinates"], float)[:, :2]
        x, y = lonlat_to_px(fit, lonlat[:, 0], lonlat[:, 1])
        pts = simplify_px(np.column_stack([x, y]))
        # The midpoint along the line in lon/lat picks the polygon; along it
        # in px picks the chunk (the two agree to well under a pixel)
        mid = LineString(lonlat).interpolate(0.5, normalized=True)
        mid_px = LineString(np.column_stack([x, y])).interpolate(0.5, normalized=True)
        trash = None if cls in NO_PICKUP else trash_days(mid.x, mid.y, polys, tree, days)
        seg_id = int(p["seg_id"])
        sweep = sweeps.get(seg_id)
        counts["segments"] += 1
        counts["with trash day"] += trash is not None
        counts["swept"] += sweep is not None
        rows.append({"chunk": (int(mid_px.x // CHUNK_PX), int(mid_px.y // CHUNK_PX)),
                     "row": [seg_id, pts, int(p["fnode_"]), int(p["tnode_"]), ONEWAY.get(p.get("oneway"), 0),
                             int(cls), trash, sweep]})
    return rows, counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="v19")
    ap.add_argument("--build", default=date.today().strftime("%Y%m%d"),
                    help="build folder name (default: today, YYYYMMDD)")
    args = ap.parse_args()
    t0 = time.time()

    meta_map = json.loads(map_json(args.version).read_text())
    if meta_map["version"] != args.version:
        raise SystemExit(f"{map_json(args.version)} says version {meta_map['version']}, not {args.version}")
    out = OUT_ROOT / args.version / args.build
    if out.exists():
        raise SystemExit(f"{out} exists; each build is written once (delete it to rebuild)")

    load = lambda name: json.loads((RAW / name).read_text())  # noqa: E731
    polys, tree, days = collection_index(load("city_collection_days_once.geojson"),
                                         load("city_collection_days_twice.geojson"))
    sweeps = sweep_lookup(load("city_broom_routes.geojson"))
    rows, counts = build_segments(load("city_streets.geojson"), meta_map["fit"], polys, tree, days, sweeps)
    counts["broom blocks with no centerline match"] = len(set(sweeps) - {r["row"][0] for r in rows})

    chunks = defaultdict(list)
    for r in rows:
        chunks[r["chunk"]].append(r["row"])
    (out / "streets").mkdir(parents=True)
    index = {}
    for (cx, cy), segs in sorted(chunks.items()):
        segs.sort(key=lambda s: s[0])
        key = f"{cx}_{cy}"
        (out / "streets" / f"{key}.json").write_text(
            json.dumps({"chunk": [cx, cy], "segs": segs}, separators=(",", ":")))
        index[key] = [s[0] for s in segs]
    (out / "seg_chunks.json").write_text(json.dumps(index, separators=(",", ":")))

    calendar = json.loads(CALENDAR.read_text())
    meta = {
        "map_version": args.version,
        "build": args.build,
        "built": date.today().isoformat(),
        "meters_per_pixel": map_mpp(args.version),
        "chunk_px": CHUNK_PX,
        "chunks": sorted(index),
        "fields": ["seg_id", "pts", "fnode", "tnode", "oneway", "cls", "trash", "sweep"],
        "days": ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
        "calendar": calendar,
        "sources": {
            "streets": "City of Philadelphia, Street_Centerline",
            "collection_days": "City of Philadelphia, PickupPHL_CollectionBoundary (layers 1 and 2)",
            "sweeping": "City of Philadelphia, Broom_Routes_SweepPHL",
        },
        "credit": "City service vehicles: City of Philadelphia (collection days, SweepPHL, PlowPHL)",
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=1))

    size = sum(p.stat().st_size for p in out.rglob("*.json"))
    per = [len(v) for v in index.values()]
    print(f"{out.relative_to(REPO_ROOT)}: {len(index)} chunks, {size / 1e6:.1f} MB "
          f"(segments per chunk: median {int(np.median(per))}, max {max(per)}); {time.time() - t0:.0f} s")
    for k, v in counts.items():
        print(f"  {k}: {v:,}")


if __name__ == "__main__":
    main()
