"""Builds config/landmarks/franklin_institute.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". The Franklin Institute (John T. Windrim, 1934):
the original L of limestone wings with pedimented porticos east (Logan
Square) and north (the Parkway), and the taller hall block over the
Benjamin Franklin National Memorial; the 1990 Mandell Center and the 2014
Karabots Pavilion fill out the block on the west and south, the sides the
map's camera sees.

Usage: uv run python scripts/dossiers/franklin_institute.py
"""
from dossier_lib import *

slug = "franklin_institute"
m = measure(slug)
FI = "https://fi.edu/exhibit/benjamin-franklin-memorial"
ART = "https://www.associationforpublicart.org/artwork/shimmer-wall/"
BDC = "https://www.bdcnetwork.com/franklin-institute-philadelphia-selects-skanska-construct-new-pavilion"
PH = ("Scaled from a CC BY 3.0 photo (https://commons.wikimedia.org/wiki/File:Philly042107-010-FranklinInstitute.jpg) against a "
      "person on the steps and cross-checked against the 82 ft hall; about +-20%")
P3 = "https://commons.wikimedia.org/wiki/File:The_Benjamin_Franklin_Memorial_and_Franklin_Institute,_Philadelphia,_Pa_(61769).jpg"
li = outline(m, "li", 99017)
h = li["heights"]
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
COL, D = ft(50), ft(5, 6)
CORNICE, BAL, HALL_PEAK = ft(72), ft(83), ft(105)
HALL = ft(82)
# The east-west axis of the outline (the hall block sits behind the east portico)
ew = u if abs(u[0]) >= abs(u[1]) else (-u[1], u[0])
east = ew if ew[0] > 0 else (-ew[0], -ew[1])
east_len = L if ew == u else W
east_deg = bearing_of(east)
hall_shift = east_len / 2 - 8.0 - HALL / 2 - 4.0  # from the center toward the east front: the portico's depth and the front wing
# rect_in shifts along +u (or +v); the east front may lie the other way
# (a slip here put the hall block on the west side until Nov. 28)
hall_shift *= 1.0 if east == ew else -1.0

