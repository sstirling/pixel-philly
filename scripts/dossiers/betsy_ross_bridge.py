"""Builds config/landmarks/betsy_ross_bridge.json (see dossier_lib.py for how and why).

The Betsy Ross Bridge (Route 90 over the Delaware, 1976) for the bridge_spans
kit: the continuous through truss over the river and its deck, from the
published spans and clearances (Waymarking's unattributed fact list, the DRPA)
and the 2022 LiDAR profile along the OSM bridge outline. Research notes:
research_batch5_betsyross_girardpoint.md (session notes, Nov. 28, 2026).

Usage: uv run python scripts/dossiers/betsy_ross_bridge.py
"""
import json

import numpy as np

from dossier_lib import *

slug = "betsy_ross_bridge"
m = measure(slug)
WIKI = "https://en.wikipedia.org/wiki/Betsy_Ross_Bridge"
WAY = "https://www.waymarking.com/waymarks/WMHV0G_Betsy_Ross_Bridge_Philadelphia_PA"
WAY_N = "Waymarking 'Important Particulars' (reads like a DRPA fact sheet but is unattributed)"
DRPA = "https://www.drpa.org/projects/betsy-ross-bridge-painting-project.html"
MONASH = "https://bridges.eng.monash.edu/?p=450"
NOAA = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8545240/datums.json?units=metric"
P_SIDE = "https://commons.wikimedia.org/wiki/File:Betsy_Ross_Bridge,_from_Delair_Bridge,_July_2024_2.jpg"
P_OBL = "https://commons.wikimedia.org/wiki/File:Betsy_Ross_Bridge,_from_Delair_Bridge,_July_2024.jpg"
P_CC0 = "https://commons.wikimedia.org/wiki/File:BetsyRossBridge.jpg"
NOTES = "research_batch5_betsyross_girardpoint.md (session notes)"
OUTLINE = 575988418
MEAS = f"output/landmarks/measure/{slug}.json"

prof = {p["osm_way"]: p for p in m["profiles"]}
outl = prof[OUTLINE]
osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way"}
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]

# The deck centerline: the long midline of the OSM outline's minimum
# rectangle. The measure profile runs between the outline's two farthest
# nodes, a diagonal that leaves the deck at both ends (its last bins read the
# river), so its bins are re-indexed onto the midline by projection.
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
u = np.array(u)
a_d, b_d = (np.array(to_m(p)) for p in outl["ends"])
if np.dot(b_d - a_d, u) < 0:
    u = -u  # s runs from the Pennsylvania (west) end, as the profile does
p0 = np.array([cx, cy]) - u * L / 2
p1 = np.array([cx, cy]) + u * L / 2
ud = (b_d - a_d) / np.linalg.norm(b_d - a_d)
s_mid = lambda s_diag: float(np.dot(a_d + ud * s_diag - p0, u))

bins = [b for b in outl["bins"] if b["median_m"] is not None]
# The deck: bins between the west shore (the first bins read ground, about
# 3 m) and the point where the diagonal leaves the deck over the water
deck_bins = [b for b in bins if b["median_m"] > 30.0]
crest = max(deck_bins, key=lambda b: b["median_m"])

# The through truss: the bins whose maximum stands more than 6 m above the
# road median (top chord returns) over the deck, ignoring single 130-150 m
# noise spikes
# (the longest run of consecutive such bins: a lamp post or truck makes a
# lone bin)
flag = [b["max_m"] is not None and b["max_m"] < 100.0 and b["max_m"] - b["median_m"] > 6.0 for b in deck_bins]
runs, cur = [], []
for b, f in zip(deck_bins, flag):
    if f or (cur and b["max_m"] is not None and b["max_m"] >= 100.0):  # a spike inside the run doesn't end it
        cur.append(b)
    else:
        runs.append(cur)
        cur = []
runs.append(cur)
tr = [b for b in max(runs, key=len) if b["max_m"] < 100.0]
t0_d, t1_d = tr[0]["s_m"] - 5.0, tr[-1]["s_m"] + 5.0
t0, t1 = round(s_mid(t0_d), 1), round(s_mid(t1_d), 1)
top = [[round(s_mid(b["s_m"]), 1), round(b["max_m"] - b["median_m"], 2)] for b in tr]
mid = round((t0 + t1) / 2, 1)

