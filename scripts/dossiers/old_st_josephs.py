"""Builds config/landmarks/old_st_josephs.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". Old St. Joseph's Church, 321 Willings
Alley: John Darragh's 1838-39 church, one tall story of red brick in
Flemish bond under a gable roof, set back from the alley behind a gated
courtyard. Its gable ends are party walls against taller buildings on Fourth
Street (west) and Walnut Street's rear (east), so the camera sees the south
(courtyard) wall, the roof and the four-story stair tower at the southwest
corner.

No HABS record or individual nomination exists. Sources: Griffin (1882) for
the 72 ft length, the 1916 Sanborn plate for "42' TO EAVES", and the
Society Hill inventory for the description. The model's heights are the
LiDAR's (one datum, the ground ring), traced in the footprint's own axes
(dossier_lib lidar_axes_grid, lidar_wing; s positive toward the south, t
toward the east); the Sanborn eave is a cross-check, not mixed in.

The index point fell on 316 Willings Alley, across the alley; the manifest's
coord_override moves it onto the church (L&I 326497, OSM 338216569).

Usage: uv run python scripts/dossiers/old_st_josephs.py
"""
import numpy as np

from dossier_lib import *

slug = "old_st_josephs"
m = measure(slug)
PHC = "https://www.phila.gov/media/20190530143425/Historic-District-Society-Hill.pdf"
PHC_N = "Philadelphia Historical Commission, Society Hill Historic District inventory (1999, amended 2019), PDF p. 189, 'WILLING'S ALLEY - 300 Block'"
SAN = "https://commons.wikimedia.org/wiki/File:Sanborn_Fire_Insurance_Map_from_Philadelphia,_Philadelphia_County,_Pennsylvania,_1916,_Volume_1,_Plate_0040.jpg"
SAN_N = "Sanborn Fire Insurance Map, Philadelphia, 1916, Vol. 1, Plate 40 (public domain)"
GRIF = "https://archive.org/download/historyofoldstjo00grif/historyofoldstjo00grif_djvu.txt"
GRIF_N = "Martin I. J. Griffin, History of \"Old St. Joseph's,\" Philadelphia (1882), public domain"
FLICKR = "https://www.flickr.com/photos/gsec/14147944088/"
HREC = ("Measured: the {} of the church roof's median height profile across its ridge (the cells between t = -5 and 10 m, clear of "
        "the gable-end neighbors and the stair tower), above the ground ring (scripts/dossiers/dossier_lib.py lidar_wing).")
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in the L&I footprint's axes "
        "(s toward the south, t toward the east; scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")

li = outline(m, "li", 326497)
ring = li["ring"]
G = lidar_axes_grid(m, ring, pad_m=2.0)
ss, tt, Z = G
SS, TT = np.meshgrid(ss, tt)


