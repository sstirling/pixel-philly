# Plow feed fixtures

Used by `tests/test_plow_feed.py` (the Worker's and `scripts/38_live_feed.py`'s plow feed) and available to the viewer's replay tests. The City of Philadelphia OK'd use of this data. All requests were anonymous.

| File | Real or synthetic | Source | Fetched |
| --- | --- | --- | --- |
| `getstorm_inactive.json` | **Real** | `https://stsweb.phila.gov/StreetsCityWorks/api/Storm/getStorm` | Dec. 5, 2026, 13:44 UTC (no snow event: every field empty or null) |
| `layer9_attributes.json` | **Real** | StreetSmartPHL FeatureServer layer 9 ("Treated Street Status"): `query?where=1=1&outFields=*&returnGeometry=false&orderByFields=OBJECTID&resultRecordCount=2000&f=json` | Dec. 5, 2026, 13:44 UTC |
| `layer9_segments.geojson` | **Real** | Same layer: `query?where=1=1&outFields=*&returnGeometry=true&outSR=4326&orderByFields=OBJECTID&f=geojson` | Dec. 5, 2026, 13:44 UTC |
| `getstorm_active_SYNTHETIC.json` | **Synthetic**, written by hand | Shaped like the real getStorm response, with `Deployment` "Full Deployment" and the "2027 A" storm's year and letters from layer 9 | Written Dec. 5, 2026 |

Layer 9 base URL: `https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/StreetSmartPHL/FeatureServer/9`.

**What the real layer 9 files hold:** 111 records left from the Nov. 18, 2026, "2027 A" event (`StormYear` "2027", `StormLetters` "A "), on 54 distinct street segments (`seg_id`), from two vehicles (`EquipmentNumber` 197076 and 185111) on routes 6grid01, 6GRID01, 6grid03, 6GRID03 and 3plow14 (case as the City writes it). 24 records, all with `SOURCE` "BUFFER", have no `time_visited_unix`, so the feed takes every visit time from `time_visited_UTC` (epoch ms), falling back to `time_visited_unix`. `time_visted_EST` (sic) is that time shifted 5 hours, not a real epoch, and isn't used. Both files are the same 111 records in `OBJECTID` order, one without geometry and one with WGS84 (EPSG:4326) line strings.

**What's guessed in the synthetic file:** getStorm's format for `DateTimeStormBegun` during a storm hasn't been seen (it's null outside one). The value here, "2026-11-18T12:00:30", is local time for the begin time layer 9 records (`DateTimeStormBegun` 1795021230000 ms, 17:00:30 UTC). The feed passes it through as text and never parses it, so the guess doesn't affect any test result.

When a real snow event is on, save a real active getStorm response next to these (for example `getstorm_active_<date>.json`) and note it here.
