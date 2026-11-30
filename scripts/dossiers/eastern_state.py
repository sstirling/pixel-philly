"""Builds config/landmarks/eastern_state.json (see dossier_lib.py for how and why).

Phase 3, batch "sheds_walls_rows". Eastern State Penitentiary on Fairmount
Avenue (John Haviland, 1822-36): the 30 ft perimeter wall around a square
of about 10 acres with its four corner towers, the castellated front
building on Fairmount Avenue (two end towers, crenellated wings, the
octagonal central tower and the 1937-38 barbican), and the cellblocks
radiating from the central hub (the Observatory) with its guard tower.

How the shapes are set:
  - The wall square is fitted on the LiDAR: the rotation (about 1.3 degrees
    clockwise of true north) and the four sides are the peaks of the
    wall-top cells' positions; its height is the written 30 ft.
  - The front building is read on the LiDAR in the wall's own frame (u
    along the south wall, v toward the north wall), against its own ground
    ring (it stands on the Fairmount Avenue sidewalk, about 1.8 m below the
    yard), since the map's ground is flat and each part stands on its own
    grade.
  - The cellblocks are traced along rays from the hub: each block's bearing,
    length and the widths of its gabled body and flat former yard wings are
    our tracing; its eave, ridge and wing heights are read off its LiDAR
    profile across the ray (the heights above the yard's ground ring).
  - Whatever the rays don't trace (the low V of Blocks 8 and 9, Blocks 10
    to 15, the corridors and infill) stays as LiDAR height tiers.

Usage: uv run python scripts/dossiers/eastern_state.py
"""
import math

import numpy as np

from dossier_lib import *
from pixelphilly.bridges import npz_window
from pixelphilly.projection import load_config, local_frame

slug = "eastern_state"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1200/pa1207/data/pa1207data.pdf"
HABS_N = "HABS PA-1729, Eastern State Penitentiary: data pages, 1996 addendum by Sarah E. Zurier (Library of Congress, public domain)"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/66000680_text"
NHL_N = "NHL/NRHP nomination, Eastern State Penitentiary (ref. 66000680, NPS, 1974)"
HSR = "https://scalar.usc.edu/works/pandemonium/media/ESP%20HSR%20v1.pdf"
HSR_N = "Eastern State Penitentiary Historic Structures Report, vol. I (copyrighted; written figures only)"
P1 = "https://commons.wikimedia.org/wiki/File:Eastern_state_penitentiary09.JPG"
GRID = "Measured on the LiDAR (PASDA 7154) by this builder (scripts/dossiers/eastern_state.py), "

li = outline(m, "li", 486033)            # the cellblocks' L&I footprint (the whole radial complex)
front = outline(m, "osm", 50193080)       # the front building (OSM; L&I 275841 is the same building)
G0 = li["heights"]["ground_m"]            # the yard's ground ring, NAVD88
FG = front["heights"]["ground_m"]         # the front building's ground ring (the Fairmount Avenue sidewalk)

# ---- the LiDAR, in the area's local meters
fr = local_frame(load_config(m["area"]))
cx, cy = fr.to_local(m["lon"], m["lat"])
w = npz_window(REPO / "data" / "processed" / f"{m['area']}_lidar_grid.npz", "dsm", (cx - 130, cy - 130, cx + 130, cy + 130), 0.5)
west, north = w["origin"]
A = w["dsm"]
ii, jj = np.indices(A.shape)
X, Y = west + (jj + 0.5) * 0.5, north - (ii + 0.5) * 0.5
to_ll = lambda x, y: [round(float(a), 7) for a in fr.to_wgs84(x, y)]

# the hub: the guard tower's cells (more than 15 m over the yard) near the index point
near = (np.hypot(X - cx, Y - cy) < 25) & (A - G0 > 15)
HX, HY = float(X[near].mean()), float(Y[near].mean())
HUB_TOP = float(np.nanmax(A[near]) - G0)
dx, dy = X - HX, Y - HY

