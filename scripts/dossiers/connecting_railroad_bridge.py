"""Builds config/landmarks/connecting_railroad_bridge.json (see dossier_lib.py for how and why).

The Pennsylvania Railroad's Connecting Railway Bridge (Bridge No. 69) over
the Schuylkill north of Girard Avenue, kit bridge_spans: the stone arch
viaduct as rebuilt in 1912-15, two 103 ft river arches with four 60 ft
arches west and three east; the concrete spans at the west end (over
Lansdowne Drive and Girard Avenue) are drawn as deck only.

Usage: uv run python scripts/dossiers/connecting_railroad_bridge.py
"""
import json

import numpy as np
from dossier_lib import *

slug = "connecting_railroad_bridge"
m = measure(slug)
HAER = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1600/pa1646/data/pa1646data.pdf"
HAER_N = "HAER PA-37 data pages (1985-86 inventory; addendum by Justin M. Spivey, 2001)"
WIKI = "https://en.wikipedia.org/w/index.php?title=Pennsylvania_Railroad,_Connecting_Railway_Bridge&action=raw"
PHOTO1 = "https://commons.wikimedia.org/wiki/File:Pennsylvania_Railroad_Connecting_Bridge_(cropped).jpg"
# The PRR's standard catenary "bridges" on the neighboring Philadelphia-
# Trenton line: H-section columns, 70 ft columns, 260 ft average span
# (B. F. Oler, "Signaling for Electrified Operation," Railway Signaling, 1931)
PRR1931 = "https://jonroma.net/media/signaling/railway-signaling/1931/Signaling%20for%20Electrified%20Operation.pdf"
PHOTO3 = "https://commons.wikimedia.org/wiki/File:Phila_Connecting_Railway_Bridge01.png"
# Catenary portals read off the City LiDAR DSM (0.5 m cells): the maximum
# across the deck's full width (+-13 m) at 1 m steps along the measured line
# (output/landmarks/measure/<slug>.json, profile 0) peaks at 48.3-49.4 m
# NAVD88 at these s (m along that line); the rail is 25.0-25.4 m. A sixth
# peak at s 397.5 (52.7 m) stands at the bluff past the deck's end. Wire
# returns run at 31-33 m and 38-41 m between them, none over the river
# except next to the portal at s 308 (Nov. 29)
CATENARY_S_DIAG = [13.0, 109.0, 143.5, 231.5, 308.0]
CATENARY_TOP_M = 49.0  # median of the five peaks, m NAVD88
PHOTO2 = "https://commons.wikimedia.org/wiki/File:Schuylkill_River_Bridge._Philadelphia,_Philadelphia_Co.,_PA._Sec._1101,_MP_87.14._-_Northeast_Railroad_Corridor,_Amtrak_route_between_Delaware-Pennsylvania_and_Pennsylvania-New_HAER_PA,51-PHILA,694-22.tif"
NOTES = "research notes (research_batch5_platt_university_connecting.md, Nov. 28, 2026)"
OUTLINE = 657414356
RAIL = [43117601, 85141538, 85145232, 92803792, 96343219, 96503857, 96503907, 704457071, 793056171, 793056172,
        793056173, 1025332853, 1025332854, 1025332855]

osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way" and "geometry" in e}
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]
prof = next(p for p in m["profiles"] if p["osm_way"] == OUTLINE)


def pool_level():
    """The Fairmount pool's surface beside the bridge. The LiDAR has no water
    returns (the river cells are empty), so take the lowest returns along the
    river's edge: cells with an empty cell within 1 m, in a 300 m square on the
    river arches; their 1st-5th percentiles run 3.33-3.49 m. The 2nd
    percentile stands for the water line (the bank's lowest dry points sit at
    or just above it)."""
    from pixelphilly.bridges import npz_window
    from pixelphilly.projection import load_config, local_frame
    fr = local_frame(load_config(m["area"]))
    a, b = (np.array(fr.to_local(*p)) for p in prof["ends"])
    c = a + (b - a) / np.linalg.norm(b - a) * 265.0
    d = npz_window(REPO / "data" / "processed" / f"{m['area']}_lidar_grid.npz", "dsm",
                   (c[0] - 150, c[1] - 150, c[0] + 150, c[1] + 150), 0.5)["dsm"]
    nan = ~np.isfinite(d)
    nb = np.zeros_like(nan)
    for k in (1, 2):
        for sh in ((k, 0), (-k, 0), (0, k), (0, -k)):
            nb |= np.roll(nan, sh, axis=(0, 1))
    return float(np.percentile(d[nb & ~nan], 2))


