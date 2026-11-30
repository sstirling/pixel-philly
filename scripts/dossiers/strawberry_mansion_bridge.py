"""Builds config/landmarks/strawberry_mansion_bridge.json (see dossier_lib.py for how and why).

The Strawberry Mansion Bridge (Phoenix Bridge Co., 1896-97): four three-hinged,
spandrel-braced steel deck arches over the Schuylkill above Fairmount Dam, with
deck-truss approaches. Dimensions come first from HAER PA-92's data pages; the
deck heights and the pool level from the 2022 LiDAR (north_lidar grid). Research
notes: research_batch5_strawberry_falls.md in the session notes.

The camera (bearing 54, 45 degrees down) sees the south (downstream) face nearly
square on, plus the west approach: the bridge runs at bearing 115.7 from its
west end.

Usage: uv run python scripts/dossiers/strawberry_mansion_bridge.py
"""
import json

import numpy as np
from dossier_lib import *

slug = "strawberry_mansion_bridge"
m = measure(slug)
HAER = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa3600/pa3696/data/pa3696data.pdf"
HAER_N = "HAER PA-92 data pages (Helen P. Ross, 1998; rev. Justin M. Spivey, 2001)"
WOW = "https://www.workshopoftheworld.com/fairmount_park/strawberry.html"
WIKI = "https://en.wikipedia.org/wiki/Strawberry_Mansion_Bridge"
P1 = "https://commons.wikimedia.org/wiki/File:Strawberry_Mansion_Bridge_2024.jpg"
P2 = "https://commons.wikimedia.org/wiki/File:Phila_Strawberry_Mansion_Bridge02.png"
P3 = "https://commons.wikimedia.org/wiki/File:Phila_Strawberry_Mansion_Bridge01.png"
P5 = ("https://commons.wikimedia.org/wiki/File:View_from_west_bank_of_Schuylkill_River,_looking_78_degrees_NE._-_"
      "Strawberry_Mansion_Bridge,_Spanning_Schuylkill_River_at_Strawberry_Drive,_Philadelphia,_Philadelphia_County,_PA_HAER_PA,51-PHILA,729-1.tif")

prof = {p["osm_way"]: p for p in m["profiles"]}
osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way"}
OUTLINE, NORTH_WALK, SOUTH_WALK = 658548227, 49887262, 145818797
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]

# --- Deck centerline: the midline of the two sidewalk ways, west to east ---
# Both sidewalks are straight two-node ways that run east -> west; their
# midpoints at each end give the deck's centerline. s = 0 at the west end.
n_end = prof[NORTH_WALK]["ends"]  # [east, west]
s_end = prof[SOUTH_WALK]["ends"]
west = [(n_end[1][0] + s_end[1][0]) / 2, (n_end[1][1] + s_end[1][1]) / 2]
east = [(n_end[0][0] + s_end[0][0]) / 2, (n_end[0][1] + s_end[0][1]) / 2]
from pixelphilly.projection import load_config, local_frame  # noqa: E402

frame = local_frame(load_config(m["area"]))
wl, el = np.array(frame.to_local(*west)), np.array(frame.to_local(*east))
L = float(np.linalg.norm(el - wl))

# --- Deck top: the sidewalks' LiDAR medians, averaged, s flipped to west -> east ---
knots = []
for bn, bs in zip(prof[NORTH_WALK]["path"]["bins"], prof[SOUTH_WALK]["path"]["bins"]):
    z = [b["median_m"] for b in (bn, bs) if b["median_m"] is not None]
    if z:
        knots.append([r(L - bn["s_m"], 1), r(sum(z) / len(z), 2)])
knots.sort()

# --- The pool beside the bridge (the scene datum) ---
# Open water returns almost nothing in the LiDAR (the river cells are empty),
# so the pool level is read from the lowest returns there are: the median of
# the DSM cells below 4 m NAVD88 within 90 m of the deck (the water's edge and
# scattered water returns).
from pixelphilly.bridges import npz_window  # noqa: E402

