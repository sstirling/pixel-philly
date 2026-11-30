"""Builds config/landmarks/baptist_temple.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". The Baptist Temple (Thomas P. Lonsdale,
1889-91), now Temple University's Performing Arts Center, on the east side
of Broad Street at Berks: a Romanesque hall of rock-faced stone, 107 by 150
ft (Burdette, 1894), its west front between two square towers capped by
egg-shaped copper domes, with the great half-rose window over a five-arch
arcade and a stone gable above.

HABS made no measured drawings (photos only), and Burdette gives only the
plan, the dome top (90 ft from the sidewalk) and the balcony (60 ft). So the
massing is traced on the LiDAR in the footprint's own axes (dossier_lib
lidar_axes_grid and lidar_wing; s along the 150 ft length, positive toward
Broad Street; t across, positive toward the south): a basilica section, a
nave gable (ridge about 24.3 m) with lean-to aisles, a cross gable behind
the towers, and the two towers with their domes. All heights are LiDAR
heights above the ground ring (one datum); Burdette's 90 ft and the
photo-scaled front details are recorded against it. The front's openings
are scaled from HABS photo PA-6662-2 (research notes), labeled estimates.
The south side abuts the old College Hall ("Barrack Hall"), so it gets no
paint.

Usage: uv run python scripts/dossiers/baptist_temple.py
"""
import numpy as np

from dossier_lib import *

slug = "baptist_temple"
m = measure(slug)
BUR = "https://archive.org/download/cu31924029452897/cu31924029452897_djvu.txt"
BUR_N = "Robert J. Burdette, The Modern Temple and Templars (1894), public domain"
HABS = "https://www.loc.gov/item/pa3817/?fo=json"
PH2 = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa3800/pa3817/photos/213258pu.tif"
PH16 = "https://tile.loc.gov/storage-services/service/pnp/habshaer/pa/pa3800/pa3817/color/215087cv.jpg"
TEMPLE07 = "https://now.temple.edu/news/2007-09-05/celebrating-baptist-temple"
SC = ("scaled from HABS photo PA-6662-2 (Joseph Elliott, 2000, public domain; " + PH2 + "), a near-frontal view set to Burdette's "
      "107 ft width and checked against his 60 ft balcony (research notes); facade-plane elements only, about +-3%")
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in the L&I footprint's axes "
        "(s toward Broad Street, t toward the south; scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")
HREC = ("Measured: the {} of the {}'s median height profile across its ridge, above the ground ring "
        "(scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m from the edges).")

li = outline(m, "li", 329708)
ring = li["ring"]
G = lidar_axes_grid(m, ring, pad_m=2.0)
ss, tt, Z = G
SS, TT = np.meshgrid(ss, tt)


