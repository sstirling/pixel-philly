"""Builds config/landmarks/girard_point_bridge.json (see dossier_lib.py for how and why).

The Girard Point Bridge (I-95 over the Schuylkill near its mouth, 1973) for
the bridge_spans kit: the double-deck cantilever truss unit over the river,
from the published main span (Wikipedia, Monash, PennDOT) and the 2022
LiDAR profile along the upper deck's OSM way (the polyline profile: the way
curves). Research notes: research_batch5_betsyross_girardpoint.md (session
notes, Nov. 28, 2026).

Usage: uv run python scripts/dossiers/girard_point_bridge.py
"""
import json
import math

import numpy as np

from dossier_lib import *

slug = "girard_point_bridge"
m = measure(slug)
WIKI = "https://en.wikipedia.org/wiki/Girard_Point_Bridge"
PENNDOT = "https://www.pa.gov/en/agencies/penndot/projects-near-you/district-6-projects/girard-point-bridge-improvement-project.html"
MONASH = "https://bridges.eng.monash.edu/?p=1311"
BT = "https://bridgestunnels.com/location/girard-point-bridge/"
STRUCT = "https://structurae.net/en/structures/girard-point-bridge"
NOAA = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8545240/datums.json?units=metric"
P_BLUE = "https://commons.wikimedia.org/wiki/File:The_Girard_Point_Bridge_-_Philadelphia.jpg"
P_PIER = "https://commons.wikimedia.org/wiki/File:Phila_Girard_Point_Bridge04.png"
P_HUMP = "https://commons.wikimedia.org/wiki/File:Phila_Girard_Point_Bridge01.png"
P_REPAINT = "https://commons.wikimedia.org/wiki/File:Phila_Girard_Point_Bridge21.png"
P_PLATT = "https://commons.wikimedia.org/wiki/File:Girard_Point_Bridge_from_Platt_Bridge_-_panoramio.jpg"
UPPER, LOWER, OUTLINE = 145601386, 209696124, 658816823

prof = {p["osm_way"]: p for p in m["profiles"]}
up = prof[UPPER]["path"]
osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way"}
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]

# The upper deck's way in local meters (s from its northeast end, as the
# measure profile runs; this equirectangular frame and the area frame the
# profile used agree to about 0.1%, a meter or two over the unit), then the path: the same line moved 3.05 m to its
# left, halfway to the lower deck's way, which OSM draws 6.1 m to the left
# all along the truss (both decks share one truss; the LiDAR puts the truss
# center about 3.5 m off the upper way)
g = osm[UPPER]["geometry"]
lat0 = g[0]["lat"]
kx, ky = 111320.0 * math.cos(math.radians(lat0)), 110574.0
lon0 = g[0]["lon"]
xy = np.array([((q["lon"] - lon0) * kx, (q["lat"] - lat0) * ky) for q in g])
seg = np.linalg.norm(np.diff(xy, axis=0), axis=1)
cum = np.concatenate([[0.0], np.cumsum(seg)])
OFF = 6.1 / 2


def at(s):
    i = min(int(np.searchsorted(cum, s, side="right")) - 1, len(xy) - 2)
    u = (xy[i + 1] - xy[i]) / seg[i]
    return xy[i] + u * (s - cum[i]), u


def ll(p):
    return [round(lon0 + p[0] / kx, 7), round(lat0 + p[1] / ky, 7)]


# The truss unit: crest at the middle of the 705 ft main span, side spans
# of 107 m (Structurae, unverified) beyond the main piers
bins = [b for b in up["bins"] if b["median_m"] is not None]
# The full-height hump: the longest run of consecutive bins whose maximum
# stands over 6 m above the road (lamp posts and spikes make lone bins)
runs, cur = [], []
for b in bins:
    if b["max_m"] is not None and b["max_m"] < 100.0 and b["max_m"] - b["median_m"] > 6.0:
        cur.append(b)
    else:
        runs.append(cur)
        cur = []
runs.append(cur)
lift = max(runs, key=len)
crest_s = (lift[0]["s_m"] + lift[-1]["s_m"]) / 2  # the middle of the full-height run over the main span
MAIN = ft(705)
SIDE = 107.0
U0 = crest_s - MAIN / 2 - SIDE  # the cantilever unit's end piers, in way s
U1 = crest_s + MAIN / 2 + SIDE

