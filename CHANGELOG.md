# Changelog

## 2026-12-05: City service vehicles (trash trucks, sweepers, plow replay)

Stephen chose option B from the research (`docs/city_service_vehicles.md`) for all three services, with his changes:
- plows only while the City's PlowPHL map is active;
- invented trash routes are fine if trucks are in the right areas on the right day;
- sweepers per the report.

He said the City had already OK'd use of the data. Built locally; not yet uploaded or deployed.

- **Data (`scripts/04t_fetch_city_service.py`, new):**
  - City street centerlines (41,252 segments), PickupPHL collection-day polygons (45 once-a-week and 20 twice-a-week, plus the program outline) and SweepPHL broom routes (8,209 blocks), citywide, into `data/raw/` and `MANIFEST.json`.
  - It sends a generic User-Agent with the project URL and no contact address, overriding the shared session's for these requests.
- **Build (`scripts/57_build_city_service.py`, new):** `output/philly/city/v19/20261205/`, 3.2 MB in all:
  - 423 street chunks of 4,096 map px, each segment with its graph nodes, one-way code, class, collection days and sweep days and window;
  - `seg_chunks.json` (100 KB gzipped) to find a plow-log segment;
  - `meta.json` with the calendar.
  - Counts: 40,639 driven segments, 39,619 with a collection day and 8,041 swept. 168 broom blocks have no matching centerline segment.
- **Calendar (`config/city_service/calendar.json`, new, hand-kept):**
  - The City's 13 holidays for 2026, read from the Internet Archive's copy of the feed behind phila.gov's holidays page (the live feed refuses anonymous requests) and checked against City Council's list.
  - The holiday-week rules, with sources; the Thanksgiving 2026 override from Sanitation's press release; the 2026 sweeping season; and the assumed 7 a.m. to 3 p.m. trash hours, labeled an assumption.
  - 2027 holidays aren't published yet. Past Dec. 31, 2026, trash trucks switch off until they're added.
- **Viewer:**
  - **`viewer/city_core.js` (new, pure):**
    - holiday-shifted collection days (`trashPlan`);
    - sweep days;
    - seeded walks over each chunk's street graph, so every viewer sees the same invented trucks;
    - the plow replay (`plowTracks`, `plowAt`): per truck, in log order, 45 minutes behind, shortest paths up to 2 km between segments that don't touch, and gaps otherwise.
  - **`viewer/city.js` (new):** loads chunks on screen, polls `plows.json` every 60 seconds, and has its own status line and tooltips.
  - **`viewer/transit.js`:** `addSource` lets other layers draw through its canvas and building and tree masks, with per-item sheet and alpha, and tooltips from `v.describe`. It is now imported as `?v=19b`.
  - **`viewer/viewer.js`:** `?city=off`, and test-only `?city_date=` and `?plows=fixture`. **`viewer/index.html`:** `#city-status`.
- **Sprites and plow feed:** built in parallel sessions.
  - `scripts/37_vehicle_sprites.py --set city`: trash, broom and plow sheets, with sources in its docstring.
  - The Worker's and `38_live_feed.py`'s `live/plows.json` and `live/swept.json`. See README "Live plow feed."
- **About page and README:** new "City service vehicles" sections and data sources.
- **Tests:**
  - `tests/test_city_service.py` (20 at first, new): the build's joins (polygon days, sweep days and the City's "1PM - 3PMl" typo, expressways excluded, segments outside every polygon); holiday shifts (normal, Monday, Friday, Thanksgiving override, two-holiday week, uncovered year); deterministic trucks only on the day; sweepers only in window and season; and the plow replay (order, corner waits, paths, gaps, grouping, tooltips).
  - Fixtures: `tests/fixtures/city/`, the City's real layer 9 records saved Dec. 5, with a replay file whose active storm is labeled synthetic.
- **Checked in headless Chromium**, serving files from disk. The preview launcher couldn't start the dev server from this session.
  - Trash trucks on a Tuesday and a Wednesday in North Philadelphia.
  - Sweepers on April 14, 2026, at 9:45 a.m.
  - A plow replaying the Nov. 18 log in the Northeast, hidden behind buildings and trees like SEPTA vehicles.
- **Fix during the check:** a plow's tooltip reached back past an hourlong gap in its log to an older block. It now names the block the truck is on, or says it's between logged blocks.
- **Trash-truck fixes after review** (reported by a sibling session, at Stephen's request):
  - **Bunching.** In chunk 19_22, on Tuesday, Dec. 8, at 10 a.m., four trucks sat within about 5 m of each other among dead ends. In 15_4, three trucks finished every block by about 8 a.m., then circled the same streets together. Changes in `city_core.js`:
    - `planFleet`: a chunk's trucks are planned together. They start spread out (each start as far as possible from the others) and claim the blocks they work, so no two trucks work the same block.
    - At a corner with no unworked block, a truck drives the shortest way (up to 2.5 km) to the nearest corner that has one.
    - A truck stuck at the chunk edge, where a one-way street leaves the chunk, drops out of view for 10 minutes and returns at the free block farthest from the other trucks. This was found while checking the fix: two of 19_22's trucks had stopped after one block.
    - When every block is taken, a truck's day ends.
    - Trucks work in stop-and-go steps of about 15 m, at the pace the fleet implies: their share of the chunk's street length over the day.
    - Sweepers stagger their starts across the two-hour window.
  - **Truck count.** Derived from the fleet instead of tuned by eye (`TRASH.mPerTruck`, derivation in the comment):
    - Fleet: 315 compactor trucks. The source is WHYY, July 7, 2021; the request cited 2019, but the article is from 2021. The same article says only about 230 or 240 run at a time.
    - Street length with pickup averages 1,027.4 km a weekday on the v19 build (Monday 1,144.2, Tuesday 998.1, Wednesday 809.1, Thursday 1,030.2, Friday 1,155.6).
    - 1,027.4 km / 315 is about 3,262 m of street per truck, up to six per chunk. That's slightly *more* trucks than the earlier hand-tuned 4,000 m. Using the 230–240 running trucks would mean about 4,370 m per truck, close to the old figure.
    - The count is still invented and labeled that way: an upper bound, not a count of the City's trucks.
  - **Result:** across every chunk at 8 a.m., 10 a.m., noon and 2 p.m. on Dec. 8, 3 of 1,461 truck pairs are within 30 m of each other, none within 10 m. In 19_22, all five trucks now work until about 3 p.m.
  - **Tests:** `tests/test_city_service.py` is now 22. A parametrized test covers 19_22 and 15_4: trucks more than 30 m apart at 8 a.m., 10 a.m. and noon; collection continues after noon; every truck works more than five blocks. The sweeper test now checks that sweepers are never out of their window and are in it at some point.

## 2026-12-04: v19 features promo

Stephen asked for a 10–15 second social preview of v19's new features, horizontal and vertical.

- **Output (not tracked):** `output/flyover/v19_features.mp4` (1920 x 1080, 39.5 MB) and `v19_features_vertical.mp4` (1080 x 1920, 42.7 MB), each 14.1 s at 30 fps, H.264 yuv420p with faststart.
- **Storyboard** (`config/flyover/v19_features.json` and `_vertical.json`):
  1. City Hall, still, 3.5 s: 1 s of v18, then a 1.6 s left-to-right wipe to v19 with a divider and "Now" and "Before" tags, then a hold. Caption: "Pixel Philly, redrawn with twice the detail." "Twice" slightly understates the measured 2.15 times the pixels per area. The shot also shows v18's AI-drawn tower next to v19's modeled one.
  2. Five landmarks, 1.4 s each (a 0.3 s crossfade, then a slow pan at a whole-number scale): the Philadelphia Museum of Art, 30th Street Station, Eastern State Penitentiary, the Benjamin Franklin Bridge and Lincoln Financial Field. Caption: "47 landmarks, modeled in 3D," with each name on a second line. The wording follows the about page, without "by hand."
  3. A cut to Center City and a pull-back to the whole city, 3.6 s. Caption: "Explore it free."
  - The site address is on screen throughout; there is no credit line, as in the promos since Nov. 13.
- **Framing:** picked by eye from contact sheets of v19 crops at 1:1. Landmark points come from `config/landmarks/index.json`. The vertical cut puts each landmark below the text in the Reels/TikTok safe box, and shows Eastern State and the Linc at scale 2 so they fit the narrow frame.
- **`scripts/29_flyover.py`:**
  - New `compare` shot (`"compare": "v18"`, optional `"before"` seconds). The camera stays in the config's version. `convert_view` gives the other version's view of the same ground, using the same rule as the viewer's `convertPx`. `compare_image` composites the two at the wipe line, and the other version's pyramid is opened only when a compare shot uses it.
  - New `subcaption`, a smaller second line under the caption. A shot that sets a new caption without one clears it.
- **Tests (`tests/test_flyover.py`, 7 new):**
  - the wipe runs 0 to 1 on a still view, with the "before" stretch;
  - compare frames appear only in compare shots;
  - subcaptions carry over and clear with a new caption;
  - their layout, with and without the safe box;
  - `convert_view` lands City Hall and Germantown within 2 px of v18's own projection;
  - the composite puts the new version left of the line.
  Full suite passes (`tests/test_inertia.py` deselected).

## 2026-12-04: v19 prints and site images built; GPU rate shared; flyover scale fix

Stephen asked to clear the open items from the v19 release (live wallpapers are separate), then approved uploading the v19 prints and using the v19 site images.

- **v19 neighborhood prints (`scripts/41_neighborhood_prints.py --version v19`):** all 159 built into `output/philly/prints/v19/` in about 35 minutes, peak memory 6.6 GB, with no "may be cut off" warnings.
  - **The mask's px constants now scale with the map.** `UP_PX` (1,500), `TREE_REACH_PX` (36) and `TREE_VOTE_PX` (6) in `src/pixelphilly/neighborhoods.py` were tuned on v18 and stand for ground sizes: room above for the tallest tower, how far a crown sits above its trunk, a crown-sized vote. The new `print_constants(mpp)` scales them through `scaled_px`, the rule every other ground-size constant in the v19 rebuild follows, so v18 keeps exactly its values and v19 gets 2,198, 53 and 9 px. `neighborhood_mask` takes `reach` and `vote`; the script sets them per version (`set_scale`), and `--dry-run` prints them.
  - **Checks:** Chestnut Hill, Rittenhouse and Fishtown were built first. Chestnut Hill has the same outline as v18's, 1.465 times the pixels; along its wooded edge whole crowns are kept, with no stripes or gaps. A random sheet of 24 others showed nothing wrong.
  - **Sizes:** 3.42 GB in all (v18's: 2.06 GB). At 300 dots per inch, 142 of the 159 prints are at least 18 inches on their long side (v18: 90); the smallest, Woodland Terrace, is about 8 inches (v18: 5.5).
  - **Prints page:** `viewer/neighborhoods.js` and `neighborhoods.html` point at `prints/v19/`, with the print-size sentence updated. v18's prints stay in the bucket for links made before.
  - **Upload (Stephen's go):** `output/v19_prints_upload.sh`, 7:14–7:15 a.m.: the prints, `rclone check` (796 matching files, 0 differences), then the viewer last (19 files, 0 differences), including the v19 site images. All 318 live thumbnails and previews return 200, and the live `neighborhoods.js` points at `prints/v19/`. The bucket is now 18.18 GiB (19.5 GB, 272,273 objects), about $0.15 a month (estimate, at $0.015 per GB-month past 10 GB).
- **Flyover camera scale bug (`scripts/29_flyover.py` `Pyramid`):** `Pyramid` took its camera from `config/west_north.json`, which moved to 0.2 m/px on Dec. 1, so on v18 it aimed lon/lat points 1.465 times too far from the projection origin. That would have broken v18 flyovers and site images. `Pyramid` now pins the camera to the map's own scale (`versions.map_mpp`). A new test checks `to_px` against each map's own lon/lat fit at three points (v18 failed before the fix; both pass now).
- **Site images for v19 (`scripts/34_site_images.py`):** the crops' pixel offsets and scales were v18 map px; `crops(mpp, version)` scales them to the same ground. v19's City Hall is the hand-modeled landmark, and v18's spire offset, scaled, cut off its finial, so v19 has its own tower offset, (-115, -69), picked by eye from a contact sheet. New `--out` writes elsewhere than `viewer/`; v19's were reviewed from `output/review/site_images/v19/`, approved by Stephen and copied into `viewer/`. Regenerated v18 images are byte-identical to the ones in `viewer/`.
- **Shared GPU prices (`src/pixelphilly/gpu_prices.py`):** five older scripts (`12`, `20`, `23`, `25_clean_v2` and `region_runner`) still priced the H100 at the Oct. 20 rate of $3.95 an hour. They and `15_joint_sample.py` now read one table ($0.001192 a second for the H100, $0.001386 for the H200, Dec. 3). Costs already in logs keep the rate they were logged at. `region_runner`'s per-frame budget figures (`USD_PER_FRAME`, measured Oct. 27 at $3.95 an hour) are unchanged.
- **Preview launcher:** `.claude/launch.json` is fine. The preview server fails because macOS blocks the Claude app's server process from reading `~/Documents` ("Operation not permitted"). That's a macOS privacy permission for Stephen to grant, not a config change.
- **Tests:** new or extended in `test_neighborhoods.py` (4), `test_gpu_choice.py` (6), `test_flyover.py` (2), `test_site_images.py` (3, new); `test_region_runner.py` now expects the shared rate. Full suite: all pass (`tests/test_inertia.py` deselected, as before).

## 2026-12-03: v19 drawn, frozen and published (Gates B, C and D)

- **Gate B, the main drawing (go from Stephen):** the 11 regions after the northwest pilot were drawn as run `qwen_joint_light8_fac_v19`, one at a time, each with `--known-area` listing the regions already drawn. Northwest comes first in that list, and in the tile build, because it was drawn first; listing it last made Roxborough's plan look up northwest's frames in Germantown's folder ("111 drawn known frames missing"). South Philly was drawn without a known area, as in v18, because none of its frames sit on northwest's. Each region was collected, repainted (`10_repaint_water.py --invented-water fix`) and scored by the scratch QA script before the next one started (`output/v19_after_draw.sh`).
- **GPU choice (`15_joint_sample.py --gpu`):** the drawing job's full-canvas tensors scale with a region's bounding box, not its frame count. Lower Northeast's repair pass ran out of memory on the 80 GB H100 ("Tried to allocate 2.25 GiB") after about 2.9 hours; nothing was collected. Stephen chose the H200 (141 GB) for the two Northeast regions. `--gpu H200` swaps the GPU for that one job through `modal.Cls.with_options`; the model, prompt, seed and settings are unchanged, and the default stays H100. `call.json` records the GPU, and collect prices each run at its own GPU's rate. Peak memory: Lower Northeast 89.3 GB, Upper Northeast 111.7 GB. New `tests/test_gpu_choice.py` (5).
- **Rate correction:** `15_joint_sample.py` priced the H100 at $3.95 an hour, the rate from Oct. 20. [Modal's pricing page](https://modal.com/pricing) (read Dec. 3) lists $0.001192 a second for the H100 (about $4.29 an hour) and $0.001386 for the H200. The script now uses those. Five older scripts still carry $3.95 (`12`, `20`, `23`, `25_clean_v2`, `src/pixelphilly/region_runner.py`); none is part of the v19 drawing.
- **GPU spend for v19 (estimates, from `output/gpu_runs.jsonl` at the current rates):** $119.42 over 26.8 GPU-hours, including the northwest pilot ($5.89) and the failed Lower Northeast H100 run ($12.52). The Gate B quote was about $93 for the main drawing; the difference is the price change, the failed run and the H200's higher rate. No fix pass was run, so none of the $30–50 reserve was spent.
- **Results per region (v19 against the same region's v18 drawing):**

  | Region | Frames drawn | Seam ratio v19 / v18 | Invented-water spots repaired v19 / v18 | Cost (estimate) |
  |---|---|---|---|---|
  | south_lidar | 1,391 | 1.052 / 1.155 | 67 / 28 | $16.11 |
  | north_lidar | 423 | 1.014 / 1.065 | 12 / 10 | $5.54 |
  | upper_north_lidar | 419 | 1.029 / 1.109 | 20 / 6 | $6.00 |
  | west_lidar | 277 | 1.045 / 1.097 | 8 / 11 | $3.97 |
  | west_north | 234 | 1.000 / 1.254 | 16 / 8 | $5.41 |
  | southwest | 546 | 1.023 / 1.211 | 35 / 12 | $10.18 |
  | germantown | 305 | 1.028 / 1.153 | 15 / 27 | $7.63 |
  | east_riverfront | 408 | 1.044 / 1.160 | 14 / 13 | $5.76 |
  | roxborough | 212 | 1.032 / 1.093 | 12 / 22 | $8.02 |
  | lower_northeast | 996 | 1.013 / 1.104 | 55 / 23 | $13.94 (H200) |
  | upper_northeast | 1,154 | 1.013 / 0.999 | 190 / 123 | $18.45 (H200) |

  Seams are as good as or better than v18's everywhere except Upper Northeast (slightly worse). Invented-water counts are higher, as expected with about 2.1 times the frames; every spot was repaired automatically. Invented color stayed at 0.02–0.12% of pixels per region.
- **Review before fix passes, and why none was run:**
  - 221 frames in four regions shifted more than 1 px by the registration measure. 220 are open water, where rippled river makes the measure fail (it did in v18 too; the largest "shifts," about 500 px, are all over water). The one land frame, southwest frame_26_26, is 2 px and lines up with its render.
  - southwest frame_44_21: the dark channel repainted as water is a mapped creek; the render shows a green channel there.
  - lower_northeast frame_40_29: the drawing put a brick building on the Delaware next to the Tacony-Palmyra Bridge. The water repaint already replaced it with water; the bridge, piers and shadow are intact.
  - Landmarks checked against their renders: Comcast Center, Liberty Place, 30th Street Station, Eastern State, Baptist Temple, Barbelin Hall, the Strawberry Mansion, Falls, Platt, Girard Point and Tacony-Palmyra bridges.
- **Tiles:** `16_build_tiles.py --version v19 --with-photo`, northwest first. 6,854 cells; 120,832 x 131,072 px; 80,590 illustration tiles (9.1 GB) and 80,590 photo tiles (1.5 GB); 25.6 minutes. Region joins (`25_join_seams.py`, `output/philly/join_seams_v19.json`): 519 joins, median ratio 2.55 (v18: 2.45), top tenth 3.89 (v18: 3.92), worst 8.50 (v18: 10.32). The worst two (East Riverfront to Lower Northeast; South Philly to Southwest at the refinery) are texture changes along a straight line, like v18's.
- **Gate C:** Stephen accepted v19 in the local viewer (Dec. 3). Frozen: `output/philly/FROZEN_v19.json`, 161,185 files, 10.65 GB, `--verify` OK.
- **Overlays take a version:** new `src/pixelphilly/versions.py` (each version's paths and scale; v18's scale is fixed at 0.293, later versions' scale comes from the region configs and is checked against the map's own lon/lat fit). `36_build_occlusion.py`, `40_build_tree_mask.py`, `35_build_transit.py`, `37_vehicle_sprites.py` and `41_neighborhood_prints.py` take `--version` (default v18); v18's paths, constants and outputs are unchanged (the v18 sprite sheet regenerates byte for byte).
  - Occlusion reads `output/<region>_v18/masks*` for v18 and `output/<region>/masks` for v19, and refuses a folder whose frames don't match the version's lattice. Built for v19: 79,296 tiles, 76 MB (`output/philly/overlays/v19/`).
  - Tree mask: ground-size constants scale with the map (growth 3→4 px, crown area 8–6,000→17–12,877 px, trunk 4→6 px, window pad 64→94 px, outline evidence 15→22, minimum 12→26 px); outline kernels and the 0.6 outline density stay, because the model draws outlines at about the same pixel width at both scales (measured: 2.55 px in v18, 2.89 in v19). Built for v19: 23,946 tiles with canopy, 70 MB. Known false hit: part of the cooler-green lawn along Kelly Drive is taken as canopy; it stops at the road edge, so vehicles are at most clipped at a lawn's edge.
  - Transit routes for v19: `output/philly/transit/v19/v202611010/` (158 routes); sprites at 0.2 m/px: `output/philly/transit/v19/sprites.*`.
  - Prints: paths and credit line take the version; `SceneBuildings` pins the scale and reads v18's archived scene index for v18. v19 prints are not built yet: two constants in `neighborhoods.py` (`TREE_REACH_PX = 36`, `TREE_VOTE_PX = 6`) are in px and await a decision; at 0.2 the full prints are 1.47 times as wide and tall (about 3.6–4 GB in all, estimate).
- **Viewer:**
  - `viewer.js`: v19 is the default; live transit runs on v18 and v19; the opening view is scaled so every version opens on the same ground.
  - Links: `#x/y/z` links are map px, so a v18 link opened on v19 would land elsewhere. New links carry their version (`#v=v19&x=…`); a link with no version is read as v18 and converted (`projection.js` `convertPx`: shift to the shared projection origin, rescale by the meters-per-pixel ratio, shift into the other lattice). Checked within 1 px at City Hall, Germantown and the Navy Yard (`tests/test_viewer.py`).
  - `transit_core.js`: the map-px thresholds (snap, rail snap, other-line cost, backtrack, glide, hop, extend-join and the wrong-way cost) stand for ground distances, so `setMapScale` rescales them from the sprite sheet's meters per pixel (1.465 times at v19). `transit.js` loads each version's routes, sprites and overlays and scales its zoom thresholds and edge margin the same way. Headless check: at the default view, v18 and v19 draw the same 15 vehicles over the same ground; no console errors, no missing files.
  - `about.html`: version line, frame count (about 6,900), a line on the 47 landmarks, and, at Stephen's request, a credit line for the Creative Commons reference photos used for the landmarks (13 CC BY photographers, and Mr. Matté's CC BY-SA photo for the Tacony-Palmyra Bridge's colors only).
  - Tests: 1,290 passed, 92 skipped (the inertia test deselected).
- **Gate D, R2 price (Cloudflare's [R2 pricing page](https://developers.cloudflare.com/r2/pricing/), dated Oct. 30):** $0.015 per GB-month past the free 10 GB, rounded up to the next GB; egress free. The bucket held 6.34 GiB (87,476 objects); v19 adds about 10.8 GiB, for about 17.2 GiB (18.4 GB), or about $0.14 a month (estimate). Stephen gave the go to upload and make v19 the default.
- **Upload (Dec. 3, 9:02–9:47 p.m., `output/v19_upload.sh`, log `output/philly/v19_upload.log`):** v19 tiles, overlays (occlusion tiles immutable; `trees.json` cached a day, as v18's), transit (cached an hour), then `map.dzi` and `map.json`, then `rclone check` (tiles 80,593, overlays 103,246, transit 162 files: 0 differences each), then the viewer (0 differences). The photo layer isn't uploaded. Bucket after: 271,477 objects, 14.99 GiB (16.1 GB), so about $0.11 a month (estimate; 7 billed GB past the free 10). The estimate above counted the photo layer, which stays local.
- **Cached viewer files:** the zone lets browsers keep viewer files for 4 hours, so a returning visitor could pair a new module with an old cached one that lacks its new exports. `viewer.js` and `transit.js` import the changed modules as `projection.js?v=19`, `transit.js?v=19` and `transit_core.js?v=19`, which always fetch the new copies. Bump the query when a module's exports change.
- **Live check (headless Chromium against https://pixelphilly.sstirling.com, 9:49 p.m.):** the default opens v19 and draws live vehicles; `?v=v18` opens v18 with vehicles; an old v18 link (`#x=54201&y=60844&z=1`, City Hall) opens on City Hall in v19 (`#v=v19&x=78483&y=89858`). No console errors or failed requests.

## 2026-12-01: v19 rebuild, setup at 0.2 m/px and the northwest pilot (Gate A)

- **Plan (approved by Stephen, Dec. 1):** v19 is v18's look at 0.2 m/px plus the 47 landmarks and their rooftop detail. The era flags stay off. v18 and v19 both stay hosted. The work runs through four gates: A, the northwest pilot; B, the main drawing; C, local acceptance; D, the upload.
- **Pixel constants that mean ground size now scale with the camera:** new `projection.scaled_px(v18_px, mpp, power)` and `V18_MPP = 0.293`. At 0.293 it returns the v18 value exactly.
  - Uses: `qa.alignment_failed` (the 5,000 px building limit, area-scaled), `region_runner.evaluate_gates`, `09_check_alignment.py`, and `10_repaint_water.py`'s water margin, pool radius, courtyard reach and minimum area (passed into `invented_water.courtyard_lawn`).
  - Left for the overlay step: `neighborhoods.py`, `40_build_tree_mask.py` and `palette.remove_specks`. Left alone because they don't depend on scale in a way that matters: transit `SIMPLIFY_PX`, bridges `RING_PX` and trainset `SPECK_MEDIAN_PX`.
  - New `tests/test_scale_px.py` (4).
- **GPU job limit:** `AreaSampler` in `gpu/modal_app.py` now times out at 8 hours, up from 4. At about 10 s a frame, south_lidar's 1,391-frame lattice alone needs about 3.9 hours.
- **v18 working folders kept:** for all 12 regions, `output/<region>/` moved to `output/<region>_v18/`, and `data/processed/<region>`, `<region>_qa.json` and `<region>_tiles.json` moved to `_v18` names. The LiDAR grids and the fetch caches stay where they are and are reused. `output/philly/tiles/v18/` and `FROZEN_v18.json` are untouched.
- **Configs:** the 12 region configs are set to `"meters_per_pixel": 0.2`. Nothing else changed.
- **Landmark wiring recomputed at the 0.2 lattices** (`49_landmark_index.py`): Tacony-Palmyra now belongs to lower_northeast only, and Falls Bridge to upper_north_lidar and roxborough. The `landmarks3d` lists drop falls_bridge from north_lidar and west_north, and tacony_palmyra_bridge from east_riverfront.
- **Tests pinned to v18's scale:** `test_landmark_regions` (the Tacony assertion is now scale-dependent), `test_city_clip`, `test_roofs` and `test_occlusion` (which now reads the `_v18` folders). 1,242 passed.
- **Size at 0.2 (lattice counts):** 8,711 frames across the 12 region lattices, and 6,854 unique frames on the finished map (v18: 3,254).
- **Cost (estimate):** a region's GPU run is billed for its whole lattice, including frames a neighbor already drew. v18's northwest run took 2,516 s and cost $2.76 for 244 lattice frames, 35 of them new. At $0.0113 a lattice frame, the main drawing is about $98; with a $30–50 reserve for fix passes, about $128–148.
- **Northwest pilot:**
  - CPU: 05, 06 (mosaic 43,008 × 31,744 px), 06 mask, 09 (PASS; 439 frames checked, IoU min 0.9593, mean 0.9842) and 18. Log: `output/northwest/v19_build.log`.
  - GPU (Stephen's go, Dec. 1): 489 frames drawn without known areas as run `qwen_joint_light8_fac_v19`. The new run name keeps v18's outputs on the Modal volume. Estimate about $5.50.
  - **Result:** 489 frames in 82.3 min, about $5.42 (10.1 s a frame, the same as v18). Repaint (`10_repaint_water.py --invented-water fix`): 93 invented-water blobs repaired in 82 frames, 18 exempt; 3 bridge-band frames. Log: `output/northwest/v19_repaint.log`.
  - **Quality against v18** (frame-by-frame version of `48_scale_test`'s measures): seam 1.02 (v18 northwest 1.065, Germantown 1.153, Roxborough 1.093); flat share 0.581 (0.584); invented color 0.22% (0.39%); max shift 1 px in every frame (same).
  - **Invented water is higher:** 93 blobs and about 14,800 m² repaired, against 55 blobs and about 10,900 m² over v18's northwest, Germantown and Roxborough together, which cover about twice the ground. The largest are outside the city line, where the model drew the gray fill as river; the repaint clears those. Two repairs are worse than v18 at the same ground: a real pond that the aerial shows (`frame_14_16`) was erased to an outline, and part of Wissahickon Creek (`frame_21_21`, `frame_21_22`) was filled with a flat green rectangle. Both fixed the same day (below).
  - **Fix 1, review holds follow the scale:** `config/invented_water_holds.json` boxes were reviewed in each region's v18 mosaic px, and at 0.2 the same px are other ground, so every hold missed its blob. The pond was northwest's reviewed hold (estate garden pond, Nov. 4). The file now records `"_meters_per_pixel": 0.293`, and `10_repaint_water.load_holds` converts each box to the config's mosaic: the camera is a pure scale about the shared projection origin, so screen px scale by 0.293/0.2 and shift by each lattice's origin, with corners rounded outward. In the pilot this restored the pond and three held backyard pools. New `tests/test_invented_water_scale.py` (6).
  - **Fix 2, shore water:** the model drew Wissahickon Creek wider than the mapped channel. That bay was flagged as invented and filled with one flat green, cut off by the mapped channel's buffer into straight-edged slabs. New `invented_water.mark_shore_water`: a non-exempt blob that touches the mapped water (as grown by the scan's ~7 m margin) and lies within `SHORE_REACH_M` = 40 m of the mapped water is "shore water", and `repair` paints it in the repaint's water style together with the painted water it touches. It also joins the drawn water in the margin strip between them, so no shore line crosses the bay. Ripples use the region's ripple offset (`fix_invented_water(..., ripple=(ox, oy))`). The 40 m cutoff sits in the pilot's gap: the 15 blobs touching mapped water reached 13–31 m (creeks drawn wider) or 67 m (a pond-marsh invented beside a run in `frame_29_21`, still filled as land). Reach is measured as a square distance, which never exceeds the straight-line one. Tests in `tests/test_invented_water.py` (5 new).
  - **After the fixes:** 91 blobs repaired in 78 frames, 9 of them painted as shore water; 22 exempt, 4 of them by review holds. QA unchanged (seam 1.02, flat 0.581, invented color 0.22%, max shift 1 px). Scratch tiles rebuilt. 1,253 tests pass.
  - **Still open:** `invented_water.py`'s other pixel constants (`RING_PX`, `FRINGE_PX`, `SHORE_REACH_PX`, `HOLE_FILL_PX`) are v18 pixel sizes and cover less ground at 0.2. The pilot shows no harm from them, so they stay unscaled.
  - **Scratch tiles:** `16_build_tiles.py --areas northwest --name v19_pilot --version pilot --with-photo`, 4,794 tiles a layer, 692 MB illustration. Open `viewer/?area=v19_pilot&v=pilot`.
  - **Order change from the plan:** the pilot is kept as v19's first-drawn region, not thrown away. It costs the same as northwest's later turn would have, so the total doesn't change. The tile build has to list northwest first, and its joins with Germantown and Roxborough are drawn from the other side than in v18.

## 2026-12-01: v19, tree tints seeded from each tree's position (renderer)

- **Why:** `render/render.js` drew every tree's tint from one shared random sequence in list order, so adding or dropping one tree retinted every later tree in the same render tile. In Phase 4, a landmark that dropped woods trees changed up to about 207,000 px in frames with no landmark (`docs/landmarks.md`, "Tree tints"). Stable tints keep rebuilds and fix passes from touching trees they did not change. The v19 rebuild at 0.2 m/px retints every tree anyway, so this is the time to make the switch.
- **Change:** each tree's hue, saturation and lightness offsets now come from a 32-bit integer hash ("lowbias32") of its east and north position rounded to 0.1 m. The HSL ranges are unchanged. On the 7,047 Old City trees and the 2,850 Art Museum trees, the three numbers average 0.50 with a variance of 0.082 to 0.085, matching a uniform draw (1/12 = 0.083), so the look is unchanged on average.
- **Check:** old against new `render.js` on all 30 Old City frames and all 10 Art Museum LiDAR frames. 648,081 and 662,559 px changed. None lie more than 2 px outside a tree, and every building mask is identical. On changed pixels the mean shift is about 12 color levels.
- **Tests:** new `tests/test_render_trees.py` (2). Dropping the first of 16 trees changes only that tree's pixels, and reversing the list changes nothing. Both failed before the change (3,105 px of other trees changed). The golden checksums in `tests/fixtures/render_golden.json` are unchanged: their test scene has no trees.
- **Not touched:** v18 tiles, `viewer/` and the region renders, which the 0.2 m/px rebuild redraws. No GPU.

## 2026-12-01: v19 landmarks, rooftop detail on the flat-roofed models (renders only)

- **Why:** the Phase 4 test drawings drew Wanamaker's as a bare slab. Its model's roof was one flat color with two hand-placed boxes, where the v18 building had sampled the aerial's rooftop clutter. Stephen chose geometry and paint over aerial roofs (Dec. 1).
- **New `src/pixelphilly/landmark_rooftops.py`:**
  - `flat_caps`: fixed-color prism tops of at least 150 m² left exposed. Bridge decks and thin rings such as cornices are excluded.
  - `structures`: LiDAR cells over 1.5 m above the roof's 30th-percentile height and 1.5 m in from its edges, as polygons of 8 m² or more. A mass over half the roof or over 15 m tall is reported, not added.
  - `parapet_rise`: the roof edge's 75th-percentile rise, kept from 0.5 to 3 m.
  - `apply`: boxes on their roof, measured parapets (`parapet_wall`) and membrane panels, which are a drawing convention (3 m strips at 96% and 104% of the roof color).
- **New `scripts/55_landmark_rooftops.py`:** measures every model into `output/landmarks/measure/<slug>_rooftops.json`.
  - 18 of the 47 models have flat roofs. The measure found 104 structures and 33 parapets, and reported 23 masses as `skipped`.
  - The bridges, stadiums, churches and pitched-roof buildings have none.
- **Dossiers:** `dossier_lib.write` adds a `"rooftops"` block, with a LiDAR record for each height. `landmark_dossier.check` validates it.
  - All 47 dossier scripts were rerun. A baseline run before the change reproduced every config except Wanamaker's: its script replaces three more OSM rooftop parts than the committed config did, so the config now matches the script.
- **Build:** `landmarks3d.build_one(..., rooftops=True)` adds the pass to any kit. `"roof_finish": false` turns the panels off.
- **First try dropped:** a fixed 1 m parapet on every flat roof pushed Reading Terminal past its measured height. Parapets now come only from the LiDAR.
- **Tests:**
  - `tests/test_landmark_rooftops.py` (14).
  - The recorded-top tests build without the rooftop pass, since the structures stand above the recorded roof plane.
  - One Liberty's glass test leaves out the pass's parts.
- **Renders:** 19 spots re-rendered (the 18 plus Cathedral Basilica, which has panels only), and all pass 09.
  - Runner: `output/landmarks/run_rooftop_spots.sh`. Log: `output/landmarks/spots_rooftops.log`. Old renders: `renders_pre_rooftops/`.
  - Sheet: `output/landmarks/review_rooftops/index.html` (`51_landmark_review.py --rooftops`).
- **Flat share** of each model's on-screen pixels, before and after: Wanamaker's 0.62 → 0.43, Franklin Institute 0.73 → 0.49, Lit Brothers 0.74 → 0.53, 30th Street 0.76 → 0.57, Parkway Central 0.72 → 0.50, Rodin 0.71 → 0.45, Academy 0.61 → 0.37. Cathedral Basilica (0.72 → 0.71) and the Penn Museum (0.26) barely change.
- **Look:** Lit Brothers' raised sections have jagged outlines. They follow the LiDAR, simplified to 1 m.
- **Not touched:** the region renders (the 0.2 m/px rebuild redraws them), the drawings, `viewer/` and `render/render.js`. No GPU.

## 2026-11-30: v19 landmarks, Phase 4 (wired into the regions, renders only)

- **Decision (Stephen, Nov. 30):** wire the 47 models into the region configs and check them at the regions' 0.293 m/px; merge nothing. The landmarks reach the public map in the 0.2 m/px v19 rebuild, which has its own plan.
- **Ownership:** new `src/pixelphilly/landmark_regions.py` reads which regions draw each landmark off the kept frame lattices, not the bboxes. `scripts/49_landmark_index.py` writes it to the index as `regions`. Eight landmarks are in more than one region: Girard College, the Penn Museum, Tacony-Palmyra, Girard Point, Platt, University Avenue, the Connecting Railway and Falls (four regions).
- **Configs:** `"landmarks3d"` lists in eight regions: south_lidar 41, north_lidar 5, southwest 4, east_riverfront 2, west_north 2, lower_northeast 1, upper_north_lidar 1, roxborough 1.
- **Flag fixes:**
  - `bridge_shadows` skips the landmark bridges' spans and their painted-out decks (`05_build_scene.shadow_zone`).
  - `bridges.lines_for` clips the landmark decks (`bridges.landmark_corridor_for`) out of the water-level bands.
  - `landmarks3d.landmark_zones` unions each facet triangle instead of one convex hull, which had left a tan band at Betsy Ross's New Jersey end.
- **Approach decks:** ground is now read beside the road (16–60 m out), so embankment ends land on grade; an overhead deck is skipped on a rise as well as a drop; the walk cap is 6 km; `dossier_lib.ease_ground` caps the change in deck height over the ground at 10%, or the grade the ends require.
- **Tools:** `scripts/54_landmark_frames.py` (frames each region's landmarks change, plus a control ring; `output/landmarks/phase4/frames.json`); `06_render.py --only` takes a comma list; `51_landmark_review.py --regions` (sheet `output/landmarks/review_regions/index.html`; the spot crop is now clipped to the spot's image, since a 6 km approach made it hundreds of megapixels).
- **Rebuilt (CPU only):** each region's 05, then 06 (color and mask) on its listed and control frames, then 09. All eight pass 09. The v18 renders and masks of those frames are backed up in `renders_pre_landmarks/` and `masks_pre_landmarks/`. Runner: `output/landmarks/phase4/run_regions.py`, log `run_regions.log`.

  | Region | Landmark frames (changed ≥ 5,000 px) | Control frames changed |
  |---|---|---|
  | roxborough | 1 (1) | 0 of 5 |
  | upper_north_lidar | 2 (1) | 0 of 9 |
  | west_north | 2 (1) | 0 of 9 |
  | lower_northeast | 5 (3) | 0 of 9 |
  | north_lidar | 8 (8) | 10 of 37 (tree tints) |
  | east_riverfront | 13 (12) | 1 of 25 (11 px) |
  | southwest | 33 (29) | 3 of 64 (one tree tints, 11,018 px; two under 2,200 px, not checked) |
  | south_lidar | 79 (65) | 12 of 154 (bridge-shadow fill, the largest 43,873 px) |

  Listed frames under 5,000 px are ones a landmark only clips.
- **Control frames that changed:**
  - **Tree tints (accepted by Stephen):** `render/render.js` tints trees from one random sequence in list order, so a landmark that drops a woods tree retints every later tree in its render tile. Positions and masks are unchanged.
  - **Bridge-shadow fill:** around Girard Point, the old `bridge_shadows` fill had smoothed over the photo's shoreline shadows; with the landmark spans skipped, the photo shows through (e.g. south_lidar `frame_25_26`). The fill zone reaches past the model, so the frame list missed it. The smaller south_lidar changes, about 1–2 color levels at river edges, are probably the same fill; not checked one by one.
- **Tests:** `tests/test_occlusion.py` compares the v18 occlusion tiles against `masks_pre_landmarks/` when a frame has one, since those are the masks the tiles were built from. Full suite: 1,222 passed, 92 skipped.
- **Test drawings (Gate 2, Stephen's go, Nov. 30):** south_lidar, 10 frames (City Hall ×2, Wanamaker's, the Art Museum, Boathouse Row, Girard Point's river span, Lincoln Financial Field, the Connecting Railway, Eastern State ×2, Cathedral Basilica's block), `--redraw ... --context 1` holding the v18 drawings around them; run `qwen_joint_light8_fac_lm_test`, 16.1 min, about $1.06 (estimate), log `output/landmarks/phase4/draw_test_south.log`. Not merged. Sheet: `output/landmarks/phase4/test_drawings/index.html`. All 10: max shift 0 px, invented color at most 0.12%. The painted models hold at 0.293 m/px; a plain model (Wanamaker's flat roof with two cubes) draws as plainly as it renders. Then east_riverfront, 2 frames (Betsy Ross `frame_17_09`, Tacony-Palmyra `frame_13_01`), same run name, 3.4 min, about $0.22 (estimate), log `draw_test_east.log`: max shift 0 and 1 px, invented color 0.01% and 0.04%. Both bridges keep their piers, trusses and Tacony-Palmyra's arch; the water is the raw drawing's, before any repaint. Gate 2 total: 12 frames, about $1.28 (estimate).
- **Not touched:** the regions' drawings and `postprocessed/`, the frozen v18 tiles, `viewer/`, `render/render.js`. No tile build, version or upload.

## 2026-11-28: v19 landmarks, roads on the water under three modeled bridges

- **Problem (Stephen):** the Falls, Girard Point and Betsy Ross drawings had roads drawn on the water. The cause: the ground texture still carried the 2024 aerial's flat photo of each deck. The model's deck stands 10–60 m higher and projects elsewhere on screen, so the photo deck read as a second road on the river: the white ribbon beside Girard Point and the roadway under Betsy Ross.
- **Why the decks can't keep the aerial:** a deck top with no flat color samples that same ground texture at its own plan position, so painting the photo out would have turned the decks river-colored.
- **Kit:** `bridge_spans` decks take `top_color`, a flat road, and `lanes`: solid edges inset half a line, whole dashes between lanes, and `median` for a divided road's solid center line. The line sizes, MUTCD dash rhythm, asphalt and paint colors are the v18 bridges' (`dossier_lib.road_colors`, `road_lanes`).
- **Scene:** `landmarks3d.bridge_deck_plan` gives the flat-topped decks' plan (upper and lower), grown 5 m. `scripts/05_build_scene.py` `bridge_deck_ground` now paints the photo deck out under it, as it already did for the Ben Franklin and Walt Whitman: river fill over water, land fill over land. Landmark spots without such decks are unchanged (0 px painted).
- **Dossiers:**
  - Falls: two lanes on the 26 ft roadway (HAER).
  - Girard Point: three upper-deck lanes, roadway an estimate from v18's 3.6 m lane.
  - Betsy Ross: six lanes on the 90 ft roadway, divided by a median.
- **Re-rendered:** the three spots pass alignment (09). Before/after: `output/landmarks/review_bridges/deck_fix_renders.jpg`. Painted out: 77,660 px (Falls), 522,736 (Girard Point), 722,230 (Betsy Ross).
- **Left as is:** the aerial's photographed shadows of the real bridges stay on the water, as everywhere in v18.
- **Redrawn (Stephen's go, Nov. 28):** Falls, Girard Point and Betsy Ross: 66 frames, about $0.73 (estimate), run `qwen_joint_light8_lm_deckfix`, log `output/landmarks/draw_bridges_deckfix.log`. The doubled roads are gone (`output/landmarks/review_bridges/deck_fix_drawings.jpg`).

  | Bridge | Seam | Flat share | Invented color | Max shift | Invented water blobs |
  |---|---|---|---|---|---|
  | Falls | 1.087 | 0.620 | 0.27% | 0 px | 0 |
  | Girard Point | 1.060 | 0.734 | 1.05% | 1 px | 5 |
  | Betsy Ross | 1.110 | 0.814 | 0.09% | 485 px | 0 |

  Betsy Ross's 485 px is the open-water frames again. Girard Point's invented color rose from 0.82%.
- **The other four (Stephen):**
  - Platt: four lanes on the 48 ft roadway, center barrier.
  - University Avenue: four lanes on the 54 ft roadway (HAER).
  - Strawberry Mansion: two lanes, an estimate, on the 32.2 ft roadway.
  - Connecting Railway: v18's ballast gray, no lanes (`dossier_lib.ballast_color`).
  - All four re-rendered and pass alignment. Before/after: `deck_fix_renders_2.jpg`. Not redrawn.
- **Height-scaled margin:** Platt's first re-render left a strip of photo railing on the water. Platt's path is centered on its OSM outline (0.19 m), so the aerial is the shifted one: it isn't a true orthophoto, and a deck 40 m up leans off its place (relief displacement). `bridge_deck_plan` now grows each deck box by the larger of 5 m and 0.25 × its height (`BRIDGE_PHOTO_RELIEF`, empirical, from Platt). Test: `test_bridge_deck_plan_grows_with_deck_height`.
  - The four were rebuilt with it.
  - The three redrawn spots were built with the 5 m margin before this change, and their drawings show no leftover photo deck. They pick up the larger margin on their next rebuild.
- **Flag:** thin pale lines on the water west of Platt, in the original render too, look like photographed overhead wires. They were left alone.
- **The other four redrawn (Stephen's go, Nov. 28):** 73 frames, about $0.80 (estimate), run `qwen_joint_light8_lm_deckfix`, log `output/landmarks/draw_bridges_deckfix2.log`. Sheet: `deck_fix_drawings_2.jpg`.

  | Bridge | Seam | Flat share | Invented color | Max shift | Invented water blobs |
  |---|---|---|---|---|---|
  | Platt | 0.962 | 0.696 | 0.36% | 1 px | 12 |
  | University Avenue | 0.913 | 0.644 | 0.07% | 1 px | 1 |
  | Strawberry Mansion | 0.977 | 0.689 | 0.33% | 1 px | 0 |
  | Connecting Railway | 0.912 | 0.642 | 0.04% | 1 px | 4 |

  - **Strawberry Mansion and University Avenue:** cleaner.
  - **Platt:** most of its truss is lost in the drawing. Much of the white truss in the first drawing came from the photo deck. The model's thin, pale chords (the 2010 photo's pale blue) barely survive over the dark deck.
  - **Connecting Railway:** reads as a plain brown slab. Its tracks and catenary came from the photo deck, which is now painted out.

#### Platt's truss and the Connecting Railway's tracks (Nov. 29)

- **Platt:** truss chords drawn 1.8 m thick (were 1.2 m) and webs 1.1 m (were 0.7 m). The truss color is now a medium blue, `[58, 104, 158]`, our pick from the research's description of the 2011-14 repaint. The only post-repaint view is a CC BY-SA aerial, used for color only. The 2010 public-domain photo's pale tone (`[146, 150, 137]`) is retired.
- **Connecting Railway:** new `deck.tracks` in `kit_bridge_spans`. Each track is a dark tie bed (2.6 m) with two rails at standard gauge (1.435 m, [Wikipedia](https://en.wikipedia.org/wiki/Standard-gauge_railway)), drawn 0.3 m wide so they survive. Five tracks (HAER) at 4.0 m centers (estimate). Colors `rail_steel` and `ties` are estimates.
- **Tests:** `test_bridge_spans_tracks_draw_rails_on_tie_beds`; `test_bridges_batch_defining_features` now checks Platt's member sizes and blue, and the Connecting Railway's five tracks (ten rails per deck box). Full suite: 1,175 passed, 92 skipped.
- **Renders:** both pass 09 (`output/landmarks/spots_fix3.log`).
- **Redrawn (Stephen's go, Nov. 29):** 44 frames, about $0.48 (estimate), run `qwen_joint_light8_lm_detail`, log `output/landmarks/draw_bridges_detail.log`. Sheet: `output/landmarks/review_bridges/detail_fix_drawings.jpg`.

  | Bridge | Seam | Flat share | Invented color | Max shift | Invented water blobs |
  |---|---|---|---|---|---|
  | Platt | 0.931 | 0.696 | 0.35% | 1 px | 13 |
  | Connecting Railway | 0.948 | 0.640 | 0.03% | 2 px | 4 |

  - **Platt:** fixed. Blue truss lines run along both deck edges, with struts across.
  - **Connecting Railway:** worse. The drawing model read the long parallel rails on a gray deck as lane lines and drew a highway, with a yellow center line. Rails along the deck look like road paint to it. The approach tracks north of the bridge, drawn from the photo, came out as tracks because their ties cross the line. Possible fix: draw the ties as crosswise slats instead of a band.
- **Connecting Railway, second try (Stephen: "make it look more like a railroad," Nov. 29):**
  - **Ties:** crosswise slats, 2.6 m across, 0.5 m along, every 1.5 m (`tracks.tie_along_m`, `tie_spacing_m`; both stylized from the real 0.23 m ties about 0.5 m apart). Test: `test_bridge_spans_tracks_crosswise_ties`. Full suite: 1,176 passed, 92 skipped.
  - **Colors:** the deck's ballast is now measured from the 2024 aerial's own track bed just east of the bridge (`aerial_ring_color`, `BED_RING`): `[171, 161, 133]`, a tan, replacing v18's PATCO gray. The ties are that bed's darkest tenth, `[102, 93, 77]`. The rails are a dark steel gray, `[78, 76, 74]` (estimate).
  - **Render:** passes 09 (`output/landmarks/spots_fix4.log`).
  - **Redrawn:** 17 frames, about $0.19 (estimate), run `qwen_joint_light8_lm_rail`, log `output/landmarks/draw_bridges_rail.log`. Seam 0.960, flat share 0.637, invented color 0.03%, max shift 2 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_fix_drawings.jpg`.
  - **Result:** it reads as a railroad: brown track beds with rails, matching the tracks the drawing makes from the photo past the bridge's far end. No lane lines.
- **Connecting Railway, meeting its surroundings (Stephen: it "doesn't connect to the surrounding environment well," Nov. 29).** Close-ups of the drawing found four causes:
  1. **Tracks jogged at the zoo end.** The evenly spaced five tracks met the photo's tracks about 14 m off, because the real tracks curve apart there for the zoo junction. OSM's ways on the bridge show today's four main tracks (`railway:track_ref` 1-4), not the 1915 five, plus crossovers.
  2. **Bars across the deck.** On the banks the deck's height over the falling ground changes from box to box (heights on land count from the local ground), and each 5 m box's sandstone face drew as a dark bar.
  3. **Paint-out at grade.** The photo deck was painted out, plus a 5 m margin, even where the deck sits at grade on its own photo, smearing the photo's tracks past both ends.
  4. **A pale strip on the river** along the west side, the painted-out photo deck. Not changed.
- **Fixes:**
  - **`deck.tracks.lines`:** each track along its own lon/lat centerline, clipped to the deck (`_Path.project` gives s). The Connecting Railway's four main tracks and the two crossovers longer than 20 m come from OSM (ODbL). Each main track is carried to the zoo end along the City's surface-track line it meets (Railroad Lines, fcode 1700, `data/raw/north_lidar_rail.geojson`), where OSM's bridge ways stop 7-39 m short. New dim `tracks_today` (4, OSM). Rails now come in pieces of at most 2 m along each line.
  - **`deck.parapet`:** a low wall along each deck edge; for the Connecting Railway, 0.6 m wide and 0.9 m high (estimates; LiDAR parapet tops 0.8-1.0 m over the ballast) in sandstone.
  - **Deck boxes:** 2 m long instead of 5 m (steps 0.2-0.4 m), with ballast-colored sides, so steps don't draw as dark bars.
  - **`landmarks3d.BRIDGE_PAINT_MIN_H_M` = 3.0:** deck boxes lower than 3 m over their ground aren't painted out (all seven bridges; the other six pick it up on their next rebuild).
  - **Tests:** `test_bridge_spans_tracks_follow_their_own_lines`, `test_bridge_spans_deck_parapet`, `test_bridge_deck_plan_skips_decks_at_grade`; the defining-feature test now checks six track lines and the parapet. Full suite: 1,179 passed, 92 skipped.
  - **Render:** passes 09 (`output/landmarks/spots_fix6.log`). Sheet: `output/landmarks/review_bridges/rail_connect_renders.jpg`. The tracks curve into the photo's tracks at the zoo end; the step lines are down to 1-2 px.
  - **Flag:** at the zoo end, track 1's outer rail sits about 0.5 m past the OSM outline's edge for a few meters, where the tracks fan wider than the outline.
  - **Redrawn (Stephen's go, Nov. 29):** 17 frames, about $0.19 (estimate), run `qwen_joint_light8_lm_connect`, log `output/landmarks/draw_bridges_connect.log`. Seam 0.978, flat share 0.637, invented color 0.03%, max shift 1 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_connect_drawings.jpg`.
  - **Better:** at the zoo end the tracks run into the approach tracks; the parapet edges the deck.
  - **Worse:** the bare ballast between four tracks (about 4 m) reads as pavement, most ties are lost, and the drawing put three cars on the deck. Faint step lines remain over the expressway. The pale strip on the river is unchanged.
- **Connecting Railway, track beds and no seams (Stephen: "try the darker track beds. and make sure there are no seams," Nov. 29):**
  - **Track beds:** `tracks.bed_width_m`, `bed_height_m`, `bed_color`: a 3.6 m ballast bed under each track (ties plus 0.5 m shoulders, estimate) in `track_bed` `[128, 116, 96]` (estimate, between the aerial track bed's median and darkest tenth). Ties darkened to `[86, 77, 64]` (estimate) so they show on it.
  - **`deck.smooth_top`:** the deck's top is one continuous surface of triangles, straight between the 2 m box edges; the boxes stop under it, side strips close the gap, and the beds, ties, rails and parapet lie on it as triangles, split at the box edges. No step faces remain. The first render with it showed light breaks across every track where the height curve bends inside a box (the beds sampled the curve, the surface was straight between edges); everything now samples the same surface.
  - **Bluff end flush:** the ground is pinned to the top of rail at the deck's east end (the LiDAR ground is 0.55 m under it there), so the deck meets the photo's tracks at grade.
  - **Tests:** `test_bridge_spans_smooth_top_has_no_steps`, `test_bridge_spans_smooth_top_thin_parts_stay_on_the_surface_at_a_bend`; the test helper `_bridge` now calls `P.finish()` as `build_one` does. Full suite: 1,181 passed, 92 skipped.
  - **Render:** passes 09 (`output/landmarks/spots_fix8.log`).
  - **Redrawn (Stephen's go, Nov. 29):** 17 frames, about $0.19 (estimate), run `qwen_joint_light8_lm_beds`, log `output/landmarks/draw_bridges_beds.log`. Seam 0.995 (best of the Connecting Railway's drawings), flat share 0.636, invented color 0.04%, max shift 1 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_beds_drawings.jpg`.
  - **Better:** no lines across the deck; the tracks run continuously and meet the approach tracks at both ends.
  - **Worse:** the drawing filled the 4.4 m light strip between tracks 3 and 4 (where the fifth track was) with a line of about a dozen cars, and dropped most ties.
- **Connecting Railway, the fifth track's strip filled (Stephen's go, Nov. 29):** `tracks.bed_lines`, beds without rails or ties; the removed fifth track's bed runs midway between tracks 3 and 4 (position estimated). Test: `test_bridge_spans_bed_lines_are_beds_without_rails`. Full suite: 1,182 passed, 92 skipped. Render passes 09 (`output/landmarks/spots_fix9.log`).
  - **Redrawn:** 17 frames, about $0.19 (estimate), run `qwen_joint_light8_lm_fill`, log `output/landmarks/draw_bridges_fill.log`. Seam 1.005, flat share 0.637, invented color 0.04%, max shift 2 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_fill_drawings.jpg`.
  - **Result:** no seams, and the tracks connect, but the drawing still lined the rail-less band with cars and added a yellow lane line beside it over the expressway. Any long strip without rails reads to it as a road lane. Only the five evenly spaced tracks (run `_rail`) drew without cars.
- **Connecting Railway, a stylized fifth track (Stephen's go, Nov. 29):** new `tracks.extra_lines`, tracks drawn with rails and ties like `lines` but kept in their own estimate value, apart from the sourced OSM lines. The fifth-track strip moves from `bed_lines` to `extra_lines`, so the map shows five tracks (the 1915 layout per HAER) where the bridge carries four today; the dossier labels it a stylization and its position (midway between tracks 3 and 4) an estimate. Today's four tracks keep their OSM positions, so both ends still meet the approach tracks. Test first: `test_bridge_spans_extra_lines_are_full_tracks`; the defining-feature test now checks for one estimate-labeled extra line and no bed_lines. Full suite: 1,183 passed, 92 skipped. Render passes 09 (`output/landmarks/spots_fix10.log`).
  - **Redrawn:** 17 frames, about $0.19 (estimate; the run's own tally was about $0.22), run `qwen_joint_light8_lm__fifth`, log `output/landmarks/draw_bridges_fifth.log`. Seam 0.991 (the best of the Connecting Railway's drawings), flat share 0.635, invented color 0.03%, max shift 1 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_fifth_drawings.jpg`.
  - **Result:** no cars or lane lines on the deck; five tracks with ties run the full length and meet the approach tracks at both ends. Still open: the pale water strip along the bridge's west side.
- **Pale water strip west of the Connecting Railway (Nov. 29, no GPU):** the strip was the paint-out margin. The real bridge's shadow in the aerial starts at the deck's northwest edge; the hole (deck plus 5 m) filled its first meters with lit river, leaving a flat pale band between the modeled deck and the rest of the shadow, which the drawing drew as a separate pale channel.
  - **Fix:** new `bridges.photo_shadow` keeps, inside a hand-modeled bridge's margin but outside the deck's own plan (new `landmarks3d.bridge_deck_core`), photo pixels darker than `SHADOW_RATIO` (0.62) x the surrounding water or land. Only broad dark areas count (opening `PHOTO_SHADOW_OPEN_PX` = 3 px, about 1.6 m at zoom 19) joined to the shadow beyond the hole. A first version without those two rules kept Girard Point's leaning photo truss members, which would have drawn as ghost lines. `bridges.paint_out_decks` takes `keep` and `core`: the margin fills from the kept shadow too, so lit pier tops inside it fill dark (they first showed as pale slivers); the ground under the deck fills from lit surroundings as before. `scripts/05_build_scene.py` applies it to the landmark bridges only; the v18 suspension bridges are unchanged.
  - **Tests first:** `test_photo_shadow_keeps_the_deck_shadow_in_the_margin_only`, `test_photo_shadow_drops_thin_lines_and_dark_spots_off_the_shadow`, `test_paint_out_leaves_kept_pixels`, `test_paint_out_fills_gaps_in_a_kept_shadow_dark`, `test_bridge_deck_core_is_the_painted_decks_without_margin`. Full suite: 1,188 passed, 92 skipped.
  - **Kept shadow per bridge** (share of the margin): Connecting Railway 44%, Betsy Ross 39%, University Avenue 24%, Falls 22%, Girard Point 13%, Strawberry Mansion 6%, Platt 5%. All seven renders rebuilt and pass 09 (`output/landmarks/spots_fix13.log`). Not redrawn; the other six pick it up on their next drawing.
  - **Redrawn (Stephen's go, Nov. 29):** 17 frames, about $0.19 (estimate; the run's own tally was about $0.22), run `qwen_joint_light8_lm__shadow`, log `output/landmarks/draw_bridges_shadow.log`. Seam 0.965, flat share 0.637, invented color 0.04%, max shift 1 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_shadow_drawings.jpg`.
  - **Result:** the pale strip is gone and the shadow meets the deck, but the drawing turned the deck into a highway again: two lanes of cars and a yellow center line over the river and the expressway. The model, five tracks and seed (0) are the same as run `__fifth`, which drew no cars; only the ground beside the deck changed. With dark shadow right against it, the deck reads to the drawing as a road.
- **Connecting Railway, overhead catenary (Stephen's go, Nov. 29):** new `deck.catenary` {`s_m` (positions) or `spacing_m`, `height_m`, `beam_heights_m`, `inset_m`, `pole_r_m`, `beam_r_m`, `color`}: a portal at each position, a column at each deck edge and cross beams over all the tracks. Tests first: `test_bridge_spans_catenary_portals_span_the_deck`, `test_bridge_spans_catenary_at_measured_positions`; the defining-feature test checks for five portals. Full suite: 1,190 passed, 92 skipped. Render passes 09 (`output/landmarks/spots_fix14.log`).
  - **Sources:**
    - HAER PA-37: the bridge is "little altered" since 1915 other than the overhead catenary.
    - Positions and heights from the City LiDAR DSM: the maxima over the deck's full width peak at 48.3-49.4 m NAVD88 at five points, 34-96 m apart (rail 25.2 m). So the columns are about 23.8 m tall, close to the PRR's standard 70 ft columns (B. F. Oler, *Railway Signaling*, 1931). The 1931 article's 260 ft average span doesn't fit this bridge, so the measured positions are used.
    - Two cross beams at 9 and 15 m over the deck are estimates: they sit just over the LiDAR's wire returns at 6-8 m and 13-16 m over the rail.
    - Weathered-steel color is an estimate from photos (Davidt8, 2010, public domain; Elliott, HAER, 1999).
    - Wires aren't drawn: lines along the deck read as lane lines.
  - **Redrawn:** 17 frames, about $0.19 (estimate; the run's own tally was about $0.22), run `qwen_joint_light8_lm__catenary`, log `output/landmarks/draw_bridges_catenary.log`. Seam 0.975, flat share 0.635, invented color 0.03%, max shift 1 px, 4 invented water blobs repaired. Sheet: `output/landmarks/review_bridges/rail_catenary_drawings.jpg`.
  - **Result:** no cars and no lane lines; the five portals draw as dark crossbars, the five tracks run the full length and meet the approach tracks, and the shadow meets the deck with no pale strip. Today's Connecting Railway drawings: 136 frames, about $1.51 (estimate).
- **Bridge approaches carried to grade (Stephen, Nov. 29; plan approved; drawn Nov. 30):** in the newest drawings the roads on either side of Betsy Ross, Girard Point, Platt, University Avenue and Strawberry Mansion didn't meet the bridges.
  - **Causes:**
    - Betsy Ross, Girard Point and Platt stopped 450 m from the index point (the review spot's size), 28-41 m up, beside the photo road, which shows a raised road where the camera saw it.
    - University Avenue and Strawberry Mansion end at grade, but their 9-10 m deck boxes stepped like stairs there.
  - **Measurement:** new `scripts/50_landmark_measure.py --approaches`.
    - From each end of the deck in the dossier, it walks the City street centerlines outward (`Street_Centerline`, `raw/<area>_streets.geojson`, joined by `fnode_`/`tnode_`): every centerline crossing the deck's end, through connected segments within 45 degrees, splitting where the road splits, each segment in one walk only.
    - It profiles each walk on the LiDAR and cuts it at the first bin within 1 m of the ground, where the LiDAR ends (3 empty bins), or at a 2 km cap.
    - Girard Point's and Platt's walks also use the neighboring region's centerlines and grid (`APPROACH_EXTRA_AREAS`).
    - The measurement plan said OSM; the City centerlines are used instead because the regions' OSM files hold only bridge-tagged ways and no node links.
  - **Kit:**
    - The deck block of `kit_bridge_spans` moved into `_bridge_deck`; all eight bridges' built geometry hashed identical before and after.
    - New `kit_params.approaches`: extra decks, each with its own path, knots, ground, width, lanes, smooth top and piers (`approach_pier`). They're "deck" parts, so their photo is painted out down to 3 m over the ground.
    - With `smooth_top`, lane lines now lie on the surface, split at box edges.
  - **Dossiers:**
    - New `dossier_lib.approach_decks` turns the walks into approach decks: centerline paths; LiDAR knots starting at the deck they continue; the bins' ground. Widths and lanes are labeled estimates by centerline class (ramps about 8 m, one lane; expressway mainline about 15 m, three 12 ft lanes, FHWA). Piers every 50 m, as the v18 approaches.
    - Where a walk's heights drop more than 3 m between bins, the bins before were read off a deck overhead and are skipped (Betsy Ross's ramp RS under the main approach; Girard Point's lower deck).
    - New `dossier_lib.with_approaches` joins the approach corridors to each footprint.
    - **Betsy Ross:** 7 walked approaches on the Philadelphia side. On the New Jersey side there are no City centerlines, so the deck follows OSM chain 11595932 at its LiDAR heights to the grid's end (870 m), then runs straight on its measured 3.0% grade for 440 m down to the last measured ground (an estimate).
    - **Girard Point:** 20 approach decks. The ramps reach grade; the I-95 mainline is still raised at the 2 km cap (a Phase 4 question, in the dossier's open questions).
    - **Platt:** 4 approach decks, all to grade.
    - All five main decks have `smooth_top`. The main decks keep their ends; the approaches join there.
  - **Tests first:**
    - `tests/test_landmark_measure_approaches.py` (6);
    - `test_bridge_spans_smooth_top_lanes_lie_on_the_surface`, `test_bridge_spans_approaches_are_extra_decks_down_to_grade`, `test_bridge_deck_plan_covers_approach_decks_until_grade`, `test_bridges_approaches_reach_grade`, `test_approach_decks_skip_bins_read_off_a_structure_overhead`.
    - Full suite: 1,201 passed, 92 skipped.
  - **Renders:** all five pass 09 (`output/landmarks/spots_approaches.log`). End crops, newest drawing beside today's render: `output/landmarks/review_bridges/approach_ends_renders.jpg`.
  - **Drawn (Stephen's go, Nov. 30):** `52_landmark_pilot.py ... --no-base --tag _approach --go`, run `qwen_joint_light8_lm__approach`. 110 frames (Betsy Ross 27, Girard Point 27, Platt 27, University Avenue 12, Strawberry Mansion 17), about $1.21 of GPU time (estimate). All five pass 09. Log: `output/landmarks/draw_bridges_approach.log`.
  - **Water repaint fix (CPU only):** at the Betsy Ross New Jersey end the drawing showed a tan mudflat band beside the new approach deck, out over the river. `landmarks3d.landmark_zones` protected a model's facets (roofs, domes, smooth deck tops) from the water repaint with one convex hull of every facet point. Betsy Ross's smooth-topped decks bend along their approaches, so the hull covered a wedge of river, and the repaint left the model's raw tan water there. The zone is now the union of the facet triangles' own outlines. Test first: `test_landmark_zones_follow_bent_facets_not_their_hull`. Full suite: 1,202 passed, 92 skipped. `10_repaint_water.py` was rerun on the five drawings (log `output/landmarks/repaint_approach_zones.log`); no redraw needed. Other landmarks' existing drawings were not repainted again; the tighter zone applies from their next repaint.
  - **Result:** old drawing, new drawing and today's render at both ends of each bridge: `output/landmarks/review_bridges/approach_drawings.jpg`.
    - Betsy Ross, Girard Point, Platt: the decks continue down their approaches. The cut-off deck ends and the at-grade photo roads beside them are gone.
    - University Avenue, Strawberry Mansion: the stair-stepped slabs at the ends are gone; each deck slopes into its street.
    - Quality, previous drawing to new: seam Betsy 1.110 to 1.157, Girard 1.060 to 0.997, Platt 0.931 to 0.950, University 0.913 to 0.937, Strawberry 0.977 to 0.994; invented color Girard 1.06% to 0.77%, others flat; invented water blobs Girard 5 to 1, Platt 13 to 12, others unchanged. Flat share and shift are unchanged (Betsy's 485 px shift reading predates this work).
    - Still open: beside Platt's south approach the model drew the deck's shadow on land as a blue strip.
- **Tests:** `test_bridge_spans_flat_deck_top_with_lane_lines`, `test_bridge_spans_divided_road_has_a_solid_median_line`, `test_bridge_deck_plan_covers_flat_topped_decks_only`. 1,174 pass, 92 skipped (inertia deselected).

## 2026-11-28: v19 landmarks, batch "bridges" built and drawn

- **Measurement fix:** `scripts/50_landmark_measure.py` profiled only OSM ways named "Tacony", so the seven batch 5 bridges got no LiDAR profiles. `bridge_ways` now matches each bridge's own name (`BRIDGE_NAMES`), with a search radius per bridge. The Tacony-Palmyra's six profiles come out identical. Test: `test_bridge_ways_find_every_bridge_by_its_own_name`.
- **LiDAR grids:** sampling 21 points along each outline showed north_lidar's grid has no cells on the Falls Bridge and south_lidar covers only 11 of 21 on the Connecting Railway Bridge. `LIDAR_AREA` now measures them on upper_north_lidar and north_lidar, which cover all 21. The index's owning regions for these two (north_lidar, south_lidar) need checking in Phase 4.
- **Profiles:** all seven bridges now have them (`output/landmarks/measure/*_bridge.json`, log `output/landmarks/measure_batch5.log`).
- **Curved ways:** the profile sampled the straight chord between a way's two ends, so on Girard Point's curved I-95 ways the middle bins read the river (97 of 253 on one way). Each profile now also has a `path` profile along the way's own nodes, with the median classified ground per bin (`ground_m`). The chord bins are unchanged, and Tacony's still match. Tests: `test_bridge_path_profile_follows_a_curved_way`, `test_bridge_path_profile_records_the_ground`.
- **Platt's approaches:** tagged only "Penrose Avenue," so `BRIDGE_NAMES` includes that name too.
- **Research:** three passes, notes `research_batch5_*.md` in the session notes. HAER data pages for Strawberry Mansion (PA-92), Falls (PA-35), University Avenue (PA-503) and the Connecting Railway (PA-37); DRPA, PennDOT and the NOAA Coast Pilot for the others. Every height was checked against the LiDAR. Betsy Ross's truss top reads 66.5 m NAVD88 against a published 215 ft above mean high water.
- **New kit `bridge_spans`** (`src/pixelphilly/landmarks3d.py`): a deck on a centerline path (curves allowed), piers, towers and spans by type: `truss` (top and bottom chords relative to the deck, warren, warren_v or pratt, lateral struts), `deck_arch` and `solid_arch`. Heights over water count from `datum_navd88_m`; over land they count from `ground_knots`, so decks meet their banks. Registered in `BRIDGE_KITS`, `KIT_REQUIRED` and `selection.json`; the seven bridges' kit changed from `bridge_tbd`. Eight kit tests, plus one test of each bridge's defining feature.
- **Dossiers** (written by forked helpers; `scripts/dossiers/<slug>.py`):
  - **Betsy Ross:** a three-span Warren-with-verticals through truss, haunched at the river piers.
  - **Girard Point:** a double-deck cantilever truss, blue.
  - **Platt:** a three-span cantilever through truss with a hump and two-column approach bents.
  - **University Avenue:** a bascule drawn closed, with its east towers and lantern columns.
  - **Strawberry Mansion:** four deck arches on three ribs, with Warren deck-truss approaches.
  - **Falls:** three 180 ft Pratt through trusses.
  - **Connecting Railway:** nine stone arches.
  - **Datum:** mean high water (0.972 m) on the tidal rivers; the LiDAR pool surface (3.4–3.6 m) above Fairmount Dam.
- **Approaches:** Betsy Ross, Girard Point and Platt reach grade about 1 km out. Their models run 450 m each way, to the edge of their 900 m spots, and end in the air there; Phase 4 has to carry them down to grade.
- **Dossier helper:** `dossier_lib.path_ground_knots` (river bins take the datum, and `ends` pins the ground to the deck where a bridge meets its roads at grade).
- **Spots:** seven, 900 m for the three long bridges, 600 m for Strawberry Mansion and the Connecting Railway, 500 m for the others. All pass alignment (09) and the QA scan (18).
- **Camera:** the Connecting Railway, Girard Point and Platt run nearly along the camera's line of sight, so their sides are foreshortened; the Connecting Railway's arches barely show.
- **Review:** `output/landmarks/review_bridges/bridges_sheet.jpg`, `bridges_closeups.jpg`, and `bridges_photo_candidates.jpg` (two public-domain, CC0 or CC BY candidates per bridge, for Stephen's pick).
- **Reference photos:** Stephen picked the A candidates, Nov. 28.
  - **Already in the photo manifest:** Betsy Ross (SnowFire, CC BY 4.0) and Girard Point (michaelwm25, CC BY 3.0) became primary, and the former primaries became backups. Platt's (Davidt8, public domain) was already primary.
  - **Added bridges** (University Avenue: Jet Lowe/HAER; Connecting Railway: Joseph Elliott; both public domain. Strawberry Mansion and Falls: Ii2nmd, CC0): these aren't in the photo manifest, so a `selection.json` addition can now carry its own `references` list, read by `scripts/49_landmark_index.py` (`ref_entry`). Test: `test_additions_can_carry_their_own_reference_photos`. Photos saved under `data/landmarks/refs/<slug>/`.
- **Drawing:** Stephen's go, Nov. 28: 139 frames, about $1.53 (estimate). Log `output/landmarks/draw_bridges.log`.
- **Drawing results** (seam, flat share, invented color, max shift, invented water blobs repaired):
  - Betsy Ross: 1.143, 0.807, 0.09%, 485 px, 0.
  - Girard Point: 1.059, 0.729, 0.82%, 1 px, 3.
  - Platt: 0.978, 0.691, 0.35%, 1 px, 11.
  - University Avenue: 0.935, 0.643, 0.07%, 1 px, 1.
  - Strawberry Mansion: 0.974, 0.686, 0.38%, 1 px, 0.
  - Falls: 1.079, 0.619, 0.25%, 1 px, 0.
  - Connecting Railway: 0.936, 0.640, 0.03%, 2 px, 4.
- **Betsy Ross's 485 px shift:** this comes from the measure, not the drawing. The six frames over 3 px are all at least 93.9% flat: open river with nothing for the shift estimate to lock onto (frame_03_01 checked by eye). Every frame with structure shifts 1 px or less.
- **Girard Point's invented color:** at 0.82%, the highest of Phase 3 (batch 4's worst was 0.28%).
- **Flat shares (0.62–0.81):** high because these spots are mostly water.
- **Sheet:** `output/landmarks/review_bridges/bridges_drawn.jpg`: close-ups of the render and drawing, with the reference photo.
- **Checks:** 1,169 tests pass, 92 skipped (inertia deselected).

## 2026-11-28: v19 landmarks, batch "sheds_walls_rows" built and drawn

- **The four:** the Reading Terminal (headhouse and train shed), the Pennsylvania Convention Center, Eastern State Penitentiary and Elfreth's Alley.
- **Research:** two passes; notes `research_batch4_*.md` in the session notes. Key sources: Joseph Wilson's 1895 ASCE paper for the train shed (span 259 ft 8 in pin to pin, springing 20 ft 6 in, ventilator ridge 122 ft 9 in); HABS PA-1729 and the NHL for Eastern State (30 ft walls, 200 ft front building); HABS PA-1103's 1931 measured elevations for Elfreth's Alley. The Convention Center's roofs are documented only by the LiDAR.
- **Index fix:** the Convention Center's point moved onto its 1993 halls (OSM 42784639), off the train shed, which is the Reading Terminal's (`coord_override`). The two dossiers replace no common footprint.
- **Models:**
  - **Reading Terminal:** the shed as a 16-strip barrel vault from a 17.49 m eave to a 32.9 m crown (LiDAR, above the street like Wilson's figures), its glazed monitor to 37.93 m, the Arch Street bridge, and the headhouse (267 by 100 ft 6 in) with a copper cornice. No rib bands: the arches sit inside the roof and the aerial shows none.
  - **Convention Center:** seven 1993 vaults about 36.1 m wide (the published 120 ft grid) and two in the 2011 expansion, the Arch Street gable band, the 35.97 m Broad Street block and the Terrace Ballroom vault to 44.93 m.
  - **Eastern State:** the 30 ft wall (`wall` part) on a square fitted to the LiDAR (196.75 by 197.25 m against the written "approximately 670 ft"), corner towers, the castellated front building with its central tower (24.57 m), the hub and eight cellblocks traced along their rays. Each cellblock's roof color is sampled from the aerial inside its own outline.
  - **Elfreth's Alley:** 29 houses on their own L&I footprints, eaves and ridges scaled from HABS, dormers only on the alley-facing slopes.
- **Toolkit:** roof form `barrel` (flat strips on a circular arc, painted ribs, arched end walls); `wall` part; `roof.paint.dormer.faces_deg`; `dossier_lib.aerial_ring_color` (the aerial inside any traced ring, recomputed by the dossier tests from the cached tiles).
- **Spots:** four 500 m spots, all pass alignment (09) and the QA scan (18).
- **Review:** `output/landmarks/review_sheds_walls_rows/sheds_walls_rows_sheet.jpg`.
- **Reference photo:** Stephen picked Carol M. Highsmith's 1990s photo of the Market Street front (public domain, Library of Congress LCCN 2011633558, via Wikimedia Commons) as the Reading Terminal's primary reference, replacing the HABS market-interior shot on the review sheet. Saved as `data/landmarks/refs/reading_terminal/3_wikimedia_commons.jpg` (3,840 px Commons rendering of the TIFF).
- **Drawing:** Stephen's go, Nov. 28: 52 frames, about $0.57 (estimate). Log `output/landmarks/draw_sheds_walls_rows.log`. Results (seam, flat share, invented color, max shift, invented water blobs): Reading Terminal 1.076, 0.485, 0.28%, 0 px, 2 (repaired); Convention Center 1.122, 0.503, 0.10%, 1 px, 0; Eastern State 1.168, 0.416, 0.01%, 0 px, 0; Elfreth's Alley 1.166, 0.548, 0.02%, 0 px, 0. The Reading Terminal's 0.28% invented color is the highest of Phase 3 so far (batch 2's worst was 0.25%). The drawing greened Eastern State's yards, which the render shows as dirt and gravel from the aerial. Sheet: `output/landmarks/review_sheds_walls_rows/sheds_walls_rows_drawn.jpg`.
- **Checks:** 1,122 tests pass, 78 skipped (inertia deselected).

## 2026-11-28: v19 landmarks, batch "steeples_churches" built and drawn

- **The ten:** Independence Hall, Carpenters' Hall, Christ Church, the Cathedral Basilica, College Hall, the Fisher Fine Arts Library, Barbelin Hall, Gloria Dei, the Baptist Temple and Old St. Joseph's.
- **Research:** five parallel passes; notes `research_batch3_*.md` in the session notes. Measured drawings with written dimensions: Independence Hall (HABS PA-1430, every steeple level), Christ Church (HABS PA-1071) and Gloria Dei (HABS PA-120). The rest rely on secondary figures, public-domain photos and the LiDAR, each labeled.
- **Dossiers:** written by four forked sessions from the notes, then checked here. Each model reaches its recorded top within 0.3 m (Independence Hall 51.03 m, the HABS spire tip; Christ Church 196 ft; the Cathedral 209 ft).
  - Christ Church's written stages total about 205 ft against the published 196 ft: the written chain reaches 180.5 ft at the finial, and above it the ball, vane and mitre are a rod the published figure likely stops partway up.
  - College Hall is modeled as it stands, without its lost towers.
  - Barbelin Hall uses SJU's 150 ft for its pinnacle tips (the LiDAR misses thin tips) and the LiDAR for its body.
- **Index fix:** Old St. Joseph's point moved to the church (OSM 338216569, L&I 326497), off a house 35 m south across Willings Alley (`coord_override`). Its spot keeps the first bounding box, since the raw data had been fetched for it; the church sits well inside.
- **Spots:** ten 500 m spots fetched, built and rendered; all pass alignment (09) and the QA scan (18). Spot heights were set from real neighbors: the 2022 LiDAR holds crane-like artifacts (about 150-187 m over 14 m buildings) near Independence Hall, College Hall and the Cathedral.
- **Toolkit:**
  - Spires: `cone` takes `sides` and `face_deg`; a frustum to a point is a clean spire. Octagonal stages are blocks on `dossier_lib.ngon_at` outlines. Facade paint draws `clock` dials.
  - A gable with `run_m` stops at a flat deck, its ends trapezoids (Independence Hall).
  - **Bug fixed:** parapets were drawn as zero-depth slabs, which the box builder dropped, so none had ever appeared (the Union League's balustrade, Franklin, the Parkway library, Rodin). They are now thin walls on the eave. The drawn spots pick this up at their next build; they were not redrawn.
  - `dossier_lib.ground_of`: the LiDAR helpers take the ground of the outline they're given, not always the one at the index point (the Comcast Technology Center's cooling-tower box moved about 0.15 m).
- **Review:** `output/landmarks/review_steeples_churches/` (`steeples_churches_sheet_1.jpg` and `_2.jpg`).
- **Fixes after Stephen's review ("Fix Barbelin and Gloria Dei, then draw the batch"):**
  - **Barbelin Hall:** the tower read as a plain block. It now has a 9.8 m schist shaft with four corner buttresses (11.3 m overall), a limestone string course, the belfry stage to the LiDAR's 33.2 m deck, a parapet with merlons to the 122 ft crown, octagonal corner pinnacles to SJU's 150 ft and smaller pinnacles mid-face, all from the public-domain Wallace photo (sizes estimated at the 1 m drawing rule).
  - **Gloria Dei:** the roof came from a patch of the north vestry's roof in deep shade and drew near-black; it is now the aerial's color from above. The brick is sampled over the whole sunlit tower face. It stays gray-brown, because the Flemish bond's black glazed headers make it read that way; my review note that today's photos show darker red-brown brick was wrong.
- **Drawing:** run `qwen_joint_light8_lm` (`52_landmark_pilot.py --batch steeples_churches --no-base --go`), 121 frames, about $1.33 (estimate).
  - Quality: seams 0.89-1.18, invented color 0.13% or less, registration shift 1 px at most. The water repair found and fixed 12 invented-water blobs (College Hall 1, Fisher 4, Barbelin 4, the Cathedral 3).
  - Every steeple, dome and tower survived the drawing, including Barbelin's crenellated crown and pinnacles. The drawing added three small boxes on the Baptist Temple's roof (research notes mention unidentified raised features on its ridge, not modeled). Old St. Joseph's stays mostly hidden behind its courtyard neighbors, and trees partly cover Gloria Dei.
  - Review: `output/landmarks/review_steeples_churches/` (`steeples_churches_drawn_1.jpg` and `_2.jpg`: render, drawing, reference).
- **Checks:** 1,090 tests pass, 70 skipped (inertia deselected).

## 2026-11-28: v19 landmarks, the classical batch's weak spots fixed; batch "towers_blocks" drawn

Stephen: "Fix the three weak spots then move on."

**Fixes (renders, then redraws on that go)**
- **Franklin Institute:**
  - The hall block over the Memorial had landed on the west side, over the Mandell Center's round theater, because of a sign slip in the builder (`rect_in` shifts along +u; the east front lay along -v). It now stands behind the east portico.
  - The camera sees the 1990 and 2014 additions. New research (`research_franklin_additions.md`): the Karabots Pavilion's galleries are windowless and clad in the original's limestone. Their walls now get coursing lines and a base instead of a blank face, which the drawing had filled with a window grid. The Shimmer Wall isn't drawn: no dimensions or position were found.
- **Merchants' Exchange:** one distance-field hip over the curved outline shaded in patches, and the drawing copied them. It is now an exact hipped roof over the rectangle west of the half-round plus a cone over the half-round, rising to the lantern.
- **Founder's Hall (Girard College):** the model drew a 2.5 m roof rise because it mixed HABS's cornice (above the steps' base) with the LiDAR ridge (above a ground ring about 3 m higher). The LiDAR's own profile rises 5.6 m, about 13°, as the HABS drawing shows. The ridge is now the cornice plus that rise, about 108 ft, with ridge and pediment shadow lines.
- **Redraws:** run `qwen_joint_light8_lm_fix` (all three, 36 frames) and `_fix2` (Girard after the pitch fix, 12 frames). Modal's own estimates total about $0.64.
  - Franklin: the window grid is gone and the hall block is in place.
  - Merchants: a clean hip and cone.
  - Girard: the paint-only fix changed nothing; with the corrected pitch the gable, ridge and south pediment read, and the rooftop boxes are gone.
  - Quality is unchanged: seams 0.98-1.07, invented color 0.12% or less, registration shift 0 px.
  - Review: `output/landmarks/review_classical/` (`51_landmark_review.py --batch classical --tag fix`) and `classical_fix_compare.jpg`.

**Batch "towers_blocks" (renders only, for Stephen's review)**
- **The ten:** PSFS, the Comcast Center, the Comcast Technology Center, the Divine Lorraine, the Union League, the Academy of Natural Sciences, PAFA, Wanamaker's, the Penn Museum and Lit Brothers.
- **Research:** five parallel passes; the notes are `research_batch2_*.md` in the session notes. Every URL in the builders was checked against the notes or the manifest; two I had typed from memory (PSFS's NHL nomination and a Penn Museum page) were wrong and were replaced.
- **How the shapes were set:**
  - **Towers:** OSM building:parts, whose heights match the published figures and the LiDAR. The Comcast Technology Center's cooling-tower box and glass blades were placed from the LiDAR cells above 290 m and 320 m.
  - **Divine Lorraine:** the light court and its two giant arches, scaled from a HABS photo; the wing penthouses from a LiDAR profile; the 2000 rooftop sign.
  - **Union League:** the Trumbauer annex from the NRHP plan sizes and the 2021 submission's 95 ft; the Fraser house from a HABS photo and the LiDAR. The 2021 rooftop dining addition doesn't show in the 2022 LiDAR, so it isn't drawn.
  - **Penn Museum:** no published heights, so its wings are LiDAR height tiers. The Harrison Rotunda's drum, roof and lantern come from the LiDAR rings around its center.
  - **PAFA, the Academy, Wanamaker's and Lit Brothers:** written in parallel by two forked sessions from the same notes, with every URL checked afterward.
- **Index fixes:** PAFA's point moved to the 1876 Furness building, off the Hamilton Building; the Union League's moved to the League, off the Stock Exchange (`coord_override`).
- **Spots:** ten 500 m spots, fetched, built and rendered; all pass alignment (09) and the QA scan (18). `53_landmark_spot.py --top` keeps taller neighbors inside the frames.
- **First-render fixes:**
  - PSFS's sign outline is a U, so both panels were lettered. Now only the west panel carries the letters.
  - PSFS's spine took OSM's light blue-gray. It is now near-black, as the NHL nomination's black glazed brick.
  - Mansards' flat tops took the slate color. They now take the roof's (`top_color`).
- **Review:** `output/landmarks/review_towers_blocks/` (`index.html`, `towers_blocks_sheet_1.jpg` and `_2.jpg`). Each row shows the v18 map, the render and the reference photo.
- **Checks:** 1,017 tests pass, 50 skipped (inertia deselected).

**Batch "towers_blocks" drawn**
- Stephen: "the roofs don't look great yet on a few of the more classic style ones, but if that gets fixed in drawing you can move ahead."
- **First drawings:** run `qwen_joint_light8_lm` (`52_landmark_pilot.py --batch towers_blocks --no-base --go`), 135 frames, about $1.48 (Modal's estimate). The towers, the Divine Lorraine, Wanamaker's and the Academy's hipped brick wing came through. The drawing didn't fix two roofs: the Union League's mansard drew as a thin slate band, and the Penn Museum's wings as flat slabs.
- **Roof fixes:**
  - **Union League:** painted round-arched dormers on both mansards (`roof.paint.dormer`), at the spacing that fits the documented five across the 15th Street front.
  - **Penn Museum:** the LiDAR tiers had cut each low tile roof into flat stripes. Ten wings are now rectangles traced on the LiDAR in the footprint's axes, with hipped roofs whose eaves and ridges come from each wing's height profile. The south range is a nave (21.8 m eave, 24.8 m ridge) with lean-to aisles (`shed`, 14.6 to 16.1 m). The pieces between the wings stay as tiers.
- **Redraw:** run `qwen_joint_light8_lm_roof`, both spots, 26 frames, about $0.29 (estimate). The dormers and the hipped wings read in the drawings.
- **Quality across the batch:** seams 0.93-1.08, invented color 0.25% or less, registration shift 1 px at most.
- **Review:** `output/landmarks/review_towers_blocks/` (`51_landmark_review.py --batch towers_blocks --tag roof`) and `roof_fix_compare.jpg`.
- **Checks:** 1,021 tests pass, 50 skipped (inertia deselected).

**Toolkit**
- `roof.paint.dormer` (`landmark_parts.dormer_shapes`): painted dormers, frame and opening, spaced along each camera slope between the hips.
- Roof form `shed`: a lean-to plane rising toward a compass bearing, closed by vertical walls.
- `dossier_lib.lidar_axes_grid`, `lidar_wing` and `bearing_across`: trace wings as rectangles in a footprint's own axes and read each one's eaves and ridge off the LiDAR; `lidar_tiers` takes a list of rings to leave out.
- `landmark_parts.hip_rect`: an exact hipped roof over a rectangle; with a short run, a mansard with a flat top.
- `landmark_parts.paint_roof`: ridge, eave and rake (pediment shadow) lines on the slopes and gable ends the camera sees.
- New parts: `roof` (a roof with no walls) and `cone` (a frustum). Blocks take `roof.paint` and `curtain` (the glass curtain-wall shader, as One Liberty's).
- `dossier_lib.lidar_blob` and `square_at`: where a tower's top tiers stand, from the LiDAR cells above a height.
- `51_landmark_review.py --batch <b> --tag <t>` shows a later round of drawings next to the first.
- Facade `text`: block letters from a 3 x 5 font, for signs whose letters are big enough (PSFS).
- `dossier_lib.lidar_tiers`: a footprint split into LiDAR height tiers, for buildings with no published heights.
- A parts list needs no kit code, so dossiers can carry the index's kit names `block_detail` and `mansard`.

## 2026-11-27: v19 landmarks, Phase 3 begun (toolkit and batch "classical", renders only)

Stephen approved the Phase 3 plan (`docs/landmarks_phase3_plan.md`, a copy of the approved plan) for the 39 structures after the pilot.

**Toolkit (3a)**
- **The split:** `src/pixelphilly/landmark_parts.py` now holds the generic geometry and paint, moved out of `landmarks3d.py`. All eight pilot scenes rebuild byte-identical, before and after.
- **Classical parts, tested on synthetic shapes:** `colonnade` (corner columns shared on a peristyle), `arc_colonnade`, `pediment`, `cornice_slab`, `paint_facade` (window rows, bands, pilasters, surrounds) and `tholos`.
- **Parts lists:** `kit_params.parts` describes a structure part by part (block, portico, peristyle, arc, dome, lantern), built by `landmarks3d.build_parts`.
  - The validator checks that color names exist and lets a parts list stand in for the kit's fixed keys.
- **Plan helpers in `scripts/dossiers/dossier_lib.py`:** `rect_in`, `inset`, `axes_m` and `bearing_of`.
- **Scripts:**
  - `scripts/53_landmark_spot.py` writes a spot config; a test shows it reproduces all eight pilot spots.
  - `config/landmarks/batches.json` lists the batches; `52_landmark_pilot.py --batch` and `51_landmark_review.py --batch` read it.
  - The driver tells you which spot configs are missing.
- **Tests:** the generic kit tests now run on every dossier.

**Batch "classical" (3b): eight dossiers built from parts lists**
- **The eight:** 30th Street Station, Franklin Institute, Founder's Hall (Girard College), Parkway Central Library, Rodin Museum, Second Bank, Merchants' Exchange and the Fairmount Water Works.
- **Research:** four parallel research passes. The notes are in the session notes (`research_batch1_*.md`); the sources are listed in `docs/landmarks.md`.
- **Pipeline:** the LiDAR measurement, the spot configs and fetched raw layers, then build, render and alignment. All eight pass 09 and run the QA scan (18).
- **Index fix:** Girard College's index point is corrected to Founder's Hall (`coord_override`).
- **Review:** the review sheet is in `output/landmarks/review_classical/`.
- **Drawn, on Stephen's go:** 96 frames, about $1.06 (estimate), run `qwen_joint_light8_lm`; composites `classical_drawings_1.jpg` and `_2.jpg`.
  - **Quality:** in line with the pilot's (seam 0.89-1.09, invented color 0.2% or less, registration shift 1 px or less).
  - **Kept:** the Second Bank's portico and windows, the library's screen and pavilions, 30th Street's porticos and window strips, Founder's Hall's peristyle, the Merchants' Exchange lantern and the Water Works' pavilions.
  - **Weak spots:**
    - the Franklin Institute's plain addition walls drew with a generic window grid;
    - Founder's Hall's very low gable roof drew as a flat white roof with rooftop boxes;
    - the Merchants' Exchange roof drew patchy.
- **Fixes along the way:**
  - The library's south front is set from the research, not derived from the outline's axis.
  - Merchants' Exchange's marble and glass are labeled picks: its photo shows only shaded faces.
  - The peristyle no longer counts corner columns twice (Founder's Hall: 34, as HABS gives).
- **Checks:**
  - 956 tests pass, 14 skipped, with inertia deselected;
  - `atlas_cityhall_fac` without the flag stays byte-identical.

## 2026-11-27: v19 landmarks, paint redraw and the last three pilots painted

- **Paint redraw (GPU, Stephen approved):** the five painted spots (City Hall, One Liberty, the Linc, Citizens Bank Park, the arena), model variant only, as run `qwen_joint_light8_lm_paint`: 66 frames, about $0.73 (estimate). Each was built, passed alignment (09), was drawn and collected, then repaired (10).
  - The drawings follow the paint, and the quality measures are no worse than the pilot drawings'.
  - The arena's vault draws with some light and dark patches from its roof facets.
- **Review sheet:** `51_landmark_review.py --paint` shows the render the paint drawing was made from, the paint drawing, and each drawing's quality measures.
- **Art Museum (`paint_museum`):** the wing walls the camera sees get a plinth, two window rows, pilasters, a frieze and a projecting cornice slab. Proportions come from the frontal photo (estimates). There is a new `window` color.
- **Boathouse Row (`paint_boathouse`):** eave and rake trim, framed windows, half-timbering and NHL-named dormers. There are new `trim`, `timber` (estimates) and `window` colors.
- **Tacony-Palmyra:** the arch rib is a truss (lower chord and web, estimates from the 1930 photo). The pier arches aren't painted: they're edge-on to the camera.
- **Checks:**
  - 889 tests pass, 14 skipped, with inertia deselected;
  - all three spots pass 09 and run 18;
  - `atlas_cityhall_fac` without the flag is still byte-identical.

## 2026-11-27: v19 landmarks, second detail pass (renders only; nothing drawn)

Stephen's review of the first paint pass:
- One Liberty is acceptable, and the arena is good. Both are unchanged.
- The stadium exteriors are better, but the seats "still look more like abstract art."
- City Hall is better, but the clock tower needs more detail, and the whole building could use more.

- **Stadium stands (`stand_layout`, `fit_decks`):** rows are offsets of a rounded convex base instead of the jagged LiDAR field outline, which made them wobble in plan.
  - **Profiles and decks:** each side of the bowl climbs one median profile, fit to flat decks and vertical fronts. The sides blend near the corners.
  - **Seats and aisles:** seats are one color with a thin row line every 3 m, instead of 50/50 stripes. Light aisles mark a section every 12 m (estimate).
  - **Fronts:** deck fronts are vertical, and the Linc's tall fronts show the suite level.
  - **New colors, from the reference photos:**
    - the Linc: `aisle` and `suite_level`;
    - Citizens Bank Park: `deck_front` and `aisle`.
  - `stand_rays` is replaced by `stand_layout`.
- **City Hall tower (`build_tower`, `build_penn`, `paint_tower`; dossier `kit_params.tower_detail`):**
  - three stepped marble stages under projecting cornices, with balconies;
  - the stages' windows, piers, medallions and paired columns;
  - the light metal clock story with chamfered corners, columns, dial hands and hood;
  - the four eagles and four 24 ft corner groups;
  - the dome with louvered panels and round windows, the collar and pedestal;
  - Penn as a figure built from the Turner booklet's sizes.

  The sources are the Turner booklet, the HABS PA-1530 data pages and HABS photos 22 and 8, with photo-scaled sizes labeled as estimates. The new `tower_metal` color comes from the Commons Broad Street photo (CC BY 4.0).
- **City Hall main block:**
  - geometry: projecting cornice and string-course slabs, and pavilion columns on the camera-facing fronts;
  - paint: window surrounds, wing pilasters, mansard trim, porthole dormers and courtyard windows;
  - **Roof streaks fixed:** `roof_field(fill=)` and `split_flat` give a clean light flat top inside the slate mansard. The old light streaks were long tilted triangles spanning the flat roof.
- **Research corrections, recorded in the dossier:**
  - the figure groups are early settlers and Lenape figures (HABS), not the booklet's "four quarters of the earth";
  - the dome octagon is 56 ft in the booklet and 50 ft in HABS (we keep 56 ft);
  - the dials read dark by day, with bronze hands.
- **Checks:**
  - 886 tests pass, 14 skipped, with inertia deselected;
  - City Hall, the Linc and Citizens Bank Park pass alignment (09) and run the QA scan (18);
  - `atlas_cityhall_fac` without the flag rebuilds byte-identical;
  - City Hall's scene is 2.4 MB.

## 2026-11-27: v19 landmarks, bespoke paint (renders only; nothing drawn)

Stephen's review of the pilot drawings:
- City Hall's shape is OK, but it needs its ornate architecture painted on.
- One Liberty's shape is good, but it should be a glass building.
- The stadiums don't look great.

The drawing model draws only what the render shows, so each landmark now paints its own detail into the render. The method is in `docs/landmarks.md`, "Painted detail."

- **Paint layer (`landmarks3d.py`):** wall and slope planes, rectangle, arch and gable shapes, bays, and camera-facing culling. Painted shapes are layered so they don't z-fight. `render.js` is unchanged.
- **City Hall:** granite base, window openings per bay (arched on the wings, with mezzanines on the curtains), entrance arches, cornice and shadow lines, and dormers on the mansard. The pavilions are rebuilt as marble to the booklet's attic line with a steep mansard and dormer above. The tower gets arched openings.
  - New sourced dims from the Turner booklet: story heights, pavilion third story and attics, arch size.
  - Sizes from HABS photo 22 are labeled estimates. HABS has no measured drawings of City Hall.
- **One Liberty:** a glass curtain wall on the shaft (the existing shader, with the measured glass color, a derived floor height, an estimated module and a labeled mullion color), and floor lines on the crown.
- **Stadiums:**
  - The stands are one raked surface with seat-row stripes, rows parallel to the field.
  - Deck fronts are fascia-colored and the Linc's canopies are the top of the rake.
  - The back of the stands and the concourse blocks get the exterior pattern: X-braced panels at the Linc, brick bays with paired windows at Citizens Bank Park.
- **Arena:** the roof is vaulted on its measured LiDAR outline (new `dome_stats` `outline_local` and dims `roof_outline`), replacing the rectangular barrel, with a light brow band.
- **Tools:**
  - `51_landmark_review.py --paint` builds a renders-only before/after sheet (`output/landmarks/paint_review/`).
  - `52_landmark_pilot.py --tag` names a second round of drawings. The plan for the five changed spots is 66 frames, about $0.73 of GPU time (estimate), not started.
- **Not done:** the Art Museum's stone color and west colonnade (next).
- **Checks:**
  - Tests: 874 pass (inertia excluded).
  - All five spots pass `09_check_alignment.py`, and `18_qa_scan.py` runs on each.
  - A spot without the flag rebuilds byte-identical.

## 2026-11-26: v19 landmarks, Phase 2 pilot drawings (results)

Stephen started the pilot (`scripts/52_landmark_pilot.py --go`). There were 16 drawings, each of the eight spots without and with its model, at 0.2 m/px with the map's settings. GPU time was about $2.96 (the runs' own estimates; the plan said about $3). All builds passed alignment, and every drawing was collected and water-repaired. Review sheet: `output/landmarks/pilot_review/index.html`; measures in `measures.json`.

- **Better with the model:**
  - City Hall: tower, clock dial, dome and pavilions; the baseline's invented courtyard water is gone.
  - One Liberty: gabled crown and spire, which the baseline lacked.
  - The Linc: a football field instead of the baseline's soccer field, plus the bowl and canopies. The drawing still adds some windows on its outer walls.
  - Boathouse Row: peaked houses instead of boxy brick blocks.
  - The Tacony-Palmyra: the arch, absent from the baseline.
- **Not better:**
  - Citizens Bank Park: the flat blue-topped tiers draw as rooftops on brick buildings, and the baseline's LiDAR stands look more like a ballpark.
  - The arena: the model's rectangular barrel draws as a hangar; the baseline's oval dome is closer to the building's oval plan.
  - The Art Museum: the pitched tile roofs come through, but the drawing makes the walls brown brick with window grids, and the portico doesn't read.
- **Quality measures, with the model vs. without:** border seam, flat share, invented color and registration shift are within a few hundredths at every spot. Seams are lower with the model at City Hall, One Liberty, the arena and the Art Museum, and higher at the Linc, Citizens Bank Park and the Tacony-Palmyra. Invented-water blobs left after the repair: City Hall 3 vs. 2, the Linc 2 vs. 0, the arena 0 vs. 1. The Tacony-Palmyra's "max shift" (486 and 507 px) is the shift estimator failing on frames that are almost all water, in both versions, not a misregistration.

## 2026-11-26: v19 landmarks, Phase 2 tooling (drawing runs not started)

Stephen reviewed the Phase 1 renders ("those look good"). The drawing runs are his to start (GPU); everything up to them is ready and tested.

- **`PP_LANDMARKS3D=off`:** turns every landmark hook off (`landmarks3d.active_slugs`). It's for same-spot, same-scale baseline drawings without a second config. Tested; `10_repaint_water.py` handles it.
- **New `scripts/52_landmark_pilot.py`:** draws each pilot spot without and with its model. The steps are build, render, alignment gate, drawing, collect and water repair, with the map's settings. All spots move through each phase together; the driver is resumable and never launches a drawing twice. Without `--go` it prints the plan and the estimate: 234 frames, about $2.57 of GPU time.
- **New `scripts/51_landmark_review.py`:** the Phase 2 review sheet (`output/landmarks/pilot_review/`). Per landmark: v18, the model render, baseline and model drawings on the same ground, the reference photo, the landmark QA and the scale test's quality measures.
- **Dossier builders** moved into `scripts/dossiers/` (see the Phase 1 entry).
- **Tests:** 862 pass, excluding `tests/test_inertia.py`.

## 2026-11-26: v19 landmarks, Phase 1 (the framework and the pilot kits)

The eight pilot landmarks now build as hand-made 3D models from their dossiers, with no window grids, behind a config flag. Nothing changes without the flag: `atlas_cityhall_fac` rebuilds byte-identical (scene, QA, ground texture). No drawing run yet; that's Phase 2.

- **New `src/pixelphilly/landmarks3d.py`:**
  - **Loading:** a dossier is loaded and checked (refused if it fails the schema).
  - **Primitives:** `roof_field` gives a pitched roof over any outline, holes included: mansards, hips and ridges from one height-from-edge rule. The others are `rect`, `ngon`, `pyramid`, `gable`, `dome`, `disc` (painted details) and `parabola`.
  - **Kits:** seven, listed in `docs/landmarks.md`.
  - **`replace()`:** removes the listed L&I footprints' parts and anything at least half inside the model.
  - **Ground decal:** `paint_field` draws the NFL field lines.
  - **Repaint protection:** `landmark_zones`.
  - **QA:** `landmark_fit`.
- **Pipeline (all gated on `"landmarks3d"`):**
  - `05_build_scene.py`: `add_landmarks` after the bridge structures, `landmark_ground` beside the bridge-deck paint, in both the single and tiled paths.
  - `09_check_alignment.py`: tubes are now projected (centerline widened by the radius). The renderer already drew them in the mask, so bridge cables were counted as render-only pixels until now.
  - `10_repaint_water.py`: unions the landmark zones with the bridge zones.
- **Measurement fixes found on the way (`landmark_dossier.py`, `50_landmark_measure.py`):**
  - The bowl and roof axes now point along the reported bearing. Before, a profile's `pos` end could point either way, and the Linc's ends were swapped.
  - Profiles use the 95th percentile per bin instead of the maximum.
  - `bowl_stats` adds the field's own outline and a stand table by distance band and compass sector. Citizens Bank Park's field isn't a rectangle, and the first model, built from a rectangle and four axis profiles, lost the seats behind home plate.
- **Dossiers:** new values the kits need, each a measurement or a labeled estimate with a reason:
  - City Hall: mansard run.
  - One Liberty: gable orientation and mast thickness.
  - The ballpark and the Linc: the field outline and stand table.
  - The arena: replace only under the roof.
  - The Art Museum: roof run, portico placement and size, pediment slope.
  - The Tacony-Palmyra: deck axis, deck thickness, pier positions and sizes, rib, hanger and truss sizes, truss and bascule placement.
  - The rebuilds also keep the earlier hand edits: the spot-check notes and the Tacony-Palmyra's photo colors.
- **Verification spots:** `config/atlas_lm_<slug>.json` (8), 500 m boxes (900 m for the bridge) at 0.2 m/px, raw data fetched under the new names. All eight build, render and pass `09` (tubes included) and `18`. The landmark fit rms runs from 6.2 m (Boathouse Row) to 15.8 m (City Hall), with One Liberty at 56.6 m (open question: OSM's shaft parts leave a strip at base height). Review sheet: `output/landmarks/phase1_review/index.html`.
- **Not placed yet** (positions not in the dossiers): the Linc's video boards; Citizens Bank Park's light towers, scoreboard and Liberty Bell; the Art Museum's west and wing porticos; the Tacony-Palmyra's approach piers past the placed spans. The bascule is drawn closed.
- **Dossier builders in the repo:** `scripts/dossiers/<slug>.py` and `dossier_lib.py`, moved from a scratch folder. Rerunning all eight reproduces the dossiers byte for byte; a test checks that every dossier has its builder.
- **Tests (written first):** new `tests/test_landmarks3d.py` (primitives, `replace`, the no-op, every kit on its real dossier, the decal, zones, the fit, the stand table); 3 more test functions (7 cases) in `tests/test_landmark_dossiers.py` (axis direction, spikes, outline and table); 1 in `tests/test_alignment.py` (tubes). 860 pass, excluding `tests/test_inertia.py`.

## 2026-11-26: reference photos for the four named bridges

The automatic Commons picks for the Tacony-Palmyra, Betsy Ross, Girard Point and Platt bridges were unreviewed, and two showed other subjects. A search of Commons (categories, subcategories and full-text search) and the Library of Congress, with the project's license rule (public domain, CC0, CC BY), found 33 candidates. They are on a contact sheet, `output/landmarks/bridge_photo_candidates/index.html`, with notes. The LoC had none for these bridges, and most Commons photos of them are CC BY-SA, which the rule excludes (50 of 69 files for the Tacony-Palmyra).

- **Stephen's picks, recorded in `data/landmarks/manifest.json`:**
  - Tacony-Palmyra: primary is a 1930 black-and-white photo (Philip B. Wallace, public domain); backup is a 1928 construction aerial (CC0). Status `weak`: shape only, no license-OK color photo.
  - Betsy Ross: primary is a 2007 side view (CC0); backup is a July 2024 view (CC BY 4.0, SnowFire).
  - Girard Point: primary is a 2010 close oblique (public domain), which shows the old green paint; backup is a 2015 deck view (CC BY 2.0, jaymarable), which shows the current blue.
  - Platt: primary is a 2010 side view of the truss span (public domain); backup is a 2010 deck view (CC BY 2.0, Michael Murphy).
- **How they were recorded:** new photos carry `added_by`, so a rebuild of the manifest keeps them; the script's earlier candidates are marked reviewed with a reason. Only these four entries changed. `index.json` was regenerated: only those four `manifest_status` values changed.
- **One CC BY-SA exception (Stephen, same day):** no license-OK color photo of the Tacony-Palmyra exists, so Stephen allowed one CC BY-SA photo as a color reference only: Mr. Matté's Aug. 2022 view from the Pennsylvania shore (CC BY-SA 4.0), taken after the 2018-19 repaint. It is in the manifest with `pick: "color"` and a `license_exception` note; it isn't shown, redistributed or given to the drawing model.
- **Tacony-Palmyra dossier:** the steel (pale green, 120, 158, 155 sunlit), shaded steel and stone-pier colors are now read from that photo instead of estimated; both photos are credited.

## 2026-11-26: landmark dossiers for the pilot eight (v19 landmarks, phase 0 step 4)

Each modeled structure now gets a dossier, `config/landmarks/<slug>.json`, holding everything its 3D model needs: the footprint it replaces, every dimension, colors and the kit's parameters. Every number has an `https://` source or is marked an estimate with a reason, the rule the v18 bridges follow. This first pass covers the eight Phase 2 pilot structures: City Hall, One Liberty Place, Lincoln Financial Field, Citizens Bank Park, Xfinity Mobile Arena, the Art Museum, Boathouse Row and the Tacony-Palmyra Bridge. Format and per-structure sources: new `docs/landmarks.md`.

- **Validator, `src/pixelphilly/landmark_dossier.py` (new):**
  - `check()` rejects any bare number in `dims` or `kit_params`, a source that isn't a URL, an estimate without a reason, a kit that doesn't match `index.json`, a footprint that is open, invalid or more than 150 m from the landmark (800 m for bridges), a missing required value per kit (`KIT_REQUIRED`) and a `kit_params` name that doesn't match a `dims` key.
  - `BRIDGE_KITS` replaces the hard-coded `("bridge_tbd", "suspension")` tests in `scripts/04s_fetch_landmark_osm.py` and `scripts/49_landmark_index.py`, so a bridge with a settled kit keeps its wider OSM radius and review crop.
- **Measuring, `scripts/50_landmark_measure.py` (new):** for every L&I footprint and OSM outline near a structure, it records heights above ground on the 2022 LiDAR grid and the roof color in the 2024 aerial. It also measures the bowl's field rectangle, stand heights by sector and the rake for stadiums (`bowl_stats`), the roof's size, eave, crown and curve for the arena (`dome_stats`), and height profiles along OSM bridge ways for bridges. The output goes to `output/landmarks/measure/<slug>.json`. The Tacony-Palmyra is measured on the `lower_northeast` grid, because `east_riverfront`'s grid stops at -75.045.
- **Findings that shaped the dossiers:**
  - None of the pilot eight has HABS/HAER measured drawings.
  - The OSM fetch has no Linc or ballpark shapes, so their heights are measured.
  - City Hall's LiDAR tower top is 166.7 m against 548 ft (167.0 m) published, but its pavilion roof peaks are about 10 m above the Turner booklet's pavilion heights; both are recorded.
  - One Liberty's OSM parts give the setback heights; the LiDAR misses the mast.
  - The Linc's field is about 1 m below the street, with 52 m sideline canopies and lower open ends.
  - The arena roof is a barrel vault, 143.7 by 114.4 m, 37.4 m at the crown.
  - The Tacony-Palmyra arch rises 36.0 m above its deck. Its span is 558 ft or 523 ft depending on the secondary source, and OSM and the LiDAR fit 551-558 ft.
- **Kit change:** Tacony-Palmyra moved from `bridge_tbd` to a new `arch_bascule` kit in `selection.json`; `index.json` was regenerated, and only that field changed.
- **Colors:**
  - Read from license-checked reference photos (file and pixel box recorded) or from the aerial (outline recorded); the tests recompute both.
  - Colors nobody published, such as the Tacony-Palmyra's paint, are estimates. Both of its manifest photos show other subjects.
- **Open questions** are listed in each dossier's `review`, including:
  - #1 Plaisted Hall has no outline near Boathouse Row.
  - The Art Museum's column size is an estimate.
  - The Art Museum's L&I outline is 172.6 m across against a 640 ft corridor.
  - City Hall's clock diameter needs checking against the NHL nomination scan.
  - The bascule's position is not settled.
- **Docs:** `docs/landmarks.md` (new), `data/README.md` (dossiers and the measurement output), `docs/landmarks_plan.md` (the review script is now `51_landmark_review.py`).
- **Tests (written first):** new `tests/test_landmark_dossiers.py`, 36 in all: the validator on synthetic dossiers, `bowl_stats` and `dome_stats` on synthetic grids, the helpers, and every real dossier (schema plus color reproduction).

## 2026-11-26: landmark list cut to 47; bridge sources

Stephen reviewed the bridge list: the Ben Franklin and Walt Whitman bridges need no work (already kit `suspension`, done in v18), and minor Schuylkill crossings can be skipped, especially without reference photos. He approved the cut below.

- **Cut, `config/landmarks/selection.json`:** nine Schuylkill crossings moved to a new `dropped` list, each with the date and reason: South Street (HAER `pa3628` shows the 1923 bridge, since replaced), Girard Avenue and Chestnut Street (HAER records made in 1933 or later, not confirmed to show today's bridges), and Market, Walnut, Spring Garden, Passyunk Avenue, Gray's Ferry and Columbia Railroad (no reference photos). `index.json` is now 51 entries, 47 to model. Kept: Betsy Ross, Tacony-Palmyra, Girard Point and Platt (named by Stephen), plus Falls, Strawberry Mansion, University Avenue and the Connecting Railway bridge, which have HAER photos of the current structures.
- **Reference photos for the four named bridges:** added to `LANDMARKS` in `scripts/19_landmark_refs.py` and to the `manifest` side of `selection.json`, so the photo pass covers them (`--only`; the other 40 manifest entries are unchanged). Commons photos were found for all four, unreviewed. The automatic picks for Tacony-Palmyra and Betsy Ross show other subjects (a creek aerial, the Delair Bridge) and need a hand pick. `49_landmark_index.py` now runs the bridge-inventory cross-check for manifest entries too; coordinates, regions and inventory matches for the four are unchanged.
- **`--drawings` reads `config/landmarks/index.json`,** skipping kits that are not modeled (`suspension`, `context`). Each item now lists its PDFs (`data_pages`: the written report, often with dimensions, and photo captions) and its photo count.
- **Bridge-aware matching:** railroad-led HAER titles ("Connecting Railway, Schuylkill River Bridge, Spanning ...") can carry the bridge's name in the second segment, and "spanning" counts as a location. The bridge runs found three more wrong matches, each now covered by a test: a Walnut Street bridge in Reading, Berks County (titles must now say Philadelphia County), the Walnut Lane Bridge ("street" and "avenue" now count in names), and a railroad "Bridge at West Falls" (name words must appear in order).
- **Result:** 10 of 47 structures have measured drawings (174 sheets, unchanged). No bridge on the list has measured drawings; Falls (`pa0840`, 19 photos), the Connecting Railway bridge (`pa1646`, 17), University Avenue (`pa3674`, 13) and Strawberry Mansion (`pa3696` and `pa0920`, 9) have HAER photos and written reports. 8 uncertain hits are left for review, including the Delair Bridge (`pa3755`) for Betsy Ross.
- **List confirmed:** Stephen confirmed the 47 structures to model the same day (recorded under `review` in `selection.json`). Reference-photo picks for the four bridges in the manifest are still to do.
- **Tests:** 14 more in `tests/test_landmark_drawings.py` (40 in all) and 3 more in `tests/test_landmark_index.py`. 772 pass, excluding `tests/test_inertia.py`.

## 2026-11-26: landmark measured drawings (v19 landmarks, phase 0)

Step 2 of phase 0 in the v19 landmark plan: find the HABS/HAER measured drawings that will supply dimensions for the hand-modeled landmarks.

- **New `--drawings` mode in `scripts/19_landmark_refs.py`:** writes `data/landmarks/drawings.json`. It lists every measured-drawing sheet in each landmark's LoC HABS/HAER items: caption, sheet title (when the caption leads with one), scale (only when the caption states it), largest service JPEG, master TIFF URL (not downloaded), LoC source page and public-domain credit. It downloads no images. The photo pass is unchanged and still skips drawings.
- **LoC search for landmarks without items:** by name, known older names (`SEARCH_ALIASES`, such as "Thirtieth Street Station" and "Philadelphia Exchange") and "Philadelphia". `match_kind()` accepts a hit only when the name leads the title, the next segment is a location rather than a part of the building, and any street number is on the AIS address's block. Other hits are listed under `search` as uncertain. The first real run found three kinds of false match, now covered by tests: a one-word alias ("exchange" matched the Commercial Exchange), numbered parts read as addresses ("350-Ton Hammerhead Crane" at the Navy Yard) and parentheses in titles ("Gloria Dei (Church)").
- **Result:** 10 of 40 landmarks have measured drawings, 174 sheets in all. New items found by search: Second Bank (`pa0875`, 20 sheets), Merchants' Exchange (`pa1045`, 16), Elfreth's Alley (`pa1211`, 19), Fairmount Water Works (`pa0837`, 36), Gloria Dei (`pa0760`, 11), Union League (`pa0938`, 1), plus items with no drawings for 8 other landmarks. 39 uncertain hits are listed for review. 99 of the 174 captions carry a sheet title; none states a scale, so read it from each sheet's title block. City Hall's HABS item (`pa4092`) has no measured drawings.
- **Fix, `mapped_areas()`:** it read `config/*_lidar.json`, so it reported the retired `downtown_lidar` and missed `west_north`, `southwest` and the other regions without the suffix. It now takes the 12 regions from `output/philly/FROZEN_v18.json` (falling back to `tiles/v18/map.json`) and each bbox from `config/<region>.json`. `manifest.json` was not rebuilt, so its `mapped_areas` fields still show the old lookup until the photo pass runs again.
- **Tests (written first):** new `tests/test_landmark_drawings.py` (26 tests, network mocked): drawings kept in `--drawings` mode and excluded from photo refs, scale and sheet-title parsing, no downloads, title matching including the three false matches, and `mapped_areas` returning the v18 regions.
- **Not done:** the new item ids are not added to the `LANDMARKS` table, so the photo pass does not use them yet. The uncertain matches (including the old Franklin Institute on Seventh Street, `pa0696`, with 8 sheets, and a Navy Yard item, `pa3416`, with 3) need review.

## 2026-11-26: v19 landmarks, Phase 0 (list and sources)

Stephen approved the plan in `docs/landmarks_plan.md`: hand-model about 50 landmarks and all the bridges named in the session in 3D, the way v18 modeled the Ben Franklin and Walt Whitman bridges, before any other v19 visual work. It answers Crossing Broad's Nov. 13 criticism of the map: City Hall as a "tiny Empire State Building," One Liberty Place's missing spire, windows on the Linc and a soccer field, the Art Museum as a mall, Boathouse Row as schools, and Tacony-Palmyra's lift span. No region, frozen version or `viewer/` file changed.

- **`config/landmarks/selection.json`** (hand-made): the 40 manifest landmarks plus 20 additions. The additions are Barbelin Hall and Hagan Arena (context only) at Saint Joseph's, the Walt Whitman Bridge, and 17 Delaware and Schuylkill bridges: Betsy Ross, Tacony-Palmyra, Girard Point, Platt, Passyunk Ave, Gray's Ferry, University Ave, South, Walnut, Chestnut, Market, Spring Garden, Girard Ave, Strawberry Mansion, Falls, Columbia Railroad and the Connecting Railway bridge. Each entry carries a proposed kit, and bridge types are left `bridge_tbd` until sources say what they are. Navy Yard is marked context, because it's a district and needs scoping.
- **New `scripts/49_landmark_index.py`:** writes `config/landmarks/index.json` (60 entries, 56 to model; 51 in `south_lidar`, 4 in `north_lidar`, 2 each in `west_north` and `east_riverfront`, 1 in `southwest`) and the review page `output/landmarks/selection/index.html`. Region ownership uses the v18 frame lattice in precedence order. Coordinates come from Wikidata P625 (`raw/landmarks_wikidata_additions.json`), except where a sourced OSM fix is recorded:
  - Barbelin Hall has no Wikidata coordinates.
  - The University Ave Bridge's Wikidata point is 171 m off the bridge.
  - Bridge points match the bridge inventory within 4–97 m (river widths). The Connecting Railway bridge has no Wikidata item; its point is the inventory's rail crossing and needs checking.
- **New `scripts/04s_fetch_landmark_osm.py`:** fetches OSM building parts, towers and bridge shapes around each entry (`raw/landmarks_osm.json`, 5,858 elements; counts in `output/landmarks/osm_parts_summary.json`). City Hall, Independence Hall, PSFS, the Comcast towers, One Liberty Place and Wanamaker's have detailed parts with heights and roof shapes. The three stadiums, the Art Museum and Boathouse Row have none, so they will rely on the LiDAR and published figures. `04g_fetch_osm.py` is unchanged.
- **Tests:** `tests/test_landmark_index.py` (6) and `tests/test_landmark_osm.py` (3).
- The HABS/HAER measured-drawings step (Phase 0, step 2) is proposed as its own session and not done yet.

## 2026-11-25: pixel-scale test (middle scale added Nov. 26)

During the blind review, Stephen found the era pairs hard to tell apart. This test asks whether a finer scale would carry more detail.

- **Configs:** `config/atlas_mayfair_px15.json` and `config/atlas_indhall_px15.json` are the Phase C `_ea` configs at 0.1465 m/px instead of 0.293. Raw data was fetched again under the new names (MANIFEST entries dated Nov. 25). The fetch also downloaded LAS tiles 485, 512 and 513 again (about 4 GB), which earlier pruning had removed. Both spots pass `09_check_alignment.py`, and `18_qa_scan.py` found no new problems.
- **Drawings:** `qwen_joint_light8_px15`, with the same model, LoRA, prompt and seed as Phase C, followed by the water repair. About $0.26 per spot (estimate).
- **New `scripts/48_scale_test.py`:** writes same-ground comparison sheets and the 47 quality measures to `output/scale_test/`.
- **Result:** window grids, roof edges and the front slopes are crisper, and there are no seam, color or registration regressions. Ground breaks into flat patches more often, and one block of roofs got invented color. Results are in section 7 of `docs/building_age_styles.md`.
- **Middle scale, Nov. 26:** `config/atlas_{mayfair,indhall}_px20.json` at 0.2 m/px, run `qwen_joint_light8_px20` (about $0.15 per spot, estimate). This needed no LiDAR download. It keeps most of the building detail with fewer ground problems. `48_scale_test.py` now compares all three scales on the same ground.

## 2026-11-23: building eras pilot, phases 0 to D

Stephen approved the plan in `docs/building_age_plan.md` (from the investigation in `docs/building_age_styles.md`). Everything is behind config flags that are off by default; no region, frozen version or `viewer/` file changed. Results so far are in section 7 of `docs/building_age_styles.md`.

- **Test spots:** eight configs, `config/atlas_{indhall,northeast,passyunk,mayfair}_{eb,ea}.json`. `_eb` is the baseline and `_ea` turns the new options on. Raw data fetched for all eight (MANIFEST entries dated Nov. 23); the LiDAR grids were copied from the matching `_fac` areas (same boxes) and, for Mayfair, from `_eb` to `_ea`.
- **Phase A, `"facade_eras": true`:** `facades.era_of` (OPA code first, year second), four new styles appended to `STYLES`, era palettes, pent-eave (bit 16) and heavy-cornice (bit 32) bands in the render.js facade shader, era QA in the scene's QA file.
- **Phase B, `"front_slopes": [OPA codes]`:** new `src/pixelphilly/roofs.py`; `add_front_slopes` and `facets_in_reach` in `05_build_scene.py`; a `roof_facets` scene key drawn by `render/render.js` and projected by `09_check_alignment.py` (`silhouettes(..., facets)`); `colored()` reads an optional private `_color_polys` so the cut pieces keep the whole footprint's wall color. Refusals are counted by reason in the QA file.
- **Tests (written first):** `tests/test_facades.py` (era cases, a 181-case golden fixture of `facade_spec` output), `tests/test_render_facades.py` (stored render checksums replace the git-HEAD-only comparison as the permanent byte-identical check; era bands paint walls only), new `tests/test_roofs.py` (26 tests: slope geometry, LiDAR staircases, refusals, scene keys, render-vs-projection masks for fronts facing south and north, changes confined to the front roof edge). 691 pass, excluding `tests/test_inertia.py` (another session's viewer work).
- **Drawings:** `qwen_joint_light8_eb`, `qwen_joint_light8_eraA`, `qwen_joint_light8_eraB` and `qwen_joint_light8_eraC` for all four spots, about $2.22 in all (estimate). 57–77% of the slopes' darkening survives the redraw, against near-zero change elsewhere on buildings (section 7 of `docs/building_age_styles.md`).
- **Phase C, `"roof_fit": "lidar"`:** `roofs.roof_pitch` (moved from `scripts/45_roof_forms.py`, outputs byte-identical), `roofs.roof_model` (11 eave-side models, footprint-to-LiDAR registration, robust refits), `roofs.roof_mesh` and `roof3d_building`; a `roof3d` scene record built by `render/render.js` and projected by `09_check_alignment.py`. The Northeast spot fits 80 of 324 pitched roofs; all spots pass alignment. Drawn as `qwen_joint_light8_eraC` (about $0.56, estimate): the drawings follow 65–81% of the render's roof changes, against 1–2% change elsewhere on buildings. Tests: 18 more in `tests/test_roofs.py` (synthetic gables, hips, twin halves, shifted roofs, chimneys and trees, refusals, mesh closure, render-vs-projection masks). 712 pass.
- **Phase D:** new `scripts/47_era_compare.py` (quality checks from `24_style_compare.py`, cue retention per step and by era, a blind review page with 80 buildings, `--score` to unblind) and `tests/test_era_compare.py` (8 tests). The drawings keep 52–92% of each step's render change; no option worsened seams, invented color, registration or invented water. The measures corrected an earlier by-eye call: era walls mostly survive the redraw, except the earliest eras (Georgian and Federal 0.66, 1840–1879 0.46).
- **Fixes along the way:** the plan's slope sat under the roof's top edge, where it would be hidden, so buildings are cut instead. The first Mayfair build cut only 30% of marked parts; finding the street wall on the City outline (simplified at 0.6 m) and taking the strip from the outline raised that to 71%.

## 2026-11-22: map inertia

Stephen relayed a regular feature request: map inertia.

- **What exists:** OpenSeadragon 6.1.1 has inertia ("flick"), on by default for touch only. Turning it on for the mouse worked, but repeated test drags exposed a bug in it. It samples the pointer every 50 ms, takes the glide's direction from the last sample alone and smooths the speed over several. A drag that pauses just before release gets direction 0 (right) with leftover speed, so the map glides backward: 2 of 8 test drags. Touch users have had that glitch all along.
- **`viewer/inertia.js`:** a replacement on OpenSeadragon's drag events. Velocity comes from the last 100 ms of real movement; positions within 2 px of the end count as standing still. No glide if the pointer hadn't moved for 100 ms before release, below 120 px/s, during a pinch, during a touch double-tap-drag zoom or with reduced motion. The glide is velocity x 0.25 s, capped at 1,200 px, eased by the viewer's spring. OpenSeadragon's flick is off everywhere.
- **The pause cutoff:** 50 ms missed quick flicks in testing. The gap between the last move and the release in headless drags was 16–61 ms, so it's 100 ms.
- **Tests:** `tests/test_inertia.py` has 6 unit tests on synthetic samples (written first) plus real mouse drags in the viewer. Five quick drags must all glide forward; five drags with a 200 ms pause and one slow drag must not glide; with reduced motion, none glides.
- **Also checked by hand:** a quick touch swipe glides (180 px swipe, view moved 405 px), and pinches add no drift.

## 2026-11-19: feature promo

Stephen asked for a horizontal and vertical promo of about 15 seconds covering transit, live weather, prints and the full city view.

- **`scripts/43_feature_promo.py`:** renders three segments with the existing promo scripts and joins them with hard cuts (14.6 s):
  1. live transit, 3.6 s: `39_transit_promo.py --cuts 2` (a moving Regional Rail train, then a trolley);
  2. a simulated thunderstorm over Center City, 3 s, labeled "Weather simulated for this preview", then the prints grid into the Rittenhouse preview, 3 s: `42_weather_prints_promo.py --parts storm=3,prints=3`;
  3. a pull-back from Center City to the whole city, 5 s: `29_flyover.py feature_city` (new `config/flyover/feature_city.json` and `feature_city_vertical.json`).
- **`39_transit_promo.py`:** new `--cuts` and `--caption`. It now hides the temperature badge and the weather layer; the real 50°F badge clashed with the simulated storm and sat in the vertical cut's unsafe corner.
- **`42_weather_prints_promo.py`:** new `--parts` (snow, rain, storm, grid, preview, prints, each with an optional length). The storm scene times a lightning strike 1.1 s into its clip through a small hook on the weather canvas (`scheduleStrike`, in `viewer/weather.js`; the site never calls it).
- **Output (not tracked):** `output/flyover/promo_features.mp4` (1920 x 1080, 33 MB) and `promo_features_vertical.mp4` (1080 x 1920, 35 MB). The whole-city pull-back is most of the size: the full map's detail compresses poorly.

## 2026-11-19: night badge fix and thunderstorms

- **Bug (Stephen, Nov. 19, 10:52 p.m.): the badge showed a sun at night.** NWS's latest KPHL report came with no description and no icon URL, so `night` was null and the badge fell back to the sun. The viewer now works out sun or moon from the sun's position at the airport at the current time (`sunIsDown()` in `viewer/weather.js`), so it no longer depends on NWS's icon or on how old the report is. Failing tests were written first (`test_sun_is_down`, `test_badge_night_comes_from_the_clock_not_nws`), then fixed; I made the fix directly rather than through subagents, as it was one function.
- **Thunderstorms (Stephen asked for a weather skin):**
  - **Data:** `live/weather.json` gains `thunder` (any `TS` report, not `VCTS`), in the Worker and the local feed, tested to agree on 10 synthetic cases.
  - **Look:** a darker blue-gray wash, rain as reported, and a jagged pixel lightning bolt with one fork every 6 to 16 seconds, shown for 160 ms, with a soft brightening that fades in about half a second. That's one flash in 6 seconds at most, against WCAG 2.3.1's limit of three a second. Nothing animates with reduced motion. Thunder without rain gets the wash and lightning only.
  - **Badge:** a cloud with a yellow bolt. **Status line:** e.g. "Heavy rain and thunder at Philadelphia International Airport."
  - **Demo:** `?weather=storm`. A 20-second preview is in `output/weather_preview/storm.mp4` (not tracked).
- **The Worker needs a re-paste** for the hosted site to get `thunder`; until then the hosted map shows rain without lightning. The night fix needs only the viewer upload.

## 2026-11-19: weather and prints promo

Stephen asked for horizontal and vertical videos, 10 to 15 seconds, previewing live weather and the neighborhood prints.

- **`scripts/42_weather_prints_promo.py`:** films the local viewer and prints page in headless Chromium at 2x pixel density, with the transit promo's frame-by-frame clock so the snow and rain move smoothly. Four scenes, 14 seconds: snow over Center City (30°F badge), heavy rain over the Ben Franklin Bridge (48°F), the prints grid scrolling, then the Rittenhouse preview.
- **The weather is simulated:** the viewer is fed made-up `weather.json` records, and every weather frame says "Weather simulated for this preview."
- **Vertical cut:** text in the Reels/TikTok safe box (`config/flyover/promo_vertical.json`); the badge is moved inside it.
- **Output (not tracked):** `output/flyover/promo_weather_prints.mp4` (1920 x 1080) and `promo_weather_prints_vertical.mp4` (1080 x 1920).

## 2026-11-19: temperature badge

Stephen asked for the temperature at Philadelphia International Airport in the map's top-right corner, pixelated if possible.

- **Data:** `live/weather.json` gains `temp_c` (NWS's value, unrounded; null when missing or failed quality control) and `night` (from NWS's icon URL), in both the Worker (`worker/septa-live.js`) and the local feed (`scripts/38_live_feed.py`). The Worker needs a re-paste for the hosted badge to appear; until then the hosted file has no `temp_c` and the badge stays hidden.
- **Viewer:** `viewer/weather.js` draws the badge as SVG pixels: a 9 x 9 icon (sun, moon, cloud, rain, snow or fog), the temperature in a hand-made 3 x 5 bitmap font in whole degrees Fahrenheit, and "PHL". It's hidden when there's no fresh reading (2 hours, as for the animation). Top-right on wide screens. Hover text and screen-reader text give the full reading.
- **`?weather=snow` and friends** now still poll for the real temperature; only the animation is forced.
- **Tests:** `tests/test_weather.py` checks the new fields match between Worker and Python (including quality-control rejection and day/night), the icon choice, Fahrenheit rounding (-20.6 C to -5 F), staleness and that the font has every glyph the badge draws. 25 tests pass.
- **Checked** in Chromium in light and dark mode for all six icons, at 1,440 px and 375 px wide.
- **Phones (follow-up):** Stephen found the badge cluttered on phones, where it sat in its own box above the zoom buttons. Of three mockups (above the credits, inside the credits bar, inside the top bar), he chose the top bar. Below 880 px the badge now moves into the bar's title row, with no box, no "PHL" and pixels at two-thirds size. It's on the title line at 375 px and wraps to its own line at 320 px; no sideways scrolling at either. Resizing across 880 px moves it back.

## 2026-11-19: neighborhood prints page

Stephen asked for a separate page with high-quality images of each neighborhood, for prints or desktop wallpaper. He chose a shape cut-out with a small name and address, a phone crop that fills the screen, and these terms: personal use, not for sale. The plan was approved in plan mode.

- **Boundaries:** `data/raw/philadelphia-neighborhoods.geojson`, 159 neighborhoods from OpenDataPhilly, CC BY 4.0, credit Robert Cheetham. It's recorded in `MANIFEST.json` and `data/README.md`.
  - An earlier file, `phila_nabes.json`, was added by mistake. It's kept but unused, and the pilot made from it was deleted.
  - The file's own `Shape_Area` is out of date by more than 2% for 9 neighborhoods (e.g. Stadium District, 1.66 listed vs. 2.54 sq mi measured), and null for 1. Areas are measured from the geometry.
- **`src/pixelphilly/neighborhoods.py` and `scripts/41_neighborhood_prints.py`** (written by a subagent; the phone crop is mine): 14 tests in `tests/test_neighborhoods.py`.
- **The cut-out:** the ground inside the boundary.
  - **Buildings:** whole, by the center of their footprint, from the render scenes in `data/processed`, drawn back to front.
  - **Trees:** by their trunk, capped at 36 px, with a 6 px majority vote.
  - **Why not columns:** the first rule, assigning building pixels by the base of their column, pulled slivers of Market Street towers into Rittenhouse wherever a low roof touched a tower behind it. That rule is now only the fallback. Plain trunk depth striped Chestnut Hill's wooded edge.
  - **Checked** at full size along Market and Broad streets and Chestnut Hill's south edge.
- **Phone:** the whole shape came out small on a tall screen (Fishtown filled about a third of it), so the phone image is a crop of the full map that fills the screen. It's the largest phone-shaped rectangle inside the neighborhood's bounds, centered on its center of mass and never upscaled (`phone_rect`, tested).
- **Build:** 159 neighborhoods in 24.6 minutes, 2.03 GB in all, peak memory 5.5 GB.
  - No neighborhood is cut by the map edge or at the top of its work window, and all used the scene footprints.
  - At 300 dpi, 90 prints are at least 18 inches on the long side, 27 at least 36 inches. The smallest, Woodland Terrace, is 1,539 x 1,649 px.
- **`viewer/neighborhoods.html`, `.css`, `.js`:**
  - one card per neighborhood (thumbnail, area in AP style, three downloads with pixel size and MB), A–Z, with a filter;
  - the about page's tokens and dark mode; no sideways scrolling at 320 px;
  - all 636 links checked locally.
  - Linked from the map's credits and the about page, which also lists the boundaries among its sources.
- **Follow-ups (Stephen, Nov. 19):**
  - A small "Neighborhood prints" link now sits next to the title in the map's top bar.
  - Clicking a thumbnail opens a larger preview in a modal dialog, with the downloads. Escape, the close button, a click on the picture or a click outside closes it, and focus returns to the thumbnail.
  - The preview is a new `preview.webp`: 1,920 x 1,080, from the desktop image, 29.2 MB for all 159. Make it alone with `--previews`.
  - The "AI-generated illustration" flag was dropped from the page's top.

## 2026-11-19: v17 taken off the hosted bucket

- **Why:** the R2 bucket held 9.4 GB of its free 10 GB: v18 and v17 at 4.66 GB each. The neighborhood prints will add an estimated 1.9 GB. Stephen chose to take v17 off the bucket rather than pay about 2 cents a month or shrink the prints.
- **Checked first:** `rclone check` showed all 37,684 hosted v17 files match the local frozen copy. The other 37,683 local files are the photo layer, which was never hosted. Then `rclone purge` removed `output/philly/tiles/v17` from the bucket. The bucket is now 4.75 GB. Local v17 is unchanged (75,367 files) and can be uploaded again any time.
- **Viewer:** a version that isn't served (`?v=v17` on the hosted site, or any version that doesn't exist) now opens the current map with a note in the status line, "That map version (philly v17) isn't available here, so this is the current map," instead of a blank page. Locally every version still opens.

## 2026-11-18: live weather

Stephen asked for live weather: "nothing spectacular," an animation when it's raining or snowing, and nothing when it's nice. The plan was approved in plan mode, and he approved the look from preview clips.

- **Data:**
  - The National Weather Service's latest observation at Philadelphia International Airport (KPHL), public domain.
  - The API sends `Access-Control-Allow-Origin: *`, but browsers can't send the User-Agent the service asks clients for, and every visitor would add requests. So the transit Worker fetches it every 5 minutes and writes `live/weather.json`, the way it already does for SEPTA. Stephen chose this.
  - `scripts/38_live_feed.py` does the same locally.
- **Which weather counts:** `weatherKind()` in the Worker and `weather_kind()` in Python read METAR codes.
  - Snow, snow grains and ice pellets are snow. Rain, drizzle and unknown precipitation are rain, including showers, thunderstorms and freezing rain. Both together are mix.
  - Fog, mist, haze, thunder alone, vicinity weather and blowing snow draw nothing.
  - 19 tests run on synthetic codes (`tests/fixtures/weather/present_weather_cases.json`, labeled synthetic). Python and the Worker agree.
- **`viewer/weather.js`:**
  - one canvas over the map, in screen space;
  - 1 px pixel-art rain streaks and 3–4 px snow squares with a dark edge, plus a faint wash;
  - no loop when it's dry, when the tab is hidden or with reduced motion; no lightning;
  - ignores observations more than 2 hours old;
  - `?weather=snow|rain|mix` (with `&intensity=light|heavy`) for demos, `?weather=off`.
  - The status line names the weather while it lasts, and the credits and about page add the National Weather Service.
- **First look, then fixed:** 60–300 particles at 2 px were almost invisible on the busy map. It's now 220, 450 and 850 per 1920 x 1080 window, with bigger flakes, brighter streaks and the wash.
- **Checks:**
  - 60 fps in every mode at 1280 x 800;
  - no pixels drawn with today's clear observation;
  - nothing drawn with reduced motion;
  - preview clips in `output/weather_preview/` (git-ignored).
- **Needs the Worker re-pasted** (README "Live weather"). Until then the viewer finds no weather file and draws nothing.

## 2026-11-18: train physics fixes and a tree mask

Stephen reported trains turning sideways on the track, losing their trailing cars, and odd behavior where they enter Center City by the river. He also asked for a tree mask, since every vehicle was drawn over tree canopy. The plan was approved in plan mode.

**Diagnosis.** I recorded 61 live updates (15 minutes) and replayed them through the real viewer in headless Chromium, 30 times faster than real time, logging every train in view on every frame. Before the fixes, 5,458 of 8,756 train frames (62%) showed a multi-car train as one car, and 4,327 were straight-line moves with no track under them. Causes, each confirmed in the data:
- **Own line only:** trains snapped only to their own line's track. 22.7% of train reports were more than 60 px from it, some 1 to 3 km (through-routed trains, and line labels naming the next line).
- **Too tight:** the 60 px snap distance was too tight for rail (median distance 29 px, 75th percentile 51 px).
- **Changing shapes:** any change of shape, including a line's other direction after a wrong first guess, or a step backward, became a straight-line move. That's drawn as one car facing the move, or north: the sideways trains.
- **Tunnel portal:** the whole train was hidden once its lead car entered a tunnel (the Center City tunnel west of the river).
- **Placeholder:** TrainView reports unlocated trains at one point in Suburban Station.
- **Tunnel gaps:** OSM tunnel data had gaps at underground stations, so a stopped train showed a car between skyscrapers west of Suburban Station.
- **Shapes starting at 30th Street:** six lines' shapes start there, so a train at 30th Street had no track behind it for its trailing cars.
- **A glitch in SEPTA's data:** the Wilmington/Newark shape retraces itself over about 20 m near University City, which split it into 4 pieces.

**Fixes** (each with a failing test first; 27 new tests):
- **`viewer/transit_core.js`:**
  - `snap` takes `maxPx` and `others`: rail uses `RAIL_SNAP_PX` (120) and every line's track, at +15 px for another line.
  - `planMove` projects the start onto a new shape and glides along it. A step backward of up to 40 px holds still. With `track: true` (trains) it never makes a straight-line move.
  - `trackCars` hides tunnel cars one by one.
  - `extendBack` prepends up to 300 m of the track that leads into a shape's start.
  - `isPlaceholder` and `hiddenByTree` are new.
- **`viewer/transit.js`:**
  - loads every rail line at start and extends rail shapes back;
  - drops placeholder reports;
  - skips trains that are off every track;
  - draws trees (below).
- **`worker/septa-live.js` and `scripts/38_live_feed.py`** drop the placeholder; the Python and JavaScript versions still match. The Worker on Cloudflare needs the new code pasted in. The viewer filters the placeholder either way.
- **`src/pixelphilly/transit.py`:**
  - `remove_spikes` removes out-and-back stretches under 50 m before clipping;
  - `fill_tunnel_gaps` treats gaps under 250 m between two tunnel stretches as tunnel.
- **Rebuilt `output/philly/transit/v202611010/`** (same GTFS release):
  - 12 routes lost split pieces from spikes; Wilmington/Newark went from 6 shapes to 2.
  - Tunnel gaps were filled at Jefferson and Suburban on every Regional Rail line, at El and trolley-tunnel stations, and nowhere else. I checked the El gaps against the map: no elevated track is drawn there, and the portals didn't move.
  - El timetable times are unchanged; stop positions moved by at most 0.1 px, from simplifying within the merged tunnel stretches.

**Result** (same 15 minutes, before and after): straight-line train moves went from 4,327 frames to 0, and one-car trains from 5,458 to 200 (2.8%). Every remaining short train is going in or out of a tunnel portal (west of Suburban, south of 30th Street, north of Jefferson), where that's correct. No neighboring cars were more than 45° apart in either run.

**Tree mask.** `scripts/40_build_tree_mask.py` (written by a subagent, with 12 tests in `tests/test_tree_mask.py`) finds the canopy in v18's full-resolution tiles. Trees in the scene's render were only a guide for the image model, which moved some and added many.
- **Color:** saturation and hue alone mixed crowns up with lawns (lawn saturation is about 0.42–0.45, canopy about 0.5). Crowns are a cooler green (red/green 0.4–0.65, lawns 0.7–0.9).
- **Outlines:** every drawn crown has a near-black outline. Seeds by color grow into the crown up to the outline. Outlined regions that are mostly crown green count too. An outline-evidence filter then drops lawn, meadow and turf that touches a crown.
- **Depth:** each canopy pixel stores how far below it its run of canopy ends, plus 4 px of trunk. The viewer hides a car's pixel only when that trunk is at or below the car's ground point, so a bus passes in front of far-side trees and under near-side ones.
- **Output:** `output/philly/overlays/v18/trees/`, 11,770 of 28,188 tiles with canopy, 39 MB, built in about 2.4 minutes.
- **Limits** (a color estimate): some dark or yellow-green crowns are missed or only partly caught, the smallest street trees can be missed, and a few meadow patches beside woods are included. Turf fields and lawns are left out (checked at Franklin Field, Lincoln Financial Field, Rittenhouse Square and the Belmont Plateau ballfields).
- **The viewer** applies trees at 0.3 screen px per map px or closer, one car at a time.

v18 is untouched: 75,367 files in `output/philly/tiles/v18`.

## 2026-11-16: vertical transit promo for TikTok and Reels

Stephen asked for a TikTok/Instagram version of the transit promo.

- **`scripts/39_transit_promo.py --vertical`** renders 1080 x 1920 to `output/flyover/promo_transit_vertical.mp4` (not tracked).
  - **Text:** the address and caption sit in the same safe box as `config/flyover/promo_vertical.json` (top 270 px, right 150, bottom 672, left 65), centered, so the apps' buttons and captions don't cover them.
  - **Scoring and framing:** scenes are scored, and each subject centered, in the open part of that box: under the caption and above the bottom margin. The horizontal cut still uses the middle 60% of the frame, so it's unchanged.
  - **Zoom 2.5** (3 for horizontal): the frame is only 1080 px wide, and a four-car train at zoom 3 is about 1,000 px long.
- **Output:** 10.0 s, 30 fps, 1.7 MB. Four 2.5-second cuts: a four-car Regional Rail train moving through a rail yard (about 85 px across the cut), a trolley, buses at an intersection and a bus on a divided highway. The train's rear car runs past the frame's right edge.
- `--zoom`, `--size` and `--name` still override the defaults.
- **No overlapping vehicles** (Stephen: the first two cuts showed trains and buses on top of each other, a rail yard with two trains side by side and buses stacked at a loop). Scoring now skips any spot where cars of two different vehicles are drawn less than about 10 m apart anywhere in the frame (a bus, the shortest, is 12.2 m long). It checks at the start, middle and end of the clip, on the layer's own clock. This applies to the horizontal cut too.
  - Re-rendered: a Regional Rail train crossing a river bridge, a trolley and buses on two avenues, each alone in its frame. 2.1 MB.
- **No vehicles over trees** (Stephen: the third shot showed a bus on top of a tree). The building masks hide vehicles behind buildings, not trees, so a bus in a curb lane under the map's street trees is drawn over the canopy. The live viewer does this too; only the promo is changed.
  - Each scene is now framed exactly as it will be filmed before it's accepted, then checked at 9 moments across the clip: no overlapping vehicles, and no vehicle over green (tree canopy or grass). The green check hides the transit layer, screenshots the map and rejects a scene when more than a quarter of the pixels within about 2 m of any visible car's center are green.
  - A rejected scene is replaced by the next best of its kind. The train opener is checked inside the retry loop, so if no train is in a clean view the script waits for fresh updates. Each check prints why a scene was rejected.
  - Re-rendered: a Regional Rail train in a rail yard, a trolley on an avenue, a bus by a high-rise and buses on a wide street. One trolley spot was rejected for trees. 2.3 MB.

## 2026-11-14: transit promo video

Stephen asked for a short horizontal promo with the site address and "Now with live SEPTA vehicles," cut from the vehicles in action, with at least one train.

- **`scripts/39_transit_promo.py`** films the real viewer in headless Chromium, with the local server and `38_live_feed.py` running.
  - **Clock:** after two feed updates, it takes over the transit layer's clock (`performance.now`, `Date`, `requestAnimationFrame`) and stops further updates. Each frame advances exactly 1/30 s, so motion is smooth and real-time, never sped up.
  - **Scenes:** it scores one candidate spot per neighborhood with a live vehicle, by how far the visible vehicles near the middle of the frame glide.
  - **A moving Regional Rail train is required and opens the cut.** If none is moving, the script waits for fresh updates and tries again, up to 3 times. Then come the best trolley and bus spots.
  - **Framing:** each scene centers on its main vehicle, all cars included, as it will be halfway through the clip.
  - **What's filmed:** live vehicles only. El trains are timetable positions, so they aren't used to illustrate "live."
  - **Text:** `29_flyover.py`'s `draw_overlays`, with no source line.
- **First cut, zoom 1.6:** the vehicles were about 30 px long, too small to read. Zoom 3 makes a bus about 125 px long.
- **Output:** `output/flyover/promo_transit.mp4` (not tracked): 1920 x 1080, 10.0 s, 30 fps, 1.7 MB. It's four 2.5-second cuts: a four-car Regional Rail train on its tracks, a bus turning a corner, buses on an avenue, and a trolley. A frame-difference check found no vehicle popping in or out within a clip.
- Each run takes about 5 minutes and depends on what SEPTA's vehicles are doing at the time.

## 2026-11-14: live SEPTA transit layer

Stephen asked for live SEPTA buses, rail and the El on the map (Indego skipped for now). The plan was approved in plan mode. This is a viewer layer, so the map image doesn't change, and v18 stays frozen and untouched (new files live in their own folders).

- **Feeds checked first (Nov. 14, 1 p.m., a Saturday).**
  - TransitViewAll: 448 buses and trolleys on 116 routes.
  - TrainView: 24 Regional Rail trains.
  - The El (L1) and the Broad Street Line (B1–B3) were in none of TransitView, GTFS-RT vehicle positions or GTFS-RT trip updates. The earlier check, a Saturday at 6 a.m., found the same. A weekday check is still to do.
  - **So El trains come from SEPTA's timetable and are labeled "scheduled,"** and the Broad Street Line (underground in the city) isn't drawn.
- **`scripts/04r_fetch_transit.py`** downloads two raw files:
  - SEPTA's GTFS release `v202611010` (26.7 MB);
  - 487 OpenStreetMap rail tunnel ways inside the map.
- **`src/pixelphilly/transit.py` + `scripts/35_build_transit.py`** write `output/philly/transit/v202611010/` (1.28 MB in all):
  - 158 routes, 135 of them bus;
  - each route's shapes in map pixels, clipped to the map, simplified to 2 px, with tunnel stretches;
  - the El timetable: 967 trips in 7 repeating patterns, with service days through Feb. 20, 2027;
  - the city line in map px.
  - Duplicate shapes are stored once. Trips on a duplicate point at the copy that was kept: a first build dropped 955 of the 967 El trips this way, and that was fixed before anything used it.
  - Rebuilding gives byte-identical files.
- **Check against the map:** route shapes drawn over v18 crops (Market St at 52nd, Front St, Regional Rail near North Broad) sit on the drawn streets and tracks, within a few meters. Elevated track is drawn flat from the aerial photo, so vehicles at ground level line up with it.
- **`scripts/36_build_occlusion.py`** joins every frame's building mask (`06_render.py --mode mask`) in v18's region order. It writes `output/philly/overlays/v18/`: levels 15–17, 37,039 1-bit PNG tiles, 47 MB, built in 0.4 minutes.
  - It refuses to run unless the canvas size, lattice corner and cells per region match v18 exactly.
  - Overlaying a mask on the illustration showed close alignment, and the El station canopy at 52nd St is correctly not masked.
- **`scripts/37_vehicle_sprites.py`** draws real-size boxes with the map's own camera, in 16 headings each (72 after the fix below), to `output/philly/transit/sprites.png`. Sizes are approximate published dimensions:
  - bus 12.2 m;
  - trolley 15.2 m;
  - El car 16.8 m, six to a train;
  - Silverliner car 25.9 m, two to eight per train, from TrainView's consist, or four.
- **`worker/septa-live.js`** is a Cloudflare Worker on a one-minute cron that polls 4 times, 15 s apart. Each poll:
  - keeps vehicles inside the map;
  - drops reports more than 5 minutes old;
  - maps SEPTA's 998/999 "no estimate" lateness to none;
  - writes `live/vehicles.json` (about 31 KB, 8.6 KB gzipped) to the bucket.
  - **Not deployed yet:** it needs Stephen's Cloudflare dashboard (README "Live transit layer").
  - **`scripts/38_live_feed.py`** is the local stand-in, with the same output.
- **`viewer/transit.js` + `viewer/transit_core.js`** draw the layer on a canvas over the map. It's on by default, with a "Live transit" toggle and a status line.
  - Zoomed out, vehicles were dots in kind colors: 103 of the 135 bus routes are near-black in the GTFS, which disappeared on the map. The dots were later dropped (below).
  - Zoomed in, vehicles are sprites, erased behind buildings with the mask pyramid.
  - Vehicles snap to their route and glide along it between updates.
  - Vehicles in tunnels or outside the city line are hidden.
  - Clicking a visible vehicle shows its route, destination and SEPTA's lateness.
  - The layer is off in the offline copy, on versions other than v18 and with `?live=off`. The transit credit is added in the viewer, because map.json's credits are frozen.
- **Browser checks** (headless Chromium, local feed running):
  - **Hiding behind buildings:** across 5 views, 11 vehicles whose ground point is under a building were hidden, none leaked through, and one rail car beside a building at 0.3 zoom was erased by the half-resolution mask's soft edge.
  - **Motion:** in 40 s across two updates, 37 vehicles moved in steps of 5.8 px median per half second (28 px at most), with no jumps.
  - **Snapping:** a first run left about 23% of vehicles unsnapped; vehicles first seen before their route's shapes loaded were never snapped. Fixed, so a vehicle snaps in place once its shapes arrive. Offline, 93% of bus and trolley reports are within 60 px of a shape. The rest are 100–2,000 px off (layovers, garages, detours) and are drawn as reported.
  - **Frame rate:** 60 fps at 1440 x 900 with 355 dots citywide, and in two closer views.
  - **Clicks:** clicking a vehicle showed "Route 16 bus to 15th-Market, 7 min. late." Clicks now skip vehicles hidden behind buildings.
- **Fix: vehicles looked slanted, and train cars were uneven on curves** (Stephen, after viewing it locally). Failing tests came first: 6 new in `test_transit_viewer.py`, one in `test_vehicle_sprites.py`. Four causes:
  - **Coarse headings.** With 16 sprite headings, a vehicle could be 11° off its street, and Philadelphia's grid doesn't fall on 22.5° steps. Sprites now come in 72 headings (5°) and are picked by compass bearing, so a vehicle is at most 2.5° off. The sheet wraps at 2,048 px and is 98 KB.
  - **Spacing in screen pixels.** Cars were spaced in map pixels, but the camera foreshortens: 1 m is 2.44 to 3.39 px depending on direction (measured from the v18 camera). So cars bunched or spread as the track turned. Layout now happens in ground meters, using the camera's ground-to-pixel matrix, now in `sprites.json`. Each car is its real length plus a 1 m gap along the track. It rests on two trucks (bus axles at 20% and 75% of its length; rail trucks at 15% and 85%, approximate), faces along the line between them and sits at their midpoint (`carLayout`). Glides run at a steady ground speed.
  - **Snapping turned vehicles sideways.** A vehicle hopping a few pixels onto its route faced the hop's direction for a full update. Moves under 30 px no longer turn a vehicle, and a vehicle landing on its route faces along it.
  - **Glides along the route never happened.** An update arriving just before the previous move ended caught the vehicle without its route, so every later move was a straight line (0 of 2,200 moves in one check). Now a position caught mid-move keeps its route (`onRoute`), and the shapes of every route in an update load before its vehicles are placed. After the fix: 1,208 glides along routes against 895 straight moves (off-route vehicles), with no jumps.
  - **Check:** with the page clock pinned to a scheduled El passing (Nov. 16, 1:03 p.m.), the train rounds the Kensington Ave–Front St curve with uniform cars, each turned a little more than the one behind it. The full suite passes (531).
- **No dots when zoomed out** (Stephen: "I just want this to be something people come across, not a driving feature"). Below 0.12 screen px per map px nothing is drawn, and clicks find nothing. Vehicles appear as sprites from there in, where a bus is about 5 px long. Checked headless: 0 vehicles drawn at zoom 0.02 and 0.1, vehicles drawn at 0.3.
- **No "Live transit" button** (Stephen: "fine to lose the button from the bar. It's worth leaving the Septa data update note"). The layer is always on, the status line with SEPTA's update time stays, and `?live=off` still turns it off. `createTransitLayer` takes the button as an option, unused.
- **Deployed (Nov. 14, 3:16–3:25 p.m.).**
  - Stephen created the Worker `pixel-philly-live` in the Cloudflare dashboard (Create application → Start with Hello World!, pasted `worker/septa-live.js`, R2 binding `BUCKET` → `pixel-philly`, cron `* * * * *`). Before he pasted it, the Worker's file was changed so that only the default handler is exported, and its public URL only reports how fresh the file is (it never polls or writes).
  - The first `live/vehicles.json` landed at 3:16:37 p.m. (365 vehicles: 346 buses and trolleys, 19 trains), and it updates every 15 s.
  - Uploaded `output/philly/transit/` (162 files), `output/philly/overlays/v18/` (37,041 files; `rclone check`: 0 differences) and then `viewer/`.
  - Headless check of https://pixelphilly.sstirling.com: the status line shows SEPTA's update time, 8 vehicles drawn at zoom 0.5 on Front St, no page errors.
  - The `/live/` Cache Rule (hostname `pixelphilly.sstirling.com` and path starting `/live/`, eligible for cache, edge TTL from the origin's cache-control) works: repeat fetches return `HIT` with `age` up to about 10 s, then `EXPIRED` and a fresh copy. The data a viewer sees is at most about 10 s older than the bucket's.
  - The zone's Browser Cache TTL overrides the viewer's 5-minute cache with 4 hours (`max-age=14400`).
- **Docs:** README section "Live transit layer" (how it works, rebuild, publish, Worker setup, costs as estimates), `data/README.md` sources, and an about-page "Live transit" section.
- **Tests:** 33 new, in `test_transit.py`, `test_live_feed.py` (the Worker's JavaScript and the Python stand-in agree on real SEPTA responses), `test_transit_viewer.py`, `test_vehicle_sprites.py` and `test_occlusion.py`. The full suite passed (526) before the fix above.

## 2026-11-13: promo video and GIF

Stephen asked for a video or GIF that slowly pans across parts of the city to promote the map.

The promo camera paths (`config/flyover/promo*.json`) and the videos (`output/flyover/`) are git-ignored and stay local (Nov. 14). The script features and tests below are tracked.

- **`scripts/29_flyover.py` gained four shot options and two flags.** The preview path renders the same 885 frames as before (tested).
  - `cut`: jump to a new scene with a crossfade.
  - `by`: pan by a fixed number of map pixels.
  - `offset`: aim beside a lon/lat point, such as onto a bridge deck.
  - `caption`: a scene name in the lower left.
  - `--size` renders other shapes from the same path (square, vertical). `--gif WIDTH` also writes a looping GIF with one shared palette.
  - The credit text is now sized from the frame's short side, so it fits a vertical frame.
- **`config/flyover/promo.json`** (v18, 68.5 s). It opens on the Center City towers ("Pixel Philly"). It then pans across seven more scenes joined by 1-second crossfades: the Ben Franklin Bridge, Eastern State Penitentiary, the Art Museum to Boathouse Row, South Philadelphia rowhouses, the sports complex and Manayunk. It ends with a pull-back to the whole city captioned with the site address. Scenes were picked by eye from a contact sheet of the v18 tiles.
- **`config/flyover/promo_loop.json`**: a 7-second pan along the Ben Franklin Bridge at 800 x 450. It fades back to its first frame, so the GIF loops without a jump.
- **Credit line:** "AI-generated illustration. Data: City of Philadelphia, USGS, © OpenStreetMap contributors."
- **Outputs** (in `output/flyover/`, not tracked):
  - `promo.mp4`, 1920 x 1080, 104.6 MB;
  - `promo_1080x1080.mp4`, 64.5 MB;
  - `promo_1080x1920.mp4`, 101.4 MB;
  - `promo_loop.gif`, 14.0 MB.
  - Each video renders in about 18 seconds, with no GPU.
- **Tests:** `tests/test_flyover.py` (10). The full suite passes (488).
- **Shorter cut and a Center City GIF.** Stephen asked for a 10–15 second video and a GIF over Center City.
  - **`config/flyover/promo_short.json`**: 14 s in all.
    - A 4.5-second pan across the Center City towers, captioned "Pixel Philly."
    - A 0.7-second crossfade to a 4-second pan along the Ben Franklin Bridge.
    - A 3.5-second pull-back to the whole city captioned with the site address, then a 1.3-second hold.
    - Output: `output/flyover/promo_short.mp4`, 1920 x 1080, 29.4 MB.
  - **`promo_loop.json` now pans across the Center City towers.**
    - 640 x 360 at scale 3, the social preview's zoom.
    - A 5-second pan, then a 0.8-second fade back to the start.
    - The GIF is 10 fps, 12.1 MB.
    - Any pan changes every pixel in every frame, so GIF size grows fast. At 800 px wide and 15 fps it was 32.5 MB.
- **TikTok/Reels cut with the link on screen.** Stephen asked for a TikTok/Instagram version labeled with the map's link.
  - **`config/flyover/promo_vertical.json`**: the 14-second cut at 1080 x 1920.
    - "pixelphilly.sstirling.com" stays on screen the whole time, near the top.
    - The scene captions sit under it: "Center City," "Ben Franklin Bridge," "All of Philadelphia, as pixel art."
    - The credit line sits at the bottom of the safe box.
    - Output: `output/flyover/promo_vertical.mp4`, 32.9 MB.
  - **Safe box.** The apps cover the frame's edges with buttons and captions, so all text stays inside a box:
    - 270 px from the top, 672 px from the bottom and 65 px from the left. These are Meta's published Reels ad margins (14%, 35%, 6%), as summarized by third-party tools.
    - 150 px from the right, which clears TikTok's button column.
    - Sources disagree, and the numbers are ad guidance, so preview each upload in the app.
  - **New config options in `scripts/29_flyover.py`:**
    - `label`: always-on text that doesn't fade with the scenes.
    - `safe`: the margins in px. With it, text is centered in the safe box, and the caption sits in a fixed slot under the label.
    - Text drawing is now one function, `draw_overlays`.
  - **Tests:** 2 more in `tests/test_flyover.py`, covering that all text stays inside the safe box and that the label and caption don't overlap.
- **Single-sweep promo.** Stephen asked for one sweep from the Art Museum across Center City to Old City, then back out to the full map.
  - **New `via` shot in `scripts/29_flyover.py`.** It is one continuous move through several points, with no stop at each.
    - The path is a Catmull-Rom curve that passes through every point.
    - Frames are spaced by distance along the curve, so the speed is steady.
    - It eases in and out over the first and last 25% of the time (`ramp`), so the top speed is 1.33x the average (smoothstep's is 1.5x).
    - Each point's caption takes over halfway to it.
  - **`config/flyover/promo_sweep_vertical.json`** (TikTok/Reels, 1080 x 1920, 15 s), with the address pinned and the same safe box as `promo_vertical.json`:
    - a 10.5-second sweep at scale 3 (the social preview's zoom), from the Art Museum through City Hall to Old City at the Ben Franklin Bridge;
    - a 3-second pull-back to the whole city, then a 1.5-second hold.
    - Captions in order: "Philadelphia Museum of Art," "Center City," "Old City," "All of Philadelphia, as pixel art."
    - Output: `output/flyover/promo_sweep_vertical.mp4`, 101.3 MB.
  - **`config/flyover/promo_sweep.json`**: the same path at 1920 x 1080, captioned "Pixel Philly" at the start and with the site address at the end. Output: `output/flyover/promo_sweep.mp4`, 99.6 MB.
  - The files are about three times the size of the 14-second cut: a fast sweep changes most of the frame every frame.
  - **Tests:** 3 more:
    - the sweep passes through every point and ends on the last;
    - its speed stays steady through the middle point;
    - captions switch once each, in order.
    - The first version of the speed test set a 1.3x limit, below the ramp's own 1.33x peak. The test was wrong, not the code, and was corrected.
- **Slower sweep; TikTok/Reels and Instagram feed versions.** Stephen asked for a slightly slower sweep and Instagram/TikTok versions.
  - **Slower:** the sweep now takes 13.5 s instead of 10.5 s, about 22% slower. Each video is 18 s.
  - **`config/flyover/promo_tiktok_reels.json`** (1080 x 1920) replaces `promo_sweep_vertical.json`. One file works for both apps.
    - Top margin 290 px, which clears four limits:
      - Meta's 269 px Reels margin;
      - TikTok's 130–240 px;
      - the 285 px Instagram trims from the top when it shows a Reel in the main feed as a centered 4:5 crop (1080 x 1350);
      - with bottom 672 px, left 65 px and right 150 px as before.
    - Checked on frames: all text sits inside both the safe box and the 4:5 crop.
    - Output: `output/flyover/promo_tiktok_reels.mp4`, 117.1 MB.
  - **`config/flyover/promo_instagram_feed.json`**: a 1080 x 1350 (4:5) feed post with the same path and text, and 60 px margins. Output: `output/flyover/promo_instagram_feed.mp4`, 78.5 MB.
  - **`promo_sweep.json` (16:9)** was slowed to match.
  - **Sources:** the margins come from third-party summaries, and they disagree, so preview each upload in the app.
- **Credit line dropped from the sweep promos.** Stephen asked to drop the source line from the promo.
  - `promo_tiktok_reels`, `promo_instagram_feed` and `promo_sweep` no longer have a `credit`.
  - `scripts/29_flyover.py` now treats `credit` as optional.
  - The "AI-generated illustration" label went with that line. The map's own credits and the about page still carry it.
  - Re-rendered: 118.9, 79.3 and 115.9 MB. The other flyover configs keep their credit lines.

## 2026-11-11 (later): repo prepared for public release

Stephen plans to make the repository public. A security review of every file in all 14 commits found no credentials: no API keys, tokens, private keys, Cloudflare account IDs or rclone settings (matches were checked masked). Changes he asked for:
- **Personal project:** removed every reference to Stephen's employer: the City-data User-Agent (`src/pixelphilly/sources.py`), the Wikimedia User-Agent and contact (`scripts/19_landmark_refs.py`) and a hosting note in `docs/history.md`. Both User-Agents now give the repo URL and Stephen's personal email as contact.
- **License:** MIT (`LICENSE`), with the vendored libraries' own license texts added beside them (`viewer/vendor/LICENSE-openseadragon.txt`, BSD 3-Clause; `render/vendor/LICENSE-three.txt`, MIT), both fetched from the projects' repos at the vendored versions. `pyproject.toml` gained the author and license.
- **Raw data out of git:** the 478 raw downloads (1.6 GB) are now one archive, `pixel-philly-data-raw-2026-11-11.tar.xz` (189.6 MB, SHA-256 `92c7284c…742f`), for the GitHub release `data-2026-11-11`. `data/raw/SHA256SUMS` (tracked) lists every file's checksum; `data/raw/MANIFEST.json` stays tracked. New `scripts/00_get_data.py` downloads the archive, checks it and every file, unpacks safely and never overwrites a raw file that differs. Tests: `tests/test_get_data.py` (8). Check: unpacked into an empty folder, all 478 files were byte-identical to `data/raw`. The first archive was refused by the script's own check because macOS `tar` had added hidden `._` metadata files; it was rebuilt with metadata off.
- **History:** the raw data and the old employer references were removed from all past commits with `git filter-repo`, after a full backup bundle (`output/backup/`). See the next steps in the README's "One-time setup" for getting the data.

## 2026-11-11: README rewritten as an overview; build notebook moved to docs/history.md

Stephen asked to clean up the documentation "so that people understand how this was put together." The README had grown as a dated lab notebook still titled "Old City pilot," and its "Reproduce it" section rebuilt only the pilot.
- **New `README.md`:** what the map is and where to see it; how it was made, in 10 plain-language steps; scale and cost; map versions; how to rebuild v18 (one-time setup, the 12 regions in drawing order with their known neighbors and budgets, fix passes, build, freeze and hosting); repository layout; design decisions; known issues; licensing and disclosure.
- **Rebuild steps are reconstructed** from each region's `joint/qwen_joint_light8_fac/call.json`, `region_report.json` and `region_run.log`, the v18 pipeline script and this changelog. Where a command line wasn't saved (the `22_run_region.py` calls, the R2 uploads), the README says so and gives the form. Every flag was checked against each script's `--help`.
- **Gaps now documented rather than hidden:** merging a redraw pass into the base run is a manual copy with no script in the repo; `26_freeze_map.py` writes a generic "talk map" purpose that was hand-edited for v17 and v18; some `qwen_joint_light8_fac_*` folders listed in the v18 manifest contribute no frames (they were checked by hash against the base drawings).
- **Corrected:** stale statements, including the pilot status, the photo toggle (removed Nov. 5), "pending review" for ships and bridges, "v18 once accepted" under hosting, the Oct. 24 seam figure (v18: median 2.45 over 335 join edges, worst 10.32), and "legal review is required" (superseded by the Nov. 2 disclosure decision).
- **`docs/history.md`:** the old README's build sections, unchanged except a short introduction, three "(superseded: ...)" notes and American spellings.
- **Trimmed (Stephen: the README "should be instructive, but it doesn't have to be a blow-for-blow recreation"):** removed who-decided-what and when, the talk reference, region start dates, notes on which command lines weren't saved, and "accepted in v17/v18" tags. That history stays in this changelog and `docs/history.md`.
- **Spelling:** British spellings in prose changed to American AP style in `docs/history.md`, `data/README.md` and this file ("colour," "labelled," "grey"); OSM tag names such as `building:colour` are unchanged. `data/README.md` gained a pointer to the README's overview.

## 2026-11-10: favicon and social preview

Stephen asked for a favicon and a social preview showing the map. Both are crops of the frozen v18 tiles, not new drawings.
- **Script:** `scripts/34_site_images.py` (`--version`, default v18) cuts them with `Pyramid.window` from `scripts/29_flyover.py`. Crops were picked by eye from contact sheets in `output/review/site_images/`.
- **Social preview:** `viewer/og-image.jpg`, 1,200 x 630 px, the Center City skyline from Logan Square to the Comcast towers at 3 map px per image px.
- **Icons:** `viewer/favicon.ico` (16, 32 and 48 px) and `viewer/apple-touch-icon.png` (180 px), both the top of City Hall's tower. A street scene turned to mush at 32 px; the white tower is the one shape that still reads. At 16 px it is only a light smudge.
- **Pages:** `viewer/index.html` and `viewer/about.html` gained `<link rel="icon">`, `<link rel="apple-touch-icon">`, Open Graph tags (absolute URLs on pixelphilly.sstirling.com, with image size and alt text) and `twitter:card` `summary_large_image`. The map page's `og:url` is the short address, https://pixelphilly.sstirling.com/.
- **Hosted:** the three images went to `r2:pixel-philly/viewer/` (Cache-Control one day), `favicon.ico` also to the bucket root (browsers ask for `/favicon.ico`), and both pages re-uploaded (five minutes). `rclone check` on `viewer/`: 0 differences. All four image URLs return 200 with the right types.
- The offline copy (`scripts/27_offline_copy.py`) copies the whole `viewer/` folder, so it gets the icons too. Its social tags point at the hosted site, which is harmless offline.

## 2026-11-09 (late): v18 accepted, frozen, made the viewer default and hosted

Stephen accepted v18 and committed the work ("Talk map", 95a454f), then asked to make it the default on R2 and in general.
- **Frozen:** `output/philly/FROZEN_v18.json` (`scripts/26_freeze_map.py --name philly --version v18`): 75,367 files, 5.54 GB, tree SHA-256 `18d3fdedb1cbb67ef6a526ed9b8925ebdbeb34c1f917b50d614834e19bc712b7`; `--verify` passed. Don't rebuild or edit `output/philly/tiles/v18/`; the next version is v19.
- **Viewer default:** `viewer/viewer.js` now defaults to v18; `viewer/about.html` says "Map version v18, frozen Nov. 9, 2026." v17 stays at `?v=v17`, v14 at `?v=v14`.
- **Hosted:** v18's illustration layer uploaded to R2 under `output/philly/tiles/v18/` next to v17, then the viewer re-uploaded (log `output/philly/r2_upload_v18.log`). v17 stays in the bucket.

## 2026-11-09: Ben Franklin and Walt Whitman bridges modeled in 3D (philly v18)

Stephen (Nov. 9) said the Ben Franklin Bridge and the bridge south of it, the Walt Whitman, "look awful," and that "the southern bridge has buildings on the roadway." After the first two fixes he said both still "look terrible" and asked for both towers, the suspension cables and clean roadways. GPU cap $5. v14 and v17 stay frozen, and v17 stays the viewer default until Stephen accepts v18.

**Results:** v18 built Nov. 9 at 10:54 p.m. (`output/philly/build_v18.log`): 37,681 tiles per layer. 326 of 28,188 full-resolution tiles differ from v17. Seams are identical to v17 on all 22 region pairs (`output/philly/join_seams_v18.log`). The tan band under the cables is gone after the members-zone repaint fix. Crops: `output/review/bridges/nj/final_v18/` (v17 vs v18) and `output/review/bridges/crops_None/` (bridge sheet, 105 crops). The build first stopped on the stale-cell guard: southwest's `water_band/south_lidar/` copies of 11 redrawn frames predated the redraw; southwest was re-repainted (`output/southwest/repaint_v18.log`) and the build rerun. Not the viewer default until Stephen accepts it.

### Causes
- **Buildings on the roadway:** the 2022 LiDAR sees each deck from above. Where a deck crosses a footprint (the Packer Ave Marine Terminal under the Walt Whitman's Pennsylvania approach), the LiDAR shaping turned the deck into roof parts 10 m to 40 m tall, and the model drew them as buildings on the road. Next to the Walt Whitman's PA tower, the LiDAR also caught two container gantry cranes and shaped them into a cluster of high-rises (footprints 14875 and 326703: 85 parts of 34 m to 57 m, plus eight slivers of 18.4 m to 19.1 m).
- **Shadow slab:** in the 2024 aerial, each bridge's shadow lies on the river as a near-black band. The render passed it to the model as texture, and the model drew it as a dark slab beside the deck.
- **Missing towers and invented spans:** the 2024 aerial sees each tower only from above, and the render had no raised deck, cables or towers. The model guessed the structure: it drew one tower on the Ben Franklin and none on the Walt Whitman, and later invented slabs, a truss and a yellow gantry across the span.

### Iteration 1: drop the deck parts, fill the shadows, cap the cranes (run `qwen_joint_light8_fac_bridges`, 16 frames, ~$0.74)
- **Deck parts** (`bridges.deck_corridors`, `drop_deck_parts`; `"bridge_decks": true`): OSM motorway and trunk bridge ways (`raw/<area>_bridges.json`) are buffered by their lane width plus 8 m (`DECK_PAD_M`), which reaches the full 39 m Ben Franklin deck with PATCO and the walkways. A LiDAR-shaped footprint part at least 10 m tall and at least half inside a corridor is the deck, not a building, and is dropped. The footprint's other parts stay. The corridors are also masked out of the LiDAR structure search, as highways and rail already were.
- **Crane cap** (`config/part_caps.json`, `reviewed.drop_capped_parts`): entry `walt_whitman_pa_cranes`. Footprint parts within 45 m of the reviewed point and taller than 13 m are dropped. The warehouse roof is 10.9 m and the tallest real roof part in range is 12.1 m. A first cap of 25 m left the 18 m to 19 m slivers standing.
- **Anchorage stub** (`config/structure_exclusions.json`, `ben_franklin_pa_anchorage_stub`): LiDAR structure s585 (48 m², 52 m to 53 m) was left over at the Ben Franklin's PA anchorage after the corridor removed the rest. Alone, it drew as a thin 52 m pole on the approach. Dropped.
- **Shadow fill** (`bridges.clear_water_shadows`, `05_build_scene.py bridge_shadow_ground`; `"bridge_shadows": true`): in the ground texture, on mapped water within 300 m of a deck's over-water span, river pixels darker than 0.62 of the zone's median river brightness are shadow. Mid-dark pixels (under 0.95, `SHADOW_WEAK_RATIO`) connected to them go too, because the Ben Franklin's hanger shadows measured about 0.92. The mask is grown 4 px and closed over 40 px (`SHADOW_CLOSE_PX`), since hangers fall about 40 px apart and filling only the lines left a faint lattice. It is filled with a smooth field of the surrounding river color. An earlier version added the river's ripples back over the fill; that traced the tower, cable and hanger edges into the fill, so it was removed. Vessels and piers are never filled.
- **Result:** the deck buildings and the shadow slab were gone. But the model drew one Ben Franklin tower and no Walt Whitman towers (`output/review/bridges/nj/gpu_test/final_bfb.jpg`, `final_wwb.jpg`).

### Iteration 2: simple two-leg towers (run `qwen_joint_light8_fac_bridges2`, 17 frames, ~$0.75; three single-frame reseeds, ~$0.13 each)
- **Towers** (`bridges.tower_legs`, `05_build_scene.py add_bridge_towers`; `"bridge_towers": true`; `config/bridge_towers.json`): each tower's outline is its OSM way (`scripts/04q_fetch_bridge_towers.py`, `raw/south_lidar_bridge_towers.json`, ODbL). The outline is a strip across the deck, drawn as two square legs, one at each end. Heights are published: Ben Franklin 116.4 m (382 ft, DRPA), Walt Whitman 115.2 m (378 ft, CBS Philadelphia and PhillyYIMBY). Leg size and paint colors are estimates; the Walt Whitman's 3.3 m strips are widened to 5 m (`min_leg_m`, an estimate). Legs carry a fixed paint color instead of the aerial, which sees only the tower top.
- **Result:** the towers drew, but the model still invented the span. Across seeds 0 to 3 for `frame_33_12` it drew slabs, a truss and a yellow gantry between the towers.

### Iteration 3: the full suspension structure in the render (run `qwen_joint_light8_fac_bridges3d`, 30 frames, ~$1.17)
The render now shows the model what the bridge is, so it doesn't have to guess. All of it is in `bridges.suspension_structure` (`config/bridge_structures.json`, `"bridge_structures": true`). Every dimension there is either sourced (value, unit, source URL) or marked as an estimate with a reason.
- **Raised deck** (`bridges.lidar_profile`): the deck runs along the line between the two towers' centers, from the back of one anchorage to the back of the other, in 10 m segments. Its height is the median 2022 LiDAR surface within 5 m of that line, in 20 m bins, minus mean high water. Where the LiDAR has no returns (the Walt Whitman's New Jersey end is outside the City's coverage), a symmetric vertical curve through the published channel clearance stands in. Over water, and over land inside the suspended spans, the deck floats on its thickness (an estimate: 5.3 m on the Ben Franklin, 6.1 m on the Walt Whitman). Dashed lane lines follow MUTCD spacing (10 ft dashes, 30 ft gaps), and PATCO's two track beds sit outside the Ben Franklin's trusses.
- **Towers and crossbeams:** legs from iteration 2. Crossbeam heights are scaled from public-domain photos onto the LiDAR (estimates): four struts with X-bracing on the Ben Franklin (Tichnor Brothers postcard), one deep top strut and no bracing on the Walt Whitman (NARA 552709). The top strut's top surface is measured from the LiDAR on both.
- **Cables** fit to the LiDAR: each runs from the anchorage to the tower top, then along a parabola with the given sag. Side spans use the main span's sag scaled by (side span / main span)². Hangers hang from the cables to the deck at 6.25 m spacing (published on the Ben Franklin, an estimate on the Walt Whitman). The Ben Franklin gets its 8.53 m Warren stiffening truss above the deck.
- **Approaches** (`bridges.approach_decks`): past each anchorage the deck follows the OSM deck ways at the LiDAR deck height, on estimated piers every 50 m, until it is within 2 m of the ground, the OSM bridge ways end, or the carriageways spread more than 40 m apart.
- **Renderer** (`render/render.js`): prisms take an optional `z0` (raised base) and `roof_rgb` (flat, unlit top color). A raised underside is painted like the walls, not with the aerial. A new scene key, `tubes`, draws cables (Catmull-Rom curves through their points), hangers and truss members, lit like walls, and white in the mask pass. Scenes without these keys render the same as before. `05_build_scene.py` writes `tubes` per render tile (`tubes_in_reach`), and `09_check_alignment.py` projects raised prisms from `z0`.
- **Photo deck painted out** (`bridges.deck_plan`, `paint_out_decks`, `05_build_scene.py bridge_deck_ground`): the flat deck in the aerial is filled from the river over water and from the ground over land, 5 m past the modeled deck's plan. 2 m left the Walt Whitman's lit railing outside the fill, because the aerial isn't a true orthophoto: a deck 50 m up sits 3 m to 4 m off its plan position.
- **Repaint protection** (`bridges.structure_corridor`, `structure_zones`, `refine_members`; `10_repaint_water.py never_repaint`, `bridge_water`, `paint_water`): the water-level bridge band and hard deck mask are wrong for a deck 30 m to 50 m up, so the modeled bridges' lines are clipped out of them (deck width plus 10 m). The modeled structure takes over in two zones:
  - **Solid** (deck, approach, piers, anchorages, crossbeams, tower legs, each swept from `z0` to its top): never repainted. Render-mask pixels near it grow 8 px (`STRUCTURE_GROW_PX`) instead of 2, since the drawn deck sits a few pixels off the render's.
  - **Thin members** (cables buffered 10 px, hangers and truss members 4 px, plus the quads between hangers): mostly open river seen between thin tubes. The repaint takes pixels the drawing drew in river colors and keeps strokes connected to something it keeps. The mask grows only 1 px here (`MEMBER_GROW_PX`): 8 px kept a tan band of raw river between each cable and the deck, and 2 px left a rim along each hanger. Kept strokes count as water for the shore band, so hangers don't get dark frames.
  - The invented-water scan and the single-mosaic repaint treat the whole structure as one object (`structure_protect`).
- **Result:** one GPU pass of 30 bridge frames drew both bridges correctly: two towers each, cables, hangers and clean roadways.

### What the LiDAR showed
Heights above mean high water. MHW is 0.972 m NAVD88 at NOAA station 8545240, Philadelphia (MHW 3.082 m minus NAVD88 2.110 m, epoch 1983-2001; https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8545240/datums.json).
- **Tower tops:** Ben Franklin 116.0 m to 116.1 m (published 116.4 m); Walt Whitman 114.4 m to 114.5 m (published 115.2 m). The scene uses the published heights.
- **Cable sag** (parabola fit to the LiDAR returns along both cables): Ben Franklin 60.4 m, rms 0.3 m (design sag 61.0 m); Walt Whitman 60.5 m, rms 1.2 m (no published figure found, so the fit is used).
- **Deck tops:** Ben Franklin 32.8 m to 46.4 m; Walt Whitman 40.1 m to 51.8 m.
- **OSM vs. LiDAR:** the Ben Franklin's New Jersey tower in OSM sits about 9 m west of the LiDAR tower top. OSM was kept, so the towers, cables and deck all share one source.

### Sources
- No Historic American Engineering Record (HAER) exists for either bridge.
- **Ben Franklin:** the Board of Engineers' design report to the Delaware River Bridge Joint Commission (https://archive.org/details/ReportToTheDelawareRiverBridgeJointCommission) for the cable sag and diameter, hanger panels, leg spacing and truss depth; DRPA (https://drpa.org/bridges/ben-franklin-bridge.asp) for spans, clearance, widths and lanes.
- **Walt Whitman:** DRPA (https://www.drpa.org/bridges/walt-whitman-bridge.asp), Bridgemeister (https://w.bridgemeister.com/bridge.php?bid=211) and PhillyRoads figures (https://industrialscenery.blogspot.com/2022/01/195719982017-i-74-walt-whitman-bridge.html).
- **Reference photos for the crossbeams** (public domain): Tichnor Brothers postcard (https://commons.wikimedia.org/wiki/File:Delaware_River_Bridge,_between_Philadelphia,_Pa._and_Camden,_N._J_(61748).jpg) and NARA 552709 (https://commons.wikimedia.org/wiki/File:WALT_WHITMAN_BRIDGE_CROSSES_THE_DELAWARE_RIVER_AT_SOUTH_PHILADELPHIA,_LEADS_TO_NEW_JERSEY_SUBURBS_-_NARA_-_552709.jpg).
- **Stylized, thicker than life** so they read at 0.293 m/px: cables 0.75 m radius (real: 0.38 m on the Ben Franklin, 0.29 m on the Walt Whitman), hangers 0.3 m radius, lane lines 0.4 m wide (real: about 0.1 m to 0.15 m).

### Known flaws, accepted
- The Ben Franklin's Philadelphia anchorages render and draw as blue blocks. The real ones are stone. Stephen (Nov. 9): skip it.
- A thin brown strip, about 8 px, runs along the deck's lower edge, from the solid zone's 8 px grow.
- The Ben Franklin's PA approach ends about 8 m up near 5th St, where OSM's bridge way ends.
- The New Jersey approaches use estimated fallback grades (3.1% and 2.1%) and end in the air, mostly in the area with no imagery.
- The second Packer Ave crane cluster, about 330 m south of the Walt Whitman (39.899 to 39.902 N), still draws as a high-rise. Not addressed.

### Tests
Written before each change. New: 36 tests in `tests/test_bridges.py`, plus `tests/test_bridge_wiring.py` (scene builder and repaint wiring) and `tests/test_render_features.py` (`z0`, `roof_rgb` and tubes in the renderer). `tests/test_reviewed.py` covers the part caps. 470 pass.

### GPU (estimates, from each run's own report in `output/gpu_runs.jsonl`)
| Run | Frames | Cost |
|---|---|---|
| `qwen_joint_light8_fac_bridges` | 16 | ~$0.74 |
| `qwen_joint_light8_fac_bridges2` | 17 | ~$0.75 |
| `_bridges3`, `_bridges_s2`, `_bridges_s3` (single-frame reseeds) | 1 each | ~$0.13 each, ~$0.39 |
| `qwen_joint_light8_fac_bridges3d` | 30 | ~$1.17 |
| `qwen_joint_light8_fac_v18rest` (the other 17 changed frames) | 17 | ~$1.27 (19.3 min) |

Total: ~$4.32 of the $5 cap (estimates from each run's own report).

### Backups (v17 state, before the bridge work)
- `output/south_lidar/redraws/qwen_joint_light8_fac_pre_bridges/`: the v17 drawings of all 47 redrawn frames.
- `output/south_lidar/renders_pre_bridges/`, `output/south_lidar/masks_pre_bridges/`.
- `data/processed/south_lidar_pre_bridges/`, `data/processed/south_lidar_qa_pre_bridges.json`, `data/processed/south_lidar_tiles_pre_bridges.json`.
- The v17 water outputs: `output/south_lidar/postprocessed/<run>/water_pre_bridges_v18/`.

### Review crops
`output/review/bridges/nj/`: `render_v4/`, `render_v5/` and `final_3d/` show v17 and the new drawing side by side. The aerial checks for the crane cap and anchorage stub are `aerial_ww_block.jpg` and `aerial_bfb_anch.jpg`.

### v18
- **Build:** `16_build_tiles.py --areas <12 areas> --name philly --prompt qwen_joint_light8_fac --version v18 --with-photo`, then `25_join_seams.py`, then `33_bridge_crops.py --before v17 --after v18`. Log: `output/philly/v18_pipeline.log`.
- **Results:** v18 built Nov. 9 at 10:54 p.m. (`output/philly/build_v18.log`): 37,681 tiles per layer. 326 of 28,188 full-resolution tiles differ from v17. Seams are identical to v17 on all 22 region pairs (`output/philly/join_seams_v18.log`). The tan band under the cables is gone after the members-zone repaint fix. Crops: `output/review/bridges/nj/final_v18/` (v17 vs v18) and `output/review/bridges/crops_None/` (bridge sheet, 105 crops). The build first stopped on the stale-cell guard: southwest's `water_band/south_lidar/` copies of 11 redrawn frames predated the redraw; southwest was re-repainted (`output/southwest/repaint_v18.log`) and the build rerun. Not the viewer default until Stephen accepts it.
- v18 is not the viewer default until Stephen accepts it. v14 and v17 stay frozen.

## 2026-11-09: v17 hosted on Cloudflare R2; visit counter

- **Upload:** v17's illustration layer (37,682 tiles, 4.34 GiB) and `viewer/` went to the Cloudflare R2 bucket `pixel-philly` in about 7 minutes. The photo layer was not uploaded. `rclone check` found 0 differences. Log: `output/philly/r2_upload_v17.log`.
- **URL:** https://pixelphilly.sstirling.com/viewer/index.html. A Cloudflare dashboard Redirect Rule sends `/` to `/viewer/index.html`.
- **Credentials:** the rclone remote `r2` lives in `~/.config/rclone/rclone.conf`, outside the repo. Never commit or print it.
- **Address search** works from the new origin: the City's AIS API sends `access-control-allow-origin: *`.
- **Aerial imagery:** Stephen (Nov. 9): "We're good on the aerial imagery." The open item to confirm with maps@phila.gov is closed.
- **Visit counter:** at Stephen's request, `viewer/index.html` and `viewer/about.html` load a GoatCounter counter (his account, no cookies). `scripts/27_offline_copy.py` strips it from the offline copy, which promises no remote requests, and fails if any is left.

## 2026-11-09: v17 accepted, frozen and made the viewer default

Stephen (Nov. 9): "Accept v17." The known flaws were accepted: shadow strips along some decks (W Roosevelt Blvd), plus the Platt Bridge rectangles and outline.
- **Frozen:** `output/philly/FROZEN_v17.json` (75,367 files, 5.54 GB, tree SHA-256 `047eec68…a5b5c0`). `--verify` passed. A re-verify of v14 also passed, so v14 is untouched.
- **Manifest purpose:** `26_freeze_map.py` hard-codes "talk map". It was edited by hand to describe v17 as the accepted map. The manifest sits outside the version folder, so the hash isn't affected.
- **Viewer:** the default is now `v17` (`viewer/viewer.js`). v14 stays available at `?v=v14`. The about page footer now reads "Map version v17, frozen Nov. 9, 2026." The hero image is still the v14 City Hall crop.
- **Not done:** no offline copy of v17 (`output/philly_offline_v14/` is still v14) and no commit.

## 2026-11-05 to 11-08: bridges (philly v16 and v17; v17 accepted Nov. 9)

Stephen (Nov. 5): "several of the bridges don't look correct... water is bleeding onto the roads." This entry was written Nov. 8, after the session that built v16 was cut off before it was logged. Times below come from file timestamps.

### Cause
A bridge deck in the render is flat aerial texture. Its asphalt and shadows often pass the river color test (South Philly: within 68 levels of [108, 101, 64]), and the drawing puts the deck and truss a few pixels off the render's deck. The repaint then painted deck, truss and railing pixels blue: the Ben Franklin's truss and the Platt and Walt Whitman decks, among others.

### Fix (`pixelphilly.bridges`, `tests/test_bridges.py`)
- **Bands:** where a City street centerline, expressway or rail line, or an OSM bridge way, crosses NHD or PWD water for at least 8 m. The over-water stretch is extended 6 m past the shore and buffered by a half width by street class. On screen it is swept from 25 m below to 12 m above the water. Method and sources are in `data/README.md`.
- **Inside a band**, the repaint only takes pixels the raw drawing drew in the river's own colors (`refine`). These are sampled from water at least 48 px away from any band.
- **Hard deck mask:** the deck where the render has it (80% of the half width, no sweep) is never repainted.
- **OSM bridges** (`scripts/04p_fetch_bridges.py`, `raw/<area>_bridges.json`, ODbL) add the New Jersey halves of the Delaware bridges, which the City layers don't cover.
- **Opt-out:** `"bridge_bands": false` in an area config.
- **Review tools:** `scripts/32_stage_crops.py` (render, raw drawing and finished drawing for one spot) and `scripts/33_bridge_crops.py` (v15 vs v16 for every bridge, `output/review/bridges/crops_v16/`, five contact sheets).

### Repaints and v16
- **All 12 areas** were repainted with bridge bands, Nov. 5 at 11:03 p.m. through Nov. 6 at 1:05 a.m. (`output/<area>/repaint_bridges.log`). philly v16 was built at 1:17 a.m. (`output/philly/join_seams_v16.json`).
- **Code check (Nov. 8):** `bridges.py` was last edited at 12:39 a.m., after eight areas had been repainted. To test whether those areas were stale, the current code was rerun on south_lidar's 63 deck frames and compared pixel by pixel:
  - 0 of 1,270,484 deck pixels differ.
  - The only differences, 5,124 px in two frames, are the two invented-water repairs the rerun skipped.
  - Result: the earlier repaints match the current code, so no repaint was needed for that reason.
- **Tests:** 412 pass.

### Found in review (Nov. 8): river inside the bands is left unpainted
Bridge decks no longer bleed. But inside the bands, river the raw drawing drew in other tones keeps those raw colors (teal, olive, brown) instead of the repaint blue. Visible at Walnut St (a teal block with straight frame edges), W Roosevelt Blvd (darker strips along both bridges) and the Platt Bridge (dark rectangles under the deck, plus a drawn outline left on the water). Logged with the current code on south_lidar's bridge frames:
- **Fallback, 6 frames** (`frame_09_13`, `10_12`, `10_14`, `11_13`, `12_16`, `12_17`, the Schuylkill crossings near Center City). The only water in view is inside bands, so the ring has 0 px. `refine` then returns `water & ~band`, and the whole band keeps the raw drawing.
- **Fallback census, all areas** (an estimate from mapped water rather than the full water mask; it matches the logged south_lidar run exactly): 12 frames.
  - south_lidar: 6.
  - southwest: 2 (`frame_17_01`, `17_02`, the same Schuylkill strip from its side).
  - north_lidar: 1 (`frame_05_13`).
  - lower_northeast: 1 (`frame_25_13`).
  - upper_northeast: 1 (`frame_27_26`).
  - germantown: 1 (`frame_20_06`).
- **Shadow strips, other frames:** thin strips of drawn shadow along the deck edges stay raw, plus drawn river where the hard deck mask sits off the drawn deck (up to about 20 px in `frame_10_13`). Counts outside the deck mask:
  - `frame_10_13`: 16,475 px;
  - `frame_18_05`: 4,254;
  - `frame_01_12`: 2,532;
  - `frame_19_05`: 1,062.
- **No safe color rule for the shadows:** Lab rules were tested on four frames (chroma within 8 to 16 of the palette, lightness down to 50 below it). The ones that caught most leftover shadow also matched 20% to 55% of the drawn deck, truss and pier pixels in the bands, which is the original bug. Not changed.
- **Status:** v16 should not replace v14 or v15 until the fallback is fixed. v14 stays frozen and the viewer default.

### Fallback fix and philly v17 (Nov. 8; not frozen; viewer default stays v14)
- **Fix:** tests first. Three new tests in `tests/test_bridges.py` failed, then passed after the change; 415 pass in all.
  - `bridges.ring_sample` returns the drawn-river sample.
  - `refine(..., sample=)` can use a sample from elsewhere.
  - `bridges.SampleBank` keeps up to about 4,000 drawn-river pixels per frame and returns the samples from the nearest frames, up to 4 frames away.
  - In `10_repaint_water.py`, frames with no drawn river outside their bands are set aside and repainted after the main pass with nearby colors, in both the main loop and region runs' `repaint_band`. Frames with no band also add to the bank, so a fallback frame next to bridge-free frames still finds colors.
  - `report.json` records `"bridge_fallback"`.
- **Why nearby colors and not one palette per area:** south_lidar's palette would be dominated by the brown Delaware and lose the teal Schuylkill.
- **Unchanged elsewhere:** a scratch rerun on south_lidar's 63 deck frames changed only the 6 fallback frames; every other frame was identical.
- **Repaints:** all 12 areas, Nov. 8, 8:47 to 11:05 p.m. (`output/<area>/repaint_bridges2.log`).
  - 19 frames used nearby colors, and none lacked a nearby sample.
  - Against a copy-on-write snapshot of the v16 water outputs, 16 frame files changed across 9 areas. All are fallback frames or their overlap copies. The rest are byte-identical.
  - The snapshot is in the session scratchpad, not the repo.
- **v17:** `16_build_tiles.py --areas <12 areas> --name philly --prompt qwen_joint_light8_fac --version v17 --with-photo`.
  - 15 of 28,188 full-resolution tiles differ from v16.
  - Seams are identical to v16 on all 22 pairs.
  - Bridge crops: `output/review/bridges/crops_v17/` (v16 vs v17).
- **Fixed:** Walnut St. The straight-edged teal block is gone.
- **Still not right (unchanged from v16):**
  - **Shadow strips** stay raw along deck edges: W Roosevelt Blvd, and a small sliver under Walnut St.
  - **Platt Bridge** has dark rectangles under the deck, plus a three-box outline on the water at the band's lower edge. The raw drawing has a frame seam there, with stray blue pixels that don't match the brown palette, and the repaint outlines those holes like shoreline. Neither is in v15.

## 2026-11-05: ships (philly v15, for review; v14 stays frozen and the viewer default)

Stephen (Nov. 5): fix ships, building v15. GPU cap $5. No commits, no LiDAR prune. A read-only diagnosis by another agent found four problems: the water repaint ate hulls and piers; most 2024 vessels had no 3D geometry; same-berth ships were fragmented, with moored hulls standing on pier ground; and the carrier read as a building.

### Repaint protection (tests first; `pixelphilly.vessels`, `tests/test_vessels.py`)
- **Choice:** option (i), reviewed outlines (`config/vessels.json`) plus OSM piers (`raw/<area>_piers.json`, `scripts/04o_fetch_piers.py`). Both are swept from the water up to 4 m, grown 3 px, and added to the mask the repaint and the invented-water fix never touch.
- **Why not option (ii)** (a drawing-aware "clearly not water" rule): in the raw drawings the model paints the river brown, olive and teal, the same colors as decks and piers. A color rule would either keep patches of drawn river or eat hulls again. Raised hulls are scene geometry and were already protected by the building masks, so the outlines only need to cover the deck level.
- **Opt-in:** `"vessels": true` in south_lidar, east_riverfront and southwest. The region runner fetches piers and treats vessels.json as a scene input. Old City is unchanged.
- **Result:** the USS New Jersey's deck and brick pier, the reserve fleet nests, the Olympia and Moshulu are no longer punched through. Open river still repaints blue: the repaint shows no brown or green patches on open water in the full Delaware and Schuylkill vessel frames.
- **Crops:** before/after (v14 vs the step-1 repaint) for every vessel group in `output/review/vessels/crops_step1/`, with a contact sheet.

### Vessel outlines (`config/vessels.json`; provenance in `data/README.md`)
- **Tracing:** `scripts/29_trace_vessels.py` finds decks in the 2024 aerial: brighter than the river, not a pier. Shadows and dark hull sides can't be told apart by color, since both pick up blue skylight, so decks are traced and grown back over the edge.
- **Review:** every group's trace sheet was reviewed (`output/review/vessels/trace_*.jpg`). The decisions (merge, split nests, shape fixes, rejects, flat) are recorded in `"review"`. `scripts/30_build_vessels.py` builds the outlines (`output/review/vessels/hulls_*.jpg`).
- **Counts:** 59 accepted hulls (53 with 3D, 6 flat), 20 protect-only traces, 23 rejected (quay edges, dock walls, cranes, the shipyard's gantry).
- **Nests:** nested hulls are split along the dark lines between them (N1, N4, S2).
- **Flat:** N11 (under way) and P2's tug are protected but get no 3D. So are the two N3 inner nests, whose trace also covered the pier edge.

### Whole hulls (`vessels.vessel_parts`, `drop_fragments`)
- **Shape:** each accepted hull is one structure at the water level (0 m NAVD88). A dry-dock hull (N10) uses its ground instead.
- **Heights from the LiDAR:** where the 2022 LiDAR saw the same hull (30% of its cells 2 m or more above the water), its class-1 heights shape the hull after gaps are filled. This keeps photo_agrees's job of dropping moved ships, because the 2024 outline decides where a hull is.
- **Assumed heights:** where the LiDAR didn't see the hull, the hull is flat at an assumed height by vessel kind (`kind_defaults_m`, labeled "default (assumed by kind)"). Shadow-length estimates were not attempted.
- **Fragments:** LiDAR structure regions at least half inside a hull give way to it. Cranes and piers that only touch a hull stay (tested).
- **Counts:**
  - south_lidar: 44 hulls (18 LiDAR-shaped), 33 fragment regions replaced;
  - southwest: 18 hulls (8), 6 replaced;
  - east_riverfront: 4 hulls (3), 1 replaced.
- **Walls:** structure walls already used deck color × 0.85.

### Atlas test and redraws (GPU $2.13 of $5)
- **Atlas test** ($0.28): `test_ships_navyyard` and `test_ships_pier82`. The new hulls drew as ships: the carrier with its deck and island, the amphibious ships, and the SS United States with its funnels.
- **south_lidar:** 20 changed frames (96 with the ring), $1.44.
- **Per-frame review:**
  - **Kept, 19 frames:** the reserve fleet, carrier, amphibious ships, SS United States, New Jersey, the Packer Ave container ships and the barges read better.
  - **Reverted, frame_20_08** (Moshulu and Olympia): the LiDAR-shaped Moshulu's masts came out as tall towers. The frame keeps its step-1 (protected, flat) drawing.
- **east_riverfront:** 3 frames, $0.25, kept (T1's bulk carrier).
- **southwest:** 2 frames, $0.16, not used. They had no vessel, and the changes were small render differences.
- **Repaints:** each area was repainted with protection after its merge, one at a time, so the stale-known guards stayed satisfied.

### Invented water on the 75 vessel frames (repaired blobs, before → after)
- south_lidar: 5 blobs / 6,322 px → 2 / 918 px.
- east_riverfront: 0 → 0.
- southwest: 0 → 0.

### Map: philly v15 (`?area=philly&v=v15`; not frozen; viewer default stays v14)
- **Size:** 37,681 tiles per layer.
- **Seams:** identical to v14 except south_lidar|east_riverfront p90 3.16 → 3.15 and south_lidar|southwest max 8.85 → 8.84.
- **Crops at 2×:** v14 vs v15 for every vessel group in `output/review/vessels/crops_v15/`, with `contact_sheet.jpg`.
- **Place checks:** `output/review/places_v15/` (the Navy Yard, Penn's Landing, FDR Park, Penn Treaty, Chestnut Hill, the airport).
- **Still not right:**
  - The carrier's hull side and the SS United States's midships still carry window-like vertical lines (the model reads tall walls as façades).
  - The N10 dry dock is drawn with teal water.
- **Checks:** v14's freeze still verifies (`43fe09fa…`). 406 tests pass. Old City's SHA is unchanged.

## 2026-11-05 (evening): map bar and opening view

Stephen asked for three changes to the map page:

- **The "AI-generated illustration" badge is gone from the top bar.** The AI note stays in the credits footer and on the about page.
- **The "Show photo" toggle is gone, and the photo layer no longer loads.** That saves the second set of tile requests. The photo tiles stay in v14, which is unchanged and frozen. The about page's pointer to the toggle is removed.
- **The map opens close in.** With no `#x/y/z` link, it starts on City Hall at 4 map px per screen px, about 2 km of Center City across a laptop screen (`START_VIEW` in `viewer/viewer.js`). Shared links still open where they point, and the home button still shows the whole city.
- **Checked with Playwright** at 1440×900 and on a 390 px phone: no console errors, and the screen is filled with map.
- **The offline copy** gets the same files, keeping its `data-offline` flag.

## 2026-11-05 (later): about page fixes

- **The page couldn't scroll** (Stephen): it loaded `viewer.css`, whose `html, body { overflow: hidden }` lets the map own the mouse wheel. The page was cut off at the bottom.
  - **Fix:** the about page has its own `viewer/about.css`, and the about rules are removed from `viewer.css`.
  - **Checked with Playwright:** desktop, 360 px phone and dark mode all scroll to the bottom, with no horizontal scroll.
- **Restyled:** a sticky "Back to the map" bar, and a 1:1 pixel-art hero of City Hall's tower from v14 (`viewer/about-hero.webp`, with alt text). Serif body text, and sources as a two-line list (name, then what it's used for). Light and dark themes.
- **Text changes:**
  - the slideshow link (https://sstirling.github.io/prezis/presentations/worldplanningday/);
  - "foundational knowledge on GIS and data" (Stephen dropped "the").
- **The offline copy** gets the new files.

## 2026-11-05: about and credits page

- **New `viewer/about.html`, linked from the map's credits footer.** It opens with Stephen's two paragraphs. In the first, he approved three edits: the talk title in AP title case, "every building, street tree and piece of land cover", and Gemini described as making the style's training examples, not base images. The second paragraph is about vibe coding, with the repo link. The technical sections below it come from `data/README.md` and `README.md`:
  - how the map was made;
  - what to keep in mind;
  - every data source, with links where the docs record them;
  - the AI models and software, including the Gemini-trained style;
  - inspiration (tiny.london, isometric.nyc);
  - the frozen version.
- **Styles** are added to `viewer/viewer.css`. Checked at 1,280 px and 360 px wide, with no horizontal scroll.
- **Open before publishing:**
  - the slideshow link is a placeholder (`#slides-link`);
  - wording points are raised with Stephen (the talk title's capitalization, "every tree", "building base images");
  - the offline copy needs the new viewer files.
- **Not changed:** the footer's short credit (`map.json` `credits`) sits inside the frozen v14 folder, so it is left as is.

## 2026-11-05: preview flyover video

Stephen asked for a short video panning over the map at high zoom, as a preview.

- **New `scripts/29_flyover.py`.** It cuts each video frame straight from the frozen v14 Deep Zoom tiles, with no GPU and no browser. It pipes the frames to ffmpeg (the static binary from the new `imageio-ffmpeg` dependency, installed in the venv only). It renders the 30-second, 1080p cut in about 12 seconds.
- **Camera path in `config/flyover/preview.json`:**
  - Hold on City Hall's tower at 1:1.
  - Pan down Broad St to Washington Ave over 14 s at 1:1.
  - Pull back to the whole city over 10 s, then hold.
- **Pixel-art choices:**
  - Close-ups use nearest-neighbor at whole-number scales, and the pan keeps a constant scale, so pixels stay square and don't shimmer.
  - The zoom-out uses the coarser pyramid levels with a box filter.
  - Zooms interpolate scale geometrically and move the center in step with the zoom, so the pull-back stays anchored on Broad St.
- **Waypoints take an optional height (`z`, meters).** The first test aimed at City Hall's ground point, and the frame showed only the towers south of it, because in the isometric view those towers hide City Hall's base. Aiming at 110 m centers the tower.
- **A provisional credit line is burned in at the bottom right.** It will be replaced by the wording Stephen writes for the credits page.
- **Output:** `output/flyover/preview.mp4` (885 frames, 104.7 MB, H.264, yuv420p, faststart) and `output/flyover/preview_10s.mp4` (the first test, from the ground-point start).

## 2026-11-04 (night): fixes, then v14 frozen as the talk map; offline copy; hosting plan

Stephen (Nov. 4) asked for three things before freezing the map: fix West Fairmount Park, bring the four tree-border seams back down, and stop the lawn correction on the Cobbs Creek park strip. The GPU cap for these fixes was $4. Then freeze v14, make an offline copy, and plan hosting. He is writing the credits page, so it isn't written here. No commits, no LiDAR prune.

### Causes found, fixed test-first
- **Stale known pixels (pipeline bug).**
  - The tree redraws ran in parallel. Roxborough's redraw (launched 5:32) read germantown's band frames while germantown's own redraw was merged but not yet repainted (done 5:43). North and upper_north read each other mid-redraw the same way.
  - Band overrides went stale too. A later area's `water_band/` re-repaint of an earlier area's frame isn't rerun when that frame is redrawn. West_lidar's overrides kept 5 cells of south and north drawings from before the trees, and v13 showed those old drawings.
  - **New guards:**
    - `regions.stale_known` refuses known pixels older than their drawing.
    - `regions.in_flight_runs` refuses a known area that is still drawing.
    - Both are in `15_joint_sample.py`. `16_build_tiles.py` also refuses to build when any cell is older than its drawing.
    - Test: `test_stale_known_flags_frames_redrawn_after_their_repaint`.
  - The guards caught three stale states during this work. Each was fixed by repainting the affected area first.
- **West Fairmount box (not a pipeline bug).**
  - The light-green box was one whole cell, west_north frame_16_04 from the tree redraw. The model drew it lighter than the north_lidar cells above and to its right, which were known. North's frames were final when it ran (03:31 < 03:48).
  - It isn't a repair-strip artifact (that strip is 200 px; the box is the whole frame) or a water-repaint one (the repaint changed 0.1% of the frame). Fixed by redrawing the border frames.
  - The gray-blue cricket field (Belmont Plateau) is in frames 16_04 and 16_05. The model drew the dark, mown turf gray-blue. Redrawing 16_05 alone left a seam through the field, so 16_04 and 16_05 were redrawn together. The field is green now.
- **Cobbs Creek park strip:**
  - PPR's "Cobbs Creek Golf Course" property counts as a course (PPR "Golf" names), and 26% of it lies outside OSM's construction outlines. That part, the meadow between Olde and Karakung, got the golf correction.
  - New rule (`golf.ppr_construction`; test `test_ppr_golf_property_over_a_construction_course_is_construction`): a PPR golf property lying at least half over reviewed construction courses is construction as a whole.
  - west_north and west_lidar were rebuilt and re-rendered. 15 + 2 frames changed by 5,000 px or more and were redrawn. In the render, the strip now matches the 2024 aerial (beige meadow and earth), with no pale edges.
  - Two other approaches were tried and dropped. Closing the course outlines doesn't reach the meadow, which opens to the north. The courses' convex hull also swallowed the Samuel Rose Recreation Center.

### Redraws ($2.90 of the $4 cap)
| Run | Frames | Cost (est.) | Why |
|---|---|---|---|
| roxborough `_border` | 20 (81 with ring) | $1.26 | germantown and upper_north borders |
| west_lidar `_cobbs2` | 2 | $0.13 | Cobbs strip render |
| west_north `_fix14` | 25 (70 with ring) | $1.04 | north and upper_north borders, the West Fairmount box, the Cobbs strip |
| west_north `_fix14b` | 1 | $0.08 | wasted: roxborough has no cell in west_north's canvas, so it couldn't be known |
| roxborough `_fix14c` | 1 | $0.09 | the frame across from the redrawn west_north 12_02 (that seam had risen to 5.07) |
| west_north `_fix14d`, `_fix14e` | 1, then 2 | $0.13 + $0.17 | the cricket field |

- **Invented water** in the new drawings: roxborough 8 blobs (10,922 px), west_north 1 (2,491 px) and west_lidar 0.
- **Four real pools held** in roxborough (`config/invented_water_holds.json`).
- **Teal scan:** no teal lakes.

### Map: philly v14 (frozen)
- **Size:** 37,681 tiles per layer (illustration 4,656 MB, photo 883 MB).
- **Seams** (`output/philly/join_seams_v14.json`), medians v13 → v14 (v12 or earlier in parentheses):

| Pair | v13 | v14 |
|---|---|---|
| germantown\|roxborough | 4.03 | 2.77 (2.60) |
| upper_north\|roxborough | 4.01 | 2.56 (2.51) |
| north\|west_north | 4.80 | 2.48 (3.44) |
| upper_north\|west_north | 3.81 | 2.89 (2.63); max 7.26, the redrawn rail yard across the Schuylkill |
| west_north\|roxborough | 2.55 | 2.24 |

- All other pairs are unchanged.
- **Crops, before and after at 1:1** (`output/review/fix_v14/`): `seam_*.jpg`, `west_fairmount_box_1to1.jpg`, `cobbs_strip_map_v13_v14.jpg` and `cobbs_strip_photo_v13_v14.jpg`.
- **Place checks:** `output/review/places_v14/`, the same 11 places plus a Cobbs construction crop.
- **Freeze:**
  - `output/philly/FROZEN_v14.json`: 75,367 files, 5.54 GB. Tree SHA-256 `43fe09fa806d5d092a64c955e0dae5e9a6808e7017e4e2043dc0bd64c35e42bd`. It also lists the regions, run, prompt, LoRA and merged redraw runs.
  - Check it with `scripts/26_freeze_map.py --verify`.
  - The viewer now opens `philly` v14 by default. Older versions are kept.

### Offline copy
- **Folder:** `output/philly_offline_v14/` (5.4 GB), built by `scripts/27_offline_copy.py`. It holds the viewer, vendored OpenSeadragon, both v14 layers, the manifest, start scripts (macOS, Linux, Windows; `python -m http.server` on 127.0.0.1) and a README.
- **Search:** address search uses the City's online AIS API, so the offline copy turns it off and shows a message instead.
- **Check** (`scripts/28_check_offline.py`, Playwright Chromium with every host but 127.0.0.1 unresolvable):
  - It made 112 requests, 104 of them tiles.
  - None went off the machine, and none failed.
  - The request log is `output/review/fix_v14/offline_requests.json`; the screenshot is `offline_check.png`.

### Hosting plan (research only; README "The talk map")
- **Recommendation:** Cloudflare R2 behind a custom domain, likely $0/month at this size. Steps, rclone commands, CORS and caching headers are in the README.
- **Ruled out:** GitHub Pages (1 GB site cap), Cloudflare Pages free (20,000 files), Vercel (15,000 files per deploy).
- **License flags for public hosting:**
  - The City's 2024 aerial ("retains all rights") is in the photo layer and under the illustration. Confirm with maps@phila.gov.
  - OSM attribution should cover golf courses as well as façades.
  - The Gemini-trained LoRA must be disclosed.

### Other
- `viewer/index.html`: the description and alt text now say Philadelphia, not downtown.
- **Tests:** 398 pass. The Old City scene SHA is unchanged (`eaca1872…eaac4`).

## 2026-11-04 (later): tree-canopy woods and golf everywhere, Batch C drawn, the whole city in one map (philly v13)

Stephen (Nov. 3–4): tree-canopy woods everywhere (cap $25 for the redraws), the golf correction folded into the same redraws (cap $4 on top), Batch C (northwest, upper_northeast; cap $15), then a merged map of all 12 regions. The LiDAR prune is **not** approved: raw tiles kept, no `--apply`. No commits.

### Repaint fixes (tests first; detail in `data/README.md`)
- **Mapped water outside NHD** (`waterpaint.body_models`, `body_water`): each City (PWD) water polygon outside NHD, and each OSM golf water hazard, gets its own color model (median of its eroded interior; threshold capped at 40; at least 60% of the interior must match). The Manayunk Canal is now water. A "water" polygon over mixed lawn and paving (a dry basin) gets no model.
- **Tree canopies left out** of those models and of the repaint (`waterpaint.tree_discs`, `tree_mask`), so a creek polygon under woods doesn't learn canopy green.
- **Pond rings:** the invented-water repair grows each blob through its connected shore band (up to 12 px) and fills holes that are water-colored, ripple dashes or under 64 px, so a repaired pond no longer leaves a blue ring (roxborough's field pond).

### Golf (Stephen, Nov. 3; tests in `tests/test_golf.py`)
- `"golf_correct": true` in all 12 city region configs; off by default, so Old City is unchanged.
- `scripts/04n_fetch_golf.py` (Overpass, full geometry) → `data/raw/<area>_golf.json`. Courses: OSM `leisure=golf_course` without driving ranges, courses under 5 ha or disused ones, plus PPR properties named "Golf" (Walnut Lane). Cobbs Creek "Olde" and Karakung are reviewed construction sites (`config/golf.json`) and get no lawn correction.
- `lawns.correct_golf`: band hue 30–75, S 0.15–0.70, V 0.30–0.92. Fairways, greens and tees go to hue ~82 and 4% lighter; rough goes to the park target (hue 88). Bunkers and water hazards are left out, and wooded rough stays woods. No mow stripes.
- **Union League:** OSM names the Torresdale course (way/485880727) "Union League Golf Club". That name is unverified, so don't use it in captions without a source.
- **Before/after crops** (`output/review/golf/golf_before_after_<course>.jpg`; aerial, render, drawing; v12 vs v13): Byrne, Saint Martin's (bleached fairways now read as grass), Bala (the clubhouse pond survives as water), Juniata, Walnut Lane, Union League (new in v13), Cobbs Creek Olde and Karakung (left as graded earth).
- **Invented water on course frames** (redrawn frames, raw drawings, blob centers within 100 px of a course): 4 blobs / 37,274 px before, 4 / 32,404 px after. No rise.

### Tree-canopy woods everywhere
- `"woods_trees": true` in all 12 city region configs. Treetops from the neighboring regions' LiDAR grids (same projection origin) fill the area past a region's own LiDAR box (`lawns.merge_canopy_trees`, `05_build_scene.woods_trees`), so the woods don't stop in a straight line at region borders. Aligning the 7 m blocks across grids was tried and reverted, to keep the frames already redrawn consistent.
- **Redraws:** frames whose render changed by 5,000 px or more were redrawn with a 1-cell ring of finished frames held fixed (`--redraw ... --context 1`), run `qwen_joint_light8_fac_trees`, then merged into the main run (originals kept in `redraws/qwen_joint_light8_fac_pre_trees/`) and repainted with the holds.

| Region | Frames redrawn | GPU cost (est.) |
|---|---|---|
| germantown (two passes: own grid, then neighbor-grid trees; 46 distinct frames) | 46 | $2.26 + $0.39 |
| south_lidar | 47 | $3.04 |
| north_lidar | 37 | $0.97 |
| upper_north_lidar | 55 | $1.58 |
| west_lidar | 24 | $0.96 |
| west_north (+ 2 frames for the Cobbs lake, below) | 49 + 2 | $1.55 + $0.16 |
| southwest | 57 | $2.14 |
| east_riverfront | 10 | $0.83 |
| roxborough | 15 | $0.63 |
| lower_northeast | 85 | $3.20 |
| **Total** | **427** | **$17.71** (cap $25; golf was folded in, with no separate spend) |

- **Invented water in the redrawn frames** (raw drawings, before the repair): 54 blobs / 264,010 px before, 47 / 130,443 px after. Germantown's woods fell from 182,327 px to 35,668 px. Without germantown, 81,683 px before and 94,775 px after (+16%), mostly small blobs the repair fixes.
- **Review on the 2024 aerial** (`output/review/trees_invented_water_review.jpg`, `trees_invented_water_review_drawings.png`). New holds in `config/invented_water_holds.json`: a creek in the woods near the city line and a covered backyard pool (west_north), a covered courtyard pool (north_lidar), and the south fill-area channel box extended south. The three areas were repainted.
- **Missed by the scan, found by eye: a teal lake on the Cobbs Creek construction site** (west_north frames 14_17 and 14_18; `output/review/west_north_cobbs_lake_before_redraw.png`). The model drew the pale lawn-corrected park strip between the construction courses as a ~275,000 px lake at hue ~165°, outside the scan's water hue band (185–215°). Redrawn ($0.16); the redraw has no lake (`west_north_cobbs_lake_redraw.jpg`). A dry scan with the band widened to 160° found no other invented lakes: its other hits are real basins (the port and the wastewater plant) and pools, so the band was **not** widened (README open issues).

### Batch C ($15 cap)
| Region | Frames (new) | Gates | GPU | Cost (est.) | Invented water repaired / exempt (incl. holds) |
|---|---|---|---|---|---|
| northwest (trees) | 244 (35) | pass; 1 stadium excluded (8700 Ridge Ave, second footprint) | 41.9 min | $2.76 | 6 / 10 |
| upper_northeast (trees) | 697 (544) | pass after review; 3 stadium candidates excluded | 115.4 min | $7.60 | 123 / 69 |

- **Spend:** Batch C $10.36.
- **Reviewed on the 2024 aerial** (crops in `output/review/`):
  - **Stadium exclusions:** Fox Chase Cancer Center (7701R Burholme Ave), Jefferson Torresdale Hospital (10800 Knights Rd) and Philadelphia Mills (4301 Byberry Rd): not stadiums. The scene was rebuilt before drawing.
  - **Kept as real:** upper_northeast's largest LiDAR structures s1789, s374 and s2860, warehouses missing from the footprint layer.
  - **No needles.**
- **Invented-water holds:**
  - northwest: a garden pond and five backyard pools;
  - upper_northeast: two stormwater basins, three ponds, a pond in a meadow, a dark detention basin (likely wet; unverified) and an L-shaped pool.
  - Blobs under ~1,300 px were not reviewed one by one.

### Map: philly v13 (`?area=philly&v=v13`)
- **Coverage:** all 12 regions, 3,254 cells, 37,681 tiles (map 4,655 MB, photo 883 MB). Precedence (first listed owns shared cells): south, north, upper_north, west, west_north, southwest, germantown, east_riverfront, roxborough, lower_northeast, northwest, upper_northeast.
- **Join seams** (`output/philly/join_seams_v13.json`, 22 pairs), medians: 1.68–2.76 for most pairs.
- **Higher than before**, where redrawn woods meet a border:
  - germantown|roxborough 4.03 (was 2.60; max 9.87, the same lawn-tone step through a city block as in v12);
  - upper_north|roxborough 4.01 (was 2.51; the Schuylkill's color shifts at one edge);
  - north|west_north 4.80 (was 3.44);
  - upper_north|west_north 3.81 (was 2.63);
  - new pairs: lower_northeast|upper_northeast 2.49, roxborough|northwest 3.14, germantown|northwest 2.06.
- **Crops:** `output/review/join_seams_v13_worst_and_median.jpg`.
- **Place checks** (`output/review/places_v13/`; aerial, render, drawing):
  - **Read well:** Chestnut Hill's Germantown Ave, the Wissahickon at Valley Green (creek blue, woods as trees), Pennypack Park at Verree Rd and at Frankford Ave, Northeast Philadelphia Airport (runways, hangars), Philadelphia Mills (its stormwater pond blue), FDR Park (both lakes blue), Tacony Creek Park and Penn Treaty Park.
  - **Cobbs Creek Park:** the crop box fell mostly outside the city; the golf crops cover the Cobbs Creek corridor.
- **Defects found and not fixed:**
  - **West Fairmount Park at the north|west_north join** (-75.2088, 39.9966; worst seam, 9.36): part of the woods is drawn as flat green inside a straight-edged box, though the render has trees there. Nearby, a turf field is drawn gray-blue (`output/review/join_north_west_north_v13_render_vs_drawing.jpg`). A redraw of the frames on both sides of the join would cost ~$0.20.
  - **Cobbs Creek construction site:** with the construction courses excluded, the park strip between them is still lawn-corrected. Its pale green now ends in straight lines against the uncorrected graded earth (`output/review/golf/cobbs_construction_render_v12_v13.jpg`). This is the strip the model drew as a lake.

### Other
- **README:** the region-runner notes now cover trees everywhere, golf, and the invented-water review. The stale note that `s1762-0` was unreviewed is fixed (it has been in `config/qa_exceptions.json` since Oct. 28). New open issue: teal invented water.
- **Tests:** all pass. Old City scene SHA-256 is unchanged: `eaca18728d36a5de80ccb29fdc1e6b776be4d522434faa787cdd9a89802eaac4`.

## 2026-11-04: Batch B drawn: roxborough (woods as trees) and lower_northeast (philly v12)

Stephen (Nov. 3): hold roxborough and draw its woods as LiDAR tree canopies; lower_northeast with woods as in v9. No commits, no LiDAR prune.

### Tree canopies (tests first)
- **Option:** `"woods_trees": true` (or `"lidar"`), with `lawns.canopy_trees` and `05_build_scene.woods_trees`. Woods get the street-tree canopy geometry at LiDAR treetops, one per 7 m block.
- **Edge thinning:** density fades from 0 at the woods-mask edge to full ~15 m in (`TREE_EDGE_M`), deterministically, so the forest doesn't end in a wall.
- **Unchanged without it:** the other configs don't set it, and Old City's SHA is unchanged.
- **Test spot** (`test_wissahickon_trees`, ~$0.26 in all):
  - with thinning, 5,375 canopies;
  - invented water: 1 blob (2,731 px), against 4 blobs (8,990 px) unthinned and 0 in the current drawing;
  - the blue patch is on golf-course rough with no water in the aerial, so the repair handles it;
  - crops: `output/review/trees_test_thin_compare.jpg`, `trees_test_edge_1to1.png`.

### Reviewed data (all checked on the 2024 aerial; crops in `output/review/`)
- **New `config/structure_exclusions.json`** (`reviewed.drop_excluded_structures`, tested; a scene-build input in the runner): a 42,345 m², 21 m LiDAR "structure" on the Manayunk Canal strip is a rubble field in 2024. Dropped.
- **Stadium exclusions:** 8700 Ridge Ave (a care-home campus) and 8201 Torresdale Ave (Holmesburg Prison).
- **Needle exception:** 21880-1 at 5245 Bleigh Ave, a real elevated water tower (40.6 m, City record 137 ft).
- **Kept as real:** roxborough s1299 (a 46 m office tower past City Line Ave), lower_northeast s1485 (a 100,000 m² warehouse missing from the footprint layer) and s1618 (a rail and bus depot building).

### Bug fixed (test first)
- `10_repaint_water.py`: the band repaint read a known area's halo cell that area never drew (its own band, owned by a third area). It crashed on lower_northeast (upper_north_lidar frame_22_04). Missing frames now read as empty context (`existing_only`).

### Batch B ($15 cap)
| Region | Frames (new) | Gates | GPU | Cost (est.) | Invented water repaired / held |
|---|---|---|---|---|---|
| roxborough (trees) | 319 (190) | pass; 1 stadium excluded, 1 structure dropped | 55.0 min | ~$3.62 ($3.51) | 25 / 11 |
| lower_northeast | 539 (473) | needle gate stopped it; reviewed: water tower; prison excluded | 93.1 min | ~$6.13 ($5.93) | 17 / 8 |

- **Spend:** Batch B about $9.75. A roxborough run was stopped during its scene build, before any GPU spend.
- **Holds:**
  - roxborough: the Wissahickon Creek outside the water polygons, plus nine swimming pools;
  - lower_northeast: the Baxter Water Treatment Plant basins, a park pond, a dark basin, a creek in the woods, and four pools.
- **Map:** `philly` v12 (`?area=philly&v=v12`): 2,675 cells, 31,650 tiles.
- **Join seams** (`output/philly/join_seams_v12.json`), medians:

| Pair | Median |
|---|---|
| upper_north\|lower_northeast | 2.12 |
| germantown\|lower_northeast | 2.31 |
| east_riverfront\|lower_northeast | 2.40 |
| upper_north\|roxborough | 2.51 |
| west_north\|roxborough | 2.55 |
| germantown\|roxborough | 2.60 (max 9.87, a lawn-tone change in a city block) |

### Seen in the place checks
- **Wissahickon at roxborough|germantown:** roxborough's tree canopies stop in a straight line at the region boundary, and germantown's woods are v9-style brown blotches (`output/review/place_wissahickon_roxborough_germantown.png`). Trees on germantown's woods would fix it.
- **Manayunk Canal:** drawn as a grass strip. Its olive-green water likely misses the water repaint's color match against the brown river (`place_manayunk_main_st_canal.png`, `place_manayunk_aerial.jpg`).
- **Invented-water repair is partial on larger blobs:** the center is refilled but a blue ring stays (roxborough's field pond, frame_15_09).
- **Read well:** Frankford Transportation Center (the El terminal and curve) and the Wissahickon inside roxborough.

## 2026-11-03 (later): forest woods reverted (philly v11 = v9); tree-canopy test

Stephen (Nov. 3): revert the forest woods, run Batch B, and test tree canopies.

### Revert
- **Why forest mode failed:** a smooth, near-uniform green ground is read by the model as water. Invented water rose 4.7 times in the redrawn frames.
- **Drawings:** the pre-forest drawings were restored for west_north (53 frames), germantown (84) and southwest (83), all byte-identical to the saved originals. The three were re-repainted with the holds.
- **Configs:** the eight region configs no longer set `lawn_woods_mode`.
- **Code:** the woods feather now applies only in forest mode (`woods_grid(..., feather_m=0)` by default, tested). With that, the rebuilt scenes reproduce v9's render inputs bit for bit: west_north 210/210, germantown 294/294, southwest 404/404 and east_riverfront 227/227 frames identical.
- **Kept:** forest mode code and tests, off by default.
- **Map:** `philly` v11 (`?area=philly&v=v11`). All 16,872 deepest-level tiles are byte-identical to v9, and seams are identical (`output/philly/join_seams_v11.json`). v10 is kept for reference. The forest redraws cost ~$7.71 and are not used.

### Tree-canopy test (report only, not applied; ~$0.13)
- **`"woods_trees": "lidar"`** (`lawns.canopy_trees`, tested): woods get the street-tree canopy geometry at LiDAR treetops, one per 7 m block where the woods weight is over 0.5.
- **Test spot:** `config/test_wissahickon_trees.json`, identical to `atlas_wissahickon_fac` except the option. 5,933 canopies added (646 street trees before).
- **Drawn** in the original style. The woods read as dense trees, the creek stays blue, and there are no lakes in the woods.
- **Invented water:** 4 small blobs (8,990 px) on open ground at the golf-course edge, against 0 in the baseline.
- **Crops:** `output/review/trees_test_renders.jpg`, `trees_test_drawings.jpg`, `trees_test_drawings_1to1.png`.
- **Limit:** no trees beyond the area's LiDAR box (bbox + 100 m).

## 2026-11-03: forest-green woods tried and redrawn (philly v10); it invents lakes, so Batch B was not started

Stephen approved a forest-green woods fix with a redraw of the affected frames (cap $8), then Batch B. Batch B was **not** started: see the result below. No commits, no LiDAR prune.

### Built (tests first)
- **`"lawn_woods_mode": "forest"`** (`lawns.forest`): woods are shifted toward the renderer's tree-canopy green (hue 108°, saturation 0.55), with brightness remapped into 0.26–0.56, so the texture is kept and shadows can't go black.
  - **Skipped:** paving, mapped water and footprints (+1 m).
  - **Scope:** all woods, not only parks. Limiting it to park polygons made a hard edge at Cobbs Creek.
  - **Tests:** real aerial fixtures (Wissahickon, West Fairmount, Washington Square).
- **Feather:** woods weight feathered over ~16 m (`WOODS_FEATHER_M` 8 m, two box passes), tested. It softened the forest edge seen in `output/review/forest_westfairmount_join_nofeather.jpg`.
- **Configs:** set on all eight citywide regions.
- **Crops:** `output/review/forest_wissahickon.jpg`, `forest_westfairmount_join.jpg`, `forest_cobbs_creek.jpg` (`_nofeather` versions kept).

### Redraw (`15_joint_sample.py --redraw`, 1-cell known ring, original style)
| Region | Frames redrawn (ring) | GPU | Cost |
|---|---|---|---|
| west_north | 53 (118) | 25.8 min | ~$1.70 |
| germantown | 84 (215) | 47.3 min | ~$3.11 |
| southwest | 83 (202) | 44.0 min | ~$2.90 |
| east_riverfront | 20 (79) | not drawn | ~$1.15 projected; it would have passed the $8 cap |

- **Spend:** about $7.71. Redraws cost about $0.0145 per run frame, not $0.011 (the repair pass and ring).
- **Merge:** originals in `redraws/qwen_joint_light8_fac_pre_forest/`; repainted with holds.
- **Map:** `philly` v10 (`?area=philly&v=v10`). 897 deepest-level tiles differ from v9.

### Result: worse in places
- **Invented water in redrawn frames:** about 264,000 → 1,250,000 px, and blobs over 20,000 px went from 2 to 14. The model draws the smooth forest-green ground as lakes and rivers (`output/review/forest_invented_water/contact_sheet.png`).
- **After repair:** the fix repaints those blobs from the render, leaving flat pale-green areas that still carry some ripple dashes and pieces of blue lake (`output/review/forest_iw_germantown_frame_08_18.jpg`). A creek the old drawing showed is drawn as a dark gray stripe.
- **north|west_north join:** median 3.44 → 3.32, not the hoped-for 2.2–2.6. North's side was greened as lawn, west_north's side is now forest green, and the tone change still shows at 1:1 (`output/review/join_north_westnorth_after_forest_marked.png`).
- **v10 seams (medians):** north|west_north 3.32, upper_north|germantown 2.43, west|west_north 2.48, south|southwest 2.61, west|southwest 1.73. East_riverfront pairs unchanged.
- **Recommendation:** keep v9 as the current map. The pre-forest drawings can be restored at no GPU cost. Options for woods are in the report (for example, LiDAR-placed tree canopies in the render instead of a ground tint).

## 2026-11-02 (night): Batch A finished: reviewed data fixes, east_riverfront drawn, holds (philly v9)

Stephen approved the fixes below on Nov. 2. Original style throughout. No commits, and no LiDAR prune (`--apply` isn't approved).

### Reviewed data fixes (tests first: `tests/test_reviewed.py`)
- **`src/pixelphilly/reviewed.py`** is applied in `05_build_scene.py`. Unlisted footprints are untouched; Old City's SHA is unchanged.
- **`config/height_overrides.json`:** footprint 478499, 5458 Tacony St, is recorded at 138 ft. The aerial shows a small round tank in a scrapyard with almost no shadow, so the record is a data error.
  - Mode `neighbor`: the median height of footprints within 25 m, here 10.67 m from one neighbor. The footprint is kept out of LiDAR shaping.
  - The needle gate now passes on corrected data, not on an exception (`output/review/needle_478499_before_after.jpg`).
- **`config/stadium_exclusions.json`:** four non-stadiums that passed the seating-row rule, all checked on the 2024 aerial:
  - 8500 Essington Ave, the airport terminal and garages;
  - 4101 N Delaware Ave, Richmond Generating Station;
  - 3622-40 G St, a sawtooth-roof plant;
  - 3001 E Allegheny Ave, a pier warehouse.
- **Airport result:** southwest was rebuilt with the exclusion. All 404 renders are bit-identical to the ones drawn, because the footprint has a property-record facade and the seating-row wall color isn't rendered. So the redraw was skipped ($0), and the drawing stands as is.
  - Crops: `output/review/airport_render_before.jpg`, `airport_drawn_before.jpg`.
  - `renders_v1/` and `masks_v1/` keep the earlier renders and masks.
- **Runner:** the scene build now depends on both lists, so a change to either rebuilds scenes.
- **`15_joint_sample.py --redraw frames --context N`:** redraws a few frames of a drawn area, with the frames around them held at their finished pixels (`regions.redraw_plan`, tested). It's built and tested but wasn't needed this time.

### east_riverfront
- **Drawn:** 227 frames (193 new). Gates pass: no needles, no stadiums, facade match 0.996, alignment clean.
- **Cost:** 41.3 min of GPU, about $2.72 (estimated $2.50).
- **Batch A total:** about $13.28 of the $15 cap (west_north $2.53, germantown $3.37, southwest $4.66, east_riverfront $2.72).

### Invented-water holds (`config/invented_water_holds.json`; aerial review in `output/review/`)
- **southwest:** three boxes:
  - wet mud by a warehouse;
  - flooded refinery ditches and lots (three blobs);
  - standing water by a basin.
- **Repaired, not held:** sw_32_16 (a grass field), sw_11_11 (forest floor) and germantown 05_13 (a dry skate bowl, not a pool).
- **east_riverfront:** five boxes:
  - two warehouse detention basins;
  - a pond by Frankford Creek;
  - an I-95 stormwater basin;
  - water-treatment aeration tanks;
  - another warehouse basin.
- **Repaints:** both areas were re-repainted with `--invented-water fix`. Held: southwest 5 blobs, east_riverfront 8. The previous outputs are kept in `water_before_holds/`.

### Joins (`output/philly/join_seams_v9.json`), medians
| Pair | Median |
|---|---|
| south\|east_riverfront | 1.68 |
| west\|southwest | 1.84 |
| north\|east_riverfront | 2.17 |
| upper_north\|east_riverfront | 2.44 |
| upper_north\|germantown | 2.46 |
| west\|west_north | 2.60 |
| south\|southwest | 2.61 |
| upper_north\|west_north | 2.63 |
| north\|west_north | **3.44** |

- **north|west_north (3.44):** it runs through West Fairmount Park's woods. north_lidar's side was drawn before the woods rule, with everything greened. west_north leaves leaf-off woods as aerial, and the model drew them dark brown to near black.
  - Crops: `output/review/join_north_westnorth_worst_marked.png`, `join_north_westnorth_overview.jpg`.
  - This is a style question for Stephen: keep the woods rule, or turn it off or soften it and redraw the affected frames.

## 2026-11-02 (later): Batch A drawn in the original style; woods kept out of the lawn correction (philly v8)

Style: `qe2511_oldcity_r16_v1`, prompt "Redraw this render as isometric pixel art in the pixel philly style.", Lightning 8, run `qwen_joint_light8_fac`, the same as the four drawn regions. Those four were not rebuilt or redrawn. No commits.

### Woods in the lawn correction (tests first)
- **Problem:** leaf-off forest floor falls in the dormant-grass band; `atlas_wissahickon_fac` greened 42% of its park pixels.
- **Fix:** new config `"lawn_skip_woods": true` (set on the eight citywide regions only). The correction fades out where LiDAR canopy (cells > 2.5 m above ground, buildings excluded) covers 65–75% or more of the ground within 30 m (`lawns.woods_grid`, `sample_grid`; `05_build_scene.load_lidar_grid`, `woods_for`, `texture_local`). Calibration in `data/README.md`.
- **Tests:** real 200 m fixtures (Wissahickon, Washington Square, Clark Park) plus synthetic grids. On the fixtures' centers, the woods weight averages 0.875 for Wissahickon, 0.019 for Washington Square and 0.022 for Clark Park.
- **Crops:** `lawn_woods_*.jpg` in the session scratchpad. Inside the Wissahickon grid, corrected pixels fall 47% (the golf course stays green). Washington Square and Clark Park are essentially unchanged (−1.3%, −3.9%).

### Bugs found running the regions (each with a test first, except the sheet)
- `05_build_scene.py`: a clipped render tile's frames can form two pieces, so `reach.exterior` crashed (southwest). Fixed with `projection.outline_coords`.
- `18_qa_scan.py`: a needle on an unshaped footprint has an integer id, so `rsplit` crashed (east_riverfront). Fixed with `qa_scan.footprint_id`.
- `10b_scan_invented_water.py`: the contact sheet asked for known-band frames the region never drew (southwest). It now reads only drawn frames. New `--from-redraws` scans the drawings before the repaint and its fix.
- New `scripts/25_join_seams.py` and `regions.owner_edges`: seam ratio per border between regions in the merged layout. On v7 it reproduces the earlier join medians (2.17–2.50).

### Batch A (`scripts/22_run_region.py`, gates on, $15 cap)

| Region | Frames (new) | Gates | GPU | Est. | Invented water repaired / exempt |
|---|---|---|---|---|---|
| west_north | 210 (108) | pass | 38.4 min, ~$2.53 | $2.31 | 15 / 4 |
| germantown | 294 (254) | pass | 51.2 min, ~$3.37 | $3.23 | 26 / 10 |
| southwest | 404 (255) | pass | 70.7 min, ~$4.66 | $4.44 | 15 / 15 |
| east_riverfront | 227 (193) | **stopped: needle** | not drawn | $2.50 | |

- **Spend:** about $10.56 (estimated from server time). Actual cost ran 5–10% above the $0.011-per-frame estimate.
- **east_riverfront's needle:** footprint 478499, 5458 Tacony St: 38 m², 42.1 m, City record 138 ft. It's outside the LiDAR box, so it has a single height. The aerial shows a small round structure, possibly a tank or stack, and is inconclusive (`output/review/needle_478499_5458_tacony_st.jpg`). It awaits review.
- **QA to review:**
  - southwest: "stadium" 8500 Essington Ave is the airport terminal and garage complex, a likely false positive (`output/review/southwest_stadium_8500_essington.jpg`).
  - east_riverfront: three "stadiums" (4101 N Delaware Ave, 3622-40 G St, 3001 E Allegheny Ave).
- **Join seams** (`output/philly/join_seams_v8.json`), medians: west_lidar|southwest 1.84, upper_north|germantown 2.46, west_lidar|west_north 2.60, south|southwest 2.61, upper_north|west_north 2.63, north|west_north 3.44.
  - The worst edge, 8.75 (south|southwest, a rail yard by the Schuylkill), looks continuous at half scale (`output/review/worst_join_south_southwest.jpg`).
- **Invented water (dry run on the raw drawings):** `output/review/batchA_invented_water/contact_sheet.png` (20 largest). No holds were added; the candidates are listed in the report.
- **LiDAR prune:** `--apply` was refused by the permission system (irreversible deletion needs Stephen). A dry run would free 210 tiles (142.8 GB) and keep the 57 that the Batch B regions need.
## 2026-11-02: clean-style retraining stopped; the map keeps the original style

- **v2 retraining:** the first test of a full-quality clean style (Qwen-Image-Edit-2511, 40/24 steps, CFG 4, negative prompt; four settings on six stress frames, ~$1.02; `output/trainset_clean_v2/sweep/`).
  - **Better:** almost no invented cars and crisp outlines.
  - **Worse:** much flatter and simpler than the original. Rowhouse texture is lost, woods turn to empty lawn, colors go cartoonish, and a concrete tower turned glass-blue.
- **Decision (Stephen):** "demonstrably worse … use the original method." Retraining stopped before mass generation.
- **Clean-style spend in total:** ~$14.58 (Phase 1 ~$13.56, v2 sweep ~$1.02).
- **The citywide drawing** continues in the original style (`qe2511_oldcity_r16_v1`, run `qwen_joint_light8_fac`).
- **README licensing note** updated: the Gemini-derived style is disclosed and the decision recorded.
- **Clean-style code kept for reference:**
  - `src/pixelphilly/trainset_clean.py`, `scripts/23_build_clean_trainset.py`;
  - the v2 sweep and palette scripts;
  - `scripts/14_train_lora.py --profile clean`.

## 2026-11-02: clean style v2, steps 1-2 (sweep and palette; waiting for approval)

- **Context:** Stephen called Phase 1's A and B "huge steps back". v2 aims at a look he likes, with no Gemini or old-LoRA anything.
- **Code:** `scripts/25_clean_v2.py` (sweep, palette, palette-compare); `src/pixelphilly/palette.py` with tests first in `tests/test_palette.py` (8).
- **Sweep:** 6 stress frames (the v1 views where prompt-only Qwen invented the most color; one each of rowhouse, tower, woods, port, stadium, industrial) x 4 settings.
  - Settings: full Qwen-Image-Edit-2511, no Lightning, true CFG with a negative prompt (cars, people, text, clutter, noise, photo, 3d render...).
  - Uses the deployed `Editor.run` unchanged; nothing redeployed.
  - GPU: $1.02; 33.6 s per image at 40 steps, 20.3 s at 24.
  - Sheets: `output/trainset_clean_v2/sweep/sheet.jpg` and `detail.jpg`.
- **Result:**
  - Prompt P1 invents far fewer specks than P2 (mostly 0.1-1.3% vs. 1.2-4.5%); P2 turned a rail line into a blue river.
  - 24 steps look like 40.
  - **Problems:** leaf-off woods drawn as empty flat lawn; one roof drawn as a light-blue pool; ground colors shift strongly toward cartoon green.
- **Palette:** k-means k=56 with a fixed seed.
  - **Renders-only palette** (`palette.json`): too drab. Glass goes beige, lawns olive, the canal gray.
  - **Option palette from our own P1 targets** (`palette_targets.json`): keeps the look.
  - Compared in `palette/palette_options.jpg`.
- **Speck removal:** sieve the snapped index image (components of 40 px or less), remove only where the render lacks that color within 5 px, and only blobs at least 3 px thick, so mullions, lane lines and outlines survive.
- **No mass generation yet.** No commits.

## 2026-10-28 (night): clean-style Phase 1, A vs. B (no Gemini)

- **Goal:** replace the Gemini-trained style LoRA. Two candidates were drawn on 8 atlas spots against the old style. No config or doc was switched; the old LoRA is untouched.
- **Candidate A** (`qwen_joint_light8_nolora`): no style LoRA, prompt "Redraw this render as isometric pixel art."
  - `15_joint_sample.py` needed no change for this.
- **New terrain spots:** `atlas_wissahickon_fac`, `atlas_airport_fac`, `atlas_northeast_fac`.
  - Same pattern as the `_fac` spots, plus `"lawn_correct": true`.
  - Data fetched with 01–04k and 04c LiDAR (8 tiles). The airport's footprint query returned HTTP 400 once and worked on retry.
  - All three passed the alignment check, with 0 needles. Northeast had 8 LiDAR single-height fallbacks.
  - **Lawn correction at Wissahickon:** it shifted 13.4M of 31.6M park pixels, so the leaf-off forest floor is tinted green-yellow. The whole valley is parkland.
  - **Northeast:** OPA says 73% twins (post-war, ranch, conventional, bi-level) and 16% singles.
  - Old style and A drawn on all three.
- **Old style repaint:** the 5 facade spots now also have `--invented-water fix` outputs (they had never been repainted), so all variants are compared after the same post-processing.
- **Candidate B training set:**
  - New: `src/pixelphilly/trainset_clean.py`, `scripts/23_build_clean_trainset.py` and `tests/test_trainset_clean.py` (30 tests, written first).
  - **Filters:**
    - registration shift;
    - invented water;
    - flat share on land, 0.26–0.72;
    - invented color (saturated non-green specks) ≤ 1.2%;
    - near-copy: mean difference ≥ 13;
    - no-data gray ≤ 15%;
    - tone outliers;
    - speck median clean-up.
  - **Fixes during the build:**
    - flat share and tone are measured on land only, because the water repaint turned brown rivers blue and tripped both;
    - the no-data check now matches the renderer's exact (128, 128, 128); flat white roofs had been flagged;
    - the seed separator `__s` collided with `__south_lidar` and was replaced by `.seed<N>`;
    - the near-copy rule was added after a contact sheet showed the color filter favoring near-copies.
  - **Result:** 228 pairs kept from 523 tries on 332 views. The manifest is clean of Gemini, `redraw_v3` and old-LoRA references.
- **Training:** `14_train_lora.py --profile clean` (the old run stays the default). Run `qe2511_clean_r16_v1`: rank 16, 2,000 steps, samples every 1,000 on 3 held-out atlas renders. `check_config` passed first: 228 pairs, offline model path.
- **Candidate B drawings:** `qwen_joint_light8_cleanlora` on all 8 spots, plus the repaint fix.
- **Comparison:** `scripts/24_style_compare.py` writes `output/style/compare.html`, `.jpg`, `metrics.json` and `notes.json`.
  - **B v1 is worse than A on every spot:** more invented cars and colored specks (1.0–1.8% vs. 0.2–0.8%) and blockier texture.
  - **A** draws clean geometry but invents cars, confetti, apron planes and lawns on paving.
- **GPU** (`output/gpu_runs.jsonl`):
  - A drawings $0.64
  - old style and A on the new spots $0.77
  - trainset pilot, seed 0 and seed 1: $0.34, $1.68, $1.17
  - training $6.33
  - B drawings $1.07
  - estimated container overhead $1.56
  - **Total ~$13.56** (cap $14).
- **Tests:** full suite 344 pass (`tests/test_trainset_clean.py` 30 of them). No commits.

## 2026-10-28: Phase 2 follow-ups (Stephen's decisions)

- **Retired configs:** `downtown_lidar` and the 18 early atlas configs (`atlas_{franklinfield,30thst,artmuseum,cathedral,linc,cbp,cityhall,indhall,pennslanding}` and their `_lidar` twins).
  - **Where they went:** `config/retired/`, with their LiDAR tile lists in `data/raw/lidar/retired/`. Their outputs stay on disk.
  - **Why:** South Philly's map covers downtown, and the `_fac` atlas spots replace the old ones.
  - **Tests:** the landmark tests now use `atlas_cityhall_fac` (same box).
- **LiDAR pruned:**
  - first pass: 76 tiles, 49.7 GB, blocked by nothing;
  - after retiring: 45 more tiles, 44.4 GB.
  - Raw LiDAR on disk: 164 GB before, now about 65 GB. Deletions are recorded in `data/raw/MANIFEST.json`, with PASDA URLs to re-download.
- **Southwest region:** keeps its east edge at -75.189, covering the 2.4%-city cell at the Schuylkill mouth (~$0.60).
- **QA exceptions:**
  - added `s1762-0`, a truss portal on the elevated Walt Whitman Bridge approach (46 m, 7 m²), checked on the 2024 aerial;
  - the crane note `s1459-0` was corrected (it hadn't been in the CHANGELOG): a Delaware terminal bulk-unloading crane, 41 m, checked on the aerial Oct. 27.
- **Tests:** 340 pass.

## 2026-10-28: Phase 2 infrastructure for citywide runs (no GPU, no commits)

Test-first throughout; 336 tests pass (254 before). No GPU spend. Downloads: the city-limits polygon only.

### Clipping to the city line
- **New:** `scripts/04l_fetch_city_limits.py` fetches City `City_Limits/FeatureServer/0` (one polygon, Planning and Development) to `data/raw/city_limits.geojson`, recorded in the manifest.
- **`"clip_to_city": true`:** `projection.area_setup` passes bbox ∩ city to `frame_lattice(ground=...)`, which keeps only frames that intersect that ground swept up to `max_height_m` (`swept_screen_polygon`: the outline, the outline lifted, and each edge's quad, which is exact for a concave outline where a convex hull isn't). The rectangle and frame indices still come from the bbox.
- **Fetch extents:** `projection.is_clipped` now decides polygon fetches in `sources.fetch_area_features`, `03_fetch_imagery.py`, `nodata.py` and `05_build_scene.py`. `render_ground_polygon` follows the kept frames.
- **Tests:** `tests/test_city_clip.py`, 15 tests on synthetic polygons: whole bbox = plain clipping, triangle and two-piece grounds, height sweep, missing file, re-read on change, and the four existing regions' frame counts pinned.
- **Unchanged without the flag:** Old City scene rebuilt, SHA-256 `eaca18728d36a5de80ccb29fdc1e6b776be4d522434faa787cdd9a89802eaac4`. Frame lists, extents and ground polygons are identical for every existing config, including `south_lidar` (672 frames).

### LiDAR pruning
- **New:** `scripts/04m_prune_lidar.py` and `src/pixelphilly/lidar_tiles.py`. It's a dry run unless given `--apply`.
- **Rule:** a tile is deleted only when every area listing it is a LiDAR config with a grid holding `struct`, which is what `05_build_scene.py` needs to skip the LAS files. Tiles that LiDAR configs not yet fetched will need, by the PASDA index, are kept.
- **Records:** each deletion goes in `MANIFEST.json`: path, bytes, `deleted_at`, re-download URL, and the grids that replaced it.
- **04c changes:** `04c_fetch_lidar.py` now shares the tile selection, verified identical on six areas' saved lists, and skips downloading when the area's grid is cached.
- **Tests:** `tests/test_lidar_prune.py`, 12 tests.
- **Dry run today:** 196 tiles on disk (164.3 GB). It would delete 76 tiles (49.7 GB) and keep 120 (114.6 GB):
  - 54 are held by `downtown_lidar`, whose Oct. 22 grid predates `struct` (a tile can have several blockers);
  - 75 (70.3 GB) are needed by the new regions;
  - the rest by old atlas tile lists and `atlas_wissahickon_fac`.
  - Before the region configs existed, the same run found 132 tiles (100.3 GB).
  - 45 tiles (44.4 GB) are held only by `downtown_lidar` and the old atlas lists. Not applied.

### Region runner
- **New:** `scripts/22_run_region.py <area>` with `src/pixelphilly/region_runner.py`.
- **What it runs:** every fetch, build and check, then the stop gates, the detached GPU draw with known areas, the collect loop, the repaint with `--invented-water fix`, the 10b dry-run report and `output/<area>/region_report.json`.
- **Resumable:** steps are skipped by output freshness; the GPU launch is never repeated.
- **Gates:** alignment (the 09 rule, moved into `qa.alignment_failed`; same verdicts on all 1,354 existing report rows), needles vs. `config/qa_exceptions.json` (new: the 905-11 Walnut piece and crane `s1459-0`), facade match ≥ 0.95, and frames × $0.011 ≤ `--budget-usd`.
- **Tests:** `tests/test_region_runner.py`, 29 tests with a fake executor.
- **Checked against real data:**
  - `--plan` on `west_lidar` finds every step through the repaint already done.
  - Gates on the four drawn regions: North, Upper North and West pass. South stops on `s1762-0` (46.2 m, 7 m², near the Packer Ave terminal), which isn't reviewed yet.

### Regions
- **Configs:** eight new region configs, copied from `west_lidar` plus `"clip_to_city": true`.
- **Pre-flight:** `scripts/23_preflight_regions.py` with `src/pixelphilly/coverage.py` (4 tests). Table in the README.
- **Box changes:** from the first proposal, to close gaps found by the coverage check:
  - `lower_northeast` east to -74.970 (7.5 km² of Holmesburg–Torresdale riverfront was uncovered);
  - `west_north` south to 39.963 and west to -75.285 (the Cobbs Creek strip, 1.8 km²);
  - `east_riverfront` to -75.045 and 39.960;
  - `southwest` to -75.285, 39.865 and -75.189 (Schuylkill mouth);
  - `germantown` north to 40.082;
  - `northwest` to -75.245 and -75.170;
  - `roxborough` west to -75.270.
- **Result:**
  - Coverage: 0 uncovered cells out of 3,091.
  - Size: 2,934 run frames (2,052 new), about $32 at $0.011 per run frame, about 8.3 GPU hours.
  - LiDAR: 446 tiles to fetch, about 374 GB.
  - No region exceeds 700 new frames (largest: `upper_northeast`, 544 new, 697 in the run).

## 2026-10-27 (later): turf field and City Hall courtyard fixed (philly v7)

- **Turf field fill** (South Philly; it had come out gray-teal).
  - **Cause:** the "drawn green" band (hue 70–170, saturation 0.15) accepted a teal-gray pixel from the blob's edge.
  - **Fix:** the band is now hue 75–140, saturation ≥ 0.25, value 0.30–0.85. When the ring around a blob has no lawn, the fill uses the window's drawn lawn color.
  - **Test first:** `test_turf_fill_uses_a_real_lawn_green`.
  - **Result:** the field is now green, with its markings kept.
- **Invented lawn in City Hall's paved courtyard** (`invented_water.courtyard_lawn`, applied in the same `--invented-water fix` pass).
  - **First version:** open ground enclosed by buildings. It flagged 207 rowhouse block interiors, real backyards drawn green (dormant brown in the March aerial). Rejected.
  - **Rule now:** a courtyard is open ground overlapping a hole in ONE building's City footprint. It's flagged only where the aerial there is paving (saturation < 0.18). Then every greenish pixel within 25 m of the hole is repainted with the surrounding non-green paving color.
  - **Tests first:** the courtyard is found; a green or dormant-grass courtyard is left alone; a rowhouse block interior is not a courtyard; the whole patch is repaired, shaded grass included; a park across the street from a courtyard open to it stays green.
  - **Citywide dry run:** exactly one flag, the City Hall courtyard (7,036 px), now dark paving matching the aerial.
- **Map:** `philly` v7. Tests: 254 pass. No GPU cost, no commits.

## 2026-10-27: four regions redrawn with facades (philly v5), invented water fixed (philly v6)

- **Redraw:** all four regions redrawn with property-record facades, the evidence-based glass rule, OSM colors and the dormant-lawn correction (run `qwen_joint_light8_fac`).
  - **Order:** South first, then North (known South), then Upper North (known North) and West (known South + North) in parallel.
  - **GPU, ~$15.19:** South $7.42, North $2.96, Upper North $2.93, West $1.88.
  - **Merged map:** `philly` v5.
- **v4 → v5:**
  - **Improved:**
    - the Liberty Place and Market St towers are now blue glass;
    - Independence Hall's tower reads as brick with a white steeple;
    - parks are green instead of dormant brown;
    - rowhouse fronts are crisper.
  - **New problem:** the AI drew green grass in City Hall's shadowed courtyard, where v4 had invented a pool. The courtyard isn't in any park polygon, so the lawn fix didn't cause it.
- **Invented-water fix:** `10_repaint_water.py --invented-water fix`.
  - **Hold list:** reviewed blobs that can't be confirmed as invented are left as drawn and logged as "held" (`config/invented_water_holds.json`, `invented_water.apply_holds`, test first). Held:
    - the lower South Philly basins and mudflats (wet mud in the aerial, not in NWI);
    - a vegetated channel area and an olive mud patch in South Philly;
    - a sports court that is blue in the aerial;
    - an Upper North light-blue roof (building missing from the scene);
    - a pale West Philly basin.
  - **Repaired:** South 31, North 10, Upper North 10, West 11. Held: 15, 1, 1, 1.
  - **Spot checks:**
    - railroad cuts drawn as canals are now ground;
    - a West lot's blue patch blends in;
    - the held mudflats are unchanged;
    - the turf field drawn as a pool is now flat gray-teal: better, but not field green.
  - **Map:** `philly` v6, 12,186 tiles, 1.75 GB plus a 346 MB photo layer.
- **Tests:** 249 pass. No commits.

## 2026-10-26: landmark references in the joint sampler (Track 3, test only)

### Built
- `src/pixelphilly/landmarks.py`, tested in `tests/test_landmarks.py`:
  - Approved landmarks (status "ok", the primary photo; a hand-checked `coord_override` beats Wikidata's coordinate) are projected to canvas pixels.
  - Each point is lifted to half the height of its building: the tallest LiDAR part sharing the footprint id of the nearest scene footprint. That gives City Hall 166 m (its tower), where a plain 30 m radius gave 49 m.
  - Each landmark gets one window per grid: the window containing it whose center is nearest. Conflicts are assigned greedily. Without one window per grid, a landmark would see its reference on only half the steps.
  - Also new: a safety check (`check_frame`, experiment A's rule).
- `AreaSampler.joint_volume` gained an optional `landmarks` argument. Flagged windows are conditioned as a 2-image edit: [reference, render crop], with img_shapes [output, reference, render], as QwenImageEditPlusPipeline does. Reference encodings are cached once per landmark. All other windows, and the call without `landmarks`, are unchanged.
- `check_env` gained `_landmark_window_smoke`, which checks the token layout on a CPU. Deployed Oct. 26 with no tasks running.
- `scripts/15_joint_sample.py`:
  - `--landmarks` and `--landmark-baseline` (off by default) upload the reference photos and pass the window map.
  - call.json and result.json record the landmarks, windows, credits and timing.
  - On `--collect`, each landmark's frame is checked; a rejected frame is replaced by the baseline drawing and kept in `joint/<run>/rejected/`.
- `scripts/21_landmark_joint_compare.py`: `output/landmarks/joint_compare.jpg` and `.json`, including frame-border seam ratios.
- `data/landmarks/manifest.json`: Fairmount Water Works got `coord_override` from AIS. Its Wikidata point sits on the art museum, 56 m from the museum's own point. Script 19 now preserves `excluded_reason` and `coord_override`.

### Test run (qwen_joint_light8_landmarks; settings identical to qwen_joint_light8)
- Four atlas spots (City Hall, art museum, 30th St, Independence Hall): 17 landmarks in 32 windows. GPU ~$0.61 (4 x 124–147 s).
- Cost: a reference window takes 0.88–0.90 s per predict against 0.55 s plain (+61%). A reference adds ~4,000–4,200 tokens, about one more render crop. Peak memory is unchanged at 66.8 GB.
- Automatic check: 16 of 17 accepted; Eastern State was rejected (photo pasted in, central shift (54, 178)) and fell back.
- By eye: 1 better (Union League), 2 slightly better (the Comcast towers' glass), 6 unchanged, 1 minor artifact and 7 harmful, 6 of which the check accepted:
  - PSFS's "SFS" sign floats in its frame and in the Convention Center's
  - photo-like patches are pasted into PAFA, Merchants' Exchange and the Water Works river
  - Christ Church's window restyles a neighbor
- Frame-border seam ratios shift by −0.17 to +0.23; the Eastern State fallback frame rose 1.29 to 1.52.
- Conclusion: not safe to turn on. Experiment A's rule catches whole-frame photo copies but not local pastes or sign leakage.

## 2026-10-25: landmark references and experiment A (Track 3)

### Built
- `scripts/19_landmark_refs.py` and `data/landmarks/manifest.json`. The manifest covers 40 landmarks inside the mapped regions, with 102 reference photos:
  - 18 from LoC HABS/HAER (public domain)
  - 84 from Wikimedia Commons: 46 public domain, 11 CC0, 27 CC BY 2.0–4.0
  - no CC BY-SA. The license filter rejects it along with "No restrictions" and every other license.
  - Coordinates are from Wikidata P625. Where there is a street address they are checked against AIS: median gap ~40 m, max 225 m (the Convention Center, which covers several blocks).
  - Cathedral Basilica, Liberty Place and Old St. Joseph's have no acceptable photo; every candidate is CC BY-SA.
  - Photo choice is a keyword heuristic, and several picks are off-subject (paintings and documents in museum categories, game-day photos). Only the 4 photos used in experiment A are marked `reviewed`. The script keeps hand-set `reviewed` flags across rebuilds.
- `Editor.run` (`gpu/modal_app.py`): optional `style` and `references` job fields. References go before the render (`image=[*refs, render]`) because diffusers sizes the output from the last image. With neither field set, the call is identical to before. The result only gains `n_references` when references were used. `check_env` gained `_multi_image_smoke`, which confirms the pipeline still labels images "Picture N". It ran green on Modal. Deployed Oct. 25; no tasks were running on the app. Calls already in flight keep the container image they started with, so a deploy doesn't disturb them.
- `scripts/20_landmark_experiment_a.py`: experiment A, its scores, accept/reject rule and comparison sheet.

### Reference review (Oct. 25)
- Every candidate photo was checked by eye. Each one now carries `reviewed`, `pick` (primary, backup or null) and a `review_note`, and each landmark carries a `status` (ok, weak or needs_ref). Rerunning the script keeps all of these, along with references added during review and hand-fixed authors (`author_checked`).
- Result: 31 landmarks have a good primary photo and 5 have a weak one (Franklin Institute and Wanamaker's are postcards; Cathedral Basilica shows the dome only; Academy of Natural Sciences shows the entrance bay only; Citizens Bank Park is a distant strip). 4 have none: Reading Terminal, Navy Yard, Penn Museum, Old St. Joseph's.
- 9 photos were added from Commons searches, at most 2 searches per landmark and under the same license rule.
- Fixed attribution on two picks whose Commons Artist field was empty: the PMA photo (PD-self, Rgordon6) and the Union League photo (Beyond My Ken; we use the CC BY 2.5 option of its triple license).
- Outputs: `output/landmarks/picks.jpg` and `output/landmarks/picks.md`.

### Experiment A
- Inputs: City Hall and the art museum, as 1,024 px atlas crops. Settings: seed 0, style LoRA `qe2511_oldcity_r16_v1`, Lightning 8. Each landmark got 1 no-reference output and 2 references x 2 prompts.
- GPU: 137 s on an H100, ~$0.15 estimated. Weight load took 37 s, and each image took 5–8 s at a 64.3 GB peak.
- Accepted 8 of 10. The two rejects are prompt p2 with the first reference, where both landmarks were replaced by a restyled copy of the photo. The whole-frame registration shift caught only one of them (City Hall: −459, −165). The art museum's read (0, −1) because the bottom of the frame kept the render. The center shift and edge correlation caught both.
- See the README section for what improved.

## 2026-10-20: Old City pilot

### Research and approach
- Studied how tiny.london was built, from its [write-up](https://tiny.london/how/) and site code:
  - the pipeline is Google 3D Tiles → Gemini training targets → Qwen LoRA → joint denoising
  - the viewer is OpenSeadragon on R2
- Ruled out Google Photorealistic 3D Tiles as input. Maps Platform ToS §3.2.3 (a)–(c) bars storing it, creating content from it and using it to train AI.
- Chose City of Philadelphia open data instead: footprints with LiDAR heights, 2024 3-inch aerials, the tree inventory and PWD water.

### Built
- Shared projection module: WGS84 → local azimuthal-equidistant meters → isometric screen pixels, with frame lattice and three.js camera parameters.
- Data downloaders with a provenance manifest. Each downloader pages through ArcGIS results and checks the server count matches the download. Raw files are never overwritten, and a raw file fetched for a different extent is refused rather than reused.
- Scene builder:
  - aerial mosaic
  - building extrusion data with the height rule
  - per-building wall color from the aerial
  - tree canopies from trunk diameter
  - QA report
- three.js renderer driven by Playwright. It runs on the GPU through ANGLE/Metal on Apple silicon.
- Alignment check comparing WebGL masks with an independent Python rasterization.
- Gemini 3 Pro Image redraw script:
  - versioned prompt
  - per-frame water sentence
  - call cap and resumable runs
  - JSONL call log
- Self-contained comparison page with wipe sliders, mosaics and a river overlay.

### Changes made during the build
- **Camera bearing 15° → 54°.** Philadelphia's grid in Old City runs at a bearing of ~9°, measured from footprint edges, so a 15° view left streets nearly parallel to the frame. That looked like a tilted top-down map. At 54°, the grid sits at 45° to the screen, matching isometric-nyc's relationship to Manhattan's grid. This needed a larger fetch extent, so the raw data was re-downloaded.
- **Texture mapping: affine → quadratic fit.** The larger, ~3 km extent made the affine Web Mercator fit drift 0.28 m. The quadratic fit's worst error is 0.05 mm.
- **Ground texture cap 8,192 → 16,384 px.** The full z19 mosaic (12,800 px) now loads without downsampling. The renderer refuses textures over the GPU's limit rather than letting WebGL degrade them silently.

### Tuning the look (three prompt versions, two test frames each)

The test frames are frame_02_02 and frame_03_02, in the Old City core near 2nd and Arch. All six calls succeeded, ~16–17 s each, for about $0.80 in total.

"Flat share" is tiny.london's photo-copy test: the share of pixels whose 3×3 neighborhood is flat (tolerance 6 levels here). tiny.london's careful redraws scored 0.42–0.55 and half-copies 0.18–0.35. Our tolerance may differ from theirs, so compare our scores with each other, not with those ranges.

| Version | Render input | Prompt change | Flat share (02_02 / 03_02) | Result |
|---|---|---|---|---|
| v1 | aerial, walls take roof color | fidelity-first, style-only | 0.50 / 0.32 | Clean illustration, not pixel art. Everything beige. Invented a grove in a park. |
| v2 | walls ≤20 m tinted toward brick | true pixel art, "richer, more saturated", keep render colors | 0.37 / 0.27 | Copied more photo texture. Color inconsistent: one frame went tomato red. |
| v3 | brick tint + 5 px median-filtered aerial | v1 wording + pixel-art lines; keep hue, drop "saturated" | 0.48 / 0.40 | Best. Consistent muted brick across frames, real pixel edges, cars gone, less invention. |

Other findings:
- Every redraw registered against its render at scale 1.00 with zero pixel shift (phase correlation on edges), so frames can be stitched without drift.
- The deterministic pixelize step (`07b_pixelize.py`, since renamed `11_pixelize.py`: 2× box downscale, shared 40-color palette, nearest upscale) made v2 look mushy because v2 had copied photo texture. It is kept as an option to retry on v3.
- Earlier, the first redraw attempt failed with 429 RESOURCE_EXHAUSTED: this model has a free-tier quota of 0. Billing was enabled on the key's project. The redraw script now stops at the first quota error and counts cost only for calls that returned an image.

### Full Old City run (v3, all 30 frames)

- **Run.** 28 more calls, all succeeded (~16–18 s each). Total model spend for the pilot is 36 successful calls, about $4.82 at standard pricing.
- **Registration.** 28 of 30 frames match their render with zero shift, and frame_00_04 is off by 1 px. frame_05_01 reports a 155 px shift because the model invented a block of waterfront buildings on what the render shows as open river (99% water by the PWD layer).
- **Flat share.** Min 0.26 (frame_05_04), median 0.56, max 0.95 (open-water frames).
- **Seams.** This uses tiny.london's measure: the mean color jump across frame borders divided by the mean jump between neighboring pixels everywhere else. The render scores 1.08; the stitched redraws score 4.37, so there are strong seams.
  - On land they show as tone shifts between frames.
  - On the river they are glaring: each frame chose its own water color (blue, brown, olive, tan).
- **Other artifacts:**
  - The Ben Franklin Bridge was drawn from its flat photo and shadow, not as a structure.
  - One boat survived despite the prompt.
  - A tall white building got a tan wall face in frame_02_02.
- **What would fix the seams and the water.** Per-frame prompting can't. This is exactly what tiny.london solved with a fine-tuned model and joint denoising of the whole canvas, plus an OpenStreetMap water check and repair. Cheaper partial steps:
  - re-run hallucinated frames
  - pin the water to one color in post-processing using the water polygons, after adding the New Jersey half from OpenStreetMap
  - snap all frames to one shared palette with the pixelize step

### Fixes after the full run

1. **Redid frame_05_01.** One call, $0.13.
   - The first try is kept as `output/redraws/redraw_v3/rejected/frame_05_01_try1.png`, with the reason logged.
   - The new redraw sits within 2 px of the render and dropped the invented block, but still drew a few small buildings on a pier corner that the render shows as lawn.
   - `07_redraw.py` gained `--redo/--reason` for this.
2. **Repainted the water** (`10_repaint_water.py`).
   - Added the USGS NHD water area (`04b_fetch_water_nhd.py`) because the PWD layer stops at the state line.
   - Of 6.9 million NHD pixels in the mosaic, 5.9 million passed the open-water test and were repainted. The other 1.0 million were kept: bridge deck and shadow, piers, boats, shoreline.
   - Seam ratio 4.39 → 3.69 at full resolution.
3. **Pixelized** (`11_pixelize.py`, renamed from `07b`; now runs on the water-repainted frames by default).
   - At full resolution the seam ratio rose to 5.28. That is an artifact of the measure: inside each 2×2 art pixel the neighbor jump is zero, which shrinks the denominator.
   - Measured at art-pixel scale (all mosaics downscaled 2×, frame size 512): render 1.08, raw redraws 3.19, water-repainted 2.66, pixelized 2.64. The palette snap does almost nothing for seams, since a shared palette keeps each frame's tone.
   - Visually it is worse: dark outlines merge into wall colors, and roofs get speckled.
   - Kept as an option; the comparison page defaults to the water-repainted stage.

Also added `src/pixelphilly/qa.py` (seam ratio, flat share, registration shift) with 4 tests; 15 tests pass.

Total model spend for the pilot: 37 successful calls, about $4.96 at standard pricing.

**Still unsolved:**
- Tone shifts between frames on land.
- The bridge drawn from its photo shadow.
- A few water patches near piers that kept the model's color.
- The small invented buildings on the pier in frame_05_01.

The land tone shifts are what tiny.london's joint denoising solves. A cheaper experiment would be to match each frame's color statistics to its neighbors where they overlap; that would need overlapping frames, which the current lattice doesn't have.

## 2026-10-24 (overnight): Upper North and West Philly, merged map philly v4

Stephen authorized an unattended run: Upper North, then West Philly, with a $15 GPU cap, a stop on anything troubling and no commits. **Spent: ~$4.92** (two join tests $0.27, Upper North $2.80, West $1.85).

### Built
- **Multiple neighbors** (subagent, tests first), so West could be held against South and North at once:
  - `--known-area a,b` in precedence order;
  - known pixels taken from the merged map's own sources, including water-band overrides (`regions.cell_sources`, `known_sources`);
  - per-owner `water_band/<owner>/` re-repaints;
  - ripples placed in the root area's (South's) coordinates through the chain (`ripple_root`);
  - unions of N areas in `16_build_tiles.py`;
  - `15_joint_sample.py --plan-only`.
  - 118 tests pass.

### Upper North (`config/upper_north_lidar.json`, Allegheny Ave to ~Wingohocking St)
- **Size:** 235 frames, 200 new and 35 held from North. 36 new LiDAR tiles.
- **Build:** 28 min, 4.75 GB. 40,344 footprints shaped. 740 structures, the largest checked on the aerial (all real: a hospital-scale building, a school, industrial buildings and a garage missing from the footprint layer, one construction site, a trailer row).
- **Checks:** no needles, no stadiums. Alignment PASS (tolerant IoU min 0.9998).
- **Join test:** 2.05–2.41. Full drawing 42.5 min, ~$2.80.

### West Philly (`config/west_lidar.json`, 40th St to Cobbs Creek, Baltimore Ave to Girard Ave)
- **Size:** 158 frames, 132 new; held: 24 from South, 2 from North (plus 3 South cells re-repainted by North). 20 new LiDAR tiles.
- **Build:** 22 min, 4.3 GB. 43,948 footprints shaped. 702 structures, the largest checked on the aerial.
  - All are real buildings. Most sit just past the city line in Upper Darby, where the City has no footprints, so LiDAR structures stand in for them up to where City imagery ends (past that, no-imagery clearing applies, as on the New Jersey side).
- **Checks:** alignment PASS. Join test 2.02–2.36, plus one 4.42 edge that wasn't visible at 1/3 scale.
- **Drawing:** 28.1 min, ~$1.85.

### Merged map `philly` v4 (`?area=philly&v=v4`; v3 = without West)
- **Size:** 1,202 cells (South 672, North 198, Upper North 200, West 132). 12,186 tiles, 1.7 GB plus the 289 MB photo layer.
- **Search:** "3601 Market St", "4000 N Broad St", "1020 Pattison Ave" and "5200 Market St" all map inside.
- **Seam ratios by edge type** (frame edges; 1.0 = invisible):

| Edges | Count | Median | p90 | Max |
|---|---|---|---|---|
| Inside each region | 233–1,100 | 0.99–1.01 | 1.17–1.27 | |
| South / North | 28 | 2.27 | | 4.23 |
| North / Upper North | 28 | 2.45 | 4.62 | 5.90 |
| South / West | 14 | 2.30 | | 4.60 |
| North / West | 3 | | | 6.94 (corner, see below) |

  - **Worst joins**, all land on large flat surfaces: a grass-texture change across a ball field, faint lines through parking lots.
  - **The most visible (6.94):** at the North/West corner in a park, a pool is drawn dark navy on one side and light blue on the other.
  - All are recorded in the README "Open issues" table.

### Storage
- LiDAR on disk is now 153 GB (git-ignored). The cached height grids would allow deleting the raw LAS files for finished regions.

## 2026-10-24: North Philly, the first region drawn next to an existing one (philly v2)

Stephen chose North Philly next, built with region machinery so the city can grow past one canvas (~1,300 frames, the 4-hour GPU cap).

### Built
- **Shared projection.** `"projection_origin"` in configs (`projection.local_frame`). Test first: the same lon/lat lands on the same screen pixel in both areas, and frames sit on one 1,024 px lattice.
- **Known-band conditioning.**
  - `joint_denoise(..., known=(x0_known, mask), start=...)`: RePaint in flow-matching form. CPU tests check exact reproduction of known cells, unchanged output with no band, and the repair invariants.
  - `AreaSampler.joint_volume(..., known_frames, repair_width_px, repair_sigma)` VAE-encodes the neighbor's drawn frames. `15_joint_sample.py` adds `--known-area`, `--only-near-known` (boundary test), `--repair-*` and `--known-ramp`.
  - `regions.py` holds the mask, union and placement helpers.
- **Join tests on a 3 × 3-frame patch at Broad St** (~$0.12–0.16 each; seam ratio across the join, 1.0 = invisible):

| Variant | Join | Inside the region | Notes |
|---|---|---|---|
| Ramped mask (8 cells) | 6.4–8.3 | ~1.0–1.6 | Latent blending made an olive smear: rejected |
| Hard mask | 2.0–2.8 | | |
| Hard mask + repair (σ 0.64, 200 px) | 1.6–2.5 | | Straddling roof reconciled. Chosen |
| Repair σ 0.83, 300 px | 1.55–2.8 | | No better |

  - An image-space crossfade measured 0.12, but only by blurring the join. Rejected for pixel art.
- **Rail mask (`04e_fetch_rail.py`):** SEPTA Highspeed Lines route L (the El, 8 m buffer) and City Railroad Lines fcode 1700 (5 m), researched first. Test first (`test_rail_mask_buffers_the_el_and_surface_track`).
- **Alignment check:** now judged on a 1 px tolerant IoU (`tolerant_iou`, test first).
  - **Why:** North's dense rowhouse frames scored raw IoU 0.966 with zero shift. The cause is the Python rasterizer drawing each vertical wall 1 px wider than WebGL.
  - A real 4 px offset still fails. Raw IoU stays in the report.
- **Structures, vegetation false positives** (found in North's QA scan, checked on the aerial).
  - **Cause:** cemetery trees, a roadside tree line and a ring of trees around a field passed the roughness test, because only flat cells become candidates.
  - **Fix:** a solidity floor of 0.6 (trees 0.32–0.52, real objects 0.70–0.99). Five real-data fixtures; subagent.
  - **Cost:** some lacy real clusters (a shed, container groups) now stay flat, as before structures existed.
- **Water repaint for region runs (bugs found running North).**
  - **Crash:** it expected drawings for the 41 band frames. It now writes only drawn frames, reads South's finished frames as halo context and uses South's ripple coordinates.
  - **Dark line at the join:** a hard dark line in the Schuylkill at the join (seam 7.61). South's repaint had drawn a shore band along its old lattice edge.
  - **Fix:** South's band frames are re-repainted with North as context (`water_band/`). Changes are confined to water: 2,096 px in one frame.
- **Merged maps:** `16_build_tiles.py --areas ... --name philly` builds the union pyramid with band overrides. The fit stays at 1.4e-6 px over the union, and the viewer is unchanged.

### North Philly
- **Area:** bbox [-75.205, 39.975, -75.125, 40.005]. 239 lattice frames: 198 new, 41 band.
- **Data:** 71,986 footprints, 41 LiDAR tiles (27 new).
  - The USGS NHD service stalled. The NHD and LiDAR downloads were restarted in parallel (NHD with 12 one-minute retries).
- **Build:** 27 min, 3.8 GB.
  - 57,969 footprints shaped.
  - 612 structures kept after the vegetation fix. The largest are East Park Reservoir's covered tanks and buildings missing from the footprint layer.
  - No needles, no stadiums.
- **Alignment:** PASS (tolerant IoU).
- **Drawing:** 44.8 min, ~$2.95. Region total including boundary tests ~$3.48.
- **Merged map `philly` v2:** 870 cells (South 672, North 198), 9,290 tiles, 1,164 MB plus a 195 MB photo layer. v1 has the water line and is not used.
- **Join seams on v2:**

| Edges | Median | p90 | Max |
|---|---|---|---|
| Join, 28 edges | 2.36 | 2.99 | 4.31 |
| Inside North | 1.02 | 1.29 | 2.22 |
| Inside South near the join | 1.02 | 1.23 | 1.73 |

  - The worst remaining join edges are all land, where the regions drew straddling content slightly differently: a grass-texture change in the park and a faint line through a parking lot. Invisible at browsing zoom; in the README "Open issues".
- **Tests:** 113 pass. Old City byte-identical.

## 2026-10-23 (night): LiDAR structures (ships, containers) with a highway mask and photo check

Stephen flagged ships and cranes at the Navy Yard and port. Neither is in the footprint layer, so they were flat aerial texture.

### Built (tests first; subagent)
- **`dsm_from_las(..., with_struct=True)`:** a class-1-only surface grid (bridge class 17, water, ground and noise excluded). Caches without it are regridded.
- **`lidar.structures()`:** flat LiDAR objects with no footprint.
  - Rules: 2.5–90 m tall, outside footprints by 1.5 m, ≥ 60 m², median 3×3 roughness < 0.3.
  - Roughness measured: containers 0.02, ship 0.03, roofs 0.06, tree canopy 1.4–1.9.
  - Each region is shaped with the existing stepped parts. Ids are `s<region>-<part>`.
  - Walls take the object's aerial color ×0.85, with no brick tint.
  - Ships are protected from the water repaint automatically (its mask comes from rendered silhouettes).
- **Highway mask.**
  - **Why:** the vendor labeled most of I-95's deck class 1, not bridge class 17 (one ramp: 186,515 vs. 12 points), so the viaducts came through as structures.
  - **Fix:** a new `scripts/04d_fetch_highways.py` fetches City `Street_Centerline` with `CLASS` 1 (expressway), 9 and 10 (ramps). Buffers are 14 m for mainlines and 7 m for ramps.
  - `fetch_features` gained a `where` parameter (default unchanged).
  - North Philly will also need a rail layer for the El.
- **2022 LiDAR vs. 2024 photo check (`photo_agrees`).**
  - A structure is dropped when ≥ 50% of its pixels match the ground ring around it (within 25 RGB levels), or over water when ≥ 90% are one color.
  - Calibrated on real regions:

| Region | Same as ring | Result |
|---|---|---|
| Carrier | 0.03 | kept |
| Ship gone by 2024 | 0.97 | dropped |
| Containers | 0.18–0.29 | kept |
| Empty pavement | 0.63–1.00 | dropped |

  - Known miss: a plain roof matching the pavement around it is dropped (one small Navy Yard building without a footprint).
- **ArcGIS count query:** it now retries error bodies (`query_json`; failed twice Oct. 23). Test first, separate subagent.
- **QA scan:** reports the structure count and the 20 largest.

### Atlas test (`output/atlas/structures_compare.jpg`)
- **Spots:** `atlas_navyyard_lidar`, `atlas_packer_lidar`, `atlas_i95_lidar`, plus `atlas_indhall_lidar` as the tree regression. All four PASS alignment. GPU ~$0.54.
- **Navy Yard:**
  - The mothballed carrier (19 m, 15,381 m²) and two pier ships are 3D hulls.
  - The ship gone by 2024 is dropped.
  - The drawing model draws the carrier as a gray multistory building with windows, so it has volume but doesn't read as a ship.
- **Packer Ave terminal:**
  - The I-76 viaduct is masked, and empty 2022 container spots are dropped.
  - Container blocks keep their colors, but the change from v1 is modest.
- **I-95:** no viaduct walls. The kept structures are rows of parked trailers, which are in the 2024 photo.
- **Washington Square:** no structures.
- **Missing footprint:** a 79 m building near Independence Hall with no City footprint is now drawn.
- **Cranes:** still not addressed (their lattice booms are too sparse).
- **Tests:** 80 pass. Old City byte-identical.
- **Not yet applied** to downtown_lidar or south_lidar.

## 2026-10-23 (evening): downtown + South Philly, one canvas (south_lidar v1)

Stephen chose South Philly and the stadiums as the next ring, drawn with downtown as one combined canvas so there's no seam, and including the Navy Yard.

### Pre-flight
- **Area:** bbox [-75.205, 39.880, -75.125, 39.975], ~72 km².
- **Frames:** 672 (plan limit 900). 58 render tiles.
- **Viewer lon/lat fit:** max error 8.6e-7 px, so the cubic still holds.
- **LiDAR:** 113 tiles (60 on disk, 53 new).

### Data
- 115,885 footprints, 53,072 trees, 124 PWD and 26 NHD water polygons, 26,215 z19 imagery tiles (13,426 new). Fetched Oct. 23.
- The PWD fetch failed once with `KeyError: 'count'`: the count query returned an ArcGIS error body, and that path doesn't use the error-body retry. It succeeded on rerun. The count query should get the same retry (to do).
- LiDAR on disk is now 85 GB.

### Build and checks
- **Scene build:** 69 min, 3.9 GB peak RAM (less than the 9–10 GB estimate). 104,846 footprints shaped into 232,853 parts; 1,107 single-height fallbacks. Grid cache 1.46 GB.
- **Alignment:** 472 of 476 checked frames pass. The four exceptions (`frame_11_16`, `frame_31_23`, `frame_30_24`, `frame_35_15`; IoU 0.944–0.965) all have zero shift.
  - Their diff images show 210–790 mismatched pixels, all one-pixel fringes on rows of small structures (port and Navy Yard).
  - Reviewed and accepted. Downtown's earlier `frame_09_18` exception doesn't recur, because the lattice differs.
- **New QA gate:** `scripts/18_qa_scan.py` (`src/pixelphilly/qa_scan.py`, test-first in `tests/test_qa_scan.py`), plus a `lidar_stadiums` QA key in `05_build_scene.py`.
  - Stadiums: exactly the Linc, Citizens Bank Park and Franklin Field. The Wells Fargo Center (roofed) correctly does not pass.
  - Needles: only the known 905-11 Walnut St piece.

### Drawing
- **Time and cost:** 119.6 min on one H100, ~$7.87. 2,594 windows, 69.3 GB peak.
- **Seams:** median 1.009, 95th pct 1.38 (1,100 frame-border segments). Downtown v4 was 1.003 / 1.43.
- **Tiles:** v1 is 6,535 tiles (854 MB) plus the 141 MB photo layer. Viewer: `?area=south_lidar&v=v1`.
- **Spot checks:**
  - The Linc and CBP: open bowls with tiered seating.
  - The Wells Fargo Center: a roofed arena.
  - The Navy Yard: Central Green and offices.
  - The Packer Ave terminal: car lots.
  - East Passyunk and Italian Market rowhouse grids: clean.
  - City Hall: tower and William Penn.
  - The refinery-edge water was checked against the 2024 aerial; the basins and causeway are real.
- **Address search:** "1020 Pattison Ave", "1 Citizens Bank Way" and "1400 John F Kennedy Blvd" map inside the canvas through the viewer fit.
- **Tests:** 71 pass. Old City byte-identical.

### Known issues carried forward
- **New (Stephen): ships and cranes at the Navy Yard look unusual.** Neither is in the footprint layer.
  - Ships are flat aerial texture on the water, partly painted over by the water repaint.
  - Cranes are flat smears with their shadows.
  - Containers at the Packer Ave terminal extrude as brick-tinted buildings.
  - Now in the README's "Open issues" table.
- Construction sites.
- Stadium outer walls drawn with windows.
- Franklin Field's lower deck under the overhang.
- The CBP scoreboard cap.
- The Walnut St piece.

**Spend:** south_lidar ~$7.87.

## 2026-10-23 (afternoon): Penn's Quadrangle regression fixed, downtown_lidar v4

- **Bug:** in v3, Penn's Quadrangle (490261, 3600 Spruce St) passed the "wraps a field" test (its lawns are over 5,000 m²). Two pitched-roof strips were colored as seat risers, and its brick east wing drew gray and striped.
- **Test first:** a real-data fixture, `tests/fixtures/penn_quad_grid.npz`. `test_penn_quad_is_not_a_stadium_but_franklin_field_is` failed first.
- **Fix:** `stand_terraces` requires both a wrapped field and at least `MIN_STAND_ROWS` seating rows.
  - The subagent set it to 10. That still caught the Rivers Casino garage (1001-99 N Delaware Ave, 12 low split-level decks, confirmed on the 2024 aerial) and the Art Museum's stepped wings (12).
  - Raised to 20. The three stadiums have 30–42 rows.
  - Downtown now has 30 seating-row parts, all at Franklin Field.
- **Checks:** 67 tests pass, and Old City is byte-identical.
- **Atlas:** the Linc, Citizens Bank Park and Art Museum were re-rendered and redrawn (~$0.39), since their scenes had changed with the base and part-cap fixes. Sheet notes updated.
- **downtown_lidar v4:**
  - **Drawing:** 50.9 min, ~$3.35.
  - **Seams:** median 1.003, 95th pct 1.43.
  - **Alignment and needle scan:** unchanged (only the reviewed `frame_09_18` and the 905-11 Walnut piece).
  - **Spot checks:** the Quad is brick again, Franklin Field keeps its gray seating rows, and the casino is unchanged.
  - **Viewer:** `?area=downtown_lidar&v=v4`. v1–v3 are kept and not used.
- **Spend:** downtown_lidar total ~$13.64 (four full drawings). Atlas total ~$5.32.

## 2026-10-23 (later): Franklin Field stands, stadium base, downtown_lidar v3

Stephen: Franklin Field is open-air with two cascading decks, and the drawing showed a flat-roofed building. Tests first for each fix, then the fix (subagent), then verification.

### Causes and fixes (`src/pixelphilly/lidar.py`, `scripts/05_build_scene.py`)
- **Wrong base.**
  - **Cause:** the base came from ground in a ring outside the footprint. At Franklin Field the ring dips into the rail cut (base 7.0 m vs. the field at 11.7 m), so every part sat 4.7 m high and the field was a 4.7 m slab.
  - **Fix:** footprints with ≥ 500 m² of their own ground returns use the median of that ground, clamped between the ring's 10th percentile and its median. Interior ground can only lift a base that dipped into a cut, never above the street.
  - **Side effects:**
    - **Cira Centre:** now 133.0 m, matching its published 437 ft. It was ~5 m too tall.
    - **2301 Market:** now 130.7 m (City record 124.7–127.8 m). It was ~7.6 m higher.
    - **Citizens Bank Park:** the sunken field set its old base, which is now street level, and the tallest element (likely the scoreboard) is capped at 50.5 m instead of 71 m.
- **Seating rows merged.**
  - **Cause:** the 60-part cap coarsened Franklin Field's tiers until the upper deck's 15–19 m rows vanished.
  - **Fix:** the cap is now `max(60, built area / 100 m²)`.
- **Seat risers drew as brick.**
  - **Cause:** the 2 m faces between rows got the brick wall tint.
  - **Fix:**
    - `terrace_parts` marks mid-cascade strips (< 8 m wide, a same-building part 1–4 m above and another 1–4 m below).
    - Their walls take the seats' aerial color instead of the tint.
    - Applied only to footprints that wrap ≥ 5,000 m² of open area (`encloses_field`). Without that gate, pitched roofs on 163 ordinary buildings matched.
- **Tests:** a real-data fixture, `tests/fixtures/franklinfield_grid.npz`. 66 pass. Old City byte-identical.

### Option 2 (inferring the hidden lower deck) not done
- Aerial LiDAR can't see under the upper deck. The lower deck shows only as its exposed front rows.
- Inferring it needs raised parts in the renderer and would be geometry not in the data. Stephen chose to ship option 1 first.

### downtown_lidar v3
- **Rebuild:** 146,534 parts (63 seating-row parts). Alignment unchanged: only the reviewed edge-rounding frame `frame_09_18`. Needle scan: only the 905-11 Walnut piece.
- **Drawing:** 51.1 min, ~$3.36. Tiles `v3`.
- **Seams:** median 1.006, 95th pct 1.39 (525 frame-border segments).
- **Franklin Field:** the north stand now draws as gray stepped seating rows instead of a brick building.
- **Regression found: Penn's Quadrangle (3600 Spruce St).**
  - It wraps lawns over 5,000 m², so it passed `encloses_field`.
  - Its pitched-roof strips were marked as seating rows, and its long east wing lost its brick color (gray with vertical stripes).
  - Other footprints passing the field test downtown: the Art Museum, 1600 Warfield St, 1001-99 N Delaware Ave, and three Penn's Landing/Columbus Blvd footprints.
  - Not yet fixed.
- **Spend:** downtown_lidar total ~$10.29 (three full drawings). Franklin Field atlas tests ~$0.30.

## 2026-10-23: downtown redrawn with LiDAR building shapes (downtown_lidar v2)

Stephen approved redrawing downtown with LiDAR shapes after the atlas fixes. It runs as a new area, `config/downtown_lidar.json` (downtown plus `"building_shapes": "lidar"`), so v3 is untouched.

### Tiled scenes support LiDAR
- `main_tiled` in `05_build_scene.py` shapes every footprint once, before tiling, so overlapping render tiles always agree. The `NotImplementedError` guard is gone, and the LiDAR QA keys are written for tiled areas too.
- **Check:** a tiled build of City Hall (2 × 2-frame tiles) and the single-scene build gave identical part ids, heights and outlines (2,849 of 2,849).
- A progress line every 5,000 footprints.

### Data and build
- **Data:** 71,517 footprints (fetched Oct. 22), 41,906 trees, 43 PWD and 23 NHD water polygons. The USGS NHD service returned a 504 once; the retry loop was fixed to check the right exit code.
- **LiDAR:** 54 LAS tiles, 18 already on disk from the atlas. 55 GB of LiDAR now on disk.
- **First build:** 34 min, 4.6 GB peak RAM. Gridding is most of that; shaping took 2.5–3 min, so it stays single-process.
- **Shaping:** 56,285 footprints shaped into 145,592 parts. 463 fell back to a single height (no usable returns). Footprints more than 100 m outside the box keep single heights (`LIDAR_MARGIN_M`).
- **Grid cache:** `data/processed/downtown_lidar_lidar_grid.npz`, 661 MB.
- **Rendering:** 304 frames in 2 min.
- **Alignment:** 260 of 261 checked frames pass.
  - `frame_09_18` (a mostly-river frame, 9,035 building px) scores IoU 0.9685 with zero shift.
  - Its 285 mismatched pixels are all 1 px edge rounding on stair-stepped outlines.
  - Reviewed and accepted; the threshold was not changed.

### Spike-rule fixes found by the first downtown run
The first drawing (kept as `redraws/qwen_joint_light8_pre_spikefix/`, tiles v1, not used) still had needles. A scan for parts under 40 m² taller than twice everything within 3 m found four.

- **City Hall's west-wing cluster (145.7 m).**
  - **Cause:** on the downtown grid's cell alignment the cluster straddled tier boundaries, and the sieve folded the pieces into the roof label while their heights stayed. It then re-formed when the tier step coarsened.
  - **Fix:** the spike check now also runs at every tier step.
  - **Test:** a real-data fixture, `tests/fixtures/cityhall_downtown_grid.npz`.
- **Three clusters at 226-30 N 2nd, 905-11 Walnut and 3900-06 Chestnut.**
  - **Cause:** their City `max_hgt` matched them. `max_hgt` is the highest LiDAR return, so the same noise set it (203 ft max vs. 59 ft typical on N. 2nd).
  - The 2024 aerials show no tower and no shadow at any of them.
  - Real steeples taper (Independence Hall rises from 20 m to 42 m in small steps), so they never needed the exemption.
  - **Fix:** the `max_hgt` exemption was removed.
- **Over-correction, caught by an aerial check.**
  - Removing all exemptions also flattened the Linc's roof canopy pieces and wings of 1514 and 1224 Chestnut, all at the City's *typical* height (`approx_hgt`).
  - Noise never matched the typical height in any confirmed case.
  - **Fix:** a region within 5 m of `approx_hgt` is exempt.
- **Tests:**
  - `test_spike_matching_an_inflated_city_record_is_still_dropped`
  - `test_cityhall_downtown_grid_has_no_stray_spire`
  - `test_tapered_steeple_is_kept` (replaces the untapered steeple test)
  - `test_region_matching_the_typical_city_height_is_kept`
  - 61 pass. Old City byte-identical.
- **Atlas:** all nine scenes rebuilt. Only City Hall and the Linc changed, and both were redrawn (~$0.30). Sheet rebuilt.
- **Downtown after the fixes:** the needle scan finds one part, a 6.5 m², 51 m piece on 905-11 Walnut. It is kept because it matches that footprint's 49 m typical height, while most of the footprint measures 13 m. The aerial is inconclusive, so it was left.

### Result: `output/downtown_lidar/tiles/v2`
- **Drawing:** 53.0 min on one H100, ~$3.49. 1,215 windows.
- **Tiles:** 2,941 tiles, 451 MB, plus the 74 MB photo layer. Viewer: `?area=downtown_lidar&v=v2`.
- **Seams** (neighbor-relative ratio, 525 frame-border segments, same method for both):
  - v3: median 1.016, 95th pct 1.45
  - LiDAR v2: median 1.013, 95th pct 1.38
- **Spot checks:**
  - City Hall's tower and William Penn are drawn, with no stray needles on the wings.
  - The Cathedral dome is drawn, with no spires next door.
  - Franklin Field's stands step down to the track.
- **Spend:** downtown_lidar ~$6.93 (two full drawings; the first was invalidated by the spike bugs). Atlas total ~$4.63.

## 2026-10-22 (night): LiDAR shape fixes after the atlas review

Stephen flagged an unrealistic spire at City Hall and asked for the errors found in the LiDAR drawings to be fixed before downtown. Tests first for each, then the fix (subagent), then verification.

### Fixes (`src/pixelphilly/lidar.py`)
- **Stray spires.**
  - **Cause:** two clusters of stray returns at 144–147 m on City Hall's 45 m wings (9.5 and 11.2 m² in the grid) rendered as needles. City Hall's 170 m height record (its tower) let them pass the noise ceiling.
  - **Rule:** a region under 40 m² that rises more than max(20 m, its surroundings) above the tallest neighboring region is flattened into the roof. It applies only when the building has a City height record and the region's top is more than 5 m below it.
  - **Tests:** `test_small_spike_far_above_its_roof_is_dropped_even_under_the_ceiling`, plus `test_steeple_that_sets_the_city_height_is_kept` to protect real steeples.
- **Shared tier heights.**
  - **Cause:** every region in a height tier got the tier-wide median, which is why both spikes read exactly 150.35 m.
  - **Fix:** each region now gets the median of its own cells.
  - **Test:** `test_separate_regions_in_one_tier_keep_their_own_heights`.
- **William Penn.**
  - **Cause:** the LiDAR has him (36 cells over 158 m, top 167.8 m), but the median filter and 6 m² speck merge erased him.
  - **Rule:** cells within 5 m of the City record are "confirmed". The tallest confirmed element on a tall part is kept down to 2 m².
  - **Result:** City Hall's tallest part is now 166.8 m (167 m published).
  - **Tests:** `test_statue_confirmed_by_city_record_is_kept`, plus `test_small_tall_region_without_a_record_still_merges`.
  - **Why only one element per building:** rescuing every confirmed cluster brought back rooftop clutter, since on ordinary buildings the record is the rooftop equipment.
- **Debugging:** `PP_LIDAR_LOG=1` prints every flattened and kept region.
- **The subagent changed three rules from the approved plan**, each needed to get the City Hall result:
  - Surroundings are measured as the tallest neighboring region, not the tallest ring cell. The speck merge folds the stray cloud's outliers into the wing roof, so the ring maximum read ~150 m.
  - The confirmation band is 5 m, not 3 m.
  - Only one confirmed element is rescued per building.

### Verification
- **Tests:** 57 pass.
- **Old City:** scene byte-identical (SHA-256).
- **Rebuilt all nine LiDAR atlas scenes.** Alignment PASS on all.
- **Flattened regions:**
  - City Hall: 2, both stray clusters.
  - Cathedral: 6, all 143–161 m clusters on 1–22 m roofs south of the cathedral, noise. (8 after the follow-up below.)
  - Citizens Bank Park: 1, a 16 m² region at 38 m on the stands. **It may be real** (a light tower or sign) and is now lost.
- **Part counts rose slightly.** For example, City Hall went from 1,663 to 1,751 parts, mostly one small rooftop element per building near its recorded height.
- **Redrawn:** all nine on the GPU. The previous drawings are kept as `redraws/qwen_joint_light8_v1shapes/`. 9 runs, ~$1.28. Atlas total so far: 30 runs, ~$4.20.
- **Sheet:** rebuilt with updated notes.

### Follow-up: spires on a building with no City height (reported by Stephen)
- **Symptom:** in the Cathedral Basilica row, the building next door (footprint 545892, "1701L Race St") drew two large spires that aren't real.
- **Cause:** its main body measures 73.7 m, but two ~7 m² clusters of stray returns sat at 159.6 and 179.6 m. The footprint has no City height record, and the spike rule only ran when there was one.
- **Fix:** the spike rule now runs for every building. The "matches the City record" exemption only applies when a record exists, since with no record nothing confirms a spire. Test first: `test_spike_is_dropped_when_the_building_has_no_city_record`.
- **Verification:**
  - 58 tests pass; Old City is byte-identical.
  - Rebuilding all nine spots changed only this building: the cathedral now has 8 flattened regions (was 6), and the other eight spots are identical.
  - The cathedral was redrawn (~$0.13). The previous drawing is kept as `qwen_joint_light8_v2shapes/`.

### Corrections
- **30th Street crop.** The atlas sheet's 30th Street crop was right after all: its center is the AIS geocode for 2955 Market St, and the station is the flat-roofed building in the lower middle. The earlier note ("the crop sits north of the station") was wrong, and so was the plan's "barrel roof".

### Known issues, not geometry (left for a training and QA round)
- Stadium outer walls are drawn with windows.
- The Independence Hall drawing turns a shaded tree area into dirt.
- Construction sites are still not addressed (the baseline Penn's Landing drawing invented a pool).

## 2026-10-22: problem atlas and LiDAR building shapes

**Question:** can the City's 2022 LiDAR give landmarks and stadiums their real shapes before we expand past downtown? (Stephen flagged landmark shapes, stadiums drawn as buildings and invented water or lawn on construction sites.)

### Built
- **Nine atlas areas** (`config/atlas_<spot>.json`, ~500 m boxes, clipped lattice, 10 frames each), each with a `_lidar` twin that adds `"building_shapes": "lidar"`.
- **`scripts/04c_fetch_lidar.py`.** Reads the PASDA tile index and downloads only the LAS tiles within 100 m of the area box: 24 tiles, ~24 GB, for all nine spots. Downloads go to `.part` files and are renamed when complete, so a stopped download restarts cleanly. Each one is recorded in `MANIFEST.json`.
- **`src/pixelphilly/lidar.py`:**
  - chunked LAS gridding to a 0.5 m surface and ground grid in the local frame, with EPSG:6565 assigned because the files carry none
  - footprint base from ground returns in a 3–10 m ring
  - stepped parts: tiers of `max(2 m, 6%)`, 6 m² speck merge, part height = median measured height, parts under 1 m left as open ground, at most 60 parts per building
- **`05_build_scene.py`:** `building_shapes: "lidar"` replaces each footprint inside the LiDAR region with its parts. Grids are cached as `data/processed/<area>_lidar_grid.npz`. Tiled areas stop with an error (not yet supported).
- **`scripts/17_atlas_sheet.py`:** before/after sheet, `output/atlas/compare.html` plus `contact.jpg`, with notes written after reviewing the crops.

### Bugs found and fixed
- **Empty LAS chunks crashed gridding** (`reduceat` on an empty array) when a tile's chunk had no points inside the area. Test first (`test_dsm_from_las_...`), then a guard.
- **LiDAR noise made needle towers.** The first City Hall render had thin spikes up to 272 m on roofs that top out at 60–160 m. The cause: clusters of class-1 returns floating far above roofs that the vendor's noise classes missed, such as ~1,200 points 80–110 m above the Ritz-Carlton residences, all from one flight line (source 18), none flagged withheld or overlap.
  - Tests first: `test_noise_above_the_city_ceiling_is_dropped_and_filled` and `test_ceiling_keeps_real_shapes_below_it`.
  - Fix: cells more than 3 m above the footprint's highest City height (`max(approx_hgt, max_hgt)`) are dropped and refilled from the surrounding roof.
  - Limitation: a building taller than its City record would be clipped.
  - The three spots drawn before the fix were redrawn. Their old drawings are kept in `redraws/qwen_joint_light8_noisy/`.
- **Rebuilt after the fix:** all nine LiDAR scenes. Alignment PASS on all 18 atlas areas. The Old City scene is byte-identical (SHA-256 checked). 52 tests pass.

### Results
- **Biggest gains: stadiums.**
  - The baseline drew the inside of the Linc and Citizens Bank Park as apartment-style window walls. With LiDAR, both are open bowls with tiered seating.
  - Franklin Field's stands now slope in tiers.
  - All three stadiums have L&I footprints (Linc 13514, CBP 17579, Franklin Field 106422), so the planned OSM outline fallback wasn't needed.
- **Landmarks:**
  - City Hall's clock tower rises in steps.
  - The Cathedral dome is a stepped dome.
  - The Art Museum's wings get roof forms.
  - Independence Hall's steeple appears but is thin.
  - 30th Street changed little.
- **City Hall height:** tallest part 150.4 m, against 167 m to the top of William Penn and a 170.1 m City `max_hgt`. The statue is under 6 m² in plan, so the speck filter merges it into the tower. (Fixed in the next entry.)
- **Construction sites: not addressed.** The baseline Penn's Landing drawing invented a swimming pool on the site. The LiDAR drawing shows dirt, but that's sampling luck.
- **Spend:** 21 Modal runs, ~$2.92 (9 baseline, 9 LiDAR, 3 redrawn after the noise fix), about 45 GPU minutes. No Gemini calls.

### Decision for Stephen
Whether to redraw downtown with LiDAR shapes before expanding. That needs LiDAR support in tiled scenes. Downtown needs 54 LAS tiles: 18 are already downloaded, and the other 36 are about 39 GB (estimated from the 1.08 GB average tile so far).

## 2026-10-21: photo toggle in the viewer (downtown v3)

- **The toggle.** Stephen asked for a toggle between the "true" photo map and the illustration.
  - The photo layer is the render the AI drew from: the 2024 aerials draped on 3D footprints, from the same camera. It lines up with the illustration pixel for pixel.
  - A plain top-down satellite map would not line up with the tilted isometric view.
- **`16_build_tiles.py --with-photo`** cuts a second pyramid from `renders/mosaic.png`.
  - Lossy WebP Q82: 67 MB vs. 446 MB for the lossless illustration.
  - Places without city imagery, and clipped lattice corners, show the background.
  - `map.json` lists both layers.
- **Built as v3.** Its illustration tiles are byte-identical to v2's (sampled SHA-256). v1 and v2 are kept.
- **Viewer:**
  - a toggle button with `aria-pressed`
  - the label, credits and credits summary switch with the layer
  - `&layer=photo` in shareable links
  - toggle contrast checked in light and dark themes
  - coordinate conversions now go through the illustration layer, since OpenSeadragon's viewport-wide conversions are ambiguous (and log warnings) with two images loaded
- **Tested in headless Chromium:**
  - toggle on and off
  - link and reload restore the photo layer
  - search still lands on the same pixel at City Hall
  - no viewer warnings

## 2026-10-21: fix for invented content where imagery is missing (downtown v2)

- **Bug** (reported by Stephen): a large cartoon person, a seaplane, a bridge and buildings appeared on the New Jersey side of the river.
- **Cause:** the city's 2024 aerial imagery ends a block or two inland in Camden. Those 350 z19 tiles return HTTP 404 and were filled with flat gray in the ground mosaic. Given a featureless input, the model invented a scene, the same failure as invented water on land.
- **Test first:** `tests/test_nodata.py` failed on the v1 output.
- **Fix** (`src/pixelphilly/nodata.py`, applied in `10_repaint_water.py` after the water repaint):
  - Pixels where the source imagery is missing, plus a 16 px margin, are set to the map background (204, 214, 227).
  - The missing area is computed from the no-coverage tile list (exact), not from gray pixels, which real roofs can also be.
  - 7,962,484 px cleared downtown.
  - Old City, Fishtown and Center City have no missing tiles, and their outputs are byte-identical (SHA-256 checked).
- **Tiles:** rebuilt as **v2** (2,941 tiles, 446 MB). v1 is kept unchanged (versions are immutable). The viewer now defaults to v2.
- **Visible side effect:** the Camden waterfront stops along a straight diagonal where the city's imagery coverage ends.
- 43 tests pass.

## 2026-10-20 (night): downtown prototype, pannable and zoomable

**Scope:** Stephen chose a downtown prototype over the full-city plan: no outside permission needed, about 30 km². Box [-75.2050, 39.9350, -75.1250, 39.9750], roughly 40th St to the Delaware and Washington Ave to Girard Ave.

### Built
- **Frame clipping** (`clip_frames_to_area`): 304 of 546 lattice frames kept. `render_ground_polygon` gives the ground they see.
- **Polygon downloads.** `fetch_area_features` sends the polygon to ArcGIS by POST, and imagery is fetched only for tiles intersecting it.
  - Data: 71,500 buildings, 41,906 trees, 43 PWD and 23 NHD water polygons, 12,151 imagery tiles.
  - 350 tiles have no coverage (HTTP 404, outside the city's imagery). They're now recorded as `.none` markers instead of crashing the download.
- **Per-tile scenes** (`render_tile_frames: 4`): 30 render tiles, each with its own ground mosaic (max 12,544 px) and UV fit, plus buildings and trees within 360 m.
  - Build time 19 min.
  - Small-area scenes are byte-identical to before (SHA-256 checked).
- **`scenes.scene_paths`.** Rendering and the alignment check loop over tile scenes. The 304 frames render in 1 min 42 s.
- **Sampler active-region mode** (`windows.active_grids`, `joint_denoise(active=...)`): only windows touching kept frames run. 2 new CPU tests.
- **`AreaSampler.joint_volume` on Modal.** Frames go through the `pp-runs` Volume, the latent is saved before decoding, and each frame is decoded with a 128 px halo.
  - Tested on Old City first, same seed as the earlier run: mean difference 3 levels (decode path plus GPU nondeterminism), seam ratio 1.08, same as before. ~$0.34.
- **Per-frame water repaint with a 32 px halo** for tiled areas. 3 min. The Old City whole-mosaic path is unchanged (byte-identical).
- **`16_build_tiles.py`:** pyvips `dzsave`, 512 px lossless WebP, versioned and immutable folders, `map.json` with the lon/lat fit.
- **Viewer** (`viewer/`): OpenSeadragon 6.1.1 (vendored), crisp pixels at ≥1:1, hash deep links, AIS address search, a persistent AI label, collapsible credits, keyboard and reduced-motion support.
- **`viewer_geo.fit_lonlat_to_px`:** a cubic lon/lat→px fit, max error 2e-7 px. `tests/test_viewer.py` checks the JS port in headless Chromium.

### Bugs found and fixed along the way
- **`05_build_scene.py` silently downsampled oversize ground textures.** It now raises. Tests first: `tests/test_scene.py`.
- **Camera far plane.** The 3 km default camera cut off downtown's far edge (frames 13_00 and 14_00, IoU 0.07 and 0.03). `camera_distance_m` (20 km for downtown) plus `05_build_scene.py --camera-only` to refresh scenes without rebuilding.
- **The alignment check filled in courtyards** (holes) and could erase overlapping buildings when drawing holes. It now uses real outlines with holes and inner walls, and draws holed polygons on separate layers.
  - Downtown min IoU 0.9755, mean 0.9918.
  - Shifts on sparse frames only fail when IoU < 0.99 too (frame_23_09: IoU 0.995 with a tied shift search).
- **Modal can't subclass a decorated class.** `AreaSampler` and `Editor` now share a plain `_QwenBase`.
- **Deprecated `shapely.ops.transform`** replaced.

### Results
- **Generation:** 54.3 min on one H100, ~$3.58. 1,215 windows, 4,860 forwards, peak 67.9 GB.
- **Seams** (neighbor-relative ratio per 1,024 px border segment, flat segments skipped):

| Borders | Render (median / 95th pct) | Joint + water (median / 95th pct) |
|---|---|---|
| Frame borders (412) | 1.00 / 1.20 | 1.015 / 1.49 |
| Render-tile borders (139) | 1.01 / 1.20 | 1.04 / 1.56 |

  The highest-scoring segments, inspected visually, are repainted open water (a near-zero denominator) or building edges on the line, with no visible joins.
- **Tiles:** 2,941 tiles, 439 MB, 16 levels, built in 1 min.
- **Viewer smoke test:** no errors. "1400 John F Kennedy Blvd" lands at City Hall; "3451 Walnut St" at Penn. Works at 320 px.

### Known limits
- City Hall's tower and other spires are stubs: one height per footprint (`approx_hgt`).
- The map edge is stair-stepped at frame granularity (no cloud band yet).
- No Gemini benchmark for downtown.
- Invented-water check not yet run on downtown.

## 2026-10-20 (evening): third neighborhood, Center City

- **Config:** `config/centercity.json`, a same-size box from City Hall to Rittenhouse Square, with Logan Circle, the Convention Center and both Comcast towers. `max_height_m` was raised to 360 for the 342 m Comcast Technology Center.
- **Data:** 14,377 buildings (17 at the default height), 13,533 trees, tallest 297 m on `approx_hgt` (roof, not spire), 118 height outliers (spires and setbacks). The lattice view reaches the Schuylkill. Alignment PASS: min IoU 0.993, every frame at (0, 0).
- **Joint generation:** Old City LoRA, Lightning 8-step, no new training. 5.1 min, ~$0.34. 30/30 frames within 2 px.
  - Seam ratio, joint + water: global 0.997 and local 0.988, against the render's 0.942 and 0.966.
- **Visual check:** the towers, untextured gray boxes in the render, came out with regular window grids, setbacks and the aerial's roof detail, including Liberty Place's crown. The LoRA had seen almost no towers in training.

## 2026-10-20 (evening): second neighborhood, Fishtown

**Question:** does the style LoRA, trained only on Old City, carry over to a neighborhood it has never seen, with no new training?

### Changes
- `load_config()` reads `PP_AREA` (default `oldcity`).
- `area_dir(cfg, ...)` puts each area's outputs under `output/<area>/`.
- Old City outputs were moved to `output/oldcity/` (git-ignored, so nothing changes in git).
- Scripts 12–14 are pinned to Old City.
- The imagery manifest key is now per area: `imagery/<area>/<service>/<z>`.
- `15_joint_sample.py --full --detach / --collect` runs long jobs detached on Modal.
- `sources.fetch_features` retries ArcGIS "HTTP 200 with an error body" failures. Fishtown's first footprint query hit one.
- New tests (`tests/test_area.py`): area selection, per-area paths, Fishtown lattice. 32 pass.

### Regression check
- Rebuilt Old City scene: no git diff.
- Old City water-repaint mosaics (Gemini v3 and joint) and the render mosaic: byte-identical SHA-256 before and after the migration.

### Fishtown
- **Box:** same size as Old City, inside the FISHTOWN polygon: Frankford Ave to the Delaware, around Girard Ave, including Penn Treaty Park.
- **Data:** 16,909 buildings (120 at the 10 m default height), 6,636 trees, tallest 102 m. Alignment check PASS (min IoU 0.981).
- **Street grid:** dominant bearing ~55°, following the river, with a secondary grid at ~9°. At the 54° camera the river-aligned blocks face the camera head-on, so they read more top-down than Old City's diamond blocks. The camera was kept at the angle the LoRA learned.
- **Joint generation:** Old City LoRA, Lightning 8-step, no new training. 5.0 min, ~$0.33. 28/30 frames within 2 px of the render; the other two are open-river frames where the alignment measure has nothing to lock onto.

| Fishtown mosaic (frame borders) | Global | Local |
|---|---|---|
| Render | 1.04 | 0.99 |
| Joint | 1.06 | 1.07 |
| Joint + water repaint | 1.07 | 1.07 |

- **Against Gemini v3 on 4 frames** (benchmark only, ~$0.54):
  - The joint model is more faithful on rowhouses: it keeps the real roof colors, where Gemini made everything salmon-tan.
  - It is cleaner on the Penn Treaty / power-station frame.
  - It adds blue-gray puddles in the I-95 interchange infield.
- **Invented water on land:**
  - A blue pond on a vacant dirt lot in the southwest blocks.
  - A check for blue, water-like pixels outside USGS water and outside buildings finds 5 blobs in Fishtown (largest 10,432 px, the pond) and 6 small ones in Old City. Each total is ~0.06% of the canvas. The Old City blobs have not been checked one by one.
  - Next step: turn the check into a flag list, and repair flagged spots by locally re-denoising them (tiny.london's repair step).

## 2026-10-20 (afternoon): phase 2, seam-free Old City with a commercially usable model

### Decisions
- **Base model: Qwen-Image-Edit-2511** (Apache 2.0) with lightx2v's Lightning LoRAs (Apache 2.0), pinned to exact commits.
  - tiny.london's base, Qwen-Image-2.1-Turbo, is under the Qwen Research License, "FOR NON-COMMERCIAL PURPOSES ONLY" (checked on Hugging Face).
- **Training targets: Gemini 3 Pro Image v3 redraws, for internal use only** (Stephen, Oct. 20).
  - The Gemini API terms bar using the service "to develop models that compete with the Services" and "replicat[ing] any component". A Philadelphia-only style LoRA arguably doesn't compete, but the terms don't define either word.
  - Legal review is required before any publication. Every target's source is recorded in `output/trainset/manifest.jsonl`.
- **GPU: Modal**, per-second billing.

### Built
- `src/pixelphilly/windows.py` and `joint_sampler.py`: MultiDiffusion-style joint denoising, tested on CPU with toy predictors.
  - Independent tiles: seam ratio 7.4. Joint: 1.004, against 1.006 for the clean image.
- `src/pixelphilly/waterpaint.py`: the water repaint, usable on any view and zoom. Moved out of `10_repaint_water.py`; the mosaic output is byte-identical to before.
- `src/pixelphilly/gemini.py`, `browser_render.py`: shared Gemini call and renderer, so arbitrary views can be rendered. The re-rendered frame is identical to before.
- `gpu/modal_app.py`:
  - inference image
  - `check_env` CPU smoke test
  - `Editor.run` for per-image edits
  - `Editor.joint` for whole-canvas joint denoising
- `gpu/train_app.py`: ai-toolkit pinned to commit 04733873, with a `check_config` CPU smoke test.
- Scripts:
  - `12_qwen_baseline.py`: Phase A
  - `13_build_trainset.py`: Phase B
  - `14_train_lora.py`: Phase C
  - `15_joint_sample.py`: Phase D
- `qa.seam_ratio_lines` and `seam_ratio_local`: seam scores at arbitrary lines, the second against neighboring lines. 28 tests pass.

### Results
- **Phase A, prompt-only Qwen, 48 edits on 6 frames** (16 min, ~$1.06).
  - Clean pixel art, mostly on-geometry.
  - It invents things: a river on the Mint's roof when the prompt said "WATER IN THIS VIEW: none", lawns in place of pavement, and buildings on the river.
  - Lightning 8-step with the short prompt was best: aligned on 6/6 frames, ~4.5 s per image.
  - Lesson: never name water in a Qwen prompt. Training captions use one fixed sentence.
- **Phase B, training set.** 141 pairs, all from lattice columns 0–3; columns 4–5 are held out.
  - Pairs: 20 lattice frames, 47 shifted views, 74 zoomed quarters.
  - Water repainted in every target; 0 QA rejections.
  - 121 new Gemini images, ~$16.21. Google's spend-based rate limit for new accounts paused the run twice; it resumed with 1 worker.
- **Phase C, LoRA.** Rank 16, 2,000 steps, bf16, H100. About 98 min, ~$6.45.
  - Held-out samples improved steadily; step 2,000 was closest to the Gemini benchmark.
  - Water in samples is a uniform dark blue (repainted afterward).
  - It still invents a landscaped lot on the riverfront pier.
- **Phase D, joint sampler.**
  - Held-out 1,792 px crop, untrained model: Lightning-8 joint 1.22 vs independent tiles 1.61; base-40 joint 1.11 vs 1.29 (render 1.01).
  - With the LoRA, independent tiles were already consistent (0.90–0.98). Joint's 1.16–1.18 came from a building edge on one window line: the neighbor-relative check shows that line is also high in the render and in the independent version.
  - VAE tiled vs. untiled decode changed the seam score by only ~0.01.
- **Full Old City, LoRA + Lightning 8-step, one joint pass.** 5.4 min, ~$0.36. 115 windows, 476 forward passes, 61 GB peak.

| Mosaic (frame borders) | Seam ratio, global | Seam ratio, local |
|---|---|---|
| Render | 1.08 | 0.99 |
| Gemini per-frame | 4.39 | 4.13 |
| Gemini per-frame + water repaint | 3.69 | 3.73 |
| **Qwen + LoRA, joint** | **1.08** | **1.10** |
| **Qwen + LoRA, joint + water repaint** | **1.09** | **1.09** |

### Problems hit and fixed
- **Missing `torchvision` in the inference image.** Qwen2.5-VL's video processor needs it. The load step crash-looped on an H100 until stopped.
  - Fix: `torchvision==0.29.1`, plus a CPU `check_env` smoke test that runs before every GPU job.
- **ai-toolkit couldn't resolve "Qwen/Qwen-Image-Edit-2511" offline.** The pinned download stores only the commit snapshot, not the "main" ref.
  - Fix: the config points at the snapshot folder. `check_config` verifies it on CPU first.
- **Training-set resume treated errored views as done.** Fixed to skip only passing views or views rejected twice.
- **The base-40 full-canvas run was cancelled after ~4 min (~$0.30).** The local background command that held the Modal call open was stopped by this environment's ~10 min limit.
  - Long runs should be spawned and detached, as training is.

### Phase 2 spend (estimates; the Modal dashboard is the authority)
- Gemini: ~$16.21
- Modal:
  - Phase A: ~$1.06
  - seam tests: ~$1.2
  - training: ~$6.45
  - full canvas: ~$0.36
  - cancelled run: ~$0.30
  - CPU and image builds: small
  - the torchvision crash loop: unknown; see the dashboard

### Results so far
- 8,380 buildings in the scene, none dropped.
  - Heights: 8,304 from `approx_hgt`, 29 from `max_hgt`, 47 from the default.
  - 50 flagged as outliers.
- 7,047 trees.
- 30 frames (6 × 5).
- Alignment: all 27 frames that contain buildings match the Python projection with zero pixel offset; minimum IoU 0.991.
- 11 unit tests pass.

## 2026-10-25: Property-record façades (track 1)

- **Data:** `scripts/04f_fetch_opa.py` fetches OPA property records (`opa_properties_public`, Carto SQL) with explicit columns, and `pwd_parcels` (parcelid, brt_id only). `src/pixelphilly/opa.py` refuses owner, mailing, sale, tax and exemption fields and `exterior_condition`, in the query and again on the downloaded file (tested). Editorial rule: condition and vacancy are never encoded.
- **Join and spec** (`src/pixelphilly/facades.py`): parcel key, then address (condo majority), then point in footprint. Each footprint gets a style (row_porch, row_typical, twin, mixed_storefront, warehouse, office_tower, …), material, stories, floor height, wall and window colors (a fixed palette per material with a small per-building variation) and bands (storefront, porch, cornice, glass). Unit-tested on real OPA strings.
- **Scene:** opt-in per config (`"facades": "opa"`); LiDAR parts inherit their building's façade; unmatched footprints and structures keep plain walls. Without the option scenes are byte-identical (Old City SHA and `atlas_indhall_lidar` unchanged).
- **Renderer:** a procedural wall shader (`render/render.js`, `onBeforeCompile`): window grid per floor and bay, glass storefront, porch roof band, cornice, curtain wall. No textures or UVs; masks unaffected. Headless tests: windows on walls, not roofs; identical output to the previous renderer without façade data.
- **Atlas spots** (`atlas_*_fac`): East Passyunk, an Allegheny West porch-front block, a West Philadelphia twin block, plus façade copies of Independence Hall and City Hall. Join match 98.0–99.9%, mostly by parcel. Alignment PASS, QA scan clean. Known limit: "MASONRY" covers limestone and terra cotta, so pale downtown towers render as brick (track 2, OSM colors, targets this).

## 2026-10-26: Invented water and dormant lawns (review before enabling)

- **Invented water** (`src/pixelphilly/invented_water.py`, `scripts/10b_scan_invented_water.py` dry run, `10_repaint_water.py --invented-water fix`): finds water-colored blobs (hue 185-215, saturation 0.18-0.60, value 0.44-0.85; ≥ 400 px) on open ground outside mapped water and building silhouettes; exempts blobs where the aerial is water-colored or a City pool (`PPR_Swimming_Pools`, `04i_fetch_pools.py`) is within 25 m; fills flat with the surrounding drawing's color. The value floor came from the first dry run's false positive (shaded blue-gray pavement). Off by default.
- **Dormant lawns** (`src/pixelphilly/lawns.py`, `"lawn_correct": true`): inside City park properties and the NPS Independence NHP boundary (`04j_fetch_parks.py`), dormant-grass pixels of the ground texture shift toward green, brightness kept; roofs excluded. Areas without the flag are byte-identical.
