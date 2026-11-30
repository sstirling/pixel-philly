"""Builds config/landmarks/liberty_place.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/liberty_place.py
"""
from dossier_lib import *

slug = "liberty_place"
m = measure(slug)
PV = "https://phillyvoice.com/30-years-ago-one-liberty-place-reshaped-the-philadelphia-skyline-for-all-time/"
SSP = "https://skyscraperpage.com/b133"
WIKI = "https://en.wikipedia.org/wiki/Liberty_Place"
BDB = "https://buildingsdb.com/PA/philadelphia/one-liberty-place/"
PHOTO0 = "https://commons.wikimedia.org/wiki/File:OneLiberyPlacePhiladelphia.jpg"
li = outline(m, "li", 302944)
g = li["heights"]["ground_m"]


def part(way, note=""):
    o = outline(m, "osm", way)
    p = o["props"]
    h = p["height"]
    rh = p.get("roof:height")
    stage = {"osm_way": f"way/{way}",
             "top_m": src(float(h), "m above ground", OSMW.format(way),
                          f"OSM height={h}" + (f", roof:height={rh}, roof:shape={p.get('roof:shape')}" if rh else "") +
                          f". LiDAR 99th percentile inside the outline: {o['heights']['p99_m']} m. {note}".strip()),
             "ring": src(o["ring"], "lon, lat", OSMW.format(way), "Outline of the part.")}
    if rh:
        stage["roof_height_m"] = src(float(rh), "m", OSMW.format(way), f"OSM roof:height; roof:shape={p.get('roof:shape')}" + (f", roof:orientation={p['roof:orientation']}" if p.get('roof:orientation') else ""))
        stage["roof"] = p.get("roof:shape")
        if p.get("roof:orientation"):
            stage["roof_orientation"] = p["roof:orientation"]
    return stage


crown = [part(345594709), part(345594710), part(332974959, "Gable along the tower."), part(345594711, "Gable across the tower; with 332974959 it forms a cross gable."),
         part(345594720), part(345594721), part(345594723)]
d = {
 "slug": slug, "name": "One Liberty Place", "wikidata": "Q1449747", "kit": "tower_stages",
 "about": ("One Liberty Place only (1650 Market St.); Two Liberty Place stays as LiDAR. A 61-story glass and granite "
           "shaft with a crown of four gabled setbacks, after the Chrysler Building, and a steel mast; 945 ft to the "
           "tip. Stage heights and outlines come from OpenStreetMap's tagged building:parts (ODbL), checked against "
           "the 2022 LiDAR. The LiDAR stops near 255 m: the mast and the top of the spire are too thin for its 0.5 m "
           "grid, so the published height sets the tip."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 302944 (1650 MARKET ST, 'One Liberty Place'), including its low podium.",
               "replaces": {"li_footprint_ids": [302944], "osm_ways": [42784982, 333013556, 333012829, 333012828, 345594709, 345594710, 332974959,
                                                                       345594711, 345594720, 345594721, 345594723, 333012830]}},
 "dims": {
  "ground_navd88_m": lidar(g, "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 302944"),
  "height_total_m": feet(945, 0, PV, "To the tip of the mast. SkyscraperPage (unconfirmed) and Wikipedia (citing CTBUH) agree; one university page says 960 ft. OSM way 333012830 is tagged height=288."),
  "roof_height_m": feet(883, 0, SSP, "SkyscraperPage 'roof', marked unconfirmed; inside the gabled crown."),
  "top_floor_m": feet(784, 0, SSP, "Unconfirmed there; Wikipedia gives 784 ft citing CTBUH."),
  "crown_height_m": feet(146, 0, WIKI, "Gabled crown and mast together, from Wikipedia citing a 1987 Inquirer article and Terranova, Skyscrapers (2003), not read directly. 945 - 146 = 799 ft for the crown base, just above the 784 ft top floor."),
  "mast_height_m": feet(47, 0, WIKI, "A 2-ton steel mast; same citation as crown_height_m."),
  "crown_setbacks": src(4, "count", WIKI, "Four gabled setbacks; same citation."),
  "floors": src(61, "stories", SSP, "Plus four below ground."),
  "floor_height_m": src(r(784 * FT / 60), "m floor to floor", SSP,
                        "Derived: the 784 ft top floor (top_floor_m) over the 60 floors below it; an average, not a published typical floor height."),
  "lidar_top_m": lidar(outline(m, "osm", 333012830)["heights"]["max_m"], "m above ground", slug,
                       "highest LiDAR cell over the spire part (OSM 333012830); the mast above it isn't resolved"),
 },
 "colors": {
  "glass": photo_color(slug, "0_wikimedia_commons.jpg", (802, 1604, 885, 1810), PHOTO0, "Blue glass curtain wall on the shaft, sky reflection included"),
  "glass_crown": photo_color(slug, "0_wikimedia_commons.jpg", (1000, 1150, 1080, 1300), PHOTO0, "Glass on the gabled crown"),
  "mast": photo_color(slug, "0_wikimedia_commons.jpg", (1086, 494, 1111, 700), PHOTO0, "Steel mast against cloud"),
  "osm_building_colour": {"rgb": [0x44, 0x60, 0x6D], "source": OSMW.format(333012829), "method": "tag",
                          "note": "building:colour=#44606D on every glass part (ODbL); darker than the photo, which includes reflected sky."},
  "mullion": {"rgb": [150, 160, 172], "estimate": True, "method": "report",
              "reason": "Silver aluminum mullions (buildingsdb, " + BDB + "); too thin to sample in the reference photo, so this light "
                        "silver-gray is our pick, lighter than the glass so the grid shows."},
  "roof_top_view": aerial_color(m, "li", 302944, "The tower seen from above (crown glass and setback roofs)"),
 },
 "kit_params": {
  "stages": [part(333013556, "Podium."), part(333012829, "Main shaft, one of two halves."), part(333012828, "Main shaft, other half.")] + crown +
            [dict(part(333012830, "The spire's base; the published 945 ft sets its tip (height_total_m)."), top_m="height_total_m")],
  "mast_m": "mast_height_m",
  "mast_radius_m": est(0.6, "m", "The 47 ft steel mast's thickness isn't published; about 1.2 m across reads as a thin spike in the photos and stays visible at 0.2 m/px."),
  "curtain_wall": {"glass": "glass", "mullion": "mullion", "floor_m": "floor_height_m",
                   "module_m": est(1.6, "m", "Mullion spacing scaled from the floor height in the Highsmith LoC aerial and the reference photo "
                                   "(about 1.5-1.7 m); no published figure. Drawn with the glass curtain-wall shader (render.js band 8).")},
  "facade": "blue glass curtain wall with horizontal granite bands (buildingsdb, " + BDB + "); window grid as detail paint, granite bands as stripes",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Reference photo: Massimo Catarinella, CC BY 3.0, https://commons.wikimedia.org/wiki/File:OneLiberyPlacePhiladelphia.jpg"],
 "review": {"open_questions": ["CTBUH pages returned 403; its figures are cited through Wikipedia. Setback heights rest on OSM tags, consistent with the LiDAR but not published.",
                               "OSM's shaft parts (333012829, 333012828) leave about 160 m2 of the tower outline covered only by the 9.65 m base part (333013556), where the 2022 LiDAR shows the shaft at about 176 m (landmark_fit, Nov. 26). The render still reads as one tower; check the edge in the Phase 2 drawing."]},
}
write(d)
