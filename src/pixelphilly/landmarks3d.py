"""Hand-modeled landmarks: dossier -> scene geometry (v19, Phase 1 of
docs/landmarks_plan.md).

The LiDAR extrudes landmarks into stepped boxes with window grids, and the
drawing model can't add parts the render lacks. Each landmark in a config's
"landmarks3d" list is instead built from its dossier
(config/landmarks/<slug>.json, every value sourced or a labeled estimate;
pixelphilly.landmark_dossier) by the kit the dossier names:

  mansard_tower      City Hall: block, mansards, pavilions, tower, clock, statue
  tower_stages       One Liberty Place: OSM-tagged stages, gables, spire, mast
  stadium_bowl       the Linc, Citizens Bank Park: stepped stands, canopies
  arena_dome         Xfinity Mobile Arena: barrel roof from the LiDAR section
  colonnade_portico  the Art Museum: block, pitched tile roofs, east portico
  gabled_row         Boathouse Row: one house per outline, roof by form
  arch_bascule       Tacony-Palmyra: deck profile, piers, tied arch, trusses
  bridge_spans       batch 5's bridges: deck on a path, piers, truss, deck-arch
                     and stone-arch spans, towers

Output uses the scene's existing records (scripts/05_build_scene.py):
prisms {id, polys, h, z0, fixed_color, roof_rgb} with no "facade" key (so no
window shader), tubes {id, pts, r, color} and colored triangle groups in the
"roof_facets" list {t, c}, which render/render.js draws as plain lit meshes
and 09_check_alignment.py already projects. Heights are meters above local
ground (bridges: above mean high water, the datum of the v18 bridges).

add_landmarks() is the scene builder's hook: it removes the parts each model
covers (replace) and adds the model. Without "landmarks3d" in the config it
does nothing, so other scenes stay byte-identical. paint_field() paints the
NFL field markings into the ground texture; landmark_zones() protects the
models from the water repaint (scripts/10_repaint_water.py).

Kit constants that aren't dimensions of a structure (band widths, segment
counts, the 2 cm offset of painted details) are modeling resolution, set
here; every dimension comes from the dossier.
"""

from __future__ import annotations

import json
import math

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .landmark_dossier import check
from .landmark_parts import *  # noqa: F401,F403 (geometry and paint parts; re-exported for kits and tests)
from .landmark_parts import DETAIL_OFFSET_M, _area, _out, _rings_of, _toward, _up  # noqa: F401
from .projection import REPO_ROOT

FLAG = "landmarks3d"
DOSSIERS = REPO_ROOT / "config" / "landmarks"
REPLACE_SHARE = 0.5     # a part at least this much inside a model's plan is replaced
STAND_BAND_M = 4.0      # stadium stands: band width outward from the field
STAND_SECTORS = 24      # and compass sectors around it
CANOPY_MIN_OFF_AXIS_DEG = 25.0
ROOF_SMOOTH_M = 10.0    # arena roof outline: bumps narrower than twice this are smoothed away  # canopy color only this far off the field's long axis


# --- Dossiers ---

class Dossier:
    """A dossier with its references resolved: v(key) is a dims value,
    val(x) resolves a kit_params entry (a dims key, a record or a plain
    value), color(name) is a color's rgb."""

    def __init__(self, d):
        self.d = d
        self.slug = d["slug"]
        self.kit = d["kit"]
        self.dims = d["dims"]
        self.kp = d["kit_params"]

    def v(self, key):
        return self.dims[key]["value"]

    def val(self, x):
        if isinstance(x, str) and x in self.dims:
            return self.dims[x]["value"]
        if isinstance(x, dict) and "value" in x:
            return x["value"]
        return x

    def color(self, name):
        return list(self.d["colors"][name]["rgb"])

    def has_color(self, name):
        return name in self.d["colors"]


def load(slug) -> Dossier:
    """The dossier for slug, refused if it fails the schema check."""
    d = json.loads((DOSSIERS / f"{slug}.json").read_text())
    entry = {e["slug"]: e for e in json.loads((DOSSIERS / "index.json").read_text())["entries"]}[slug]
    errs = check(d, entry)
    if errs:
        raise ValueError(f"{slug}: dossier fails its check: {errs[:3]}")
    return Dossier(d)


def to_local(frame, lonlat):
    x, y = frame.to_local(float(lonlat[0]), float(lonlat[1]))
    return np.array([float(x), float(y)])


def ring_local(frame, ring):
    a = np.asarray(ring, float)
    x, y = frame.to_local(a[:, 0], a[:, 1])
    return list(zip(np.asarray(x).tolist(), np.asarray(y).tolist()))


def footprint_local(d: Dossier, frame):
    fp = d.d["footprint"]
    rings = [fp["polygon"]] if "polygon" in fp else fp["polygons"]
    return unary_union([Polygon(ring_local(frame, r)).buffer(0) for r in rings])


def delaware_datum() -> float:
    """Mean high water on the Delaware, NAVD88 m: the v18 bridges' scene datum."""
    conf = json.loads((REPO_ROOT / "config" / "bridge_structures.json").read_text())
    return float(conf["datum"]["mhw_navd88_m"]["value"])


# --- Kits ---

def kit_mansard_tower(d: Dossier, frame, P: Parts):
    fp = footprint_local(d, frame)
    c, u, _, _ = axes(fp)
    v = perp(u)
    L, W = d.v("main_block_ns_m"), d.v("main_block_ew_m")
    if L < W:
        L, W = W, L
    court = d.v("courtyard_side_m")
    marble, roof_mansard, terrace = d.color("marble_lit"), d.color("mansard_roof"), d.color("roof_terrace")
    outer, hole = rect(c, u, L / 2, W / 2), rect(c, u, court / 2, court / 2)
    cornice, ridge = d.v("cornice_height_m"), d.v("main_block_height_m")
    # Under the mansard the block's top is slate (with the second pass): the
    # roof mesh has hairline cracks along the hips, and a light top under
    # them drew as streaks
    P.box("block", outer, 0.0, cornice, marble, roof_mansard if d.kp.get("tower_detail") else terrace, holes=[hole])
    second = bool(d.kp.get("tower_detail"))
    slope, flat = roof_field(Polygon(outer, [hole]), cornice, ridge, d.val(d.kp["mansard"]["run_m"]),
                             fill=4.0 if second else None)
    if d.kp.get("tower_detail"):
        # The flat triangles along the hips and ridges are thin slivers that
        # drew as light streaks across the slate: only wide flat roof keeps
        # the terrace color
        flat, slivers = split_flat(Polygon(outer, [hole]), slope + flat, ridge, d.val(d.kp["mansard"]["run_m"]))
        slope = slivers
    P.tris(slope, roof_mansard)
    P.tris(flat, terrace)
    pp = d.kp.get("paint") or {}
    if d.kp.get("tower_detail") and pp:
        # Projecting cornice and string course as slabs, so the drawing gets
        # real shadow lines (sizes in kit_params.tower_detail and paint)
        td = d.kp["tower_detail"]
        cd, ck = d.val(td["cornice_depth_m"]), d.val(td["cornice_m"])
        P.box("cornice", rect(c, u, L / 2 + cd, W / 2 + cd), cornice - ck, cornice, marble, terrace, holes=[outer])
        sc_ = d.val(pp["string_course_m"])
        zs = d.v("basement_story_m") + d.v("principal_story_m")
        P.box("string_course", rect(c, u, L / 2 + sc_, W / 2 + sc_), zs - 0.5, zs, marble, marble, holes=[outer])
    # Pavilions: square in plan (the booklet gives their widths), centered on
    # each front and at each corner, with pyramidal roofs to the LiDAR peaks
    cw, ch, ctop = d.v("center_pavilion_width_m"), d.v("center_pavilion_height_m"), d.v("center_pavilion_top_m")
    boxes = {"pavilions": [], "tower": []}
    run = d.val(d.kp["mansard"]["run_m"])
    # With the booklet's pavilion stories (third story and attic), the
    # pavilion is marble up to its attic and a steep mansard above, as built;
    # without them, a marble box to the booklet height
    staged = "attic_center_m" in d.dims
    z_center = cornice + d.v("third_story_center_m") + d.v("attic_center_m") if staged else ch
    s, sh, stop = d.v("corner_pavilion_side_m"), d.v("corner_pavilion_height_m"), d.v("corner_pavilion_top_m")
    z_corner = cornice + d.v("attic_corner_m") if staged else sh

    def pavilion(kind, p, side, z_m, z_eave, z_top):
        sq = rect(p, u, side / 2, side / 2)
        P.box(f"{kind}_pavilion", sq, 0.0, z_m, marble, roof_mansard)
        boxes["pavilions"].append((kind, sq, z_m, z_eave))
        if z_eave > z_m + 0.5:
            sl, fl = roof_field(Polygon(sq), z_m, z_eave, run)
            P.tris(sl, roof_mansard)
            inset = rect(p, u, side / 2 - run, side / 2 - run)
            P.tris(pyramid(inset, z_eave, p, z_top), roof_mansard)
        else:
            P.tris(pyramid(sq, z_m, p, z_top), roof_mansard)

    for p in (c + u * (L / 2 - cw / 2), c - u * (L / 2 - cw / 2), c + v * (W / 2 - cw / 2), c - v * (W / 2 - cw / 2)):
        pavilion("center", p, cw, z_center, ch, ctop)
    for a in (1, -1):
        for b in (1, -1):
            pavilion("corner", c + u * a * (L / 2 - s / 2) + v * b * (W / 2 - s / 2), s, z_corner, sh, stop)
    if d.kp.get("tower_detail") and pp:
        pavilion_columns(d, P, outer, boxes)
    tc = to_local(frame, d.val(d.kp["tower_center"]))
    if d.kp.get("tower_detail"):
        build_tower(d, P, u, tc, boxes)
    else:
        # The tower: masonry stepping in from its 90 ft base, the clock story
        # with four dials, the dome and the statue
        st = {s_["name"]: s_ for s_ in d.kp["tower_stages"]}
        mas = st["masonry tower"]
        z_top = d.val(mas["z1_m"])
        wb, wt = d.val(mas["width_bottom_m"]), d.val(mas["width_top_m"])
        for k in range(3):
            w = wb + (wt - wb) * k / 2
            P.box("tower", rect(tc, u, w / 2, w / 2), z_top * k / 3, z_top * (k + 1) / 3, marble, marble)
            boxes["tower"].append((rect(tc, u, w / 2, w / 2), z_top * k / 3, z_top * (k + 1) / 3))
        clk = st["clock story"]
        cz1 = z_top + d.val(clk["height_m"])
        cwid = d.val(clk["width_m"])
        P.box("clock_story", rect(tc, u, cwid / 2, cwid / 2), z_top, cz1, marble, marble)
        zc, r = d.val(clk["clock_center_m"]), d.val(clk["clock_diameter_m"]) / 2
        for nrm in (u, -u, v, -v):
            P.tris(disc(tc + nrm * cwid / 2, nrm, zc, r), d.color("clock_face_day"))
        dm = st["dome"]
        dz1 = cz1 + d.val(dm["height_m"])
        P.tris(dome(tc, d.val(dm["width_bottom_m"]) / 2, d.val(dm["width_top_m"]) / 2, cz1, dz1), d.color("dome"))
        sta = st["William Penn statue"]
        P.box("statue", ngon(tc, d.val(sta["width_m"]) / 2, 6), d.val(sta["z0_m"]), d.v("height_total_m"),
              d.color("statue"), d.color("statue"))
    if d.kp.get("paint"):
        paint_city_hall(d, P, c, u, v, L, W, tc, boxes)


def pavilion_columns(d: Dossier, P: Parts, outer, boxes):
    """Freestanding columns on the pavilion fronts the camera sees (on the
    outer walls only), one per story: ten across a center pavilion on the
    principal, second and third stories, a pair each side of the corner
    pavilions' central bay on the two main stories (kit_params.paint)."""
    pp = d.kp["paint"]
    V = d.val
    marble = d.color("marble_lit")
    cw = V(pp["column_m"])
    b1 = d.v("basement_story_m")
    p1 = b1 + d.v("principal_story_m")
    cor = d.v("cornice_height_m")
    ck = V(d.kp["tower_detail"]["cornice_m"])
    edge = Polygon(outer).exterior
    for kind, sq, z_m, _ in boxes["pavilions"]:
        offs = V(pp["center_columns_s_m"] if kind == "center" else pp["corner_columns_s_m"])
        stories = [(b1, p1 - 0.5), (p1, cor - ck)]
        if kind == "center":
            stories.append((cor, cor + d.v("third_story_center_m") - 0.5))
        for k in range(4):
            wall = wall_plane(sq[k], sq[(k + 1) % 4], 0.0, z_m)
            mid = np.asarray(wall.o[:2]) + np.asarray(wall.a[:2]) * wall.length / 2
            if not faces_camera(wall) or edge.distance(Point(*mid)) > 0.1:
                continue
            for s_ in offs:
                for sign in (1, -1):
                    p = mid + np.asarray(wall.a[:2]) * s_ * sign + np.asarray(wall.n[:2]) * cw / 2
                    for z0, z1 in stories:
                        P.box("column", rect(p, wall.a[:2], cw / 2, cw / 2), z0, z1, marble, marble)


def build_tower(d: Dossier, P: Parts, u, tc, boxes):
    """City Hall's tower from kit_params.tower_detail (Nov. 27, second pass;
    HABS photos 22 and 8, the HABS data pages and the Turner booklet): the
    marble base shaft, middle and top stages stepping in under projecting
    cornices, a balcony on each face of the middle and top stages, paired
    columns on the top stage, the light metal clock story with chamfered
    corners, paired columns, the four dials and their hands, the eagles
    and the four corner groups, the octagonal dome with its louvered
    panels and round windows, the collar and pedestal, and Penn as a
    figure. Stage rings go to boxes["tower"] for paint_city_hall."""
    td = d.kp["tower_detail"]
    V = d.val
    marble, metal, bronze = d.color("marble_lit"), d.color("tower_metal"), d.color("statue")
    v = perp(u)
    cd, ck = V(td["cornice_depth_m"]), V(td["cornice_m"])
    zb, zm, zt = V(td["base_top_m"]), V(td["middle_top_m"]), d.v("tower_masonry_top_m")
    wb, wm, wt = d.v("tower_base_width_m"), V(td["middle_width_m"]), V(td["top_width_m"])
    for w, z0, z1 in ((wb, 0.0, zb), (wm, zb, zm), (wt, zm, zt)):
        sq = rect(tc, u, w / 2, w / 2)
        P.box("tower", sq, z0, z1, marble, marble)
        boxes["tower"].append((sq, z0, z1))
        P.box("tower_cornice", rect(tc, u, w / 2 + cd, w / 2 + cd), z1 - ck, z1, marble, marble)
    # Balconies across each face's central bay (lower on the middle stage,
    # upper on the top stage), as slabs with their balustrade's height
    bw, bd = V(td["balcony_width_m"]), V(td["balcony_depth_m"])
    for zbal, w in ((V(td["lower_balcony_m"]), wm), (V(td["upper_balcony_m"]), wt)):
        for n_ in (u, -u, v, -v):
            p = tc + n_ * (w / 2 + bd / 2)
            P.box("balcony", rect(p, perp(n_), bw / 2, bd / 2), zbal - ck, zbal, marble, marble)
    # Paired columns flanking the top stage's window, camera faces only
    cw = V(td["column_m"])
    sq = rect(tc, u, wt / 2, wt / 2)

    def columns(ring, w, z0, z1, rgb):
        for k in range(4):
            wall = wall_plane(ring[k], ring[(k + 1) % 4], z0, z1)
            if not faces_camera(wall):
                continue
            n_ = np.asarray(wall.n[:2])
            mid = np.asarray(wall.o[:2]) + np.asarray(wall.a[:2]) * wall.length / 2
            for s_ in V(td["column_pairs_s_m"]):
                for sign in (1, -1):
                    p = mid + np.asarray(wall.a[:2]) * s_ * sign + n_ * cw / 2
                    P.box("tower_column", rect(p, wall.a[:2], cw / 2, cw / 2), z0, z1, rgb, rgb)

    columns(sq, wt, V(td["upper_balcony_m"]), zt - ck, shade(marble, 1.12))  # lighter than the wall (a drawing cue)
    # The clock story: light painted metal, corners cut back (the recessed
    # corner drums), paired columns flanking each dial, a cornice
    clk = {s_["name"]: s_ for s_ in d.kp["tower_stages"]}["clock story"]
    cz1 = zt + V(clk["height_m"])
    cut = V(td["clock_corner_chamfer_m"])
    oct_ = chamfered(tc, u, wt / 2, cut)
    P.box("clock_story", oct_, zt, cz1, metal, metal)
    P.box("tower_cornice", chamfered(tc, u, wt / 2 + cd, cut), cz1 - ck, cz1, metal, metal)
    zc, r = V(clk["clock_center_m"]), V(clk["clock_diameter_m"]) / 2
    pairs = V(td["column_pairs_s_m"])
    td_cols = dict(td)
    for k in range(4):
        q0, q1 = sq[k], sq[(k + 1) % 4]
        wall = wall_plane(q0, q1, zt, cz1)
        n_ = np.asarray(wall.n[:2])
        mid = np.asarray(wall.o[:2]) + np.asarray(wall.a[:2]) * wall.length / 2
        P.tris(disc(mid, n_, zc, r), d.color("clock_face_day"))
        if faces_camera(wall):
            for s_ in (r + 1.0, r + 1.0 + (pairs[1] - pairs[0])):
                for sign in (1, -1):
                    p = mid + np.asarray(wall.a[:2]) * s_ * sign + n_ * cw / 2
                    P.box("tower_column", rect(p, wall.a[:2], cw / 2, cw / 2), zt, cz1 - ck, metal, metal)
            # The hood's shadow arch over the dial, and the hands at 10:10
            # (s runs to the viewer's right on a wall plane, t up)
            hood, ring_w = V(td["hood_m"]), 0.0
            sc, tcz = wall.length / 2, zc - zt
            arc = lambda rad: [(sc + rad * math.cos(a_), tcz + rad * math.sin(a_)) for a_ in np.linspace(0, math.pi, 10)]
            outer_, inner_ = arc(r + 0.6 + hood), arc(r + 0.6)
            shapes = [([outer_[i], outer_[i + 1], inner_[i + 1], inner_[i]], shade(metal, 0.78)) for i in range(9)]
            h_len, m_len = V(td["hands_m"])
            for ang, length, wid in ((math.radians(305), min(h_len, 0.6 * r), 0.7), (math.radians(60), 0.9 * r, 0.5)):
                dx, dy = math.sin(ang), math.cos(ang)
                px, py = dy * wid / 2, -dx * wid / 2
                shapes.append(([(sc - px, tcz - py), (sc + px, tcz + py), (sc + dx * length + px, tcz + dy * length + py),
                                (sc + dx * length - px, tcz + dy * length - py)], bronze, 3))
            P.paint(wall, shapes)
        # The eagle on the hood under the cornice: a body and two raised
        # wings, dark bronze
        # (on the cornice at the foot of the dome, over the dial's hood:
        # HABS puts it at about 400-405 ft, the clock story's top)
        span, eh = V(td["eagle_span_m"]), V(td["eagle_height_m"])
        e0 = mid - n_ * 0.6
        P.box("eagle", rect(e0, wall.a[:2], 0.6, 0.5), cz1, cz1 + eh * 0.8, bronze, bronze)
        ew = Plane([*(e0 + n_ * 0.55 - np.asarray(wall.a[:2]) * span / 2), cz1], [*wall.a[:2], 0.0], [0, 0, 1],
                   [*n_, 0.0], span, eh)
        if faces_camera(ew):
            P.paint(ew, [([(0.0, eh), (span / 2 - 0.4, eh * 0.35), (span / 2, eh * 0.35), (span / 2 - 0.2, eh * 0.75)], bronze),
                         ([(span, eh), (span / 2 + 0.2, eh * 0.75), (span / 2, eh * 0.35), (span / 2 + 0.4, eh * 0.35)], bronze)])
    # The four groups on round pedestals at the clock story's corners
    gh, gw, gp = V(td["group_height_m"]), V(td["group_width_m"]), V(td["group_pedestal_m"])
    for a_ in (1, -1):
        for b_ in (1, -1):
            p = tc + u * a_ * (wt / 2 - cut * 0.65) + v * b_ * (wt / 2 - cut * 0.65)
            P.box("group_pedestal", ngon(p, gw / 2 + 0.2, 12), cz1, cz1 + gp, metal, metal)
            P.box("group_base", ngon(p, gw / 2, 8, math.pi / 8), cz1 + gp, cz1 + gp + gh * 0.4, bronze, bronze)
            P.box("group", ngon(p, gw / 2 * 0.6, 8, math.pi / 8), cz1 + gp, cz1 + gp + gh, bronze, bronze)
    # The dome: octagonal, bell-shaped, from its 56 ft base to the collar;
    # a louvered panel and a round window on each face the camera sees
    dm = {s_["name"]: s_ for s_ in d.kp["tower_stages"]}["dome"]
    (zcol, dcol), zplat, ped = V(td["collar_m"]), V(td["platform_m"]), V(td["pedestal_m"])
    r0 = V(dm["width_bottom_m"]) / 2
    tris = dome(tc, r0, dcol / 2, cz1, zcol, n=8, bands=6)
    P.tris(tris, metal)
    fwd = view_forward()
    lv_w, lv_h = V(td["louver_m"])
    zo, do_ = V(td["oculus_m"])
    for k in range(8):
        ang = math.pi / 8 + 2 * math.pi * (k + 0.5) / 8
        nh = np.array([math.cos(ang), math.sin(ang)])
        if float(np.dot([nh[0], nh[1], 0.0], -fwd)) < FACE_MIN:
            continue
        # face k spans the dome's ring points k and k+1: sample its radius
        def edge(z):
            t_ = (z - cz1) / (zcol - cz1)
            t_ = min(max(t_, 0.0), 1.0)
            th = math.asin(t_)
            rr = dcol / 2 + (r0 - dcol / 2) * math.cos(th)
            a0 = ngon(tc, rr, 8, math.pi / 8)
            return np.array([*a0[k], z]), np.array([*a0[(k + 1) % 8], z])

        zl0, zl1 = cz1 + 0.8, cz1 + (zcol - cz1) * lv_h
        quad_ = []
        for z_ in (zl0, zl1):
            a, b = edge(z_)
            m = (a + b) / 2
            quad_.append((m + (a - m) * lv_w + np.array([*nh * 0.08, 0.0]), m + (b - m) * lv_w + np.array([*nh * 0.08, 0.0])))
        (a0_, b0_), (a1_, b1_) = quad_
        P.add([_out(t, tc) for t in quad(list(a0_), list(b0_), list(b1_), list(a1_))], shade(metal, 0.8))
        a, b = edge(zo)
        P.tris(disc((a[:2] + b[:2]) / 2 + nh * 0.1, nh, zo, do_ / 2 + 0.35), shade(metal, 1.08))
        P.tris(disc((a[:2] + b[:2]) / 2 + nh * 0.15, nh, zo, do_ / 2), d.color("window"))
    # Collar, platform and the fluted pedestal under the statue
    P.tris(frustum(tc, dcol / 2, dcol / 2, zcol, zplat, n=16), metal)
    sta = {s_["name"]: s_ for s_ in d.kp["tower_stages"]}["William Penn statue"]
    z0 = V(sta["z0_m"])
    P.tris(frustum(tc, dcol / 2 * 0.7, ped / 2, zplat, z0, n=12), metal)
    build_penn(d, P, tc, z0)


