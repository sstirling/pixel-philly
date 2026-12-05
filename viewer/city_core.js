// Pure functions for the City service-vehicle layer (viewer/city.js): the
// trash and sweeping calendar, invented trash-truck and sweeper routes, and
// the plow replay. No DOM and no imports, so tests/test_city_service.py can
// run them in Chromium.
//
// What is real and what isn't (docs/city_service_vehicles.md):
// - Trash trucks: the area and the day are the City's (collection-day
//   polygons, holiday rules and overrides in meta.calendar); the routes,
//   the number of trucks and the hours past 7 a.m. are invented.
// - Sweepers: the blocks, days and two-hour windows are the City's
//   (SweepPHL); the order of blocks inside a window and the number of
//   sweepers are invented.
// - Plows: which segments the City's GPS logged as treated, by which truck
//   and when, are the City's (PlowPHL "Treated Street Status"); the motion
//   along and between logged segments is interpolated.
//
// Streets come from output/philly/city/<version>/<build>/streets/<cx>_<cy>.json
// (scripts/57_build_city_service.py): rows [seg_id, pts, fnode, tnode,
// oneway, cls, trash, sweep] with pts in map px. Speeds and lengths are in
// ground meters through `inv`, the map px -> (east m, north m) matrix (the
// inverse of a sprite sheet's ground_to_px), as in transit_core.js.

const IDENTITY = [[1, 0], [0, 1]];
const DAY = 86400;

// --- clock and calendar ------------------------------------------------------------------
const NY = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hourCycle: "h23",
  year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });

// The date ("2026-12-08"), weekday (0 = Monday) and seconds since midnight in Philadelphia
export function nyDay(date) {
  const p = Object.fromEntries(NY.formatToParts(date).map((x) => [x.type, x.value]));
  const ymd = `${p.year}-${p.month}-${p.day}`;
  return { ymd, dow: dowOf(ymd), secs: +p.hour * 3600 + +p.minute * 60 + +p.second + date.getMilliseconds() / 1000 };
}

const utcOf = (ymd) => Date.UTC(+ymd.slice(0, 4), +ymd.slice(5, 7) - 1, +ymd.slice(8, 10));
export const dowOf = (ymd) => (new Date(utcOf(ymd)).getUTCDay() + 6) % 7;
export const addDays = (ymd, n) => new Date(utcOf(ymd) + n * DAY * 1000).toISOString().slice(0, 10);
const CODES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];

// Which regular collection days are picked up on `ymd`:
// {primary: [day codes 0-5], secondary: [day codes], off: reason|null}.
// A segment is collected today when its first day is in primary or its
// second (twice-a-week) day is in secondary. Rules (calendar.rules, from
// phila.gov): no pickup on a weekday holiday and one day late for the rest
// of the week, a Friday holiday's pickup on Saturday; weekend holidays
// change nothing; twice-a-week areas get only their first day in a holiday
// week. Weeks with two weekday holidays need an override, or there's no
// trash that week; so does any date past calendar.covers_through, since the
// holidays aren't known yet.
export function trashPlan(ymd, cal) {
  const none = (off) => ({ primary: [], secondary: [], off });
  if (cal.covers_through && ymd > cal.covers_through) return none("calendar");
  const dow = dowOf(ymd);
  const monday = addDays(ymd, -dow);
  const over = cal.overrides?.[monday];
  if (over) return { primary: (over[ymd] || []).map((c) => CODES.indexOf(c)).filter((d) => d >= 0), secondary: [], off: null };
  const holidays = [];
  for (let i = 0; i < 5; i++) if (cal.holidays?.[addDays(monday, i)]) holidays.push(i);
  if (holidays.length > 1) return none("two holidays");
  if (dow === 6) return none(null);
  if (!holidays.length) return { primary: dow < 5 ? [dow] : [], secondary: [dow], off: null };
  const h = holidays[0];
  if (dow === h) return none(null);
  // Before the holiday days run as usual; from the day after it, each day
  // picks up the previous day's collection (Saturday picks up Friday's)
  return { primary: [dow < h ? dow : dow - 1], secondary: [], off: null };
}

