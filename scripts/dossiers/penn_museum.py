"""Builds config/landmarks/penn_museum.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". The Penn Museum on South Street: the 1899
courtyard building of red brick and white marble under terracotta tile
roofs, the 1915 Harrison Rotunda (a tall drum, a low conical roof and a
glass lantern over Guastavino's dome) on the 33rd Street side, and the
later wings (Coxe 1926, Sharpe 1929, Academic 1971, Mainwaring about 2002).

No source gives an exterior height for any wing. The wings the LiDAR shows
as clean ranges (a ridge down the middle, eaves at both edges) are traced
as rectangles in the footprint's own axes and given hipped tile roofs, their
eaves and ridges read off each wing's height profile (dossier_lib
lidar_wing); the south range is a basilica section, a nave roof with lean-to
aisles. The rest of the footprint stays LiDAR height tiers
(dossier_lib.lidar_tiers). The rotunda's drum, roof and lantern are read off
the LiDAR's rings around the circle fitted to the footprint's curve.

Height tiers alone drew the wings as flat slabs, since they cut each low
roof into stripes (Stephen's review, Nov. 28).

Usage: uv run python scripts/dossiers/penn_museum.py
"""
from dossier_lib import *

slug = "penn_museum"
m = measure(slug)
ALM = "https://almanac.upenn.edu/archive/volumes/v62/n13/harrison-rotunda.html"
EXP = "https://www.penn.museum/sites/expedition/architectural-archaeology/"
MJ = "https://www.penn.museum/sites/journal/970"  # The Museum Journal III no. 4 (Dec. 1912), Figs. 29-31
li = outline(m, "li", 106418)
h = li["heights"]
CENTER = [-75.19208, 39.94930]   # circle fit to the footprint's curved run (research notes)
ROT = square_at(CENTER, 34.0)    # the rotunda's plan, left out of the tiers
EDGES = [6, 14, 18, 22, 28]
G = lidar_axes_grid(m, li["ring"])
# Wings traced on the LiDAR in the footprint's axes (s along its 162 m
# length, t across; meters): (name, s0, s1, t0, t1, ridge along, form).
# The ends stop short of the apses and court pieces the profile doesn't
# show as one clean range; those stay tiers.
WINGS = [
 ("north range", -85, 56, -7, 10, "s", "hip"),
 ("northwest wing", -83, -71, 10, 50, "t", "hip"),
 ("north middle wing", -19, -7, 10, 50, "t", "hip"),
 ("northeast wing", 57, 74, 10, 53, "t", "hip"),
 ("rotunda wing", -53, -38, -9, 17, "t", "hip"),
 ("rotunda link", -55, -37, -22, -9, "t", "hip"),
 ("south range nave", -31, 12, -43, -28, "s", "hip"),
 ("south range north aisle", -31, 12, -28, -22.5, "s", "shed_down"),
 ("south range south aisle", -31, 12, -48.5, -43, "s", "shed_up"),
 ("south range middle", 12, 38, -48, -23.4, "s", "hip"),
]
WREC = ("Traced on the LiDAR (PASDA 7154) as the rectangle s {}..{} m by t {}..{} m in the L&I footprint's own axes "
        "(scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing.")
HREC = ("Measured: the {} of the {}'s median height profile across its ridge, above the ground ring "
        "(scripts/dossiers/dossier_lib.py lidar_wing, inset 0.5 m from the edges){}.")


def wing_h(value, what, name, note=""):
    return src(value, "m above ground", PASDA, HREC.format(what, name, note))
wings = []
for name, s0, s1, t0, t1, ax, form in WINGS:
    h_ = lidar_wing(G, s0, s1, t0, t1, ax)
    r4 = rect_in(li["ring"], s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)
    wings.append((name, (s0, s1, t0, t1), ax, form, h_, r4))
tiers = lidar_tiers(m, li["ring"], EDGES, exclude=[ROT] + [w[5] for w in wings])
REC = ("LiDAR height tier: the footprint's 0.5 m cells between {} and {} m above the ground ring (PASDA 7154; "
       "scripts/dossiers/dossier_lib.py lidar_tiers, the rotunda's 34 m square left out), {} m2; height is their median.")


