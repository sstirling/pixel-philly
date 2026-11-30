"""Builds config/landmarks/college_hall.json (see dossier_lib.py for how and why).

Phase 3, batch "steeples_churches". College Hall (Thomas W. Richards,
1870-72), the University of Pennsylvania's first West Philadelphia building:
green serpentine walls on a dark schist base with brownstone and "Ohio
stone" trim, under a slate mansard with wooden dormers and cross-gables, a
story higher over the central pavilion's chapel. Modeled as it stands today:
its two towers came down in 1914 and 1929, "leaving only their bases," which
the LiDAR doesn't separate from the roofs, so they aren't drawn.

The front faces north onto College Green; the camera sees the rear (south)
face, onto the Perelman Quadrangle, where three pavilions project and end in
steep cross-gables, and the west end. HABS gives the 254 ft front of 25
bays; no source gives a cornice, eave or ridge height, so the masses are
rectangles traced on the LiDAR in the footprint's own axes with their
profiles' heights (dossier_lib lidar_wing), and the cornices come from one
photo-scaled mansard depth, applied to those LiDAR heights (one datum, the
LiDAR's ground ring). Research notes: research_batch3_college_fisher.md.

Axes: s runs along the footprint's long axis toward a bearing of about 279
degrees (west); t toward about 189 degrees (south). The camera sees the +s
(west) and +t (south) faces.

Usage: uv run python scripts/dossiers/college_hall.py
"""
from dossier_lib import *

slug = "college_hall"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0600/pa0674/data/pa0674data.pdf"
HABS_N = "HABS PA-1643, University of Pennsylvania, College Hall: architectural data form (Susan McCown, 1984)"
NRHP = "https://catalog.archives.gov/medialz/electronic-records/rg-079/NPS_PA/78002444.pdf"
NRHP_N = "NRHP nomination, College Hall (78002444, Jeff Cohen, 1977)"
ARCH = "https://archives.upenn.edu/exhibits/penn-history/university-china/wedgwood-plates-1940/college-hall-portico/"
KMA = "https://www.kmarchitects.com/project/college-hall-west-wing/"
P0 = "https://commons.wikimedia.org/wiki/File:College_Hall_U_Penn.JPG"
REAR = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa0600/pa0674/photos/139181pu.tif"
QUAD = "https://commons.wikimedia.org/wiki/File:Image_of_Perelman_Quadrangle.jpg"

li = outline(m, "li", 490558)
# lidar_axes_grid takes the ground ring of the outline at the index point;
# the index point lies 0.7 m outside this footprint, so mark it as that one
m0 = dict(m, outlines=[dict(o, distance_m=0.0) if o is li else dict(o, distance_m=max(o["distance_m"], 0.01)) for o in m["outlines"]])
ring = li["ring"]
G = lidar_axes_grid(m0, ring)
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in L&I footprint 490558's own axes "
        "(scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")
HREC = ("Measured: the {} of the {}'s median height profile across it, above the footprint's ground ring "
        "(scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m from the edges){}.")
MREC = ("The mansard's depth, cornice to top, about 27% of the central pavilion's height in the public-domain photo "
        + P0 + " (cornice at pixel row 600, mansard top at 230, grass at 1,600), applied to its LiDAR top (25.96 m); "
        "the wings' mansards take the same depth (the mansarded story, NRHP 1977). About +-15%.")