export function collectsToday(trash, plan) {
  if (!trash) return false;
  return plan.primary.includes(trash[0]) || (trash[1] !== null && trash[1] !== undefined && plan.secondary.includes(trash[1]));
}

// The weekday whose sweeping runs on `ymd` (Monday-Thursday in season, not
// on a holiday), or null
export function sweepDay(ymd, cal) {
  const sw = cal.sweeping;
  const dow = dowOf(ymd);
  if (dow > 3 || cal.holidays?.[ymd]) return null;
  return (sw?.seasons || []).some(([a, b]) => ymd >= a && ymd <= b) ? dow : null;
}

// --- street graph --------------------------------------------------------------------------
// A chunk's rows as segments with cumulative lengths, plus the graph:
// node id -> [{seg, fwd}] ways to leave that node (respecting one-way streets).
export function prepareChunk(chunk, inv = IDENTITY) {
  const segs = chunk.segs.map(([id, pts, fnode, tnode, oneway, cls, trash, sweep]) => {
    const n = pts.length / 2;
    const cumM = new Float64Array(n);
    for (let i = 1; i < n; i++) {
      const dx = pts[2 * i] - pts[2 * i - 2], dy = pts[2 * i + 1] - pts[2 * i - 1];
      cumM[i] = cumM[i - 1] + Math.hypot(inv[0][0] * dx + inv[0][1] * dy, inv[1][0] * dx + inv[1][1] * dy);
    }
    return { id, pts, fnode, tnode, oneway, cls, trash, sweep, cumM, lenM: Math.max(cumM[n - 1], 0.5) };
  });
  const graph = new Map();
  addToGraph(graph, segs);
  return { key: `${chunk.chunk[0]}_${chunk.chunk[1]}`, segs, graph, byId: new Map(segs.map((s) => [s.id, s])) };
}

export function addToGraph(graph, segs) {
  const add = (node, exit) => { if (!graph.has(node)) graph.set(node, []); graph.get(node).push(exit); };
  for (const s of segs) {
    if (s.oneway !== 2) add(s.fnode, { seg: s, fwd: true });
    if (s.oneway !== 1) add(s.tnode, { seg: s, fwd: false });
  }
}

// Map px point and direction at `m` ground meters along a segment, in its
// direction of travel
export function pointOnSeg(seg, fwd, m) {
  const d = Math.min(Math.max(fwd ? m : seg.lenM - m, 0), seg.lenM);
  const { pts, cumM } = seg;
  let i = 1;
  while (i < cumM.length - 1 && cumM[i] < d) i++;
  const span = cumM[i] - cumM[i - 1] || 1;
  const f = (d - cumM[i - 1]) / span;
  const x0 = pts[2 * i - 2], y0 = pts[2 * i - 1], x1 = pts[2 * i], y1 = pts[2 * i + 1];
  const sign = fwd ? 1 : -1;
  return { x: x0 + (x1 - x0) * f, y: y0 + (y1 - y0) * f, dx: sign * (x1 - x0), dy: sign * (y1 - y0) };
}

const endNode = (seg, fwd) => (fwd ? seg.tnode : seg.fnode);
const startNode = (seg, fwd) => (fwd ? seg.fnode : seg.tnode);

