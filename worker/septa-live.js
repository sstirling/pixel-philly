// Pixel Philly live transit feed: a Cloudflare Worker on a one-minute cron.
//
// SEPTA's live feeds send no CORS header, so a browser on
// pixelphilly.sstirling.com can't read them directly. This Worker fetches
// them four times a minute (15 s apart), keeps only vehicles on the map and
// writes one small JSON file to the R2 bucket that hosts the map:
//   live/vehicles.json  (served at https://pixelphilly.sstirling.com/live/vehicles.json)
// Every viewer then reads that one cached file, so SEPTA sees 4 requests a
// minute however many people are watching, and viewer traffic never counts
// against Worker limits.
//
// Feeds (no key needed; https://www3.septa.org/developer/):
// - TransitViewAll: buses and trolleys, with GPS heading and a report time.
// - TrainView: Regional Rail; no heading (the viewer takes direction from the track).
// The Market-Frankford El and the Broad Street Line are in neither feed; the
// viewer places El trains from the timetable instead.
//
// Output: {"fetched": unix s, "vehicles": [[source, route, id, lon, lat,
//   heading|null, late min|null, destination, report time unix s, cars|null], ...]}
// source "tv" (TransitView: route is the route id) or "rr" (TrainView: route
// is the line name, e.g. "Trenton").
//
// If a feed fails, the last good file is left in place; the viewer warns when
// it's more than two minutes old.
//
// Weather: every 5 minutes it also writes live/weather.json from the National
// Weather Service's latest observation at Philadelphia International Airport
// (public domain, https://www.weather.gov/documentation/services-web-api):
//   {"fetched", "observed" (unix s), "station", "kind": "snow"|"rain"|"mix"|null,
//    "intensity": "light"|"moderate"|"heavy"|null, "text",
//    "temp_c" (as reported, or null), "night" (true|false|null), "thunder" (true|false)}
// The viewer animates rain or snow from it, and draws nothing otherwise, and
// shows the temperature in a small pixel badge. A
// weather failure never touches vehicles.json.
//
// Plows: every 5 minutes it asks the City's storm-status endpoint (getStorm,
// the same one the StreetSmartPHL / PlowPHL app reads) whether a snow event is
// on. While one is, it writes live/plows.json from the City's GPS log of
// treated streets (StreetSmartPHL layer 9, "Treated Street Status"): every
// street segment a plow or salt truck visited in the last 3 hours.
//   {"fetched", "storm": {"active", "deployment", "year", "letters", "begun"},
//    "visits": [[equipment number|null, route, seg_id, visit time unix s], ...]}
// Visits are sorted by time, then seg_id, equipment and route. While no event
// is on, visits is empty and the file is rewritten only when the storm status
// changes (so "fetched" then means "status last changed", not freshness); that
// saves R2 writes for the months with no snow. A failure keeps the last good file.
// Sweeping: in the street-cleaning season (SWEPT_SEASON) it also saves the raw
// attributes of layer 13 ("Swept Streets") to live/swept.json every 15
// minutes. Nothing reads it yet; it collects real data to build from.
//
// Setup (Cloudflare dashboard, no build step): see README "Live transit layer".
// Bindings: an R2 bucket binding named BUCKET -> pixel-philly. Trigger: cron "* * * * *".
// The only export is the default handler object: Workers treat other named
// exports of the main module as entrypoints, so helpers stay unexported.
// Tests: tests/test_live_feed.py runs normalize() in Chromium against saved
// SEPTA responses and checks it matches scripts/38_live_feed.py;
// tests/test_weather.py does the same for weatherKind() and weatherRecord(),
// and tests/test_plow_feed.py for stormActive(), plowsRecord(),
// plowsNeedsWrite() and arcgisQueryAll().

