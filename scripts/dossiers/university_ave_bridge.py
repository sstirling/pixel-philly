"""Builds config/landmarks/university_ave_bridge.json (see dossier_lib.py for how and why).

The University Avenue Bridge over the Schuylkill, kit bridge_spans: a
double-leaf simple-trunnion bascule (drawn closed, as deck) between two
limestone bascule piers, with two girder approach spans at each end and two
towers on the upstream (east) side. Its girders are all below the deck, so
there is no truss.

Usage: uv run python scripts/dossiers/university_ave_bridge.py
"""
import json
import math

import numpy as np
from dossier_lib import *

slug = "university_ave_bridge"
m = measure(slug)
HAER = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa3600/pa3674/data/pa3674data.pdf"
HAER_N = "HAER PA-503 data pages (Helen P. Ross, 1998, rev. Justin M. Spivey, 2001)"
WIKI = "https://en.wikipedia.org/w/index.php?title=University_Avenue_Bridge&action=raw"
CP3 = "https://nauticalcharts.noaa.gov/publications/coast-pilot/files/cp3/CPB3_C06_WEB.pdf"
NOAA = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8545240/datums.json?units=metric"
PHOTO1 = "https://commons.wikimedia.org/wiki/File:Bascule_span_and_towers,_from_NNW._-_University_Avenue_Bridge,_Spanning_Schuylkill_River_at_University_Avenue_(State_Route_3003),_Philadelphia,_Philadelphia_County,_PA_HAER_PA,51-PHILA,730-3.tif"
PHOTO2 = "https://commons.wikimedia.org/wiki/File:University_Avenue_bridge_crossing_the_Schuylkill_River_in_Philadelphia_-_DPLA_-_5f8c101895b147d58657165232feee55.jpg"
NOTES = "research notes (research_batch5_platt_university_connecting.md, Nov. 28, 2026)"
OUTLINE = 658846572

osm = {e["id"]: e for e in json.loads((REPO / "data" / "raw" / "landmarks_osm.json").read_text())["elements"]
       if e["type"] == "way" and "geometry" in e}
ring = [[q["lon"], q["lat"]] for q in osm[OUTLINE]["geometry"]]
prof = next(p for p in m["profiles"] if p["osm_way"] == OUTLINE)

# The research notes give positions in the measured way's terms: s along its
# profile line from its first (north) end, t across it, positive to the left
# (east). The bridge's axis is skewed about 7 degrees from that line: the two
# towers' LiDAR centers (s 66.8, t 17.7 and s 106.2, t 12.8) and the deck's
# LiDAR edges (s 85: t -10 to +13; s 120: t -15 to +8) both fall off by
# about 0.124 m in t per m in s. Tower centers sit 14.4 m east of the deck's
# center line (half the 73 ft deck plus half the ~6.5 m tower), which puts the
# center line at t = 3.3 at s 66.8.
to_m, to_ll = (lambda c: (lambda p: ((p[0] - c[0]) * 111320 * math.cos(math.radians(c[1])), (p[1] - c[1]) * 110540.0),
                           lambda p: [round(c[0] + p[0] / (111320 * math.cos(math.radians(c[1]))), 7), round(c[1] + p[1] / 110540.0, 7)]))(prof["ends"][0])
e0, e1 = np.array(to_m(prof["ends"][0])), np.array(to_m(prof["ends"][1]))
Lw = prof["length_m"]
uw = (e1 - e0) / np.linalg.norm(e1 - e0)
vw = np.array([-uw[1], uw[0]])
SKEW = -0.1244
t_of = lambda s: 3.3 + (s - 66.8) * SKEW
way_pt = lambda s, t: e0 + uw * s + vw * t
A, B = way_pt(0.0, t_of(0.0)), way_pt(Lw, t_of(Lw))
path = [to_ll(A), to_ll(B)]
scale = float(np.linalg.norm(B - A)) / Lw  # path meters per way meter
S = lambda s_way: round(s_way * scale, 2)

# HAER's layout, north to south, placed on the towers: bascule pier centers
# at the towers (s 66.8 and 106.2, 39.4 m apart; HAER's figures put them
# 130 ft = 39.6 m apart), 30 ft piers, 188 ft of approaches each side
PIER = ft(30)
APP = ft(188)
pn, ps = 66.8, 106.2
abut_n, abut_s = pn - PIER / 2 - APP, ps + PIER / 2 + APP
mid_n, mid_s = abut_n + APP / 2, abut_s - APP / 2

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


UP = (B - A) / np.linalg.norm(B - A)
ground = rim_ground(prof, ring, to_m, A, UP, 0.972)