// --- deterministic randomness ----------------------------------------------------------------
// Every viewer must see the same invented trucks, so routes come from a
// seeded generator (mulberry32) keyed on the date and chunk, never Math.random
export function hashString(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// --- invented walks ------------------------------------------------------------------------
// A crew's day as legs [{seg, fwd, t0, t1, work}] (t in seconds since
// midnight), for several vehicles working one chunk together. Vehicles start
// spread across the chunk (each start as far as possible from the others) and
// are stepped together in time; each claims the blocks it works, so the
// others go elsewhere instead of bunching in the same few streets (Dec. 5:
// four trucks ended up within 5 m of each other among dead ends). At each
// corner a vehicle takes an unclaimed eligible block if one leaves that
// corner; otherwise it drives the shortest way (up to WALK.searchM) to the
// nearest corner that has one. A vehicle stuck at the chunk edge leaves for
// a while and returns elsewhere (see below); once every block is claimed its
// day is done. Working legs go at
// workSpeed, driving legs at driveSpeed (m/s).
const WALK = { searchM: 2500, guard: 40000, relocateS: 600 };

const mid = (s) => [s.pts[s.pts.length >> 2 << 1] ?? s.pts[0], s.pts[(s.pts.length >> 2 << 1) + 1] ?? s.pts[1]];

function spreadStarts(pool, n, random) {
  const starts = [pool[Math.floor(random() * pool.length)]];
  const best = pool.map((s) => { const [x, y] = mid(s), [a, b] = mid(starts[0]); return Math.hypot(x - a, y - b); });
  while (starts.length < n && starts.length < pool.length) {
    let bi = 0;
    for (let i = 1; i < pool.length; i++) if (best[i] > best[bi]) bi = i;
    starts.push(pool[bi]);
    const [a, b] = mid(pool[bi]);
    pool.forEach((s, i) => { const [x, y] = mid(s); best[i] = Math.min(best[i], Math.hypot(x - a, y - b)); });
  }
  return starts;
}

// Shortest drive from node a to the nearest node where want(node) is true,
// as [{seg, fwd}], or null within maxM
function pathToNearest(graph, a, want, maxM) {
  if (want(a)) return [];
  const dist = new Map([[a, 0]]), prev = new Map();
  const open = [[0, a]];
  while (open.length) {
    let bi = 0;
    for (let i = 1; i < open.length; i++) if (open[i][0] < open[bi][0]) bi = i;
    const [d, n] = open.splice(bi, 1)[0];
    if (d > (dist.get(n) ?? Infinity)) continue;
    if (want(n)) {
      const path = [];
      for (let m = n; m !== a;) { const e = prev.get(m); path.push(e); m = startNode(e.seg, e.fwd); }
      return path.reverse();
    }
    for (const e of graph.get(n) || []) {
      const m = endNode(e.seg, e.fwd), nd = d + e.seg.lenM;
      if (nd > maxM || nd >= (dist.get(m) ?? Infinity)) continue;
      dist.set(m, nd); prev.set(m, e); open.push([nd, m]);
    }
  }
  return null;
}

export function planFleet(prep, eligible, random, t0s, t1, { workSpeed, driveSpeed, stops = false, stepM = 15, burstMps = 2 }) {
  const pool = prep.segs.filter((s) => eligible.has(s.id));
  if (!pool.length) return t0s.map(() => []);
  const claimed = new Map(); // seg id -> vehicle index working it
  const free = (e) => eligible.has(e.seg.id) && !claimed.has(e.seg.id);
  const exitsOf = (node, not) => (prep.graph.get(node) || []).filter((e) => e.seg !== not);
  const pick = (list) => list[Math.floor(random() * list.length)];
  const vs = spreadStarts(pool, t0s.length, random).map((seg, i) => {
    claimed.set(seg.id, i);
    return { i, seg, fwd: seg.oneway === 1 ? true : seg.oneway === 2 ? false : random() < 0.5, t: t0s[i], legs: [], route: [] };
  });
  while (vs.length < t0s.length) vs.push({ i: vs.length, seg: null, t: Infinity, legs: [], route: [] });
  for (let guard = 0; guard < WALK.guard; guard++) {
    let v = null;
    for (const c of vs) if (c.seg && c.t < t1 && (!v || c.t < v.t)) v = c;
    if (!v) break;
    const work = claimed.get(v.seg.id) === v.i && !v.drive;
    const dur = v.seg.lenM / (work ? workSpeed : driveSpeed);
    v.legs.push(work && stops ? { seg: v.seg, fwd: v.fwd, t0: v.t, t1: v.t + dur, work, stepM, burstMps } : { seg: v.seg, fwd: v.fwd, t0: v.t, t1: v.t + dur, work });
    v.t += dur;
    if (work) claimed.set(v.seg.id, -1 - v.i); // worked: stays claimed, not worked again by v this pass
    // Still driving a path to fresh blocks?
    if (v.route.length) { const e = v.route.shift(); v.seg = e.seg; v.fwd = e.fwd; v.drive = v.route.length > 0 || !free(e); if (!v.drive) claimed.set(e.seg.id, v.i); continue; }
    v.drive = false;
    const node = endNode(v.seg, v.fwd);
    const fresh = exitsOf(node, v.seg).filter(free);
    let next = fresh.length ? pick(fresh) : null;
    if (!next) {
      const path = pathToNearest(prep.graph, node, (n) => exitsOf(n, null).some(free), WALK.searchM);
      if (path && path.length) {
        const last = exitsOf(endNode(path[path.length - 1].seg, path[path.length - 1].fwd), null).filter(free);
        v.route = [...path.slice(1), ...(last.length ? [pick(last)] : [])];
        next = path[0];
        v.drive = true;
      } else if (path) {
        next = pick(exitsOf(node, null).filter(free));
      }
    }
    if (!next) {
      // Nothing this vehicle can reach is left. The chunk's graph stops at its
      // edge, so a one-way street out of the chunk is a dead end here (chunk
      // 19_22 had two trucks end after one block, Dec. 5). If free blocks
      // remain, the vehicle leaves the map for WALK.relocateS (driving around
      // outside the chunk) and comes back at the free block farthest from the
      // other vehicles. Otherwise its day is done: driving on instead kept
      // finished trucks circling the same streets together (chunk 15_4).
      const left = pool.filter((s) => !claimed.has(s.id));
      if (!left.length) { v.seg = null; continue; }
      const others = vs.filter((c) => c !== v && c.seg).map((c) => mid(c.seg));
      let far = left[0], farD = -1;
      for (const s of left) {
        const [x, y] = mid(s);
        const d = others.length ? Math.min(...others.map(([a, b]) => Math.hypot(x - a, y - b))) : 0;
        if (d > farD) { far = s; farD = d; }
      }
      v.legs.push({ gap: true, t0: v.t, t1: v.t + WALK.relocateS });
      v.t += WALK.relocateS;
      v.seg = far; v.fwd = far.oneway === 1 ? true : far.oneway === 2 ? false : random() < 0.5;
      v.drive = false; v.route = [];
      claimed.set(far.id, v.i);
      continue;
    }
    v.seg = next.seg; v.fwd = next.fwd;
    if (!v.drive && free(next)) claimed.set(next.seg.id, v.i);
    else v.drive = true;
  }
  return vs.map((v) => v.legs);
}

// One vehicle on its own (kept for callers that plan a single walk)
export function planWalk(prep, eligible, random, t0, t1, speeds) {
  return planFleet(prep, eligible, random, [t0], t1, speeds)[0];
}

// Where a walk is at time t: {x, y, dx, dy, work} or null (not started,
// finished or between blocks). Working legs move in short stop-and-go steps
// on trash legs (TRASH.stepM), like a crew working a block; sweepers keep moving.
export function walkAt(legs, t) {
  if (!legs.length || t < legs[0].t0 || t >= legs[legs.length - 1].t1) return null;
  let lo = 0, hi = legs.length - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (legs[mid].t1 <= t) lo = mid + 1; else hi = mid; }
  const leg = legs[lo];
  if (leg.gap) return null;
  let f = (t - leg.t0) / (leg.t1 - leg.t0);
  if (leg.stepM) {
    // Stop and go: each step (about stepM) is parked first, then a short move
    // at burstMps; the parked share grows as the average pace drops
    const steps = Math.max(1, Math.ceil(leg.seg.lenM / leg.stepM));
    const stepT = (leg.t1 - leg.t0) / steps;
    const moveT = Math.min(stepT, leg.seg.lenM / steps / leg.burstMps);
    const k = (t - leg.t0) / stepT, i = Math.floor(k), r = (k - i) * stepT;
    f = Math.min(1, (i + Math.max(0, (r - (stepT - moveT)) / moveT)) / steps);
  }
  return { ...pointOnSeg(leg.seg, leg.fwd, f * leg.seg.lenM), work: leg.work };
}

