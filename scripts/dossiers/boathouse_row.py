"""Builds config/landmarks/boathouse_row.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/boathouse_row.py
"""
from dossier_lib import *

slug = "boathouse_row"
m = measure(slug)
NHL = "https://npgallery.nps.gov/GetAsset/9506b040-fe2b-4eb2-b28b-292c298648e7"
NHL_N = "NHL nomination, 'Boat House Row' (National Park Service, June 1985)"
HABS = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1118/data/pa1118data.pdf"
P1 = "https://commons.wikimedia.org/wiki/File:Boathouse_Row-wide.JPG"

# (numbers, club, built, architect, style, materials, stories, roof, NHL PDF page, outline kind, outline id)
H = [
 ("2-3", "Fairmount Rowing Association (with the former Quaker City Barge Club)", "1904; #3 1860", "Walter Smedley (#2)", "Georgian Revival; #3 Gothic Revival",
  "Flemish-bond brick; #3 stone", 2.5, "hipped with three gabled dormers; #3 steep roof with a cross gable", "11-12", "li", 242452),
 ("4", "Schuylkill Navy headquarters, Hollenback House (former Pennsylvania Barge Club)", "ca. 1892; second floor 1912", "Louis Hickman; 1912 addition C. E. Schermerhorn",
  "Eastlake base, half-timber upper", "stone ground floor; half-timber and stucco upper, later aluminum siding", 2.5, "gabled", "12-13", "osm", 664678412),
 ("5", "Crescent Boat Club", "1869-71; two stories added 1890-91", "Charles Balderston (enlargement)", "eclectic",
  "stone ground floor; brick, timber and stucco above", 3, "hipped with an eyebrow dormer", "13", "osm", 60945611),
 ("6", "Bachelors Barge Club", "1893-94", "Hazlehurst & Huckel", "Mediterranean",
  "Pompeiian brick ground floor; pebble-dash stucco second story", 2.5, "hipped with flared pedimented dormers; six-arch second-floor arcade facing north", "13-14", "osm", 60945635),
 ("7-8", "University Barge Club (#8 formerly Philadelphia Barge Club)", "1870-71; altered 1893, 1901", "unknown", "Shingle (originally Second Empire)",
  "green serpentine ground story (HABS); shingled upper", 2, "steep hipped roof down to the ground-floor top; bays with pyramidal roofs", "14-15", "li", 74343),
 ("9", "Malta Boat Club", "1873; additions 1901", "George W. and William D. Hewitt (1901)", "Victorian Gothic core, Tudor additions",
  "granite ground story; shingle, stucco and half-timber upper", 3.5, "the tallest house on the Row, with a fourth level", "15", "osm", 664678411),
 ("10", "Vesper Boat Club", "1873; additions 1898", "Howard Hagar (1898)", "Victorian Gothic core",
  "stone; brick and shingle addition", 2, "second-floor turret with conical roof; rear bay pyramidal", "15", "osm", 60945645),
 ("11", "College Boat Club (Penn)", "1874-75; additions ca. 1920, 1938, 1969, 1980-81", "unknown; 1980-81 Francis Cauffman Wilkinson & Pepper", "Victorian Gothic",
  "stone (brownstone, HABS); frame gables; stucco additions", 2, "hipped (original); steep with cross gables (HABS)", "16", "osm", 60945640),
 ("12", "West Philadelphia Rowing Club (Penn A.C.)", "1878; additions 1968, 1981", "unknown", "Victorian",
  "stone; stucco additions", 1.5, "gable with cross gables (HABS)", "16-17", "osm", 60945641),
 ("13", "Undine Barge Club", "1882-83", "Furness and Evans", "eclectic",
  "rough-hewn Trenton sandstone (HABS)", 2.5, "rear pavilion with curved walls and a hipped roof", "17", "osm", 60945642),
 ("14", "Philadelphia Girls Rowing Club", "1860", "James C. Sidney", "Italianate",
  "rough-hewn granite (HABS)", 1.5, "square cupola with three arched openings on each side; bracketed eaves", "18", "osm", 60945643),
 ("15", "Sedgeley Club", "1902-03", "Arthur H. Brockie", "Shingle and Colonial Revival",
  "shingled frame", 1.5, "moderately pitched with three hipped dormers; early-19th-century lighthouse at the north end", "18", "osm", 60945644),
]
houses, rings, li_ids, osm_ids, roof_colors = [], [], [], [], {}
LI_OF = {"4": 486529, "5": 486529, "6": 485972, "9": 485381, "10": 485381, "11": 245484, "12": 243739, "13": 484536, "14": 486600, "15": 485308}
for num, club, built, arch, style, mat, stories, roof, page, kind, oid in H:
    o = outline(m, kind, oid)
    h = o["heights"]
    what = f"{kind} {oid}"
    srcurl = LI if kind == "li" else OSMW.format(oid)
    houses.append({
     "number": num, "club": club, "built": built, "architect": arch, "style": style, "materials": mat, "roof_form": roof,
     "source": NHL, "source_note": f"{NHL_N}, PDF p. {page}" + ("; materials marked HABS from HABS PA-1650 (1974), " + HABS if "HABS" in mat + roof else ""),
     "outline": src(o["ring"], "lon, lat", srcurl, f"{'L&I footprint' if kind == 'li' else 'OSM way'} {oid}" + (f"; L&I {LI_OF[num]} covers it" if num in LI_OF else "") + "."),
     "stories": src(stories, "stories", NHL, f"{NHL_N}, PDF p. {page}."),
     "body_m": lidar(h["p50_m"], "m above ground", slug, f"median surface height inside {what}"),
     "ridge_m": lidar(h["p99_m"], "m above ground", slug, f"99th-percentile surface height inside {what} (ridges, towers, cupolas)"),
     "roof_color": f"roof_{num}",
    })
    roof_colors[f"roof_{num}"] = aerial_color(m, kind, oid, f"Roof of #{num} from above; tree crowns over the roofs can tint it")
    rings.append(o["ring"])
    (li_ids if kind == "li" else osm_ids).append(oid)
    if num in LI_OF and LI_OF[num] not in li_ids:
        li_ids.append(LI_OF[num])