const TRANSITVIEW = "https://www3.septa.org/api/TransitViewAll/index.php";
const TRAINVIEW = "https://www3.septa.org/api/TrainView/index.php";
// The v18 map's lon/lat extent (map.json fit.bounds_wgs84); the viewer
// also drops vehicles outside the city line
const BOUNDS = [-75.28399636541867, 39.86480815125875, -74.94781362117637, 40.141246179090835];
const MAX_REPORT_AGE_S = 300; // a bus that hasn't reported in 5 minutes is likely out of service
const POLLS_PER_RUN = 4;
const POLL_INTERVAL_MS = 15000;
const STATION = "KPHL";
const WEATHER_URL = `https://api.weather.gov/stations/${STATION}/observations/latest`;
const WEATHER_EVERY_MIN = 5; // KPHL reports hourly, plus special reports when the weather changes
// METAR present-weather codes. Falling snow, snow grains and ice pellets are
// drawn as snow; rain, drizzle and unknown precipitation as rain. Fog, mist
// and haze draw nothing; thunder is flagged separately (weatherThunder) and gets
// its own storm look.
const SNOW = new Set(["SN", "SG", "PL"]);
const RAIN = new Set(["RA", "DZ", "UP"]);
const DESCRIPTORS = new Set(["MI", "PR", "BC", "DR", "BL", "SH", "TS", "FZ"]);
const LEVELS = [null, "light", "moderate", "heavy"];
// City of Philadelphia plow and sweeper data (the City OK'd its use). Only
// anonymous endpoints: the StreetSmartPHL app's own login is never used.
const STORM_URL = "https://stsweb.phila.gov/StreetsCityWorks/api/Storm/getStorm";
const STREETSMART = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/StreetSmartPHL/FeatureServer";
const PLOW_LAYER = `${STREETSMART}/9/query`; // "Treated Street Status"
const SWEPT_LAYER = `${STREETSMART}/13/query`; // "Swept Streets"
// The deployments for which the StreetSmartPHL app says a snow event is on:
// hasActiveSnowEvent() in https://streetsmartphl.phila.gov/assets/index-*.js
// (read Dec. 5, 2026) compares getStorm's Deployment, exactly, to these three
const ACTIVE_DEPLOYMENTS = new Set(["Full Deployment", "Conditional Deployment", "Highways Only"]);
const PLOWS_EVERY_MIN = 5;
const PLOWS_MINUTE = 2; // off the weather minute, so the two don't share a run's subrequests
const PLOW_WINDOW_S = 3 * 3600;
const SWEPT_EVERY_MIN = 15;
const SWEPT_MINUTE = 7;
// TODO(each spring): the City announces the mechanical street-cleaning season
// every year (2026 ran April 6 to Oct. 29). These bracket the 2027 season
// generously until it's announced: April 1, 2027, 00:00 EDT to Dec. 1, 2027, 00:00 EST.
const SWEPT_SEASON = [1806552000, 1827637200];
const ARCGIS_PAGE = 2000; // the layers' maxRecordCount
const ARCGIS_MAX_PAGES = 50; // 100,000 records; more than that means something is wrong

const num = (v) => {
  const x = typeof v === "number" ? v : parseFloat(v);
  return Number.isFinite(x) ? x : null;
};
const round6 = (x) => Math.round(x * 1e6) / 1e6;
// SEPTA reports 998/999 minutes late when it has no estimate
const lateness = (v) => {
  const x = num(v);
  return x === null || Math.abs(x) > 600 ? null : x;
};
const inside = (lon, lat, b) => lon >= b[0] && lon <= b[2] && lat >= b[1] && lat <= b[3];
// TrainView reports trains it can't locate at one fixed point in Suburban
// Station, even when their current stop is miles away (observed, not
// documented; 7 of 24 trains in tests/fixtures/septa/trainview.json). Those
// aren't positions, so they're dropped. Compared at 5 decimal places (~1 m).
const PLACEHOLDER = [-75.1677778, 39.9538889];
const isPlaceholder = (lon, lat) =>
  Math.round(lon * 1e5) === Math.round(PLACEHOLDER[0] * 1e5) && Math.round(lat * 1e5) === Math.round(PLACEHOLDER[1] * 1e5);

function normalize(transitView, trainView, nowS, bounds = BOUNDS) {
  const vehicles = [];
  for (const group of transitView?.routes || []) {
    for (const [route, list] of Object.entries(group)) {
      for (const v of list || []) {
        const lon = num(v.lng), lat = num(v.lat), ts = num(v.timestamp);
        if (lon === null || lat === null || !inside(lon, lat, bounds)) continue;
        if (ts !== null && nowS - ts > MAX_REPORT_AGE_S) continue;
        vehicles.push(["tv", String(v.route_id || route), String(v.VehicleID ?? v.label ?? ""), round6(lon), round6(lat),
          num(v.heading), lateness(v.late), String(v.destination || ""), ts ?? nowS, null]);
      }
    }
  }
  for (const t of Array.isArray(trainView) ? trainView : []) {
    const lon = num(t.lon), lat = num(t.lat);
    if (lon === null || lat === null || !inside(lon, lat, bounds) || isPlaceholder(lon, lat)) continue;
    const consist = String(t.consist || "").split(",").filter((c) => c.trim()).length;
    vehicles.push(["rr", String(t.line || ""), String(t.trainno || ""), round6(lon), round6(lat),
      null, lateness(t.late), String(t.dest || ""), nowS, consist || null]);
  }
  vehicles.sort((a, b) => (a[0] + a[2] < b[0] + b[2] ? -1 : a[0] + a[2] > b[0] + b[2] ? 1 : 0));
  return { fetched: nowS, vehicles };
}

