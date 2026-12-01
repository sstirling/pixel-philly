"""Measure a landmark's shapes on the 2022 LiDAR and the 2024 aerial, for its
dossier (Phase 0 step 4 of docs/landmarks_plan.md).

For every L&I building footprint and every OSM building / building:part
outline within a radius of the landmark's point (config/landmarks/index.json),
this records:
  - heights above ground from the area's LiDAR grid
    (data/processed/<area>_lidar_grid.npz): 50th/90th/99th percentile and
    maximum, over the 0.5 m cells inside the outline, above the median
    classified-ground level in a 3-15 m ring around it
    (pixelphilly.landmark_dossier.height_stats);
  - the roof color in the 2024 City 3-inch aerial (cached zoom-19 tiles,
    data/raw/imagery/CityImagery_2024_3in/19/<y>_<x>.jpg): the median of the
    pixels inside, after dropping the darkest quarter (shadows);
  - for stadiums and the arena, the bowl's shape on the LiDAR
    (pixelphilly.landmark_dossier.bowl_stats): the field's rectangle, level
    and axis, its own outline, a table of stand heights by distance band
    from that outline and compass sector, and rake profiles; for the
    arena, the roof's rectangle, eave, crown and curve (dome_stats);
  - for bridges, a profile along each OSM bridge way: per 10 m bin, the
    median and maximum surface height within 6 m of the centerline (the
    maximum catches a thin arch rib or lift tower the median misses).

Dossier values measured this way cite the dataset (PASDA 7154 for the LiDAR,
the City imagery service for the aerial) and name this script and its output
in a note; rerunning the script reproduces them. Raw files are only read.

Writes output/landmarks/measure/<slug>.json.

Usage: uv run python scripts/50_landmark_measure.py city_hall [more slugs] [--radius 150]
       uv run python scripts/50_landmark_measure.py betsy_ross_bridge --approaches
"""

import argparse
import json
from datetime import datetime, timezone

import numpy as np
from PIL import Image
from shapely.geometry import Point, Polygon, shape

from pixelphilly import landmark_dossier as ld
from pixelphilly.bridges import npz_window
from pixelphilly.landmark_dossier import BRIDGE_KITS
from pixelphilly.lidar import RES_M
from pixelphilly.projection import REPO_ROOT, load_config, local_frame
from pixelphilly.sources import RAW

INDEX = REPO_ROOT / "config" / "landmarks" / "index.json"
OUT = REPO_ROOT / "output" / "landmarks" / "measure"
TILES = RAW / "imagery" / "CityImagery_2024_3in" / "19"
Z = 19
SOURCES = {
    "lidar": "https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154",
    "aerial": "https://tiles.arcgis.com/tiles/fLeGjb7u4uXqeF9q/arcgis/rest/services/CityImagery_2024_3in/MapServer",
    "footprints": "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/LI_BUILDING_FOOTPRINTS/FeatureServer/0",
    "osm": "https://www.openstreetmap.org/copyright",
}
# Default search radius per structure, meters: big sites need more
RADIUS_M = {"lincoln_financial_field": 220, "citizens_bank_park": 220, "xfinity_mobile_arena": 160,
            "boathouse_row": 380, "art_museum": 160, "tacony_palmyra_bridge": 700,
            # Bridges: a way qualifies if any of its nodes is this close to the
            # index point, so long crossings whose point sits on one approach
            # need room to reach the river span
            "betsy_ross_bridge": 700, "girard_point_bridge": 700, "platt_bridge": 600,
            "university_ave_bridge": 250, "strawberry_mansion_bridge": 300, "falls_bridge": 250,
            "connecting_railroad_bridge": 300}
