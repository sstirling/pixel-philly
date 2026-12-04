"""Helpers for the landmark dossier builders in this folder.

Each scripts/dossiers/<slug>.py writes config/landmarks/<slug>.json: the
sourced dimensions, footprint, colors and kit parameters of one v19 landmark
(format and rules: docs/landmarks.md; checked by tests/test_landmark_dossiers
.py). The builders hold the reasoning in code: which source gives which
number, feet converted at 0.3048 m, and every estimate with its reason.
Edit a builder and rerun it rather than editing the JSON by hand, so the two
never drift apart.

Inputs (not in git, rebuilt by their scripts):
  output/landmarks/measure/<slug>.json   scripts/50_landmark_measure.py
  data/landmarks/refs/<slug>/...         scripts/19_landmark_refs.py
  data/raw/landmarks_osm.json            scripts/04s_fetch_landmark_osm.py

Usage: uv run python scripts/dossiers/city_hall.py   (one per slug)
"""
import json
from pathlib import Path

import numpy as np

from pixelphilly.projection import REPO_ROOT as REPO
FT = 0.3048
PASDA = "https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154"
AERIAL = "https://tiles.arcgis.com/tiles/fLeGjb7u4uXqeF9q/arcgis/rest/services/CityImagery_2024_3in/MapServer"
LI = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/LI_BUILDING_FOOTPRINTS/FeatureServer/0"
OSMW = "https://www.openstreetmap.org/way/{}"
ODBL = "OpenStreetMap data (c) OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)"
LIDAR_CREDIT = "LiDAR: City of Philadelphia 2022 classified LiDAR via PASDA (https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154)"
AERIAL_CREDIT = "Aerial: City of Philadelphia 2024 3-inch imagery (CityImagery_2024_3in)"
LI_CREDIT = "Footprints: City of Philadelphia L&I building footprints (OpenDataPhilly)"


def ft(feet=0, inches=0):
    return (feet + inches / 12.0) * FT


def r(v, digits=3):
    return round(v, digits)


def src(value, unit, source, note=None):
    d = {"value": value, "unit": unit, "source": source}
    if note:
        d["note"] = note
    return d


def feet(f, i, source, note=None, unit="m"):
    """A dimension published in feet, stored in meters; the published figure in the note."""
    pub = f"{f} ft" + (f" {i} in" if i else "")
    n = f"Published as {pub}." + (f" {note}" if note else "")
    return src(r(ft(f, i)), unit, source, n)


def est(value, unit, reason):
    return {"value": value, "unit": unit, "estimate": True, "reason": reason}


def lidar(value, unit, slug, what):
    return src(r(value, 2) if isinstance(value, float) else value, unit, PASDA,
               f"Measured: {what} (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json).")


def measure(slug):
    return json.loads((REPO / "output" / "landmarks" / "measure" / f"{slug}.json").read_text())


def outline(m, kind, oid):
    return next(o for o in m["outlines"] if o["kind"] == kind and o["id"] == oid)


def aerial_color(m, kind, oid, what):
    o = outline(m, kind, oid)
    return {"rgb": o["roof"]["rgb"], "source": AERIAL, "method": "aerial",
            "aerial": {"outline": f"{kind}:{oid}"},
            "note": f"{what}: median of the lit pixels (darkest 25% dropped) inside {kind} {oid} in the 2024 aerial "
                    f"(scripts/50_landmark_measure.py, output/landmarks/measure/{m['slug']}.json)."}


def photo_color(slug, file, box, page, what, drop_dark=0.25):
    from pixelphilly.landmark_dossier import photo_rgb
    path = f"data/landmarks/refs/{slug}/{file}"
    return {"rgb": photo_rgb(REPO / path, box, drop_dark), "source": page, "method": "photo",
            "photo": {"file": path, "box": list(box), "drop_dark": drop_dark},
            "note": f"{what}: median of the box (pixels x0, y0, x1, y1), darkest {int(drop_dark * 100)}% dropped. "
                    "Reference photo, a modeling reference only."}


