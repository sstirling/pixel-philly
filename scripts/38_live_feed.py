"""Local stand-in for the live transit Worker (worker/septa-live.js), for
working on the viewer without deploying anything.

Polls SEPTA's TransitViewAll and TrainView feeds every 15 s and writes the
same file the Worker writes to R2, at output/live/vehicles.json. Start the
local server too (uv run python -m http.server 8000) and open
http://localhost:8000/viewer/?live=local

normalize() must give exactly what the Worker's normalize() gives;
tests/test_live_feed.py checks both against saved SEPTA responses.

Every 5 minutes it also writes output/live/weather.json from the National
Weather Service's latest observation at Philadelphia International Airport,
as the Worker does; weather_kind() and weather_record() match the Worker's
(tests/test_weather.py).

Every 5 minutes it also writes output/live/plows.json: the City's snow-event
status (getStorm) and, while an event is on, the street segments plows
visited in the last 3 hours (StreetSmartPHL layer 9). storm_active(),
plows_record(), plows_needs_write() and arcgis_query_all() match the Worker's
(tests/test_plow_feed.py). --plows-only polls just that, for working on the
plow layer. Swept Streets (layer 13) is Worker-only: it just collects data.

Usage: uv run python scripts/38_live_feed.py [--once] [--plows-only] [--save-fixture DIR]
"""

import argparse
import json
import math
import re
import time
from datetime import datetime, timezone

from pixelphilly.projection import REPO_ROOT
from pixelphilly.sources import session

TRANSITVIEW = "https://www3.septa.org/api/TransitViewAll/index.php"
TRAINVIEW = "https://www3.septa.org/api/TrainView/index.php"
BOUNDS = [-75.28399636541867, 39.86480815125875, -74.94781362117637, 40.141246179090835]
MAX_REPORT_AGE_S = 300
OUT = REPO_ROOT / "output" / "live" / "vehicles.json"
# Weather: NWS observations are public domain (api.weather.gov); KPHL reports
# hourly, plus special reports when the weather changes
STATION = "KPHL"
WEATHER_URL = f"https://api.weather.gov/stations/{STATION}/observations/latest"
WEATHER_EVERY_S = 300
WEATHER_OUT = REPO_ROOT / "output" / "live" / "weather.json"
# METAR present-weather codes. Falling snow, snow grains and ice pellets are
# drawn as snow; rain, drizzle and unknown precipitation as rain. Fog, mist
# and haze draw nothing (Stephen: nothing when it's nice); thunder is flagged
# separately (weather_thunder) and gets its own storm look
SNOW = {"SN", "SG", "PL"}
RAIN = {"RA", "DZ", "UP"}
DESCRIPTORS = {"MI", "PR", "BC", "DR", "BL", "SH", "TS", "FZ"}
LEVELS = [None, "light", "moderate", "heavy"]
# City of Philadelphia plow data (the City OK'd its use); anonymous endpoints
# only, as in the Worker
STORM_URL = "https://stsweb.phila.gov/StreetsCityWorks/api/Storm/getStorm"
PLOW_LAYER = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/StreetSmartPHL/FeatureServer/9/query"
# hasActiveSnowEvent() in https://streetsmartphl.phila.gov/assets/index-*.js
# (read Dec. 5, 2026) compares getStorm's Deployment, exactly, to these three
ACTIVE_DEPLOYMENTS = {"Full Deployment", "Conditional Deployment", "Highways Only"}
PLOWS_EVERY_S = 300
PLOW_WINDOW_S = 3 * 3600
ARCGIS_PAGE = 2000
ARCGIS_MAX_PAGES = 50
PLOWS_OUT = REPO_ROOT / "output" / "live" / "plows.json"


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _js_number(x):
    """Whole floats as ints, as JSON.stringify writes them."""
    return int(x) if x is not None and float(x).is_integer() else x


def _round6(x):
    # Math.round(x * 1e6) / 1e6, including JavaScript's round-half-up
    return math.floor(x * 1e6 + 0.5) / 1e6


def _late(v):
    x = _num(v)
    return None if x is None or abs(x) > 600 else _js_number(x)


def _inside(lon, lat, b):
    return b[0] <= lon <= b[2] and b[1] <= lat <= b[3]