# --- The path: the carriageway chain moved onto the bridge's centerline ---
#
# The deck runs on past the outline as girder approaches, which the v18 map
# draws flat at ground level from the aerial, so the deck continues along
# the carriageway chain (OSM 122747095 then 11595932, west to east) until it
# meets grade (within 1 m of the ground) or reaches LIMIT_M from the index
# point, whichever comes first: the review spot is about 900 m square. The
# chain is one carriageway, so its nodes are moved sideways onto the
# outline's midline.
LIMIT_M = 450.0
GRADE_M = 1.0
ix = {e["slug"]: e for e in json.loads((REPO / "config" / "landmarks" / "index.json").read_text())["entries"]}[slug]
IX = np.array(to_m((ix["lon"], ix["lat"])))
CHAIN = (122747095, 11595932)


def polyline(pts):
    pts = np.asarray(pts, float)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    return pts, cum


def pos(pl, s):
    pts, cum = pl
    i = min(max(int(np.searchsorted(cum, s, side="right")) - 1, 0), len(pts) - 2)
    t = (pts[i + 1] - pts[i]) / (cum[i + 1] - cum[i])
    return pts[i] + t * (s - cum[i]), t


def s_of(pl, q):
    """Distance along the polyline of the point nearest q."""
    pts, cum = pl
    best = (1e18, 0.0)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L_ = cum[i + 1] - cum[i]
        t = min(max(float(np.dot(q - a, b - a)) / L_ ** 2, 0.0), 1.0)
        dd = float(np.linalg.norm(a + (b - a) * t - q))
        if dd < best[0]:
            best = (dd, cum[i] + t * L_)
    return best[1]


raw = []
bins_on = []  # (point on the unshifted chain, bin) for every chain profile bin
for wid in CHAIN:
    nodes = [np.array(to_m((q["lon"], q["lat"]))) for q in osm[wid]["geometry"]]
    pl_w = polyline(nodes)
    scale = pl_w[1][-1] / prof[wid]["path"]["length_m"]  # this frame vs the area frame the profile used (~0.1%)
    for b in prof[wid]["path"]["bins"]:
        bins_on.append((pos(pl_w, min(b["s_m"] * scale, pl_w[1][-1]))[0], b))
    raw += nodes if not raw else nodes[1:]
chain = polyline(raw)
c0 = np.array([cx, cy])
qc, tc = pos(chain, s_of(chain, c0))
off = float(tc[0] * (c0 - qc)[1] - tc[1] * (c0 - qc)[0])  # signed: positive to the chain's left
shifted = []
for k, q in enumerate(chain[0]):
    a, b = chain[0][max(k - 1, 0)], chain[0][min(k + 1, len(chain[0]) - 1)]
    t = (b - a) / np.linalg.norm(b - a)
    shifted.append(q + np.array([-t[1], t[0]]) * off)
cl = polyline(shifted)

# Where the deck stops: walk out from the crest in 1 m steps
s_crest = s_of(cl, p0 + u * s_mid(crest["s_m"]))
on = sorted(((s_of(cl, q), b) for q, b in bins_on), key=lambda x: x[0])
deck_at = lambda s: float(np.interp(s, [x[0] for x in on if x[1]["median_m"] is not None],
                                    [x[1]["median_m"] for x in on if x[1]["median_m"] is not None]))
gnd = [(x[0], x[1]["ground_m"]) for x in on if x[1].get("ground_m") is not None]
gnd_at = lambda s: float(np.interp(s, [g[0] for g in gnd], [g[1] for g in gnd]))
stop = {}
for sign, key in ((-1, "a"), (1, "b")):
    s = s_crest
    while True:
        nxt = s + sign
        if not (0.0 <= nxt <= cl[1][-1]):
            stop[key], why = s, "the chain's end"
            break
        if float(np.linalg.norm(pos(cl, nxt)[0] - IX)) > LIMIT_M:
            stop[key], why = s, f"{LIMIT_M:.0f} m from the index point"
            break
        if deck_at(nxt) - gnd_at(nxt) <= GRADE_M:
            stop[key], why = s, "grade"
            break
        s = nxt
    stop[key + "_why"] = why
