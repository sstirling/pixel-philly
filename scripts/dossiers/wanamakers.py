"""Builds config/landmarks/wanamakers.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". D.H. Burnham & Co.'s Wanamaker Building
(1902-10), the former John Wanamaker store filling the block of Market,
Chestnut, 13th and Juniper: a twelve-story granite palazzo in three tiers
(a limestone base, a rusticated body, an arcaded crown) under a heavy
cornice and a flat roof with mechanical penthouses. The camera sees the
Chestnut (south) and Juniper (west) fronts.

Heights are one datum: the 2022 LiDAR over the ring ground (the roof at
75.0 m, as the 1921 store advertisement's 247 ft above the sidewalk); the
tiers are the shares of the roof height scaled from a public-domain
postcard (research notes).

Usage: uv run python scripts/dossiers/wanamakers.py
"""
from dossier_lib import *

slug = "wanamakers"
m = measure(slug)
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/ed1b94de-5e3a-4b63-8f64-1251cbf34238"
NHL_N = "National Register/NHL nomination, 'John Wanamaker Store' (1977-78, NRIS 78002459)"
EPL = "https://panewsarchive.psu.edu/lccn/sn83045211/1921-05-28/ed-1/seq-7/ocr.txt"
EPL_N = "Wanamaker advertisement, Evening Public Ledger, May 28, 1921, p. 7 (Penn State newspaper archive)"
PHC_INT = "https://www.phila.gov/media/20190401093001/1301-25-Chestnut-St-interior-nomination.pdf"
P1 = ("https://commons.wikimedia.org/wiki/File:John_Wanamaker_Building,_Philadelphia,_PA.,_Juniper_and_Market_Streets,"
      "_Architects_D.H._Burnham..._(NBY_6951).jpg")
PC = ("Scaled from the public-domain Detroit Publishing postcard (Newberry Library NBY 6951, " + P1 + ") along the "
      "Juniper/Market corner, as shares of the sidewalk-to-cornice height (research notes); about +-10%")
li = outline(m, "li", 413737)
h = li["heights"]
ring = li["ring"]
ROOF = h["p50_m"]
BASE = round(0.226 * ROOF, 3)          # stories 1-2
CROWN = round((0.226 + 0.532) * ROOF, 3)  # stories 10-12 above
BODY_FLOOR = (CROWN - BASE) / 7         # stories 3-9

