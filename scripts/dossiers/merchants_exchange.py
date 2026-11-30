"""Builds config/landmarks/merchants_exchange.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". William Strickland's Merchants' Exchange
(1832-34): a marble block with a half-round east end ringed by a Corinthian
colonnade, a hipped roof, a recessed west portico under a pediment, and the
round lantern after the Choragic Monument of Lysicrates.

Usage: uv run python scripts/dossiers/merchants_exchange.py
"""
import math

from shapely.geometry import Point, Polygon

from dossier_lib import *

slug = "merchants_exchange"
m = measure(slug)
HABS = "https://www.loc.gov/item/pa1045/"
HABS_N = "HABS PA-1028, Merchants' Exchange, measured drawings of 1954 (Library of Congress, public domain)"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/01001047_text"
NHL_N = "National Historic Landmark nomination, Merchants' Exchange"
P1 = ("https://commons.wikimedia.org/wiki/File:Merchants_Exchange_Building_from_Walnut_Street_"
      "(210adeec-1dd8-b71b-0b6c-161525b487b0).jpg")
PL = ("Scaled from HABS photo 19 (" + HABS + ", public domain) against the colonnade's roughly 73 ft cornice diameter; about +-15%. "
      "The 1954 drawings show the 1901 replacement lantern, not today's 1960s rebuild of the original.")
li = outline(m, "li", 101351)
h = li["heights"]
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
east = u if u[0] > 0 else (-u[0], -u[1])  # the long axis toward the half-round east end

R_ROOF = ft(36, 9.75)             # the half-round end's radius at the roof edge (HABS)
R_COLS = ft(33, 6)                # the column ring (estimate)
R_WALL = R_COLS - 1.6             # the curved wall behind the columns (estimate)
loc_ring = Polygon([to_m(p) for p in ring])
# The half-round end's center: R_ROOF in from the outline's east extreme on the long axis
ext = max((p[0] - cx) * east[0] + (p[1] - cy) * east[1] for p in loc_ring.exterior.coords)
c_half = (cx + east[0] * (ext - R_ROOF), cy + east[1] * (ext - R_ROOF))
center = to_ll(c_half)
# The block: the outline with the curved wall pulled in behind the colonnade
behind = Point(*c_half).buffer(R_ROOF + 2.0)
wall_disc = Point(*c_half).buffer(R_WALL, resolution=24)
west_side = loc_ring.difference(behind)
block_m = west_side.union(wall_disc.intersection(loc_ring)).buffer(0)
block_m = max(getattr(block_m, "geoms", [block_m]), key=lambda g: g.area)
block_ll = [to_ll(p) for p in list(block_m.exterior.coords)[:-1]]
block_ll.append(block_ll[0])
annulus_m = loc_ring.intersection(behind).difference(wall_disc).buffer(0)
annulus_ll = [to_ll(p) for p in list(max(getattr(annulus_m, "geoms", [annulus_m]), key=lambda g: g.area).exterior.coords)[:-1]]
annulus_ll.append(annulus_ll[0])
east_deg = bearing_of(east)
# The hipped roof covers the rectangle from the west front to the half-round's
# chord; a cone covers the half-round, rising to the lantern
west = min((p[0] - cx) * east[0] + (p[1] - cy) * east[1] for p in loc_ring.exterior.coords)
chord = ext - R_ROOF
hip_len = chord - west
hip_ll = rect_in(ring, hip_len, W, along=((west + chord) / 2) * (1.0 if east == tuple(u) else -1.0))

FLOOR2 = ft(14, 4)               # column base, second floor above west grade (HABS)
COL = ft(27)                     # estimate
CORNICE = ft(47)                 # estimate
LANT0 = ft(56)

