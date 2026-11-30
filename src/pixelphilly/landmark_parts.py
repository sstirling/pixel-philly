"""Geometry and paint parts for the hand-modeled landmarks (v19; split out
of pixelphilly.landmarks3d for Phase 3, docs/landmarks_phase3_plan.md).

Everything here is generic: triangles, prisms, roofs, domes, wall and
slope planes, painted shapes, the camera-facing test, and Parts, the
collector of a model's scene records. Kits in landmarks3d combine these
with a dossier's values. Coordinates are local meters (east, north, up);
triangles are [[e, n, z] x 3].
"""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import unary_union

DETAIL_OFFSET_M = 0.03  # painted details sit this far off the wall (each layer a further step out)


# --- Geometry primitives (local meters; triangles are [[e, n, z] x 3]) ---

def perp(u):
    return np.array([-u[1], u[0]])


def unit_bearing(deg):
    b = math.radians(deg)
    return np.array([math.sin(b), math.cos(b)])


def rect(c, u, half_l, half_w):
    """Corners of a rectangle centered on c with its long axis along u, CCW."""
    c, u = np.asarray(c, float), np.asarray(u, float) / np.linalg.norm(u)
    v = perp(u)
    pts = [c - u * half_l - v * half_w, c + u * half_l - v * half_w, c + u * half_l + v * half_w,
           c - u * half_l + v * half_w]
    return [tuple(map(float, p)) for p in pts]


def ngon(c, r, n, rot=0.0):
    return [(float(c[0] + r * math.cos(rot + 2 * math.pi * k / n)), float(c[1] + r * math.sin(rot + 2 * math.pi * k / n)))
            for k in range(n)]


def axes(poly):
    """(center, long-axis unit vector, length, width) of a polygon's minimum
    rotated rectangle."""
    r = np.array(poly.minimum_rotated_rectangle.exterior.coords[:4])
    e1, e2 = r[1] - r[0], r[2] - r[1]
    l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
    u = e1 / l1 if l1 >= l2 else e2 / l2
    return r.mean(axis=0), u, float(max(l1, l2)), float(min(l1, l2))


def _up(tri):
    """The triangle wound counterclockwise seen from above (normal up)."""
    a, b, c = (np.asarray(p, float) for p in tri)
    n = np.cross(b - a, c - a)
    return [list(map(float, p)) for p in ((a, b, c) if n[2] >= 0 else (a, c, b))]


def _out(tri, center):
    """The triangle wound so its normal points away from center (x, y)."""
    a, b, c = (np.asarray(p, float) for p in tri)
    n = np.cross(b - a, c - a)
    m = (a + b + c) / 3.0
    away = np.array([m[0] - center[0], m[1] - center[1], 0.0])
    return [list(map(float, p)) for p in ((a, b, c) if np.dot(n, away) >= 0 else (a, c, b))]


def quad(p0, p1, p2, p3):
    return [[list(p0), list(p1), list(p2)], [list(p0), list(p2), list(p3)]]


def pyramid(ring, z0, apex, z1):
    """Sloped faces from a ring at z0 up to an apex (x, y) at z1."""
    ring = list(ring)
    out = []
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        out.append(_up([[a[0], a[1], z0], [b[0], b[1], z0], [apex[0], apex[1], z1]]))
    return out


def gable(r4, z0, z1, run=None):
    """A gable roof over rectangle r4 (rect() corners): ridge parallel to its
    first edge (rect()'s u axis) at z1, eaves at z0, vertical gable ends.
    With `run` shorter than half the width the slopes rise that far inward
    and a flat deck spans between them, the gable ends trapezoids (a roof
    cut off by a deck: Independence Hall). The gable ends are always the
    last triangles: 2, or 4 with a deck (gable_end_count)."""
    c = [np.asarray(p, float) for p in r4]
    P = lambda p, z: [float(p[0]), float(p[1]), float(z)]
    W = float(np.linalg.norm(c[3] - c[0]))
    if run is None or run >= W / 2:
        r0, r1 = (c[0] + c[3]) / 2, (c[1] + c[2]) / 2
        tris = quad(P(c[0], z0), P(c[1], z0), P(r1, z1), P(r0, z1)) + quad(P(c[2], z0), P(c[3], z0), P(r0, z1), P(r1, z1))
        tris = [_up(t) for t in tris]
        tris += [[P(c[1], z0), P(c[2], z0), P(r1, z1)], [P(c[3], z0), P(c[0], z0), P(r0, z1)]]
        return tris
    v = (c[3] - c[0]) / W
    a0, a1, b0, b1 = c[0] + v * run, c[1] + v * run, c[3] - v * run, c[2] - v * run
    tris = quad(P(c[0], z0), P(c[1], z0), P(a1, z1), P(a0, z1)) + quad(P(c[2], z0), P(c[3], z0), P(b0, z1), P(b1, z1))
    tris += quad(P(a0, z1), P(a1, z1), P(b1, z1), P(b0, z1))
    tris = [_up(t) for t in tris]
    tris += quad(P(c[1], z0), P(c[2], z0), P(b1, z1), P(a1, z1)) + quad(P(c[3], z0), P(c[0], z0), P(a0, z1), P(b0, z1))
    return tris