def rooftops_block(slug):
    """The config's "rooftops" block from scripts/55_landmark_rooftops.py's
    measure (output/landmarks/measure/<slug>_rooftops.json), or None when it
    hasn't run or found nothing: the LiDAR's rooftop structures (median
    height above the roof) and parapets on the model's flat roofs, added by
    landmarks3d.build_one (pixelphilly.landmark_rooftops)."""
    p = REPO / "output" / "landmarks" / "measure" / f"{slug}_rooftops.json"
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    if not (r["structures"] or r["parapets"]):
        return None
    what = f"output/landmarks/measure/{slug}_rooftops.json"
    return {
        "source": PASDA,
        "method": "LiDAR-placed (scripts/55_landmark_rooftops.py): cells over 1.5 m above the roof's own height, "
                  "1.5 m in from its edge, as polygons of 8 m2 or more simplified to 1 m; parapets from the roof "
                  "edge's rise.",
        "structures": [{"ring": s["ring"], "h_m": lidar(s["h_m"], "m", slug, f"median height above the roof of a "
                                                         f"{s['area_m2']} m2 rooftop structure ({what})")}
                       for s in r["structures"]],
        "parapets": [{"at": p_["at"], "h_m": lidar(p_["h_m"], "m", slug, f"parapet rise over the roof ({what})")}
                     for p_ in r["parapets"]],
    }


def write(d):
    rt = rooftops_block(d["slug"])
    if rt:
        d = {**d, "rooftops": rt}
    p = REPO / "config" / "landmarks" / f"{d['slug']}.json"
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("wrote", p)


# --- Plan helpers (Phase 3): shapes derived from a footprint, in lon/lat ---
#
# Builders often need a part's plan that no dataset outlines (a cella inside
# an outline that includes its porticos, a colonnade's inset roof): these
# derive it from the footprint in local meters and return a closed lon/lat
# ring for an estimate record.

def _frame_of(ring):
    import math
    from shapely.geometry import Polygon
    c = Polygon(ring).centroid
    kx, ky = 111320 * math.cos(math.radians(c.y)), 110540.0
    to_m = lambda p: ((p[0] - c.x) * kx, (p[1] - c.y) * ky)
    to_ll = lambda p: [round(c.x + p[0] / kx, 7), round(c.y + p[1] / ky, 7)]
    return to_m, to_ll


def axes_m(ring):
    """(center (x, y), long-axis unit (ux, uy), length, width) of a lon/lat
    ring's minimum rotated rectangle, in local meters, plus the frame's
    converters (to_m, to_ll)."""
    import math
    from shapely.geometry import Polygon
    to_m, to_ll = _frame_of(ring)
    loc = [to_m(p) for p in Polygon(ring).minimum_rotated_rectangle.exterior.coords[:4]]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1])
    e2 = (loc[2][0] - loc[1][0], loc[2][1] - loc[1][1])
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    e, L, W = (e1, l1, l2) if l1 >= l2 else (e2, l2, l1)
    u = (e[0] / L, e[1] / L)
    cx, cy = sum(p[0] for p in loc) / 4, sum(p[1] for p in loc) / 4
    return (cx, cy), u, L, W, to_m, to_ll


