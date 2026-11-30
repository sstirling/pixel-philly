"""Builds config/landmarks/fisher_fine_arts_library.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". The Fisher Fine Arts Library (Furness,
Evans & Co., 1888-91), Penn's first library on College Green: red brick,
terra cotta and red sandstone, a 95 ft battlemented stair tower on the west
front, a reading-room block under a tile hipped roof with a cross gable,
the apse-ended reading room at the north under a conical tile roof over a
rusticated drum, the glass-roofed stack wing at the south, and later
additions: the Duhring stack wing (1915) across the south end, the 1931
reading room (now the Arthur Ross Gallery) on the west and the Lea Library
(1905) on the east.

The NHL nomination and the 1918 Nitzsche guide give the main block's 140 x
80 ft, the tower's 95 ft and the apse's 38.7 ft radius; no source gives
eave or ridge heights, so the blocks are rectangles traced on the LiDAR in
the footprint's own axes, with heights from their profiles (dossier_lib
lidar_wing). Research notes: research_batch3_college_fisher.md.

Axes: s runs along the footprint's long axis toward a bearing of about 5.5
degrees (north, toward the apse); t toward about 275.5 degrees (west,
College Green). The camera sees the -s (south) and +t (west) faces.

Usage: uv run python scripts/dossiers/fisher_fine_arts_library.py
"""
from dossier_lib import *

slug = "fisher_fine_arts_library"
m = measure(slug)
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/72001154_text"
NHL_N = "NHL nomination, 'Furness Library/School of Fine Arts, University of Pennsylvania' (Carolyn Pitts, NPS; NHL 1985)"
NRHP72 = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/72001154.pdf"
NITZ = "https://archive.org/download/universityofpenn01nitz/universityofpenn01nitz_djvu.txt"
NITZ_N = "George E. Nitzsche, 'University of Pennsylvania: its history, traditions, buildings and memorials' (1918, public domain)"
DIST = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/78002457.pdf"
HABS = "https://www.loc.gov/item/pa0675/?fo=json"
PLAN = "https://commons.wikimedia.org/wiki/File:Proceedings_at_the_Opening_of_the_University_of_Pennsylvania_Library_1891.jpg"
P0 = "https://commons.wikimedia.org/wiki/File:Furness_Lib_from_N_UPenn.JPG"
P1 = "https://commons.wikimedia.org/wiki/File:FisherLibrary.JPG"
P2 = "https://commons.wikimedia.org/wiki/File:Library,_University_of_Pennsylvania_ca.1904_LOC4a11779v.jpg"
DAD = "https://commons.wikimedia.org/wiki/File:Fisher_Fine_Arts_Library_-_IMG_6602.JPG"

li = outline(m, "li", 318426)
# lidar_axes_grid takes the ground ring of the outline at the index point;
# the index point lies 5.3 m outside this footprint, so mark it as that one
m0 = dict(m, outlines=[dict(o, distance_m=0.0) if o is li else dict(o, distance_m=max(o["distance_m"], 0.01)) for o in m["outlines"]])
ring = li["ring"]
G = lidar_axes_grid(m0, ring)
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in L&I footprint 318426's own axes "
        "(scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")
HREC = ("Measured: the {} of the {}'s median height profile across it, above the footprint's ground ring "
        "(scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m from the edges){}.")