S_A, S_B = stop["a"], stop["b"]
new_s = lambda s_old: round(s_of(cl, p0 + u * s_old) - S_A, 1)
path_ll = [to_ll(pos(cl, S_A)[0])] + [to_ll(q) for q, c in zip(cl[0], cl[1]) if S_A < c < S_B] + [to_ll(pos(cl, S_B)[0])]
LEN = round(S_B - S_A, 1)

# Deck knots: the chain bins' medians (the deck surface along the
# carriageway; a bin more than 1.5 m off its neighbors' median, a truck or
# lamp post, is dropped). Ground knots: their median classified ground,
# none over the river, where the kit keeps the datum.
inr = [x for x in on if S_A - 10.0 <= x[0] <= S_B + 10.0]
knots = []
for k, (sx, b) in enumerate(inr):
    if b["median_m"] is None:
        continue
    nb = [y[1]["median_m"] for y in inr[max(0, k - 2):k + 3] if y[1]["median_m"] is not None]
    if abs(b["median_m"] - float(np.median(nb))) > 1.5:
        continue
    knots.append([round(sx - S_A, 1), b["median_m"]])
ground = [[round(sx - S_A, 1), b["ground_m"]] for sx, b in inr if b.get("ground_m") is not None]

t0, t1 = new_s(s_mid(t0_d)), new_s(s_mid(t1_d))
top = [[new_s(s_mid(b["s_m"])), round(b["max_m"] - b["median_m"], 2)] for b in tr]
mid = round((t0 + t1) / 2, 1)

MAIN = ft(729)
SIDE = ft(364, 6)
main_piers = [round(mid - MAIN / 2, 1), round(mid + MAIN / 2, 1)]
end_piers = [round(mid - MAIN / 2 - SIDE, 1), round(mid + MAIN / 2 + SIDE, 1)]
HAUNCH = 20.0
bottom = [[t0, -7.3], [main_piers[0] - HAUNCH, -7.3], [main_piers[0], -17.0], [main_piers[0] + HAUNCH, -7.3],
          [main_piers[1] - HAUNCH, -7.3], [main_piers[1], -17.0], [main_piers[1] + HAUNCH, -7.3], [t1, -7.3]]
APPROACH = 55.0
appr = [round(x, 1) for x in np.arange(t0 - APPROACH, 10.0, -APPROACH)] + \
       [round(x, 1) for x in np.arange(t1 + APPROACH, LEN - 10.0, APPROACH)]

# --- The approaches, carried to grade (Nov. 29) ---
# Past the deck's ends the road stays raised: the Philadelphia end splits
# into the bridge's ramps and I-95's, walked along the City centerlines by
# scripts/50_landmark_measure.py --approaches (dossier_lib.approach_decks).
# The New Jersey end has no City centerlines: the deck goes on along the OSM
# chain at its LiDAR heights while there are any (the grid reaches about
# 1.2 km along the chain), then on its measured grade, straight, down to
# the last measured ground: an estimate.
END_TOP = {"s0": knots[0][1], "s1": knots[-1][1]}
WIDTH = ft(105)
nj_bins = [(sx, b) for sx, b in on if sx > S_B and b["median_m"] is not None]
nj_s1 = nj_bins[-1][0]
nj_pts = [to_ll(pos(cl, S_B)[0])] + [to_ll(q) for q, c in zip(cl[0], cl[1]) if S_B < c < nj_s1] + [to_ll(pos(cl, nj_s1)[0])]
nj_knots = [[0.0, END_TOP["s1"]]] + [[round(sx - S_B, 1), b["median_m"]] for sx, b in nj_bins
                                       if abs(b["median_m"] - deck_at(sx)) <= 1.5 and sx - S_B > 0.5]
