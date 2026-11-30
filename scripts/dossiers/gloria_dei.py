"""Builds config/landmarks/gloria_dei.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Gloria Dei (Old Swedes') Church: the
1698-1700 brick church on Columbus Boulevard, its axis almost exactly east-
west, with the c. 1733 square brick tower at the west end carrying a white
wooden belfry, a bell-cast cap and a shingled spire; the north vestry and
south porch (1703) under north-south gables; and the three-sided east apse
under a hip.

Every size comes from the 1936 HABS PA-120 measured drawings (written
dimensions; research notes, research_batch3_baptist_gloriadei.md). All
HABS heights are above the drawings' "base course" (the cement water table,
within about 0.5 m of grade), and the model keeps that one datum: the LiDAR
ridge (12.9 m above its ground ring) agrees with HABS's 40'8 3/4" (12.41 m)
within the base course's height. The spire above the belfry cornice is
scaled from HABS sheet 5 (an estimate). The plan is placed in the L&I
outline's axes: the tower's west face from the LiDAR belfry's center, the
nave's centerline on the LiDAR ridge.

Usage: uv run python scripts/dossiers/gloria_dei.py
"""
from dossier_lib import *

slug = "gloria_dei"
m = measure(slug)
HABS = "https://www.loc.gov/item/pa0760/?fo=json"
S2 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00002a.tif"
S3 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00003a.tif"
S5 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00005a.tif"
S6 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00006a.tif"
S8 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00008a.tif"
S9 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00009a.tif"
S10 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/sheet/00010a.tif"
DATA = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0700/pa0760/data/pa0760data.pdf"
P3 = "https://commons.wikimedia.org/wiki/File:Gloria_Dei_(Old_Swedes%27)_Church_(98f12e1c-1dd8-b71b-0b45-2f32645b97cd).jpg"
H = "HABS PA-120, Gloria Dei (Church), measured drawings 1936 (Library of Congress, public domain)"
SC5 = ("scaled from HABS sheet 5 (south elevation, 1/4 in = 1 ft, calibrated on the written 29'6 1/2\" tower height; "
       "research notes), about +-1 ft")
DATUM = " Above the base course (HABS's datum, within about 0.5 m of grade)."

li = outline(m, "li", 494161)
ring = li["ring"]
# The LiDAR grid helper takes its ground from the outline at distance 0; the
# measure point here sits 5 m off the church, so hand it this outline.
G = lidar_axes_grid(dict(m, outlines=[dict(li, distance_m=0)]), ring, pad_m=2.0)

# Plan chain along the axis (s, east positive), HABS sheet 2 written sizes
TOWER_D, TOWER_W = ft(15, 3), ft(16, 10.75)
NAVE_W = ft(34, 0.75)
CHAIN = ft(69, 1.5)                    # tower west face to the apse's start
APSE_D = ft(10, 2)                     # estimate from the apse's written sides
X_TW = -13.3                           # tower west face (LiDAR, see dims)
X_NW = X_TW + TOWER_D                  # nave west wall
X_AS = X_TW + CHAIN                    # apse start
X_AT = X_AS + APSE_D                   # apse tip
T_C = -1.28                            # nave centerline (LiDAR ridge)
half = NAVE_W / 2
APSE_HALF = ft(14, 4) / 2              # the apse's east face, 14'4"
VW = ft(34, 1.25)                      # tower west face to the vestry's west side (north chain)
PW = ft(34, 1.125)                     # same to the porch's west side (south chain)
WING_D = ft(11, 11)


