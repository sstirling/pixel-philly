"""Builds config/landmarks/psfs.json (see dossier_lib.py for how and why).

Phase 3, batch "towers_blocks". Howe & Lescaze's PSFS Building (1932), now
the Loews Philadelphia Hotel, at 12th and Market: a dark granite base, the
office wing of limestone piers and buff brick spandrels on Market, the
black brick spine behind it rising to 492 ft, and the PSFS sign, its 27 ft
letters facing east and west on the office wing's roof.

The plan and the parts' colors come from the OpenStreetMap building:parts
(ODbL); their heights match the 2022 LiDAR to within a meter or two.

Usage: uv run python scripts/dossiers/psfs.py
"""
from dossier_lib import *

slug = "psfs"
m = measure(slug)
NHL = "https://npgallery.nps.gov/GetAsset/08bfe106-f049-4339-be2a-f54f118f8d1a"  # NRHP/NHL nomination, NRIS 76001667
WHYY = "https://whyy.org/articles/psfs-sign-to-flip-from-neon-to-led/"
P1 = "https://commons.wikimedia.org/wiki/File:PSFSBuilding1985.jpg"
li = outline(m, "li", 491477)


def o(oid):
    return outline(m, "osm", oid)


def part(oid, what):
    return src(o(oid)["ring"], "lon, lat", OSMW.format(oid), f"OSM way {oid}, {what} (ODbL).")


def osm_h(oid, key, what):
    return src(float(o(oid)["props"][key]), "m", OSMW.format(oid),
               f"OSM {key}={o(oid)['props'][key]} on way {oid}, {what}; the LiDAR's median inside it is {o(oid)['heights']['p50_m']} m (ODbL).")


def osm_rgb(oid, what):
    hx = o(oid)["props"]["building:colour"].lstrip("#")
    return {"rgb": [int(hx[i:i + 2], 16) for i in (0, 2, 4)], "source": OSMW.format(oid), "method": "osm",
            "note": f"OSM building:colour=#{hx} on way {oid}, {what} (ODbL)."}


BASE, WING, SIGN, SPINE, WEST_LOW, WEST_HIGH, SOUTH, STRIP, WEST_BLOCK, NOTCH = (
    336594395, 338481671, 338329002, 336594398, 338426266, 336594399, 333012751, 336594397, 338426267, 338329003)
FLOOR = (139.0 - 21.0) / 32  # an estimate: see floor_height_m

# The sign's OSM outline is a U: two panels, east and west, joined at one
# end. Only the west panel's outer face carries letters toward the camera;
# painting the whole outline lettered the east panel's back too (Nov. 28)
from shapely.geometry import Polygon as _Poly
_sr = o(SIGN)["ring"]
(_cx, _cy), _u, _L, _W, _to_m, _to_ll = axes_m(_sr)
_g = _Poly([_to_m(p) for p in _sr])
_west = 1.0 if (-_u[1], _u[0])[0] < 0 else -1.0  # v = perp(u); which side is west


def _half(side):
    h = _g.intersection(_Poly([_to_m(p) for p in rect_in(_sr, _L + 2, _W / 2, across=side * _W / 4)])).buffer(0)
    h = max(getattr(h, "geoms", [h]), key=lambda q: q.area)
    r = [_to_ll(p) for p in list(h.exterior.coords)[:-1]]
    return r + [r[0]]


SIGN_W, SIGN_E = _half(_west), _half(-_west)

