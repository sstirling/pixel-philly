"""Builds config/landmarks/reading_terminal.json (see dossier_lib.py for how and why).

Phase 3, batch "sheds_walls_rows". The Reading Terminal: F.H. Kimball's 1893
headhouse on Market Street at 12th (pink granite, pink brick and cream-white
terra cotta under a copper cornice) and, behind it, the Wilson Brothers'
train shed, a single 259 ft 8 in span of paired three-hinged arches over the
Reading Terminal Market, now the Pennsylvania Convention Center's Grand Hall,
with the enclosed bridge over Arch Street at its north end.

Split with convention_center.py: this dossier models the headhouse, the
concourse behind it, the shed and the Arch Street bridge (OSM ways 42784822,
335828056, 335293079, 335828068, 335512395; L&I 131711, 10665). The 1993
halls north of Arch and the 2011 expansion are convention_center.

Heights are above the street (Wilson's "pavement"), the LiDAR's ground ring
datum too; the shed's eave and crown are read off the LiDAR, so its rise is
never a mix of Wilson's figures and LiDAR heights (the Girard lesson).
Wilson's own heights are kept as cross-checks (eave about 16.4 m, ventilator
37.4 m, against the LiDAR's 17.5 m and 37.8 m).

The shed's arches stand inside the roof: the 2024 aerial shows no transverse
rib lines on the membrane, so none are painted. It does show the central
monitor, glazed over part of its length, which is built.

Usage: uv run python scripts/dossiers/reading_terminal.py
"""
import numpy as np
from shapely.geometry import Polygon

from dossier_lib import *

slug = "reading_terminal"
m = measure(slug)
WILSON = "https://archive.org/download/transactionsofam34amer/transactionsofam34amer_djvu.txt"
WILSON_N = ("Joseph M. Wilson, 'The Philadelphia and Reading Terminal Railroad and Station in Philadelphia,' Trans. ASCE vol. "
            "XXXIV (1895), public domain (archive.org OCR text)")
NHL = "https://npgallery.nps.gov/GetAsset/4610585f-2c0a-40f2-8419-5971375b3c70"
NHL_N = "NHL nomination, Philadelphia and Reading Railroad: Terminal Station and Trainshed (NRIS 72001170, 1976)"
SIKA = "https://usa.sika.com/dam/dms/us01/6/penn-covention-center-sika-at-work.pdf"
LITHO = "https://commons.wikimedia.org/wiki/File:New_Terminal_Depot_at_Philadelphia_LOC_01533v.jpg"
HIGH = ("https://commons.wikimedia.org/wiki/File:Reading_Terminal_and_Market_Building,_extensively_renovated_in_the_1990s,_with_"
        "parts_of_it_becoming_the_new_Pennsylvania_Convention_Center_in_Philadelphia,_Pennsylvania_LCCN2011633558.tif")
PHOTO = ("Scaled from Carol M. Highsmith's near-frontal photo of the Market Street front (public domain, " + HIGH +
         "; research notes), 267 ft across; about +-10%")
LID = "the LiDAR (PASDA 7154) in the shed's own axes (scripts/dossiers/dossier_lib.py lidar_axes_grid), our tracing"

# --- the shed, in the axes of OSM way 335828056 (s along it, +s south; t across, +t east)
shed_o = outline(m, "osm", 335828056)
G = lidar_axes_grid(m, shed_o["ring"], pad_m=30)
S0, S1, T0, T1 = -78.0, 78.0, -40.5, 43.5     # the vault's ends and eaves on the LiDAR
shed = rect_in(shed_o["ring"], S1 - S0, T1 - T0, along=(S0 + S1) / 2, across=(T0 + T1) / 2)
wing = lidar_wing(G, -60, 60, T0, T1, "s")
EAVE = wing["eave"]
ss, tt, z = G
J = (ss > -60) & (ss < 60)
I = (tt >= T0) & (tt <= T1)
prof, tc = np.nanmedian(z[np.ix_(I, J)], axis=1), tt[I]
RIDGE_T = float(tc[int(np.nanargmax(prof))])