def box(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def at(s, t):
    (cx, cy), u, L, W, to_m, to_ll = axes_m(ring)
    v = (-u[1], u[0])
    return to_ll((cx + u[0] * s + v[0] * t, cy + u[1] * s + v[1] * t))


def wh(value, what, name):
    return src(round(value, 2), "m above ground", PASDA, HREC.format(what, name))


# Rectangles (s0, s1, t0, t1), read off the LiDAR grid
FRONT, REAR = 23.0, -22.5                 # Broad Street face, rear wall
NAVE_T = (-7.0, 10.5)                     # the nave between the clerestory steps
N_AISLE_T, S_AISLE_T = (-15.4, -7.0), (10.5, 16.4)
CROSS_S = (8.5, 13.5)                     # the cross gable behind the towers
TOWER_S = (15.0, FRONT)
N_TOWER_T, S_TOWER_T = (-15.4, -7.6), (9.0, 16.4)

nave = lidar_wing(G, REAR + 2, CROSS_S[0], *NAVE_T, "s")
naisle = lidar_wing(G, REAR + 2, CROSS_S[0], N_AISLE_T[0], -8.0, "s")
saisle = lidar_wing(G, REAR + 2, CROSS_S[0], 11.0, S_AISLE_T[1], "s")
cross = lidar_wing(G, *CROSS_S, -15.4, 16.4, "t")


def tower(tspan):
    """The tower's wall top (median of its cells away from the dome) and the
    dome's center and top (the tallest cells)."""
    sel = (SS >= TOWER_S[0]) & (SS <= TOWER_S[1] - 0.5) & (TT >= tspan[0]) & (TT <= tspan[1])
    z = np.where(sel, Z, np.nan)
    top = np.nanmax(z)
    peak = sel & (Z >= top - 0.6)
    sc, tc = float(SS[peak].mean()), float(TT[peak].mean())
    walls = sel & (np.hypot(SS - sc, TT - tc) > 3.6)
    return float(np.nanmedian(Z[walls])), (sc, tc), float(np.nanpercentile(Z[peak], 50))


n_wall, n_c, n_top = tower(N_TOWER_T)
s_wall, s_c, s_top = tower(S_TOWER_T)
TREC = ("Measured: the {} tower's {} on the LiDAR grid (PASDA 7154, scripts/dossiers/dossier_lib.py lidar_axes_grid): {}; "
        "above the ground ring.")
ARCH = dict(shape="arch")

d = {
 "slug": slug, "name": "Baptist Temple (Temple University)", "wikidata": "Q131404802", "kit": "church",
 "about": ("The Baptist Temple (Thomas P. Lonsdale, 1889-91), Russell Conwell's church and now Temple University's Performing "
           "Arts Center: 'a building of hewn stone' (Burdette) 107 by 150 ft on Broad Street at Berks. Its west front stands "
           "between two square towers under egg-shaped copper domes, with the stained-glass half-rose window over a five-arch "
           "arcade and a stone gable above; behind it the hall is a basilica section, a nave gable with lean-to aisles and a "
           "cross gable. Massing traced on the LiDAR; front openings scaled from a HABS photo."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 329708 (the Temple), about 47.9 x 32.8 m; OSM way 181926832 outlines the same building.",
               "replaces": {"li_footprint_ids": [329708], "osm_ways": [181926832]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 329708"),
  "length_m": feet(150, 0, BUR, BUR_N + ", p. 206: 'The clear dimensions are 107 by 150 feet.'"),
  "width_m": feet(107, 0, BUR, BUR_N + ", p. 206 (the 107 ft along Broad). The L&I outline: 32.8 m."),
  "nave_eave_m": wh(nave["eave"], "mean of the two long edges", "nave"),
  "nave_ridge_m": wh(nave["ridge"], "top", "nave"),
  "n_aisle_low_m": wh(naisle["lo_edge"], "outer (north) edge", "north aisle"),
  "n_aisle_high_m": wh(naisle["hi_edge"], "inner edge, at the clerestory step", "north aisle"),
  "s_aisle_low_m": wh(saisle["hi_edge"], "outer (south) edge", "south aisle"),
  "s_aisle_high_m": wh(saisle["lo_edge"], "inner edge, at the clerestory step", "south aisle"),
  "cross_eave_m": wh(cross["eave"], "mean of the two edges", "cross gable"),
  "cross_ridge_m": wh(cross["ridge"], "top", "cross gable"),
  "n_tower_top_m": src(round(n_wall, 2), "m above ground", PASDA, TREC.format("north", "wall top", "the median of its cells more than 3.6 m from the dome's center")),
  "s_tower_top_m": src(round(s_wall, 2), "m above ground", PASDA, TREC.format("south", "wall top", "the median of its cells more than 3.6 m from the dome's center")),
  "n_dome_top_m": src(round(n_top, 2), "m above ground", PASDA, TREC.format("north", "dome top", "the median of its cells within 0.6 m of its highest")),
  "s_dome_top_m": src(round(s_top, 2), "m above ground", PASDA, TREC.format("south", "dome top", "the median of its cells within 0.6 m of its highest")),
  "height_total_m": src(round(max(n_top, s_top), 2), "m above ground", PASDA,
                        TREC.format("taller", "dome top", "the LiDAR's own datum. Burdette p. 206: 'From the sidewalk to the top of the dome is 90 feet' "
                                    "(27.4 m); the difference is probably the datum (the ground ring's median against Broad Street's sidewalk) "
                                    "plus the finial; see review")),
  "dome_d_m": est(6.4, "m", "About 21 ft: 19.5 ft at the facade's scale in HABS photo PA-6662-2, larger since the domes stand back from the facade (research notes, 20-23 ft); the LiDAR cells within 1.5 m of the top span about 5 m."),
  "rose_d_m": est(8.8, "m", "The half-rose window's tracery about 29 ft across, " + SC + "."),
  "rose_spring_m": est(9.8, "m", "Its spring line about 32 ft above the sidewalk, " + SC + "."),
  "rose_crown_m": est(14.4, "m", "Its crown about 47 ft, " + SC + "."),
  "archivolt_w_m": est(1.35, "m", "The stone archivolt ring: about 38 ft across outside, so (38 - 29) / 2 ft each side, " + SC + "."),
  "string_course_m": est(8.2, "m", "The ground story's string course, the top of the arcade zone, about 27 ft, " + SC + "."),
 },
 "colors": {
  "stone": {"rgb": [178, 168, 148], "estimate": True, "method": "report",
            "reason": "Rock-faced 'Chester County stone' (WHYY), light gray with a warm buff cast in HABS color photo PA-6662-16 (" + PH16 + "; research notes); our pick."},
  "trim": {"rgb": [206, 198, 180], "estimate": True, "method": "report", "reason": "The smooth-dressed trim, lighter than the ashlar (same photo); our pick."},
  "copper": {"rgb": [104, 150, 132], "estimate": True, "method": "report",
             "reason": "The domes' blue-green verdigris in the 2000 color photo (research notes); a 2017 photo may show them darker, unconfirmed. Our pick."},
  "glass": {"rgb": [62, 54, 66], "estimate": True, "method": "report", "reason": "The stained-glass half-rose window and arcade openings in daylight, dark; our pick."},
  "window": {"rgb": [48, 46, 50], "estimate": True, "method": "report", "reason": "Dark openings; our pick."},
  "roof": aerial_color(m, "li", 329708, "The hall's roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": est(box(REAR, FRONT, *NAVE_T), "lon, lat", WREC.format(REAR, FRONT, *NAVE_T)),
    "eave_m": "nave_eave_m", "wall_color": "stone",
    "roof": {"form": "gable", "ridge_m": "nave_ridge_m", "axis": "long", "color": "roof", "gable_color": "stone"},
    "facade": {"bay_m": est(3.4, "m", "The five-arch arcade across the 17.5 m between the towers (HABS photo PA-6662-2: window, door, window, door, window)."),
               "window_color": "glass",
               "rows": [{"t0_m": est(1.0, "m", "The arcade's openings over the steps: doors about 7.3 ft wide to 19.5 ft, windows 4.7 ft from 8.4 to 18.3 ft, "
                                               "drawn alike, " + SC + "."),
                         "t1_m": est(5.8, "m", "Same scaling."), "width_m": est(1.8, "m", "Between the doors' and the windows' widths, same scaling."), **ARCH}],
               "min_len_m": est(15.0, "m", "The front and the long walls (the arcade on the long walls falls behind the aisles).")}},
   {"type": "block", "outline": est(box(FRONT, FRONT + 0.3, *NAVE_T), "lon, lat", "A 0.3 m slab on the front between the towers, carrying the half-rose window (a facade that paints only the 17.5 m front)."),
    "z0_m": "string_course_m", "eave_m": "nave_eave_m", "wall_color": "stone", "roof": {"form": "flat", "color": "stone"},
    "facade": {"bay_m": est(17.0, "m", "One window centered on the front."), "window_color": "glass",
               "rows": [{"t0_m": est(round(9.8 - 8.2, 2), "m", "rose_spring_m above the slab's base at string_course_m."),
                         "t1_m": est(round(14.4 - 8.2, 2), "m", "rose_crown_m above the slab's base."), "width_m": "rose_d_m", **ARCH}],
               "surround": {"width_m": "archivolt_w_m", "color": "trim"},
               "min_len_m": est(15.0, "m", "The front only.")}},
   {"type": "block", "outline": est(box(REAR, TOWER_S[0], *N_AISLE_T), "lon, lat", WREC.format(REAR, TOWER_S[0], *N_AISLE_T)),
    "eave_m": "n_aisle_low_m", "wall_color": "stone",
    "roof": {"form": "shed", "ridge_m": "n_aisle_high_m", "color": "roof",
             "rise_deg": est(bearing_across(ring, 1.0), "degrees", "Toward the nave (south), the footprint's cross axis (dossier_lib.bearing_across).")}},
   {"type": "block", "outline": est(box(REAR, TOWER_S[0], *S_AISLE_T), "lon, lat", WREC.format(REAR, TOWER_S[0], *S_AISLE_T)
                                    + " Its south wall abuts the old College Hall, so it gets no paint."),
    "eave_m": "s_aisle_low_m", "wall_color": "stone",
    "roof": {"form": "shed", "ridge_m": "s_aisle_high_m", "color": "roof",
             "rise_deg": est(bearing_across(ring, -1.0), "degrees", "Toward the nave (north), the footprint's cross axis.")}},
   {"type": "block", "outline": est(box(*CROSS_S, -15.4, 16.4), "lon, lat", WREC.format(*CROSS_S, -15.4, 16.4)
                                    + " The cross gable behind the towers (HABS photos 1 and 4 show its gables on the north and south)."),
    "eave_m": "cross_eave_m", "wall_color": "stone",
    "roof": {"form": "gable", "ridge_m": "cross_ridge_m", "axis": "long", "color": "roof", "gable_color": "stone"}},
   *[{"type": "block", "outline": est(box(*TOWER_S, *tsp), "lon, lat", WREC.format(*TOWER_S, *tsp) + f" The {nm} tower (about 25 ft across the front, research notes)."),
      "eave_m": f"{k}_tower_top_m", "wall_color": "stone", "roof": {"form": "flat", "color": "stone"},
      "facade": {"bay_m": est(7.4, "m", "One axis per tower face."), "window_color": "glass",
                 "rows": [{"t0_m": est(0.4, "m", "The tower's round-arched doorway, its archivolt crown about 22 ft, " + SC + "."),
                           "t1_m": est(6.4, "m", "Same scaling."), "width_m": est(2.4, "m", "Same scaling."), **ARCH},
                          {"t0_m": est(10.4, "m", "The paired round-arched upper windows, sills about 34 ft, crowns about 44.5 ft, drawn as one opening (each 2.8 ft wide), " + SC + "."),
                           "t1_m": est(13.6, "m", "Same scaling."), "width_m": est(2.2, "m", "The pair with its mullion, same scaling."), **ARCH}],
                 "bands": [{"t0_m": est(8.0, "m", "The ground story's string course, a light band (a drawing cue), same scaling."),
                            "t1_m": est(9.0, "m", "A 1 m band."), "color": "trim"}],
                 "min_len_m": est(6.5, "m", "The towers' faces.")}}
     for k, nm, tsp in (("n", "north", N_TOWER_T), ("s", "south", S_TOWER_T))],
   *[{"type": "dome", "center": est(at(*c), "lon, lat", f"The {nm} dome's center: the mean of the LiDAR cells within 0.6 m of its top."),
      "z0_m": f"{k}_tower_top_m", "base_d_m": "dome_d_m",
      "top_d_m": est(0.6, "m", "The dome's small top (a finial ring), drawn flat."),
      "height_m": est(round(top - wall, 2), "m", f"{k}_dome_top_m less {k}_tower_top_m: the egg-shaped dome rises from inside the tower's parapet."),
      "color": "copper"}
     for k, nm, c, wall, top in (("n", "north", n_c, n_wall, n_top), ("s", "south", s_c, s_wall, s_top))],
  ],
  "windows": "detail paint (kit_params.parts facade): the five-arch arcade, the half-rose window with its archivolt, the towers' arched doors and paired upper windows",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Dimensions: " + BUR_N + ", " + BUR,
             "Photos for scaling and color: HABS PA-6662, Baptist Temple (Joseph Elliott, 2000; Library of Congress, public domain), " + HABS],
 "review": {"open_questions": [
  "The dome tops measure about 25 m above the LiDAR's ground ring, against Burdette's 90 ft (27.4 m) from the sidewalk; the ground ring may sit above Broad Street's sidewalk, and the domes may carry finials the LiDAR misses.",
  "No plan or roof plan is published: the nave, aisles, cross gable and towers are LiDAR tracings. Two raised features on the ridge toward the rear (about 2 m above it, LiDAR) aren't identified or drawn.",
  "The stone and dome colors are picks from the 2000 HABS color photo; the domes may be darker since the 2008-10 renovation.",
  "Reference photo picks: the two CC0 Commons photos (2016, 2017) carry an 'All rights reserved' line in their file data; HABS PA-6662-4 (from the southwest) and -16 (color) are public domain alternatives for Stephen's pick.",
 ]},
}
write(d)
