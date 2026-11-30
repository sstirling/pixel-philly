"""Builds config/landmarks/second_bank.json (see dossier_lib.py for how and why).

Phase 3, batch "classical" (docs/landmarks_phase3_plan.md). The structure is
described as a parts list (pixelphilly.landmarks3d.build_parts): the marble
cella with its gable roof and cornice, window rows on the west side, and the
two eight-column Doric porticos with pediments, north and south.

Usage: uv run python scripts/dossiers/second_bank.py
"""
import math

from dossier_lib import *

slug = "second_bank"
m = measure(slug)
HABS = "https://www.loc.gov/item/pa0875/"
HABS_N = "HABS PA-137, Second Bank of the United States, measured drawings (Library of Congress, public domain)"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/87001293_text"
NHL_N = "National Historic Landmark nomination, Second Bank of the United States"
P1 = "https://commons.wikimedia.org/wiki/File:2nd_National_Bank_-_Philadelphia_(2642005969).jpg"
li = outline(m, "li", 413477)
h = li["heights"]

# The L&I outline covers the cella, both porticos and their steps (its
# rectangle is about 53.4 x 28.1 m; HABS: 183 ft 3 in with both stairs). The
# cella is HABS's 139 ft 5 in between the porticos by 87 ft 2 in, centered.
CELLA_L, CELLA_W = ft(139, 5), ft(87, 2)
ring = li["ring"]
cella = rect_in(ring, CELLA_L, CELLA_W)
_, u, _, _, _, _ = axes_m(ring)
long_bearing = bearing_of(u) % 180.0  # the ridge's bearing (north-south, within the grid's tilt)

FLOOR = ft(9)                       # main floor above grade (NHL)
COL_H = ft(26, 11.25)              # HABS
ENT = ft(9, 3)                      # entablature depth (HABS)
CORNICE = FLOOR + ft(36, 2.5)       # top of the cornice above grade
P_EST = "Estimate scaled from the HABS PA-137 drawings (" + HABS + ") against their foot scale bars and written dimensions (their metric bars are off by 25-33%)."