// [kind, intensity] for an NWS presentWeather list (same as weather_kind in
// scripts/38_live_feed.py). Only rawString is read (e.g. "-SN", "+TSRA",
// "RASN"). Weather in the vicinity (VC) and blowing or drifting snow (BL, DR:
// lifted off the ground, not falling) don't count.
function weatherKind(presentWeather) {
  let snow = false, rain = false, level = 0;
  for (const item of presentWeather || []) {
    const raw = String((item && item.rawString) || "").trim().toUpperCase();
    if (!raw || raw.startsWith("VC")) continue;
    const lvl = raw[0] === "-" ? 1 : raw[0] === "+" ? 3 : 2;
    let code = raw.replace(/^[+-]+/, "");
    let lifted = false;
    while (DESCRIPTORS.has(code.slice(0, 2))) {
      lifted = lifted || code.startsWith("BL") || code.startsWith("DR");
      code = code.slice(2);
    }
    if (lifted) continue;
    const found = [];
    for (let i = 0; i < code.length; i += 2) found.push(code.slice(i, i + 2));
    const s = found.some((c) => SNOW.has(c)), r = found.some((c) => RAIN.has(c));
    if (s || r) { snow = snow || s; rain = rain || r; level = Math.max(level, lvl); }
  }
  const kind = snow && rain ? "mix" : snow ? "snow" : rain ? "rain" : null;
  return [kind, kind ? LEVELS[level] : null];
}

// Is there a thunderstorm at the station (same as weather_thunder in
// scripts/38_live_feed.py)? Any report with the TS descriptor ("TSRA", "+TSRA",
// "TS"); a storm in the vicinity ("VCTS") doesn't count, as for rain and snow.
function weatherThunder(presentWeather) {
  for (const item of presentWeather || []) {
    let code = String((item && item.rawString) || "").trim().toUpperCase().replace(/^[+-]+/, "");
    if (code.startsWith("VC")) continue;
    while (DESCRIPTORS.has(code.slice(0, 2))) {
      if (code.startsWith("TS")) return true;
      code = code.slice(2);
    }
  }
  return false;
}

// What live/weather.json holds, from an NWS observation response
function weatherRecord(observation, nowS) {
  const props = (observation && observation.properties) || {};
  const ts = props.timestamp ? Date.parse(props.timestamp) : NaN;
  const [kind, intensity] = weatherKind(props.presentWeather);
  return { fetched: nowS, observed: Number.isFinite(ts) ? Math.floor(ts / 1000) : null, station: STATION, kind, intensity,
           text: String(props.textDescription || ""), temp_c: tempC(props.temperature), night: isNight(props.icon),
           thunder: weatherThunder(props.presentWeather) };
}

// Degrees Celsius as NWS reports them, unrounded; null when missing or when
// NWS quality control marks the value as failed ("X")
function tempC(t) {
  if (!t || typeof t.value !== "number" || !Number.isFinite(t.value) || t.qualityControl === "X") return null;
  return t.value;
}

// NWS's icon URL says day or night (".../icons/land/night/skc?size=medium")
function isNight(icon) {
  const m = /\/land\/(day|night)\//.exec(String(icon || ""));
  return m ? m[1] === "night" : null;
}

async function pollWeather(env) {
  const obs = await getJson(WEATHER_URL);
  await env.BUCKET.put("live/weather.json", JSON.stringify(weatherRecord(obs, Math.floor(Date.now() / 1000))), {
    httpMetadata: { contentType: "application/json", cacheControl: "public, max-age=60" },
  });
}

// Is a snow event on? The same test as the StreetSmartPHL app's
// hasActiveSnowEvent(): getStorm's Deployment is exactly "Full Deployment",
// "Conditional Deployment" or "Highways Only". Same as storm_active() in
// scripts/38_live_feed.py.
function stormActive(storm) {
  const d = storm && typeof storm === "object" ? storm.Deployment : null;
  return typeof d === "string" && ACTIVE_DEPLOYMENTS.has(d);
}

