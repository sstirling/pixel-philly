"""Builds config/landmarks/falls_bridge.json (see dossier_lib.py for how and why).

The Falls Bridge (George S. Webster, 1894-95): three pin-connected Petit
through-truss spans over the Schuylkill above Fairmount Dam, built for a second
deck that was never added. Dimensions come first from HAER PA-35's data pages;
the pool level from the 2022 LiDAR (upper_north_lidar grid; north_lidar has no
cells here). Research notes: research_batch5_strawberry_falls.md in the session
notes.

The camera (bearing 54, 45 degrees down) looks nearly along the bridge (bearing
30 from the west bank to Kelly Drive): it sees the southwest portal head on
and the upstream (northwest) truss at a glancing angle.

The deck heights are NOT the measure JSON's profile medians: those hit the top
grid of upper-deck floor beams and bracing, which the max-Z surface sees first
(research notes). The roadway comes from HAER's grade and the research's
see-through LiDAR reading instead.

Usage: uv run python scripts/dossiers/falls_bridge.py
"""
import json

import numpy as np
from dossier_lib import *

slug = "falls_bridge"
m = measure(slug)
HAER = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0800/pa0840/data/pa0840data.pdf"
HAER_N = "HAER PA-35 addendum (Helen P. Ross, 1998; rev. Justin M. Spivey, 2001)"
FAQ = "https://www.phila.gov/media/20220228133627/Falls-Bridge-FAQ_032Sub_2022.02.28.pdf"
ARTC = "https://www.phila.gov/media/20260402125346/4268-Ridge-Ave-Falls-Bridge-submission.pdf"
WIKI = "https://en.wikipedia.org/wiki/Falls_Bridge"
P1 = "https://commons.wikimedia.org/wiki/File:Falls_Bridge_2024.jpg"
P2 = ("https://commons.wikimedia.org/wiki/File:GENERAL_VIEW_-_Falls_Bridge,_Spanning_Schuylkill_River,_connecting_East_and_West_River_Drives,"
      "_Philadelphia,_Philadelphia_County,_PA_HAER_PA,_51-PHILA,_701-13_(CT).tif")
P3 = "https://commons.wikimedia.org/wiki/File:Phila_Falls_Bridge01.png"
P4 = "https://commons.wikimedia.org/wiki/File:Phila_Falls_Bridge04.png"

prof = {p["osm_way"]: p for p in m["profiles"]}
osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way"}
OUTLINE, ROAD = 658583390, 62201377
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]

# --- Deck centerline: the roadway way, flipped to run from the west bank ---
ne, sw = prof[ROAD]["ends"]  # the way runs northeast -> southwest
from pixelphilly.projection import load_config, local_frame  # noqa: E402

frame = local_frame(load_config(m["area"]))
a, b = np.array(frame.to_local(*sw)), np.array(frame.to_local(*ne))
L = float(np.linalg.norm(b - a))

# --- The pool beside the bridge (the scene datum) ---
# Open water returns almost nothing in the LiDAR, so the pool level is read
# from the lowest returns there are: the median of the DSM cells below 4 m
# NAVD88 within 90 m of the deck (the water's edge and scattered water returns).
from pixelphilly.bridges import npz_window  # noqa: E402

lo, hi = np.minimum(a, b) - 90, np.maximum(a, b) + 90
dsm = npz_window(REPO / "data" / "processed" / "upper_north_lidar_lidar_grid.npz", "dsm", (*lo, *hi), 0.5)["dsm"]
cells = dsm[np.isfinite(dsm)]
pool = float(np.median(cells[cells < 4.0]))

# --- Span layout (HAER, s in m from the west-bank end of the roadway way) ---
# Three 180 ft spans center to center of end bearings with 7 ft between the
# bearings on each pier: 3 x 180 + 2 x 7 = 554 ft of bearing-to-bearing
# layout, centered on the roadway way (the 556 ft 4 in overall adds the end
# posts' width).
lay = 3 * ft(180) + 2 * ft(7)
s_start = (L - lay) / 2
spans = []
s = s_start
for k in range(3):
    spans.append([r(s, 2), r(s + ft(180), 2)])
    s += ft(180) + ft(7)
piers = [r((spans[0][1] + spans[1][0]) / 2, 2), r((spans[1][1] + spans[2][0]) / 2, 2)]
WEST_Z, EAST_Z = 14.5, 12.4
thick = ft(5, 0.5) + 0.25  # floor beams under the roadway plus the deck slab

