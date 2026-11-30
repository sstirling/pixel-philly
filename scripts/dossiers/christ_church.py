"""Builds config/landmarks/christ_church.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Christ Church on Second Street (1727-44;
steeple 1754): a brick hall church of eight bays under a copper clerestory
roof, its lean-to aisle roofs hidden behind a balustrade with urns, and at
the west end the brick tower carrying the white wooden steeple (clock
stage, open belfry, ogee cap, spire). From the southwest the camera sees the
tower's south and west faces, the Church Street (south) wall and the roofs.

Sizes and heights are the written dimensions on the 1933 measured drawings
(HABS PA-1071), with a few values scaled from them at their 1/4 in. scale
(research notes). Datums: the tower is dimensioned from grade, the body from
the finished church floor, which sits about 1 ft above grade.

The steeple's written stage chain sums to about 204.8 ft to the top of the
mitre, against the published 196 ft and the LiDAR's 197.7 ft (60.25 m). The
chain to the top of the finial is 180.5 ft; above it the 24 ft 3 1/8 in
assembly of ball, vane and mitre is a rod with a 7 ft 7 in vane, the only
part of it big enough for the LiDAR to hit. So the published 196 ft most
likely stops within that assembly, and the model draws the spire to the
finial and a thin mast to 196 ft (within 0.5 m of the LiDAR top).

Usage: uv run python scripts/dossiers/christ_church.py
"""
import math

from shapely.geometry import Polygon

from dossier_lib import *

slug = "christ_church"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1152/sheet/000NNa.tif"
HABS_N = "HABS PA-1071, Christ Church, measured drawings (1933, Library of Congress, public domain; sheets 000NNa.tif, NN = 01 to 21)"
S1 = ("https://commons.wikimedia.org/wiki/File:Christ_Church,_22-26_North_Second_Street,_Philadelphia,_Philadelphia_County,"
      "_PA_HABS_PA,51-PHILA,7-_(sheet_1_of_19).png")
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/70000553_text"
NHL_N = "National Historic Landmark nomination, Christ Church (70000553, 1974)"
P0 = "https://www.loc.gov/resource/hhh.pa1152.color.572378c"
SC = ("Scaled from the HABS PA-1071 sheets at their 1/4 in. = 1 ft scale (about 50 px/ft on the scans, checked against "
      "written dimensions; research notes)")

