"""Live plow feed: the Worker (worker/septa-live.js stormActive, plowsRecord,
plowsNeedsWrite, arcgisQueryAll, pollPlows) and its local stand-in
(scripts/38_live_feed.py) must agree on when a snow event is on, what
live/plows.json holds, how ArcGIS pages are followed and when the file is
rewritten.

Fixtures are in tests/fixtures/plows/ (its README says which are real and
which synthetic). The paging tests build a synthetic 4,500-record layer from
the real records' attributes."""

import importlib.util
import json

import pytest

from pixelphilly.projection import REPO_ROOT

FIX = REPO_ROOT / "tests" / "fixtures" / "plows"
STORM_OFF = json.loads((FIX / "getstorm_inactive.json").read_text())  # real, Dec. 5, 2026
STORM_ON = json.loads((FIX / "getstorm_active_SYNTHETIC.json").read_text())  # synthetic
LAYER9 = json.loads((FIX / "layer9_attributes.json").read_text())  # real, Nov. 18, 2026, event
NOW = 1_796_478_285  # 2026-12-05 13:44:45 UTC, when the fixtures were fetched

_spec = importlib.util.spec_from_file_location("live_feed", REPO_ROOT / "scripts" / "38_live_feed.py")
live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(live)

# Deployment values and whether the StreetSmartPHL app's hasActiveSnowEvent()
# would call them active: exact matches only
STORM_CASES = [
    ({"Deployment": "Full Deployment"}, True),
    ({"Deployment": "Conditional Deployment"}, True),
    ({"Deployment": "Highways Only"}, True),
    ({"Deployment": ""}, False),
    ({"Deployment": None}, False),
    ({}, False),
    ({"Deployment": "full deployment"}, False),
    ({"Deployment": "Full Deployment "}, False),
    ({"Deployment": "Ended"}, False),
    (None, False),
    ([], False),
    ("Full Deployment", False),
    (STORM_OFF, False),
    (STORM_ON, True),
]

# Fake ArcGIS server, in JavaScript and Python: slices FEATURES by the
# requested resultOffset and resultRecordCount and sets exceededTransferLimit
# while records remain, as ArcGIS does
JS_FAKE = """
const fakeServer = (features, log) => async (url) => {
  const q = new URL(url).searchParams;
  log.push(Object.fromEntries(q));
  const off = Number(q.get("resultOffset")), n = Number(q.get("resultRecordCount"));
  return { features: features.slice(off, off + n), exceededTransferLimit: off + n < features.length };
};
"""


def fake_server(features, log):
    def get(url, params):
        log.append({k: str(v) for k, v in params.items()})
        off, n = int(params["resultOffset"]), int(params["resultRecordCount"])
        return {"features": features[off:off + n], "exceededTransferLimit": off + n < len(features)}
    return get


def big_layer(n=4500):
    """SYNTHETIC: n records cycling through the real records' attributes."""
    real = LAYER9["features"]
    return [{"attributes": {**real[i % len(real)]["attributes"], "OBJECTID": i + 1}} for i in range(n)]


@pytest.fixture(scope="module")
def js():
    from playwright.sync_api import sync_playwright

    worker = (REPO_ROOT / "worker" / "septa-live.js").read_text()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html></html>")
        page.add_script_tag(content=worker + JS_FAKE + "\nwindow.W = { stormActive, plowsRecord, plowsNeedsWrite, arcgisQueryAll,"
                            " plowQuery, pollPlows, fakeServer, PLOW_LAYER }; window.__ready = true;", type="module")
        page.wait_for_function("window.__ready === true")

        def run(expr, arg=None):
            return page.evaluate(f"async (arg) => {{ const W = window.W; {expr} }}", arg)

        yield run
        browser.close()


def test_storm_active_matches_app(js):
    py = [live.storm_active(s) for s in [c[0] for c in STORM_CASES]]
    assert py == [c[1] for c in STORM_CASES]
    assert js("return arg.map((s) => W.stormActive(s));", [c[0] for c in STORM_CASES]) == py


@pytest.mark.parametrize("storm", [STORM_OFF, STORM_ON], ids=["real-inactive", "synthetic-active"])
def test_plows_record_matches(js, storm):
    py = live.plows_record(storm, LAYER9["features"], NOW)
    assert js("return W.plowsRecord(arg.storm, arg.features, arg.now);",
              {"storm": storm, "features": LAYER9["features"], "now": NOW}) == py
    assert json.dumps(py, separators=(",", ":")) == js(
        "return JSON.stringify(W.plowsRecord(arg.storm, arg.features, arg.now));",
        {"storm": storm, "features": LAYER9["features"], "now": NOW})


