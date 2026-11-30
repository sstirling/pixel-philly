"""Builds config/landmarks/barbelin_hall.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Barbelin Hall at Saint Joseph's
University, 5600 City Ave. (F. Ferdinand Durang, 1925-27), with the
Lonergan wing (Sigmund J. Laschenski, 1932-33), which shares its L&I
footprint: Collegiate Gothic ranges of Wissahickon schist with limestone
trim under steep slate gables, around a quadrangle open on one side, and
the bell tower at the footprint's south corner, nearest the camera. It
answers a criticism from the Nov. 26 review: "The cathedral-like building
looks like a regular building."

No source gives plan sizes or eave and ridge heights, so the ranges are
rectangles traced on the LiDAR in the footprint's own axes, each with the
eaves and ridge of its height profile (dossier_lib lidar_wing). The tower's
stages are scaled from the public-domain Wallace photo against SJU's 150 ft
and checked against the LiDAR (research notes, research_batch3_barbelin_
stjosephs.md).

Axes: s runs along the footprint's long axis toward a bearing of about 239
degrees (true southwest, the Lonergan end, SJU's campus "west"); t toward
about 149 degrees (true southeast, the quadrangle and athletic-field side,
SJU's campus "south"). The camera sees the +s and +t faces.

Usage: uv run python scripts/dossiers/barbelin_hall.py
"""
import math

from dossier_lib import *

slug = "barbelin_hall"
m = measure(slug)
CROCE = "https://web.archive.org/web/2020id_/https://sites.sju.edu/library/files/2017/08/WelcomeToBarbelinHall_aug2017.pdf"
CROCE_N = "Croce, 'Welcome to Saint Joseph's University and to Barbelin Hall,' SJU Library, August 2017"
HAWK25 = "https://sjuhawknews.com/?p=37940"
WALLACE = "https://commons.wikimedia.org/wiki/File:Saint_Joseph%27s_building_-_DPLA_-_4caa5f3d575dc9ddcf9e35d8c1970d00.jpg"
FINN = "https://commons.wikimedia.org/wiki/File:Finnessey.JPG"
WIKI = "https://en.wikipedia.org/wiki/Barbelin_Hall"
WSCALE = ("Scaled from the Philip B. Wallace photo, c. 1927 (public domain, " + WALLACE + "), the tower seen corner-on, "
          "grade to the tallest pinnacle set to SJU's 150 ft (research notes); about +-10%")

li = outline(m, "li", 7114)
# lidar_axes_grid takes the ground ring of the outline at the index point;
# the index point lies 3.9 m outside this footprint, so mark it as that one
m0 = dict(m, outlines=[dict(o, distance_m=0.0) if o is li else dict(o, distance_m=max(o["distance_m"], 0.01)) for o in m["outlines"]])
ring = li["ring"]
G = lidar_axes_grid(m0, ring)

# Ranges traced on the LiDAR (s0, s1, t0, t1 in meters, the footprint's axes),
# each a gable whose ridge runs along the rectangle's long side
RANGES = [
 ("quadrangle range (southeast)", -35, 8, 17, 29.5),
 ("west range", -32.5, -20, -10.5, 17),
 ("City Avenue range (northwest)", -40, 19, -23.5, -10.5),
 ("low range at the northeast end", -55, -32.5, -14, -1.5),
 ("Lonergan wing", 20, 54, -9, 4.5),
]
FLATS = [  # low links with flat roofs, at their LiDAR median
 ("link to the Lonergan wing", 11, 20, -8, -1.5),
 ("northwest spur", -40, -27, -28, -23.5),
 ("link at the tower's northwest", 10, 19, -28, -23.5),
]
TOWER = (7.6, 19.1, 17.1, 28.6)   # the tower's cells above 25 m (research notes: about 10 m square up top)
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in L&I footprint 7114's own axes "
        "(scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")
HREC = ("Measured: the {} of the {}'s median height profile across its ridge, above the footprint's ground ring "
        "(scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m from the edges){}.")


