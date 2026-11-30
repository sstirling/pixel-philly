"""Builds config/landmarks/independence_hall.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Independence Hall (1732-56; William
Strickland's steeple, 1828): the brick main block under a gable roof cut by a
copper deck with a balustrade between paired chimneys, the brick tower on the
south (Independence Square) face, and the painted wood steeple above it: a
clock stage with dials on each face, a balustrade deck, a small square stage,
the octagonal belfry, an ogee dome, a small lantern and the spire. The L&I
footprint also holds the two arcades and the east and west wings, so they are
modeled too, simply. The camera, from the southwest, sees the south face, the
tower and the west wing and arcade.

Heights are above grade at the south door. The HABS section (sheet 22) uses
its own datum, on which grade is 1 ft 2 1/4 in, so every written level is
converted by subtracting that; LiDAR heights (above the ground ring around
the footprint) are used only as cross-checks, never mixed into a rise (the
Girard lesson, docs/landmarks.md).

Usage: uv run python scripts/dossiers/independence_hall.py
"""
import math

from dossier_lib import *

slug = "independence_hall"
m = measure(slug)
HABS = "https://www.loc.gov/item/pa0939/?fo=json"
HABS_N = "HABS PA-1430, Independence Hall, measured drawings 1985-90 (Library of Congress, public domain)"
S9 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00009a.tif"
S12 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00012a.tif"
S13 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00013a.tif"
S15 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00015a.tif"
S18 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00018a.tif"
S19 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00019a.tif"
S21 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00021a.tif"
S22 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0939/sheet/00022a.tif"
NPS = "https://home.nps.gov/inde/learn/historyculture/places-independencehall-architecture.htm"
P1 = "https://commons.wikimedia.org/wiki/File:Independence_Hall_with_reconstructed_clock.JPG_(cb918502-896a-44b4-85e8-a67b4f922832).JPG"
SC = ("Measured on HABS sheet {} (" + "{}" + ") calibrated at 74.95 px/ft on sheet 22's written level marks (research notes, "
      "research_batch3_independence_carpenters.md); about +-0.5 ft.")


def sc(sheet, url, extra=""):
    return SC.format(sheet, url) + (" " + extra if extra else "")


DATUM = ft(1, 2.25)                 # grade on the sheet 22 datum


def lvl(f, i, what):
    """A sheet 22 level, converted from its datum to height above grade."""
    return src(r(ft(f, i) - DATUM), "m above grade", S22,
               f"{HABS_N}, sheet 22 (transverse section): '{what}' at {f}'-{i}\" on the section's datum, on which grade at the "
               f"south door is 1'-2 1/4\"; converted to height above grade.")


li = outline(m, "li", 101330)
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)

# Positions in the L&I outline's own axes (s along its 84 m east-west length,
# t across, +t north; rect_in's along/across). The outline's main block runs
# s -16.5..16.6 with its south wall at t -3.2, where the tower's 9.5 m
# projection begins (HABS: 30'-11 3/4"); the wings' outer walls sit about
# 0.5 m inside the outline's ends (the outline follows their roofs' eaves:
# HABS roof 51'-2" over walls 47'-9 3/4").
MAIN_L, MAIN_W = ft(106, 10.5), ft(44, 6)   # the 44'-5" and 44'-7 1/4" end depths averaged
MAIN_S0 = -3.2
MAIN_C = (0.05, MAIN_S0 + MAIN_W / 2)
TOW_W, TOW_P = ft(34, 2.125), ft(30, 11.75)
TOW_TOP = ft(35, 8)                 # the brick tower's top outline (sheet 13, level 4)
TOW_D = TOW_TOP                     # the square tower above the roof reaches into the main block
TOW_C = (-0.15, MAIN_S0 - TOW_P + TOW_D / 2)
main = rect_in(ring, r(MAIN_L), r(MAIN_W), along=MAIN_C[0], across=MAIN_C[1])
tower = rect_in(ring, r(TOW_W), r(TOW_D), along=TOW_C[0], across=TOW_C[1])
center = rect_in(ring, 0.01, 0.01, along=TOW_C[0], across=TOW_C[1])[0]   # the steeple's axis
FACE = r(bearing_of(u) + 90.0, 1)  # the steeple's south face normal (the grid is turned about 10 degrees)
WING_L, WING_W = ft(47, 9.75), ft(29, 5.75)
main_w, main_e = MAIN_C[0] - MAIN_L / 2, MAIN_C[0] + MAIN_L / 2
wing_w_out, wing_e_out = -42.3 + 0.51, 41.3 - 0.51
wings = {"west": rect_in(ring, r(WING_L), r(WING_W), along=wing_w_out + WING_L / 2, across=7.65),
         "east": rect_in(ring, r(WING_L), r(WING_W), along=wing_e_out - WING_L / 2, across=7.8)}