def build_penn(d: Dossier, P: Parts, c, z0):
    """William Penn (Turner booklet: 37 ft, 9 ft across the shoulders, a 19
    ft 8 in coat, a hat 7 ft long and 3 ft high, one hand with the charter
    on a tree trunk, the other outstretched), facing northeast: legs, coat,
    shoulders, the outstretched right arm, head and hat, in bronze. The
    proportions between the published figures are estimates."""
    td = d.kp["tower_detail"]["statue"]
    V = d.val
    bronze = d.color("statue")
    f = unit_bearing(V(td["facing_deg"]))
    right = np.array([f[1], -f[0]])
    top = d.v("height_total_m")
    hat_l, hat_h = V(td["hat_m"])
    sh_w = V({s_["name"]: s_ for s_ in d.kp["tower_stages"]}["William Penn statue"]["width_m"])
    head = 1.4
    z_sh = top - hat_h - head            # the shoulders' top
    z_coat = max(z0 + 1.0, z_sh - V(td["coat_m"]) * 0.55)  # the coat's hem (the coat hangs from the collar)
    c = np.asarray(c, float)
    P.box("statue", rect(c, f, 0.5, 0.8), z0, z_coat, bronze, bronze)                  # legs
    P.box("statue", rect(c, f, 0.75, 1.2), z_coat, z_sh - 0.6, bronze, bronze)         # coat
    P.box("statue", rect(c, f, 0.6, sh_w / 2), z_sh - 0.6, z_sh, bronze, bronze)       # shoulders
    P.box("statue", rect(c - right * 1.3 + f * 0.2, f, 0.35, 0.35), z0 + 0.6, z_coat + 0.6, bronze, bronze)  # the trunk under the left hand
    arm_dir = f + right * 0.7
    arm_dir = arm_dir / np.linalg.norm(arm_dir)
    reach = min(V(td["arm_m"]) * 0.6, 3.0)  # the arm reaches out and a little down; its full length includes the shoulder
    P.box("statue", rect(c + right * (sh_w / 2 - 0.3) + arm_dir * reach / 2, arm_dir, reach / 2, 0.3),
          z_sh - 1.1, z_sh - 0.45, bronze, bronze)                                     # outstretched right arm
    P.box("statue", rect(c, f, 0.45, 0.45), z_sh, z_sh + head, bronze, bronze)         # head
    P.box("statue", rect(c, right, hat_l / 2, 0.85), z_sh + head, z_sh + head + 0.3, bronze, bronze)  # the hat's brim
    P.box("statue", rect(c, right, 0.6, 0.5), z_sh + head + 0.3, top, bronze, bronze)  # its crown


def paint_city_hall(d: Dossier, P: Parts, c, u, v, L, W, tc, stage_boxes):
    """City Hall's ornament as paint (kit_params.paint; sizes from the
    Turner booklet where it gives them, otherwise scaled from HABS photo 22
    and labeled): the granite basement, dark window openings per bay with
    arched heads on the wings and square ones with mezzanine windows on the
    curtains, the four entrance arches, the cornice with its shadow line,
    pedimented dormers on the mansard, the pavilions' marble third story and
    attic under slate roofs with their dormers, and the arched openings of
    the tower. Only the fronts the camera sees are painted (Parts.paint)."""
    pp = d.kp["paint"]
    V = d.val
    win, portal, lit, shade_c = d.color("window"), d.color("portal"), d.color("marble_lit"), d.color("marble_facade")
    granite, cornice_c = d.color("granite_base"), d.color("roof_terrace")
    b1 = d.v("basement_story_m")
    p1 = b1 + d.v("principal_story_m")
    s1 = p1 + d.v("second_story_m")
    cor, ridge = d.v("cornice_height_m"), d.v("main_block_height_m")
    run = V(d.kp["mansard"]["run_m"])
    cp, cw = d.v("corner_pavilion_side_m"), d.v("center_pavilion_width_m")
    ww = V(pp["window_width_m"])
    band = V(pp["cornice_band_m"])
    SH = 0.8  # shadow lines: the thinnest mark that survives at 0.2 m/px

    def centered(t0, t1, h):
        m = (t0 + t1) / 2
        return m - h / 2, m + h / 2

    def arch_window(sc, t0, t1, h, w=ww):
        a, b = centered(t0, t1, h)
        return (st_arch(sc - w / 2, sc + w / 2, a, b), win, 2)

    def sq_window(sc, a, b, w=ww):
        return (st_rect(sc - w / 2, sc + w / 2, a, b), win, 2)

    def spread(mid, n, bay):
        return [mid + (k - (n - 1) / 2) * bay for k in range(n)]

    second = bool(d.kp.get("tower_detail"))  # the second pass (Nov. 27)
    trim = shade(lit, 1.12)  # carved stone in the light: a drawing cue, not a measured color
    sur = V(pp["surround_m"]) if second else 0.0

    def framed(shapes):
        """Every dark window with a light carved surround around it."""
        if not second:
            return shapes
        out = []
        for sh_ in shapes:
            if len(sh_) > 2 and sh_[1] == win and sh_[2] == 2:
                g = Polygon(sh_[0]).buffer(sur, join_style=2)
                out.append((list(g.exterior.coords)[:-1], trim, 1))
            out.append(sh_)
        return out

    outer = rect(c, u, L / 2, W / 2)
    for k in range(4):
        p0, p1_ = outer[k], outer[(k + 1) % 4]
        wall = wall_plane(p0, p1_, 0.0, cor)
        if not faces_camera(wall):
            continue
        Lf = wall.length
        half = (Lf - 2 * cp - cw) / 2
        wing = min(V(pp["wing_length_m"]), half)
        curtain = half - wing
        sh = [(st_rect(0, Lf, 0, b1), granite),
              (st_rect(0, Lf, p1 - SH, p1), shade_c),
              (st_rect(0, Lf, cor - band, cor), cornice_c),
              (st_rect(0, Lf, cor - band - SH, cor - band), shade_c)]
        segs = [("corner", 0.0, cp), ("curtain", cp, cp + curtain), ("wing", cp + curtain, cp + half),
                ("center", cp + half, cp + half + cw), ("wing", cp + half + cw, cp + half + cw + wing),
                ("curtain", Lf - cp - curtain, Lf - cp), ("corner", Lf - cp, Lf)]
        for kind, a, b in segs:
            mid = (a + b) / 2
            if kind == "wing":
                if second:
                    pw_ = V(pp["pilaster_m"])
                    for sc in spread(mid, int(V(pp["wing_bays"])) + 1, V(pp["wing_bay_m"])):
                        sh.append((st_rect(sc - pw_ / 2, sc + pw_ / 2, b1, cor - band - SH), trim, 1))
                        sh.append((st_rect(sc + pw_ / 2, sc + pw_ / 2 + 0.5, b1, cor - band - SH), shade_c, 1))
                for sc in spread(mid, int(V(pp["wing_bays"])), V(pp["wing_bay_m"])):
                    sh += [arch_window(sc, b1, p1 - SH, V(pp["wing_principal_window_m"])),
                           arch_window(sc, p1, cor - band - SH, V(pp["wing_second_window_m"]))]
            elif kind == "curtain":
                n = max(1, int(round((b - a) / V(pp["curtain_bay_m"]))))
                for sc in spread(mid, n, (b - a) / n):
                    hm, hz = V(pp["curtain_principal_window_m"]), V(pp["curtain_mezzanine_window_m"])
                    t0, _ = centered(b1, p1 - SH, hm + 1.0 + hz)
                    sh += [sq_window(sc, t0, t0 + hm), sq_window(sc, t0 + hm + 1.0, t0 + hm + 1.0 + hz)]
                    hl, hu = V(pp["curtain_second_upper_window_m"]), V(pp["curtain_second_window_m"])
                    t0, _ = centered(p1, cor - band - SH, hu + 1.0 + hl)
                    sh += [sq_window(sc, t0, t0 + hu), sq_window(sc, t0 + hu + 1.0, t0 + hu + 1.0 + hl)]
            elif kind == "center":
                pw, ph = d.v("portal_width_m"), d.v("portal_height_m")
                sh.append((st_arch(mid - pw / 2, mid + pw / 2, 0.0, ph), portal, 2))
                sh.append(arch_window(mid, p1, cor - band - SH, V(pp["wing_second_window_m"])))
                for sc in (mid - V(pp["wing_bay_m"]) * 1.6, mid + V(pp["wing_bay_m"]) * 1.6):
                    sh += [arch_window(sc, b1, p1 - SH, V(pp["wing_principal_window_m"])),
                           arch_window(sc, p1, cor - band - SH, V(pp["wing_second_window_m"]))]
            else:
                cwid, ch = V(pp["corner_window_m"])
                sh += [arch_window(mid, b1, p1 - SH, ch, cwid), arch_window(mid, p1, cor - band - SH, ch, cwid)]
        P.paint(wall, framed(sh))
        # Dormers on the mansard over the wings and curtains, one per bay
        roof = slope_plane(p0, p1_, cor, ridge, run)
        dw, dh, do = V(pp["dormer_width_m"]), V(pp["dormer_height_m"]), V(pp["dormer_opening_m"])
        dsh = []
        for kind, a, b in segs:
            if kind not in ("wing", "curtain"):
                continue
            n = int(V(pp["wing_bays"])) if kind == "wing" else max(1, int(round((b - a) / V(pp["curtain_bay_m"]))))
            bay = V(pp["wing_bay_m"]) if kind == "wing" else (b - a) / n
            for sc in spread((a + b) / 2, n, bay):
                t0 = 0.6
                dsh += [(st_rect(sc - dw / 2, sc + dw / 2, t0, t0 + dh), lit, 1),
                        (st_gable(sc - dw / 2, sc + dw / 2, t0 + dh, t0 + dh + dw / 3), lit, 1),
                        (st_arch(sc - do / 2, sc + do / 2, t0 + 0.5, t0 + dh - 0.3), win, 2)]
        if second:
            # the cresting along the top of the mansard and the trim at its eave
            dsh += [(st_rect(0, roof.length, 0.0, 0.6), trim), (st_rect(0, roof.length, roof.height - 0.7, roof.height), trim)]
        P.paint(roof, dsh)
    if second:
        # The courtyard fronts the camera sees: an arched window per bay on
        # the two marble stories, with the cornice band
        court = d.v("courtyard_side_m")
        hole_ = rect(c, u, court / 2, court / 2)
        for k in range(4):
            q0, q1 = hole_[(k + 1) % 4], hole_[k]  # clockwise: outward faces into the court
            wall = wall_plane(q0, q1, 0.0, cor)
            if not faces_camera(wall):
                continue
            n_ = max(1, int(round(wall.length / V(pp["curtain_bay_m"]))))
            sh = [(st_rect(0, wall.length, 0, b1), granite), (st_rect(0, wall.length, cor - band, cor), cornice_c),
                  (st_rect(0, wall.length, cor - band - SH, cor - band), shade_c)]
            for sc in spread(wall.length / 2, n_ - 1, wall.length / n_):
                sh += [arch_window(sc, b1, p1 - SH, V(pp["wing_second_window_m"])),
                       arch_window(sc, p1, cor - band - SH, V(pp["wing_second_window_m"]))]
            P.paint(wall, framed(sh))
    # Pavilions above the cornice: the center pavilions' marble third story
    # (a triple arched window) and attic, the corner pavilions' attic, then
    # the pavilion mansard with one large dormer per face
    for kind, sq, z_m, z_eave in stage_boxes["pavilions"]:
        for k in range(4):
            q0, q1 = sq[k], sq[(k + 1) % 4]
            wall = wall_plane(q0, q1, 0.0, z_m)
            if not faces_camera(wall):
                continue
            mid = wall.length / 2
            sh = [(st_rect(0, wall.length, cor - band - SH, cor - band), shade_c),
                  (st_rect(0, wall.length, z_m - band, z_m), cornice_c)]
            if kind == "center":
                lw = V(pp["center_dormer_opening_m"]) * 0.6
                h3 = d.v("third_story_center_m")
                sh += [arch_window(sc, cor, cor + h3, h3 - 2.5, lw) for sc in spread(mid, 3, lw * 1.8)]
                dw2, do2 = V(pp["center_dormer_width_m"]), V(pp["center_dormer_opening_m"])
            else:
                cwid, chh = V(pp["corner_window_m"])
                sh.append(arch_window(mid, cor, z_m - band, min(chh, z_m - band - cor - 0.6), cwid))
                dw2, do2 = V(pp["dormer_width_m"]) * 1.5, V(pp["dormer_opening_m"])
            P.paint(wall, framed(sh))
            if z_eave > z_m + 0.5:
                roof = slope_plane(q0, q1, z_m, z_eave, run)
                dh2 = min(dw2 * 1.2, roof.height - 2.0)
                if dh2 > 2.0:
                    rsh = [(st_rect(mid - dw2 / 2, mid + dw2 / 2, 1.0, 1.0 + dh2 * 0.75), lit, 1),
                           (st_gable(mid - dw2 / 2, mid + dw2 / 2, 1.0 + dh2 * 0.75, 1.0 + dh2), lit, 1),
                           (st_arch(mid - do2 / 2, mid + do2 / 2, 1.5, 1.0 + dh2 * 0.75 - 0.4), win, 2)]
                    if second:
                        rsh += [(st_rect(0, roof.length, 0.0, 0.6), trim)]
                        ph_ = V(pp["porthole_m"])
                        if kind == "center" and roof.height > dh2 + 2.0 + ph_:
                            # the round porthole dormers flanking the great dormer, higher up
                            tz = 1.0 + dh2 + 1.0 + ph_ / 2
                            for sc in (mid - dw2 * 0.9, mid + dw2 * 0.9):
                                rsh += [(ngon((sc, tz), ph_ / 2 + 0.4, 10), trim, 1), (ngon((sc, tz), ph_ / 2, 10), win, 2)]
                    P.paint(roof, rsh)
    if second:
        paint_tower(d, P, stage_boxes, win, trim, shade_c, ridge, framed)
        return
    # The tower's masonry stages: a single tall arched opening per face on
    # the top stage, three on the stage below, above the main block
    aw, ah = V(pp["tower_arch_m"])
    tw, th = V(pp["tower_triple_arch_m"])
    for k, (rings, z0, z1) in enumerate(stage_boxes["tower"]):
        lo = max(z0, ridge + 1.0)
        if z1 - lo < ah:
            continue
        for wall in ring_walls(rings, 0.0, z1):
            if not faces_camera(wall):
                continue
            mid = wall.length / 2
            if k == len(stage_boxes["tower"]) - 1:
                sh = [arch_window(mid, lo, z1 - 2.0, ah, aw)]
            else:
                sh = [arch_window(sc, lo, z1 - 2.0, th, tw) for sc in spread(mid, 3, tw * 2.2)]
            sh.append((st_rect(0, wall.length, z1 - 1.0 - SH, z1 - 1.0), shade_c))
            P.paint(wall, sh)


