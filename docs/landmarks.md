# v19 landmarks: dossiers and sources

The v19 landmarks and bridges are modeled in 3D by hand, the way v18 modeled the Ben Franklin and Walt Whitman bridges (see `docs/landmarks_plan.md` for why). Each model is built from a dossier, `config/landmarks/<slug>.json`, which records everything the model needs and where each value came from. This file explains the format, how the measured values are made, and the sources for each structure.

## Dossier format

| Key | What it holds |
|---|---|
| `slug`, `name`, `wikidata`, `kit` | Identity. `kit` must match `config/landmarks/index.json`. |
| `about` | What the model covers, what it leaves to the LiDAR, and which sources lead. |
| `footprint` | `polygon` (or `polygons`, one per building) in lon/lat, the outline the model replaces, with its `source` and the L&I footprint IDs and OSM ways it `replaces`. |
| `dims` | Every dimension, as `{value, unit, source, note}` or `{value, unit, estimate: true, reason}`. |
| `colors` | `{rgb, source, method, ...}`. A color from a reference photo names the file and pixel box (`photo`); a color from the aerial names the outline it was sampled in (`aerial`); a color nobody published is an estimate with a reason. |
| `kit_params` | The kit's inputs: stages, pavilions, houses, field, roof and so on. A value is a record like those in `dims`, the name of a `dims` key (any key ending in `_m` must be one), or a plain description. |
| `credits` | Credit lines for OSM, the LiDAR, the aerial, footprints and reference photos. |
| `review` | Open questions for Stephen or for Phase 1. |

The rules are enforced by `pixelphilly.landmark_dossier.check()` and `tests/test_landmark_dossiers.py`:

- No bare numbers in `dims` or `kit_params`: every number sits in a record with an `https://` source or an estimate flag and a reason of more than 10 characters, the same rule as `config/bridge_structures.json`.
- The footprint is closed, valid and within 150 m of the index point (800 m for bridge kits).
- Each kit's required values are present (`KIT_REQUIRED` in `landmark_dossier.py`).
- Every color read from a photo is recomputed from its file and box, and every color read from the aerial is compared with the measurement output (within 1 of each channel).

Feet are converted at 0.3048 m and stored in meters to three decimals; the published figure is kept in the note.

Each dossier is written by its builder, `scripts/dossiers/<slug>.py` (shared helpers in `scripts/dossiers/dossier_lib.py`), which holds the sources, conversions and estimate reasons in code. To change a dossier, edit its builder and rerun it (`uv run python scripts/dossiers/city_hall.py`), not the JSON. The builders read the measurement output and the reference photos, which aren't in git; rebuild those first with `scripts/50_landmark_measure.py` and `scripts/19_landmark_refs.py`.

## Measured values

`scripts/50_landmark_measure.py <slug>...` measures each structure on two City datasets and writes `output/landmarks/measure/<slug>.json`:

- **2022 LiDAR** (PASDA 7154, gridded at 0.5 m in `data/processed/<area>_lidar_grid.npz`). For every L&I footprint and OSM building or `building:part` outline within a radius of the structure: the 50th, 90th and 99th percentile and maximum surface height above ground, where ground is the median classified-ground return in a 3-15 m ring around the outline. Single-cell maxima are noisy (spikes past 200 m beside City Hall), so dossiers cite percentiles.
- **2024 City aerial** (3-inch tiles, cached at zoom 19). The median color inside each outline after dropping the darkest quarter of pixels (shadows).
- **Stadiums** (`bowl_stats`): the field as the low, flat region at the bowl's center, with its rectangle, compass bearing, center, level relative to the street and its own outline (a concave hull; a baseball field isn't a rectangle). It also records the stand table (90th-percentile height per 4 m band out from that outline and 15-degree compass sector), stand heights in twelve 30-degree sectors, and the 95th-percentile height per 2 m along the field's half-axes (the seating rake). The long axis always points along the reported bearing, so a profile's `pos` end is known. Percentiles rather than maxima keep single-cell LiDAR spikes out.
- **Arena** (`dome_stats`): the roof as the connected region above 70% of the outline's 99th-percentile height, with its rectangle, crown (99th percentile), eave and cross-section.
- **Bridges**: median and maximum height per 10 m along each OSM bridge way, within 6 m of it.

A value measured this way cites the dataset (PASDA for the LiDAR, the City imagery service for the aerial) and names the script and the output in its note. The measurement output isn't in git; rerunning the script rebuilds it.

Dimension sources, in order of preference: HABS/HAER measured drawings and reports (`data/landmarks/drawings.json`; none exist for the pilot eight), owners' and official pages, National Park Service nominations, OSM tags (ODbL), the LiDAR, and secondary pages, with Wikipedia last and marked as such. Reference photos (`data/landmarks/manifest.json`, license-checked) are used only for colors and counts, never fed to the drawing model.

## Building the models (Phase 1)

`src/pixelphilly/landmarks3d.py` turns a dossier into scene geometry. A region or atlas config turns it on with `"landmarks3d": [slugs]`; without that key, every scene is byte-identical to before (checked on `atlas_cityhall_fac`: scene, QA and ground texture).

**How it plugs into the build** (`scripts/05_build_scene.py`):

1. After the bridge structures, `add_landmarks` removes what each model replaces:
   - every part of the L&I footprints the dossier lists;
   - any other part at least half inside the model's plan, such as LiDAR "structures".

   For the arena (`"replace": "inside_model"`), only parts under the roof go, so its lower blocks stay as LiDAR.
2. It adds the model:
   - **Prisms** carry a fixed wall color and a fixed top color, and no `facade` key, so they get no window grid. The one exception is the bridge deck, whose top keeps the aerial's road surface.
   - **Tubes** are spires, masts, arch ribs, hangers and truss members.
   - **Colored triangle groups** go into the scene's `roof_facets` list, which `render/render.js` draws as plain lit meshes.
3. `landmark_ground` paints the NFL field lines into the ground texture: border, yard lines every 5 yards and hash marks, at the rulebook's dimensions.

**What each kit builds:**

| Kit | Structure | Geometry |
|---|---|---|
| `mansard_tower` | City Hall | Main block around the courtyard to the cornice; a mansard rising from the cornice to the wings' height over its run; square center and corner pavilions with pyramidal roofs to the LiDAR peaks; the tower stepping in from its 90 ft base; the clock story with a dial on each face; an octagonal dome; the statue. |
| `tower_stages` | One Liberty Place | OSM's tagged parts as stages, gabled tops along or across as tagged, a pyramidal spire and a mast tube to 945 ft. |
| `stadium_bowl` | the Linc, Citizens Bank Park | 4 m bands outward from the field's measured outline, cut into 24 compass sectors. Each piece takes its height from the dossier's stand table, which holds the 90th-percentile LiDAR height per band and sector. The height is the median of the 3 x 3 neighborhood, which drops noise clusters (90-135 m at Citizens Bank Park). Heights within a sector never fall going outward up to the sector's highest band, are capped at the measured rim, and stay as measured past the rim. The Linc's canopy color goes on sideline pieces (at least 25 degrees off the field axis) above the midpoint of the sideline and end-zone rim heights. |
| `arena_dome` | the arena | A box to the eave and a barrel roof from the measured cross-section, scaled to the measured crown. |
| `colonnade_portico` | the Art Museum | The footprint to the eave with a pitched roof to the LiDAR peak, and the east portico: 8 columns, entablature and pediment. |
| `gabled_row` | Boathouse Row | Each house on its outline: a stone ground story, a stucco or stone upper story, and a gable or hipped roof by its nomination description. The eave is estimated as twice the median roof height minus the ridge. |
| `arch_bascule` | Tacony-Palmyra | Deck segments along the measured profile, stone piers, two parabolic arch ribs with hangers and bracing, and three half-through trusses. The bascule is drawn closed. |