// Invented trash trucks for one chunk on one day: [{legs}] (empty when the
// chunk has no collection today). The number of trucks is invented, not a
// count of the City's trucks; it is scaled so the city as a whole never shows
// more trucks than the City has:
// - fleet: "The city employs 315 trash compactor trucks, only about 230 or
//   240 of which are operational at any given time" (WHYY, July 7, 2021,
//   https://whyy.org/articles/your-body-starts-to-break-down-understaffed-philly-sanitation-crews-struggle-as-garbage-delays-worsen)
// - street with pickup on an average weekday: 1,027.4 km (Monday 1,144.2,
//   Tuesday 998.1, Wednesday 809.1, Thursday 1,030.2, Friday 1,155.6; second
//   trash days counted on their day), measured in ground meters on the v19
//   build (output/philly/city/v19/20261205, segments with a collection day)
// - 1,027.4 km / 315 trucks = one truck per about 3,262 m of street with pickup.
// All 315 are never out at once (spares, repairs, recycling routes), so this
// is an upper bound on how many trucks a real day would have.
export const TRASH = { mPerTruck: 3262, maxTrucks: 6, driveSpeed: 6, stepM: 15, burstMps: 2 };
export function trashTrucks(prep, ymd, cal) {
  const plan = trashPlan(ymd, cal);
  const eligible = new Set(prep.segs.filter((s) => collectsToday(s.trash, plan)).map((s) => s.id));
  if (!eligible.size) return [];
  const total = prep.segs.reduce((m, s) => m + (eligible.has(s.id) ? s.lenM : 0), 0);
  const n = Math.min(TRASH.maxTrucks, Math.max(1, Math.round(total / TRASH.mPerTruck)));
  const random = rng(hashString(`trash ${ymd} ${prep.key}`));
  const [h0, m0] = cal.trash_hours.start.split(":").map(Number), [h1, m1] = cal.trash_hours.end.split(":").map(Number);
  const start = h0 * 3600 + m0 * 60, end = h1 * 3600 + m1 * 60;
  const t0s = Array.from({ length: n }, () => start + random() * 1800); // crews don't all start on the stroke of 7
  // The working pace follows from the same figures: each truck's share
  // (about mPerTruck of street) takes the shift, which is about 0.1 m/s on
  // average, so a truck mostly sits at the curb and moves up a few houses at
  // a time (walkAt)
  const workSpeed = TRASH.mPerTruck / (end - start - 900);
  return planFleet(prep, eligible, random, t0s, end, { ...TRASH, workSpeed, stops: true })
    .map((legs) => ({ kind: "trash", legs }));
}