# Roof colors live on the houses; the dossier-level colors are the shared materials
d = {
 "slug": slug, "name": "Boathouse Row", "wikidata": "Q2907541", "kit": "gabled_row",
 "about": ("The rowing clubs' boathouses on the east bank of the Schuylkill below the Fairmount dam (1860-1904; a "
           "National Historic Landmark): stone or brick ground floors at the water, half-timber, stucco or shingle "
           "upper stories, and steep hipped, gabled and turreted dark roofs, outlined in lights at night. Each house "
           "is modeled on its own outline, with its club, date, style, materials, stories and roof form from the NHL "
           "nomination and its heights and roof color measured. #1 (Plaisted Hall) has no outline near the Row in "
           "the L&I or OSM data and is left out for now."),
 "footprint": {"polygons": rings, "source": LI,
               "note": "Per-house outlines: OSM ways where OSM splits the houses (#4-#6, #9-#15; ODbL), L&I footprints for #2-3 and #7-8. Every L&I footprint they overlap is replaced.",
               "replaces": {"li_footprint_ids": li_ids, "osm_ways": osm_ids}},
 "dims": {
  "ground_navd88_m": lidar(outline(m, "osm", 664678411)["heights"]["ground_m"], "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around #9 (OSM 664678411)"),
  "house_count": src(15, "boathouses", NHL, NHL_N + ", PDF p. 3: 'The fifteen boathouses of Boat House Row stand along the east bank of the Schuylkill River north of the Fairmount Water Works.' Numbers 2-3 and 7-8 are each one building."),
  "tallest": src("9", "house number", NHL, NHL_N + ", PDF p. 15: Malta's additions created 'the tallest house on the Row'. The LiDAR agrees on the body (median) height."),
 },
 "colors": {
  "roof_slate": photo_color(slug, "1_wikimedia_commons.jpg", (1227, 761, 1318, 795), P1, "Dark roof across the river, lightened by haze; render darker"),
  "stone": photo_color(slug, "1_wikimedia_commons.jpg", (1034, 875, 1068, 909), P1, "Stone ground story"),
  "stucco": photo_color(slug, "1_wikimedia_commons.jpg", (1432, 784, 1466, 818), P1, "White stucco between half-timbering"),
  "red_gable": photo_color(slug, "1_wikimedia_commons.jpg", (1102, 784, 1125, 818), P1, "Red-painted gable trim"),
  **roof_colors,
  "trim": {"rgb": [236, 234, 226], "estimate": True, "method": "report",
           "reason": "White painted trim along the eaves, gables and window frames (" + P1 + "); a few pixels wide in the photo, too thin to sample, so this white is our pick."},
  "timber": {"rgb": [72, 54, 44], "estimate": True, "method": "report",
             "reason": "Dark half-timbering on the stucco upper stories (" + P1 + "); too thin to sample, so this dark brown is our pick."},
  "window": photo_color(slug, "1_wikimedia_commons.jpg", (1190, 885, 1225, 925), P1, "Inside an open boat-bay arch: the dark of an opening", drop_dark=0.0),
  "outline_lights": {"rgb": [255, 250, 235], "estimate": True, "method": "report",
                     "reason": "Night only: 6,400 LEDs that can show 16 million colors (NBC10, 2024); warm white is our pick for the default. Which edges they outline is not documented; follow the photos."},
 },
 "kit_params": {"houses": houses,
                "paint": {
                 "note": "Per house on the walls and slopes the camera sees (Nov. 27): white trim along the eaves and gable rakes, white-framed windows on each story, dark half-timbering on half-timbered upper stories, and gabled dormers where the NHL nomination names them.",
                 "trim_m": est(0.6, "m", "Drawn width of the eave and rake trim; the boards read about 0.3-0.5 m in the photo (" + P1 + "), drawn at 0.6 m to survive at 0.2 m/px."),
                 "window_m": est([1.2, 1.7], "m wide, m tall", "Typical upper-story window, scaled in the photo (" + P1 + ") against the about 3 m boat-bay arches."),
                 "window_bay_m": est(3.0, "m", "Typical window spacing along a wall, same photo."),
                 "frame_m": est(0.3, "m", "White frame around each window, a drawing cue."),
                 "timber_m": est([0.45, 1.5], "m wide, m apart", "Half-timber posts on the stucco stories, same photo; drawn at 0.45 m."),
                 "dormer_m": est([2.4, 2.2], "m wide, m tall", "Gabled dormers on the roof slopes, same photo."),
                },
                "lights": "outline lights along eaves and gables at night only (Fairmount Park Conservancy: first lit 1979, LEDs 2005, relit March 7, 2024)"},
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT, "Reference photo: Jeffrey M. Vinocur, CC BY 2.5, " + P1],
 "review": {"open_questions": ["#1 Plaisted Hall: no outline found within 380 m (L&I or OSM); find it on the aerial.",
                               "Roof colors from the aerial can include overhanging trees (leaf-on imagery); check against the photos in Phase 1.",
                               "Story counts differ between the NHL nomination and HABS for some houses (e.g. #12)."]},
}
write(d)