pool = pool_level()
# Path: the outline's minimum-rectangle long axis, west end first (the
# profile's first end is the west end, near the zoo)
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
e0, e1 = np.array(to_m(prof["ends"][0])), np.array(to_m(prof["ends"][1]))
u = np.array(u)
if np.dot(e1 - e0, u) < 0:
    u = -u
c = np.array([cx, cy])
a, b = c - u * L / 2, c + u * L / 2
path = [to_ll(a), to_ll(b)]
def s_axis(s_diag):
    p = e0 + (e1 - e0) * (s_diag / prof["length_m"])
    return float(np.dot(p - a, u))
# The ballast: the 2024 aerial's own track bed just past the east end of the
# outline (s L+15 to L+60 m, 8 m to each side of the axis),
# not the v18 PATCO gray, which with lines
# along it drew as a highway (Nov. 29)
_v = np.array([-u[1], u[0]])
BED_RING = [to_ll(a + u * s_ + _v * t_) for s_, t_ in ((L + 15, -8), (L + 60, -8), (L + 60, 8), (L + 15, 8))]

# The tracks: today's four main tracks (OSM railway:track_ref 1-4, usage=main)
# and the two crossovers on the bridge longer than 20 m, each along its own
# OSM centerline, so the drawn rails meet the photo's tracks past the deck's
# ends (evenly spaced tracks jogged there, Nov. 29). OSM's bridge ways start
# 7-39 m in from the zoo end, where the tracks are already curving apart for
# the Zoo junction; each track is carried back to the deck's end along the
# City's surface-track line it meets (within 3 m of the OSM way's start).
# 793056171, an 11 m crossover beside track 1, is left out.
TRACKS = {1: [793056172, 704457071, 43117601], 2: [1025332855, 96503907, 96343219],
          3: [1025332854, 85141538], 4: [1025332853, 85145232, 793056173]}
CROSSOVERS = [96503857, 92803792]
CITY_RAIL = REPO / "data" / "raw" / f"{m['area']}_rail.geojson"
CITY_RAIL_SRC = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/Rail/FeatureServer/0"
s_of = lambda p: float(np.dot(np.array(to_m(p)) - a, u))


def way_pts(i):
    pts = [[q["lon"], q["lat"]] for q in osm[i]["geometry"]]
    return pts if s_of(pts[0]) <= s_of(pts[-1]) else pts[::-1]


def city_lines():
    out = []
    for f in json.loads(CITY_RAIL.read_text())["features"]:
        g = f["geometry"]
        for ln in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            out.append([[x, y] for x, y, *_ in ln])
    return out


def lead_in(start, lines, s_end):
    """The City line nearest the OSM track's first point (within 3 m), from
    s_end up to that point, ordered by increasing s; [] if none is close."""
    q = np.array(to_m(start))
    best = None
    for ln in lines:
        P = np.array([to_m(p) for p in ln])
        dd = np.linalg.norm(P - q, axis=1)
        # distance to the polyline, segment by segment
        for k in range(len(P) - 1):
            seg = P[k + 1] - P[k]
            f = np.clip(np.dot(q - P[k], seg) / max(np.dot(seg, seg), 1e-12), 0, 1)
            dist = float(np.linalg.norm(q - (P[k] + seg * f)))
            if dist < 3.0 and (best is None or dist < best[0]):
                best = (dist, ln)
    if best is None:
        return []
    # every 2 m along the line, so a long straight segment still gives points
    ln = []
    for p0, p1 in zip(best[1][:-1], best[1][1:]):
        n = max(1, int(np.ceil(np.linalg.norm(np.array(to_m(p1)) - np.array(to_m(p0))) / 2.0)))
        ln += [[p0[0] + (p1[0] - p0[0]) * j / n, p0[1] + (p1[1] - p0[1]) * j / n] for j in range(n)]
    ln.append(best[1][-1])
    ss = [s_of(p) for p in ln]
    keep = [p for p, sv in sorted(zip(ln, ss), key=lambda x: x[1]) if s_end <= sv < s_of(start) - 1.0]
    return keep