def test_plows_record_contents():
    rec = live.plows_record(STORM_ON, LAYER9["features"], NOW)
    assert rec["storm"] == {"active": True, "deployment": "Full Deployment", "year": "2027", "letters": "A",
                            "begun": "2026-11-18T12:00:30"}
    # 111 real records; 24 have no time_visited_unix, so every visit time comes from time_visited_UTC
    assert len(rec["visits"]) == 111
    fs = [f["attributes"] for f in LAYER9["features"]]
    assert sum(a["time_visited_unix"] is None for a in fs) == 24
    assert sorted(v[3] for v in rec["visits"]) == sorted(a["time_visited_UTC"] // 1000 for a in fs)
    assert "A " in {a["StormLetters"] for a in fs} and {v[1] for v in rec["visits"]} >= {"6grid01", "6GRID01"}
    assert {v[0] for v in rec["visits"]} == {"197076", "185111"}
    assert all(isinstance(v[2], int) and isinstance(v[3], int) for v in rec["visits"])
    keys = [(v[3], v[2], v[0] or "", v[1]) for v in rec["visits"]]
    assert keys == sorted(keys)
    assert rec["visits"][0][3] == 1795021784 and rec["visits"][-1][3] == 1795031999
    # Input order doesn't change the output
    assert live.plows_record(STORM_ON, LAYER9["features"][::-1], NOW) == rec
    off = live.plows_record(STORM_OFF, [], NOW)
    assert off == {"fetched": NOW, "storm": {"active": False, "deployment": "", "year": "", "letters": "", "begun": None},
                   "visits": []}


def test_odd_records_match(js):
    # SYNTHETIC edge cases: missing equipment, string numbers, fractional and boolean values, no attributes,
    # time_visited_UTC preferred over time_visited_unix (which can be missing or a second off)
    feats = [{"attributes": {"seg_id": "100", "time_visited_unix": 5, "Route": " 1plow01 ", "EquipmentNumber": None}},
             {"attributes": {"seg_id": 100, "time_visited_unix": 5, "Route": None, "EquipmentNumber": ""}},
             {"attributes": {"seg_id": 7.5, "time_visited_unix": 5}}, {"attributes": {"seg_id": True, "time_visited_unix": 5}},
             {"attributes": {"seg_id": 9, "time_visited_unix": 4.0, "EquipmentNumber": 12}},
             {"attributes": {"seg_id": 3, "time_visited_UTC": 7999, "time_visited_unix": None, "Route": "6GRID01"}},
             {"attributes": {"seg_id": 2, "time_visited_UTC": 8000, "time_visited_unix": 9, "time_visted_EST": 1}},
             {"attributes": {"seg_id": 1, "time_visited_UTC": None, "time_visited_unix": None}}, {}, None]
    py = live.plows_record(STORM_ON, feats, NOW)
    assert py["visits"] == [["12", "", 9, 4], [None, "", 100, 5], [None, "1plow01", 100, 5], [None, "6GRID01", 3, 7],
                            [None, "", 2, 8]]
    assert js("return W.plowsRecord(arg.storm, arg.feats, arg.now);", {"storm": STORM_ON, "feats": feats, "now": NOW}) == py


NEEDS_WRITE = [  # (previous file, storm response for the new record, rewrite?)
    (None, STORM_OFF, True),  # no file yet
    ({"garbage": 1}, STORM_OFF, True),  # unreadable old file
    ("OFF", STORM_OFF, False),  # still no event: nothing to write
    ("OFF", STORM_ON, True),  # event starts
    ("ON", STORM_ON, True),  # event continues: visits change every run
    ("ON", STORM_OFF, True),  # event ends: write the empty file once
    ("OFF", {**STORM_OFF, "StormYear": "2027", "StormLetters": "B"}, True),  # status changed while inactive
]


def _prev(p):
    if p == "OFF":
        return live.plows_record(STORM_OFF, [], NOW - 3600)
    if p == "ON":
        return live.plows_record(STORM_ON, LAYER9["features"], NOW - 300)
    return p


def test_needs_write_rule(js):
    cases = [{"prev": _prev(p), "next": live.plows_record(s, [], NOW)} for p, s, _ in NEEDS_WRITE]
    py = [live.plows_needs_write(c["prev"], c["next"]) for c in cases]
    assert py == [w for _, _, w in NEEDS_WRITE]
    assert js("return arg.map((c) => W.plowsNeedsWrite(c.prev, c.next));", cases) == py


def test_paging_matches(js):
    feats = big_layer()
    log = []
    py = live.arcgis_query_all(live.PLOW_LAYER, live.plow_query(NOW), fake_server(feats, log))
    got = js("const log = []; const f = await W.arcgisQueryAll(W.PLOW_LAYER, W.plowQuery(arg.now), W.fakeServer(arg.feats, log));"
             " return {f, log};", {"feats": feats, "now": NOW})
    assert py == feats and got["f"] == feats
    assert [q["resultOffset"] for q in log] == ["0", "2000", "4000"]
    assert got["log"] == log
    # NOW - 3 h is 2026-12-05 10:44:45 UTC
    assert log[0] == {"where": f"time_visited_UTC >= TIMESTAMP '2026-12-05 10:44:45' OR time_visited_unix >= {NOW - 10800}",
                      "outFields": "seg_id,time_visited_UTC,time_visited_unix,Route,EquipmentNumber",
                      "returnGeometry": "false", "orderByFields": "OBJECTID", "resultOffset": "0",
                      "resultRecordCount": "2000", "f": "json"}


def test_paging_single_page_and_errors(js):
    log = []
    assert live.arcgis_query_all("u", {}, fake_server(LAYER9["features"], log)) == LAYER9["features"] and len(log) == 1
    # ArcGIS reports errors as HTTP 200 with an "error" object
    err = {"error": {"code": 400, "message": "Invalid query"}}
    with pytest.raises(RuntimeError):
        live.arcgis_query_all("u", {}, lambda u, p: err)
    with pytest.raises(RuntimeError):  # never-ending exceededTransferLimit
        live.arcgis_query_all("u", {}, lambda u, p: {"features": [], "exceededTransferLimit": True})
    got = js("""
      const out = [];
      for (const r of [arg.err, {features: [], exceededTransferLimit: true}, null]) {
        try { await W.arcgisQueryAll("https://x/query", {}, async () => r); out.push("returned"); }
        catch (e) { out.push("threw"); }
      }
      return out;""", {"err": err})
    assert got == ["threw", "threw", "threw"]


def test_worker_poll_writes_only_on_change(js):
    # The Worker's own pollPlows(), with fetch and the R2 bucket stubbed:
    # inactive -> one write, then none; active -> a write every run; a failed
    # getStorm keeps the last good file
    got = js("""
      const store = {}, puts = [];
      const env = { BUCKET: {
        get: async (k) => (k in store ? { json: async () => JSON.parse(store[k]) } : null),
        put: async (k, v) => { store[k] = v; puts.push(k); } } };
      let storm = arg.off, fail = false;
      const realFetch = window.fetch;
      window.fetch = async (url) => {
        if (fail) return new Response("down", { status: 503 });
        const body = String(url).includes("getStorm") ? storm : { features: arg.features };
        return new Response(JSON.stringify(body), { status: 200 });
      };
      const results = [];
      try {
        results.push(await W.pollPlows(env));
        results.push(await W.pollPlows(env));
        storm = arg.on;
        results.push(await W.pollPlows(env));
        results.push(await W.pollPlows(env));
        const active = store["live/plows.json"];
        fail = true;
        try { await W.pollPlows(env); results.push("no error"); } catch (e) { results.push("failed"); }
        results.push(store["live/plows.json"] === active);
        fail = false; storm = arg.off;
        results.push(await W.pollPlows(env));
        results.push(await W.pollPlows(env));
      } finally { window.fetch = realFetch; }
      return { results, puts: puts.length, last: JSON.parse(store["live/plows.json"]) };""",
             {"off": STORM_OFF, "on": STORM_ON, "features": LAYER9["features"]})
    assert got["results"] == ["inactive", "unchanged", "111 visits", "111 visits", "failed", True, "inactive", "unchanged"]
    assert got["puts"] == 4
    assert got["last"]["storm"]["active"] is False and got["last"]["visits"] == []


def test_python_poll_writes_only_on_change(tmp_path, monkeypatch):
    out = tmp_path / "plows.json"
    monkeypatch.setattr(live, "PLOWS_OUT", out)
    state = {"storm": STORM_OFF}

    def get(url, params=None):
        if url == live.STORM_URL:
            return state["storm"]
        assert url == live.PLOW_LAYER and params["returnGeometry"] == "false"
        return {"features": LAYER9["features"]}

    monkeypatch.setattr(live, "_get_json", get)
    written = [live.poll_plows()[1], live.poll_plows()[1]]
    state["storm"] = STORM_ON
    rec, w = live.poll_plows()
    written.append(w)
    assert json.loads(out.read_text()) == rec and len(rec["visits"]) == 111
    state["storm"] = STORM_OFF
    written += [live.poll_plows()[1], live.poll_plows()[1]]
    assert written == [True, False, True, True, False]
    assert json.loads(out.read_text())["visits"] == []


def test_segment_geojson_fixture():
    # The viewer's replay test uses these real segment shapes
    g = json.loads((FIX / "layer9_segments.geojson").read_text())
    assert len(g["features"]) == len(LAYER9["features"]) == 111
    assert {f["geometry"]["type"] for f in g["features"]} == {"LineString"}
    assert len({f["properties"]["seg_id"] for f in g["features"]}) == 54
    lons = [c[0] for f in g["features"] for c in f["geometry"]["coordinates"]]
    assert all(-75.3 < x < -74.9 for x in lons)  # WGS84, inside Philadelphia
