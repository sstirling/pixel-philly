"""Builds config/landmarks/academy_natural_sciences.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". The Academy of Natural Sciences of Drexel
University at 19th and Race: the 1875-76 Race Street range (refaced in the
Georgian manner about 1909), the 1892 wings along 19th Street, the 1908
lecture hall and library block at 19th and Cherry under a pitched roof, a
taller later block on the west and a one-story infill in the old light
court. From the southwest the camera sees the Cherry Street (south) and
west faces; the main fronts face 19th Street and Race Street.

No HABS, NRHP or Philadelphia Register record exists (research notes,
research_batch2_academy_pafa.md). Heights are the 2022 LiDAR's above one
ground ring; the volumes' plans are the research's LiDAR regions in the
building's axes.

Usage: uv run python scripts/dossiers/academy_natural_sciences.py
"""
from shapely.geometry import Polygon

from dossier_lib import *

slug = "academy_natural_sciences"
m = measure(slug)
SANBORN = ("https://commons.wikimedia.org/wiki/File:Sanborn_Fire_Insurance_Map_from_Philadelphia,_Philadelphia_County,"
           "_Pennsylvania,_1916,_Volume_2,_Plate_0104.jpg")
SANBORN_N = "Sanborn Fire Insurance Map, Philadelphia, 1916, vol. 2, plate 104 (public domain)"
OS = "https://www.oandsassociates.com/projects/drexel-university-academy-of-natural-sciences"
PAB = "https://www.philadelphiabuildings.org/pab/app/pj_display_citations_holdings.cfm/3303"
P0 = ("https://commons.wikimedia.org/wiki/File:Academy_of_Natural_Sciences_of_Drexel_University_-_Entrance_"
      "(53574398338).jpg")
LID = ("LiDAR region in building axes (PASDA 7154, 2022; research notes research_batch2_academy_pafa.md, checked with a "
       "profile across L&I 489100 on data/processed/south_lidar_lidar_grid.npz)")
li = outline(m, "li", 489100)
h = li["heights"]
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
# The research's coordinates: x meters east of the west wall, y meters south
# of the Race Street wall. rect_in shifts along u (north here when u points
# north) and across perp(u) (west then).
north = 1.0 if bearing_of(u) < 90 or bearing_of(u) > 270 else -1.0
west = 1.0 if 180 < bearing_of((-u[1], u[0])) < 360 else -1.0


def region(x0, x1, y0, y1):
    """A rectangle from the research's x (east of the west wall) and y (south
    of the Race wall) ranges, in lon/lat."""
    return rect_in(ring, y1 - y0, x1 - x0, axis="long",
                   along=north * (L / 2 - (y0 + y1) / 2), across=west * (W / 2 - (x0 + x1) / 2))


WEST_BLOCK = region(0, 20, 24, 72)
WEST_PEAK = region(0, 8, 28, 35)
COURT = region(20, 38, 26, 38)
CHERRY = region(24, 62, 72, 91)
base = Polygon([to_m(p) for p in ring])
for r in (WEST_BLOCK, COURT, CHERRY):
    base = base.difference(Polygon([to_m(p) for p in r]))
base = base.buffer(-0.2).buffer(0.2)
base = max(getattr(base, "geoms", [base]), key=lambda g: g.area)
base_ll = [to_ll(p) for p in list(base.exterior.coords)[:-1]]
base_ll.append(base_ll[0])
FACADE_NOTE = ("the Race Street front's pattern (round-arched ground-floor windows under a two-story grid of tall windows, "
               "light trim; Commons photo by ajay_suresh, CC BY 2.0), borrowed: the Cherry Street wall isn't documented")