nj_ground = [[round(sx - S_B, 1), b["ground_m"]] for sx, b in on if S_B < sx <= nj_s1 and b.get("ground_m") is not None]
# the ground under it eased where the deck's height over the flat scene
# would change faster than 10% (dossier_lib.ease_ground; Phase 4, Nov. 30)
nj_ground_meas = nj_ground
nj_ground = ease_ground(nj_knots, nj_ground)
NJ_EASED = sum(1 for a, b in zip(nj_ground_meas, nj_ground) if abs(a[1] - b[1]) > 0.005)
# the measured grade over the last 300 m of LiDAR, and the ground it falls to
_tail = [k for k in nj_knots if k[0] >= nj_knots[-1][0] - 300.0]
NJ_GRADE = (_tail[0][1] - _tail[-1][1]) / (_tail[-1][0] - _tail[0][0])
NJ_GROUND = nj_ground[-1][1]
nj_run = (nj_knots[-1][1] - NJ_GROUND) / NJ_GRADE
_p1, _u1 = pos(cl, nj_s1)
ext_pts = [to_ll(_p1), to_ll(_p1 + _u1 * nj_run)]
nj_deck = dict(color="concrete", top_color="asphalt", smooth_top=True, lanes=road_lanes("lanes", "roadway_width_m", median=True),
               width_m="deck_width_m", pier_color="concrete")
NJ_APPROACHES = [
 {"path": src(nj_pts, "lon, lat", OSMW.format(CHAIN[1]),
              f"The carriageway chain past the deck's east end (moved onto the midline as the deck), to the last LiDAR bin at {nj_s1 - S_B:.0f} m: "
              "New Jersey has no City street centerlines."),
  "s0_m": est(0.0, "m along path", "The deck's east end."),
  "s1_m": lidar(round(nj_s1 - S_B, 1), "m along path", slug, "where the chain's LiDAR bins end"),
  "thickness_m": est(2.0, "m", "As the v18 approaches (config/bridge_structures.json, method.approach.deck_thickness_m)."),
  "step_m": est(10.0, "m", "One box per profile bin."),
  "knots": lidar(nj_knots, "[s m along path, road surface m NAVD88]", slug,
                 f"median surface per 10 m bin along OSM {CHAIN[1]} past the deck's east end; the first knot is the deck's end"),
  "ground_knots": lidar(nj_ground, "[s m along path, ground m NAVD88]", slug, "median classified ground per bin; none where the deck hides it"
                        + (f"; {NJ_EASED} knots lowered (an estimate) so the deck's height over the flat scene ground changes no "
                           "faster than 10% (dossier_lib.ease_ground)" if NJ_EASED else "")),
  "pier_spacing_m": est(50.0, "m", "As the v18 approaches (method.approach.pier_spacing_m); piers aren't mapped."),
  "pier_along_m": est(3.0, "m", "As the v18 approaches' pier caps."), "pier_across_m": est(22.0, "m", "Most of the 32 m deck; not mapped."),
  **nj_deck},
 {"path": est(ext_pts, "lon, lat",
              f"Past the LiDAR's end, straight on along the chain's last bearing for {nj_run:.0f} m: the road's real line there isn't measured (New Jersey)."),
  "s0_m": est(0.0, "m along path", "Where the LiDAR ends."),
  "s1_m": est(round(nj_run, 1), "m along path",
              f"Where the measured {NJ_GRADE * 100:.1f}% grade (the last 300 m of LiDAR) meets the last measured ground, {NJ_GROUND} m."),
  "thickness_m": est(2.0, "m", "As the v18 approaches (config/bridge_structures.json, method.approach.deck_thickness_m)."),
  "step_m": est(10.0, "m", "One box per 10 m, as the measured part."),
  "knots": est([[0.0, nj_knots[-1][1]], [round(nj_run, 1), NJ_GROUND]], "[s m along path, road surface m NAVD88]",
               f"The measured {NJ_GRADE * 100:.1f}% grade carried on from the last LiDAR bin down to the ground."),
  "ground_knots": est([[0.0, NJ_GROUND], [round(nj_run, 1), NJ_GROUND]], "[s m along path, ground m NAVD88]",
                      "The last measured ground, held level: New Jersey's ground past the LiDAR isn't measured."),
  "pier_spacing_m": est(50.0, "m", "As the v18 approaches (method.approach.pier_spacing_m); piers aren't mapped."),
  "pier_along_m": est(3.0, "m", "As the v18 approaches' pier caps."), "pier_across_m": est(22.0, "m", "Most of the 32 m deck; not mapped."),
  **nj_deck},
]
APPROACHES = approach_decks(slug, m, {"s0": {"width_m": WIDTH, "lanes": 6, "top_navd88_m": END_TOP["s0"]},
                                      "s1": {"width_m": WIDTH, "lanes": 6, "top_navd88_m": END_TOP["s1"]}},
                            0.972, "concrete") + NJ_APPROACHES