def box(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def at(s, t):
    (cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
    v = (-u[1], u[0])
    return to_ll((cx + u[0] * s + v[0] * t, cy + u[1] * s + v[1] * t))


def poly(pts):
    p = [at(s, t) for s, t in pts]
    return p + [p[0]]


TOWER = box(X_TW, X_NW, T_C - TOWER_W / 2, T_C + TOWER_W / 2)
TC = at((X_TW + X_NW) / 2, T_C)
PLAN = "Placed from HABS sheet 2's written sizes along the L&I outline's axes (see the builder); our placement."
WIN = {"t0_m": src(round(ft(3, 2), 3), "m", S5, H + ", sheets 4-5: base course to sill '3'-2\"'."),
       "t1_m": src(round(ft(14, 2), 3), "m", S5, H + ", sheets 4-5: sill plus the '11'-0\"' window."),
       "width_m": src(round(ft(5, 7), 3), "m", S8, H + ", sheet 8, 'Typical Window', '5'-7\"' wide (the trimmed width; research notes)."),
       "shape": "rect"}

d = {
 "slug": slug, "name": "Gloria Dei (Old Swedes') Church", "wikidata": "Q4352333", "kit": "church",
 "about": ("Gloria Dei (Old Swedes') Church, 1698-1700, the oldest church in Pennsylvania: one story of red brick in Flemish bond "
           "with black glazed headers under a steep tin gable, hipped over the three-sided east apse; the 1703 vestry (north) and "
           "porch (south) under north-south gables; and the c. 1733 square brick tower at the west end, carrying a white wooden "
           "belfry with arched louvers, a bell-cast cap and a shingled spire to about 73.5 ft. Sizes from the 1936 HABS drawings."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 494161 (Gloria Dei church), about 25.5 x 17.6 m including the eaves; OSM way 352696202 outlines the same church.",
               "replaces": {"li_footprint_ids": [494161], "osm_ways": [352696202]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 494161"),
  "nave_width_m": feet(34, 0.75, S2, H + ", sheet 2, the west wall '34'-0 3/4\"'."),
  "tower_depth_m": feet(15, 3, S2, H + ", sheet 2, the tower's projection '15'-3\"'."),
  "tower_width_m": src(round(TOWER_W, 3), "m", S2, H + ", sheet 2: 3'7 1/2\" + 1'2\" + 7'2 1/2\" + 1'2\" + 3'8 3/4\" = 16'10 3/4\"."),
  "chain_m": src(round(CHAIN, 3), "m", S2, H + ", sheet 2, north side '34'-1 1/4\"' + '15'-10 1/2\"' + '19'-1 1/2\"' = 69'1 1/4\", tower west face to the apse's start."),
  "apse_depth_m": est(round(APSE_D, 3), "m", "From the apse's written sides (sheet 2: east face 14'4\", diagonals 14'2\"): the 9.83 ft half-width offset over the diagonal gives about 10.2 ft (research notes)."),
  "tower_west_s_m": est(X_TW, "m", "The tower's west face in the outline's axes: the LiDAR belfry's center (cells above 13.5 m, s = -10.97 m) less half the tower's depth; it agrees with the LiDAR's west edge."),
  "nave_center_t_m": est(T_C, "m", "The nave's centerline in the outline's axes: the LiDAR ridge's position across the roof (t = -1.28 m at s = -6 m)."),
  "eave_m": src(round(ft(18), 3), "m", S5, H + ", sheets 4-5: 3'2\" + 11'0\" + 3'10\" = 18'0\" (sheet 6 also '18'-0\"')." + DATUM),
  "cornice_m": feet(2, 2.5, S10, H + ", sheet 10, '2'-2 1/2\" Main Cornice' (projection); the roof is drawn out to it."),
  "ridge_m": feet(40, 8.75, S5, H + ", sheets 4-5, '40'-8 3/4\"'." + DATUM + " The LiDAR ridge: 12.9 m above its ground ring."),
  "tower_top_m": feet(29, 6.5, S5, H + ", sheets 4-5, '29'-6 1/2\"' (the brick tower's cornice)." + DATUM),
  "belfry_base_m": est(round(ft(42, 9.75), 3), "m", "Sheet 6 section: the belfry base 13'10 1/4\" above the 3rd floor at 28'11 1/2\" (research notes); within 0.2 m of the ridge plus sheet 6's '2'-8\"'."),
  "belfry_cornice_m": src(round(ft(29, 6.5) + ft(22, 10.25), 3), "m", S5, H + ", sheets 4-5: tower top plus '22'-10 1/4\"' = 52'4 3/4\"." + DATUM),
  "cap_top_m": est(round(ft(55, 7), 3), "m", "The bell-cast cap's top about 55.6 ft, " + SC5 + "."),
  "height_total_m": est(round(ft(73, 6), 3), "m", "The spire's tip under the ball about 73.5 ft, " + SC5 + "; the LiDAR's maximum, 22.6 m above its ground ring, agrees."),
  "plinth_w_m": est(2.3, "m", "The belfry's wooden plinth about 7.4 ft wide, " + SC5 + "."),
  "belfry_w_m": est(2.4, "m", "The louvered belfry about 7.8 ft wide, " + SC5 + "."),
  "belfry_cornice_w_m": est(3.4, "m", "The bracketed belfry cornice about 11 ft across, " + SC5 + "."),
  "spire_base_d_m": est(1.6, "m", "The spire's base about 5.2 ft wide, " + SC5 + "."),
  "wing_apex_m": est(round(ft(30), 3), "m", "The porch and vestry gables' apex about 30 ft, " + SC5 + "; the LiDAR's vestry apex, 9.6 m above its ring, agrees."),
  "wing_eave_m": est(round(ft(18), 3), "m", "No written height for the wings' eaves (their cornices are smaller, '1'-0\"', sheet 10); set at the main eave, which with the 30 ft apex gives about the main roof's pitch."),
 },
 "colors": {
  # The whole sunlit tower face rather than a small patch: the Flemish bond's
  # black glazed headers make the wall read gray-brown, not red, at map scale
  # (Stephen's review, Nov. 28, asked to fix the colors)
  "brick": photo_color(slug, "3_wikimedia_commons.jpg", (830, 620, 1010, 700), P3,
                       "The tower's west face, red brick with its black glazed headers, in sun (headers kept)", drop_dark=0.0),
  "white": photo_color(slug, "3_wikimedia_commons.jpg", (905, 190, 935, 290), P3, "The white-painted wooden spire and trim"),
  "belfry": photo_color(slug, "3_wikimedia_commons.jpg", (882, 380, 902, 440), P3, "The white wooden belfry's face beside its louver"),
  # From above, as the map sees it: the photo's only roof patch was the north
  # vestry's in deep shade, which drew near-black (first render, Nov. 28)
  "roof": aerial_color(m, "li", 494161, "The tin roofs seen from above"),
  "door": photo_color(slug, "3_wikimedia_commons.jpg", (890, 860, 960, 940), P3, "The red west door"),
  "window": {"rgb": [44, 46, 52], "estimate": True, "method": "report", "reason": "Dark multi-pane sash openings; our pick."},
  "louver": {"rgb": [96, 96, 92], "estimate": True, "method": "report", "reason": "The belfry's louvered arches in shade (photo), our pick."},
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(box(X_NW, X_AS, T_C - half, T_C + half), "lon, lat", PLAN + " The nave: west wall to the apse's start, nave_width_m wide."),
    "eave_m": "eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "ridge_m", "axis": "long", "extend_m": "cornice_m", "color": "roof", "gable_color": "brick"},
    "facade": {"bay_m": est(5.4, "m", "Three bays of 5.4 m put the south wall's two windows either side of the porch, as sheet 5 shows; the middle one falls behind the porch."),
               "window_color": "window", "rows": [WIN],
               "min_len_m": est(12.0, "m", "The long side walls only; the west wall's windows sit beside the tower (not drawn).")}},
   {"type": "block", "outline": est(poly([(X_AS, T_C - half), (X_AT, T_C - APSE_HALF), (X_AT, T_C + APSE_HALF), (X_AS, T_C + half)]), "lon, lat",
                                    PLAN + " The three-sided apse: east face 14'4\", diagonals 14'2\" (sheet 2)."),
    "eave_m": "eave_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(5.4, "m", "One window centered on each apse side (sheet 5: one on the southeast diagonal)."), "window_color": "window",
               "rows": [WIN], "min_len_m": est(4.0, "m", "The apse's 4.3 m sides.")}},
   {"type": "roof", "outline": est(poly([(X_AS - half, T_C - half), (X_AS, T_C - half), (X_AT, T_C - APSE_HALF), (X_AT, T_C + APSE_HALF),
                                         (X_AS, T_C + half), (X_AS - half, T_C + half)]), "lon, lat",
                                   PLAN + " The hip over the apse, reaching back under the nave roof by half the nave's width so its west slope stays inside it."),
    "eave_m": "eave_m",
    "roof": {"form": "hip", "ridge_m": "ridge_m", "extend_m": "cornice_m", "color": "roof",
             "run_m": est(round(half + ft(2, 2.5), 3), "m", "Half the nave's width plus the cornice: the same pitch as the nave's gable (sheet 2's roof lines converge over the apse).")}},
   {"type": "block", "outline": est(box(X_TW + VW, X_TW + VW + ft(15, 10.5), T_C + half, T_C + half + WING_D), "lon, lat",
                                    PLAN + " The north vestry, 15'10 1/2\" by 11'11\" (sheet 2)."),
    "eave_m": "wing_eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "wing_apex_m", "axis": "short", "color": "roof", "gable_color": "brick"}},
   {"type": "block", "outline": est(box(X_TW + PW, X_TW + PW + ft(16, 1.25), T_C - half - ft(11, 11.5), T_C - half), "lon, lat",
                                    PLAN + " The south porch, 16'1 1/4\" by 11'11 1/2\" (sheet 2)."),
    "eave_m": "wing_eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "wing_apex_m", "axis": "short", "color": "roof", "gable_color": "brick"},
    "facade": {"bay_m": est(4.9, "m", "One door centered on the porch's south face."), "window_color": "door",
               "rows": [{"t0_m": est(0.3, "m", "The stone steps' top (sheet 2: 'stone' steps)."),
                         "t1_m": src(round(0.3 + ft(9, 4.5), 3), "m", S9, H + ", sheet 9, the door opening '9'-4 1/2\"' tall."),
                         "width_m": src(round(ft(7, 1), 3), "m", S2, H + ", sheet 2, the porch's outer door opening '7'-1\"'."), "shape": "rect"}],
               "surround": {"width_m": est(0.5, "m", "The pedimented wood doorway (sheet 9, pediment 6'1 7/16\" wide), drawn as a white frame."), "color": "white"},
               "min_len_m": est(4.5, "m", "The porch's 4.9 m south face only.")}},
   {"type": "block", "outline": est(TOWER, "lon, lat", PLAN + " The tower, tower_depth_m by tower_width_m, on the nave's centerline."),
    "eave_m": "tower_top_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.4, "m", "The tower's wood cornice (sheet 3), drawn as a slab."), "thick_m": est(0.5, "m", "Drawn thickness."), "color": "white"},
    "facade": {"bay_m": "tower_width_m", "window_color": "window",
               "rows": [{"t0_m": est(0.3, "m", "The west door's sill over its step (sheet 8, 'West Entrance Door')."), "t1_m": est(3.2, "m", "The door about 9.5 ft tall, scaled from HABS sheet 3 (west elevation) against the written 29'6 1/2\" tower height; about +-1 ft."),
                         "width_m": est(1.6, "m", "The paneled double door about 5 ft wide, same scaling."), "shape": "rect"},
                        {"t0_m": est(4.1, "m", "The window over the door (sheet 3), same scaling."), "t1_m": est(5.9, "m", "Same scaling."),
                         "width_m": est(1.1, "m", "Same scaling."), "shape": "rect"}],
               "surround": {"width_m": est(0.3, "m", "White wood surrounds (sheet 3: 'all trim is wood'), a drawing cue."), "color": "white"},
               "min_len_m": est(5.0, "m", "The 5.1 m west face only; the tower's south face is plain brick (sheet 5).")}},
   {"type": "block", "outline": est(square_at(TC, 2.3), "lon, lat", "The belfry's wooden plinth, plinth_w_m square, on the tower's center."),
    "z0_m": "tower_top_m", "eave_m": "belfry_base_m", "wall_color": "white", "roof": {"form": "flat", "color": "white"}},
   {"type": "block", "outline": est(square_at(TC, 2.4), "lon, lat", "The louvered belfry, belfry_w_m square."),
    "z0_m": "belfry_base_m", "eave_m": "belfry_cornice_m", "wall_color": "belfry", "roof": {"form": "flat", "color": "white"},
    "cornice": {"depth_m": est(0.5, "m", "Half of belfry_cornice_w_m less belfry_w_m: the bracketed cornice's projection."), "thick_m": est(0.5, "m", "Drawn thickness."), "color": "white"},
    "facade": {"bay_m": "belfry_w_m", "window_color": "louver",
               "rows": [{"t0_m": est(0.4, "m", "The round-arched louvered opening with its fanlight on each face, " + SC5 + "."),
                         "t1_m": est(2.5, "m", "Same scaling."), "width_m": est(1.3, "m", "Same scaling."), "shape": "arch"}],
               "min_len_m": est(2.0, "m", "Each 2.4 m face.")}},
   {"type": "cone", "center": est(TC, "lon, lat", "The tower's center."), "z0_m": "belfry_cornice_m",
    "base_d_m": est(2.6, "m", "The bell-cast cap's base inside the cornice (sheet 5), across its corners; same scaling."),
    "top_d_m": "spire_base_d_m", "top_m": "cap_top_m", "color": "white", "sides": est(8, "count", "An octagonal cap and spire (sheet 5; research notes: 'octagonal-looking')."),
    "face_deg": est(180.0, "degrees", "One face toward the south, square to the tower.")},
   {"type": "cone", "center": est(TC, "lon, lat", "The tower's center."), "z0_m": "cap_top_m", "base_d_m": "spire_base_d_m",
    "top_d_m": est(0.0, "m", "The spire's point."), "top_m": "height_total_m", "color": "white",
    "sides": est(8, "count", "As the cap."), "face_deg": est(180.0, "degrees", "As the cap.")},
  ],
  "windows": "detail paint (kit_params.parts facade): the long walls' flat-headed sash windows, the porch's pedimented door, the tower's west door and window, the belfry's arched louvers",
 },
 "credits": [ODBL, LIDAR_CREDIT, LI_CREDIT,
             "Measured drawings and data pages: " + H + ", " + HABS + " (data pages " + DATA + ")",
             "Reference photo: National Park Service / Wikimedia Commons, public domain, " + P3],
 "review": {"open_questions": [
  "The wings' eave height isn't written; it is set at the main eave.",
  "The spire, cap and belfry widths are scaled from HABS sheet 5, not written.",
  "The roof's color today: the NPS photo shows dark-painted tin; the 2024 aerial reads lighter (trees and the steeple affect it).",
  "Reference photo picks: the NPS photo (west front) is used for colors; HABS PA-120-1 (1937, from the southwest, the camera's view) is in the research notes for Stephen's pick.",
 ]},
}
write(d)
