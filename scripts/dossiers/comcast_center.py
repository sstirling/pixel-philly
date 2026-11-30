"""Builds config/landmarks/comcast_center.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". Robert A.M. Stern's Comcast Center (2008),
1701 JFK Blvd.: a tapered glass shaft, wide side to the south, whose faces
and corners step back near the top around a taller central crown, with the
120 ft Winter Garden on the plaza side and low lobbies to the west.

The plan comes from the OpenStreetMap building:parts, whose heights match
the published ones (296.726 m, CTBUH's 974 ft; 266.703 m, its highest
occupied floor) and the 2022 LiDAR: the cells above 294 m cover 1,126 m2
centered on the 1,133 m2 central part.

Usage: uv run python scripts/dossiers/comcast_center.py
"""
from dossier_lib import *

slug = "comcast_center"
m = measure(slug)
SAFFRON = ("https://www.inquirer.com/philly/news/year-in-review/"
           "20080530_Comcast_Center__Phila_s_tallest_building__is_clean-lined_and_dignified.html")
ENCLOS = "https://enclos.com/?p=2480"
P0 = "https://commons.wikimedia.org/wiki/File:Comcast_Philly.JPG"
li = outline(m, "li", 115025)


def part(oid, what):
    return src(outline(m, "osm", oid)["ring"], "lon, lat", OSMW.format(oid), f"OSM way {oid}, {what} (ODbL).")


def osm_h(oid, note):
    return src(float(outline(m, "osm", oid)["props"]["height"]), "m", OSMW.format(oid), note)


def lid_h(oid, what):
    return lidar(outline(m, "osm", oid)["heights"]["p50_m"], "m above ground", slug,
                 f"median surface height inside OSM way {oid} ({what})")


PARTS = {"center": 333339072, "north": 336855442, "south": 336855440, "east": 336855449, "west": 336855450,
         "south_band": 336855451, "winter_garden": 336855441, "lobby_nw": 336875908, "lobby_w": 336855448,
         "lobby_sw": 336875907}

