"""Builds config/landmarks/platt_bridge.json (see dossier_lib.py for how and why).

The George C. Platt Memorial Bridge (Penrose Avenue, PA 291, over the
Schuylkill), kit bridge_spans: the three-span cantilever through truss over
the river. The approach girders past the OSM bridge outline aren't modeled.

Usage: uv run python scripts/dossiers/platt_bridge.py
"""
import json

import numpy as np
from dossier_lib import *

slug = "platt_bridge"
m = measure(slug)
NOTES = "research_batch5_platt_university_connecting.md (session notes, Nov. 28, 2026)"
WIKI = "https://en.wikipedia.org/w/index.php?title=George_C._Platt_Bridge&action=raw"
NBI = "https://bridgelookup.com/bridge/467098"
BT = "https://bridgestunnels.com/location/george-c-platt-bridge"
CEG = "https://www.constructionequipmentguide.com/philadelphia-bridge-receives-multi-million-dollar-rehab/18700"
GRIB = "https://www.gribblenation.org/2022/09/pennsylvania-route-291-over-george-c.html"
CP3 = "https://nauticalcharts.noaa.gov/publications/coast-pilot/files/cp3/CPB3_C06_WEB.pdf"
NOAA = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8545240/datums.json?units=metric"
PHOTO = "https://commons.wikimedia.org/wiki/File:Phila_Platt_Bridge02.png"
OUTLINE = 657689360

osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way" and "geometry" in e}
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]
prof = next(p for p in m["profiles"] if p["osm_way"] == OUTLINE)

