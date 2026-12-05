"""City service vehicles: the static build (scripts/57_build_city_service.py)
and the viewer's pure logic (viewer/city_core.js, run in Chromium like
tests/test_transit_viewer.py).

Fixtures (tests/fixtures/city/): treated_status_layer9.json is the City's real
Treated Street Status layer as saved Dec. 5, 2026 (event 2027 A, Nov. 18,
2026); plows_replay.json is those visits in live/plows.json form, with
storm.active set to true synthetically (labeled in the file)."""

import importlib.util
import json

import pytest

from pixelphilly.projection import REPO_ROOT

FIX = REPO_ROOT / "tests" / "fixtures" / "city"
CALENDAR = json.loads((REPO_ROOT / "config" / "city_service" / "calendar.json").read_text())
BUILD = REPO_ROOT / "output" / "philly" / "city" / "v19" / "20261205"


def load_build_script():
    spec = importlib.util.spec_from_file_location("city_build", REPO_ROOT / "scripts" / "57_build_city_service.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- the build ----------------------------------------------------------------------------
def test_window_start_handles_the_citys_typo():
    b = load_build_script()
    assert b.window_start("9AM - 11AM") == 9
    assert b.window_start("11AM - 1PM") == 11
    assert b.window_start("1PM - 3PM") == 13
    assert b.window_start("1PM - 3PMl") == 13  # 10 records in the City's layer
    assert b.window_start("") is None


def test_sweep_lookup_uses_side_days_then_day():
    b = load_build_script()
    layer = {"features": [
        {"properties": {"SEG_ID": 1, "Time": "9AM - 11AM", "EVEN_SIDE_DAY": "TUE", "ODD_SIDE_DAY": "WED", "Day": "TUE - WED"}},
        {"properties": {"SEG_ID": 2, "Time": "1PM - 3PM", "EVEN_SIDE_DAY": None, "ODD_SIDE_DAY": None, "Day": "MON - THU"}},
        {"properties": {"SEG_ID": 3, "Time": "11AM - 1PM", "EVEN_SIDE_DAY": None, "ODD_SIDE_DAY": None, "Day": None}},
        {"properties": {"SEG_ID": 1, "Time": "1PM - 3PM", "EVEN_SIDE_DAY": "MON", "ODD_SIDE_DAY": "MON", "Day": "MON"}},
    ]}
    out = b.sweep_lookup(layer)
    assert out == {1: [1, 2, 9], 2: [0, 3, 13]}  # no day: dropped; duplicate: first kept


def square(x0, y0, x1, y1):
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def test_segments_get_their_polygons_days_and_highways_none():
    b = load_build_script()
    once = {"features": [{"properties": {"COLLDAY": "TUE", "SECONDARY_RUBBISH_DAY": None}, "geometry": square(0, 0, 1, 1)}]}
    twice = {"features": [{"properties": {"COLLDAY": "WED", "SECONDARY_RUBBISH_DAY": "SAT"}, "geometry": square(1, 0, 2, 1)}]}
    polys, tree, days = b.collection_index(once, twice)
    fit = {"lon0": 0, "lat0": 0, "su": 1, "sv": 1, "cx": [0, 1000, 0, 0, 0, 0, 0, 0, 0, 0],
           "cy": [0, 0, -1000, 0, 0, 0, 0, 0, 0, 0]}

    def seg(i, cls, x0, x1, y=0.5):
        return {"properties": {"seg_id": i, "class": cls, "fnode_": i * 10, "tnode_": i * 10 + 1, "oneway": "FT"},
                "geometry": {"type": "LineString", "coordinates": [[x0, y], [x1, y]]}}

    streets = {"features": [seg(1, 5, 0.2, 0.4), seg(2, 4, 1.2, 1.4), seg(3, 1, 0.2, 0.4), seg(4, 12, 0.2, 0.4),
                            seg(5, 5, 3.0, 3.2)]}
    rows, counts = b.build_segments(streets, fit, polys, tree, days, {2: [2, 2, 11]})
    by = {r["row"][0]: r["row"] for r in rows}
    assert by[1][6] == [1, None]          # Tuesday area
    assert by[2][6] == [2, 5]             # Wednesday and Saturday
    assert by[2][7] == [2, 2, 11]         # swept Wednesday 11 a.m.-1 p.m.
    assert by[3][6] is None               # expressway: no curbside pickup
    assert 4 not in by                    # a trail isn't driven
    assert by[5][6] is None               # outside every polygon
    assert by[1][4] == 1                  # one way, from fnode to tnode
    assert counts["skipped (not driven)"] == 1


@pytest.mark.skipif(not BUILD.exists(), reason="city build not present (scripts/57_build_city_service.py)")
def test_built_files_cover_the_plow_log():
    idx = json.loads((BUILD / "seg_chunks.json").read_text())
    meta = json.loads((BUILD / "meta.json").read_text())
    assert sorted(idx) == meta["chunks"]
    where = {s: k for k, ids in idx.items() for s in ids}
    visits = json.loads((FIX / "plows_replay.json").read_text())["visits"]
    missing = [v[2] for v in visits if v[2] not in where]
    assert not missing, f"plow log segments not in the street build: {missing}"
    # A chunk file holds exactly the segments the index says
    key = where[visits[0][2]]
    chunk = json.loads((BUILD / "streets" / f"{key}.json").read_text())
    assert [s[0] for s in chunk["segs"]] == idx[key]


# --- the viewer's logic --------------------------------------------------------------------
@pytest.fixture(scope="module")
def js():
    from playwright.sync_api import sync_playwright

    src = (REPO_ROOT / "viewer" / "city_core.js").read_text()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html></html>")
        page.add_script_tag(content=src + "\nwindow.C = { trashPlan, collectsToday, sweepDay, prepareChunk, planWalk, walkAt,"
                                          " trashTrucks, sweepers, plowTracks, plowAt, shortestPath, describeCity, nyDay,"
                                          " dowOf, rng, hashString, apTime }; window.__ready = true;", type="module")
        page.wait_for_function("window.__ready === true")

        def run(expr, arg=None):
            return page.evaluate(f"(arg) => {{ const C = window.C; {expr} }}", arg)

        yield run
        browser.close()


def plan(js, ymd, cal=CALENDAR):
    return js("return C.trashPlan(arg.ymd, arg.cal);", {"ymd": ymd, "cal": cal})


def test_trash_plan_normal_week(js):
    # Tuesday Dec. 8, 2026: Tuesday areas, and twice-a-week areas whose second day is Tuesday
    assert plan(js, "2026-12-08") == {"primary": [1], "secondary": [1], "off": None}
    # Saturday Dec. 12: only second pickups (Wednesday-Saturday areas)
    assert plan(js, "2026-12-12") == {"primary": [], "secondary": [5], "off": None}
    assert plan(js, "2026-12-13")["primary"] == []  # Sunday


def test_trash_plan_monday_holiday_shifts_the_week(js):
    # Labor Day, Monday Sept. 7, 2026
    assert plan(js, "2026-09-07")["primary"] == []
    assert plan(js, "2026-09-08") == {"primary": [0], "secondary": [], "off": None}   # Tuesday picks up Monday's
    assert plan(js, "2026-09-12")["primary"] == [4]                                   # Saturday picks up Friday's


def test_trash_plan_friday_holiday_goes_to_saturday(js):
    # Christmas, Friday Dec. 25, 2026: Monday-Thursday as usual, Friday's on Saturday
    assert plan(js, "2026-12-21")["primary"] == [0]
    assert plan(js, "2026-12-24")["primary"] == [3]
    assert plan(js, "2026-12-25")["primary"] == []
    assert plan(js, "2026-12-26")["primary"] == [4]
    assert plan(js, "2026-12-22")["secondary"] == []  # one pickup in a holiday week


def test_trash_plan_thanksgiving_override(js):
    assert plan(js, "2026-11-26")["primary"] == []
    assert plan(js, "2026-11-27")["primary"] == []
    assert plan(js, "2026-11-28")["primary"] == [3]   # Thursday's on Saturday
    assert plan(js, "2026-11-29")["primary"] == [4]   # Friday's on Sunday
    assert plan(js, "2026-11-24") == {"primary": [1], "secondary": [], "off": None}


def test_trash_plan_unknown_double_holiday_and_uncovered_year(js):
    cal = {**CALENDAR, "covers_through": "2027-12-31",
           "holidays": {**CALENDAR["holidays"], "2027-03-01": "test", "2027-03-03": "test"}}
    assert plan(js, "2027-03-02", cal) == {"primary": [], "secondary": [], "off": "two holidays"}
    assert plan(js, "2027-01-05")["off"] == "calendar"  # 2027 holidays not published yet


def test_collects_today(js):
    p = {"primary": [1], "secondary": [1], "off": None}
    assert js("return [C.collectsToday([1, null], arg), C.collectsToday([4, 1], arg), C.collectsToday([2, 5], arg),"
              " C.collectsToday(null, arg)];", p) == [True, True, False, False]


def test_sweep_days(js):
    assert js("return [C.sweepDay('2026-04-14', arg), C.sweepDay('2026-04-17', arg), C.sweepDay('2026-11-03', arg),"
              " C.sweepDay('2026-10-12', arg)];", CALENDAR) == [1, None, None, None]


# A tiny street grid in map px with an identity ground matrix (1 px = 1 m):
# a 4 x 4 block of 100 m segments, all collected on Tuesday and swept Tuesday 9-11
def grid_chunk(trash=(1, None), sweep=(1, 1, 9)):
    segs, sid = [], 1
    node = lambda i, j: 100 + i * 10 + j  # noqa: E731
    for i in range(4):
        for j in range(4):
            if j < 3:
                segs.append([sid, [i * 100, j * 100, i * 100, (j + 1) * 100], node(i, j), node(i, j + 1), 0, 5,
                             list(trash), list(sweep)]); sid += 1
            if i < 3:
                segs.append([sid, [i * 100, j * 100, (i + 1) * 100, j * 100], node(i, j), node(i + 1, j), 0, 5,
                             list(trash), list(sweep)]); sid += 1
    return {"chunk": [0, 0], "segs": segs}


def test_trash_trucks_are_deterministic_and_only_on_collection_day(js):
    expr = ("const prep = C.prepareChunk(arg.chunk); const t = C.trashTrucks(prep, arg.ymd, arg.cal);"
            "return t.map((v) => [v.kind, v.legs.length, v.legs.slice(0, 5).map((l) => l.seg ? l.seg.id : 0),"
            " C.walkAt(v.legs, 10 * 3600)]);")
    a = js(expr, {"chunk": grid_chunk(), "ymd": "2026-12-08", "cal": CALENDAR})
    b = js(expr, {"chunk": grid_chunk(), "ymd": "2026-12-08", "cal": CALENDAR})
    assert a == b and len(a) >= 1 and a[0][0] == "trash"
    assert all(v[3] is not None for v in a)  # working at 10 a.m.
    assert js(expr, {"chunk": grid_chunk(), "ymd": "2026-12-09", "cal": CALENDAR}) == []  # Wednesday: not this area's day
    before = js("const prep = C.prepareChunk(arg.chunk); const t = C.trashTrucks(prep, arg.ymd, arg.cal);"
                "return t.map((v) => C.walkAt(v.legs, 6 * 3600));", {"chunk": grid_chunk(), "ymd": "2026-12-08", "cal": CALENDAR})
    assert all(p is None for p in before)  # nobody out at 6 a.m.


def test_walks_stay_on_eligible_streets_while_working(js):
    out = js("const prep = C.prepareChunk(arg.chunk); const t = C.trashTrucks(prep, arg.ymd, arg.cal);"
             "return t.flatMap((v) => v.legs.filter((l) => l.work).map((l) => l.seg.trash[0]));",
             {"chunk": grid_chunk(), "ymd": "2026-12-08", "cal": CALENDAR})
    assert out and set(out) == {1}


def test_sweepers_only_inside_their_window_and_season(js):
    expr = ("const prep = C.prepareChunk(arg.chunk); const s = C.sweepers(prep, arg.ymd, arg.cal);"
            "return [s.length, ...arg.times.map((t) => s.some((v) => C.walkAt(v.legs, t)))];")
    inside = [9 * 3600 + m * 60 for m in range(0, 120, 2)]
    a = js(expr, {"chunk": grid_chunk(), "ymd": "2026-04-14", "cal": CALENDAR, "times": [8.9 * 3600, 11.1 * 3600, 13.5 * 3600] + inside})
    assert a[0] >= 1 and a[1:4] == [False, False, False]  # never outside 9-11 a.m.
    assert any(a[4:])  # sometime inside it
    assert js(expr, {"chunk": grid_chunk(), "ymd": "2026-12-08", "cal": CALENDAR, "times": [9.6 * 3600]})[0] == 0


# Plows: a line of segments 1-2-3 (node 1..4, 100 m each), and a far one (nodes 50-51)
PLOW_CHUNK = {"chunk": [0, 0], "segs": [
    [1, [0, 0, 100, 0], 1, 2, 0, 5, None, None],
    [2, [100, 0, 200, 0], 2, 3, 0, 5, None, None],
    [3, [200, 0, 300, 0], 3, 4, 0, 5, None, None],
    [9, [5000, 0, 5100, 0], 50, 51, 0, 5, None, None],
]}
PLOW_JS = ("const prep = C.prepareChunk(arg.chunk); const segOf = (id) => prep.byId.get(id) || null;"
           "const tracks = C.plowTracks(arg.visits, segOf, prep.graph);")


def test_plow_replay_drives_logged_segments_in_order(js):
    visits = [["T1", "1plow01", 1, 1000], ["T1", "1plow01", 2, 1100], ["T1", "1plow01", 3, 1130]]
    out = js(PLOW_JS + "return arg.times.map((t) => { const p = C.plowAt(tracks[0], t); return p && [Math.round(p.x), p.visit]; });",
             {"chunk": PLOW_CHUNK, "visits": visits, "times": [900, 990, 1050, 1120, 1130 + 600, 1130 + 1300]})
    assert out[0] is None                       # before its first segment
    assert 0 < out[1][0] <= 100                 # on segment 1 just before its logged time
    assert out[2] == [100, 1000]                # waiting at the corner of 1 and 2
    assert 200 <= out[3][0] <= 300             # on segment 3
    assert out[4] == [300, 1130]                # holding after its last visit
    assert out[5] is None                       # gone 20 minutes later


def test_plow_replay_gap_when_no_path(js):
    visits = [["T1", "r", 1, 1000], ["T1", "r", 9, 1300]]
    out = js(PLOW_JS + "return [C.plowAt(tracks[0], 1100), C.plowAt(tracks[0], 1290) && 1];",
             {"chunk": PLOW_CHUNK, "visits": visits})
    assert out == [None, 1]


def test_plow_replay_paths_between_non_adjacent_segments(js):
    visits = [["T1", "r", 1, 1000], ["T1", "r", 3, 1100]]  # skips segment 2
    out = js(PLOW_JS + "const p = C.plowAt(tracks[0], 1060); return [Math.round(p.x), tracks[0].legs.some((l) => l.drive)];",
             {"chunk": PLOW_CHUNK, "visits": visits})
    assert 100 <= out[0] <= 200 and out[1]


def test_plow_groups_by_equipment_and_skips_unloaded(js):
    visits = [["T1", "a", 1, 1000], ["T2", "b", 3, 1000], [None, "c", 2, 1000], ["T3", "d", 777, 1000]]
    keys = js(PLOW_JS + "return tracks.map((t) => t.key).sort();", {"chunk": PLOW_CHUNK, "visits": visits})
    assert keys == ["T1", "T2", "route c"]


def test_descriptions_are_labeled(js):
    out = js("return [C.describeCity({kind: 'trash'}), C.describeCity({kind: 'broom', day: 1, hour: 9}),"
             " C.describeCity({kind: 'plow', route: '3plow14', equip: '185111', visit: 1795030085, logged: true}),"
             " C.describeCity({kind: 'plow', route: '3plow14', equip: '185111', visit: 1795030085, logged: false})];")
    assert "invented" in out[0] and "not a live position" in out[0]
    assert out[1] == "Street cleaning, scheduled Tuesday 9-11 a.m. Not a live position."
    assert out[2] == "Plow replay: route 3plow14, truck 185111. City GPS logged this block at 2:28 p.m."  # 19:28 UTC, Nov. 18
    assert out[3] == "Plow replay: route 3plow14, truck 185111. Driving between logged blocks; the last was logged at 2:28 p.m."


def test_plow_tooltip_never_reaches_back_past_a_gap(js):
    # Segment 1 at t=1000, nothing for an hour, then segment 9 (far away) at 4600
    visits = [["T1", "r", 1, 1000], ["T1", "r", 9, 4600]]
    out = js(PLOW_JS + "const p = C.plowAt(tracks[0], 4590); return [p.visit, p.logged];", {"chunk": PLOW_CHUNK, "visits": visits})
    assert out == [4600, True]


@pytest.mark.skipif(not (BUILD / "streets" / "19_22.json").exists(), reason="city build not present")
@pytest.mark.parametrize("key", ["19_22", "15_4"])
def test_trash_trucks_spread_out_and_work_all_day(js, key):
    # Reported Dec. 5: in chunk 19_22 (dead ends and one-way streets) four
    # trucks sat within 26 map px (about 5 m) of each other at 10 a.m. on a
    # Tuesday; in 15_4, three trucks finished every block by about 8 a.m. and
    # then circled the same streets together. Trucks now claim the blocks they
    # work, start spread out, work at the pace the fleet implies (TRASH) and
    # leave when nothing they can reach is left. Also in 19_22, two trucks
    # stopped after one block at one-way streets leaving the chunk; a stuck
    # truck now leaves the map briefly and comes back at a free block.
    sprites = json.loads((REPO_ROOT / "output" / "philly" / "city" / "v19" / "sprites.json").read_text())
    chunk = json.loads((BUILD / "streets" / f"{key}.json").read_text())
    out = js("""const inv = (([[a, b], [c, d]]) => { const k = a * d - b * c; return [[d / k, -b / k], [-c / k, a / k]]; })(arg.g);
              const prep = C.prepareChunk(arg.chunk, inv);
              const tr = C.trashTrucks(prep, '2026-12-08', arg.cal);
              const times = arg.times.map((t) => {
                const pos = tr.map((v) => C.walkAt(v.legs, t)).filter(Boolean);
                let m = Infinity;
                for (let i = 0; i < pos.length; i++) for (let j = i + 1; j < pos.length; j++)
                  m = Math.min(m, Math.hypot(pos[i].x - pos[j].x, pos[i].y - pos[j].y));
                return [pos.length, m === Infinity ? null : m];
              });
              const working = tr.map((v) => { const w = v.legs.filter((l) => l.work); return w.length ? w[w.length - 1].t1 : 0; });
              return { times, n: tr.length, lastWork: Math.max(...working),
                       blocks: tr.map((v) => v.legs.filter((l) => l.work).length) };""",
             {"chunk": chunk, "g": sprites["ground_to_px"], "cal": CALENDAR, "times": [8 * 3600, 10 * 3600, 12 * 3600]})
    for n, closest in out["times"]:
        assert n <= 1 or closest > 150, out  # 150 map px is 30 m at v19
    assert out["lastWork"] > 12 * 3600, out  # still collecting after noon
    assert min(out["blocks"]) > 5, out  # no truck's day ends after a block or two
