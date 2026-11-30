"""Builds config/landmarks/comcast_technology_center.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". Foster + Partners' Comcast Technology Center
(2018), 1800 Arch St.: a 70 ft podium the length of the block, and on it a
stepped glass tower: two wings to about 200 m either side of a central
spine to the 911 ft main roof, with the cooling-tower enclosure (995 ft)
and the glass blades (1,121 ft) at the spine's west end.

The plan comes from the OpenStreetMap building:parts; the wings' heights
from the 2022 LiDAR (no source gives them); the top tiers' positions and
sizes from the LiDAR cells above 290 m and 320 m (dossier_lib.lidar_blob).

Usage: uv run python scripts/dossiers/comcast_technology_center.py
"""
import math

from dossier_lib import *

slug = "comcast_technology_center"
m = measure(slug)
SAFFRON = ("https://www.inquirer.com/real-estate/inga-saffron/a/"
           "technology-center-height-philadelphia-skyscraper-review-inga-saffron-20190109.html")
SSP = "https://skyscraperpage.com/b101397"
ENCLOS = "https://enclos.com/project/comcast-technology-center-1800-arch-st/"
ARCH = "https://www.architectmagazine.com/?p=270331"
P1 = "https://commons.wikimedia.org/wiki/File:Comcast_Technology_Center_a.jpg"
li = outline(m, "li", 418347)
SPINE, NORTH, SOUTH = 749649288, 781052212, 781052211
spine_ring = outline(m, "osm", SPINE)["ring"]
cool_c, cool_a = lidar_blob(m, spine_ring, 290.0)
blade_c, blade_a = lidar_blob(m, spine_ring, 320.0)


def part(oid, what):
    return src(outline(m, "osm", oid)["ring"], "lon, lat", OSMW.format(oid), f"OSM way {oid}, {what} (ODbL).")


CURTAIN = {"glass_color": "glass", "mullion_color": "mullion", "floor_m": "floor_height_m", "module_m": "module_m"}
BLOB = ("LiDAR cells more than {} m above the ground within 40 m of OSM way 749649288 (PASDA 7154, 0.5 m grid; "
        "scripts/dossiers/dossier_lib.py lidar_blob): {} m2 centered at {}; drawn as a square of that area, aligned north.")

