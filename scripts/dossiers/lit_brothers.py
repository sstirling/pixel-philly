"""Builds config/landmarks/lit_brothers.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". The Lit Brothers block (33 buildings,
1859-1918) on the north side of Market between 7th and 8th: one shared
roofline about 23 m high over fronts painted one light color, corner
pavilions with semi-octagonal bays and four floors of arched windows over
a dark storefront level, the taller 1917-18 building along 7th Street, and
the rooftop mesh LED screens (2015) at both corner pavilions. The Market
front faces north, away from the camera; the camera sees the 8th Street
(west) and Filbert Street (south) sides.

Heights are one datum: the 2022 LiDAR over the ring ground.

Usage: uv run python scripts/dossiers/lit_brothers.py
"""
from dossier_lib import *

slug = "lit_brothers"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0971/data/pa0971data.pdf"
HABS_N = "HABS PA-1438, Lits Department Store: Architectural Data Form, 1984 (Library of Congress, public domain)"
WHYY_SIGN = "https://whyy.org/articles/historical-commission-approves-lit-brothers-sign/"
P2 = "https://commons.wikimedia.org/wiki/File:Lit_Brothers_-_Philadelphia_(53573328522).jpg"
P0 = "https://commons.wikimedia.org/wiki/File:Lit_Brothers_from_7th_and_Market.jpg"
li = outline(m, "li", 13173)
h = li["heights"]
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
west = 1.0 if bearing_of(u) > 180 else -1.0          # +u toward 8th Street
v = (-u[1], u[0])
south = 1.0 if 90 < bearing_of(v) < 270 else -1.0    # +v toward Filbert Street
FLOOR = 4.1
STORE = 6.5
MESH = 0.8   # drawn depth of a screen (open mesh; thinner than a kept prism)


def strip(length, width, along, across, what):
    return est(rect_in(ring, round(length, 3), round(width, 3), along=along, across=across), "lon, lat", what)


