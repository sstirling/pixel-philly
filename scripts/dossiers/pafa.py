"""Builds config/landmarks/pafa.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". The Pennsylvania Academy of the Fine Arts'
Historic Landmark Building (Frank Furness and George Hewitt, 1876) at the
southwest corner of Broad and Cherry: the Broad Street front block (a tall
central pavilion under a steep slate mansard between two lower wings) and
behind it the long gallery block under one pitched roof, largely glass.
From the southwest the camera sees the long south wall on Appletree Street,
the west wall on Burns Street and the roofs, not the ornate Cherry Street
side. Only the 1876 building; the Hamilton Building north of Cherry stays as
the map has it.

Heights are the 2022 LiDAR's, all above the same ground ring (research
notes, research_batch2_academy_pafa.md).

Usage: uv run python scripts/dossiers/pafa.py
"""
from dossier_lib import *

slug = "pafa"
m = measure(slug)
NRHP = "https://npgallery.nps.gov/GetAsset/7b3690b1-f02f-487a-a66c-f1149a2e7240"
NRHP_N = "NRHP nomination, Pennsylvania Academy of the Fine Arts (1975)"
SANBORN = ("https://commons.wikimedia.org/wiki/File:Sanborn_Fire_Insurance_Map_from_Philadelphia,_Philadelphia_County,"
           "_Pennsylvania,_1916,_Volume_2,_Plate_0120.jpg")
SANBORN_N = "Sanborn Fire Insurance Map, Philadelphia, 1916, vol. 2, plate 120 (public domain)"
HABS13 = "https://tile.loc.gov/storage-services/service/pnp/habshaer/pa/pa1000/pa1035/photos/138280pv.jpg"
HABS14 = "https://tile.loc.gov/storage-services/service/pnp/habshaer/pa/pa1000/pa1035/photos/138281pv.jpg"
P2 = "https://commons.wikimedia.org/wiki/File:Frank_Furness_-_Philadelphia,_PA_-_Pennsylvania_Academy_of_the_Fine_Arts_(1).jpg"
P3 = "https://commons.wikimedia.org/wiki/File:Frank_Furness_-_Philadelphia,_PA_-_Pennsylvania_Academy_of_the_Fine_Arts_(8).jpg"
LID = ("LiDAR profile in building axes (PASDA 7154, 2022; research notes research_batch2_academy_pafa.md, checked with a "
       "profile across OSM way 333931830 on data/processed/south_lidar_lidar_grid.npz)")
