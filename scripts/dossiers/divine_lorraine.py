"""Builds config/landmarks/divine_lorraine.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". Willis Hale's Divine Lorraine (1892-94) at
Broad and Fairmount: a ten-story U of gray-tan Pompeian brick whose light
court opens west onto Broad behind two stacked giant arches, with barrel-
vaulted penthouses over the north and south wings and the rooftop sign.

Usage: uv run python scripts/dossiers/divine_lorraine.py
"""
from shapely.geometry import Polygon

from dossier_lib import *

slug = "divine_lorraine"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa3800/pa3878/data/pa3878data.pdf"
HABS_N = "HABS PA-6683, Divine Lorraine Hotel: data pages (Library of Congress, public domain)"
NRHP = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/02001427.pdf"
NRHP_N = "NRHP nomination, Lorraine Apartments (02001427, 2002)"
P1 = "https://commons.wikimedia.org/wiki/File:Divine_Lorraine_(cropped).jpg"
P0 = "https://commons.wikimedia.org/wiki/File:Divine_Lorraine.jpg"
PH = ("Scaled from HABS photo PA-6683-1 (Joseph Elliott, 2000, public domain, " + P1 + ") against the 33.4 m Broad Street "
      "frontage (NRHP boundary, 109.64 ft) and the 133 ft main roof (city footprint approx_hgt); about +-10%")
o = outline(m, "osm", 435981433)
h = o["heights"]
ring = o["ring"]
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
# The long axis runs east-west; v = perp(u) points south when u points west
v = (-u[1], u[0])
south = 1.0 if bearing_of(v) > 90 and bearing_of(v) < 270 else -1.0
west = 1.0 if bearing_of(u) > 180 else -1.0

COURT_W, COURT_D = 6.4, L / 2
court = rect_in(ring, COURT_D, COURT_W, along=west * (L / 2 - COURT_D / 2))
body = Polygon([to_m(p) for p in ring]).difference(Polygon([to_m(p) for p in court])).buffer(0)
body = max(getattr(body, "geoms", [body]), key=lambda g: g.area)
body_ll = [to_ll(p) for p in list(body.exterior.coords)[:-1]]
body_ll.append(body_ll[0])
PENT_W = 6.0
FLOOR = ft(12, 6)