def box(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


CH_S, CH_T = (-10.3, 10.3), (-10.7, 11.6)       # the church: north and south eaves, west and east party walls
TW_S, TW_T = (9.0, 14.6), (-10.7, -5.7)         # the stair tower at the southwest corner
roof = lidar_wing(G, *CH_S, -5.0, 10.0, "t")
sel = (SS >= TW_S[0] + 0.5) & (SS <= TW_S[1] - 0.5) & (TT >= TW_T[0] + 0.5) & (TT <= TW_T[1] - 0.5)
tower_top = float(np.nanmedian(Z[sel]))
eave = roof["eave"]

d = {
 "slug": slug, "name": "Old St. Joseph's Church", "wikidata": "Q7085037", "kit": "church",
 "about": ("Old St. Joseph's Church (John Darragh, 1838-39), the oldest Catholic parish in Philadelphia: a '1-story, 2-bay, red "
           "brick, Flemish bond' church with a 'brick cornice; gable roof' (Society Hill inventory), 72 ft long (Griffin), its ridge "
           "east-west, reached from Willings Alley through an arched gate and courtyard. Its tall coupled round-headed stained-glass "
           "windows face the courtyard; the gable ends are party walls. A four-story stair tower stands at the southwest corner."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 326497 (321-27 Willings Aly), about 29.2 x 23.5 m including the stair tower; OSM way 338216569 outlines the same church. The rectory and gate parcel (L&I 492833) isn't part of the model.",
               "replaces": {"li_footprint_ids": [326497], "osm_ways": [338216569]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 326497 (alley, courtyard and low neighbors' roofs)"),
  "length_m": feet(72, 0, GRIF, GRIF_N + ": 'The present church is 72 ft. long.' The LiDAR roof runs about 22.3 m east-west."),
  "eave_m": src(eave, "m above ground", PASDA, HREC.format("mean of the north and south edges") +
                " Sanborn 1916: '42' TO EAVES' (12.8 m) from grade; the courtyard lies about 1.2 m above the ground ring, so the two agree within about 1 m."),
  "ridge_m": src(roof["ridge"], "m above ground", PASDA, HREC.format("top") + " About 28 degrees (research notes)."),
  "tower_top_m": src(round(tower_top, 2), "m above ground", PASDA,
                     "Measured: the median of the stair tower's LiDAR cells, a flat top (scripts/dossiers/dossier_lib.py lidar_axes_grid). "
                     "The inventory: '4-story stairtower at southwest corner'."),
  "height_total_m": src(round(max(roof["ridge"], tower_top), 2), "m above ground", PASDA, "The higher of the ridge and the stair tower's top, as measured above."),
  "bay_m": est(5.5, "m", "The coupled windows' spacing along the courtyard wall: the inventory says two bays, the CC BY photo shows at least three pairs (research notes); 5.5 m gives four axes over 22 m, the westernmost behind the stair tower."),
 },
 "colors": {
  "brick": {"rgb": [150, 78, 62], "estimate": True, "method": "report",
            "reason": "Red brick in Flemish bond (inventory); no license-OK color photo is on file, so this is our pick."},
  "marble": {"rgb": [214, 210, 200], "estimate": True, "method": "report", "reason": "The marble beltcourse, sills and watertable (inventory); our pick."},
  "glass": {"rgb": [58, 52, 60], "estimate": True, "method": "report", "reason": "Stained-glass windows in daylight, dark; our pick."},
  "roof": aerial_color(m, "li", 326497, "The church roof seen from above (light gray: a metal or membrane roof, not slate; research notes)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(box(*CH_S, *CH_T), "lon, lat", WREC.format(*CH_S, *CH_T)),
    "eave_m": "eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "ridge_m", "axis": "long", "color": "roof", "gable_color": "brick"},
    "cornice": {"depth_m": est(0.4, "m", "The brick cornice (inventory), drawn as a slab for its shadow line."), "thick_m": est(0.6, "m", "Drawn thickness."), "color": "brick"},
    "facade": {"bay_m": "bay_m", "window_color": "glass",
               "rows": [{"t0_m": est(3.4, "m", "The coupled windows rise from over the basement (the courtyard about 1.2 m above the ground ring, the watertable about 2 m more; inventory and photo)."),
                         "t1_m": est(11.6, "m", "'Full-height' windows (inventory), their round heads under the beltcourse."),
                         "width_m": est(2.6, "m", "Each coupled pair, two lights wide, drawn as one round-headed opening; our estimate from the CC BY photo."), "shape": "arch"}],
               "bands": [{"t0_m": est(0.0, "m", "The marble and stucco watertable over the excavated basement (inventory)."), "t1_m": est(2.6, "m", "To about 1.4 m above the courtyard."), "color": "marble"},
                         {"t0_m": est(12.2, "m", "The marble beltcourse above the windows (inventory), drawn 1 m deep (a drawing cue)."), "t1_m": est(13.2, "m", "The beltcourse band's top, 1 m above its base."), "color": "marble"}],
               "min_len_m": est(21.0, "m", "The 22.3 m courtyard (south) wall; the 20.6 m gable ends are party walls and get no paint.")}},
   {"type": "block", "outline": est(box(*TW_S, *TW_T), "lon, lat", WREC.format(*TW_S, *TW_T) + " The stair tower: a flat-topped block of cells at the church's southwest corner (low confidence: it may partly belong to the Fourth Street neighbor)."),
    "eave_m": "tower_top_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"}},
  ],
  "windows": "detail paint (kit_params.parts facade): the courtyard wall's coupled round-headed windows between the watertable and the marble beltcourse",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Sources: " + PHC_N + ", " + PHC + "; " + SAN_N + ", " + SAN + "; " + GRIF_N + ", " + GRIF],
 "review": {"open_questions": [
  "No license-OK color photo is on file: the only candidate is a CC BY 2.0 Flickr photo of the courtyard wall (" + FLICKR + "), close and upward, for Stephen's pick; colors are picks until then.",
  "The courtyard wall's bay count conflicts: the inventory says two bays, the photo shows at least three window pairs.",
  "The stair tower's block on the LiDAR may partly belong to the taller Fourth Street building beside it.",
  "No roof material is documented; the aerial reads light gray.",
 ]},
}
write(d)