DEFAULT_RADIUS_M = 120
# The OSM name (or bridge:name) text that marks each bridge's own ways in
# data/raw/landmarks_osm.json: roadway, rail and man_made=bridge outlines all
# carry it. Matching by name keeps neighbors out (the Girard Avenue Bridge
# beside the Connecting Railway Bridge; I-95's approaches at Girard Point).
# The Connecting Railway's tracks are unnamed, so only its outline (OSM way
# 657414356, "Pennsylvania Railroad, Connecting Railway Bridge") matches.
BRIDGE_NAMES = {
    "tacony_palmyra_bridge": ["Tacony"],
    "betsy_ross_bridge": ["Betsy Ross"],
    "girard_point_bridge": ["Girard Point"],
    # Platt's approach carriageways are tagged only "Penrose Avenue"
    "platt_bridge": ["Platt", "Penrose Avenue"],
    "university_ave_bridge": ["University Avenue Bridge"],
    "strawberry_mansion_bridge": ["Strawberry Mansion"],
    "falls_bridge": ["Falls Bridge"],
    "connecting_railroad_bridge": ["Connecting Railway"],
}
# The LiDAR area to measure on when it isn't the index's owning region: the
# Tacony-Palmyra is owned by east_riverfront's frame lattice, but that area's
# grid stops at -75.045; lower_northeast's grid covers the whole bridge.
# Checked Nov. 28 by sampling 21 points along each bridge's OSM outline:
# north_lidar's grid has no cells on the Falls Bridge (upper_north_lidar has
# all 21), and south_lidar covers only 11 of 21 on the Connecting Railway
# Bridge (north_lidar has all 21)
LIDAR_AREA = {"tacony_palmyra_bridge": "lower_northeast", "falls_bridge": "upper_north_lidar",
              "connecting_railroad_bridge": "north_lidar"}
RING_PAD_M = 20.0
BOWL_KITS = ("stadium_bowl", "arena_dome")
PROFILE_BIN_M = 10.0
PROFILE_HALF_M = 6.0

_tiles = {}


def tile(x, y):
    if (x, y) not in _tiles:
        p = TILES / f"{y}_{x}.jpg"
        _tiles[(x, y)] = np.asarray(Image.open(p).convert("RGB")) if p.exists() else None
    return _tiles[(x, y)]


def aerial_rgb(ring_lonlat):
    """Median lit roof color inside a lon/lat ring, from the cached tiles;
    None when a tile it needs isn't cached."""
    lon, lat = np.array(ring_lonlat).T
    px, py = ld.merc_px(lon, lat, Z)
    x0, x1 = int(px.min() // 256), int(px.max() // 256)
    y0, y1 = int(py.min() // 256), int(py.max() // 256)
    mosaic = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256, 3), np.uint8)
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            t = tile(tx, ty)
            if t is None:
                return None
            mosaic[(ty - y0) * 256:(ty - y0 + 1) * 256, (tx - x0) * 256:(tx - x0 + 1) * 256] = t
    c0, r0 = int(px.min()) - x0 * 256, int(py.min()) - y0 * 256
    c1, r1 = int(np.ceil(px.max())) - x0 * 256, int(np.ceil(py.max())) - y0 * 256
    sub = mosaic[r0:r1 + 1, c0:c1 + 1]
    poly = list(zip(px - x0 * 256 - c0, py - y0 * 256 - r0))
    return ld.polygon_rgb(sub, poly)


def outlines(slug, entry, area_cfg, radius):
    """(kind, id, props, lon/lat ring) for L&I footprints and OSM outlines
    within radius of the point; the largest ring of a multipolygon."""
    pt = Point(entry["lon"], entry["lat"])
    deg = radius / 85_000.0  # generous: a degree of longitude is ~85 km here
    near = pt.buffer(deg)
    out = []
    fc = json.loads((RAW / f"{area_cfg['name']}_buildings.geojson").read_text())
    for f in fc["features"]:
        g = shape(f["geometry"])
        if not g.intersects(near):
            continue
        poly = max(g.geoms, key=lambda q: q.area) if g.geom_type == "MultiPolygon" else g
        p = f["properties"]
        out.append(("li", p.get("objectid"), {k: p.get(k) for k in ("bin", "address", "building_name", "approx_hgt",
                                                                       "max_hgt", "base_elevation")},
                    [list(c) for c in poly.exterior.coords]))
    for e in json.loads((RAW / "landmarks_osm.json").read_text())["elements"]:
        t = e.get("tags", {})
        if e["type"] != "way" or "geometry" not in e or not ("building" in t or "building:part" in t):
            continue
        ring = [[q["lon"], q["lat"]] for q in e["geometry"]]
        if len(ring) < 4 or ring[0] != ring[-1] or not Polygon(ring).intersects(near):
            continue
        keep = {k: v for k, v in t.items() if k.startswith(("building", "roof", "height", "min_height", "name"))}
        out.append(("osm", e["id"], keep, ring))
    return out


