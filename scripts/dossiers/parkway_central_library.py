"""Builds config/landmarks/parkway_central_library.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". The Free Library's Parkway Central building
(Horace Trumbauer and Julian Abele, 1927): a rusticated base, a two-story
Corinthian order and a balustraded flat roof; on the south front (Vine
Street) a twelve-column screen between two pedimented pavilions.

Usage: uv run python scripts/dossiers/parkway_central_library.py
"""
from dossier_lib import *

slug = "parkway_central_library"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa4000/pa4067/data/pa4067data.pdf"
HABS_N = "HABS PA-6749, Free Library of Philadelphia, Central Library: data pages (Library of Congress, public domain)"
P1 = "https://commons.wikimedia.org/wiki/File:Parkway_Central_Library_-_Philadelphia_PA_-_DSC06755.JPG"
PH = "HABS photos 573832 and 573834 (https://www.loc.gov/item/pa4067/, public domain), scaled against the footprint's 98 m length"
li = outline(m, "li", 487854)
h = li["heights"]
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
long_bearing = bearing_of(u)

BASE, COL, D = ft(28, 6), ft(34), ft(4)
CORNICE, BAL, PED = ft(77), ft(82), ft(90)
BAY = ft(14, 7)
CENTER_W, PAV_W = ft(157), ft(76)