def rect(box):
    s0, s1, t0, t1 = box
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def h_rec(value, what, name, note=""):
    return src(value, "m above ground", PASDA, HREC.format(what, name, note))


FACADE = {"bay_m": est(4.0, "m", "Grouped stone-mullioned windows, two to four lights, along the ranges (Wallace photo, research notes); spacing is our estimate."),
          "window_color": "window",
          "rows": [{"t0_m": est(r0, "m", "Three floors of mullioned windows over a raised basement (Wallace photo); heights are our estimates."),
                    "t1_m": est(r1, "m", "As the row's first value."), "width_m": est(2.4, "m", "A group of three lights, about 8 ft (Wallace photo, our estimate).")}
                   for r0, r1 in ((3.2, 5.2), (6.6, 8.6), (9.8, 11.6))],
          "bands": [{"t0_m": est(0.0, "m", "The raised basement under a limestone water table (Wallace photo)."),
                     "t1_m": est(2.4, "m", "Water table about 8 ft up; " + WSCALE + "."), "color": "limestone"}],
          "surround": {"width_m": est(0.3, "m", "Limestone window surrounds (research notes), a drawing cue."), "color": "limestone"},
          "min_len_m": est(8.0, "m", "Walls the camera sees, 8 m or longer.")}
DORMER = {"w_m": est(1.4, "m", "Small gabled dormers along the long range (Wallace photo), about 4.5 ft wide; our estimate."),
          "h_m": est(2.0, "m", "Up the slope; our estimate."),
          "pitch_m": est(6.0, "m", "A row of dormers, spacing scaled loosely from the Wallace photo; our estimate."),
          "shape": "rect", "color": "limestone", "opening_color": "window"}

parts = []
for name, s0, s1, t0, t1 in RANGES:
    ax = "s" if (s1 - s0) >= (t1 - t0) else "t"
    h = lidar_wing(G, s0, s1, t0, t1, ax)
    parts.append({"type": "block", "outline": est(rect((s0, s1, t0, t1)), "lon, lat", WREC.format(s0, s1, t0, t1)),
                  "eave_m": h_rec(h["eave"], "mean of the two long edges", name), "wall_color": "schist", "facade": FACADE,
                  "roof": {"form": "gable", "axis": "long", "color": "slate", "gable_color": "schist",
                           "ridge_m": h_rec(h["ridge"], "top", name), "paint": {"dormer": DORMER}}})
for name, s0, s1, t0, t1 in FLATS:
    h = lidar_wing(G, s0, s1, t0, t1, "s" if (s1 - s0) >= (t1 - t0) else "t")
    z = round((h["lo_edge"] + h["hi_edge"] + h["ridge"]) / 3, 2)
    parts.append({"type": "block", "outline": est(rect((s0, s1, t0, t1)), "lon, lat", WREC.format(s0, s1, t0, t1)),
                  "eave_m": h_rec(z, "mean of the edges and top", name), "wall_color": "schist", "roof": {"form": "flat", "color": "roof"}})

ts0, ts1, tt0, tt1 = TOWER
TC = ((ts0 + ts1) / 2, (tt0 + tt1) / 2)
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
v = (-u[1], u[0])
ll = lambda s, t: to_ll((cx + u[0] * s + v[0] * t, cy + u[1] * s + v[1] * t))
face = (math.degrees(math.atan2(u[0], u[1]))) % 360  # +s, a tower face's outward normal

CORE, BUTT, BELF = 9.8, 1.8, 10.5   # half-widths below are halves of these (m)
# The first render (Nov. 28) read the tower as a plain block: an unbroken
# prism with small pyramids. Stephen: "Fix Barbelin." The Wallace photo shows
# corner buttresses on the shaft, a limestone belfry stage, a crenellated
# parapet, a tall crocketed pinnacle at each corner and smaller ones between.
WP = "Wallace photo (research notes: 'crenellated parapet with a tall crocketed pinnacle at each corner and smaller pinnacles between')"
buttress = lambda a, b: rect((TC[0] + a * (5.65 - BUTT / 2) - BUTT / 2, TC[0] + a * (5.65 - BUTT / 2) + BUTT / 2,
                              TC[1] + b * (5.65 - BUTT / 2) - BUTT / 2, TC[1] + b * (5.65 - BUTT / 2) + BUTT / 2))