def bridge_ways(entry, radius, slug=None):
    """The bridge's own OSM ways (BRIDGE_NAMES) with a node within radius."""
    pats = BRIDGE_NAMES[slug or entry["slug"]]
    pt = Point(entry["lon"], entry["lat"]).buffer(radius / 85_000.0)
    ways = []
    for e in json.loads((RAW / "landmarks_osm.json").read_text())["elements"]:
        t = e.get("tags", {})
        if e["type"] == "way" and "geometry" in e and (t.get("bridge") or t.get("man_made") == "bridge") \
                and any(p in t.get("name", "") + t.get("bridge:name", "") for p in pats):
            line = [(q["lon"], q["lat"]) for q in e["geometry"]]
            if any(pt.contains(Point(p)) for p in line):
                ways.append(e)
    return ways


def profile(grid, a, b):
    """Median and max surface height (NAVD88 m) per bin along a -> b (local m)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    v = np.array([-u[1], u[0]])
    dsm, (west, north), res = grid["dsm"], grid["origin"], grid["res"]
    H, W = dsm.shape
    rows = []
    for s in np.arange(0.0, L, PROFILE_BIN_M):
        zs = []
        for ds in np.arange(0, PROFILE_BIN_M, res):
            for dt in np.arange(-PROFILE_HALF_M, PROFILE_HALF_M + 1e-9, res):
                x, y = a + u * (s + ds) + v * dt
                c, r = int((x - west) / res), int((north - y) / res)
                if 0 <= r < H and 0 <= c < W and np.isfinite(dsm[r, c]):
                    zs.append(float(dsm[r, c]))
        rows.append({"s_m": round(float(s + PROFILE_BIN_M / 2), 1),
                     "median_m": round(float(np.median(zs)), 2) if zs else None,
                     "max_m": round(float(np.max(zs)), 2) if zs else None, "cells": len(zs)})
    return {"length_m": round(L, 1), "bin_m": PROFILE_BIN_M, "half_width_m": PROFILE_HALF_M, "bins": rows}


def profile_path(grid, pts, ground=None, side=False):
    """profile() along a polyline (local m) instead of its chord: each sample
    steps along the way itself, with the cross-section square to the segment
    it falls on. Curved ways (Girard Point's I-95 decks) need this; the chord
    cuts across the river. A two-node way gives profile()'s bins exactly.
    With the classified-ground grid, each bin also gets ground_m, its median
    ground (None where there is none, over water): bridge_spans measures
    heights over land from it.

    side=True (approach walks, Phase 4): each bin also gets side_ground_m,
    the terrain beside the road: per side, the 25th percentile of the ground
    SIDE_BAND_M from the centerline; the higher side counts. On fill both
    sides are below the road; on a hillside only one is, and the uphill side
    is the terrain the road meets. None where neither side has ground."""
    P = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    keep = seg > 1e-9
    starts = np.concatenate([[0.0], np.cumsum(seg[keep])])
    P = np.vstack([P[:1], P[1:][keep]])
    L = float(starts[-1])
    dsm, (west, north), res = grid["dsm"], grid["origin"], grid["res"]
    H, W = dsm.shape
    gd = ground["dsm"] if ground is not None else None
    gw, gn = ground["origin"] if ground is not None else (0.0, 0.0)
    rows = []
    for s in np.arange(0.0, L, PROFILE_BIN_M):
        zs, gs = [], []
        for ds in np.arange(0, PROFILE_BIN_M, res):
            t = s + ds
            i = min(int(np.searchsorted(starts, t, side="right")) - 1, len(P) - 2)
            a, b = P[i], P[i + 1]
            u = (b - a) / np.linalg.norm(b - a)
            v = np.array([-u[1], u[0]])
            for dt in np.arange(-PROFILE_HALF_M, PROFILE_HALF_M + 1e-9, res):
                x, y = a + u * (t - starts[i]) + v * dt
                c, r = int((x - west) / res), int((north - y) / res)
                if 0 <= r < H and 0 <= c < W and np.isfinite(dsm[r, c]):
                    zs.append(float(dsm[r, c]))
                if gd is not None:
                    gc, gr = int((x - gw) / res), int((gn - y) / res)
                    if 0 <= gr < gd.shape[0] and 0 <= gc < gd.shape[1] and np.isfinite(gd[gr, gc]):
                        gs.append(float(gd[gr, gc]))
        row = {"s_m": round(float(s + PROFILE_BIN_M / 2), 1),
               "median_m": round(float(np.median(zs)), 2) if zs else None,
               "max_m": round(float(np.max(zs)), 2) if zs else None, "cells": len(zs)}
        if gd is not None:
            row["ground_m"] = round(float(np.median(gs)), 2) if gs else None
            if side:
                row["side_ground_m"] = _side_ground(gd, (gw, gn), res, P, starts, s)
        rows.append(row)
    return {"length_m": round(L, 1), "bin_m": PROFILE_BIN_M, "half_width_m": PROFILE_HALF_M, "bins": rows}


SIDE_BAND_M = (16.0, 60.0)  # side_ground_m: past a wide road's edge, within an embankment's reach


def _side_ground(gd, origin, res, P, starts, s):
    """profile_path's side_ground_m for the bin starting s m along P."""
    gw, gn = origin
    t = np.arange(s, s + PROFILE_BIN_M, res)
    t = t[t < starts[-1]]
    if not t.size:
        return None
    i = np.clip(np.searchsorted(starts, t, side="right") - 1, 0, len(P) - 2)
    a, b = P[i], P[i + 1]
    u = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    v = np.column_stack([-u[:, 1], u[:, 0]])
    c = a + u * (t - starts[i])[:, None]
    off = np.arange(SIDE_BAND_M[0], SIDE_BAND_M[1] + 1e-9, res)
    sides = []
    for sign in (1.0, -1.0):
        q = c[:, None, :] + sign * v[:, None, :] * off[None, :, None]
        cc = ((q[..., 0] - gw) / res).astype(int).ravel()
        rr = ((gn - q[..., 1]) / res).astype(int).ravel()
        ok = (rr >= 0) & (rr < gd.shape[0]) & (cc >= 0) & (cc < gd.shape[1])
        vals = gd[rr[ok], cc[ok]]
        vals = vals[np.isfinite(vals)]
        if vals.size >= 10:
            sides.append(float(np.percentile(vals, 25)))
    return round(max(sides), 2) if sides else None


# --approaches (Nov. 29): the raised approach roads past a bridge deck's
# ends, walked along the City street centerlines (Street_Centerline, all
# classes, data/raw/<area>_streets.geojson: expressways, ramps and streets,
# joined by fnode_/tnode_ node ids) until the road is back at grade. The
# bridge dossiers stopped their decks 450 m from the index point, 28-41 m
# up, so the drawn decks ended in midair beside the photo road
APPROACH_MAX_M = 6000.0     # a safety cap on each walk from the deck end
# (2 km until Nov. 30: Girard Point's I-95 walks stopped at it, still raised;
# at 6 km every walk ends at grade or at the LiDAR's end)
APPROACH_GRADE_M = 1.0      # road surface within this of the ground: at grade
APPROACH_SEG_PAD_M = 1500.0  # deck end to index point, at most (Betsy Ross's main span ends about 1 km out)
APPROACH_TURN_DEG = 45.0    # a segment more than this off the walk's heading isn't its continuation
APPROACH_LIDAR_GAP = 3      # bins in a row with no LiDAR cells: the LiDAR has ended (New Jersey)
APPROACH_START_PAD_M = 6.0  # centerlines this far past the deck's half width still start a walk
# Bridges whose approaches run into a neighboring region: its centerlines and
# LiDAR grid are used too (Girard Point's west approach is in "southwest";
# with south_lidar's alone the walk ran out of LiDAR 200 m past the deck)
APPROACH_EXTRA_AREAS = {"girard_point_bridge": ["southwest"], "platt_bridge": ["south_lidar"]}


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def walk_streets(segs, end_pt, heading, half_w, max_m=APPROACH_MAX_M, turn_deg=APPROACH_TURN_DEG):
    """Walks along street centerline segments ({id, fnode, tnode, pts (local
    m), ...}) outward from a deck end: from every segment crossing the end's
    cross-section (end_pt +- half_w, square to heading) and running within
    turn_deg of heading, on through segments sharing the end node, while one
    continues within turn_deg of the walk's direction. Where several do, the
    walk stops ("diverge") and each branch is a new walk with parent set.
    Other stops: "osm_end" (no continuation; the name is kept for the dossier
    vocabulary, the data are the City's), "cap" (max_m from the deck end).
    Returns [{pts, segments, nodes, stop, parent, start_m}], parents first."""
    from shapely.geometry import LineString, Point as SPoint

    E, h = np.asarray(end_pt, float), _unit(heading)
    n = np.array([-h[1], h[0]])
    cross = LineString([E - n * half_w, E + n * half_w])
    cos_t = np.cos(np.radians(turn_deg))
    by_node = {}
    for sg in segs:
        for k in ("fnode", "tnode"):
            by_node.setdefault(sg[k], []).append(sg)

    def oriented(sg, node):
        # the segment's points walking away from node
        return (sg["pts"], sg["tnode"]) if sg["fnode"] == node else (sg["pts"][::-1], sg["fnode"])

    queue = []
    for sg in segs:
        line = LineString(sg["pts"])
        x = line.intersection(cross)
        if x.is_empty or x.geom_type != "Point":
            continue
        d = line.project(x)
        a, b = line.interpolate(max(d - 1.0, 0.0)), line.interpolate(min(d + 1.0, line.length))
        u = _unit(np.array(b.coords[0]) - np.array(a.coords[0]))
        if abs(float(u @ h)) < cos_t:
            continue
        fwd = float(u @ h) > 0
        pts = sg["pts"] if fwd else sg["pts"][::-1]
        ln = LineString(pts)
        dd = ln.project(SPoint(x.coords[0]))
        rest = [np.array(x.coords[0])] + [p for p, c in zip(pts, [ln.project(SPoint(q)) for q in pts]) if c > dd + 1e-6]
        queue.append({"pts": rest, "segments": [sg["id"]], "nodes": [sg["tnode"] if fwd else sg["fnode"]],
                      "parent": None, "start_m": 0.0, "seen": {sg["id"]}})
    # Each segment belongs to one walk: a divided road's carriageways can
    # meet at a node past the deck end, and both walks then branched into
    # the same segments (Girard Point's trees came out doubled, Nov. 29)
    claimed = {sg_id for w in queue for sg_id in w["segments"]}
    walks = []
    while queue:
        w = queue.pop(0)
        while True:
            P = np.array(w["pts"], float)
            L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
            if w["start_m"] + L >= max_m:
                # truncate at the cap
                keep, acc = [P[0]], 0.0
                for a, b in zip(P[:-1], P[1:]):
                    sl = float(np.linalg.norm(b - a))
                    if w["start_m"] + acc + sl >= max_m:
                        keep.append(a + (b - a) * (max_m - w["start_m"] - acc) / sl)
                        break
                    keep.append(b)
                    acc += sl
                w["pts"], w["stop"] = keep, "cap"
                break
            node = w["nodes"][-1]
            here = _unit(P[-1] - P[-2])
            nxt = []
            for sg in by_node.get(node, []):
                if sg["id"] in w["seen"] or sg["id"] in claimed:
                    continue
                pts, far = oriented(sg, node)
                if float(_unit(pts[1] - pts[0]) @ here) >= cos_t:
                    nxt.append((sg, pts, far))
            if not nxt:
                w["stop"] = "osm_end"
                break
            if len(nxt) > 1:
                w["stop"] = "diverge"
                idx = len(walks)
                claimed.update(sg["id"] for sg, _, _ in nxt)
                for sg, pts, far in nxt:
                    queue.append({"pts": list(pts), "segments": [sg["id"]], "nodes": [far], "parent": idx,
                                  "start_m": w["start_m"] + L, "seen": w["seen"] | {sg["id"]}})
                break
            sg, pts, far = nxt[0]
            claimed.add(sg["id"])
            w["pts"] = list(P) + list(pts[1:])
            w["segments"].append(sg["id"])
            w["nodes"].append(far)
            w["seen"].add(sg["id"])
        w["pts"] = np.array(w["pts"], float)
        walks.append({k: w[k] for k in ("pts", "segments", "nodes", "stop", "parent", "start_m")})
    return walks


def cut_at_grade(bins, grade_m=APPROACH_GRADE_M, gap=APPROACH_LIDAR_GAP):
    """(index, reason) of the first bin where the road is back at grade
    (median surface within grade_m of the ground) or where the LiDAR ends
    (gap bins in a row with no cells; the index is the first of them);
    (None, None) if neither.

    Where a viaduct lands on an embankment the road stays level but the
    classified ground is the top of the fill, so the plain test fired at the
    abutment, 10-19 m up, and the flat scene got a cliff (Phase 4, Nov. 30).
    The ground is the lower of the bin's ground and the terrain beside the
    road (side_ground_m); a bin on fill (side more than grade_m below its
    ground) records that terrain as ground_ref_m, which the dossiers use."""
    empty = 0
    for i, b in enumerate(bins):
        if not b.get("cells"):
            empty += 1
            if empty >= gap:
                return i - gap + 1, "lidar_end"
            continue
        empty = 0
        med, g, side = b.get("median_m"), b.get("ground_m"), b.get("side_ground_m")
        if g is not None and side is not None and side < g - grade_m:
            b["ground_ref_m"] = side
            g = side
        if med is not None and g is not None and med - g <= grade_m:
            return i, "at_grade"
    return None, None


def measure(slug, radius=None):
    idx = {e["slug"]: e for e in json.loads(INDEX.read_text())["entries"]}
    entry = idx[slug]
    cfg = load_config(LIDAR_AREA.get(slug, entry["region"]))
    frame = local_frame(cfg)
    radius = radius or RADIUS_M.get(slug, DEFAULT_RADIUS_M)
    grid_path = REPO_ROOT / "data" / "processed" / f"{cfg['name']}_lidar_grid.npz"
    cx, cy = frame.to_local(entry["lon"], entry["lat"])
    pad = radius + 400.0 if entry["kit"] in BRIDGE_KITS else radius + 80.0
    bounds = (cx - pad, cy - pad, cx + pad, cy + pad)
    dsm = npz_window(grid_path, "dsm", bounds, RES_M)
    ground = npz_window(grid_path, "ground", bounds, RES_M)
    if dsm is None:
        raise SystemExit(f"{slug}: no LiDAR in {grid_path}")
    res = {"slug": slug, "area": cfg["name"], "radius_m": radius, "lon": entry["lon"], "lat": entry["lat"],
           "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": SOURCES,
           "method": __doc__.split("Dossier values")[0].strip(), "outlines": []}

    def crop(g, poly_local):
        xs, ys = zip(*poly_local)
        west, north = g["origin"]
        r = g["res"]
        c0 = max(int((min(xs) - RING_PAD_M - west) / r), 0)
        c1 = int((max(xs) + RING_PAD_M - west) / r) + 1
        r0 = max(int((north - max(ys) - RING_PAD_M) / r), 0)
        r1 = int((north - min(ys) + RING_PAD_M) / r) + 1
        return {"dsm": g["dsm"][r0:r1, c0:c1], "origin": (west + c0 * r, north - r0 * r), "res": r}

    for kind, oid, props, ring in outlines(slug, entry, cfg, radius):
        xs, ys = frame.to_local(np.array([p[0] for p in ring]), np.array([p[1] for p in ring]))
        poly_local = list(zip(xs.tolist(), ys.tolist()))
        poly = Polygon(poly_local)
        hs = ld.height_stats(crop(dsm, poly_local), poly_local, ground=crop(ground, poly_local))
        res["outlines"].append({
            "kind": kind, "id": oid, "props": props, "area_m2": round(poly.area, 1),
            "centroid": [round(c, 7) for c in Polygon(ring).centroid.coords[0]],
            "distance_m": round(Point(cx, cy).distance(poly), 1),
            "heights": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in hs.items()},
            "roof": aerial_rgb(ring), "ring": [[round(x, 7), round(y, 7)] for x, y in ring]})
    res["outlines"].sort(key=lambda o: (o["distance_m"], -o["area_m2"]))
    if entry["kit"] in BOWL_KITS:
        # The stadium itself: the largest L&I outline within 40 m of the point
        main = max((o for o in res["outlines"] if o["kind"] == "li" and o["distance_m"] <= 40.0),
                   key=lambda o: o["area_m2"])
        xs, ys = frame.to_local(np.array([p[0] for p in main["ring"]]), np.array([p[1] for p in main["ring"]]))
        poly_local = list(zip(xs.tolist(), ys.tolist()))
        if entry["kit"] == "arena_dome":
            b = ld.dome_stats(crop(dsm, poly_local), poly_local, main["heights"]["ground_m"])
            at = b["roof"]
            ol = np.asarray(b["outline_local"])
            lo, la = frame.to_wgs84(ol[:, 0], ol[:, 1])
            b["roof_outline_lonlat"] = [[round(float(a), 7), round(float(c_), 7)] for a, c_ in zip(lo, la)]
        else:
            b = ld.bowl_stats(crop(dsm, poly_local), poly_local, main["heights"]["ground_m"])
            at = b["field"]
            # The turf color: the aerial inside the field rectangle shrunk to
            # 80%, clear of the sideline areas and benches
            t = np.radians(at["bearing_deg"])
            u, v = np.array([np.sin(t), np.cos(t)]), np.array([np.cos(t), -np.sin(t)])
            c = np.array(at["center_local"])
            corners = [c + u * su * at["length_m"] * 0.4 + v * sv * at["width_m"] * 0.4
                       for su, sv in ((1, 1), (1, -1), (-1, -1), (-1, 1), (1, 1))]
            lo, la = frame.to_wgs84(np.array([q[0] for q in corners]), np.array([q[1] for q in corners]))
            ring = [[round(float(a), 7), round(float(b_), 7)] for a, b_ in zip(lo, la)]
            at["sample_ring"] = ring
            at["roof"] = aerial_rgb(ring)
            ol = np.asarray(b["field_outline_local"])
            lo, la = frame.to_wgs84(ol[:, 0], ol[:, 1])
            b["field_outline_lonlat"] = [[round(float(a), 7), round(float(c_), 7)] for a, c_ in zip(lo, la)]
        lon, lat = frame.to_wgs84(*at["center_local"])
        at["center_lonlat"] = [round(float(lon), 7), round(float(lat), 7)]
        b["outline"] = f"li:{main['id']}"
        b["ground_m"] = main["heights"]["ground_m"]
        res["bowl"] = b
    if entry["kit"] in BRIDGE_KITS:
        res["profiles"] = []
        for w in bridge_ways(entry, radius, slug):
            # Profile between the way's two farthest-apart nodes: its ends for
            # a line, the long axis for a closed man_made=bridge outline
            g = w["geometry"]
            pts = np.column_stack(frame.to_local(np.array([q["lon"] for q in g]), np.array([q["lat"] for q in g])))
            d2 = ((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1)
            i, j = np.unravel_index(int(d2.argmax()), d2.shape)
            a, b = pts[i], pts[j]
            res["profiles"].append({"osm_way": w["id"], "tags": w.get("tags", {}),
                                    "ends": [[g[i]["lon"], g[i]["lat"]], [g[j]["lon"], g[j]["lat"]]],
                                    **profile(dsm, a, b),
                                    # The same bins along the way's own nodes, for curved ways
                                    # (a closed outline's path runs around its rim, so use "bins")
                                    "path": profile_path(dsm, pts, ground=ground)})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{slug}.json").write_text(json.dumps(res, indent=1))
    print(f"{slug}: {len(res['outlines'])} outlines" + (f", {len(res.get('profiles', []))} profiles" if "profiles" in res else ""))


def measure_approaches(slug):
    """--approaches: from each end of the bridge's deck as its dossier now
    draws it (config/landmarks/<slug>.json: path, s0_m, s1_m, width_m), walk
    the street centerlines outward (walk_streets), profile each walk on the
    LiDAR (profile_path, with ground) and cut it where the road is back at
    grade or the LiDAR ends (cut_at_grade). Adds "approaches" to
    output/landmarks/measure/<slug>.json; other keys are left as they are."""
    from pixelphilly.landmarks3d import _Path

    idx = {e["slug"]: e for e in json.loads(INDEX.read_text())["entries"]}
    entry = idx[slug]
    cfg = load_config(LIDAR_AREA.get(slug, entry["region"]))
    frame = local_frame(cfg)
    grid_path = REPO_ROOT / "data" / "processed" / f"{cfg['name']}_lidar_grid.npz"
    from pixelphilly.landmarks3d import Dossier

    dos = Dossier(json.loads((REPO_ROOT / "config" / "landmarks" / f"{slug}.json").read_text()))
    val = dos.val  # resolves references to dims ("deck_width_m")
    kp, dk = dos.kp, dos.kp["deck"]
    pl = np.array(val(kp["path"]), float)
    path = _Path(np.column_stack(frame.to_local(pl[:, 0], pl[:, 1])))
    s0, s1, width = float(val(dk["s0_m"])), float(val(dk["s1_m"])), float(val(dk["width_m"]))
    cx, cy = frame.to_local(entry["lon"], entry["lat"])
    areas = [cfg] + [load_config(a) for a in APPROACH_EXTRA_AREAS.get(slug, [])]
    streets_files = [RAW / f"{c['name']}_streets.geojson" for c in areas]
    feats, seen_ids = [], set()
    for sf in streets_files:
        for f in json.loads(sf.read_text())["features"]:
            if f["properties"]["seg_id"] not in seen_ids:  # seg_id is citywide; regions overlap
                seen_ids.add(f["properties"]["seg_id"])
                feats.append(f)

    def profile_any(P):
        # profile_path on each area's grid (its own local frame), taking per
        # bin the grid with the most cells
        best = None
        for c in areas:
            fr = local_frame(c)
            lon, lat = frame.to_wgs84(P[:, 0], P[:, 1])
            Q = np.column_stack(fr.to_local(lon, lat))
            gp = REPO_ROOT / "data" / "processed" / f"{c['name']}_lidar_grid.npz"
            pad = SIDE_BAND_M[1] + 10.0  # the side terrain reaches 60 m out
            x0, y0 = Q.min(axis=0) - pad
            x1, y1 = Q.max(axis=0) + pad
            dsm = npz_window(gp, "dsm", (x0, y0, x1, y1), RES_M)
            if dsm is None:
                continue
            bins = profile_path(dsm, Q, ground=npz_window(gp, "ground", (x0, y0, x1, y1), RES_M), side=True)["bins"]
            best = bins if best is None else [a if a["cells"] >= b["cells"] else b for a, b in zip(best, bins)]
        return best or []

    segs = []
    for f in feats:
        g = f["geometry"]
        lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for k, c in enumerate(lines):
            c = np.array(c, float)[:, :2]
            x, y = frame.to_local(c[:, 0], c[:, 1])
            pts = np.column_stack([x, y])
            # segments a walk can reach: the cap past a deck end, the deck itself
            # within APPROACH_SEG_PAD_M of the index point (3.5 km until Nov. 30,
            # sized for the 2 km cap; Girard Point's NB I-95 walk ran off it)
            if np.min(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)) > APPROACH_MAX_M + APPROACH_SEG_PAD_M:
                continue
            pr = f["properties"]
            segs.append({"id": pr["seg_id"] if len(lines) == 1 else f"{pr['seg_id']}.{k}", "fnode": pr["fnode_"],
                         "tnode": pr["tnode_"], "pts": pts, "cls": pr.get("class"), "name": pr.get("stname")})
    out = []
    for end, s, sign in (("s0", s0, -1.0), ("s1", s1, 1.0)):
        p, u = path.at(s)
        walks = walk_streets(segs, p, u * sign, width / 2 + APPROACH_START_PAD_M)
        kept = {}
        for wi, w in enumerate(walks):
            if w["parent"] is not None and w["parent"] not in kept:
                continue  # its parent reached grade before the split
            P = w["pts"]
            bins = profile_any(P)
            cut, why = cut_at_grade(bins) if bins else (0, "lidar_end")
            stop, bins_kept = (why, bins[:cut + 1]) if cut is not None else (w["stop"], bins)
            if cut is None:
                kept[wi] = len(out)
            lon, lat = frame.to_wgs84(P[:, 0], P[:, 1])
            last = bins_kept[-1] if bins_kept else {}
            gl = last.get("ground_ref_m", last.get("ground_m"))  # the true terrain on fill
            over = round(last["median_m"] - gl, 2) if last.get("median_m") is not None and gl is not None else None
            first = next(sg for sg in segs if sg["id"] == w["segments"][0])
            out.append({"end": end, "walk": wi, "parent": kept.get(w["parent"]) if w["parent"] is not None else None,
                        "class": first["cls"],
                        "start_m": round(w["start_m"], 1), "segments": w["segments"], "nodes": w["nodes"],
                        "names": sorted({sg["name"] for sg in segs if sg["id"] in set(w["segments"])} - {None}),
                        "pts": [[round(float(a), 7), round(float(b), 7)] for a, b in zip(lon, lat)],
                        "stop": stop, "stop_s_m": last.get("s_m"), "height_over_ground_m": over,
                        "bin_m": PROFILE_BIN_M, "half_width_m": PROFILE_HALF_M, "bins": bins_kept})
    mf = OUT / f"{slug}.json"
    res = json.loads(mf.read_text())
    res["approaches"] = out
    res["approaches_source"] = ("City of Philadelphia Street_Centerline (" + ", ".join(f"data/raw/{f.name}" for f in streets_files)
                                + f"), walked from the deck ends in config/landmarks/{slug}.json; LiDAR PASDA 7154 ("
                                + ", ".join(f"data/processed/{c['name']}_lidar_grid.npz" for c in areas) + "); measured "
                                + f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    mf.write_text(json.dumps(res, indent=1))
    for a in out:
        print(f"{slug} {a['end']} walk {a['walk']} parent {a['parent']}: {a['stop']} at {a['stop_s_m']} m "
              f"(+{a['start_m']}), {a['height_over_ground_m']} m over ground; {', '.join(a['names'])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--radius", type=float)
    ap.add_argument("--approaches", action="store_true",
                    help="walk the bridge's approach roads to grade (adds 'approaches' to the measure file)")
    a = ap.parse_args()
    for s in a.slugs:
        if a.approaches:
            measure_approaches(s)
        else:
            measure(s, a.radius)


if __name__ == "__main__":
    main()
