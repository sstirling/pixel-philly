"""Builds config/landmarks/elfreths_alley.json (see dossier_lib.py for how and why).

Phase 3, batch "sheds_walls_rows". Elfreth's Alley between Front and Second
streets north of Arch: the row of small 18th- and early-19th-century brick
houses either side of a 15 ft alley. The alley runs about 99.5 degrees (east
by south), so the north side's odd-numbered houses face south-southwest and
the camera sees their fronts; the south side's even-numbered houses face
north and the camera sees their rear walls and roofs.

Each house is a block on its own L&I footprint with a gable roof whose
ridge runs along the alley. Eaves and ridges are scaled from the 1931 HABS
street elevations (sheets 2-5, 1/4 in. = 1 ft; research notes), which the
LiDAR's transects confirm; where HABS gives none, the LiDAR. Dormers are
painted where the elevations draw them, pent eaves as a band on the fronts
the camera sees.

Usage: uv run python scripts/dossiers/elfreths_alley.py
"""
import math

from dossier_lib import *

slug = "elfreths_alley"
m = measure(slug)
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1200/pa1211/data/pa1211data.pdf"
HABS_N = "HABS PA-1103, Elfreth's Alley (Houses): 19 measured sheets, 1931 (Library of Congress, public domain)"
SHEET = "https://commons.wikimedia.org/wiki/File:Elfreth%27s_Alley_(Houses),_Philadelphia,_Philadelphia_County,_PA_HABS_PA,51-PHILA,272-_(sheet_1_of_19).tif"
NHL = "https://npgallery.nps.gov/NRHP/GetAsset/NHLS/66000681_text"
NHL_N = "NHL nomination, Elfreth's Alley Historic District (ref. 66000681, NPS)"
P1 = "https://commons.wikimedia.org/wiki/File:Elfreth%27s_Alley-2023_01.jpg"
SC = ("Scaled from the HABS PA-1103 street elevation, sheet {} (1931; public domain, " + SHEET + " and its siblings), "
      "against its 0-40 ft scale bar, about +-1 ft (research notes)")
ALLEY_DEG = 99.5   # the alley's bearing (research notes: OSM way 12150950, 99.2 degrees; the LiDAR, 100)

by_addr = {}
for o in m["outlines"]:
    a = (o.get("props") or {}).get("address") or ""
    if "ELFRETH" in a and o["kind"] == "li":
        by_addr.setdefault(a.split()[0], []).append(o)

# (address, side, sheet, eave ft, ridge ft or None (flat) or "lidar", stories, dormers, pent eave, note)
# Twin pairs share their pair's figures; 133-35 is one L&I outline and takes
# the mean of the two houses' figures.
HOUSES = [
 ("139", "N", 2, 26.6, 31.0, 3, 0, False, "3 stories, low roof"),
 ("137", "N", 2, 27.4, 37.9, 3, 1, False, "gable, one dormer"),
 ("133-35", "N", 2, (26.0 + 29.8) / 2, (35.0 + 39.0) / 2, 3, 2, False, "133 and 135 on one outline (135 the 'Coach House' with its carriage arch); the mean of their eaves and ridges"),
 ("131", "N", 2, 27.2, 36.7, 3, 1, False, "twin with 129, two dormers for the pair"),
 ("129", "N", 2, 27.2, 36.7, 3, 1, False, "twin with 131"),
 ("127", "N", 2, 29.8, 38.0, 3, 1, False, "gable, an arched dormer"),
 ("125", "N", 3, 34.0, None, 4, 0, False, "4 stories under a flat roof and cornice, 'the only four-story house on the alley' (NHL)"),
 ("123", "N", 3, 30.8, 39.7, 3, 0, False, "gable, no dormer drawn"),
 ("121", "N", 3, 30.8, 40.0, 3, 1, False, "gable, one pedimented dormer"),
 ("119", "N", 3, 20.3, 29.4, 2, 1, True, "2 1/2 stories, pent eave, dormer"),
 ("117", "N", 3, 21.7, 31.0, 2, 1, True, "2 1/2 stories, pent eave, dormer"),
 ("115", "N", 3, 28.3, 35.6, 3, 1, False, "twin with 113, two pedimented dormers for the pair"),
 ("113", "N", 3, 28.3, 35.6, 3, 1, False, "twin with 115"),
 ("111", "N", 3, 26.8, 32.8, 3, 0, False, "twin with 109, no dormers"),
 ("109", "N", 3, 26.8, 32.8, 3, 0, False, "twin with 111"),
 ("108", "S", 4, 20.2, 28.0, 2, 0, False, "with 106, 2 1/2 stories (pent eave and dormers on the north front, which faces away)"),
 ("110", "S", 4, 20.2, 29.0, 2, 0, False, "110-114 2 1/2 stories (dormers on the north front)"),
 ("112", "S", 4, 20.2, 29.0, 2, 0, False, "as 110"),
 ("114", "S", 4, 20.2, 29.0, 2, 0, False, "as 110"),
 ("116", "S", 4, 26.4, 33.3, 3, 0, False, "3 stories (one dormer on the north front)"),
 ("118", "S", 4, 20.8, 29.2, 2, 0, False, "2 1/2 stories"),
 ("120", "S", 5, 20.3, "lidar", 2, 0, False, "2 1/2 stories with 122, the oldest houses (NHL); ridge not read on the sheet"),
 ("122", "S", 5, 20.3, "lidar", 2, 0, False, "as 120"),
 ("124", "S", 5, 18.5, 27.8, 2, 0, False, "the Elfreth's Alley Museum with 126 (the association), 2 1/2 stories"),
 ("126", "S", 5, 18.5, 27.8, 2, 0, False, "the museum, with 124"),
 ("128", "S", 5, 19.7, 26.0, 2, 0, False, "2 1/2 stories"),
 ("130", "S", 5, 18.3, 26.8, 2, 0, False, "with 132, 2 1/2 stories; its L&I outline's LiDAR heights (19-24 m) take in the taller rear building, so HABS only"),
 ("132", "S", 5, 18.3, 26.8, 2, 0, False, "as 130"),
 ("134", "S", 5, 27.8, 29.0, 3, 0, False, "3 stories, narrow; low confidence on the sheet; LiDAR unusable (as 130)"),
]
EXTRA = [("116", "a 26 m2 rear piece of 116"), ("117R", "the rear building behind 117")]   # flat, at the LiDAR median