def arc(t, crown):
    """The barrel's circular arc through both eaves and the crown."""
    a, h = (T1 - T0) / 2, crown - EAVE
    R = (a * a + h * h) / (2 * h)
    y = t - (T0 + T1) / 2
    return EAVE + h - R + np.sqrt(np.maximum(R * R - y * y, 0))


# the crown of the best-fitting arc, leaving out the monitor and the eave lines
fit = (np.abs(tc - RIDGE_T) > 6) & (tc > T0 + 1) & (tc < T1 - 1)
CROWN = float(min(np.arange(30.0, 37.0, 0.05), key=lambda c: float(np.nansum((arc(tc[fit], c) - prof[fit]) ** 2))))
RES = float(np.sqrt(np.nanmean((arc(tc[fit], CROWN) - prof[fit]) ** 2)))
MON = np.abs(tc - RIDGE_T) < 3
MON_TOP = float(np.nanmedian(prof[MON]))
MT0, MT1 = round(RIDGE_T - 4, 1), round(RIDGE_T + 4, 1)
rect_s = lambda s0, s1, t0, t1: rect_in(shed_o["ring"], s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)

# --- the headhouse, in the axes of OSM way 335293079 (+s west along Market, +t south toward Market)
hh_o = outline(m, "osm", 335293079)
(hcx, hcy), hu, HL, HW, h_to_m, h_to_ll = axes_m(hh_o["ring"])
REC_S, REC_D = 16.0, 3.5                       # the recessed center: half its length, its depth
recess = rect_in(hh_o["ring"], 2 * REC_S, REC_D, along=0.0, across=HW / 2 - REC_D / 2)
main_poly = Polygon(hh_o["ring"]).difference(Polygon(recess)).buffer(0)
main = [[round(x, 7), round(y, 7)] for x, y in list(main_poly.exterior.coords)]
conc_o = outline(m, "osm", 335512395)
shed_big = outline(m, "osm", 42784822)

# floor levels above the curb: Wilson's story table from the first floor, about 0.8 m up
# (first floor +39.75 ft, curbs +36.16 to +38.09 ft, city datum)
F1 = ft(39.75 - 37.125)
FLOORS = {"2": F1 + ft(23, 3), "3": F1 + ft(23, 3) + ft(35), "4": F1 + ft(23, 3) + ft(35) + ft(16)}
for k in range(5, 8):
    FLOORS[str(k)] = FLOORS[str(k - 1)] + ft(13, 6)
FLOORS["attic"] = FLOORS["7"] + ft(13, 6)
STORY = "Wilson's story table (" + WILSON_N + ", p. 130), from a first floor about 0.8 m above the curb"


def row(t0, t1, w, shape="arch", why=""):
    return {"t0_m": est(r(t0, 2), "m", why or "Window opening; " + PHOTO + "."), "t1_m": est(r(t1, 2), "m", "As the row's first value."),
            "shape": shape, "width_m": est(w, "m", "Opening width; " + PHOTO + ".")}