d = {
 "slug": slug, "name": "Falls Bridge", "wikidata": "Q5432461", "kit": "bridge_spans",
 "about": ("Calumet Street (East Falls) to the west bank of the Schuylkill (George S. Webster, chief engineer; "
           "Edge Moor Iron Co. steel; 1894-95): three pin-connected Petit through-truss spans of 180 ft on two "
           "granite piers, the trusses 30 ft deep with straight, parallel chords and 43 ft apart, carrying a 26 ft "
           "roadway and two 7 ft sidewalks on a 1.5% grade, the west end higher. It was designed for a second "
           "deck that was never built; the upper floor beams sit on the top chords anyway. Painted Starlight "
           "Blue, a very pale gray-green. The camera looks nearly along it, at the southwest portal."),
 "footprint": {"polygon": ring, "source": OSMW.format(OUTLINE),
               "note": f"OSM way {OUTLINE} (man_made=bridge, bridge:structure=truss, ODbL): the bridge outline.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE, ROAD, 658583394]}},
 "dims": {
  "span_count": src(3, "spans", HAER, HAER_N + ", p. 5: 'It consists of three through truss spans, each 180'-0\"-long'."),
  "span_m": feet(180, 0, HAER, "p. 5, center to center of end bearings. Wikipedia's 191.9 ft longest span (" + WIKI + ") is likely out to out."),
  "pier_gap_m": feet(7, 0, HAER, "p. 5: '7'-0\" gaps between bearings on the piers'."),
  "overall_length_m": feet(556, 4, HAER, "p. 5: 'the structure's overall length is 556'-4\"'. Other figures: 540 ft (HAER 1986 form), 554 ft 3 in (2025 open-house board, " + ARTC + "), 564 and 566 ft (city documents), likely including the abutment backwalls."),
  "truss_depth_m": feet(30, 0, HAER, "p. 5: 'With 30'-0\" between the centers of upper and lower chords'. The LiDAR's top grid stands about 9.3 m over the roadway, the upper floor beams riding on the top chord (research notes)."),
  "truss_spacing_m": feet(43, 0, HAER, "p. 5: 'The trusses are spaced 43'-0\" on center transversely.'"),
  "panel_m": feet(11, 3, HAER, "p. 5: eight 22 ft 6 in panels per span, 'each ... divided in half', 16 half-panels of 11 ft 3 in."),
  "deck_width_m": feet(40, 0, HAER, "p. 6: 'a 26'-0\"-wide roadway, with 7'-0\" sidewalks on either side, for a total width of 40'-0\"'. The 2025 survey gives 39 ft 9 in edge to edge (" + ARTC + "). The sidewalks run inside the trusses."),
  "floor_beam_depth_m": feet(5, 0.5, HAER, "p. 6: 'Transverse floor beams are 5'-0-1/2\" deep under the roadway'."),
  "grade_pct": src(1.5, "%", HAER, "p. 5: 'The trusses are installed on a 1.5 percent grade, so the west end of each span is approximately 2'-8\" higher than the east.'"),
  "roadway_west_navd88_m": est(WEST_Z, "m NAVD88", "The roadway at the west-bank end: the 10th percentile of the upper_north_lidar DSM within 6 m of the axis, which sees through the top grid, plus the approach ground (14.4-14.7 m), research notes. The 2.1 m drop over about 140 m to the east end is HAER's 1.5% grade."),
  "roadway_east_navd88_m": est(EAST_Z, "m NAVD88", "The roadway at the Kelly Drive end, measured as roadway_west_navd88_m (approach ground 11.7-12.0 m), research notes."),
  "pool_navd88_m": lidar(pool, "m NAVD88", slug, "the Fairmount Dam pool beside the bridge on the 2022 flight: median of the upper_north_lidar DSM cells below 4 m within 90 m of the deck (open water returns almost nothing; these are the water's edge and scattered water returns). The research notes read 3.3-3.5 m"),
 },
 "colors": {
  **road_colors(),
  "steel": {"rgb": [196, 210, 202], "estimate": True, "method": "none",
            "reason": "Starlight Blue, Pantone 12-4609, a very pale gray-green: 'repaint it the same color as the existing bridge - Starlight Blue' (" + FAQ + "). No source gives an RGB and the photos mix light and rust; our pick for the named color."},
  "granite": {"rgb": [112, 104, 96], "estimate": True, "method": "none",
              "reason": "Rough-pointed Port Deposit granite piers (HAER p. 5), dark brown-gray in the 1972, 2010 and 2024 photos. Our pick; no photo on file to sample."},
 },
 "kit_params": {
  "path": src([[r(sw[0], 7), r(sw[1], 7)], [r(ne[0], 7), r(ne[1], 7)]], "lon, lat (southwest, northeast)", OSMW.format(ROAD),
              f"The roadway way's two ends (ODbL), from the west-bank end to the Kelly Drive end; {L:.1f} m long. s = 0 at the west-bank end."),
  "datum_navd88_m": "pool_navd88_m",
  "ground_knots": lidar(path_ground_knots([prof[ROAD]["path"]["bins"]], L, ends=(WEST_Z, EAST_Z), water=pool), "[s m along path, ground m NAVD88]", slug,
                        "median classified ground per 10 m bin along the roadway way (profiles[].path ground_m), s flipped to run from the west bank; bins over the river (no ground) take the pool, so bank ground isn't carried across the water. Both portals meet their roads at grade (the 2024 photo shows the signalized Kelly Drive portal; HAER PA-35-14 the west portal at road level), so the ground at each end is the deck top there"),
  "deck": {
   "s0_m": est(0.0, "m along path", "The west-bank end of the roadway way."),
   "s1_m": est(r(L, 1), "m along path", "The Kelly Drive end of the roadway way."),
   "width_m": "deck_width_m",
   "thickness_m": est(r(thick, 2), "m", "5 ft 0.5 in floor beams under the roadway (HAER p. 6) plus about 0.25 m of deck slab (assumed)."),
   "step_m": est(10.0, "m", "Deck boxes about 10 m long, so the 1.5% grade steps gently."),
   "color": "steel",
   "top_color": "asphalt",
   "lanes": road_lanes(src(2, "lanes", HAER, "Two lanes on the 26 ft roadway (HAER p. 6; the 2025 survey: 'two 13 ft lanes')."),
                       src(r(ft(26)), "m", HAER, "'a 26'-0\"-wide roadway' (HAER p. 6).")),
   "knots": est([[0.0, WEST_Z], [r(L, 1), EAST_Z]], "[s m along path, deck top m NAVD88]", "A straight grade between the two roadway readings (roadway_west_navd88_m, roadway_east_navd88_m), HAER's 1.5%."),
  },
  "piers": [{"s_m": est(piers, "m along path", "Midway between the bearings of adjacent spans, HAER's layout centered on the roadway way."),
             "along_m": est(6.2, "m", "Not published. At least the 5.18 m bridge-seat blocks (HAER p. 5); about 5.5-7 m scaled from the photos (research notes)."),
             "across_m": est(16.0, "m", "Not published. Wider than the 13.1 m truss spacing; about 15-17 m scaled from the photos (research notes). The rounded ends are drawn square."),
             "color": "granite"}],
  "spans": [{"type": "truss",
             "s0_m": est(sp[0], "m along path", "End bearing: HAER's three 180 ft spans with 7 ft gaps, centered on the roadway way."),
             "s1_m": est(sp[1], "m along path", "End bearing, as s0_m."),
             "panels": src(16, "panels", HAER, "Eight 22 ft 6 in main panels each split in half (p. 5): drawn as 16 Pratt panels with verticals, which gives the Petit truss's subdivided look at this scale; the half-diagonals aren't drawn separately."),
             "pattern": "pratt",
             "offset_m": src(r(ft(21, 6)), "m from the centerline", HAER, "Half the 43 ft truss spacing (p. 5)."),
             "top_knots": src([[sp[0], r(ft(30))], [sp[1], r(ft(30))]], "m above the deck top", HAER,
                              "Straight top chord 30 ft over the lower chord (p. 5); the lower chord is drawn at the roadway."),
             "bottom_knots": est([[sp[0], 0.0], [sp[1], 0.0]], "m above the deck top", "Lower chord at roadway level; the pins sit about there in the photos."),
             "color": "steel",
             "chord_r_m": est(0.4, "m", "Chord tube radius; the built-up chords read about 0.8 m deep in the 2010 photos."),
             "web_r_m": est(0.22, "m", "Web tube radius; modeling resolution."),
             "top_struts": True}
            for sp in spans],
 },
 "credits": [ODBL, LIDAR_CREDIT + ", upper_north_lidar grid",
             "Dimensions: Historic American Engineering Record PA-35, Library of Congress, public domain (" + HAER + ")",
             "Reference photo: Ii2nmd, Feb. 18, 2024, CC0, " + P1],
 "review": {
  "photo_picks": [{"rank": 1, "url": P1, "license": "CC0", "author": "Ii2nmd", "date": "Feb. 18, 2024",
                   "shows": "a portal and one full side with today's pale paint, the upper floor-beam teeth and the railing"},
                  {"rank": 2, "url": P2, "license": "Public domain", "author": "Jack Boucher (HAER PA-35-13 CT)", "date": "1972",
                   "shows": "color oblique from the bank: both piers, a full span, the teeth on top"},
                  {"rank": 3, "url": P3, "license": "Public domain", "author": "Davidt8", "date": "July 8, 2010",
                   "shows": "close oblique along one side: the Petit diagonals, pins, rounded-end piers"},
                  {"rank": 4, "url": P4, "license": "Public domain", "author": "Davidt8", "date": "July 8, 2010",
                   "shows": "near side elevation of the whole bridge; proportions"}],
  "open_questions": [
   "Overall length conflicts (540, 554 ft 3 in, 556 ft 4 in, 564, 566 ft); HAER's spans used.",
   "Truss name: Petit (HAER 2001), Baltimore (Petit) (Historical Commission), Pratt (HAER 1986, Wikipedia). Drawn as a 16-panel Pratt with verticals.",
   "Pier sizes are photo-scaled estimates; the rounded ends are drawn square.",
   "Not modeled: the row of upper-deck floor beams on the top chords, the lattice sway bracing and portal frames (top struts at every main panel point stand in), the railing.",
   "The deck sits on the pool datum (bridge_spans has no blend to the local ground on land), so at the abutments it stands about 9-11 m over the flat scene ground.",
  ]},
}
write(d)