d = {
 "slug": slug, "name": "Comcast Technology Center", "wikidata": "Q16958963", "kit": "tower_stages",
 "about": ("Foster + Partners' 60-story tower (2018) at 18th and Arch, 1,121 ft to the top of its glass blades: a "
           "'shoe-box-shaped' podium about 70 ft high running the block from 18th to 19th (Saffron), and rising from its "
           "middle a stepped glass tower, two wings either side of a central spine with glass elevators on the 19th "
           "Street (west) face. The spine reaches the main roof at 911 ft; the cooling-tower enclosure (995 ft) and the "
           "illuminated glass blades (1,121 ft) stand at its west end. Heights of the top tiers from SkyscraperPage "
           "(citing the 2014 Civic Design Review filing) and Saffron; the wings' from the LiDAR."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 418347 (1800 ARCH ST): the podium and tower. OSM way 317178904 outlines the same building.",
               "replaces": {"li_footprint_ids": [418347],
                            "osm_ways": [317178904, SPINE, NORTH, SOUTH, 686345701, 749649285, 749649286, 749649287]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 418347"),
  "height_total_m": feet(1121, 0, SAFFRON, "Saffron, Inquirer, Jan. 9, 2019; Enclos (" + ENCLOS + ") and Thornton Tomasetti agree. The LiDAR's top: 344.9 m (L&I 418347)."),
  "main_roof_m": feet(911, 0, SSP, "SkyscraperPage (secondary), citing the City's Civic Design Review application of Feb. 27, 2014: 'main roof deck'. "
                      "Saffron's '210-foot mast' over 1,121 ft gives the same. LiDAR median 278.3 m inside OSM way 749649288."),
  "cooling_m": feet(995, 0, SSP, "SkyscraperPage (secondary), citing the 2014 CDR filing: 'cooling tower roof'. The glass blades extend '126 feet' above it (Foster + Partners in Architect, " + ARCH + ")."),
  "podium_m": feet(70, 0, SAFFRON, "Saffron: a '70-foot-high' podium (the CDR filing, via SkyscraperPage, gives 71 ft). LiDAR median 20.5 m on its east part (OSM way 686345701)."),
  "north_wing_m": lidar(outline(m, "osm", NORTH)["heights"]["p50_m"], "m above ground", slug, "median surface height inside OSM way 781052212 (the north wing's roof; no source gives it)"),
  "south_wing_m": lidar(outline(m, "osm", SOUTH)["heights"]["p50_m"], "m above ground", slug, "median surface height inside OSM way 781052211 (the south wing's roof)"),
  "floor_height_m": feet(14, 6, ENCLOS, "Enclos: 'The typical unit module is 5' wide by 14'6\" tall', one floor."),
  "module_m": feet(5, 0, ENCLOS, "Enclos: the unit module's width."),
 },
 "colors": {
  "glass": photo_color(slug, "1_wikimedia_commons.jpg", (560, 1300, 850, 1750), P1, "The tower's glass on its lit face, sky reflection included"),
  "mullion": {"rgb": [176, 180, 186], "estimate": True, "method": "report",
              "reason": "The 'thin metal bands' and stainless chevron panels (Saffron; Enclos); a light steel gray, our pick."},
  "podium": {"rgb": [150, 150, 148], "estimate": True, "method": "report",
             "reason": "The 'virtually opaque' podium with 'corrugated bands' (Saffron); not in the reference photo, our pick of a mid gray."},
  "roof": aerial_color(m, "li", 418347, "The roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint", "eave_m": "podium_m", "wall_color": "podium", "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(30.0, "m", "No windows: the podium is 'virtually opaque, with only narrow slits for windows above the ground floor' (Saffron)."),
               "window_color": "glass", "rows": [],
               "bands": [{"t0_m": est(round(z, 3), "m", "One of the podium's 'corrugated bands … like racing stripes' (Saffron); spacing and width are our picks (a drawing cue)."),
                          "t1_m": est(round(z + 1.0, 3), "m", "About 1 m, the smallest mark the drawings keep."), "color": "mullion"}
                         for z in (6.0, 11.0, 16.0)],
               "min_len_m": est(10.0, "m", "Every wall the camera sees.")}},
   {"type": "block", "outline": part(NORTH, "the north wing (43 levels)"), "eave_m": "north_wing_m", "wall_color": "glass",
    "roof": {"form": "flat", "color": "roof"}, "curtain": CURTAIN},
   {"type": "block", "outline": part(SOUTH, "the south wing (43 levels)"), "eave_m": "south_wing_m", "wall_color": "glass",
    "roof": {"form": "flat", "color": "roof"}, "curtain": CURTAIN},
   {"type": "block", "outline": part(SPINE, "the central spine (60 levels)"), "eave_m": "main_roof_m", "wall_color": "glass",
    "roof": {"form": "flat", "color": "roof"}, "curtain": CURTAIN},
   {"type": "block", "outline": est(square_at(cool_c, round(math.sqrt(cool_a), 2)), "lon, lat", BLOB.format(290, cool_a, cool_c)),
    "z0_m": "main_roof_m", "eave_m": "cooling_m", "wall_color": "mullion", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": est(square_at(blade_c, round(math.sqrt(blade_a), 2)), "lon, lat", BLOB.format(320, blade_a, blade_c)),
    "z0_m": "cooling_m", "eave_m": "height_total_m", "wall_color": "glass", "roof": {"form": "flat", "color": "glass"}},
  ],
  "windows": "the glass curtain-wall shader (curtain) at the published 5 ft by 14 ft 6 in module",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Wobbanight / Wikimedia Commons, CC0, " + P1],
 "review": {"open_questions": ["The zigzag 'corset' of stainless chevron panels isn't drawn: no source says which faces carry it or how many floors each leg spans.",
                               "The glass elevators on the west face and the tower's step heights aren't published; the wings' heights are LiDAR medians.",
                               "The top tiers are LiDAR-placed squares; the blades are thin glass fins, drawn as one box."]},
}
write(d)