def axis_along(ring):
    (_, _), u, L, W, _, _ = axes_m(ring)
    b = math.degrees(math.atan2(u[0], u[1])) % 180
    diff = min(abs(b - ALLEY_DEG % 180), 180 - abs(b - ALLEY_DEG % 180))
    return "long" if diff < 45 else "short"


def facade(eave_m, stories, pent):
    rows = [{"t0_m": est(1.0, "m", "First-floor sills over the raised basements; our estimate."), "t1_m": est(2.6, "m", "First-floor heads; our estimate."),
             "width_m": est(1.0, "m", "Windows drawn 1 m wide (the 1 m rule).")}]
    tops = [(3.8, 5.3), (6.6, 7.8), (9.2, 10.0)]
    for k in range(stories - 1):
        t0, t1 = tops[k]
        if t1 < eave_m - 0.3:
            rows.append({"t0_m": est(t0, "m", "Upper-floor sills, about 2.8 m a floor; our estimate."), "t1_m": est(t1, "m", "Upper-floor heads; our estimate."),
                         "width_m": est(1.0, "m", "Windows drawn 1 m wide (the 1 m rule).")})
    f = {"bay_m": est(2.4, "m", "Two or three window bays across a 12-21 ft front (HABS elevations); our spacing."), "window_color": "window", "rows": rows,
         "surround": {"width_m": est(0.25, "m", "White or cream window trim (research notes: photos), a drawing cue."), "color": "trim"},
         "min_len_m": est(3.0, "m", "The house fronts and rears, 3 m or wider.")}
    if pent:
        f["bands"] = [{"t0_m": est(2.9, "m", "The pent eave between the first and second floors (HABS elevations: research notes), a dark band 0.6 m deep (a drawing cue)."),
                       "t1_m": est(3.5, "m", "As the band's base."), "color": "roof"}]
    return f


parts, rings, li_ids, tops = [], [], [], []
for addr, side, sheet, eave_ft, ridge_ft, stories, dormers, pent, note in HOUSES:
    o = by_addr[addr][0] if addr != "116" else next(x for x in by_addr["116"] if x["id"] == 309803)
    h = o["heights"]
    eave = est(round(ft(eave_ft), 2), "m", f"No. {addr}'s front cornice, {eave_ft:.1f} ft; " + SC.format(sheet) + f". {note}.")
    blk = {"type": "block", "outline": src(o["ring"], "lon, lat", LI, f"L&I footprint objectid {o['id']} ({o['props']['address']})."),
           "eave_m": eave, "wall_color": "brick", "facade": facade(ft(eave_ft), stories, pent and side == "N")}
    if ridge_ft is None:
        blk["roof"] = {"form": "flat", "color": "roof_flat"}
        top = ft(eave_ft)
    else:
        if ridge_ft == "lidar":
            ridge = lidar(h["p90_m"], "m above ground", slug, f"90th-percentile surface height inside L&I {o['id']} (the ridge isn't read on HABS sheet {sheet})")
            top = h["p90_m"]
        else:
            ridge = est(round(ft(ridge_ft), 2), "m", f"No. {addr}'s ridge, {ridge_ft:.1f} ft; " + SC.format(sheet) + ".")
            top = ft(ridge_ft)
        blk["roof"] = {"form": "gable", "ridge_m": ridge, "axis": axis_along(o["ring"]), "color": "roof", "gable_color": "brick"}
        if dormers:
            blk["roof"]["paint"] = {"dormer": {
                "w_m": est(1.2, "m", "Dormers drawn 1.2 m wide (the 1 m rule); the HABS elevations draw them about 3-4 ft."),
                "h_m": est(1.6, "m", "Up the slope; our estimate."),
                "pitch_m": est(6.8 if dormers == 2 else 20.0, "m", f"{dormers} dormer{'s' if dormers > 1 else ''} on the front (HABS sheet {sheet}); the spacing centers {'two' if dormers > 1 else 'one'} on the roof."),
                "shape": "arch" if addr == "127" else "rect", "color": "trim", "opening_color": "window",
                "faces_deg": est(round((ALLEY_DEG + (90.0 if side == "N" else -90.0)) % 360, 1), "degrees",
                                 "Only the front slope, toward the alley: square to its bearing (ALLEY_DEG); HABS draws no rear dormers.")}}
    tops.append(top)
    parts.append(blk)
    rings.append(o["ring"])
    li_ids.append(o["id"])