def rect_in(ring, length, width, along=0.0, across=0.0, axis="long"):
    """A length x width rectangle (closed lon/lat ring) aligned with the
    ring's minimum rotated rectangle (length along its long axis, or its
    short one with axis="short"), centered on it and shifted `along` and
    `across` meters."""
    (cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
    if axis == "short":
        u = (-u[1], u[0])
    v = (-u[1], u[0])
    pts = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x = cx + u[0] * (along + a * length / 2) + v[0] * (across + b * width / 2)
        y = cy + u[1] * (along + a * length / 2) + v[1] * (across + b * width / 2)
        pts.append(to_ll((x, y)))
    return pts + [pts[0]]


def inset(ring, meters):
    """The ring shrunk (meters > 0) or grown (meters < 0), mitered."""
    from shapely.geometry import Polygon
    to_m, to_ll = _frame_of(ring)
    g = Polygon([to_m(p) for p in ring]).buffer(-meters, join_style=2)
    pts = [to_ll(p) for p in list(g.exterior.coords)[:-1]]
    return pts + [pts[0]]


def bearing_of(u):
    """Compass bearing (degrees clockwise from north) of a local (x, y) vector."""
    import math
    return math.degrees(math.atan2(u[0], u[1])) % 360.0


def ground_of(m, ring):
    """The ground level (m NAVD88) for a ring: the measured outline with that
    same ring if there is one (its own 3-15 m ground ring), else the outline
    at the landmark's point. The LiDAR helpers once always took the latter,
    which misplaced landmarks with no outline at the point (Gloria Dei,
    College Hall, Fisher, Barbelin: their builders passed patched copies)."""
    key = [[round(a, 6), round(b, 6)] for a, b in ring]
    for o in m["outlines"]:
        if o.get("heights") and [[round(a, 6), round(b, 6)] for a, b in o["ring"]] == key:
            return o["heights"]["ground_m"]
    return next(o for o in m["outlines"] if o["distance_m"] == 0 and o.get("heights"))["heights"]["ground_m"]


def lidar_blob(m, ring, above_m, pad_m=40.0):
    """(center [lon, lat], area m2) of the LiDAR cells more than above_m over
    the ring's ground (ground_of)
    within pad_m of a lon/lat ring: where a tower's top tiers stand when no
    source places them (the Comcast Technology Center's cooling-tower
    enclosure and glass blades). Reads the area's 0.5 m grid
    (data/processed/<area>_lidar_grid.npz), as 50_landmark_measure.py does."""
    import numpy as np
    from pixelphilly.bridges import npz_window
    from pixelphilly.projection import load_config, local_frame

    frame = local_frame(load_config(m["area"]))
    xs, ys = frame.to_local(np.array([p[0] for p in ring]), np.array([p[1] for p in ring]))
    b = (xs.min() - pad_m, ys.min() - pad_m, xs.max() + pad_m, ys.max() + pad_m)
    w = npz_window(REPO / "data" / "processed" / f"{m['area']}_lidar_grid.npz", "dsm", b, 0.5)
    ground = ground_of(m, ring)
    rr, cc = np.where(w["dsm"] - ground > above_m)
    west, north = w["origin"]
    x, y = west + (cc + 0.5) * 0.5, north - (rr + 0.5) * 0.5
    lon, lat = frame.to_wgs84(float(x.mean()), float(y.mean()))
    return [round(float(lon), 7), round(float(lat), 7)], round(len(x) * 0.25, 1)


def square_at(center, side_m):
    """A side_m square (closed lon/lat ring) centered on [lon, lat], aligned
    to north."""
    import math
    lon, lat = center
    kx, ky = 111320 * math.cos(math.radians(lat)), 110540.0
    h = side_m / 2
    pts = [[round(lon + dx / kx, 7), round(lat + dy / ky, 7)] for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h))]
    return pts + [pts[0]]


def lidar_tiers(m, ring, edges, min_area_m2=60.0, simplify_m=1.0, exclude=None):
    """The footprint split into height tiers on the LiDAR: the 0.5 m cells
    inside a lon/lat ring whose height above the measure's ground falls
    between consecutive edges (meters) become polygons (rasterio.features
    .shapes), simplified by simplify_m and kept when at least min_area_m2.
    Returns [(closed lon/lat ring, median height m, area m2)], tallest tier
    last. exclude: a lon/lat ring, or a list of them, left out (parts modeled on their own). For
    multi-wing buildings no source gives heights for (the Penn Museum)."""
    import numpy as np
    from rasterio import features
    from rasterio.transform import Affine
    from shapely.geometry import Polygon, shape
    from pixelphilly.bridges import npz_window
    from pixelphilly.projection import load_config, local_frame

    frame = local_frame(load_config(m["area"]))
    loc = lambda r: Polygon(zip(*frame.to_local(np.array([p[0] for p in r]), np.array([p[1] for p in r]))))
    g = loc(ring).buffer(0)
    if exclude:
        # one ring, or a list of rings (parts modeled on their own)
        for ex in (exclude if isinstance(exclude[0][0], (list, tuple)) else [exclude]):
            g = g.difference(loc(ex).buffer(0.5))
    w = npz_window(REPO / "data" / "processed" / f"{m['area']}_lidar_grid.npz", "dsm", g.bounds, 0.5)
    ground = ground_of(m, ring)
    z = w["dsm"] - ground
    west, north = w["origin"]
    tr = Affine(0.5, 0, west, 0, -0.5, north)
    inside = features.geometry_mask([g], z.shape, tr, invert=True)
    out = []
    for lo, hi in zip(edges, edges[1:]):
        band = inside & (z >= lo) & (z < hi)
        for geom, val in features.shapes(band.astype(np.uint8), mask=band, transform=tr):
            p = shape(geom).buffer(0.75).buffer(-0.75).simplify(simplify_m)
            for q in getattr(p, "geoms", [p]):
                if q.area < min_area_m2 or q.is_empty:
                    continue
                cells = features.geometry_mask([q], z.shape, tr, invert=True) & band
                lon, lat = frame.to_wgs84(*np.array(q.exterior.coords).T)
                rr = [[round(float(a), 7), round(float(b), 7)] for a, b in zip(lon, lat)]
                out.append((rr, round(float(np.nanmedian(z[cells])), 2), round(q.area, 1)))
    return sorted(out, key=lambda t: t[1])