lo, hi = np.minimum(wl, el) - 90, np.maximum(wl, el) + 90
dsm = npz_window(REPO / "data" / "processed" / "north_lidar_lidar_grid.npz", "dsm", (*lo, *hi), 0.5)["dsm"]
cells = dsm[np.isfinite(dsm)]
pool = float(np.median(cells[cells < 4.0]))

# --- Span layout (HAER chained from the west end, s in m) ---
# West approach 70 + 70 + 40 ft = 180 ft; four 208 ft arch modules (200 ft
# hinge to hinge plus 8 ft between adjacent hinges, so the hinge sits 4 ft in
# from each module boundary); east approach 70 + 70 + 85 ft = 225 ft. Total
# 1,237 ft (377.04 m) against the deck path's L m: the 1-2 m gap is the
# abutment backwalls, not placed.
mod0 = ft(180)
mods = [mod0 + k * ft(208) for k in range(5)]  # module boundaries: abutment, 3 piers, abutment
arches = [[r(a + ft(4), 2), r(b - ft(4), 2)] for a, b in zip(mods[:-1], mods[1:])]
west_ap = [0.0, ft(70), ft(140), mod0]  # span order not published; HAER lists 70, 70, 40
east_ap = [mods[-1], mods[-1] + ft(70), mods[-1] + ft(140), mods[-1] + ft(225)]
thick = ft(3) + ft(1, 2.4)  # 36 in floor beams + about 1.2 ft of stringers and deck
spring = 8.5

RISE = {0: "arch_rise_west_m", 1: "arch_rise_2_m", 2: "arch_rise_3_m", 3: "arch_rise_east_m"}