def facade(z):
    """The 1899 wings' pattern on walls up to z: lower-story arched windows,
    the loggia band and the tile eave."""
    return {"bay_m": est(4.5, "m", "Round-arched lower-story windows between brick piers (HABS PA-1646 photos, research notes); spacing is our estimate."),
            "window_color": "window",
            "rows": [{"t0_m": est(1.5, "m", "Lower-story round-arched windows (research notes); sizes are our estimates."),
                      "t1_m": est(4.5, "m", "As the row's first value."), "shape": "arch", "width_m": est(1.8, "m", "As the row's first value.")}],
            "bands": [{"t0_m": est(round(max(z - 2.6, 5.0), 2), "m", "The arcaded loggias under the eaves of the long wings (research notes), a dark band about 2 m deep (a drawing cue)."),
                       "t1_m": est(round(max(z - 0.6, 7.0), 2), "m", "Up to the eave's shadow."), "color": "window"},
                      {"t0_m": est(round(max(z - 0.6, 7.0), 2), "m", "The broad tile eaves (research notes), a light-terracotta line (a drawing cue)."),
                       "t1_m": est(round(z, 2), "m", "The wall's top."), "color": "roof"}],
            "min_len_m": est(10.0, "m", "Walls the camera sees, 10 m or longer.")}


def tier_part(k, ring, z, area):
    lo = max(e for e in EDGES if e <= z)
    hi = min(e for e in EDGES if e > z)
    return {"type": "block", "outline": est(ring, "lon, lat", REC.format(lo, hi, area)),
            "eave_m": est(z, "m", REC.format(lo, hi, area)), "wall_color": "brick", "roof": {"form": "flat", "color": "roof"},
            "facade": facade(z)}


def wing_part(name, box, ax, form, h_, r4):
    out = est(r4, "lon, lat", WREC.format(*box))
    if form == "hip":
        mid = (box[2] + box[3]) / 2 if ax == "s" else (box[0] + box[1]) / 2
        note = f"; the top sits {abs(h_['ridge_at'] - mid):.1f} m from the rectangle's middle"
        return {"type": "block", "outline": out, "eave_m": wing_h(h_["eave"], "mean of the two long edges", name),
                "wall_color": "brick", "facade": facade(h_["eave"]),
                "roof": {"form": "hip_rect", "color": "roof", "ridge_m": wing_h(h_["ridge"], "top", name, note)}}
    # a lean-to aisle: low along its outer edge, high against the nave
    up = form == "shed_up"   # rises toward +t
    low, high = (h_["lo_edge"], h_["hi_edge"]) if up else (h_["hi_edge"], h_["lo_edge"])
    return {"type": "block", "outline": out, "eave_m": wing_h(low, "outer edge", name),
            "wall_color": "brick", "facade": facade(low),
            "roof": {"form": "shed", "color": "roof", "ridge_m": wing_h(high, "edge against the nave", name),
                     "rise_deg": est(bearing_across(li["ring"], 1.0 if up else -1.0), "degrees",
                                     "Toward the nave, along the footprint's cross axis (scripts/dossiers/dossier_lib.py bearing_across).")}}