d = {
 "slug": slug, "name": "Academy of Natural Sciences of Drexel University", "wikidata": "Q2822400", "kit": "block_detail",
 "about": ("The Academy's building at the southwest corner of 19th and Race (Sanborn 1916; the 1909 history): the 1875-76 "
           "Main Building along Race (James H. Windrim), refaced in the Georgian manner about 1909; the 1892 wings along "
           "19th Street; the 1908 lecture hall and library at 19th and Cherry (Wilson, Harris & Richards, PAB), under a "
           "pitched tile roof; a taller block of unknown date on the west; and a one-story infill in the old light court. "
           "Red brick with light terra cotta trim over a granite band (O&S). Heights from the 2022 LiDAR."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 489100 (1900 RACE ST, 'Academy of Natural Sciences'), about 93 x 62 m; OSM way 336855435 is the same building. The research notes cite objectid 491961 for the same outline in another vintage.",
               "replaces": {"li_footprint_ids": [489100], "osm_ways": [336855435]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 489100"),
  "base_m": est(20.2, "m", "The Race Street range (20.0 m median) and the 19th Street wings (20.2 m), near flat; " + LID + ". Sanborn gives 60-65 ft (18.3-19.8 m) to the walls."),
  "west_block_m": est(27.8, "m", "The tall west block, about 20 by 48 m, 27.8 m median; " + LID + ". Its date and architect weren't found."),
  "west_peak_m": est(32.7, "m", "Its highest part, about 8 by 7 m at its northwest end, 32.7 m; " + LID + "."),
  "court_m": est(8.9, "m", "The one-story infill in the old light court, 8.9 m median; " + LID + "."),
  "cherry_eave_m": est(22.0, "m", "The 1908 Cherry Street block's eaves, about 22 m; " + LID + ". Sanborn: '70'' (21.3 m) to the wall top."),
  "height_total_m": est(24.9, "m", "The Cherry Street block's ridge, 24.9 m median (25.8 m max), running east-west; " + LID + ". The city footprint's max_hgt (34.1 m) is set by the west block and stray returns."),
  "bay_m": est(4.5, "m", "Window axes about 4.5 m apart, scaled from the Race Street photo (" + P0 + ") against its ground-floor arched window; borrowed for the Cherry Street wall."),
 },
 "colors": {
  "brick": photo_color(slug, "0_wikimedia_commons.jpg", (180, 100, 280, 200), P0, "Red brick beside the entrance bay on Race Street"),
  "trim": photo_color(slug, "0_wikimedia_commons.jpg", (60, 20, 140, 240), P0, "The light stone or terra cotta quoins"),
  "granite": {"rgb": [168, 164, 156], "estimate": True, "method": "report", "reason": "The granite band at the base ('ornate terra cotta above a granite band', O&S); not sampled, our pick of a light gray."},
  "window": {"rgb": [52, 56, 62], "estimate": True, "method": "report", "reason": "Dark window glass; our pick."},
  "roof_tile": {"rgb": [120, 84, 70], "estimate": True, "method": "report", "reason": "The 1908 block's 'tile roof' (Sanborn 1916); today's roofing isn't documented (research notes), so a muted red-brown tile is our pick."},
  "roof": aerial_color(m, "li", 489100, "The flat roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(base_ll, "lon, lat", "The L&I outline less the west block, the court infill and the Cherry Street block: the Race Street range and the 19th Street wings."),
    "eave_m": "base_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.6, "m", "The cornice with balustraded parapet on the refaced fronts (photos); drawn as a slab."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "trim"}},
   {"type": "block", "outline": est(WEST_BLOCK, "lon, lat", "The tall west block: x 0-20 m east of the west wall, y 24-72 m south of the Race wall (research notes, LiDAR)."),
    "eave_m": "west_block_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(30.0, "m", "No windows: the west block's walls aren't documented (O&S describes the lightwell walls as mostly plain brick)."),
               "window_color": "window", "rows": [],
               "bands": [{"t0_m": est(0.0, "m", "The granite band at the base (O&S), carried round."), "t1_m": est(1.5, "m", "About 1.5 m, a drawing cue."), "color": "granite"},
                         {"t0_m": est(26.8, "m", "A terra cotta cornice under the roof, as O&S describes on the lightwell walls; position a drawing cue."), "t1_m": "west_block_m", "color": "trim"}],
               "min_len_m": est(10.0, "m", "The west and south walls.")}},
   {"type": "block", "outline": est(WEST_PEAK, "lon, lat", "The west block's highest part: x 0-8, y 28-35 (research notes, LiDAR)."),
    "eave_m": "west_peak_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": est(COURT, "lon, lat", "The court infill: x 20-38, y 26-38 (research notes, LiDAR)."),
    "eave_m": "court_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": est(CHERRY, "lon, lat", "The 1908 lecture hall and library block: x 24-62, y 72-91 (research notes, LiDAR); the southwest notch west of it isn't in the footprint."),
    "eave_m": "cherry_eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "height_total_m", "axis": "long", "color": "roof_tile", "gable_color": "brick"},
    "cornice": {"depth_m": est(0.6, "m", "A cornice at the eaves, as on the refaced fronts (photos); drawn as a slab."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "trim"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [{"t0_m": est(2.0, "m", "Round-arched ground-floor windows; " + FACADE_NOTE + "."), "t1_m": est(5.8, "m", "Same photo scaling."), "shape": "arch",
                         "width_m": est(2.2, "m", "Same photo scaling.")},
                        {"t0_m": est(8.0, "m", "The lower row of the two-story grid of tall windows; " + FACADE_NOTE + "."), "t1_m": est(11.5, "m", "Same photo scaling."),
                         "width_m": est(1.8, "m", "Same photo scaling.")},
                        {"t0_m": est(13.5, "m", "The upper row of the grid; " + FACADE_NOTE + "."), "t1_m": est(17.0, "m", "Same photo scaling."),
                         "width_m": est(1.8, "m", "Same photo scaling.")},
                        {"t0_m": est(18.8, "m", "The fourth floor's smaller windows (Sanborn: offices on the fourth floor); " + FACADE_NOTE + "."), "t1_m": est(20.6, "m", "Same photo scaling."),
                         "width_m": est(1.5, "m", "Same photo scaling.")}],
               "bands": [{"t0_m": est(0.0, "m", "The granite band at the base (O&S)."), "t1_m": est(1.5, "m", "About 1.5 m, a drawing cue."), "color": "granite"},
                         {"t0_m": est(6.6, "m", "The stone belt course over the ground floor (Race Street photo)."), "t1_m": est(7.4, "m", "About 0.8 m, a drawing cue."), "color": "trim"}],
               "surround": {"width_m": est(0.3, "m", "Light terra cotta window surrounds (O&S; photo), a drawing cue."), "color": "trim"},
               "min_len_m": est(15.0, "m", "The Cherry Street wall.")}},
  ],
  "windows": "detail paint on the Cherry Street block, borrowed from the Race Street front's pattern; the west block gets a base band and cornice only",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Sanborn 1916: " + SANBORN, "Facade description: O&S Associates, " + OS,
             "Architects: Philadelphia Architects and Buildings, " + PAB,
             "Reference photo: ajay_suresh / Wikimedia Commons, CC BY 2.0, " + P0],
 "review": {"open_questions": ["The Cherry Street (south) and west facades: materials, bay counts and windows not found; the Cherry block borrows the Race front's pattern.",
                               "The tall west block's date, architect and materials.",
                               "Current roof materials (Sanborn's tile roofs; the LiDAR shows only the Cherry block pitched).",
                               "The research couldn't confirm the refacing's architect (Wilson, Harris & Richards per PAB; Wilson Brothers per the Inquirer)."]},
}
write(d)