# ---- the wall square: the rotation whose wall-top cells (37.8-41 m NAVD88) line up best
wallz = (A > 37.8) & (A < 41.0)
best = None
for rot in np.arange(0.6, 2.01, 0.05):
    t = math.radians(rot)
    e, n = (math.cos(t), -math.sin(t)), (math.sin(t), math.cos(t))
    U, V = dx * e[0] + dy * e[1], dx * n[0] + dy * n[1]
    score, pos = 0, {}
    for side, cd, ot, lo, hi in (("N", V, U, 85, 110), ("S", V, U, -110, -85), ("W", U, V, -110, -85), ("E", U, V, 85, 110)):
        s = wallz & (cd > lo) & (cd < hi) & (np.abs(ot) < 85)
        if side == "S":
            s &= np.abs(ot) > 38   # the south wall beside the front building
        # 0.25 m bins, scored over the 1.25 m band around the peak so the
        # score doesn't hinge on where the bin edges fall
        hist, edges = np.histogram(cd[s], bins=np.arange(lo, hi + 0.01, 0.25))
        band = np.convolve(hist, np.ones(5), mode="same")
        k = int(np.argmax(band))
        score += band[k]
        pos[side] = float(edges[k] + 0.125)
    if best is None or score > best[0]:
        best = (score, float(rot), pos, e, n)
_, ROT, POS, E, N = best
U, V = dx * E[0] + dy * E[1], dx * N[0] + dy * N[1]
uv = lambda u, v: to_ll(HX + u * E[0] + v * N[0], HY + u * E[1] + v * N[1])


def rect_uv(u0, u1, v0, v1):
    pts = [uv(u0, v0), uv(u1, v0), uv(u1, v1), uv(u0, v1)]
    return pts + [pts[0]]


def zbox(u0, u1, v0, v1, q=90, lo=None):
    """A percentile of the LiDAR surface (m NAVD88) in a box of the wall's frame."""
    s = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1)
    if lo is not None:
        s &= A > lo
    return float(np.nanpercentile(A[s], q))


def meas(value, what, base="the front building's ground ring"):
    return src(round(value, 2), "m above ground", PASDA, GRID + what + ", above " + base + ".")


SPAN_EW, SPAN_NS = POS["E"] - POS["W"], POS["N"] - POS["S"]
WALL_T = 1.2

# ---- the front building, in the wall's frame (u east along the south wall, v north)
TW_U, TW_V = (20.7, 31.4), (-102.9, -92.7)   # each end tower's box (u mirrored)
tower_top = zbox(-TW_U[1], -TW_U[0], *TW_V, q=90, lo=42.5) - FG
tower_roof = zbox(-TW_U[1] + 1.5, -TW_U[0] - 1.5, TW_V[0] + 1.5, TW_V[1] - 1.5, q=50) - FG
wing_rear = zbox(-20, 20, -91.0, -90.0, q=50) - FG
wing_front = zbox(-20, 20, -99.0, -98.5, q=50) - FG
wing_parapet = zbox(-20, 20, -100.5, -99.5, q=90) - FG
ct_top = zbox(-4.5, 4.6, -94.8, -85.7, q=90, lo=47.5) - FG
ct_apex = zbox(-4.5, 4.6, -94.8, -85.7, q=100, lo=47.5) - FG
barb_top = zbox(-6.7, 6.3, -103.2, -100.3, q=90, lo=31.5) - FG
MER = "Crenellated parapets (HABS: 'pointed arch machicolations beneath crenellated parapets'); merlons drawn 1.2 m wide every 2.4 m, 1 m tall and 0.5 m deep at the 1 m drawing rule, our estimate"


