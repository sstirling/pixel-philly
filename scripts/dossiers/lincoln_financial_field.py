"""Builds config/landmarks/lincoln_financial_field.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/lincoln_financial_field.py
"""
from dossier_lib import *

slug = "lincoln_financial_field"
m = measure(slug)
NFL = "https://static.www.nfl.com/image/upload/fl_attachment/league/tqivdkzt9mu6wdgsh1ku.pdf"
NFL_N = "2026 NFL Rulebook, Rule 1 (linked from https://operations.nfl.com/the-rules/nfl-rulebook/)"
LFF = "https://www.lincolnfinancialfield.com/stadium-facts/"
EAG = "https://www.philadelphiaeagles.com/news/stadium-revitalization-additional-facts-10306468"
SAH = "https://sah-archipedia.org/buildings/PA-02-PH200"
PH0 = "https://commons.wikimedia.org/wiki/File:Lincoln_Financial_Field_(Aerial_view).jpg"
li = outline(m, "li", 13514)
b = m["bowl"]
f = b["field"]
sec = {s["bearing_deg"]: s for s in b["sectors"]}
side = [sec[a]["p95_m"] for a in (60.0, 90.0, 120.0, 240.0, 270.0, 300.0)]
ends = [sec[a]["p95_m"] for a in (150.0, 180.0, 210.0, 330.0, 0.0, 30.0)]
W = "south_lidar"

