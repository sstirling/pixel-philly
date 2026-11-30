"""Builds config/landmarks/convention_center.json (see dossier_lib.py for how and why).

Phase 3, batch "sheds_walls_rows". The Pennsylvania Convention Center north
of Arch Street: the 1993 halls between 11th and 13th (Thompson, Ventulett,
Stainback & Associates) under seven shallow barrel vaults on the 120 ft column
grid, the Arch Street front's run of steep metal-clad gables, and the 2011
expansion west to Broad Street: two more vaults, the Terrace Ballroom's
curved roof and the Broad Street glass front.

Split with reading_terminal.py: the train shed (the Grand Hall), the
headhouse and the bridge over Arch Street are that dossier's. This one covers
OSM way 42784639 (and L&I 5122 under it) only.

No written source describes the roofs, so every height here is the LiDAR's
(above the ground ring around OSM 42784639), traced as rectangles in the
outline's own axes (s along it, +s east; t across, +t north); the vault span
matches the authority's published 120 ft column grid. The pieces with no
clean form (the Race Street service strip, the expansion's lower blocks) are
LiDAR height tiers.

Usage: uv run python scripts/dossiers/convention_center.py
"""
import numpy as np

from dossier_lib import *

slug = "convention_center"
m = measure(slug)
PCCA = "https://www.paconvention.com/assets/doc/200-Level-Capacity-Chart-2020-9652444ef0.pdf"
PCCA_N = "Pennsylvania Convention Center Authority, 200-Level Capacity Chart (2020)"
GAL = "https://www.paconvention.com/media-center/photo-video-gallery"
ENR = "https://www.enr.com/articles/18471-building-brotherly"
TVS = "https://www.tvsdesign.com/projects/project-detail/pennsylvania-convention-center-phase-ii-expansion/"
HS = "https://commons.wikimedia.org/wiki/File:PA_Convention_Center_1993_Highsmith.jpg"
SB = "https://commons.wikimedia.org/wiki/File:Cherry_and_Broad_Philly.JPG"
o = outline(m, "osm", 42784639)
ring = o["ring"]
G = lidar_axes_grid(m, ring, pad_m=4)
ss, tt, z = G
TRACE = "Traced on the LiDAR (PASDA 7154) as s {}..{} m by t {}..{} m in OSM way 42784639's own axes (scripts/dossiers/dossier_lib.py lidar_axes_grid); our tracing."


def box(s0, s1, t0, t1):
    return z[np.ix_((tt >= t0) & (tt <= t1), (ss >= s0) & (ss <= s1))]


def rect(s0, s1, t0, t1):
    return rect_in(ring, s1 - s0, t1 - t0, along=(s0 + s1) / 2, across=(t0 + t1) / 2)


def h(value, what):
    return src(round(float(value), 2), "m above ground", PASDA,
               f"Measured: {what} (scripts/dossiers/dossier_lib.py lidar_axes_grid over OSM way 42784639; ground ring {o['heights']['ground_m']} m NAVD88).")


def out(s0, s1, t0, t1, why=""):
    return est(rect(s0, s1, t0, t1), "lon, lat", TRACE.format(s0, s1, t0, t1) + (" " + why if why else ""))


VT0, VT1 = -68.0, 44.0                     # the vaults' south and north ends (crests run t -67.7..44)
EAST = np.linspace(-40.0, 213.0, 8)        # seven vaults, 11th to 13th, about 36.1 m each
WEST = [-129.5, -93.0, -56.5]              # two more, Juniper to 13th, about 36.5 m each
vault_prof = np.nanmedian(box(-40, 213, -60, 40), axis=0)
CREST = float(np.nanmax(vault_prof))
sv = ss[(ss >= -40) & (ss <= 213)]
VALLEY = float(np.median([vault_prof[np.argmin(np.abs(sv - x))] for x in EAST[1:-1]]))
JOINT = float(np.nanmedian(box(-55, -42, -65, 40)))
STRIP = float(np.nanmedian(box(-34, 210, -76.5, -69)))
STRIP13 = float(np.nanmedian(box(-60, -38, -76.5, -69)))
BAND_RIDGE = float(np.nanmedian(np.nanmax(box(-34, 210, -86, -80), axis=0)))
BAND_EAVE = float(np.nanmedian(box(-34, 210, -88, -87.5)))
PEAK = float(np.nanpercentile(np.nanmax(box(-34, 210, -89, -87), axis=0), 90))
BROAD = float(np.nanmedian(box(-216, -199, -50, 38)))
LINK = float(np.nanmedian(box(-195, -189, -65, 78)))
BALL_EAVE = float(np.nanmedian([np.nanmedian(box(-186, -183, -50, 66)), np.nanmedian(box(-130, -127, -50, 66))]))
BALL_CREST = float(np.nanmax(np.nanmedian(box(-186, -126, -50, 66), axis=0)))
BALL_SIDE = float(np.nanmedian(box(-186, -127, -66, -54)))
BANDS = [(-178.0, -61.0), (-36.0, 213.0)]  # the Arch Street front, west and east of 13th Street (open beneath)
GABLE_PITCH, GABLE_W, GABLE_D = 9.0, 6.0, 4.0
gables = [c for a, b in BANDS for c in np.arange(a + GABLE_PITCH / 2, b - GABLE_W / 2, GABLE_PITCH)]