d = {
 "slug": slug, "name": "Merchants' Exchange Building", "wikidata": "Q3642743", "kit": "colonnade_portico",
 "about": ("Strickland's exchange (1832-34): a block of blue-gray Pennsylvania marble with a half-round east end, 72 ft "
           "across, ringed at the second floor by eight Corinthian columns; a hipped metal roof; a recessed west portico "
           "on Third Street under a pediment; and the round lantern modeled on the Choragic Monument of Lysicrates. Plan "
           "sizes from the 1954 HABS drawings and the NHL nomination; the lantern's sizes are estimates scaled from a "
           "HABS photo of today's lantern (the drawings show the 1901 replacement)."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 101351 (131-33 S 3RD ST), about 48.3 x 30.7 m: the block with its half-round east end (HABS: 155 ft 6 1/2 in east-west).",
               "replaces": {"li_footprint_ids": [101351], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 101351"),
  "roof_m": lidar(h["p90_m"], "m above ground", slug, "90th-percentile surface height inside L&I 101351: the hipped roof"),
  "lantern_top_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside L&I 101351: the lantern (HABS photo scaling gives about 96 ft, 29.3 m, to the finial)"),
  "half_round_m": feet(72, 0, NHL, NHL_N + ": the semicircular east end, 72 ft in diameter."),
  "roof_radius_m": feet(36, 9.75, HABS, HABS_N + ": the half-round end's radius at the roof edge."),
  "floor2_m": feet(14, 4, HABS, HABS_N + ": the colonnade stands at the second floor, 14 ft 4 in above west grade."),
  "column_count": src(8, "columns", HABS, HABS_N + ": eight fluted Corinthian columns on the curve, plus two pilasters."),
  "column_height_m": est(round(COL, 3), "m", "About 27 ft, scaled off the HABS drawings (" + HABS + ") against their written dimensions."),
  "main_height_m": est(round(CORNICE, 3), "m", "Top of the cornice about 47 ft above grade, scaled off the HABS drawings."),
 },
 "colors": {
  "marble": {"rgb": [176, 180, 182], "estimate": True, "method": "report",
             "reason": "Blue-gray Pennsylvania (King of Prussia) marble, the capitals white Carrara (NHL). The reference photo (" + P1 + ") shows only faces in shade (a column reads 108,120,132), so this lit blue-gray is our pick."},
  "marble_shade": photo_color(slug, "1_wikimedia_commons.jpg", (783, 546, 856, 728), P1, "The curved wall behind the columns, in shade"),
  "glass": {"rgb": [48, 56, 64], "estimate": True, "method": "report",
            "reason": "The windows drawn dark; in the reference photo (" + P1 + ") they mirror the sky (89,135,177), which would read as blue walls."},
  "lantern": photo_color(slug, "1_wikimedia_commons.jpg", (783, 182, 856, 346), P1, "The lantern's marble"),
  "roof": aerial_color(m, "li", 101351, "The roof seen from above (lead-coated copper, tin-coated sheet metal since 1959, NHL)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(block_ll, "lon, lat", "The L&I outline with its half-round end pulled in to the curved wall behind the colonnade (radius about 31.9 ft: the 33.5 ft column ring less a column and a gap)."),
    "eave_m": "main_height_m", "wall_color": "marble", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.7, "m", "The cornice's projection (HABS: 119 ft 1 in at the cornice against 114 ft 1/2 in at the walls)."),
                "thick_m": est(1.0, "m", "Drawn thickness."), "color": "marble"},
    "facade": {"bay_m": feet(16, 2.5, HABS, HABS_N + ": the south front's five bays."),
               "window_color": "glass",
               "rows": [{"t0_m": est(5.2, "m", "Three-part second-floor windows about 14 ft wide and 11 1/4 ft tall, scaled off the HABS south elevation."),
                         "t1_m": est(round(5.2 + ft(11, 3), 3), "m", "Same source and scaling as the row's first value (the HABS drawings, " + HABS + ")."), "width_m": est(round(ft(14), 3), "m", "Same source and scaling as the row's first value (the HABS drawings, " + HABS + ").")},
                        {"t0_m": est(9.6, "m", "Third-floor windows about 8 ft tall, the same elevation."),
                         "t1_m": est(round(9.6 + ft(8), 3), "m", "Same source and scaling as the row's first value (the HABS drawings, " + HABS + ")."), "width_m": est(round(ft(14), 3), "m", "Same source and scaling as the row's first value (the HABS drawings, " + HABS + ").")}],
               "min_len_m": est(25.0, "m", "The long fronts.")}},
   {"type": "block", "outline": est(annulus_ll, "lon, lat", "The colonnade's entablature: the ring between the curved wall and the roof edge on the half-round end."),
    "z0_m": est(round(FLOOR2 + COL, 3), "m", "The column tops: the second floor plus the columns."), "eave_m": "main_height_m",
    "wall_color": "marble", "roof": {"form": "flat", "color": "roof"}},
   # Until Nov. 28 one distance-field hip covered the whole curved outline;
   # its triangles across the hips shaded as patches and the drawing
   # copied them. Now: exact planes over the rectangle, a cone over the curve
   {"type": "roof", "outline": est(hip_ll, "lon, lat", "The rectangle from the west front to the half-round's chord (the roof radius, 36 ft 9 3/4 in, HABS, in from the east extreme), the outline's full width."),
    "eave_m": "main_height_m",
    "roof": {"form": "hip_rect", "ridge_m": "roof_m", "color": "roof"}},
   {"type": "cone", "center": est(center, "lon, lat", "The half-round end's center, as the lantern's."),
    "z0_m": "main_height_m", "base_d_m": est(round(2 * R_ROOF, 3), "m", "The half-round's roof edge, twice the 36 ft 9 3/4 in radius (HABS)."),
    "top_d_m": est(round(ft(24), 3), "m", "Up to the lantern's base, about 24 ft across; " + PL),
    "top_m": est(round(LANT0, 3), "m", "The lantern's base, about 56 ft above grade; " + PL), "color": "roof"},
   {"type": "arc", "center": est(center, "lon, lat", "The half-round end's center: the roof radius (36 ft 9 3/4 in, HABS) in from the outline's east extreme on its long axis."),
    "radius_m": est(round(R_COLS, 3), "m", "The column ring's radius, about 33.5 ft (scaled off the HABS plan)."),
    "from_deg": est(round(east_deg - 80, 1), "degrees", "The colonnade sweeps the east half-round, inside its two end pilasters."),
    "to_deg": est(round(east_deg + 80, 1), "degrees", "Same source and scaling as the row's first value (the HABS drawings, " + HABS + ")."),
    "columns": "column_count", "column_d_m": est(0.95, "m", "Plinths 3 ft 11 in square (HABS); the shafts drawn about 3 ft 1 in."),
    "z0_m": "floor2_m", "column_top_m": est(round(FLOOR2 + COL, 3), "m", "The second floor plus the columns."), "color": "marble"},
   {"type": "portico", "block": src(0, "index", HABS, "The block above."),
    "face_deg": est(round((east_deg + 180) % 360, 1), "degrees", "The west front on Third Street."),
    "width_m": est(round(ft(61), 3), "m", "The pediment's span, about 61 ft, scaled off the HABS west elevation."),
    "depth_m": est(1.2, "m", "The four columns are set into a recess 10 ft 4 5/8 in deep (HABS); drawn just proud of the wall so they show."),
    "columns": src(4, "columns", HABS, HABS_N + ": four columns between end pilasters on the west front."),
    "column_d_m": est(0.9, "m", "Shafts 2 ft 8 in across (HABS); drawn at 0.9 m, the thinnest prism kept."),
    "z0_m": "floor2_m", "column_top_m": est(round(FLOOR2 + COL, 3), "m", "As the east colonnade."),
    "entablature_m": est(round(CORNICE - FLOOR2 - COL, 3), "m", "Column tops to the cornice."),
    "pediment_slope": est(round(math.tan(math.radians(18)), 3), "rise per run", "About 18 degrees, scaled off the HABS west elevation."),
    "color": "marble", "roof_color": "roof", "tympanum_color": "marble"},
   {"type": "lantern", "center": est(center, "lon, lat", "The lantern stands over the half-round end's center (HABS photo 19)."),
    "z0_m": est(round(LANT0, 3), "m", "Its base about 56 ft above grade; " + PL),
    "base_d_m": est(round(ft(24), 3), "m", "Base about 24 ft across; " + PL), "base_h_m": est(2.5, "m", "The base drum; " + PL),
    "ring_d_m": est(round(ft(15), 3), "m", "Column ring about 15 ft across; " + PL),
    "columns": est(6, "columns", "Count not published; six read in the photo (" + PL + ")."),
    "column_d_m": est(0.9, "m", "Drawn at 0.9 m, the thinnest prism kept (the real columns are thinner)."),
    "column_h_m": est(4.3, "m", "Column height; " + PL), "cornice_d_m": est(round(ft(20), 3), "m", "Cornice about 20 ft across; " + PL),
    "cornice_h_m": est(1.0, "m", "The cornice band; " + PL), "dome_h_m": est(2.5, "m", "The low dome and finial base; " + PL),
    "color": "lantern", "roof_color": "roof"},
  ],
  "windows": "detail paint (kit_params.parts facade): three-part windows on the second and third floors of the long fronts",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Measured drawings: " + HABS_N + ", " + HABS,
             "Reference photo: NPS photo / Wikimedia Commons, public domain, " + P1],
 "review": {"open_questions": ["Lantern: only 'a forty-five foot circular lantern' is published (NHL); sizes are photo estimates.",
                               "The colonnade's column height and diameter aren't published."]},
}
write(d)
