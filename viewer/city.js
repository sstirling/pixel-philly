// City service vehicles on the map: invented trash trucks on today's
// collection areas, scheduled street sweepers, and, during a snow event,
// plows replaying the City's own GPS log. Research, sources and what is real:
// docs/city_service_vehicles.md; pure logic: city_core.js.
//
// Drawing goes through the transit layer (transit.js addSource), so these
// vehicles share its canvas, zoom threshold, building and tree masks and
// tooltips.
//
// Data:
// - output/philly/city/<version>/<CITY_BUILD>/: meta.json (calendar, chunk
//   list), streets/<cx>_<cy>.json (loaded when on screen) and
//   seg_chunks.json (loaded only during a snow event); built by
//   scripts/57_build_city_service.py
// - output/philly/city/<version>/sprites.{json,png}: the trash, broom and
//   plow sprites (37_vehicle_sprites.py --set city)
// - live/plows.json: storm status and recent treated segments, written by
//   the Worker every few minutes (worker/septa-live.js)

import { bearingOf, invert2, pickByBearing } from "./transit_core.js?v=19";
import {
  describeCity, nyDay, plowAt, plowTracks, prepareChunk, addToGraph, sweepers, trashPlan, trashTrucks, walkAt,
} from "./city_core.js?v=2";

export const CITY_BUILD = "20261205";
const PLOWS_POLL_MS = 60000;
// The City says its map can take 15 to 45 minutes to show a treated street
// (StreetSmartPHL's disclaimer), so plows replay 45 minutes behind the clock
// to have the log in hand before they get there
const REPLAY_LAG_S = 45 * 60;
const STALE_S = 90 * 60;
// Scheduled and invented vehicles are drawn a little lighter than the plow
// replay, which follows the City's own log
const SCHEDULED_ALPHA = 0.8;
const MAX_CHUNKS = 120;

