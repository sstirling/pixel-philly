"""Builds config/landmarks/city_hall.json (see dossier_lib.py for how and why).

Usage: uv run python scripts/dossiers/city_hall.py
"""
from dossier_lib import *

slug = "city_hall"
m = measure(slug)
ASCE = "https://www.asce.org/about-civil-engineering/history-and-heritage/historic-landmarks/philadelphia-city-hall"
BOOK = "https://archive.org/details/illustrateddescr00phil"
BOOK_N = ("Illustrated Description of Philadelphia's New City Hall (Frederick Turner, 1901-09), Library of Congress copy; "
          "read in the OCR text, https://archive.org/download/illustrateddescr00phil/illustrateddescr00phil_djvu.txt")
SSP = "https://skyscraperpage.com/b178"
WIKI = "https://en.wikipedia.org/wiki/Philadelphia_City_Hall"
INQ = "https://inquirer.com/philly/opinion/commentary/philadelphia-lighting-public-spaces-20180706.html"
EGP = "https://philadelphiaencyclopedia.org/?p=5264"
PH22 = ("https://commons.wikimedia.org/wiki/File:Jack_Boucher,photographer,August_1982,_elevated_view_of_main_(north)_facade_-_"
        "The_New_Public_Buildings,_Penn_Square,_Broad_and_Market_Streets,_Philadelphia,_Philadelphia_County,_HABS_PA,51-PHIL,327-22.tif")
P22 = ("Scaled from HABS PA-1530 photo 22 (Jack Boucher, 1982, near-frontal north facade, public domain, " + PH22 + ") at about "
       "0.107 m/px across (wing plus curtain, 139 ft from the booklet) and 0.098 m/px up (the booklet's story heights); "
       "about +-15%. ")
P22T = ("Scaled from HABS photo 22 (" + PH22 + ") on the tower at about 0.12 m/px (the 26 ft clock dial and the 37 ft statue agree); "
        "about +-15%. ")
HABSD = "https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1000/pa1054/data/pa1054data.pdf"
HABSD_N = "HABS PA-1530 data pages (Library of Congress, public domain)"
PH1 = "https://commons.wikimedia.org/wiki/File:A_view_down_Broad_Street.jpg"
RT = ("Scaled from HABS photo 22 (" + PH22 + ", the north face; the TIFF at about 0.212 ft/px between the 361 ft clock center and the 548 ft "
      "statue top), with HABS photo 8 (https://www.loc.gov/item/pa1054/) for the corners; about +-5 to 10 ft, more with perspective. ")
li = outline(m, "li", 489522)
g = li["heights"]["ground_m"]

masonry = ft(337, 4.5)
clock_top = masonry + ft(67, 8)
dome_top = clock_top + ft(105, 7)
total = ft(548)