def barrel(r4, z0, z1, segments=12):
    """A barrel vault over rectangle r4 (rect() corners): a circular arc
    across the span through both eaves (z0) and the crown (z1), running the
    rectangle's length (its first edge), built as `segments` flat strips so
    each shades as one band (a distance-field roof shades in patches: the
    Merchants' Exchange, Nov. 28). The rise is capped at half the span (a
    half circle). Returns (vault triangles, arched end-wall triangles);
    barrel_strips gives the strips as paintable planes (ribs)."""
    pts0, pts1, (m0, m1, v) = _barrel_profile(r4, z0, z1, segments)
    P = lambda q: [float(q[0]), float(q[1]), float(q[2])]
    tris = []
    for k in range(segments):
        tris += [_up(t) for t in quad(P(pts0[k]), P(pts1[k]), P(pts1[k + 1]), P(pts0[k + 1]))]
    ends = []
    for pts, m in ((pts0, m0), (pts1, m1)):
        base = [float(m[0]), float(m[1]), float(z0)]
        ends += [[base, P(pts[k]), P(pts[k + 1])] for k in range(segments)]
    return tris, [t for t in ends if _area(t) > 1e-9]


def _barrel_profile(r4, z0, z1, n):
    c = [np.asarray(p, float)[:2] for p in r4]
    W = float(np.linalg.norm(c[3] - c[0]))
    v = (c[3] - c[0]) / W
    a = W / 2
    h = min(z1 - z0, a)
    R = (a * a + h * h) / (2 * h)
    zc = z0 + h - R
    th = math.asin(min(a / R, 1.0))   # half the arc's angle (pi/2 for a half circle)
    m0, m1 = (c[0] + c[3]) / 2, (c[1] + c[2]) / 2
    prof = [(-R * math.sin(-th + 2 * th * k / n), zc + R * math.cos(-th + 2 * th * k / n)) for k in range(n + 1)]
    pts0 = [np.array([*(m0 + v * y), z]) for y, z in prof]
    pts1 = [np.array([*(m1 + v * y), z]) for y, z in prof]
    return pts0, pts1, (m0, m1, v)


def barrel_strips(r4, z0, z1, segments=12):
    """barrel()'s strips as Planes (s along the vault from its first end,
    t across the strip), normals pointing out of the vault."""
    pts0, pts1, (m0, m1, v) = _barrel_profile(r4, z0, z1, segments)
    L = float(np.linalg.norm(pts1[0][:2] - pts0[0][:2]))
    a = np.array([*((pts1[0][:2] - pts0[0][:2]) / L), 0.0])
    out = []
    for k in range(segments):
        d = pts0[k + 1] - pts0[k]
        h = float(np.linalg.norm(d))
        if h < 1e-9:
            continue
        up = d / h
        n = np.cross(a, up)
        mid = (pts0[k] + pts0[k + 1]) / 2
        if np.dot(n, np.array([*(mid[:2] - m0), 0.0])) + n[2] * 1e-3 < 0:
            n = -n
        out.append(Plane(pts0[k], a, up, n, L, h))
    return out


def gable_end_count(r4, run=None):
    """How many of gable()'s last triangles are the gable ends."""
    W = float(np.linalg.norm(np.asarray(r4[3], float) - np.asarray(r4[0], float)))
    return 2 if run is None or run >= W / 2 else 4


def hip_rect(r4, z0, z1, run=None):
    """A hipped roof over rectangle r4 (rect() corners, long axis along its
    first edge): four planes at one pitch rising `run` meters inward (half
    the width when None) to z1. With the full run the ridge runs along the
    long axis, inset half the width from each end (a pyramid on a square);
    a shorter run gives a mansard with a flat top. Exact planes, unlike
    roof_field, whose triangles across a hip shade as light and dark
    patches (the Merchants' Exchange, Nov. 28)."""
    c = [np.asarray(p, float) for p in r4]
    L, W = float(np.linalg.norm(c[1] - c[0])), float(np.linalg.norm(c[2] - c[1]))
    u, v = (c[1] - c[0]) / L, (c[3] - c[0]) / W
    mid = (c[0] + c[2]) / 2
    r = W / 2 if run is None else min(float(run), W / 2)
    hl, hw = max(L / 2 - r, 0.0), max(W / 2 - r, 0.0)
    t = [mid - u * hl - v * hw, mid + u * hl - v * hw, mid + u * hl + v * hw, mid - u * hl + v * hw]
    P = lambda p, z: [float(p[0]), float(p[1]), float(z)]
    tris = []
    for k in range(4):
        tris += quad(P(c[k], z0), P(c[(k + 1) % 4], z0), P(t[(k + 1) % 4], z1), P(t[k], z1))
    if hw > 0 and hl > 0:
        tris += quad(P(t[0], z1), P(t[1], z1), P(t[2], z1), P(t[3], z1))
    return [_up(x) for x in tris if _area(x) > 1e-9]