H = BELF / 2
merlons = []
for side in range(4):
    for k in (-3.6, -1.2, 1.2, 3.6):
        if side == 0:   box = (TC[0] + H - 0.5, TC[0] + H, TC[1] + k - 0.6, TC[1] + k + 0.6)
        elif side == 1: box = (TC[0] - H, TC[0] - H + 0.5, TC[1] + k - 0.6, TC[1] + k + 0.6)
        elif side == 2: box = (TC[0] + k - 0.6, TC[0] + k + 0.6, TC[1] + H - 0.5, TC[1] + H)
        else:           box = (TC[0] + k - 0.6, TC[0] + k + 0.6, TC[1] - H, TC[1] - H + 0.5)
        merlons.append(box)
mids = [(TC[0] + H - 0.6, TC[1]), (TC[0] - H + 0.6, TC[1]), (TC[0], TC[1] + H - 0.6), (TC[0], TC[1] - H + 0.6)]
corners = [(TC[0] + a * (H - 0.9), TC[1] + b * (H - 0.9)) for a in (-1, 1) for b in (-1, 1)]

parts += [
 {"type": "block", "outline": est(rect((TC[0] - CORE / 2, TC[0] + CORE / 2, TC[1] - CORE / 2, TC[1] + CORE / 2)), "lon, lat",
                                   "The tower's shaft between its buttresses, about the belfry stage's 32 ft (9.8 m); " + WSCALE + ". Centered on the LiDAR's tower cells."),
  "eave_m": "belfry_base_m", "wall_color": "schist", "roof": {"form": "flat", "color": "roof"},
  "cornice": {"depth_m": est(0.5, "m", "The limestone string course under the belfry stage (" + WP + "), drawn as a slab for its shadow line."),
              "thick_m": est(0.8, "m", "Drawn thickness."), "color": "limestone"},
  "facade": {"bay_m": est(4.9, "m", "One window axis per face half (Wallace photo)."), "window_color": "window",
             "rows": [{"t0_m": est(6.0, "m", "Narrow tower windows (Wallace photo); our estimate."), "t1_m": est(8.5, "m", "As the row's first value."), "width_m": est(1.2, "m", "As the row's first value.")}],
             "bands": [{"t0_m": est(0.0, "m", "The basement band (Wallace photo)."), "t1_m": est(2.4, "m", "Water table, as the ranges'."), "color": "limestone"},
                       {"t0_m": est(15.3, "m", "The weathered drip course about 52 ft up; " + WSCALE + "."), "t1_m": est(16.3, "m", "A 1 m line (the drawing rule)."), "color": "limestone"}],
             "min_len_m": est(6.0, "m", "The shaft's faces.")}},
 *[{"type": "block", "outline": est(buttress(a, b), "lon, lat", "A corner buttress, 1.8 m square, bringing the base to about 37 ft (11.3 m) overall; " + WSCALE + "."),
    "eave_m": est(round(ft(77) + 1.5, 2), "m", "Up past the string course, its weathering ending under the belfry's corner pinnacle (Wallace photo); our estimate."),
    "wall_color": "schist", "roof": {"form": "flat", "color": "limestone"}}
   for a in (-1, 1) for b in (-1, 1)],
 {"type": "block", "outline": est(rect((TC[0] - H, TC[0] + H, TC[1] - H, TC[1] + H)), "lon, lat",
                                   "The belfry stage: the LiDAR's cells above 34 m span about 10.5 m (Wallace photo: about 32 ft, 9.8 m)."),
  "z0_m": "belfry_base_m", "eave_m": "deck_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"},
  "parapet": {"height_m": est(round(ft(122) - 1.5 - 33.2, 2), "m", "The parapet wall below its merlons: the LiDAR deck (deck_m) up to 1.5 m under the crown (parapet_top_m)."),
              "color": "limestone"},
  "facade": {"bay_m": est(4.8, "m", "Two tall pointed belfry openings per face (Wallace photo)."), "window_color": "window",
             "rows": [{"t0_m": est(0.8, "m", "Belfry openings from just above the sloped sill; " + WSCALE + "."),
                       "t1_m": est(round(ft(107) - ft(77), 2), "m", "Opening heads about 107 ft, the stage's base about 77 ft; " + WSCALE + "."),
                       "shape": "arch", "width_m": est(1.8, "m", "Openings about 6 ft wide; " + WSCALE + ".")}],
             "min_len_m": est(8.0, "m", "The belfry's faces.")}},
 *[{"type": "block", "outline": est(rect(b), "lon, lat", "A merlon of the crenellated parapet, 1.2 m wide every 2.4 m, 0.5 m deep (" + WP + "); sizes are our estimate at the 1 m drawing rule."),
    "z0_m": est(round(ft(122) - 1.5, 2), "m", "The parapet wall's top."), "eave_m": "parapet_top_m", "wall_color": "limestone",
    "roof": {"form": "flat", "color": "limestone"}} for b in merlons],
 *[{"type": "cone", "center": est(ll(*c), "lon, lat", "A corner pinnacle's shaft, 0.9 m in from the belfry's corner (" + WP + ")."),
    "z0_m": "deck_m", "base_d_m": est(2.0, "m", "The corner pinnacles' octagonal shafts drawn 2 m across, so they read at the map's scale; our estimate."),
    "top_d_m": est(2.0, "m", "A straight shaft."), "top_m": est(round(ft(122) + 2.0, 2), "m", "The shafts rise about 2 m above the crown before their spires (Wallace photo); our estimate."),
    "sides": est(8, "count", "Octagonal shafts."), "color": "limestone"} for c in corners],
 *[{"type": "cone", "center": est(ll(*c), "lon, lat", "A corner pinnacle's crocketed spire, on its shaft."),
    "z0_m": est(round(ft(122) + 2.0, 2), "m", "The shaft's top."), "base_d_m": est(2.0, "m", "As the shaft."),
    "top_d_m": est(0.0, "m", "To a point."), "top_m": "height_total_m", "sides": est(8, "count", "Octagonal spires."), "color": "limestone"} for c in corners],
 *[{"type": "cone", "center": est(ll(*c), "lon, lat", "A smaller pinnacle at the middle of each parapet face (" + WP + ")."),
    "z0_m": est(round(ft(122) - 1.5, 2), "m", "From the parapet wall's top."), "base_d_m": est(1.2, "m", "Drawn 1.2 m across (the 1 m rule); our estimate."),
    "top_d_m": est(0.0, "m", "To a point."), "top_m": est(round(ft(122) + 3.5, 2), "m", "About 3.5 m above the crown, well under the corner pinnacles (Wallace photo); our estimate."),
    "sides": est(4, "count", "Square pinnacles."), "face_deg": est(round(face, 1), "degrees", "Square to the tower: the footprint's long axis (dossier_lib axes_m)."),
    "color": "limestone"} for c in mids],
]

