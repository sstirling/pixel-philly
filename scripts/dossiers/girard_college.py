"""Builds config/landmarks/girard_college.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". Founder's Hall, the Greek Revival temple at the
center of Girard College: a marble cella inside a peristyle of 34 Corinthian
columns (8 on each end, 11 on each flank) under one low gable roof.

Usage: uv run python scripts/dossiers/girard_college.py
"""
from dossier_lib import *

slug = "girard_college"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0731/data/pa0731data.pdf"
HABS_N = "HABS PA-1731, Girard College, Founder's Hall: data pages and measured drawings (Library of Congress, public domain)"
SHEET1 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0731/sheet/00001a.tif"
SHEET2 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0731/sheet/00002a.tif"
P0 = "https://www.loc.gov/resource/hhh.pa0731.color.572365c"
li = outline(m, "li", 234319)
h = li["heights"]
ring = li["ring"]

CELLA_L, CELLA_W = ft(169, 6), ft(114, 4)
FLOOR_L, FLOOR_W = ft(216, 6), ft(162, 0)
STEPS, COL, ENT = ft(6, 10), ft(66, 9), ft(16, 8)
EXT = (FLOOR_W - CELLA_W) / 2  # the roof and peristyle reach the portico floor's edge
ROOF = aerial_color(m, "li", 234319, "The roof seen from above (standing-seam metal since the 1880s, replaced 2005, HABS)")