**Primitives:** `roof_field` builds any pitched roof over any outline, including outlines with holes. It densifies the outline, triangulates the polygon, and sets each vertex's height from its distance to the edge, capped at the top. A short run gives a mansard with a flat top; half the width gives hips and ridges. The other primitives are `rect`, `ngon`, `pyramid`, `gable`, `dome`, `disc` (painted details 3 cm off a wall) and `parabola`.

**Constants:** values in the kits that aren't dimensions of a structure are modeling resolution, set in the module: band width, sector count, segment counts and the detail offset. Every dimension comes from the dossier. Estimates the kits needed were added to the dossiers with reasons:
- City Hall's mansard run;
- the Art Museum's roof run, portico placement and pediment slope;
- One Liberty's mast thickness;
- the Tacony-Palmyra's deck thickness, pier positions and sizes, rib and hanger sizes, truss depth and span placement.

**Alignment and repaint:**
- `scripts/09_check_alignment.py` now projects tubes (as their centerline widened by the radius), since the renderer draws them in the mask.
- `scripts/10_repaint_water.py` adds the landmark models to the protected zones when the flag is on.

**QA:** `_qa.json` gets `landmarks3d`: per landmark, the counts, the parts replaced, notes on what isn't placed, and `landmark_fit`. That is the rms and worst difference between each prism's top and the LiDAR's 90th percentile over the part of the prism no taller prism covers. It is reported, not a gate, because spires and statues are thinner than the LiDAR grid.

**Results on the pilot spots (Nov. 26):** all eight build, render and pass `09_check_alignment.py`, tubes included.

| Structure | Fit rms (m) | Note |
|---|---|---|
| City Hall | 15.8 | |
| One Liberty | 56.6 | OSM's shaft parts leave a 160 m² strip at the 9.65 m base height where the LiDAR sees the 176 m shaft; open question in the dossier |
| the Linc | 11.2 | |
| Citizens Bank Park | 10.4 | Worst part is a LiDAR noise cluster the model correctly ignores |
| the arena | 8.9 | |
| the Art Museum | 8.8 | |
| Boathouse Row | 6.2 | |
| the Tacony-Palmyra | n/a | A bridge; no ground level |

The review sheet is `output/landmarks/phase1_review/index.html`, with the v18 crop, the new render and the reference photo for each.

**Verification spots:** `config/atlas_lm_<slug>.json`, one per pilot structure. Each is a 500 m box (900 m for the bridge) around the dossier footprint, with the `_fac` spots' camera at 0.2 m/px.

## Drawing the pilot (Phase 2)

Phase 2 draws each pilot spot twice, at the same 0.2 m/px and with the map's settings (Lightning 8, the `qe2511_oldcity_r16_v1` style LoRA, seed 0, the standard prompt):
- **Baseline:** with the model turned off. `PP_LANDMARKS3D=off` makes every landmark hook a no-op, so the spot builds as v18 would. Raw data is keyed by config name, so a second config would mean fetching everything again.
- **Model:** with the model on.

Comparing the two on the same ground isolates what the model changes.

```bash
uv run python scripts/52_landmark_pilot.py          # plan and cost only (234 frames, about $2.57, estimate)
uv run python scripts/52_landmark_pilot.py --go     # build, draw on Modal, collect, repair water
uv run python scripts/51_landmark_review.py         # output/landmarks/pilot_review/index.html
```

**How `52_landmark_pilot.py` runs:**
- It goes through the atlas-spot steps: 05, 06 color and mask, 09 (a FAIL stops that spot before GPU spend), `15_joint_sample.py --full --volume --detach`, `--collect` until the drawing is in, and `10_repaint_water.py --invented-water fix`.
- All spots go through each phase together: build and launch every baseline, collect and repair them, then do the same for every model.
- Before the next build overwrites them, it copies each variant's renders and masks to `renders_<variant>/` and `masks_<variant>/`.
- It is resumable. A launched drawing (`call.json`) is never launched again, and finished builds and repairs are recorded in `output/landmarks/pilot_state.json`.

**What `51_landmark_review.py` shows:**
- For each landmark: the v18 map, the model render, the baseline and model drawings cropped to the same ground, and the reference photo.
- The landmark's QA.
- For each drawing, the scale test's quality measures: border seam, flat share, invented color, worst registration shift and invented-water blobs.

## Painted detail (Nov. 27)

The pilot drawings showed that the drawing model only draws what the render shows. Big shapes and strong painted marks (City Hall's clock dial, the Linc's yard lines) survived. Plain walls got a generic window grid, and flat colored tiers turned into rooftops. So each kit now paints its own structure's detail onto the render.

**How paint works (`src/pixelphilly/landmarks3d.py`):**
- **Surfaces:** a `Plane` is a wall (`wall_plane`, `ring_walls`) or a roof slope (`slope_plane`). Shapes are drawn in the plane's own coordinates: `st_rect`, `st_arch` (round-headed opening), `st_gable` (pediment or dormer gable).
- **Placement:** `bays()` spreads a motif evenly along a wall.
- **Only what the camera sees:** `Parts.paint` keeps only surfaces facing the map camera (bearing 54, elevation 45; `faces_camera`). The rest would add facets and show nothing.
- **No new scene records:** painted shapes are colored facets in the existing `roof_facets` list, `DETAIL_OFFSET_M` (3 cm) off the surface. Overlapping shapes take layers, each a further 3 cm out, so an opening over its surround doesn't z-fight. `render/render.js` is unchanged.
- **Size rule:** marks are kept at about 1 m or larger (5 px at 0.2 m/px), the smallest that survived the pilot drawings. Where a real detail is thinner (a precast cap, a brace), the dossier says it is drawn at 1 m.

**Values:** sizes live in each dossier's `kit_params.paint`, validated like every other kit parameter: sourced, or estimates with a reason. Most estimates are scaled from a reference photo against a published dimension, with about ±15% error. The research notes, with every URL and quote, are in the session notes (`research_paint_sizes.md`). The sources for each structure are below.

**What each kit paints:**
- **City Hall (`paint_city_hall`, `paint_tower`, `pavilion_columns`, `build_tower`, `build_penn`):**
  - the granite basement;
  - dark openings per bay, arched on the wings and square with mezzanine windows on the curtains, each in a light carved surround;
  - flat pilasters between the wing bays;
  - the four entrance arches;
  - the cornice with a shadow line under it;
  - pedimented dormers on the mansard, with a light trim line along its eave and top;
  - an arched window per bay on the courtyard fronts the camera sees.

  The pavilions are marble up to the booklet's third story and attic, with a steep mansard above carrying a large dormer; the center pavilions add round porthole dormers. The second pass also builds real geometry, because a projecting slab gives the drawing a shadow line that paint can't:
  - the main cornice and the string course between the principal and second stories, as projecting slabs;
  - freestanding columns on the pavilion fronts the camera sees: ten per story on a center pavilion, a pair each side of a corner pavilion's central bay.

  The main block's roof is a light flat top inside slate mansard slopes. `roof_field` takes a `fill` grid so the wide flat top triangulates locally, and `split_flat` colors as flat only what is at least one mansard run inside the outline. Before that, long tilted triangles spanning the roof drew as light streaks across the slate.