d = {
 "slug": slug, "name": "Strawberry Mansion Bridge", "wikidata": "Q7622457", "kit": "bridge_spans",
 "about": ("Strawberry Drive over the Schuylkill in Fairmount Park (Phoenix Bridge Co., 1896-97; Russell M. Thayer, "
           "chief engineer, with Theodore Cooper): four spandrel-braced, three-hinged steel deck arches, each 200 ft "
           "hinge to hinge on three ribs 28 ft apart, with Warren deck-truss approaches on steel bents, 1,237 ft in "
           "all and 80 ft wide. The deck climbs west to east (2.56% approaches, 1.20% over the arches). Granite "
           "piers and abutments. It carries one roadway and, on the south strip where streetcars ran until 1947, a "
           "promenade. The camera sees the south face nearly square on."),
 "footprint": {"polygon": ring, "source": OSMW.format(OUTLINE),
               "note": f"OSM way {OUTLINE} (man_made=bridge, bridge:structure=arch, ODbL): the bridge outline.",
               "replaces": {"li_footprint_ids": [],
                            "osm_ways": [OUTLINE, NORTH_WALK, SOUTH_WALK, 658548229, 658548247]}},
 "dims": {
  "total_length_m": feet(1237, 0, HAER, HAER_N + ", p. 6: 'The Strawberry Mansion Bridge's total length is 1,237'-0\"'. "
                         "Wikipedia gives 1,242.2 ft (" + WIKI + "), likely out to out; OSM's outline is 378.9 m."),
  "deck_width_m": feet(80, 0, HAER, "p. 6: 'its 80'-0\"-wide deck': 56 ft between the outer ribs plus 12 ft floor-beam cantilevers each side."),
  "arch_count": src(4, "arches", HAER, "p. 6: 'four spandrel-braced, three-hinged steel arch spans over the river'."),
  "arch_span_m": feet(200, 0, HAER, "p. 6: each arch is 200 ft 'measured from center to center of its hinges', with 8 ft between the hinges of adjacent spans (the 208 ft module)."),
  "arch_module_m": feet(208, 0, HAER, "p. 6: arch plus the 8 ft between hinges."),
  "rib_spacing_m": feet(28, 0, HAER, "p. 6: 'Each span has three arch ribs on 28'-0\" centers'."),
  "panel_m": feet(16, 8, HAER, "p. 6: 'divided into twelve 16'-8\" panels by the spandrel bracing'."),
  "rib_crown_depth_m": feet(6, 0, HAER, "p. 6: the arches 'are 6'-0\" deep between upper and lower chords at the crown'."),
  "arch_rise_west_m": feet(40, 0, HAER, "p. 6: 'The westernmost arch rises 40'-0\" from springing to crown'."),
  "arch_rise_east_m": feet(47, 6, HAER, "p. 6: 'while the easternmost arch rises 47'-6\"'."),
  "arch_rise_2_m": est(r(ft(42, 6)), "m", "Second arch from the west: all four arches share one springing line (HAER p. 6) and the deck climbs 1.20% x 208 ft = 2.5 ft per arch, so each is 2.5 ft taller than the one west of it (40 + 3 x 2.5 = 47.5 checks)."),
  "arch_rise_3_m": est(r(ft(45, 0)), "m", "Third arch from the west: the same reasoning as arch_rise_2_m, 2.5 ft taller again."),
  "springing_navd88_m": est(spring, "m NAVD88", "Not published. The deck at each arch crown on the LiDAR minus (rise + 6 ft crown depth + 3 ft floor beams + about 1.2 ft of stringers and deck): 8.50, 8.57, 8.61 and 8.63 m for the four arches, which agree within 0.15 m as HAER's 'same springing line' requires (research notes)."),
  "floor_beam_depth_m": feet(3, 0, HAER, "p. 6: 'plate-girder floor beams 36\" deep' resting on the upper chords."),
  "approach_truss_depth_m": feet(6, 0, HAER, "p. 6: Warren deck trusses 'approximately 6'-0\" deep ... carried on slender columns with cross bracing'."),
  "west_approach_m": feet(180, 0, HAER, "p. 6: 'two 70'-0\" and one 40'-0\" long on the west'; their order is not stated."),
  "east_approach_m": feet(225, 0, HAER, "p. 6: 'two 70'-0\" and one 85'-0\" long on the east'; their order is not stated."),
  "pool_navd88_m": lidar(pool, "m NAVD88", slug, "the Fairmount Dam pool beside the bridge on the 2022 flight: median of the north_lidar DSM cells below 4 m within 90 m of the deck (open water returns almost nothing; these are the water's edge and scattered water returns). The research notes read 3.2-3.5 m"),
  "deck_west_navd88_m": lidar(knots[0][1], "m NAVD88", slug, "deck top at the west end: the two sidewalk ways' 10 m bin medians, averaged"),
  "deck_east_navd88_m": lidar(knots[-1][1], "m NAVD88", slug, "deck top at the east end, as above. The 6.2 m rise matches HAER's grades (2.56% x 123.4 m + 1.20% x 253.6 m = 6.20 m)"),
 },
 "colors": {
  **road_colors(),
  "steel": {"rgb": [72, 82, 64], "estimate": True, "method": "none",
            "reason": "Dark olive green: 'cleaned and repainted in its original dark olive green color' (" + WOW + "); the 2010 and 2024 photos read dark gray-green. Our pick; no photo of this bridge is on file to sample."},
  "granite": {"rgb": [170, 160, 142], "estimate": True, "method": "none",
              "reason": "Germantown granite piers and abutments (HAER p. 5), buff to light gray-brown in the 2010 and 2024 photos. Our pick; no photo on file to sample."},
 },
 "kit_params": {
  "path": src([[r(west[0], 7), r(west[1], 7)], [r(east[0], 7), r(east[1], 7)]], "lon, lat (west, east)", OSMW.format(NORTH_WALK),
              f"The deck's centerline: midpoints of the ends of the two sidewalk ways ({OSMW.format(NORTH_WALK)}, {OSMW.format(SOUTH_WALK)}, ODbL), west to east; {L:.1f} m long. s = 0 at the west end."),
  "datum_navd88_m": "pool_navd88_m",
  "ground_knots": lidar(path_ground_knots([prof[NORTH_WALK]["path"]["bins"], prof[SOUTH_WALK]["path"]["bins"]], L, ends=(knots[0][1], knots[-1][1]), water=pool), "[s m along path, ground m NAVD88]", slug,
                        "median classified ground per 10 m bin along each sidewalk way (profiles[].path ground_m), the two averaged, s flipped west to east; bins over the river (no ground) take the pool, so bank ground isn't carried across the water. Both approaches end on roads at grade (research notes: approach ground 21.5-21.9 m west and 28.1-28.9 m east against the deck's 22.3 and 28.1-28.5 m), so the ground at each end is the deck top there"),
  "deck": {
   "s0_m": est(0.0, "m along path", "The west end of the sidewalk ways."),
   "s1_m": est(r(L, 1), "m along path", "The east end of the sidewalk ways."),
   "width_m": "deck_width_m",
   "thickness_m": est(r(thick, 2), "m", "36 in floor beams (HAER p. 6) plus about 1.2 ft of stringers and deck plate (assumed; the 1960 deck is steel plate on a grid, HAER p. 7)."),
   "step_m": est(10.0, "m", "Deck boxes one LiDAR bin long, so each follows its bin's height."),
   "color": "steel",
   "top_color": "asphalt",
   # One continuous sloped top: the deck runs down to grade at both ends,
   # and its 9-10 m boxes stepped there like stairs (Nov. 29)
   "smooth_top": True,
   "lanes": road_lanes(est(2, "lanes", "Two lanes: no source counts them; the 32.2 ft roadway fits two (Wikipedia: 'now 32.2 ft (9.8 m)'). Drawn centered on the deck; the real roadway sits north of the 27 ft promenade."),
                       src(9.81, "m", WIKI, "'now 32.2 ft (9.8 m)', narrowed from the original 40 ft.")),
   "knots": lidar(knots, "[s m along path, deck top m NAVD88]", slug, "median surface per 10 m bin along each sidewalk way (profiles[].path), the two sidewalks averaged, s flipped to run west to east"),
  },
  "boxes": (
   [{"s_m": est(r(mods[k], 2), "m along path", "HAER's spans chained from the west end: a river pier at the boundary of two 208 ft arch modules."),
     "offset_m": est(0.0, "m", "Centered on the deck."),
     "along_m": est(7.5, "m", "Not published. About 6-9 m along the deck, scaled by eye against the 5.08 m panel in the 2010 photos (research notes); low confidence."),
     "across_m": est(20.0, "m", "Not published. About 19-21 m, wider than the 17.07 m spread of the outer ribs plus pedestals (research notes); low confidence."),
     "z0_navd88_m": "pool_navd88_m", "z1_navd88_m": "springing_navd88_m", "color": "granite", "roof_color": "granite"}
    for k in (1, 2, 3)]
   + [{"s_m": est(r(mods[k], 2), "m along path", "HAER's spans chained from the west end: an arch abutment on the bank."),
       "offset_m": est(0.0, "m", "Centered on the deck."),
       "along_m": est(7.5, "m", "Not published; drawn like the piers (research notes)."),
       "across_m": est(20.0, "m", "Not published; drawn like the piers (research notes)."),
       "z0_navd88_m": "pool_navd88_m", "z1_navd88_m": "springing_navd88_m", "color": "granite", "roof_color": "granite"}
      for k in (0, 4)]),
  "spans": (
   [{"type": "deck_arch",
     "s0_m": est(arches[k][0], "m along path", "Arch hinge: 4 ft inside its 208 ft module, HAER's spans chained from the west end."),
     "s1_m": est(arches[k][1], "m along path", "Arch hinge: 4 ft inside its 208 ft module, HAER's spans chained from the west end."),
     "rib_offsets_m": src([r(-ft(28)), 0.0, r(ft(28))], "m from the centerline", HAER, "Three ribs on 28 ft centers (p. 6)."),
     "spring_navd88_m": "springing_navd88_m", "rise_m": RISE[k], "rib_depth_m": "rib_crown_depth_m",
     "post_spacing_m": "panel_m", "color": "steel",
     "rib_r_m": est(0.45, "m", "Tube radius for the curved lower chord: the rib's chords read about 0.9 m deep in the 2010 photos; modeling resolution.")}
    for k in range(4)]
   + [{"type": "truss", "s0_m": est(r(a, 2), "m along path", "Approach span; HAER gives 70, 70 and 40 ft on the west and 70, 70 and 85 ft on the east without their order, so they are placed in the listed order from the west end and from the east arch abutment."),
       "s1_m": est(r(b, 2), "m along path", "Approach span end, as s0_m."),
       "panels": est(max(2, int(round((b - a) / 3.6))), "panels", "Warren deck truss panels about 12 ft long (about twice the 6 ft depth), as the approaches read in the 2024 photo; not published."),
       "pattern": "warren",
       "offset_m": est(r(ft(28)), "m", "Deck trusses under the outer rib lines (28 ft off the centerline), as the arches' ribs; not published."),
       "top_knots": est([[r(a, 2), -r(thick, 2)], [r(b, 2), -r(thick, 2)]], "m above the deck top", "Top chord under the deck's floor (the deck thickness)."),
       "bottom_knots": est([[r(a, 2), -r(thick + ft(6), 2)], [r(b, 2), -r(thick + ft(6), 2)]], "m above the deck top", "Bottom chord the truss's 6 ft depth (HAER p. 6) lower."),
       "color": "steel",
       "chord_r_m": est(0.25, "m", "Approach truss chords; modeling resolution."), "web_r_m": est(0.15, "m", "Approach truss web; modeling resolution.")}
      for a, b in list(zip(west_ap[:-1], west_ap[1:])) + list(zip(east_ap[:-1], east_ap[1:]))]),
 },
 "credits": [ODBL, LIDAR_CREDIT + ", north_lidar grid",
             "Dimensions: Historic American Engineering Record PA-92, Library of Congress, public domain (" + HAER + ")",
             "Reference photo: Ii2nmd, Nov. 3, 2024, CC0, " + P1],
 "review": {
  "photo_picks": [{"rank": 1, "url": P1, "license": "CC0", "author": "Ii2nmd", "date": "Nov. 3, 2024",
                   "shows": "the south face from the east bank: all four arches, the three piers, the east approach bents, today's paint"},
                  {"rank": 2, "url": P2, "license": "Public domain", "author": "Davidt8", "date": "July 8, 2010",
                   "shows": "close oblique of the south face: ribs, spandrel bracing, floor-beam cantilevers, pier masonry"},
                  {"rank": 3, "url": P3, "license": "Public domain", "author": "Davidt8", "date": "July 8, 2010",
                   "shows": "near side elevation of the south face; good for proportions"},
                  {"rank": 4, "url": P5, "license": "Public domain", "author": "Jet Lowe (HAER PA-92-1)", "date": "1999",
                   "shows": "black and white, the whole bridge from the west bank"}],
  "open_questions": [
   "Pier and abutment sizes are photo-scaled estimates; no written dimensions found.",
   "Springing (8.5 m NAVD88) is back-figured from the LiDAR deck and HAER's rises.",
   "Approach span order (70/70/40 west, 70/70/85 east) is not published; the steel column bents under the approaches aren't modeled.",
   "The approach decks sit on the pool datum (bridge_spans has no blend to the local ground on land), so over the riverside drives and at the abutments they stand higher than the land around them in the scene.",
   "Arch material: medium steel (HAER) vs. wrought iron (HABS captions, Workshop of the World); HAER followed.",
  ]},
}
write(d)
