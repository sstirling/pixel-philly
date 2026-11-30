"""Builds config/landmarks/fairmount_water_works.json (see dossier_lib.py for how and why).

Phase 3, batch "classical". The Fairmount Water Works on the Schuylkill
below the Art Museum: the Engine House with its Doric portico, the Old Mill
House whose flat roof is a deck carrying the open Central Pavilion, the
porticoed Caretaker's House and Watering Committee Building and the two
Entrance Houses. Their river (west) fronts face the map's camera.

Usage: uv run python scripts/dossiers/fairmount_water_works.py
"""
from dossier_lib import *

slug = "fairmount_water_works"
m = measure(slug)
HAER = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0800/pa0837/data/pa0837data.pdf"
HAER_N = "HAER PA-51, Fairmount Water Works: data pages and measured drawings (Library of Congress, public domain)"
SHEETS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0800/pa0837/sheet/"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NRHP/76001662_text"
P0 = "https://commons.wikimedia.org/wiki/File:Fairmount_Water_Works_LOC_314409cu.jpg"
WAYS = [("old_mill", 865740088), ("engine", 865740087), ("pavilion", 74728259), ("caretaker", 865740089),
        ("committee", 74728261), ("south_entrance", 74728243), ("north_entrance", 74728242)]
O = {k: outline(m, "osm", i) for k, i in WAYS}
rings = [O[k]["ring"] for k, _ in WAYS]
deck = O["old_mill"]["heights"]["p50_m"]
eng = O["engine"]["heights"]
DECK = "deck_m"


def on_deck(feet_, inches_, what):
    return est(round(deck + ft(feet_, inches_), 3), "m",
               f"The deck (deck_m, LiDAR) plus {feet_} ft {inches_} in, {what} ({HAER_N}, {SHEETS}).")


