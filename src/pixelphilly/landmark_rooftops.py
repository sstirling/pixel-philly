"""Rooftop detail on the flat-roofed landmark models (v19 landmarks, Dec. 1).

Why: the models' flat roofs are one fixed color (a deliberate choice: only
bridge decks keep the aerial on top), and the drawing model draws exactly
what the render shows. Wanamaker's drew as a bare slab where the v18
building, whose roof sampled the 2024 aerial, had bulkheads and vents
(Phase 4 test drawings, Nov. 30). Stephen chose to add the detail as
geometry and paint, not photo texture (Dec. 1).

Two parts:
  structures()  the rooftop structures (bulkheads, penthouses, mechanical
                enclosures) the LiDAR shows standing on a flat roof, measured
                by scripts/55_landmark_rooftops.py and kept in each dossier's
                "rooftops" block;
  apply()       in landmarks3d.build_one, after the kit: those structures as
                boxes on the roof they stand on, and the roof finish on every
                large flat roof: alternating membrane panels (a drawing
                convention: the panel width is a labeled estimate, the
                colors shades of the measured roof color), and a parapet
                ring where the LiDAR shows one (parapet_rise(), measured; a
                parapet of a fixed size on every roof pushed Reading
                Terminal past its measured height).

Heights are read above the LiDAR's own roof surface under the cap, not above
the model's cap height, so a model whose cap sits a little off the LiDAR
roof (ground reference, a rounded height) still gets each box's true height
over its roof.
"""

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import MultiPolygon, Polygon, box
from shapely.ops import unary_union

from .landmark_parts import DETAIL_OFFSET_M, PARAPET_THICK_M, axes, parapet_wall, perp, shade

# --- Which tops count as flat roofs ---

MIN_CAP_M2 = 150.0     # smaller flat tops (kiosks, pier caps, tower stages) get nothing
ABOVE_TOL_M = 0.3      # a part or facet this far above a cap covers it
THIN_M = 2.0           # a top that's mostly narrower than 2 x this (a cornice ring, a wall) isn't a roof
THIN_SHARE = 0.25

# --- Structures on the LiDAR ---

MIN_RISE_M = 1.5       # cells this far above the roof are a structure (a parapet is about 1 m)
MIN_AREA_M2 = 8.0      # smaller ones (masts, vents, single units) are dropped
EDGE_INSET_M = 1.5     # cells this close to the roof's edge are left out (wall returns, cornices)
ROOF_PERCENTILE = 30.0  # the roof's own height: the 30th percentile of the cap's cells (structures sit above it)
MAX_STRUCT_SHARE = 0.5  # a "structure" over half the roof means the roof's own height was misread
                        # (or the model's roof is a level too low): reported, not added. Raised roof
                        # sections short of that are added: Wanamaker's 3-4.5 m sections, up to
                        # 4,669 m2, are the detail its v18 render had
MAX_RISE_M = 15.0      # a taller one is a tower the model should hold: reported, not added
SMOOTH_M = 0.75        # close/open the cells' outline by this (rasterio shapes are stair-stepped)
SIMPLIFY_M = 1.0

# --- The roof finish (drawing conventions, Dec. 1) ---

PARAPET_BAND_M = (0.25, 1.25)  # the edge band a parapet is read in, m inside the outline (the outer
                               # 0.25 m mixes wall and ground in the 0.5 m cells)
PARAPET_PERCENTILE = 75.0  # of the band's cells: a 0.4 m wall fills under half of a 1 m band
MIN_PARAPET_M = 0.5    # a lower edge rise is noise or a curb, not a parapet
MAX_PARAPET_M = 3.0    # a higher one is a wall or a story, left alone
PANEL_M = 3.0          # membrane panel width: an estimate (single-ply roofing rolls are about 3 m wide)
PANEL_SHADE = (0.96, 1.04)  # alternate panels this much darker and lighter than the roof color
BOX_WALL_SHADE = 0.80  # rooftop structures' walls: the roof color darkened (no measured color)
BOX_TOP_SHADE = 1.05   # and their tops lightened, so each reads against the roof


def _plan(b) -> Polygon:
    rings = b["polys"][0]
    return Polygon(rings[0], rings[1:]).buffer(0)


def _is_deck(b) -> bool:
    return "-deck-" in b["id"] or "roof_rgb" not in b


