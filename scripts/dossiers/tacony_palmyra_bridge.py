"""Builds config/landmarks/tacony_palmyra_bridge.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/tacony_palmyra_bridge.py
"""
import json
from statistics import median
from dossier_lib import *

slug = "tacony_palmyra_bridge"
m = measure(slug)
BCBC = "https://www.bcbridges.org/tacony-palmyra-bridge/"
NJ = "https://www.nj.gov/transportation/works/environment/pdf/Historic_BR_Burlington.pdf"
NJ_N = "NJDOT Historic Bridge Data, Burlington County (2002), PDF p. 78, structure 3000001"
WIKI = "https://en.wikipedia.org/wiki/Tacony%E2%80%93Palmyra_Bridge"
BLOG = "https://industrialscenery.blogspot.com/2022/11/19291997-tacony-palmyra-bridge-over.html"
GRIB = "https://gribblenation.org/2020/02/tacony-palmyra-bridge.html"
INQ = "https://www.inquirer.com/philly/blogs/TODAY-IN-PHILADELPHIA-HISTORY/Tacony-Palmyra-Bridge-opens.html"
PLAQ = "https://www.poles.org/DB/M_names/Modjeski_R/Tac_Palmyra_plaque.html"
prof = {p["osm_way"]: p for p in m["profiles"]}
arch = prof[43032037]
outl = prof[575990019]
deck_bins = [b["median_m"] for b in arch["bins"] if b["median_m"] is not None and b["median_m"] < 25.0]
deck = median(deck_bins)
crown_bin = max(arch["bins"], key=lambda b: b["max_m"] or -1)
crown = crown_bin["max_m"]
water_bins = [b["median_m"] for b in prof[490446589]["bins"] if b["median_m"] is not None and b["median_m"] < 1.0]
water = median(water_bins)
osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"] if e["type"] == "way"}
ring = [[q["lon"], q["lat"]] for q in osm[575990019]["geometry"]]