d = {
 "slug": slug, "name": "Barbelin Hall (Saint Joseph's University)", "wikidata": "Q4859560", "kit": "steeple_block",
 "about": ("Barbelin Hall, Saint Joseph's University's Collegiate Gothic main building on City Avenue (F. Ferdinand Durang, "
           "1925-27), with the Lonergan wing (1932-33) along City Avenue: Wissahickon schist with limestone trim under steep "
           "slate gables, around a quadrangle open on one side, and the 150 ft bell tower ('the soaring 150-foot-high Barbelin "
           "Tower,' Croce) at the south corner. The ranges are traced on the LiDAR; the tower's stages are scaled from the "
           "c. 1927 Wallace photo and checked against the LiDAR."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 7114 ('Barbelin/Lonergan Hall'), about 110 x 58 m along its axes, Barbelin and the Lonergan wing together.",
               "replaces": {"li_footprint_ids": [7114], "osm_ways": [599873818]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 7114 (the site falls toward the athletic field, so grade at the tower is likely lower)"),
  "belfry_base_m": est(round(ft(77), 3), "m", "The belfry stage's sloped sill about 77 ft up; " + WSCALE + "."),
  "deck_m": lidar(33.2, "m above ground", slug, "the tower's roof deck inside the parapet, the LiDAR's flat cells at the tower top"),
  "parapet_top_m": est(round(ft(122), 3), "m", "Top of the crenellated parapet about 122 ft; " + WSCALE + ". The LiDAR's tower-top cells run 35-40 m."),
  "height_total_m": feet(150, 0, CROCE, CROCE_N + ": 'the soaring 150-foot-high Barbelin Tower' (p. 1; '150' high tower,' p. 6). "
                     "Wikipedia's 165 ft is unsourced. The LiDAR's maximum is 42.6 m, but 0.5 m cells undersample thin pinnacle tips, "
                     "so the pinnacles take SJU's figure and the tower body the LiDAR's."),
 },
 "colors": {
  "schist": {"rgb": [126, 120, 108], "estimate": True, "method": "report",
             "reason": "Random-coursed Wissahickon schist, mixed gray and gray-brown (Hawk 2025, research notes); no license-OK color photo is on file, so this is our pick."},
  "limestone": {"rgb": [206, 196, 170], "estimate": True, "method": "report", "reason": "Buff limestone trim, quoins, copings and the belfry stage (research notes); our pick."},
  "slate": {"rgb": [84, 88, 96], "estimate": True, "method": "report",
            "reason": "Gray slate roofs (Hawk 2025: a new slate roof in 2025, color not published); our pick."},
  "window": {"rgb": [44, 44, 50], "estimate": True, "method": "report", "reason": "Dark leaded windows and belfry openings; our pick."},
  "roof": aerial_color(m, "li", 7114, "The roofs seen from above (slate, copings and flat decks)"),
 },
 "kit_params": {"parts": parts,
                "windows": "detail paint (kit_params.parts facade): three floors of mullioned windows over a limestone water table; two pointed belfry openings per tower face; painted dormers on the slate gables"},
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, ODBL,
             "Sources: " + CROCE_N + " (" + CROCE + "); The Hawk, Sept. 24, 2025 (" + HAWK25 + ")",
             "Geometry reference: Philip B. Wallace, 'Saint Joseph's building,' Temple University Libraries Urban Archives, public domain (" + WALLACE + ")"],
 "review": {"open_questions": [
  "No license-OK reference photo is on file. Candidates for Stephen's pick: the public-domain Wallace photo (" + WALLACE + ", c. 1927, before the Lonergan wing) and Finnessey.JPG (CC BY 3.0, " + FINN + ", the camera-facing side); colors are our picks until one is chosen.",
  "No written plan sizes or eave and ridge heights; the ranges are LiDAR tracings and the tower stages photo-scaled estimates.",
  "Tower height: SJU's 150 ft (used for the pinnacle tips) against Wikipedia's unsourced 165 ft; the tower body stops at the LiDAR's parapet, about 37 m.",
  "The crenellated minor tower over the City Avenue entrance, the fire tower and the chimneys aren't drawn (no sizes; the minor tower faces away).",
  "The tower's buttresses, merlons and pinnacle sizes are drawn from the Wallace photo at the 1 m drawing rule, not measured.",
  "Window counts and bay spacing on the quadrangle side and the Lonergan end aren't documented; the pattern is our estimate."]},
}
write(d)