d = {
 "slug": slug, "name": "Penn Museum", "wikidata": "Q1285902", "kit": "block_detail",
 "about": ("The University of Pennsylvania Museum of Archaeology and Anthropology on South Street: the first courtyard "
           "building (1896-99; Wilson Eyre Jr., Cope & Stewardson, Frank Miles Day), 'red brick and white marble walls topped "
           "by terracotta roof tiles' (Expedition), with arcaded top-story loggias and patterned brick; the Harrison Rotunda (1915), its "
           "Guastavino dome 90 ft across inside a tall drum under a low conical roof and a glass lantern; and the Coxe "
           "(1926), Sharpe (1929), Academic (1971, five stories) and Mainwaring (about 2002) wings. The wings are LiDAR "
           "rectangles traced on the LiDAR under hipped tile roofs, the south range a nave with lean-to aisles; "
           "the pieces between them are LiDAR height tiers with flat tops."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 106418 (3220-60 SOUTH ST, 'Penn Museum'), about 162 x 111 m along its axes.",
               "replaces": {"li_footprint_ids": [106418], "osm_ways": []}},
 "dims": {
  "ground_navd88_m": lidar(h["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 106418 (the site slopes)"),
  "rotunda_d_m": est(32.0, "m", "The drum's outer diameter: the LiDAR roof ends about 15.5-16 m from the circle fitted to the footprint's curve (research notes: about 29.3 m from the footprint, 32.6 m in the 1912 section)."),
  "rotunda_eave_m": est(29.7, "m", "The conical roof's eave, extrapolated from the LiDAR's rings around the rotunda's center (31.4 m at 12-14 m out, 33.4 m at 8-10 m, 35.2 m at 4-6 m)."),
  "rotunda_roof_d_m": est(33.0, "m", "The roof over the drum's cornice, about 111 ft in the 1912 section (research notes; MJ 1912 Fig. 31)."),
  "lantern_d_m": est(round(ft(27), 3), "m", "The lantern about 27 ft wide, scaled from the 1912 section (" + MJ + ", Fig. 31) against the rotunda's 90 ft (research notes)."),
  "lantern_base_m": est(35.6, "m", "Where the roof meets the lantern, on the same LiDAR slope at 4.1 m out."),
  "height_total_m": est(38.3, "m", "The lantern's top: the 90th-percentile LiDAR height within 2 m of the rotunda's center (the 1912 section: about 115 ft above the main floor)."),
  "rotunda_interior_m": feet(90, 0, ALM, "Penn Almanac, the rotunda's centennial: 'The floor was also 90 feet in diameter'."),
 },
 "colors": {
  "brick": {"rgb": [150, 74, 58], "estimate": True, "method": "report",
            "reason": "Dark red to brown patterned brick (HABS PA-1646 photos, research notes); no license-OK color photo is on file, so this is our pick."},
  "marble": {"rgb": [222, 218, 208], "estimate": True, "method": "report", "reason": "White marble trim and the drum's bands (research notes), our pick."},
  "window": {"rgb": [50, 44, 44], "estimate": True, "method": "report", "reason": "Dark openings and loggia shadows, our pick."},
  "lantern": {"rgb": [168, 186, 194], "estimate": True, "method": "report", "reason": "The 'glass lantern' over the dome (ALM, research notes), our pick."},
  "roof": aerial_color(m, "li", 106418, "The terracotta tile roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   *[wing_part(*w) for w in wings],
   *[tier_part(k, r, z, a) for k, (r, z, a) in enumerate(tiers)],
   {"type": "cone", "center": est(CENTER, "lon, lat", "The rotunda's center: a circle fitted to the footprint's curved run (research notes)."),
    "z0_m": est(0.0, "m", "The drum from the ground."), "base_d_m": "rotunda_d_m", "top_d_m": "rotunda_d_m", "top_m": "rotunda_eave_m", "color": "brick"},
   {"type": "cone", "center": est(CENTER, "lon, lat", "As the drum's."), "z0_m": "rotunda_eave_m", "base_d_m": "rotunda_roof_d_m",
    "top_d_m": "lantern_d_m", "top_m": "lantern_base_m", "color": "roof"},
   {"type": "cone", "center": est(CENTER, "lon, lat", "As the drum's."), "z0_m": "lantern_base_m", "base_d_m": "lantern_d_m",
    "top_d_m": est(4.0, "m", "The lantern's small cupola on top (1912 elevation, research notes)."), "top_m": "height_total_m", "color": "lantern"},
  ],
  "windows": "detail paint (kit_params.parts facade): lower-story arched windows, the loggia band and the tile eave on each tier's walls",
 },
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Sources: Penn Almanac (" + ALM + "); Expedition, 'Architectural Archaeology' (" + EXP + "); the Museum Journal's 1912 drawings (public domain, " + MJ + ")"],
 "review": {"open_questions": ["No license-OK reference photo is on file; a CC0 photo of the Warden Garden front exists (research notes) for Stephen's pick.",
                               "No exterior heights are published; the wings' rectangles are traced on the LiDAR and their roofs are all hipped (the 1912 drawings show gables on the entrance pavilion); the pieces between them are flat-topped tiers.",
                               "The rotunda's drum windows (triple arched clerestories) and its roof material aren't documented well enough to paint."]},
}
write(d)
