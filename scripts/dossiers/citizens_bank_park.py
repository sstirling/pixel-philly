"""Builds config/landmarks/citizens_bank_park.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/citizens_bank_park.py
"""
from dossier_lib import *

slug = "citizens_bank_park"
m = measure(slug)
PH = "https://www.mlb.com/phillies/ballpark/information/facts-figures-fun-features"
PH_N = "Phillies, 'Facts, Figures and Fun Features'"
BOB = "https://www.ballparksofbaseball.com/ballparks/citizens-bank-park/"
P2 = "https://commons.wikimedia.org/wiki/File:Fieldatthepark.jpg"
P1 = "https://commons.wikimedia.org/wiki/File:CitizensBankPark_BaltimoreMD.JPG"
li = outline(m, "li", 17579)
b = m["bowl"]
f = b["field"]
sec = {s["bearing_deg"]: s for s in b["sectors"]}
stands = [s["p95_m"] for s in b["sectors"] if s["bearing_deg"] in (150.0, 180.0, 210.0, 240.0, 270.0, 300.0)]

d = {
 "slug": slug, "name": "Citizens Bank Park", "wikidata": "Q912770", "kit": "stadium_bowl",
 "about": ("The Phillies' ballpark (2004): a sunken field 23 ft below the street, seating wrapped from the left-field "
           "corner around home plate to right field, open toward Center City in the outfield, with red-brick, precast "
           "and granite facades, green copper-patina roofs, two light towers, the scoreboard and the Liberty Bell sign. "
           "Fence distances and heights come from the Phillies; stand heights by sector from the 2022 LiDAR. The "
           "diamond and outfield grass stay as the aerial shows them."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 17579 (1 CITIZENS BANK WAY). OSM had no ballpark outline or parts in the Nov. 26 fetch.",
               "replaces": {"li_footprint_ids": [17579], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(b["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 17579"),
  "field_below_street_m": feet(23, 0, PH, PH_N + ": 'Playing field: 23' below street level.'"),
  "field_level_lidar_m": lidar(f["level_m"], "m relative to the ground ring", slug,
                               "median height of the low, flat center of the bowl. About 2.5 m shallower than the published 23 ft: the ground ring around the outline is lower than the street level the Phillies measure from"),
  "lf_line_m": feet(329, 0, PH, PH_N + "; left-field foul pole. Ballparks of Baseball appears to swap the two foul-pole figures."),
  "lf_alley_m": feet(374, 0, PH, PH_N),
  "monty_angle_m": src([r(ft(409)), r(ft(387)), r(ft(385))], "m", PH, PH_N + ": 'Monty's Angle' in left-center to center, 409, 387 and 385 ft."),
  "cf_m": feet(401, 0, PH, PH_N + "; straightaway center."),
  "rf_alley_m": feet(369, 0, PH, PH_N),
  "rf_line_m": feet(330, 0, PH, PH_N + "; right-field foul pole."),
  "wall_lf_m": feet(10, 6, PH, PH_N + "; left-field line and power alley."),
  "wall_monty_m": src([r(ft(19)), r(ft(12, 8))], "m", PH, PH_N + ": tapering from 19 ft to 12 ft 8 in across Monty's Angle."),
  "wall_cf_m": feet(6, 0, PH, PH_N),
  "wall_rf_m": feet(13, 3, PH, PH_N + "; right-field alley and line."),
  "foul_pole_height_m": feet(85, 0, PH, PH_N),
  "suite_level_m": feet(36, 0, PH, PH_N + "; above the field."),
  "club_concourse_m": feet(61, 0, PH, PH_N + "; above the field."),
  "terrace_concourse_m": feet(81, 0, PH, PH_N + "; above the field."),
  "roof_above_field_m": feet(134, 0, PH, PH_N + ": 'Roof: 134' above field.'"),
  "light_tower_height_m": feet(165, 0, PH, PH_N + ": light towers 165 ft high; the scoreboard's steel tops out at 143 ft 3 in."),
  "scoreboard_m": src([r(ft(86)), r(ft(152))], "m (height, width)", PH, PH_N + ": the 2023 board, 152 ft wide by 86 ft tall."),
  "scoreboard_steel_m": feet(143, 3, PH, PH_N),
  "liberty_bell_m": src([r(ft(50)), r(ft(35))], "m (height, width)", BOB, "Ballparks of Baseball; Wikipedia gives 52 ft tall, 102 ft above the street."),
  "open_area_length_m": lidar(f["length_m"], "m", slug, "length of the low, flat center of the bowl (minimum rotated rectangle; the diamond and outfield inside it)"),
  "open_area_width_m": lidar(f["width_m"], "m", slug, "width of the same area"),
  "field_bearing_deg": lidar(f["bearing_deg"], "degrees clockwise from north", slug, "long axis of the low area; long_pos profiles run toward it"),
  "field_center": lidar(f["center_lonlat"], "lon, lat", slug, "center of the low area"),
  "field_outline": lidar(b["field_outline_lonlat"], "lon, lat ring", slug, "outline of the low, flat center of the bowl (grass and dirt): the concave hull of its 0.5 m LiDAR cells"),
  "bowl_rim_height_m": lidar(max(stands), "m above ground", slug, "highest 95th-percentile stand height in the six sectors from south to northwest around the field (behind home plate and the infield)"),
  "outfield_rim_height_m": lidar(sum(sec[a]["p50_m"] for a in (0.0, 30.0, 60.0, 90.0)) / 4, "m above ground", slug, "mean median height of the north to east sectors (outfield seating and concourse, mostly low)"),
 },
 "colors": {
  "grass": {**aerial_color(m, "li", 17579, "x"), "rgb": f["roof"]["rgb"], "aerial": {"outline": "bowl:field"},
            "note": "Median lit color of the 2024 aerial inside the low center of the bowl (bowl.field.sample_ring in the measure output)."},
  "roof_overall": aerial_color(m, "li", 17579, "The ballpark from above"),
  "seats": photo_color(slug, "2_wikimedia_commons.jpg", (1900, 150, 1915, 160), P2, "Empty seats in the right-field upper deck; the Phillies call the color 'Sapphire blue' (" + PH + ")", drop_dark=0.0),
  "infield_dirt": photo_color(slug, "2_wikimedia_commons.jpg", (960, 700, 1050, 745), P2, "Infield dirt"),
  "precast_cap": {"rgb": [196, 178, 150], "estimate": True, "method": "report",
                  "reason": "Light tan precast cap band on the brick walls (Phillies: 'red brick, precast concrete and granite', " + PH + "); the Pattison Avenue photo (" + P1 + ") has a strong blue cast, so this tan is our pick."},
  "window": {"rgb": [44, 58, 72], "estimate": True, "method": "report",
             "reason": "Tall glazed openings in pairs on the brick walls (Pattison Avenue photo, " + P1 + "); the photo's blue cast rules out sampling, so this dark glass is our pick."},
  "brick": photo_color(slug, "2_wikimedia_commons.jpg", (1152, 352, 1264, 400), P2, "Red brick of the outfield buildings ('multiple shades of red brick', Phillies)"),
  "deck_front": photo_color(slug, "2_wikimedia_commons.jpg", (165, 363, 325, 370), P2, "Gray front of the upper deck over the left-field stands"),
  "aisle": photo_color(slug, "2_wikimedia_commons.jpg", (240, 330, 258, 358), P2, "Concrete aisle stairs in the left-field upper deck"),
  "outfield_wall": photo_color(slug, "2_wikimedia_commons.jpg", (700, 470, 900, 490), P2, "Outfield wall"),
 },
 "kit_params": {
  "field": {"type": "baseball", "level_m": "field_below_street_m", "open_length_m": "open_area_length_m", "open_width_m": "open_area_width_m",
            "center": "field_center", "bearing": "field_bearing_deg", "fences": {"lf_line_m": "lf_line_m", "lf_alley_m": "lf_alley_m", "cf_m": "cf_m",
            "rf_alley_m": "rf_alley_m", "rf_line_m": "rf_line_m"},
            "outfield_faces": "north-northeast, toward Center City (the skyline shows straight out past center field in the reference photo, " + P2 + "; the LiDAR's low stand sectors are north to east)",
            "surface": "from the aerial (no decal)"},
  "stands": {"rim_m": "bowl_rim_height_m", "outfield_m": "outfield_rim_height_m",
             "table": src(b["stands"], "m above ground: p90_m[band][sector], band_m bands outward from field_outline, sectors clockwise from north around the field center", PASDA,
                         f"Measured: 90th-percentile LiDAR height per band and compass sector, at least 8 cells (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, bowl.stands)."),
             "rake": src({k: v for k, v in b["profiles"].items()}, "m above ground per bin_m along each half-axis of the bowl low area (long_pos toward field_bearing_deg; 95th percentile per bin)", PASDA,
                         f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, bowl.profiles). The axes are those of the low area's rectangle, not the diamond.")},
  "light_towers": {"count": src(2, "count", PH, PH_N + ": 'twin light towers flank the primary entrances'."), "height_m": "light_tower_height_m"},
  "facade": "red brick, precast concrete and granite with green copper-patina roofs (" + PH + ")",
  "paint": {
   "fascia": "deck_front",
   "aisles": {"color": "aisle",
              "width_m": est(1.0, "m", "Aisle stairs read about 1 m wide in the reference photo (" + P2 + "); also the thinnest mark that survives at 0.2 m/px."),
              "section_m": est(12.0, "m", "Seat sections between aisles: about 12 m along the rows in the reference photo (" + P2 + "), scaled from the 90 ft basepaths. No published figure.")},
   "exterior": {"kind": "windows",
                "bay_m": est(12.0, "m", "Pattison Avenue facade bay, one per 12 ft letter of 'Philadelphia', scaled from the letters (0.146 m/px) in " + P1 + "."),
                "window_m": est([3.2, 6.1], "m wide, m tall", "Each of the pair of tall windows per bay, same scale (" + P1 + ")."),
                "pair_m": est(4.7, "m", "Center to center of the two windows in a bay, same scale."),
                "cap_band_m": est(1.0, "m", "The precast cap reads about 0.6 m in the photo (" + P1 + "); drawn at 1 m, the thinnest band that survives at 0.2 m/px."),
                "cap_color": "precast_cap", "window_color": "window"},
  },
  "windows": "none on the stands; paired windows on the brick walls outside them (kit_params.paint)",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Phillyfan0419 on en.wikipedia, public domain, " + P2],
 "review": {"open_questions": ["Home plate's exact position and the home-to-center bearing aren't published; Phase 1 can take them from the aerial (the diamond is visible).",
                               "Liberty Bell sign height: 50 ft (Ballparks of Baseball) vs. 52 ft (Wikipedia)."]},
}
write(d)

d['dims']['light_tower_height_m']['note'] += " The same page calls the scoreboard (143 ft 3 in) the 'Highest piece of steel' while listing 165 ft light towers; check the towers on the LiDAR in Phase 1."
write(d)
