# City service vehicles on the live map: research

Status: research done. Nothing is built yet.

**Decision, Dec. 5, 2026:** Stephen chose option B for all three services at once, with these changes:
- The City has already said it's OK to use this data, StreetSmartPHL's feature service included.
- Plows appear only while the City's PlowPHL map is active, meaning during an active winter weather deployment.
- Trash truck routes may be largely invented, as long as trucks appear in the right parts of the city on the right day.
- Sweepers follow this report's recommendation: the block-level schedule now, plus a replay of swept streets once the April season produces data.

An implementation plan follows separately and needs approval before work starts.

Checked Dec. 5, 2026. Every endpoint below was read anonymously with a generic User-Agent. Credentials embedded in StreetSmartPHL's JavaScript were not used, and are not recorded here. Nothing that answered "Token Required" was used.

## Summary

- **Live truck positions are not public** for any of the three services. Raw GPS folders on the Streets Department's ArcGIS server require a token.
- **What is public is better than a schedule alone.** StreetSmartPHL's public feature service publishes, for each service, the street blocks a vehicle visited and when:
  - "Sanitation Vehicle Pick Up Status" for trash and recycling
  - "Swept Streets" for mechanical cleaning
  - "Treated Street Status" for plowing and salting. This one includes a route ID and a truck's equipment number.
- **Schedules are public too:**
  - trash and recycling collection day by area (day of week only)
  - mechanical cleaning by block (day of week plus a two-hour window)
  - plow route assignments by street segment (from 2016; their currency is unknown)
- So the map could do two different, honest things:
  1. Place vehicles on today's **scheduled** blocks.
  2. **Replay** blocks the City's GPS says a vehicle visited, 15 to 45 minutes after the fact.

  The second is closer to the truth. For plows it can come close to reconstructing each truck's path.
- **Recommendation:** start with a plow replay during snow events (option B below), then add scheduled trash trucks. Sweepers wait for the April 2027 season.

## 1. Data sources

All the ArcGIS layers below are in the City's ArcGIS Online organization, at `https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/` (abbreviated `…/` below). They return Esri JSON or GeoJSON (`f=geojson`) and are stored in Pennsylvania South state plane feet (EPSG:2272). Request `outSR=4326` to get longitude and latitude. Each query returns at most 2,000 records, so larger layers need paging.

### Terms

- OpenDataPhilly lists City datasets under the "City of Philadelphia License." Its terms of use say the City "reserves all rights in the database," provides data "as is" and must be held harmless: https://metadata.phila.gov/#help/help-faqs/what-are-the-terms-of-use/ and https://www.phila.gov/programs/open-data-program/
- The StreetSmartPHL feature service is public and read by the public StreetSmartPHL web map. Its web map is ArcGIS item `bf08ea4ce7194f68934a7150567151ae`. But the service is **not cataloged on OpenDataPhilly** and has no license field. Treat it as public but undocumented. Before building on it, ask the Streets Department whether it's stable and OK to reuse with credit.

### Trash and recycling collection