def flat_caps(buildings, facets, min_area=MIN_CAP_M2) -> list:
    """The flat roofs among a model's prisms: tops with a fixed roof color,
    not bridge decks, with at least min_area m2 left exposed after cutting
    out every prism and facet that stands on or rises over them.
    Returns [{"id", "z", "poly" (exposed, local m), "outline" (the whole
    top), "roof_rgb", "wall_rgb"}], largest first."""
    tops = [(b, _plan(b)) for b in buildings if not _is_deck(b)]
    tri = []
    for f in facets:
        for t in f["t"]:
            p = Polygon([(q[0], q[1]) for q in t])
            if p.area > 1e-3:
                tri.append((max(q[2] for q in t), p))
    out = []
    for b, plan in tops:
        z = float(b["h"])
        if plan.area < min_area:
            continue
        over = [g for o, g in tops if o is not b and float(o["h"]) > z + ABOVE_TOL_M and g.intersects(plan)]
        over += [g for zt, g in tri if zt > z + ABOVE_TOL_M and g.intersects(plan)]
        exposed = plan.difference(unary_union(over)) if over else plan
        exposed = exposed.buffer(0)
        if exposed.area < min_area or exposed.buffer(-THIN_M, join_style=2).area < THIN_SHARE * exposed.area:
            continue
        out.append({"id": b["id"], "z": z, "poly": exposed, "outline": plan,
                    "roof_rgb": list(b["roof_rgb"]), "wall_rgb": list(b["fixed_color"])})
    return sorted(out, key=lambda c: -c["poly"].area)


def structures(cap, dsm, origin, res, min_rise=MIN_RISE_M, min_area=MIN_AREA_M2, inset=EDGE_INSET_M):
    """Rooftop structures the LiDAR shows on one flat roof.

    cap: the roof's exposed plan (local m); dsm: surface heights (m NAVD88)
    on a grid with origin (west, north) and cell size res. Returns
    ([(polygon, median height above the roof, area m2)], [skipped]), where
    skipped lists the masses too big or tall to be rooftop boxes (parts the
    model leaves out: worth a look, not a box)."""
    from rasterio import features
    from rasterio.transform import Affine
    from shapely.geometry import shape

    inner = cap.buffer(-inset, join_style=2)
    if inner.is_empty:
        return [], []
    tr = Affine(res, 0, origin[0], 0, -res, origin[1])
    inside = features.geometry_mask([inner], dsm.shape, tr, invert=True) & np.isfinite(dsm)
    if inside.sum() < 4:
        return [], []
    roof = float(np.percentile(dsm[inside], ROOF_PERCENTILE))
    rise = np.where(inside, dsm - roof, 0.0)
    band = inside & (rise > min_rise)
    got, skipped = [], []
    for geom, _ in features.shapes(band.astype(np.uint8), mask=band, transform=tr):
        p = shape(geom).buffer(SMOOTH_M, join_style=2).buffer(-SMOOTH_M, join_style=2).simplify(SIMPLIFY_M)
        p = p.intersection(inner)
        for q in getattr(p, "geoms", [p]):
            if q.is_empty or q.geom_type != "Polygon" or q.area < min_area:
                continue
            cells = features.geometry_mask([q], dsm.shape, tr, invert=True) & band
            if not cells.any():
                continue
            h = float(np.median(rise[cells]))
            if q.area > MAX_STRUCT_SHARE * cap.area:
                skipped.append({"poly": q, "h": h, "area": q.area,
                                "reason": f"larger than a rooftop box ({q.area:.0f} m2 of a {cap.area:.0f} m2 roof)"})
            elif h > MAX_RISE_M:
                skipped.append({"poly": q, "h": h, "area": q.area,
                                "reason": f"taller than a rooftop box ({h:.1f} m)"})
            else:
                got.append((q, h, q.area))
    return got, skipped


def parapet_rise(outline, dsm, origin, res, inset=EDGE_INSET_M):
    """A flat roof's parapet height on the LiDAR, or None: the rise, above
    the roof's own height (ROOF_PERCENTILE of the cells inset from the edge),
    of the PARAPET_PERCENTILE cell in the PARAPET_BAND_M band just inside the
    outline.
    None when that rise is under MIN_PARAPET_M or over MAX_PARAPET_M."""
    from rasterio import features
    from rasterio.transform import Affine

    inner = outline.buffer(-inset, join_style=2)
    band = outline.buffer(-PARAPET_BAND_M[0], join_style=2).difference(
        outline.buffer(-PARAPET_BAND_M[1], join_style=2))
    if inner.is_empty or band.is_empty:
        return None
    tr = Affine(res, 0, origin[0], 0, -res, origin[1])
    mi = features.geometry_mask([inner], dsm.shape, tr, invert=True) & np.isfinite(dsm)
    mb = features.geometry_mask([band], dsm.shape, tr, invert=True, all_touched=True) & np.isfinite(dsm)
    if mi.sum() < 4 or mb.sum() < 4:
        return None
    rise = float(np.percentile(dsm[mb], PARAPET_PERCENTILE)) - float(np.percentile(dsm[mi], ROOF_PERCENTILE))
    return rise if MIN_PARAPET_M <= rise <= MAX_PARAPET_M else None