_city = city_lines()
track_lines = []
for ref, ids in TRACKS.items():
    pts = [p for i in ids for p in way_pts(i)]
    pts = sorted(pts, key=s_of)
    track_lines.append(lead_in(pts[0], _city, -10.0) + pts)
# The fifth track: between tracks 3 and 4 (about 0 and +8 m off the axis)
# lies 4.4 m of bare ballast where the 1915 bridge's fifth track ran. Bare,
# and then with a bed but no rails, the strip drew as a road lane with cars
# (Nov. 29), so it's drawn as a full track, midway between the two every
# 10 m: a labeled stylization, one track more than today
def _st(ln):
    P = np.array([to_m(p) for p in ln]) - a
    return P @ u, P @ _v
(_s3, _t3), (_s4, _t4) = _st(track_lines[2]), _st(track_lines[3])
_ss = np.arange(max(_s3.min(), _s4.min()), min(_s3.max(), _s4.max()) + 1e-6, 10.0)
fifth_line = [to_ll(a + u * x + _v * ((np.interp(x, _s3, _t3) + np.interp(x, _s4, _t4)) / 2)) for x in _ss]
fifth_line = [[round(x, 7), round(y, 7)] for x, y in fifth_line]
track_lines += [way_pts(i) for i in CROSSOVERS]
track_lines = [[[round(x, 7), round(y, 7)] for x, y in ln] for ln in track_lines]
knots = [[round(s_axis(x["s_m"]), 1), x["median_m"]] for x in prof["bins"] if x["median_m"] is not None]