- **City Hall's tower (`kit_params.tower_detail`, second pass):**
  - **Stages:** three marble stages step in, at 90 ft, about 74 ft and about 70 ft wide, each under a projecting cornice. There is a balcony on each face of the middle stage and at the booklet's 296 ft upper balcony.
  - **Windows:**
    - the base shaft above the roof gets two narrow arched windows;
    - the middle stage gets three small arches, a tall window in three lights, light corner piers and a frieze of medallions;
    - the top stage gets the large arched window between paired columns.
  - **Clock story:**
    - light painted metal, with chamfered corners for the recessed corner drums;
    - paired columns flanking each dial, the hood's shadow arch, and bronze hands at 10:10;
    - an eagle on each face at the foot of the dome;
    - the four bronze figure groups, 24 ft (HABS), on pedestals at the corners.
  - **Dome:** octagonal, in the same metal, with a louvered panel and a round window on each face the camera sees, then the collar, the platform and the fluted pedestal.
  - **Penn:** a figure facing northeast, built from the booklet's sizes: legs, coat, 9 ft shoulders, the outstretched right arm, the head and a 7 ft hat. The trunk under his left hand is included too.
- **One Liberty (`curtain_wall`, `crown_lines`):** the shaft takes the existing glass curtain-wall shader (band 8) in the measured glass color, with silver mullions, the derived floor height and an estimated module. The gabled crown carries the floor lines up its slopes and ends.
- **Stadiums (`stand_layout`, `fit_decks`, `kit_stadium_bowl`, `paint_exterior`):**
  - **Stands as regular decks (second pass):**
    - The first raked surface followed every ray's own LiDAR profile, offset from the jagged LiDAR field outline, with 50/50 seat stripes. Stephen called it "abstract art."
    - Rows are now offsets of a rounded convex base: the field outline's convex hull with 10 m corners (`stand_base`).
    - Rays every 5 degrees still sample the LiDAR stand table. Each of the bowl's four sides (split at the base rectangle's corners) climbs one profile: the median of its rays, fit by `fit_decks` into flat decks (one least-squares rake each) and vertical fronts. A front is a stretch steeper than 45 degrees that rises at least 3 m.
    - Sides blend only within 7.5 degrees of a corner. Each ray still ends at its own rim or the footprint, which keeps the Linc's open corners.
  - **Seats:** one color, with a darker 0.6 m row line every 3 m.
  - **Aisles:** light aisles 1 m wide, one per 12 m section (estimate) along the base, run straight up the rake. They skip deck fronts and stop under the canopy.
  - **Deck fronts:** vertical faces in the fascia color. At the Linc, fronts 6 m or taller show the shadowed suite level under a 1.5 m fascia band.
  - **Canopies:** the Linc's sideline canopies are the white top of the rake.
  - **Exteriors:** the back of the stands and the concourse blocks outside the rim get the outer-wall pattern. The Linc gets X-braced panels; Citizens Bank Park gets brick bays with paired windows and a precast cap.
- **Art Museum (`paint_museum`):** proportions read off the wing wall in the frontal photo, as shares of the wall height applied to the LiDAR eave. The walls the camera sees get a darker plinth, two rows of windows between broad light pilasters, the light frieze, a shadow line and a projecting cornice slab. The east portico faces away from the camera. The west portico isn't placed: no source gives its position or size.
- **Boathouse Row (`paint_boathouse`):** per house, on the walls and slopes the camera sees:
  - white trim along the eaves and gable rakes;
  - white-framed windows on each story;
  - dark half-timbering on the half-timbered upper stories;
  - gabled dormers on the camera-facing slope, as many as the NHL nomination names.

  The river fronts face southeast, just out of the camera's view.
- **Tacony-Palmyra (`kit_arch_bascule`, `kit_params.paint`):** the arch rib is a truss. A lower chord springs 34 m inside the upper chord's ends and sits 6.5 m below it at the crown, with a zigzag web; both are estimates scaled from the 1930 photo. The tall piers' arched openings are on the faces across the deck, nearly edge-on to the map camera, so they aren't painted.
- **Arena (`kit_arena_dome`, `vault_curve`):** the roof is built on its measured outline, smoothed by 10 m, and vaulted along the measured cross-section. The rectangular barrel is gone. The "Brow" is a light band under the eave.

**Review and redraw:**

```bash
uv run python scripts/51_landmark_review.py --paint city_hall liberty_place lincoln_financial_field citizens_bank_park xfinity_mobile_arena
uv run python scripts/52_landmark_pilot.py --no-base --tag paint city_hall ...   # plan and cost; add --go to draw
```