d = {
 "slug": slug, "name": "Lincoln Financial Field", "wikidata": "Q1052370", "kit": "stadium_bowl",
 "about": ("The Eagles' stadium (NBBJ Sport, 2003): a bowl around a football field about 1 m below the surrounding "
           "street, with wing-like canopies over the east and west sideline stands and open end zones (SAH "
           "Archipedia). The model replaces the L&I footprint, so no window grid is painted on it: stands as "
           "stepped seating bands in team green, white canopies, gray steel and dark panel facades; field markings "
           "from the NFL rulebook as a ground decal. Field position, axis and stand heights are measured on the 2022 LiDAR."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 13514 (1020 PATTISON AVE, 'Lincoln Financial Field'). OSM had no Linc outline or parts in the Nov. 26 fetch.",
               "replaces": {"li_footprint_ids": [13514], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(b["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 13514"),
  "field_length_m": feet(360, 0, NFL, NFL_N + ": 'a rectangular field, 360 feet in length and 160 feet in width', end lines to end line, including the end zones."),
  "field_width_m": feet(160, 0, NFL, NFL_N + "."),
  "end_zone_depth_m": feet(30, 0, NFL, NFL_N + ": goal lines 10 yards (30 ft) from the end lines; each goal line 8 in wide."),
  "border_width_m": feet(6, 0, NFL, NFL_N + ": a solid white border at least 6 ft wide along the end lines and sidelines."),
  "hash_from_sideline_m": feet(70, 9, NFL, NFL_N + ": inbounds hash marks 70 ft 9 in from each sideline."),
  "yard_line_width_m": src(r(4 * 0.0254), "m", NFL, NFL_N + ": yard lines every 5 yd, 4 in wide."),
  "crossbar_height_m": feet(10, 0, NFL, NFL_N + ": crossbar top face 10 ft above the ground, 18 ft 6 in long, in the plane of the end line."),
  "crossbar_length_m": feet(18, 6, NFL, NFL_N + "."),
  "upright_height_m": feet(35, 0, NFL, NFL_N + ": uprights extend 35 ft above the crossbar; single-standard, offset, bright gold."),
  "open_area_length_m": lidar(f["length_m"], "m", slug, "length of the low, flat field-level area at the bowl's center (minimum rotated rectangle; the turf runs past the end lines and sidelines)"),
  "open_area_width_m": lidar(f["width_m"], "m", slug, "width of the same area"),
  "field_level_m": lidar(f["level_m"], "m relative to the street", slug, "median height of the field-level area above the ground ring around the stadium"),
  "field_bearing_deg": lidar(f["bearing_deg"], "degrees clockwise from north", slug, "long axis of the field-level area (the Philadelphia street grid's tilt)"),
  "field_center": lidar(f["center_lonlat"], "lon, lat", slug, "center of the field-level area; the NFL field is centered in it"),
  "field_outline": lidar(b["field_outline_lonlat"], "lon, lat ring", slug, "outline of the low, flat field-level area: the concave hull of its 0.5 m LiDAR cells"),
  "bowl_rim_height_m": lidar(max(side), "m above ground", slug, "highest 95th-percentile stand height of the 30-degree sectors around the field center: the sideline canopies"),
  "end_rim_height_m": lidar(sum(ends) / len(ends), "m above ground", slug, "mean 95th-percentile height of the six end-zone sectors (north and south), lower and open"),
  "front_row_from_sideline_m": feet(60, 0, LFF, "'Front Row From Sidelines 60 ft.'"),
  "plan_size_m": src([r(ft(790)), r(ft(825))], "m", LFF, "'Stadium Footprint 790′ x 825′ – 15 acres'; the L&I outline is the plan the model uses."),
  "north_board_m": src([r(ft(27)), r(ft(192))], "m (height, width)", EAG, "North end-zone video board, 27 ft by 192 ft (2014); on the headhouse end."),
  "south_board_m": src([r(ft(27)), r(ft(160))], "m (height, width)", EAG, "South end-zone video board, 27 ft by 160 ft (2014)."),
 },
 "colors": {
  "turf": {**aerial_color(m, "li", 13514, "x"), "rgb": f["roof"]["rgb"], "aerial": {"outline": "bowl:field"},
           "note": "Median lit color of the 2024 aerial inside the field rectangle shrunk to 80% (scripts/50_landmark_measure.py, bowl.field.sample_ring). Natural Bermuda grass with some artificial fibers (Billy Penn, 2025)."},
  "roof_overall": aerial_color(m, "li", 13514, "The whole stadium from above (canopies, stands, field)"),
  "canopy": photo_color(slug, "0_wikimedia_commons.jpg", (480, 346, 560, 365), PH0, "White canopy roof over the west stands, sunlit (clipped at white in the photo)"),
  "seats": photo_color(slug, "0_wikimedia_commons.jpg", (544, 416, 672, 480), PH0, "Upper-deck seats, dark green"),
  "seats_far": photo_color(slug, "0_wikimedia_commons.jpg", (1090, 400, 1400, 480), PH0, "Seats in the east stands, lit"),
  "facade_panels": photo_color(slug, "0_wikimedia_commons.jpg", (608, 720, 736, 832), PH0, "Dark metal-panel facade on the west side"),
  "fascia": photo_color(slug, "0_wikimedia_commons.jpg", (450, 622, 900, 634), PH0, "Light fascia along the front of the upper deck and suite level, west stands"),
  "suite_level": photo_color(slug, "0_wikimedia_commons.jpg", (450, 640, 900, 655), PH0, "The suite level under the upper-deck fascia, west stands, in its own shade"),
  "aisle": photo_color(slug, "0_wikimedia_commons.jpg", (620, 480, 747, 488), PH0, "Light concrete walkway along the front of the upper deck, west stands (the aisles up the decks are the same concrete but only a few pixels wide)", drop_dark=0.5),
  "x_brace": {"rgb": [31, 49, 55], "estimate": True, "method": "derived",
              "reason": "The X-brace members on the end walls are a few pixels wide in the reference photo (" + PH0 + "), too thin to sample; "
                        "facade_panels at 60% brightness, a drawing cue so the bracing shows against the panels."},
  "field_lines": {"rgb": [255, 255, 255], "source": NFL, "method": "rule", "note": NFL_N + ": borders, yard lines and numerals are white."},
  "goalposts": {"rgb": [255, 204, 0], "estimate": True, "method": "rule", "reason": "The rulebook says 'bright gold'; the exact color is our pick."},
 },
 "kit_params": {
  "field": {"length_m": "field_length_m", "width_m": "field_width_m", "end_zone_m": "end_zone_depth_m", "center": "field_center",
            "open_length_m": "open_area_length_m", "open_width_m": "open_area_width_m", "border_m": "border_width_m",
            "hash_m": "hash_from_sideline_m", "line_m": "yard_line_width_m",
            "bearing": "field_bearing_deg", "level_m": "field_level_m", "markings": "NFL (rulebook decal); no soccer lines"},
  "stands": {"rim_side_m": "bowl_rim_height_m", "rim_end_m": "end_rim_height_m", "front_row_m": "front_row_from_sideline_m",
             "table": src(b["stands"], "m above ground: p90_m[band][sector], band_m bands outward from field_outline, sectors clockwise from north around the field center", PASDA,
                         f"Measured: 90th-percentile LiDAR height per band and compass sector, at least 8 cells (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, bowl.stands)."),
             "rake": src({k: v for k, v in b["profiles"].items()}, "m above ground per bin_m from the field center along each half-axis (long_pos toward field_bearing_deg)", PASDA,
                         f"Measured: 95th-percentile LiDAR height per 2 m bin within 3 m of each half-axis (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, bowl.profiles).")},
  "canopies": {"sides": "east and west (sideline) stands; end zones open", "source": SAH},
  "video_boards": {"north": "north_board_m", "south": "south_board_m"},
  "paint": {
   "fascia": "fascia",
   "suite": {"color": "suite_level",
             "min_rise_m": est(6.0, "m", "Deck fronts at least this tall are the suite level between the lower and upper decks (the LiDAR's step there is 9 to 10 m on the sidelines); shorter fronts are plain fascia."),
             "band_m": est(1.5, "m", "The light fascia band along the top of the suite level reads about 1 to 1.5 m in the reference photo (" + PH0 + "); drawn at 1.5 m so it survives at 0.2 m/px.")},
   "aisles": {"color": "aisle",
              "width_m": est(1.0, "m", "Aisle stairs read about 1 m wide in the reference photo (" + PH0 + "); also the thinnest mark that survives at 0.2 m/px."),
              "section_m": est(12.0, "m", "Seat sections between aisles: about 12 m along the rows in the reference photo (" + PH0 + "), scaled from the 100-yard field; about two dozen seats a row. No published figure.")},
   "exterior": {"kind": "x_panels",
                "module_m": est(7.5, "m", "Square X-braced panel module of the end walls: about four panels up the roughly 30 m south wall in the reference photo (" + PH0 + "); no published figure."),
                "member_m": est(1.0, "m", "Drawn width of the brace members, the thinnest mark that survives at 0.2 m/px; the members in the photo look about that or a little less."),
                "member_color": "x_brace"},
  },
  "windows": "none on the bowl (the v18 complaint); only the headhouse glass as detail paint",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Reference photo: Ron Reiring, CC BY 2.0, https://commons.wikimedia.org/wiki/File:Lincoln_Financial_Field_(Aerial_view).jpg"],
 "review": {"open_questions": ["No published stadium or canopy height was readable (a Turner Construction snippet says steel 'up to 250 feet above grade', unconfirmed); the LiDAR sets them.",
                               "Video-board mounting heights not found; Phase 1 can read them off the LiDAR at the north and south ends."]},
}
write(d)

d['dims']['front_row_from_sideline_m']['note'] += " The page's table compares the Vet and the Linc side by side ('120 ft ... 60 ft'); 60 ft is the Linc's column."
write(d)