def paint_tower(d: Dossier, P: Parts, stage_boxes, win, trim, shade_c, ridge, framed):
    """The tower stages' openings (kit_params.tower_detail; HABS photos 22
    and 8): on the base shaft above the roof, two narrow arched windows;
    on the middle stage, three small arches over the lower balcony, one
    tall window in three lights, light corner piers and the frieze of round
    medallions under its cornice; on the top stage, the large arched window
    over the upper balcony in its columned frame."""
    td = d.kp["tower_detail"]
    V = d.val
    ck = V(td["cornice_m"])
    names = ("base", "middle", "top")
    for name, (ring, z0, z1) in zip(names, stage_boxes["tower"]):
        for wall in ring_walls(ring, 0.0, z1):
            if not faces_camera(wall):
                continue
            mid, L = wall.length / 2, wall.length
            sh = []
            if name == "base":
                lo = max(z0, ridge + 1.0)
                if z1 - ck - lo > 6.0:
                    for sc in (mid - 3.0, mid + 3.0):
                        sh.append((st_arch(sc - 0.6, sc + 0.6, lo + 2.0, lo + 2.0 + min(4.5, z1 - ck - lo - 3.0)), win, 2))
            elif name == "middle":
                pier = 1.5
                sh += [(st_rect(0, pier, z0, z1 - ck), trim, 1), (st_rect(L - pier, L, z0, z1 - ck), trim, 1),
                       (st_rect(pier, pier + 0.6, z0, z1 - ck), shade_c, 1), (st_rect(L - pier - 0.6, L - pier, z0, z1 - ck), shade_c, 1)]
                tw, th = V(td["triple_arch_m"])
                zl = V(td["lower_balcony_m"])
                for sc in (mid - tw * 1.8, mid, mid + tw * 1.8):
                    sh.append((st_arch(sc - tw / 2, sc + tw / 2, zl + 2.0, zl + 2.0 + th), win, 2))
                mw, mh = V(td["middle_window_m"])
                t0 = zl + 2.0 + th + 2.5
                t1 = min(t0 + mh, z1 - ck - 2.6)
                sh.append((st_arch(mid - mw / 2, mid + mw / 2, t0, t1), win, 2))
                for sc in (mid - mw / 6, mid + mw / 6):  # the mullions: three lights
                    sh.append((st_rect(sc - 0.25, sc + 0.25, t0, t1 - mw / 2), trim, 3))
                med = V(td["medallion_m"])
                zmed = z1 - ck - 1.3
                for sc in np.arange(pier + 1.5, L - pier - 1.0, 2.5):
                    sh.append((ngon((sc, zmed), med / 2, 8), shade_c, 1))
            else:
                aw, ah = V(td["top_window_m"])
                zu = V(td["upper_balcony_m"])
                sh.append((st_arch(mid - aw / 2, mid + aw / 2, zu + 0.3, min(zu + 0.3 + ah, z1 - ck - 0.8)), win, 2))
            sh.append((st_rect(0, L, z1 - ck - 0.8, z1 - ck), shade_c))  # the shadow under the cornice
            P.paint(wall, framed(sh))


def curtain_wall(d: Dossier):
    """The facade record (facades.compact form) for a glass curtain wall
    from the dossier's kit_params "curtain_wall": the shader's glass band
    (wide panes, thin mullions, a spandrel line per floor) in the measured
    glass color, with the mullion color, floor height and module. None
    without it."""
    from .facades import BAND_GLASS, STYLE_IDS

    cw = d.kp.get("curtain_wall")
    if not cw:
        return None
    return {"s": STYLE_IDS["office_tower"], "w": d.color(cw["mullion"]), "g": d.color(cw["glass"]),
            "f": float(d.val(cw["floor_m"])), "p": float(d.val(cw["module_m"])), "b": BAND_GLASS}


def crown_lines(P: Parts, r4, half_w, z0, z1, fac):
    """The curtain wall's floor lines carried up a glass gable (gable()
    over rect r4, ridge along its first edge): on both slopes and the two
    triangular ends, one line per floor, as thick as the shader's spandrel
    (a fifth of the floor height), in the mullion color."""
    fh, rgb = fac["f"], fac["w"]
    line = 0.2 * fh
    zs = [z for z in np.arange(math.ceil(z0 / fh) * fh, z1, fh) if z - z0 > 0.5]
    for a, b in ((r4[0], r4[1]), (r4[2], r4[3])):
        sp = slope_plane(a, b, z0, z1, half_w)
        k = sp.height / (z1 - z0)
        P.paint(sp, [(st_rect(0, sp.length, (z - z0) * k, min((z - z0 + line) * k, sp.height)), rgb) for z in zs])
    for a, b in ((r4[1], r4[2]), (r4[3], r4[0])):
        w = wall_plane(a, b, z0, z1)
        H, L = w.height, w.length
        sh = []
        for z in zs:
            t0, t1 = z - z0, min(z - z0 + line, H)
            if t0 >= H:
                continue
            x0, x1 = L / 2 * t0 / H, L / 2 * t1 / H
            sh.append(([(x0, t0), (L - x0, t0), (L - x1, t1), (x1, t1)], rgb))
        P.paint(w, sh)


def kit_tower_stages(d: Dossier, frame, P: Parts):
    glass, crown = d.color("glass"), d.color("glass_crown")
    fac = curtain_wall(d)
    mast_h = d.val(d.kp.get("mast_m")) if d.kp.get("mast_m") else 0.0
    for stg in d.kp["stages"]:
        ring = ring_local(frame, d.val(stg["ring"]))
        poly = Polygon(ring).buffer(0)
        top = d.val(stg["top_m"])
        rh = d.val(stg.get("roof_height_m")) or 0.0
        roof = stg.get("roof")
        if roof == "gabled" and rh:
            P.box("stage", ring, 0.0, top - rh, glass, crown, facade=fac)
            c, u, L, W = axes(poly)
            if stg.get("roof_orientation") == "across":
                u, L, W = perp(u), W, L
            r4 = rect(c, u, L / 2, W / 2)
            P.tris(gable(r4, top - rh, top), crown)
            if fac:
                crown_lines(P, r4, W / 2, top - rh, top, fac)
        elif roof == "pyramidal" and rh:
            spire = stg["top_m"] == "height_total_m"
            apex = top - mast_h if spire else top
            P.box("stage", ring, 0.0, top - rh, glass, crown, facade=fac)
            cxy = np.asarray(poly.centroid.coords[0])
            P.tris(pyramid(ring_ccw(ring), top - rh, cxy, apex), d.color("mast") if spire else crown)
            if spire and mast_h:
                P.tube("mast", [[cxy[0], cxy[1], apex - 1.0], [cxy[0], cxy[1], top]],
                       d.val(d.kp["mast_radius_m"]), d.color("mast"))
        else:
            P.box("stage", ring, 0.0, top, glass, crown, facade=fac)


def stand_height(table, k, j):
    """The stand height for band k and sector j of a bowl's stand table:
    the median of the 3 x 3 neighborhood (bands k-1..k+1, sectors j-1..j+1,
    wrapping around north), None where the cell itself has no LiDAR. LiDAR
    noise comes in small clusters (90-135 m at Citizens Bank Park among
    15-22 m stands); the median drops them."""
    rows = table["p90_m"]
    n = table["sectors"]
    if not 0 <= k < len(rows) or rows[k][j % n] is None:
        return None
    win = [rows[kk][jj % n] for kk in (k - 1, k, k + 1) if 0 <= kk < len(rows) for jj in (j - 1, j, j + 1)]
    win = [x for x in win if x is not None]
    return float(np.median(win))


def stand_heights(table, smooth=True):
    """All stand heights (stand_height per band and sector; with
    smooth=False the table's own values), with each
    sector made non-decreasing out to its highest band: seating rakes only
    climb toward the rim, so concourse dips on the way up are filled, while
    plazas and ramps past the rim keep their measured heights."""
    nk, n = len(table["p90_m"]), table["sectors"]
    H = [[stand_height(table, k, j) if smooth else table["p90_m"][k][j] for j in range(n)] for k in range(nk)]
    for j in range(n):
        col = [H[k][j] for k in range(nk)]
        vals = [(h, k) for k, h in enumerate(col) if h is not None]
        if not vals:
            continue
        peak = max(vals)[1]
        run = None
        for k in range(peak + 1):
            if col[k] is None:
                continue
            run = col[k] if run is None else max(run, col[k])
            H[k][j] = run
    return H


STAND_RAY_DEG = 5.0  # stadium stands: one profile ray every this many degrees


def _ray_out(geom, c, u, far):
    """Distance from c along u to the farthest crossing of geom's boundary."""
    from shapely.geometry import LineString

    x = LineString([tuple(c), tuple(c + u * far)]).intersection(geom.boundary)
    pts = [np.asarray(g.coords[0]) for g in getattr(x, "geoms", [x]) if not g.is_empty and g.geom_type == "Point"]
    return max((float(np.linalg.norm(p - c)) for p in pts), default=None)


def _sector_profile(H, bearing, n):
    """Per-band stand heights on a ray at `bearing`: linear between the two
    nearest sector centers (sector j spans bearings j..j+1 times 360/n)."""
    w = 360.0 / n
    x = (bearing / w - 0.5) % n
    j0 = int(math.floor(x))
    j1, f = (j0 + 1) % n, x - math.floor(x)
    out = []
    for row in H:
        a, b = row[j0], row[j1]
        out.append(None if a is None and b is None else a if b is None else b if a is None else a + (b - a) * f)
    return out


# The stands as regular decks (Nov. 27, second pass). The first raked
# surface followed every ray's own LiDAR profile, offset from the jagged
# LiDAR field outline, with 50/50 seat stripes: Stephen called it "abstract
# art". Real stands from above are flat decks of seats in parallel rows,
# cut into sections by aisles, with vertical deck fronts between decks. So:
# rows are offsets of a rounded convex base; each of the bowl's four sides
# climbs one profile (the median of its rays), fitted to flat decks and
# vertical fronts; the sides blend only near the corners.
FASCIA_MIN_DEG = 60.0     # stands: a row steeper than this is a deck front (fascia), not seats
STAND_MIN_Z = 0.3         # the lowest rows sit this far above the scene ground (no z-fighting)
STAND_CORNER_M = 10.0     # base: the field outline's convex hull, corners rounded to this radius
STAND_BLEND_DEG = 7.5     # side profiles blend over this many degrees each side of a corner
STAND_SMOOTH_RAYS = 2     # a ray's outer end is averaged over this many rays each side
PROFILE_STEP_M = 0.5      # side profiles are sampled every this many meters out
STEP_MIN_DEG = 45.0       # a stretch of a side profile steeper than this is a deck front
STEP_MIN_RISE_M = 3.0     # and rises at least this much (less is a kink in one deck: LiDAR bands)
ROW_PERIOD_M = 3.0        # seat rows: a darker row line every this many meters out (two rows)
ROW_LINE_M = 0.6          # the line's width (3 px at 0.2 m/px: a texture, not a mark)
ROW_LINE_SHADE = 0.85     # and its shade of the seat color (a drawing cue, not a color measurement)
AISLE_LIFT_M = 0.05       # aisles sit this far above the rake


def stand_base(field):
    """The stands' inner edge: the field outline's convex hull with its
    corners rounded (STAND_CORNER_M). Offsets of it are the seat rows."""
    hull = field.convex_hull
    inner = hull.buffer(-STAND_CORNER_M, join_style=2)
    return inner.buffer(STAND_CORNER_M, join_style=1) if not inner.is_empty else hull


def fit_decks(o, z, rim):
    """A side profile (heights z at offsets o, every PROFILE_STEP_M) as
    flat decks and vertical fronts: knots [(offset, z)] where two knots at
    one offset are a front. Stretches steeper than STEP_MIN_DEG that rise
    at least STEP_MIN_RISE_M are fronts, at their middle; each stretch
    between is one least-squares rake, clamped to climb and to the rim."""
    o, z = np.asarray(o, float), np.asarray(z, float)
    if len(o) < 2:
        return [(0.0, 0.0)]
    steep = np.diff(z) / np.diff(o) >= math.tan(math.radians(STEP_MIN_DEG))
    runs, k = [], 0  # (first, last) sample index of each front
    while k < len(steep):
        if not steep[k]:
            k += 1
            continue
        j = k  # a run may skip one gentle sample
        while j + 1 < len(steep) and (steep[j + 1] or (j + 2 < len(steep) and steep[j + 2])):
            j += 1
        if z[j + 1] - z[k] >= STEP_MIN_RISE_M:
            runs.append((k, j + 1))
        k = j + 1
    fronts = [float(o[a] + o[b]) / 2 for a, b in runs]
    spans, lo = [], 0
    for a, b in runs:
        spans.append((lo, a))
        lo = b
    spans.append((lo, len(o) - 1))
    starts, ends = [0.0] + fronts, fronts + [float(o[-1])]
    knots, prev = [(0.0, 0.0)], 0.0
    for (a, b), o0, o1 in zip(spans, starts, ends):
        if b - a >= 2:
            slope, icept = np.polyfit(o[a:b + 1], z[a:b + 1], 1)
            slope, icept = max(float(slope), 0.0), float(icept)
        else:
            slope, icept = 0.0, float(np.mean(z[a:b + 1]))
        # Each deck starts with its front (at the field edge, the field wall)
        z0 = min(max(icept + slope * o0, prev, STAND_MIN_Z), rim)
        z1 = min(max(icept + slope * o1, z0), rim)
        knots.append((o0, z0))
        if z1 >= rim - 1e-9 and z0 < rim and slope > 1e-6:
            o_rim = o0 + (rim - z0) / slope  # reaches the rim early: flat from there
            if o_rim < o1:
                knots.append((o_rim, rim))
        knots.append((o1, z1))
        prev = z1
    return knots


def deck_z(knots, o, upper=True):
    """A side profile's height at offset o (upper: the top of a front at
    exactly its offset, else its foot)."""
    if o <= knots[0][0]:
        return knots[0][1] if not upper else max(z for x, z in knots if x == knots[0][0])
    for (x0, z0), (x1, z1) in zip(knots, knots[1:]):
        if x1 == x0:
            if abs(o - x0) < 1e-9:
                return z1 if upper else z0
            continue
        if x0 <= o <= x1:
            if abs(o - x1) < 1e-9:
                same = [z for x, z in knots if abs(x - x1) < 1e-9]
                return max(same) if upper else min(same)
            return z0 + (z1 - z0) * (o - x0) / (x1 - x0)
    return knots[-1][1]


class StandRay:
    __slots__ = ("bearing", "pts", "offs", "kinds", "side", "blend")

    def __init__(self, bearing, pts, offs, kinds, side, blend):
        self.bearing, self.pts, self.offs, self.kinds, self.side, self.blend = bearing, pts, offs, kinds, side, blend


class Stands:
    """stand_layout's result: the base outline, the four side profiles
    (knots, or None for a side without stands), the corner bearings and the
    rays [StandRay]; z(bearing, o) is the stand height anywhere."""

    def __init__(self, base, corners, sides, rays, H, c):
        self.base, self.corners, self.sides, self.rays, self.H, self.c = base, corners, sides, rays, H, c
        self.samples = []

    def side_of(self, bearing):
        """(side, blend share of the neighbor side, neighbor side): side k
        runs clockwise from corner k to corner k+1."""
        cs = self.corners
        k, span, rel = 3, 0.0, 0.0
        for i in range(4):
            span_i = (cs[(i + 1) % 4] - cs[i]) % 360.0
            rel_i = (bearing - cs[i]) % 360.0
            if rel_i < span_i:
                k, span, rel = i, span_i, rel_i
                break
        d0, d1 = rel, span - rel
        if d0 < STAND_BLEND_DEG and d0 <= d1:
            return k, 0.5 * (1 - d0 / STAND_BLEND_DEG), (k - 1) % 4
        if d1 < STAND_BLEND_DEG:
            return k, 0.5 * (1 - d1 / STAND_BLEND_DEG), (k + 1) % 4
        return k, 0.0, k

    def z(self, bearing, o, upper=True):
        k, w, t = self.side_of(bearing)
        if self.sides[k] is None:
            return None
        z = deck_z(self.sides[k], o, upper)
        if w > 0 and self.sides[t] is not None:
            z = (1 - w) * z + w * deck_z(self.sides[t], o, upper)
        return z

    def fronts(self, bearing):
        """Offsets of the deck fronts on the side(s) at this bearing."""
        k, w, t = self.side_of(bearing)
        out = set()
        for s in {k, t} if w > 0 else {k}:
            kn = self.sides[s] or []
            out |= {x0 for (x0, _), (x1, _) in zip(kn, kn[1:]) if x0 == x1}
        return out