# The deck runs on along the way as approaches (deck trusses and girders),
# which the v18 map draws flat at ground level from the aerial, until it
# meets grade (within 1 m of the ground) or reaches LIMIT_M from the index
# point, whichever comes first: the review spot is about 900 m square
LIMIT_M = 450.0
GRADE_M = 1.0
ix = {e["slug"]: e for e in json.loads((REPO / "config" / "landmarks" / "index.json").read_text())["entries"]}[slug]
IX = np.array(((ix["lon"] - lon0) * kx, (ix["lat"] - lat0) * ky))
med = [(b["s_m"], b["median_m"]) for b in up["bins"] if b["median_m"] is not None]
gnd = [(b["s_m"], b["ground_m"]) for b in up["bins"] if b.get("ground_m") is not None]
deck_at = lambda s: float(np.interp(s, [x[0] for x in med], [x[1] for x in med]))
gnd_at = lambda s: float(np.interp(s, [x[0] for x in gnd], [x[1] for x in gnd]))
stop = {}
for sign, key in ((-1, "a"), (1, "b")):
    s = crest_s
    while True:
        nxt = s + sign
        if not (0.0 <= nxt <= cum[-1]):
            stop[key], why = s, "the way's end"
            break
        if float(np.linalg.norm(at(nxt)[0] - IX)) > LIMIT_M:
            stop[key], why = s, f"{LIMIT_M:.0f} m from the index point"
            break
        if deck_at(nxt) - gnd_at(nxt) <= GRADE_M:
            stop[key], why = s, "grade"
            break
        s = nxt
    stop[key + "_why"] = why
S0, S1 = stop["a"], stop["b"]
nodes = [S0] + [float(c) for c in cum if S0 < c < S1] + [S1]
path = []
for s in nodes:
    p, u = at(s)
    path.append(ll(p + np.array([-u[1], u[0]]) * OFF))
rel = lambda s: round(s - S0, 1)

main_piers = [rel(crest_s - MAIN / 2), rel(crest_s + MAIN / 2)]
end_piers = [rel(U0), rel(U1)]
LEN = rel(S1)
APPROACH = 50.0
appr = [round(x, 1) for x in np.arange(end_piers[0] - APPROACH, 10.0, -APPROACH)] + \
       [round(x, 1) for x in np.arange(end_piers[1] + APPROACH, LEN - 10.0, APPROACH)]

# The footprint: the OSM outline joined with the deck's corridor
from shapely.geometry import LineString, Polygon as _Poly  # noqa: E402
_m = lambda p: ((p[0] - lon0) * kx, (p[1] - lat0) * ky)
corr = LineString([_m(q) for q in path]).buffer(22.5 / 2 + 2.0, cap_style=2, join_style=2)
fp = _Poly([_m(q) for q in ring]).buffer(0).union(corr)
fp = max(getattr(fp, "geoms", [fp]), key=lambda g: g.area)
fp_ring = [ll(q) for q in fp.exterior.coords]
deck_bins = [b for b in bins if S0 - 10 <= b["s_m"] <= S1 + 10]
knots = [[rel(b["s_m"]), b["median_m"]] for b in deck_bins]
crest = max(deck_bins, key=lambda b: b["median_m"])

# Top chord above the upper deck: the LiDAR's maximum minus median, run
# through a 3-bin median to drop lone lamp posts and spikes; zero where it
# stands less than 1 m over the deck (the anchor spans carry the upper deck
# on their top chord)
raw = [(b["max_m"] - b["median_m"]) if b["max_m"] is not None and b["max_m"] < 100.0 else None for b in deck_bins]
top = []
for k, b in enumerate(deck_bins):
    win = [x for x in raw[max(0, k - 1):k + 2] if x is not None]
    h = float(np.median(win)) if win else 0.0
    if not (end_piers[0] <= rel(b["s_m"]) <= end_piers[1]):
        continue
    top.append([rel(b["s_m"]), round(h, 2) if h >= 1.0 else 0.0])