def rim_ground(prof, ring, to_m, a, u, datum):
    """ground_knots from the measure's "path" bins, which for a man_made=bridge
    outline walk its rim (both long edges): each bin's center is placed on
    the rim, projected onto the deck's axis, and the bins falling in the same
    5 m of axis (one from each edge) are averaged. Bins with no classified
    ground (water, or under the deck) take the datum, so the scene's zero
    falls back to the river there instead of interpolating across it."""
    P = np.array([to_m(p) for p in ring], float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    groups = {}
    for x in prof["path"]["bins"]:
        s = min(x["s_m"], cum[-1] - 1e-6)
        i = int(np.searchsorted(cum, s, side="right")) - 1
        p = P[i] + (P[i + 1] - P[i]) * ((s - cum[i]) / seg[i])
        k = int(round(float(np.dot(p - a, u)) / 5.0))
        g = x.get("ground_m")
        groups.setdefault(k, []).append(datum if g is None else g)
    return [[k * 5.0, round(float(np.mean(v)), 2)] for k, v in sorted(groups.items())]


ground = rim_ground(prof, ring, to_m, a, u, round(pool, 2))

# The arches (HAER). The river arches are centered on the LiDAR's water gap
# (no returns from s about 215 to 315 m along the measured line); HAER's
# spans go outward from there.
RIV, PIER_MID, SMALL, PIER7, PIER14 = ft(103), ft(22), ft(60, 4), ft(7), ft(14)
c_riv = s_axis(265.0)
arches = []
x = c_riv - PIER_MID / 2
arches.append([x - RIV, x])
x = c_riv + PIER_MID / 2
arches.append([x, x + RIV])
w_end = arches[0][0] - PIER14
for k in range(4):
    arches.insert(0, [w_end - SMALL, w_end])
    w_end -= SMALL + PIER7
e_end = arches[-1][1] + PIER14
for k in range(3):
    arches.append([e_end, e_end + SMALL])
    e_end += SMALL + PIER7
west_face, east_face = arches[0][0] - PIER7, arches[-1][1] + PIER7
# The east abutment: past the last 60 ft arch the masonry runs solid to the
# bluff, where the ground comes up to within about a meter of the rail
EAST_END = 390.0
# Rises and springs: low-confidence photo estimates (research notes): crowns
# about 5 m under the top of rail; rises 0.4 x span
rail = float(np.interp(c_riv, [k[0] for k in knots], [k[1] for k in knots]))
# At the bluff the tracks run on at grade past the abutment, and the LiDAR
# ground there is 0.55 m under the rail: pin the ground to the rail at the
# deck's end so the deck meets the photo's tracks flush (an end face there
# drew as a seam, Nov. 29)
_rail_end = float(np.interp(EAST_END, [k[0] for k in knots], [k[1] for k in knots]))
ground = [g for g in ground if g[0] < EAST_END] + [[EAST_END, round(_rail_end, 2)]] + [g for g in ground if g[0] > EAST_END]
CROWN_BELOW = 5.0
def arch_rec(s0, s1):
    rise = 0.4 * (s1 - s0)
    return [round(s0, 2), round(s1, 2), round(rail - CROWN_BELOW - rise, 2), round(rise, 2)]
arch_list = [arch_rec(s0, s1) for s0, s1 in arches]

d = {
 "slug": slug, "name": "Connecting Railway Bridge over the Schuylkill", "wikidata": None, "kit": "bridge_spans",
 "about": ("The Pennsylvania Railroad's Connecting Railway Bridge (New York Division Bridge No. 69), just upstream of the "
           "Girard Avenue Bridge in Fairmount Park; it carries Amtrak's Northeast Corridor and SEPTA and NJ Transit "
           "trains. The 1867 bridge (John A. Wilson) was rebuilt in 1912-15 under Alexander C. Shand as a five-track "
           "viaduct of Clearfield County sandstone: two 103 ft river arches with a 22 ft mid-river pier, flanked by four "
           "60 ft arches on the west and three on the east, closed rock-faced spandrels and a low parapet. Modeled: the "
           "stone viaduct, on the 2022 LiDAR's top of rail, with the west end's concrete spans as deck only; the catenary isn't; the five tracks are drawn as rails on tie beds."),
 "footprint": {"polygon": ring, "source": OSMW.format(OUTLINE),
               "note": f"OSM way {OUTLINE} (man_made=bridge, bridge:structure=arch, 'Pennsylvania Railroad, Connecting Railway Bridge', ODbL); HAER PA-37's location ('Spanning Schuylkill River, north of Girard Ave. Bridge') confirms it.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE] + RAIL}},
 "dims": {
  "river_arch_span_m": feet(103, 0, HAER, HAER_N + ", p. 7: 'Shand decided on two 103'-0\" spans with a single 22'-0\" pier at mid-river.' Wikipedia agrees (" + WIKI + ")."),
  "river_pier_m": feet(22, 0, HAER, HAER_N + ", p. 7, as above."),
  "small_arch_span_m": feet(60, 4, HAER, HAER_N + ", pp. 6-7: four 60 ft arches west and three east, separated by 7 ft piers; the spans 'varied erratically from 60'-0\" to 60'-8\"' (the middle of that range used)."),
  "small_pier_m": feet(7, 0, HAER, HAER_N + ", p. 6: '7'-0\" piers'."),
  "tracks": src(5, "tracks", HAER, HAER_N + ", p. 7: 'effectively constructing a new five-track bridge'."),
  "tracks_today": src(4, "main tracks", OSMW.format(43117601), "OSM's ways on the bridge carry railway:track_ref 1-4 (usage=main; ways " + ", ".join(str(i) for t in TRACKS.values() for i in t) + "), plus crossovers; ODbL."),
  "top_of_rail_navd88_m": lidar(rail, "m NAVD88", slug, "deck median at the river arches"),
 },
 "colors": {
  "ballast": aerial_ring_color(m, BED_RING, "The track bed east of the bridge (ballast between the ties)"),
  "track_bed": {"rgb": [128, 116, 96], "estimate": True, "method": "none",
                "reason": "Our pick between the aerial track bed's median (about [163, 154, 126]) and its darkest tenth (about [102, 93, 77]; BED_RING in this script): ballast darkened by the ties and by grime under each track, as the tracks east of the bridge read in the aerial."},
  "catenary_steel": {"rgb": [96, 88, 80], "estimate": True, "method": "none",
                     "reason": "Weathered steel, our pick: the structures read brown to rust in Davidt8's 2010 photo (public domain, " + PHOTO3 + ") and gray to dark in Joseph Elliott's 1999 HAER photos; no paint or finish is documented."},
  "rail_steel": {"rgb": [78, 76, 74], "estimate": True, "method": "none",
                 "reason": "Dark steel gray, our pick: rails and their shadows read as dark lines on the tan ballast in the aerial (the track bed's 10th-percentile pixels run about [102, 93, 77]); darker than the ties so the rails show over them."},
  "ties": {"rgb": [86, 77, 64], "estimate": True, "method": "none",
           "reason": "Darker than the aerial track bed's darkest tenth (about [102, 93, 77]; BED_RING in this script), our pick, so the ties show on the darker track bed under them."},
  "sandstone": {"rgb": [118, 105, 92], "estimate": True, "method": "none",
                "reason": "Clearfield County sandstone (HAER p. 7) reads dark brown-gray, with tan and rust blocks, in Joseph Elliott's 1999 color photo (public domain) as the research describes it; that photo isn't in the manifest yet, so this tone is our pick until it is and can be sampled."},
 },
 "kit_params": {
  "path": src(path, "lon, lat", OSMW.format(OUTLINE), "The long axis of the OSM bridge outline's minimum rectangle, west end first."),
  "datum_navd88_m": src(round(pool, 2), "m NAVD88", PASDA,
                        "Measured: the Fairmount pool's surface, which the LiDAR doesn't return; the 2nd percentile of the river-edge cells (cells within 1 m of the empty river cells) in a 300 m square on the river arches, north_lidar grid (pool_level() in scripts/dossiers/connecting_railroad_bridge.py). The 1st-5th percentiles run 3.33-3.49 m. The bridge is above Fairmount Dam, so mean high water doesn't apply."),
  "ground_knots": src(ground, "[s m along path, ground m NAVD88]", PASDA,
                      f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, the 'path' bins of OSM way {OUTLINE}, which walk the outline's rim): each 10 m bin's median classified ground, placed on the deck's axis and averaged across the two edges per 5 m (rim_ground() in this script). Bins with no ground returns (water, or hidden under the deck) take the datum, so over the river the scene's zero stays the datum. At the deck's east end (s 390 m) the ground is pinned to the top of rail (the LiDAR ground is 24.39 m there, 0.55 m under it), where the tracks run on at grade past the abutment."),
  "deck": {
   "s0_m": est(0.0, "m along path", "The outline's west end, where the deck meets the zoo-side ground (LiDAR ground about 24.8 m, the rail 25.0 m). West of the stone arches the deck runs over the concrete spans at Lansdowne Drive and Girard Avenue (HAER p. 7), drawn as deck only: their piers aren't placed."),
   "s1_m": est(EAST_END, "m along path", "The east abutment's end at the bluff: the LiDAR ground rises to 24.4 m at s 390 m, within a meter of the rail."),
   "width_m": est(22.75, "m", "Outside to outside on the LiDAR, 22.5-23 m (cross-sections at s 100, 200 and 260 m, research notes); no written width."),
   "thickness_m": est(1.0, "m", "Ballast and ties over the stone; the sides take the ballast color, and the parapet and arches carry the sandstone. With smooth_top the deck's top is one continuous surface, so no steps show between deck boxes."),
   "step_m": est(2.0, "m", "Deck boxes 2 m long: on the banks the deck's height over the falling ground changes from box to box, and with 5 m boxes each step's face drew as a dark bar across the deck (Nov. 29); at 2 m the steps are 0.2-0.4 m, and with smooth_top they sit under one continuous surface."),
   "knots": src(knots, "[s m along path, top of rail m NAVD88]", PASDA,
                f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, way {OUTLINE}): the 10 m bin medians, 25.4 m falling to 24.9 m eastward, a level ballasted deck; the 31-39 m maxima are catenary."),
   "color": "ballast",
   "top_color": "ballast",
   "smooth_top": True,
   "parapet": {
    "width_m": est(0.6, "m", "Stone coping; not published, a typical parapet thickness."),
    "height_m": est(0.9, "m", "LiDAR cross-sections put the parapet tops 0.8-1.0 m over the ballast (26.0-26.1 m against 25.0-25.2 m, research notes)."),
    "color": "sandstone"},
   # Overhead catenary: the bridge has been electrified since the 1930s
   # (HAER: "other than the installation of overhead catenary wires, it has
   # been little altered since"). Without it the rail deck drew as a
   # highway with cars twice (Nov. 29); the crosswise portals are the cue
   # a road doesn't have
   "catenary": {
    "s_m": src([round(s_axis(x), 1) for x in CATENARY_S_DIAG], "m along path", PASDA,
               "Portal positions read off the LiDAR DSM: the maxima over the deck's full width peak at 48.3-49.4 m NAVD88 at s " + ", ".join(f"{x:g}" for x in CATENARY_S_DIAG) + " m along the measured line (CATENARY_S_DIAG in this script), converted to the path's s. Irregular (34-96 m apart), not the PRR's 260 ft average (" + PRR1931 + ")."),
    "height_m": src(round(CATENARY_TOP_M - 25.2, 1), "m above the deck top", PASDA,
                    "The portals' LiDAR tops (median 49.0 m NAVD88) less the rail's 25.2 m: about 23.8 m, close to the PRR's standard 70 ft (21.3 m) columns set on the parapet line (" + PRR1931 + ")."),
    "beam_heights_m": est([9.0, 15.0], "m above the deck top",
                          "Two cross beams over all five tracks: one just over the contact and messenger wires (LiDAR wire returns at 31-33 m NAVD88, 6-8 m over the rail) and one at the transmission and feeder crossarms (returns at 38-41 m, 13-16 m over the rail). Photos show a beam at mid-height with crossarms above (" + PHOTO3 + "); drawing the upper crossarms as a full beam is our simplification."),
    "inset_m": est(0.3, "m", "Columns stand on the parapet line at each deck edge (photos); centered on the 0.6 m parapet."),
    "pole_r_m": est(0.35, "m", "Stylized: an H-section column is about 0.3-0.4 m across (PRR standard, " + PRR1931 + "); drawn 0.7 m thick so it survives the drawing at 0.2 m/px."),
    "beam_r_m": est(0.3, "m", "Stylized, as the columns: 0.6 m thick so the beams survive the drawing."),
    "color": "catenary_steel"},
   # The tracks: in the first drawings the photo deck's tracks and catenary
   # gave the bridge its railway look; with the photo deck painted out it
   # read as a plain slab, so the model draws them
   "tracks": {
    "lines": src(track_lines, "[[lon, lat], ...] per track", OSMW.format(43117601),
                 "Today's four main tracks (OSM railway:track_ref 1-4) and the two crossovers longer than 20 m (OSM ways " + ", ".join(map(str, CROSSOVERS)) + "), each along its OSM centerline (ODbL), the kit clipping them to the deck. Near the zoo end, where OSM's bridge ways stop 7-39 m short of the deck's end, each main track is carried on along the City of Philadelphia's surface-track line it meets (Railroad Lines, fcode 1700, traced from aerials, " + CITY_RAIL_SRC + "; data/raw/" + CITY_RAIL.name + ")."),
    "gauge_m": src(1.435, "m", "https://en.wikipedia.org/wiki/Standard-gauge_railway", "Standard gauge, 1,435 mm (4 ft 8 1/2 in), used by Amtrak, SEPTA and NJ Transit."),
    "rail_width_m": est(0.3, "m", "Stylized: a rail head is about 0.07 m; drawn 0.3 m wide (1.5 px at 0.2 m/px) so the rails survive the drawing, as the v18 lane lines are widened to 0.4 m."),
    "rail_height_m": est(0.09, "m", "Just above the ties so the rails draw over them."),
    "tie_width_m": est(2.6, "m", "Tie length about 8 ft 6 in (2.6 m), the usual mainline tie."),
    "tie_along_m": est(0.5, "m", "Stylized: a tie is about 0.23 m wide; drawn 0.5 m (2.5 px at 0.2 m/px) so it survives the drawing."),
    "tie_spacing_m": est(1.5, "m", "Stylized: real ties are about 0.5 m apart; drawn every 1.5 m so the slats stay apart at 0.2 m/px and the track reads as a ladder. A band under the rails drew as a highway's lane lines (Nov. 29)."),
    "tie_height_m": est(0.06, "m", "Raised just above the ballast so the bed draws over it."),
    "extra_lines": est([fifth_line], "[[lon, lat], ...]",
                       "Stylized: the 1915 bridge's fifth track (HAER: a five-track bridge) is gone, but it's drawn with rails and ties, midway between today's tracks 3 and 4 (OSM) every 10 m (fifth_line in this script); its exact position isn't sourced. The empty strip drew as a road lane with cars, bare and with a bed alone (Nov. 29), so the map shows one track more than the bridge carries today."),
    "bed_width_m": est(3.6, "m", "A ballast bed under each track: the 2.6 m ties plus about 0.5 m of ballast shoulder at each end. Darker than the ballast between tracks, so each track reads as a band: with only rails and ties on a light deck, the 4 m of bare ballast between tracks drew as pavement, with cars on it (Nov. 29)."),
    "bed_height_m": est(0.03, "m", "Just above the deck surface, under the ties."),
    "bed_color": "track_bed",
    "color": "rail_steel",
    "tie_color": "ties"},
  },
  "piers": [],
  "boxes": [],
  "spans": [
   {"type": "solid_arch", "s0_m": est(round(west_face, 1), "m along path", "The stone viaduct's west end (as the deck's)."),
    "s1_m": est(EAST_END, "m along path", "Through the east abutment to the bluff (solid masonry past the last arch; the deck's end)."),
    "arches": est(arch_list, "[s0, s1 m along path, spring m NAVD88, rise m]",
                  "Spans from HAER (two 103 ft river arches and a 22 ft pier, centered on the LiDAR's water gap at s about 265 m of the measured line; four 60 ft 4 in arches west and three east between 7 ft piers; 14 ft piers at the old truss ends, assumed as the 1873 'doubling' of the 7 ft piers). Rises are 0.4 x span and the crowns 5 m under the top of rail: a low-confidence photo estimate (research notes: rises 0.35-0.45 x span, crowns 4.5-6 m under the rail, from Elliott's 1999 photo against the LiDAR)."),
    "step_m": est(2.0, "m", "Masonry slices 2 m long trace the arches' curves."),
    "color": "sandstone"},
  ],
 },
 "credits": [ODBL, LIDAR_CREDIT,
             "Historic American Engineering Record PA-37 (public domain): " + HAER,
             "Reference photo (recommended pick, not yet in the manifest): Joseph Elliott, HABS/HAER, 1999, public domain, " + PHOTO1,
             "Reference photo (plan and arch count): Jack Boucher, HAER PA-71-22, 1977, public domain, " + PHOTO2,
             "Reference photo (catenary portals): Davidt8, 2010, public domain (author's release), " + PHOTO3,
             "Catenary standards: B. F. Oler, \"Signaling for Electrified Operation,\" Railway Signaling, 1931, " + PRR1931],
 "review": {"open_questions": [
   "Arch rises aren't published; 0.4 x span with crowns 5 m under the rail is a low-confidence photo estimate.",
   "The 14 ft piers at the old truss ends are assumed (HAER: the 7 ft piers were widened by 'doubling the thickness' in 1873).",
   "The west end's concrete spans are drawn as deck only (no piers); the east abutment's length to the bluff is read off the LiDAR ground.",
   "The upstream cutwaters aren't modeled; the parapet is a 0.6 x 0.9 m estimate.",
   "Catenary portals stand at the LiDAR's five peaks with two full cross beams; the photos' knee braces, crossarms and the wires themselves aren't drawn (wires along the deck would read as lane lines).",
   "Tracks are today's four (OSM) plus two crossovers, and a stylized fifth between tracks 3 and 4 where the 1915 bridge's fifth ran (one more than today, so the strip doesn't draw as a road); near the zoo end they follow the City's surface-track lines (traced from aerials, updated 2004).",
   "Sandstone tone is our pick; add Elliott's 1999 photo to the manifest and sample it."]},
}
write(d)