d = {
 "slug": slug, "name": "Wanamaker Building", "wikidata": "Q3503499", "kit": "block_detail",
 "about": ("The former John Wanamaker store (D.H. Burnham & Co., 1902-10), filling the block of Market, Chestnut, 13th "
           "and Juniper: 12 stories above ground, flat-roofed. Every front shares one design: a base of limestone ashlar "
           "with giant fluted pilasters (stories 1-2) under an entablature and dentiled cornice; a body of rusticated granite "
           "with paired windows, the ninth floor's interior bays in round-arched triple windows (3-9); and a crown of dressed "
           "granite with a two-story arcade (10-11), a beltcourse, the 12th floor's small square windows and a heavy dentiled "
           "cornice (NHL). The light well over the Grand Court was built over in 1991. Heights from the LiDAR; tiers and "
           "bays scaled from a postcard."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 413737 (1301-25 CHESTNUT ST, 'Wanamaker Building'), about 159 x 85 m: the whole block. "
                       "The NHL's 'approximately 480 feet long and 250 feet wide' is about 8% smaller; the footprint fits the published floor area better (research notes).",
               "replaces": {"li_footprint_ids": [413737], "osm_ways": [198674659, 785232307, 336681364, 336681365, 336681366, 354994854, 354994855]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 413737"),
  "roof_m": lidar(ROOF, "m above ground", slug, "median surface height inside L&I 413737 (the roof; the 1921 advertisement's 247 ft, 75.29 m, above the sidewalk agrees: " + EPL_N + ", " + EPL + ")"),
  "stories": src(12, "stories", NHL, NHL_N + ": 'the above-ground portion of the flat-roofed building rises 12 stories'."),
  "base_m": est(BASE, "m", "Top of the base (stories 1-2), about 22.6% of the roof height; " + PC + "."),
  "crown_m": est(CROWN, "m", "Bottom of the crown (stories 10-12), about 75.8% of the roof height; " + PC + "."),
  "bay_m": est(7.6, "m", "About 21 bays on Juniper and 11 on Market, about 23-25 ft each over the footprint (research notes, " + PC + ")."),
  "penthouse_m": lidar(88.7, "m above ground", slug, "90th-percentile surface height in profiles across L&I 413737 over the two raised areas near the roof's middle (mechanical penthouses; research notes: 'numerous structures and equipment on the roof')"),
 },
 "colors": {
  "granite": {"rgb": [206, 202, 184], "estimate": True, "method": "report",
              "reason": "Light gray to cream Maine granite (NHL; " + EPL_N + "). The only whole-building view is a colorized postcard (" + P1 + "; a wall reads 188,191,169 with the print's green cast), so this pale cream-gray is our pick."},
  "limestone": {"rgb": [216, 208, 188], "estimate": True, "method": "report", "reason": "The base's limestone ashlar and pilasters (NHL), a shade warmer than the granite; our pick."},
  "shade": {"rgb": [150, 146, 134], "estimate": True, "method": "report", "reason": "Granite in shade, for the cornices' and beltcourses' shadow lines (a drawing cue, our pick)."},
  "window": {"rgb": [52, 54, 60], "estimate": True, "method": "report", "reason": "Dark window openings; our pick."},
  "roof": aerial_color(m, "li", 413737, "The roof seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "roof_m", "wall_color": "granite", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(1.5, "m", "The 'very large cornice' (PHC Architectural Committee, Dec. 16, 2025); its projection isn't published, drawn 1.5 m for its shadow."),
                "thick_m": est(1.5, "m", "Drawn thickness."), "color": "granite"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [{"t0_m": est(1.2, "m", "The first story's show windows between the giant pilasters (NHL); " + PC + "."),
                         "t1_m": est(round(BASE * 0.5, 3), "m", "Up to the spandrel between the first and second stories (NHL)."), "width_m": est(5.4, "m", "The bay less its pilaster.")},
                        {"t0_m": est(round(BASE * 0.58, 3), "m", "The second story, over 'limestone spandrels with recessed panels' (NHL)."),
                         "t1_m": est(round(BASE - 1.6, 3), "m", "Up under the base's entablature."), "width_m": est(5.4, "m", "The bay less its pilaster.")},
                        *[{"t0_m": est(round(BASE + k * BODY_FLOOR + 1.0, 3), "m", f"Story {k + 3}: 'regularly spaced pairs of six-over-six sash-type windows' (NHL), a body floor above the last ({PC})."),
                           "t1_m": est(round(BASE + k * BODY_FLOOR + BODY_FLOOR - 1.4, 3), "m", "The same floor's window head."),
                           "width_m": est(3.4, "m", "A pair of windows, about 45% of the bay.")} for k in range(6)],
                        {"t0_m": est(round(BASE + 6 * BODY_FLOOR + 0.8, 3), "m", "The ninth story's 'round-arched triple windows set under heavy, radiating, stone voussoirs' (NHL)."),
                         "t1_m": est(round(CROWN - 1.4, 3), "m", "Up under the body's entablature."), "shape": "arch", "width_m": est(5.0, "m", "A triple window, about two-thirds of the bay.")},
                        {"t0_m": est(round(CROWN + 1.0, 3), "m", "The crown's 'two-story arcade' over the 10th and 11th stories (NHL)."),
                         "t1_m": est(round(ROOF - 5.0, 3), "m", "Up to the beltcourse under the 12th story."), "shape": "arch", "width_m": est(5.0, "m", "An arch of the arcade.")},
                        {"t0_m": est(round(ROOF - 3.6, 3), "m", "The 12th story's 'small square windows' (NHL)."), "t1_m": est(round(ROOF - 2.0, 3), "m", "About 1.6 m square."),
                         "width_m": est(1.6, "m", "About 1.6 m square.")}],
               "bands": [{"t0_m": est(0.0, "m", "The base's limestone ashlar (NHL)."), "t1_m": "base_m", "color": "limestone"},
                         {"t0_m": est(round(BASE - 1.2, 3), "m", "The 'massive stone entablature and dentiled cornice' at the base of the third story (NHL)."), "t1_m": "base_m", "color": "shade"},
                         {"t0_m": est(round(CROWN - 1.0, 3), "m", "The entablature and dentiled cornice topping the body (NHL)."), "t1_m": "crown_m", "color": "shade"},
                         {"t0_m": est(round(ROOF - 4.6, 3), "m", "The stone beltcourse between the 11th and 12th floors (NHL)."), "t1_m": est(round(ROOF - 4.0, 3), "m", "About 0.6 m, the thinnest line kept."), "color": "shade"}],
               "min_len_m": est(30.0, "m", "The four fronts.")}},
   *[{"type": "block", "outline": est(rect_in(ring, 14.0, 10.0, along=side * 31.0), "lon, lat",
                                      "A mechanical penthouse: the raised area about 14 m long and 10 m wide centered about 31 m from the roof's middle along its long axis in LiDAR profiles across L&I 413737."),
      "z0_m": "roof_m", "eave_m": "penthouse_m", "wall_color": "shade", "roof": {"form": "flat", "color": "roof"}} for side in (-1.0, 1.0)],
  ],
  "windows": "detail paint (kit_params.parts facade): show windows and second-story windows in the base, paired windows on stories 3-8, the ninth story's arched triples, the crown's arcade and the 12th story's square windows",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Description: " + NHL_N + ", " + NHL + "; Philadelphia Register interior nomination, " + PHC_INT,
             "Reference photo (shape only): Detroit Publishing postcard, Newberry Library, public domain, " + P1],
 "review": {"open_questions": ["No measured elevations: tiers, bays and windows are scaled from a colorized postcard; window sizes and the cornice's projection aren't published.",
                               "The roof over the Grand Court since the 1991 overbuild, and the rooftop structures' exact plan; the penthouses are LiDAR-placed boxes.",
                               "The Chestnut front's bay count (about 11, by the Market front's) and entrance positions; the giant fluted pilasters aren't painted separately."]},
}
write(d)