- `--paint` writes `output/landmarks/paint_review/`: the pilot render next to the new render. It draws nothing.
- `--tag` gives a second round of drawings its own run name (`qwen_joint_light8_lm_paint`) and its own state, since a launched run is never launched again.
- **The paint redraw (Nov. 27):** the five painted spots were drawn as run `qwen_joint_light8_lm_paint`: 66 frames, about $0.73 (estimate). The sheet now has a paint-drawing column with quality measures next to the pilot drawing's. The composite is `paint_drawing_sheet.jpg`. The drawings kept the paint: City Hall's tower stages, clock story, columns and windows; One Liberty's curtain wall and crown lines; the stadium decks and aisles; the arena's vault. Seam, flat share, invented color, registration and invented water are no worse than the pilot drawings'.
- The second pass (City Hall's tower and main block, the stadium decks) was reviewed the same way. Its composite is `output/landmarks/paint_review/paint_review_sheet_2.jpg`.
- Note that `51_landmark_review.py` without `--paint` rewrites the whole pilot sheet with only the slugs it's given.

## Phase 3: the remaining 39 (from Nov. 27)

The plan is `docs/landmarks_phase3_plan.md`. The 39 structures go in five batches by kind (`config/landmarks/batches.json`); the pilot eight are the batch `pilot`.

**Code layout.** The generic geometry and paint (prisms, roofs, domes, wall and slope planes, painted shapes, camera-facing culling, `Parts`) are in `src/pixelphilly/landmark_parts.py`. The kits, the scene hook and replacement stay in `src/pixelphilly/landmarks3d.py`. Moving the parts out left all eight pilot scenes byte-identical.

**Parts lists.** A dossier can describe its structure as `kit_params.parts`, a list built in order by `landmarks3d.build_parts`, instead of using its kit's fixed recipe:

| Part | What it builds | Main keys |
|---|---|---|
| `block` | A prism on the footprint (or one of its polygons, or a derived outline), with its roof, cornice slab, parapet and facade paint | `outline`, `z0_m`, `eave_m`, `wall_color`; `roof` {`form`: flat, gable, hip, hip_rect, shed or barrel, `ridge_m`, `rise_deg` (shed), `segments` and `ribs` {`spacing_m`, `w_m`, `color`} (barrel), `run_m`, `axis`, `extend_m`, `color`, `gable_color`, `paint`}; `cornice`; `parapet`; `facade`; `curtain` {`glass_color`, `mullion_color`, `floor_m`, `module_m`}: the glass curtain-wall shader, as One Liberty's |
| `roof` | A roof with no walls, over part of a block | `outline`, `eave_m`, `roof` (as a block's) |
| `wall` | A perimeter wall around an outline (Eastern State's), towers as blocks or cones | `outline`, `thick_m`, `top_m`, `z0_m`, `color` |
| `cone` | A frustum, such as a conical roof up to a lantern; with `top_d_m` 0, a spire | `center`, `z0_m`, `base_d_m`, `top_d_m`, `top_m`, `sides` (default 24; 8 an octagonal spire, 4 a pyramid), `face_deg` (compass bearing of one face's outward normal) |
| `portico` | A row of columns in front of a block's wall facing `face_deg`, the entablature over them and an optional pediment | `block`, `face_deg`, `offset_m`, `width_m`, `depth_m`, `columns`, `column_d_m`, `z0_m`, `column_top_m`, `entablature_m`, `pediment_slope` |
| `peristyle` | Columns all around a block (each side's count includes its corners), with the entablature ring | `block`, `offset_m`, `columns_end`, `columns_side`, ... |
| `arc` | Columns on a circle (a half-round colonnade) | `center`, `radius_m`, `from_deg`, `to_deg`, `columns`, ... |
| `dome` | A drum and dome | `center`, `z0_m`, `base_d_m`, `top_d_m`, `height_m`, `drum_m` |
| `lantern` | A round lantern: drum, ring of columns, cornice and low dome | `center`, `z0_m` and its sizes |

**Roof forms.** `gable` and `hip_rect` are exact planes over the outline's minimum rectangle. `hip_rect` with `run_m` shorter than half the width is a mansard with a flat top. `hip` is a distance-field roof (`roof_field`) over the outline itself, for outlines that aren't rectangles. Its triangles across a hip shade as light and dark patches, and the drawing copies them (the Merchants' Exchange, Nov. 28), so prefer `hip_rect` with `roof` and `cone` parts. `roof.paint` (`landmark_parts.paint_roof`) adds lines on the slopes and gable ends the camera sees: `ridge`, `eave` and, on gables, `rake` (the shadow line under a pediment's cornices), each {`w_m`, `color`}; and `dormer` {`w_m`, `h_m` (up the slope), `pitch_m`, `shape` arch or rect, `color` (the frame), `opening_color`}, painted dormers spaced along each camera slope between the hips (`landmark_parts.dormer_shapes`). A mansard without its dormers draws as a plain band (the Union League, Nov. 28). `shed` is one plane rising from the eave edge to the ridge edge on the side the compass bearing `rise_deg` points to, closed by vertical walls: a lean-to aisle against a nave.

A parts list needs no kit code of its own, so a dossier can carry the index's kit name (`block_detail`, `mansard`) without one.

Facade paint can also draw `text`: block letters ({`text`, `t0_m`, `t1_m`, `letter_w_m`, `pitch_m`, `color`}) centered on the walls the camera sees, from a 3 x 5 font (`landmark_parts.BLOCK_FONT`). It suits only letters big enough that each cell is about 1 m (the PSFS sign's 27 ft letters); smaller signs stay as bands.

Facade paint also draws `clock` dials ({`d_m`, `t_m` (the center's height), `color`}), centered on each camera wall at least a dial wide.

**Vaults.** `barrel` is a circular arc across the outline's minimum rectangle, through both eaves and the crown (rise capped at a half circle), built as `segments` flat strips so each shades as one band; `ribs` paints the arched trusses across the strips the camera sees, and the arched end walls take `gable_color`. A gable with `run_m` shorter than half its width stops at a flat deck (Independence Hall).

**Steeples.** A steeple is a stack of existing parts rather than a kit of its own: square stages are blocks on `dossier_lib.square_at` outlines, octagonal stages are blocks on `dossier_lib.ngon_at` outlines (so each face takes facade paint: belfry openings, clock dials), and the spire is a `cone` with `top_d_m` 0 and `sides` 8 or 4.

Facade paint (`landmark_parts.paint_facade`) puts window rows (rectangles or arches) on the walls the camera sees, from meters above the block's base. It adds bands (plinth, frieze, shadow lines), pilasters at the bay lines with a shadow strip, and a light surround around each window.

The validator checks the parts like any kit parameter. Every value is sourced or a reasoned estimate, every color name exists, and a `parts` list stands in for the kit's fixed required keys.

**LiDAR helpers.** Where no source places or sizes a part, builders read the area's LiDAR grid directly:
- `dossier_lib.lidar_blob` gives the center and area of the cells above a height near an outline. The Comcast Technology Center's cooling-tower enclosure and glass blades are placed this way.
- `dossier_lib.lidar_tiers` splits a footprint into height tiers, polygons of cells between given heights, each with its median height. Tiers cut a pitched roof into flat stripes, so use them only for the pieces with no clean roof form.
- `dossier_lib.aerial_ring_color` samples the 2024 aerial inside any traced ring and records the ring, for parts with no measured outline (Eastern State's cellblocks); the dossier tests recompute it from the cached tiles. `dossier_lib.ground_of` gives a ring's own ground level for the LiDAR helpers.
- `dossier_lib.lidar_axes_grid` samples the LiDAR in a footprint's own axes (s along, t across, the same axes as `rect_in`), and `lidar_wing` reads a traced rectangle's height profile across its ridge: the two edges (the eaves, or a lean-to's low and high edges), the top and where it falls. `bearing_across` gives the compass bearing of the +t or -t axis, for a lean-to's `rise_deg`. The Penn Museum's wings are traced this way, because no source gives their heights.
Both record their method in the estimate's reason, and rerunning the builder reproduces them.

**Plan helpers.** Builders derive outlines no dataset has with `dossier_lib.rect_in` (a rectangle aligned to the footprint, such as a cella inside an outline that includes its porticos), `inset`, `axes_m` and `bearing_of`. Each derived outline is an estimate record with its reason.

**Steps per landmark:**

```bash
uv run python scripts/50_landmark_measure.py <slug>        # LiDAR heights, outlines, aerial colors
uv run python scripts/dossiers/<slug>.py                   # the dossier (sources, estimates, parts)
uv run python scripts/53_landmark_spot.py --write <slug>   # config/atlas_lm_<slug>.json
PP_AREA=atlas_lm_<slug> uv run python scripts/01_fetch_buildings.py   # then 02, 03, 04, 04b-04k: the spot's raw layers
PP_AREA=atlas_lm_<slug> uv run python scripts/05_build_scene.py       # then 06, 06 --mode mask, 09, 18
uv run python scripts/51_landmark_review.py --batch <batch>          # the batch's review sheet
uv run python scripts/52_landmark_pilot.py --batch <batch> --no-base  # plan and cost; --go draws (Stephen's go)
```

- `53_landmark_spot.py` reproduces the hand-written pilot spots, checked by `tests/test_landmark_spot.py`. A spot is 500 m square around the footprint's centroid (the index point before there's a dossier), with the owning region's building settings. Its height cap is 80 m, or a tower's height rounded up to 20 m. `--top` raises the cap for a spot whose neighbors stand taller than its landmark, so their tops stay inside the frames: PSFS (1234 Market, 188 m), the Union League, the Penn Museum (the Penn Medicine Pavilion), and the Comcast Center (the Technology Center a block west).
- **Corrected point:** Girard College's index point was on the Junior School, about 350 m from Founder's Hall. A reviewed `coord_override` in `data/landmarks/manifest.json` moves it, and `49_landmark_index.py` carries the override into the index.

### Batch "classical" (Nov. 27)

Research notes, with every URL and quote, are in the session notes (`research_batch1_*.md`). The main sources:
- **Second Bank and Merchants' Exchange:** the HABS measured drawings (PA-137, PA-1028) and their NHL nominations. The HABS sheets' metric scale bars are off by 25-33%, so the drawings were scaled against their foot bars and written dimensions.
- **Founder's Hall:** HABS PA-1731 plan and column sheets, with the LiDAR for the ridge (HABS's 99 ft agrees).
- **Parkway Central Library:** HABS PA-6749 data pages and photos; the order's heights are photo-scaled estimates.
- **Fairmount Water Works:** the HAER PA-51 drawings' dimension strings above the Old Mill House deck, with the deck and the Engine House from the LiDAR.
- **Rodin Museum:** no published dimensions; scaled from a CC0 photo against the Gates of Hell (636.9 x 401.3 cm, museum record).
- **30th Street Station:** the column height from the PhillyHistory blog and SkyscraperPage's roof height (both secondary), with the rest scaled from the 1997 HAER photo.
- **Franklin Institute:** the rotunda's 82 ft (the museum). From the southwest the camera sees the 1990 and 2014 additions. The Karabots Pavilion's galleries are windowless and clad in the original's limestone (Association for Public Art; Building Design + Construction), so these walls get coursing lines and a base instead of windows. The classical porticos face east and north. The Shimmer Wall isn't drawn: no dimensions or position were found, and no license-OK photo of these faces exists (research notes, `research_franklin_additions.md`).

Colors are measured from the picked photos except where a photo's cast makes that wrong, and those are labeled picks:
- Founder's Hall's HABS color film is orange.
- The Water Works photo is at sunset.
- 30th Street's photo is blue.
- The Franklin Institute's only whole-building reference is a colorized postcard.

**Fixes after the first drawings (Nov. 28):**
- **Franklin Institute:** the hall block over the Memorial had landed on the west side, over the Mandell Center's round theater, because of a sign slip in the builder. It now stands behind the east portico. The addition walls are painted as above.
- **Founder's Hall:** the drawing read the roof as flat and added rooftop boxes. The model had drawn only a 2.5 m rise because it mixed two datums: HABS's cornice is above the steps' base, while the LiDAR ridge is above a ground ring about 3 m higher. The LiDAR's own profile across the roof rises 5.6 m (about 13°, as the HABS drawing shows), so the ridge is now the cornice plus that rise. The roof also gets a ridge line and a shadow line under each pediment's cornices (`roof.paint`). The first fix (paint alone, run `_fix`) didn't change the drawing; the corrected pitch (run `_fix2`) did.
- **Lesson:** never combine a height measured from one base (steps, a drawing's datum) with a LiDAR height above the ground ring. Take rises and differences from one source.
- **Merchants' Exchange:** one distance-field hip over the curved outline shaded in patches. It is now a `hip_rect` over the rectangle west of the half-round and a `cone` over the half-round, rising to the lantern.

**Batch 2 roofs (Nov. 28).** Stephen's review of the renders: "the roofs don't look great yet on a few of the more classic style ones." In the first drawings:
- **Union League:** the slate mansard drew as a thin blue band under the flat top. Its geometry follows the sources (cornice about 79 ft, top 95 ft, an 8 ft run), but the arched dormers that make it read as a mansard weren't there. Both mansards now carry painted dormers (`roof.paint.dormer`), at the spacing that fits five across the 15th Street front.
- **Penn Museum:** LiDAR height tiers had cut each low tile roof into flat stripes. The ten wings the LiDAR shows as clean ranges are now rectangles traced in the footprint's axes, with hipped roofs whose eaves and ridges come from each wing's profile (for example the north range, 14.7 m eave and 18.0 m ridge). The south range is a basilica section: a nave roof (21.8 m eave, 24.8 m ridge) with lean-to aisles from 14.6 to 16.1 m (`shed`). The rest of the footprint stays as tiers.
- **Academy of Natural Sciences:** the brick wing's hipped roof survived the drawing; no change.
- **PAFA:** taller buildings to its south hide most of it from this camera; no change.

## Rooftop detail (Dec. 1)

The Phase 4 test drawings showed that a plain model draws as plainly as it renders. Wanamaker's roof was one flat color with two hand-placed boxes, where the v18 building it replaced had sampled the aerial's bulkheads and vents. The models keep fixed-color roofs, since only bridge decks take the aerial. Stephen chose to add the detail as geometry and paint (Dec. 1).

- **Flat roofs** (`pixelphilly.landmark_rooftops.flat_caps`): a model's fixed-color prism tops of at least 150 m² left exposed, after cutting out every prism and facet standing on or rising over them. Bridge decks are excluded, and so are thin rings such as cornices (a top mostly narrower than 4 m).
- **Measured** (`scripts/55_landmark_rooftops.py`, output `output/landmarks/measure/<slug>_rooftops.json`), on the area's 0.5 m LiDAR grid:
  - **Roof reference:** the roof's own height is the 30th percentile of its cells. Heights are read above that surface, not above the model's cap, so a cap a little off the LiDAR still gets each box's true height.
  - **Structures:** cells more than 1.5 m above the roof and at least 1.5 m in from its edge and from anything the model stands on it. They become polygons of 8 m² or more, smoothed and simplified to 1 m, each with its median height.
  - **Reported, not added:** a mass over half the roof (the roof's height was misread) or over 15 m tall (a tower the model should hold) is listed as `skipped`.
  - **Parapets:** the 75th-percentile rise of a band 0.25–1.25 m inside the roof's edge, kept from 0.5 to 3 m. A parapet of a fixed size on every roof was tried first, and it pushed Reading Terminal past its measured height.
- **Into the configs:** `dossier_lib.write` adds a `"rooftops"` block (`structures` with `ring` and `h_m`, and `parapets` with `at` and `h_m`, each height a LiDAR record) whenever the measure exists. Rerun the dossier scripts after 55.
- **Built** (`landmarks3d.build_one`, any kit; `rooftops=False` skips it):
  - each structure is a box on the flat roof that holds its centroid;
  - each measured parapet is a 0.4 m wall ring (`parapet_wall`), unless the dossier already has one.
- **Drawing conventions, not measured:** these give the drawing model texture to keep.
  - **Membrane panels:** strips 3 m wide (an estimate, the width of a single-ply roofing roll) along the roof's long axis, alternating the roof color at 96% and 104%.
  - **Box colors:** walls at 80% of the roof color, tops at 105%.
  - **Opt-out:** `"roof_finish": false` in a dossier turns the panels off.
- **Tests:**
  - `tests/test_landmark_rooftops.py`: synthetic roofs, and Wanamaker's built model.
  - Tests of a kit's recorded top build without the rooftop pass (`rooftops=False`), because the rooftop structures stand above the recorded roof plane.
- **Review:** `uv run python scripts/51_landmark_review.py --rooftops` writes `output/landmarks/review_rooftops/index.html`. Spots are re-rendered by `output/landmarks/run_rooftop_spots.sh`, and the old renders are kept in `renders_pre_rooftops/`.

## Phase 4: into the regions (Nov. 30)

Stephen chose to wire the 47 models into the map's region configs now and check them at the regions' 0.293 m per pixel, with a few test drawings. Nothing is merged into the map: the landmarks reach the public map in the 0.2 m/px v19 rebuild, which has its own plan.

- **Which regions:** `pixelphilly.landmark_regions` finds every region whose kept frames a model reaches on screen. That covers its prisms, tubes and roof facets, plus the ground it changes: its plan and its bridge decks' photo paint-out. The regions' frame lattices reach past their bboxes, so a bbox test isn't enough.
  - `scripts/49_landmark_index.py` writes the result into the index as `regions`. `region` stays the v18 point owner.
  - Eight landmarks are in more than one region: Girard College, the Penn Museum, Tacony-Palmyra, Girard Point, Platt, University Avenue, the Connecting Railway and Falls (four regions).
  - All regions share one projection origin, so a landmark listed in two regions draws the same in their shared frames.
- **Region configs:** each owning region lists its landmarks in `"landmarks3d"`. `tests/test_landmark_regions.py` checks that the configs and the index agree.
- **Flags the spots never ran with:**
  - **`bridge_shadows`:** fills dark river near motorway bridge spans. It leaves out the landmark bridges' spans and keeps off their painted-out decks (`05_build_scene.shadow_zone`), because the landmark paint-out keeps the photo's shadow on purpose.
  - **Water-level bridge bands and deck masks:** `bridges.lines_for` clips the landmark bridges' painted-out decks (`bridges.landmark_corridor_for`) out of these, as it does the v18 structures. There the photo deck is river now and should be repainted like river. This applies to the spots too.
  - **Tiled builds:** each render tile takes the facets and tubes within its reach. `tests/test_landmark_region_wiring.py` checks that no landmark piece is dropped at a reach edge.
  - **Woods trees:** they skip every building footprint, landmark parts included.
- **Tree tints (accepted Nov. 30):** `render/render.js` tints trees from one fixed random sequence in list order. A landmark that drops even one woods tree changes the tint of every later tree in the same render tile, so frames outside a landmark's list can change. In north_lidar, 10 of 37 control frames changed, up to about 207,000 px, with the same tree positions, identical masks and a mean shift of about 8 color levels. Stephen accepted this. **Fixed Dec. 1, 2026:** each tree's tint is now a hash of its own position rounded to 0.1 m, so dropping or adding a tree changes only that tree's pixels (`tests/test_render_trees.py`). This retints every tree once; it lands with the v19 0.2 m/px rebuild, which redraws every tree anyway. v18 tiles are unchanged.
- **Bridge-shadow fill reaches past the model:** `bridge_shadows` fills river pixels in a zone around each motorway span. Skipping the landmark spans changes that zone's pixels, which can lie outside the frames `54_landmark_frames.py` lists (south_lidar `frame_25_26` near Girard Point: 43,873 px, the photo's shoreline shadows now show). Intended.
- **Results (Nov. 30):** all eight regions rebuilt and pass 09; per-region counts are in the CHANGELOG. Review sheet: `output/landmarks/review_regions/index.html`.
- **Frames:** `scripts/54_landmark_frames.py` lists the frames each region's landmarks change, plus a control ring of their neighbors, in `output/landmarks/phase4/frames.json`. `06_render.py --only` takes a comma list.

## Pilot structures (Nov. 26, 2026)

### City Hall (`mansard_tower`)

- **Heights:** the 548 ft total, 337 ft masonry tower, 37 ft statue, 486 by 470 ft plan and seven stories come from the [ASCE landmark page](https://www.asce.org/about-civil-engineering/history-and-heritage/historic-landmarks/philadelphia-city-hall). Stage heights (clock story 67 ft 8 in, dome 105 ft 7 in), tower base (90 ft square), dome octagon (56 ft), clock centers (361 ft), courtyard (200 ft), story heights and pavilion sizes come from the Turner booklet, *Illustrated Description of Philadelphia's New City Hall* (1901-09), read in the Library of Congress copy's OCR text on [Internet Archive](https://archive.org/details/illustrateddescr00phil). The stage sum closes on the published total within 0.1 m.
- **LiDAR checks:** the tower top measures 166.7 m above ground against 167.0 m published. The pavilion roof peaks measure about 10 m above the booklet's pavilion heights, which probably stop at the roof bases, so the dossier records both and the kit uses the LiDAR for the peaks.
- **Estimates:** the clock-stage width (from the OSM tower part's area) and the dome's top width.
- **Weaker figures:** the 26 ft clock diameter is from Wikipedia; the booklet's digit is garbled in the OCR.
- **Colors:**
  - Marble, granite, mansard, dome, statue and dial colors come from a HABS color photo.
  - The dial is dark teal by day. Lit at night, it was yellow until the LED conversion and is now "creamy white" ([Inquirer, 2018](https://inquirer.com/philly/opinion/commentary/philadelphia-lighting-public-spaces-20180706.html)).
  - Mansard and terrace roofs come from the aerial.
- **Open:** the NPS NHL nomination is a scan nobody has OCR'd yet. It should be checked for the clock diameter and the masonry top.

- **Paint (Nov. 27):**
  - **No measured drawings.** HABS PA-1530 (LoC item pa1054) holds photographs only.
  - **Sourced, from the Turner booklet (https://archive.org/details/illustrateddescr00phil):**
    - story heights: basement 18 ft 3 1/2 in, principal 33 ft 6 in, second 35 ft 7 in;
    - the center pavilions' third story (26 ft 6 in) and attic (15 ft), and the corner pavilions' attic (13 ft 6 in);
    - the 18 by 30 ft entrance arches.
  - **Estimates, scaled from HABS photo 22 (Jack Boucher, 1982, public domain):** bay spacing, window sizes, dormers, the corner windows and the tower openings. The bay counts were counted in the same photo.
  - **Colors:** the window and portal colors are sampled from the HABS color photo already used for the marble.

### One Liberty Place (`tower_stages`)

- **Scope:** One Liberty only; Two Liberty stays as LiDAR.
- **Heights:**
  - 945 ft to the tip ([PhillyVoice](https://phillyvoice.com/30-years-ago-one-liberty-place-reshaped-the-philadelphia-skyline-for-all-time/); CTBUH via Wikipedia agrees).
  - 883 ft to the roof and 784 ft to the top floor ([SkyscraperPage](https://skyscraperpage.com/b133), marked unconfirmed there).
  - A 146 ft crown of four gabled setbacks and a 47 ft mast (Wikipedia, citing a 1987 Inquirer article).
- **Stages:** the stage heights and outlines are OSM's tagged parts: podium 9.65 m, shaft 185 m, gabled setbacks at 220, 228, 240 and 250 m, and the spire base. The LiDAR agrees up to about 255 m; the mast is too thin for it.
- **Colors:** glass and mast colors from a CC BY 3.0 photo by Massimo Catarinella. OSM's `building:colour=#44606D` is recorded too.

- **Paint (Nov. 27):**
  - Floor height: 3.98 m, derived from the 784 ft top floor over 60 floors (SkyscraperPage), an average.
  - Mullion module: 1.6 m, an estimate scaled from the Highsmith LoC aerial and the reference photo.
  - Mullion color: a labeled pick, light silver-gray for the silver aluminum the sources describe (buildingsdb, https://buildingsdb.com/PA/philadelphia/one-liberty-place/). The mullions are too thin in the photo to sample.

### Lincoln Financial Field (`stadium_bowl`)

- **Field:** dimensions and markings from the [2026 NFL Rulebook](https://static.www.nfl.com/image/upload/fl_attachment/league/tqivdkzt9mu6wdgsh1ku.pdf), Rule 1. That gives a football field, which answers the soccer-lines complaint.
- **Stadium facts:**
  - Footprint and front-row distance from the [stadium facts page](https://www.lincolnfinancialfield.com/stadium-facts/).
  - End-zone video boards from the [Eagles](https://www.philadelphiaeagles.com/news/stadium-revitalization-additional-facts-10306468).
  - Sideline canopies and open end zones from [SAH Archipedia](https://sah-archipedia.org/buildings/PA-02-PH200).
- **Measured on the LiDAR** (no height was published):
  - The field-level area is 135.6 by 91.8 m, about 1 m below the street, with its long axis at 171 degrees.
  - The sideline sectors reach 52.4 m (the canopies) and the end-zone sectors about 42 m.
- **Colors:** turf from the aerial; seats, canopy and facade panels from a CC BY 2.0 aerial photo by Ron Reiring.

- **Paint (Nov. 27):**
  - Fascia: sampled from the reference photo.
  - X-brace color: the panel color at 60%, a labeled drawing cue.
  - Panel module (7.5 m) and member width (1 m): estimates from the photo.

### Citizens Bank Park (`stadium_bowl`)

- **Published figures:** fence distances and heights, field depth (23 ft below the street), concourse and roof heights, light towers and scoreboard all come from the Phillies' [Facts, Figures and Fun Features](https://www.mlb.com/phillies/ballpark/information/facts-figures-fun-features).
- **Liberty Bell sign:** 50 ft tall per [Ballparks of Baseball](https://www.ballparksofbaseball.com/ballparks/citizens-bank-park/); Wikipedia says 52 ft.
- **LiDAR:** stand heights by sector. Its field level is about 2.5 m shallower than the published figure, because the ground ring is lower than the street the Phillies measure from.
- **Field:** the diamond stays as the aerial shows it.
- **Colors:**
  - The seats are "Sapphire blue" per the Phillies, sampled from a public-domain photo.
  - Brick, dirt and wall colors come from the same photo.

- **Paint (Nov. 27):**
  - Bay (12 m), window pair (3.2 by 6.1 m, 4.7 m apart) and cap band: estimates scaled from the 12 ft "Philadelphia" letters in the Pattison Avenue photo (https://commons.wikimedia.org/wiki/File:CitizensBankPark_BaltimoreMD.JPG, public domain).
  - Cap and window colors: labeled picks, because the photo has a strong blue cast.
  - Seats: the Phillies' page gives "Sapphire blue"; the dossier's measured seat color is blue.

### Xfinity Mobile Arena (`arena_dome`)

- **Published figures:** no source gives the arena's height or plan. The [2023 renderings release](https://www.xfinitymobilearena.com/news/detail/new-wells-fargo-center-building-renderings) gives the LED boards (just under 35 ft, three of them).
- **Measured on the LiDAR:** the roof is a barrel, 143.7 by 114.4 m with its long axis about 9 degrees east of north. It runs flat at 37.4 m along its length and curves across its width down to about 31 m at the edges.
- **Colors:**
  - Roof from the aerial.
  - Facade colors from a 2019 CC BY 3.0 photo by Jen Smith, which predates the 2024 LED boards and the 2025 purple Xfinity logo.
  - The logo color is an estimate.

- **Roof outline (Nov. 27):** the concave hull of the LiDAR roof cells (`dome_stats` `outline_local`, dims `roof_outline`). The kit smooths it by 10 m. The brow depth (3 m) is an estimate from the reference photo.

### Philadelphia Museum of Art (`colonnade_portico`)

- **Published figures:** none of the sources read gives the plan, heights or column sizes. What they do give:
  - 640 ft breadth ([Billy Penn](https://billypenn.com/2021/05/30/philadelphia-art-museum-gehry-renovations-ghost-station-rocky-steps-energy-efficient/)).
  - 72 steps ([museum press FAQ](https://press.philamuseum.org/faqs)).
  - The north pediment, 12 by 70 ft ([Association for Public Art](https://www.associationforpublicart.org/artwork/north-pediment)).
  - Three-foot blue-glazed roof tiles (*The Mentor*, 1928, [reproduced at quondam.com](https://quondam.com/19/1928.htm)).
- **LiDAR:** gives the roof heights above the terraces.
- **Columns:** eight Corinthian columns are counted in a public-domain photo. Their height (about 20.7 m) and diameter are estimates, scaled from that photo against the LiDAR roof peak.
- **Footprint question:** the L&I outline spans 172.6 m, short of the 640 ft (195 m) corridor. It should be checked for missing wing ends.
- **Open:** the museum archive's 1923 scale drawing of the main-entrance column would replace the estimates.

### Boathouse Row (`gabled_row`)

- **Houses:** 12 buildings covering houses #2-#15. Each has its club, date, architect, style, materials, story count and roof form from the [NHL nomination](https://npgallery.nps.gov/GetAsset/9506b040-fe2b-4eb2-b28b-292c298648e7) (NPS, 1985), with stone types from [HABS PA-1650](https://tile.loc.gov/storage-services/master/pnp/habshaer/pa/pa1100/pa1118/data/pa1118data.pdf).
- **Measured:** body and ridge heights from the LiDAR and roof colors from the aerial. The LiDAR agrees that #9 (Malta) is the tallest, as the nomination says.
- **Outlines:** OSM where it splits the houses, L&I for #2-3 and #7-8.
- **Missing house:** #1 (Plaisted Hall) has no outline near the Row in either dataset and is left out for now.
- **Colors:** wall and trim colors from a CC BY 2.5 photo by Jeffrey M. Vinocur.
- **Outline lights:** their color is an estimate.

### Tacony-Palmyra Bridge (`arch_bascule`, new kit)

- **Kit:** changed from `bridge_tbd` in `selection.json`.
- **Published figures:** total length 3,659 ft, 38 ft width, and 61 ft and 54 ft clearances from the [Burlington County Bridge Commission](https://www.bcbridges.org/tacony-palmyra-bridge/). Eight spans, a 240 ft clear channel and a double-leaf Scherzer rolling lift on stone piers from [NJDOT's historic bridge data](https://www.nj.gov/transportation/works/environment/pdf/Historic_BR_Burlington.pdf), p. 78.
- **Conflicting span lengths:** these come only from secondary sources, which disagree.
  - Arch: 558 ft (Wikipedia, uncited) or 523 ft (PhillyRoads). OSM's arch way is 167.9 m (551 ft), with LiDAR rib returns along all of it.
  - Bascule: 247.5 ft or 260 ft.
- **Measured on the LiDAR** (lower_northeast grid; the east_riverfront grid stops short of the bridge):
  - The arch crown is at 58.74 m NAVD88 and the deck at 22.75 m, a 36.0 m rise.
  - The bascule was closed during the flight.
- **Photos and colors:** the shape reference is a 1930 black-and-white photo by Philip B. Wallace (public domain). Every color photo of the bridge on Commons is CC BY-SA, so Stephen allowed one as a color reference only (Mr. Matté, Aug. 2022, CC BY-SA 4.0): the pale green steel and the stone piers are read from it, and the image itself is not shown, redistributed or given to the drawing model.
- **Open:**
  - The bascule's position along the bridge.
  - A HAER record, if there is one (the automated LoC search was blocked).

### Batch 5 bridges (`bridge_spans`, new kit)

The seven batch 5 bridges share one kit, `kit_bridge_spans` in `src/pixelphilly/landmarks3d.py`. A dossier describes a bridge span by span along a deck centerline, so no bridge needs code of its own.

- **Path and deck:** `path` is the deck centerline as lon/lat points; it may curve (Girard Point). `s` is meters along it. The deck is cut into `step_m` boxes topped with the aerial's road surface. `deck.knots` gives the deck top in NAVD88 along `s`; `deck.levels` adds a lower deck (Girard Point).
- **Height datum:** `datum_navd88_m` is the scene's zero over water: mean high water (0.972 m, NOAA 8545240) on the tidal rivers, and the pool's LiDAR surface above Fairmount Dam (Strawberry Mansion, Falls, Connecting Railway). On land the scene's zero is the local ground, so `ground_knots` gives the ground along `s`, and the kit uses the higher of it and the datum. Without it, a deck floats a bank's height above the flat scene ground.
- **Spans:** `truss` (top and bottom chord heights relative to the deck, panels, `warren`, `warren_v` or `pratt`, lateral struts), `deck_arch` (parabolic ribs under the deck with spandrel posts) and `solid_arch` (masonry slices from each arch's intrados, or the ground between arches, up to the deck).
- **Piers and boxes:** pier groups run from the ground to the deck's underside; `boxes` are towers, abutments and houses with NAVD88 tops.
- **Deck top:** with `deck.top_color`, a flat road with `lanes` (v18's line sizes and colors, `dossier_lib.road_colors` and `road_lanes`), `scripts/05_build_scene.py` paints the aerial's photo of the deck out of the ground below (`landmarks3d.bridge_deck_plan`). The raised deck projects elsewhere on screen than its flat photo, which otherwise draws as a road on the water. A deck without `top_color` keeps the aerial on top, because it samples that same photo. The paint-out grows with deck height, to the larger of 5 m and 0.25 × the deck's height, because the aerial isn't a true orthophoto and a high deck leans off its place in the photo. All seven bridges use flat tops. The Connecting Railway's is ballast gray with `tracks` {`count`, `spacing_m`, `gauge_m`, `rail_width_m`, `rail_height_m`, `tie_width_m`, `tie_height_m`, `color`, `tie_color`, and optionally `tie_along_m` and `tie_spacing_m`}: per track two rails over a tie band, or over crosswise ties. In the Nov. 29 drawing these lines came out as a highway's lane lines, because lines running along a gray deck read as road paint; crosswise ties (`tie_along_m`, `tie_spacing_m`) on a tan ballast measured from the aerial's own track bed fixed it: the track reads as a ladder. `tracks.lines` draws each track along its own lon/lat centerline (OSM, carried to the deck's end along the City's surface-track lines) instead of `count` x `spacing_m`, so the rails meet the tracks past the deck's ends. `deck.parapet` {`width_m`, `height_m`, `color`} adds a low wall along each edge.
- **Approaches to grade:** `kit_params.approaches` adds decks that carry a bridge's raised approach roads down to grade, each with its own path, knots, ground, width, lanes, smooth top and piers. `scripts/50_landmark_measure.py --approaches` walks the City street centerlines out from the deck's ends and profiles them on the LiDAR; `dossier_lib.approach_decks` turns the walks into decks (widths and lanes by centerline class, estimates). A deck stopping in midair met nothing, because past it the photo shows the raised road where the camera saw it. Betsy Ross, Girard Point and Platt use them.
- **Approach measurement details (Phase 4, Nov. 30):**
  - **Cap:** each walk stops at grade, at the LiDAR's end or at a 6 km cap (`APPROACH_MAX_M`; 2 km left Girard Point's I-95 raised). The street segments loaded reach the cap plus 1.5 km from the index point.
  - **Embankments:** where a viaduct lands on fill, the road stays level but the classified ground is the top of the fill, so "within 1 m of the ground" fired at the abutment, 10–19 m up. Each bin also records the terrain beside the road (`side_ground_m`): per side, the 25th percentile of the ground 16–60 m out, taking the higher side, so a hillside road isn't mistaken for one on fill. A bin whose side terrain is more than 1 m below its ground is on fill and records that terrain as `ground_ref_m`. The walk goes on until the road comes down to it, and the dossier uses it as the ground.
  - **Overhead decks:** a road can't climb or fall 3 m in 10 m, so a jump like that means the LiDAR read a deck overhead. `approach_decks` skips those bins, whether they come at the start of a walk (a drop with no rise before it) or later (a rise, to the next drop or the walk's end). A walk whose last bins read a deck overhead ends at the height of the approaches it splits into: Platt's Penrose Avenue passes under I-95 just before it splits.
  - **Ground steps:** the classified ground under a road steps 2–4 m within 10 m at the edges of fill and beside parallel ramps, and the scene's ground is flat, so the deck stepped with it. `dossier_lib.ease_ground` lowers the ground knots, an estimate, where the deck's height over them would change faster than 10% (`APPROACH_MAX_GRADE`). Where a deck's measured ends need a steeper ramp, as on Betsy Ross's ramp RS, the limit becomes the grade they need.
- **Paint-out at grade:** deck boxes lower than `BRIDGE_PAINT_MIN_H_M` (3 m) over their ground sit on their own photo and aren't painted out.
- **Shadow kept in the paint-out margin:** the real bridge's shadow in the photo starts at the deck's edge, and filling the margin with lit river left a pale strip between the deck and its shadow (the Connecting Railway, Nov. 29). So inside the margin, but outside the deck's own plan (`landmarks3d.bridge_deck_core`), `bridges.photo_shadow` keeps photo pixels darker than `SHADOW_RATIO` (0.62) × the surrounding water or land. Only broad dark areas count (an opening of `PHOTO_SHADOW_OPEN_PX`, 3 px), and only those joined to the shadow beyond the hole, so a leaning photo deck's thin dark truss members still go (Girard Point). Gaps in the kept shadow, such as lit pier tops, fill from it and come out dark; the ground under the deck's own plan fills from lit surroundings, as before. The v18 suspension bridges' paint-out is unchanged.
- **Steps on land:** heights on land count from the local ground, so a level deck over a sloping bank steps from box to box. `deck.smooth_top` removes them: the top becomes one continuous surface of triangles, straight between the box edges, with the boxes under it and the thin parts (track beds, ties, rails, parapet) lying on it as triangles split at the box edges. `tracks.bed_width_m`, `bed_height_m` and `bed_color` add a ballast bed under each track. `tracks.bed_lines` are beds with no rails or ties; `tracks.extra_lines` are stylized tracks (an estimate) drawn like the real ones. Any long strip without rails draws as a road lane with cars, so the Connecting Railway's empty fifth-track strip carries a stylized track. `deck.catenary` adds overhead portals (a column at each deck edge, cross beams over the tracks) at measured positions (`s_m`) or every `spacing_m`; the Connecting Railway's come from the LiDAR's peaks over the deck. Without them the rail deck drew as a highway with cars.
- **Thin members:** Platt's truss vanished over its dark deck at 1.2 m chords in a pale color. It survives at 1.8 m chords and 1.1 m webs in a saturated blue.
- **Measurement:** `scripts/50_landmark_measure.py` finds each bridge's OSM ways by name (`BRIDGE_NAMES`). Each profile also has a `path` profile that follows the way's own nodes: the straight chord between a curved way's ends cuts across the river. Each path bin records the median classified ground (`ground_m`). The Falls and Connecting Railway bridges are measured on upper_north_lidar and north_lidar (`LIDAR_AREA`), because their index regions' grids miss them.
- **Dossier helper:** `dossier_lib.path_ground_knots` builds `ground_knots` from path bins. River bins take the datum, so a bank's ground isn't carried across the water. `ends` pins the ground to the deck where a bridge meets its roads at grade.
- **Research:** notes `research_batch5_*.md` in the session notes. The sources are HAER PA-92 (Strawberry Mansion), PA-35 (Falls), PA-503 (University Avenue) and PA-37 (Connecting Railway); DRPA, PennDOT and NOAA Coast Pilot figures for Betsy Ross, Girard Point and Platt; and the 2022 LiDAR for every height.

## Credits

- OpenStreetMap data © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright).
- LiDAR: City of Philadelphia 2022 classified LiDAR via [PASDA](https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=7154).
- Aerial: City of Philadelphia 2024 3-inch imagery.
- Footprints: City of Philadelphia L&I building footprints (OpenDataPhilly).
- Reference photos are credited in each dossier's `credits`: HABS (public domain), Massimo Catarinella (CC BY 3.0), Ron Reiring (CC BY 2.0), Phillyfan0419 (public domain), Jen Smith (CC BY 3.0), Rgordon6 (public domain), Jeffrey M. Vinocur (CC BY 2.5), Philip B. Wallace (public domain) and, as a color reference only under a one-time exception, Mr. Matté (CC BY-SA 4.0).