top = [[end_piers[0], 0.0]] + top + [[end_piers[1], 0.0]]
# Ground under the bridge, for the kit's land datum: the median classified
# ground per 10 m bin along the upper deck's way (the path follows it);
# bins over the river have none and fall back to the datum
ground = [[rel(b["s_m"]), b["ground_m"]] for b in up["bins"]
          if b.get("ground_m") is not None and S0 - 10 <= b["s_m"] <= S1 + 10]
DZ = -8.0
bottom = [[end_piers[0], -11.0], [main_piers[0], -18.0], [rel(crest_s), -11.3], [main_piers[1], -18.0], [end_piers[1], -11.0]]


# --- The approaches, carried to grade (Nov. 29) ---
# Past the deck's ends the road stays raised and splits into ramps; each is
# walked along the City street centerlines to where it's back at grade
# (scripts/50_landmark_measure.py --approaches, dossier_lib.approach_decks).
# The decks had stopped about 30-40 m up, beside a photo road that didn't
# meet them
APPROACHES = approach_decks(slug, m, {"s0": {"width_m": 20.0, "lanes": 3, "top_navd88_m": knots[0][1]},
                                      "s1": {"width_m": 20.0, "lanes": 3, "top_navd88_m": knots[-1][1]}},
                            0.972, "concrete")
fp_ring = with_approaches(fp_ring, APPROACHES, _m, ll)  # the approach decks' corridors too