// Scheduled sweepers for one chunk on one day: one walk per window over that
// window's blocks, about one sweeper per SWEEP.mPerSweeper of block.
export const SWEEP = { mPerSweeper: 8000, maxSweepers: 3, workSpeed: 2.2, driveSpeed: 6 };
export function sweepers(prep, ymd, cal) {
  const day = sweepDay(ymd, cal);
  if (day === null) return [];
  const byWindow = new Map();
  for (const s of prep.segs) {
    if (!s.sweep || (s.sweep[0] !== day && s.sweep[1] !== day)) continue;
    if (!byWindow.has(s.sweep[2])) byWindow.set(s.sweep[2], new Set());
    byWindow.get(s.sweep[2]).add(s.id);
  }
  const out = [];
  for (const [hour, eligible] of [...byWindow].sort((a, b) => a[0] - b[0])) {
    const total = prep.segs.reduce((m, s) => m + (eligible.has(s.id) ? s.lenM : 0), 0);
    const n = Math.min(SWEEP.maxSweepers, Math.max(1, Math.round(total / SWEEP.mPerSweeper)));
    const random = rng(hashString(`sweep ${ymd} ${prep.key} ${hour}`));
    // A broom passes each block once, sometime in the two-hour window: each
    // starts at a random time that leaves it room to finish its share
    const shareS = total / n / SWEEP.workSpeed;
    const t0s = Array.from({ length: n }, () => hour * 3600 + random() * Math.max(0, 7200 - shareS * 1.2));
    for (const legs of planFleet(prep, eligible, random, t0s, hour * 3600 + 7200, SWEEP)) out.push({ kind: "broom", hour, legs });
  }
  return out;
}