d = {
 "slug": slug, "name": "Comcast Center", "wikidata": "Q1113808", "kit": "tower_stages",
 "about": ("Robert A.M. Stern's 58-story tower (2008) on JFK Boulevard, 975 ft: a shaft of silvery, lightly tinted glass "
           "with no projecting frames, its long side east-west, the corners pleated in clear glass; near the top the north "
           "and south faces step back (the 'cutouts') to the highest occupied floor (266.7 m) and the east and west faces "
           "to 269.7 m, around the central crown, a glass-clad steel box to 296.7 m. The 120 ft Winter Garden faces the "
           "plaza on JFK; low lobby wings stand on the west. Plan and heights from the OpenStreetMap parts, checked on the "
           "LiDAR."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 115025 (1701 JOHN F KENNEDY BLVD # 1): the tower, Winter Garden and lobbies. "
                       "OSM way 42785026 outlines the same building; its parts are listed below.",
               "replaces": {"li_footprint_ids": [115025], "osm_ways": [42785026] + list(PARTS.values()) + [336875906]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 115025"),
  "height_total_m": feet(975, 0, SAFFRON, "Inga Saffron, Inquirer, May 30, 2008: 'The 975-foot Comcast Center'; Enclos (" + ENCLOS + ") agrees. The LiDAR's top: 298.1 m (L&I 115025)."),
  "crown_m": osm_h(PARTS["center"], "The central crown, OSM height=296.726 (CTBUH's 974 ft architectural top, from a search snippet); the LiDAR's median inside it is 295.8 m."),
  "occupied_m": osm_h(PARTS["north"], "The north and south faces' step, OSM height=266.703 (CTBUH's highest occupied floor, 875 ft, from a search snippet); LiDAR median 267.1 m on the north part."),
  "east_west_m": osm_h(PARTS["east"], "The east and west faces' step, OSM height=269.748; the LiDAR's median there (about 251 m) is pulled down by the pleated corners inside the parts."),
  "south_band_m": osm_h(PARTS["south_band"], "The strip between the shaft and the Winter Garden, OSM height=69; the LiDAR there catches the tower's south wall (median 154 m), so OSM's figure is used."),
  "winter_garden_m": feet(120, 0, ENCLOS, "Enclos: 'A 120' tall public winter garden clad entirely by glass sits at the base of the tower'; Saffron: '120-foot-high Winter Garden'. LiDAR median 36.8 m inside OSM way 336855441."),
  "lobby_nw_m": lid_h(PARTS["lobby_nw"], "the northwest lobby wing"),
  "lobby_w_m": lid_h(PARTS["lobby_w"], "the west lobby wing"),
  "lobby_sw_m": lid_h(PARTS["lobby_sw"], "the southwest lobby wing"),
  "floor_height_m": est(round(ft(16), 3), "m", "Enclos gives '15' to 17' floor heights'; the middle, 16 ft."),
  "module_m": est(1.5, "m", "Mullion spacing not published (research notes); drawn at 1.5 m like One Liberty's, near the smallest mark the drawing keeps."),
 },
 "colors": {
  "glass": photo_color(slug, "0_wikimedia_commons.jpg", (800, 450, 1100, 900), P0, "The shaft's glass high on the south face, sky reflection included"),
  "glass_clear": {"rgb": [196, 214, 222], "estimate": True, "method": "report",
                  "reason": "The crown and corners in ultra-clear low-iron (Starphire) glass (Saffron; Enclos); lighter than the shaft, our pick."},
  "mullion": {"rgb": [168, 176, 184], "estimate": True, "method": "report",
              "reason": "Silvery glass with no projecting frames (Saffron); thin light lines so the floors show, our pick."},
  "roof": aerial_color(m, "li", 115025, "The roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   *[{"type": "block", "outline": part(PARTS[k], what), "eave_m": h, "wall_color": "glass",
      "roof": {"form": "flat", "color": "roof"},
      "curtain": {"glass_color": "glass", "mullion_color": "mullion", "floor_m": "floor_height_m", "module_m": "module_m"}}
     for k, what, h in (("north", "the north face to the step", "occupied_m"), ("south", "the south face to the step", "occupied_m"),
                        ("east", "the east face", "east_west_m"), ("west", "the west face", "east_west_m"))],
   {"type": "block", "outline": part(PARTS["center"], "the central shaft and crown"), "eave_m": "crown_m", "wall_color": "glass",
    "roof": {"form": "flat", "color": "roof"},
    "curtain": {"glass_color": "glass_clear", "mullion_color": "mullion", "floor_m": "floor_height_m", "module_m": "module_m"}},
   {"type": "block", "outline": part(PARTS["south_band"], "between the shaft and the Winter Garden"), "eave_m": "south_band_m",
    "wall_color": "glass", "roof": {"form": "flat", "color": "roof"},
    "curtain": {"glass_color": "glass", "mullion_color": "mullion", "floor_m": "floor_height_m", "module_m": "module_m"}},
   {"type": "block", "outline": part(PARTS["winter_garden"], "the Winter Garden"), "eave_m": "winter_garden_m",
    "wall_color": "glass_clear", "roof": {"form": "flat", "color": "roof"},
    "curtain": {"glass_color": "glass_clear", "mullion_color": "mullion",
                "floor_m": est(round(ft(120) / 9, 3), "m", "The Winter Garden's glass in nine bands ('nine-story glass winter garden', Thornton Tomasetti)."),
                "module_m": "module_m"}},
   *[{"type": "block", "outline": part(PARTS[k], what), "eave_m": h, "wall_color": "glass", "roof": {"form": "flat", "color": "roof"}}
     for k, what, h in (("lobby_nw", "a low lobby wing", "lobby_nw_m"), ("lobby_w", "a low lobby wing", "lobby_w_m"),
                        ("lobby_sw", "a low lobby wing", "lobby_sw_m"))],
  ],
  "windows": "the glass curtain-wall shader (curtain) on the shaft, crown and Winter Garden, as One Liberty's",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Smallbones / Wikimedia Commons, public domain, " + P0],
 "review": {"open_questions": ["The pleated corners and the cutouts' floor range aren't published; the OSM parts' steps stand in.",
                               "OSM's 69 m for the strip south of the shaft can't be checked on the LiDAR (the tower's wall spills into it).",
                               "The plaza canopy (OSM way 336875906, 10 m) isn't modeled."]},
}
write(d)