import numpy as np
ax = np.array(outl["ends"], float)
k = np.cos(np.radians(40.0))
to_m = lambda p: np.array([(p[0] - ax[0][0]) * 111320.0 * k, (p[1] - ax[0][1]) * 110574.0])
U = to_m(ax[1]) / np.linalg.norm(to_m(ax[1]))
s_arch = sorted(float(np.dot(to_m(p), U)) for p in arch["ends"])
span = ft(232)
bas = ft(247, 6)
piers = sorted(set([round(x, 1) for x in [s_arch[0], s_arch[1]] + [s_arch[0] - j * span for j in (1, 2, 3)] + [s_arch[1] + bas]]))
d = {
 "slug": slug, "name": "Tacony-Palmyra Bridge", "wikidata": "Q7674055", "kit": "arch_bascule",
 "about": ("Route 73 across the Delaware between Tacony and Palmyra, N.J. (Ralph Modjeski, with Paul Cret; opened "
           "Aug. 14, 1929): eight spans, 3,659 ft in all, on stone piers. A through-tied steel arch at mid-river, a "
           "double-leaf Scherzer rolling-lift bascule over the 240 ft navigation channel, three continuous "
           "half-through truss spans and deck-girder approaches. Owned by the Burlington County Bridge Commission. "
           "The v18 render showed the lift span as if broken; this dossier fixes the arch from OSM and the 2022 LiDAR "
           "and the spans from the commission and NJDOT. The LiDAR (lower_northeast grid) caught the bascule closed. "
           "The New Jersey end lies outside the City's LiDAR."),
 "footprint": {"polygon": ring, "source": OSMW.format(575990019),
               "note": "OSM way 575990019 (man_made=bridge outline, ODbL): the bridge over the river and the Pennsylvania shore; the New Jersey approach continues past it.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [575990019, 43032037, 265732671, 265732672]}},
 "dims": {
  "total_length_m": feet(3659, 0, BCBC, "'Total length from abutment to abutment is 3,659 feet'; NJDOT agrees."),
  "deck_width_m": feet(38, 0, BCBC, "Three lanes (four until 1977 per BCBC; Wikipedia says 1997)."),
  "span_count": src(8, "spans", NJ, NJ_N + ": 'The eight-span bridge, built in 1928-1929'."),
  "arch_span_m": feet(558, 0, WIKI, "Wikipedia infobox, uncited. PhillyRoads (quoted on " + BLOG + ") gives 523 ft. The OSM arch way 43032037 is 167.9 m (551 ft) long and the LiDAR shows rib returns along all of it, closer to 558 ft. Check against a primary source."),
  "arch_rise_m": lidar(crown - deck, "m above the deck", slug, f"arch crown ({crown} m NAVD88, highest LiDAR cell within 6 m of OSM arch way 43032037, at {crown_bin['s_m']} m of its {arch['length_m']} m) minus the median deck level along it ({deck:.2f} m NAVD88)"),
  "arch_crown_navd88_m": lidar(crown, "m NAVD88", slug, "highest cell within 6 m of the OSM arch way"),
  "deck_at_arch_navd88_m": lidar(deck, "m NAVD88", slug, "median of the 10 m bins' median surface along the OSM arch way, bins above 25 m (arch members) excluded"),
  "water_navd88_m": lidar(water, "m NAVD88", slug, "median water surface beside the bridge on March 29, 2022 (tide at flight time, not a datum)"),
  "clearance_m": feet(61, 0, BCBC, "Under the arch at the center, at high tide. The Inquirer gives 64 ft (" + INQ + "). LiDAR check: deck surface minus water is about 22.3 m (73 ft) at flight-time tide; the 61 ft is to the steel underside at high tide."),
  "bascule_clearance_m": feet(54, 0, BCBC, "Approximate minimum under the closed bascule at high tide."),
  "bascule_span_m": feet(247, 6, BLOG, "PhillyRoads via the Industrial Scenery blog; Gribblenation gives 260 ft (" + GRIB + "). NJDOT: a double-leaf Scherzer rolling lift giving 'a 240-foot clear channel for navigation' (" + NJ + ")."),
  "channel_clear_m": feet(240, 0, NJ, NJ_N + "."),
  "truss_span_m": feet(232, 0, BLOG, "Each of the three continuous half-through truss spans, PhillyRoads via the blog."),
  "truss_count": src(3, "spans", BCBC, "'Three-span continuous half through-truss spans'."),
 },
 "colors": {
  "steel": {"rgb": [112, 120, 118], "estimate": True, "method": "none",
            "reason": "No source read gives the paint color (repainted Dec. 2018-Dec. 2019, E.C. Limited) and neither manifest photo shows this bridge (they show Pennsauken Creek and the Betsy Ross/Delair bridges). A neutral steel gray until a correct reference photo is picked."},
  "stone_piers": {"rgb": [150, 145, 135], "estimate": True, "method": "none", "reason": "NJDOT says stone piers and abutments; tone is our pick pending a photo."},
 },
 "kit_params": {
  "arch": {"osm_way": "way/43032037", "ends": src(arch["ends"], "lon, lat", OSMW.format(43032037), "Ends of the OSM arch way (bridge:structure=arch)."),
           "span_m": "arch_span_m", "rise_m": "arch_rise_m", "deck_navd88_m": "deck_at_arch_navd88_m", "type": "through-tied steel arch, ribs on both sides of the deck",
           "profile": src(arch["bins"], "m NAVD88 per 10 m bin (median and max within 6 m)", PASDA,
                          f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, profiles, way 43032037).")},
  "deck_profile": src(outl["bins"], "m NAVD88 per 10 m bin along the OSM bridge outline's long axis", PASDA,
                      f"Measured (same output, way 575990019): the deck rises from about 16 m at the Pennsylvania end of the outline to about 23 m at the arch and falls to about 13 m."),
  "bascule": {"type": "double-leaf Scherzer rolling lift", "span_m": "bascule_span_m", "state": "closed (down) in the model, as in the LiDAR",
              "position": "not settled: read the leaves and their counterweights off the 2024 aerial in Phase 1"},
  "trusses": {"count": "truss_count", "span_m": "truss_span_m", "type": "continuous half-through (pony) truss"},
  "approaches": "deck-girder viaducts on piers (reuse src/pixelphilly/bridges.py deck and pier code)",
  "deck_axis": src(outl["ends"], "lon, lat", OSMW.format(575990019), "The two farthest-apart nodes of the OSM bridge outline: the axis the deck profile is measured along (s = 0 at the first, the Pennsylvania end)."),
  "deck_thickness_m": est(2.5, "m", "Deck slab plus floor beams; not published. About the 54 ft bascule clearance subtracted from the LiDAR deck surface at high tide, rounded down."),
  "arch_s_m": src([round(x, 1) for x in s_arch], "m along deck_axis", OSMW.format(43032037), "The OSM arch way's ends projected onto the deck axis."),
  "truss_s_m": est([round(s_arch[0] - j * span, 1) for j in (3, 2, 1, 0)], "m along deck_axis",
                   "The three 232 ft truss spans are placed on the Pennsylvania side of the arch, end to end from its pier: the Aug. 2022 color reference shows truss spans between the Pennsylvania shore and the arch. Their exact positions aren't published."),
  "bascule_s_m": est([round(s_arch[1], 1), round(s_arch[1] + bas, 1)], "m along deck_axis",
                     "The 247.5 ft bascule is placed next to the arch on the New Jersey side, where the reference photo shows tall stone piers; not confirmed. Closed, it is drawn as deck."),
  "pier_s_m": est(piers, "m along deck_axis", "Piers at the arch ends, the truss-span ends and the bascule's far end, from the span placements above. The approach piers beyond aren't placed."),
  "pier_size_m": est([6.0, 15.0], "m (along, across the deck)", "Not published; about the deck width (38 ft) plus 3.5 m, and 6 m along the deck, sized to the stone piers in the reference photo."),
  "rib_radius_m": est(0.9, "m", "Arch rib half-depth for the tube; not published. About 1.8 m deep, as the ribs read in the reference photo."),
  "hanger_spacing_m": est(8.0, "m", "Not published; about the panel spacing visible in the reference photo."),
  "strut_clearance_m": est(7.0, "m above the deck", "Lateral bracing between the ribs only where they are this high over the deck, leaving road clearance (14.5 ft overhead clearance, Wikipedia infobox)."),
  "truss_above_m": est(3.0, "m above the deck", "Half-through truss: the top chord stands about this far above the deck in the reference photo; not published."),
  "paint": {
   "note": "The arch rib as a truss (upper and lower chords with a zigzag web), from the 1930 photo (Nov. 27).",
   "rib_crown_depth_m": est(6.5, "m", "Upper to lower chord at the crown in the 1930 photo (https://commons.wikimedia.org/wiki/File:Tacony-Palmyra_Bridge_-_DPLA_-_c7122f1c83915090bb07f837af53c41f.jpg): about 55 px against the 36 m deck-to-crown rise (285 px), about 0.126 m/px."),
   "rib_spring_inset_m": est(34.0, "m", "The lower chord springs from the piers this far inside the upper chord's ends: about 120 px at about 0.28 m/px along the span (the 170 m span is about 605 px) in the same photo; the rib deepens toward its ends."),
   "pier_arches": "The tall piers' arched openings are on the faces across the deck, nearly edge-on to the map camera (bearing 54), so they aren't painted.",
  },
  "truss_below_m": est(4.0, "m below the deck", "The bottom chord hangs about this far below the deck in the reference photo; not published."),
 },
 "credits": [ODBL, "LiDAR: City of Philadelphia 2022 classified LiDAR via PASDA (https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154), lower_northeast grid",
             "Designer: Ralph Modjeski (Modjeski & Masters), consulting architect Paul P. Cret (" + PLAQ + ")"],
 "review": {"open_questions": ["Arch span: 558 ft (Wikipedia, uncited) vs. 523 ft (PhillyRoads); OSM and the LiDAR favor about 551-558 ft.",
                               "Bascule length (247.5 vs. 260 ft) and position along the bridge.",
                               "No reference photo of this bridge in the manifest; pick one (CC0/PD/CC BY) for colors.",
                               "HAER: no record found, but the LoC search blocked automated queries; check by hand."]},
}
write(d)

from pixelphilly.landmark_dossier import photo_rgb  # noqa: E402
F = 'data/landmarks/refs/tacony_palmyra_bridge/4_wikimedia_commons.jpg'
U8 = "https://commons.wikimedia.org/wiki/File:Tacony-Palmyra_Bridge_from_Philadelphia_(1),_Aug_2022.jpg"
EXC = (" Photo: Mr. Matté, Aug. 2022, CC BY-SA 4.0, used under a one-time exception Stephen approved Nov. 26, 2026, as a color reference only "
       "(no license-OK color photo of this bridge exists); the image is not shown, redistributed or fed to the drawing model.")
def pc(box, what, dd=0.25):
    return {"rgb": photo_rgb(REPO / F, box, dd), "source": U8, "method": "photo", "photo": {"file": F, "box": list(box), "drop_dark": dd},
            "note": f"{what}: median of the box (pixels x0, y0, x1, y1), darkest {int(dd * 100)}% dropped." + EXC}
d['colors'] = {"steel": pc((330, 247, 375, 262), "Sunlit gusset plate on the Pennsylvania-side truss: the pale green paint after the 2018-19 repaint"),
               "steel_shade": pc((380, 453, 447, 507), "Steel bracket under the deck, in shade"),
               "stone_piers": pc((620, 560, 670, 680), "Sunlit stone pier face (NJDOT: stone piers and abutments)")}
d['credits'] += ["Reference photo (shape): Philip B. Wallace, 1930, public domain, via DPLA and Wikimedia Commons, https://commons.wikimedia.org/wiki/File:Tacony-Palmyra_Bridge_-_DPLA_-_c7122f1c83915090bb07f837af53c41f.jpg",
                 "Reference photo (colors only): Mr. Matté, CC BY-SA 4.0, " + U8 + " (one-time license exception, Nov. 26, 2026)"]
d['review']['open_questions'] = [q for q in d['review']['open_questions'] if not q.startswith("No reference photo")]
write(d)