// --- plow replay ---------------------------------------------------------------------------
export const PLOW = { speed: 6, holdS: 20 * 60, maxPathM: 2000, pathSpeed: 8 };

// Shortest drive (ground meters) from node a to node b over `graph`, as
// [{seg, fwd}], or null if it's longer than maxM or not in the loaded streets
export function shortestPath(graph, a, b, maxM) {
  if (a === b) return [];
  const dist = new Map([[a, 0]]), prev = new Map();
  const open = [[0, a]];
  while (open.length) {
    let bi = 0;
    for (let i = 1; i < open.length; i++) if (open[i][0] < open[bi][0]) bi = i;
    const [d, n] = open.splice(bi, 1)[0];
    if (d > (dist.get(n) ?? Infinity)) continue;
    if (n === b) break;
    for (const e of graph.get(n) || []) {
      const m = endNode(e.seg, e.fwd), nd = d + e.seg.lenM;
      if (nd > maxM || nd >= (dist.get(m) ?? Infinity)) continue;
      dist.set(m, nd); prev.set(m, e); open.push([nd, m]);
    }
  }
  if (!prev.has(b)) return null;
  const path = [];
  for (let n = b; n !== a;) { const e = prev.get(n); path.push(e); n = startNode(e.seg, e.fwd); }
  return path.reverse();
}

// Each truck's replay as legs (unix s): the City's visits [[equipment, route,
// seg_id, t], ...] grouped by equipment number (by route when it has none),
// in time order. A visit's time is taken as when the truck finished the
// segment; it drives the segment just before that at PLOW.speed. Between
// visits on touching segments it waits at the corner; between others it
// drives the shortest loaded path if one exists within PLOW.maxPathM, and
// is otherwise not drawn. After its last visit it waits PLOW.holdS, then
// goes. Visits on segments not loaded (`segOf` returns null) are gaps.
export function plowTracks(visits, segOf, graph) {
  const groups = new Map();
  for (const [equip, route, segId, t] of visits) {
    const key = equip || `route ${route}`;
    if (!groups.has(key)) groups.set(key, { equip, route, list: [] });
    groups.get(key).list.push({ seg: segOf(segId), t, route });
  }
  const tracks = [];
  for (const [key, g] of groups) {
    const list = g.list.filter((v) => v.seg).sort((a, b) => a.t - b.t || a.seg.id - b.seg.id);
    if (!list.length) continue;
    // Direction: toward the next segment (or away from the previous one)
    for (let i = 0; i < list.length; i++) {
      const s = list[i].seg, n = list[i + 1]?.seg, p = list[i - 1]?.seg;
      const touches = (node, o) => o && (o.fnode === node || o.tnode === node);
      let fwd = s.oneway !== 2;
      if (s.oneway === 0) {
        if (touches(s.tnode, n)) fwd = true; else if (touches(s.fnode, n)) fwd = false;
        else if (touches(s.fnode, p)) fwd = true; else if (touches(s.tnode, p)) fwd = false;
      }
      list[i].fwd = fwd;
    }
    const legs = [];
    let end = -Infinity;
    for (let i = 0; i < list.length; i++) {
      const v = list[i];
      const a = Math.max(end, v.t - v.seg.lenM / PLOW.speed), b = Math.max(a + 1, v.t);
      if (legs.length) {
        const last = legs[legs.length - 1];
        const from = endNode(last.seg, last.fwd), to = startNode(v.seg, v.fwd);
        const path = a - end <= PLOW.holdS ? shortestPath(graph, from, to, PLOW.maxPathM) : null;
        if (path && path.length) {
          const pathM = path.reduce((m, e) => m + e.seg.lenM, 0);
          const t0 = Math.max(end, a - pathM / PLOW.pathSpeed);
          if (t0 > end) legs.push({ hold: true, seg: last.seg, fwd: last.fwd, t0: end, t1: t0 });
          let t = t0;
          for (const e of path) {
            const d = ((a - t0) * e.seg.lenM) / pathM;
            legs.push({ seg: e.seg, fwd: e.fwd, t0: t, t1: t + d, drive: true });
            t += d;
          }
        } else if (path && a > end) {
          legs.push({ hold: true, seg: last.seg, fwd: last.fwd, t0: end, t1: a }); // same corner: wait there
        } else if (a > end) {
          legs.push({ gap: true, t0: end, t1: a });
        }
      }
      legs.push({ seg: v.seg, fwd: v.fwd, t0: a, t1: b, visit: v.t, route: v.route });
      end = b;
    }
    const last = legs[legs.length - 1];
    legs.push({ hold: true, seg: last.seg, fwd: last.fwd, t0: end, t1: end + PLOW.holdS, visit: last.visit, route: last.route });
    tracks.push({ key, equip: g.equip, route: g.route, legs });
  }
  return tracks;
}