RECTS = ([(a, b, VT0, VT1) for a, b in zip(EAST, EAST[1:])] + [(a, b, VT0, VT1) for a, b in zip(WEST, WEST[1:])] +
         [(-56.5, -40.0, VT0, VT1)] + [(a, b, -77.5, -68.0) for a, b in BANDS] + [(-61.0, -36.0, -77.5, -68.0)] +
         [(a, b, -88.5, -77.5) for a, b in BANDS] +
         [(-218.0, -197.0, -52.0, 40.0), (-197.0, -187.0, -67.0, 80.0), (-187.0, -125.0, -52.0, 68.0), (-187.0, -125.0, -67.0, -52.0)])
EDGES = [5, 12, 18, 26, 33, 40]
tiers = lidar_tiers(m, ring, EDGES, min_area_m2=150, exclude=[rect(*b) for b in RECTS])
REC = ("LiDAR height tier: OSM way 42784639's 0.5 m cells between {} and {} m above the ground ring, outside the traced parts "
       "(scripts/dossiers/dossier_lib.py lidar_tiers), {} m2; height is their median.")


def tier_part(ring_, zz, area):
    lo = max(e for e in EDGES if e <= zz)
    hi = min(e for e in EDGES if e > zz)
    return {"type": "block", "outline": est(ring_, "lon, lat", REC.format(lo, hi, area)), "eave_m": est(zz, "m", REC.format(lo, hi, area)),
            "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"}}


ARCH_FACADE = {"bay_m": est(GABLE_PITCH, "m", "One tall glazed bay under each gable, about 9 m apart (the LiDAR's gable peaks; Highsmith photo, " + HS + ")."),
               "window_color": "glass",
               "rows": [{"t0_m": est(3.0, "m", "Tall glazed bays over the limestone base (Highsmith photo); sizes our estimate."),
                         "t1_m": est(19.5, "m", "Up to the cornice under the gables (photo)."), "width_m": est(3.4, "m", "Photo, our estimate.")}],
               "bands": [{"t0_m": est(0.0, "m", "The limestone-colored base (photo)."), "t1_m": est(3.0, "m", "Photo, our estimate."), "color": "limestone"}],
               "pilaster": {"width_m": est(2.4, "m", "Red brick panels between the glazed bays (Highsmith photo); our estimate."), "color": "brick"},
               "min_len_m": est(30.0, "m", "The Arch Street front.")}