def lidar_axes_grid(m, ring, pad_m=8.0):
    """The LiDAR's surface height above the measure's ground in a lon/lat
    ring's own axes (axes_m: s along its long axis, t across), 0.5 m cells
    out to pad_m past its minimum rectangle. Returns (s values, t values, z
    [t, s]). For tracing wings as rectangles in s, t (rect_in's along and
    across) and reading their eaves and ridges (lidar_wing)."""
    import numpy as np
    from pixelphilly.bridges import npz_window
    from pixelphilly.projection import load_config, local_frame

    (cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
    v = (-u[1], u[0])
    frame = local_frame(load_config(m["area"]))
    ss = np.arange(-L / 2 - pad_m, L / 2 + pad_m, 0.5)
    tt = np.arange(-W / 2 - pad_m, W / 2 + pad_m, 0.5)
    S, T = np.meshgrid(ss, tt)
    ll = np.array([to_ll((cx + u[0] * a + v[0] * b, cy + u[1] * a + v[1] * b)) for a, b in zip(S.ravel(), T.ravel())])
    ax, ay = frame.to_local(ll[:, 0], ll[:, 1])
    w = npz_window(REPO / "data" / "processed" / f"{m['area']}_lidar_grid.npz", "dsm",
                   (ax.min() - 2, ay.min() - 2, ax.max() + 2, ay.max() + 2), 0.5)
    west, north = w["origin"]
    i = np.clip(((north - ay) / 0.5).astype(int), 0, w["dsm"].shape[0] - 1)
    j = np.clip(((ax - west) / 0.5).astype(int), 0, w["dsm"].shape[1] - 1)
    ground = ground_of(m, ring)
    return ss, tt, (w["dsm"][i, j] - ground).reshape(S.shape)


def lidar_wing(grid, s0, s1, t0, t1, ridge_along="s", inset_m=0.5):
    """A wing traced as the rectangle s0..s1 by t0..t1 (meters, the ring's
    axes) on lidar_axes_grid: the median height profile across the ridge
    (over the rectangle's length) gives the heights inset_m in from each
    long edge (the eaves, or a lean-to's low and high edges) and its top
    (the ridge) and where the top falls. Returns {"lo_edge", "hi_edge"
    (the profile at the edge with the smaller and the larger coordinate),
    "ridge", "ridge_at", "eave" (the mean of the two edges)}, meters."""
    import numpy as np
    ss, tt, z = grid
    I, J = (tt >= t0) & (tt <= t1), (ss >= s0) & (ss <= s1)
    sub = z[np.ix_(I, J)]
    prof, c = (np.nanmedian(sub, axis=1), tt[I]) if ridge_along == "s" else (np.nanmedian(sub, axis=0), ss[J])
    lo = float(np.interp(c[0] + inset_m, c, prof))
    hi = float(np.interp(c[-1] - inset_m, c, prof))
    k = int(np.nanargmax(prof))
    return {"lo_edge": round(lo, 2), "hi_edge": round(hi, 2), "eave": round((lo + hi) / 2, 2),
            "ridge": round(float(prof[k]), 2), "ridge_at": round(float(c[k]), 1)}


def bearing_across(ring, sign=1.0):
    """The compass bearing (degrees) of a ring's +t axis (axes_m's v; sign
    -1 for -t): which way a lean-to traced in s, t rises."""
    import math
    (cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
    v = (-u[1] * sign, u[0] * sign)
    return round(math.degrees(math.atan2(v[0], v[1])) % 360, 1)


def ngon_at(center, d_m, n=8, face_deg=None):
    """A regular n-gon (closed lon/lat ring) across its corners d_m around a
    lon/lat center, for a steeple's octagonal stage built as a block (its
    faces then take facade paint: belfry openings, clock dials). face_deg:
    the compass bearing of one face's outward normal (default: faces square
    to east and north)."""
    import math
    lon, lat = center
    kx, ky = 111320 * math.cos(math.radians(lat)), 110540.0
    r = d_m / 2
    th = math.radians(90.0 - (face_deg if face_deg is not None else 0.0)) - math.pi / n
    pts = [[round(lon + r * math.cos(th + 2 * math.pi * k / n) / kx, 7), round(lat + r * math.sin(th + 2 * math.pi * k / n) / ky, 7)]
           for k in range(n)]
    return pts + [pts[0]]


def aerial_ring_color(m, ring, what):
    """The 2024 aerial's median lit color (darkest quarter dropped) inside any
    lon/lat ring, as a color record, for parts with no measured outline of
    their own (Eastern State's traced cellblocks: one aerial_color over the
    whole complex mixed their roofs with the yards). Recorded with its ring,
    so tests/test_landmark_dossiers.py recomputes it from the cached tiles
    (scripts/50_landmark_measure.py aerial_rgb)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("measure50", REPO / "scripts" / "50_landmark_measure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    got = mod.aerial_rgb(ring)
    if got is None:
        raise RuntimeError("aerial tiles for this ring aren't cached; run scripts/50_landmark_measure.py first")
    return {"rgb": got["rgb"], "source": AERIAL, "method": "aerial",
            "aerial": {"ring": [[round(a, 7), round(b, 7)] for a, b in ring]},
            "note": f"{what}: median of the lit pixels (darkest 25% dropped) inside the traced ring in the 2024 aerial "
                    f"(scripts/dossiers/dossier_lib.py aerial_ring_color)."}


def path_ground_knots(bin_lists, L=None, ends=None, water=None):
    """bridge_spans ground_knots, [[s, ground m NAVD88]], from one or more
    profiles' "path" bins (scripts/50_landmark_measure.py records each bin's
    median classified ground as ground_m): the bins' ground averaged across
    the lists. Bins with none are over water: with water (the datum) they
    take it, so interpolation can't carry a bank's ground across the river;
    without it they are left out. L flips s (s = L - s_m) for a path that runs against
    the way's node order. With L, knots past either end are dropped (a bin
    straddling an abutment reads the bank falling away). ends=(z0, z1): the
    deck meets the road at grade at both ends (s = 0 and L), so the ground
    there is the deck top; the dossier gives the reason."""
    out = []
    for bins in zip(*bin_lists):
        g = [b.get("ground_m") for b in bins if b.get("ground_m") is not None]
        if not g and water is not None:
            g = [water]
        if g:
            s = bins[0]["s_m"]
            out.append([r(L - s if L is not None else s, 1), r(sum(g) / len(g), 2)])
    if L is not None:
        out = [k for k in out if 0.0 < k[0] < L]
    if ends is not None:
        out = [[0.0, r(ends[0], 2)]] + out + [[r(L, 1), r(ends[1], 2)]]
    return sorted(out)


V18_BRIDGES = "config/bridge_structures.json"


def road_colors():
    """The v18 bridges' asphalt and lane-paint colors (config/bridge_structures.json,
    Ben Franklin and Walt Whitman dims), so a hand-modeled bridge deck with a
    flat top (bridge_spans deck.top_color) reads like the map's other decks."""
    conf = json.loads((REPO / V18_BRIDGES).read_text())
    d = conf["entries"][0]["dims"]
    note = f"Same as the v18 bridges' deck ({V18_BRIDGES}, Ben Franklin dims): "
    return {"asphalt": {"rgb": d["deck_rgb"]["value"], "estimate": True, "method": "none",
                        "reason": note + d["deck_rgb"]["reason"]},
            "lane_paint": {"rgb": d["lane_rgb"]["value"], "estimate": True, "method": "none",
                           "reason": note + d["lane_rgb"]["reason"]}}


