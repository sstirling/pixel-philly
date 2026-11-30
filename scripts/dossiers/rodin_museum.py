"""Builds config/landmarks/rodin_museum.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". Paul Cret's Rodin Museum (1929): a limestone
pavilion with a flat roof behind an attic, its front a recessed loggia with
two Doric columns framing the bronze Gates of Hell.

Usage: uv run python scripts/dossiers/rodin_museum.py
"""
from dossier_lib import *

slug = "rodin_museum"
m = measure(slug)
PMA = "https://philamuseum.org/collection/object/103360"  # The Gates of Hell, F1929-7-128
P1 = "https://commons.wikimedia.org/wiki/File:Rodin_Musee_Philly.JPG"
PS = ("Scaled from the frontal photo (" + P1 + ", CC0) against the Gates of Hell, 636.9 x 401.3 cm (Philadelphia Museum of Art, "
      + PMA + "); about 12% scatter from the recessed gates.")
li = outline(m, "li", 326070)
h = li["heights"]
ring = li["ring"]
_, u, L, W, _, _ = axes_m(ring)
front = (bearing_of(u) - 90) % 360  # the long side toward the Parkway (southwest)
if not 180 <= front <= 315:
    front = (front + 180) % 360

d = {
 "slug": slug, "name": "Rodin Museum", "wikidata": "Q1321619", "kit": "colonnade_portico",
 "about": ("Paul Cret and Jacques Gréber's museum (1929) on the Parkway: a limestone pavilion with a flat roof behind an "
           "attic and a raised central block lettered RODIN MUSEUM; its front, toward the Parkway, is a recessed loggia "
           "with two fluted Doric columns framing a bronze cast of the Gates of Hell, with a pedimented niche on each side. "
           "No published dimensions were found; sizes are scaled from a frontal photo against the Gates and checked on "
           "the LiDAR. The Meudon gateway in the garden isn't modeled."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 326070 (2151 BENJAMIN FRANKLIN PKWY), about 33.2 x 22.9 m.",
               "replaces": {"li_footprint_ids": [326070], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 326070"),
  "attic_top_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside L&I 326070 (the raised central attic)"),
  "main_height_m": est(9.0, "m", "The cornice about 0.30 of the front's width (about 9 m); " + PS),
  "attic_m": est(12.0, "m", "The attic's top about 0.40 of the front's width (about 12 m); " + PS + " The LiDAR's 90th percentile inside the outline agrees (" + str(h["p90_m"]) + " m)."),
  "gates_m": src([6.369, 4.013], "m tall, m wide", PMA, "The Gates of Hell (F1929-7-128), 636.9 x 401.3 x 84.8 cm, the height including the Three Shades (Philadelphia Museum of Art object record, read via a search result)."),
  "column_count": src(2, "columns", P1, "Two fluted Doric columns in the loggia, counted in the reference photo."),
 },
 "colors": {
  "limestone": photo_color(slug, "1_wikimedia_commons.jpg", (384, 640, 490, 810), P1, "The front wall, lit"),
  "column": photo_color(slug, "1_wikimedia_commons.jpg", (874, 512, 896, 810), P1, "A loggia column, lit"),
  "gates": photo_color(slug, "1_wikimedia_commons.jpg", (917, 597, 1045, 810), P1, "The bronze Gates of Hell in the loggia", drop_dark=0.0),
  "attic": photo_color(slug, "1_wikimedia_commons.jpg", (853, 309, 1151, 394), P1, "The lettered central attic"),
  "roof": aerial_color(m, "li", 326070, "The flat roof seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "main_height_m", "wall_color": "limestone",
    "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.6, "m", "The cornice's projection; drawn as a slab for its shadow line."),
                "thick_m": est(0.8, "m", "Drawn thickness."), "color": "limestone"},
    "parapet": {"height_m": est(3.0, "m", "The attic above the cornice, 9 to 12 m (see main_height_m and attic_m)."), "color": "attic"},
    "facade": {"bay_m": est(round(L, 2), "m", "One bay across the front: the loggia with the Gates at its center."),
               "window_color": "gates",
               "rows": [{"t0_m": est(1.2, "m", "The loggia floor, up the entrance steps; " + PS),
                         "t1_m": est(round(1.2 + 6.369, 3), "m", "The Gates' 636.9 cm height above the floor."),
                         "width_m": est(4.0, "m", "The Gates' 401.3 cm width.")}],
               "min_len_m": est(30.0, "m", "Only the long front; the sides have niches, not the Gates.")}},
   {"type": "portico", "block": src(0, "index", P1, "The block above."),
    "face_deg": est(round(front, 1), "degrees", "Toward the Parkway: the outline's long side facing southwest (the Parkway's bearing; not a published statement)."),
    "width_m": est(7.4, "m", "The two columns flank the 4.0 m Gates with about a meter to spare each side; " + PS),
    "depth_m": est(1.0, "m", "The columns stand in the recessed loggia, about at the wall's plane; drawn a meter out so they show."),
    "columns": "column_count",
    "column_d_m": est(0.9, "m", "The columns read about 0.8 m thick (" + PS + "); drawn at 0.9 m, the thinnest prism kept."),
    "z0_m": est(1.2, "m", "The loggia floor; " + PS), "column_top_m": est(8.0, "m", "Just under the entablature; " + PS),
    "entablature_m": est(1.0, "m", "The entablature over the loggia."), "color": "column", "roof_color": "limestone"},
  ],
  "windows": "none on the walls (the museum is lit from above); the Gates of Hell painted dark in the loggia",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Smallbones / Wikimedia Commons, CC0, " + P1],
 "review": {"open_questions": ["No published dimensions; all sizes are photo-scaled estimates.",
                               "The raised central attic block (to the LiDAR's 13 m) is drawn as the whole attic."]},
}
write(d)