def _has_parapet(buildings, cap) -> bool:
    return any("-parapet-" in b["id"] and abs(float(b.get("z0", 0.0)) - cap["z"]) < ABOVE_TOL_M
               and _plan(b).intersects(cap["outline"]) for b in buildings)


def _panels(cap, inner):
    """Strips PANEL_M wide along the roof's long axis, clipped to inner,
    as (triangles at the roof, rgb), alternating PANEL_SHADE."""
    c, u, _, _ = axes(cap["outline"])
    u = np.asarray(u, float)
    v = np.asarray(perp(u), float)
    pts = np.asarray(inner.exterior.coords) if inner.geom_type == "Polygon" else np.vstack(
        [np.asarray(g.exterior.coords) for g in inner.geoms])
    rel = pts - np.asarray(c, float)
    s, t = rel @ u, rel @ v
    z = cap["z"] + DETAIL_OFFSET_M
    out = {k: [] for k in range(len(PANEL_SHADE))}
    n = int(np.ceil((t.max() - t.min()) / PANEL_M))
    for i in range(n):
        t0, t1 = t.min() + i * PANEL_M, min(t.min() + (i + 1) * PANEL_M, t.max())
        corners = [c + u * a + v * b for a, b in ((s.min() - 1, t0), (s.max() + 1, t0), (s.max() + 1, t1), (s.min() - 1, t1))]
        strip = Polygon(corners).intersection(inner)
        for g in getattr(strip, "geoms", [strip]):
            if g.geom_type != "Polygon" or g.area < 0.5:
                continue
            for tri in constrained_delaunay_triangles(g).geoms:
                q = list(tri.exterior.coords)[:3]
                out[i % len(PANEL_SHADE)].append([[float(x), float(y), z] for x, y in q])
    return [(tris, shade(cap["roof_rgb"], PANEL_SHADE[k])) for k, tris in out.items() if tris]


def apply(P, structs, parapets=(), finish=True) -> list:
    """Add the rooftop structures, the measured parapets and (finish) the
    membrane panels to a model's Parts, after its kit has run and before
    P.finish(). structs: [{"poly" (local m), "h" (m above the roof)}], each
    on the flat cap that holds its centroid; parapets: [{"pt" (local
    shapely Point inside the roof), "h"}]. Returns notes."""
    notes = []
    caps = flat_caps(P.buildings, P.facets + [{"t": t} for t in P._paint.values()])
    placed = 0
    for s in structs:
        cap = next((c for c in caps if c["poly"].buffer(0.5).contains(s["poly"].centroid)), None)
        if cap is None:
            notes.append(f"rooftop structure at {tuple(round(x, 1) for x in s['poly'].centroid.coords[0])}: "
                         "no flat roof under it in the model, dropped")
            continue
        g = s["poly"].intersection(cap["poly"])
        for q in getattr(g, "geoms", [g]):
            if q.geom_type == "Polygon" and q.area >= 1.0:
                P.box("rooftop", list(q.exterior.coords)[:-1], cap["z"], cap["z"] + float(s["h"]),
                      shade(cap["roof_rgb"], BOX_WALL_SHADE), shade(cap["roof_rgb"], BOX_TOP_SHADE))
                placed += 1
    if structs:
        notes.append(f"rooftops: {placed} LiDAR-placed boxes on {len(caps)} flat roofs")
    walled = 0
    for pa in parapets:
        cap = next((c for c in caps if c["outline"].contains(pa["pt"])), None)
        if cap is None or _has_parapet(P.buildings, cap):
            continue
        for g in getattr(cap["outline"], "geoms", [cap["outline"]]):
            parapet_wall(P, list(g.exterior.coords)[:-1], cap["z"], float(pa["h"]), cap["wall_rgb"],
                         part="roofparapet")
        walled += 1
    if walled:
        notes.append(f"rooftops: LiDAR-measured parapets on {walled} flat roofs")
    if finish:
        for cap in caps:
            inner = cap["poly"].buffer(-PARAPET_THICK_M, join_style=2)
            if inner.is_empty:
                continue
            for tris, rgb in _panels(cap, inner):
                P.add(tris, rgb)
        if caps:
            notes.append(f"roof finish: membrane panels on {len(caps)} flat roofs")
    return notes