def roof_field(poly, z0, z1, run, step=None, curve=None, fill=None):
    """A roof over any outline, holes included: the height rises from z0 at
    the outline at (z1 - z0) / run per meter inward and stops at z1. A short
    run gives a mansard with a flat top, a run of half the width a hipped
    roof with ridges. curve (a function from 0..1, the share of the run, to
    0..1, the share of the rise) bends the slope, as for a vault. fill (a
    spacing in meters) adds a grid of points over the flat top, so a wide
    flat roof triangulates locally instead of as long tilted triangles
    spanning it. Returns (slope triangles, flat triangles at z1)."""
    import shapely

    run = max(float(run), 1e-3)
    step = step or max(0.5, min(2.0, run / 3.0))
    pts = []
    for d in [0.0] + list(np.arange(step, run + step, step)):
        g = poly if d == 0 else poly.buffer(-min(d, run), join_style=2)
        if g.is_empty:
            break
        for part in getattr(g, "geoms", [g]):
            for ring in [part.exterior, *part.interiors]:
                n = max(int(ring.length / step), 4)
                pts += [ring.interpolate(k / n, normalized=True).coords[0] for k in range(n)]
    if fill:
        top = poly.buffer(-run - 0.5 * fill, join_style=2)
        if not top.is_empty:
            x0, y0, x1, y1 = top.bounds
            g = [(x, y) for x in np.arange(x0, x1, fill) for y in np.arange(y0, y1, fill)]
            pts += [p for p in g if top.contains(Point(p))]
    pts = np.unique(np.round(np.asarray(pts), 3), axis=0)
    tris = shapely.get_parts(shapely.delaunay_triangles(MultiPoint(pts), tolerance=1e-3))
    keep = poly.buffer(1e-3)
    bound = poly.boundary
    slope, flat = [], []
    for t in tris:
        if not keep.contains(t) or t.area < 1e-6:
            continue
        xy = np.asarray(t.exterior.coords[:3])
        dist = shapely.distance(shapely.points(xy), bound)
        x = np.minimum(1.0, dist / run)
        z = z0 + (z1 - z0) * (np.asarray([curve(v) for v in x]) if curve else x)
        tri = _up([[xy[i, 0], xy[i, 1], z[i]] for i in range(3)])
        (flat if np.all(np.abs(z - z1) < 1e-6) else slope).append(tri)
    return slope, flat