d = {
 "slug": slug, "name": "Pennsylvania Convention Center", "wikidata": "Q3374781", "kit": "shed",
 "about": ("The Convention Center north of Arch Street: the 1993 exhibit halls (Thompson, Ventulett, Stainback & Associates) one "
           "story up between 11th and 13th, under seven shallow barrel vaults on the 120 ft column grid, behind an Arch Street "
           "front of limestone-colored walls, red brick panels and a run of steep metal-clad gables with glazed ends; and the "
           "2011 expansion west to Broad Street, 'a virtual clone of the original 1993 building' (Saffron), with two more vaults, "
           "the Terrace Ballroom's curved roof and the Broad Street glass front. The roofs are the LiDAR's; no written source "
           "describes them."),
 "footprint": {"polygon": ring, "source": OSMW.format(42784639),
               "note": "OSM way 42784639, 'Pennsylvania Convention Center' (the halls between Broad and 11th, Arch and Race), ODbL. L&I 5122 (1201 ARCH ST) lies under it.",
               "replaces": {"li_footprint_ids": [5122], "osm_ways": [42784639]}},
 "dims": {
  "ground_navd88_m": lidar(o["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around OSM way 42784639"),
  "column_grid_m": feet(120, 0, PCCA, PCCA_N + ": Hall A 'Columns ... 120''; the vaults' crest-to-crest period on the LiDAR, about 36.5 m, matches it."),
  "hall_depth_m": feet(370, 0, PCCA, PCCA_N + ": Halls A, B and C, 370 ft (north to south); the vaults' crests run about 112 m on the LiDAR."),
  "vault_crest_m": h(CREST, "the vaults' crest, the maximum of the median east-west profile over t -60..40 m"),
  "vault_valley_m": h(VALLEY, "the valleys between the vaults, the median profile at the traced valley lines"),
  "joint_m": h(JOINT, "the flat strip over 13th Street where the 1993 and 2011 halls meet, its median"),
  "strip_m": h(STRIP, "the flat strip behind the Arch Street gables, its median"),
  "strip13_m": h(STRIP13, "the same strip over 13th Street, its median"),
  "band_eave_m": h(BAND_EAVE, "the Arch Street front's eave line, the median along its front edge"),
  "band_ridge_m": h(BAND_RIDGE, "the Arch Street front's east-west ridge, the median of each column's maximum"),
  "gable_peak_m": h(PEAK, "the front gables' peaks, the 90th percentile of each column's maximum along the front edge (the 0.5 m grid flattens a steep gable, so the photo looks steeper)"),
  "broad_front_m": h(BROAD, "the Broad Street front block, its median"),
  "atrium_m": feet(115, 0, "https://www.inquirer.com/philly/business/20101024_An_Unconventional_View.html",
                   "Inquirer (Parmley, Oct. 24, 2010): 'soars 115 feet high'; the authority says 110 ft (" + GAL + "). The LiDAR's 36.0 m favors 115 ft."),
  "link_m": h(LINK, "the strip between the Broad Street front and the ballroom, its median"),
  "ballroom_eave_m": h(BALL_EAVE, "the Terrace Ballroom roof's east and west edges, the mean of their medians"),
  "ballroom_crest_m": h(BALL_CREST, "the Terrace Ballroom roof's crest, the maximum of its median east-west profile"),
  "ballroom_side_m": h(BALL_SIDE, "the block south of the ballroom, its median"),
  "height_total_m": h(BALL_CREST, "the Terrace Ballroom roof's crest, the model's top"),
 },
 "colors": {
  "limestone": photo_color(slug, "2_wikimedia_commons.jpg", (160, 140, 330, 190), HS, "The limestone-colored cladding over the corner's windows, in sun"),
  "brick": photo_color(slug, "2_wikimedia_commons.jpg", (20, 250, 140, 400), HS, "The red brick panels of the 13th Street block"),
  "glass": photo_color(slug, "2_wikimedia_commons.jpg", (215, 220, 280, 380), HS, "The corner's tall glazing"),
  "metal": {"rgb": [150, 152, 158], "estimate": True, "method": "report", "reason": "The gables' metal cladding (research notes: 'metal-clad gables'; Highsmith photo, light gray); our pick."},
  "mullion": {"rgb": [120, 124, 130], "estimate": True, "method": "report", "reason": "Aluminum-sheathed columns and sunshade fins on Broad Street (Saffron 2011); our pick."},
  "roof": aerial_color(m, "osm", 42784639, "The halls' roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   *[{"type": "block", "outline": out(r(a, 2), r(b, 2), VT0, VT1, "One of the 1993 halls' seven vaults, about 36.1 m (the 120 ft column grid)."),
      "eave_m": "vault_valley_m", "wall_color": "limestone",
      "roof": {"form": "barrel", "ridge_m": "vault_crest_m", "color": "roof", "segments": est(8, "count", "Eight strips for a shallow 3 m rise.")}}
     for a, b in zip(EAST, EAST[1:])],
   *[{"type": "block", "outline": out(a, b, VT0, VT1, "One of the 2011 expansion's two vaults between Juniper and 13th, the same section."),
      "eave_m": "vault_valley_m", "wall_color": "limestone",
      "roof": {"form": "barrel", "ridge_m": "vault_crest_m", "color": "roof", "segments": est(8, "count", "As the 1993 vaults.")}}
     for a, b in zip(WEST, WEST[1:])],
   {"type": "block", "outline": out(-56.5, -40.0, VT0, VT1, "The flat joint over 13th Street."), "eave_m": "joint_m", "wall_color": "limestone",
    "roof": {"form": "flat", "color": "roof"}},
   *[{"type": "block", "outline": out(a, b, -77.5, -68.0, "The flat strip behind the Arch Street gables."), "eave_m": "strip_m", "wall_color": "limestone",
      "roof": {"form": "flat", "color": "roof"}} for a, b in BANDS],
   {"type": "block", "outline": out(-61.0, -36.0, -77.5, -68.0, "The strip over 13th Street, which passes under the building."), "z0_m": est(6.0, "m", "13th Street runs beneath (LiDAR: open at the Arch Street front); the deck's underside is our estimate."),
    "eave_m": "strip13_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"}},
   *[{"type": "block", "outline": out(a, b, -88.5, -77.5, "The Arch Street front: an east-west gable band 11 m deep."), "eave_m": "band_eave_m", "wall_color": "limestone",
      "roof": {"form": "gable", "ridge_m": "band_ridge_m", "axis": "long", "color": "metal", "gable_color": "limestone"},
      "facade": ARCH_FACADE} for a, b in BANDS],
   *[{"type": "roof", "outline": out(r(c - GABLE_W / 2, 2), r(c + GABLE_W / 2, 2), -88.5, -88.5 + GABLE_D,
                                     "A front gable of the Arch Street run, 6 m wide every 9 m (the LiDAR's peaks; Highsmith photo; Saffron: 'the additional run of gables between 13th and Broad')."),
      "eave_m": "band_eave_m",
      "roof": {"form": "gable", "ridge_m": "gable_peak_m", "axis": "short", "color": "metal", "gable_color": "glass"}} for c in gables],
   {"type": "block", "outline": out(-218.0, -197.0, -52.0, 40.0, "The Broad Street front block (ENR: '100- by 400-ft glass curtain-wall')."),
    "eave_m": "broad_front_m", "wall_color": "glass", "roof": {"form": "flat", "color": "roof"},
    "curtain": {"glass_color": "glass", "mullion_color": "mullion",
                "floor_m": est(4.5, "m", "The horizontal sunshade fins' spacing, about a story (Saffron 2011: 'horizontal sunshades'); our estimate."),
                "module_m": est(1.5, "m", "Curtain-wall mullion spacing; our estimate.")}},
   {"type": "block", "outline": out(-197.0, -187.0, -67.0, 80.0, "The strip between the Broad Street front and the ballroom."), "eave_m": "link_m",
    "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": out(-187.0, -125.0, -52.0, 68.0, "The Terrace Ballroom's block (Parmley 2010: 'its curved, accoustic ceiling'; YKK AP: the 5th level), about 62 x 120 m."),
    "eave_m": "ballroom_eave_m", "wall_color": "limestone",
    "roof": {"form": "barrel", "ridge_m": "ballroom_crest_m", "color": "roof", "segments": est(10, "count", "Ten strips for a 3.6 m rise over 62 m.")}},
   {"type": "block", "outline": out(-187.0, -125.0, -67.0, -52.0, "The block south of the ballroom."), "eave_m": "ballroom_side_m",
    "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"}},
   *[tier_part(rr, zz, a) for rr, zz, a in tiers],
  ],
  "windows": "detail paint (kit_params.parts facade): tall glazed bays between brick panels on the Arch Street front; the Broad Street front's curtain wall",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Plan dimensions: " + PCCA_N + ", " + PCCA + "; ENR, 'Building, Brotherly' (2010), " + ENR + "; tvsdesign, " + TVS,
             "Reference photos: Carol M. Highsmith, 1993, public domain, " + HS + "; Smallbones, 2010, public domain, " + SB],
 "review": {"open_questions": [
  "No written source describes the roofs; the vaults, the Arch Street gables, the ballroom and the Broad Street front are LiDAR tracings.",
  "The Arch Street gables look steeper in the photos than the LiDAR's 0.5 m grid shows; they're drawn at the LiDAR's peaks.",
  "The Broad Street front's curving glass and sunshade fins are drawn as a flat curtain wall; no license-OK photo of the finished front is on file (the best one is CC BY-SA).",
  "The Race Street service side and the expansion's lower blocks are flat LiDAR tiers.",
  "Atrium height: 110 ft (the authority) against 115 ft (Inquirer); the LiDAR's 36.0 m favors 115 ft.",
 ]},
}
write(d)