def merlons(u0, u1, v0, v1, z0, z1, faces="SWEN"):
    out = []
    for f in faces:
        a0, a1 = (u0, u1) if f in "SN" else (v0, v1)
        n = max(1, int((a1 - a0 - 1.2) // 2.4) + 1)
        start = (a0 + a1) / 2 - (n - 1) * 1.2
        for k in range(n):
            c = start + k * 2.4
            box = {"S": (c - 0.6, c + 0.6, v0, v0 + 0.5), "N": (c - 0.6, c + 0.6, v1 - 0.5, v1),
                   "W": (u0, u0 + 0.5, c - 0.6, c + 0.6), "E": (u1 - 0.5, u1, c - 0.6, c + 0.6)}[f]
            out.append({"type": "block", "outline": est(rect_uv(*box), "lon, lat", MER + "."),
                        "z0_m": est(round(z0, 2), "m", "The parapet wall's top."), "eave_m": est(round(z1, 2), "m", "The battlement's top (LiDAR)."),
                        "wall_color": "stone", "roof": {"form": "flat", "color": "stone"}})
    return out


# ---- the cellblocks, along rays from the hub (area-local meters)
def ray_xy(b, r, o):
    ux, uy = math.sin(math.radians(b)), math.cos(math.radians(b))
    return HX + ux * r + uy * o, HY + uy * r - ux * o


def ray_rect(b, r0, r1, o0, o1):
    pts = [to_ll(*ray_xy(b, r0, o0)), to_ll(*ray_xy(b, r1, o0)), to_ll(*ray_xy(b, r1, o1)), to_ll(*ray_xy(b, r0, o1))]
    return pts + [pts[0]]


def ray_profile(b, r0, r1, offsets):
    """Median LiDAR height above the yard across the ray, over the block's middle."""
    rr = np.arange(r0 + 5, r1 - 3, 1.0)
    out = []
    for o in offsets:
        xs, ys = zip(*[ray_xy(b, r, o) for r in rr])
        i = ((north - np.asarray(ys)) / 0.5).astype(int)
        j = ((np.asarray(xs) - west) / 0.5).astype(int)
        out.append(float(np.nanmedian(A[i, j])) - G0)
    return np.asarray(out)


# (block, HABS direction, bearing deg, r1 m, body offsets, wing offsets or None, stories, walls)
# bearings, lengths and offsets are our tracing on the LiDAR (the strongest
# mean height along the ray, then the profile's breaks); the hub's octagon
# reaches about 6 m out, so every block starts there
RAYS = [
 ("Cellblock 4", "N", 1.0, 89.5, (-6.0, 6.0), (-12.5, 12.5), 2, "stone_dark"),
 ("Cellblock 5", "NW", 316.25, 114.0, (-5.75, 6.0), (-12.5, 12.5), 2, "stone_dark"),
 ("Cellblock 6", "W", 271.5, 89.0, (-6.0, 6.0), (-12.5, 12.5), 2, "stone_dark"),
 ("Cellblock 7", "SW", 226.75, 114.0, (-8.0, 7.5), (-13.0, 14.0), 2, "stone_dark"),
 ("Cellblock 12", "WSW", 249.5, 98.5, (-7.0, 6.5), None, 3, "concrete"),
 ("Cellblock 3", "NE", 45.75, 118.5, (-7.5, 7.5), (-12.0, 7.5), 1, "stone_dark"),
 ("Cellblock 2", "E", 91.0, 88.5, (-6.5, 6.5), (-13.0, 13.0), 1, "stone_dark"),
 ("Cellblock 1", "SE", 136.25, 117.5, (-11.0, 12.0), (-14.0, 13.0), 1, "stone_dark"),
]
R0 = {"Cellblock 12": 25.0}   # Block 12 starts beside Blocks 6 and 7 (HABS: between them)
TRACE = "Traced on the LiDAR (PASDA 7154) along a ray from the hub at bearing {b} degrees, {r0}-{r1} m out, {o0} to {o1} m across; our tracing."
blocks = []
for name, hd, b, r1, body, wings, stories, wall in RAYS:
    r0 = R0.get(name, 6.0)
    oo = np.arange(body[0], body[1] + 0.01, 0.5)
    prof = ray_profile(b, r0, r1, oo)
    eave = float((np.interp(body[0] + 0.5, oo, prof) + np.interp(body[1] - 0.5, oo, prof)) / 2)
    ridge = float(np.nanmax(prof))
    wz = None
    if wings:
        wo = np.concatenate([np.arange(wings[0] + 0.5, body[0] - 0.5, 0.5), np.arange(body[1] + 1.0, wings[1] - 0.4, 0.5)])
        wz = float(np.nanmedian(ray_profile(b, r0, r1, wo)))
    blocks.append((name, hd, b, r0, r1, body, wings, stories, wall, round(eave, 2), round(ridge, 2), None if wz is None else round(wz, 2)))


# Each cellblock's roof from the aerial inside its own traced body: one color
# over the whole complex mixed the red and gray roofs with the yards (first
# render, Nov. 28)
ROOF_KEY = {bl[0]: "roof_" + bl[0].lower().replace(" ", "_") for bl in blocks}
BLOCK_ROOFS = {ROOF_KEY[bl[0]]: aerial_ring_color(m, ray_rect(bl[2], bl[3], bl[4], *bl[5]), bl[0] + "'s roof seen from above")
               for bl in blocks}


def block_parts(name, hd, b, r0, r1, body, wings, stories, wall, eave, ridge, wz):
    out = []
    note = f"{name} ({hd} of the hub, HABS; {stories} {'story' if stories == 1 else 'stories'})"
    if wings:
        out.append({"type": "block", "outline": est(ray_rect(b, r0, r1, *wings), "lon, lat", TRACE.format(b=b, r0=r0, r1=r1, o0=wings[0], o1=wings[1]) +
                                                   " The former exercise-yard wings, flat-roofed today (HABS p. 52)."),
                    "eave_m": src(wz, "m above ground", PASDA, GRID + f"the median of {name}'s profile over its yard wings, above the yard's ground ring."),
                    "wall_color": wall, "roof": {"form": "flat", "color": "roof"}})
    roof = {"form": "gable", "axis": "long", "color": ROOF_KEY[name], "gable_color": wall,
            "ridge_m": src(ridge, "m above ground", PASDA, GRID + f"the top of {name}'s profile across the ray, above the yard's ground ring.")}
    if name == "Cellblock 12":
        roof["form"] = "gable"   # 'its nearly flat roof' and 'trapezoidal end profile' (HABS p. 64): a very low gable
    if name == "Cellblock 1":
        roof["paint"] = {"dormer": {"w_m": est(1.2, "m", "The skylight boxes drawn 1.2 m across (the 1 m rule); our estimate."),
                                    "h_m": est(1.2, "m", "Up the slope; our estimate."),
                                    "pitch_m": est(round((r1 - r0) / 12, 2), "m", "Twelve skylights along the corridor (HABS p. 52: 'twelve metal skylights on wood bases daylight the corridor')."),
                                    "shape": "rect", "color": "skylight", "opening_color": "glass"}}
    out.append({"type": "block", "outline": est(ray_rect(b, r0, r1, *body), "lon, lat", TRACE.format(b=b, r0=r0, r1=r1, o0=body[0], o1=body[1]) +
                                               (" The corridor and cell ranges under one gable." if stories == 1 else " The cell ranges under the gable (the second story narrower, HABS p. 56).")),
                "eave_m": src(eave, "m above ground", PASDA, GRID + f"{name}'s profile 0.5 m in from its body's edges, above the yard's ground ring."),
                "wall_color": wall, "roof": roof})
    return out


# ---- the rest of the complex as LiDAR height tiers
HUB_D = round(ft(40) / math.cos(math.pi / 8), 3)   # 40 ft across the flats (NHL), as a circumscribed octagon
hub_ring = ngon_at(to_ll(HX, HY), HUB_D, 8, face_deg=ROT)
EX = [hub_ring] + [ray_rect(b, r0, r1, *(wings or body)) for _, _, b, r0, r1, body, wings, *_ in blocks] + \
     [ray_rect(b, r0, r1, *body) for _, _, b, r0, r1, body, *_ in blocks]
EDGES = [2.5, 4.5, 6.5, 9.0, 12.0, 16.0]
tiers = lidar_tiers(m, li["ring"], EDGES, exclude=EX)
REC = ("LiDAR height tier: the cellblock footprint's 0.5 m cells between {} and {} m above the yard (PASDA 7154; "
       "dossier_lib.lidar_tiers, the traced blocks and the hub left out), {} m2; height is their median.")


def tier_part(ring, z, area):
    lo = max(e for e in EDGES if e <= z)
    hi = min(e for e in EDGES if e > z)
    return {"type": "block", "outline": est(ring, "lon, lat", REC.format(lo, hi, area)), "eave_m": est(z, "m", REC.format(lo, hi, area)),
            "wall_color": "stone_dark", "roof": {"form": "flat", "color": "roof"}}


# ---- corner towers
corner = {"SW": (POS["W"], POS["S"]), "SE": (POS["E"], POS["S"]), "NE": (POS["E"], POS["N"]), "NW": (POS["W"], POS["N"])}
ctop = {k: float(np.nanpercentile(A[np.hypot(U - u, V - v) < 9], 95)) - G0 for k, (u, v) in corner.items()}
SQ = 8.0   # the north towers' side (m)

d = {
 "slug": slug, "name": "Eastern State Penitentiary", "wikidata": "Q489417", "kit": "walled_complex",
 "about": ("John Haviland's penitentiary on Fairmount Avenue (1822-36; a National Historic Landmark): a 30 ft granite wall "
           "around a square of about 10 acres, its four corner towers (half-octagons on the south, square on the north), the "
           "castellated front building centered on the south wall (two end towers, crenellated wings with shed roofs, the "
           "octagonal central tower and the 1937-38 barbican over the old gate), and the cellblocks radiating from the central "
           "Observatory, the original one-story blocks and Haviland's two-story ones under gable roofs over flat former yard wings, "
           "Block 12's three concrete stories, and the low later blocks. The wall and front building are fitted on the LiDAR; "
           "the blocks are traced along rays from the hub, the rest LiDAR height tiers."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 486033, the radial cellblock complex; the front building (OSM 50193080, L&I 275841) and the wall are modeled as parts.",
               "replaces": {"li_footprint_ids": [486033, 275841], "osm_ways": [50193080]}},
 "dims": {
  "ground_navd88_m": lidar(G0, "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 486033 (the yard, made level inside the walls, HABS p. 45)"),
  "front_ground_navd88_m": lidar(FG, "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM 50193080 (the Fairmount Avenue sidewalk; the front building's heights stand on it)"),
  "wall_m": feet(30, 0, HABS, HABS_N + ", p. 45: 'The walls reach a height of 30' above grade and extend another 10' below grade'. The LiDAR: 9.1 m above the yard on the south (research notes)."),
  "wall_thick_m": est(WALL_T, "m", "Drawn 1.2 m: between the written top, 2 ft (HABS p. 45) or 2.75 ft (NHL p. 2), and the LiDAR's 1.5-2 m top band, at the 1 m drawing rule. "
                                   "The battered 12 ft base (HABS p. 45) isn't modeled."),
  "wall_rotation_deg": src(round(ROT, 2), "degrees", PASDA, GRID + "the rotation (clockwise of true north) at which the wall-top cells line up best (research notes: 1.2-1.4 degrees)."),
  "wall_span_ew_m": src(round(SPAN_EW, 2), "m", PASDA, GRID + "the east and west walls' centerlines apart. HABS p. 45 gives 'approximately 670'' (204.2 m) to a side; the LiDAR's square is 2-3% smaller (research notes: about 197 m)."),
  "wall_span_ns_m": src(round(SPAN_NS, 2), "m", PASDA, GRID + "the north and south walls' centerlines apart (as wall_span_ew_m)."),
  "front_length_m": src(200, "ft", NHL, NHL_N + ", p. 2: 'This main building, pierced through the middle by the gateway, is 200' long, and has at its eastern and western termini two 50' towers'. "
                                        "The LiDAR: the end towers' outer faces 62.8 m apart."),
  "end_tower_top_m": meas(tower_top, "the end towers' battlements (90th percentile of the cells over 42.5 m NAVD88 in each tower's box); NHL p. 2 gives 'two 50' towers' (15.24 m), "
                                     "written before the 1830s lowering of Fairmount Avenue (HSR IV.Z)"),
  "central_tower_apex_m": meas(ct_apex, "the octagonal central tower's pyramidal roof apex (the highest cell in its box)"),
  "height_total_m": meas(ct_apex, "the model's top, the front building's central tower apex"),
  "hub_eave_m": src(round(ft(35), 3), "m", HSR, HSR_N + ", IV.Q: 'Its footprint was an octagon 40 feet across ... It described it as 35 feet in height, probably meaning the observatory walls'. The LiDAR reads 9.9-10.6 m around the octagon."),
  "hub_d_m": est(HUB_D, "m", "40 ft across the flats (NHL p. 2: 'this center building 40' in diameter'), drawn as the octagon's circumscribed diameter."),
  "guard_tower_top_m": src(round(HUB_TOP, 2), "m above ground", PASDA, GRID + "the central guard tower's tent roof (the highest cell near the hub), above the yard's ground ring."),
 },
 "colors": {
  "stone": photo_color(slug, "1_wikimedia_commons.jpg", (120, 520, 420, 760), P1, "The perimeter wall's granite ashlar in sun"),
  "stone_shade": photo_color(slug, "1_wikimedia_commons.jpg", (800, 420, 1000, 700), P1, "The corner tower's ashlar in shade (a drawing cue for machicolations and lancets)"),
  "stone_dark": {"rgb": [126, 118, 106], "estimate": True, "method": "report", "reason": "The cellblocks' 'rough, dark gray stone' (HSR IV.M), darker than the dressed south front; our pick."},
  "concrete": {"rgb": [196, 190, 176], "estimate": True, "method": "report", "reason": "Block 12's 'light-colored concrete walls' (HSR IV.M); our pick."},
  "metal": {"rgb": [150, 150, 146], "estimate": True, "method": "report", "reason": "The guard tower's corrugated sheet metal (HABS p. 50); our pick."},
  "skylight": {"rgb": [226, 226, 218], "estimate": True, "method": "report", "reason": "White-painted skylight boxes (research notes: HABS color photo 170); our pick."},
  "glass": {"rgb": [120, 132, 138], "estimate": True, "method": "report", "reason": "Skylight glazing; our pick."},
  "opening": {"rgb": [52, 50, 48], "estimate": True, "method": "report", "reason": "Dark lancet and gate openings; our pick."},
  "roof": aerial_color(m, "li", 486033, "The cellblocks' roofs seen from above (metal and asphalt)"),
  **BLOCK_ROOFS,
  "front_roof": aerial_color(m, "osm", 50193080, "The front building's metal shed roofs seen from above"),
 },
 "kit_params": {"parts": [], "windows": "detail paint (kit_params.parts facade): the end towers' pointed-arch windows over slits, the wings' blind lancets and the barbican's arch"},
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, ODBL, "Data pages: " + HABS_N + ", https://www.loc.gov/item/pa1207/",
             "Reference photo: Davidt8 / Wikimedia Commons, public domain, " + P1],
 "review": {"open_questions": [
  "The wall square: the LiDAR gives about 196.5 x 197.5 m between centerlines against the written 'approximately 670'' (204 m) a side; the LiDAR is used.",
  "No written plan or height for the corner towers or the central guard tower; they are LiDAR readings, and the towers' guard houses aren't drawn separately.",
  "Block widths, Blocks 8-15's forms and which blocks are roofless today aren't documented; the low V of Blocks 8 and 9, Blocks 10-15 and the infill are LiDAR tiers with flat tops.",
  "The front building stands on the Fairmount Avenue sidewalk, about 1.8 m below the yard; its heights are above its own ground ring, the rest above the yard's.",
  "The south wall's fourteen blind lancets and the buttresses on the other walls aren't drawn.",
 ]},
}
P = d["kit_params"]["parts"]
H = d["dims"]
# the wall (its outer face half the thickness outside the fitted centerline)
o = WALL_T / 2
P.append({"type": "wall", "outline": est(rect_uv(POS["W"] - o, POS["E"] + o, POS["S"] - o, POS["N"] + o), "lon, lat",
                                         "The fitted wall square (wall_rotation_deg, wall_span_ew_m, wall_span_ns_m), its outer face half wall_thick_m outside the centerlines."),
          "thick_m": "wall_thick_m", "top_m": "wall_m", "color": "stone"})
# corner towers: the south ones half-octagons straddling the corner, the north ones squares projecting slightly
for k, (u, v) in corner.items():
    top = meas(ctop[k], f"the {k} corner tower's top (95th percentile within 9 m of the wall corner, guard house included)", "the yard's ground ring")
    if k in ("SW", "SE"):
        ring = ngon_at(uv(u, v), 10.0, 8, face_deg=ROT)
        what = "The south corner towers 'project beyond the walls in a partial octagon' (HABS p. 46); drawn as an octagon 10 m across on the corner (LiDAR: about 9-10 m)."
    else:
        s = 1.0 - SQ / 2
        cu, cv = u + (s if u < 0 else -s), v + (-s if v > 0 else s)
        ring = ngon_at(uv(cu, cv), round(SQ * math.sqrt(2), 3), 4, face_deg=ROT)
        what = "The 'squared north corner towers project very slightly from the perimeter walls' (HABS p. 46); drawn 8 m square, projecting 1 m (LiDAR: about 8 m)."
    P.append({"type": "block", "outline": est(ring, "lon, lat", what), "eave_m": est(round(ctop[k] - 1.2, 2), "m", "Under a 1.2 m parapet (HABS p. 46: 'battlements that extend above the perimeter wall'); our estimate."),
              "wall_color": "stone", "roof": {"form": "flat", "color": "roof"},
              "parapet": {"height_m": est(1.2, "m", "The battlement, to the LiDAR top; our estimate."), "color": "stone"}})
    H[f"{k.lower()}_tower_top_m"] = top
# the front building
for sgn, side in ((-1, "west"), (1, "east")):
    u0, u1 = sorted((sgn * TW_U[0], sgn * TW_U[1]))
    P.append({"type": "block", "outline": est(rect_uv(u0, u1, *TW_V), "lon, lat", f"The {side} end tower, traced on the LiDAR in the wall's frame (its cells over 42.5 m NAVD88): about 10.7 x 10.2 m, 2.9 m proud of the wings."),
              "eave_m": meas(tower_roof, f"the {side} end tower's shed roof inside its battlements (median of its inner box)"),
              "wall_color": "stone", "roof": {"form": "flat", "color": "front_roof"},
              "parapet": {"height_m": est(round(tower_top - 1.0 - tower_roof, 2), "m", "The parapet wall under the merlons: from the roof to 1 m below the battlement's top."), "color": "stone"},
              "facade": {"bay_m": est(2.6, "m", "Three pointed-arch windows per face (HABS p. 47: 'a bank of three pointed arch windows ... beneath three narrow rectangular windows')."),
                         "window_color": "opening",
                         "rows": [{"t0_m": est(5.5, "m", "The pointed windows' sills; scaled from the HABS photos (research notes), our estimate."), "t1_m": est(10.0, "m", "Their heads; our estimate."),
                                   "shape": "arch", "width_m": est(1.2, "m", "Drawn 1.2 m wide (the 1 m rule); our estimate.")},
                                  {"t0_m": est(11.5, "m", "The narrow rectangular windows above; our estimate."), "t1_m": est(13.0, "m", "Their heads; our estimate."),
                                   "width_m": est(1.0, "m", "Drawn 1 m wide (the 1 m rule).")}],
                         "bands": [{"t0_m": est(round(tower_roof - 1.6, 2), "m", "The machicolations' shadow under the parapet (HABS p. 47), a drawing cue."),
                                    "t1_m": est(round(tower_roof - 0.6, 2), "m", "A 1 m band."), "color": "stone_shade"}],
                         "min_len_m": est(8.0, "m", "The tower faces.")}})
    P += merlons(u0, u1, *TW_V, tower_top - 1.0, tower_top)
P.append({"type": "block", "outline": est(rect_uv(-20.7, 20.7, -100.0, -90.0), "lon, lat", "The east and west wings and the gate between them, traced on the LiDAR in the wall's frame: between the end towers, 10 m deep."),
          "eave_m": meas(wing_rear, "the wings' rear (north) eave (median of the cells 9-10 m behind the front face)"),
          "wall_color": "stone",
          "roof": {"form": "shed", "color": "front_roof", "rise_deg": est(round((180 + ROT) % 360, 2), "degrees", "Rising toward the front (south) battlements, square to the wall."),
                   "ridge_m": meas(wing_front, "the wings' shed roof just behind the front battlements (HABS p. 47: 'The battlements of the main block guard a shed roof')")}})
P.append({"type": "block", "outline": est(rect_uv(-20.7, 20.7, -100.6, -99.9), "lon, lat", "The wings' front screen wall and battlements, 0.7 m deep along the front face."),
          "eave_m": meas(wing_parapet, "the wings' front battlements (90th percentile of the cells along the front face)"),
          "wall_color": "stone", "roof": {"form": "flat", "color": "stone"},
          "facade": {"bay_m": est(4.6, "m", "The tall blind lancets of the front screen walls (HSR IV.Z: 'The tall lancets in the front screen walls were apparently always blind'), spacing our estimate."),
                     "window_color": "stone_shade",
                     "rows": [{"t0_m": est(3.0, "m", "The lancets' sills; our estimate from the HABS facade photo (research notes)."), "t1_m": est(10.0, "m", "Their heads; our estimate."),
                               "shape": "arch", "width_m": est(1.4, "m", "Drawn 1.4 m wide; our estimate.")}],
                     "min_len_m": est(30.0, "m", "The long front face only.")}})
CT_D = round(9.1 / math.cos(math.pi / 8), 3)
P.append({"type": "block", "outline": est(ngon_at(uv(0.0, -90.3), CT_D, 8, face_deg=ROT), "lon, lat",
                                          "The octagonal central tower (HABS p. 47) over the rear of the gate, traced on the LiDAR: about 9.1 m across the flats, centered 12 m behind the end towers' faces."),
          "eave_m": est(round(ct_top - 1.0, 2), "m", "Under a crenellated parapet (HABS p. 47: 'The octagonal central tower also has a crenellated parapet'), 1 m below its LiDAR top."),
          "wall_color": "stone", "roof": {"form": "flat", "color": "front_roof"},
          "parapet": {"height_m": est(1.0, "m", "To the LiDAR top (90th percentile of the tower's cells)."), "color": "stone"}})
P.append({"type": "cone", "center": est(uv(0.0, -90.3), "lon, lat", "The central tower's center."), "z0_m": est(round(ct_top - 1.0, 2), "m", "From the tower's roof deck."),
          "base_d_m": est(round(CT_D - 1.6, 2), "m", "Inside the parapet."), "top_d_m": est(0.0, "m", "To a point."), "top_m": "height_total_m",
          "sides": est(8, "count", "An octagonal pyramid (HABS p. 47: 'Its pyramidal roof is covered with flat seam metal')."), "face_deg": "wall_rotation_deg", "color": "front_roof"})
P.append({"type": "block", "outline": est(rect_uv(-6.7, 6.3, -103.2, -100.0), "lon, lat", "The 1937-38 barbican centered on the south facade (HABS p. 47), traced on the LiDAR: about 13 m wide, 3 m proud of the wings."),
          "eave_m": meas(barb_top, "the barbican's top (90th percentile of its cells over 31.5 m NAVD88)"),
          "wall_color": "stone", "roof": {"form": "flat", "color": "stone"},
          "facade": {"bay_m": est(13.0, "m", "One portal on the front."), "window_color": "opening",
                     "rows": [{"t0_m": est(0.0, "m", "The portal from the sidewalk."), "t1_m": est(4.6, "m", "The arch's head; our estimate."), "shape": "arch",
                               "width_m": est(3.0, "m", "The portal about 3 m wide; our estimate.")}],
                     "min_len_m": est(10.0, "m", "The front face only.")}})
# the hub and its guard tower
P.append({"type": "block", "outline": est(hub_ring, "lon, lat", "The Observatory, an octagon (HABS p. 50) on the LiDAR's hub, square to the wall."),
          "eave_m": "hub_eave_m", "wall_color": "stone_dark", "roof": {"form": "flat", "color": "roof"}})
GT_D = round(6.8 / math.cos(math.pi / 8), 3)
P.append({"type": "block", "outline": est(ngon_at(to_ll(HX, HY), GT_D, 8, face_deg=ROT), "lon, lat",
                                          "The central guard tower (HABS p. 50: steel with corrugated sheet metal, rebuilt 1950-51), about 6.8 m across the flats: the LiDAR's cells over 15 m cover about 38 m2."),
          "z0_m": "hub_eave_m", "eave_m": est(round(HUB_TOP - 2.2, 2), "m", "The tower's walls under its tent roof: the LiDAR's ring 1.5-3 m out reads about 18.5 m; set 2.2 m under the top."),
          "wall_color": "metal", "roof": {"form": "flat", "color": "metal"}})
P.append({"type": "cone", "center": est(to_ll(HX, HY), "lon, lat", "The guard tower's center."), "z0_m": est(round(HUB_TOP - 2.2, 2), "m", "The tower's wall top."),
          "base_d_m": est(GT_D, "m", "As the tower."), "top_d_m": est(0.0, "m", "To a point."), "top_m": "guard_tower_top_m",
          "sides": est(8, "count", "The tent roof over the octagon (HABS p. 50: 'The tent roof is covered with sheet metal')."), "face_deg": "wall_rotation_deg", "color": "metal"})
# the cellblocks and the rest
for blk in blocks:
    P += block_parts(*blk)
P += [tier_part(r, z, a) for r, z, a in tiers]
write(d)