def road_lanes(count, roadway_m, median=False):
    """bridge_spans deck.lanes: count and roadway_m are records (sourced or
    estimated); line sizes and dash rhythm are the v18 bridges'."""
    conf = json.loads((REPO / V18_BRIDGES).read_text())
    d = conf["entries"][0]["dims"]
    same = lambda k: dict(d[k])  # the v18 record as it stands: MUTCD-sourced dashes, estimated line sizes
    out = {"count": count, "roadway_width_m": roadway_m, "line_width_m": same("lane_line_width_m"),
           "line_height_m": same("lane_line_height_m"), "dash_m": same("dash_m"), "gap_m": same("gap_m"),
           "color": "lane_paint"}
    if median:
        out["median"] = True
    return out


def ballast_color():
    """The v18 Ben Franklin's PATCO track-bed color (config/bridge_structures.json
    patco_rgb), for a railway deck with a flat top (the Connecting Railway)."""
    d = json.loads((REPO / V18_BRIDGES).read_text())["entries"][0]["dims"]["patco_rgb"]
    return {"ballast": {"rgb": d["value"], "estimate": True, "method": "none",
                        "reason": f"Same as the v18 Ben Franklin's track beds ({V18_BRIDGES}, patco_rgb): " + d["reason"]}}


# --- Approach decks (Nov. 29) ---
# bridge_spans kit_params.approaches from the approach walks in the measure
# file (scripts/50_landmark_measure.py --approaches): the raised approach
# roads past the main deck's ends, carried down to grade along the City
# street centerlines. The main decks had stopped 28-41 m up, and the photo
# road past them didn't meet the drawn deck.
LANE_M = 3.66  # 12 ft, the Interstate standard lane width (FHWA)
# The City's street centerlines (data/raw/<area>_streets.geojson), from
# pixelphilly.sources.CITY_FEATURES
CENTERLINE = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/Street_Centerline/FeatureServer/0"
LANE_SRC = "https://safety.fhwa.dot.gov/geometric/pubs/mitigationstrategies/chapter3/3_lanewidth.cfm"