def stand_layout(fp, field, c, table, rim, ray_deg=STAND_RAY_DEG) -> Stands:
    """The stands as regular decks (see the note above FASCIA_MIN_DEG).
    Each ray from the field center c gets the raw LiDAR profile of its
    sector (stand_heights, linear between band centers); the rays on each
    side of the base (sides split at the bearings of its rectangle's
    corners) give that side's median profile, fit to decks (fit_decks).
    Every ray then samples its side's profile (blended near the corners) at
    the same offsets: row-line edges every ROW_PERIOD_M and both ends of
    every deck front, out to its own rim (the outer edge of its sector's
    highest band, averaged over STAND_SMOOTH_RAYS rays each side) or the
    footprint. A ray's kinds name each segment: "step" (a front), "line"
    (a row line) or "seat"."""
    H = stand_heights(table)
    n, bw = table["sectors"], table["band_m"]
    c = np.asarray(c, float)
    base = stand_base(field)
    far = fp.hausdorff_distance(field) * 2 + 200.0
    rr = list(base.minimum_rotated_rectangle.exterior.coords)[:4]
    corners = sorted((math.degrees(math.atan2(x - c[0], y - c[1])) % 360.0 for x, y in rr))
    bearings = np.arange(0.0, 360.0, ray_deg)
    raw = []  # per ray: (band-center offsets, heights, end offset) or None
    for bearing in bearings:
        prof = _sector_profile(H, bearing, n)
        vals = [(h, k) for k, h in enumerate(prof) if h is not None]
        if not vals or max(vals)[0] < 1.0:
            raw.append(None)
            continue
        top = max(h for h, _ in vals)
        peak = min(k for h, k in vals if h >= top - 1e-6)
        offs, hs, last = [0.0], [0.0], 0.0
        for k in range(peak + 1):
            if prof[k] is not None:
                last = min(max(prof[k], last), rim)
            offs.append((k + 0.5) * bw)
            hs.append(last)
        offs.append((peak + 1) * bw)
        hs.append(last)
        raw.append((np.asarray(offs), np.asarray(hs), (peak + 1) * bw))
    S = Stands(base, corners, [None] * 4, [], H, c)
    # Side profiles: the median of the side's rays away from the corners
    # (all its rays if none are), out to where fewer than a third reach
    grid = np.arange(0.0, max((r[2] for r in raw if r), default=0.0) + PROFILE_STEP_M, PROFILE_STEP_M)
    by_side = {k: [] for k in range(4)}
    for b, r in zip(bearings, raw):
        if r is not None:
            k, w, _ = S.side_of(b)
            by_side[k].append((w, r))
    for k, rs in by_side.items():
        use = [r for w, r in rs if w == 0.0] or [r for _, r in rs]
        if not use:
            continue
        zs, os_ = [], []
        for o in grid:
            v = [float(np.interp(o, r[0], r[1])) for r in use if o <= r[2] + 1e-9]
            if len(v) < max(1, len(use) / 3):
                break
            os_.append(o)
            zs.append(float(np.median(v)))
        zs = np.maximum.accumulate(np.minimum(zs, rim)) if zs else zs
        S.sides[k] = fit_decks(os_, zs, rim) if len(os_) >= 2 else None
    # Shared sample offsets: row-line edges and every front (both ends)
    top = float(grid[-1]) if len(grid) else 0.0
    marks = {round(float(x), 3) for p in np.arange(0.0, top + ROW_PERIOD_M, ROW_PERIOD_M)
             for x in (p, p + ROW_PERIOD_M - ROW_LINE_M)}
    fronts = {round(x0, 3) for kn in S.sides if kn for (x0, _), (x1, _) in zip(kn, kn[1:]) if x0 == x1}
    knots = {round(x, 3) for kn in S.sides if kn for x, _ in kn}
    samples = sorted([(o, False) for o in fronts] + [(o, True) for o in (marks | knots)])
    S.samples = samples
    rings = {}

    def ring(o):
        if o not in rings:
            rings[o] = base if o == 0 else base.buffer(float(o), join_style=1)
        return rings[o]

    N = len(bearings)
    for i, bearing in enumerate(bearings):
        k, w, _ = S.side_of(bearing)
        if raw[i] is None or S.sides[k] is None:
            S.rays.append(StandRay(float(bearing), None, None, None, k, w))
            continue
        near = [raw[(i + j) % N] for j in range(-STAND_SMOOTH_RAYS, STAND_SMOOTH_RAYS + 1)]
        end = float(np.mean([r[2] for r in near if r is not None]))
        u = unit_bearing(bearing)
        pts, offs = [], []
        for o, upper in [s for s in samples if s[0] < end - 1e-6] + [(end, True)]:
            z = S.z(bearing, o, upper)
            z = z if o == 0 else max(z, STAND_MIN_Z)
            d = _ray_out(ring(o), c, u, far)
            if d is None:
                break
            p = c + u * d
            if o > 0 and not fp.buffer(0.5).contains(Point(p)):
                break
            if pts:
                z = max(z, pts[-1][2])
            pts.append((float(p[0]), float(p[1]), float(z)))
            offs.append(float(o))
        if len(pts) < 3:
            S.rays.append(StandRay(float(bearing), None, None, None, k, w))
            continue
        kinds = []
        for a, b_, oa, ob in zip(pts, pts[1:], offs, offs[1:]):
            run_ = math.hypot(b_[0] - a[0], b_[1] - a[1])
            if ob - oa < 1e-9 and b_[2] - a[2] < 1e-6:
                kinds.append("seat")  # a front of another side: zero length
            elif ob - oa < 1e-9 or math.degrees(math.atan2(b_[2] - a[2], max(run_, 1e-6))) >= FASCIA_MIN_DEG:
                kinds.append("step")
            elif ((oa + ob) / 2) % ROW_PERIOD_M >= ROW_PERIOD_M - ROW_LINE_M:
                kinds.append("line")
            else:
                kinds.append("seat")
        S.rays.append(StandRay(float(bearing), pts, offs, kinds, k, w))
    return S


def paint_exterior(P: Parts, plane, ex, d: Dossier):
    """A stadium's outer walls (kit_params.paint.exterior): "x_panels", a
    grid of square panels with X bracing (the Linc's end walls), or
    "windows", brick bays with a pair of tall windows and a precast cap
    band at the top (Citizens Bank Park)."""
    V = d.val
    L, H = plane.length, plane.height
    if H < 3.0 or L < 2.0:
        return
    sh = []
    if ex["kind"] == "x_panels":
        m, w, rgb = V(ex["module_m"]), V(ex["member_m"]), d.color(ex["member_color"])
        ns, nt = max(1, int(round(L / m))), max(1, int(round(H / m)))
        bs, bt = L / ns, H / nt
        for i in range(ns):
            s0, s1 = i * bs, (i + 1) * bs
            sh.append((st_rect(s0, s0 + w, 0.0, H), rgb))
            for j in range(nt):
                t0, t1 = j * bt, (j + 1) * bt
                sh += [([(s0, t0), (s0 + w, t0), (s1, t1), (s1 - w, t1)], rgb),
                       ([(s1 - w, t0), (s1, t0), (s0 + w, t1), (s0, t1)], rgb)]
    else:
        ww, wh = V(ex["window_m"])
        pair, cap = V(ex["pair_m"]), V(ex["cap_band_m"])
        win = d.color(ex["window_color"])
        sh.append((st_rect(0.0, L, H - cap, H), d.color(ex["cap_color"])))
        top = min(1.5 + wh, H - cap - 1.0)
        if top - 1.5 > 2.0:
            for sc in bays(plane, V(ex["bay_m"])):
                for x in (sc - pair / 2, sc + pair / 2):
                    if ww / 2 <= x <= L - ww / 2:
                        sh.append((st_rect(x - ww / 2, x + ww / 2, 1.5, top), win))
    P.paint(plane, sh)