knots = [[S(x["s_m"]), x["median_m"]] for x in prof["bins"] if x["median_m"] is not None]
deck_mid = next(x["median_m"] for x in prof["bins"] if x["s_m"] == 85.0)
E_POS = "Positions in the research notes' LiDAR blobs, converted to the deck's center line."
d = {
 "slug": slug, "name": "University Avenue Bridge", "wikidata": "Q7894519", "kit": "bridge_spans",
 "about": ("University Avenue over the Schuylkill between Grays Ferry and University City (city engineers John A. "
           "Vogelson and Stephen H. Noyes, architect Paul Philippe Cret; built 1927-33): a double-leaf simple-trunnion "
           "bascule over a 100 ft channel between Indiana limestone piers, with two girder approach spans at each end, "
           "536 ft long and 73 ft wide. Two limestone towers, plain shafts under an octagonal colonnade and a drum, rise "
           "from the upstream (east) side of the bascule piers; on the downstream (west) side each pier has a sidewalk "
           "recess with two square lantern columns. Modeled with the leaves down, as the LiDAR caught them."),
 "footprint": {"polygon": ring, "source": OSMW.format(OUTLINE),
               "note": f"OSM way {OUTLINE} (man_made=bridge, ODbL).",
               "replaces": {"li_footprint_ids": [], "osm_ways": [OUTLINE, 12144161, 658846573]}},
 "dims": {
  "total_length_m": feet(536, 0, HAER, HAER_N + ", p. 4: 'bringing the bridge's total length to 536'-0\"'. Wikipedia agrees (" + WIKI + ")."),
  "deck_width_m": feet(73, 0, HAER, HAER_N + ", p. 5: 'overall width is 73'-0\", consisting of a 54'-0\" roadway with 9'-6\" sidewalks.' Wikipedia's 100 ft is contradicted by the LiDAR (about 23 m)."),
  "channel_clear_m": feet(100, 0, HAER, HAER_N + ", p. 3: 'a clear channel of 100'-0\"'; the Coast Pilot agrees (" + CP3 + ")."),
  "approaches_each_m": feet(188, 0, HAER, HAER_N + ", p. 4: 'From face of abutment to face of bascule pier, the approaches measure 188'-0\", divided into two equal spans by an intermediate pier.'"),
  "clearance_closed_m": feet(32, 0, CP3, "Coast Pilot 3, above mean high water; HAER p. 3 gives 30 ft."),
  "leaf_length_m": feet(60, 1, HAER, HAER_N + ", p. 3: four riveted plate girders per leaf, each 60'-1\" long."),
  "deck_mid_navd88_m": lidar(deck_mid, "m NAVD88", slug, "deck median over the bascule (s 85 m along the measured line)"),
 },
 "colors": {
  **road_colors(),
  "limestone": {"rgb": [196, 189, 172], "estimate": True, "method": "none",
                "reason": "Indiana limestone (HAER p. 7) reads light gray to cream-buff in the photos the research viewed; the license-OK photos (HAER, 1999) are black and white, so this tone is our pick."},
  "girder": {"rgb": [200, 200, 194], "estimate": True, "method": "none",
             "reason": "Girder fascias read pale gray to off-white (research notes); no license-OK color photo, so our pick."},
 },
 "kit_params": {
  "path": est(path, "lon, lat",
              "The deck's center line: the measured OSM way's line turned about 7 degrees to the bridge's axis, which the two towers' and the deck edges' LiDAR positions both give (" + NOTES + ")."),
  "datum_navd88_m": src(0.972, "m NAVD88", NOAA, "Mean high water, NOAA station 8545240 Philadelphia (MHW 3.082 m minus NAVD88 2.110 m), the datum of the v18 bridges (config/bridge_structures.json) and of the Coast Pilot's clearance."),
  "ground_knots": src(ground, "[s m along path, ground m NAVD88]", PASDA,
                      f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, the 'path' bins of OSM way {OUTLINE}, which walk the outline's rim): each 10 m bin's median classified ground, placed on the deck's axis and averaged across the two edges per 5 m (rim_ground() in this script). Bins with no ground returns (water, or hidden under the deck) take the datum, so over the river the scene's zero stays the datum."),
  "deck": {
   "s0_m": est(0.0, "m along path", "The OSM bridge outline's north end, on the north abutment (its face is 188 ft north of the north bascule pier, HAER), where the deck meets the bank's ground."),
   "s1_m": est(round(float(np.linalg.norm(B - A)), 1), "m along path", "The outline's south end, on the south abutment (HAER: 536 ft between the abutment faces)."),
   "width_m": "deck_width_m",
   "thickness_m": est(2.0, "m", "Girders and deck: the LiDAR deck over the bascule (12.8 m NAVD88) less mean high water (0.97 m) and the 32 ft (9.75 m) closed clearance."),
   "step_m": est(9.0, "m", "Deck boxes about 9 m long."),
   "knots": src(knots, "[s m along path, deck top m NAVD88]", PASDA,
                f"Measured (scripts/50_landmark_measure.py, output/landmarks/measure/{slug}.json, way {OUTLINE}): the 10 m bin medians (11.6 m at the ends, 12.8 m over the bascule), s scaled from the measured line to the path."),
   "color": "girder",
   "top_color": "asphalt",
   # One continuous sloped top: the deck runs down to grade at both ends,
   # and its 9-10 m boxes stepped there like stairs (Nov. 29)
   "smooth_top": True,
   "lanes": road_lanes(src(4, "lanes", HAER, "'It carries four lanes of University Avenue (State Route 3003) and two sidewalks' (HAER p. 2)."),
                       src(16.46, "m", HAER, "'a 54'-0\" roadway with 9'-6\" sidewalks' (HAER p. 5).")),
  },
  "piers": [
   {"s_m": est([S(pn), S(ps)], "m along path", "Bascule piers centered on the towers (LiDAR, s 66.8 and 106.2 m); HAER's figures put their centers 130 ft (39.6 m) apart, the LiDAR 39.4 m."),
    "along_m": est(round(PIER, 2), "m", "30 ft each: 536 ft less two 188 ft approaches less the 100 ft channel, split between the two piers (HAER figures)."),
    "across_m": est(36.0, "m", "From the west lantern recess (columns about 17 m west of the center line) to the east tower (about 18 m east), LiDAR blobs in the research notes."),
    "color": "limestone"},
   {"s_m": est([S(abut_n - 2.0), S(abut_s + 2.0)], "m along path", "The abutments: 4 m of limestone behind each abutment face, which stands 188 ft from its bascule pier (HAER p. 4)."),
    "along_m": est(4.0, "m", "The abutment's face wall, drawn 4 m deep; not published."),
    "across_m": est(24.0, "m", "The 73 ft deck plus about 0.8 m each side."),
    "color": "limestone"},
   {"s_m": est([S(mid_n), S(mid_s)], "m along path", "Intermediate piers halfway along each 188 ft approach (HAER p. 4)."),
    "along_m": est(3.0, "m", "Plain round-nosed limestone piers in the HAER photos; no size published."),
    "across_m": est(24.0, "m", "The 73 ft deck plus about 0.8 m each side."),
    "color": "limestone"},
  ],
  "boxes": (
   [{"s_m": est(S(s), "m along path", "Tower center on the LiDAR (research notes): cells over 16.5 m NAVD88."),
     "offset_m": est(14.4, "m east of the center line", "Half the 73 ft deck plus half the tower; the towers stand just outside the east deck edge (HAER p. 7: 'rising from the upstream (east) side of the bascule piers')."),
     "along_m": est(6.0, "m", "The towers' part above 16.5 m measures about 6 by 6.5-7 m on the LiDAR (research notes)."),
     "across_m": est(6.75, "m", "As along: about 6.5-7 m on the LiDAR."),
     "z0_navd88_m": est(0.0, "m NAVD88", "From the pier at the water (the kit clamps to the datum)."),
     "z1_navd88_m": est(23.8, "m NAVD88", "Tower tops on the LiDAR, about 11 m above the deck (research notes)."),
     "color": "limestone"} for s in (pn, ps)]
   + [{"s_m": est(S(s), "m along path", "Lantern columns in the west sidewalk recesses, in pairs about 3.5-4 m apart; LiDAR blobs at s 60-65.5 and 99-105 m (research notes)."),
       "offset_m": est(-16.9, "m (west of the center line)", "The blobs at t about -13 (s 60-65.5) and -18 (s 99-105), relative to the skewed center line. " + E_POS),
       "along_m": est(1.2, "m", "Square limestone columns (HAER p. 8); drawn 1.2 m (the 1 m rule), size not published."),
       "across_m": est(1.2, "m", "Square columns: the same 1.2 m as along the deck."),
       "z0_navd88_m": est(0.0, "m NAVD88", "On the pier."),
       "z1_navd88_m": est(19.9, "m NAVD88", "Column tops with their lanterns on the LiDAR, about 7 m above the deck (research notes)."),
       "color": "limestone"} for s in (61.0, 64.6, 100.2, 103.8)]
  ),
  "spans": [],
  "leaves": "The bascule's leaves are four plate girders below the deck (HAER p. 3), drawn closed as deck; nothing stands above it.",
 },
 "credits": [ODBL, LIDAR_CREDIT,
             "Historic American Engineering Record PA-503 (public domain): " + HAER,
             "Reference photo (recommended pick, not yet in the manifest): Jet Lowe, HAER PA-503-3, 1999, public domain, " + PHOTO1,
             "Reference photo (west face, alternate): Stanley Elmore Stady, public domain, " + PHOTO2],
 "review": {"open_questions": [
   "No license-OK color photo: limestone and girder tones are estimates.",
   "Closed clearance 30 ft (HAER) vs. 32 ft above MHW (Coast Pilot).",
   "Operator's house: southeast tower (HAER text) vs. north tower (HAER photo captions); both towers are drawn alike.",
   "Tower plan and height and pier sizes come from the LiDAR or are derived; the towers' colonnade and drum aren't modeled (under the 1 m rule at this height they'd read as the shaft).",
   "Reference photo: pick one for the manifest (HAER PA-503-3 recommended)."]},
}
write(d)