d = {
 "slug": slug, "name": "Girard Point Bridge", "wikidata": "Q14629033", "kit": "bridge_spans",
 "about": ("I-95 across the Schuylkill near its mouth (built 1968-73; PennDOT): a double-deck steel cantilever truss "
           "with a 705 ft main span and one river pier, southbound on the upper deck and northbound inside on the "
           "lower, three lanes each, in 20 structures 5,183 ft long. Over the main span the top chord humps about "
           "8 m above the upper deck; the anchor spans carry the upper deck on their top chord. Painted blue in "
           "2010-11. The model covers the cantilever unit and the decks out to 450 m from the index point each way; "
           "the approaches' trusses and the rest of the approaches stay as the v18 map draws them. The map camera looks almost straight along the bridge from its southwest end."),
 "footprint": {"polygon": fp_ring, "source": OSMW.format(OUTLINE),
               "note": f"With the approach decks' corridors (each path buffered by half its width plus 2 m, dossier_lib.with_approaches). OSM way {OUTLINE} (man_made=bridge outline, ODbL), the bridge and its approaches, joined with the modeled deck's corridor "
                       "(the path buffered by half the 22.5 m truss width plus 2 m).",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE, UPPER, LOWER]}},
 "dims": {
  "main_span_m": feet(705, 0, WIKI, "Wikipedia; bridgestunnels.com gives 700 ft (" + BT + ") and Monash 213 m (" + MONASH + "). "
                                    "The LiDAR's top-chord hump runs about 210-220 m."),
  "side_span_m": est(SIDE, "m", "107 m each, from a search-result summary of Structurae (" + STRUCT + "), which returned 403 when fetched: unverified."),
  "total_length_m": feet(5183, 0, PENNDOT, "'nearly a mile long (5,183 feet)', the main bridge and 19 approach structures. Wikipedia conflicts with itself (9,090 and 9,324 ft)."),
  "upper_deck_width_m": lidar(20.0, "m", slug, "curb to curb on the approaches, 0.5 m cross-sections on OSM way 145601386 (research notes); "
                                              "bridgestunnels.com's unsourced '96 feet' doesn't match"),
  "deck_crest_navd88_m": lidar(crest["median_m"], "m NAVD88", slug,
                               f"highest median upper-deck surface within 6 m of OSM way {UPPER} (polyline profile), at s {crest['s_m']} m"),
  "truss_top_navd88_m": lidar(round(crest["median_m"] + 8.0, 2), "m NAVD88", slug, "LiDAR p95 over the middle of the main span (61.2-61.3 m), about 8 m above the upper deck"),
  "clearance_m": est(41.0, "m", "Maximum navigation clearance 41 m from a search-result summary of Structurae (" + STRUCT + "), unverified (403)."),
  "lanes": src(6, "lanes", WIKI, "'6 lanes (3 upper, 3 lower)'."),
 },
 "colors": {
  **road_colors(),
  "steel": photo_color(slug, "4_wikimedia_commons.jpg", (100, 200, 330, 280), P_BLUE,
                       "Sunlit floor beam at the upper deck's underside, 2015: the blue paint of the 2010-11 repaint (Davidt8's Sept. 2010 photo, " + P_REPAINT + ", shows it going on)"),
  "steel_shade": photo_color(slug, "4_wikimedia_commons.jpg", (100, 60, 420, 160), P_BLUE,
                             "The upper floor's girders in shade, same photo"),
  "concrete": photo_color(slug, "3_wikimedia_commons.jpg", (550, 620, 600, 900), P_PIER,
                          "Weathered concrete of a portal-frame pier column, 2010 (Monash: 'Pier: Reinforced Concrete')"),
 },
 "kit_params": {
  "path": src(path, "lon, lat", OSMW.format(UPPER),
              f"OSM way {UPPER}'s nodes (the upper deck, layer 3), from {stop['a_why']} on the northeast to {stop['b_why']} on the southwest, moved 3.05 m to the left: halfway to the lower deck's way "
              f"{LOWER}, which OSM draws 6.1 m to the left all along the truss. s is meters along it from the northeast end."),
  "datum_navd88_m": src(0.972, "m NAVD88", NOAA,
                        "Mean high water, NOAA station 8545240 Philadelphia, epoch 1983-2001: MHW 3.082 m minus NAVD88 2.110 m above station datum, as config/bridge_structures.json."),
  "ground_knots": lidar(ground, "[s m along path, ground m NAVD88]", slug,
                        f"median classified ground per 10 m bin within 6 m of OSM way {UPPER} (polyline profile, 'ground_m'); bins over the river "
                        "(no ground returns) left out, so the datum holds there"),
  "deck": {
   "s0_m": est(0.0, "m along path", f"The path's northeast end ({stop['a_why']}); the approach still stands about {deck_at(S0) - gnd_at(S0):.0f} m above the ground there."),
   "s1_m": est(LEN, "m along path", f"The path's southwest end ({stop['b_why']}); about {deck_at(S1) - gnd_at(S1):.0f} m above the ground there."),
   "width_m": "upper_deck_width_m",
   "thickness_m": est(2.0, "m", "Upper deck slab and stringers, not published; the floor beams sit on the top chord in the anchor spans."),
   "step_m": est(10.0, "m", "One deck box per 10 m profile bin, the LiDAR's resolution along the bridge."),
   "color": "steel_shade",
   "top_color": "asphalt",
   "smooth_top": True,
   "lanes": road_lanes(src(3, "lanes", WIKI, "The upper deck's three: '6 lanes (3 upper, 3 lower)'."),
                       est(r(3 * 3.6 + 2 * 1.2, 2), "m", "Three 3.6 m lanes (pixelphilly.bridges.LANE_M, v18's lane width) plus 1.2 m shoulders; no roadway width is published.")),
   "knots": lidar(knots, "[s m along path, upper road surface m NAVD88]", slug,
                  f"median surface per 10 m bin within 6 m of OSM way {UPPER}, along the way itself (polyline profile; its chord crosses the river)"),
   "levels": [{"dz_m": est(DZ, "m below the upper road",
                           "The lower (northbound) road, not published and invisible to the LiDAR: about 16 ft (4.9 m) of traffic clearance under the upper floor "
                           "system (about 3 m deep), inside the 11.3 m from the upper road to the lowest steel at midspan (41 m clearance plus MHW)."),
               "color": "steel_shade"}],
  },
  "approaches": APPROACHES,
  "piers": [
   {"s_m": est(main_piers + end_piers, "m along path",
               "The two main piers (one in the river, PennDOT) 705 ft apart, centered on the middle of the LiDAR's top-chord hump, and the end piers 107 m "
               "beyond (Structurae, unverified)."),
    "along_m": est(5.0, "m", "Portal-frame columns about 5 m thick along the bridge in Davidt8's 2010 close oblique (" + P_PIER + ")."),
    "across_m": est(24.0, "m", "The 22.5 m out-to-out truss width (LiDAR) plus the columns; drawn as one solid pier (the kit has no portal opening)."),
    "color": "concrete"},
   {"s_m": est(appr, "m along path",
               f"Approach piers every {APPROACH:.0f} m out from the end piers: about 4.5 of the estimated 10.7 m truss panels between portal piers in "
               "Davidt8's 2010 close oblique (" + P_PIER + "). Not published."),
    "along_m": est(4.0, "m", "Approach portal columns, slightly thinner than the main piers' in the same photo."),
    "across_m": est(24.0, "m", "As the main piers: the truss width plus the columns; one solid pier (no portal opening in the kit)."),
    "color": "concrete"},
  ],
  "spans": [
   {"type": "truss",
    "s0_m": est(end_piers[0], "m along path", "The northeast end pier of the cantilever unit (side span 107 m, unverified)."),
    "s1_m": est(end_piers[1], "m along path", "The southwest end pier."),
    "pattern": "warren_v",
    "panels": est(int(round((end_piers[1] - end_piers[0]) / 10.7)), "panels",
                  "Panels about 10.7 m (main span / 20), about the anchor spans' depth: the Warren-with-verticals panels read nearly square in the 2010 photos; not published."),
    "top_knots": lidar(top, "[s m along path, top chord m above the upper road]", slug,
                       "maximum minus median per 10 m bin (3-bin running median), zero where under 1 m: the hump over the main span, about 8 m at the crest, "
                       "tapering about 50 m past the main piers"),
    "bottom_knots": est(bottom, "[s m along path, bottom chord m above the upper road]",
                        "11.3 m under the upper road at midspan (41 m clearance, unverified, plus MHW, under the LiDAR crest); 11 m in the anchor spans (the lower "
                        "deck at 8 m plus its floor); about 18 m at the main piers, where the 2010 photos (" + P_HUMP + ") show the bottom chord dipping in deep "
                        "sections, about 1.6 times the anchor spans' depth. Low confidence."),
    "offset_m": lidar(9.75, "m from the centerline", slug, "half the 19.5 m between the top chords' centerlines at the main span (cross-section, research notes)"),
    "chord_r_m": est(0.5, "m", "Chord half-depth for the tube: about 1 m deep in the 2010 close oblique."),
    "web_r_m": est(0.3, "m", "Diagonals and verticals about 0.6 m across in the same photo."),
    "top_struts": True,
    "color": "steel"},
  ],
 },
 "credits": [ODBL, LIDAR_CREDIT + ", south_lidar grid",
             "Reference photo (color): jaymarable, 'The Girard Point Bridge - Philadelphia', 2015, CC BY 2.0, " + P_BLUE,
             "Reference photos (shape): Davidt8, 2010, public domain, " + P_PIER + " and " + P_HUMP + "; michaelwm25, 2006, CC BY 3.0, " + P_PLATT],
 "review": {"open_questions": [
   "The approaches past the deck's ends follow the City street centerlines at their LiDAR heights to grade; their widths, lanes and piers are estimates (dossier_lib.approach_decks).",
   "I-95's mainline is still raised where the approach walks stop at their 2 km cap (its viaduct runs on for miles); how the map's flat I-95 meets it is a Phase 4 question.",
  "Side spans (107 m), navigation clearance (41 m) and the 'half-through' label come only from Structurae, which returned 403: unverified.",
  "Lower-deck height and the bottom chord's depth at the main piers are estimates; no drawings or published sections were found.",
  "Width: the LiDAR's 20 m upper deck vs. bridgestunnels.com's unsourced 96 ft.",
  "No free-licensed exterior photo after the 2010-11 blue repaint; the shape photos show the old green.",
  "HAER: none found (loc.gov blocked automated searches); check in a browser.",
  "The camera looks almost straight along the bridge, so its side elevation barely shows.",
  "The deck stops 450 m from the index point each way, still well above grade. The approaches' own deck trusses aren't modeled (deck, lower deck and piers only); approach pier spacing (50 m) is a photo estimate.",
 ]},
}
write(d)