# TrainView reports trains it can't locate at one fixed point in Suburban Station,
# even when their current stop is miles away (observed, not documented; 7 of 24
# trains in tests/fixtures/septa/trainview.json). Same test as worker/septa-live.js:
# equal at 5 decimal places (about 1 m), rounding half up like JavaScript's Math.round
PLACEHOLDER = (-75.1677778, 39.9538889)


def _is_placeholder(lon, lat):
    return all(math.floor(v * 1e5 + 0.5) == math.floor(p * 1e5 + 0.5) for v, p in zip((lon, lat), PLACEHOLDER))


def normalize(transit_view, train_view, now_s, bounds=BOUNDS):
    vehicles = []
    for group in (transit_view or {}).get("routes", []):
        for route, items in group.items():
            for v in items or []:
                lon, lat, ts = _num(v.get("lng")), _num(v.get("lat")), _num(v.get("timestamp"))
                if lon is None or lat is None or not _inside(lon, lat, bounds):
                    continue
                if ts is not None and now_s - ts > MAX_REPORT_AGE_S:
                    continue
                vid = v.get("VehicleID") if v.get("VehicleID") is not None else v.get("label", "")
                vehicles.append(["tv", str(v.get("route_id") or route), str(vid if vid is not None else ""),
                                 _js_number(_round6(lon)), _js_number(_round6(lat)), _js_number(_num(v.get("heading"))),
                                 _late(v.get("late")), str(v.get("destination") or ""),
                                 _js_number(ts if ts is not None else now_s), None])
    for t in train_view if isinstance(train_view, list) else []:
        lon, lat = _num(t.get("lon")), _num(t.get("lat"))
        if lon is None or lat is None or not _inside(lon, lat, bounds) or _is_placeholder(lon, lat):
            continue
        consist = len([c for c in str(t.get("consist") or "").split(",") if c.strip()])
        vehicles.append(["rr", str(t.get("line") or ""), str(t.get("trainno") or ""),
                         _js_number(_round6(lon)), _js_number(_round6(lat)), None, _late(t.get("late")),
                         str(t.get("dest") or ""), now_s, consist or None])
    vehicles.sort(key=lambda v: v[0] + v[2])
    return {"fetched": now_s, "vehicles": vehicles}


def weather_kind(present_weather):
    """(kind, intensity) for an NWS presentWeather list: kind "snow", "rain",
    "mix" or None; intensity "light", "moderate", "heavy" or None. Only
    rawString is read (e.g. "-SN", "+TSRA", "RASN"). Weather in the vicinity
    (VC) and blowing or drifting snow (BL, DR: snow lifted off the ground, not
    falling) don't count."""
    snow = rain = False
    level = 0
    for item in present_weather or []:
        raw = str((item or {}).get("rawString") or "").strip().upper()
        if not raw or raw.startswith("VC"):
            continue
        lvl = 1 if raw[0] == "-" else 3 if raw[0] == "+" else 2
        code = raw.lstrip("+-")
        lifted = False
        while code[:2] in DESCRIPTORS:
            lifted = lifted or code[:2] in ("BL", "DR")
            code = code[2:]
        if lifted:
            continue
        found = {code[i:i + 2] for i in range(0, len(code), 2)}
        s, r = bool(found & SNOW), bool(found & RAIN)
        if s or r:
            snow, rain, level = snow or s, rain or r, max(level, lvl)
    kind = "mix" if snow and rain else "snow" if snow else "rain" if rain else None
    return kind, LEVELS[level] if kind else None


def weather_record(observation, now_s):
    """What live/weather.json holds, from an NWS observation response."""
    props = (observation or {}).get("properties") or {}
    ts = props.get("timestamp")
    observed = int(datetime.fromisoformat(ts).timestamp()) if ts else None
    kind, intensity = weather_kind(props.get("presentWeather"))
    return {"fetched": now_s, "observed": observed, "station": STATION, "kind": kind, "intensity": intensity,
            "text": str(props.get("textDescription") or ""), "temp_c": temp_c(props.get("temperature")),
            "night": is_night(props.get("icon")), "thunder": weather_thunder(props.get("presentWeather"))}


def weather_thunder(present_weather):
    """Is there a thunderstorm at the station? Any report with the TS
    descriptor ("TSRA", "+TSRA", "TS"); a storm in the vicinity ("VCTS")
    doesn't count, as for rain and snow. Same as the Worker's weatherThunder."""
    for item in present_weather or []:
        code = str((item or {}).get("rawString") or "").strip().upper().lstrip("+-")
        if code.startswith("VC"):
            continue
        while code[:2] in DESCRIPTORS:
            if code[:2] == "TS":
                return True
            code = code[2:]
    return False