def kit_stadium_bowl(d: Dossier, frame, P: Parts):
    """The stands as regular decks (stand_layout): seats in one color with a
    darker row line every ROW_PERIOD_M, vertical deck fronts in the fascia
    color (at the Linc the tall fronts show the shadowed suite level under a
    fascia band), and light aisles every section up the rake
    (kit_params.paint). Over the sideline stands the top of the profile
    (canopy height and up) is the white canopy. The back of the stands is a
    wall down to the ground in the facade color. What lies past the rim
    (concourse blocks, ramps) stays as boxes at its measured height."""
    fp = footprint_local(d, frame)
    f = d.kp["field"]
    table = d.val(d.kp["stands"]["table"])
    field = Polygon(ring_local(frame, d.v("field_outline"))).buffer(0)
    u = unit_bearing(d.val(f["bearing"]))
    V = d.val
    seats = d.color("seats")
    rows = shade(seats, ROW_LINE_SHADE)
    wall = d.color("facade_panels") if d.has_color("facade_panels") else d.color("brick")
    rim = d.v("bowl_rim_height_m")
    canopy_min = None
    if d.kp.get("canopies") and "end_rim_height_m" in d.dims:
        # The canopies are what lifts the sideline sectors above the open
        # ends: halfway between the two rim heights separates them
        canopy_min = (rim + d.v("end_rim_height_m")) / 2
    cc = to_local(frame, d.val(f["center"]))
    S = stand_layout(fp, field, cc, table, rim)
    H = S.H
    side = lambda b: abs(float(np.dot(unit_bearing(b), perp(u)))) >= math.sin(math.radians(CANOPY_MIN_OFF_AXIS_DEG))
    canopy = d.color("canopy") if canopy_min is not None else None
    pp = d.kp.get("paint") or {}
    front = d.color(pp["fascia"]) if pp.get("fascia") else wall
    suite = pp.get("suite")
    ex = pp.get("exterior")

    def add(tris, rgb, toward=False):
        tris = [_toward(t, cc) if toward else _up(t) for t in tris if _area(t) > 1e-4]
        if tris:
            P.add(tris, rgb)

    def deck_front(q0, q1, q2, q3):
        """A vertical front (q0 q1 its foot, q3 q2 its top): the fascia, or
        at the Linc's tall fronts the suite level under a fascia band."""
        h = max(q3[2] - q0[2], q2[2] - q1[2])
        if suite and h >= V(suite["min_rise_m"]):
            t = (h - V(suite["band_m"])) / h
            lerp = lambda a, b: [a[k] + (b[k] - a[k]) * t for k in range(3)]
            m0, m1 = lerp(q0, q3), lerp(q1, q2)
            add(quad(list(q0), list(q1), m1, m0), d.color(suite["color"]), True)
            add(quad(m0, m1, list(q2), list(q3)), front, True)
        else:
            add(quad(list(q0), list(q1), list(q2), list(q3)), front, True)

    rays = S.rays
    for A, B in zip(rays, rays[1:] + rays[:1]):
        if not A.pts or not B.pts:
            continue
        b0, b1 = A.bearing, B.bearing
        m = min(len(A.pts), len(B.pts)) - 1
        for i in range(m):
            q0, q1, q2, q3 = A.pts[i], B.pts[i], B.pts[i + 1], A.pts[i + 1]
            kind = "step" if "step" in (A.kinds[i], B.kinds[i]) else A.kinds[i]
            covered = canopy and min(q0[2], q1[2], q2[2], q3[2]) >= canopy_min and side(b0) and side(b1)
            if covered:
                add(quad(list(q0), list(q1), list(q2), list(q3)), canopy)
            elif kind == "step":
                deck_front(q0, q1, q2, q3)
            else:
                add(quad(list(q0), list(q1), list(q2), list(q3)), rows if kind == "line" else seats)
        # The longer profile's extra rows close on the shorter one's rim
        lr, short_end = (A, B.pts[-1]) if len(A.pts) > len(B.pts) else (B, A.pts[-1])
        for i in range(m, len(lr.pts) - 1):
            step_ = lr.kinds[i] == "step"
            add([[list(lr.pts[i]), list(lr.pts[i + 1]), list(short_end)]], front if step_ else seats, step_)
        A, B = A.pts, B.pts
        # The back of the stands, rim to ground, facing out (rays run
        # clockwise, so outward is to the right going from B to A)
        a, bb = A[-1], B[-1]
        P.add([_out(t, cc) for t in quad([a[0], a[1], 0.0], [bb[0], bb[1], 0.0], list(bb), list(a))], wall)
        if ex and np.hypot(a[0] - bb[0], a[1] - bb[1]) > 1.0:
            paint_exterior(P, wall_plane(bb, a, 0.0, min(a[2], bb[2])), ex, d)
    # Aisles: light strips up the rake, one per section along the base,
    # spaced from the field's long axis so the sections sit symmetric about
    # it. Each runs straight out along the base's normal (the rows are
    # offsets of a convex base, so it crosses every row square), skipping
    # deck fronts and the canopy, and stops at the rays' rim
    al = pp.get("aisles")
    if al:
        width, section, acol = V(al["width_m"]), V(al["section_m"]), d.color(al["color"])
        edge = S.base.exterior
        out1 = S.base.buffer(1.0, join_style=1).exterior
        far_ = fp.hausdorff_distance(field) * 2 + 200.0
        s0 = edge.project(Point(*(cc + u * far_)))
        n_a = max(1, int(edge.length // section))
        step = 360.0 / len(rays)
        fpb = fp.buffer(0.5)

        def end_at(b):
            i0 = int(b // step) % len(rays)
            ra, rb = rays[i0], rays[(i0 + 1) % len(rays)]
            return None if not ra.pts or not rb.pts else min(ra.offs[-1], rb.offs[-1])

        for j in range(n_a):
            p0 = np.asarray(edge.interpolate((s0 + (j + 0.5) * edge.length / n_a) % edge.length).coords[0])
            nrm = np.asarray(out1.interpolate(out1.project(Point(*p0))).coords[0]) - p0
            nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
            half = perp(nrm) * width / 2
            prev = None
            for o, upper in S.samples:
                if o <= 0 and not upper:
                    continue
                p = p0 + nrm * o
                b = math.degrees(math.atan2(p[0] - cc[0], p[1] - cc[1])) % 360.0
                end = end_at(b)
                z = S.z(b, o, upper)
                if end is None or o > end or z is None or not fpb.contains(Point(*p)):
                    break
                z = max(z, STAND_MIN_Z) + AISLE_LIFT_M
                cur = (p, z, o, b)
                if prev is not None and o - prev[2] > 1e-6:
                    pa, za, _, ba = prev
                    run_ = float(np.linalg.norm(p - pa))
                    steep_ = math.degrees(math.atan2(z - za, max(run_, 1e-6))) >= FASCIA_MIN_DEG
                    under = canopy and z >= canopy_min + AISLE_LIFT_M and side(b)
                    if under:
                        break
                    if not steep_:
                        add(quad([*(pa - half), za], [*(pa + half), za], [*(p + half), z], [*(p - half), z]), acol)
                prev = cur

    # Past the rim: the cells beyond each sector's highest band, as boxes
    bw, n = table["band_m"], table["sectors"]
    far = fp.hausdorff_distance(field) * 2 + 100.0
    for j in range(n):
        col = [H[k][j] for k in range(len(H))]
        vals = [(h, k) for k, h in enumerate(col) if h is not None]
        if not vals:
            continue
        top = max(h for h, _ in vals)
        peak = min(k for h, k in vals if h >= top - 1e-6)
        b0, b1 = j * 360.0 / n, (j + 1) * 360.0 / n
        wedge = Polygon([tuple(cc)] + [tuple(cc + unit_bearing(a_) * far) for a_ in np.linspace(b0, b1, 5)])
        for k in range(peak + 1, len(H)):
            h = col[k]
            if h is None or h < 1.0:
                continue
            band = field.buffer((k + 1) * bw, join_style=2).difference(field.buffer(k * bw, join_style=2))
            piece = band.intersection(fp).intersection(wedge)
            if piece.is_empty or piece.area < 2.0:
                continue
            for g in _rings_of(piece):
                ring = list(g.exterior.coords)[:-1]
                # The canopy's flat top runs on past the first band at full
                # height: canopy-colored there too (sideline sectors only)
                top_rgb = canopy if (canopy and h >= canopy_min and side((b0 + b1) / 2)) else d.color("roof_overall")
                P.box("concourse", ring, 0.0, min(h, rim), wall, top_rgb,
                      holes=[list(i.coords)[:-1] for i in g.interiors])
                if ex:
                    for w in ring_walls(ring, 0.0, min(h, rim)):
                        paint_exterior(P, w, ex, d)
    P.notes.append("video boards, light towers and scoreboards are not placed (positions not in the dossier)")


def vault_curve(profile, eave, crown, half_width):
    """The arena roof's rise as a function of the share of the way in from
    the edge (0) to the middle (1), from the measured cross-section
    (95th-percentile heights per bin across the roof): both halves averaged,
    made non-decreasing inward, 0 at the edge and 1 in the middle."""
    xs, gs = [], []
    for k, z in enumerate(profile["p95_m"]):
        if z is None:
            continue
        t = profile["from_m"] + (k + 0.5) * profile["bin_m"]
        xs.append(min(1.0, max(0.0, (half_width - abs(t)) / half_width)))
        gs.append(min(1.0, max(0.0, (z - eave) / max(crown - eave, 1e-6))))
    order = np.argsort(xs)
    x = np.concatenate([[0.0], np.asarray(xs)[order], [1.0]])
    g = np.maximum.accumulate(np.concatenate([[0.0], np.asarray(gs)[order], [1.0]]))
    return lambda v: float(np.interp(v, x, g))


def kit_arena_dome(d: Dossier, frame, P: Parts):
    """The roof on its measured outline (the LiDAR roof cells' outline, with
    its rounded corners), vaulted from the eave to the crown along the
    measured cross-section, over a body in the white facade color with the
    'Brow' as a light band under the eave. The pilot's rectangular barrel
    drew as a hangar; the oval-ish roof is what the baseline got right."""
    r = d.kp["roof"]
    eave, crown = d.val(r["eave_m"]), d.val(r["crown_m"])
    roof_rgb, wall = d.color("roof"), d.color("white_facade")
    if r.get("outline"):
        # Opened (shrunk and regrown) by ROOF_SMOOTH_M: the hull of the roof
        # cells catches rooftop equipment and corner notches that read as
        # bumps; the opening keeps the rounded corners
        poly = Polygon(ring_local(frame, d.val(r["outline"]))).buffer(0)
        poly = poly.buffer(-ROOF_SMOOTH_M).buffer(ROOF_SMOOTH_M).simplify(0.3)
    else:
        c, u = to_local(frame, d.val(r["center"])), unit_bearing(d.val(r["bearing"]))
        poly = Polygon(rect(c, u, d.val(r["length_m"]) / 2, d.val(r["width_m"]) / 2))
    from shapely.ops import polylabel

    half = polylabel(poly, tolerance=0.25).distance(poly.exterior)
    curve = vault_curve(d.v("roof_cross_section_m"), eave, crown, d.val(r["width_m"]) / 2)
    ring = list(poly.exterior.coords)[:-1]
    P.box("body", ring, 0.0, eave, wall, roof_rgb)
    # Stop the run just short of the middle so the crown has a flat strip
    # at exactly the measured height
    slope, flat = roof_field(poly, eave, crown, max(half - 0.5, 1.0), step=2.0, curve=curve)
    P.tris(slope + flat, roof_rgb)
    pp = d.kp.get("paint") or {}
    if pp.get("brow_depth_m"):
        brow = d.val(pp["brow_depth_m"])
        for w in ring_walls(ring, 0.0, eave):
            P.paint(w, [(st_rect(0.0, w.length, w.height - brow, w.height), roof_rgb)])


def paint_museum(d: Dossier, P: Parts, fp):
    """The Art Museum's wing walls as in the frontal photo (kit_params.paint,
    shares of the wall height): a darker plinth, two rows of windows between
    broad light pilasters, the light frieze, a shadow line and a projecting
    cornice slab, on the walls the camera sees."""
    pp = d.kp["paint"]
    V = d.val
    H = d.v("main_height_m")
    wall_c, lit, win = d.color("stone_wall"), d.color("stone_lit"), d.color(pp["window"])
    dark = shade(wall_c, 0.78)  # stone in shadow: a drawing cue, not a measured color
    cd, ck = V(pp["cornice_depth_m"]), V(pp["cornice_m"])
    lo, up, fr = V(pp["lower_window_share"]), V(pp["upper_window_share"]), V(pp["frieze_share"])
    ww, bay, pw = V(pp["window_width_share"]) * H, V(pp["bay_share"]) * H, V(pp["pilaster_share"]) * H
    plinth = V(pp["plinth_share"]) * H
    for g in _rings_of(fp):
        ext = list(g.exterior.coords)[:-1]
        P.box("cornice", list(g.buffer(cd, join_style=2).exterior.coords)[:-1], H - ck, H, lit, lit, holes=[ext])
        for wall in ring_walls(ext, 0.0, H):
            if not faces_camera(wall) or wall.length < bay:
                continue
            L = wall.length
            sh = [(st_rect(0, L, 0, plinth), dark), (st_rect(0, L, fr[0] * H, fr[1] * H), lit),
                  (st_rect(0, L, H - ck - 0.6, H - ck), dark)]
            n = int(L // bay)
            x0 = (L - n * bay) / 2
            for k in range(n + 1):
                x = x0 + k * bay
                if pw / 2 <= x <= L - pw / 2:
                    sh += [(st_rect(x - pw / 2, x + pw / 2, plinth, fr[0] * H), lit, 1),
                           (st_rect(x + pw / 2, x + pw / 2 + 0.5, plinth, fr[0] * H), dark, 1)]
            for k in range(n):
                xc = x0 + (k + 0.5) * bay
                for a, b in (lo, up):
                    sh.append((st_rect(xc - ww / 2, xc + ww / 2, a * H, b * H), win, 2))
            P.paint(wall, sh)


def kit_colonnade_portico(d: Dossier, frame, P: Parts):
    fp = footprint_local(d, frame)
    wall, tile = d.color("stone_wall"), d.color("roof_tile")
    eave, peak = d.v("main_height_m"), d.v("roof_peak_m")
    for g in _rings_of(fp):
        P.box("block", list(g.exterior.coords)[:-1], 0.0, eave, wall, tile, holes=[list(i.coords)[:-1] for i in g.interiors])
    slope, flat = roof_field(fp, eave, peak, d.val(d.kp["roof"]["run_m"]))
    P.tris(slope + flat, tile)
    if d.kp.get("paint"):
        paint_museum(d, P, fp)
    for por in d.kp["porticos"]:
        if "center" not in por:
            P.notes.append(f"portico not placed: {por.get('facade')}")
            continue
        pc = to_local(frame, d.val(por["center"]))
        n = unit_bearing(d.val(por["facing_deg"]))
        t = perp(n)
        w, dep = d.val(por["width_m"]), d.val(por["depth_m"])
        ch, dia = d.val(por["column_height_m"]), d.val(por["column_diameter_m"])
        ncol = int(d.val(por["columns"]))
        stone = d.color("stone_lit")
        front = pc + n * (dep - dia / 2)
        for k in range(ncol):
            x = -w / 2 + dia / 2 + (w - dia) * k / max(ncol - 1, 1)
            P.box("column", ngon(front + t * x, dia / 2, 8), 0.0, ch, stone, stone)
        mid = pc + n * dep / 2
        P.box("entablature", rect(mid, t, w / 2, dep / 2), ch, eave, stone, tile)
        apex = eave + d.val(por["pediment_slope"]) * w / 2
        f0, f1 = pc + n * dep - t * w / 2, pc + n * dep + t * w / 2
        b0, b1 = pc - t * w / 2, pc + t * w / 2
        rf, rb = pc + n * dep, pc
        P.tris([_up(x) for x in quad([*b0, eave], [*f0, eave], [*rf, apex], [*rb, apex])]
               + [_up(x) for x in quad([*f1, eave], [*b1, eave], [*rb, apex], [*rf, apex])], tile)
        P.tris([[[*f0, eave], [*f1, eave], [*rf, apex]]], d.color("tympanum"))


NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def paint_boathouse(d: Dossier, P: Parts, ring, ground, eave, ridge, mat, form, gabled, c, u, L, W):
    """One boathouse's walls and roof the camera sees (kit_params.paint):
    white trim along the eaves (walls and roof edge) and gable rakes,
    white-framed windows on each story, dark half-timbering on half-timbered
    upper stories, and gabled dormers on the camera-facing slope where the
    NHL nomination names them ("three gabled dormers")."""
    pp = d.kp["paint"]
    V = d.val
    trim, win, timber = d.color("trim"), d.color("window"), d.color("timber")
    tm, (ww, wh), bay, fm = V(pp["trim_m"]), V(pp["window_m"]), V(pp["window_bay_m"]), V(pp["frame_m"])
    tw, tsp = V(pp["timber_m"])
    stories = [(0.0, ground), (ground, eave)] if eave > ground + 0.5 else [(0.0, eave)]
    half_timber = "half-timber" in mat
    for wall in ring_walls(ring, 0.0, eave):
        if not faces_camera(wall) or wall.length < 2.0:
            continue
        Lw = wall.length
        sh = [(st_rect(0, Lw, eave - tm, eave), trim, 1)]
        if half_timber and len(stories) == 2:
            for x in np.arange(tsp / 2, Lw, tsp):
                sh.append((st_rect(x - tw / 2, x + tw / 2, ground, eave - tm), timber))
            sh.append((st_rect(0, Lw, ground, ground + tw), timber))
        for z0, z1 in stories:
            if z1 - z0 < wh + 1.0:
                continue
            n = max(1, int(Lw // bay))
            tz = (z0 + z1) / 2 + 0.2
            for k in range(n):
                x = (k + 0.5) * Lw / n
                sh += [(st_rect(x - ww / 2 - fm, x + ww / 2 + fm, tz - wh / 2 - fm, tz + wh / 2 + fm), trim, 1),
                       (st_rect(x - ww / 2, x + ww / 2, tz - wh / 2, tz + wh / 2), win, 2)]
        P.paint(wall, sh)
    r4 = rect(c, u, L / 2, W / 2)
    if gabled:
        H = ridge - eave
        for q0, q1 in ((r4[1], r4[2]), (r4[3], r4[0])):  # the gable ends
            end = wall_plane(q0, q1, eave, ridge)
            P.paint(end, [([(0, 0), (0, tm), (W / 2, H), (W / 2, H - tm)], trim, 1),
                          ([(W, 0), (W / 2, H - tm), (W / 2, H), (W, tm)], trim, 1)])
        slopes = [slope_plane(r4[0], r4[1], eave, ridge, W / 2), slope_plane(r4[2], r4[3], eave, ridge, W / 2)]
    else:
        slopes = [slope_plane(q0, q1, eave, ridge, 0.9 * W / 2) for q0, q1 in zip(r4, r4[1:] + r4[:1])]
    words = form.replace("-", " ").split()
    n_d = 0
    if "dormer" in form or "dormers" in form:
        i = next((k for k, w in enumerate(words) if w.startswith("dormer")), 0)
        n_d = next((NUMBER_WORDS[w] for w in reversed(words[:i]) if w in NUMBER_WORDS), 2)
    dw, dh = V(pp["dormer_m"])
    placed = False
    for sp in slopes:
        if not faces_camera(sp):
            continue
        sh = [(st_rect(0, sp.length, 0, tm), trim, 1)]
        if n_d and not placed and sp.length > dw * n_d and sp.height > dh + 1.0:
            placed = True
            for k in range(n_d):
                x = (k + 0.5) * sp.length / n_d
                sh += [(st_rect(x - dw / 2, x + dw / 2, 0.8, 0.8 + dh * 0.7), trim, 1),
                       (st_gable(x - dw / 2, x + dw / 2, 0.8 + dh * 0.7, 0.8 + dh), trim, 1),
                       (st_rect(x - dw / 2 + 0.4, x + dw / 2 - 0.4, 1.1, 0.8 + dh * 0.7 - 0.3), win, 2)]
        P.paint(sp, sh)


def kit_gabled_row(d: Dossier, frame, P: Parts):
    stone = d.color("stone")
    stucco = d.color("stucco")
    for h in d.kp["houses"]:
        ring = ring_local(frame, d.val(h["outline"]))
        poly = Polygon(ring).buffer(0)
        body, ridge, stories = d.val(h["body_m"]), d.val(h["ridge_m"]), d.val(h["stories"])
        # The median surface height of a pitched roof sits about halfway up
        # it, so the eave is about 2 x median - ridge (floored for houses
        # whose ridge is a tower)
        eave = max(2 * body - ridge, 0.6 * body)
        ground = eave / round(stories) if stories >= 1.5 else eave
        mat = h["materials"].lower()
        upper = stucco if any(k in mat for k in ("stucco", "half-timber", "pebble", "shingle")) else stone
        roof = d.color(h["roof_color"])
        P.box("ground_story", ring, 0.0, ground, stone, roof)
        if eave > ground:
            P.box("upper", ring, ground, eave, upper, roof)
        form = h["roof_form"].lower()
        c, u, L, W = axes(poly)
        gabled = "gable" in form and "hipped" not in form
        if gabled:
            P.tris(gable(rect(c, u, L / 2, W / 2), eave, ridge), roof)
        else:
            slope, flat = roof_field(poly, eave, ridge, 0.9 * W / 2)
            P.tris(slope + flat, roof)
        if d.kp.get("paint"):
            paint_boathouse(d, P, ring, ground, eave, ridge, mat, form, gabled, c, u, L, W)


def kit_arch_bascule(d: Dossier, frame, P: Parts):
    datum = delaware_datum()
    kp = d.kp
    a, b = (to_local(frame, p) for p in d.val(kp["deck_axis"]))
    u = (b - a) / np.linalg.norm(b - a)
    v = perp(u)
    w = d.v("deck_width_m")
    thick = d.val(kp["deck_thickness_m"])
    steel, shade, pier_rgb = d.color("steel"), d.color("steel_shade"), d.color("stone_piers")
    deck_arch = d.v("deck_at_arch_navd88_m")
    bins = d.val(kp["deck_profile"])
    # Deck top per bin: the LiDAR median, except bins where arch members
    # lift it (more than 2 m over the deck at the arch), interpolated
    s_b = np.array([x["s_m"] for x in bins], float)
    z_b = np.array([x["median_m"] if x["median_m"] is not None and x["median_m"] < deck_arch + 2.0 else np.nan
                    for x in bins], float)
    ok = ~np.isnan(z_b)
    z_b = np.interp(s_b, s_b[ok], z_b[ok]) - datum
    deck_top = lambda s: float(np.interp(s, s_b, z_b))
    half = (s_b[1] - s_b[0]) / 2 if len(s_b) > 1 else 5.0
    for s, z in zip(s_b, z_b):
        P.box("deck", rect(a + u * s, u, half, w / 2), z - thick, z, shade, AERIAL)
    along, across = d.val(kp["pier_size_m"])
    for s in d.val(kp["pier_s_m"]):
        P.box("pier", rect(a + u * s, u, along / 2, across / 2), 0.0, deck_top(s) - thick, pier_rgb, pier_rgb)
    # The tied arch: two ribs on a parabola from deck level at the arch ends
    # to the measured crown, hangers and top bracing
    s0, s1 = d.val(kp["arch_s_m"])
    crown = d.v("arch_crown_navd88_m") - datum
    zr = deck_top((s0 + s1) / 2)
    rib_r = d.val(kp["rib_radius_m"])
    off = w / 2 + rib_r
    ribs = {}
    for side in (1, -1):
        pts = parabola(a + u * s0 + v * side * off, a + u * s1 + v * side * off, zr, crown)
        ribs[side] = pts
        P.tube("rib", pts, rib_r, steel)
    pp = kp.get("paint")
    if pp:
        # The rib as a truss: a lower chord springing inside the upper one's
        # ends, deepening the rib toward the piers, and a zigzag web
        depth, ins = d.val(pp["rib_crown_depth_m"]), d.val(pp["rib_spring_inset_m"])
        l0, l1 = s0 + ins, s1 - ins
        hs_ = d.val(kp["hanger_spacing_m"])
        z_up = lambda s: zr + (crown - zr) * (1 - (2 * (s - s0) / (s1 - s0) - 1) ** 2)
        z_lo = lambda s: zr + (crown - depth - zr) * (1 - (2 * (s - l0) / (l1 - l0) - 1) ** 2)
        for side in (1, -1):
            P.tube("rib_lower", parabola(a + u * l0 + v * side * off, a + u * l1 + v * side * off, zr, crown - depth),
                   rib_r * 0.7, steel)
            nodes = list(np.arange(l0, l1 + 1e-6, hs_))
            for k in range(len(nodes) - 1):
                sa, sb = nodes[k], nodes[k + 1]
                pa, pb = a + u * sa + v * side * off, a + u * sb + v * side * off
                seg = [[*pa, z_lo(sa)], [*pb, z_up(sb)]] if k % 2 == 0 else [[*pa, z_up(sa)], [*pb, z_lo(sb)]]
                P.tube("rib_web", seg, 0.25, steel)
    hs, clear = d.val(kp["hanger_spacing_m"]), d.val(kp["strut_clearance_m"])
    span = s1 - s0
    for k, s in enumerate(np.arange(s0 + hs, s1 - hs / 2, hs)):
        x = (s - s0) / span
        zrib = zr + (crown - zr) * (1 - (2 * x - 1) ** 2)
        for side in (1, -1):
            p = a + u * s + v * side * off
            P.tube("hanger", [[*p, deck_top(s)], [*p, zrib]], 0.15, steel)
        if zrib - deck_top(s) > clear and k % 2 == 0:
            P.tube("strut", [[*(a + u * s + v * off), zrib], [*(a + u * s - v * off), zrib]], 0.3, steel)
    # The three half-through trusses, Warren panels on both sides of the deck
    ts = d.val(kp["truss_s_m"])
    up, dn = d.val(kp["truss_above_m"]), d.val(kp["truss_below_m"])
    for t0, t1 in zip(ts[:-1], ts[1:]):
        panels = 10
        for side in (1, -1):
            o = v * side * (w / 2 + 0.4)
            top = [[*(a + u * s + o), deck_top(s) + up] for s in np.linspace(t0, t1, panels + 1)]
            bot = [[*(a + u * s + o), deck_top(s) - dn] for s in np.linspace(t0, t1, panels + 1)]
            P.tube("truss_chord", top, 0.3, steel)
            P.tube("truss_chord", bot, 0.3, steel)
            for k in range(panels):
                P.tube("truss_web", [bot[k], top[k + 1]] if k % 2 == 0 else [top[k], bot[k + 1]], 0.2, steel)
    P.notes.append("bascule drawn closed as deck; approach piers past the placed spans not modeled")


class _Path:
    """A deck centerline (local m) walked by distance s along it: at(s)
    gives the point and unit tangent; side(s, off) a point off to the left
    (positive) or right."""

    def __init__(self, pts):
        P = np.asarray(pts, float)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        keep = seg > 1e-9
        self.P = np.vstack([P[:1], P[1:][keep]])
        self.starts = np.concatenate([[0.0], np.cumsum(seg[keep])])
        self.length = float(self.starts[-1])

    def at(self, s):
        i = min(max(int(np.searchsorted(self.starts, s, side="right")) - 1, 0), len(self.P) - 2)
        a, b = self.P[i], self.P[i + 1]
        u = (b - a) / np.linalg.norm(b - a)
        return a + u * (s - self.starts[i]), u

    def side(self, s, off):
        p, u = self.at(s)
        return p + perp(u) * off

    def project(self, pt):
        """s of the path point nearest pt (extended straight past the ends,
        so a point beyond either end gets s < 0 or s > length)."""
        q = np.asarray(pt, float)
        best = None
        n = len(self.P) - 1
        for i in range(n):
            a, b = self.P[i], self.P[i + 1]
            L = self.starts[i + 1] - self.starts[i]
            u = (b - a) / L
            f = float(np.dot(q - a, u))
            lo = -np.inf if i == 0 else 0.0
            hi = np.inf if i == n - 1 else L
            fc = min(max(f, lo), hi)
            dist = float(np.linalg.norm(q - (a + u * fc)))
            if best is None or dist < best[0]:
                best = (dist, self.starts[i] + fc)
        return best[1]


def _knots(d: Dossier, rec):
    k = np.asarray(d.val(rec), float)
    return lambda s: float(np.interp(s, k[:, 0], k[:, 1]))


def _bridge_deck(d: Dossier, frame, P: Parts, dk, path, base):
    """One deck of kit_bridge_spans along `path` (_Path), heights over
    base(s) (the scene's zero): boxes, the smooth top, lanes, parapet,
    catenary and tracks, as described under kit_bridge_spans' deck. Used
    for the main deck and each approach deck (kit_params.approaches),
    which carry a bridge's raised approach roads down to grade (Nov. 29).
    Returns the heights the main deck's piers, boxes and spans use:
    {top, w, thick}."""
    V = d.val
    s0d, s1d = V(dk["s0_m"]), V(dk["s1_m"])
    w, thick, step = V(dk["width_m"]), V(dk["thickness_m"]), V(dk.get("step_m", 10.0))
    top_navd = _knots(d, dk["knots"])
    top = lambda s: top_navd(s) - base(s)
    shade = d.color(dk["color"]) if dk.get("color") else [70, 70, 70]
    n = max(1, int(round((s1d - s0d) / step)))
    edges = np.linspace(s0d, s1d, n + 1)
    # A flat road color (top_color) instead of the aerial: under a modeled
    # deck, 05_build_scene paints the photo deck out of the ground
    # (bridge_deck_plan), because the raised deck projects elsewhere on screen
    # and the flat photo of it would read as a road on the water. The deck top
    # samples that same texture, so it needs its own color, and lane lines
    road_top = d.color(dk["top_color"]) if dk.get("top_color") else AERIAL
    # smooth_top: one continuous surface of triangles at the knots' height,
    # with the boxes stopping under it. Over sloping ground (on land heights
    # count from it) a level deck otherwise steps from box to box, and each
    # step's face drew as a seam across the deck (Nov. 29)
    smooth = bool(dk.get("smooth_top")) and road_top is not AERIAL
    # The smooth surface: linear between the deck boxes' edges. Everything
    # lying on it samples this same surface, and each piece is split at the
    # edges, so nothing dips under it where the knots bend inside a box (the
    # surface showed through the track beds there, Nov. 29)
    _te = np.array([top(e) for e in edges])
    surf = lambda s: float(np.interp(s, edges, _te))

    def strip(sa, sb, t0, t1, dz, rgb):
        # a flat quad on the deck surface (dz above it) from s sa to sb and
        # t0 to t1 across (t0 < t1), wound counterclockwise seen from above
        a0, a1 = path.side(sa, t0), path.side(sa, t1)
        b0, b1 = path.side(sb, t0), path.side(sb, t1)
        za, zb = surf(sa) + dz, surf(sb) + dz
        q = [[*a0, za], [*b0, zb], [*b1, zb], [*a1, za]]
        P.add([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], rgb)

    def wall(sa, sb, t, z_lo, dz_hi, rgb):
        # a vertical quad along the deck at offset t, from z_lo(s) up to the
        # surface + dz_hi
        a, b = path.side(sa, t), path.side(sb, t)
        lo_a, lo_b = z_lo(sa), z_lo(sb)
        hi_a, hi_b = surf(sa) + dz_hi, surf(sb) + dz_hi
        if max(hi_a - lo_a, hi_b - lo_b) > 0.005:
            q = [[*a, lo_a], [*b, lo_b], [*b, hi_b], [*a, hi_a]]
            P.add([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], rgb)

    for sa, sb in zip(edges[:-1], edges[1:]):
        sm = (sa + sb) / 2
        p, u = path.at(sm)
        r4 = rect(p, u, (sb - sa) / 2, w / 2)
        if smooth:
            z1 = min(top(sa), top(sb))
            P.box("deck", r4, z1 - thick, z1, shade, shade)
            strip(sa, sb, -w / 2, w / 2, 0.0, road_top)
            for t in (-w / 2, w / 2):
                wall(sa, sb, t, lambda s, z1=z1: z1, 0.0, shade)
        else:
            P.box("deck", r4, top(sm) - thick, top(sm), shade, road_top)
        for lv in dk.get("levels", []):
            z = top(sm) + V(lv["dz_m"])
            c = d.color(lv["color"])
            P.box("deck_lower", r4, z - thick, z, c, c)
    if dk.get("lanes"):
        # v18's lane lines (pixelphilly.bridges): solid edges inset half a
        # line, one piece per deck box, and dashes between lanes
        ln = dk["lanes"]
        road, nl = V(ln["roadway_width_m"]), int(V(ln["count"]))
        lw, lh = V(ln["line_width_m"]), V(ln["line_height_m"])
        dash, gap = V(ln["dash_m"]), V(ln["gap_m"])
        lc = d.color(ln["color"])

        def stripe(p0, p1, t, z):
            if smooth:
                # On a smooth top the line lies on the surface, split at the
                # box edges: on each box's flat top the boxes' steps showed in
                # the lines where a deck ran down to grade (Nov. 29)
                cuts = [p0] + [e for e in edges if p0 + 1e-6 < e < p1 - 1e-6] + [p1]
                for a_, b_ in zip(cuts[:-1], cuts[1:]):
                    strip(a_, b_, t - lw / 2, t + lw / 2, lh, lc)
                return
            pm, u = path.at((p0 + p1) / 2)
            P.box("lane", rect(pm + perp(u) * t, u, (p1 - p0) / 2, lw / 2), z, z + lh, lc, lc)

        for sa, sb in zip(edges[:-1], edges[1:]):
            z = top((sa + sb) / 2)
            for t in (-road / 2 + lw / 2, road / 2 - lw / 2):
                stripe(sa, sb, t, z)
        median = bool(ln.get("median")) and nl % 2 == 0
        if median:
            for sa, sb in zip(edges[:-1], edges[1:]):
                stripe(sa, sb, 0.0, top((sa + sb) / 2))
        for k in range(1, nl):
            if median and 2 * k == nl:
                continue
            t = -road / 2 + k * road / nl
            s = s0d
            while s < s1d:
                d0, d1 = s, min(s + dash, s1d)
                # whole, at the deck top of the box under its middle (split
                # pieces at box edges fall below Parts.box's minimum area)
                i = min(int(np.searchsorted(edges, (d0 + d1) / 2, side="right")) - 1, len(edges) - 2)
                if d1 - d0 > 0.05:
                    stripe(d0, d1, t, top((edges[i] + edges[i + 1]) / 2))
                s += dash + gap
    def box_top(s):
        # the deck top of the box under s (thin parts lying on the deck sit
        # on it, not on the knots between boxes)
        i = min(max(int(np.searchsorted(edges, s, side="right")) - 1, 0), len(edges) - 2)
        return top((edges[i] + edges[i + 1]) / 2)

    if dk.get("parapet"):
        # A low wall along each deck edge, on every deck box
        pp = dk["parapet"]
        pw, ph, pc = V(pp["width_m"]), V(pp["height_m"]), d.color(pp["color"])
        for sa, sb in zip(edges[:-1], edges[1:]):
            sm = (sa + sb) / 2
            pm, u = path.at(sm)
            z = top(sm)
            for t in (-(w - pw) / 2, (w - pw) / 2):
                if smooth:
                    strip(sa, sb, t - pw / 2, t + pw / 2, ph, pc)
                    for tt in (t - pw / 2, t + pw / 2):
                        wall(sa, sb, tt, surf, ph, pc)
                else:
                    P.box("parapet", rect(pm + perp(u) * t, u, (sb - sa) / 2, pw / 2), z, z + ph, pc, pc)
    if dk.get("catenary"):
        # Overhead electrification: a portal at each of s_m along the path,
        # or every spacing_m (from half a spacing past the deck's start), a pole height_m tall at each deck
        # edge inset_m in, and a cross beam over all the tracks at each of
        # beam_heights_m (default: the poles' tops) above the deck top. Crosswise structures a road doesn't have: the Connecting
        # Railway's rail deck drew as a highway with cars without them
        # (Nov. 29)
        ct = dk["catenary"]
        spacing = V(ct["spacing_m"]) if ct.get("spacing_m") is not None else None
        ch, inset = V(ct["height_m"]), V(ct["inset_m"])
        beams = V(ct["beam_heights_m"]) if ct.get("beam_heights_m") is not None else [ch]
        pr, br, cc = V(ct["pole_r_m"]), V(ct["beam_r_m"]), d.color(ct["color"])
        half = w / 2 - inset
        if ct.get("s_m") is not None:
            at = [float(x) for x in V(ct["s_m"]) if s0d <= float(x) < s1d]
        else:
            at = list(np.arange(s0d + spacing / 2, s1d, spacing))
        for s in at:
            z = surf(s) if smooth else box_top(s)
            a_, b_ = path.side(s, -half), path.side(s, half)
            for q in (a_, b_):
                P.tube("catenary_pole", [[*q, z], [*q, z + ch]], pr, cc)
            for bz in beams:
                P.tube("catenary_beam", [[*a_, z + bz], [*b_, z + bz]], br, cc)
    if dk.get("tracks"):
        # Railway tracks on a flat (ballast) top: per track two rails gauge
        # apart over a dark tie bed or crosswise ties. Rails are drawn wider
        # than real (0.07 m) so they survive the drawing. Tracks are either
        # count x spacing_m, centered on the deck, or lines: each track's own
        # lon/lat centerline (OSM), clipped to the deck's s range, so the
        # rails meet the tracks past the deck's ends (Nov. 29)
        tk = dk["tracks"]
        gauge = V(tk["gauge_m"])
        rw, rh = V(tk["rail_width_m"]), V(tk["rail_height_m"])
        tw, th = V(tk["tie_width_m"]), V(tk["tie_height_m"])
        rc, tc = d.color(tk["color"]), d.color(tk["tie_color"])
        slats = tk.get("tie_spacing_m") is not None
        # optional ballast bed under each track, wider than the ties
        bw = V(tk["bed_width_m"]) if tk.get("bed_width_m") is not None else 0.0
        bh = V(tk["bed_height_m"]) if tk.get("bed_height_m") is not None else th / 2
        bc = d.color(tk["bed_color"]) if tk.get("bed_color") else tc
        if tk.get("lines"):
            lines = [np.array([to_local(frame, q) for q in ln], float) for ln in V(tk["lines"])]
        else:
            nt, sp_t = int(V(tk["count"])), V(tk["spacing_m"])
            lines = [np.array([path.side(s0d, (k - (nt - 1) / 2) * sp_t), path.side(s1d, (k - (nt - 1) / 2) * sp_t)])
                     for k in range(nt)]
            if len(path.P) > 2:
                ss = np.concatenate([[s0d], path.starts[(path.starts > s0d) & (path.starts < s1d)], [s1d]])
                lines = [np.array([path.side(s, (k - (nt - 1) / 2) * sp_t) for s in ss]) for k in range(nt)]
        # extra_lines: stylized tracks, drawn like the real ones but kept in
        # their own (estimate) value apart from the sourced lines. The
        # Connecting Railway's empty fifth-track strip drew with cars even
        # with a bed in it; only rails and ties read as railroad (Nov. 29)
        if tk.get("extra_lines"):
            lines += [np.array([to_local(frame, q) for q in ln], float) for ln in V(tk["extra_lines"])]
        piece = min(step, 2.0)
        # bed_lines: beds with no rails or ties (a removed track's bed), so no
        # strip of bare deck is wide enough to draw as a road lane (the
        # Connecting Railway's empty fifth-track strip drew with cars, Nov. 29)
        bed_only = [np.array([to_local(frame, q) for q in ln], float) for ln in V(tk["bed_lines"])] \
            if tk.get("bed_lines") else []
        n_track = len(lines)
        for li, ln in enumerate(lines + bed_only):
            just_bed = li >= n_track
            # Pieces along the line no longer than `piece`, clipped to s0d..s1d
            pieces = []
            for a, b in zip(ln[:-1], ln[1:]):
                L = float(np.linalg.norm(b - a))
                if L < 1e-6:
                    continue
                k = max(1, int(np.ceil(L / piece)))
                for j in range(k):
                    p0, p1 = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
                    sa, sb = path.project(p0), path.project(p1)
                    lo, hi = (sa, sb) if sa <= sb else (sb, sa)
                    if hi <= s0d or lo >= s1d or hi - lo < 1e-9 and not (s0d <= lo <= s1d):
                        continue
                    if abs(sb - sa) > 1e-9:
                        f0 = min(max((s0d - sa) / (sb - sa), 0.0), 1.0) if sb > sa else min(max((s1d - sa) / (sb - sa), 0.0), 1.0)
                        f1 = min(max((s1d - sa) / (sb - sa), 0.0), 1.0) if sb > sa else min(max((s0d - sa) / (sb - sa), 0.0), 1.0)
                        p0, p1 = p0 + (p1 - p0) * f0, p0 + (p1 - p0) * f1
                    if np.linalg.norm(p1 - p0) > 0.05:
                        pieces.append((p0, p1))
            def flat(p0, p1, t0, t1, dz, rgb):
                # a quad lying on the smooth surface along p0 -> p1, t0..t1
                # across it, split where it crosses a deck box edge
                u = (p1 - p0) / np.linalg.norm(p1 - p0)
                n = perp(u)
                sa, sb = path.project(p0), path.project(p1)
                cuts = [0.0]
                if abs(sb - sa) > 1e-9:
                    lo, hi = min(sa, sb), max(sa, sb)
                    cuts += sorted((e - sa) / (sb - sa) for e in edges if lo + 1e-6 < e < hi - 1e-6)
                cuts.append(1.0)
                for f0, f1 in zip(cuts[:-1], cuts[1:]):
                    a, b = p0 + (p1 - p0) * f0, p0 + (p1 - p0) * f1
                    z0, z1 = surf(path.project(a)) + dz, surf(path.project(b)) + dz
                    q = [[*(a + n * t0), z0], [*(b + n * t0), z1], [*(b + n * t1), z1], [*(a + n * t1), z0]]
                    P.add([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], rgb)

            for p0, p1 in pieces:
                L = float(np.linalg.norm(p1 - p0))
                u = (p1 - p0) / L
                pm = (p0 + p1) / 2
                if smooth:
                    if bw:
                        flat(p0, p1, -bw / 2, bw / 2, bh, bc)
                    if not just_bed:
                        for g in (-gauge / 2, gauge / 2):
                            flat(p0, p1, g - rw / 2, g + rw / 2, rh, rc)
                    continue
                z = box_top(path.project(pm))
                if bw:
                    P.box("track_bed", rect(pm, u, L / 2, bw / 2), z, z + bh, bc, bc)
                elif not slats and not just_bed:
                    P.box("track_bed", rect(pm, u, L / 2, tw / 2), z, z + th, tc, tc)
                if not just_bed:
                    for g in (-gauge / 2, gauge / 2):
                        P.box("rail", rect(pm + perp(u) * g, u, L / 2, rw / 2), z, z + rh, rc, rc)
            if slats and pieces and not just_bed:
                # Crosswise ties, the ladder a railway reads as from above (a
                # band under rails running along the deck drew as a highway's
                # lane lines, Nov. 29), every tie_spacing_m along the line
                ta, ts = V(tk["tie_along_m"]), V(tk["tie_spacing_m"])
                cum = np.concatenate([[0.0], np.cumsum([np.linalg.norm(b - a) for a, b in pieces])])
                x = ts / 2
                while x < cum[-1]:
                    i = min(int(np.searchsorted(cum, x, side="right")) - 1, len(pieces) - 1)
                    a, b = pieces[i]
                    u = (b - a) / np.linalg.norm(b - a)
                    pt = a + u * (x - cum[i])
                    if smooth:
                        flat(pt - u * ta / 2, pt + u * ta / 2, -tw / 2, tw / 2, th, tc)
                    else:
                        z = box_top(path.project(pt))
                        P.box("track_tie", rect(pt, u, ta / 2, tw / 2), z, z + th, tc, tc)
                    x += ts
    return {"top": top, "w": w, "thick": thick}


def kit_bridge_spans(d: Dossier, frame, P: Parts):
    """Batch 5's bridges, described span by span in kit_params:

      path            the deck centerline, [[lon, lat], ...] (curves allowed);
                      s is meters along it
      datum_navd88_m  the scene's zero over water: mean high water on the
                      tidal river, the pool's surface above Fairmount Dam
      ground_knots    optional [[s, ground NAVD88 m]]: on land the zero is
                      the local ground (the higher of it and the datum)
      deck            s0_m, s1_m, width_m, thickness_m, step_m and knots
                      [[s, deck top NAVD88 m]]; boxes step_m long with the
                      aerial's road on top, or top_color (a flat road, with
                      the photo deck painted out of the ground below) and
                      lanes {count, roadway_width_m, line_width_m,
                      line_height_m, dash_m, gap_m, color, median (a
                      divided road's center line drawn solid)}, or tracks {count,
                      spacing_m, gauge_m, rail_width_m, rail_height_m,
                      tie_width_m, tie_height_m, color, tie_color; with
                      tie_along_m and tie_spacing_m the ties are crosswise
                      slats instead of a band; lines [[lon, lat], ...] per
                      track instead of count and spacing_m; bed_width_m,
                      bed_height_m, bed_color: a ballast bed under each
                      track; bed_lines: beds with no rails or ties;
                      extra_lines: stylized tracks drawn like lines), parapet {width_m, height_m, color},
                      catenary {spacing_m or s_m (positions), height_m, beam_heights_m, inset_m, pole_r_m, beam_r_m,
                      color: portals over the deck}, and
                      smooth_top (a continuous sloped top of triangles, the
                      thin parts lying on it: no steps). levels: [{dz_m, color}] adds a
                      deck dz_m below the top one (Girard Point's lower deck)
      approaches      optional [{path, s0_m, s1_m, width_m, thickness_m,
                      step_m, knots, ground_knots, top_color, lanes,
                      smooth_top, ... as deck; pier_spacing_m, pier_along_m,
                      pier_across_m, pier_color}]: extra decks carrying the
                      raised approach roads down to grade
      piers           [{s_m: [..], along_m, across_m, color}]: ground to the
                      deck's underside
      boxes           [{s_m, offset_m, along_m, across_m, z0_navd88_m,
                      z1_navd88_m, color, roof_color}]: towers and houses
      spans           each {type, s0_m, s1_m, color, ...}:
        truss       top_knots / bottom_knots [[s, m above the deck top]]
                    (negative: below), panels, pattern (warren, warren_v,
                    pratt), offset_m (default half the deck width + 0.4),
                    chord_r_m, web_r_m, top_struts (lateral struts across
                    the top chords where they clear the deck by 5 m)
        deck_arch   rib_offsets_m, spring_navd88_m, rise_m, rib_depth_m,
                    post_spacing_m: parabolic ribs under the deck, a lower
                    chord rib_depth_m below and spandrel posts up to it
        solid_arch  arches [[s0, s1, spring NAVD88, rise]], step_m, width_m
                    (default the deck's): masonry slices from each arch's
                    intrados (or the ground, between arches) to the deck's
                    underside
    Heights in the scene are NAVD88 minus that zero."""
    V = d.val
    kp = d.kp
    path = _Path([to_local(frame, p) for p in V(kp["path"])])
    datum = V(kp["datum_navd88_m"])
    # The scene's zero under each point: the river's datum over water, the
    # local LiDAR ground on land (buildings there are surface minus ground,
    # and the scene's ground is flat), so a deck meets its banks instead of
    # floating a bank's height above them
    gk = _knots(d, kp["ground_knots"]) if kp.get("ground_knots") else None
    base = (lambda s: max(datum, gk(s))) if gk else (lambda s: datum)
    deck = _bridge_deck(d, frame, P, kp["deck"], path, base)
    top, w, thick = deck["top"], deck["w"], deck["thick"]
    # Approach decks: the raised approach roads carried down to grade, each
    # along its own path with its own knots and ground. Past a deck's end the
    # road is the flat aerial photo, which shows a raised road where the
    # camera saw it, so a deck stopping in midair met nothing (Betsy Ross,
    # Girard Point, Platt, Nov. 29). Their "deck" boxes join the paint-out
    # plan (bridge_deck_plan), so the photo of them goes too, down to where
    # they're within BRIDGE_PAINT_MIN_H_M of the ground
    for ap in kp.get("approaches", []):
        ap_path = _Path([to_local(frame, p) for p in V(ap["path"])])
        agk = _knots(d, ap["ground_knots"]) if ap.get("ground_knots") else None
        ap_base = (lambda s, agk=agk: max(datum, agk(s))) if agk else (lambda s: datum)
        ad = _bridge_deck(d, frame, P, ap, ap_path, ap_base)
        if ap.get("pier_spacing_m") is not None:
            sp_, pc = V(ap["pier_spacing_m"]), d.color(ap["pier_color"])
            for s in np.arange(V(ap["s0_m"]) + sp_, V(ap["s1_m"]) - 1e-6, sp_):
                h = ad["top"](s) - ad["thick"]
                if h > 0.5:
                    p, u = ap_path.at(s)
                    P.box("approach_pier", rect(p, u, V(ap["pier_along_m"]) / 2, V(ap["pier_across_m"]) / 2),
                          0.0, h, pc, pc)
    for pg in kp.get("piers", []):
        c = d.color(pg["color"])
        for s in V(pg["s_m"]):
            p, u = path.at(s)
            P.box("pier", rect(p, u, V(pg["along_m"]) / 2, V(pg["across_m"]) / 2), 0.0, top(s) - thick, c, c)
    for bx in kp.get("boxes", []):
        s = V(bx["s_m"])
        p, u = path.at(s)
        c = d.color(bx["color"])
        roof = d.color(bx["roof_color"]) if bx.get("roof_color") else c
        z0 = max(V(bx["z0_navd88_m"]) - base(s), 0.0)
        P.box("tower", rect(p + perp(u) * V(bx["offset_m"]), u, V(bx["along_m"]) / 2, V(bx["across_m"]) / 2),
              z0, V(bx["z1_navd88_m"]) - base(s), c, roof)
    for sp in kp.get("spans", []):
        t = sp["type"]
        s0, s1 = V(sp["s0_m"]), V(sp["s1_m"])
        c = d.color(sp["color"])
        if t == "truss":
            ht = _knots(d, sp["top_knots"])
            hb = _knots(d, sp["bottom_knots"]) if sp.get("bottom_knots") else (lambda s: 0.0)
            off = V(sp["offset_m"]) if sp.get("offset_m") is not None else w / 2 + 0.4
            cr = V(sp.get("chord_r_m", 0.3))
            wr = V(sp.get("web_r_m", 0.2))
            nodes = np.linspace(s0, s1, int(V(sp["panels"])) + 1)
            pat = sp.get("pattern", "warren")
            for side in (1, -1):
                tp = [[*path.side(s, side * off), top(s) + ht(s)] for s in nodes]
                bt = [[*path.side(s, side * off), top(s) + hb(s)] for s in nodes]
                P.tube("truss_top", tp, cr, c)
                P.tube("truss_bottom", bt, cr, c)
                for k in range(len(nodes) - 1):
                    if pat == "pratt":
                        # diagonals slope down toward midspan
                        mid = (s0 + s1) / 2
                        seg = [tp[k], bt[k + 1]] if nodes[k + 1] <= mid + 1e-6 else [bt[k], tp[k + 1]]
                    else:
                        seg = [bt[k], tp[k + 1]] if k % 2 == 0 else [tp[k], bt[k + 1]]
                    P.tube("truss_web", seg, wr, c)
                if pat in ("warren_v", "pratt"):
                    for k in range(len(nodes)):
                        P.tube("truss_web", [bt[k], tp[k]], wr, c)
            if sp.get("top_struts"):
                for k, s in enumerate(nodes):
                    if k % 2 == 0 and ht(s) >= 5.0:
                        P.tube("truss_strut", [[*path.side(s, off), top(s) + ht(s)], [*path.side(s, -off), top(s) + ht(s)]],
                               wr, c)
        elif t == "deck_arch":
            zs = V(sp["spring_navd88_m"])
            rise, depth = V(sp["rise_m"]), V(sp["rib_depth_m"])
            arch = lambda s: zs + rise * (1 - (2 * (s - s0) / (s1 - s0) - 1) ** 2) - base(s)
            ss = np.linspace(s0, s1, 25)
            posts = np.arange(s0, s1 + 1e-6, V(sp["post_spacing_m"]))
            for off in V(sp["rib_offsets_m"]):
                P.tube("arch_rib", [[*path.side(s, off), arch(s)] for s in ss], V(sp.get("rib_r_m", 0.35)), c)
                P.tube("arch_rib_upper", [[*path.side(s, off), min(arch(s) + depth, top(s) - thick)] for s in ss],
                       V(sp.get("rib_r_m", 0.35)) * 0.7, c)
                for s in posts:
                    lo = arch(s) + depth
                    if top(s) - thick - lo > 0.5:
                        P.tube("arch_post", [[*path.side(s, off), lo], [*path.side(s, off), top(s) - thick]], 0.2, c)
        elif t == "solid_arch":
            arches = V(sp["arches"])
            st = V(sp.get("step_m", 2.0))
            ww = V(sp["width_m"]) if sp.get("width_m") is not None else w
            m = max(1, int(round((s1 - s0) / st)))
            e2 = np.linspace(s0, s1, m + 1)
            for sa, sb in zip(e2[:-1], e2[1:]):
                sm = (sa + sb) / 2
                under = 0.0
                for a0, a1, spring, rise in arches:
                    if a0 < sm < a1:
                        under = spring - base(sm) + rise * (1 - (2 * (sm - a0) / (a1 - a0) - 1) ** 2)
                p, u = path.at(sm)
                P.box("arch_solid", rect(p, u, (sb - sa) / 2, ww / 2), max(under, 0.0), top(sm) - thick, c, c)
        else:
            raise ValueError(f"{d.slug}: unknown span type {t}")


KITS = {"mansard_tower": kit_mansard_tower, "tower_stages": kit_tower_stages, "stadium_bowl": kit_stadium_bowl,
        "arena_dome": kit_arena_dome, "colonnade_portico": kit_colonnade_portico, "gabled_row": kit_gabled_row,
        "arch_bascule": kit_arch_bascule, "bridge_spans": kit_bridge_spans}


# --- Parts lists (Phase 3, docs/landmarks_phase3_plan.md) ---
#
# A dossier may describe its structure as kit_params.parts, a list of the
# shared parts (pixelphilly.landmark_parts) with its values: blocks with
# roofs, cornices and facade paint, porticos, peristyles, curved colonnades,
# domes and lanterns. Heights are meters above ground; colors are names in
# the dossier's colors. The pilot's kits stay as they were.

def _outline(d: Dossier, frame, spec):
    """A block's plan: "footprint" (the whole dossier footprint),
    "footprint:<i>" (one of its polygons) or a lon/lat ring record."""
    o = spec.get("outline", "footprint")
    if isinstance(o, str) and o.startswith("footprint"):
        fp = d.d["footprint"]
        rings = [fp["polygon"]] if "polygon" in fp else fp["polygons"]
        if ":" in o:
            rings = [rings[int(o.split(":")[1])]]
        return unary_union([Polygon(ring_local(frame, r)).buffer(0) for r in rings])
    return Polygon(ring_local(frame, d.val(o))).buffer(0)


def _edge_facing(ring, bearing):
    """The counterclockwise ring's edge (p0, p1) whose outward normal is
    nearest the bearing (degrees clockwise from north), weighted toward
    long edges."""
    want = unit_bearing(bearing)
    best, score = None, -1e9
    for p0, p1 in zip(ring, ring[1:] + ring[:1]):
        e = np.subtract(p1, p0)
        L = float(np.linalg.norm(e))
        if L < 1.0:
            continue
        n = np.array([e[1], -e[0]]) / L
        sc = float(np.dot(n, want)) + 0.002 * L
        if sc > score:
            best, score = (np.asarray(p0, float), np.asarray(p1, float)), sc
    return best


def _facade_spec(d: Dossier, f):
    V = d.val
    spec = {"bay": V(f["bay_m"]), "window": d.color(f["window_color"]),
            "rows": [[V(r["t0_m"]), V(r["t1_m"]), r.get("shape", "rect"), V(r["width_m"])] for r in f.get("rows", [])],
            "bands": [[V(b["t0_m"]), V(b["t1_m"]), d.color(b["color"])] for b in f.get("bands", [])]}
    if f.get("pilaster"):
        spec["pilasters"] = [V(f["pilaster"]["width_m"]), d.color(f["pilaster"]["color"])]
    if f.get("shadow_color"):
        spec["shadow"] = d.color(f["shadow_color"])
    if f.get("surround"):
        spec["surround"] = [V(f["surround"]["width_m"]), d.color(f["surround"]["color"])]
    if f.get("min_len_m"):
        spec["min_len"] = V(f["min_len_m"])
    if f.get("text"):
        spec["text"] = [[t["text"], V(t["t0_m"]), V(t["t1_m"]), V(t["letter_w_m"]), V(t["pitch_m"]), d.color(t["color"])]
                        for t in f["text"]]
    if f.get("clock"):
        spec["clock"] = [[V(c["d_m"]), V(c["t_m"]), d.color(c["color"])] for c in f["clock"]]
    return spec


def _roof(d: Dossier, P: Parts, poly, eave, roof, roof_rgb, wall):
    """A block's or roof part's pitched roof over poly (flat roofs are the
    prism's top): gable and hip_rect over the outline's minimum rectangle,
    hip (roof_field) over the outline itself; then roof.paint lines."""
    V = d.val
    form = roof.get("form", "flat")
    if form not in ("gable", "hip", "hip_rect", "shed", "barrel"):
        return
    ridge = V(roof["ridge_m"])
    c, u, L, W = axes(poly)
    ext = V(roof.get("extend_m", 0.0)) if roof.get("extend_m") is not None else 0.0
    if roof.get("axis") == "short":
        u = perp(u)
        L, W = W, L
    r4 = rect(c, u, L / 2 + ext, W / 2 + ext)
    if form == "barrel":
        # a vault of flat strips (a train shed): ribs painted across the
        # strips the camera sees, arched end walls in gable_color
        n = int(V(roof["segments"])) if roof.get("segments") is not None else 12
        tris, ends = barrel(r4, eave, ridge, n)
        P.tris(tris, roof_rgb)
        P.tris(ends, d.color(roof["gable_color"]) if roof.get("gable_color") else wall)
        if roof.get("ribs"):
            rb = roof["ribs"]
            sp, w, rgb = V(rb["spacing_m"]), V(rb["w_m"]), d.color(rb["color"])
            for pl in barrel_strips(r4, eave, ridge, n):
                k = int(pl.length // sp)
                x0 = (pl.length - k * sp) / 2
                P.paint(pl, [(st_rect(x0 + i * sp - w / 2, x0 + i * sp + w / 2, 0, pl.height), rgb)
                             for i in range(k + 1) if w / 2 <= x0 + i * sp <= pl.length - w / 2])
        return
    if form == "shed":
        # one plane from the eave edge up to the ridge edge, on the side the
        # compass bearing rise_deg points to (a lean-to aisle against a
        # nave: the Penn Museum's south range), closed by vertical walls
        b = math.radians(V(roof["rise_deg"]))
        rise = np.array([math.sin(b), math.cos(b)])
        cc = [np.asarray(p, float)[:2] for p in r4]
        mid = sum(cc) / 4
        h = max(range(4), key=lambda k: float(np.dot((cc[k] + cc[(k + 1) % 4]) / 2 - mid, rise)))
        q = [cc[(h + i) % 4] for i in range(4)]  # q0-q1 the high edge, q2-q3 the low one
        Pz = lambda p, z: [float(p[0]), float(p[1]), float(z)]
        P.tris([_up(t) for t in quad(Pz(q[2], eave), Pz(q[3], eave), Pz(q[0], ridge), Pz(q[1], ridge))], roof_rgb)
        side = d.color(roof["gable_color"]) if roof.get("gable_color") else wall
        P.tris(quad(Pz(q[0], eave), Pz(q[1], eave), Pz(q[1], ridge), Pz(q[0], ridge))
               + [[Pz(q[1], eave), Pz(q[2], eave), Pz(q[1], ridge)], [Pz(q[3], eave), Pz(q[0], eave), Pz(q[0], ridge)]], side)
        return
    if form == "gable":
        run = V(roof["run_m"]) if roof.get("run_m") is not None else None
        tris = gable(r4, eave, ridge, run)
        k = gable_end_count(r4, run)
        if roof.get("top_color") and k == 4:
            deck = [t for t in tris[:-k] if all(abs(p[2] - ridge) < 1e-6 for p in t)]
            P.tris(deck, d.color(roof["top_color"]))
            P.tris([t for t in tris[:-k] if t not in deck], roof_rgb)
        else:
            P.tris(tris[:-k], roof_rgb)
        P.tris(tris[-k:], d.color(roof["gable_color"]) if roof.get("gable_color") else wall)
    elif form == "hip_rect":
        run = V(roof["run_m"]) if roof.get("run_m") is not None else None
        tris = hip_rect(r4, eave, ridge, run)
        if roof.get("top_color"):
            # a mansard's flat top is the roof behind it, not slate
            top = [t for t in tris if all(abs(p[2] - ridge) < 1e-6 for p in t)]
            P.tris(top, d.color(roof["top_color"]))
            tris = [t for t in tris if t not in top]
        P.tris(tris, roof_rgb)
    else:
        sl, fl = roof_field(poly.buffer(ext, join_style=2) if ext else poly, eave, ridge, V(roof["run_m"]), fill=4.0)
        P.tris(sl + fl, roof_rgb)
    if roof.get("paint") and form in ("gable", "hip_rect"):
        spec = {k: [V(v["w_m"]), d.color(v["color"])] for k, v in roof["paint"].items() if k != "dormer"}
        if roof["paint"].get("dormer"):
            dm = roof["paint"]["dormer"]
            spec["dormer"] = [V(dm["w_m"]), V(dm["h_m"]), V(dm["pitch_m"]), d.color(dm["color"]),
                              d.color(dm["opening_color"]), dm.get("shape", "arch")]
            if dm.get("faces_deg") is not None:
                fd = V(dm["faces_deg"])
                spec["dormer_faces"] = list(fd) if isinstance(fd, (list, tuple)) else [fd]
        paint_roof(P, r4, eave, ridge, form, spec, run=V(roof["run_m"]) if roof.get("run_m") is not None else None)


def build_parts(d: Dossier, frame, P: Parts):
    """Build kit_params.parts in order. Each part is a dict with a "type":
      block      outline, z0_m, eave_m, wall_color; roof {form: flat | gable |
                 hip (roof_field over the outline) | barrel (a vault of flat
                 strips; segments, ribs {spacing_m, w_m, color}) | hip_rect (exact planes
                 over its rectangle; with run_m a mansard, top_color its flat
                 top), ridge_m, run_m, axis: long | short,
                 extend_m, color, gable_color (the gable ends), paint {ridge,
                 eave, rake: {w_m, color}} (paint_roof)}; curtain {glass_color,
                 mullion_color, floor_m, module_m} (the glass shader); cornice {depth_m, thick_m,
                 color}; parapet {height_m, color}; facade (paint_facade:
                 bay_m, rows [{t0_m, t1_m, shape, width_m}], window_color,
                 bands, pilaster, shadow_color, surround)
      portico    block (index), face_deg, offset_m (along the wall), width_m,
                 depth_m, columns, column_d_m, z0_m (the floor), column_top_m,
                 entablature_m, pediment_slope (optional), color, roof_color,
                 tympanum_color
      peristyle  block, offset_m, columns_end, columns_side (each counting
                 its corner columns, as a facade is counted), column_d_m, z0_m,
                 column_top_m, entablature_m, color
      arc        center (lon, lat), radius_m, from_deg, to_deg, columns,
                 column_d_m, z0_m, column_top_m, color
      roof       outline, eave_m, roof (as a block's): a roof with no walls
      wall       outline, thick_m, top_m, z0_m, color: a perimeter wall ring
      cone       center, z0_m, base_d_m, top_d_m (0: a spire), top_m, color,
                 sides (default 24; 8 an octagonal spire, 4 a pyramid), face_deg
                 (compass bearing of one face's outward normal)
      dome       center, z0_m, base_d_m, top_d_m, height_m, drum_m, color
      lantern    center, z0_m and the tholos sizes, color, roof_color
    Blocks' rings are kept for porticos and peristyles that name them."""
    V = d.val
    blocks = []
    for part in d.kp["parts"]:
        t = part["type"]
        if t == "block":
            g = _outline(d, frame, part)
            z0 = V(part.get("z0_m", 0.0)) if part.get("z0_m") is not None else 0.0
            eave = V(part["eave_m"])
            wall = d.color(part["wall_color"])
            roof = part.get("roof", {"form": "flat"})
            roof_rgb = d.color(roof["color"]) if roof.get("color") else wall
            fac = None
            if part.get("curtain"):
                # the glass curtain-wall shader, as One Liberty's (curtain_wall)
                from .facades import BAND_GLASS, STYLE_IDS

                cw = part["curtain"]
                fac = {"s": STYLE_IDS["office_tower"], "w": d.color(cw["mullion_color"]), "g": d.color(cw["glass_color"]),
                       "f": float(V(cw["floor_m"])), "p": float(V(cw["module_m"])), "b": BAND_GLASS}
            for poly in _rings_of(g):
                ring = ring_ccw(list(poly.exterior.coords)[:-1])
                P.box("block", ring, z0, eave, wall, roof_rgb, holes=[list(i.coords)[:-1] for i in poly.interiors],
                      facade=fac)
                blocks.append({"ring": ring, "poly": poly, "z0": z0, "eave": eave})
                _roof(d, P, poly, eave, roof, roof_rgb, wall)
                if part.get("cornice"):
                    cn = part["cornice"]
                    cornice_slab(P, ring, eave, V(cn["depth_m"]), V(cn["thick_m"]), d.color(cn["color"]))
                if part.get("parapet"):
                    pa = part["parapet"]
                    parapet_wall(P, ring, eave, V(pa["height_m"]), d.color(pa["color"]))
                if part.get("facade"):
                    paint_facade(P, ring, z0, eave, _facade_spec(d, part["facade"]))
        elif t == "roof":
            # A roof with no walls of its own, over part of a block (the
            # Merchants' Exchange's hip over the rectangle west of its
            # half-round)
            g = _outline(d, frame, part)
            roof = part["roof"]
            for poly in _rings_of(g):
                _roof(d, P, poly, V(part["eave_m"]), roof, d.color(roof["color"]), d.color(roof["color"]))
        elif t == "wall":
            # a perimeter wall thick_m deep around an outline, from z0_m to
            # top_m (Eastern State's 30 ft wall); towers are blocks or cones
            g = _outline(d, frame, part)
            z0 = V(part["z0_m"]) if part.get("z0_m") is not None else 0.0
            for poly in _rings_of(g):
                parapet_wall(P, ring_ccw(list(poly.exterior.coords)[:-1]), z0, V(part["top_m"]) - z0,
                             d.color(part["color"]), V(part["thick_m"]), part="wall")
        elif t == "cone":
            c = to_local(frame, V(part["center"]))
            n = int(V(part["sides"])) if part.get("sides") is not None else 24
            rot = None
            if part.get("face_deg") is not None:
                # one face's outward normal toward this compass bearing (a
                # square or octagonal spire square to its tower)
                rot = math.radians(90.0 - V(part["face_deg"])) - math.pi / n
            P.tris(frustum(c, V(part["base_d_m"]) / 2, V(part["top_d_m"]) / 2, V(part["z0_m"]), V(part["top_m"]), n=n, rot=rot),
                   d.color(part["color"]))
        elif t == "portico":
            b = blocks[int(V(part.get("block", 0)))]
            p0, p1 = _edge_facing(b["ring"], V(part["face_deg"]))
            e = p1 - p0
            u = e / np.linalg.norm(e)
            n = np.array([u[1], -u[0]])
            mid = (p0 + p1) / 2 + u * (V(part["offset_m"]) if part.get("offset_m") is not None else 0.0)
            w, dep, dia = V(part["width_m"]), V(part["depth_m"]), V(part["column_d_m"])
            z0, ztop, ent = V(part.get("z0_m", 0.0)), V(part["column_top_m"]), V(part["entablature_m"])
            rgb = d.color(part["color"])
            a, bb = mid - u * w / 2, mid + u * w / 2
            if z0 > 0:
                P.box("stylobate", [tuple(a), tuple(bb), tuple(bb + n * dep), tuple(a + n * dep)], 0.0, z0, rgb, rgb)
            colonnade(P, a + n * (dep - dia / 2), bb + n * (dep - dia / 2), V(part["columns"]), dia, z0, ztop, rgb,
                      out=n, offset=0.0)
            P.box("entablature", [tuple(a), tuple(bb), tuple(bb + n * dep), tuple(a + n * dep)], ztop, ztop + ent, rgb,
                  d.color(part["roof_color"]) if part.get("roof_color") else rgb)
            if part.get("pediment_slope") is not None:
                pediment(P, a + n * dep, bb + n * dep, -n * dep, ztop + ent, V(part["pediment_slope"]),
                         d.color(part["roof_color"]), d.color(part.get("tympanum_color", part["color"])))
        elif t == "peristyle":
            b = blocks[int(V(part.get("block", 0)))]
            c, u, L, W = axes(b["poly"])
            off, dia = V(part["offset_m"]), V(part["column_d_m"])
            z0, ztop, ent = V(part.get("z0_m", 0.0)), V(part["column_top_m"]), V(part["entablature_m"])
            rgb = d.color(part["color"])
            r4 = rect(c, u, L / 2 + off, W / 2 + off)  # column outer faces on this rectangle
            ne, ns = int(V(part["columns_end"])), int(V(part["columns_side"]))
            for k in range(4):
                q0, q1 = np.asarray(r4[k]), np.asarray(r4[(k + 1) % 4])
                along = q1 - q0
                inward = -np.array([along[1], -along[0]]) / np.linalg.norm(along)
                cnt = ns if np.linalg.norm(along) > (L + W) / 2 + off else ne
                # each side's count includes both its corners; the corner at
                # q1 is the next side's first column
                colonnade(P, q0, q1, cnt, dia, z0, ztop, rgb, out=inward, offset=dia / 2, last=False)
            if z0 > 0:
                P.box("stylobate", r4, 0.0, z0, rgb, rgb)
            P.box("entablature", r4, ztop, ztop + ent, rgb, rgb, holes=[b["ring"]])
        elif t == "arc":
            c = to_local(frame, V(part["center"]))
            arc_colonnade(P, c, V(part["radius_m"]), V(part["from_deg"]), V(part["to_deg"]), V(part["columns"]),
                          V(part["column_d_m"]), V(part.get("z0_m", 0.0)), V(part["column_top_m"]), d.color(part["color"]))
        elif t == "dome":
            c = to_local(frame, V(part["center"]))
            z0, bd = V(part["z0_m"]), V(part["base_d_m"])
            rgb = d.color(part["color"])
            if part.get("drum_m") is not None:
                P.tris(frustum(c, bd / 2, bd / 2, z0, z0 + V(part["drum_m"]), n=16), d.color(part.get("drum_color", part["color"])))
                z0 += V(part["drum_m"])
            P.tris(dome(c, bd / 2, V(part["top_d_m"]) / 2, z0, z0 + V(part["height_m"]), n=16, bands=4), rgb)
        elif t == "lantern":
            c = to_local(frame, V(part["center"]))
            tholos(P, c, V(part["z0_m"]), V(part["base_d_m"]), V(part["base_h_m"]), V(part["ring_d_m"]),
                   int(V(part["columns"])), V(part["column_d_m"]), V(part["column_h_m"]), V(part["cornice_d_m"]),
                   V(part["cornice_h_m"]), V(part["dome_h_m"]), d.color(part["color"]), d.color(part["roof_color"]))
        else:
            raise ValueError(f"{d.slug}: unknown part type '{t}'")


def rooftop_records(d: Dossier, frame):
    """The dossier's LiDAR-measured rooftop structures and parapets
    ("rooftops", written by scripts/dossiers/dossier_lib.write from
    scripts/55_landmark_rooftops.py) in local meters: ([{"poly", "h"}],
    [{"pt", "h"}])."""
    rt = d.d.get("rooftops") or {}
    structs = [{"poly": Polygon(ring_local(frame, s["ring"])).buffer(0), "h": d.val(s["h_m"])}
               for s in rt.get("structures", [])]
    parapets = [{"pt": Point(*to_local(frame, p["at"])), "h": d.val(p["h_m"])} for p in rt.get("parapets", [])]
    return structs, parapets


def build_one(slug, frame, rooftops=True) -> dict:
    """{"buildings", "tubes", "facets", "plan", "notes"} for one landmark.
    rooftops=False leaves out the rooftop pass (structures and roof finish),
    as scripts/55_landmark_rooftops.py measures the bare model."""
    from . import landmark_rooftops

    d = load(slug)
    if d.kit not in KITS and not d.kp.get("parts"):
        raise ValueError(f"{slug}: no kit '{d.kit}' yet")  # a parts list needs no kit code (block_detail, mansard)
    P = Parts(slug)
    if d.kp.get("parts"):
        build_parts(d, frame, P)  # Phase 3: the structure described part by part
    else:
        KITS[d.kit](d, frame, P)
    if rooftops:
        # Rooftop detail on flat roofs, any kit (Dec. 1; pixelphilly.landmark_rooftops):
        # the LiDAR's rooftop structures and parapets, and membrane panels
        # unless the dossier sets "roof_finish": false
        structs, parapets = rooftop_records(d, frame)
        P.notes += landmark_rooftops.apply(P, structs, parapets, finish=d.d.get("roof_finish", True))
    P.finish()
    return {"buildings": P.buildings, "tubes": P.tubes, "facets": P.facets, "plan": P.plan(), "notes": P.notes,
            "dossier": d}


_CACHE = {}


def active_slugs(cfg) -> list:
    """The config's "landmarks3d" list, or [] when the environment says
    PP_LANDMARKS3D=off: Phase 2 draws each spot once without its model, as a
    same-scale baseline, without a second config (raw data is keyed by the
    config's name)."""
    import os

    if os.environ.get("PP_LANDMARKS3D", "").lower() == "off":
        return []
    return list(cfg.get(FLAG) or [])


def built_for(cfg, frame) -> dict:
    """{slug: build_one result} for the config's "landmarks3d" list, cached
    per area (05 and 10 both ask)."""
    out = {}
    for slug in active_slugs(cfg):
        key = (cfg["name"], slug)
        if key not in _CACHE:
            _CACHE[key] = build_one(slug, frame)
        out[slug] = _CACHE[key]
    return out


# --- Replacing what a model covers ---

def _footprint_of(bid):
    s = str(bid)
    return s.split("-", 1)[0] if "-" in s and s.split("-", 1)[0].isdigit() else s


def replace(buildings, plan, li_ids, whole_footprints=True):
    """(kept, removed ids): drop every part of the listed L&I footprints
    (the id itself or "<id>-<k>"; with whole_footprints=False, only those
    mostly inside the plan) and any other part at least REPLACE_SHARE inside
    the model's plan (LiDAR structures, neighbors' slivers)."""
    li = {str(i) for i in li_ids}
    kept, removed = [], []
    for b in buildings:
        poly = Polygon(b["polys"][0][0]).buffer(0)
        inside = poly.area > 0 and not plan.is_empty and poly.intersection(plan).area >= REPLACE_SHARE * poly.area
        listed = _footprint_of(b["id"]) in li
        if (listed and (whole_footprints or inside)) or inside:
            removed.append(b["id"])
        else:
            kept.append(b)
    return kept, removed


def landmark_fit(cfg, frame, built) -> dict:
    """landmark_fit_grid on the area's LiDAR grid, {} when it has none."""
    grid = REPO_ROOT / "data" / "processed" / f"{cfg['name']}_lidar_grid.npz"
    return landmark_fit_grid(grid, built) if grid.exists() else {}


def landmark_fit_grid(grid, built) -> dict:
    """Reported, not a gate: per landmark, the rms and worst difference
    between each prism's top and the 90th-percentile LiDAR surface (above
    the dossier's ground level) over the part of the prism no taller prism
    covers, the part the LiDAR actually sees. Spires and statues are thinner
    than the 0.5 m grid, so they read low."""
    from .bridges import npz_window
    from .landmark_dossier import _mask, _to_px
    from .lidar import RES_M

    out = {}
    for slug, res in built.items():
        d = res["dossier"]
        if "ground_navd88_m" not in d.dims or not res["buildings"]:
            continue
        g0 = d.v("ground_navd88_m")
        x0, y0, x1, y1 = res["plan"].bounds
        win = npz_window(grid, "dsm", (x0 - 5, y0 - 5, x1 + 5, y1 + 5), RES_M)
        if win is None:
            continue
        covered = np.zeros(win["dsm"].shape, bool)
        diffs = []
        for b in sorted(res["buildings"], key=lambda b: -b["h"]):
            m = _mask(win["dsm"].shape, _to_px(win, b["polys"][0][0]))
            top = m & ~covered
            covered |= m
            z = win["dsm"][top]
            z = z[np.isfinite(z)]
            if z.size >= 8:
                diffs.append(b["h"] - (float(np.percentile(z, 90)) - g0))
        if diffs:
            dd = np.asarray(diffs)
            out[slug] = {"parts": int(dd.size), "rms_m": round(float(np.sqrt(np.mean(dd ** 2))), 2),
                         "worst_m": round(float(dd[np.argmax(np.abs(dd))]), 2)}
    return out


def add_landmarks(cfg, frame, buildings, tubes):
    """The scene builder's hook (scripts/05_build_scene.py, after the bridge
    structures): replace what each model covers in `buildings` and add the
    models' prisms and tubes. Returns (facets for the scene's roof_facets
    list, QA). Does nothing without "landmarks3d" in the config."""
    if not active_slugs(cfg):
        return [], {}
    built = built_for(cfg, frame)
    facets, qa = [], {}
    for slug, res in built.items():
        d = res["dossier"]
        whole = d.kp.get("replace") != "inside_model"
        kept, removed = replace(buildings, res["plan"], d.d["footprint"]["replaces"].get("li_footprint_ids", []), whole)
        buildings[:] = kept
        buildings.extend(res["buildings"])
        tubes.extend(res["tubes"])
        facets += res["facets"]
        qa[slug] = {"kit": d.kit, "prisms": len(res["buildings"]), "tubes": len(res["tubes"]),
                    "facet_groups": len(res["facets"]), "replaced_parts": len(removed), "notes": res["notes"]}
        print(f"  landmark {slug} ({d.kit}): {len(res['buildings'])} prisms, {len(res['tubes'])} tubes, "
              f"{len(res['facets'])} facet groups; replaced {len(removed)} parts", flush=True)
    fit = landmark_fit(cfg, frame, built)
    for slug, f in fit.items():
        qa[slug]["landmark_fit"] = f
    return facets, {"landmarks3d": qa}


# --- The field decal ---

def field_spec(d: Dossier, frame):
    """The NFL field markings for a stadium_bowl dossier whose field has
    "markings" starting with "NFL", else None."""
    f = d.kp.get("field") or {}
    if not str(f.get("markings", "")).startswith("NFL"):
        return None
    return {"center": tuple(to_local(frame, d.val(f["center"]))), "bearing_deg": d.val(f["bearing"]),
            "length_m": d.val(f["length_m"]), "width_m": d.val(f["width_m"]), "end_zone_m": d.val(f["end_zone_m"]),
            "border_m": d.val(f["border_m"]), "hash_m": d.val(f["hash_m"]), "line_m": d.val(f["line_m"]),
            "rgb": d.color("field_lines")}


def field_polygons(spec):
    """Local-m polygons of the field markings (NFL Rule 1): the white border
    outside the sidelines and end lines (four strips), yard lines every 5
    yards between the goal lines (goal lines included) and the inbounds hash
    marks."""
    c = np.asarray(spec["center"], float)
    u = unit_bearing(spec["bearing_deg"])
    v = perp(u)
    L, W, ez, bw, lw = spec["length_m"], spec["width_m"], spec["end_zone_m"], spec["border_m"], spec["line_m"]
    yd = 0.9144
    out = [Polygon(rect(c + u * side * (L / 2 + bw / 2), u, bw / 2, W / 2 + bw)) for side in (1, -1)]
    out += [Polygon(rect(c + v * side * (W / 2 + bw / 2), u, L / 2 + bw, bw / 2)) for side in (1, -1)]
    s = -L / 2 + ez
    while s <= L / 2 - ez + 1e-6:
        out.append(Polygon(rect(c + u * s, u, lw / 2, W / 2)))
        s += 5 * yd
    for side in (1, -1):
        t = side * (W / 2 - spec["hash_m"])
        s = -L / 2 + ez + yd
        while s < L / 2 - ez - 1e-6:
            out.append(Polygon(rect(c + u * s + v * t, u, lw / 2, 0.3048)))
            s += yd
    return out


def paint_field(img, to_px, spec):
    """The ground image (H x W x 3 uint8) with the field markings painted on
    through to_px(e, n) -> (col, row)."""
    from PIL import Image, ImageDraw

    im = Image.fromarray(np.asarray(img, np.uint8))
    dr = ImageDraw.Draw(im)
    rgb = tuple(int(x) for x in spec["rgb"])
    for poly in field_polygons(spec):
        xy = np.asarray(poly.exterior.coords)
        cx, cy = to_px(xy[:, 0], xy[:, 1])
        dr.polygon(list(zip(np.asarray(cx).tolist(), np.asarray(cy).tolist())), fill=rgb)
    return np.asarray(im).copy()


def paint_ground(cfg, frame, ground) -> dict:
    """The scene builder's ground hook (next to bridge_deck_ground): paint
    each landmark's field markings into ground["ground"]. QA {name: px}."""
    if not active_slugs(cfg):
        return {}
    from PIL import Image

    total = 0
    for slug, res in built_for(cfg, frame).items():
        spec = field_spec(res["dossier"], frame)
        if spec is None:
            continue
        before = np.asarray(ground["ground"].convert("RGB"))
        after = paint_field(before, ground["to_px_arr"], spec)
        n = int((after != before).any(axis=2).sum())
        if n:
            ground["ground"] = Image.fromarray(after)
        total += n
        print(f"  landmark {slug}: field markings, {n:,} px", flush=True)
    return {"landmark_field_px": total} if total else {}


# --- Repaint protection ---

BRIDGE_PHOTO_RELIEF = 0.25  # photo-deck margin per meter of deck height (empirical: Platt, Nov. 28)


# A deck box whose top is less than this above its ground (the scene's zero:
# the local LiDAR ground on land) sits on its own photo, so it isn't painted
# out: doing so, plus the margin, smeared the photo's tracks for 5 m past the
# Connecting Railway's ends, and the bridge didn't meet them (Nov. 29)
BRIDGE_PAINT_MIN_H_M = 3.0


def _painted_decks(built):
    """The deck boxes bridge_deck_plan paints out: flat-topped (upper and
    lower) bridge decks at least BRIDGE_PAINT_MIN_H_M above their ground."""
    from .landmark_dossier import BRIDGE_KITS

    for res in built.values():
        if res["dossier"].kit not in BRIDGE_KITS:
            continue
        for b in res["buildings"]:
            part = str(b["id"]).split("-")[2] if str(b["id"]).count("-") >= 3 else ""
            if part in ("deck", "deck_lower") and b.get("roof_rgb") and float(b["h"]) >= BRIDGE_PAINT_MIN_H_M:
                yield b


def bridge_deck_core(built):
    """The painted-out decks' own plan, ungrown: inside it the photo is
    deck; in bridge_deck_plan's margin around it, dark photo pixels are the
    bridge's shadow and stay (bridges.photo_shadow)."""
    polys = [Polygon(b["polys"][0][0]).buffer(0) for b in _painted_decks(built)]
    return unary_union(polys) if polys else Polygon()


def bridge_deck_plan(built, margin_m: float = 5.0, relief: float = BRIDGE_PHOTO_RELIEF):
    """Local-m plan of the modeled bridges' flat-topped decks (upper and
    lower), grown margin_m: where scripts/05_build_scene.py paints the photo
    deck out of the ground texture, as it does for the v18 suspension
    bridges. A raised deck projects elsewhere on screen than its flat photo
    in the aerial, which otherwise reads as a road on the water. Decks that
    keep the aerial on top are left alone (they sample that photo).

    The 2024 aerial isn't a true orthophoto: a deck high above the water
    leans off its place in the photo (relief displacement), and a 5 m margin
    left Platt's photo railing on the water 40 m below its deck. So each box
    grows by the larger of margin_m and relief x its height. Boxes lower
    than BRIDGE_PAINT_MIN_H_M are at grade on their own photo and skipped."""
    polys = []
    for b in _painted_decks(built):
        grow = max(margin_m, relief * float(b["h"]))
        polys.append(Polygon(b["polys"][0][0]).buffer(0).buffer(grow, join_style=2))
    if not polys:
        return Polygon()
    return unary_union(polys)


def landmark_zones(cfg, frame, cam, x_origin, y_origin):
    """(solid, members) screen-space zones of the config's landmark models,
    for scripts/10_repaint_water.py, as bridges.structure_zones gives for the
    bridges; the roof and dome triangles count as solid. (None, None) without
    the flag."""
    if not active_slugs(cfg):
        return None, None
    from shapely.affinity import translate

    from .bridges import structure_zones

    solid, members = [], []
    for res in built_for(cfg, frame).values():
        s, m = structure_zones(res["buildings"], res["tubes"], [], cam, x_origin, y_origin)
        solid.append(s)
        members.append(m)
        # Each facet triangle's own screen outline, not one hull of every
        # facet point: a hull suited roofs and domes, but smooth-topped bridge
        # decks bend along their approaches, and Betsy Ross's hull covered the
        # river between them, so the repaint left the drawing's tan mud there
        # (Nov. 30). The tiny buffer closes float slivers on shared edges.
        tris = [t for f in res["facets"] for t in f["t"]]
        if tris:
            P = np.asarray(tris, float).reshape(-1, 3)
            x, y = cam.world_to_screen(P[:, 0], P[:, 1], P[:, 2])
            xy = np.column_stack([np.asarray(x), np.asarray(y)]).reshape(-1, 3, 2)
            polys = [Polygon(q).buffer(0.01) for q in xy]
            solid.append(translate(unary_union([p for p in polys if not p.is_empty]), -x_origin, -y_origin))
    s = unary_union([g for g in solid if g is not None and not g.is_empty])
    m = unary_union([g for g in members if g is not None and not g.is_empty]).difference(s)
    return s, m