// Where a plow is at unix time t: {x, y, dx, dy, route, visit} or null
export function plowAt(track, t) {
  const legs = track.legs;
  if (!legs.length || t < legs[0].t0 || t >= legs[legs.length - 1].t1) return null;
  let lo = 0, hi = legs.length - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (legs[mid].t1 <= t) lo = mid + 1; else hi = mid; }
  const leg = legs[lo];
  if (leg.gap) return null;
  const f = leg.hold ? 1 : (t - leg.t0) / Math.max(leg.t1 - leg.t0, 1e-6);
  // For the tooltip: on a logged segment (or waiting at the end of the last
  // one), that segment's logged time; on the way between two, the previous
  // one's, never reaching back past a gap in the log
  let visit = null, route = track.route;
  const logged = !!leg.visit;
  if (logged) { visit = leg.visit; route = leg.route ?? route; }
  else {
    for (let i = lo - 1; i >= 0 && !legs[i].gap; i--) {
      if (legs[i].visit) { visit = legs[i].visit; route = legs[i].route ?? route; break; }
    }
  }
  return { ...pointOnSeg(leg.seg, leg.fwd, f * leg.seg.lenM), route, visit, logged };
}

// "2:14 p.m." (AP style)
export function apTime(unixS) {
  return new Date(unixS * 1000).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "America/New_York" })
    .replace(":00 ", " ").replace("AM", "a.m.").replace("PM", "p.m.");
}

const WINDOW_TEXT = { 9: "9-11 a.m.", 11: "11 a.m.-1 p.m.", 13: "1-3 p.m." };
const DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

// Tooltip text for a City vehicle (AP style)
export function describeCity(v) {
  if (v.kind === "trash") return "Trash collection, scheduled for this area today. The route is invented; not a live position.";
  if (v.kind === "broom") {
    // "a.m." and "p.m." end the sentence without a second period (AP)
    const when = `${DAY_NAMES[v.day]} ${WINDOW_TEXT[v.hour] || ""}`.trim();
    return `Street cleaning, scheduled ${when}${/\.$/.test(when) ? "" : "."} Not a live position.`;
  }
  const who = [v.route ? `route ${v.route}` : null, v.equip ? `truck ${v.equip}` : null].filter(Boolean).join(", ");
  const at = v.visit ? apTime(v.visit) : "";
  const end = at && !/\.$/.test(at) ? "." : "";
  const when = !at ? "" : v.logged ? ` City GPS logged this block at ${at}${end}`
    : ` Driving between logged blocks; the last was logged at ${at}${end}`;
  return `Plow replay${who ? `: ${who}` : ""}.${when}`;
}