d = {
 "slug": slug, "name": "Girard College, Founder's Hall", "wikidata": "Q3768575", "kit": "colonnade_portico",
 "about": ("Thomas U. Walter's Founder's Hall (1833-47): a three-story marble cella inside a full peristyle of 34 "
           "fluted Corinthian columns, 6 ft thick and 66 ft 9 in tall, on a stepped base, under one low gable roof "
           "running north-south. Sizes come from the HABS measured drawings and data pages; the roof's pitch from "
           "the 2022 LiDAR (about 13 degrees, as the HABS drawing). The college's other buildings stay as the map has them."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 234319 (2035 S COLLEGE AVE, Founder's Hall), about 73.1 x 51.4 m: the stepped base. Index point corrected to it Nov. 27 (data/landmarks/manifest.json coord_override).",
               "replaces": {"li_footprint_ids": [234319], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 234319"),
  "roof_peak_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside L&I 234319: the ridge. HABS: 'ninety-nine feet' from the base of the steps to the top of the pediment"),
  "cella_length_m": feet(169, 6, SHEET1, HABS_N + ", plan sheet 1 (the data pages' 114 x 216 ft cella is a slip)."),
  "cella_width_m": feet(114, 4, SHEET1, HABS_N + ", plan sheet 1."),
  "portico_floor_width_m": feet(162, 0, SHEET1, HABS_N + ", plan sheet 1: portico floor 162 ft 0 in x 216 ft 6 in."),
  "steps_m": feet(6, 10, SHEET2, HABS_N + ", column sheet 2: the steps."),
  "column_height_m": feet(66, 9, SHEET2, HABS_N + ", sheet 2: base to the top of the capital (shaft 55 ft, capital 8 ft, base about 3 ft 9 in)."),
  "column_diameter_m": feet(6, 0, SHEET2, HABS_N + "."),
  "entablature_m": feet(16, 8, SHEET2, HABS_N + ", with dentils; to 90 ft 3 in at the cornice."),
  "main_height_m": feet(90, 3, SHEET2, HABS_N + ": the top of the cornice above the base of the steps."),
  # roof_peak_m is above the LiDAR's ground ring, which sits about 3 m above
  # the steps' base; with the HABS cornice that drew a 2.5 m rise. The
  # LiDAR's own rise, edge to ridge, sets the pitch instead (Nov. 28)
  "roof_rise_m": est(5.6, "m", "LiDAR profile across the roof's short axis through its center (PASDA 7154, 0.5 m grid): the roof rises from about 24.5 m above the ground ring at its edges to 30.1 m at the ridge, a pitch of about 13 degrees, as the HABS drawing's 12-13 degrees; the profile is read off data/processed/south_lidar_lidar_grid.npz, not by 50_landmark_measure.py."),
  "ridge_m": est(round(ft(90, 3) + 5.6, 3), "m", "The HABS cornice (90 ft 3 in above the steps' base) plus the LiDAR's 5.6 m rise: about 108 ft, as the HABS drawing's pitch gives (its text's 99 ft doesn't fit its own drawings)."),
  "column_count": src(34, "columns", SHEET1, HABS_N + ": 8 on each end, 11 on each flank (plan sheet 1)."),
 },
 "colors": {
  "marble": {"rgb": [218, 214, 205], "estimate": True, "method": "report",
             "reason": "White Chester County marble (HABS data pages). The HABS color photo (" + P0 + ") has a strong orange cast (the cella reads 180,123,85), so this light warm white is our pick."},
  "marble_shade": {"rgb": [168, 164, 156], "estimate": True, "method": "report",
                   "reason": "The same marble in the peristyle's shade, for shadow lines; our pick (see marble)."},
  "window": {"rgb": [44, 44, 50], "estimate": True, "method": "report",
             "reason": "Dark casement windows in the cella's recessed groups (HABS photos); the color photo's cast rules out sampling."},
  "roof": ROOF,
  "roof_shade": {"rgb": [round(c * 0.75) for c in ROOF["rgb"]], "estimate": True, "method": "report",
                 "reason": "The roof's aerial color (roof) darkened by a quarter, for the ridge line (a drawing cue, our pick)."},
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(rect_in(ring, CELLA_L, CELLA_W), "lon, lat",
                                     "The HABS cella (169 ft 6 in by 114 ft 4 in) centered in the L&I outline's rectangle."),
    "z0_m": "steps_m", "eave_m": "main_height_m", "wall_color": "marble",
    "roof": {"form": "gable", "ridge_m": "ridge_m", "axis": "long", "color": "roof", "gable_color": "marble",
             "extend_m": est(round(EXT, 3), "m", "The roof covers the peristyle out to the portico floor's edge: (162 ft - 114 ft 4 in) / 2 (HABS plan)."),
             # Lines at the ridge and under the pediments' cornices help the
             # gable read (drawing cues, not measured features)
             "paint": {"ridge": {"w_m": est(1.0, "m", "A ridge line about 1 m wide, the smallest mark that survived the pilot drawings (a drawing cue)."),
                                 "color": "roof_shade"},
                       "rake": {"w_m": est(1.0, "m", "The shadow under the pediment's raking and horizontal cornices, about 1 m (HABS sheet 2 shows a cornice of about 3 ft; a drawing cue)."),
                                "color": "marble_shade"}}},
    "facade": {"bay_m": est(round(ft(8, 7), 3), "m", "Window bays about 8.6 ft apart in the flank's recessed groups, scaled from the HABS plan sheet 1 (" + SHEET1 + ")."),
               "window_color": "window",
               "rows": [{"t0_m": est(3.5, "m", "First-story casements, scaled from HABS photos 1-3 against the 66 ft 9 in columns."),
                         "t1_m": est(7.3, "m", "About 12-13 ft tall (the same photos)."), "width_m": est(round(ft(5, 6), 3), "m", "About 5 ft 6 in wide (the same photos).")},
                        {"t0_m": est(10.4, "m", "Second-story windows reach the floor (iron balconies), the same photos."),
                         "t1_m": est(14.2, "m", "About 12-13 ft tall."), "width_m": est(round(ft(5, 6), 3), "m", "About 5 ft 6 in wide, as the first-story casements (HABS photos 1-3).")},
                        {"t0_m": est(17.4, "m", "Small third-story windows at floor level, the same photos."),
                         "t1_m": est(18.9, "m", "About 5 ft tall."), "width_m": est(round(ft(5, 6), 3), "m", "About 5 ft 6 in wide, as the first-story casements (HABS photos 1-3).")}],
               "min_len_m": est(40.0, "m", "Only the long flanks have window groups; the ends are plain walls with one great doorway (HABS).")}},
   {"type": "peristyle", "block": src(0, "index", SHEET1, "The cella above."),
    "offset_m": est(round(EXT, 3), "m", "The columns' outer faces on the portico floor's edge (HABS plan)."),
    "columns_end": src(8, "columns", SHEET1, HABS_N + ", plan sheet 1."), "columns_side": src(11, "columns", SHEET1, HABS_N + ", plan sheet 1."),
    "column_d_m": "column_diameter_m", "z0_m": "steps_m",
    "column_top_m": est(round(STEPS + COL, 3), "m", "The steps (6 ft 10 in) plus the 66 ft 9 in columns (HABS sheet 2)."),
    "entablature_m": "entablature_m", "color": "marble"},
  ],
  "windows": "detail paint (kit_params.parts facade): three rows on the long flanks behind the columns",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Measured drawings and data: " + HABS_N + ", https://www.loc.gov/item/pa0731/",
             "Reference photo: Historic American Buildings Survey, Library of Congress, public domain, " + P0],
 "review": {"open_questions": ["Height: the HABS text gives 99 ft to the pediment top, the drawing plus a 12-13 degree pitch about 108 ft; the LiDAR's rise (5.6 m, about 13 degrees) agrees with the drawing, so the ridge is the cornice plus that rise.",
                               "The LiDAR's ground ring sits about 3 m above the steps' base (the hall stands on lower ground than its surroundings, or the ring catches terraces); not checked on the ground."]},
}
write(d)