d = {
 "slug": slug, "name": "Divine Lorraine Hotel", "wikidata": "Q5284100", "kit": "tower_stages",
 "about": ("Willis G. Hale's ten-story apartment hotel (1892-94) on the east side of Broad at Fairmount: a U of gray-tan "
           "Pompeian brick with its wings toward Broad, the light court between them opening west behind two stacked giant "
           "arches; bay windows to the eighth floor, stepped gables with pediments over the wings, barrel-vaulted penthouses "
           "(the banquet hall south, the auditorium north) and the rooftop 'Divine Lorraine Hotel' signs facing north and "
           "south. Heights from the LiDAR and the city footprint; the court and arches scaled from a HABS photo."),
 "footprint": {"polygon": ring, "source": OSMW.format(435981433),
               "note": "OSM way 435981433, the main building (about 36.9 x 33.9 m; L&I objectid 98901, 'Main Building', is the same outline). The rear annex stays as the map has it.",
               "replaces": {"li_footprint_ids": [98901], "osm_ways": [435981433]}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 435981433"),
  "roof_m": lidar(h["p50_m"], "m above ground", slug, "median surface height inside OSM way 435981433 (the main roof; the city footprint's approx_hgt is 133 ft, 40.5 m)"),
  "penthouse_eave_m": lidar(h["p90_m"], "m above ground", slug, "90th-percentile surface height inside OSM way 435981433: the penthouses' walls"),
  "height_total_m": lidar(h["p99_m"], "m above ground", slug, "99th-percentile surface height inside OSM way 435981433: the wing pediments and sign (city max_hgt 146.13 ft, 44.5 m)"),
  "stories": src(10, "stories", HABS, HABS_N + ": 'The ten-story Divine Lorraine Hotel'; " + NRHP_N + " agrees."),
  "court_width_m": est(COURT_W, "m", "The court's opening on Broad; " + PH + "."),
  "court_depth_m": est(round(COURT_D, 3), "m", "HABS: an areaway that 'extends about halfway back into the edifice mass'."),
  "bridge_m": est(33.0, "m", "The court is bridged at the fifth and ninth floors (NRHP); the upper giant arch tops out about 109 ft; " + PH + "."),
  "base_m": est(10.4, "m", "The two-story base under the belt course, about 34 ft; " + PH + "."),
  "floor_height_m": est(round(FLOOR, 3), "m", "Floors 3-8 about 12.5 ft apart; " + PH + "."),
  "penthouse_width_m": est(PENT_W, "m", "The raised bands over the north and south wings in the LiDAR roof profile (about 6 m wide, 39.5-40 m high) along the building's length."),
 },
 "colors": {
  "brick": {"rgb": [190, 178, 152], "estimate": True, "method": "report",
            "reason": "Gray-tan Pompeian brick 'that gives the building something of the appearance of stone' (NRHP). The color photo (" + P0 + ") is overcast and before the 2015-16 cleaning (a wall reads 140,135,121), so this lighter gray-tan is our pick."},
  "brick_shade": {"rgb": [150, 140, 120], "estimate": True, "method": "report", "reason": "The brick in shade, for the base courses and the cornice's shadow (a drawing cue, our pick)."},
  "window": {"rgb": [52, 50, 54], "estimate": True, "method": "report", "reason": "Dark window openings (HABS photos, black and white); our pick."},
  "trim": {"rgb": [214, 206, 186], "estimate": True, "method": "report", "reason": "Stone and light brick trim around the windows and arches (HABS: 'generous quantities of decorative brick and stone detailing'); our pick."},
  "sign": {"rgb": [60, 60, 64], "estimate": True, "method": "report", "reason": "The sign's exposed steel frame (HABS photos 1-2); our pick."},
  "letters": {"rgb": [226, 220, 204], "estimate": True, "method": "report", "reason": "The sign's letters, three lines (HABS photos 1-2); their color by day isn't documented, so light bands are our pick."},
  "roof": aerial_color(m, "osm", 435981433, "The roofs seen from above (metal, NRHP)"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(body_ll, "lon, lat", "The OSM outline less the light court (court_width_m by court_depth_m from the Broad Street front)."),
    "eave_m": "roof_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "cornice": {"depth_m": est(0.8, "m", "The main cornice's projection; drawn as a slab for its shadow line."), "thick_m": est(1.2, "m", "Drawn thickness."), "color": "trim"},
    "facade": {"bay_m": est(3.0, "m", "Window axes about 10 ft apart on the wing fronts and the south side; " + PH + "."),
               "window_color": "window",
               "rows": [{"t0_m": est(1.8, "m", "The first floor's large round-headed windows (NRHP); " + PH + "."), "t1_m": est(5.6, "m", "Same scaling."), "shape": "arch",
                         "width_m": est(2.0, "m", "Same scaling.")},
                        {"t0_m": est(6.6, "m", "Second-floor windows, same scaling."), "t1_m": est(8.8, "m", "Same scaling."), "width_m": est(1.3, "m", "Same scaling.")},
                        *[{"t0_m": est(round(10.4 + k * FLOOR + 0.9, 3), "m", f"Floor {k + 3}'s windows, a floor height above the last; " + PH + "."),
                           "t1_m": est(round(10.4 + k * FLOOR + 3.0, 3), "m", "Same scaling."), "width_m": est(1.3, "m", "Same scaling.")} for k in range(6)],
                        {"t0_m": est(34.6, "m", "The ninth floor's arched windows over the figured cornice, same scaling."), "t1_m": est(37.0, "m", "Same scaling."),
                         "shape": "arch", "width_m": est(1.3, "m", "Same scaling.")}],
               "bands": [{"t0_m": est(0.0, "m", "The base's recessed brick courses (NRHP), a darker band."), "t1_m": "base_m", "color": "brick_shade"},
                         {"t0_m": est(33.3, "m", "The cornice with carved figures over the eighth floor, about 112 ft; " + PH + "."),
                          "t1_m": est(34.2, "m", "Same scaling."), "color": "trim"}],
               "surround": {"width_m": est(0.3, "m", "Light trim around each window (a drawing cue)."), "color": "trim"},
               "min_len_m": est(8.0, "m", "The fronts and the court's sides.")}},
   {"type": "block", "outline": est(court, "lon, lat", "The light court's front, closed up to the ninth-floor bridge so its two giant arches can be painted on Broad."),
    "eave_m": "bridge_m", "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": "court_width_m", "window_color": "window",
               "rows": [{"t0_m": est(6.5, "m", "The lower giant arch, about 21-55 ft; " + PH + "."), "t1_m": est(16.8, "m", "Same scaling."), "shape": "arch",
                         "width_m": est(5.4, "m", "The court's width less its piers, same scaling.")},
                        {"t0_m": est(21.9, "m", "The upper giant arch, about 72-109 ft; " + PH + "."), "t1_m": est(32.6, "m", "Same scaling."), "shape": "arch",
                         "width_m": est(5.4, "m", "Same scaling.")}],
               "surround": {"width_m": est(0.5, "m", "The arches' light voussoirs and keystones ('oversized, elongated keystones', NRHP), a drawing cue."), "color": "trim"},
               "min_len_m": est(5.0, "m", "The court's Broad Street face.")}},
   *[{"type": "block",
      "outline": est(rect_in(ring, round(L - 2.0, 3), PENT_W, across=side * south * (W / 2 - PENT_W / 2 - 1.0)), "lon, lat",
                     f"The {name} penthouse over its wing: the band in the LiDAR roof profile, the building's length less 1 m at each end."),
      "z0_m": "roof_m", "eave_m": "penthouse_eave_m", "wall_color": "brick",
      "roof": {"form": "gable", "ridge_m": "height_total_m", "axis": "long", "color": "roof", "gable_color": "trim"}}
     for side, name in ((1.0, "south (banquet hall)"), (-1.0, "north (auditorium)"))],
   {"type": "block",
    "outline": est(rect_in(ring, 14.0, 0.8, along=west * (L / 2 - 9.0), across=south * (W / 2 - 1.0)), "lon, lat",
                   "The south sign along the south roof edge near the west end (HABS photo PA-6683-2); about 14 m long, scaled from the photo's 6-7 ft letters (research notes)."),
    "z0_m": "roof_m", "eave_m": est(45.4, "m", "The sign's top about 146-152 ft (research notes, HABS photo 2, a lower bound)."), "wall_color": "sign",
    "roof": {"form": "flat", "color": "sign"},
    "facade": {"bay_m": est(14.0, "m", "The whole sign as one panel of three lines."), "window_color": "letters",
               "rows": [{"t0_m": est(round(0.6 + k * 2.3, 3), "m", "Three lines of letters about 6-7 ft tall (research notes), drawn as light bands (a drawing cue)."),
                         "t1_m": est(round(0.6 + k * 2.3 + 1.8, 3), "m", "About 1.8 m."), "width_m": est(12.5, "m", "Nearly the sign's length.")} for k in range(3)],
               "min_len_m": est(10.0, "m", "Only the sign's long faces.")}},
  ],
  "windows": "detail paint (kit_params.parts facade): arched first-floor windows, eight rows of upper windows and the ninth floor's arches; the court's two giant arches",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, "Data pages and photos: " + HABS_N + ", https://www.loc.gov/item/pa3878/",
             "Reference photo: Joseph Elliott, HABS, public domain, " + P1],
 "review": {"open_questions": ["Window sizes, bay widths and the court's width aren't published; all are photo-scaled.",
                               "The 2016 replacement sign's layout isn't documented; the 2000 sign is drawn. The north sign faces away from the camera and isn't drawn.",
                               "The bay windows (two per wing on Broad, floors 2-8) aren't modeled."]},
}
write(d)