const text = (v) => (v === null || v === undefined ? "" : String(v).trim());

// What live/plows.json holds, from a getStorm response and layer 9 features
// (attributes seg_id, time_visited_UTC, time_visited_unix, Route,
// EquipmentNumber). The visit time comes from time_visited_UTC (epoch ms),
// because 24 of the 111 records from Nov. 18, 2026, have no
// time_visited_unix; time_visited_unix is the fallback. (time_visted_EST is
// that time shifted 5 hours, not a real epoch, so it's never read.) Records
// without a whole-number seg_id or any visit time are dropped. Same as
// plows_record() in scripts/38_live_feed.py.
function plowsRecord(storm, features, nowS) {
  const s = storm && typeof storm === "object" ? storm : {};
  const visits = [];
  for (const f of features || []) {
    const a = (f && f.attributes) || {};
    const seg = num(a.seg_id), ms = num(a.time_visited_UTC);
    const t = ms !== null ? Math.floor(ms / 1000) : num(a.time_visited_unix);
    if (!Number.isInteger(seg) || !Number.isInteger(t)) continue;
    visits.push([text(a.EquipmentNumber) || null, text(a.Route), seg, t]);
  }
  const cmp = (x, y) => (x < y ? -1 : x > y ? 1 : 0);
  visits.sort((a, b) => cmp(a[3], b[3]) || cmp(a[2], b[2]) || cmp(a[0] ?? "", b[0] ?? "") || cmp(a[1], b[1]));
  // begun is kept as getStorm reports it (null today); its format is unseen
  // outside a storm, so it isn't parsed
  const begun = s.DateTimeStormBegun === undefined || s.DateTimeStormBegun === null ? null : String(s.DateTimeStormBegun);
  return { fetched: nowS,
           storm: { active: stormActive(s), deployment: text(s.Deployment), year: text(s.StormYear),
                    letters: text(s.StormLetters), begun },
           visits };
}

// Should live/plows.json be rewritten? Always during a snow event (visits
// change); otherwise only when the storm status differs from the file's, so
// the months without snow cost no R2 writes. Same as plows_needs_write().
function plowsNeedsWrite(prev, next) {
  if (next.storm.active) return true;
  const p = prev && prev.storm;
  if (!p) return true;
  return ["active", "deployment", "year", "letters", "begun"].some((k) => p[k] !== next.storm[k]);
}

// Every feature an ArcGIS FeatureServer query returns, a page (ARCGIS_PAGE
// records) at a time. ArcGIS sets exceededTransferLimit while more pages
// remain, and reports errors as HTTP 200 with an "error" object, so both are
// checked; a partial result throws rather than being written. Same as
// arcgis_query_all() in scripts/38_live_feed.py. get is getJson in the Worker
// and a stand-in in tests.
async function arcgisQueryAll(url, params, get) {
  const features = [];
  for (let page = 0; page < ARCGIS_MAX_PAGES; page++) {
    const q = new URLSearchParams({ ...params, orderByFields: "OBJECTID", resultOffset: String(page * ARCGIS_PAGE),
                                    resultRecordCount: String(ARCGIS_PAGE), f: "json" });
    const r = await get(`${url}?${q}`);
    if (!r || r.error || !Array.isArray(r.features)) throw new Error(`${url}: ${JSON.stringify((r && r.error) || "no features")}`);
    features.push(...r.features);
    if (!r.exceededTransferLimit) return features;
  }
  throw new Error(`${url}: more than ${ARCGIS_MAX_PAGES} pages`);
}

// The layer 9 query: visits since the window opened, attributes only.
// ArcGIS reads a TIMESTAMP literal as UTC (checked Dec. 5, 2026: it matched
// comparing the field's epoch ms). The time_visited_unix clause catches any
// record with only that field, as plowsRecord() falls back to it.
function plowQuery(nowS) {
  const since = nowS - PLOW_WINDOW_S;
  const ts = new Date(since * 1000).toISOString().slice(0, 19).replace("T", " ");
  return { where: `time_visited_UTC >= TIMESTAMP '${ts}' OR time_visited_unix >= ${since}`,
           outFields: "seg_id,time_visited_UTC,time_visited_unix,Route,EquipmentNumber", returnGeometry: "false" };
}