d = {
 "slug": slug, "name": "Philadelphia City Hall", "wikidata": "Q1138183", "kit": "mansard_tower",
 "about": ("Second Empire main block (486 ft 6 in by 470 ft around a 200 ft courtyard) with mansard wings, four center "
           "pavilions and four corner pavilions, and the tower on the north side of the courtyard: masonry to 337 ft, "
           "a metal clock story and dome, and the 37 ft William Penn statue, 548 ft in all. Published heights come from "
           "ASCE and the 1901-09 Turner booklet; the LiDAR confirms the total and supplies the roof peaks, which the "
           "booklet's pavilion figures stop below (see center_pavilion_top_m). The model replaces the L&I footprint "
           "and every LiDAR part inside it."),
 "footprint": {"polygon": li["ring"], "source": LI,
               "note": "L&I footprint objectid 489522 (1400 JOHN F KENNEDY BLVD), the whole building including the courtyard ring.",
               "replaces": {"li_footprint_ids": [489522], "osm_ways": [], "osm_relations": [4720912]}},
 "dims": {
  "ground_navd88_m": lidar(g, "m NAVD88", slug, "median classified-ground return in a 3-15 m ring around L&I 489522"),
  "height_total_m": feet(548, 0, ASCE, "To the top of the statue. The Turner booklet gives 547 ft 3 1/2 in. "
                         f"LiDAR check: the tower top (OSM way 333316163-333316166) reaches {outline(m,'osm',333316166)['heights']['max_m']} m above ground."),
  "tower_masonry_top_m": feet(337, 4.5, BOOK, f"{BOOK_N}. OCR garbles the first digit ('2^7 feet 4 1/2 inches'); ASCE gives 337 ft, and the stage sum below closes on the published total."),
  "clock_story_height_m": feet(67, 8, BOOK, BOOK_N),
  "dome_height_m": feet(105, 7, BOOK, BOOK_N + ". The external covering of the dome, from the top of the clock story to the statue base."),
  "statue_base_m": src(r(dome_top), "m", BOOK, "Sum of the three stages above (510 ft 7 1/2 in); SkyscraperPage gives 511 ft to the base of the statue (unconfirmed)."),
  "statue_height_m": feet(37, 0, ASCE, "The booklet's table also says 37 ft; its text says 36 ft 8 in. Bronze, by Alexander Milne Calder; faces northeast (Encyclopedia of Greater Philadelphia)."),
  "tower_base_width_m": feet(90, 0, BOOK, BOOK_N + ". '90 feet square at the base, gracefully falling off at each story.'"),
  "dome_base_octagon_m": feet(56, 0, BOOK, BOOK_N + ". Octagon diameter where the dome springs."),
  "clock_center_height_m": feet(361, 0, BOOK, BOOK_N + ". Table: 'Centre of Clock Face 361 ft. above Pavement' (OCR '3f)l', read as 361); SkyscraperPage also gives 361 ft (unconfirmed). It falls inside the clock story, as it should."),
  "clock_diameter_m": feet(26, 0, WIKI, "Wikipedia cites the City's virtual tour (now offline). The Turner booklet's OCR shows '2^ feet' (second digit garbled); not checked against the scan."),
  "clock_count": src(4, "count", BOOK, "One dial per side of the clock story."),
  "main_block_ns_m": feet(486, 6, BOOK, "ASCE rounds to 486 ft."),
  "main_block_ew_m": feet(470, 0, ASCE),
  "courtyard_side_m": feet(200, 0, BOOK, BOOK_N + ". Square."),
  "cornice_height_m": src(r(ft(18, 3.5) + ft(33, 6) + ft(35, 7)), "m", BOOK,
                          "Sum of the basement (18 ft 3 1/2 in), principal (33 ft 6 in) and second (35 ft 7 in) story heights in the booklet's table: 87 ft 4 1/2 in, the cornice below the mansard story."),
  "main_block_height_m": feet(128, 0, BOOK, BOOK_N + ". The 'receding wings' between the pavilions. LiDAR check: wing parts (OSM 336681406, 333316164) have median surface heights of "
                          f"{outline(m,'osm',336681406)['heights']['p50_m']} and {outline(m,'osm',333316164)['heights']['p50_m']} m above ground."),
  "center_pavilion_width_m": feet(90, 0, BOOK, BOOK_N),
  "center_pavilion_height_m": feet(202, 10.5, BOOK, BOOK_N + ". About 11 m below the LiDAR roof peaks (center_pavilion_top_m); the figure probably stops at the base of the pavilion roofs or their crestings. Not used for the roof peak."),
  "center_pavilion_top_m": lidar(sum(outline(m,'osm',i)['heights']['p99_m'] for i in (335828092,335828087,335828090,333316171))/4, "m above ground", slug,
                                  "mean of the 99th-percentile surface heights of the four center-pavilion roof caps (OSM 335828092, 335828087, 335828090, 333316171)"),
  "corner_pavilion_side_m": feet(51, 0, BOOK, BOOK_N + ". Square."),
  "corner_pavilion_height_m": feet(161, 0, BOOK, BOOK_N + ". About 9 m below the LiDAR roof peaks (corner_pavilion_top_m); see center_pavilion_height_m."),
  "corner_pavilion_top_m": lidar(sum(outline(m,'osm',i)['heights']['p99_m'] for i in (335828082,335828088,335828084))/3, "m above ground", slug,
                                  "mean of the 99th-percentile surface heights of three corner-pavilion pyramidal roofs (OSM 335828082, 335828088, 335828084; the fourth, 335828085, has a LiDAR spike)"),
  "floors": src(7, "stories", ASCE, "Wikipedia gives 9 (counting mezzanines); the booklet: basement plus three principal stories, the top one a mansard."),
  "basement_story_m": feet(18, 3.5, BOOK, BOOK_N + ". 'Basement Story 18 ft. 3 1/2 in.' The granite story."),
  "principal_story_m": feet(33, 6, BOOK, BOOK_N + ". 'Principal Story 33 ft. 6 in.'"),
  "second_story_m": feet(35, 7, BOOK, BOOK_N + ". 'Second Story 35 ft. 7 in.' The three add up to cornice_height_m."),
  "third_story_center_m": feet(26, 6, BOOK, BOOK_N + ". 'a third story in the centre pavilions of 26 feet 6 inches', marble."),
  "attic_center_m": feet(15, 0, BOOK, BOOK_N + ". 'with an attic over the central pavilions of 15 feet'; above it the pavilion's roof."),
  "attic_corner_m": feet(13, 6, BOOK, BOOK_N + ". 'and over the corner pavilions of 13 feet 6 inches' (OCR 'C)' read as 6); above it the pavilion's roof."),
  "portal_width_m": feet(18, 0, BOOK, BOOK_N + ". The four entrance 'Archways of 18 feet in width by 30 feet in height'."),
  "portal_height_m": feet(30, 0, BOOK, BOOK_N + ". Same sentence."),
 },
 "colors": {
  "window": photo_color(slug, "2_loc_habs.jpg", (443, 612, 447, 615), "https://www.loc.gov/resource/hhh.pa4092.color.361726c",
                        "A curtain window on the south facade: median of the 4 x 3 px box, nothing dropped (the opening is only a few pixels wide)", drop_dark=0.0),
  "portal": photo_color(slug, "2_loc_habs.jpg", (343, 650, 353, 670), "https://www.loc.gov/resource/hhh.pa4092.color.361726c",
                        "Inside the south entrance arch", drop_dark=0.0),
  "marble_lit": photo_color(slug, "2_loc_habs.jpg", (340, 430, 390, 500), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "Sunlit marble on the masonry tower"),
  "marble_facade": photo_color(slug, "2_loc_habs.jpg", (285, 600, 330, 640), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "South facade, marble with windows, in partial shade"),
  "granite_base": photo_color(slug, "2_loc_habs.jpg", (290, 670, 330, 685), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "Granite basement story"),
  "mansard_photo": photo_color(slug, "2_loc_habs.jpg", (395, 572, 440, 586), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "Mansard roof, side view"),
  "mansard_roof": aerial_color(m, "osm", 336681405, "Mansard roof seen from above (south wing)"),
  "roof_terrace": aerial_color(m, "osm", 333316164, "Light flat roof areas and parapets (north wing)"),
  "dome": photo_color(slug, "2_loc_habs.jpg", (350, 300, 385, 335), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "Metal dome, daylight"),
  "clock_face_day": photo_color(slug, "2_loc_habs.jpg", (357, 368, 370, 382), "https://www.loc.gov/resource/hhh.pa4092.color.361726c",
                                "Clock dial in daylight: dark teal glass with light numerals and hands. Lit at night, the dials were yellow until the LED conversion and are now 'creamy white' (Inquirer, 2018, " + INQ + ")"),
  "tower_metal": photo_color(slug, "1_wikimedia_commons.jpg", (880, 1215, 905, 1290), PH1,
                             "Painted metal of the clock story, sunlit; the dome is the same paint (HABS: the iron was 'painted grey to resemble stone'; today it reads near-white). The photo is hazy, so this is a little blue"),
  "statue": photo_color(slug, "2_loc_habs.jpg", (363, 242, 372, 262), "https://www.loc.gov/resource/hhh.pa4092.color.361726c", "Bronze statue of William Penn against the sky"),
 },
 "kit_params": {
  "tower_center": src(outline(m, "osm", 333316163)["centroid"], "lon, lat", OSMW.format(333316163), "Centroid of the OSM tower part (tagged height 137.77 m). The booklet: the tower 'rises from the north side of the court-yard.'"),
  "tower_stages": [
   {"name": "masonry tower", "z0_m": src(0, "m above ground", ASCE, "From the street."), "z1_m": "tower_masonry_top_m", "plan": "square",
    "width_bottom_m": "tower_base_width_m",
    "width_top_m": est(r(outline(m, "osm", 333316163)["area_m2"] ** 0.5, 2), "m",
                       "Side of a square with the area of OSM way 333316163 (the tower part tagged 137.77 m, 604 m2). The booklet gives only the 90 ft base and says the tower 'falls off at each story'; no published width at the clock stage.")},
   {"name": "clock story", "z0_m": "tower_masonry_top_m", "height_m": "clock_story_height_m", "plan": "square",
    "width_m": est(r(outline(m, "osm", 333316163)["area_m2"] ** 0.5, 2), "m", "As the masonry tower's top width: the clock story sits on it (OSM way 333316163 area)."),
    "clock_faces": "clock_count", "clock_center_m": "clock_center_height_m", "clock_diameter_m": "clock_diameter_m"},
   {"name": "dome", "height_m": "dome_height_m", "plan": "octagon", "width_bottom_m": "dome_base_octagon_m",
    "width_top_m": est(3.0, "m", "The dome narrows to the statue's pedestal; no published figure. About the statue's 9 ft shoulder width (booklet) plus a pedestal margin.")},
   {"name": "William Penn statue", "z0_m": "statue_base_m", "height_m": "statue_height_m", "plan": "figure",
    "width_m": feet(9, 0, BOOK, BOOK_N + ". 'The width across the shoulders is 9 feet' (OCR '<)', read as 9).")},
  ],
  "tower_detail": {
   "note": "Stages, openings and sculpture of the tower above the main block, for kit_mansard_tower (Nov. 27, second pass). Heights above ground.",
   "base_top_m": est(r(ft(195)), "m", RT + "The plain base shaft steps in through splayed corners at about 168-193 ft; its top about 195 ft."),
   "middle_width_m": est(r(ft(74)), "m", RT + "About 69-74 ft across a face above 195 ft (the 90 ft base 'falling off at each story', booklet)."),
   "middle_top_m": est(r(ft(273)), "m", RT + "The middle stage ends under an entablature with a frieze of round medallions at about 269-279 ft."),
   "top_width_m": est(r(ft(70)), "m", RT + "About 70 ft across at the top marble stage; the clock story above it matches."),
   "lower_balcony_m": est(r(ft(197)), "m", RT + "A balustraded balcony on corbels across each face's central bay, about 197 ft. No published height."),
   "upper_balcony_m": feet(296, 0, BOOK, BOOK_N + ". 'Height of Upper Balcony 296 ft.' (table). The top stage's sill balcony scales to about 285-290 ft in HABS photo 22; probably the same balcony."),
   "balcony_width_m": est(9.0, "m", RT + "The balconies span each face's central bay, between the corner piers."),
   "balcony_depth_m": est(1.2, "m", "Projection of the balconies past the wall; drawn so their shadow line survives at 0.2 m/px."),
   "cornice_depth_m": est(0.8, "m", "Projection of the stage cornices (and the main block's) past the wall below; drawn as slabs so the drawing gets a shadow line. No published figure."),
   "cornice_m": est(1.0, "m", "Drawn thickness of each cornice slab (the granite cap on the marble is 18 in, booklet; drawn at 1 m, the thinnest band that survives)."),
   "triple_arch_m": est([1.0, 2.7], "m wide, m tall", RT + "Three small round-arched windows per face just above the lower balcony, at about 204-213 ft."),
   "middle_window_m": est([3.6, 10.4], "m wide, m tall", RT + "One tall round-arched window per face, about 230-264 ft, split by mullions into three lights."),
   "top_window_m": est([3.4, 10.0], "m wide, m tall", RT + "The top stage's large round-arched window per face, in a columned frame, from the balcony up."),
   "column_m": est(1.0, "m", RT + "Width (and drawn depth) of the tower's paired Corinthian columns: two pairs per face flank the top-stage window and the clock dial."),
   "column_pairs_s_m": est([4.0, 5.4], "m from the face center", RT + "Centers of each pair's two columns from the face's center line, both sides."),
   "medallion_m": est(1.0, "m", RT + "The frieze's round medallions, drawn at 1 m every 2.5 m (the thinnest mark that survives)."),
   "clock_corner_chamfer_m": est(2.5, "m", RT + "The clock story's corners are recessed, rounded drums: drawn as a chamfer cut off each corner."),
   "dial_frame_m": est(0.6, "m", "The dial's light ring frame (Commons photo, " + PH1 + "; CC BY 4.0)."),
   "hands_m": src([ft(9), ft(16)], "m long (hour, minute)", BOOK, BOOK_N + ". 'hour hands are 9 feet long', 'minute hands ... sixteen feet long' (the minute hand with its counterweight; drawn to 0.9 of the dial radius). Drawn at 10:10, our pick."),
   "hood_m": est(1.0, "m", RT + "The arched hood over each dial: drawn as a 1 m shadow arch over the dial frame."),
   "eagle_span_m": feet(12, 0, HABSD, HABSD_N + ": 'On each of the four faces of the tower, between the statues, perches a bronze eagle with a wing spread of 12 feet'; Wikipedia (" + WIKI + "): 'perched above the tower's four clocks'."),
   "eagle_height_m": est(1.8, "m", RT + "The eagle on the dial hood at the foot of the dome, about 400-405 ft."),
   "group_height_m": feet(24, 0, HABSD, HABSD_N + ": 'Below the dome, four colossal bronze statues adorn the four corners of the tower. Each stands 24 feet tall.' Early settlers and Lenape figures (HABS), not the booklet's 'four quarters of the earth'."),
   "group_width_m": est(2.4, "m", RT + "Each group on a round pedestal at a corner of the clock story's top; drawn as a tapering block about as wide as its pedestal."),
   "group_pedestal_m": est(1.5, "m", RT + "Height of the groups' round pedestals."),
   "collar_m": est([r(ft(477)), r(ft(31))], "m above ground, m across", RT + "A cylindrical collar starts at about 477 ft, about 31 ft across."),
   "platform_m": est(r(ft(493)), "m", RT + "Observation platform railing at about 493 ft (Wikipedia: 'now enclosed by glass')."),
   "pedestal_m": est(r(ft(15)), "m", RT + "The fluted, bell-shaped pedestal under the statue, about 15 ft across, to the statue's base (about 510.6 ft)."),
   "oculus_m": est([r(ft(459)), 1.6], "m above ground, m across", RT + "One round window per dome face in an ornate frame, at about 456-463 ft."),
   "louver_m": est([0.45, 0.55], "share of the dome face's width, share of its height", RT + "Each dome face has a tall recessed panel of horizontal louvers."),
   "statue": {"facing_deg": src(45.0, "degrees", WIKI, "Faces northeast (Wikipedia)."),
              "pose": src("one hand, holding a scroll, rests on a tree trunk; the other is outstretched", "text", BOOK,
                          BOOK_N + ": 'resting one hand, containing a scroll, on a section of a tree trunk, with the other hand outstretched'. The outstretched arm is the right one in the photos."),
              "arm_m": feet(15, 8, BOOK, BOOK_N + ". The arm's length; drawn reaching forward and out from the right shoulder."),
              "coat_m": feet(19, 8, BOOK, BOOK_N + ". The coat's length."),
              "hat_m": src([r(ft(7)), r(ft(3))], "m long, m high", BOOK, BOOK_N + ": 'The hat is 3 feet high and 7 feet long.'")},
  },
  "pavilions": {"center": {"count": src(4, "count", BOOK, "One entrance pavilion per front."), "width_m": "center_pavilion_width_m", "top_m": "center_pavilion_top_m", "roof": "pyramidal"},
                "corner": {"count": src(4, "count", BOOK, "One per corner."), "side_m": "corner_pavilion_side_m", "top_m": "corner_pavilion_top_m", "roof": "pyramidal"}},
  "mansard": {"eave_m": "cornice_height_m", "ridge_m": "main_block_height_m",
              "run_m": est(4.5, "m", "Horizontal run of the mansard slope from the cornice to the flat roof. Not published; a steep Second Empire mansard (about 70 degrees) over the 12.4 m from the cornice (87 ft 4 1/2 in) to the wings' 128 ft gives about 4.5 m, consistent with the HABS photo.")},
  "paint": {
   "bays": "each front, corner to corner: corner pavilion (1 bay) | curtain (4) | wing (3) | center pavilion (3) | wing (3) | curtain (4) | corner pavilion (1); counted in HABS photo 22, the booklet's plan photo agrees",
   "wing_length_m": est(19.0, "m", P22 + "177 px: the wing's three bays and its end piers."),
   "wing_bays": src(3, "count", PH22, "Counted in HABS photo 22."),
   "wing_bay_m": est(5.1, "m", P22 + "47.5 px, window axis to axis."),
   "curtain_bay_m": est(5.7, "m", P22 + "53.5 px, window axis to axis."),
   "window_width_m": est(2.0, "m", P22 + "17.5-20 px on both marble stories."),
   "wing_principal_window_m": est(6.1, "m", P22 + "62 px, arched head; the booklet's 'three windows 21 feet high' in the Mayor's reception room agree."),
   "wing_second_window_m": est(4.9, "m", P22 + "50 px, arched head."),
   "curtain_principal_window_m": est(4.7, "m", P22 + "47 px, square head; a 2.0 m mezzanine window above it (curtain_mezzanine_window_m)."),
   "curtain_mezzanine_window_m": est(2.0, "m", P22 + "20 px."),
   "curtain_second_window_m": est(3.1, "m", P22 + "32 px, with a 2.5 m window above it (curtain_second_upper_window_m)."),
   "curtain_second_upper_window_m": est(2.5, "m", P22 + "25 px."),
   "cornice_band_m": est(1.2, "m", P22 + "The cornice alone, about 12 px; with its frieze up to 2.2 m."),
   "dormer_width_m": est(4.0, "m", P22 + "37 px: the pedimented surround of the wing and curtain dormers, one per bay."),
   "dormer_height_m": est(4.0, "m", P22 + "About as tall as the surround is wide, read off the photo, plus its pediment (drawn at a third of the width)."),
   "dormer_opening_m": est(1.6, "m", P22 + "15 px."),
   "center_dormer_width_m": est(8.3, "m", P22 + "77 px: the center pavilions' dormer aedicule; opening 2.3 m (21 px)."),
   "center_dormer_opening_m": est(2.3, "m", P22 + "21 px."),
   "corner_window_m": est([2.8, 5.6], "m wide, m tall", P22 + "The corner pavilions' single arched window per story, 27 px wide at the pavilion's local 0.097 m/px."),
   "column_m": est(1.0, "m", "Width and drawn depth of the pavilions' freestanding columns; HABS photo 7 (https://www.loc.gov/item/pa1054/) shows fluted Corinthian columns about a meter thick."),
   "center_columns_s_m": est([3.2, 4.6, 7.6, 11.5, 12.9], "m from the pavilion center line, both sides",
                             "Ten columns per story across a center pavilion: a pair each side of the central bay, a single column, and a pair at each edge (counted in HABS photo 7, https://www.loc.gov/item/pa1054/); spacing scaled to the 90 ft pavilion."),
   "corner_columns_s_m": est([2.1, 3.3], "m from the pavilion center line, both sides", "Paired columns flanking the corner pavilions' central bay (HABS photo 7, https://www.loc.gov/item/pa1054/; HABS photo 22)."),
   "pilaster_m": est(1.0, "m", "Flat pilasters between the wing bays ('Arched, eliptical and pedimented window openings, divided by flat pilasters, stand in groups of three and four', " + HABSD_N + ", " + HABSD + "); drawn 1 m wide."),
   "surround_m": est(0.4, "m", P22 + "The carved window surrounds, about 4 px; drawn as a 0.4 m light frame (a drawing cue around marks that are already at least 1 m)."),
   "string_course_m": est(0.5, "m", "Drawn projection of the string course between the principal and second stories (HABS photo 22)."),
   "porthole_m": est(1.6, "m", "The round 'porthole' dormers of the center pavilions' convex mansards (" + HABSD_N + ": 'A Mansard roof with convex slopes, porthold and pedimented dormers'); size scaled in HABS photo 22."),
   "tower_arch_m": est([2.9, 8.2], "m wide, m tall", P22T + "The single arched opening per face on the stage below the clock (24 x 68 px)."),
   "tower_triple_arch_m": est([1.0, 7.2], "m wide, m tall", P22T + "Each of the three arched openings per face on the next stage down (8 x 60 px)."),
   "shadow_note": "Shadow lines (under the cornice and the story course) use marble_facade, the photo's marble in shade; they are drawing cues at least 0.8 m tall so they survive at 0.2 m/px.",
  },
  "windows": "detail paint (kit_params.paint): dark openings per bay on the marble stories, entrance arches, dormers on the mansard, arched openings on the tower; no generic window grid",
 },
 "credits": [ODBL, LIDAR_CREDIT, AERIAL_CREDIT, LI_CREDIT,
             "Reference photo: Historic American Buildings Survey, HABS PA-1529 (Library of Congress, public domain), https://www.loc.gov/item/pa4092/"],
 "review": {"open_questions": ["Check the clock diameter (26 ft) and the masonry-top figure against the booklet scan or the NPS NHL nomination (scanned, not yet read)."]},
}
write(d)
