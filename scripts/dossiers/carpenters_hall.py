"""Builds config/landmarks/carpenters_hall.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Carpenters' Hall (Robert Smith, 1770-74):
a two-story Flemish-bond brick building on a Greek-cross plan, a main block
running east to west with pedimented pavilions projecting north (Chestnut
Street, through Carpenters' Court) and south (the garden), under gable roofs
crowned by an octagonal cupola with a dome, a lantern and a gilded ball, and
chimneys at the east and west gable ends. The camera, from the southwest,
sees the south pavilion, the west gable end and the cupola.

No written plan size or height exists (HABS PA-1398, the NHL nomination and
Wikipedia were checked; research notes). Every size is an estimate scaled
from the 1932 HABS north front (sheet 1, its 15 ft bar) and the ca. 1898
Hillman plan (HABS photo PA-1398-10, its 30 ft bar), both public domain;
the two disagree by 4-6%. Heights are above grade at the foot of the north
steps; the LiDAR (above its ground ring; the site is near level) is a
cross-check only.

Usage: uv run python scripts/dossiers/carpenters_hall.py
"""
import math

from dossier_lib import *

slug = "carpenters_hall"
m = measure(slug)
HABS = "https://www.loc.gov/item/pa1131/?fo=json"
HABS_N = "HABS PA-1398, Carpenters' Company Hall (Library of Congress, public domain)"
S1 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1131/sheet/00001a.tif"
PLAN = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1131/photos/137346pu.tif"
FRONTS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1131/photos/137344pu.tif"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/70000552_text"
NHL_N = "NRHP/NHL nomination, Carpenters' Hall (70000552)"
P0 = "https://www.loc.gov/resource/hhh.pa1131.color.368257c"


def el(feet_, what):
    """A height scaled off the 1932 HABS north front."""
    return est(r(ft(feet_)), "m", f"{what}: about {feet_} ft above grade, scaled on HABS sheet 1 (F. L. White, 1932; {S1}) at its "
                                   "15 ft bar, 98.8 px/ft (research notes, research_batch3_independence_carpenters.md); about +-1 ft.")


def pl(m_, what):
    return est(m_, "m", f"{what}, scaled on the ca. 1898 Hillman main floor plan (HABS photo PA-1398-10, {PLAN}) at its 30 ft bar and "
                        "checked against the 1932 north front (they differ by 4-6%; research notes).")


li = outline(m, "li", 489057)
ew = outline(m, "osm", 335689523)   # the east-west arm (traced at its eaves)
ns = outline(m, "osm", 335689524)   # the north-south arm with the pavilions
cup = outline(m, "osm", 335689522)  # the cupola
EW_L, EW_W = 15.0, 8.6
NS_L, NS_W = 14.8, 8.63
arm_ew = rect_in(ew["ring"], EW_L, EW_W)
arm_ns = rect_in(ns["ring"], NS_L, NS_W)
(_, _), u_ew, _, _, _, _ = axes_m(ew["ring"])
ew_bearing = bearing_of(u_ew) % 180.0
cx, cy = [sum(p[i] for p in cup["ring"][:-1]) / (len(cup["ring"]) - 1) for i in (0, 1)]
CUP = [round(cx, 7), round(cy, 7)]
# rect_in's +along follows the outline's long axis (u); whichever end lies west
# gets the west chimney
if 0 <= bearing_of(u_ew) % 360 < 180:   # +u points east-ish
    chim = {"west": rect_in(ew["ring"], 0.9, 1.8, along=-(EW_L / 2 - 0.45)), "east": rect_in(ew["ring"], 0.9, 1.8, along=EW_L / 2 - 0.45)}
else:
    chim = {"west": rect_in(ew["ring"], 0.9, 1.8, along=EW_L / 2 - 0.45), "east": rect_in(ew["ring"], 0.9, 1.8, along=-(EW_L / 2 - 0.45))}

CUP_FLAT = ft(10.1)
FAC = lambda bay, why: {
    "bay_m": est(bay, "m", why), "window_color": "window",
    "rows": [{"t0_m": est(1.6, "m", "First-floor windows (shuttered), proportioned to the 1932 HABS north front: floor over a raised base, belt course at 22.2 ft; our estimate."),
              "t1_m": est(4.4, "m", "As the row's first value."), "width_m": est(1.2, "m", "About 4 ft openings, as the north front's; our estimate.")},
             {"t0_m": est(7.6, "m", "Second-floor windows, between the belt course (22.2 ft) and the cornice (35.3 ft) on the 1932 north front; our estimate."),
              "t1_m": est(9.9, "m", "As the row's first value."), "width_m": est(1.2, "m", "As the first floor's.")}],
    "bands": [{"t0_m": est(6.55, "m", "The white belt course at the second floor, 22.2 ft (HABS sheet 1; NHL: 'a white beltcourse'), drawn 0.5 m deep."),
               "t1_m": est(7.05, "m", "As the band's foot."), "color": "trim"}],
    "surround": {"width_m": est(0.3, "m", "White window surrounds and first-floor shutters (NHL: 'classical surrounds with white shutters'), a drawing cue."), "color": "trim"},
    "min_len_m": est(3.0, "m", "The pavilion fronts, the side arms' faces and the gable ends.")}