d = {
 "slug": slug, "name": "Reading Terminal", "wikidata": "Q339098", "kit": "shed",
 "about": ("The Reading Railroad's 1893 terminal: the eight-story headhouse on Market Street at 12th (F.H. Kimball with Wilson "
           "Brothers), 'pink eastern granite for the height of the basement and first story, and above that of pink brick and "
           "cream-white terra cotta' under a copper cornice, its center recessed above a second-floor loggia; behind it the "
           "50 ft concourse and the train shed, one 259 ft 8 in span of paired three-hinged arches 50 ft 2 in apart over the "
           "Reading Terminal Market, roofed since 2017 in a reflective gray membrane, with a central glazed monitor; and the "
           "enclosed bridge over Arch Street into the Convention Center. The shed is now the Convention Center's Grand Hall."),
 "footprint": {"polygons": [shed_big["ring"], hh_o["ring"]], "source": OSMW.format(42784822),
               "note": "OSM ways 42784822 (the shed with the Arch Street bridge) and 335293079 (the headhouse), ODbL.",
               "replaces": {"li_footprint_ids": [131711, 10665],
                            "osm_ways": [42784822, 335828056, 335293079, 335828068, 335512395]}},
 "dims": {
  "ground_navd88_m": lidar(shed_o["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 335828056"),
  "span_pins_m": feet(259, 8, WILSON, WILSON_N + ", p. 135: 'Span, center to center of pins at springing 259 8'; the NHL agrees."),
  "span_out_m": feet(266, 6, WILSON, WILSON_N + ", p. 135: 'Total span out to out of building line 266 6'."),
  "springing_m": feet(20, 6, WILSON, WILSON_N + ", p. 135: 'Height from pavement to center of pin at springing 20 6'."),
  "ventilator_m": feet(122, 9, WILSON, WILSON_N + ", p. 135: 'Extreme height from pavement 122 9' (the ventilator ridge); a cross-check for monitor_top_m."),
  "arch_pair_m": feet(50, 2, WILSON, WILSON_N + ", p. 136: 'the arches are arranged in pairs, placed 50 ft. 2 ins. apart, center to center'."),
  "shed_length_m": feet(501, 8, WILSON, WILSON_N + ", p. 135: 'Length of train-shed, center to center of end trusses 501 8'."),
  "track_deck_m": feet(25, 0, WILSON, WILSON_N + ", p. 127: 'The elevation of the railway tracks being about 25 ft. above the street grades'."),
  "shed_eave_m": src(EAVE, "m above ground", PASDA, "Measured: the shed's median height profile across its ridge, 0.5 m in from each eave (" + LID +
                     "; scripts/dossiers/dossier_lib.py lidar_wing). Wilson's figures give about 16.4 m (springing pin 20 ft 6 in plus 33 ft 4.5 in to the eave)."),
  "shed_crown_m": est(round(CROWN, 2), "m", f"The crown of the circular arc through both eaves that best fits the LiDAR's cross-section ({LID}), leaving out the monitor; "
                      f"rms misfit {RES:.1f} m. The real arch is pointed and three-centered (Wilson: radii of 120 and 310 ft), steeper at the haunches; the "
                      "monitor hides its apex."),
  "monitor_top_m": src(round(MON_TOP, 2), "m above ground", PASDA, "Measured: median of the cross-section within 3 m of the ridge, over the middle 120 m (" + LID +
                       "). Wilson's ventilator: 37.4 m."),
  "bridge_top_m": est(21.0, "m", "The enclosed bridge over Arch Street, about 21 m above the street on the LiDAR's profile north of the shed (" + LID + ")."),
  "bridge_side_m": est(16.0, "m", "Lower strips along the bridge's sides, about 16 m on the same profile."),
  "headhouse_width_m": feet(267, 0, NHL, NHL_N + ": 'It is 267 feet wide and 100 feet deep'."),
  "headhouse_depth_m": feet(100, 6, WILSON, WILSON_N + ", p. 129: 'the depth of the structure on Twelfth Street is 100 ft. 6 ins.'"),
  "headhouse_roof_m": lidar(hh_o["heights"]["p50_m"], "m above ground", slug, "median surface height over OSM way 335293079, the headhouse's roof plane "
                            "(Wilson's story table gives about 43.3 m to the apex, his stated total about 47 m; the LiDAR sits between)"),
  "loggia_top_m": est(19.0, "m", "The balustrade over the second-floor loggia in the recessed center, about 19 m on the LiDAR (OSM 335293079's front strip); "
                      "the photo gives about 20.3 m (" + PHOTO + ")."),
  "concourse_m": lidar(conc_o["heights"]["p50_m"], "m above ground", slug, "median surface height over OSM way 335512395, the one-story concourse behind the headhouse"),
  "bay_m": feet(20, 0, WILSON, WILSON_N + ", p. 129: the planning unit 'of 16 ft. north and south by 20 ft. east and west'; the Market front's 12 arched bays fall on it (photo, research notes)."),
  "height_total_m": lidar(hh_o["heights"]["p50_m"], "m above ground", slug, "the headhouse's roof plane, the model's top (the shed's monitor is lower)"),
 },
 "colors": {
  "pink_brick": {"rgb": [196, 142, 122], "estimate": True, "method": "report",
                 "reason": "Wilson p. 130: 'pink brick and cream-white terra cotta'; no license-OK color photo of the front is on file, so this is our pick (the 1891 lithograph shows salmon pink)."},
  "granite": {"rgb": [176, 140, 128], "estimate": True, "method": "report", "reason": "Wilson p. 130: 'pink eastern granite' for the basement and first story; our pick."},
  "terracotta": {"rgb": [228, 216, 194], "estimate": True, "method": "report", "reason": "Wilson p. 130: 'cream-white terra cotta'; our pick."},
  "copper": {"rgb": [112, 142, 126], "estimate": True, "method": "report", "reason": "Wilson p. 130: 'The upper part of the cornice ... is of copper'; weathered copper, our pick."},
  "brick": {"rgb": [150, 84, 68], "estimate": True, "method": "report", "reason": "The shed's side walls, 'brick with pink granite base-course and caps' (Wilson p. 138); our pick."},
  "window": {"rgb": [44, 46, 52], "estimate": True, "method": "report", "reason": "Dark window openings and the iron-and-glass upper walls; our pick."},
  "end_glass": {"rgb": [96, 108, 116], "estimate": True, "method": "report",
                "reason": "The glazed gable ends with copper on the unglazed parts (Wilson p. 138); today's north end isn't described (research notes). Our pick."},
  "skylight": {"rgb": [64, 74, 84], "estimate": True, "method": "report", "reason": "The dark glazing along part of the central monitor on the 2024 aerial (observation); our pick."},
  "bridge": {"rgb": [198, 192, 182], "estimate": True, "method": "report", "reason": "The enclosed bridge's light cladding (2024 aerial, observation); our pick."},
  "roof": aerial_color(m, "osm", 42784822, "The shed's membrane roof seen from above (Sika: 'reflective gray', 2017)"),
  "hh_roof": aerial_color(m, "osm", 335293079, "The headhouse's roof seen from above"),
 },
 "kit_params": {
  "parts": [
   # the shed: walls to the eave, the barrel vault over them
   {"type": "block", "outline": est(shed, "lon, lat", f"The shed traced on the LiDAR: s {S0:.0f}..{S1:.0f} m, t {T0}..{T1} m in OSM way 335828056's axes ({LID}). "
                                    "About 156 x 84 m against Wilson's 501 ft 8 in (center to center of end trusses) and 266 ft 6 in out to out."),
    "eave_m": "shed_eave_m", "wall_color": "brick",
    "roof": {"form": "barrel", "ridge_m": "shed_crown_m", "color": "roof", "gable_color": "end_glass",
             "segments": est(16, "count", "Sixteen flat strips across the span, each shading as one band.")},
    "facade": {"bay_m": est(r(ft(50, 2) / 3, 3), "m", "Three window axes per arch bay, as the 1891 lithograph shows on the 12th Street wall (" + LITHO + ")."),
               "window_color": "window",
               "rows": [row(1.5, 5.6, 3.2, why="The market's large windows between pilasters (Wilson p. 139: 'large windows occupying almost the whole area'); sizes are our estimate from the lithograph."),
                        row(9.0, 16.2, 3.6, why="The iron-and-glass wall above the track deck (Wilson p. 138); arched heads as the lithograph shows; sizes are our estimate.")],
               "bands": [{"t0_m": est(0.0, "m", "The pink granite base course (Wilson p. 138)."), "t1_m": est(1.2, "m", "Drawn 1.2 m (the 1 m rule)."), "color": "granite"},
                         {"t0_m": est(6.4, "m", "The granite caps at the track deck (Wilson p. 138), about 21-25 ft up."), "t1_m": est(7.6, "m", "To the track deck (track_deck_m)."), "color": "granite"}],
               "min_len_m": est(60.0, "m", "The long side walls (12th Street faces the camera); the ends are glazed.")}},
   # the central monitor along the ridge: plain, glazed over part of its length, plain
   *[{"type": "block", "outline": est(rect_s(a, b, MT0, MT1), "lon, lat", f"The central monitor, 8 m wide along the ridge (LiDAR: a 2.3 m step up either side), s {a}..{b} m. " + why),
      "z0_m": est(round(CROWN - 1.0, 2), "m", "From just inside the vault."), "eave_m": "monitor_top_m", "wall_color": "end_glass",
      "roof": {"form": "flat", "color": col}}
     for a, b, col, why in ((-74.0, 7.0, "roof", "Membrane-covered (2024 aerial)."),
                            (7.0, 58.0, "skylight", "The dark glazed stretch on the 2024 aerial, about 20-71 m from the south end (our measurement)."),
                            (58.0, 74.0, "roof", "Membrane-covered (2024 aerial)."))],
   # the bridge over Arch Street, in line with the shed
   {"type": "block", "outline": est(rect_s(-99.3, S0, -13.0, 18.0), "lon, lat", "The enclosed bridge over Arch Street, about 31 m wide, from the shed's north end to the Convention Center's face (" + LID + ")."),
    "eave_m": "bridge_top_m", "wall_color": "bridge", "roof": {"form": "flat", "color": "bridge"}},
   *[{"type": "block", "outline": est(rect_s(-99.3, S0, a, b), "lon, lat", "A lower strip along the bridge's side (" + LID + ")."),
      "eave_m": "bridge_side_m", "wall_color": "bridge", "roof": {"form": "flat", "color": "bridge"}} for a, b in ((-17.5, -13.0), (18.0, 22.5))],
   # the concourse between the headhouse and the shed
   {"type": "block", "outline": src(conc_o["ring"], "lon, lat", OSMW.format(335512395), "OSM way 335512395, the concourse ('great passenger corridor or lobby, 50 ft. wide', Wilson p. 134), ODbL."),
    "eave_m": "concourse_m", "wall_color": "brick", "roof": {"form": "flat", "color": "hh_roof"}},
   # the headhouse
   {"type": "block", "outline": est(main, "lon, lat", "OSM way 335293079 (ODbL) less the recessed center of the Market front (" + PHOTO + "; the LiDAR's roof edge steps back about 3.5 m over the middle 32 m)."),
    "eave_m": "headhouse_roof_m", "wall_color": "pink_brick", "roof": {"form": "flat", "color": "hh_roof"},
    "cornice": {"depth_m": est(1.2, "m", "The projecting copper cornice (Wilson p. 130; photo), drawn as a slab for its shadow line."),
                "thick_m": est(1.5, "m", "Drawn thickness."), "color": "copper"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [row(1.6, 6.6, 3.6, why="The ground floor's 12 arched bays (photo, research notes); sizes are our estimate."),
                        row(FLOORS["2"] + 1.5, FLOORS["3"] - 2.0, 2.8, why="The tall second story (35 ft floor to floor, " + STORY + "); arched windows, sizes our estimate."),
                        row(FLOORS["3"] + 1.0, FLOORS["4"] - 1.0, 2.4, why="Third floor, " + STORY + "; arched (photo)."),
                        row(FLOORS["4"] + 1.0, FLOORS["5"] - 0.8, 2.4, why="Fourth floor, " + STORY + "; arched (photo)."),
                        row(FLOORS["5"] + 1.0, FLOORS["6"] - 0.8, 2.4, why="Fifth floor, " + STORY + "; arched (photo)."),
                        row(FLOORS["6"] + 1.0, FLOORS["7"] - 0.8, 2.4, why="Sixth floor, " + STORY + "; arched (photo: four tiers of arched windows above the second story)."),
                        row(FLOORS["7"] + 1.0, FLOORS["attic"] - 0.9, 2.0, shape="rect", why="Seventh floor, " + STORY + "; square-headed (photo)."),
                        row(FLOORS["attic"] + 0.8, FLOORS["attic"] + 2.0, 1.2, why="The attic frieze's round oculi (photo), drawn 1.2 m (the 1 m rule).")],
               "bands": [{"t0_m": est(0.0, "m", "Wilson p. 130: 'pink eastern granite for the height of the basement and first story'."),
                          "t1_m": est(8.5, "m", "The granite's top, about 28 ft; " + PHOTO + "."), "color": "granite"},
                         {"t0_m": est(r(FLOORS["3"] - 0.6, 2), "m", "A terra cotta string course at the third floor (photo), a drawing cue."),
                          "t1_m": est(r(FLOORS["3"] + 0.4, 2), "m", "A 1 m line (the drawing rule)."), "color": "terracotta"},
                         {"t0_m": est(r(FLOORS["attic"] - 0.5, 2), "m", "The terra cotta band under the attic frieze (photo), a drawing cue."),
                          "t1_m": est(r(FLOORS["attic"] + 0.5, 2), "m", "A 1 m line."), "color": "terracotta"}],
               "min_len_m": est(10.0, "m", "The Market front, the 12th Street side and the recess's walls.")}},
   {"type": "block", "outline": est(recess, "lon, lat", "The recessed center of the Market front: about 32 m long and 3.5 m deep (LiDAR roof edge; photo: about 117 ft), up to the loggia's balustrade."),
    "eave_m": "loggia_top_m", "wall_color": "pink_brick", "roof": {"form": "flat", "color": "terracotta"},
    "facade": {"bay_m": est(r(2 * REC_S / 6, 3), "m", "The loggia's six tall arches across the recess (photo; Wilson p. 133: 'The open porch or loggia')."),
               "window_color": "window",
               "rows": [row(1.6, 6.6, 3.6, why="The ground floor's arched bays continue under the loggia (photo)."),
                        row(FLOORS["2"] + 1.0, 18.0, 3.8, why="The loggia's tall arches (photo), up to the balustrade; sizes our estimate.")],
               "bands": [{"t0_m": est(0.0, "m", "The granite base, as the front."), "t1_m": est(8.5, "m", "As the front."), "color": "granite"}],
               "min_len_m": est(10.0, "m", "The recess's front wall.")}},
  ],
  "windows": "detail paint (kit_params.parts facade): the headhouse's arched tiers over a granite base; the shed's two rows of arched openings over its granite base course",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Dimensions: " + WILSON_N + ", " + WILSON + "; " + NHL_N + ", " + NHL,
             "Reference images: Heffron & Phelps lithograph, ca. 1891, public domain, " + LITHO + "; Carol M. Highsmith, public domain, " + HIGH],
 "review": {"open_questions": [
  "The shed's arch is pointed and three-centered (Wilson); the model's barrel is a circular arc fitted to the LiDAR, a little high at the haunches and low near the monitor.",
  "Wilson's four side ventilators: the LiDAR shows asymmetric 1-2 m steps that may be them; not built.",
  "Today's north end of the shed (where the Arch Street bridge joins) isn't described; drawn as glazed, like the original ends.",
  "The headhouse's roof: Wilson's story table and his stated total disagree by about 13 ft; the LiDAR roof (44.6 m) is used.",
  "No license-OK color photo of the Market front is on file; the headhouse colors are picks from Wilson's material list. The Highsmith photo (public domain) could be added.",
  "Filbert Street passes under the shed; the street openings in the 12th Street wall aren't drawn.",
 ]},
}
write(d)