d = {
 "slug": slug, "name": "Second Bank of the United States", "wikidata": "Q2263849", "kit": "colonnade_portico",
 "about": ("William Strickland's Greek Revival bank (1818-24), modeled on the Parthenon: a marble cella under a gable "
           "roof with an eight-column Doric portico and pediment at each end, north on Chestnut Street and south toward "
           "the park. Sizes come from the HABS measured drawings and the NHL nomination; heights are checked against "
           "the 2022 LiDAR."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 413477 (the cella, both porticos and their steps); OSM way 261314260 matches it.",
               "replaces": {"li_footprint_ids": [413477], "osm_ways": [261314260]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 413477"),
  "roof_peak_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside L&I 413477 (the ridge and pediment apexes); HABS's 47 ft 4 in from the portico floor plus the 9 ft floor gives about 56 ft (17.1 m)"),
  "cella_length_m": feet(139, 5, HABS, HABS_N + ": the main block between the porticos."),
  "cella_width_m": feet(87, 2, HABS, HABS_N + ": across the column line. The NHL nomination gives 86 x 140 ft."),
  "floor_m": feet(9, 0, NHL, NHL_N + ": the main floor is 9 ft above the ground."),
  "column_count": src(8, "columns per portico", HABS, HABS_N + ": eight fluted Doric columns north and south."),
  "column_height_m": feet(26, 11.25, HABS, HABS_N + "."),
  "column_diameter_m": feet(4, 6, HABS, HABS_N + ": at the base."),
  "entablature_m": feet(9, 3, HABS, HABS_N + ": about 9 ft 3 in deep."),
  "cornice_height_m": src(r(CORNICE), "m above ground", HABS, HABS_N + ": 36 ft 2 1/2 in from the portico floor to the top of the cornice, plus the 9 ft floor (NHL)."),
  "main_height_m": "",  # filled below (the kit's own key: the cornice)
 },
 "colors": {
  "marble": photo_color(slug, "1_wikimedia_commons.jpg", (820, 380, 1100, 450), P1, "The south pediment's marble, lit; 'Pennsylvania blue marble', a light blue-gray (NHL)"),
  "marble_shade": photo_color(slug, "1_wikimedia_commons.jpg", (890, 780, 945, 1000), P1, "The cella wall behind the columns, in shade"),
  "base": photo_color(slug, "1_wikimedia_commons.jpg", (600, 1250, 1300, 1300), P1, "The terrace wall and steps, darker marble"),
  "window": photo_color(slug, "1_wikimedia_commons.jpg", (1835, 860, 1860, 990), P1, "A west-side window", drop_dark=0.0),
  "roof": aerial_color(m, "li", 413477, "The roof seen from above (copper, per HABS)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(cella, "lon, lat",
                                     "The HABS cella (139 ft 5 in by 87 ft 2 in) centered in the L&I outline's rectangle along its long axis; the outline itself includes both porticos and steps."),
    "eave_m": "cornice_height_m", "wall_color": "marble",
    "roof": {"form": "gable", "ridge_m": "roof_peak_m", "axis": "long", "color": "roof", "gable_color": "marble"},
    "cornice": {"depth_m": est(0.6, "m", P_EST + " The cornice's projection past the wall; drawn as a slab for its shadow line."),
                "thick_m": est(1.0, "m", "Drawn thickness of the cornice slab (the cornice proper is part of the 9 ft 3 in entablature)."),
                "color": "marble"},
    "facade": {"bay_m": feet(11, 6, HABS, HABS_N + ": the side windows about 11 ft 6 in center to center (scaled; see the notes)."),
               "window_color": "window",
               "rows": [{"t0_m": est(r(FLOOR + 0.9), "m", P_EST + " Main-floor windows, sills about 3 ft above the floor."),
                         "t1_m": est(r(FLOOR + 0.9 + ft(8, 4.75)), "m", "The main-floor windows are 4 ft 6 in by 8 ft 4 3/4 in (HABS)."),
                         "width_m": feet(4, 6, HABS, HABS_N + ": main-floor window width.")},
                        {"t0_m": est(r(CORNICE - ENT - 3.2), "m", P_EST + " The upper row, about square openings just under the entablature."),
                         "t1_m": est(r(CORNICE - ENT - 1.6), "m", P_EST),
                         "width_m": feet(4, 6, HABS, HABS_N + ": the upper windows, drawn as wide as the main-floor ones.")}],
               "bands": [{"t0_m": est(0.0, "m", "The basement story under the main floor."), "t1_m": "floor_m", "color": "base"},
                         {"t0_m": est(r(CORNICE - ENT), "m", "The entablature band, from its foot to the cornice."), "t1_m": "cornice_height_m", "color": "marble"},
                         {"t0_m": est(r(CORNICE - ENT - 0.6), "m", "A shadow line under the architrave (a drawing cue)."),
                          "t1_m": est(r(CORNICE - ENT), "m", "The same shadow line."), "color": "marble_shade"}],
               "min_len_m": est(20.0, "m", "Only the long west wall gets windows; the porticos' end walls are behind the columns.")}},
   *[{"type": "portico", "block": src(0, "index", HABS, "The cella above."),
      "face_deg": est(r(long_bearing + side, 1), "degrees", "Outward normal of the cella's end wall (the outline's long axis): the " + name + " portico."),
      "width_m": "cella_width_m",
      "depth_m": est(r(ft(10, 6) + ft(4, 6)), "m", HABS_N + ": the column faces stand about 10 ft 6 in out from the wall; depth to the columns' outer face."),
      "columns": "column_count", "column_d_m": "column_diameter_m", "z0_m": "floor_m",
      "column_top_m": est(r(FLOOR + COL_H), "m", "The floor (9 ft) plus the 26 ft 11 1/4 in columns (HABS)."),
      "entablature_m": "entablature_m",
      "pediment_slope": est(r(math.tan(math.radians(14)), 3), "rise per run", P_EST + " The pediment slope, about 14 degrees."),
      "color": "marble", "roof_color": "roof", "tympanum_color": "marble"} for side, name in ((0.0, "north"), (180.0, "south"))],
  ],
  "windows": "detail paint (kit_params.parts facade): two rows on the long west side; the porticos' walls behind the columns are left plain",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, ODBL, "Measured drawings: " + HABS_N + ", " + HABS,
             "Reference photo: Reading Tom from Reading, UK / Wikimedia Commons, CC BY 2.0, " + P1],
 "review": {"open_questions": ["Current roof color beyond 'copper' (the aerial reads tan).",
                               "Whether the middle section of the side walls projects (HABS drawings unclear)."]},
}
d["dims"]["main_height_m"] = d["dims"]["cornice_height_m"]
write(d)
