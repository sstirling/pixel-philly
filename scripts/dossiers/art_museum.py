"""Builds config/landmarks/art_museum.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/art_museum.py
"""
from dossier_lib import *

slug = "art_museum"
m = measure(slug)
BP = "https://billypenn.com/2021/05/30/philadelphia-art-museum-gehry-renovations-ghost-station-rocky-steps-energy-efficient/"
FAQ = "https://press.philamuseum.org/faqs"
MENTOR = "https://quondam.com/19/1928.htm"
MENTOR_N = "Anne Lee, 'Color Sculpture and Architecture,' The Mentor, May 1928, reproduced at quondam.com"
VILL = "https://grecoroman.library.villanova.edu/philadelphia/sites/philadelphia-museum-art"
APA = "https://www.associationforpublicart.org/artwork/north-pediment"
P1 = "https://commons.wikimedia.org/wiki/File:Philadelphia_Museum_of_Art,_main_building.jpg"
li = outline(m, "li", 260200)
h = li["heights"]
# Photo proportions (P1, east portico, near-frontal; pixels in the 1920 px original): column base to capital top
# 451 px (y 984 to 533), base to pediment apex 756 px (y 984 to 228), column width ~38 px
col_ratio = 451 / 756
dia_ratio = 38 / 451

d = {
 "slug": slug, "name": "Philadelphia Museum of Art (main building)", "wikidata": "Q510324", "kit": "colonnade_portico",
 "about": ("The 1928 main building on Fairmount (Trumbauer; Zantzinger, Borie and Medary; Cret): three linked "
           "pavilions around the east court, golden Minnesota stone, pitched roofs of blue-glazed terra cotta tile "
           "and porticos with pediments; Corinthian columns on the east and west porticos, Ionic on the wings. No "
           "source read gives its plan, heights or column sizes, so heights come from the 2022 LiDAR and the column "
           "size is an estimate scaled from a frontal photo; the 1923 scale drawing of the main-entrance column in the "
           "museum's archive would replace it. The model replaces the main L&I outline; the 72 east steps and the "
           "terraces stay ground."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 260200 (2500 SPRING GARDEN ST, 'Philadelphia Museum of Art (PMA)'); OSM way 28533972 matches it. Its minimum rotated rectangle is 172.6 by 134.2 m; the 640 ft (195 m) ground-floor corridor 'spanning the entire breadth of the building' (Billy Penn) suggests the outline may miss the ends of the wings. Check before Phase 1.",
               "replaces": {"li_footprint_ids": [260200], "osm_ways": [28533972]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 260200: the terraces around the building, high on Fairmount"),
  "main_height_m": lidar(h["p50_m"], "m above the terrace", slug, "median surface height inside L&I 260200 (the wings' roofs)"),
  "roof_peak_m": lidar(h["p99_m"], "m above the terrace", slug, "99th-percentile surface height inside L&I 260200 (ridges and pediment apexes)"),
  "roof_p90_m": lidar(h["p90_m"], "m above the terrace", slug, "90th percentile inside L&I 260200"),
  "breadth_m": feet(640, 0, BP, "'the corridor stretches 640 feet across the ground floor, spanning the entire breadth of the building'; Wikipedia gives the same (citing Plan Philly)."),
  "east_steps": src(72, "steps", FAQ, "'The Museum's seventy-two steps leading up to the East Terrace'."),
  "column_count": src(8, "columns", P1, "Eight Corinthian columns across the east portico, counted in the reference photo (a modeling reference). Order per Villanova: Corinthian front and rear, Ionic on the wings."),
  "column_height_m": est(r(col_ratio * h["p99_m"], 2), "m",
                         f"Scaled from a frontal photo ({P1}): column base to capital top is {col_ratio:.3f} of base to pediment apex (451 of 756 px), times the LiDAR roof peak ({h['p99_m']} m) taken as the apex. Assumes the apex is the building's highest point and ignores the steps; replace with the museum archive's 1923 scale drawing."),
  "column_diameter_m": est(r(dia_ratio * col_ratio * h["p99_m"], 2), "m", f"Column width 38 px against 451 px of column height in the same photo, times column_height_m."),
  "north_pediment_m": src([r(ft(12)), r(ft(70))], "m (height, width)", APA, "The completed polychrome terra cotta pediment (1932): 13 figures by C. Paul Jennewein, colors by Leon V. Solon, made by Atlantic Terra Cotta Co. On the north wing, facing the east court (Villanova); the others are plain."),
  "roof_tile_m": feet(3, 0, MENTOR, MENTOR_N + ": terra cotta roof tiles 'approximately three feet square'."),
 },
 "colors": {
  "stone_lit": photo_color(slug, "1_wikimedia_commons.jpg", (888, 720, 917, 912), P1, "Sunlit column; the stone's 'golden-orange tone clouded with silver-gray' (The Mentor, 1928)"),
  "stone_wall": photo_color(slug, "1_wikimedia_commons.jpg", (240, 792, 336, 828), P1, "Wing wall between windows, sunlit"),
  "roof_tile": photo_color(slug, "1_wikimedia_commons.jpg", (240, 612, 480, 629), P1, "Roof tiles at the eave, seen from below. The Mentor: 'a grayish blue glaze on the face, with a dark blue edge'"),
  "tympanum": photo_color(slug, "1_wikimedia_commons.jpg", (912, 300, 1008, 348), P1, "East pediment's tympanum, in shade"),
  "window": photo_color(slug, "1_wikimedia_commons.jpg", (122, 742, 152, 795), P1, "An upper wing window (dark glass and sash)", drop_dark=0.0),
  "roof_top_view": aerial_color(m, "li", 260200, "The building from above (tile roofs, flat roofs and the court)"),
 },
 "kit_params": {
  "porticos": [{"facade": "east (Parkway)", "columns": "column_count", "order": "Corinthian", "column_height_m": "column_height_m", "column_diameter_m": "column_diameter_m", "pediment": True,
                "center": est([-75.181103, 39.965582], "lon, lat",
                              "Midpoint of the L&I outline's court-facing edge of the central block (edge 12, 18.4 m, facing 134 degrees), the edge centered on the east court and its fountain in the 2024 aerial. No published plan."),
                "facing_deg": est(134.0, "degrees clockwise from north", "Outward normal of the same edge, toward the east court and the Parkway."),
                "width_m": est(r(332 / 188 * col_ratio * h["p99_m"], 2), "m", f"Outer column to outer column scaled from the frontal photo ({P1}): 332 px of portico width against 188 px of column height (preview pixels), times column_height_m."),
                "depth_m": est(8.0, "m", "Portico depth isn't published; about two column bays (2 x 4 diameters), typical of a Greek Revival portico."),
                "pediment_slope": est(0.29, "rise per run", f"Read off the frontal photo ({P1}): the pediment rises about 55 px over a 190 px half width.")},
               {"facade": "west", "order": "Corinthian", "column_height_m": "column_height_m", "pediment": True, "count": "to read from the aerial and the LiDAR in Phase 1"},
               {"facade": "north and south wings", "order": "Ionic", "pediment": True}],
  "roof": {"form": "pitched, with a pediment at each portico", "eave_m": "main_height_m", "ridge_m": "roof_peak_m", "tile_m": "roof_tile_m",
           "run_m": est(15.0, "m", "Horizontal run from the eave to the ridge line. The LiDAR shows ridges reaching the 34.8 m peak over wings about 30 m deep, so the slope meets at the middle: half the wing depth.")},
  "paint": {
   "note": "Wing walls as in the frontal photo: a plinth, two rows of windows between broad pilasters, a frieze and a projecting cornice (Nov. 27). Shares are of the wall height, eave to ground.",
   "plinth_share": est(0.04, "share of the wall height", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. The plinth under the lower windows."),
   "lower_window_share": est([0.15, 0.40], "shares of the wall height (bottom, top)", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. Lower windows y 850-947."),
   "upper_window_share": est([0.53, 0.70], "shares of the wall height (bottom, top)", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. Upper windows y 735-800."),
   "window_width_share": est(0.11, "share of the wall height", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. About 43 px wide."),
   "bay_share": est(0.26, "share of the wall height", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. Window axis to axis, about 99 px."),
   "pilaster_share": est(0.08, "share of the wall height", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. Pilasters about 30 px wide, up to their capitals at y 710."),
   "frieze_share": est([0.77, 0.89], "shares of the wall height (bottom, top)", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. The frieze band between the capitals and the cornice, y 660-705."),
   "cornice_depth_m": est(0.8, "m", "Projection of the cornice past the wall; drawn as a slab so the drawing gets a shadow line. Not published."),
   "cornice_m": est(1.2, "m", "Proportion read off the wing wall in the frontal photo (" + P1 + "; 1920 px original, the wall from the eave at y 620 to the ground at about y 1005, 385 px), as a share of the wall height and applied to the model's eave (main_height_m). The wall's real height isn't published. The cornice, y 630-660, about 0.08 of the wall; drawn as a slab this thick."),
   "window": "window",
  },
  "court": "the east court between the wings stays open ground",
  "windows": "rows on the wing walls as detail paint, as in the photo; none on the porticos",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Rgordon6, public domain, " + P1],
 "review": {"open_questions": ["Column size is an estimate; the museum archive's 'Scale details of pilaster, column, & cornice, main entrance' (March 17, 1923) would settle it: https://pmalibrary.libraryhost.com/repositories/3/archival_objects/219687",
                               "The L&I outline (172.6 m across) vs. the 640 ft (195 m) corridor: check whether the outline misses wing ends.",
                               "Pediment count differs by source (3, 7 or 8); only the north pediment has sculpture."]},
}
write(d)