arcades = {"west": rect_in(ring, r(wing_w_out + WING_L - main_w) * -1, 4.1, along=(main_w + wing_w_out + WING_L) / 2, across=8.85),
           "east": rect_in(ring, r(wing_e_out - WING_L - main_e), 4.0, along=(main_e + wing_e_out - WING_L) / 2, across=8.8)}
DECK_W = 5.8
deck = rect_in(ring, r(MAIN_L), DECK_W, along=MAIN_C[0], across=MAIN_C[1])
bal = {k: rect_in(ring, r(MAIN_L - 2 * 2.0), 0.35, along=MAIN_C[0], across=MAIN_C[1] + sgn * (DECK_W / 2 - 0.175)) for k, sgn in (("south", -1), ("north", 1))}
chim = {k: rect_in(ring, 1.2, 6.0, along=MAIN_C[0] + sgn * (MAIN_L / 2 - 0.9), across=MAIN_C[1]) for k, sgn in (("west", -1), ("east", 1))}
pillar = rect_in(ring, 0.8, 2.7, along=main_w - 0.4, across=MAIN_C[1] - 1.5)

TRACE = "Placed in the L&I outline's own axes: the outline's main block, tower and wing edges (scripts/dossiers/independence_hall.py), with HABS's written sizes."

d = {
 "slug": slug, "name": "Independence Hall", "wikidata": "Q390028", "kit": "steeple_block",
 "about": ("Independence Hall on Chestnut Street (1732-56), its front north on Chestnut and its brick tower on the south face "
           "toward Independence Square, under William Strickland's 1828 painted wood steeple: clock stage, balustrade deck, "
           "small square stage, octagonal belfry, ogee dome, lantern and spire, 167 ft 5 in above grade (HABS). The main block's "
           "gable roof is cut by a copper deck with a balustrade between paired chimneys. The L&I footprint also covers the two "
           "arcades and the east and west wings, modeled simply. Sizes and levels from the HABS PA-1430 measured drawings; "
           "the profile heights are measured off the scaled HABS elevations."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 101330 (520 CHESTNUT ST): the main block, the tower, both arcades and both wings, about 84 x 25.5 m along its axes. OSM way 25271595 outlines the same complex; its building:parts are listed below.",
               "replaces": {"li_footprint_ids": [101330],
                            "osm_ways": [25271595, 335689527, 335689537, 335689528, 335689529, 335689530, 335689532, 335689536,
                                         336004603, 335689535, 335689534, 335689531, 335689533]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 101330"),
  "main_length_m": feet(106, 10.5, S9, HABS_N + ", sheet 9 (first floor plan): '106'-10 1/2\"' along the north face."),
  "main_depth_m": est(r(MAIN_W), "m", "The written end depths, 44'-5\" (west) and 44'-7 1/4\" (east), averaged (HABS sheet 9, " + S9 + "; the building is out of square)."),
  "tower_width_m": feet(34, 2.125, S9, HABS_N + ", sheet 9: the tower base 34'-2 1/8\" east to west."),
  "tower_projection_m": feet(30, 11.75, S9, HABS_N + ", sheet 9: the tower projects 30'-11 3/4\" south of the main block (west side)."),
  "tower_top_width_m": feet(35, 8, S13, HABS_N + ", sheet 13 (tower plans): level 4, the brick tower's top outline, 35'-7 3/4\" x 35'-8 1/8\"."),
  "eave_m": est(r(ft(40.0)), "m", sc(18, S18, "The main cornice's top, 40.0 ft (level 2, the attic floor, is 40.25 ft).")),
  "deck_m": est(r(ft(49.8)), "m", sc(18, S18, "The low-slope copper deck's edge, about 49.4-50.1 ft; about 27 degrees on the west rake (sheet 19).")),
  "deck_width_m": est(DECK_W, "m", "The deck about 18.9 ft across north to south, scaled on HABS sheet 12 (" + S12 + ")."),
  "balustrade_m": est(r(ft(53.3)), "m", sc(18, S18, "The roof balustrade's top.")),
  "chimney_m": est(r(ft(60.1)), "m", sc(18, S18, "The chimney tops; each end's pair is joined by a brick screen about 19.6 ft wide.")),
  "chimney_base_m": est(r(ft(44.0)), "m", "Where the chimney screen meets the roof slope, at the gable end; drawn from inside the roof."),
  "tower_top_m": lvl(69, 11, "LEVEL 4"),
  "tower_cap_m": est(r(ft(70.6)), "m", sc(18, S18, "The top of the brick tower's hipped deck.")),
  "clock_stage_m": est(r(ft(76.0)), "m", sc(18, S18, "The plinth's top and the clock stage's foot (level 5, the stage's floor, is 78.15 ft).")),
  "clock_stage_top_m": lvl(95, 2.5, "LEVEL 6"),
  "clock_stage_width_m": feet(25, 2.25, S13, HABS_N + ", sheet 13: level 5, the clock stage, 25'-2 1/4\" x 25'-0 3/8\" with its corner pilasters."),
  "deck2_width_m": feet(26, 8, S13, HABS_N + ", sheet 13: level 6, the balustrade deck, 26'-8\" x 26'-9 3/4\"."),
  "balustrade2_m": est(r(ft(97.5)), "m", sc(18, S18, "The clock stage's balustrade top.")),
  "clock_center_m": est(r(ft(84.3)), "m", sc(18, S18, "The clock's center on the south face; the same on the west face (sheet 19).")),
  "clock_d_m": est(r(ft(9.75)), "m", sc(18, S18, "The dial's outer ring about 9.7-9.8 ft across, inside a carved wreath.")),
  "small_stage_width_m": feet(18, 1.25, S13, HABS_N + ", sheet 13: level 7, the small square stage, 18'-1 1/4\" x 18'-1 1/2\"."),
  "small_stage_top_m": lvl(106, 5.5, "LEVEL 7"),
  "belfry_top_m": est(r(ft(119.2)), "m", sc(18, S18, "The octagonal belfry's cornice top (level 8 is 117.15 ft).")),
  "belfry_d_m": est(r(ft(16.1) / math.cos(math.pi / 8)), "m", sc(18, S18, "Across the belfry's pilasters about 16.1 ft in elevation (flat to flat), so about 17.4 ft across the corners of the octagon.")),
  "dome_top_m": lvl(129, 9.125, "LEVEL 9"),
  "lantern_d_m": est(r(ft(5.6) / math.cos(math.pi / 8)), "m", sc(18, S18, "The small octagonal lantern about 5.6 ft wide (flat to flat).")),
  "lantern_top_m": est(r(ft(134.5)), "m", sc(18, S18, "The lantern's top, under its small dome.")),
  "cap_top_m": est(r(ft(140.0)), "m", sc(18, S18, "The lantern cap's top, where the spire begins.")),
  "cap_d_m": est(r(ft(7.6)), "m", sc(18, S18, "The lantern's cornice about 7.6 ft wide.")),
  "height_total_m": lvl(168, 7.25, "TOP OF SPIRE"),
  "wing_eave_m": est(r(ft(20, 5.375)), "m", "'20'-5 3/8\" ATTIC FLOOR' above the wing's first floor (HABS sheet 21, " + S21 + "), about the eave, "
                                             "taken as above grade: the wing's doors open at grade (the NPS reference photo)."),
  "wing_ridge_m": est(r(ft(29, 5.5)), "m", "'29'-5 1/2\" PEAK OF ROOF' above the wing's first floor (HABS sheet 21, " + S21 + "), taken as above grade as the eave."),
  "wing_length_m": feet(47, 9.75, S15, HABS_N + ", sheet 15: the west wing's walls 47'-9 3/4\" x 29'-5 3/4\"; the east wing mirrors it."),
  "wing_width_m": feet(29, 5.75, S15, HABS_N + ", sheet 15."),
  "arcade_eave_m": est(5.0, "m", "The arcades' cornice a little below the wings' (the NPS reference photo, " + P1 + "); our estimate."),
  "arcade_ridge_m": est(r(ft(22.6)), "m", sc(21, S21, "The arcade's hipped roof apex about 22.6 ft.")),
  "bay_m": est(r(ft(6, 0.5) + ft(5, 6)), "m", "Window axes about 11.5 ft apart: windows 6'-0 1/2\" wide between 5'-6\" piers (HABS sheet 9, " + S9 + ")."),
  "clock_pillar_m": est(r(ft(51.0)), "m", sc(19, S19, "The west wall's stone tall-case clock pillar, to the top of its pediment.")),
  "clock_pillar_dial_m": est(r(ft(42.8)), "m", sc(19, S19, "The pillar clock's dial center; its dial about 8.2 ft across.")),
  "lidar_top_m": lidar(li["heights"]["max_m"], "m above ground", slug, "maximum surface height inside L&I 101330 (the spire; HABS gives 51.03 m above grade)"),
 },
 "colors": {
  "brick": photo_color(slug, "1_wikimedia_commons.jpg", (660, 765, 690, 790), P1, "The main block's red brick between the south-face windows, lit"),
  "trim": photo_color(slug, "1_wikimedia_commons.jpg", (700, 595, 780, 610), P1, "The roof balustrade's white paint"),
  "wood": photo_color(slug, "1_wikimedia_commons.jpg", (812, 495, 826, 545), P1, "The steeple's painted wood clock stage, off-white"),
  "dome": photo_color(slug, "1_wikimedia_commons.jpg", (860, 380, 905, 395), P1, "The belfry's ogee dome (cedar shakes, HABS)"),
  "dial": {"rgb": [236, 234, 224], "estimate": True, "method": "report",
           "reason": "The clock dial: 'CLOCK FACE: GLASS' (HABS sheet 22), white in the reference photo; too small to sample cleanly, so our pick."},
  "gilt": {"rgb": [196, 160, 84], "estimate": True, "method": "report",
           "reason": "The spire, ball and vane read gold or bronze in the NPS photos (research notes); no written color, our pick."},
  "stone": {"rgb": [150, 146, 136], "estimate": True, "method": "report",
            "reason": "The soapstone clock pillar and the tower's gray stone quoins in the reference photo; our pick."},
  "window": {"rgb": [44, 40, 40], "estimate": True, "method": "report", "reason": "Dark window glass; our pick."},
  "roof": aerial_color(m, "li", 101330, "The roofs seen from above (cedar shakes and the copper deck, HABS)"),
 },
 "kit_params": {
  "parts": [
   # 0 the main block
   {"type": "block", "outline": est(main, "lon, lat", "The main block, main_length_m by main_depth_m. " + TRACE),
    "eave_m": "eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "deck_m", "axis": "long", "color": "roof", "gable_color": "brick",
             "run_m": est(r((MAIN_W - DECK_W) / 2), "m", "Each slope rises from the eave to the deck's edge: half of main_depth_m less deck_width_m. "
                          "With deck_m that is about 37 degrees, steeper than the 25-30 degrees read off the west rake (sheet 19); the plan and "
                          "elevation measurements are kept and the difference is an open question."),
             "top_color": "roof",
             "paint": {"eave": {"w_m": est(1.0, "m", "The carved wooden cornice's shadow on the slope (NPS: 'a carved wooden cornice'), a drawing cue."), "color": "trim"}}},
    "cornice": {"depth_m": est(0.6, "m", "The cornice's projection, drawn as a slab for its shadow line."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "trim"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [{"t0_m": est(r(ft(5.4)), "m", sc(18, S18, "First-floor sills.")), "t1_m": est(r(ft(15.0)), "m", sc(18, S18, "First-floor heads.")),
                         "width_m": feet(6, 0.5, S9, HABS_N + ", sheet 9: the south-face window openings, 6'-0 1/2\".")},
                        {"t0_m": est(r(ft(26.3)), "m", sc(18, S18, "Second-floor sills.")), "t1_m": est(r(ft(35.9)), "m", sc(18, S18, "Second-floor heads.")),
                         "width_m": feet(6, 0.5, S9, HABS_N + ", sheet 9.")}],
               "surround": {"width_m": est(0.25, "m", "The white-painted wood frames and sash around each window (HABS sheet 18: 'WOOD FRAMES, TRIM, AND SASH'), a drawing cue."), "color": "trim"},
               "min_len_m": est(20.0, "m", "Only the 32.6 m south face; the west gable wall has no upper windows (sheet 19) and carries the clock pillar.")}},
   # 2-3 the balustrade along the deck's edges, between the chimneys
   *[{"type": "block", "outline": est(bal[k], "lon, lat", "The painted wood balustrade along the deck's " + k + " edge, between the chimney screens (NPS: 'a wooden balustrade stretching between the chimneys on the roof')."),
      "z0_m": est(r(ft(49.8) - 0.3), "m", "From the deck."), "eave_m": "balustrade_m", "wall_color": "trim", "roof": {"form": "flat", "color": "trim"}}
     for k in ("south", "north")],
   # 4-5 the chimney screens at the gable ends
   *[{"type": "block", "outline": est(chim[k], "lon, lat", "The " + k + " end's paired chimneys and the brick screen joining them, about 19.6 ft wide, scaled on HABS sheet 19 (" + S19 + ")."),
      "z0_m": "chimney_base_m", "eave_m": "chimney_m", "wall_color": "brick", "roof": {"form": "flat", "color": "brick"},
      "facade": {"bay_m": est(2.0, "m", "The screen's three arched openings (sheet 19), spaced across it."), "window_color": "window",
                 "rows": [{"t0_m": est(1.0, "m", "Above the roof slope; scaled on sheet 19."), "t1_m": est(3.4, "m", "Under the cap; same sheet."), "shape": "arch",
                           "width_m": est(1.0, "m", "The arched openings about 3-4 ft wide; same sheet.")}],
                 "min_len_m": est(5.0, "m", "The screen's broad faces.")}}
     for k in ("west", "east")],
   # 6 the brick tower
   {"type": "block", "outline": est(tower, "lon, lat", "The brick tower, tower_width_m wide, from tower_projection_m south of the main block back to the tower_top_width_m square above the roof. " + TRACE),
    "eave_m": "tower_top_m", "wall_color": "brick",
    "roof": {"form": "hip_rect", "ridge_m": "tower_cap_m", "run_m": est(1.0, "m", "The brick tower's low hipped deck (sheet 13: 'hipped deck with urn pedestals'), drawn about 1 m deep."),
             "color": "roof", "top_color": "roof"},
    "cornice": {"depth_m": est(0.5, "m", "The top cornice's projection (sheet 13: level 4 outline wider than the base)."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "trim"},
    "facade": {"bay_m": est(r(TOW_W), "m", "One axis per tower face: the door, the Palladian window and the windows above stand on the center line (sheets 18-19)."),
               "window_color": "window",
               "rows": [{"t0_m": est(r(ft(5.0)), "m", sc(19, S19, "The tower's first window (the south door below the Palladian window: 4'-8 1/4\" wide, sheet 9).")),
                         "t1_m": est(r(ft(15.2)), "m", sc(19, S19)), "width_m": feet(6, 0.5, S9, HABS_N + ", sheet 9: drawn as wide as the main windows.")},
                        {"t0_m": est(r(ft(22.0)), "m", sc(18, S18, "The Palladian window's center light, arched to about 32.5 ft.")),
                         "t1_m": est(r(ft(32.5)), "m", sc(18, S18)), "shape": "arch", "width_m": est(1.8, "m", sc(18, S18, "The center light."))},
                        {"t0_m": est(r(ft(55.0)), "m", sc(18, S18, "Stage 3's tall window with its mask keystone.")),
                         "t1_m": est(r(ft(66.0)), "m", sc(18, S18)), "shape": "arch", "width_m": est(1.8, "m", sc(18, S18))}],
               "clock": [{"d_m": est(r(ft(7.3)), "m", sc(18, S18, "The oculus with its stone surround on brick stage 2, about 7.3 ft across, drawn as a light disc.")),
                          "t_m": est(r(ft(47.3)), "m", sc(18, S18, "The oculus's center.")), "color": "trim"}],
               "min_len_m": est(8.0, "m", "The tower's faces.")}},
   # 7 the clock stage (with its plinth)
   {"type": "block", "outline": est(square_at(center, r(ft(25, 2.25))), "lon, lat", "The clock stage, clock_stage_width_m square, on the tower's axis (drawn north-aligned; the grid's 10 degree turn is under a pixel at this size)."),
    "z0_m": "tower_cap_m", "eave_m": "clock_stage_top_m", "wall_color": "wood", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(r((ft(26, 8) - ft(25, 2.25)) / 2), "m", "Out to the level 6 deck's outline (deck2_width_m)."), "thick_m": est(0.6, "m", "Drawn thickness."), "color": "wood"},
    "parapet": {"height_m": est(r(ft(97.5) - ft(95, 2.5) + DATUM), "m", "The balustrade, deck to top (balustrade2_m)."), "color": "trim"},
    "facade": {"bay_m": est(r(ft(25, 2.25)), "m", "One dial centered on each face of the stage."), "window_color": "window", "rows": [],
               "clock": [{"d_m": "clock_d_m", "t_m": est(r(ft(84.3) - ft(70.6)), "m", "clock_center_m above the stage's foot (tower_cap_m)."), "color": "dial"}],
               "min_len_m": est(6.0, "m", "The stage's faces.")}},
   # 8 the small square stage
   {"type": "block", "outline": est(square_at(center, r(ft(18, 1.25))), "lon, lat", "The small square stage, small_stage_width_m square, on the tower's axis."),
    "z0_m": "clock_stage_top_m", "eave_m": "small_stage_top_m", "wall_color": "wood", "roof": {"form": "flat", "color": "roof"}},
   # 9 the octagonal belfry
   {"type": "block", "outline": est(ngon_at(center, r(ft(16.1) / math.cos(math.pi / 8)), 8), "lon, lat", "The octagonal belfry, belfry_d_m across its corners, on the tower's axis."),
    "z0_m": "small_stage_top_m", "eave_m": "belfry_top_m", "wall_color": "wood", "roof": {"form": "flat", "color": "dome"},
    "facade": {"bay_m": est(1.9, "m", "One arched opening per face of the octagon (sheet 18)."), "window_color": "window",
               "rows": [{"t0_m": est(0.8, "m", sc(18, S18, "The belfry's arched openings, from about 107 ft.")), "t1_m": est(3.6, "m", sc(18, S18, "To about 116 ft.")),
                         "shape": "arch", "width_m": est(1.0, "m", sc(18, S18, "About 3.3 ft wide."))}],
               "min_len_m": est(1.5, "m", "Each face of the octagon, about 2 m.")}},
   # 10 the ogee dome
   {"type": "cone", "center": est(center, "lon, lat", "The steeple's axis."), "z0_m": "belfry_top_m", "base_d_m": "belfry_d_m",
    "top_d_m": "lantern_d_m", "top_m": "dome_top_m", "color": "dome", "sides": src(8, "count", S13, HABS_N + ", sheet 13: the octagonal dome base."),
    "face_deg": est(FACE, "degrees", "Square to the tower's south face.")},
   # 11 the lantern
   {"type": "cone", "center": est(center, "lon, lat", "The steeple's axis."), "z0_m": "dome_top_m", "base_d_m": "lantern_d_m",
    "top_d_m": "lantern_d_m", "top_m": "lantern_top_m", "color": "wood", "sides": src(8, "count", S18, HABS_N + ", sheet 18: the small octagonal lantern."),
    "face_deg": est(FACE, "degrees", "Square to the tower's south face.")},
   # 12 the lantern cap
   {"type": "cone", "center": est(center, "lon, lat", "The steeple's axis."), "z0_m": "lantern_top_m", "base_d_m": "cap_d_m",
    "top_d_m": est(0.6, "m", "The cap's top, where the spire begins."), "top_m": "cap_top_m", "color": "dome",
    "sides": src(8, "count", S18, HABS_N + ", sheet 18."), "face_deg": est(FACE, "degrees", "Square to the tower's south face.")},
   # 13 the spire, ball and vane, to the written top
   {"type": "cone", "center": est(center, "lon, lat", "The steeple's axis."), "z0_m": "cap_top_m", "base_d_m": est(0.6, "m", "The spire's foot, as the cap's top."),
    "top_d_m": est(0.0, "m", "A point: the shingled spire, ball and vane drawn as one taper to the written top."), "top_m": "height_total_m", "color": "gilt",
    "sides": src(8, "count", S18, HABS_N + ", sheet 18: 'shingled, octagonal taper'."), "face_deg": est(FACE, "degrees", "Square to the tower's south face.")},
   # 14 the west wall's tall-case clock pillar
   {"type": "block", "outline": est(pillar, "lon, lat", "The stone tall-case clock pillar on the west gable wall, near its south end (sheet 19), about 2.7 m wide (its clock head) and 0.8 m deep; our estimate."),
    "eave_m": "clock_pillar_m", "wall_color": "stone", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(2.7, "m", "One dial on the pillar's west face."), "window_color": "window", "rows": [],
               "clock": [{"d_m": est(r(ft(8.2)), "m", sc(19, S19, "The pillar clock's dial about 8.2 ft across.")), "t_m": "clock_pillar_dial_m", "color": "dial"}],
               "min_len_m": est(2.5, "m", "The pillar's west face.")}},
   # 15-18 the wings and arcades
   *[{"type": "block", "outline": est(wings[k], "lon, lat", "The " + k + " wing, wing_length_m by wing_width_m, its outer wall 0.5 m inside the L&I outline's end (the roof's overhang). " + TRACE),
      "eave_m": "wing_eave_m", "wall_color": "brick",
      "roof": {"form": "hip_rect", "ridge_m": "wing_ridge_m", "color": "roof"},
      "cornice": {"depth_m": est(0.4, "m", "The wing's cornice, drawn as a slab."), "thick_m": est(0.5, "m", "Drawn thickness."), "color": "trim"},
      "facade": {"bay_m": est(2.4, "m", "Six bays along the wing's 14.6 m (sheet 21: six bays on the north face)."), "window_color": "window",
                 "rows": [{"t0_m": est(1.0, "m", "First-floor windows, scaled by eye from the NPS reference photo."), "t1_m": est(2.9, "m", "Same photo."), "width_m": est(1.2, "m", "Same photo.")},
                          {"t0_m": est(3.9, "m", "Second-floor windows, same photo."), "t1_m": est(5.5, "m", "Same photo."), "width_m": est(1.2, "m", "Same photo.")}],
                 "surround": {"width_m": est(0.2, "m", "White window frames, a drawing cue."), "color": "trim"},
                 "min_len_m": est(8.0, "m", "The wing's walls.")}} for k in ("west", "east")],
   *[{"type": "block", "outline": est(arcades[k], "lon, lat", "The " + k + " arcade between the main block and the wing, about 4 m deep as the L&I outline. " + TRACE),
      "eave_m": "arcade_eave_m", "wall_color": "brick",
      "roof": {"form": "hip_rect", "ridge_m": "arcade_ridge_m", "color": "roof"},
      "facade": {"bay_m": est(3.3, "m", "Three round arches along the arcade (sheet 21)."), "window_color": "window",
                 "rows": [{"t0_m": est(0.0, "m", "The open arches from the ground (sheet 21; the NPS photo)."), "t1_m": est(4.2, "m", "Up to the arches' crowns; same photo."),
                           "shape": "arch", "width_m": est(2.3, "m", "Same photo.")}],
                 "min_len_m": est(8.0, "m", "The arcade's long faces.")}} for k in ("west", "east")],
  ],
  "windows": "detail paint (kit_params.parts facade): two rows of white-framed windows on the south face, the tower's door, Palladian light, oculus and tall window, clock dials on the steeple's clock stage and the west wall's clock pillar, belfry arches, and the wings' and arcades' openings",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Measured drawings: " + HABS_N + ", https://www.loc.gov/item/pa0939/",
             "Description: NPS, 'Architecture of Independence Hall', " + NPS,
             "Reference photo: NPS / Wikimedia Commons, public domain, " + P1],
 "review": {"open_questions": [
  "No written paint colors: the steeple's off-white and the spire's gilt are read from photos.",
  "The main roof's eave, deck and pitch are measured off the HABS elevations, not written; the roof is a gable cut off by a flat deck (deck_width_m wide at deck_m), which makes the slopes about 37 degrees against the 25-30 read off the west rake.",
  "The south face's windows are spaced evenly across the whole wall (nine axes; three each side of the tower in fact); the tower hides the middle ones.",
  "The tower's stage-2 pediment, the urns and the corner pilasters are below the 1 m drawing rule or not modeled.",
  "The wings' and arcades' heights: HABS writes them above the wing's first floor, taken here as grade; the arcade eave is a photo estimate.",
 ]},
}
write(d)
