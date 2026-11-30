"""Builds config/landmarks/union_league.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". The Union League of Philadelphia: John
Fraser's 1865 Second Empire house on Broad Street (red brick and brownstone
under a slate mansard) and, behind it to the west, Horace Trumbauer's
1909-12 limestone palazzo (the middle building and the 15th Street
building), five stories under a slate mansard with arched dormers. From the
southwest the camera sees the annex's 15th Street front, the long Moravian
Street side and the roofs.

Usage: uv run python scripts/dossiers/union_league.py
"""
from shapely.geometry import Polygon

from dossier_lib import *

slug = "union_league"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0900/pa0938/data/pa0938data.pdf"
HABS_N = "HABS PA-1626, Union League of Philadelphia: data pages and 2011 addendum (Library of Congress, public domain)"
NRHP = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/79002331.pdf"
NRHP_N = "NRHP nomination, Union League of Philadelphia (79002331, 1979), with the 1909 Trumbauer drawings"
PHC = "https://www.phila.gov/media/20211209120634/140-S-Broad-St-supplement.pdf"
PHC_N = "Philadelphia Historical Commission submission, Chambers Architectural Associates, Dec. 8, 2021 (written dimensions only)"
P0 = "https://commons.wikimedia.org/wiki/File:UnionLeauge.JPG"
P2 = "https://commons.wikimedia.org/wiki/File:Union_League_of_Philadelphia,_Philadelphia_-_IMG_6646.JPG"
TR = ("Scaled from the 1909 Trumbauer elevations reproduced in the NRHP nomination (public domain, " + NRHP + "), set so the "
      "mansard top is the 2021 submission's written 95 ft; about +-5%")