def dome(c, r0, r1, z0, z1, n=8, bands=4):
    """An n-sided dome from radius r0 at z0 curving in to r1 at z1, with a
    flat cap."""
    out = []
    rings = []
    for k in range(bands + 1):
        t = k / bands
        r = r1 + (r0 - r1) * math.cos(t * math.pi / 2)
        z = z0 + (z1 - z0) * math.sin(t * math.pi / 2)
        rings.append([(x, y, z) for x, y in ngon(c, r, n, math.pi / n)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(n):
            q = quad(a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])
            out += [_out(t, c) for t in q]
    top = rings[-1]
    out += [_up([list(top[k]), list(top[(k + 1) % n]), [float(c[0]), float(c[1]), float(z1)]]) for k in range(n)]
    return out


def disc(p, normal, z, r, n=12):
    """A vertical disc of radius r centered at height z on a wall through p
    (x, y) with outward normal (x, y), DETAIL_OFFSET_M off the wall."""
    nrm = np.asarray(normal, float) / np.linalg.norm(normal)
    c = np.asarray(p, float) + nrm * DETAIL_OFFSET_M
    t = np.array([nrm[1], -nrm[0]])
    rim = [[float(c[0] + t[0] * r * math.cos(a)), float(c[1] + t[1] * r * math.cos(a)), float(z + r * math.sin(a))]
           for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    ctr = [float(c[0]), float(c[1]), float(z)]
    out = []
    for k in range(n):
        tri = [ctr, rim[k], rim[(k + 1) % n]]
        a, b, cc = (np.asarray(q) for q in tri)
        if np.dot(np.cross(b - a, cc - a)[:2], nrm) < 0:
            tri = [ctr, rim[(k + 1) % n], rim[k]]
        out.append(tri)
    return out


def parabola(a, b, z_end, z_crown, n=25):
    """n points from a to b (x, y) on a parabola from z_end up to z_crown."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = []
    for s in np.linspace(0.0, 1.0, n):
        p = a + (b - a) * s
        out.append([float(p[0]), float(p[1]), float(z_end + (z_crown - z_end) * (1 - (2 * s - 1) ** 2))])
    return out


def _rings_of(geom):
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type == "Polygon" and not g.is_empty and g.area > 0.5:
            yield g


# --- Painted detail (bespoke per landmark) ---
#
# The drawing model only draws what the render shows (the Phase 2 pilot,
# Nov. 26): big shapes and strong painted marks survive, plain walls get a
# generic window grid. So each kit paints its structure's own detail onto
# its walls and slopes as colored facets DETAIL_OFFSET_M off the surface:
# window bays, pilasters, cornices, dormers, seat rows. Only surfaces the map
# camera sees are painted (the rest would cost facets and show nothing), and
# kits keep every mark at about 1 m or more (5 px at 0.2 m/px), the smallest
# that survived the pilot drawings.

VIEW_BEARING_DEG = 54.0   # the map camera (every config's camera.view_bearing_deg)
VIEW_ELEVATION_DEG = 45.0  # and camera.elevation_deg
FACE_MIN = 0.1            # paint a surface whose normal is at least this toward the camera


def view_forward(bearing=VIEW_BEARING_DEG, elevation=VIEW_ELEVATION_DEG):
    """The camera's view direction (east, north, up), as IsoCamera.basis."""
    b, t = math.radians(bearing), math.radians(elevation)
    return np.array([math.sin(b) * math.cos(t), math.cos(b) * math.cos(t), -math.sin(t)])


class Plane:
    """A flat surface to paint on: point (s, t) is o + a*s + up*t, pushed
    DETAIL_OFFSET_M along the outward normal n; s runs 0..length along it,
    t 0..height up it."""

    def __init__(self, o, a, up, n, length, height):
        self.o, self.a, self.up, self.n = (np.asarray(x, float) for x in (o, a, up, n))
        self.length, self.height = float(length), float(height)

    def pt(self, s, t, off=DETAIL_OFFSET_M):
        p = self.o + self.a * s + self.up * t + self.n * off
        return [float(p[0]), float(p[1]), float(p[2])]


def wall_plane(p0, p1, z0, z1):
    """The vertical wall over edge p0 -> p1 of a counterclockwise ring, from
    z0 to z1; outward is to the right of the edge."""
    p0, p1 = np.asarray(p0, float)[:2], np.asarray(p1, float)[:2]
    d = p1 - p0
    L = float(np.linalg.norm(d))
    a = d / L
    return Plane([p0[0], p0[1], z0], [a[0], a[1], 0.0], [0.0, 0.0, 1.0], [a[1], -a[0], 0.0], L, z1 - z0)


def slope_plane(p0, p1, z0, z1, run):
    """The roof slope rising from edge p0 -> p1 of a counterclockwise ring
    (height z0) inward by `run` meters to z1, such as a mansard."""
    p0, p1 = np.asarray(p0, float)[:2], np.asarray(p1, float)[:2]
    d = p1 - p0
    L = float(np.linalg.norm(d))
    a = np.array([d[0] / L, d[1] / L, 0.0])
    out = np.array([a[1], -a[0], 0.0])
    up = np.array([-out[0] * run, -out[1] * run, z1 - z0])
    h = float(np.linalg.norm(up))
    up /= h
    n = np.cross(a, up)
    if np.dot(n, out + np.array([0.0, 0.0, 1.0])) < 0:
        n = -n
    return Plane([p0[0], p0[1], z0], a, up, n, L, h)


def ring_walls(ring, z0, z1):
    """wall_plane for every edge of a ring (made counterclockwise)."""
    from shapely.geometry.polygon import orient

    r = list(orient(Polygon(ring), 1.0).exterior.coords)[:-1]
    return [wall_plane(r[k], r[(k + 1) % len(r)], z0, z1) for k in range(len(r))
            if np.linalg.norm(np.subtract(r[(k + 1) % len(r)], r[k])) > 0.5]


def faces_camera(plane, bearing=VIEW_BEARING_DEG):
    return float(np.dot(plane.n, -view_forward(bearing))) >= FACE_MIN


# Shapes in a plane's (s, t) coordinates, each a convex outline

def st_rect(s0, s1, t0, t1):
    return [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]


def st_arch(s0, s1, t0, t1, n=6):
    """A round-headed opening: straight sides up to t1 minus half the width,
    then a half circle (n segments) to t1."""
    r = (s1 - s0) / 2
    sc, tc = (s0 + s1) / 2, max(t1 - r, t0)
    head = [(sc + r * math.cos(math.pi * k / n), tc + (t1 - tc) * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return [(s0, t0), (s1, t0)] + head


def st_gable(s0, s1, t0, t1):
    """A pediment or dormer gable: a triangle from base t0 to apex t1."""
    return [(s0, t0), (s1, t0), ((s0 + s1) / 2, t1)]


def bays(plane, bay_m, margin_m=0.0):
    """Centers (s) of the bays along a plane: as many as fit at about bay_m,
    stretched to fill the wall evenly so the pattern is symmetric."""
    span = plane.length - 2 * margin_m
    if span < bay_m * 0.5:
        return []
    n = max(1, int(round(span / bay_m)))
    b = span / n
    return [margin_m + (k + 0.5) * b for k in range(n)]


# --- Parts ---

AERIAL = "aerial"


class Parts:
    """The model's scene records. box() adds a prism with fixed wall and roof
    colors (roof=AERIAL leaves the top to the aerial, for bridge decks),
    tube() a tube, tris() a colored triangle group."""

    def __init__(self, slug):
        self.slug = slug
        self.buildings, self.tubes, self.facets = [], [], []
        self.notes = []
        self._n = 0
        self._paint = {}

    def _id(self, part):
        i = f"lm-{self.slug}-{part}-{self._n}"
        self._n += 1
        return i

    def box(self, part, ring, z0, z1, wall, roof=None, holes=(), facade=None):
        poly = Polygon(ring, list(holes)).buffer(0)
        for g in _rings_of(poly):
            from shapely.geometry.polygon import orient

            g = orient(g, 1.0)
            rings = [np.round(np.asarray(g.exterior.coords)[:-1], 2).tolist()]
            rings += [np.round(np.asarray(h.coords)[:-1], 2).tolist() for h in g.interiors]
            b = {"id": self._id(part), "polys": [rings], "h": round(float(z1), 2), "fixed_color": list(wall)}
            if z0 and z0 > 0:
                b["z0"] = round(float(z0), 2)
            if roof is not AERIAL:
                b["roof_rgb"] = list(roof if roof is not None else wall)
            if facade:
                b["facade"] = dict(facade)
            self.buildings.append(b)

    def tube(self, part, pts, r, rgb):
        self.tubes.append({"id": self._id(part), "pts": [[round(float(c), 2) for c in p] for p in pts],
                           "r": float(r), "color": list(rgb)})

    def paint(self, plane, shapes) -> int:
        """Paint (s, t) shapes [(outline, rgb[, layer])] on a plane the camera sees;
        returns how many were painted (0 for a plane facing away). Painted
        triangles are grouped by color and added by finish()."""
        if not faces_camera(plane):
            return 0
        for shape in shapes:
            # (outline, rgb) or (outline, rgb, layer): a higher layer sits a
            # further DETAIL_OFFSET_M out, so an opening drawn over its
            # surround or a band doesn't z-fight with it
            outline, rgb = shape[0], shape[1]
            layer = shape[2] if len(shape) > 2 else 0
            q = [plane.pt(s, t, DETAIL_OFFSET_M * (1 + layer)) for s, t in outline]
            self._paint.setdefault(tuple(int(c) for c in rgb), []).extend(
                [q[0], q[k], q[k + 1]] for k in range(1, len(q) - 1))
        return len(shapes)

    def add(self, tris, rgb):
        """Triangles grouped with others of the same color (one facet
        record per color at finish(); a mesh of many small quads)."""
        self._paint.setdefault(tuple(int(c) for c in rgb), []).extend(tris)

    def finish(self):
        for rgb, tris in self._paint.items():
            self.tris(tris, rgb)
        self._paint = {}

    def tris(self, tris, rgb):
        if tris:
            self.facets.append({"t": [[[round(float(c), 2) for c in p] for p in t] for t in tris], "c": list(rgb)})

    def plan(self):
        """The model's ground plan: what it covers in the scene."""
        geoms = [Polygon(b["polys"][0][0]) for b in self.buildings]
        geoms += [Polygon([p[:2] for p in t]) for f in self.facets for t in f["t"]
                  if Polygon([p[:2] for p in t]).area > 1e-6]
        return unary_union([g.buffer(0) for g in geoms]) if geoms else Polygon()


def split_flat(poly, tris, z1, run):
    """roof_field's triangles split into the flat roof (at z1 and at least
    `run` inside the outline, where the slope has topped out) and the rest.
    roof_field's own flat set also holds triangles whose corners are all at
    z1 but which span a hip or a valley: those drew as light streaks across
    the slate."""
    inner = poly.buffer(-run + 0.05, join_style=2)
    flat, rest = [], []
    for t in tris:
        at_top = all(abs(p[2] - z1) < 0.05 for p in t)  # roof_field rounds its points to the millimeter
        g = Polygon([p[:2] for p in t])
        c = g.centroid if g.area > 1e-9 else Point(t[0][:2])
        (flat if at_top and inner.contains(c) else rest).append(t)
    return flat, rest


def frustum(c, r0, r1, z0, z1, n=8, rot=None):
    """An n-sided frustum (a prism when r0 == r1) from radius r0 at z0 to r1
    at z1, sides facing out, with a flat cap; with r1 = 0 a spire, its faces
    meeting at the apex (no cap, and no zero-area halves of the quads)."""
    rot = math.pi / n if rot is None else rot
    a = [(x, y, z0) for x, y in ngon(c, r0, n, rot)]
    if r1 <= 0:
        apex = [float(c[0]), float(c[1]), float(z1)]
        return [_out([list(a[k]), list(a[(k + 1) % n]), apex], c) for k in range(n)]
    b = [(x, y, z1) for x, y in ngon(c, r1, n, rot)]
    out = []
    for k in range(n):
        out += [_out(t, c) for t in quad(a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])]
    out += [_up([list(b[k]), list(b[(k + 1) % n]), [float(c[0]), float(c[1]), float(z1)]]) for k in range(n)]
    return out


def chamfered(c, u, half, cut):
    """A square of half-width `half` on axis u with each corner cut off
    `cut` meters along both edges (an octagon, counterclockwise): the
    square clipped by the diamond |x| + |y| <= 2 half - cut."""
    c, u = np.asarray(c, float), np.asarray(u, float)
    v = perp(u)
    k = 2 * half - cut
    diamond = Polygon([tuple(c + u * k), tuple(c + v * k), tuple(c - u * k), tuple(c - v * k)])
    g = Polygon(rect(c, u, half, half)).intersection(diamond)
    return [tuple(map(float, p)) for p in ring_ccw(list(g.exterior.coords)[:-1])]


def ring_ccw(ring):
    from shapely.geometry.polygon import orient

    return list(orient(Polygon(ring), 1.0).exterior.coords)[:-1]


def shade(rgb, k):
    return [int(round(min(255.0, c * k))) for c in rgb]


def _area(t):
    a, b, c = (np.asarray(p, float) for p in t)
    return float(np.linalg.norm(np.cross(b - a, c - a))) / 2


def _toward(tri, center):
    """The triangle wound so its normal points toward center (x, y)."""
    a, b, c = _out(tri, center)
    return [a, c, b]


# --- Classical parts (Phase 3, batch 1): columns, pediments, cornices,
# facade paint and round lanterns. All take resolved local values; a kit
# reads them from the dossier.

MIN_COLUMN_M = 0.9  # thinnest column drawn (0.6 m2 as an octagon; Parts.box keeps prisms of 0.5 m2 and up)


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def colonnade(P, a, b, n, dia, z0, z1, rgb, out=None, offset=0.0, sides=8, part="column", last=True):
    """n round (n-gon) columns of diameter dia standing from z0 to z1,
    spaced evenly from a to b (the end columns' outer faces on a and b),
    pushed `offset` meters along `out` (default: to the right of a -> b,
    outward for a counterclockwise ring). last=False leaves out the column
    at b (a peristyle's corner, which the next side places). Returns the
    column centers."""
    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    out = _unit(out) if out is not None else np.array([u[1], -u[0]])
    centers = []
    for k in range(int(n) if last else int(n) - 1):
        x = dia / 2 + (L - dia) * k / max(int(n) - 1, 1)
        c = a + u * x + out * offset
        P.box(part, ngon(c, dia / 2, sides, math.pi / sides), z0, z1, rgb, rgb)
        centers.append(c)
    return centers


def arc_colonnade(P, c, r, b0, b1, n, dia, z0, z1, rgb, sides=8, part="column"):
    """n columns on a circle of radius r around c, from bearing b0 to b1
    (degrees clockwise from north, both ends included)."""
    c = np.asarray(c, float)[:2]
    out = []
    for k in range(int(n)):
        b = math.radians(b0 + (b1 - b0) * k / max(int(n) - 1, 1))
        p = c + r * np.array([math.sin(b), math.cos(b)])
        P.box(part, ngon(p, dia / 2, sides, math.pi / sides), z0, z1, rgb, rgb)
        out.append(p)
    return out


def pediment(P, f0, f1, back, z0, slope, roof_rgb, tympanum_rgb):
    """A gable roof over the rectangle from the front edge f0 -> f1 back by
    the vector `back` (x, y), eaves at z0, the ridge along `back` rising
    `slope` (rise per run) over the half width; the front triangle (the
    tympanum) in its own color, the back one in the roof color."""
    f0, f1, back = (np.asarray(x, float)[:2] for x in (f0, f1, back))
    w = float(np.linalg.norm(f1 - f0))
    apex = z0 + slope * w / 2
    b0, b1 = f0 + back, f1 + back
    rf, rb = (f0 + f1) / 2, (b0 + b1) / 2
    P.tris([_up(x) for x in quad([*b0, z0], [*f0, z0], [*rf, apex], [*rb, apex])]
           + [_up(x) for x in quad([*f1, z0], [*b1, z0], [*rb, apex], [*rf, apex])]
           + [[[*b1, z0], [*b0, z0], [*rb, apex]]], roof_rgb)
    P.tris([[[*f0, z0], [*f1, z0], [*rf, apex]]], tympanum_rgb)
    return apex


def cornice_slab(P, ring, z, depth, thick, rgb, top=None, part="cornice"):
    """A projecting cornice: a slab `depth` meters proud of the ring's walls,
    `thick` meters deep, its top at z (real geometry, so the drawing gets a
    shadow line)."""
    g = Polygon(ring).buffer(0)
    P.box(part, list(g.buffer(depth, join_style=2).exterior.coords)[:-1], z - thick, z, rgb,
          top if top is not None else rgb, holes=[list(g.exterior.coords)[:-1]])


PARAPET_THICK_M = 0.4  # a parapet wall's drawn thickness (its own size is under the 1 m rule; its height reads)


def parapet_wall(P, ring, z, height, rgb, thick=PARAPET_THICK_M, part="parapet"):
    """A parapet or balustrade: a wall ring `thick` meters deep standing on
    the eave at z, flush with the walls outside, so the roof shows inside.
    (A zero-depth cornice slab, as parapets were drawn before Nov. 28, has
    no area and Parts.box dropped it.)"""
    g = Polygon(ring).buffer(0)
    inner = g.buffer(-thick, join_style=2)
    holes = [list(r.coords)[:-1] for q in _rings_of(inner) for r in [q.exterior]] if not inner.is_empty else []
    P.box(part, list(g.exterior.coords)[:-1], z, z + height, rgb, rgb, holes=holes)


# A 3 x 5 block font for big signs (the PSFS letters are 26-27 ft tall, so
# each cell is over 1 m): rows top to bottom, "#" filled
BLOCK_FONT = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": ["###", "#..", "#..", "#..", "###"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"], "I": ["###", ".#.", ".#.", ".#.", "###"],
    "L": ["#..", "#..", "#..", "#..", "###"], "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"], "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"], "S": ["###", "#..", "###", "..#", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
}


def text_shapes(text, s_center, t0, t1, width, pitch, rgb, layer=2):
    """Block letters (BLOCK_FONT) from t0 to t1, each `width` wide, their
    left edges `pitch` apart, centered on s_center; (outline, rgb, layer)
    shapes for Parts.paint."""
    n = len(text)
    left = s_center - ((n - 1) * pitch + width) / 2
    cw, ch = width / 3, (t1 - t0) / 5
    out = []
    for k, c in enumerate(text):
        for r, row in enumerate(BLOCK_FONT.get(c.upper(), [])):
            for j, cell in enumerate(row):
                if cell == "#":
                    s0 = left + k * pitch + j * cw
                    out.append((st_rect(s0, s0 + cw, t1 - (r + 1) * ch, t1 - r * ch), rgb, layer))
    return out


def paint_facade(P, ring, z0, z1, spec):
    """Window rows on the walls of a ring the camera sees, from z0 to z1.
    spec (resolved meters, heights above z0): bay (window axis spacing),
    rows [[t0, t1, "rect" | "arch", width]], window (rgb), and optionally
    bands [[t0, t1, rgb]] (plinth, string courses, frieze), pilasters
    [width, rgb] at the bay lines with a 0.5 m shadow strip (shadow rgb),
    surround [width, rgb] around each window, text [[string, t0, t1, letter
    width, pitch, rgb]] (block letters centered on the wall), clock [[diameter,
    center height, rgb]] (a dial centered on the wall), min_len (skip
    shorter walls, default one bay). Returns the number of walls painted."""
    bay = spec["bay"]
    shadow = spec.get("shadow")
    n_walls = 0
    for wall in ring_walls(ring, z0, z1):
        if not faces_camera(wall) or wall.length < spec.get("min_len", bay):
            continue
        L = wall.length
        sh = [(st_rect(0, L, t0, t1), rgb) for t0, t1, rgb in spec.get("bands", [])]
        n = max(1, int(L // bay))
        x0 = (L - n * bay) / 2
        top = max(t1 for _, t1, _, _ in spec["rows"]) if spec["rows"] else z1 - z0
        if spec.get("pilasters"):
            pw, prgb = spec["pilasters"]
            lo = min(t0 for t0, _, _, _ in spec["rows"]) - 1.0 if spec["rows"] else 0.0
            for k in range(n + 1):
                x = x0 + k * bay
                if pw / 2 <= x <= L - pw / 2:
                    sh.append((st_rect(x - pw / 2, x + pw / 2, max(0.0, lo), top + 1.0), prgb, 1))
                    if shadow:
                        sh.append((st_rect(x + pw / 2, x + pw / 2 + 0.5, max(0.0, lo), top + 1.0), shadow, 1))
        for k in range(n):
            xc = x0 + (k + 0.5) * bay
            for t0, t1, shape, w in spec["rows"]:
                outline = st_arch(xc - w / 2, xc + w / 2, t0, t1) if shape == "arch" else st_rect(xc - w / 2, xc + w / 2, t0, t1)
                if spec.get("surround"):
                    sw, srgb = spec["surround"]
                    g = Polygon(outline).buffer(sw, join_style=2)
                    sh.append((list(g.exterior.coords)[:-1], srgb, 1))
                sh.append((outline, spec["window"], 2))
        for dia, tc, rgb in spec.get("clock", []):
            # a clock dial centered on the wall, a 16-gon (the faces of a
            # steeple's clock stage; the hands are under the 1 m rule)
            if L >= dia:
                sh.append(([(L / 2 + dia / 2 * math.cos(2 * math.pi * k / 16), tc + dia / 2 * math.sin(2 * math.pi * k / 16))
                            for k in range(16)], rgb, 2))
        for txt, t0, t1, w, pitch, rgb in spec.get("text", []):
            sh += text_shapes(txt, L / 2, t0, t1, w, pitch, rgb)
        P.paint(wall, sh)
        n_walls += 1
    return n_walls


def paint_roof(P, r4, z0, z1, form, spec, run=None):
    """Painted lines on a roof over rectangle r4 as gable() ("gable") or
    hip_rect() ("hip_rect", rising `run` meters inward) builds it, on the slopes and gable ends the
    camera sees. spec (resolved): ridge [w, rgb], a band down from the ridge;
    eave [w, rgb], a band up from the eave; rake [w, rgb] (gables), a band
    under each gable end's raking edges and across its base, the shadow line
    of a pediment's cornices; dormer [w, h, pitch, frame rgb, opening rgb,
    "arch" | "rect"] (dormer_shapes), dormer_faces [compass bearings] (only
    slopes facing within 45 degrees of one). A very low roof otherwise reads as flat
    (Girard College, Nov. 28), and a mansard without its dormers reads as a
    plain band (the Union League, Nov. 28)."""
    c = [np.asarray(p, float)[:2] for p in r4]
    W = float(np.linalg.norm(c[2] - c[1]))
    H = z1 - z0
    if form == "gable":
        r = W / 2 if run is None else min(run, W / 2)  # a deck's gable rises only `run`
        slopes = [(slope_plane(c[0], c[1], z0, z1, r), 0.0), (slope_plane(c[2], c[3], z0, z1, r), 0.0)]
    else:
        slopes = []
        r = W / 2 if run is None else min(run, W / 2)
        for k in range(4):
            sp = slope_plane(c[k], c[(k + 1) % 4], z0, z1, r)
            slopes.append((sp, r / sp.height))  # the hips pull in this much along s per meter up t
    for sp, k in slopes:
        Lw, h = sp.length, sp.height
        sh = []
        if spec.get("eave"):
            w, rgb = spec["eave"]
            w = min(w, h)
            sh.append(([(0, 0), (Lw, 0), (Lw - k * w, w), (k * w, w)], rgb))
        if spec.get("ridge") and Lw - 2 * k * h > 0.5:
            w, rgb = spec["ridge"]
            t0 = max(h - w, 0.0)
            sh.append(([(k * t0, t0), (Lw - k * t0, t0), (Lw - k * h, h), (k * h, h)], rgb))
        if spec.get("dormer") and _faces_any(sp, spec.get("dormer_faces")):
            sh += dormer_shapes(Lw, h, k, *spec["dormer"])
        if sh:
            P.paint(sp, sh)
    if form == "gable" and spec.get("rake") and H > 0 and (run is None or run >= W / 2):
        w, rgb = spec["rake"]
        w = min(w, H)
        x = w * W / (2 * H)  # where a band w below the raking edge meets the base
        for q0, q1 in ((c[1], c[2]), (c[3], c[0])):
            end = wall_plane(q0, q1, z0, z1)
            P.paint(end, [([(0, 0), (W / 2, H), (W / 2, H - w), (x, 0)], rgb),
                          ([(W, 0), (W - x, 0), (W / 2, H - w), (W / 2, H)], rgb),
                          ([(0, 0), (W, 0), (W - min(x, W / 2), w), (min(x, W / 2), w)], rgb)])


def _faces_any(plane, bearings, tol_deg=45.0):
    """Whether a slope's outward horizontal normal lies within tol_deg of
    any compass bearing in `bearings` (None: every slope). Limits painted
    dormers to the slopes a source shows them on (Elfreth's Alley's fronts)."""
    if not bearings:
        return True
    b = math.degrees(math.atan2(plane.n[0], plane.n[1])) % 360
    return any(abs((b - x + 180) % 360 - 180) <= tol_deg for x in bearings)


def dormer_shapes(Lw, h, k, w, dh, pitch, frame_rgb, open_rgb, shape="arch"):
    """Painted dormers across one roof slope Lw long at the eave and h up
    the slope, whose hips pull in k meters along it per meter up (0 for a
    gable's slope): frames w wide and dh up the slope (at most 90% of it),
    centered on the slope's height, every `pitch` meters as far as fit
    between the hips with 0.5 m to spare, the row centered; each with an
    opening inset 0.35 m (at most a fifth of the width). Painted rather than
    built: at the map's 0.2 m/px a dormer is a few pixels deep, and the
    drawing keeps the frame-and-opening pattern, which is what reads."""
    dh = min(dh, 0.9 * h)
    t0 = (h - dh) / 2
    t1 = t0 + dh
    s0, s1 = k * t1 + 0.5, Lw - k * t1 - 0.5
    if s1 - s0 < w:
        return []
    n = int((s1 - s0 - w) / pitch) + 1
    first = (s0 + s1) / 2 - (n - 1) * pitch / 2
    inset = min(0.35, w / 5)
    st = st_arch if shape == "arch" else st_rect
    out = []
    for i in range(n):
        c = first + i * pitch
        out.append((st(c - w / 2, c + w / 2, t0, t1), frame_rgb, 1))
        out.append((st(c - w / 2 + inset, c + w / 2 - inset, t0 + inset, t1 - inset), open_rgb, 2))
    return out


def tholos(P, c, z0, base_d, base_h, ring_d, n_cols, col_d, col_h, cornice_d, cornice_h, dome_h, rgb, roof_rgb,
           sides=16, part="lantern"):
    """A round lantern on a roof (the Merchants' Exchange's, after the
    Choragic Monument of Lysicrates): a drum base_d across and base_h tall,
    a ring of n_cols columns (ring_d across their centers) col_h tall, a
    round cornice and a low dome. Columns are drawn at least MIN_COLUMN_M
    across: thinner ones are below the 1 m drawing rule, and Parts.box drops
    prisms under 0.5 m2. Returns its top height."""
    c = np.asarray(c, float)[:2]
    col_d = max(col_d, MIN_COLUMN_M)
    P.tris(frustum(c, base_d / 2, base_d / 2, z0, z0 + base_h, n=sides), rgb)
    z = z0 + base_h
    arc_colonnade(P, c, ring_d / 2, 0.0, 360.0 * (n_cols - 1) / n_cols, n_cols, col_d, z, z + col_h, rgb, part=part)
    P.tris(frustum(c, ring_d / 2 - col_d / 2, ring_d / 2 - col_d / 2, z, z + col_h, n=sides), shade(rgb, 0.8))  # the cella behind
    z += col_h
    P.tris(frustum(c, cornice_d / 2, cornice_d / 2, z, z + cornice_h, n=sides), rgb)
    z += cornice_h
    P.tris(dome(c, cornice_d / 2 * 0.95, cornice_d / 8, z, z + dome_h, n=sides, bands=3), roof_rgb)
    return z + dome_h