export function createCityLayer(transit, { meta, root, plowsUrl, status, now = () => new Date() }) {
  const base = `${root}output/philly/city/${meta.version}/`;
  const dataBase = `${base}${CITY_BUILD}/`;
  let info = null, sprites = null, sheet = null, inv = null, have = null;
  const chunks = new Map();     // "cx_cy" -> prepared chunk, or "loading" / "missing"
  const plans = new Map();      // "cx_cy ymd" -> [{kind, legs, ...}]
  let plows = null, plowsError = null, segChunks = null, tracks = [], tracksFor = "";
  const graph = new Map();      // every loaded chunk's streets, for plow paths between chunks
  let statusText = "", lastStatus = 0;

  async function load() {
    const get = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.json(); };
    [info, sprites] = await Promise.all([get(`${dataBase}meta.json`), get(`${base}sprites.json`)]);
    inv = invert2(sprites.ground_to_px);
    have = new Set(info.chunks);
    sheet = new Image();
    sheet.src = `${base}sprites.png`;
    await sheet.decode();
  }

  function chunk(key) {
    const c = chunks.get(key);
    if (c) return typeof c === "string" ? null : c;
    if (!have.has(key)) return null;
    chunks.set(key, "loading");
    fetch(`${dataBase}streets/${key}.json`).then((r) => (r.ok ? r.json() : null)).then((d) => {
      if (!d) { chunks.set(key, "missing"); return; }
      const prep = prepareChunk(d, inv);
      chunks.set(key, prep);
      addToGraph(graph, prep.segs);
      tracksFor = ""; // plows may now reach this chunk's streets
      // Old chunks stay in the graph (small) but their vehicle plans are dropped
      if (chunks.size > MAX_CHUNKS) {
        const old = chunks.keys().next().value;
        chunks.delete(old);
        for (const k of plans.keys()) if (k.startsWith(`${old} `)) plans.delete(k);
      }
    }).catch(() => chunks.set(key, "missing"));
    return null;
  }

  function planFor(prep, ymd) {
    const k = `${prep.key} ${ymd}`;
    if (!plans.has(k)) plans.set(k, [...trashTrucks(prep, ymd, info.calendar), ...sweepers(prep, ymd, info.calendar)]);
    return plans.get(k);
  }

  // --- plows ---------------------------------------------------------------------------------
  async function pollPlows() {
    try {
      const r = await fetch(plowsUrl, { cache: "no-cache" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      plowsError = null;
      if (!plows || data.fetched !== plows.fetched) { plows = data; tracksFor = ""; }
      if (plows.storm?.active && !segChunks) {
        segChunks = new Map();
        const idx = await fetch(`${dataBase}seg_chunks.json`).then((x) => x.json());
        for (const [key, ids] of Object.entries(idx)) for (const id of ids) segChunks.set(id, key);
      }
    } catch (err) {
      plowsError = err;
    }
  }

  function plowItems(push) {
    if (!plows?.storm?.active || !segChunks) return 0;
    // Load every chunk the log touches (a storm's log reaches only so many),
    // so trucks can be followed from off screen into view
    const need = new Set();
    for (const v of plows.visits) { const k = segChunks.get(v[2]); if (k) need.add(k); }
    for (const k of need) chunk(k);
    const loaded = [...need].filter((k) => chunks.get(k) && typeof chunks.get(k) !== "string").length;
    const sig = `${plows.fetched} ${loaded}`;
    if (sig !== tracksFor) {
      const segOf = (id) => { const p = chunks.get(segChunks.get(id)); return p && typeof p !== "string" ? p.byId.get(id) || null : null; };
      tracks = plowTracks(plows.visits, segOf, graph);
      tracksFor = sig;
    }
    const clock = now().getTime() / 1000 - REPLAY_LAG_S;
    let n = 0;
    for (const t of tracks) {
      const pos = plowAt(t, clock);
      if (pos) { push("plow", pos, { kind: "plow", equip: t.equip, route: pos.route, visit: pos.visit, logged: pos.logged }, 1); n++; }
    }
    return n;
  }

  // --- the transit layer calls this every frame ------------------------------------------------
  function source({ toScreen, visible, view }) {
    if (!info || !sheet) return [];
    const items = [];
    let scheduled = 0, plowCount = 0;
    const push = (kind, pos, v, alpha) => {
      const [sx, sy] = toScreen(pos.x, pos.y);
      if (!visible(sx, sy)) return;
      const sprite = pickByBearing(sprites.kinds[kind].sprites, bearingOf(inv, pos.dx, pos.dy));
      v.describe = () => describeCity(v);
      items.push({ sx, sy, mx: pos.x, my: pos.y, sprite, sheet, alpha, v });
      if (kind === "plow") plowCount++; else scheduled++;
    };
    const date = now();
    const { ymd, secs } = nyDay(date);
    const size = info.chunk_px;
    const cx0 = Math.floor(view.x0 / size) - 1, cx1 = Math.floor(view.x1 / size) + 1;
    const cy0 = Math.floor(view.y0 / size) - 1, cy1 = Math.floor(view.y1 / size) + 1;
    if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) <= 64) {
      for (let cy = cy0; cy <= cy1; cy++) {
        for (let cx = cx0; cx <= cx1; cx++) {
          const prep = chunk(`${cx}_${cy}`);
          if (!prep) continue;
          for (const veh of planFor(prep, ymd)) {
            const pos = walkAt(veh.legs, secs);
            if (pos) push(veh.kind, pos, { kind: veh.kind, hour: veh.hour, day: nyDay(date).dow }, SCHEDULED_ALPHA);
          }
        }
      }
    }
    plowItems(push);
    updateStatus(scheduled, ymd);
    return items;
  }

  function updateStatus(scheduled, ymd) {
    const t = Date.now();
    if (t - lastStatus < 1000) return;
    lastStatus = t;
    const parts = [];
    if (scheduled) parts.push("Trash trucks and street sweepers are placed on today's schedule, not at live positions; trash routes are invented.");
    if (plows?.storm?.active) {
      const age = now().getTime() / 1000 - plows.fetched;
      const at = new Date(plows.fetched * 1000).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit",
        timeZone: "America/New_York" }).replace("AM", "a.m.").replace("PM", "p.m.");
      parts.push(age > STALE_S
        ? `The City's plow data hasn't updated since ${at}.`
        : `Plows retrace streets the City's GPS logged as treated, about 45 minutes after the fact (updated ${at}).`);
    } else if (plowsError && plows?.storm?.active !== false) {
      // Say nothing: with no plow file there's nothing to explain
    }
    const off = info ? trashPlan(ymd, info.calendar).off : null;
    if (off === "calendar" && scheduled === 0) { /* holidays not loaded for this year: trucks are off, quietly */ }
    const text = parts.join(" ");
    if (text !== statusText) { statusText = text; status.textContent = text; status.hidden = !text; }
  }

  let timer = null;
  async function start() {
    try {
      await load();
    } catch (err) {
      return; // no city data for this version: the layer stays empty
    }
    transit.addSource(source);
    pollPlows();
    timer = timer || setInterval(pollPlows, PLOWS_POLL_MS);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) { clearInterval(timer); timer = null; }
      else if (!timer) { pollPlows(); timer = setInterval(pollPlows, PLOWS_POLL_MS); }
    });
  }
  return { start };
}