d = {
 "slug": slug, "name": "PSFS Building (Loews Philadelphia Hotel)", "wikidata": "Q1548457", "kit": "tower_stages",
 "about": ("George Howe and William Lescaze's Philadelphia Saving Fund Society building (1930-32), the Loews Philadelphia "
           "Hotel since 2000, at the southwest corner of 12th and Market: a base of polished dark gray granite; the office "
           "wing toward Market, limestone piers with matte buff brick spandrels and windows in groups; the spine of black "
           "and gray glazed brick behind it, 491 ft (NHL); and on the office wing's roof the PSFS sign, letters about 27 ft "
           "tall facing east and west. The 1948 TV tower on the spine isn't drawn (too thin to keep)."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 491477 (1200 MARKET ST, 'Loews Philadelphia Hotel'); OSM way 42784724 outlines the same building, its parts listed below.",
               "replaces": {"li_footprint_ids": [491477],
                            "osm_ways": [42784724, BASE, WING, SIGN, SPINE, WEST_LOW, WEST_HIGH, SOUTH, STRIP, WEST_BLOCK, NOTCH]}},
 "dims": {
  "ground_navd88_m": lidar(li["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 491477"),
  "height_total_m": feet(491, 0, NHL, "NHL nomination: 'The PSFS Building, with its 36 stories, is 491 feet high'. The LiDAR puts the spine's roof at 150 m (492 ft), so the figure is to the spine, not the sign (research notes)."),
  "base_m": osm_h(BASE, "height", "the granite base under the office wing"),
  "wing_m": osm_h(WING, "height", "the office wing's roof"),
  "sign_base_m": osm_h(SIGN, "min_height", "the sign's foot on the office wing's roof"),
  "sign_top_m": lidar(o(SIGN)["heights"]["p50_m"], "m above ground", slug, "median surface height inside OSM way 338329002 (the sign; research notes: 145-147 m)"),
  "spine_m": osm_h(SPINE, "height", "the spine"),
  "west_low_m": osm_h(WEST_LOW, "height", "the light-colored lower part at the spine's west end"),
  "west_high_m": lidar(o(WEST_HIGH)["heights"]["p50_m"], "m above ground", slug, "median surface height inside OSM way 336594399 (above min_height 128)"),
  "west_high_z0_m": osm_h(WEST_HIGH, "min_height", "the dark upper part at the spine's west end"),
  "south_m": osm_h(SOUTH, "height", "the south block (hotel)"),
  "strip_m": osm_h(STRIP, "height", "the base along 12th Street"),
  "west_block_m": osm_h(WEST_BLOCK, "height", "the block beside the office wing at the party line"),
  "notch_m": osm_h(NOTCH, "height", "a small dark part by the spine"),
  "letter_m": feet(27, 0, WHYY, "WHYY gives 26 ft ('the 26-foot high letters'); Wikipedia 27 ft; scaled from HABS photo PA-1533-13, about 26.6 ft (research notes)."),
  "floor_height_m": est(round(FLOOR, 3), "m", "The office wing from the base (21 m, OSM) to its roof (139 m) over about 32 floors: the NHL nomination's 36 stories less about four in the base and banking hall (its 'twenty-seven floors of office space' sit within them). Drawn one window row per floor; the count is ours."),
 },
 "colors": {
  "granite": osm_rgb(BASE, "the base (polished dark gray granite, NHL)"),
  "limestone": osm_rgb(WING, "the office wing (limestone piers, buff brick spandrels)"),
  "spine": {"rgb": [52, 56, 62], "estimate": True, "method": "report",
            "reason": "The spine's 'black and gray glazed brick' (NHL); OSM's building:colour=#697A82 on way 336594398 drew a light blue-gray slab, lighter than the spine in the HABS color photo (" + P1 + "), so this near-black is our pick."},
  "sign_panel": osm_rgb(SIGN, "the sign (blue in the 1985 HABS color photo; its color today isn't confirmed)"),
  "letters": {"rgb": [240, 238, 230], "estimate": True, "method": "report", "reason": "White letters on the panel by day (Wikipedia; WHYY), our pick."},
  "window": {"rgb": [52, 60, 70], "estimate": True, "method": "report", "reason": "Dark gray-blue glass in the office wing's window groups (HABS color photo " + P1 + "), our pick."},
  "roof": aerial_color(m, "li", 491477, "The roofs seen from above"),
 },
 "kit_params": {
  "parts": [
   {"type": "block", "outline": part(SOUTH, "the south block"), "eave_m": "south_m", "wall_color": "granite", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(STRIP, "the base along 12th Street"), "eave_m": "strip_m", "wall_color": "granite", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(WEST_BLOCK, "beside the office wing"), "eave_m": "west_block_m", "wall_color": "granite", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(NOTCH, "by the spine"), "eave_m": "notch_m", "wall_color": "spine", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(BASE, "the base under the office wing"), "eave_m": "base_m", "wall_color": "granite", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(WING, "the office wing"), "z0_m": "base_m", "eave_m": "wing_m", "wall_color": "limestone",
    "roof": {"form": "flat", "color": "roof"},
    "facade": {"bay_m": est(round(38.5 / 6, 3), "m", "Six bays between seven limestone piers on each long face (HABS photos, research notes), over the wing's 38.5 m."),
               "window_color": "window",
               "rows": [{"t0_m": est(round(k * FLOOR + 1.1, 3), "m", "A floor's window group, the floor height above the last (research notes: windows in sets of four)."),
                         "t1_m": est(round(k * FLOOR + 2.9, 3), "m", "The glass band, about half the floor (buff brick spandrels between)."),
                         "width_m": est(5.0, "m", "A group of four windows filling the bay between piers.")} for k in range(31)],
               "pilaster": {"width_m": est(1.0, "m", "The limestone piers, about 3 ft (a drawing cue at the smallest kept width)."), "color": "limestone"},
               "min_len_m": est(20.0, "m", "The long east and west faces and the Market front.")}},
   {"type": "block", "outline": est(SIGN_E, "lon, lat", "The east half of OSM way 338329002 (the sign's east panel and its end); its letters face east, away from the camera."),
    "z0_m": "sign_base_m", "eave_m": "sign_top_m", "wall_color": "sign_panel", "roof": {"form": "flat", "color": "sign_panel"}},
   {"type": "block", "outline": est(SIGN_W, "lon, lat", "The west half of OSM way 338329002: the sign's west panel, whose letters face the camera."), "z0_m": "sign_base_m", "eave_m": "sign_top_m", "wall_color": "sign_panel",
    "roof": {"form": "flat", "color": "sign_panel"},
    "facade": {"bay_m": est(40.0, "m", "No windows: the sign panel is one field."), "window_color": "letters", "rows": [],
               "text": [{"text": "PSFS", "t0_m": est(0.3, "m", "The letters fill the panel (research notes: panel about 27.6 ft, letters 26.6 ft, HABS photo PA-1533-13)."),
                         "t1_m": "letter_m", "letter_w_m": est(5.2, "m", "The 'P' about 17 ft wide, HABS photo PA-1533-13 (research notes)."),
                         "pitch_m": est(10.0, "m", "Letter centers about 36 ft (11 m) apart in the same photo, drawn at 10 m so the four letters fit the sign's 36 m (LiDAR)."), "color": "letters"}],
               "min_len_m": est(20.0, "m", "The sign's two long faces, east and west.")}},
   {"type": "block", "outline": part(SPINE, "the spine"), "eave_m": "spine_m", "wall_color": "spine", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(WEST_LOW, "the spine's west end, lower part"), "eave_m": "west_low_m", "wall_color": "limestone", "roof": {"form": "flat", "color": "roof"}},
   {"type": "block", "outline": part(WEST_HIGH, "the spine's west end, upper part"), "z0_m": "west_high_z0_m", "eave_m": "west_high_m", "wall_color": "spine",
    "roof": {"form": "flat", "color": "roof"}},
  ],
  "windows": "detail paint (kit_params.parts facade): the office wing's window groups between limestone piers, one row per floor; the PSFS letters on the sign",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Jack E. Boucher, HABS, public domain, " + P1],
 "review": {"open_questions": ["The spine's south face, which the camera sees, has no documented window pattern; drawn plain.",
                               "The sign panel's color today (blue in 1985, dark in recent photos); the letters' exact layout.",
                               "1234 Market (86 m) stands against the west side and hides most of the office wing's west face below that height."]},
}
write(d)