| What | Endpoint | Spatial unit | Time grain | Updates |
|---|---|---|---|---|
| Collection day by area | `…/Rubbish_Recyc_Coll_Bnd/FeatureServer/0` ([OpenDataPhilly](https://opendataphilly.org/datasets/sanitation-collection-day-boundary/)) | 67 polygons | Day of week (`collday`), plus `secondary_rubbish_day` for twice-a-week areas | Last edited Dec. 29, 2025; no stated schedule |
| Same, as StreetSmartPHL uses it | `…/PickupPHL_CollectionBoundary/FeatureServer` (layers 0–2) | 1 + 45 + 20 polygons | Same | Last edited Jan. 2, 2026 |
| Sanitation districts | `…/Sanitation_Districts/FeatureServer/0` ([OpenDataPhilly](https://opendataphilly.org/datasets/sanitation-districts/)) | 13 polygons | None | Last edited Aug. 20, 2025 |
| Blocks visited today | `…/StreetSmartPHL/FeatureServer/8`, "Sanitation Vehicle Pick Up Status" | Block polylines | `rubbish_time_visited`, `recycling_time_visited` (time stamps) | The City says every 30 to 60 minutes ([2020 launch](https://phila.gov/2020-09-22-city-launches-interactive-map-to-track-and-monitor-trash-and-recycling-collections)) |
| Leaf collection | `…/Leaf_Collection_Areas/FeatureServer/0` ([OpenDataPhilly](https://opendataphilly.org/datasets/leaf-collection-areas/)) | 47 polygons | Exact dates in a text field (`schedule`) | Last edited Oct. 20, 2026 |

#### Collection-day polygons

- 45 polygons have one collection day; nine each for Monday through Friday.
- 20 have a second trash day for the twice-a-week program, which reached parts of North and Lower North Philadelphia on Jan. 5, 2026 ([City](https://www.phila.gov/2025-12-05-twice-a-week-trash-collection-program-new-initiative-in-the-fight-against-illegal-dumping/)). Recycling stays once a week.
- Two polygons have a blank day. What they are is unresolved.
- A Carto copy (`rubbish_recyc_coll_bnd` at `phl.carto.com`) lacks the second-day field and looks stale.

#### Blocks visited today (layer 8)

- At about 8 a.m. on Saturday, Dec. 5, it held 51 blocks, all trash, visited between 6:52 and 7:39 a.m.
- Saturday is a second trash day for Wednesday areas, so that fits.
- It appears to keep only the current day. That is inferred from one snapshot, so confirm it by polling over a few days.
- There are no truck IDs and no route IDs, so blocks can't be grouped by truck.

#### Hours

- The City sets a set-out window, not truck hours:
  - **April through September:** trash goes out between 7 p.m. the night before and 7 a.m.
  - **October through March:** between 5 p.m. and 7 a.m.
  - **Center City:** 6 a.m. deadlines.
  - Source: [City rules](https://www.phila.gov/departments/department-of-sanitation/about/rules-and-regulations/residential-trash-and-recycling-rules/)
- There is no published end-of-collection hour.

#### Holidays and status

- There is no collection on City holidays, and the rest of the week runs a day late ([City holidays page](https://phila.gov/city-holidays-and-closures)).
- Odd weeks get their own press release. For example, Thanksgiving 2026 moved Thursday's and Friday's collections to the weekend ([City](https://www.phila.gov/2026-11-25-thanksgiving-holiday-trash-and-recycling-collection-schedule-2/)).
- The City's own holiday and status API, behind the "find your collection day" page, returned HTTP 403 to anonymous requests. So does the status feed StreetSmartPHL reads.
- Citywide status ("Trash collection is on schedule. Recycling collections are on a slight delay.") is published only as text on the [Department of Sanitation page](https://www.phila.gov/departments/department-of-sanitation/).

#### Address lookup

- The City's address service (AIS) returns each address's collection day.
- AIS's documentation says it's for internal use and asks users to request a key ([AIS docs](https://github.com/CityOfPhiladelphia/ais/blob/master/docs/APIUSAGE.md)). Don't build on it for this.

### Mechanical street cleaning (SweepPHL)

| What | Endpoint | Spatial unit | Time grain | Updates |
|---|---|---|---|---|
| Broom routes | `…/Broom_Routes_SweepPHL/FeatureServer/0` (not on OpenDataPhilly) | 8,209 street-centerline segments with `SEG_ID` | Day of week (`Day`, `EVEN_SIDE_DAY`, `ODD_SIDE_DAY`) and a two-hour window (`Time`: 9–11 a.m., 11 a.m.–1 p.m., 1–3 p.m.) | Last edited Sept. 17, 2026 |
| Swept streets | `…/StreetSmartPHL/FeatureServer/13` | Polylines | `time_visited` | Unknown; 0 records off-season |

- **Program:** Monday through Thursday, 9 a.m. to 3 p.m., in 14 neighborhoods ([City cleaning schedule](https://www.phila.gov/programs/mechanical-street-cleaning/cleaning-schedule/)).
- **Season:**
  - The 2026 season ran April 6 to Oct. 29 ([City](https://www.phila.gov/2026-04-01-the-department-of-sanitation-announces-the-return-of-the-weekly-seasonal-mechanical-cleaning-program/)).
  - Season dates are not in the data and would have to be entered each spring.
  - No cleaning happens on City holidays.
- **Segments by neighborhood:**
  - Largest: West Fairhill (1,148) and Logan (1,146).
  - Smallest: South Philly (161).
  - 38 segments have no day.
  - A few `Time` values have typos (for example, "1PM - 3PMl").
- **Swept Streets layer:** the StreetSmartPHL app sorts it by a `sweep_date` field that isn't in the schema. How long records stay, and how often the layer updates, can't be tested until April 2027.
- **No sweeper GPS:** the broom GPS folder on the Streets server requires a token.

### Snow plowing and salting (PlowPHL)

#### What PlowPHL is

- PlowPHL is a tab in [StreetSmartPHL](https://streetsmartphl.phila.gov/). It launched Feb. 17, 2021 ([City](https://www.phila.gov/2021-02-17-city-launches-interactive-map-to-track-and-monitor-treatment-of-roads-during-snow-events/)).
- The City described it as showing the "location and progress" of plowing and salting vehicles.
- The public map today shows segment status, not truck icons. Treated segments are shaded in three bands: under 6 hours, 6 to 12 hours and over 12 hours ago.

#### How it works

- It compares each truck's planned route with its GPS track. Followed segments are marked treated. If GPS drops out, segments are assumed untreated.
- It cannot tell plowing from salting.
- In 2021 the then-Streets commissioner said it is "never going to be 100 percent accurate" ([Philadelphia magazine, Feb. 1, 2021](https://www.phillymag.com/news/2021/02/01/philadelphia-snowplow-app-plowphl/)).
- PennDOT roads such as I-76, I-676 and City Avenue are excluded ([Philadelphia magazine, Feb. 18, 2021](https://www.phillymag.com/news/2021/02/18/philadelphia-snowplow-plowphl-app-live/)).

#### How often it updates

- City releases say every 30 minutes ([Feb. 23, 2026](https://www.phila.gov/2026-02-23-city-of-philadelphia-provides-update-as-snow-emergency-takes-effect-and-winter-storm-impacts-region/)) or every 15 minutes ([Feb. 22, 2026](https://www.phila.gov/2026-02-22-city-declares-snow-emergency-for-february-22-storm/)).
- The app's own disclaimer says data is processed every 15 minutes and can take 15 to 45 minutes to appear.

#### Treated Street Status (`…/StreetSmartPHL/FeatureServer/9`)

- **Format:** polylines, one per treated segment.
- **Fields:**
  - `seg_id`, `stname`, `l_hundred`
  - `time_visited_unix`
  - `Route` (for example, "3plow14")
  - `EquipmentNumber`, `OrganizationAbbreviation`
  - `StormYear`, `StormLetters`
  - `DateTimeStormBegun`, `DateTimeStormEnd`
  - `SOURCE`
- **Current contents:**
  - 111 segments from one event the City labels "2027 A," visited Nov. 18, 2026, between about noon and 3 p.m.
  - Only three route and equipment combinations appear, and some rows have no equipment number.
  - No news coverage of a Nov. 18 storm turned up. It may be a small salting run or a test, which is unverified.
- **History:** the last event's data stays in the layer between storms, but earlier storms are gone. Any archive would have to be kept by polling.
- **Mirror:** the same data is on the Streets Department's own server at `https://streetsgis.phila.gov/arcgis/rest/services/PlowPHL/TreatedStatus/MapServer`. That server's `GPS` folder requires a token.

#### Streets not treated (layers 10–12)

Static lists of streets left out under each deployment type:

| Layer | Not treated | Segments |
|---|---|---|
| 10 | Never treated by the City | 490 |
| 11 | During a Conditional deployment | 13,921 |
| 12 | During a Highways deployment | 14,758 |

#### Planned routes (`…/SnowRouteIdentifier/FeatureServer`)

- Primary and secondary plow routes (layer 3, 42,531 segments, field `ROUTE`) and residential routes (layer 2, 15,603 segments).
- Route codes have the same form as `Route` in the treated layer, so they can be joined.
- The service was last modified in 2016, so whether the routes are current is unknown.

#### Snow emergency routes

- `…/SNOW_EMERGENCY_ROUTES/FeatureServer/0` ([OpenDataPhilly](https://opendataphilly.org/datasets/snow-emergency-routes/)): 2,101 segments, last edited Aug. 21, 2025.
- The City describes these as 110 miles of posted routes ([City](https://www.phila.gov/departments/department-of-streets/roadways/snow-events/snow-emergency-routes/)).

#### Is a storm on?

- There is no documented public feed for snow-emergency status.
- StreetSmartPHL asks an undocumented City endpoint for the active storm and deployment type. It answered anonymously with an empty storm on Dec. 5.
- Because it's undocumented, the map should not depend on it without the City's OK. The treated layer itself is a safer signal: segments with visit times in the past few hours mean trucks are out.

#### Fleet size

- Recent storms used about 600 pieces of equipment in January 2026 ([City](https://www.phila.gov/2026-01-23-city-of-philadelphia-prepares-for-winter-storm/)) and more than 800 in February 2026, contractors included ([City](https://www.phila.gov/2026-02-22-city-declares-snow-emergency-for-february-22-storm/)).
- How many of these carry GPS is not published.

### Later: paving and permitted closures

- **Lane closures (permits):** `…/LaneClosure_Master/FeatureServer/0` ([OpenDataPhilly](https://opendataphilly.org/datasets/street-lane-closures/)).
  - 6,666 segments, with effective and expiration dates and permit type. Last edited Dec. 5, 2026; it appears to update daily.
  - StreetSmartPHL layers 0, 1, 6 and 7 split these into current and future closures.
- **Paving:**
  - Five-year plan: StreetSmartPHL layer 15, 5,974 segments by year.
  - Paving-season status: layer 2.
  - OpenDataPhilly's own paving dataset covers only 2015 ([OpenDataPhilly](https://opendataphilly.org/datasets/paving-plan/)).
- These are about static work zones (cones, barriers), not vehicles. They fit a later, separate overlay better than this layer.

## 2. How faithful an animation could be

| Service | Right district | Right blocks | Right hours | Right truck | What would be simulated |
|---|---|---|---|---|---|
| Trash, schedule only | Yes (collection-day polygons) | No: every block in the area is a candidate | No: only "after 7 a.m."; no end hour is published | No | Which blocks, the time on each block, the number of trucks, their paths |
| Trash, visited-blocks replay | Yes | Yes, for blocks the City's GPS logged | Yes, within the 30- to 60-minute refresh | No (no truck IDs) | Grouping blocks into trucks and the path between blocks |
| Sweeping, schedule only | Yes | Yes (block-level routes) | Within a two-hour window | No | Order and timing within the window, the number of sweepers |
| Sweeping, swept-streets replay | Yes | Probably (untested until April) | Probably | Unknown | Path between blocks |
| Plows, treated-status replay | Yes | Yes, as the City's GPS logged them | Yes, 15 to 45 minutes late | Yes (`EquipmentNumber` and `Route`) | The motion between logged segments; plowing versus salting is unknown |

Points that apply to all of them:

- **Placing vehicles is mechanical:** the layers key segments by `SEG_ID` from the City's street centerlines. The repo already downloads those (`scripts/04h_fetch_streets.py`, service `Street_Centerline`). A citywide `SEG_ID` to map-pixel index lets any of these layers draw on the right block.
- **Schedule-only trash is the weakest.** A polygon says "Tuesday," not where trucks are at 10 a.m. Any animation would invent routes inside the polygon. Truck counts per district aren't published, so the number of trucks would be invented too.
- **Holidays need a hand-kept rule table.** The holiday API is closed. A table of City holidays plus the "one day late" rule covers most weeks. Odd weeks like Thanksgiving 2026 need a manual entry from the City's press release, or the layer should switch off that week.
- **Plows replay well.** Sorting one `EquipmentNumber`'s treated segments by time gives a sequence of blocks. A truck sprite can drive that sequence along the street network on a delay. The truck and the blocks are real; the speed and the path between logged segments are interpolated.
- **Reported GPS isn't ground truth.** The City says its system assumes untreated when GPS drops. Residents have reported streets shown as plowed that weren't. The map should say "the City's GPS logged," never "plowed."

## 3. Labeling

The map already labels scheduled things: the status line says "El trains show scheduled positions," and the About page explains why. Service vehicles would follow that pattern, with wording that names the method.

- **Status line** (under the transit line, only while vehicles are drawn):
  - Schedule mode: "Trash trucks and street sweepers are placed on today's scheduled routes, not at live positions."
  - Replay mode: "Plows retrace streets the City's GPS logged as treated, 15 to 45 minutes after the fact. Updated 2:15 p.m."
  - Stale data, past 90 minutes: "The City's plow data hasn't updated since 1:10 p.m."
- **Tooltip on click:**
  - Scheduled: "Scheduled: street cleaning, Logan, Tuesday 9–11 a.m. Not a live position."
  - Replayed: "Replay: route 3plow14, truck HY3. City GPS logged this block at 2:14 p.m."
- **Visual cue:**
  - Draw scheduled vehicles a little lighter than live or replayed ones, so the two can be told apart at a glance without a legend. The El isn't treated this way now; Stephen should decide whether to keep the El and these consistent.
  - Optionally, tint replayed blocks behind a plow for a few minutes, a trail drawn from the City's own data.
- **About page:** a "City service vehicles" section in the same format as "Live transit." For each kind, say what's scheduled, replayed or missing:
  - PennDOT roads aren't covered.
  - Plowing and salting aren't distinguished.
  - Truck counts are not real counts.

  Add the sources to "Data sources."
- **No vehicle counts in text.** Phrases like "40 trucks out now" would present modeled figures as counts.

## 4. Fit with the live layer

How the transit layer works today:

- **Feed:**
  - A Cloudflare Worker (`worker/septa-live.js`) runs on a one-minute cron. It polls SEPTA four times a minute and writes `live/vehicles.json` to R2. Every five minutes it also writes `live/weather.json`.
  - `scripts/38_live_feed.py` is the local stand-in, kept identical by tests.
- **Drawing:**
  - `viewer/transit.js` draws to-scale sprites from `scripts/37_vehicle_sprites.py`. Sprites are projected with the map's camera at 72 headings.
  - Vehicles are snapped to route shapes, glide between updates, and are erased under the building occlusion mask and tree mask.
  - They're drawn only when zoomed in.
  - The El is placed from a timetable in the browser (`elTrains` in `viewer/transit_core.js`) with no server work. That is the model for schedule mode.

How service vehicles would slot in:

- **Sprites:**
  - Add three kinds to `37_vehicle_sprites.py`: a rear-loading compactor, a mechanical broom and a dump truck with a plow blade.
  - Use approximate published dimensions, to be sourced when built, and the same 72-heading sheet.
  - The sheet is per map version, so v19 gets its own.
- **Street index:**
  - A new build script would write a citywide `SEG_ID` to map-pixel lookup from `Street_Centerline`, chunked by map tile so the viewer loads only what's on screen.
  - That is about 40,000 segments citywide. The size is an estimate to check: a few megabytes in all, a few kilobytes per chunk.
  - Broom routes and plow routes would be prebuilt into the same form.
- **Drawing:** reuse `transit.js`'s canvas, masks and sprite drawing rather than a second canvas. The occlusion and tree code doesn't care what kind of vehicle it hides. The cleanest route is to factor the vehicle-drawing loop so both layers feed it.
- **Schedule mode:** needs no Worker change. Static files plus the browser's clock, as with the El.
- **Replay mode:** one new Worker task, polled on its own interval:
  - **Interval:** every 15 minutes, matching the City's fastest stated refresh. Polling faster gains nothing.
  - **Requests:** one count query, plus a page per 2,000 records, for each of layers 8, 9 and 13.
  - **Out of season or off hours,** layers 13 and 9 return empty or old data, and the Worker writes nothing new.
  - **Output:** `live/city.json`, holding segment IDs, visit times, and route and equipment where present, with no geometry, since geometry comes from the static index.
  - **Size:** about 30 bytes a segment. A big storm day with 40,000 treated segments would be about 1.2 MB raw, roughly 300 KB gzipped. Both are estimates. A normal trash day is far smaller (51 blocks at 8 a.m. on Dec. 5).
  - **Trimming:** to keep it small, the file can carry only the last two hours; the viewer replays only recent segments anyway.
- **Cost and load:**
  - **City servers:** about 96 polls a day at 15-minute intervals. That's well under what one StreetSmartPHL visitor generates.
  - **R2:** at most 96 writes a day, next to about 5,800 a day for the transit file today.
  - **Viewers:** each viewer reads one cached file every few minutes, so City servers see no viewer traffic.
  - A full Treated Street Status pull as GeoJSON is 24 KB today (111 segments). Broom routes are about 360 KB per 2,000 segments, but they are static and built once.
- **Failure handling:** follow the transit pattern. Keep the last good file, and show a stale notice in the status line past a threshold.

## 5. Options

### A. Scheduled sweepers and trash trucks, no new feed

- **What it looks like:**
  - On a weekday morning, zoomed into a neighborhood whose collection day it is, a few compactor trucks crawl along streets inside that area.
  - From April to October, sweepers move along the day's broom-route blocks inside their two-hour windows.
  - Everything is labeled scheduled.
- **Work:**
  - sprites
  - the street index
  - a schedule builder (polygons to candidate blocks; broom routes by day and window)
  - a hand-kept holiday table
  - a browser placement function like `elTrains`
  - status line and About copy
  - Roughly four to six days.
- **Data risks:**
  - Trash placement inside an area is invented, as are truck counts and hours after 7 a.m.
  - Holidays and odd weeks rely on manual upkeep.
  - Sweeping is block-accurate but seasonal, so nothing shows from November through March.
- **Value:** lowest. It mostly says "it's trash day here," which the collection-day map already says.

### B. Replay the City's own GPS logs, starting with plows (recommended)

- **What it looks like:**
  - During a snow event, plows drive the streets the City logged as treated, in the order logged, about 15 to 45 minutes behind. A short-lived tint marks the blocks they just did.
  - The same machinery replays trash blocks visited today (no truck identity, so blocks are grouped by time and adjacency) and swept blocks from April.
  - Out of season, nothing is drawn.
- **Work:**
  - everything in A except the trash schedule builder
  - a Worker task and Python stand-in with matching tests, like `tests/test_live_feed.py`
  - per-truck path building along the street network
  - stale handling
  - Roughly six to nine days.
  - It's worth building plows first, since winter is when it matters, and leaving trash for a second pass.
- **Data risks:**
  - The StreetSmartPHL service is undocumented and could change without notice, so ask Streets first.
  - The GPS is the City's, with known gaps.
  - The plow layer can't be fully tested until a real storm. Polling it during the next event and saving snapshots would give test fixtures.
  - The trash layer's daily reset is inferred from one snapshot.
- **Value:** highest for the effort. It shows real City activity, honestly delayed, and matches the map's live-but-incidental tone.

### C. B plus schedules, storm history and work zones

- **What it adds:**
  - A's scheduled sweepers and trucks shown before the GPS logs arrive, faded once real visits replace them.
  - An archive of each storm's treated segments to R2, kept by polling, since the City keeps only the latest event.
  - A storm-summary view.
  - Permitted lane closures and paving drawn as cones and barriers from `LaneClosure_Master`.
- **Work:** roughly three weeks.
- **Data risks:**
  - everything above
  - mixing scheduled and replayed vehicles raises the labeling burden
  - an archive of City GPS data creates a record the map would need to describe and maintain
- **Value:** a storm archive has reporting value, for example about which neighborhoods waited longest. It may belong as a separate tool rather than on the map.

### Recommendation

Do B, plows first:

1. Ask the Streets Department whether reusing the StreetSmartPHL feature service with credit is OK, and whether layer 9's fields are stable.
2. Before building anything, run a small polling script through the next snow event to save real snapshots. That shows the refresh rate, record counts and data quality, and gives test fixtures.
3. Then build the plow replay. Add trash visits next, and sweepers in April.

Skip schedule-only trash trucks unless Stephen wants something on screen year-round. They would be mostly invented, which cuts against the map's standard.

## Open questions

1. What are the two collection-day polygons with no day (districts 3C and 2D)?
2. Does "Sanitation Vehicle Pick Up Status" reset daily, and does it ever carry recycling visits on the same blocks?
3. Was the Nov. 18, 2026, "2027 A" plow event a real deployment or a test?
4. Are the 2016 SnowRouteIdentifier routes still the City's routes?
5. How many plows, including contractors, carry GPS?
6. Will the City treat the StreetSmartPHL feature service and the storm-status endpoint as public interfaces?
7. What does the Swept Streets layer hold during the season, and for how long?

## Built (Dec. 5, 2026)

Option B was built locally as planned; nothing is uploaded or deployed yet. How to build, test and publish it: README, "City service vehicles" and "Live plow feed." What changed: CHANGELOG, Dec. 5, 2026.

**Where things stand:**
- **Trash trucks** appear in collection-day areas on the right day, 7 a.m. to 3 p.m., with invented routes. The number of trucks is an upper bound scaled from the fleet: 315 compactor trucks (WHYY, July 7, 2021) over about 1,027 km of street with pickup on an average weekday, or about 3.3 km per truck; see `TRASH` in `viewer/city_core.js`. They switch off after Dec. 31, 2026, until the City publishes its 2027 holidays and they're added to `config/city_service/calendar.json`.
- **Sweepers** follow the block schedule. They won't appear until the 2027 season's dates are added to the calendar. The Worker starts saving "Swept Streets" in April, so a later replay can be built from real records.
- **Plows** replay "Treated Street Status" only while the City's storm-status endpoint reports a Full, Conditional or Highways Only deployment, the same test StreetSmartPHL's map uses.

**Data notes found while building:**
- 24 of the 111 treated-street records had no `time_visited_unix`. `time_visited_UTC` is used instead.
- Route names vary in case ("6grid01" and "6GRID01").
- 168 SweepPHL blocks have no matching street centerline segment.