def temp_c(t):
    """Degrees Celsius as NWS reports them, unrounded; None when missing or
    when NWS quality control marks the value as failed ("X")."""
    if not isinstance(t, dict) or t.get("qualityControl") == "X":
        return None
    v = t.get("value")
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def is_night(icon):
    """NWS's icon URL says day or night (".../icons/land/night/skc?size=medium")."""
    m = re.search(r"/land/(day|night)/", str(icon or ""))
    return m.group(1) == "night" if m else None


def poll_weather():
    obs = session.get(WEATHER_URL, timeout=30, headers={"Accept": "application/geo+json"}).json()
    out = weather_record(obs, int(time.time()))
    WEATHER_OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = WEATHER_OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, separators=(",", ":")))
    tmp.replace(WEATHER_OUT)
    return out


def storm_active(storm):
    """Is a snow event on? The StreetSmartPHL app's test (hasActiveSnowEvent):
    getStorm's Deployment is exactly "Full Deployment", "Conditional
    Deployment" or "Highways Only". Same as the Worker's stormActive()."""
    d = storm.get("Deployment") if isinstance(storm, dict) else None
    return isinstance(d, str) and d in ACTIVE_DEPLOYMENTS


def _text(v):
    return "" if v is None else str(v).strip()


def _whole(v):
    # A whole number from a JSON value, or None (bools aren't numbers in JavaScript)
    if isinstance(v, bool):
        return None
    x = _num(v)
    return int(x) if x is not None and x.is_integer() else None


def plows_record(storm, features, now_s):
    """What live/plows.json holds, from a getStorm response and layer 9
    features. The visit time is time_visited_UTC (epoch ms) in whole seconds,
    falling back to time_visited_unix (missing from 24 of the 111 Nov. 18,
    2026, records); time_visted_EST is shifted 5 hours and never read. Records
    without a whole-number seg_id or any visit time are dropped. Same as the
    Worker's plowsRecord()."""
    s = storm if isinstance(storm, dict) else {}
    visits = []
    for f in features or []:
        a = (f or {}).get("attributes") or {}
        seg = _whole(a.get("seg_id"))
        ms = None if isinstance(a.get("time_visited_UTC"), bool) else _num(a.get("time_visited_UTC"))
        t = math.floor(ms / 1000) if ms is not None else _whole(a.get("time_visited_unix"))
        if seg is None or t is None:
            continue
        visits.append([_text(a.get("EquipmentNumber")) or None, _text(a.get("Route")), seg, t])
    visits.sort(key=lambda v: (v[3], v[2], v[0] or "", v[1]))
    begun = s.get("DateTimeStormBegun")
    return {"fetched": now_s,
            "storm": {"active": storm_active(s), "deployment": _text(s.get("Deployment")), "year": _text(s.get("StormYear")),
                      "letters": _text(s.get("StormLetters")), "begun": None if begun is None else str(begun)},
            "visits": visits}


def plows_needs_write(prev, nxt):
    """Rewrite plows.json? Always during a snow event; otherwise only when the
    storm status differs from the file's. Same as the Worker's plowsNeedsWrite()."""
    if nxt["storm"]["active"]:
        return True
    p = (prev or {}).get("storm") if isinstance(prev, dict) else None
    if not p:
        return True
    return any(p.get(k) != nxt["storm"][k] for k in ("active", "deployment", "year", "letters", "begun"))


def arcgis_query_all(url, params, get):
    """Every feature an ArcGIS query returns, ARCGIS_PAGE records at a time,
    following exceededTransferLimit. ArcGIS reports errors as HTTP 200 with an
    "error" object; those, and runaway paging, raise rather than return a
    partial result. get(url, params) returns parsed JSON. Same as the Worker's
    arcgisQueryAll()."""
    features = []
    for page in range(ARCGIS_MAX_PAGES):
        r = get(url, {**params, "orderByFields": "OBJECTID", "resultOffset": str(page * ARCGIS_PAGE),
                      "resultRecordCount": str(ARCGIS_PAGE), "f": "json"})
        if not isinstance(r, dict) or r.get("error") or not isinstance(r.get("features"), list):
            raise RuntimeError(f"{url}: {(r or {}).get('error') if isinstance(r, dict) else r or 'no features'}")
        features.extend(r["features"])
        if not r.get("exceededTransferLimit"):
            return features
    raise RuntimeError(f"{url}: more than {ARCGIS_MAX_PAGES} pages")


