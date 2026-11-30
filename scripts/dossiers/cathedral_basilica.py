"""Builds config/landmarks/cathedral_basilica.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". The Cathedral Basilica of Saints Peter
and Paul on Logan Square (Napoleon LeBrun and John Notman, 1846-64): a
cruciform brownstone church with a giant four-column Corinthian portico and
pediment facing west onto 18th Street, lean-to aisles under a high nave with
clerestory windows, hipped transepts, a rounded apse to the east, and a
copper dome on a drum at the crossing with a bell-shaped lantern, ball and
cross. From the southwest the camera sees the portico, the Race Street
(south) flank and the dome.

No primary source gives its dimensions: HABS PA-1497 is three photographs
and the 1971 NRHP form one paragraph. The overall figures (pediment 101.5
ft, cross 209 ft, dome 71 ft) are secondary (a waymarking.com listing and
the National Catholic Register, 2002) and agree with the LiDAR and OSM. So
the shapes are traced on the LiDAR in the L&I footprint's own axes
(dossier_lib.lidar_axes_grid; s along the footprint's 83 m east-west axis,
t across it, + toward north), each part's eave and ridge read off its
height profile (lidar_wing), and the portico's proportions are scaled from
the public-domain HABS front view against the 101.5 ft pediment.

Datums: every height here is above the LiDAR's ground ring around the L&I
footprint (9.57 m NAVD88). The secondary figures are from the pavement; the
pavement at the portico (9.16 m) and the ring differ by 0.4 m, and the
pediment apex (30.94 m above the pavement, 40.1 m NAVD88) meets the nave
ridge (30.6 m above the ring, 40.2 m NAVD88), so the two agree.

The L&I footprint also holds the 1957 north chapel wing and a three-story
building to the south toward Race Street (OSM way 346450366); both are
modeled from the LiDAR so that replacing the footprint doesn't erase them.

Usage: uv run python scripts/dossiers/cathedral_basilica.py
"""
import math

from shapely.geometry import Polygon

from dossier_lib import *

slug = "cathedral_basilica"
m = measure(slug)
WM = "https://www.waymarking.com/waymarks/wm2R23_Cathedral_Basilica_of_St_Peter_and_St_Paul__Philadelphia_PA"
WM_N = "Waymarking.com listing (secondary, unsourced)"
NCR = "https://www.ncregister.com/features/peter-and-paul-in-the-city-of-brotherly-love"
NCR_N = "National Catholic Register, Joseph Pronechen, June 23, 2002 (secondary)"
NRHP = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/71000720.pdf"
NRHP_N = "NRHP nomination, Cathedral of Saints Peter and Paul (71000720, 1971)"
H1 = ("https://commons.wikimedia.org/wiki/File:GENERAL_VIEW,_FRONT_ELEVATION_-_Cathedral_of_Saints_Peter_and_Paul,_Eighteenth_"
      "and_Race_Streets,_Philadelphia,_Philadelphia_County,_PA_HABS_PA,51-PHILA,552-1.tif")
H2 = ("https://commons.wikimedia.org/wiki/File:OBLIQUE_VIEW,_FRONT_ELEVATION_-_Cathedral_of_Saints_Peter_and_Paul,_Eighteenth_"
      "and_Race_Streets,_Philadelphia,_Philadelphia_County,_PA_HABS_PA,51-PHILA,552-2.tif")
C24 = "https://commons.wikimedia.org/wiki/File:CATHEDRAL_of_SS._PETER_AND_PAUL_(Philadelphia)_20240528.jpg"
P0 = "https://commons.wikimedia.org/wiki/File:Cathedral_Basilica_of_Saints_Peter_and_Paul_2026.jpg"
PH1 = ("Scaled from HABS PA-1497-1 (Jack E. Boucher, 1973, public domain, " + H1 + "), a frontal view with verticals corrected, "
       "set so the pediment apex is the published 101.5 ft (25.58 px/ft; the portico then measures 71 ft, as the OSM part's 21.8 m); about +-5% (research notes)")