def _width_for(cls, parent_w, parent_lanes, n_roots):
    """(width m, lanes, reason) of an approach deck by the centerline's class
    (City Street_Centerline: 1 expressway mainline, 9 and 10 ramps): an
    estimate, since no width is mapped for these segments."""
    if cls in (9, 10):
        return 8.0, 1, (f"A one-lane ramp: a {LANE_M} m lane (12 ft, FHWA: {LANE_SRC}) plus shoulders, about 8 m; "
                        "the City centerline gives the class (9 or 10, ramp), not the width.")
    if cls == 1:
        return 15.0, 3, (f"One direction of an expressway mainline: three {LANE_M} m lanes (12 ft, FHWA: {LANE_SRC}) "
                         "plus shoulders, about 15 m; the City centerline gives the class (1), not the width.")
    w, n = parent_w / n_roots, max(1, round(parent_lanes / n_roots))
    return w, n, ("The deck it continues" + (f", split between its {n_roots} carriageways" if n_roots > 1 else "")
                  + ": the City centerline gives no width.")


APPROACH_MAX_GRADE = 0.10  # deck height over the flat scene ground may change this fast, at most (ease_ground)


def ease_ground(knots, gk, max_grade=APPROACH_MAX_GRADE):
    """Ground knots eased so the deck's height over them (deck top minus
    ground) changes no faster than max_grade: the classified ground under an
    approach steps 2-4 m within 10 m at the edges of fill and beside
    parallel ramps, and the scene's ground is flat, so the deck stepped with
    it (Phase 4, Nov. 30). The height becomes the largest max_grade-limited
    profile under it (where it steps, the high side ramps down to meet the
    low one), raised where needed so both ends keep their measured height
    (where the ends need a steeper ramp, the limit is that ramp's grade).
    A profile that's already within the limit comes back unchanged."""
    if len(gk) < 2:
        return gk
    K = np.asarray(knots, float)
    S = np.array([s for s, _ in gk], float)
    G = np.array([g for _, g in gk], float)
    top = np.interp(S, K[:, 0], K[:, 1])
    h = top - G
    # ends that need a steeper ramp than the limit get the grade they need
    # (Betsy Ross's ramp RS falls 19.7 m in 105 m), so they keep their height
    if S[-1] > S[0]:
        max_grade = max(max_grade, abs(h[-1] - h[0]) / (S[-1] - S[0]) + 1e-9)
    lo = np.min(h[None, :] + max_grade * np.abs(S[:, None] - S[None, :]), axis=1)
    eased = np.maximum.reduce([lo, h[0] - max_grade * (S - S[0]), h[-1] - max_grade * (S[-1] - S)])
    if np.allclose(eased, h, atol=1e-6):
        return gk
    return [[s, r(float(t - e), 2)] for s, t, e in zip(S.tolist(), top, eased)]


