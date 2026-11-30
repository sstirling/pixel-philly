"""Builds config/landmarks/xfinity_mobile_arena.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/xfinity_mobile_arena.py
"""
from dossier_lib import *

slug = "xfinity_mobile_arena"
m = measure(slug)
FS = "https://www.xfinitymobilearena.com/assets/doc/Wells-Fargo-Center-Fact-Sheet-July-2016-1a9a11f87b.pdf"
REN = "https://www.xfinitymobilearena.com/news/detail/new-wells-fargo-center-building-renderings"
BROW = "https://www.acclaimlighting.com/blogs/projects/xfinity-mobile-arena"
FOX = "https://www.fox29.com/news/xfinity-mobile-arena-new-signage-added-facade-former-wells-fargo-center"
P0 = "https://commons.wikimedia.org/wiki/File:Wells_Fargo_Center_-_2019_OWL_Grand_Finals.jpg"
li = outline(m, "li", 60294)
b = m["bowl"]
roof = b["roof"]
short = [v for v in b["profiles"]["short"]["p95_m"] if v is not None]

d = {
 "slug": slug, "name": "Xfinity Mobile Arena (formerly Wells Fargo Center)", "wikidata": "Q818735", "kit": "arena_dome",
 "about": ("The Flyers' and 76ers' arena (1996), 3601 S. Broad St.: an oval-plan bowl under a white barrel roof whose "
           "edge the venue calls the 'eyebrow', wrapped in lower white, glass and tan-masonry blocks. No source "
           "publishes its height or plan, so the roof's size, axis, eave and crown are measured on the 2022 LiDAR: "
           "the roof runs flat along its long axis and curves across its width. The 2024 corner LED boards and the "
           "2025 Xfinity logo are dated facade details."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 60294 (3601 S BROAD ST, 'Wells Fargo Center'); OSM way 25312366 is the same building.",
               "replaces": {"li_footprint_ids": [60294], "osm_ways": [25312366]}},
 "dims": {
  "ground_navd88_m": lidar(b["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 60294"),
  "roof_top_height_m": lidar(b["crown_m"], "m above ground", slug, "99th percentile of the roof cells (the region above 70% of the outline's 99th-percentile height, flood-filled from the top)"),
  "eave_height_m": lidar(b["eave_m"], "m above ground", slug, "2nd percentile of the roof cells in the 3 m band along the roof rectangle's edge. "
                         f"The cross-section's end bins read {short[0]} and {short[-1]} m; the lower figure follows the rounded corners down"),
  "roof_length_m": lidar(roof["length_m"], "m", slug, "long side of the roof's minimum rotated rectangle"),
  "roof_width_m": lidar(roof["width_m"], "m", slug, "short side of the same rectangle"),
  "roof_bearing_deg": lidar(roof["bearing_deg"], "degrees clockwise from north", slug, "the roof's long axis"),
  "roof_center": lidar(roof["center_lonlat"], "lon, lat", slug, "center of the roof rectangle"),
  "roof_outline": lidar(b["roof_outline_lonlat"], "lon, lat", slug, "outline of the roof cells (the same region as the crown): their concave hull (ratio 0.02), "
                        "buffered half a cell; it keeps the roof's rounded corners, which the rectangle doesn't"),
  "roof_cross_section_m": src(b["profiles"]["short"], "m above ground per 2 m across the roof", PASDA,
                              f"Measured: 95th-percentile LiDAR height per bin within 3 m of the short axis (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, bowl.profiles.short). Along the long axis the roof is flat at about the crown height."),
  "led_board_height_m": feet(35, 0, REN, "Three exterior LED boards 'just under 35 feet in height' at the northeast and northwest corners and on the south facade (2023 release; lit April 8, 2024)."),
  "led_board_count": src(3, "count", REN),
 },
 "colors": {
  "roof": aerial_color(m, "li", 60294, "White roof from above"),
  "roof_side": photo_color(slug, "0_wikimedia_commons.jpg", (960, 240, 1280, 272), P0, "Roof seen from the side, evening light"),
  "masonry_block": photo_color(slug, "0_wikimedia_commons.jpg", (832, 448, 1056, 608), P0, "Tan masonry block on the west side, warmed by low sun; render it cooler"),
  "white_facade": photo_color(slug, "0_wikimedia_commons.jpg", (480, 368, 576, 400), P0, "White curved facade panels, in shade"),
  "glass": photo_color(slug, "0_wikimedia_commons.jpg", (384, 592, 576, 624), P0, "Glass band"),
  "logo": {"rgb": [104, 47, 210], "estimate": True, "method": "report",
           "reason": "FOX 29 (Aug. 14, 2025, " + FOX + ") describes the new facade logo as purple; no color value published, so this purple is our pick."},
 },
 "kit_params": {
  "roof": {"form": "vault on the measured roof outline, rising along the measured cross-section (LiDAR)", "length_m": "roof_length_m", "width_m": "roof_width_m",
           "bearing": "roof_bearing_deg", "center": "roof_center", "eave_m": "eave_height_m", "crown_m": "roof_top_height_m",
           "outline": "roof_outline",
           "edge": "the 'Brow' (" + BROW + "): a lit band along the roof edge"},
  "paint": {"brow_depth_m": est(3.0, "m", "Depth of the white fascia band under the roof edge, scaled from the reference photo "
                                "(" + P0 + ") against the measured 28.4 m eave; no published figure.")},
  "base": "lower blocks inside the L&I outline outside the roof rectangle stay as LiDAR parts",
  "replace": "inside_model",
  "windows": "glass bands and entries as detail paint; no window grid on the roof volume",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Jen Smith, CC BY 3.0, " + P0],
 "review": {"open_questions": ["No published height or plan dimensions; everything structural is measured.",
                               "The reference photo predates the 2024 LED boards and the 2025 Xfinity logo."]},
}
write(d)