d = {
 "slug": slug, "name": "Parkway Central Library", "wikidata": "Q48977201", "kit": "colonnade_portico",
 "about": ("The Free Library's central building on Logan Square (Trumbauer and Abele, opened 1927), twin of the former "
           "Family Court: Indiana limestone over a granite base, a rusticated ground story with arched windows, a two-story "
           "Corinthian order and a balustraded flat roof. HABS gives 300 x 200 x 100 ft and 70 columns; the heights of the "
           "order are photo-scaled estimates. The 2016-19 rooftop rebuild accounts for the LiDAR's high points."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 487854 (1901 VINE ST; the layer's name, 'Central Library IT - 19th Street Annex', is a mislabel), rectangle about 98.3 x 65.7 m (HABS: 300 x 200 ft).",
               "replaces": {"li_footprint_ids": [487854], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 487854"),
  "roof_m": lidar(h["p50_m"], "m above ground", slug, "median surface height inside L&I 487854 (the flat roof)"),
  "length_m": feet(300, 0, HABS, HABS_N + ": '300' x 200' x 100''."),
  "base_m": est(round(BASE, 3), "m", "Top of the rusticated base, about 28-29 ft; " + PH + "."),
  "column_height_m": est(round(COL, 3), "m", "The Corinthian columns about 33-35 ft tall; " + PH + "."),
  "column_diameter_m": est(round(D, 3), "m", "About 4 ft; " + PH + "."),
  "main_height_m": est(round(CORNICE, 3), "m", "Top of the cornice about 76-78 ft; " + PH + "."),
  "balustrade_m": est(round(BAL, 3), "m", "Top of the balustrade about 82 ft; " + PH + "."),
  "pediment_top_m": est(round(PED, 3), "m", "The pavilion pediments' apex about 90 ft; " + PH + "."),
  "column_count": src(70, "columns", HABS, HABS_N + ": 70 columns in all; 20 on the south front (12 in the center screen, 4 per pavilion)."),
 },
 "colors": {
  "limestone": photo_color(slug, "1_wikimedia_commons.jpg", (426, 554, 458, 725), P1, "Pavilion wall, Indiana limestone, lit"),
  "column": photo_color(slug, "1_wikimedia_commons.jpg", (970, 576, 985, 746), P1, "A column of the center screen"),
  "base": photo_color(slug, "1_wikimedia_commons.jpg", (43, 789, 128, 896), P1, "The rusticated base"),
  "window": photo_color(slug, "1_wikimedia_commons.jpg", (352, 597, 405, 704), P1, "A main-floor window in a pavilion", drop_dark=0.0),
  "shade": {"rgb": [150, 146, 136], "estimate": True, "method": "report",
            "reason": "The limestone in shade, for shadow lines under the cornice and beside the pilasters (a drawing cue, our pick)."},
  "roof": aerial_color(m, "li", 487854, "The flat roof and terrace seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "main_height_m", "wall_color": "limestone",
    "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.8, "m", "The cornice's projection; drawn as a slab for its shadow line."),
                "thick_m": est(1.2, "m", "Drawn thickness of the cornice slab."), "color": "limestone"},
    "parapet": {"height_m": est(round(BAL - CORNICE, 3), "m", "The balustrade, cornice to its top (" + PH + ")."), "color": "limestone"},
    "facade": {"bay_m": est(round(BAY, 3), "m", "Column and window bays about 14.5-14.7 ft; " + PH + "."),
               "window_color": "window",
               "rows": [{"t0_m": est(1.8, "m", "The base's round-arched windows; " + PH + "."), "t1_m": est(6.4, "m", "Same source and scaling as the row's first value: " + PH + "."),
                         "shape": "arch", "width_m": est(2.4, "m", "Same source and scaling as the row's first value: " + PH + ".")},
                        {"t0_m": est(round(BASE + 1.0, 3), "m", "Small mezzanine windows above the base; " + PH + "."),
                         "t1_m": est(round(BASE + 2.2, 3), "m", "Same source and scaling as the row's first value: " + PH + "."), "width_m": est(1.7, "m", "Same source and scaling as the row's first value: " + PH + ".")},
                        {"t0_m": est(round(BASE + 3.4, 3), "m", "The six-light main-floor windows, about 5.7 x 18 ft; " + PH + "."),
                         "t1_m": est(round(BASE + 3.4 + ft(18), 3), "m", "Same source and scaling as the row's first value: " + PH + "."), "width_m": est(round(ft(5, 8), 3), "m", "Same source and scaling as the row's first value: " + PH + ".")}],
               "bands": [{"t0_m": est(0.0, "m", "The rusticated base."), "t1_m": "base_m", "color": "base"},
                         {"t0_m": est(round(CORNICE - 2.4, 3), "m", "The frieze under the cornice."), "t1_m": est(round(CORNICE - 1.2, 3), "m", "Same source and scaling as the row's first value: " + PH + "."), "color": "column"},
                         {"t0_m": est(round(CORNICE - 3.0, 3), "m", "A shadow line under the architrave (a drawing cue)."), "t1_m": est(round(CORNICE - 2.4, 3), "m", "Same source and scaling as the row's first value: " + PH + "."), "color": "shade"}],
               "pilaster": {"width_m": "column_diameter_m", "color": "column"}, "shadow_color": "shade",
               "surround": {"width_m": est(0.3, "m", "A light frame around each window, a drawing cue."), "color": "column"}}},
   # The south front: the twelve-column screen between the pavilions, and the
   # two pedimented pavilions with four columns each
   {"type": "portico", "block": src(0, "index", HABS, "The block above."), "face_deg": est(180.0, "degrees",
                                                                               "The south front on Vine Street (HABS); the part takes the outline's edge facing nearest south."),
    "width_m": est(round(CENTER_W - 2 * 1.0, 3), "m", "The center section between the pavilions, about 157 ft (footprint)."),
    "depth_m": est(2.5, "m", "The screen stands in front of the recessed loggia; drawn this far out from the wall so its shadow shows."),
    "columns": src(12, "columns", HABS, HABS_N + ": 12 freestanding columns in the center (photos)."),
    "column_d_m": "column_diameter_m", "z0_m": "base_m",
    "column_top_m": est(round(BASE + COL, 3), "m", "The base plus the columns."), "entablature_m": est(round(CORNICE - BASE - COL, 3), "m", "Column tops to the cornice."),
    "color": "column", "roof_color": "roof"},
   *[{"type": "portico", "block": src(0, "index", HABS, "The block above."), "face_deg": est(180.0, "degrees", "The south front on Vine Street (HABS), as above."),
      "offset_m": est(round(side * (CENTER_W + PAV_W) / 2, 3), "m", "The pavilion's center, half the center section plus half a pavilion (about 157 and 76 ft, footprint) from the front's middle."),
      "width_m": est(round(PAV_W - 4.0, 3), "m", "The pavilion's width less its solid end piers."),
      "depth_m": est(3.0, "m", "The pavilions' four freestanding columns, drawn this far out."),
      "columns": src(4, "columns", HABS, HABS_N + ": four freestanding columns per pavilion."),
      "column_d_m": "column_diameter_m", "z0_m": "base_m",
      "column_top_m": est(round(BASE + COL, 3), "m", "The base plus the columns."), "entablature_m": est(round(CORNICE - BASE - COL, 3), "m", "Column tops to the cornice."),
      "pediment_slope": est(round((PED - CORNICE) / ((PAV_W - 4.0) / 2), 3), "rise per run", "The pediment from the cornice (about 77 ft) to its apex (about 90 ft) over half the pavilion."),
      "color": "column", "roof_color": "roof", "tympanum_color": "limestone"} for side in (-1, 1)],
  ],
  "windows": "detail paint (kit_params.parts facade): arched base windows, mezzanine and main-floor windows between pilasters on the camera-facing fronts",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Data pages and photos: " + HABS_N + ", https://www.loc.gov/item/pa4067/",
             "Reference photo: Daderot / Wikimedia Commons, public domain, " + P1],
 "review": {"open_questions": ["No published height for the order or cornice; all are photo-scaled estimates.",
                               "The portico parts sit on the outline's longest south-facing edge; check that the pavilions land on the real pavilions."]},
}
write(d)