for addr, what in EXTRA:
    o = next(x for x in by_addr[addr] if x["id"] not in li_ids)
    z = o["heights"]["p50_m"]
    parts.append({"type": "block", "outline": src(o["ring"], "lon, lat", LI, f"L&I footprint objectid {o['id']} ({o['props']['address']}), {what}."),
                  "eave_m": lidar(z, "m above ground", slug, f"median surface height inside L&I {o['id']} ({what}; HABS draws no elevation of it)"),
                  "wall_color": "brick", "roof": {"form": "flat", "color": "roof_flat"}})
    tops.append(z)
    rings.append(o["ring"])
    li_ids.append(o["id"])
TOP = max(tops)

d = {
 "slug": slug, "name": "Elfreth's Alley", "wikidata": "Q3050836", "kit": "gabled_row",
 "about": ("The residential alley between Front and Second streets north of Arch (a National Historic Landmark district): small "
           "brick houses of two to four stories, built between about 1720 and 1836, 'typical urban dwellings of the period with their "
           "facades flush on the sidewalk' (NHL), either side of a 15 ft alley. Pitched roofs with their ridges along the alley, single "
           "or paired dormers, pent eaves on the 2 1/2-story houses and flat roofs on 125 and 136. Each house is a block on its own L&I "
           "footprint, its eave and ridge scaled from the 1931 HABS street elevations."),
 "footprint": {"polygons": rings, "source": LI,
               "note": "The L&I footprints addressed on Elfreth's Alley (29 houses and two rear pieces); 106, 136 and 138 have no footprint of their own in the L&I data and aren't modeled.",
               "replaces": {"li_footprint_ids": li_ids, "osm_ways": [338853375]}},
 "dims": {
  "ground_navd88_m": lidar(by_addr["124"][0]["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 307641 (124 Elfreth's Alley; the alley falls about 1.2 m toward Front Street)"),
  "alley_width_m": feet(15, 0, NHL, NHL_N + ", p. 3: 'Wells donated 5 feet of land ... while Gilbert, who owned the land on the north, donated 10 feet.' The LiDAR's open strip: 4.0-4.8 m (research notes)."),
  "house_count": src(32, "houses", "https://en.wikipedia.org/wiki/Elfreth%27s_Alley", "Wikipedia: 'The street has 32 houses, built between 1703 and 1836.' The NHL boundary text counts 15 buildings on the north side and 13 on the south."),
  "height_total_m": est(round(TOP, 2), "m", "The model's top: the tallest ridge scaled from the HABS elevations (121's 40 ft) or LiDAR reading among the houses."),
 },
 "colors": {
  "brick": photo_color(slug, "1_wikimedia_commons.jpg", (1600, 1100, 1820, 1600), P1, "Red brick of a house front in sun"),
  "trim": {"rgb": [226, 218, 200], "estimate": True, "method": "report", "reason": "White or cream window trim and dormers (research notes: photos); our pick."},
  "window": {"rgb": [44, 44, 48], "estimate": True, "method": "report", "reason": "Dark multi-pane sash openings; our pick."},
  "roof": aerial_color(m, "li", 307641, "The museum's (124) roof seen from above, dark brown-gray; the north side's gables take it too"),
  "roof_flat": aerial_color(m, "li", 490257, "No. 125's flat roof seen from above"),
 },
 "kit_params": {"parts": parts, "windows": "detail paint (kit_params.parts facade): two or three window rows per house with trim; pent-eave bands on the 2 1/2-story north-side fronts; painted dormers"},
 "credits": [LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, ODBL, "Measured drawings: " + HABS_N + ", https://www.loc.gov/item/pa1211/",
             "Reference photo: Alberto-g-rovi / Wikimedia Commons, CC BY 3.0, " + P1],
 "review": {"open_questions": [
  "106, 136 and 138 have no L&I footprint of their own and aren't modeled (the base map keeps whatever covers them).",
  "The south side's dormers and pent eaves are on its north fronts, which face away; its rear walls get plain window rows (their layout isn't documented).",
  "No written brick, shutter or roof colors; the brick is sampled from a CC BY 3.0 photo, the roofs from the aerial, the trim our pick.",
  "120 and 122's ridges and the rear pieces' heights are LiDAR readings; 130, 132 and 134 take HABS only (their L&I outlines catch a taller rear building).",
 ]},
}
write(d)