def rect(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def traced(s0, s1, t0, t1, why=""):
    return est(rect(s0, s1, t0, t1), "lon, lat", WREC.format(s0, s1, t0, t1) + why)


def h_rec(value, what, name, note=""):
    return src(value, "m above ground", PASDA, HREC.format(what, name, note))


(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
v = (-u[1], u[0])
ll = lambda s, t: to_ll((cx + u[0] * s + v[0] * t, cy + u[1] * s + v[1] * t))

MAIN = (-10, 18, -11, 12)
main = lidar_wing(G, -10, 18, -10, 10, "s")   # heights from inside the block, clear of the Lea Library and the gallery
duhring = lidar_wing(G, -34, -24, -16, 15, "t")
stack = lidar_wing(G, -23.2, -11.8, -16, 11, "t")   # inside the walls; the shed roofs saw-tooth 14.2-15.3 m
gallery = lidar_wing(G, -22, -5, 12, 20.5, "s")
lea = lidar_wing(G, -10, 22, -21, -11.5, "s")
APSE_C = (18.0, -4.0)   # the half-round's center on the main block's north wall, from the LiDAR's apse profile

BRICK_FACADE = lambda z: {
 "bay_m": est(5.33, "m", "The 140 ft front's 8 bays (NHL: 'approximately 140 feet along an 8 bay front'), 17.5 ft each."), "window_color": "window",
 "rows": [{"t0_m": est(2.5, "m", "Round-arched lower windows over the rusticated base (HABS PA-1644 photos, research notes); our estimate."),
           "t1_m": est(6.0, "m", "As the row's first value."), "shape": "arch", "width_m": est(1.8, "m", "As the row's first value.")},
          {"t0_m": est(round(max(z - 7.0, 8.0), 2), "m", "Upper round-arched windows of the reading rooms (research notes); our estimate."),
           "t1_m": est(round(max(z - 2.0, 11.0), 2), "m", "As the row's first value."), "shape": "arch", "width_m": est(2.0, "m", "As the row's first value.")}],
 "bands": [{"t0_m": est(0.0, "m", "The rusticated red sandstone base (NHL: 'heavily rusticated stone')."),
            "t1_m": est(2.0, "m", "Base about 6.5 ft; our estimate."), "color": "sandstone"},
           {"t0_m": est(round(z - 1.0, 2), "m", "The terra-cotta cornice band under the eaves (research notes), a 1 m line."),
            "t1_m": est(round(z, 2), "m", "The wall's top."), "color": "terracotta"}],
 "min_len_m": est(8.0, "m", "Walls the camera sees, 8 m or longer.")}

parts = [
 {"type": "block", "outline": traced(*MAIN, " The reading-room block ('140 feet ... by 80 feet,' NHL) without the apse, tower and additions."),
  "eave_m": h_rec(main["lo_edge"], "east edge", "reading-room block"), "wall_color": "brick", "facade": BRICK_FACADE(main["lo_edge"]),
  "roof": {"form": "hip_rect", "color": "tile", "ridge_m": h_rec(main["ridge"], "top", "reading-room block"),
           "paint": {"dormer": {"w_m": est(1.6, "m", "Terra-cotta gabled dormers with arched windows in the tile roof (HABS PA-1644-5); our estimate."),
                                "h_m": est(2.2, "m", "Up the slope; our estimate."),
                                "pitch_m": est(5.33, "m", "One dormer per bay, as the 8-bay front; our estimate."),
                                "shape": "arch", "color": "terracotta", "opening_color": "window"}}}},
 {"type": "roof", "outline": traced(-3, 7, -11, 12, " The cross gable over the block's middle, facing the west front (NHL: 'a tile hipped roof with cross gable')."),
  "eave_m": h_rec(main["lo_edge"], "east edge", "reading-room block"),
  "roof": {"form": "gable", "axis": "long", "color": "tile", "gable_color": "terracotta",
           "ridge_m": h_rec(main["ridge"], "top", "reading-room block")}},
 {"type": "block", "outline": traced(1.3, 13.6, 2.6, 14.6, " The tower: the LiDAR's cells above 28.5 m (research notes' plan estimate: about 32-34 ft square)."),
  "eave_m": "height_total_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
  "facade": {"bay_m": est(6.0, "m", "The tower front's giant round arch with two tall windows under a rose window (HABS PA-1644-4), drawn as one pair per face."),
             "window_color": "window",
             "rows": [{"t0_m": est(9.0, "m", "The tower's tall paired round-headed windows (HABS PA-1644-1); our estimate."),
                       "t1_m": est(16.0, "m", "As the row's first value."), "shape": "arch", "width_m": est(2.0, "m", "As the row's first value.")},
                      {"t0_m": est(23.0, "m", "The band of small arched windows under the battlement (HABS PA-1644-1); our estimate."),
                       "t1_m": est(25.0, "m", "As the row's first value."), "shape": "arch", "width_m": est(1.0, "m", "The 1 m rule.")}],
             "bands": [{"t0_m": est(0.0, "m", "The rusticated base."), "t1_m": est(2.0, "m", "As the block's."), "color": "sandstone"}],
             "min_len_m": est(8.0, "m", "The tower's faces.")}},
 {"type": "cone", "center": est(ll(*APSE_C), "lon, lat", "The apse's lower drum, centered on the half-round traced on the LiDAR."),
  "z0_m": est(0.0, "m", "From the ground."), "base_d_m": est(26.0, "m", "The rusticated lower drum with its copper-edged ledge, wider than the upper drum (2010 and 2023 photos, research notes); traced on the LiDAR, about 13 m out from the center."),
  "top_d_m": est(26.0, "m", "A drum, straight-sided."), "top_m": lidar(8.7, "m above ground", slug, "the apse's lower ledge, the median at the half-round's edge in a profile across L&I 318426"),
  "color": "sandstone"},
 {"type": "cone", "center": est(ll(*APSE_C), "lon, lat", "As the lower drum."), "z0_m": est(0.0, "m", "From the ground (inside the lower drum)."),
  "base_d_m": "apse_d_m", "top_d_m": "apse_d_m", "top_m": "apse_eave_m", "color": "brick"},
 {"type": "cone", "center": est(ll(*APSE_C), "lon, lat", "As the lower drum."), "z0_m": "apse_eave_m", "base_d_m": "apse_d_m",
  "top_d_m": est(1.0, "m", "The roof's top below the finial."), "top_m": "apse_top_m", "color": "tile"},
 {"type": "block", "outline": traced(-34.3, -23.7, -17, 16, " The Duhring stack wing (1915), 'across the entire south end of the old Library stack room' (Nitzsche 1918)."),
  "eave_m": h_rec(duhring["eave"], "mean of the two long edges", "Duhring wing"),
  "wall_color": "terracotta", "roof": {"form": "flat", "color": "roof"}, "facade": BRICK_FACADE(17.0)},
 {"type": "block", "outline": traced(-23.7, -10, -16, 11, " The original stack wing ('32 by 110 feet,' Nitzsche 1918), its west side behind the 1931 gallery."),
  "eave_m": h_rec(stack["eave"], "mean of the two long edges", "stack wing", "; its glass shed roofs saw-tooth between 14.2 and 15.3 m, drawn flat"), "wall_color": "brick",
  "roof": {"form": "flat", "color": "glass"}},
 {"type": "block", "outline": traced(-22, -5, 12, 20.5, " The 1931 reading room, now the Arthur Ross Gallery, on College Green (research notes)."),
  "eave_m": h_rec(round((gallery["hi_edge"] + gallery["lo_edge"]) / 2 if gallery["lo_edge"] < 15 else gallery["hi_edge"], 2), "edges", "1931 gallery"),
  "wall_color": "sandstone", "roof": {"form": "flat", "color": "roof"},
  "facade": {"bay_m": est(4.5, "m", "The Gothic room's tall windows (research notes: 'a perpendicular gothic room'); our estimate."),
             "window_color": "window", "rows": [{"t0_m": est(3.0, "m", "Tall pointed windows; our estimate."), "t1_m": est(8.5, "m", "As the row's first value."),
                                                 "shape": "arch", "width_m": est(1.8, "m", "As the row's first value.")}],
             "min_len_m": est(8.0, "m", "Walls the camera sees.")}},
 {"type": "block", "outline": traced(-10, 22, -21, -11.5, " The Lea Library (1905), the 'two-story addition to the building's east side' (Wikipedia, research notes)."),
  "eave_m": h_rec(round(lea["eave"], 2), "mean of the two long edges", "Lea Library"), "wall_color": "brick", "roof": {"form": "flat", "color": "roof"}},
]

d = {
 "slug": slug, "name": "Fisher Fine Arts Library", "wikidata": "Q5454798", "kit": "steeple_block",
 "about": ("The Furness Library (Furness, Evans & Co., 1888-91), now the Fisher Fine Arts Library, on College Green: 'a large red "
           "brick, brownstone and terra cotta building' (NRHP 1972) with a 95 ft five-story battlemented tower on the west front, the "
           "reading-room block under 'a tile hipped roof with cross gable,' the apse-ended north reading room under a 'tiled conical "
           "roof' and the stacks under glass (NHL). The Duhring wing (1915), the 1931 gallery and the Lea Library (1905) fill out "
           "the footprint. Blocks traced on the LiDAR; heights from their profiles where no source gives them."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 318426, about 68 x 47 m along its axes: the library with the Duhring wing, the 1931 gallery and the Lea Library.",
               "replaces": {"li_footprint_ids": [318426], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 318426"),
  "main_length_m": feet(140, 0, NHL, NHL_N + ": 'approximately 140 feet along an 8 bay front by 80 feet'."),
  "main_width_m": feet(80, 0, NHL, NHL_N + ", as main_length_m; Nitzsche 1918: '140 by 80 feet'."),
  "height_total_m": feet(95, 0, NHL, NHL_N + ": 'the full height of the 95 foot tower'; Nitzsche 1918: 'a tower 95 feet high' (no datum stated). "
                     "The LiDAR's tower cells run 29.0-29.4 m, its edge 30.7 m (the battlements)."),
  "apse_d_m": feet(77, 4.8, NHL, NHL_N + ", boundary description: 'an apse 38.7 feet in radius' (38.7 ft x 2 = 77.4 ft); the 1891 plan scales to 36-39 ft (research notes)."),
  "apse_eave_m": lidar(19.7, "m above ground", slug, "the apse roof's eave, where its profile across L&I 318426 meets the drum (19.7-20.0 m)"),
  "apse_top_m": lidar(24.8, "m above ground", slug, "the conical roof's top in the same profile"),
 },
 "colors": {
  "brick": photo_color(slug, "0_wikimedia_commons.jpg", (1290, 480, 1330, 640), P0, "The tower's red brick between its windows"),
  "terracotta": photo_color(slug, "0_wikimedia_commons.jpg", (950, 625, 1075, 700), P0, "The apse's upper walls and terra cotta"),
  "sandstone": photo_color(slug, "0_wikimedia_commons.jpg", (1125, 1075, 1400, 1200), P0, "The apse's rusticated red sandstone drum"),
  "tile": photo_color(slug, "1_wikimedia_commons.jpg", (1000, 490, 1150, 560), P1, "The red-orange tile roof over the front gable, in sun"),
  "glass": {"rgb": [120, 140, 150], "estimate": True, "method": "report", "reason": "The stacks' 'glass gable, shed roofs' (NHL); the glazing's color isn't documented, our pick."},
  "window": {"rgb": [46, 40, 40], "estimate": True, "method": "report", "reason": "Dark window openings; our pick."},
  "roof": aerial_color(m, "li", 318426, "The roofs seen from above (tile, glass, metal and the additions)"),
 },
 "kit_params": {"parts": parts,
                "windows": "detail paint (kit_params.parts facade): round-arched windows over a rusticated sandstone base, a terra-cotta cornice band, dormers on the tile roof, the tower's paired windows and arcade band"},
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Sources: " + NHL_N + " (" + NHL + "); NRHP nomination 72001154 (" + NRHP72 + "); " + NITZ_N + " (" + NITZ + "); HABS PA-1644 photos (" + HABS + ")",
             "Reference photos: Smallbones / Wikimedia Commons, CC0, " + P0 + "; MatthewMarcucci / Wikimedia Commons, public domain, " + P1],
 "review": {"open_questions": [
  "No source gives eave or ridge heights or roof pitches; the blocks are LiDAR tracings, and the roofs simplified to a hip with one cross gable.",
  "The tower's corbeled battlements (to about 30.7 m in the LiDAR) aren't drawn: a block's parapet is drawn as a zero-depth slab, which the box builder drops (a toolkit gap); the tower stops at the published 95 ft.",
  "The entrance porch (a stone porch with a round arch and carved gable on the west front) and the great chimney aren't drawn: no sizes.",
  "The Duhring wing's and the 1931 gallery's heights are LiDAR medians; their facades are our estimates.",
  "Reference photos on file show the north (apse) and west fronts; the public-domain Daderot 2010 west front (" + DAD + ") and the 1904 view (" + P2 + ") are alternates."]},
}
write(d)
