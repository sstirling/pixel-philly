"""Builds config/landmarks/30th_street_station.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". The Pennsylvania Railroad's 30th Street Station
(Graham, Anderson, Probst and White, 1933): a tall central concourse block
running east-west, a Corinthian portico at each end under a flat
entablature and attic, and lower north and south wings, all flat-roofed in
Alabama limestone.

Usage: uv run python scripts/dossiers/30th_street_station.py
"""
from dossier_lib import *

slug = "30th_street_station"
m = measure(slug)
BLOG = "https://blog.phillyhistory.org/index.php/wp-json/wp/v2/posts/104"
NOM = "https://www.phila.gov/media/20190514132443/1-N-30th-St-interior-nomination.pdf"
NOM_N = "Philadelphia Register interior nomination, 30th Street Station (2017-19)"
SSP = "https://skyscraperpage.com/b43977/philadelphia/30th-street-station"
HAER = ("https://commons.wikimedia.org/wiki/File:View_west_of_Thirtieth_Street_Station-_load_dispatch_center_is_located_on_the_"
        "fourth_floor,_immediately_to_the_right_of_the_east_portico_of_the_station._-_Thirtieth_Street_HAER_PA,51-PHILA,712B-1.tif")
PH = "Scaled from the 1997 HAER photo of the east front (" + HAER + ", public domain) against the 71 ft columns"
P1 = "https://commons.wikimedia.org/wiki/File:30th_Street_Station_Philly.JPG"
o = outline(m, "osm", 749651799)
h = o["heights"]
ring = o["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
# The concourse block runs east-west across the building: find which axis
ew = u if abs(u[0]) >= abs(u[1]) else (-u[1], u[0])
ew_len = L if ew == u else W
ns_len = W if ew == u else L
CONC_W = ft(150)  # the concourse block across, north-south (estimate: 135 ft inside plus walls)
COL, D = ft(71), ft(8)
ENT, ATTIC = ft(22), ft(24)
WING_PARAPET, WING_CORNICE = ft(74), ft(62)
east_deg = bearing_of(ew if ew[0] > 0 else (-ew[0], -ew[1]))

d = {
 "slug": slug, "name": "30th Street Station", "wikidata": "Q224214", "kit": "colonnade_portico",
 "about": ("The Pennsylvania Railroad's station (1927-33) on the Schuylkill: a tall Main Concourse block running east-west "
           "across the building, a portico of ten 71 ft Corinthian columns at each end (west on 30th Street, east toward the "
           "river) under a flat entablature and plain attic, and two lower wings north and south with tall recessed window "
           "strips between flat piers; flat roofs throughout, Alabama limestone. The column height is from the PhillyHistory "
           "blog; the rest is scaled from the 1997 HAER photo and checked on the LiDAR (116 ft roof, SkyscraperPage)."),
 "footprint": {"polygon": ring, "source": OSMW.format(749651799),
               "note": "OSM way 749651799, the station building (about 144 x 147 m); the L&I layer has no footprint for it. OSM way 32272623 (the station with its platforms) is left to the map.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [749651799]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 749651799"),
  "roof_top_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside OSM way 749651799: the concourse block's attic (SkyscraperPage: 116 ft, 35.4 m, 'unconfirmed')"),
  "wing_roof_m": lidar(h["p50_m"], "m above ground", slug, "median surface height inside OSM way 749651799: the wings"),
  "column_height_m": feet(71, 0, BLOG, "PhillyHistory blog: 'ten Corinthian columns measuring 71 feet tall' (its '11 feet in diameter' is too thick for the order; see column_diameter_m)."),
  "column_diameter_m": est(round(D, 3), "m", "About 8 ft at the lower shaft; " + PH + " (52 px against 450 px)."),
  "column_count": src(10, "columns per portico", BLOG, "PhillyHistory blog: 'ten Corinthian columns'."),
  "main_height_m": est(round(WING_PARAPET, 3), "m", "The wings' parapet about 74 ft; " + PH + "."),
 },
 "colors": {
  "limestone": {"rgb": [205, 198, 178], "estimate": True, "method": "report",
                "reason": "Alabama limestone, warm cream in photos (research notes). The reference photo (" + P1 + ") has a strong blue cast (its lit entablature reads 166,178,191), so this cream is our pick."},
  "shade": {"rgb": [150, 146, 134], "estimate": True, "method": "report", "reason": "The limestone in shade, for shadow lines (a drawing cue, our pick)."},
  "window": photo_color(slug, "1_wikimedia_commons.jpg", (149, 832, 213, 1002), P1, "A wing window strip (frames painted pale sage green today)", drop_dark=0.0),
  "roof": aerial_color(m, "osm", 749651799, "The flat roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "main_height_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.8, "m", "The wings' cornice projection; drawn as a slab for its shadow line."),
                "thick_m": est(1.2, "m", "Drawn thickness."), "color": "limestone"},
    "facade": {"bay_m": est(round(ft(21), 3), "m", "The wings' window strips at about 21 ft spacing; " + PH + "."),
               "window_color": "window",
               "rows": [{"t0_m": est(3.0, "m", "The tall recessed window strips from near the ground; " + PH + "."),
                         "t1_m": est(round(WING_CORNICE - 2.0, 3), "m", "Up to just under the cornice (about 62 ft); " + PH + "."),
                         "width_m": est(round(ft(12), 3), "m", "About 12 ft wide; " + PH + ".")}],
               "bands": [{"t0_m": est(round(WING_CORNICE, 3), "m", "The plain attic band over the cornice; " + PH + "."),
                          "t1_m": "main_height_m", "color": "limestone"}],
               "min_len_m": est(20.0, "m", "The long fronts.")}},
   {"type": "block", "outline": est(rect_in(ring, ew_len, CONC_W, axis="long" if ew == u else "short"), "lon, lat",
                                     "The concourse block: the building's full east-west depth by about 150 ft (the 135 ft concourse inside, NOM, plus walls), centered."),
    "z0_m": "main_height_m", "eave_m": "roof_top_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(round(ft(25), 3), "m", "The concourse block's upper windows, 11 bays along each long side (research notes, photos)."),
               "window_color": "window",
               "rows": [{"t0_m": est(1.5, "m", "Upper windows from just above the wings' roofs; " + PH + "."),
                         "t1_m": est(6.5, "m", "Up under the attic; " + PH + "."), "width_m": est(round(ft(12), 3), "m", "As the wing strips; " + PH + ".")}],
               "min_len_m": est(30.0, "m", "The long sides.")}},
   *[{"type": "portico", "block": src(1, "index", NOM, "The concourse block above."),
      "face_deg": est(round((east_deg + side) % 360, 1), "degrees", "The " + name + " portico at the concourse block's " + name + " end (" + NOM_N + ")."),
      "width_m": est(round(5 * ft(20, 8) + D, 3), "m", "Six columns across the front at about 20.7 ft spacing; " + PH + "."),
      "depth_m": est(round(2 * ft(20, 8), 3), "m", "With two freestanding columns on each open side, the portico is about two bays deep; " + PH + "."),
      "columns": est(6, "columns across the front", "Six across between two wide corner piers; the other four of the ten stand on the open sides (research notes, " + PH + ")."),
      "column_d_m": "column_diameter_m", "z0_m": est(0.0, "m", "The portico plaza, about at the street."),
      "column_top_m": "column_height_m", "entablature_m": est(round(ENT, 3), "m", "The flat entablature, about 22 ft; " + PH + "."),
      "color": "limestone", "roof_color": "roof"} for side, name in ((0.0, "east"), (180.0, "west"))],
  ],
  "windows": "detail paint (kit_params.parts facade): the wings' tall window strips and the concourse block's upper windows",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, "Reference photos: Smallbones / Wikimedia Commons, public domain, " + P1 + "; HAER, public domain, " + HAER],
 "review": {"open_questions": ["Overall sizes rest on SkyscraperPage (secondary) and photo scaling; the NRHP nomination isn't digitized.",
                               "The concourse block's exact width, and how far each portico projects."]},
}
write(d)