def approach_decks(slug, m, ends, datum, deck_color, top_color="asphalt", pier_color="concrete"):
    """kit_params.approaches from m["approaches"] (the measure file). ends:
    {"s0"/"s1": {"width_m": w, "lanes": n, "top_navd88_m": deck top at that
    end}} for the main deck. Each walk becomes one deck along its centerline
    (lon, lat), from the deck or walk it continues (whose height it starts
    at, so the decks meet without a step) to its stop: grade, the LiDAR's
    end, a split (its branches go on as their own decks) or the walk cap.
    Knots are the walk's 10 m bin medians (a bin more than 1.5 m off its
    neighbors' median, a truck or a sign gantry, is dropped); ground knots
    its median classified ground, carried across the bins with none (under
    a wide viaduct the deck hides the ground)."""
    walks = m.get("approaches", [])
    out, end_top, end_ground, width_of, lanes_of = [], {}, {}, {}, {}
    roots = {e: sum(1 for a in walks if a["end"] == e and a["parent"] is None) for e in ("s0", "s1")}
    seg_cls = {}
    for i, a in enumerate(walks):
        bins = a["bins"]
        if not bins:
            continue
        pts = a["pts"]
        L = float(bins[-1]["s_m"])
        if a["stop"] in ("diverge", "cap", "osm_end"):
            L = float(len(bins) * a["bin_m"])
        if a["parent"] is None:
            z0, pw, pl, g0 = ends[a["end"]]["top_navd88_m"], ends[a["end"]]["width_m"], ends[a["end"]]["lanes"], None
            n_roots = roots[a["end"]]
        else:
            if a["parent"] not in end_top:
                continue
            z0, pw, pl, g0 = end_top[a["parent"]], width_of[a["parent"]], lanes_of[a["parent"]], end_ground[a["parent"]]
            n_roots = 1
        cls = a.get("class")
        w, nl, why = _width_for(cls, pw, pl, n_roots)
        med = [b["median_m"] for b in bins]
        # Bins read off a deck overhead (the LiDAR surface sees only the top
        # one). A drop of more than 3 m with no rise before it: the bins
        # before it (Betsy Ross's ramp RS starts under the main approach,
        # Girard Point's lower deck under the upper). A rise of more than 3 m:
        # the bins from it to the next such drop, or to the walk's end
        # (Platt's Penrose Avenue passes under I-95 just before it splits,
        # Phase 4, Nov. 30). A road can't climb or fall 3 m in 10 m.
        over, start = set(), None
        for k in range(1, len(med)):
            if med[k] is None or med[k - 1] is None:
                continue
            if med[k] - med[k - 1] > 3.0 and start is None:
                start = k
            elif med[k - 1] - med[k] > 3.0:
                over.update(range(start if start is not None else 0, k))
                start = None
        tail = start is not None
        if tail:
            over.update(range(start, len(med)))
        first = min((k for k in range(len(med)) if k not in over), default=len(med))
        knots = [[0.0, r(z0, 2)]]
        for k, b in enumerate(bins):
            if k in over or b["median_m"] is None or b["s_m"] <= 0.0:
                continue
            nb = [x for j, x in enumerate(med[max(0, k - 2):k + 3], start=max(0, k - 2)) if x is not None and j not in over]
            if k != first and abs(b["median_m"] - float(np.median(nb))) > 1.5:
                continue
            knots.append([r(b["s_m"], 1), b["median_m"]])
        if tail:
            # the parent ends at its branches' first height, so they meet
            # without a step (without branches: its last good height)
            kids = [next((b["median_m"] for b in c["bins"] if b["median_m"] is not None), None)
                    for c in walks if c["parent"] == i]
            kids = [z for z in kids if z is not None]
            knots.append([r(L, 1), r(float(np.median(kids)), 2) if kids else knots[-1][1]])
        # On an embankment the classified ground is the top of the fill; the
        # measure records the last true ground there (ground_ref_m), so the
        # deck descends with the road instead of dropping at the abutment
        gk = [[r(b["s_m"], 1), b.get("ground_ref_m", b["ground_m"])] for b in bins if b.get("ground_m") is not None]
        if not gk and g0 is not None:
            gk = [[0.0, g0]]
        eased = ease_ground(knots, gk) if len(gk) > 1 else gk
        n_eased = sum(1 for a_, b_ in zip(gk, eased) if abs(a_[1] - b_[1]) > 0.005)
        gk = eased
        end_top[i] = knots[-1][1]
        end_ground[i] = gk[-1][1] if gk else g0
        width_of[i], lanes_of[i] = w, nl
        stop_note = {"at_grade": "where the road is back within 1 m of the ground", "lidar_end": "where the City LiDAR ends",
                     "diverge": "where it splits (its branches go on as their own approach decks)",
                     "cap": "at the walk's 6 km cap, still raised", "osm_end": "where the centerline ends"}[a["stop"]]
        meas = f"output/landmarks/measure/{slug}.json approaches[{i}]"
        entry = {
            "path": src(pts, "lon, lat", CENTERLINE,
                        f"Centerline segments {', '.join(map(str, a['segments']))} ({', '.join(a['names'])}), walked "
                        f"from the {'deck' if a['parent'] is None else 'approach it continues'} by "
                        f"scripts/50_landmark_measure.py --approaches ({meas})."),
            "s0_m": est(0.0, "m along path", "Where it leaves the deck or approach it continues."),
            "s1_m": src(r(L, 1), "m along path", PASDA, f"The walk stops {stop_note} ({meas})."),
            "width_m": est(r(w, 2), "m", why),
            "thickness_m": est(2.0, "m", "Slab and girder depth for about 50 m approach spans, as the v18 approaches (config/bridge_structures.json, method.approach.deck_thickness_m)."),
            "step_m": est(10.0, "m", "Deck boxes 10 m long, one per profile bin; with smooth_top the top is one continuous surface."),
            "knots": src(knots, "[s m along path, deck top m NAVD88]", PASDA,
                         f"The walk's 10 m bin medians within 6 m of the centerline ({meas}), outliers over 1.5 m dropped; "
                         "the first knot is the deck it continues, so they meet without a step."
                         + (f" {len(over)} bins read a deck overhead (a rise or drop of more than 3 m between "
                            "bins, which a road can't make) and are skipped: the deck runs straight across them"
                            + (", ending at the height of the approaches it splits into." if tail else ".") if over else "")),
            **({"ground_knots": src(gk, "[s m along path, ground m NAVD88]", PASDA,
                                    f"The bins' median classified ground ({meas}); none under a wide viaduct, where the "
                                    "kit carries the last known ground. On an embankment, the last true ground before it "
                                    "(the bins' ground_ref_m), since the classified ground there is the top of the fill."
                                    + (f" {n_eased} knots are lowered (an estimate) so the deck's height over the flat "
                                       f"scene ground changes no faster than {APPROACH_MAX_GRADE:.0%} (ease_ground): the "
                                       "measured ground steps 2-4 m at fill edges and beside ramps." if n_eased else ""))} if gk else {}),
            "color": deck_color, "top_color": top_color, "smooth_top": True,
            "lanes": road_lanes(est(nl, "lanes", why), est(r(nl * LANE_M, 2), "m", f"{nl} x {LANE_M} m lanes (FHWA: {LANE_SRC}).")),
            "pier_spacing_m": est(50.0, "m", "As the v18 approaches (config/bridge_structures.json, method.approach.pier_spacing_m): a typical girder approach span; piers aren't mapped."),
            "pier_along_m": est(3.0, "m", "As the v18 approaches' pier caps (method.approach.pier_length_m)."),
            "pier_across_m": est(r(0.7 * w, 2), "m", "A bent most of the deck's width; not mapped."),
            "pier_color": pier_color,
        }
        out.append(entry)
    return out


def with_approaches(fp_ring, approaches, to_m, to_ll, ref_width=None):
    """The footprint ring (lon, lat) joined with each approach deck's
    corridor (its path buffered by half its width plus 2 m), so the kit's
    parts stay inside the footprint the scene replaces. ref_width: the width
    in meters of an approach whose width_m names a dims record."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union

    parts = [Polygon([to_m(p) for p in fp_ring]).buffer(0)]
    for a in approaches:
        w = a["width_m"]
        w = ref_width if isinstance(w, str) else w["value"]
        line = LineString([to_m(p) for p in a["path"]["value"]])
        if line.length > 0:
            parts.append(line.buffer(w / 2 + 2.0, cap_style=2, join_style=2))
    fp = unary_union(parts).buffer(1.0, join_style=2).buffer(-1.0, join_style=2)
    fp = max(getattr(fp, "geoms", [fp]), key=lambda g: g.area)
    ring = [to_ll(q) for q in list(fp.exterior.coords)[:-1]]
    return [[round(a, 7), round(b, 7)] for a, b in ring] + [[round(ring[0][0], 7), round(ring[0][1], 7)]]