PH2 = ("Scaled from HABS PA-1497-2 (Boucher 1973, public domain, " + H2 + "), the dome assembly, set so the drum cornice is the "
       "published 71 ft (the cross and ball then measure 10.4 and 6.0 ft against 11 ft and 6 ft 8 in); about +-10% (research notes)")

li = outline(m, "li", 489815)
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
v = (-u[1], u[0])
west_deg = round((bearing_of(u) + 180.0) % 360.0, 1)     # the portico's outward normal (u points about east)
G = lidar_axes_grid(m, ring)
at = lambda s, t: to_ll((cx + u[0] * s + v[0] * t, cy + u[1] * s + v[1] * t))


def box(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


TR = "Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in the L&I footprint's axes (dossier_lib lidar_axes_grid); our tracing."
HREC = "Measured: the {} of the {}'s median height profile across its ridge over s {}..{} m (scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m)."
wh = lambda v_, what, name, s0, s1: src(v_, "m above ground", PASDA, HREC.format(what, name, s0, s1))

# The traced parts (s0, s1, t0, t1) and the stretch each one's heights are
# read over (clear of the crossing and the dome)
NAVE, NAVE_READ = (-33, 30.5, -6.75, 12.5), (-33, -6)
TRANS, TRANS_READ = (-3, 16.5, -18, 24.5), (15, 24)          # read across s, over the north arm's t
S_AISLE, N_AISLE, AISLE_READ = (-37, 28, -18, -6.75), (-37, 28, 12.5, 23.5), (-36, -4)
CHAPEL = (-21, 19, 24, 39.5)
nave = lidar_wing(G, NAVE_READ[0], NAVE_READ[1], NAVE[2], NAVE[3], "s")
trans = lidar_wing(G, TRANS[0], TRANS[1], TRANS_READ[0], TRANS_READ[1], "t")
sa = lidar_wing(G, AISLE_READ[0], AISLE_READ[1], S_AISLE[2], S_AISLE[3], "s")
na = lidar_wing(G, AISLE_READ[0], AISLE_READ[1], N_AISLE[2], N_AISLE[3], "s")
chap = lidar_wing(G, CHAPEL[0], CHAPEL[1], CHAPEL[2], CHAPEL[3], "s")
APSE_C = at(30.5, 2.875)
DOME_C = at(7.0, 2.75)
south = outline(m, "osm", 346450366)

# The dome assembly from the top down: the cross (published 11 ft) under the
# published 209 ft top, the ball (6 ft 8 in) under it, the lantern from the
# dome's crown up to the ball.
TOP = ft(209)
BALL_TOP = TOP - ft(11)
BALL_BOT = BALL_TOP - ft(6, 8)
DRUM_TOP, CROWN = 39.0, 49.0

parts_rest = [box(*NAVE), box(*TRANS), box(*S_AISLE), box(*N_AISLE), box(*CHAPEL), south["ring"],
              square_at(APSE_C, 20.0), square_at(DOME_C, 21.0), box(-39.5, -33, -9, 14)]
tiers = lidar_tiers(m, ring, [3, 8, 14, 20, 26], exclude=parts_rest)
TREC = ("LiDAR height tier: the footprint's 0.5 m cells between {} and {} m above the ground ring outside the traced parts "
        "(PASDA 7154; scripts/dossiers/dossier_lib.py lidar_tiers), {} m2; height is their median.")
EDGES = [3, 8, 14, 20, 26]


def tier(r_, z, a):
    lo = max(e for e in EDGES if e <= z)
    hi = min((e for e in EDGES if e > z), default=40)
    return {"type": "block", "outline": est(r_, "lon, lat", TREC.format(lo, hi, a)), "eave_m": est(z, "m", TREC.format(lo, hi, a)),
            "wall_color": "brownstone", "roof": {"form": "flat", "color": "roof"}}


def shed(name, b, h_, toward_plus):
    low, high = (h_["lo_edge"], h_["hi_edge"]) if toward_plus else (h_["hi_edge"], h_["lo_edge"])
    return {"type": "block", "outline": est(box(*b), "lon, lat", TR.format(*b)),
            "eave_m": wh(low, "outer edge", name, *AISLE_READ), "wall_color": "brownstone",
            "roof": {"form": "shed", "color": "roof", "ridge_m": wh(high, "edge against the nave", name, *AISLE_READ),
                     "rise_deg": est(bearing_across(ring, 1.0 if toward_plus else -1.0), "degrees",
                                     "Up toward the nave, along the footprint's cross axis (scripts/dossiers/dossier_lib.py bearing_across).")}}


d = {
 "slug": slug, "name": "Cathedral Basilica of Saints Peter and Paul", "wikidata": "Q5052192", "kit": "church",
 "about": ("The Cathedral Basilica of Saints Peter and Paul on Logan Square (LeBrun and Notman, 1846-64), 'the largest "
           "brownstone structure' in the city (Wikipedia): a cruciform church with a portico 'supported by 4 giant Corinthian "
           "columns' (NRHP) facing west onto 18th Street, clerestory windows high in the nave over windowless lean-to aisles, "
           "hipped transepts, a rounded apse and a copper dome on a drum at the crossing under a lantern, ball and cross, "
           "209 ft high. Dimensions are secondary (waymarking, National Catholic Register) and the shapes are traced on the "
           "2022 LiDAR; the portico's proportions are scaled from a HABS photograph."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 489815 (4,638 m2): the cathedral with its 1957 north chapel and the three-story building south of it (OSM way 346450366).",
               "replaces": {"li_footprint_ids": [489815], "osm_ways": [252221811, 349876632, 349876630, 349876631, 333931827, 346450366]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 489815"),
  "length_m": feet(250, 0, NCR, NCR_N + ": 'At 250 feet long, 136 feet wide'; waymarking: 'more than 250' in length'. The L&I footprint's long side is 83 m with the south building."),
  "width_m": feet(136, 0, NCR, NCR_N + ": across the transepts; the OSM transept part is 41.6 m long."),
  "pediment_apex_m": feet(101, 6, WM, WM_N + ": '101'6\" in height from the pavement to the apex of the pediment'; NCR: 'a pediment that rises 101.5 feet above the ground'."),
  "nave_eave_m": wh(nave["eave"], "mean of the two long edges", "nave", *NAVE_READ),
  "nave_ridge_m": wh(nave["ridge"], "top", "nave", *NAVE_READ),
  "transept_eave_m": wh(trans["eave"], "mean of the two edges", "north transept arm", *TRANS[:2]),
  "transept_ridge_m": wh(trans["ridge"], "top", "north transept arm", *TRANS[:2]),
  "chapel_eave_m": wh(chap["eave"], "mean of the two long edges", "north chapel (1957)", *CHAPEL[:2]),
  "chapel_ridge_m": wh(chap["ridge"], "top", "north chapel (1957)", *CHAPEL[:2]),
  "apse_d_m": est(round(NAVE[3] - NAVE[2], 2), "m", "The rounded apse as wide as the nave, a half circle ending the LiDAR's nave at s 40 m."),
  "apse_top_m": est(29.9, "m", "Where the apse's conical roof meets the nave, from the LiDAR's profile along the axis (29.9 m at s 30 m, falling to 26.8 m at s 38 m); our reading."),
  "portico_width_m": est(21.7, "m", "About 71 ft across the cornice; " + PH1 + "."),
  "portico_depth_m": est(6.0, "m", "From the front (s -39 m on the LiDAR) to the nave's west wall; the OSM portico part is 6.2 m deep."),
  "column_top_m": est(20.7, "m", "Capital tops about 68 ft above the sidewalk; " + PH1 + "."),
  "podium_m": est(1.5, "m", "The top of the steps about 5 ft above the sidewalk; " + PH1 + "."),
  "column_d_m": est(1.3, "m", "About 4.3 ft at the base, low confidence (waymarking says 6 ft); " + PH1 + "."),
  "entablature_m": est(4.8, "m", "Capital tops (68 ft) to the base of the pediment (84 ft), about 16 ft; " + PH1 + "."),
  "pediment_slope": est(round(math.tan(math.radians(26.5)), 3), "rise per run", "About 26.5 degrees; " + PH1 + ". At this slope the apex comes to about 30.9 m, the published 101.5 ft."),
  "dome_d_m": est(20.7, "m", "The drum and dome about 20.7 m across: the OSM dome outline (way 333931827, 20.7 x 20.8 m); waymarking gives 71 ft (21.6 m) at the greatest diameter, the drum's cornice."),
  "drum_base_m": est(28.0, "m", "The drum drawn from just under the nave ridge, where it clears the crossing's roofs (the LiDAR: about 30 m around the dome); its lower part is hidden in every photo."),
  "drum_top_m": est(DRUM_TOP, "m", "The drum cornice about 128 ft (39 m) above grade: the published 209 ft less 81 ft from the cornice to the cross; " + PH2 + ". The LiDAR's dome profile springs at about 39 m."),
  "dome_crown_m": est(CROWN, "m", "The dome's crown: an ellipse fitted to the LiDAR's profile across the dome (43.3 m 9 m from its center, 46.2 m at 7 m, 47.9 m at 5 m) from a 39 m springing rises about 10 m. The photo scaling gives about 51.7 m; the LiDAR is used."),
  "lantern_d_m": est(4.5, "m", "The bell-shaped lantern about a quarter of the dome's width at its widest, scaled from the CC BY 4.0 reference photo (" + P0 + ")."),
  "ball_d_m": feet(6, 8, WM, WM_N + ": 'the ball under the cross is 6'8\"'."),
  "cross_m": feet(11, 0, WM, WM_N + ": 'the 11-foot gold cross'."),
  "height_total_m": feet(209, 0, WM, WM_N + ": 'The total height of the Cathedral is 209' to the top of the 11-foot gold cross'; NCR agrees. The LiDAR's top is 63.32 m (207.7 ft)."),
  "lidar_top_m": lidar(li["heights"]["max_m"], "m above ground", slug, "highest surface return inside L&I 489815 (the cross)"),
  "south_eave_m": lidar(south["heights"]["p50_m"], "m above ground", slug, "median surface height inside OSM way 346450366 (the building south of the cathedral)"),
  "south_ridge_m": lidar(south["heights"]["p99_m"], "m above ground", slug, "99th-percentile surface height inside OSM way 346450366 (its hipped roof's top)"),
 },
 "colors": {
  "brownstone": {"rgb": [150, 106, 92], "estimate": True, "method": "report",
                 "reason": "Brownstone, 'now weather-worn and pinkish in color' (waymarking); reddish to pinkish brown in the 2024 Commons photo (research notes). No license-OK photo on file shows the walls lit, so this is our pick."},
  "copper": photo_color(slug, "0_wikimedia_commons.jpg", (440, 440, 640, 545), P0, "The dome's patinated copper ('A new dome roof was added in 1960. It is copper', NRHP), under an overcast sky"),
  "gold": photo_color(slug, "0_wikimedia_commons.jpg", (510, 232, 546, 266), P0, "The gilded ball under the cross"),
  "window": photo_color(slug, "0_wikimedia_commons.jpg", (380, 580, 410, 660), P0, "A dome dormer's glazing", drop_dark=0.0),
  "roof": aerial_color(m, "osm", 349876632, "The nave roof seen from above"),
  "south_wall": {"rgb": [140, 96, 80], "estimate": True, "method": "report",
                 "reason": "The building south of the cathedral; its material isn't documented (research notes), so a brown masonry pick."},
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(box(*NAVE), "lon, lat", TR.format(*NAVE) + " The nave from behind the portico to the apse's center."),
    "eave_m": "nave_eave_m", "wall_color": "brownstone",
    "roof": {"form": "gable", "ridge_m": "nave_ridge_m", "axis": "long", "color": "roof", "gable_color": "brownstone"},
    "facade": {"bay_m": est(8.5, "m", "About four round-arched clerestory windows along the nave west of the transepts (2024 Commons photo, " + C24 + ", CC BY 4.0; research notes); spacing is our estimate."),
               "window_color": "window",
               "rows": [{"t0_m": est(19.5, "m", "The clerestory windows above the aisle roofs (17.4 m at the nave wall), set 'much higher' at the bishop's wish (Wikipedia); size our estimate."),
                         "t1_m": est(24.5, "m", "Up to about 2 m under the eave; our estimate."), "shape": "arch", "width_m": est(2.5, "m", "Our estimate from the 2024 photo.")}],
               "min_len_m": est(20.0, "m", "The nave's long walls.")}},
   {"type": "portico", "block": src(0, "index", NRHP, "The nave above."),
    "face_deg": est(west_deg, "degrees", "West, the outward normal of the nave's front (the footprint's long axis), onto 18th Street."),
    "width_m": "portico_width_m", "depth_m": "portico_depth_m",
    "columns": src(4, "columns", NRHP, NRHP_N + ": 'portico supported by 4 giant Corinthian columns'."),
    "column_d_m": "column_d_m", "z0_m": "podium_m", "column_top_m": "column_top_m", "entablature_m": "entablature_m",
    "pediment_slope": "pediment_slope", "color": "brownstone", "roof_color": "roof", "tympanum_color": "brownstone"},
   {"type": "block", "outline": est(box(*TRANS), "lon, lat", TR.format(*TRANS)),
    "eave_m": "transept_eave_m", "wall_color": "brownstone",
    "roof": {"form": "hip_rect", "ridge_m": "transept_ridge_m", "color": "roof"},
    "facade": {"bay_m": est(19.5, "m", "One great window per transept end."), "window_color": "window",
               "rows": [{"t0_m": est(15.0, "m", "The south transept's large round-arched window high in the wall (2024 Commons photo; HABS PA-1497-3); size our estimate."),
                         "t1_m": est(24.0, "m", "Our estimate from the same photos."), "shape": "arch", "width_m": est(4.0, "m", "Our estimate from the same photos.")}],
               "min_len_m": est(15.0, "m", "The transept ends and long sides.")}},
   shed("south aisle", S_AISLE, sa, True),
   shed("north aisle", N_AISLE, na, False),
   {"type": "cone", "center": est(APSE_C, "lon, lat", "The apse's center: the nave's axis at s 30.5 m, where its LiDAR roof starts to round off."),
    "z0_m": est(0.0, "m", "The apse wall from the ground."), "base_d_m": "apse_d_m", "top_d_m": "apse_d_m", "top_m": "nave_eave_m", "color": "brownstone"},
   {"type": "cone", "center": est(APSE_C, "lon, lat", "As the apse wall's."), "z0_m": "nave_eave_m", "base_d_m": "apse_d_m",
    "top_d_m": est(0.0, "m", "The apse's half-cone roof rises to a point at the nave."), "top_m": "apse_top_m", "color": "roof"},
   {"type": "dome", "center": est(DOME_C, "lon, lat", "The dome's center: the LiDAR's peak at s 7 m, t 2.75 m (the OSM dome outline agrees within 1 m)."),
    "z0_m": "drum_base_m", "drum_m": est(round(DRUM_TOP - 28.0, 2), "m", "From drum_base_m to drum_top_m."), "drum_color": "copper",
    "base_d_m": "dome_d_m", "top_d_m": "lantern_d_m", "height_m": est(round(CROWN - DRUM_TOP, 2), "m", "From drum_top_m to dome_crown_m."), "color": "copper"},
   {"type": "cone", "center": est(DOME_C, "lon, lat", "The dome's center."), "z0_m": "dome_crown_m", "base_d_m": "lantern_d_m",
    "top_d_m": est(3.0, "m", "The lantern's bell narrowing toward its top, scaled from the reference photo."),
    "top_m": est(round(BALL_BOT - 2.5, 2), "m", "The bell up to about 2.5 m under the ball, scaled from the reference photo."), "color": "copper", "sides": est(16, "count", "Round, as the dome.")},
   {"type": "cone", "center": est(DOME_C, "lon, lat", "The dome's center."), "z0_m": est(round(BALL_BOT - 2.5, 2), "m", "The bell's top."), "base_d_m": est(3.0, "m", "The bell's top."),
    "top_d_m": est(1.0, "m", "The neck under the ball, at the 1 m drawing minimum."), "top_m": est(round(BALL_BOT, 2), "m", "The ball's bottom: the published top less the cross and the ball."),
    "color": "copper", "sides": est(16, "count", "Round, as the dome.")},
   {"type": "cone", "center": est(DOME_C, "lon, lat", "The dome's center."), "z0_m": est(round(BALL_BOT, 2), "m", "The ball's bottom."), "base_d_m": "ball_d_m", "top_d_m": "ball_d_m",
    "top_m": est(round(BALL_TOP, 2), "m", "The ball's top, under the 11 ft cross."), "color": "gold", "sides": est(8, "count", "The ball drawn as a short octagonal drum.")},
   {"type": "cone", "center": est(DOME_C, "lon, lat", "The dome's center."), "z0_m": est(round(BALL_TOP, 2), "m", "The ball's top."),
    "base_d_m": est(0.6, "m", "The cross drawn as a thin mast: its arms are under the 1 m drawing rule."), "top_d_m": est(0.6, "m", "As its base."),
    "top_m": "height_total_m", "color": "gold", "sides": est(4, "count", "A thin four-sided mast stands in for the cross.")},
   {"type": "block", "outline": est(box(*CHAPEL), "lon, lat", TR.format(*CHAPEL) + " The 1957 chapel wing on the north side ('ENLARGED OCTOBER 20, 1957', research notes)."),
    "eave_m": "chapel_eave_m", "wall_color": "brownstone",
    "roof": {"form": "gable", "ridge_m": "chapel_ridge_m", "axis": "long", "color": "roof", "gable_color": "brownstone"}},
   {"type": "block", "outline": src(south["ring"], "lon, lat", OSMW.format(346450366), "OSM way 346450366, a three-story hipped building south of the cathedral (possibly the rectory, unverified), ODbL."),
    "eave_m": "south_eave_m", "wall_color": "south_wall", "roof": {"form": "hip_rect", "ridge_m": "south_ridge_m", "color": "roof"}},
   *[tier(r_, z, a) for r_, z, a in tiers],
  ],
  "windows": "detail paint (kit_params.parts facade): clerestory windows along the nave and a great arched window in each transept end; the aisles are windowless",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Photographs measured: HABS PA-1497 (Jack E. Boucher, 1973, public domain), " + H1 + " and " + H2,
             "Reference photo: Kidfly182 / Wikimedia Commons, CC BY 4.0, " + P0],
 "review": {"open_questions": ["No primary dimensions exist; overall sizes and the 101.5 ft and 209 ft heights are secondary (waymarking, NCR) and the shapes are traced on the LiDAR.",
                               "The drum's lower height, the lantern's shape and the dome's dormers (about eight) aren't documented; the dome is a smooth copper dome.",
                               "The brownstone's color is a pick: the only license-OK photo on file is the dome against an overcast sky. The 2024 Commons photo (CC BY 4.0, " + C24 + ") shows the walls and could be added as a reference.",
                               "The south building (OSM way 346450366) is inside the L&I footprint; whether it is the rectory is unverified.",
                               "The south-side bay count and window sizes aren't documented; the clerestory and transept windows are estimates."]},
}
write(d)