d = {
 "slug": slug, "name": "Lit Brothers", "wikidata": "Q6647346", "kit": "block_detail",
 "about": ("The Lit Brothers department store block, Market to Filbert and 7th to 8th: 33 buildings of 1859-1918 with a "
           "common interior, 'Approx. 400' (fifty-bay front) X 350'; five, six and seven stories', flat roofs (HABS). The "
           "brick end pavilions with terra cotta and galvanized iron trim have semi-octagonal corner bays and four floors of "
           "round-arched windows over a tall storefront level; all the upper fronts are painted one light color. The 1917-18 "
           "building along 7th Street (buff brick) stands taller. Since 2015 mesh LED screens wrap the roofs of both corner "
           "pavilions. Heights and the screens' extents are LiDAR and aerial estimates (research notes)."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 13173 (701-39 MARKET ST, 'Market Place East Shopping Center'), about 123 x 109.5 m: the whole Lit block (HABS: about 400 x 350 ft). OSM way 332786660 and its parts cover the same ground.",
               "replaces": {"li_footprint_ids": [13173], "osm_ways": [332786660, 332786661, 354994841, 351509821]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 13173"),
  "roof_m": lidar(h["p50_m"], "m above ground", slug, "median surface height inside L&I 13173 (the shared roofline; research notes: 23.0-23.5 m along Market)"),
  "seventh_m": lidar(33.0, "m above ground", slug, "median surface height, 32-34 m, of the strip along 7th Street in profiles across L&I 13173 (the 1917-18 building, 10-34 N. Seventh, HABS)"),
  "seventh_width_m": est(16.0, "m", "The 7th Street strip's width in the same profiles (about 16 m from the east face)."),
  "seventh_length_m": est(85.0, "m", "From about 25 m north of Market to Filbert (research notes, LiDAR)."),
  "screen_top_m": est(30.3, "m", "The mesh screens about 7 m over the roof, top about 30 m: LiDAR maximum 30.6 m and a photo ratio in the CC BY 2.0 photo (research notes)."),
  "store_m": est(STORE, "m", "The tall storefront level, about 6.5 m, combined from the LiDAR roof and the photo count (research notes)."),
  "floor_height_m": est(FLOOR, "m", "About 13.5 ft: (23.3 m roof - about 6.5 m storefront level) / 4 arched floors (research notes)."),
 },
 "colors": {
  "paint": photo_color(slug, "2_wikimedia_commons.jpg", (1056, 640, 1216, 832), P2, "The 7th Street pavilion's painted front, lit"),
  "paint_shade": {"rgb": [196, 194, 186], "estimate": True, "method": "report", "reason": "The painted fronts in shade, for cornice bands (a drawing cue, our pick)."},
  "store": photo_color(slug, "2_wikimedia_commons.jpg", (1280, 1024, 1472, 1104), P2, "The storefront level's dark bronze-colored metal and glass", drop_dark=0.0),
  "buff": {"rgb": [196, 176, 140], "estimate": True, "method": "report", "reason": "The 1917-18 building's buff brick (HABS: 'Reinforced concrete and buff brick'); our pick."},
  "mesh": {"rgb": [86, 88, 92], "estimate": True, "method": "report", "reason": "The dark gray mesh screens by day (the CC BY 2.0 photo, " + P2 + "); our pick."},
  "window": {"rgb": [48, 50, 56], "estimate": True, "method": "report", "reason": "Dark window openings; our pick."},
  "roof": aerial_color(m, "li", 13173, "The roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "roof_m", "wall_color": "paint", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.8, "m", "The fronts' cornices; drawn as a slab for the shadow line."), "thick_m": est(1.0, "m", "Drawn thickness."), "color": "paint"},
    "facade": {"bay_m": est(2.8, "m", "About 11 arched windows per floor on the 8th Street pavilion's west face (research notes, HABS photo PA-1438-1)."),
               "window_color": "window",
               "rows": [{"t0_m": est(round(STORE + k * FLOOR + 0.7, 3), "m", f"Arched floor {k + 1} of four over the storefront level (research notes)."),
                         "t1_m": est(round(STORE + k * FLOOR + 3.4, 3), "m", "The window's round head under the floor's cornice band."), "shape": "arch",
                         "width_m": est(1.6, "m", "About 1.6 m, from the photo count over the pavilion's width.")} for k in range(4)],
               "bands": [{"t0_m": est(0.0, "m", "The storefront level: dark piers, metal and glass, a continuous fascia (research notes)."), "t1_m": "store_m", "color": "store"},
                         *[{"t0_m": est(round(STORE + k * FLOOR - 0.3, 3), "m", "A cornice band dividing the arched floors (research notes)."),
                            "t1_m": est(round(STORE + k * FLOOR + 0.3, 3), "m", "About 0.6 m, the thinnest line kept."), "color": "paint_shade"} for k in range(1, 4)]],
               "min_len_m": est(30.0, "m", "The long fronts.")}},
   {"type": "block", "outline": strip(16.0, 85.0, -west * (L / 2 - 8.0), south * (W / 2 - 42.5),
                                      "The 7th Street building (1917-18): seventh_width_m from the east face, seventh_length_m from Filbert north."),
    "eave_m": "seventh_m", "wall_color": "buff", "roof": {"form": "flat", "color": "roof"}},
   # The mesh screens (research notes, from the 2024 aerial, +-5 m): west, about 27 m along 8th and 50 m along Market;
   # east, about 26 m along 7th and 25 m along Market
   {"type": "block", "outline": strip(MESH, 27.0, west * (L / 2 - MESH / 2), -south * (W / 2 - 13.5), "The west screen's 8th Street leg, about 27 m from Market (aerial)."),
    "z0_m": "roof_m", "eave_m": "screen_top_m", "wall_color": "mesh", "roof": {"form": "flat", "color": "mesh"}},
   {"type": "block", "outline": strip(50.0, MESH, west * (L / 2 - 25.0), -south * (W / 2 - MESH / 2), "The west screen's Market leg, about 50 m from 8th (aerial)."),
    "z0_m": "roof_m", "eave_m": "screen_top_m", "wall_color": "mesh", "roof": {"form": "flat", "color": "mesh"}},
   {"type": "block", "outline": strip(MESH, 26.0, -west * (L / 2 - MESH / 2), -south * (W / 2 - 13.0), "The east screen's 7th Street leg, about 26 m from Market (aerial)."),
    "z0_m": "roof_m", "eave_m": "screen_top_m", "wall_color": "mesh", "roof": {"form": "flat", "color": "mesh"}},
   {"type": "block", "outline": strip(25.0, MESH, -west * (L / 2 - 12.5), -south * (W / 2 - MESH / 2), "The east screen's Market leg, about 25 m from 7th (aerial)."),
    "z0_m": "roof_m", "eave_m": "screen_top_m", "wall_color": "mesh", "roof": {"form": "flat", "color": "mesh"}},
  ],
  "windows": "detail paint (kit_params.parts facade): four floors of arched windows over a dark storefront band, with cornice bands between the floors",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Data form and photos: " + HABS_N + ", https://www.loc.gov/item/pa0971/",
             "Reference photos: ajay_suresh / Wikimedia Commons, CC BY 2.0, " + P2 + "; grenavitar / Wikimedia Commons, CC0, " + P0],
 "review": {"open_questions": ["The Filbert Street (south) side, which the camera sees, isn't described in any source; it gets the pavilions' arched-window pattern, a guess.",
                               "The center buildings' individual fronts (8 or 9 campaigns, some cast iron: sources conflict) and the semi-octagonal corner bays aren't modeled.",
                               "The mesh screens' sizes are aerial estimates (+-5 m); the west Market leg's 50 m conflicts with the unlit middle 250 ft (" + WHYY_SIGN + ")."]},
}
write(d)