d = {
 "slug": slug, "name": "Fairmount Water Works", "wikidata": "Q5430659", "kit": "colonnade_portico",
 "about": ("Philadelphia's waterworks below Fairmount (Frederick Graff, 1812-72; a National Historic Landmark): along the "
           "river from south to north, the Engine House (1812-15) with its ten-column Doric portico, and the Old Mill House "
           "(1821-22, remodeled 1867-72), whose flat roof is a deck carrying the Caretaker's House, the two Entrance Houses, "
           "the open Central Pavilion of wooden Doric columns and the Watering Committee Building. Heights above the deck are "
           "the HAER drawings' dimension strings; the deck and the Engine House are from the 2022 LiDAR. The New Mill House, "
           "the gazebo and the Mercury Pavilion stay as the map has them."),
 "footprint": {"polygons": rings, "source": OSMW.format(865740088),
               "note": "OSM ways " + ", ".join(str(i) for _, i in WAYS) + " (each named for its building). L&I has only some of them (487012, 253553, 265411, 258127).",
               "replaces": {"li_footprint_ids": [487012, 253553, 265411, 258127], "osm_ways": [i for _, i in WAYS]}},
 "dims": {
  "ground_navd88_m": lidar(O["old_mill"]["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 865740088 (the drive and terrace beside the deck)"),
  "deck_m": lidar(deck, "m above ground", slug, "median surface height inside OSM way 865740088: the Old Mill House's roof deck (red brick)"),
  "engine_roof_m": lidar(eng["p50_m"], "m above ground", slug, "median surface height inside OSM way 865740087 (the Engine House's roof)"),
  "engine_ridge_m": lidar(eng["p90_m"], "m above ground", slug, "90th-percentile surface height inside OSM way 865740087 (its ridge; the chimneys reach 50 ft 7 in, HAER sheet 15)"),
  "pavilion_apex_m": on_deck(28, 7, "the Central Pavilion's apex (sheet 31)"),
  "pavilion_cornice_m": on_deck(19, 2, "the Central Pavilion's floor to cornice top (sheet 31, section E-E)"),
  "caretaker_eave_m": on_deck(15, 7, "the Caretaker's House's eave (sheet 25)"),
  "caretaker_ridge_m": on_deck(19, 10.5, "its ridge (sheet 25)"),
  "entrance_m": on_deck(8, 7, "the Entrance Houses' walls (sheet 25)"),
  "column_count": src(6, "columns on the river front", SHEETS + "00031a.tif", HAER_N + ": the Central Pavilion has 6 columns on the river front and 9 per side (sheets 29-31)."),
 },
 "colors": {
  "stucco": {"rgb": [222, 210, 172], "estimate": True, "method": "report",
             "reason": "The cream-painted stucco and wood of the buildings (research notes). The reference photo (" + P0 + ") is in low sunset light (a wall reads 205,191,117), so this cream is our pick."},
  "columns": {"rgb": [236, 230, 210], "estimate": True, "method": "report", "reason": "The white-painted wooden columns, lighter than the walls in the photo; our pick for the same reason."},
  "stone": {"rgb": [150, 140, 118], "estimate": True, "method": "report", "reason": "The cut Leiperville stone of the river walls (HAER); the sunset photo reads it 169,146,80, so this gray-tan is our pick."},
  "roof": photo_color(slug, "0_wikimedia_commons.jpg", (1365, 384, 1471, 426), P0, "The Engine House's standing-seam metal roof, gray-green (warm sunset light)"),
  "deck": aerial_color(m, "osm", 865740088, "The Old Mill House's roof deck seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": "footprint:0", "eave_m": DECK, "wall_color": "stone", "roof": {"form": "flat", "color": "deck"}},
   {"type": "block", "outline": "footprint:1", "eave_m": "engine_roof_m", "wall_color": "stucco",
    "roof": {"form": "gable", "ridge_m": "engine_ridge_m", "axis": "long", "color": "roof", "gable_color": "stucco"}},
   {"type": "block", "outline": est(inset(rings[2], 1.5), "lon, lat", "The Central Pavilion's enclosed core (glass walls since the 2000s), 1.5 m inside its outline so the columns stand at the outline's edge."),
    "z0_m": DECK, "eave_m": "pavilion_cornice_m", "wall_color": "stucco",
    "roof": {"form": "gable", "ridge_m": "pavilion_apex_m", "axis": "long", "color": "roof", "gable_color": "stucco",
             "extend_m": est(1.5, "m", "The roof covers the colonnade out to the outline.")}},
   {"type": "block", "outline": "footprint:3", "z0_m": DECK, "eave_m": "caretaker_eave_m", "wall_color": "stucco",
    "roof": {"form": "gable", "ridge_m": "caretaker_ridge_m", "axis": "long", "color": "roof", "gable_color": "stucco"}},
   {"type": "block", "outline": "footprint:4", "z0_m": DECK, "eave_m": est(round(deck + ft(15, 7), 3), "m", "Drawn like the Caretaker's House it mirrors (the eave from sheet 25); no dimension string for it."),
    "wall_color": "stucco",
    "roof": {"form": "gable", "ridge_m": est(round(deck + ft(19, 10.5), 3), "m", "As the Caretaker's House's ridge (sheet 25)."), "axis": "long", "color": "roof", "gable_color": "stucco"}},
   {"type": "block", "outline": "footprint:5", "z0_m": DECK, "eave_m": "entrance_m", "wall_color": "stucco", "roof": {"form": "flat", "color": "stucco"}},
   {"type": "block", "outline": "footprint:6", "z0_m": DECK, "eave_m": "entrance_m", "wall_color": "stucco", "roof": {"form": "flat", "color": "stucco"}},
   {"type": "peristyle", "block": src(2, "index", SHEETS + "00031a.tif", "The Central Pavilion's core above."),
    "offset_m": est(1.5, "m", "The columns' outer faces on the outline's edge."),
    "columns_end": "column_count", "columns_side": src(9, "columns", SHEETS + "00031a.tif", HAER_N + ": 9 columns per side."),
    "column_d_m": est(0.9, "m", "Hollow wooden Doric columns about 2 ft thick (sheet 31); drawn at 0.9 m, the thinnest prism kept."),
    "z0_m": DECK, "column_top_m": est(round(deck + 5.0, 3), "m", "Base to capital top about 16.5 ft, scaled on sheet 29."),
    "entablature_m": est(round(ft(19, 2) - 5.0, 3), "m", "The rest of the 19 ft 2 in to the cornice top (sheet 31)."), "color": "columns"},
   {"type": "portico", "block": src(1, "index", HAER, "The Engine House above."),
    "face_deg": est(270.0, "degrees", "The Engine House's portico faces the river, west (HAER sheet 15, the west elevation)."),
    "width_m": est(18.0, "m", "Ten columns across most of the river front (sheet 15); scaled on the OSM outline."),
    "depth_m": est(3.0, "m", "Portico depth, scaled on sheet 15."),
    "columns": src(10, "columns", HAER, HAER_N + ": the 1835 ten-column Doric portico."),
    "column_d_m": est(0.9, "m", "Drawn at 0.9 m, the thinnest prism kept."),
    "z0_m": est(0.0, "m", "The portico floor at the drive's level."),
    "column_top_m": est(round(eng["p50_m"] - 0.8, 3), "m", "Just under the Engine House's eave (engine_roof_m)."),
    "entablature_m": est(0.8, "m", "The entablature up to the eave."), "color": "columns", "roof_color": "roof"},
   {"type": "portico", "block": src(3, "index", SHEETS + "00025a.tif", "The Caretaker's House above."),
    "face_deg": est(270.0, "degrees", "Its four-column portico faces the river (sheet 25)."),
    "width_m": est(6.5, "m", "The portico across the house's river end (sheet 25)."), "depth_m": est(2.0, "m", "Scaled on sheet 25."),
    "columns": src(4, "columns", SHEETS + "00025a.tif", HAER_N + ": a four-column Doric portico."),
    "column_d_m": est(0.9, "m", "Drawn at 0.9 m, the thinnest prism kept."), "z0_m": DECK,
    "column_top_m": est(round(deck + ft(15, 7) - 0.8, 3), "m", "Under the eave (sheet 25)."), "entablature_m": est(0.8, "m", "Up to the eave (sheet 25)."),
    "pediment_slope": est(0.37, "rise per run", "From the eave (15 ft 7 in) to the ridge (19 ft 10 1/2 in) over the portico's half width (sheet 25)."),
    "color": "columns", "roof_color": "roof", "tympanum_color": "stucco"},
  ],
  "windows": "none painted in this round: the river fronts' arched windows are in the HAER drawings but weren't counted",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, "Measured drawings and data: " + HAER_N + ", https://www.loc.gov/item/pa0837/",
             "Reference photo: Jack E. Boucher, HAER, public domain, " + P0],
 "review": {"open_questions": ["Paint and roof colors aren't written down; the cream and gray-green are picks from a sunset photo.",
                               "The Old Mill House's river wall: 43 ft (sheet 29) against 26 ft 2 1/2 in (sheet 31) below the deck; the scene shows it to the LiDAR ground."]},
}
write(d)