# The footprint: the OSM outline joined with the deck's corridor, so the
# extended approaches are inside it
from shapely.geometry import LineString, Polygon as _Poly  # noqa: E402
corr = LineString([to_m(p) for p in path_ll]).buffer(ft(105) / 2 + 2.0, cap_style=2, join_style=2)
fp = _Poly([to_m(p) for p in ring]).buffer(0).union(corr)
fp = max(getattr(fp, "geoms", [fp]), key=lambda g: g.area)
fp_ring = [to_ll(p) for p in list(fp.exterior.coords)]
fp_ring = with_approaches(fp_ring, APPROACHES, to_m, to_ll, ref_width=ft(105))  # the approach decks' corridors too

d = {
 "slug": slug, "name": "Betsy Ross Bridge", "wikidata": "Q3396470", "kit": "bridge_spans",
 "about": ("NJ Route 90 across the Delaware from Bridesburg to Pennsauken, N.J. (built 1969-74, opened April 30, "
           "1976; Delaware River Port Authority): a continuous steel through truss of three spans, 364 ft 6 in, "
           "729 ft and 364 ft 6 in, with deck-truss and girder approaches, 8,485 ft in all and 105 ft wide. The "
           "top chord humps over the middle; the bottom chord drops in curved haunches to the two river piers, "
           "reinforced concrete portal frames. The model covers the through truss and the deck along the "
           "carriageways out to 450 m from the index point each way (the approaches don't reach grade that "
           "close); the rest of the approaches stay as the v18 map draws them. The New Jersey end lies outside "
           "the City's LiDAR."),
 "footprint": {"polygon": fp_ring, "source": OSMW.format(OUTLINE),
               "note": f"With the approach decks' corridors (each path buffered by half its width plus 2 m, dossier_lib.with_approaches). OSM way {OUTLINE} (man_made=bridge outline, ODbL), the bridge over the river and the Pennsylvania shore, joined with "
                       f"the modeled deck's corridor (the path buffered by half the 105 ft width plus 2 m) along the approaches.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE, 11595932, 11595934, 12155721, 122747095]}},
 "dims": {
  "total_length_m": feet(8485, 0, WIKI, "Wikipedia infobox; Waymarking agrees; Monash gives 2585 (no units)."),
  "main_span_m": feet(729, 0, WAY, WAY_N + ": 'Length of main span: 729 feet'. Wikipedia and Monash ('222') agree."),
  "side_span_m": feet(364, 6, WAY, WAY_N + ": 'Length of each side span: 364 feet, 6 inches'."),
  "truss_unit_m": feet(1458, 0, WAY, WAY_N + ": 'Length of main and side spans: 1,458 feet'. The LiDAR's through truss "
                                          f"runs about {round(t1 - t0)} m along the path, longer than 444 m (see review)."),
  "deck_width_m": feet(105, 0, WAY, WAY_N + ": 'Width of bridge: 105 feet'. LiDAR: top chords about 32.0 m apart, center to center."),
  "roadway_width_m": feet(90, 0, WAY, WAY_N + ": 'Width of roadway: 90 feet'."),
  "clearance_m": feet(135, 0, WAY, WAY_N + ": 'Clearance at center above mean high water: 135 feet'; Wikipedia agrees."),
  "highest_point_m": feet(215, 0, WAY, WAY_N + ": 'Highest point of structure above mean high water: 215 feet' (66.5 m NAVD88); "
                                       "the LiDAR truss top reads 66.4-66.5 m."),
  "deck_crest_navd88_m": lidar(crest["median_m"], "m NAVD88", slug,
                               f"highest median road surface within 6 m of the outline's long axis (OSM {OUTLINE}), at {crest['s_m']} m"),
  "lanes": src(6, "lanes", WIKI, "'six lanes, separated by a concrete median barrier' (eight until 2000)."),
 },
 "colors": {
  **road_colors(),
  "steel": photo_color(slug, "2_wikimedia_commons.jpg", (1150, 597, 1180, 602), P_SIDE,
                       "Sunlit bottom chord of the main span, south face: the very pale gray-green paint (DRPA is repainting through 2027; the new color isn't stated)"),
  "steel_shade": photo_color(slug, "2_wikimedia_commons.jpg", (1340, 610, 1360, 625), P_SIDE,
                             "The steel under the deck in shade, above the east river pier"),
  "concrete": photo_color(slug, "2_wikimedia_commons.jpg", (1325, 655, 1350, 700), P_SIDE,
                          "Sunlit concrete of the east river pier (Monash: 'Pier: Reinforced Concrete')"),
 },
 "kit_params": {
  "path": src(path_ll, "lon, lat", OSMW.format(CHAIN[0]),
              f"The carriageway chain OSM {CHAIN[0]} then {CHAIN[1]} (west to east), moved {abs(off):.2f} m sideways onto the long midline of the "
              f"OSM outline {OUTLINE}'s minimum rotated rectangle, from {stop['a_why']} on the west to {stop['b_why']} on the east; s is meters along it."),
  "datum_navd88_m": src(0.972, "m NAVD88", NOAA,
                        "Mean high water, NOAA station 8545240 Philadelphia, epoch 1983-2001: MHW 3.082 m minus NAVD88 2.110 m above station datum, "
                        "as config/bridge_structures.json; the published clearances are above it. The gauge is about 13 km downstream, so local MHW "
                        "may differ by a few tenths of a meter."),
  "ground_knots": lidar(ground, "[s m along path, ground m NAVD88]", slug,
                        "median classified ground per 10 m bin within 6 m of the carriageways OSM 122747095 and 11595932 (polyline profile, "
                        "'ground_m'), bin centers projected onto the path; bins over the river (no ground returns) left out, so the datum holds there"),
  "deck": {
   "s0_m": est(0.0, "m along path", f"The path's west end ({stop['a_why']}); the approach still stands about {deck_at(S_A) - gnd_at(S_A):.0f} m above the ground there."),
   "s1_m": est(LEN, "m along path", f"The path's east end ({stop['b_why']}); about {deck_at(S_B) - max(gnd_at(S_B), 0.972):.0f} m above the ground or high water there."),
   "width_m": "deck_width_m",
   "thickness_m": est(2.5, "m", "Deck slab and stringers, not published; the through truss's bottom chord, 7.3 m under the road, holds the floor beams below it."),
   "step_m": est(10.0, "m", "One deck box per 10 m profile bin, the LiDAR's resolution along the bridge."),
   "color": "steel_shade",
   "top_color": "asphalt",
   "lanes": road_lanes("lanes", "roadway_width_m", median=True),
   "smooth_top": True,
   "knots": lidar(knots, "[s m along path, road surface m NAVD88]", slug,
                  f"median surface per 10 m bin within 6 m of the carriageways OSM {CHAIN[0]} and {CHAIN[1]} (polyline profile), bin centers projected onto "
                  "the path; a bin more than 1.5 m off its neighbors' median (a truck or lamp post) dropped. About a 3% grade each way from the crest"),
  },
  "approaches": APPROACHES,
  "piers": [
   {"s_m": est(main_piers + end_piers, "m along path",
               "The two river piers and the two end piers of the three-span unit, from the published 364 ft 6 in + 729 ft + 364 ft 6 in "
               "spans centered on the middle of the LiDAR's through truss (its top-chord returns, which also crest there)."),
    "along_m": est(5.0, "m", "Portal-frame columns about 5 m thick along the bridge, scaled from the July 2024 side view (main span 222 m = about 950 px)."),
    "across_m": est(34.0, "m", "The 32 m truss width plus the columns' overhang, from the same photo; drawn as one solid pier (the kit has no portal opening)."),
    "color": "concrete"},
   {"s_m": est([t0, t1], "m along path",
               "Approach piers under the ends of the LiDAR's through truss, which runs past the published end piers (see review)."),
    "along_m": est(5.0, "m", "As the unit's piers, scaled from the July 2024 side view."),
    "across_m": est(34.0, "m", "As the unit's piers: the truss width plus the columns."),
    "color": "concrete"},
   {"s_m": est(appr, "m along path",
               f"Approach bents every {APPROACH:.0f} m out from the truss ends: the first approach bay beyond the east end pier is about half the "
               "111 m side span in the July 2024 oblique (" + P_OBL + "; about 90 px against 170 px at a similar distance). Not published."),
    "along_m": est(3.5, "m", "Approach bents' columns read thinner than the river piers' in the July 2024 oblique."),
    "across_m": est(32.0, "m", "About the deck width; drawn as one solid bent (the kit has no portal opening)."),
    "color": "concrete"},
  ],
  "spans": [
   {"type": "truss",
    "s0_m": lidar(t0, "m along path", slug, f"the west end of the through truss: the first bin whose maximum stands over 6 m above the road (diagonal s {t0_d}), on the path"),
    "s1_m": lidar(t1, "m along path", slug, f"the east end of the through truss (diagonal s {t1_d}), on the path"),
    "pattern": "warren_v",
    "panels": est(int(round((t1 - t0) / 12.3)), "panels",
                  "About 18 panels of about 12.3 m (40.5 ft) in the 729 ft main span, counted between the river piers in the July 2024 side view (17-18 with perspective); the same panel along the whole truss."),
    "top_knots": lidar(top, "[s m along path, top chord m above the road]", slug,
                       "maximum minus median per 10 m bin (top-chord returns): about 11.4 m at the truss ends rising to 17.0 m at the crest; single 130-150 m noise spikes dropped"),
    "bottom_knots": est(bottom, "[s m along path, bottom chord m above the road]",
                        "7.3 m under the road at midspan (the 135 ft clearance plus MHW, 42.1 m NAVD88, under the LiDAR road crest); curved haunches 17 m deep "
                        "at the river piers, 20 m long each way, scaled from the July 2024 side view (pier cap about 73 px under the road at about 0.234 m/px)."),
    "offset_m": lidar(16.0, "m from the centerline", slug, "half the 32.0 m between the top chords' LiDAR returns at the crest (cross-section, research notes), matching the 105 ft width"),
    "chord_r_m": est(0.6, "m", "Chord half-depth for the tube: the chords read about 1.2-1.5 m deep in the side view and the LiDAR (1.5 m wide returns)."),
    "web_r_m": est(0.35, "m", "Diagonals and verticals about 0.7 m across in the side view."),
    "top_struts": True,
    "color": "steel"},
  ],
 },
 "credits": [ODBL, LIDAR_CREDIT + ", east_riverfront grid",
             "Reference photo: SnowFire, 'Betsy Ross Bridge, from Delair Bridge, July 2024 2', CC BY 4.0, " + P_SIDE,
             "Reference photos: SnowFire, July 2024, CC BY 4.0, " + P_OBL + "; Ottseetotsee, 2007, CC0, " + P_CC0],
 "review": {"open_questions": [
  f"The New Jersey approach past the LiDAR's end ({nj_run:.0f} m) is an estimate: straight on the chain's last bearing, on the measured "
  f"{NJ_GRADE * 100:.1f}% grade, down to the last measured ground. Approach widths, lanes and piers are estimates (dossier_lib.approach_decks).",
  f"Through-truss length: the LiDAR's top-chord returns run about {round(t1 - t0)} m along the path (research: about 470 m along its rim); "
  "the published three spans total 1,458 ft (444 m, Waymarking, unattributed). The model draws the truss where the LiDAR sees it and puts the "
  "published piers inside it, plus approach piers under its ends.",
  "Haunch depth and pier sizes are scaled from one side photo; no drawings or published sizes were found.",
  "Steel color: DRPA's 2023-27 repaint doesn't name the finish color; the July 2024 photo shows the old paint and containment shrouds.",
  "HAER: none found (loc.gov blocked automated searches); check in a browser.",
  "The deck stops 450 m from the index point each way, still well above grade; the approaches beyond, and the deck-truss approach spans' own trusses, are not modeled.",
  "Approach bent spacing (55 m) is a photo estimate.",
 ]},
}
write(d)