li = outline(m, "li", 413545)
body = outline(m, "osm", 340937482)
tower = outline(m, "osm", 340937481)
ring = body["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
west_deg = (bearing_of(u) + (180.0 if bearing_of(u) < 180 else 0.0)) % 360   # the tower end's outward normal
along_deg = west_deg % 90.0                                                  # faces square to the grid
TC = Polygon(tower["ring"]).centroid
TC = [round(TC.x, 7), round(TC.y, 7)]

FLOOR = ft(1)                              # church floor above grade (scaled, see dims)
CORNICE = FLOOR + ft(31, 11)
CLER_W, AISLE_W = ft(27), (ft(61, 6) - ft(27)) / 2
AISLE_HI = CORNICE + AISLE_W * math.tan(math.radians(21 + 44 / 60))
CLER_EAVE = FLOOR + ft(42.8)
CLER_RIDGE = CLER_EAVE + CLER_W / 2 * math.tan(math.radians(38 + 15 / 60))
TOWER_TOP = ft(81, 2.625)
DECK = TOWER_TOP + ft(3, 2.25)
CLOCK_TOP = DECK + ft(26)
BELFRY_TOP = CLOCK_TOP + ft(14, 10)
CAP_TOP = BELFRY_TOP + ft(7)
FINIAL_TOP = CAP_TOP + ft(40, 3.5) + ft(8)
TOP = ft(196)
oct_d = lambda flats_ft: round(ft(flats_ft) / math.cos(math.pi / 8), 3)  # across corners from across flats
side = (lambda k: rect_in(ring, round(L, 3), round(AISLE_W, 3), across=k * (CLER_W / 2 + AISLE_W / 2)))
ST = "As the stage chain (HABS PA-1071 sheet 8, written stage heights; research notes)."


def stage(outline_rec, z0, z1, color, facade=None, cornice=None):
    p = {"type": "block", "outline": outline_rec, "z0_m": z0, "eave_m": z1, "wall_color": color,
         "roof": {"form": "flat", "color": color}}
    if facade:
        p["facade"] = facade
    if cornice:
        p["cornice"] = cornice
    return p


d = {
 "slug": slug, "name": "Christ Church", "wikidata": "Q979481", "kit": "church",
 "about": ("Christ Church, Second Street above Market (1727-44; steeple 1754): a Georgian brick hall church, eight bays of "
           "round-arched windows in two tiers between superimposed pilasters, a white balustrade with urns hiding the lean-to "
           "aisle roofs, a copper clerestory roof, and at the west end a brick tower with a white wooden steeple: clock stage, "
           "open octagonal belfry, ogee cap and spire. Sizes from the 1933 HABS measured drawings and the NHL nomination; "
           "the top checked against the 2022 LiDAR."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 413545 (body and tower); OSM ways 340937482 (body) and 340937481 (tower) are its parts.",
               "replaces": {"li_footprint_ids": [413545], "osm_ways": [332757057, 340937482, 340937481, 340952525, 340937483, 340937484, 340937485]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 413545"),
  "body_length_m": feet(87, 0.5, HABS, HABS_N + ", sheet 2: the body along the south wall, without the tower."),
  "body_width_m": feet(61, 6, HABS, HABS_N + ", sheet 2: the east end overall."),
  "floor_m": est(round(FLOOR, 3), "m", "The church floor about 1 ft above grade: the south elevation's cornice scales to about 32.9 ft above grade (sheet 7), against the written 31 ft 11 in above the floor (sheet 11); " + SC + "."),
  "cornice_m": est(round(CORNICE, 3), "m", "The main cornice, 31 ft 11 in above the floor (sheet 11: the balustrade's 37 ft 8 1/2 in pedestal tops less the 2 ft 7 3/4 in pedestals and 3 ft 1 3/4 in balustrade), plus the floor."),
  "balustrade_m": feet(3, 1.75, HABS, HABS_N + ", sheet 11: the balustrade above the cornice; 'This balustrade serves to conceal the slope of the separate gallery roofs' (NHL)."),
  "clerestory_width_m": est(round(CLER_W, 3), "m", "The clerestory about 27 ft wide outside to outside, sheet 11; " + SC + "."),
  "aisle_ridge_m": est(round(AISLE_HI, 3), "m", "The lean-to aisle roofs at the written 21 deg 44 min (sheet 11) from the cornice across the aisle's 17 ft 3 in (body less clerestory, halved), against the clerestory wall; the sheet scales to about 38.3 ft above the floor, within 0.2 m."),
  "clerestory_eave_m": est(round(CLER_EAVE, 3), "m", "The clerestory eave about 42.8 ft above the floor, sheet 11; " + SC + "; plus the floor."),
  "clerestory_ridge_m": est(round(CLER_RIDGE, 3), "m", "The clerestory roof at the written 38 deg 15 min (sheet 11) over half its width from the eave; the sheet scales to about 54.3 ft above the floor and the LiDAR's 90th percentile over the body is 16.95 m."),
  "tower_side_m": feet(30, 0, HABS, HABS_N + ", sheet 2: 30 ft 0 in and 30 ft 1 7/8 in east-west, 29 ft 11 in north-south, outside the pilaster strips. The NHL: 'The 28 foot square tower at the west end has stone walls four feet thick, which are faced by brick'."),
  "tower_top_m": feet(81, 2.625, HABS, HABS_N + ", sheet 7: grade at the tower to the top of the cornice."),
  "deck_m": est(round(DECK, 3), "m", "The steeple's base step, 3 ft 2 1/4 in above the tower cornice (sheet 8, written 2 ft 9 1/4 in plus 5 in)."),
  "clock_stage_top_m": est(round(CLOCK_TOP, 3), "m", "The clock stage, written 26 ft 0 in (sheet 8), on the base step. " + ST),
  "belfry_top_m": est(round(BELFRY_TOP, 3), "m", "The open arched belfry, written 14 ft 10 in (sheet 8). " + ST),
  "cap_top_m": est(round(CAP_TOP, 3), "m", "The bell-shaped (ogee) cap, written 7 ft 0 in (sheet 8). " + ST),
  "finial_top_m": est(round(FINIAL_TOP, 3), "m", "The spire, written 40 ft 3 1/2 in, and its finial, 8 ft 0 in (sheet 8). " + ST),
  "height_total_m": feet(196, 0, S1, HABS_N + ", sheet 1: 'THE 196' STEEPLE WAS ADDED IN 1754'; the NHL: 'rises to a height of 196 feet'. The LiDAR's top is 60.25 m (197.7 ft); the written chain with the 24 ft 3 1/8 in ball, vane and mitre sums to about 204.8 ft (see the builder's docstring)."),
  "lidar_top_m": lidar(li["heights"]["max_m"], "m above ground", slug, "highest surface return inside L&I 413545 (the steeple)"),
  "clock_stage_flats_m": feet(24, 6, HABS, HABS_N + ", sheet 8, 'Plan at A': the chamfered octagon 24 ft 6 in across both ways."),
  "belfry_flats_m": est(round(ft(20), 3), "m", "The belfry octagon about 20 ft across, scaled from the sheet 8 elevation (about 50 px/ft). Plan B's written half-width, 12 ft 3/4 in, would give about 24 ft; the elevation is what the camera sees (research notes, open)."),
  "spire_base_m": est(round(ft(10), 3), "m", "The spire about 10 ft across at its paneled base, scaled from the sheet 8 elevation (about 43.5 px/ft)."),
  "bay_m": feet(10, 7, HABS, HABS_N + ", sheet 2: pilaster centers about 10 ft 7 in (10 ft 5 3/4 in to 10 ft 9 1/4 in)."),
 },
 "colors": {
  "brick": photo_color(slug, "0_loc_habs.jpg", (225, 580, 247, 630), P0, "The tower's lit brick, Flemish bond with glazed headers (NHL)"),
  "trim": photo_color(slug, "0_loc_habs.jpg", (178, 480, 235, 505), P0, "The white-painted wooden steeple's clock stage; 'the contrasting white trim' (NHL)"),
  "balustrade": photo_color(slug, "0_loc_habs.jpg", (260, 665, 600, 680), P0, "The balustrade along the south side, white in partial shade"),
  "roof": photo_color(slug, "0_loc_habs.jpg", (290, 632, 480, 650), P0,
                      "The copper clerestory roof's patina (NHL: the copper roof replaced in 1964-68). The 2024 aerial reads a very light (229, 236, 213), unexplained (research notes)"),
  "window": photo_color(slug, "0_loc_habs.jpg", (405, 722, 420, 742), P0, "A lower south window, glass and sash", drop_dark=0.0),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": src(ring, "lon, lat", OSMW.format(340937482), "OSM way 340937482, the body (about 26.5 x 19.5 m; HABS 87 ft 1/2 in x 61 ft 6 in), ODbL."),
    "eave_m": "cornice_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.6, "m", "The wooden cornice of Roman modillions (NHL); drawn as a slab for its shadow line."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "trim"},
    "parapet": {"height_m": "balustrade_m", "color": "balustrade"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [{"t0_m": est(round(FLOOR + ft(2, 9.5), 3), "m", "Lower windows: sills 2 ft 9 1/2 in above the floor (sheet 7)."),
                         "t1_m": est(round(FLOOR + ft(2, 9.5) + ft(7, 1.5) + ft(3), 3), "m", "Sill to spring 7 ft 1 1/2 in (sheet 7) plus a semicircular head about 3 ft in radius (scaled)."),
                         "shape": "arch", "width_m": feet(6, 1, HABS, HABS_N + ", sheet 2: the lower openings 5 ft 11 3/4 in to 6 ft 3 1/2 in.")},
                        {"t0_m": est(round(FLOOR + ft(17), 3), "m", "Upper windows' sills about 17 ft above the floor (sheet 7); " + SC + "."),
                         "t1_m": est(round(FLOOR + ft(17) + ft(4, 7.5) + ft(3), 3), "m", "Sill to spring 4 ft 7 1/2 in (sheet 7) plus a head about 3 ft in radius (scaled)."),
                         "shape": "arch", "width_m": est(round(ft(6), 3), "m", "About as wide as the lower windows (sheet 7).")}],
               "pilaster": {"width_m": est(1.0, "m", "Superimposed orders of pilasters between the bays (NHL); about 2 ft wide, drawn at the 1 m minimum."), "color": "brick"},
               "shadow_color": "window",
               "min_len_m": est(20.0, "m", "The long south wall; the west aisle ends are short and carry other windows.")}},
   {"type": "block", "outline": est(rect_in(ring, round(L, 3), round(CLER_W, 3)), "lon, lat", "The clerestory: clerestory_width_m centered on the body's long axis, its full length."),
    "eave_m": "clerestory_eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "clerestory_ridge_m", "axis": "long", "color": "roof", "gable_color": "brick"}},
   *[{"type": "roof", "outline": est(side(k), "lon, lat", "A lean-to aisle roof: the strip between the clerestory and the side wall, the body's length."),
      "eave_m": "cornice_m",
      "roof": {"form": "shed", "ridge_m": "aisle_ridge_m", "color": "roof",
               "rise_deg": est(bearing_across(ring, -k), "degrees", "Up toward the clerestory (scripts/dossiers/dossier_lib.py bearing_across).")}}
     for k in (1.0, -1.0)],
   stage(est(ngon_at(TC, round(ft(30) * math.sqrt(2), 3), 4, along_deg), "lon, lat", "The tower: tower_side_m square, centered on OSM way 340937481 (whose outline includes the cornice's overhang), square to the body."),
         est(0.0, "m", "The tower from the ground."), "tower_top_m", "brick",
         facade={"bay_m": "tower_side_m", "window_color": "window",
                 "rows": [{"t0_m": est(round(ft(19), 3), "m", "Stage 2's tall round-arched window (stage 15.6-37.2 ft, sheet 7); size scaled."),
                           "t1_m": est(round(ft(33), 3), "m", "As the row's first value (scaled from sheet 7)."), "shape": "arch", "width_m": est(1.6, "m", "As the row's first value (scaled from sheet 7).")},
                          {"t0_m": est(round(ft(57), 3), "m", "Stage 4's tall round-arched louvered opening (stage 52.3-77.8 ft, sheet 7); size scaled."),
                           "t1_m": est(round(ft(74), 3), "m", "As the row's first value (scaled from sheet 7)."), "shape": "arch", "width_m": est(1.8, "m", "As the row's first value (scaled from sheet 7).")}],
                 "clock": [{"d_m": est(1.5, "m", "Stage 3's oculus (sheet 7), about 5 ft across, scaled."), "t_m": est(round(ft(44.7), 3), "m", "Mid stage 3 (37.2-52.3 ft)."), "color": "window"}],
                 "min_len_m": est(8.0, "m", "The tower's faces.")},
         cornice={"depth_m": est(0.5, "m", "The tower's modillion cornice; drawn as a slab."), "thick_m": feet(2, 10, HABS, HABS_N + ", sheet 7: the cornice's depth."), "color": "trim"}),
   stage(est(ngon_at(TC, round(ft(30) * math.sqrt(2), 3), 4, along_deg), "lon, lat", "The steeple's square base deck on the tower top, the tower's size."),
         "tower_top_m", "deck_m", "trim"),
   stage(est(ngon_at(TC, oct_d(24.5), 8, along_deg), "lon, lat", "The clock stage: an octagon clock_stage_flats_m across its flats, centered on the tower (sheet 8 draws it chamfered: 13 ft 7 in cardinal faces)."),
         "deck_m", "clock_stage_top_m", "trim",
         facade={"bay_m": est(3.0, "m", "One dial per face."), "window_color": "window", "rows": [],
                 "clock": [{"d_m": est(2.0, "m", "The clock dials under small pediments (sheet 8), about 6.5 ft across, scaled from HABS color photo 37."),
                            "t_m": est(5.5, "m", "The dial's center about 70% up the stage, same photo."), "color": "window"}],
                 "min_len_m": est(2.5, "m", "Each octagon face.")}),
   stage(est(ngon_at(TC, oct_d(20), 8, along_deg), "lon, lat", "The open belfry: an octagon belfry_flats_m across its flats."),
         "clock_stage_top_m", "belfry_top_m", "trim",
         facade={"bay_m": est(2.0, "m", "One arched opening per face."), "window_color": "window",
                 "rows": [{"t0_m": est(0.6, "m", "The belfry's open round-arched bays (sheet 8; HABS photos), scaled."), "t1_m": est(3.9, "m", "As the row's first value (scaled from sheet 7)."),
                           "shape": "arch", "width_m": est(1.4, "m", "As the row's first value (scaled from sheet 7).")}],
                 "min_len_m": est(2.0, "m", "Each octagon face.")}),
   {"type": "cone", "center": est(TC, "lon, lat", "The tower's center."), "z0_m": "belfry_top_m", "base_d_m": est(oct_d(20), "m", "The belfry's octagon, across its corners."),
    "top_d_m": "spire_base_m", "top_m": "cap_top_m", "color": "trim", "sides": src(8, "count", NHL, NHL_N + ": 'The great octagonal wooden spire'."),
    "face_deg": est(along_deg, "degrees", "Square to the tower.")},
   {"type": "cone", "center": est(TC, "lon, lat", "The tower's center."), "z0_m": "cap_top_m", "base_d_m": "spire_base_m",
    "top_d_m": est(0.0, "m", "The spire's point (the finial drawn as its tip)."), "top_m": "finial_top_m", "color": "trim",
    "sides": src(8, "count", NHL, NHL_N + ": 'The great octagonal wooden spire'."), "face_deg": est(along_deg, "degrees", "Square to the tower.")},
   {"type": "cone", "center": est(TC, "lon, lat", "The tower's center."), "z0_m": "finial_top_m", "base_d_m": est(0.6, "m", "The ball, vane and mitre as one thin mast (the ball and the 2 1/2 ft mitre are under the 1 m drawing rule)."),
    "top_d_m": est(0.0, "m", "The mast ends in a point at the published top."), "top_m": "height_total_m", "color": "trim", "sides": est(4, "count", "A thin four-sided mast stands in for the rod."), "face_deg": est(along_deg, "degrees", "Square to the tower.")},
  ],
  "windows": "detail paint (kit_params.parts facade): two tiers of arched windows between pilasters on the south wall; the tower's arched window, oculus and louvered opening; clock dials and belfry openings on the steeple's octagons",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Measured drawings: " + HABS_N + ", https://www.loc.gov/item/pa1152/",
             "Reference photo: HABS PA-1071 color view 37, public domain, " + P0],
 "review": {"open_questions": ["The steeple's written chain (about 204.8 ft) against the published 196 ft: the model takes the chain to the finial and a mast to 196 ft (see the builder).",
                               "The belfry octagon's width: Plan B's written half-width gives about 24 ft, the elevation about 20 ft; the model uses 20 ft.",
                               "The roof today: copper per the 1974 NHL form, but the 2024 aerial reads very light; the color is the HABS photo's patina.",
                               "The urns, the east pediment's scrolls and the clock pediments are under the 1 m rule and aren't drawn; the church floor's height above grade is scaled, not written."]},
}
write(d)