async function pollPlows(env) {
  const storm = await getJson(STORM_URL);
  const nowS = Math.floor(Date.now() / 1000);
  const features = stormActive(storm) ? await arcgisQueryAll(PLOW_LAYER, plowQuery(nowS), getJson) : [];
  const out = plowsRecord(storm, features, nowS);
  if (!out.storm.active) {
    const obj = await env.BUCKET.get("live/plows.json");
    const prev = obj ? await obj.json().catch(() => null) : null;
    if (!plowsNeedsWrite(prev, out)) return "unchanged";
  }
  await env.BUCKET.put("live/plows.json", JSON.stringify(out), {
    httpMetadata: { contentType: "application/json", cacheControl: "public, max-age=60" },
  });
  return out.storm.active ? `${out.visits.length} visits` : "inactive";
}

// Raw layer 13 attributes, saved in season to learn what the layer holds
async function pollSwept(env) {
  const features = await arcgisQueryAll(SWEPT_LAYER, { where: "1=1", outFields: "*", returnGeometry: "false" }, getJson);
  const out = { fetched: Math.floor(Date.now() / 1000), features: features.map((f) => (f && f.attributes) || {}) };
  await env.BUCKET.put("live/swept.json", JSON.stringify(out), {
    httpMetadata: { contentType: "application/json", cacheControl: "public, max-age=300" },
  });
}

async function getJson(url) {
  const r = await fetch(url, { headers: { "User-Agent": "pixel-philly live map (https://github.com/sstirling/pixel-philly)" },
                               cf: { cacheTtl: 0 } });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}

async function pollOnce(env) {
  const [tv, rr] = await Promise.all([getJson(TRANSITVIEW), getJson(TRAINVIEW)]);
  const out = normalize(tv, rr, Math.floor(Date.now() / 1000));
  await env.BUCKET.put("live/vehicles.json", JSON.stringify(out), {
    httpMetadata: { contentType: "application/json", cacheControl: "public, max-age=10" },
  });
  return out.vehicles.length;
}

export default {
  async scheduled(event, env, ctx) {
    const minute = new Date(event.scheduledTime).getUTCMinutes();
    const nowS = Math.floor(event.scheduledTime / 1000);
    // City feeds run alongside the SEPTA polls, not before them, so a slow
    // City server never delays vehicles; each keeps its last good file on failure
    const side = [];
    if (minute % PLOWS_EVERY_MIN === PLOWS_MINUTE) {
      side.push(pollPlows(env).catch((err) => console.log(`plows failed: ${err}`)));
    }
    if (minute % SWEPT_EVERY_MIN === SWEPT_MINUTE && nowS >= SWEPT_SEASON[0] && nowS < SWEPT_SEASON[1]) {
      side.push(pollSwept(env).catch((err) => console.log(`swept failed: ${err}`)));
    }
    if (minute % WEATHER_EVERY_MIN === 0) {
      try {
        await pollWeather(env);
      } catch (err) {
        console.log(`weather failed: ${err}`); // keep the last good file
      }
    }
    for (let i = 0; i < POLLS_PER_RUN; i++) {
      const started = Date.now();
      try {
        await pollOnce(env);
      } catch (err) {
        console.log(`poll ${i} failed: ${err}`); // keep the last good file
      }
      if (i < POLLS_PER_RUN - 1) {
        await new Promise((res) => setTimeout(res, Math.max(0, POLL_INTERVAL_MS - (Date.now() - started))));
      }
    }
    await Promise.all(side);
  },
  // Visiting the Worker's own URL reports how fresh the file is. It never
  // polls SEPTA or writes, so nobody can run up requests or bucket writes.
  async fetch(request, env) {
    const obj = await env.BUCKET.get("live/vehicles.json");
    if (!obj) return new Response("no live/vehicles.json yet: the cron trigger hasn't run (allow up to 15 minutes after adding it)\n");
    const data = await obj.json();
    const age = Math.round(Date.now() / 1000 - data.fetched);
    let report = `ok: live/vehicles.json has ${data.vehicles.length} vehicles, fetched ${age} s ago\n`;
    const plows = await env.BUCKET.get("live/plows.json");
    if (!plows) {
      report += "no live/plows.json yet (written within 5 minutes of the first run)\n";
    } else {
      const p = await plows.json();
      const pAge = Math.round(Date.now() / 1000 - p.fetched);
      report += p.storm.active
        ? `live/plows.json: ${p.storm.deployment} (${p.storm.year} ${p.storm.letters}), ${p.visits.length} visits, fetched ${pAge} s ago\n`
        : `live/plows.json: no snow event (status last changed ${pAge} s ago)\n`;
    }
    return new Response(report);
  },
};