o = outline(m, "osm", 333931830)
h = o["heights"]
ring = o["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
# along +u runs west when u points west; across (+v = perp(u)) then runs south
west = 1.0 if 180 < bearing_of(u) < 360 else -1.0
south = 1.0 if 90 < bearing_of((-u[1], u[0])) < 270 else -1.0
SPLIT = 20.7          # the front block's depth from the Broad Street (east) end, LiDAR
GAL_L = L - SPLIT
PAV_W, PAV_D = ft(44, 6), 17.0
CH = 3.5

d = {
 "slug": slug, "name": "Pennsylvania Academy of the Fine Arts (Historic Landmark Building)", "wikidata": "Q1952033",
 "kit": "block_detail",
 "about": ("Furness and Hewitt's academy building (1871-76) at the southwest corner of Broad and Cherry: a two-story, "
           "fireproof building with top-lit galleries on the upper floor (NRHP). The Broad Street front is a tripartite "
           "composition, a high central pavilion of dressed sandstone over two lower red brick wings, all under slate "
           "mansards; behind it the gallery block runs about 60 m to Burns Street under one long pitched roof, 'greater "
           "part' heavy glass (Sanborn 1916), on iron trusses. The long south wall faces the Appletree Street alley; its "
           "materials and openings aren't documented. Heights from the 2022 LiDAR."),
 "footprint": {"polygon": ring, "source": OSMW.format(333931830),
               "note": "OSM way 333931830, 'Pennsylvania Academy of the Fine Arts' (about 81.4 x 31.0 m). L&I objectid 487625 (118-26 N BROAD ST, misnamed 'Court Adult Probation and Pretrial') is the same building; L&I 290829, named for PAFA, is the Hamilton Building.",
               "replaces": {"li_footprint_ids": [487625], "osm_ways": [333931830]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 333931830"),
  "stories": src(2, "stories", NRHP, NRHP_N + ": 'a two story, fireproof building with top lighted galleries of varying sizes on the upper floor'."),
  "front_depth_m": est(SPLIT, "m", "The Broad Street front block's depth, where the roof steps from the front's mansards to the gallery gable; " + LID + "."),
  "gallery_eave_m": est(15.2, "m", "The gallery block's eaves, 15.2-15.5 m along both long walls; " + LID + ". Sanborn's '46'' along Cherry Street (14.0 m) is to the wall top."),
  "gallery_ridge_m": est(20.8, "m", "The gallery roof's central ridge band, 20.8 m median about 6 m wide; " + LID + ". The cross-section steps up symmetrically, a gable about 20 degrees."),
  "wing_m": est(16.6, "m", "The front wings' low mansards at the north and south edges, 16.6-16.7 m median; " + LID + "."),
  "pavilion_eave_m": est(20.7, "m", "The central pavilion's cornice and mansard foot, the 20.7-21.3 m shoulders beside it; " + LID + ". The NRHP's 65 ft facade and Sanborn's 70 ft agree within a meter or so."),
  "height_total_m": est(25.6, "m", "The central mansard's flat top, 25.6 m median (26.5 m 90th percentile) over about 10 by 17 m; " + LID + "."),
  "pavilion_width_m": est(round(PAV_W, 3), "m", "The central pavilion about 44.5 ft wide, scaled from the HABS east elevation (PA-1525-13, public domain, " + HABS13 + ") against the 100 ft Broad Street frontage; about +-10%."),
  "pavilion_depth_m": est(PAV_D, "m", "The central mansard's plateau about 17 m deep from the Broad Street front; " + LID + "."),
  "chimney_m": est(23.8, "m", "The stack at the southwest corner, 23.8 m median; " + LID + ". Sanborn 1916 marks a chimney there, 'CH. 20' AB. ROOF'."),
 },
 "colors": {
  "brick": photo_color(slug, "3_wikimedia_commons.jpg", (580, 700, 640, 760), P3, "Red pressed brick on a front wing, between its arches"),
  "brownstone": photo_color(slug, "3_wikimedia_commons.jpg", (680, 780, 820, 1000), P3, "The rock-faced brownstone base at the southeast corner"),
  "sandstone": photo_color(slug, "3_wikimedia_commons.jpg", (680, 520, 820, 600), P3, "Light dressed sandstone above the base"),
  "slate": photo_color(slug, "2_wikimedia_commons.jpg", (549, 91, 701, 183), P2, "The central pavilion's slate mansard (sky reflection included)"),
  "skylight": {"rgb": [96, 108, 116], "estimate": True, "method": "report",
               "reason": "The gallery roof's glass ('greater part of roof is of heavy glass', Sanborn 1916); today's glazing color isn't documented (research notes), so this dark blue-gray is our pick."},
  "roof": aerial_color(m, "osm", 333931830, "The roofs seen from above (glass and slate)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(rect_in(ring, round(GAL_L, 3), round(W, 3), along=west * (L / 2 - GAL_L / 2)), "lon, lat",
                                     "The gallery block: the outline's rectangle from Burns Street to the front block (front_depth_m from Broad)."),
    "eave_m": "gallery_eave_m", "wall_color": "brick",
    "roof": {"form": "gable", "ridge_m": "gallery_ridge_m", "axis": "long", "color": "roof", "gable_color": "brick",
             "paint": {"ridge": {"w_m": est(3.0, "m", "The glazed band over the galleries, about 6 m across the ridge (3 m down each slope), as the LiDAR's ridge band (Sanborn: mostly glass)."),
                                 "color": "skylight"}}},
    "facade": {"bay_m": est(30.0, "m", "No windows are painted: the south and west walls' openings aren't documented (research notes)."),
               "window_color": "brownstone", "rows": [],
               "bands": [{"t0_m": est(0.0, "m", "A brownstone base, as on the Broad and Cherry fronts (NRHP; photos). Unverified on the south and west walls (research notes)."),
                          "t1_m": est(2.0, "m", "About to the first-floor sills on the documented fronts (photos); a guess here."), "color": "brownstone"},
                         {"t0_m": est(7.0, "m", "A band at the second floor, as on the documented fronts; a guess on these walls (research notes)."),
                          "t1_m": est(7.8, "m", "About 0.8 m, a drawing cue."), "color": "sandstone"}],
               "min_len_m": est(10.0, "m", "The long south wall and the west end.")}},
   {"type": "block", "outline": est(rect_in(ring, SPLIT, round(W, 3), along=-west * (L / 2 - SPLIT / 2)), "lon, lat",
                                     "The Broad Street front block: front_depth_m by the full width."),
    "eave_m": "wing_m", "wall_color": "brick", "roof": {"form": "flat", "color": "slate"},
    "facade": {"bay_m": est(30.0, "m", "No windows on the camera-facing south end of the wings: not documented (research notes)."),
               "window_color": "brownstone", "rows": [],
               "bands": [{"t0_m": est(0.0, "m", "The brownstone base (NRHP; photos)."), "t1_m": est(2.0, "m", "About to the first-floor sills (photos)."), "color": "brownstone"},
                         {"t0_m": est(7.0, "m", "A sandstone band at the second floor, as on the wings' fronts (photos)."), "t1_m": est(7.8, "m", "About 0.8 m, a drawing cue."), "color": "sandstone"}],
               "min_len_m": est(10.0, "m", "The front block's south end.")}},
   {"type": "block", "outline": est(rect_in(ring, PAV_D, round(PAV_W, 3), along=-west * (L / 2 - PAV_D / 2)), "lon, lat",
                                     "The central pavilion: pavilion_width_m wide, centered on the Broad Street front, pavilion_depth_m deep."),
    "eave_m": "pavilion_eave_m", "wall_color": "sandstone", "roof": {"form": "flat", "color": "slate"}},
   {"type": "roof", "outline": est(rect_in(ring, PAV_D, round(PAV_W, 3), along=-west * (L / 2 - PAV_D / 2)), "lon, lat",
                                    "The central pavilion's steep slate mansard over its plan."),
    "eave_m": "pavilion_eave_m",
    "roof": {"form": "hip_rect", "ridge_m": "height_total_m",
             "run_m": est(1.8, "m", "From the 13.6 m pavilion in to the LiDAR's 10 m flat top: (13.6 - 10) / 2."), "color": "slate"}},
   {"type": "block", "outline": est(rect_in(ring, CH, CH, along=west * (L / 2 - CH / 2 - 0.5), across=south * (W / 2 - CH / 2 - 0.5)), "lon, lat",
                                     "The southwest corner stack, about 3-4 m square (LiDAR; Sanborn's chimney)."),
    "eave_m": "chimney_m", "wall_color": "brick", "roof": {"form": "flat", "color": "brick"}},
  ],
  "windows": "none painted: the south (Appletree) and west (Burns) walls' openings aren't documented; brownstone base and a sandstone band (guesses) instead",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, "NRHP nomination (1975): " + NRHP, "Sanborn 1916: " + SANBORN,
             "HABS PA-1525 drawings (public domain): " + HABS13 + ", " + HABS14,
             "Reference photos: Bmzuckerman / Wikimedia Commons, CC BY 4.0, " + P2 + ", " + P3],
 "review": {"open_questions": ["The south (Appletree) and west (Burns) walls: materials, windows and bands not found; the base and band are guesses from the documented fronts.",
                               "Today's skylight layout and glazing color on the gallery roof.",
                               "The front wings' low mansards and dormers are drawn as flat slate tops at their LiDAR height.",
                               "Tall neighbors south across Appletree Street will hide much of the south wall from the camera."]},
}
write(d)