d = {
 "slug": slug, "name": "The Franklin Institute", "wikidata": "Q339484", "kit": "colonnade_portico",
 "about": ("The science museum on Logan Square (John T. Windrim, 1934). Only its north and east wings were built: buff "
           "Indiana limestone over a pink granite base, two window tiers between giant pilasters, a dentilled cornice and a "
           "balustrade, with six-column pedimented porticos east (Logan Square) and north (the Parkway), and a taller hall "
           "block with its own pediment over the rotunda of the Benjamin Franklin National Memorial (82 ft in length, width "
           "and height, the museum). The west and south sides, the ones the map's camera sees, are the 1990 Mandell Center "
           "and the 2014 Karabots Pavilion with Ned Kahn's Shimmer Wall; they are drawn as plain limestone walls. Heights are "
           "photo-scaled estimates checked on the LiDAR."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 99017 (201 N 21ST ST), about 118 x 123 m: the 1934 wings and both additions.",
               "replaces": {"li_footprint_ids": [99017], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 99017"),
  "roof_m": lidar(h["p50_m"], "m above ground", slug, "median surface height inside L&I 99017 (the wings' roofs)"),
  "hall_peak_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside L&I 99017: the hall block's ridge (photo scaling: about 105 ft, 32 m)"),
  "hall_m": feet(82, 0, FI, "The Franklin Institute: the Memorial rotunda 'measures 82 feet in length, width, and height'."),
  "column_height_m": est(round(COL, 3), "m", "About 50 ft; " + PH + "."),
  "column_diameter_m": est(round(D, 3), "m", "About 5 ft 6 in; " + PH + "."),
  "column_count": src(6, "columns per portico", P3, "Six freestanding Corinthian columns east and north (photos; research notes)."),
  "main_height_m": est(round(CORNICE, 3), "m", "The wings' cornice about 72 ft; " + PH + "."),
  "balustrade_m": est(round(BAL, 3), "m", "The balustrade's top about 83 ft; " + PH + "."),
 },
 "colors": {
  "limestone": {"rgb": [214, 204, 180], "estimate": True, "method": "report",
                "reason": "Buff Indiana limestone (research notes); the only whole-building reference is a colorized postcard (" + P3 + "), unfit for sampling, so this buff is our pick."},
  "granite": {"rgb": [176, 150, 138], "estimate": True, "method": "report", "reason": "The pinkish rusticated granite base (research notes); our pick, for the same reason."},
  "shade": {"rgb": [156, 148, 130], "estimate": True, "method": "report", "reason": "The limestone in shade, for shadow lines (a drawing cue, our pick)."},
  "roof": aerial_color(m, "li", 99017, "The roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "main_height_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.8, "m", "The dentilled cornice's projection; drawn as a slab for its shadow line."),
                "thick_m": est(1.2, "m", "Drawn thickness."), "color": "limestone"},
    "parapet": {"height_m": est(round(BAL - CORNICE, 3), "m", "The balustrade, cornice to top; " + PH + "."), "color": "limestone"},
    # The camera sees the additions' walls. Left blank, they drew with an
    # invented window grid (Nov. 27). The Karabots Pavilion's galleries are
    # windowless and clad in the original's limestone (APA, BDC), so the
    # walls get stone coursing lines and a base instead of windows
    "facade": {"bay_m": est(30.0, "m", "No window bays: the additions' galleries are windowless (" + ART + ")."),
               "window_color": "shade", "rows": [],
               "bands": [{"t0_m": est(0.0, "m", "A darker base course, as the original's granite base (research notes); the additions' base isn't documented."),
                          "t1_m": est(1.2, "m", "About 4 ft; a drawing cue."), "color": "granite"},
                         *[{"t0_m": est(round(z, 3), "m", "A coursing line on the limestone cladding (" + BDC + "), about every 4.5 m (a drawing cue, not a measured joint)."),
                            "t1_m": est(round(z + 0.6, 3), "m", "About 0.6 m, the thinnest line kept in the pilot drawings (a drawing cue)."), "color": "shade"}
                           for z in (4.5, 9.0, 13.5, 18.0)]],
               "min_len_m": est(10.0, "m", "Every wall the camera sees.")}},
   {"type": "block", "outline": est(rect_in(ring, HALL + 6.0, HALL + 6.0, along=hall_shift if ew == u else 0.0,
                                           across=0.0 if ew == u else hall_shift), "lon, lat",
                                     "The hall block over the 82 ft rotunda (with its walls), centered on the east front's axis just behind the east portico and its front wing; its exact position isn't published."),
    "eave_m": est(round(HALL_PEAK - 4.0, 3), "m", "The hall block's cornice, about 4 m under its ridge; " + PH + "."),
    "wall_color": "limestone",
    "roof": {"form": "gable", "ridge_m": "hall_peak_m", "axis": "long", "color": "roof", "gable_color": "limestone"}},
   *[{"type": "portico", "block": src(0, "index", P3, "The main outline above."),
      "face_deg": est(round(deg, 1), "degrees", "The " + name + " portico (" + face + "); placed on the outline's edge facing that way."),
      "width_m": est(round(5 * ft(14) + D, 3), "m", "Six columns at about 14 ft spacing; " + PH + "."),
      "depth_m": est(4.0, "m", "Portico depth, about two column diameters plus the steps' landing; " + PH + "."),
      "columns": "column_count", "column_d_m": "column_diameter_m",
      "z0_m": est(4.0, "m", "The granite base's top, up the steps; " + PH + "."),
      "column_top_m": est(round(4.0 + COL, 3), "m", "The base plus the columns."),
      "entablature_m": est(round(CORNICE - 4.0 - COL, 3), "m", "Column tops to the cornice."),
      "pediment_slope": est(0.27, "rise per run", "Read off the photos (" + PH + ")."),
      "color": "limestone", "roof_color": "roof", "tympanum_color": "limestone"}
     for deg, name, face in ((east_deg, "east", "Logan Square, 20th Street"), ((east_deg - 90) % 360, "north", "the Parkway"))],
  ],
  "windows": "none: the camera sees the 1990 and 2014 additions; the Karabots Pavilion's galleries are windowless (APA), so their walls get coursing lines and a base (kit_params.parts facade bands)",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo (shape only): Tichnor Bros. postcard, public domain, " + P3],
 "review": {"open_questions": ["No published dimensions or heights for the building; all are photo-scaled estimates.",
                               "The additions' heights and the Mandell Center's walls (reportedly rounded tan brick on 21st St, unconfirmed); the Shimmer Wall (about 3,000 sq ft of aluminum on the south wall near 20th and Race, " + ART + ") isn't drawn: no dimensions or position were found.",
                               "No license-OK photo of the west or south faces was found (research Nov. 28)."]},
}
write(d)