def rect(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def h_rec(value, what, name, note=""):
    return src(value, "m above ground", PASDA, HREC.format(what, name, note))


MAIN, CENTER = (-41, 41, -9, 10), (-12, 14, -19, -1)
main = lidar_wing(G, *MAIN, "s")
center = lidar_wing(G, *CENTER, "s")
MANSARD = round(center["ridge"] * (600 - 230) / (1600 - 230), 2)

WING_FACADE = {
 "bay_m": est(3.1, "m", "HABS: a '254'-0\" (twenty-five bay front)', 10.2 ft a bay on average; the rear takes the same spacing (our estimate)."),
 "window_color": "window",
 "rows": [{"t0_m": est(3.2, "m", "Tall segmental-headed lower windows over the raised basement (NRHP 1977; 1900-10 photo, research notes); our estimate."),
           "t1_m": est(6.4, "m", "As the row's first value."), "width_m": est(1.2, "m", "As the row's first value.")},
          {"t0_m": est(7.6, "m", "Upper single and paired pointed windows (NRHP 1977: 'two-centered lancet windows'); our estimate."),
           "t1_m": est(11.2, "m", "As the row's first value."), "shape": "arch", "width_m": est(1.2, "m", "As the row's first value.")}],
 "bands": [{"t0_m": est(0.0, "m", "The dark gray schist base (NRHP 1977: 'all on a base of dark grey schist')."),
            "t1_m": est(2.6, "m", "The raised basement, about 8.5 ft; our estimate."), "color": "schist"},
           {"t0_m": "cornice_band_m", "t1_m": "wing_cornice_m", "color": "brownstone"}],
 "min_len_m": est(8.0, "m", "Walls the camera sees, 8 m or longer.")}
DORMER = lambda pitch: {"w_m": est(2.0, "m", "Wooden dormers with pointed windows (NRHP 1977: 'a slate mansarded story with wooden dormers'), about 6.5 ft wide in the photo; our estimate."),
                        "h_m": est(3.6, "m", "Up the slope, about half the mansard; our estimate."),
                        "pitch_m": est(pitch, "m", "About one dormer every two bays (photo " + P0 + "); our estimate."),
                        "shape": "arch", "color": "trim", "opening_color": "window"}
RUN = est(2.5, "m", "The steep mansard's run, cornice to its flat top (photo " + P0 + ", a slope near 70 degrees); our estimate.")

parts = [
 {"type": "block", "outline": est(rect(*MAIN), "lon, lat", WREC.format(*MAIN) + " The long east-west range (HABS: 'E-plan with center entry hall and longitudinal corridors')."),
  "eave_m": "wing_cornice_m", "wall_color": "serpentine", "facade": WING_FACADE,
  "roof": {"form": "hip_rect", "ridge_m": "wing_top_m", "run_m": RUN, "color": "slate", "top_color": "roof", "paint": {"dormer": DORMER(6.2)}}},
 {"type": "block", "outline": est(rect(*CENTER), "lon, lat", WREC.format(*CENTER) + " The central pavilion on the north front, a story higher over the chapel (NRHP 1977)."),
  "eave_m": "center_cornice_m", "wall_color": "serpentine",
  "facade": {"bay_m": est(4.5, "m", "The chapel's tall lancet windows (NRHP 1977), spacing from the photo; our estimate."), "window_color": "window",
             "rows": [{"t0_m": est(3.5, "m", "Lower windows; our estimate."), "t1_m": est(7.0, "m", "As the row's first value."), "width_m": est(1.4, "m", "As the row's first value.")},
                      {"t0_m": est(9.0, "m", "The chapel's two-light lancets (photo " + P0 + "); our estimate."), "t1_m": est(16.5, "m", "As the row's first value."),
                       "shape": "arch", "width_m": est(2.2, "m", "As the row's first value.")}],
             "bands": [{"t0_m": est(0.0, "m", "The schist base."), "t1_m": est(2.6, "m", "As the wings'."), "color": "schist"}],
             "min_len_m": est(8.0, "m", "The pavilion's walls.")},
  "roof": {"form": "hip_rect", "ridge_m": h_rec(center["ridge"], "top", "central pavilion"), "run_m": RUN, "color": "slate", "top_color": "roof",
           "paint": {"dormer": DORMER(4.5)}}},
]
for name, box in (("east rear pavilion", (-38.5, -27.5, 10, 20)), ("middle rear pavilion", (-6.5, 8, 10, 20)), ("west rear pavilion", (28.5, 39, 10, 19))):
    h = lidar_wing(G, *box, "t")
    parts.append({"type": "block", "outline": est(rect(*box), "lon, lat", WREC.format(*box) + f" The {name}, projecting south and ending in a steep cross-gable (HABS: 'mansard roofs with cross-gables')."),
                  "eave_m": "wing_cornice_m", "wall_color": "serpentine", "facade": WING_FACADE,
                  "roof": {"form": "gable", "axis": "short", "color": "slate", "gable_color": "serpentine",
                           "ridge_m": h_rec(h["ridge"], "top", name, "; the gable's ridge runs north-south")}})
for name, box in (("northeast end projection", (-40, -27, -15, -9)), ("northwest end projection", (28, 40, -15, -9))):
    # their profiles are flat at about 19.4 m (the peaks are chimneys): the long range's mansard top
    parts.append({"type": "block", "outline": est(rect(*box), "lon, lat", WREC.format(*box) + f" The {name} of the end pavilions on the north front."),
                  "eave_m": "wing_cornice_m", "wall_color": "serpentine",
                  "roof": {"form": "hip_rect", "ridge_m": "wing_top_m", "run_m": RUN, "color": "slate", "top_color": "roof"}})

d = {
 "slug": slug, "name": "College Hall (University of Pennsylvania)", "wikidata": "Q5146410", "kit": "steeple_block",
 "about": ("College Hall (Thomas W. Richards, 1870-72): 'Random green serpentine ashlar with Leiperville stone, brownstone, and Ohio "
           "stone trim' (HABS), 'a large 4 to 5 story masonry structure' topped by 'a slate mansarded story with wooden dormers, a "
           "story higher over the chapel' (NRHP 1977), 254 ft along College Green. Its towers came down in 1914 and 1929, 'leaving "
           "only their bases'; modeled as it stands today. Masses traced on the LiDAR; cornices from a photo-scaled mansard depth."),
 "footprint": {"polygon": ring, "source": LI,
               "note": "L&I footprint objectid 490558, about 82 x 45 m along its axes (porch and bays included).",
               "replaces": {"li_footprint_ids": [490558], "osm_ways": [51367353]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 490558"),
  "front_length_m": feet(254, 0, HABS, HABS_N + ": '254'-0\" (twenty-five bay front) X 102'-4\"' (Nitzsche 1918 and the 1978 district form: 256 x 136 ft)."),
  "wing_top_m": h_rec(main["eave"], "mean of the two long edges", "long range", "; the profile is flat, 19.2-20.7 m: the mansard's top"),
  "mansard_m": est(MANSARD, "m", MREC),
  "wing_cornice_m": est(round(main["eave"] - MANSARD, 2), "m", "The wings' cornice: the long range's LiDAR top less the mansard's depth (mansard_m)."),
  "cornice_band_m": est(round(main["eave"] - MANSARD - 1.0, 2), "m", "The brownstone and 'Ohio stone' cornice (NRHP 1977), a 1 m band under the wings' cornice."),
  "center_cornice_m": est(round(center["ridge"] - MANSARD, 2), "m", "The central pavilion's cornice: its LiDAR top less the mansard's depth (mansard_m)."),
  "height_total_m": h_rec(center["ridge"], "top", "central pavilion", "; the City footprint gives 94 ft (28.7 m, method not stated), and the LiDAR's 43.7 m maximum is probably the roof's flagpole"),
 },
 "colors": {
  "serpentine": photo_color(slug, "0_wikimedia_commons.jpg", (600, 950, 700, 1150), P0, "The green serpentine ashlar of the walls"),
  "schist": photo_color(slug, "0_wikimedia_commons.jpg", (750, 1500, 950, 1600), P0, "The dark schist base"),
  "slate": photo_color(slug, "0_wikimedia_commons.jpg", (1125, 325, 1200, 475), P0, "The slate mansard"),
  "brownstone": photo_color(slug, "0_wikimedia_commons.jpg", (990, 590, 1150, 610), P0, "The brownstone and Ohio stone cornice band"),
  "trim": photo_color(slug, "0_wikimedia_commons.jpg", (862, 150, 888, 275), P0, "The dormers' red-brown painted trim and pinnacles"),
  "window": {"rgb": [40, 38, 40], "estimate": True, "method": "report", "reason": "Dark window openings; our pick."},
  "roof": aerial_color(m, "li", 490558, "The roofs seen from above (slate, the metal flats behind the mansards and dormers)"),
 },
 "kit_params": {"parts": parts,
                "windows": "detail paint (kit_params.parts facade): segmental lower and pointed upper windows over a schist base, a brownstone cornice band, the chapel's lancets, painted dormers on the mansards"},
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Sources: " + HABS_N + " (" + HABS + "); " + NRHP_N + " (" + NRHP + "); Penn University Archives (" + ARCH + ")",
             "Reference photo: Smallbones / Wikimedia Commons, public domain, " + P0],
 "review": {"open_questions": [
  "No source gives cornice, eave or ridge heights or pitches; the masses are LiDAR tracings and the cornices come from one photo-scaled mansard depth.",
  "The reference photo on file shows the north front; the camera sees the south. Better picks: HABS PA-1643-2, 'REAR SIDE' (public domain, " + REAR + ") and the south face of the west wing (CC BY 4.0, " + QUAD + ").",
  "The tower stubs, the central pavilion's truncated corner spires and the tall south chimney aren't drawn (no sizes; the stubs don't stand clear of the roof in the LiDAR).",
  "The west wing was re-clad in cast stone in 2021-25 (" + KMA + "), so its green may read more even than the east wing's.",
  "The south face's bay count isn't documented; the front's 25-bay spacing is used."]},
}
write(d)