def plow_query(now_s):
    """The layer 9 query: visits since the window opened, attributes only.
    ArcGIS reads the TIMESTAMP literal as UTC; the time_visited_unix clause
    catches records with only that field. Same as the Worker's plowQuery()."""
    since = now_s - PLOW_WINDOW_S
    ts = datetime.fromtimestamp(since, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return {"where": f"time_visited_UTC >= TIMESTAMP '{ts}' OR time_visited_unix >= {since}",
            "outFields": "seg_id,time_visited_UTC,time_visited_unix,Route,EquipmentNumber", "returnGeometry": "false"}


def _get_json(url, params=None):
    r = session.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def poll_plows():
    """Write output/live/plows.json as the Worker writes live/plows.json.
    Returns (record, written)."""
    storm = _get_json(STORM_URL)
    now = int(time.time())
    features = arcgis_query_all(PLOW_LAYER, plow_query(now), _get_json) if storm_active(storm) else []
    out = plows_record(storm, features, now)
    if not out["storm"]["active"]:
        try:
            prev = json.loads(PLOWS_OUT.read_text())
        except (OSError, ValueError):
            prev = None
        if not plows_needs_write(prev, out):
            return out, False
    PLOWS_OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = PLOWS_OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, separators=(",", ":")))
    tmp.replace(PLOWS_OUT)
    return out, True


def _poll_plows_logged():
    try:  # separate from SEPTA and weather: one failing never stops the others
        out, written = poll_plows()
        st = out["storm"]
        state = f"{st['deployment']} ({st['year']} {st['letters']}), {len(out['visits'])} visits" if st["active"] else "no snow event"
        print(f"{time.strftime('%H:%M:%S')} plows: {state}{'' if written else ' (unchanged, not rewritten)'}", flush=True)
    except Exception as e:  # keep the last good file, like the Worker
        print(f"{time.strftime('%H:%M:%S')} plows failed: {e}", flush=True)


def poll(save_fixture=None):
    tv = session.get(TRANSITVIEW, timeout=30).json()
    rr = session.get(TRAINVIEW, timeout=30).json()
    now = int(time.time())
    if save_fixture:
        save_fixture.mkdir(parents=True, exist_ok=True)
        (save_fixture / "transitview.json").write_text(json.dumps(tv))
        (save_fixture / "trainview.json").write_text(json.dumps(rr))
        (save_fixture / "fetched.txt").write_text(f"{now}\n")
    out = normalize(tv, rr, now)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, separators=(",", ":")))
    tmp.replace(OUT)  # atomic: the viewer never reads a half-written file
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--save-fixture", type=lambda p: REPO_ROOT / p)
    ap.add_argument("--plows-only", action="store_true", help="poll only the City plow feed, every 5 minutes")
    args = ap.parse_args()
    if args.plows_only:
        while True:
            started = time.time()
            _poll_plows_logged()
            if args.once:
                return
            time.sleep(max(0.0, PLOWS_EVERY_S - (time.time() - started)))
    last_weather = last_plows = 0.0
    while True:
        started = time.time()
        if started - last_plows >= PLOWS_EVERY_S:
            last_plows = started
            _poll_plows_logged()
        if started - last_weather >= WEATHER_EVERY_S:
            last_weather = started
            try:  # separate from SEPTA: one failing never stops the other
                w = poll_weather()
                print(f"{time.strftime('%H:%M:%S')} weather: {w['text'] or 'no description'} -> {w['kind']}", flush=True)
            except Exception as e:
                print(f"{time.strftime('%H:%M:%S')} weather failed: {e}", flush=True)
        try:
            out = poll(args.save_fixture)
            kinds = {}
            for v in out["vehicles"]:
                kinds[v[0]] = kinds.get(v[0], 0) + 1
            print(f"{time.strftime('%H:%M:%S')} {len(out['vehicles'])} vehicles {kinds}", flush=True)
        except Exception as e:  # keep the last good file, like the Worker
            print(f"{time.strftime('%H:%M:%S')} poll failed: {e}", flush=True)
        if args.once:
            break
        time.sleep(max(0.0, 15 - (time.time() - started)))


if __name__ == "__main__":
    main()