d = {
 "slug": slug, "name": "Carpenters' Hall", "wikidata": "Q1093592", "kit": "steeple_block",
 "about": ("Carpenters' Hall at 320 Chestnut St. (Robert Smith, 1770-74), at the end of Carpenters' Court: 'a two-story brick "
           "building with central pedimented pavilions projecting north and south which gives the structure a Greek cross plan' "
           "(NHL), Flemish bond with dark glazed headers and white trim, gable roofs 'crowned by a central octagonal cupola with "
           "chimneys located at the east and west gable ends'. No written dimensions exist: sizes are scaled from the 1932 HABS "
           "north front and the ca. 1898 Hillman plan; the LiDAR's top (21.8 m) matches the scaled ball."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 489057, about 18.9 x 18.6 m (it includes the north steps). OSM way 261314259 and its parts (the two arms, the cupola) cover the same building.",
               "replaces": {"li_footprint_ids": [489057], "osm_ways": [261314259, 335689524, 335689523, 335689522, 335799889]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 489057"),
  "ew_length_m": pl(EW_L, "The east-west arm about 48.3 ft between wall faces (50.2 ft on the 1932 front); 15.0 m taken"),
  "ew_depth_m": pl(EW_W, "The main block's depth, the east and west arms, about 28.2 ft"),
  "ns_length_m": pl(NS_L, "Pavilion to pavilion about 48.6 ft between wall faces"),
  "ns_width_m": pl(NS_W, "The pavilions about 28.3 ft wide (30.1 ft on the 1932 front)"),
  "eave_m": el(35.3, "The main cornice's top, with its Greek fret"),
  "ridge_m": el(45.0, "The east-west main ridge"),
  "pediment_m": el(44.7, "The pavilions' pediment apex (the north-south ridge)"),
  "chimney_m": el(49.3, "The east and west chimney tops"),
  "cupola_base_m": est(r(ft(45.0) - 0.7), "m", "The cupola drawn from just under the ridge, so it sits on the roof."),
  "cupola_top_m": el(57.1, "The octagonal cupola's cornice top"),
  "cupola_d_m": est(r(CUP_FLAT / math.cos(math.pi / 8)), "m", "The cupola about 10.1 ft wide (flat to flat) on HABS sheet 1 (" + S1 + "), so about 10.9 ft across its corners; OSM part 335689522 is about 3.8 m across at its cornice."),
  "dome_top_m": el(62.4, "The cupola's dome top"),
  "lantern_d_m": est(1.0, "m", "The small lantern about 3 ft wide, scaled on HABS sheet 1 (" + S1 + ")."),
  "lantern_top_m": el(67.7, "The lantern's top"),
  "height_total_m": est(r(ft(71.0) + 0.3), "m", "The gilded ball's center about 71.0 ft (HABS sheet 1, " + S1 + ") plus its radius; the weather vane above (about 79 ft) is too thin to draw or to register in the LiDAR, whose top is 21.8 m."),
  "lidar_top_m": lidar(li["heights"]["max_m"], "m above ground", slug, "maximum surface height inside L&I 489057 (the lantern and ball)"),
 },
 "colors": {
  "brick": {"rgb": [134, 64, 50], "estimate": True, "method": "report",
            "reason": "Red brick in Flemish bond with dark glazed headers (NHL; the 1898 drawing: 'Black headers and Red stretchers'); the only color photo (HABS, faded film) has a strong magenta cast, so this is our pick."},
  "trim": {"rgb": [228, 226, 216], "estimate": True, "method": "report", "reason": "White cornice, pediments, belt course, surrounds and cupola (NHL; observed in the CC photos, research notes); our pick."},
  "dome": {"rgb": [168, 170, 170], "estimate": True, "method": "report", "reason": "The cupola's dome painted silver-gray (observed in the CC BY and CC0 photos, research notes); our pick."},
  "gilt": {"rgb": [196, 160, 84], "estimate": True, "method": "report", "reason": "The gilded ball and vane (observed, research notes); our pick."},
  "louver": {"rgb": [70, 72, 74], "estimate": True, "method": "report", "reason": "The cupola's arched louvered openings, in shade; our pick."},
  "window": {"rgb": [44, 40, 40], "estimate": True, "method": "report", "reason": "Dark window glass; our pick."},
  "roof": aerial_color(m, "li", 489057, "The roofs seen from above (dark gray in the photos)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(arm_ew, "lon, lat", "The east-west arm, ew_length_m by ew_depth_m, centered in OSM part 335689523 (traced at the eaves, 16.5 x 8.6 m)."),
    "eave_m": "eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "ridge_m", "axis": "long", "color": "roof", "gable_color": "brick",
             "paint": {"rake": {"w_m": est(0.8, "m", "The gable ends' white raking cornices (four projecting gable ends, NHL), a drawing cue."), "color": "trim"}}},
    "cornice": {"depth_m": est(0.45, "m", "The fret cornice's projection, drawn as a slab."), "thick_m": est(0.6, "m", "Drawn thickness."), "color": "trim"},
    "facade": FAC(2.95, "Bays about 9.7 ft apart: the side arms' one window per floor and the west gable's two bays flanking the chimney breast (1898 plan); our estimate.")},
   {"type": "block", "outline": est(arm_ns, "lon, lat", "The north-south arm with the pavilions, ns_length_m by ns_width_m, centered in OSM part 335689524."),
    "eave_m": "eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "pediment_m", "axis": "long", "color": "roof", "gable_color": "brick",
             "paint": {"rake": {"w_m": est(0.8, "m", "The pavilions' pediment cornices, white (HABS sheet 1), a drawing cue."), "color": "trim"}}},
    "cornice": {"depth_m": est(0.45, "m", "The fret cornice's projection, drawn as a slab."), "thick_m": est(0.6, "m", "Drawn thickness."), "color": "trim"},
    "facade": FAC(2.85, "Three axes across each pavilion: the center door and two windows below, three windows above (the 1898 south front, " + FRONTS + ").")},
   *[{"type": "block", "outline": est(chim[k], "lon, lat", "The " + k + " gable end's chimney, about 1.8 x 0.9 m (scaled on HABS sheet 1), on the end wall."),
      "z0_m": est(10.0, "m", "Drawn from inside the roof, under the eave."), "eave_m": "chimney_m", "wall_color": "brick", "roof": {"form": "flat", "color": "brick"}}
     for k in ("west", "east")],
   {"type": "block", "outline": est(ngon_at(CUP, r(CUP_FLAT / math.cos(math.pi / 8)), 8, face_deg=round(ew_bearing + 90, 1)), "lon, lat",
                                    "The octagonal cupola, cupola_d_m across its corners, at OSM part 335689522's center, square to the arms."),
    "z0_m": "cupola_base_m", "eave_m": "cupola_top_m", "wall_color": "trim", "roof": {"form": "flat", "color": "dome"},
    "facade": {"bay_m": est(1.2, "m", "One arched louvered opening per face of the octagon (HABS sheet 1)."), "window_color": "louver",
               "rows": [{"t0_m": est(1.3, "m", "The openings from about 3 ft above the ridge, scaled on HABS sheet 1."), "t1_m": est(3.6, "m", "To under the cupola's cornice; same sheet."),
                         "shape": "arch", "width_m": est(0.8, "m", "About 2.6 ft wide; same sheet.")}],
               "min_len_m": est(1.0, "m", "Each face of the octagon, about 1.3 m.")}},
   {"type": "cone", "center": est(CUP, "lon, lat", "The cupola's axis (OSM part 335689522)."), "z0_m": "cupola_top_m", "base_d_m": "cupola_d_m",
    "top_d_m": "lantern_d_m", "top_m": "dome_top_m", "color": "dome", "sides": src(8, "count", NHL, NHL_N + ": 'octagonal cupola'."),
    "face_deg": est(round(ew_bearing + 90, 1), "degrees", "Square to the arms.")},
   {"type": "cone", "center": est(CUP, "lon, lat", "The cupola's axis."), "z0_m": "dome_top_m", "base_d_m": "lantern_d_m",
    "top_d_m": est(0.6, "m", "The lantern's bell-cast cap narrowing to the ball, scaled on HABS sheet 1."), "top_m": "lantern_top_m", "color": "trim",
    "sides": src(8, "count", NHL, NHL_N + ": the octagonal cupola's lantern."), "face_deg": est(round(ew_bearing + 90, 1), "degrees", "Square to the arms.")},
   {"type": "cone", "center": est(CUP, "lon, lat", "The cupola's axis."), "z0_m": "lantern_top_m", "base_d_m": est(0.6, "m", "The ball about 2 ft across, drawn as a taper (under the 1 m rule)."),
    "top_d_m": est(0.0, "m", "A point at the ball's top."), "top_m": "height_total_m", "color": "gilt",
    "sides": est(8, "count", "Drawn as an octagonal taper, as the lantern."), "face_deg": est(round(ew_bearing + 90, 1), "degrees", "Square to the arms.")},
  ],
  "windows": "detail paint (kit_params.parts facade): two rows of white-framed windows and the white belt course on the pavilions, side arms and gable ends; arched louvers on the cupola",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Measured drawings and photos: " + HABS_N + ", https://www.loc.gov/item/pa1131/",
             "Description: " + NHL_N + ", " + NHL, "Reference photo: HABS, public domain, " + P0],
 "review": {"open_questions": [
  "No written dimensions: every size and height is scaled from the 1932 HABS north front and the ca. 1898 plan, which disagree by 4-6%.",
  "No measured south or west elevation and no license-OK photo of either face; the south windows follow the 1898 drawing, the west bays the 1898 plan.",
  "Colors are picks: the only color photo on file (HABS) is faded to magenta.",
  "The pavilions' pediment oculi, the north door's portico and the weather vane are under the 1 m drawing rule or not modeled.",
 ]},
}
write(d)