# The deck centerline: the outline's minimum-rectangle long axis, from the
# west end (where the measured profile starts, at its first end) to the east.
(cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
e0, e1 = np.array(to_m(prof["ends"][0])), np.array(to_m(prof["ends"][1]))
u = np.array(u)
if np.dot(e1 - e0, u) < 0:
    u = -u
c = np.array([cx, cy])
a, b = c - u * L / 2, c + u * L / 2

# The approaches: Penrose Avenue's paired one-way carriageways (OSM bridge
# ways) continue the deck past the outline both ways. Their midline extends
# the path until the cap: CAP_M from the index point (the review spot is
# about 900 m square), reached long before the approaches come down to grade
# (about 1.1 km out each side; the deck falls about 3 m per 100 m).
CAP_M = 450.0
APPROACH = {"west": (49863886, 320091382), "east": (320091381, 49863885)}
G = lambda wid: np.array([to_m((q["lon"], q["lat"])) for q in osm[wid]["geometry"]], float)
idx_pt = np.array(to_m((m["lon"], m["lat"])))


def _along(P, t):
    """The point t meters along polyline P (clamped)."""
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    t = min(max(t, 0.0), cum[-1])
    i = min(int(np.searchsorted(cum, t, side="right")) - 1, len(P) - 2)
    return P[i] + (P[i + 1] - P[i]) * ((t - cum[i]) / seg[i])


def _nearest(P, p):
    best = None
    for q0, q1 in zip(P[:-1], P[1:]):
        e = q1 - q0
        k = min(max(np.dot(p - q0, e) / np.dot(e, e), 0.0), 1.0)
        c = q0 + e * k
        if best is None or np.linalg.norm(c - p) < np.linalg.norm(best - p):
            best = c
    return best


def approach_midline(side):
    """Midline points of a carriageway pair, outward from the outline's end,
    every 10 m from 10 m out, while within CAP_M of the index point."""
    w1, w2 = (G(w) for w in APPROACH[side])
    end = a if side == "west" else b
    if np.linalg.norm(w1[0] - end) < np.linalg.norm(w1[-1] - end):
        out = w1
    else:
        out = w1[::-1]
    pts = []
    t = 10.0
    while True:
        p = _along(out, t)
        q = _nearest(w2, p)
        c = (p + q) / 2
        if np.linalg.norm(c - idx_pt) > CAP_M or t > np.linalg.norm(np.diff(out, axis=0), axis=1).sum():
            break
        pts.append(c)
        t += 10.0
    return pts


west_pts, east_pts = approach_midline("west"), approach_midline("east")
path_m = [*west_pts[::-1], a, b, *east_pts]
path = [to_ll(p) for p in path_m]
seglen = np.linalg.norm(np.diff(np.array(path_m), axis=0), axis=1)
OFF = float(seglen[:len(west_pts)].sum())  # path s of the outline's west end
PATH_L = float(seglen.sum())
PM = np.array(path_m)


def s_on_path(p):
    """Path s of the point on the path nearest p."""
    best, bs = None, 0.0
    acc = 0.0
    for q0, q1, Ls in zip(PM[:-1], PM[1:], seglen):
        e = q1 - q0
        k = min(max(np.dot(p - q0, e) / np.dot(e, e), 0.0), 1.0)
        dd = np.linalg.norm(q0 + e * k - p)
        if best is None or dd < best:
            best, bs = dd, acc + k * Ls
        acc += Ls
    return bs


def approach_bins(key):
    """[[path s, value]] from the approach carriageways' path bins outside
    the outline (s < OFF or s > OFF + L), the two carriageways averaged per
    10 m; bins with no value skipped (on land, a missing ground median is a
    bin hidden under the deck)."""
    groups = {}
    for side, ws in APPROACH.items():
        for wid in ws:
            pr = next(p for p in m["profiles"] if p["osm_way"] == wid)
            P = G(wid)
            for x in pr["path"]["bins"]:
                v = x.get(key)
                if v is None:
                    continue
                sp = s_on_path(_along(P, x["s_m"]))
                if (sp < OFF - 5 or sp > OFF + L + 5) and 0.0 < sp < PATH_L:
                    groups.setdefault(int(round(sp / 10.0)), []).append(v)
    return [[k * 10.0, round(float(np.mean(v)), 2)] for k, v in sorted(groups.items())]
# The profile runs corner to corner (its ends are the outline's farthest
# nodes); project each bin's point onto the axis for its s
def s_axis(s_diag):
    p = e0 + (e1 - e0) * (s_diag / prof["length_m"])
    return float(np.dot(p - a, u)) + OFF

# Deck top: the profile's 10 m medians. The first two bins (s 5 and 15 m)
# mix the ramp below with the deck and are dropped; every bin's max is the
# truss top, not the deck.
knots = [[round(s_axis(x["s_m"]), 1), x["median_m"]] for x in prof["bins"] if x["median_m"] is not None and x["s_m"] >= 25]
# Truss top above the deck: robust max per bin (the single 137.9 m return at
# s 85 m is a noise spike) minus the deck there
top = {x["s_m"]: x["max_m"] for x in prof["bins"] if x["max_m"] is not None and x["max_m"] < 100 and 25 <= x["s_m"] <= 395}
# (bins at s 5 and 15 m mix the ramp below the deck; s 405 m holds a lone 48.7 m return, a light pole or portal sign)
deck_at = {x["s_m"]: x["median_m"] for x in prof["bins"] if x["median_m"] is not None}
def above(s):
    return round(top[s] - deck_at[s], 1)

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


ground = [[k[0] + OFF, k[1]] for k in rim_ground(prof, ring, to_m, a, u, 0.972) if -5 <= k[0] <= L + 5]
ground = sorted(approach_bins("ground_m") + ground)
knots = sorted(approach_bins("median_m") + knots)
deck_navd = lambda sp: float(np.interp(sp, [k[0] for k in knots], [k[1] for k in knots]))

mid = s_axis(205.0)  # the top chord's peak (61.47 m at s 205 m of the profile)
main = ft(680)
p_w, p_e = mid - main / 2, mid + main / 2
t0, t1 = s_axis(10.0), s_axis(410.0)  # truss ends on the profile, where the max falls to about 2 m over the deck
PANEL = 13.0

# Approach bents: two concrete columns joined by a cap under the girders
# (Davidt8 photos), every BENT_M from the truss ends outward
BENT_M = 30.0
BENT_WHY = ("Bent spacing is not published: the approaches total about 8,780 ft less the truss (about 1,370 ft), over "
            "65 spans (bridgestunnels) or 90 (CEG), 114 or 82 ft (35 or 25 m) a span; 30 m sits between.")
bent_s = [OFF - BENT_M * k for k in range(1, 40) if OFF - BENT_M * k > 5.0] + \
         [OFF + L + BENT_M * k for k in range(1, 40) if OFF + L + BENT_M * k < PATH_L - 5.0]
THICK = 2.5
bents = []
for sb in sorted(bent_s):
    under = round(deck_navd(sb) - THICK, 2)
    for off in (5.5, -5.5):
        bents.append({"s_m": est(round(sb, 1), "m along path", BENT_WHY),
                      "offset_m": est(off, "m", "Two columns per bent (Davidt8 photos), drawn under the deck's two halves; their spacing isn't published."),
                      "along_m": est(2.5, "m", "Column size; not published, read loosely off the Davidt8 photo against the deck."),
                      "across_m": est(2.5, "m", "Column size across the deck; not published, as along."),
                      "z0_navd88_m": est(0.0, "m NAVD88", "From the ground (the kit clamps to the local ground)."),
                      "z1_navd88_m": est(under, "m NAVD88", "Up to the girders: the deck top on the LiDAR less the 2.5 m deck."),
                      "color": "concrete"})
    bents.append({"s_m": est(round(sb, 1), "m along path", BENT_WHY),
                  "offset_m": est(0.0, "m", "The cap beam joining the bent's columns, on the deck's center line."),
                  "along_m": est(2.5, "m", "Cap beam depth along the deck, as the columns (not published)."),
                  "across_m": est(14.0, "m", "Cap beam length across, over both columns (not published)."),
                  "z0_navd88_m": est(round(under - 2.0, 2), "m NAVD88", "A 2 m deep cap under the girders, read loosely off the Davidt8 photos."),
                  "z1_navd88_m": est(under, "m NAVD88", "Up to the girders: the deck top on the LiDAR less the 2.5 m deck."),
                  "color": "concrete"})

# Footprint: the outline plus the approach deck
from shapely.geometry import LineString, Polygon as _Poly
from shapely.ops import unary_union as _union
_ap = [LineString(PM[: len(west_pts) + 1]), LineString(PM[len(west_pts) + 1:])]
_fp = _union([_Poly([to_m(p) for p in ring]).buffer(0)] + [g.buffer(8.0 + 1.0, cap_style=1) for g in _ap if g.length > 0]).buffer(1.0, join_style=2).buffer(-1.0, join_style=2)
fp_ring = [to_ll(p) for p in list(_fp.exterior.coords)[:-1]]
fp_ring = fp_ring + [fp_ring[0]]

# --- The approaches, carried to grade (Nov. 29) ---
# Past the deck's ends the road stays raised and splits into ramps; each is
# walked along the City street centerlines to where it's back at grade
# (scripts/50_landmark_measure.py --approaches, dossier_lib.approach_decks).
# The decks had stopped about 30-40 m up, beside a photo road that didn't
# meet them
APPROACHES = approach_decks(slug, m, {"s0": {"width_m": ft(52, 6), "lanes": 4, "top_navd88_m": knots[0][1]},
                                      "s1": {"width_m": ft(52, 6), "lanes": 4, "top_navd88_m": knots[-1][1]}},
                            0.972, "concrete")
fp_ring = with_approaches(fp_ring, APPROACHES, to_m, to_ll)  # the approach decks' corridors too

d = {
 "slug": slug, "name": "George C. Platt Memorial Bridge", "wikidata": "Q5537572", "kit": "bridge_spans",
 "about": ("Penrose Avenue (PA 291) over the Schuylkill near its mouth (Modjeski & Masters; opened Sept. 12, 1951): a "
           "three-span steel cantilever through truss, Warren with verticals, with a 680 ft main span and 135 ft of "
           "navigation clearance, on long plate-girder approaches. The top chord rises in one hump over all three "
           "spans; near the main piers the trusses also reach below the deck, so arch-shaped openings show under it. "
           "Modeled: the truss and deck inside the OSM bridge outline and the girder approaches on their two-column "
           "bents out to 450 m from the index point (the review spot's edge), all on the 2022 LiDAR; the approaches "
           "come down to grade about 1.1 km out, beyond that."),
 "footprint": {"polygon": fp_ring, "source": OSMW.format(OUTLINE),
               "note": f"With the approach decks' corridors (each path buffered by half its width plus 2 m, dossier_lib.with_approaches). OSM way {OUTLINE} (man_made=bridge, bridge:structure=truss, ODbL), the truss spans, joined with the modeled approaches: the path past the outline buffered to half the deck width plus 1 m.",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE, 320091377, 320091379, 1423180641, 49863885, 49863886, 320091381, 320091382]}},
 "dims": {
  "main_span_m": feet(680, 0, WIKI, "Wikipedia infobox; the NBI gives 680.1 ft (" + NBI + ") and bridgestunnels 680 ft (" + BT + ")."),
  "clearance_m": feet(135, 0, CP3, "NOAA Coast Pilot 3, ch. 6, 'Structures across Schuylkill River': 135 ft vertical, 339 ft horizontal; 'Clearances are referenced to Mean High Water.'"),
  "total_length_m": feet(8780, 0, WIKI, "With the approaches; CEG agrees (" + CEG + "), bridgestunnels says 8,730 ft."),
  "deck_width_m": feet(52, 6, NBI, "NBI deck width. Wikipedia and bridgestunnels give 48 ft (probably the roadway), CEG 53 ft. Chosen because it fits between the truss lines the LiDAR puts about 17.25 m apart; the LiDAR's 22 m overall includes walkways outside the trusses, which aren't modeled."),
  "deck_mid_navd88_m": lidar(deck_at[205.0], "m NAVD88", slug, "deck median at mid-span (s 205 m along the outline's long axis)"),
  "truss_top_mid_navd88_m": lidar(top[205.0], "m NAVD88", slug, "top chord at mid-span, the bin maximum"),
  "span_count": src(3, "main spans", NBI, "NBI: '3 main spans'; bridgestunnels: 'three-span cantilever truss and 65 plate girder spans'."),
 },
 "colors": {
  **road_colors(),
  "steel": {"rgb": [58, 104, 158], "estimate": True, "method": "none",
            "reason": "The truss's paint since the 2011-14 rehabilitation: 'a clearer medium blue' (research notes, from an October 2014 aerial that is CC BY-SA and so viewed for color only); the tone is our pick. The usable reference photo (Davidt8, 2010, public domain) shows the older pale powder blue, which sampled [146, 150, 137] and vanished over the dark deck in the first deck-fix drawing."},
  "steel_shade": photo_color(slug, "0_wikimedia_commons.jpg", (250, 470, 400, 600), PHOTO, "Truss and deck steel in shade, west side span"),
  "concrete": photo_color(slug, "0_wikimedia_commons.jpg", (1120, 440, 1170, 700), PHOTO, "Sunlit approach bent (pale tan concrete; warm evening light)"),
 },
 "kit_params": {
  "path": src(path, "lon, lat", OSMW.format(OUTLINE),
              "West end first: the midline of Penrose Avenue's westbound and eastbound approach carriageways (OSM ways 320091382 and 49863886 west, 320091381 and 49863885 east; ODbL), every 10 m out to 450 m from the index point, joined to the long axis of the OSM bridge outline's minimum rectangle over the truss."),
  "datum_navd88_m": src(0.972, "m NAVD88", NOAA, "Mean high water, NOAA station 8545240 Philadelphia (MHW 3.082 m minus NAVD88 2.110 m), the datum of the v18 bridges (config/bridge_structures.json) and of the Coast Pilot's clearance."),
  "ground_knots": src(ground, "[s m along path, ground m NAVD88]", PASDA,
                      f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json). Over the truss, the 'path' bins of OSM way {OUTLINE}, which walk the outline's rim: each 10 m bin's median classified ground, placed on the deck's axis and averaged across the two edges per 5 m (rim_ground() in this script); bins with no ground returns (water, or hidden under the deck) take the datum, so over the river the scene's zero stays the datum. On the approaches, the carriageways' path bins (approach_bins()), both carriageways averaged per 10 m; bins with no ground median there are skipped (on land they're cells hidden under the deck)."),
  "deck": {
   "s0_m": est(0.0, "m along path", "The path's west end, 450 m from the index point: the review spot's edge, reached before the approach comes down to grade (the deck is still about 30 m up there)."),
   "s1_m": est(round(PATH_L, 1), "m along path", "The path's east end, 450 m from the index point, as at the west end."),
   "width_m": "deck_width_m",
   "thickness_m": est(THICK, "m", "Floor beams and slab; not published. The roadway's 17.5 ft overhead clearance (Wikipedia infobox) is inside the truss, so this only sets the deck's side face."),
   "step_m": est(10.0, "m", "Deck boxes 10 m long, the profile's bin length."),
   "knots": src(knots, "[s m along path, deck top m NAVD88]", PASDA,
                f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json). Over the truss, way {OUTLINE}'s 10 m bin medians, bins at s 5 and 15 m (mixing the ramp below) dropped, each bin's s projected from the profile's corner-to-corner line onto the path: 39.5 m at the truss ends, 44.2 m at mid-span; with 135 ft of clearance above MHW plus the floor system, that fits. On the approaches, the carriageways' path-bin medians, both averaged per 10 m (approach_bins()): the deck falls about 3 m per 100 m."),
   "color": "steel_shade",
   "top_color": "asphalt",
   "smooth_top": True,
   "lanes": road_lanes(src(4, "lanes", WIKI, "'4 lanes of PA 291', divided by a center barrier since 1967 (Wikipedia, Gribblenation)."),
                       src(14.63, "m", WIKI, "48 ft roadway (Wikipedia; bridgestunnels: '48 feet'); the NBI's 52.5 ft is the deck width."), median=True),
  },
  "approaches": APPROACHES,
  "piers": [],
  "boxes": bents + [
   # The main piers: twin concrete columns under the truss's lowest point
   {"s_m": est(round(s, 1), "m along path", "The main piers: a 680 ft main span centered on the top chord's peak (s 205 m) puts them at about s 101 and 309 m; the river (no LiDAR returns) runs from about s 100 to 305 m and one pier stands at the bank (research notes)."),
    "offset_m": est(off, "m", "Twin concrete columns (Davidt8 photo, research notes), one under each truss line (about 8.6 m off the axis)."),
    "along_m": est(5.0, "m", "Column size along the deck; not published, scaled loosely from the Davidt8 photo against the 17.5 ft roadway clearance."),
    "across_m": est(5.0, "m", "Column size across the deck; not published, as along."),
    "z0_navd88_m": est(0.0, "m NAVD88", "From the water (the kit clamps to the datum)."),
    "z1_navd88_m": est(round(deck_at[205.0] - 15.0, 1), "m NAVD88", "Up to the bottom chord's low point, about 15 m under the deck (bottom_knots)."),
    "color": "concrete"}
   for s in (p_w, p_e) for off in (8.6, -8.6)
  ],
  "spans": [
   {"type": "truss", "s0_m": est(round(a_, 1), "m along path", why), "s1_m": est(round(b_, 1), "m along path", why),
    "panels": est(n, "panels", f"Not published; panels of about {PANEL:.0f} m, near the 40-45 ft panels the Warren web reads in the Davidt8 photo."),
    "pattern": "warren_v",
    "top_knots": est([[round(s_axis(s), 1), above(s)] for s in sorted(top) if s_axis(s) >= a_ - 6 and s_axis(s) <= b_ + 6],
                     "[s m along path, m above the deck top]",
                     "The top chord over the deck: each LiDAR bin's maximum minus its median (the deck), the 137.9 m noise spike at s 85 m dropped. About 2 m at the truss ends, 10-12 m over the main piers, 17.3 m at mid-span: one hump (research notes)."),
    "bottom_knots": est(bk, "[s m along path, m above the deck top]",
                        "Bottom chord: at deck level at mid-span and at the outer ends, curving down to about 15 m under the deck at the main piers, where the Davidt8 photo shows arch-shaped openings under the deck reaching about a third of the way down to the pier bases (deck about 44 m above water). Not published; low confidence."),
    "offset_m": est(8.6, "m", "Half the LiDAR's truss-line spacing (top chords about 17-17.5 m apart center to center, research notes)."),
    "chord_r_m": est(0.9, "m", "Chords drawn 1.8 m thick: built-up chords are about 1.2 m deep in the photos, widened because at 1.2 m the truss was mostly lost over the dark deck in the deck-fix drawing (Nov. 29)."),
    "web_r_m": est(0.55, "m", "Web members drawn 1.1 m thick, widened from 0.7 m for the same reason (1 m rule)."),
    "top_struts": True, "color": "steel"}
   for a_, b_, n, why, bk in (
       (t0, p_w, int(round((p_w - t0) / PANEL)), "West side span: from the truss's west end on the LiDAR (s about 10 m) to the west main pier.",
        [[t0, 0.0], [round((t0 + p_w) / 2, 1), -4.0], [round(p_w, 1), -15.0]]),
       (p_w, p_e, int(round(main / PANEL)), "Main span, 680 ft between the main piers.",
        [[round(p_w, 1), -15.0], [round((p_w + mid) / 2, 1), -4.0], [mid, 0.0], [round((mid + p_e) / 2, 1), -4.0], [round(p_e, 1), -15.0]]),
       (p_e, t1, int(round((t1 - p_e) / PANEL)), "East side span: from the east main pier to the truss's east end on the LiDAR (s about 410 m).",
        [[round(p_e, 1), -15.0], [round((p_e + t1) / 2, 1), -4.0], [t1, 0.0]]),
   )
  ],
 },
 "credits": [ODBL, LIDAR_CREDIT,
             "Designer: Modjeski & Masters (" + BT + ")",
             "Reference photo: Davidt8, 2010, public domain, " + PHOTO],
 "review": {"open_questions": [
   "The approaches past the deck's ends follow the City street centerlines at their LiDAR heights to grade; their widths, lanes and piers are estimates (dossier_lib.approach_decks).",
   "Side-span lengths, panel count and the truss depth below the deck at the piers aren't published; all are estimates.",
   "Paint: the reference photo is from 2010, before the 2011-14 repaint; the model uses a medium blue we picked from the research's description of the new paint (seen only in a CC BY-SA aerial). A public-domain or CC BY photo after 2014 would let us sample it.",
   "Truss members are drawn thicker than real (chords 1.8 m, webs 1.1 m) so they survive the drawing.",
   "Width: 48, 52.5 or 53 ft in writing; the model uses the NBI's 52.5 ft deck between the trusses.",
   "Main piers are drawn as twin columns to the bottom chord's low point; their real size isn't published.",
   "Approach bent spacing (30 m) and column sizes are estimates; the span count conflicts (65 or 90).",
   "The approaches are modeled only to the review spot's edge (450 m from the index point), where the deck is still about 30 m up; they reach grade about 1.1 km out."]},
}
write(d)