li = outline(m, "li", 492179)
ring = li["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
west = 1.0 if bearing_of(u) > 180 else -1.0
fraser = outline(m, "osm", 334239472)
ANNEX_L = ft(134, 10) + ft(114, 8.5)   # the 15th Street and middle buildings (NRHP)
ANNEX_W = ft(100, 2)
annex = rect_in(ring, round(ANNEX_L, 3), round(ANNEX_W, 3), along=west * (L / 2 - ANNEX_L / 2))
rest = (Polygon([to_m(p) for p in ring]).difference(Polygon([to_m(p) for p in annex]))
        .difference(Polygon([to_m(p) for p in fraser["ring"]])).buffer(-0.3).buffer(0.3))
rest = max(getattr(rest, "geoms", [rest]), key=lambda g: g.area)
rest_ll = [to_ll(p) for p in list(rest.exterior.coords)[:-1]]
rest_ll.append(rest_ll[0])
CORNICE, BAL, MANSARD = ft(79), ft(82), ft(95)

d = {
 "slug": slug, "name": "The Union League of Philadelphia", "wikidata": "Q16238498", "kit": "mansard",
 "about": ("The Union League's block between Broad and 15th, Sansom and Moravian: John Fraser's 1865 house on Broad, "
           "three stories of red brick with brownstone trim under a slate mansard with cast-iron cresting, its twin curved "
           "stairs facing east; and Horace Trumbauer's 1909-12 addition behind it, an Italian Renaissance palazzo of Indiana "
           "limestone on a granite base, five stories above ground under a slate mansard with round-arched dormers, 95 ft "
           "high. Plan sizes from the NRHP nomination; heights from the 2021 submission, the 1909 drawings and the LiDAR. "
           "The 2021 rooftop dining addition doesn't show in the 2022 LiDAR and isn't drawn."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 492179 (140 S BROAD ST, 'The Union League'), about 115.8 x 33.0 m: the whole block. OSM way 334239472 outlines the Fraser house.",
               "replaces": {"li_footprint_ids": [492179], "osm_ways": [334239472, 334239473]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 492179"),
  "annex_length_m": src(round(ANNEX_L, 3), "m", NRHP, NRHP_N + ": the middle building 100'2\" by 114'8 1/2\", the 15th Street building 100'2\" by 134'10\"."),
  "annex_width_m": feet(100, 2, NRHP, NRHP_N + "."),
  "cornice_m": est(round(CORNICE, 3), "m", "Top of the main cornice about 77-79 ft; " + TR + "."),
  "balustrade_m": est(round(BAL, 3), "m", "Top of the parapet balustrade about 82 ft; " + TR + "."),
  "height_total_m": feet(95, 0, PHC, PHC_N + ": '95'-0\" EXISTING HEIGHT', grade to the top of the mansard. The LiDAR's median: 28.5 m over the 15th Street building, 29.6 m over the middle building."),
  "fraser_cornice_m": est(round(ft(42), 3), "m", "The Fraser house's main cornice about 41-42 ft, scaled from HABS photo PA-1626-1 (Jack E. Boucher, 1972, public domain) against the 100 ft frontage; about +-10%."),
  "fraser_top_m": lidar(18.3, "m above ground", slug, "median surface height along the Fraser house's length in a profile across L&I 492179 (the mansard's flat top; the 1972 photo gives at least 49-50 ft, 15 m)"),
  "link_m": lidar(14.7, "m above ground", slug, "median surface height between the Fraser house and the annex in the same profile"),
  "bay_m": est(5.0, "m", "The annex's bays about 16.5 ft apart on 15th Street and Moravian; " + TR + "."),
 },
 "colors": {
  "limestone": photo_color(slug, "2_wikimedia_commons.jpg", (950, 950, 1066, 1152), P2, "The annex's Indiana limestone on its Moravian Street side"),
  "limestone_shade": {"rgb": [128, 114, 96], "estimate": True, "method": "report", "reason": "The limestone in shade, for the rusticated base and shadow lines (a drawing cue, our pick)."},
  "brick": photo_color(slug, "0_wikimedia_commons.jpg", (560, 800, 700, 980), P0, "The Fraser house's red brick on its south pavilion"),
  "brownstone": {"rgb": [150, 112, 92], "estimate": True, "method": "report", "reason": "Brownstone quoins and window frames (NRHP); too thin to sample, our pick."},
  "slate": photo_color(slug, "0_wikimedia_commons.jpg", (1113, 240, 1265, 329), P0, "The Fraser house's slate mansard"),
  "window": {"rgb": [44, 44, 50], "estimate": True, "method": "report", "reason": "Dark window openings; our pick."},
  "roof": aerial_color(m, "li", 492179, "The flat roofs behind the mansards, seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(annex, "lon, lat", "The Trumbauer addition: annex_length_m by annex_width_m at the outline's west (15th Street) end."),
    "eave_m": "cornice_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(1.0, "m", "The deep modillion cornice (1909 elevation); drawn as a slab for its shadow line."), "thick_m": est(1.2, "m", "Drawn thickness."), "color": "limestone"},
    "parapet": {"height_m": est(round(BAL - CORNICE, 3), "m", "The balustrade, cornice to top; " + TR + "."), "color": "limestone"},
    "facade": {"bay_m": "bay_m", "window_color": "window",
               "rows": [{"t0_m": est(4.0, "m", "The ground story's round-arched windows over the rusticated base; " + TR + "."), "t1_m": est(7.6, "m", "Same scaling."),
                         "shape": "arch", "width_m": est(1.8, "m", "Windows about 6 ft wide; " + TR + ".")},
                        {"t0_m": est(9.6, "m", "The second floor's tall windows under cornice heads (floor at about 28 ft); " + TR + "."), "t1_m": est(14.0, "m", "Same scaling."),
                         "width_m": est(1.8, "m", "Same scaling.")},
                        {"t0_m": est(16.2, "m", "Third-floor windows with balconettes (floor at about 51 ft); " + TR + "."), "t1_m": est(18.3, "m", "Same scaling."),
                         "width_m": est(1.8, "m", "Same scaling.")},
                        {"t0_m": est(19.6, "m", "Fourth-floor square-headed windows (floor at about 62 ft); " + TR + "."), "t1_m": est(21.6, "m", "Same scaling."),
                         "width_m": est(1.6, "m", "Same scaling.")}],
               "bands": [{"t0_m": est(0.0, "m", "The granite base and banded rustication of the ground story (NRHP; 1909 elevation)."),
                          "t1_m": est(8.5, "m", "Up to the belt course at the second floor, about 28 ft; " + TR + "."), "color": "limestone_shade"},
                         {"t0_m": est(18.6, "m", "The band course under the fourth floor; " + TR + "."), "t1_m": est(19.2, "m", "Same scaling."), "color": "limestone_shade"}],
               "min_len_m": est(20.0, "m", "The 15th Street front and the long sides.")}},
   {"type": "roof", "outline": est(annex, "lon, lat", "The annex's slate mansard over its whole plan."), "eave_m": "cornice_m",
    "roof": {"form": "hip_rect", "ridge_m": "height_total_m", "run_m": est(2.5, "m", "The mansard's depth, cornice to flat top, about 8 ft in the 1909 elevations (a steep mansard)."),
             "color": "slate", "top_color": "roof",
             "paint": {"dormer": {
                 "w_m": est(2.4, "m", "The round-arched dormers about 8 ft wide; " + TR + "."),
                 "h_m": est(3.4, "m", "Up the slope, most of the mansard's 5.5 m (the 5th floor lies inside it, research notes); " + TR + "."),
                 "pitch_m": est(5.5, "m", "Five dormers across the 15th Street front (1909 elevation, research notes); 5.5 m is the spacing at which five fit "
                                          "between the hips there, and the long sides take the same spacing (their dormers match, research notes)."),
                 "shape": "arch", "color": "limestone", "opening_color": "window"}}}},
   {"type": "block", "outline": est(rest_ll, "lon, lat", "The rest of the L&I outline between the Fraser house and the annex."),
    "eave_m": "link_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": src(fraser["ring"], "lon, lat", OSMW.format(334239472), "OSM way 334239472, 'Union League of Philadelphia' (the Fraser house, 100 x 100 ft by HABS sheet 1), ODbL."),
    "eave_m": "fraser_cornice_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.6, "m", "The projecting cornice (HABS 1984); drawn as a slab."), "thick_m": est(0.8, "m", "Drawn thickness."), "color": "brownstone"},
    "facade": {"bay_m": est(4.5, "m", "Window bays about 15 ft apart (seven-bay Broad front, HABS)."), "window_color": "window",
               "rows": [{"t0_m": est(2.8, "m", "First-floor windows over the raised basement, scaled from HABS photo PA-1626-1."), "t1_m": est(5.8, "m", "Same photo."), "width_m": est(1.4, "m", "Elongated two-over-two windows (NRHP).")},
                        {"t0_m": est(7.4, "m", "Second-floor windows, same photo."), "t1_m": est(10.2, "m", "Same photo."), "width_m": est(1.4, "m", "As the first-floor windows (NRHP: elongated two-over-two).")}],
               "bands": [{"t0_m": est(0.0, "m", "The granite base (NRHP)."), "t1_m": est(1.6, "m", "The raised basement, same photo."), "color": "brownstone"}],
               "surround": {"width_m": est(0.3, "m", "Brownstone architraves around the windows (NRHP), a drawing cue."), "color": "brownstone"},
               "min_len_m": est(12.0, "m", "The house's walls.")}},
   {"type": "roof", "outline": src(fraser["ring"], "lon, lat", OSMW.format(334239472), "The Fraser house's slate mansard over its plan (OSM way 334239472)."),
    "eave_m": "fraser_cornice_m",
    "roof": {"form": "hip_rect", "ridge_m": "fraser_top_m", "run_m": est(3.0, "m", "The mansard's depth, about 10 ft (HABS photo PA-1626-1)."), "color": "slate",
             "top_color": "roof",
             "paint": {"dormer": {
                 "w_m": est(1.8, "m", "Arched, hooded dormers (HABS form 1984: 'mansard roof with dormers'; the 1972 photo), about 6 ft wide scaled from HABS photo PA-1626-1."),
                 "h_m": est(3.0, "m", "Up the slope, about half the mansard's 6.3 m; same photo."),
                 "pitch_m": est(5.5, "m", "Two dormers each side of the tower's on the five-bay Broad front (1972 photo, research notes); "
                                          "the side slopes aren't documented and take the same spacing."),
                 "shape": "arch", "color": "brownstone", "opening_color": "window"}}}},
  ],
  "windows": "detail paint (kit_params.parts facade): the annex's four window rows over a rusticated base; the Fraser house's two rows with brownstone frames",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Data pages and photos: " + HABS_N + ", https://www.loc.gov/item/pa0938/",
             "Reference photos: Beyond My Ken / Wikimedia Commons, CC BY 2.5, " + P0 + "; Daderot / Wikimedia Commons, public domain, " + P2],
 "review": {"open_questions": ["The Fraser house's heights aren't published; its cornice is photo-scaled and its mansard top a LiDAR median.",
                               "The annex's arched dormers are painted on the mansard at the 15th Street spacing (five there); the long sides' count isn't documented. The rooftop service structure (about 34 m, with a stack to about 45 m) isn't drawn.",
                               "Whether the south (Moravian) tower of the Fraser house still stands: sources conflict."]},
}
write(d)
