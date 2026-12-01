"""Turn the raw downloads into scene files the three.js renderer can load.

Small areas get one scene:
  data/processed/<name>_ground.jpg   aerial mosaic used as the ground texture
  data/processed/<name>_scene.json   buildings, trees, camera and frame lattice
Areas whose aerial would exceed the GPU texture limit set "render_tile_frames"
and get one scene per N x N-frame render tile (see main_tiled):
  data/processed/<name>/tiles/t_CC_RR.json, t_CC_RR_ground.jpg
  data/processed/<name>_tiles.json   index of tiles and the frames in each
Either way:
  data/processed/<name>_qa.json      height fallbacks, outliers, dropped records

All geometry is converted to local east/north meters (see projection.py).
The ground is treated as flat at 0 m: Old City sits between roughly 3 and 15 m
above sea level, and a slope that gentle doesn't show at this scale.
"""

import json
import math
import os
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# The full mosaic is ~160 MP, above Pillow's decompression-bomb warning
# threshold; it is our own trusted file.
Image.MAX_IMAGE_PIXELS = None
from shapely.geometry import shape
from shapely.validation import make_valid

from pixelphilly.heights import FT_TO_M, building_height
from pixelphilly.projection import REPO_ROOT, area_setup, is_clipped, load_config, outline_coords
from pixelphilly.sources import RAW

PROCESSED = REPO_ROOT / "data" / "processed"
TILE = 256
# Chromium's WebGL texture limit is 16384 px on Apple silicon and most
# desktop GPUs (render.js refuses to run if the texture is over the limit).
# At z19 the Old City mosaic is ~12,800 px, so it loads at full resolution.
MAX_TEXTURE_PX = 16384


def ground_texture(mosaic: Image.Image) -> Image.Image:
    """The mosaic is used at full resolution or not at all. A texture over the
    GPU limit used to be quietly downsampled here, which lowered ground detail
    without any warning; areas larger than the limit must be split into
    smaller render tiles instead (see the city-scale plan)."""
    if max(mosaic.size) > MAX_TEXTURE_PX:
        raise ValueError(
            f"ground texture {mosaic.size} exceeds the {MAX_TEXTURE_PX} px GPU limit; "
            "use a smaller area or per-tile scenes"
        )
    return mosaic


def merc_px(lon, lat, z):
    """WGS84 -> global Web Mercator pixel coordinates at zoom z."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    scale = TILE * 2**z
    x = (lon + 180.0) / 360.0 * scale
    r = np.radians(lat)
    y = (1.0 - np.log(np.tan(r) + 1.0 / np.cos(r)) / math.pi) / 2.0 * scale
    return x, y


def build_mosaic(cfg, tile_range=None):
    """Paste cached z19 tiles into one image. tile_range = (x0, x1, y0, y1);
    by default the area's whole range from the manifest. For clipped areas,
    tiles outside the downloaded polygon don't exist and are filled with
    neutral grey (they lie outside every kept frame's view). Tiles the server
    has no imagery for (".none" markers) are grey too; the model invents
    content on that featureless grey, so 10_repaint_water.py clears those
    areas to the background color (src/pixelphilly/nodata.py)."""
    z = cfg["imagery_zoom"]
    if tile_range is None:
        manifest = json.loads((RAW / "MANIFEST.json").read_text())
        info = manifest[f"imagery/{cfg['name']}/CityImagery_2024_3in/{z}"]
        (x0, x1), (y0, y1) = info["tile_x_range"], info["tile_y_range"]
    else:
        x0, x1, y0, y1 = tile_range
    tile_dir = RAW / "imagery" / "CityImagery_2024_3in" / str(z)
    w, h = (x1 - x0 + 1) * TILE, (y1 - y0 + 1) * TILE
    mosaic = Image.new("RGB", (w, h), (128, 128, 128) if is_clipped(cfg) else (0, 0, 0))
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            path = tile_dir / f"{ty}_{tx}.jpg"
            if not path.exists() and is_clipped(cfg):
                continue
            with Image.open(path) as t:
                mosaic.paste(t.convert("RGB"), ((tx - x0) * TILE, (ty - y0) * TILE))
    return mosaic, (x0 * TILE, y0 * TILE), z


def fit_uv_poly(frame, origin_px, z, size_px, extent_m):
    """Least-squares quadratic map from local (e, n) meters to texture UV.

    Web Mercator's scale changes with latitude, so over ~3 km a plain affine
    fit drifts ~0.3 m; quadratic terms absorb that curvature. Terms are
    [e, n, 1, e^2, e*n, n^2] (render.js evaluates the same polynomial). The
    residual is measured and returned so the build fails loudly if the fit
    is off.
    """
    (e0, n0, e1, n1) = extent_m
    ee, nn = np.meshgrid(np.linspace(e0, e1, 25), np.linspace(n0, n1, 25))
    ee, nn = ee.ravel(), nn.ravel()
    lon, lat = frame.to_wgs84(ee, nn)
    px, py = merc_px(lon, lat, z)
    u = (px - origin_px[0]) / size_px[0]
    v = 1.0 - (py - origin_px[1]) / size_px[1]  # three.js flips textures vertically
    A = np.column_stack([ee, nn, np.ones_like(ee), ee * ee, ee * nn, nn * nn])
    cu, *_ = np.linalg.lstsq(A, u, rcond=None)
    cv, *_ = np.linalg.lstsq(A, v, rcond=None)
    # Residual in meters: UV error * texture size * ground meters per mosaic px
    ground_m_per_px = (e1 - e0) / (np.ptp(px))
    res_px = np.hypot((A @ cu - u) * size_px[0], (A @ cv - v) * size_px[1])
    return cu.tolist(), cv.tolist(), float(res_px.max() * ground_m_per_px)


def rings_local(geom, frame):
    """Shapely (Multi)Polygon -> list of polygons, each [exterior, *holes] in local meters."""
    polys = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    out = []
    for p in polys:
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        rings = []
        for ring in [p.exterior, *p.interiors]:
            lon, lat = np.asarray(ring.coords).T[:2]
            e, n = frame.to_local(lon, lat)
            rings.append(np.round(np.column_stack([e, n])[:-1], 2).tolist())
        out.append(rings)
    return out


def mean_color(mosaic_arr, polys, to_px):
    """Average aerial color inside a footprint, used to tint its walls."""
    xs, ys = [], []
    for rings in polys:
        for x, y in rings[0]:
            px, py = to_px(x, y)
            xs.append(px)
            ys.append(py)
    bx0, by0 = max(int(min(xs)), 0), max(int(min(ys)), 0)
    bx1, by1 = min(int(max(xs)) + 1, mosaic_arr.shape[1]), min(int(max(ys)) + 1, mosaic_arr.shape[0])
    if bx1 <= bx0 or by1 <= by0:
        return None
    mask = Image.new("L", (bx1 - bx0, by1 - by0))
    d = ImageDraw.Draw(mask)
    for rings in polys:
        d.polygon([(px - bx0, py - by0) for px, py in (to_px(x, y) for x, y in rings[0])], fill=255)
        for hole in rings[1:]:
            d.polygon([(px - bx0, py - by0) for px, py in (to_px(x, y) for x, y in hole)], fill=0)
    m = np.asarray(mask) > 0
    if not m.any():
        return None
    return np.round(mosaic_arr[by0:by1, bx0:bx1][m].mean(axis=0)).astype(int).tolist()


def wall_color(roof_rgb, height_m, tint, terrace=False, structure=False):
    """Wall color for one building.

    The aerial shows roofs, not façades, and Philadelphia's flat roofs are
    mostly grey and white, so walls tinted from the roof alone render the
    whole city beige. The city publishes no façade-material data. As a
    stylistic stand-in, low buildings (Old City's brick rowhouses and
    warehouses) are blended toward a brick color and taller ones keep their
    roof color. This is an assumption about appearance, not data: some low
    buildings are stone, stucco or glass. Set "wall_tint" to null in the
    config to turn it off.

    Terrace parts (stadium seating rows, pixelphilly.lidar.terrace_parts)
    keep their roof color: their step faces are seat risers, not façades,
    and the tint drew Franklin Field's upper deck as brick with windows.

    Structures (ships, cranes, containers; pixelphilly.lidar.structures)
    aren't brick buildings either: their walls take their own aerial color,
    darkened 15% so the sides read as shaded.
    """
    if structure:
        return [round(c * 0.85) for c in roof_rgb]
    if terrace or not tint or height_m > tint["max_height_m"]:
        return roof_rgb
    k = tint["mix"]
    return [round(r * (1 - k) + b * k) for r, b in zip(roof_rgb, tint["color"])]


def tree_radius_m(dbh_in):
    """Stylized canopy radius from trunk diameter at breast height (inches).

    A rough urban rule of thumb (crown spread grows ~0.3 m per inch of DBH,
    i.e. radius ~0.15 m per inch), clamped to keep young and missing-DBH trees
    visible and giant ones from swallowing a block. This is for looks only,
    not a measurement.
    """
    if not dbh_in or dbh_in <= 0:
        return 2.5
    return float(min(max(1.0 + 0.15 * dbh_in, 1.5), 7.0))


def mosaic_px_funcs(frame, origin_px, z):
    """(scalar, vectorized) local (e, n) meters -> mosaic pixels. The
    vectorized form maps whole rings in one call (identical values)."""

    def to_mosaic_px(e, n):
        x, y = merc_px(*frame.to_wgs84(e, n), z)
        return float(x - origin_px[0]), float(y - origin_px[1])

    def to_mosaic_px_arr(e, n):
        x, y = merc_px(*frame.to_wgs84(np.asarray(e, float), np.asarray(n, float)), z)
        return np.asarray(x, float) - origin_px[0], np.asarray(y, float) - origin_px[1]

    return to_mosaic_px, to_mosaic_px_arr


def prepare_ground(cfg, frame, tile_range=None):
    """Mosaic, its extent in local meters, the quadratic UV fit, and the
    (optionally median-filtered) texture that goes on the ground and roofs."""
    mosaic, origin_px, z = build_mosaic(cfg, tile_range)
    full_size = mosaic.size
    to_mosaic_px, to_mosaic_px_arr = mosaic_px_funcs(frame, origin_px, z)

    # Extent of the mosaic in local meters (its corners)
    corner_lon = [origin_px[0], origin_px[0] + full_size[0]]
    corner_lat = [origin_px[1], origin_px[1] + full_size[1]]
    scale = TILE * 2**z
    lons = [x / scale * 360.0 - 180.0 for x in corner_lon]
    lats = [math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / scale)))) for y in corner_lat]
    ce, cn = frame.to_local([lons[0], lons[1], lons[1], lons[0]], [lats[0], lats[0], lats[1], lats[1]])
    extent_m = (float(min(ce)), float(min(cn)), float(max(ce)), float(max(cn)))

    cu, cv, residual_m = fit_uv_poly(frame, origin_px, z, full_size, extent_m)
    if residual_m > 0.05:
        raise RuntimeError(f"ground texture UV fit is off by {residual_m:.3f} m (limit 0.05 m)")

    ground = ground_texture(mosaic)
    # Optional simplification of the aerial before it goes on the ground and
    # roofs. Gemini copies photo clutter (cars, rooftop units, gravel) instead
    # of redrawing it; a small median filter removes that clutter while
    # keeping roof outlines, streets and shadows. See CHANGELOG (v3).
    median_px = (cfg.get("ground_filter") or {}).get("median_px")
    if median_px:
        ground = ground.filter(ImageFilter.MedianFilter(median_px))
    return {"mosaic_arr": np.asarray(mosaic), "to_px": to_mosaic_px, "to_px_arr": to_mosaic_px_arr,
            "extent_m": extent_m,
            "uv": (cu, cv), "residual_m": residual_m, "ground": ground, "source_px": full_size,
            "median_px": median_px}


def load_buildings(cfg, frame):
    """Footprints in local meters with heights, plus QA bookkeeping. Roof
    colors are added later, from whichever ground mosaic covers them."""
    raw = json.loads((RAW / f"{cfg['name']}_buildings.geojson").read_text())
    sources, outliers, dropped, buildings = Counter(), [], [], []
    for feat in raw["features"]:
        p = feat["properties"]
        try:
            geom = shape(feat["geometry"])
            if not geom.is_valid:
                geom = make_valid(geom)
        except Exception as exc:  # malformed geometry from the service
            dropped.append({"objectid": p.get("objectid"), "reason": str(exc)})
            continue
        polys = rings_local(geom, frame)
        if not polys:
            dropped.append({"objectid": p.get("objectid"), "reason": "no polygon area"})
            continue
        h, src, is_outlier = building_height(
            p.get("approx_hgt"),
            p.get("max_hgt"),
            cfg["default_building_height_m"],
            cfg["height_outlier_ratio"],
        )
        sources[src] += 1
        if is_outlier:
            outliers.append(
                {
                    "objectid": p.get("objectid"),
                    "address": p.get("address"),
                    "approx_hgt_ft": p.get("approx_hgt"),
                    "max_hgt_ft": p.get("max_hgt"),
                }
            )
        # The highest City height on record caps LiDAR shapes (noise filter);
        # not written to the scene, which keeps only id/h/color/polys
        city = [v for v in (p.get("approx_hgt"), p.get("max_hgt")) if v and v > 0]
        ceiling = max(city) * FT_TO_M if city else None
        # approx_hgt alone is the typical height: stray returns don't move it
        # (max_hgt is the highest return), so it can vouch for a small LiDAR
        # region at that height; also not written to the scene
        approx = p.get("approx_hgt")
        typical = approx * FT_TO_M if approx and approx > 0 else None
        b = {"id": p.get("objectid"), "h": round(h, 2), "polys": polys, "ceiling_m": ceiling, "typical_m": typical}
        if cfg.get("facades") == "opa":
            # For the property-record join (attach_facades); not written to the scene
            b["parcel_id_num"], b["address"] = p.get("parcel_id_num"), p.get("address")
        buildings.append(b)
    # Reviewed corrections to City heights (config/height_overrides.json;
    # pixelphilly.reviewed). Footprints not listed are untouched
    from pixelphilly import reviewed

    overridden = reviewed.apply_height_overrides(buildings, reviewed.load(reviewed.HEIGHT_OVERRIDES),
                                                 cfg["default_building_height_m"])
    for o in overridden:
        print(f"  height override {o['id']}: {o['from_m']} m -> {o['to_m']} m ({o['mode']})", flush=True)
    return buildings, {"downloaded": len(raw["features"]), "sources": sources,
                       "outliers": outliers, "dropped": dropped, "height_overrides": overridden}


# Base for LiDAR structures over water (ships), m NAVD88. Approximate: the
# Delaware and Schuylkill are tidal, with mean water near 0-1 m NAVD88
WATER_LEVEL_M = 0.0
# Highway mask for LiDAR structures (data/raw/<area>_highways.geojson,
# scripts/04d_fetch_highways.py): City street centerlines buffered in local
# m. Class 1 (expressway mainline) centerlines run one per carriageway (NB
# and SB DELAWARE EXPY) or one for both (the Schuylkill Expy approach to
# the Walt Whitman Bridge, whose deck came through as a 718 m, ~20 m wide
# "structure"); 14 m each side covers three to four lanes plus shoulders and
# the centerline's offset from the deck. Ramps (class 9, 10) are one or two
# lanes: 7 m. SEPTA's elevated rail isn't a street; North Philly (the
# Market-Frankford El) will need a rail layer
HIGHWAY_BUFFER_M = 14.0
RAMP_BUFFER_M = 7.0


def highway_mask(cfg, frame):
    """Buffered expressway and ramp centerlines in local m, or None if the
    area has no highways file."""
    from shapely.geometry import LineString, shape

    path = RAW / f"{cfg['name']}_highways.geojson"
    if not path.exists():
        return None
    out = []
    for f in json.loads(path.read_text())["features"]:
        if not f.get("geometry"):
            continue
        geom = shape(f["geometry"])
        lines = list(getattr(geom, "geoms", [geom]))
        width = HIGHWAY_BUFFER_M if f["properties"].get("class") == 1 else RAMP_BUFFER_M
        for line in lines:
            lon, lat = np.asarray(line.coords).T
            e, n = frame.to_local(lon, lat)
            out.append(LineString(np.column_stack([e, n])).buffer(width))
    return out


# Rail mask for LiDAR structures (scripts/04e_fetch_rail.py). The El's deck
# carries two tracks on one SEPTA centerline (~10 m wide); City track lines
# are drawn per track. Masking surface track too costs nothing, since
# at-grade track never rises 2.5 m to become a structure
EL_BUFFER_M = 8.0
TRACK_BUFFER_M = 5.0


def _buffered_lines(path, frame, width):
    from shapely.geometry import LineString, shape

    out = []
    for f in json.loads(path.read_text())["features"]:
        if not f.get("geometry"):
            continue
        geom = shape(f["geometry"])
        for line in getattr(geom, "geoms", [geom]):
            lon, lat = np.asarray(line.coords).T
            e, n = frame.to_local(lon, lat)
            out.append(LineString(np.column_stack([e, n])).buffer(width))
    return out


def rail_mask(cfg, frame):
    """Buffered El and surface-track centerlines in local m, or None if the
    area has neither rail file."""
    parts = []
    found = False
    for suffix, width in (("rail_el", EL_BUFFER_M), ("rail", TRACK_BUFFER_M)):
        path = RAW / f"{cfg['name']}_{suffix}.geojson"
        if path.exists():
            found = True
            parts += _buffered_lines(path, frame, width)
    return parts if found else None


def photo_check(cfg, frame, s_parts):
    """Drop structure regions the 2024 aerial doesn't show (the LiDAR is from
    2022: ships leave, container stacks move; pixelphilly.lidar.photo_agrees).
    Each region's pixels and its 3-15 m ground ring come from the z19 tiles
    under it, so the single and tiled builds judge alike. Returns (kept
    parts, dropped region count)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    from pixelphilly import lidar

    z = cfg["imagery_zoom"]
    by_region = {}
    for part in s_parts:
        by_region.setdefault(part["region"], []).append(part)
    kept, dropped = [], 0
    for k, parts in by_region.items():
        g = unary_union([Polygon(p[0], p[1:]) for part in parts for p in part["polys"]])
        ring = g.buffer(lidar.STRUCT_RING_M[1]).difference(g.buffer(lidar.STRUCT_RING_M[0]))
        lon, lat = frame.to_wgs84(*np.asarray(ring.envelope.exterior.coords).T)
        px, py = merc_px(lon, lat, z)
        tile_range = (int(px.min() // TILE), int(px.max() // TILE), int(py.min() // TILE), int(py.max() // TILE))
        try:
            mosaic, origin_px, _ = build_mosaic(cfg, tile_range)
        except FileNotFoundError:
            kept.extend(parts)  # no photo here to judge by: keep the LiDAR's word
            continue
        arr = np.asarray(mosaic)

        def to_px(e, n):
            x, y = merc_px(*frame.to_wgs84(e, n), z)
            return float(x - origin_px[0]), float(y - origin_px[1])

        def pixels(geom):
            mask = Image.new("L", mosaic.size)
            d = ImageDraw.Draw(mask)
            for pg in getattr(geom, "geoms", [geom]):
                if pg.is_empty:
                    continue
                d.polygon([to_px(x, y) for x, y in pg.exterior.coords], fill=255)
                for hole in pg.interiors:
                    d.polygon([to_px(x, y) for x, y in hole.coords], fill=0)
            return arr[np.asarray(mask) > 0]

        if lidar.photo_agrees(pixels(g), parts[0]["over_water"], pixels(ring)):
            kept.extend(parts)
        else:
            dropped += 1
            if os.environ.get("PP_LIDAR_LOG") == "1":
                print(f"  structure dropped (2024 photo shows nothing): {max(p['h'] for p in parts):.1f} m, "
                      f"{g.area:.0f} m² at ({g.centroid.x:.1f}, {g.centroid.y:.1f}), "
                      f"{'water' if parts[0]['over_water'] else 'land'}", flush=True)
    return kept, dropped


_GOLF = {}


def golf_layers(cfg, frame):
    """Local-meter rings of the area's golf layers (pixelphilly.golf),
    cached: {"courses", "construction", "fairway", "bunker", "hazard"}.
    Courses are OSM leisure=golf_course outlines (no driving ranges, no
    disused) plus PPR properties named "Golf" (Walnut Lane isn't a course in
    OSM); construction courses come from config/golf.json."""
    if cfg["name"] in _GOLF:
        return _GOLF[cfg["name"]]
    from shapely.geometry import shape

    from pixelphilly import golf

    path = RAW / f"{cfg['name']}_golf.json"
    reviewed = json.loads((REPO_ROOT / "config" / "golf.json").read_text())
    cons = {e["id"] for e in reviewed["construction"]}
    parsed = golf.parse(json.loads(path.read_text())["elements"]) if path.exists() else {"courses": [], "features": {}}
    out = {"courses": [], "construction": [], "fairway": [], "bunker": [], "hazard": []}
    for c in golf.courses(parsed, cons):
        out["courses"].extend(rings_local(c["geom"], frame))
    cons_geoms = [c["geom"] for c in golf.construction(parsed, cons)]
    for g in cons_geoms:
        out["construction"].extend(rings_local(g, frame))
    parks = RAW / f"{cfg['name']}_parks.geojson"
    if parks.exists():
        for f in json.loads(parks.read_text())["features"]:
            if f.get("geometry") and "golf" in (f["properties"].get("official_name") or "").lower():
                g = shape(f["geometry"]).buffer(0)
                # A PPR golf property mostly over a reviewed construction
                # course is construction as a whole (golf.ppr_construction)
                key = "construction" if golf.ppr_construction([g], cons_geoms) else "courses"
                out[key].extend(rings_local(g, frame))
    for kind in ("fairway", "green", "tee"):
        for g in parsed["features"].get(kind, []):
            out["fairway"].extend(rings_local(g, frame))
    for g in parsed["features"].get("bunker", []):
        out["bunker"].extend(rings_local(g, frame))
    for g in golf.water_hazards(parsed):
        out["hazard"].extend(rings_local(g, frame))
    _GOLF[cfg["name"]] = out
    return out


def lawn_correct_ground(cfg, frame, ground, buildings):
    """With "lawn_correct": true, shift dormant-grass pixels of the ground
    texture toward green inside park polygons (data/raw/<area>_parks.geojson
    and _nps_parks.geojson from 04j_fetch_parks.py), excluding building
    footprints so roofs keep the aerial (pixelphilly.lawns). With
    "lawn_skip_woods": true (LiDAR areas), not in leaf-off woods. The texture
    is replaced in place; mosaic_arr (wall colors) is left as is. Returns QA."""
    if not cfg.get("lawn_correct"):
        return {}
    from shapely.geometry import Polygon, shape
    from shapely.ops import unary_union

    from pixelphilly import lawns

    polys = []
    for suffix in ("parks", "nps_parks"):
        path = RAW / f"{cfg['name']}_{suffix}.geojson"
        if not path.exists():
            continue
        for f in json.loads(path.read_text())["features"]:
            if f.get("geometry"):
                polys.extend(rings_local(shape(f["geometry"]), frame))
    if not polys:
        print("  lawn correction: no park polygons (scripts/04j_fetch_parks.py)", flush=True)
        return {"lawn_corrected_px": 0}
    img = ground["ground"]
    to_px_arr = ground["to_px_arr"]

    def px(coords):
        c = np.asarray(coords, float)
        x, y = to_px_arr(c[:, 0], c[:, 1])
        return list(zip(x.tolist(), y.tolist()))

    mask = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    forest_mode = bool(cfg.get("lawn_skip_woods") and cfg.get("lawn_woods_mode") == "forest")
    # Forest mode works on woods anywhere, not only in parks: building
    # footprints (+1 m) are kept out with their own mask
    bmask = Image.new("L", img.size, 0) if forest_mode else None
    bd = ImageDraw.Draw(bmask) if forest_mode else None
    for rings in polys:
        d.polygon(px(rings[0]), fill=255)
        for hole in rings[1:]:
            d.polygon(px(hole), fill=0)
    golf_on = bool(cfg.get("golf_correct"))
    gm = {}
    if golf_on:
        # Course turf gets the golf band instead (lawns.correct_golf);
        # construction courses get no correction at all
        layers = golf_layers(cfg, frame)
        for key in ("courses", "construction", "fairway", "bunker", "hazard"):
            gm[key] = Image.new("L", img.size, 0)
            gd_ = ImageDraw.Draw(gm[key])
            for rings in layers[key]:
                gd_.polygon(px(rings[0]), fill=255)
                for hole in rings[1:]:
                    gd_.polygon(px(hole), fill=0)
        gdraw = ImageDraw.Draw(gm["courses"])
    else:
        gdraw = None
    # Only footprints on this texture (a region tile's texture covers a
    # fraction of ~116k footprints; drawing all of them, point by point,
    # took hours for South Philly). The rest would fall outside the image
    e0, n0, e1, n1 = ground["extent_m"]
    for b in buildings:
        if "_bbox" not in b:
            xs = [x for rings in b["polys"] for x, _ in rings[0]]
            ys = [y for rings in b["polys"] for _, y in rings[0]]
            b["_bbox"] = (min(xs), min(ys), max(xs), max(ys))
        bx0, by0, bx1, by1 = b["_bbox"]
        if bx1 < e0 - 2 or bx0 > e1 + 2 or by1 < n0 - 2 or by0 > n1 + 2:
            continue
        for rings in b["polys"]:
            g = Polygon(rings[0], rings[1:]).buffer(1.0)
            for pg in getattr(g, "geoms", [g]):
                d.polygon(px(pg.exterior.coords), fill=0)
                if bd is not None:
                    bd.polygon(px(pg.exterior.coords), fill=255)
                if gdraw is not None:
                    gdraw.polygon(px(pg.exterior.coords), fill=0)
    region = np.asarray(mask) > 0
    if golf_on:
        course = np.asarray(gm["courses"]) > 0
        cons = np.asarray(gm["construction"]) > 0
        region &= ~course & ~cons
        golf_turf = course & ~cons & (np.asarray(gm["bunker"]) == 0) & (np.asarray(gm["hazard"]) == 0)
    arr = np.asarray(img.convert("RGB"))
    qa = {}
    if cfg.get("lawn_skip_woods"):
        # Leaf-off woods: the forest floor reads as dormant grass; fade the
        # correction out where the LiDAR says woods (pixelphilly.lawns)
        w, origin, block = woods_for(cfg, frame, buildings)
        ys, xs = np.nonzero(region)
        e, n = texture_local(ground, xs, ys)
        woods = lawns.sample_grid(w, origin, block, e, n)
        weight = region.astype(np.float32)
        weight[ys, xs] = 1.0 - woods
        qa = {"lawn_woods_px": int((woods > 0.5).sum())}
        region_arg = weight
    else:
        region_arg = region
    out = lawns.correct(arr, region_arg)
    if golf_on and golf_turf.any():
        gweight = golf_turf.astype(np.float32)
        if cfg.get("lawn_skip_woods"):
            # Wooded rough stays woods (trees or aerial), as in parks
            w_, origin_, block_ = woods_for(cfg, frame, buildings)
            gy_, gx_ = np.nonzero(golf_turf)
            ge_, gn_ = texture_local(ground, gx_, gy_)
            gweight[gy_, gx_] = 1.0 - lawns.sample_grid(w_, origin_, block_, ge_, gn_)
        out = lawns.correct_golf(out, gweight, np.asarray(gm["fairway"]) > 0)
        qa["golf_turf_px"] = int(golf_turf.sum())
    if cfg.get("lawn_skip_woods") and cfg.get("lawn_woods_mode") == "forest":
        # Woods shifted toward forest green (pixelphilly.lawns.forest) instead
        # of left as the leaf-off aerial. Mapped water stays as is: the water
        # repaint finds water by its render color
        wmask = Image.new("L", img.size, 0)
        wd = ImageDraw.Draw(wmask)
        for suffix in ("water", "water_nhd"):
            path = RAW / f"{cfg['name']}_{suffix}.geojson"
            if not path.exists():
                continue
            for f in json.loads(path.read_text())["features"]:
                if f.get("geometry"):
                    for rings in rings_local(shape(f["geometry"]), frame):
                        wd.polygon(px(rings[0]), fill=255)
                        for hole in rings[1:]:
                            wd.polygon(px(hole), fill=0)
        # Woods anywhere on the texture, not only in park polygons (a park
        # line through continuous woods made a hard edge at Cobbs Creek).
        # Sampled every 8 px (~1.8 m, finer than the 2 m woods blocks) and
        # interpolated, so a 12k x 12k tile texture stays cheap
        H, W = region.shape
        step = 8
        gy, gx = np.mgrid[0:H:step, 0:W:step]
        ge, gn = texture_local(ground, gx.ravel(), gy.ravel())
        wc = lawns.sample_grid(w, origin, block, ge, gn).reshape(gx.shape)
        fw = np.asarray(Image.fromarray(np.round(wc * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                        np.float32) / 255.0
        fw *= (np.asarray(wmask) == 0) & (np.asarray(bmask) == 0)
        out = lawns.forest(out, fw)
        qa["lawn_forest_px"] = int((fw > 0.5).sum())
    changed = int((out != arr).any(axis=2).sum())
    ground["ground"] = Image.fromarray(out)
    print(f"  lawn correction: {changed:,} px in {int(region.sum()):,} px of parks"
          + (f" ({qa['lawn_woods_px']:,} px of woods " + ("forest green)" if "lawn_forest_px" in qa
                                                          else "left as aerial)") if "lawn_woods_px" in qa else "")
          + (f"; golf turf {qa['golf_turf_px']:,} px" if "golf_turf_px" in qa else ""), flush=True)
    return {"lawn_corrected_px": changed, "lawn_park_px": int(region.sum()), **qa}


# Bridge shadows on the river (Nov. 9): within this far of a motorway or
# trunk bridge's over-water span. The BFB's and WWB's towers (~100-117 m)
# throw shadows ~150-250 m long in the 2024 aerial; the decks' ~40-80 m
BRIDGE_SHADOW_REACH_M = 300.0
BRIDGE_SPAN_MIN_M = 30.0  # over-water stretch of a way, to count as a span
PROTECT_GROW_M = 1.5  # vessels and piers: their dark edges and shadows on the deck
SHADOW_KEEP_PAD_M = 2.0
SHADOW_KEEP_CLOSE_M = 10.0


def shadow_zone(spans, water, corr, skip=None):
    """Mapped water within BRIDGE_SHADOW_REACH_M of the spans, minus the deck
    corridors, or None without spans. skip: the modeled landmark bridges'
    painted-out decks (bridges.landmark_corridor_for). Their spans are left
    out and the zone kept off them: the landmark paint-out keeps the photo's
    shadow beside those decks on purpose (bridges.photo_shadow), and the
    landmark spots were tuned without this fill (Phase 4, Nov. 30)."""
    from shapely.ops import unary_union

    has_skip = skip is not None and not skip.is_empty
    keep = [s for s in spans if not (has_skip and s.intersects(skip))]
    if not keep:
        return None
    zone = unary_union(keep).buffer(BRIDGE_SHADOW_REACH_M).intersection(water).difference(corr)
    return zone.difference(skip) if has_skip else zone


def _bridge_shadow_zones(cfg, frame):
    """[(zone, protect)] local-m geometry, one per connected zone: mapped
    water within BRIDGE_SHADOW_REACH_M of a deck's over-water span, minus
    every deck corridor; protect = reviewed vessels and OSM piers there."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union

    from pixelphilly import bridges, vessels

    path = RAW / f"{cfg['name']}_bridges.json"
    if not path.exists():
        return []
    els = json.loads(path.read_text())["elements"]
    water = bridges.water_local(cfg, frame)
    # The deck itself stays: each carriageway at its OSM half width plus a
    # little, the gaps between carriageways closed. Not the 8 m structure
    # pad: that left a dark strip of shadow along the deck. Only dark
    # pixels are ever filled, so the deck's light outer edge is safe
    corr = unary_union(bridges.deck_corridors(els, frame.to_local, pad_m=SHADOW_KEEP_PAD_M))
    corr = corr.buffer(SHADOW_KEEP_CLOSE_M).buffer(-SHADOW_KEEP_CLOSE_M)
    spans = []
    for ln, half in bridges.osm_bridge_lines([e for e in els
                                              if e.get("tags", {}).get("highway") in bridges.DECK_HIGHWAYS]):
        lon, lat = np.asarray(ln.coords).T[:2]
        e, n = frame.to_local(lon, lat)
        over = LineString(np.column_stack([e, n])).intersection(water)
        if over.length >= BRIDGE_SPAN_MIN_M:
            spans.append(over)
    skip = bridges.landmark_corridor_for(cfg, frame)
    zone = shadow_zone(spans, water, corr, skip)
    if zone is None:
        return []
    prot =[v["polygon"] for v in vessels.load()]
    pp = RAW / f"{cfg['name']}_piers.json"
    if pp.exists():
        prot += vessels.pier_polygons(json.loads(pp.read_text())["elements"])
    prot_local = []
    for g in prot:
        for rings in rings_local(g, frame):
            from shapely.geometry import Polygon as _P

            prot_local.append(_P(rings[0], rings[1:]).buffer(PROTECT_GROW_M))
    protect = unary_union(prot_local) if prot_local else None
    # One zone per bridge (the BFB's and WWB's are ~5 km apart), so each
    # gets its own river median and a small raster; pieces split only by a
    # deck stay together
    merged = zone.buffer(50).buffer(-50)
    out = []
    for part in getattr(merged, "geoms", [merged]):
        z = part.intersection(zone)
        if z.area < 100:
            continue
        out.append((z, protect.intersection(part.buffer(10)) if protect is not None else None))
    return out


_SHADOW_ZONES = {}


def bridge_shadow_ground(cfg, frame, ground):
    """With "bridge_shadows": true, fill bridge shadows on the river in the
    ground texture (pixelphilly.bridges.clear_water_shadows), zone by zone,
    each on its own crop of the texture. mosaic_arr (wall colors) is left as
    is. Returns QA."""
    if not cfg.get("bridge_shadows"):
        return {}
    from pixelphilly import bridges

    if cfg["name"] not in _SHADOW_ZONES:
        _SHADOW_ZONES[cfg["name"]] = _bridge_shadow_zones(cfg, frame)
    img = ground["ground"]
    W, H = img.size
    to_px_arr = ground["to_px_arr"]
    arr = None
    total = 0
    for zone, protect in _SHADOW_ZONES[cfg["name"]]:
        x0, y0, x1, y1 = zone.bounds
        cx, cy = to_px_arr(np.array([x0, x1, x1, x0]), np.array([y0, y0, y1, y1]))
        c0, c1 = int(max(0, np.floor(min(cx)))), int(min(W, np.ceil(max(cx))))
        r0, r1 = int(max(0, np.floor(min(cy)))), int(min(H, np.ceil(max(cy))))
        if c1 - c0 < 8 or r1 - r0 < 8:
            continue
        if arr is None:
            arr = np.asarray(img.convert("RGB")).copy()

        def raster(geom):
            m = Image.new("L", (c1 - c0, r1 - r0), 0)
            if geom is None or geom.is_empty:
                return np.zeros((r1 - r0, c1 - c0), bool)
            d = ImageDraw.Draw(m)
            for pg in getattr(geom, "geoms", [geom]):
                if pg.geom_type != "Polygon" or pg.is_empty:
                    continue
                for k, ring in enumerate([pg.exterior, *pg.interiors]):
                    c = np.asarray(ring.coords)
                    x, y = to_px_arr(c[:, 0], c[:, 1])
                    d.polygon(list(zip((np.asarray(x) - c0).tolist(), (np.asarray(y) - r0).tolist())),
                              fill=255 if k == 0 else 0)
            return np.asarray(m) > 0

        zm = raster(zone)
        if not zm.any():
            continue
        crop = arr[r0:r1, c0:c1]
        out, mask = bridges.clear_water_shadows(crop, zm, zm, raster(protect))
        arr[r0:r1, c0:c1] = out
        total += int(mask.sum())
    if arr is not None and total:
        ground["ground"] = Image.fromarray(arr)
    print(f"  bridge shadows: {total:,} px of river filled", flush=True)
    return {"bridge_shadow_px": total}


# Ground under the modeled bridge decks (Nov. 9): the photo deck on the
# ground plane is painted out this far past the modeled deck's plan, so its
# edges and railings don't survive as a ghost road under the raised deck.
# 2 m left the Walt Whitman's lit railing outside the hole in the Nov. 9
# test render: the 2024 aerial is not a true orthophoto, so a deck 50 m up
# sits a few meters off its plan position (relief displacement), measured
# at up to ~3-4 m on the WWB main span
DECK_GROUND_MARGIN_M = 5.0
DECK_GROUND_CROP_PAD_M = 40.0  # context around each deck for the fill
_DECK_GROUND = {}


def bridge_deck_ground(cfg, frame, ground):
    """With "bridge_structures": true, paint the photo deck out of the
    ground texture under each modeled bridge deck and approach
    (pixelphilly.bridges.deck_plan, paint_out_decks): river over water, the
    surrounding ground over land. With "landmarks3d", the same under each
    hand-modeled bridge's flat-topped deck (landmarks3d.bridge_deck_plan):
    the raised deck projects elsewhere on screen, and the photo of it left on
    the ground read as a road on the water (Falls, Girard Point, Betsy Ross,
    Nov. 28). Returns QA."""
    if not cfg.get("bridge_structures") and not cfg.get("landmarks3d"):
        return {}
    from shapely.ops import unary_union

    from pixelphilly import bridges

    if cfg["name"] not in _DECK_GROUND:
        plans = []
        shade = None
        if cfg.get("bridge_structures"):
            st = bridges.suspension_structures_cached(cfg, frame)
            plans.append(bridges.deck_plan(st["buildings"], DECK_GROUND_MARGIN_M))
        if cfg.get("landmarks3d"):
            from pixelphilly import landmarks3d

            built = landmarks3d.built_for(cfg, frame)
            lm_plan = landmarks3d.bridge_deck_plan(built, DECK_GROUND_MARGIN_M)
            plans.append(lm_plan)
            # The hand-modeled decks keep the photo's shadow in their margin
            # (bridges.photo_shadow): (where it may be kept, the decks' own plan)
            if not lm_plan.is_empty:
                shade = (lm_plan, landmarks3d.bridge_deck_core(built))
        plans = [g for g in plans if not g.is_empty]
        _DECK_GROUND[cfg["name"]] = (unary_union(plans) if plans else None, bridges.water_local(cfg, frame), shade)
    plan, water, shade = _DECK_GROUND[cfg["name"]]
    qa = paint_deck_ground(ground, plan, water, shade)
    print(f"  bridge deck ground: {qa['bridge_deck_ground_px']:,} px painted out", flush=True)
    return qa


def paint_deck_ground(ground, plan, water, shade=None):
    """Paint `plan` (local m) out of ground["ground"], one crop per plan
    piece (a bridge and its approaches), through ground["to_px_arr"]; water
    (local m) decides river or land fill. shade = (zone, core): inside zone
    but outside core, the photo's dark shadow pixels are kept
    (bridges.photo_shadow). {"bridge_deck_ground_px": n, "bridge_deck_shadow_kept_px": n}."""
    from pixelphilly import bridges

    total = kept = 0
    if plan is None or plan.is_empty:
        return {"bridge_deck_ground_px": 0}
    img = ground["ground"]
    W, H = img.size
    to_px_arr = ground["to_px_arr"]
    arr = None
    for piece in getattr(plan, "geoms", [plan]):
        x0, y0, x1, y1 = piece.buffer(DECK_GROUND_CROP_PAD_M).bounds
        cx, cy = to_px_arr(np.array([x0, x1, x1, x0]), np.array([y0, y0, y1, y1]))
        c0, c1 = int(max(0, np.floor(min(cx)))), int(min(W, np.ceil(max(cx))))
        r0, r1 = int(max(0, np.floor(min(cy)))), int(min(H, np.ceil(max(cy))))
        if c1 - c0 < 8 or r1 - r0 < 8:
            continue
        hole = _raster_local(piece, to_px_arr, c0, r0, c1 - c0, r1 - r0)
        if not hole.any():
            continue
        if arr is None:
            arr = np.asarray(img.convert("RGB")).copy()
        wet = _raster_local(water, to_px_arr, c0, r0, c1 - c0, r1 - r0)
        keep = None
        if shade is not None:
            zone = _raster_local(shade[0], to_px_arr, c0, r0, c1 - c0, r1 - r0)
            core = _raster_local(shade[1], to_px_arr, c0, r0, c1 - c0, r1 - r0)
            keep = bridges.photo_shadow(arr[r0:r1, c0:c1], hole & zone, wet, core)
            kept += int(keep.sum())
        arr[r0:r1, c0:c1] = bridges.paint_out_decks(arr[r0:r1, c0:c1], hole, wet, keep=keep,
                                                           core=core if keep is not None else None)
        total += int(hole.sum()) - (int(keep.sum()) if keep is not None else 0)
    if arr is not None and total:
        ground["ground"] = Image.fromarray(arr)
    if kept:
        print(f"  bridge deck ground: {kept:,} px of photo shadow kept in the margin", flush=True)
    qa = {"bridge_deck_ground_px": total}
    if shade is not None:
        qa["bridge_deck_shadow_kept_px"] = kept
    return qa


def _raster_local(geom, to_px_arr, c0, r0, w, h):
    """Boolean (h, w) mask of local-m polygons in the texture crop whose
    top-left pixel is (c0, r0)."""
    m = Image.new("L", (w, h), 0)
    if geom is None or geom.is_empty:
        return np.zeros((h, w), bool)
    d = ImageDraw.Draw(m)
    for pg in getattr(geom, "geoms", [geom]):
        if pg.geom_type != "Polygon" or pg.is_empty:
            continue
        for k, ring in enumerate([pg.exterior, *pg.interiors]):
            c = np.asarray(ring.coords)
            x, y = to_px_arr(c[:, 0], c[:, 1])
            d.polygon(list(zip((np.asarray(x) - c0).tolist(), (np.asarray(y) - r0).tolist())),
                      fill=255 if k == 0 else 0)
    return np.asarray(m) > 0


def attach_facades(cfg, frame, buildings):
    """With "facades": "opa" in the config, give each footprint a compact
    façade from its property record (pixelphilly.facades; data from
    scripts/04f_fetch_opa.py). Footprints with no record keep today's plain
    walls, unless "facades_unmatched": "default" gives them a typology
    default. Without the option nothing changes (scenes byte-identical).
    "facade_eras": true adds era styles, palettes and bands (facades.era_of;
    docs/building_age_plan.md, Phase A). Returns QA counts (join method,
    styles, materials; eras when on)."""
    if cfg.get("facades") != "opa":
        return {}
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union

    from pixelphilly import facades
    from pixelphilly.opa import assert_no_pii

    opa = json.loads((RAW / f"{cfg['name']}_opa.geojson").read_text())
    pwd = json.loads((RAW / f"{cfg['name']}_pwd_parcels.json").read_text())
    assert_no_pii(opa)
    assert_no_pii(pwd)
    rows = []
    for f in opa["features"]:
        if not f.get("geometry"):
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        e, n = frame.to_local([lon], [lat])
        rows.append({**f["properties"], "_pt": Point(float(e[0]), float(n[0]))})
    pwd_map = {str(r["parcelid"]): str(r["brt_id"]) for r in pwd["rows"] if r.get("brt_id")}
    fps = []
    for b in buildings:
        geom = unary_union([Polygon(p[0], p[1:]) for p in b["polys"]]).buffer(0)
        fps.append({"id": b["id"], "parcel_id_num": b.get("parcel_id_num"), "address": b.get("address"), "geom": geom})
    matches = facades.join(fps, rows, pwd_map)
    default = cfg.get("facades_unmatched") == "default"
    osm_items = load_osm(cfg, frame)
    osm = facades.osm_index(osm_items) if osm_items else None  # spatial index: regions have ~10^5 footprints
    streets = load_streets(cfg, frame)
    from shapely.strtree import STRtree

    street_tree = STRtree(streets) if streets else None
    eras = bool(cfg.get("facade_eras"))
    slope_codes = set(cfg.get("front_slopes") or ())
    slope_qa = Counter()
    how, styles, materials, colors = Counter(), Counter(), Counter(), Counter()
    era_counts, era_styles, era_est = Counter(), Counter(), Counter()
    n_osm = n_front = 0
    for b, fp in zip(buildings, fps):
        rec, method = matches[fp["id"]]
        how[method or "unmatched"] += 1
        if rec is None and not default:
            continue
        osm_tags = facades.osm_match(fp["geom"], osm) if osm else {}
        style = facades.style_of(rec, b["h"], eras=eras) if rec else None
        front = []
        # Porch and storefront bands, and the era option's pent eave, go on
        # street-facing walls only
        front_styles = ("row_porch", "mixed_storefront") + (("row_old",) if eras else ())
        if street_tree is not None and style in front_styles:
            near = [streets[i] for i in street_tree.query(fp["geom"].buffer(facades.FRONT_RAY_M + 5))]
            front = facades.front_dirs(fp["geom"], near)
        spec = facades.facade_spec(rec, b["h"], fp["geom"], b["id"], osm=osm_tags, front=front, eras=eras)
        b["facade"] = facades.compact(spec)
        # Front slopes (Phase B): the OPA codes in "front_slopes" whose
        # street wall can be found. The cut itself waits until after the
        # LiDAR shapes the building (add_front_slopes); the key is private
        # (colored() doesn't write it)
        if slope_codes and rec and rec.get("building_code_description_new") in slope_codes:
            slope_qa["candidates"] += 1
            if street_tree is not None:
                sf = front or facades.front_dirs(
                    fp["geom"], [streets[i] for i in street_tree.query(fp["geom"].buffer(facades.FRONT_RAY_M + 5))])
                if sf:
                    b["_front_slope"] = (sf[0], fp["geom"])
                    slope_qa["street_wall_found"] += 1
        if osm_items:
            b["_facade_args"] = (rec, fp["geom"], front, osm_tags, osm, eras)  # LiDAR parts check OSM parts
        if eras:
            era_counts[spec["era"]] += 1
            era_styles[f"{spec['era']}/{spec['style']}"] += 1
            era_est[str((rec or {}).get("year_built_estimate") or "").strip().upper() == "Y"] += 1
        styles[spec["style"]] += 1
        materials[spec["material"]] += 1
        colors[spec["color_source"]] += 1
        n_osm += bool(osm_tags)
        n_front += bool(front)
    total = len(buildings)
    print(f"  facades: {total - how['unmatched']:,}/{total:,} footprints matched ({dict(how)}); "
          f"styles {dict(styles.most_common())}; colour {dict(colors)}; OSM tags on {n_osm}; "
          f"street fronts on {n_front}", flush=True)
    return {"facade_join": dict(how), "facade_match_rate": round((total - how["unmatched"]) / max(total, 1), 3),
            "facade_styles": dict(styles.most_common()), "facade_materials": dict(materials.most_common()),
            "facade_colour_source": dict(colors), "facade_osm_footprints": n_osm,
            "facade_osm_items": len(osm_items), "facade_street_fronts": n_front,
            "facade_unmatched": "typology default" if default else "plain walls (no facade)",
            **({"front_slope_candidates": slope_qa["candidates"],
                "front_slope_street_wall_found": slope_qa["street_wall_found"]} if slope_codes else {}),
            **({"facade_eras": dict(era_counts.most_common()), "facade_era_styles": dict(era_styles.most_common()),
                "facade_era_year_estimated_share": round(era_est[True] / max(sum(era_est.values()), 1), 3)}
               if eras else {})}


def load_osm(cfg, frame):
    """OSM building and building:part shapes with colour or material tags,
    in local m (data/raw/<area>_osm.json from 04g_fetch_osm.py), or []."""
    from shapely.geometry import Polygon
    from shapely.ops import polygonize, unary_union

    path = RAW / f"{cfg['name']}_osm.json"
    if not path.exists():
        return []
    items = []
    for el in json.loads(path.read_text())["elements"]:
        tags = el.get("tags") or {}
        if not (tags.get("building:colour") or tags.get("building:material")):
            continue
        rings = []
        if el["type"] == "way" and el.get("geometry"):
            rings = [el["geometry"]]
        elif el["type"] == "relation":
            rings = [m["geometry"] for m in el.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        polys = []
        for ring in rings:
            e, n = frame.to_local([p["lon"] for p in ring], [p["lat"] for p in ring])
            pts = list(zip(e, n))
            if len(pts) >= 4 and pts[0] == pts[-1]:
                polys.append(Polygon(pts).buffer(0))
            elif len(pts) >= 2:  # relation outer ways in pieces
                from shapely.geometry import LineString

                polys.append(LineString(pts))
        lines = [p for p in polys if p.geom_type == "LineString"]
        polys = [p for p in polys if p.geom_type != "LineString"] + list(polygonize(unary_union(lines)) if lines else [])
        geom = unary_union(polys) if polys else None
        if geom is not None and not geom.is_empty and geom.area > 1:
            items.append({"geom": geom, "tags": tags, "part": "building:part" in tags})
    return items


def load_streets(cfg, frame):
    """All street centerlines in local m (data/raw/<area>_streets.geojson from
    04h_fetch_streets.py), or [] (then porch and storefront bands go on every wall)."""
    from shapely.geometry import LineString, shape

    path = RAW / f"{cfg['name']}_streets.geojson"
    if not path.exists():
        return []
    out = []
    for f in json.loads(path.read_text())["features"]:
        if not f.get("geometry"):
            continue
        g = shape(f["geometry"])
        for line in getattr(g, "geoms", [g]):
            lon, lat = np.asarray(line.coords).T[:2]
            e, n = frame.to_local(lon, lat)
            out.append(LineString(np.column_stack([e, n])))
    return out


def part_facade(b, part):
    """A LiDAR part's façade: its building's, unless an OSM building:part (or
    the building) gives this part a different colour or material (a
    tower's dark top)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    from pixelphilly import facades

    if "_facade_args" not in b:
        return b.get("facade")
    rec, geom, front, osm, items, eras = b["_facade_args"]
    pg = unary_union([Polygon(p[0], p[1:]) for p in part["polys"]]).buffer(0)
    m = facades.osm_match(pg, items)
    if not m or m == osm:
        return b["facade"]
    return facades.compact(facades.facade_spec(rec, b["h"], geom, b["id"], osm=m, front=front, eras=eras))


def load_lidar_grid(cfg, frame):
    """(dsm, ground, origin, struct) for the area: the cached grid
    (data/processed/<area>_lidar_grid.npz), or gridded from the LAS tiles
    and cached."""
    from pixelphilly import lidar

    name = cfg["name"]
    _, region = lidar.lidar_region_local(cfg)
    cache = PROCESSED / f"{name}_lidar_grid.npz"
    z = np.load(cache) if cache.exists() else None
    if z is not None and "struct" in z:
        return z["dsm"], z["ground"], tuple(z["origin"]), z["struct"]
    # Grids cached before structures existed lack the class-1 grid
    if z is not None:
        print(f"  {cache.name} has no class-1 structure grid: regridding from LAS", flush=True)
    tiles = (RAW / "lidar" / f"{name}_tiles.txt").read_text().split()
    dsm, ground, origin, struct = lidar.dsm_from_las([RAW / "lidar" / t for t in tiles], frame, region.bounds,
                                                     lidar.RES_M, with_struct=True)
    np.savez_compressed(cache, dsm=dsm, ground=ground, origin=np.array(origin), struct=struct)
    return dsm, ground, origin, struct


_WOODS = {}


def woods_for(cfg, frame, buildings):
    """(weight grid, origin, block m) of leaf-off woods for the area
    (pixelphilly.lawns.woods_grid), from the LiDAR grid with building
    footprints (+1 m) left out. Computed once per area."""
    from rasterio.features import rasterize
    from shapely.geometry import Polygon

    from pixelphilly import lawns, lidar

    if cfg["name"] in _WOODS:
        return _WOODS[cfg["name"]]
    dsm, ground, origin, _ = load_lidar_grid(cfg, frame)
    shapes = []
    for b in buildings:
        for rings in b["polys"]:
            g = Polygon(rings[0], rings[1:])
            if g.is_valid and not g.is_empty:
                shapes.append((g.buffer(1.0), 1))
    tr = lidar._transform(origin, lidar.RES_M)
    bmask = rasterize(shapes, out_shape=dsm.shape, transform=tr, fill=0, dtype="uint8").astype(bool) if shapes \
        else np.zeros(dsm.shape, bool)
    with np.errstate(invalid="ignore"):
        h = np.where(bmask, np.nan, dsm - ground).astype(np.float32)
    del bmask
    forest = cfg.get("lawn_woods_mode") == "forest"
    w, block = lawns.woods_grid(h, lidar.RES_M, feather_m=lawns.WOODS_FEATHER_M if forest else 0.0)
    _WOODS[cfg["name"]] = (w, origin, block)
    return _WOODS[cfg["name"]]


def _grid_trees(dsm, ground, origin, buildings, crop=None):
    """Treetops (lawns.canopy_trees) from a LiDAR grid, optionally cropped
    to a local-meter box (minx, miny, maxx, maxy), with building footprints
    (+1 m) left out."""
    from rasterio.features import rasterize
    from shapely.geometry import Polygon

    from pixelphilly import lawns, lidar

    res = lidar.RES_M
    if crop is not None:
        c0 = max(0, int((crop[0] - origin[0]) / res)); c1 = min(dsm.shape[1], int((crop[2] - origin[0]) / res) + 1)
        r0 = max(0, int((origin[1] - crop[3]) / res)); r1 = min(dsm.shape[0], int((origin[1] - crop[1]) / res) + 1)
        if c0 >= c1 or r0 >= r1:
            return []
        dsm, ground = dsm[r0:r1, c0:c1], ground[r0:r1, c0:c1]
        origin = (origin[0] + c0 * res, origin[1] - r0 * res)
    shapes = [(Polygon(r[0], r[1:]).buffer(1.0), 1) for b in buildings for r in b["polys"]
              if Polygon(r[0], r[1:]).is_valid]
    bmask = rasterize(shapes, out_shape=dsm.shape, transform=lidar._transform(origin, res), fill=0,
                      dtype="uint8").astype(bool) if shapes else np.zeros(dsm.shape, bool)
    with np.errstate(invalid="ignore"):
        h = np.where(bmask, np.nan, dsm - ground).astype(np.float32)
    w, block = lawns.woods_grid(h, res)
    return lawns.canopy_trees(h, res, origin, w, block)


def woods_trees(cfg, frame, buildings, trees):
    """With "woods_trees": true (Nov. 3): add a stylized canopy (the
    street-tree geometry) at LiDAR treetops in woods, pixelphilly.lawns
    .canopy_trees. Frames reach past the area's own LiDAR box, so treetops
    there come from other regions' cached grids (same projection origin,
    same local meters; lawns.merge_canopy_trees). Returns trees plus the
    added ones."""
    if cfg.get("woods_trees") not in (True, "lidar"):
        return trees
    import shapely

    from pixelphilly import lawns, lidar
    from pixelphilly.lidar_tiles import grid_valid
    from pixelphilly.projection import local_frame, render_ground_polygon
    from pixelphilly.region_runner import CITY_REGIONS

    dsm, ground, origin, _ = load_lidar_grid(cfg, frame)
    own = _grid_trees(dsm, ground, origin, buildings)
    del dsm, ground
    _, own_box = lidar.lidar_region_local(cfg)
    extent = shapely.transform(render_ground_polygon(cfg),
                               lambda c: np.column_stack(frame.to_local(c[:, 0], c[:, 1])))
    neighbors, used = [], []
    for other in CITY_REGIONS:
        path = PROCESSED / f"{other}_lidar_grid.npz"
        if other == cfg["name"] or not (REPO_ROOT / "config" / f"{other}.json").exists() or not grid_valid(path):
            continue
        ocfg = load_config(other)
        lf = local_frame(ocfg)
        if abs(lf.lon0 - frame.lon0) > 1e-9 or abs(lf.lat0 - frame.lat0) > 1e-9:
            continue
        _, obox = lidar.lidar_region_local(ocfg)
        need = obox.intersection(extent).difference(own_box)
        if need.is_empty or need.area < 100:
            continue
        z = np.load(path)
        crop = need.buffer(60.0).bounds
        neighbors.append(_grid_trees(z["dsm"], z["ground"], tuple(z["origin"]), buildings, crop))
        used.append(other)
        del z
    merged = lawns.merge_canopy_trees(own, own_box, neighbors, extent)
    added = [[e, n, r] for e, n, r in merged]
    print(f"  woods trees: {len(added):,} canopies at LiDAR treetops ({len(own):,} own, "
          f"{len(added) - len(own):,} from {', '.join(used) or 'no neighbors'})", flush=True)
    return trees + added


def texture_local(ground, xs, ys):
    """Local (e, n) meters of ground-texture pixel centers. The texture is
    Web Mercator; over a render tile local meters are a smooth function of
    its pixels, so a quadratic fitted to to_px_arr samples inverts it."""
    e0, n0, e1, n1 = ground["extent_m"]
    ee, nn = np.meshgrid(np.linspace(e0, e1, 25), np.linspace(n0, n1, 25))
    ee, nn = ee.ravel(), nn.ravel()
    px, py = ground["to_px_arr"](ee, nn)
    px, py = np.asarray(px, float), np.asarray(py, float)
    s = max(px.max() - px.min(), py.max() - py.min(), 1.0)

    def terms(x, y):
        x, y = x / s, y / s
        return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=-1)

    A = terms(px, py)
    ce, *_ = np.linalg.lstsq(A, ee, rcond=None)
    cn, *_ = np.linalg.lstsq(A, nn, rcond=None)
    err = float(np.max(np.hypot(A @ ce - ee, A @ cn - nn)))
    if err > 0.25:
        raise RuntimeError(f"texture -> local fit is off by {err:.2f} m (limit 0.25 m)")
    T = terms(np.asarray(xs, float) + 0.5, np.asarray(ys, float) + 0.5)
    return T @ ce, T @ cn


def vessel_hulls(cfg, frame, region, struct, ground, origin):
    """(parts, report) for the reviewed vessels inside this area's LiDAR
    region: parts {"id": "v<vessel id>-<k>", "h", "polys"} in local m;
    report one entry per vessel (id, kind, poly, h_top, h_source, measured,
    parts). base "ground" (a hull in a dry dock) stands on the surrounding
    ground; others on the water level."""
    import shapely

    from pixelphilly import lidar, vessels

    if not cfg.get("vessels"):
        return [], []  # opt-in per area config: Old City and other scenes stay byte-identical
    data = json.loads(vessels.VESSELS.read_text()) if vessels.VESSELS.exists() else {}
    defaults = data.get("kind_defaults_m", {})
    parts, report = [], []
    for v in vessels.hulls():
        poly = shapely.transform(v["polygon"], lambda c: np.column_stack(frame.to_local(c[:, 0], c[:, 1])))
        if poly.is_empty or not region.contains(poly.centroid):
            continue
        base = WATER_LEVEL_M
        if v.get("base") == "ground":
            b = lidar.footprint_base(poly, ground, origin, lidar.RES_M)
            base = WATER_LEVEL_M if b is None else b
        default_h = float(defaults.get(v["kind"], v["h"]))
        vp, measured = vessels.vessel_parts(poly, struct, origin, lidar.RES_M, water_level=base, default_h=default_h)
        vid = v["id"].replace("-", "")
        for k, part in enumerate(vp):
            parts.append({"id": f"v{vid}-{k}", "h": round(float(part["h"]), 2), "polys": part["polys"]})
        report.append({"id": v["id"], "kind": v["kind"], "poly": poly, "measured": measured,
                       "h_top": round(max(float(p["h"]) for p in vp), 1),
                       "h_source": "lidar (2022)" if measured else "default (assumed by kind)", "parts": len(vp)})
    return parts, report


def lidar_shaped(cfg, frame, buildings):
    """Replace buildings inside the LiDAR region with stepped parts
    (pixelphilly.lidar). Each part keeps the building id with a suffix and is
    colored from the aerial under it, so a dark tower top and a light base
    stay distinct. Buildings outside the region, or without LiDAR coverage,
    keep their single height. The height grid is cached per area."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    from pixelphilly import lidar

    name = cfg["name"]
    _, region = lidar.lidar_region_local(cfg)
    dsm, ground, origin, struct = load_lidar_grid(cfg, frame)
    import time

    out, shaped, fallback, n_parts, n_terrace, stadiums = [], 0, 0, 0, 0, []
    from pixelphilly import reviewed

    excluded, stadiums_excluded = reviewed.load(reviewed.STADIUM_EXCLUSIONS), []
    from pixelphilly import roofs

    roof_fit = cfg.get("roof_fit") == "lidar"
    fit_qa, fit_kinds, fit_refused = Counter(), Counter(), Counter()
    t0 = time.monotonic()
    for i, b in enumerate(buildings):
        if i and i % 5000 == 0:  # downtown has ~70,000 footprints
            print(f"  lidar shapes: {i:,}/{len(buildings):,} footprints, {time.monotonic() - t0:.0f} s", flush=True)
        fp = unary_union([Polygon(p[0], p[1:]) for p in b["polys"]]).buffer(0)
        # Reviewed height overrides keep their single height
        if fp.is_empty or not region.contains(fp.centroid) or b.get("height_override"):
            out.append(b)
            continue
        base = lidar.footprint_base(fp, ground, origin, lidar.RES_M)
        # Fitted gables and hips ("roof_fit": "lidar"; docs/building_age_plan.md,
        # Phase C): pitched roofs on simple footprints get one part with a
        # sloped roof instead of flat tiers. Refusals keep the tiers
        if roof_fit and base is not None:
            pitch = roofs.roof_pitch(fp, dsm, ground, origin, lidar.RES_M)
            if pitch and pitch["cls"] == "pitched":
                fit_qa["pitched"] += 1
                model = roofs.roof_model(fp, dsm, ground, origin, lidar.RES_M, base=base, reasons=fit_refused)
                if model is not None:
                    fit_qa["fitted"] += 1
                    fit_kinds[model["kind"]] += 1
                    keep = {k: v for k, v in b.items() if k in ("facade",)}
                    out.append(roofs.roof3d_building({"id": b["id"], "h": b["h"], **keep}, fp, model))
                    shaped += 1
                    n_parts += 1
                    continue
        parts = None if base is None else lidar.building_parts(fp, dsm, origin, lidar.RES_M, base=base,
                                                                ceiling=b.get("ceiling_m"),
                                                                typical=b.get("typical_m"))
        if not parts:
            out.append(b)
            fallback += 1
            continue
        shaped += 1
        # Seating rows skip the brick wall tint (colored(); not written to the
        # scene). Stadium stands only: elsewhere stepped roofs look like rows
        # Reviewed non-stadiums (config/stadium_exclusions.json) keep ordinary walls
        if reviewed.stadium_excluded(b["id"], excluded):
            terraces = set()
            if lidar.stand_terraces(fp, parts):
                stadiums_excluded.append(b["id"])
        else:
            terraces = lidar.stand_terraces(fp, parts)
        for k, part in enumerate(parts):
            out.append({"id": f"{b['id']}-{k}", "h": part["h"], "polys": part["polys"], "terrace": k in terraces,
                        **({"_front_slope": b["_front_slope"]} if "_front_slope" in b else {}),
                        # LiDAR parts keep their building's façade (floors line up across
                        # parts), unless OSM tags this part differently
                        **({"facade": part_facade(b, part)} if "facade" in b else {})})
            n_parts += 1
        n_terrace += len(terraces)
        if terraces:
            stadiums.append(b["id"])
    print(f"  lidar shapes: {shaped:,} shaped into {n_parts:,} parts in {time.monotonic() - t0:.0f} s", flush=True)

    # Ships, cranes and container stacks have no footprint; the class-1 grid
    # sees them (pixelphilly.lidar.structures). Ids s<region>-<part>; the
    # flag (not written to the scene) skips the brick tint in colored()
    t0 = time.monotonic()
    fps = [unary_union([Polygon(p[0], p[1:]) for p in b["polys"]]).buffer(0) for b in buildings]
    highways = highway_mask(cfg, frame)
    rails = rail_mask(cfg, frame)
    # Elevated decks (Nov. 9, the Walt Whitman's "buildings on the roadway"):
    # OSM motorway and trunk bridge ways at full deck width, for the DRPA
    # spans that City centerlines don't cover (pixelphilly.bridges)
    from pixelphilly import bridges

    decks = bridges.deck_corridors_for(cfg, frame) if cfg.get("bridge_decks") else []
    if decks:
        out, deck_parts = bridges.drop_deck_parts(out, decks)
        for b in deck_parts:
            c = Polygon(b["polys"][0][0]).centroid
            lon, lat = frame.to_wgs84(c.x, c.y)
            print(f"  deck part dropped: {b['id']} h {b['h']:.1f} m at {float(lon):.5f},{float(lat):.5f}", flush=True)
    # Reviewed part caps (config/part_caps.json): roof parts the LiDAR
    # shaped from objects the 2024 aerial shows aren't buildings (cranes)
    from pixelphilly import reviewed as _reviewed

    caps = {k: e for k, e in _reviewed.load(_reviewed.PART_CAPS).items() if e.get("area") == name}
    capped = {}
    if caps:
        heights = {b["id"]: b["h"] for b in out}
        out, capped = _reviewed.drop_capped_parts(
            out, caps, lambda lon, lat: tuple(float(v) for v in frame.to_local(lon, lat)))
        for k, ids in capped.items():
            for i in ids:
                print(f"  part capped (reviewed {k}): {i} h {heights[i]:.1f} m", flush=True)
    if highways is None:
        print(f"  WARNING: no data/raw/{name}_highways.geojson (scripts/04d_fetch_highways.py): "
              "structures run without the highway mask, so elevated expressway decks can come through",
              flush=True)
    s_parts = lidar.structures(struct, ground, origin, lidar.RES_M, fps, water_level=WATER_LEVEL_M,
                               exclude=(highways or []) + (rails or []) + decks)
    found = len({p["region"] for p in s_parts})
    s_parts, dropped_photo = photo_check(cfg, frame, s_parts)
    # Reviewed exclusions (config/structure_exclusions.json): objects the
    # 2022 LiDAR saw that the 2024 aerial shows gone but the photo check kept
    from pixelphilly import reviewed

    s_parts, dropped_reviewed = reviewed.drop_excluded_structures(
        s_parts, reviewed.load(reviewed.STRUCTURE_EXCLUSIONS),
        lambda lon, lat: tuple(float(v) for v in frame.to_local(lon, lat)))
    for k in dropped_reviewed:
        print(f"  structure dropped (reviewed exclusion {k})", flush=True)
    # Reviewed vessels (config/vessels.json, traced from the 2024 aerial):
    # one whole hull each at the water level, LiDAR-shaped where the 2022
    # LiDAR saw the same hull, else a flat hull at its kind's default
    # height; the LiDAR fragments under a hull give way (pixelphilly.vessels)
    from pixelphilly import vessels

    v_parts, v_report = vessel_hulls(cfg, frame, region, struct, ground, origin)
    if v_parts:
        s_parts, dropped_frag = vessels.drop_fragments(s_parts, [v["poly"] for v in v_report])
        print(f"  vessels: {len(v_report)} hulls ({sum(v['measured'] for v in v_report)} LiDAR-shaped), "
              f"{dropped_frag} LiDAR structure regions replaced", flush=True)
    # Renumber the kept regions so ids stay s0, s1, ...
    renum = {k: i for i, k in enumerate(sorted({p["region"] for p in s_parts}))}
    s_parts = [{**p, "region": renum[p["region"]]} for p in s_parts]
    n_regions = len(renum)
    masked_m2 = unary_union(highways).intersection(region).area if highways else 0.0
    s_area, per_region = 0.0, Counter()
    for part in s_parts:
        k = part["region"]
        out.append({"id": f"s{k}-{per_region[k]}", "h": part["h"], "polys": part["polys"], "structure": True})
        per_region[k] += 1
        s_area += sum(Polygon(p[0], p[1:]).area for p in part["polys"])
    for part in v_parts:
        out.append({"id": part["id"], "h": part["h"], "polys": part["polys"], "structure": True})
    print(f"  lidar structures: {found:,} found, {dropped_photo:,} dropped (2024 photo shows nothing), "
          f"{n_regions:,} kept as {len(s_parts):,} parts in {time.monotonic() - t0:.0f} s", flush=True)
    if roof_fit:
        print(f"  fitted roofs: {fit_qa['fitted']:,} of {fit_qa['pitched']:,} pitched footprints "
              f"{dict(fit_kinds.most_common())}; refused {dict(fit_refused.most_common())}", flush=True)
    return out, {**({"roof_fit_pitched": fit_qa["pitched"], "roof_fit_fitted": fit_qa["fitted"],
                     "roof_fit_kinds": dict(fit_kinds.most_common()),
                     "roof_fit_refused": dict(fit_refused.most_common())} if roof_fit else {}),
                 "lidar_buildings_shaped": shaped, "lidar_fallback_single_height": fallback,
                 "lidar_parts": n_parts, "lidar_terrace_parts": n_terrace, "lidar_stadiums": stadiums,
                 **({"lidar_stadiums_excluded": stadiums_excluded} if stadiums_excluded else {}),
                 "lidar_structures": n_regions, "lidar_structure_parts": len(s_parts),
                 "lidar_structure_area_m2": round(s_area, 1), "lidar_structures_dropped_photo": dropped_photo,
                 **({"lidar_structures_dropped_reviewed": dropped_reviewed} if dropped_reviewed else {}),
                 **({"lidar_parts_capped_reviewed": capped} if capped else {}),
                 "lidar_highway_mask": highways is not None, "lidar_highway_masked_m2": round(masked_m2, 1),
                 "lidar_rail_mask": rails is not None,
                 **({"bridge_deck_corridors": len(decks), "bridge_deck_parts_dropped": [b["id"] for b in deck_parts]}
                    if decks else {}),
                 **({"vessels": [{k: v[k] for k in ("id", "kind", "h_top", "h_source", "parts")} for v in v_report]}
                    if v_report else {}),
                 "lidar_margin_m": lidar.LIDAR_MARGIN_M}



def add_bridge_towers(cfg, frame, buildings):
    """Append the suspension-bridge tower legs (pixelphilly.bridges.tower_legs;
    "bridge_towers": true) and return their QA. Called after lidar_shaped, so
    the deck-part drop and the reviewed part caps, which run inside it, can't
    remove a leg. Each leg carries fixed_color: colored() uses the paint color
    instead of the aerial, which sees only the tower top."""
    from pixelphilly import bridges

    legs = bridges.tower_legs_for(cfg, frame)
    for b in legs:
        print(f"  bridge tower leg: {b['id']} h {b['h']} m", flush=True)
    buildings.extend(legs)
    return {"bridge_tower_legs": len(legs)} if legs else {}


def add_bridge_structures(cfg, frame, buildings, tubes, structures=None):
    """Append the suspension-bridge structures (pixelphilly.bridges
    .suspension_structures_for; "bridge_structures": true): raised deck and
    approach segments, lane lines, piers, anchorages and crossbeams to
    `buildings`, cables, hangers, truss and bracing to `tubes`. Called after
    lidar_shaped, like add_bridge_towers, so the deck-part drop and the part
    caps can't remove them. The tower legs come from add_bridge_towers and
    are not repeated. structures: a precomputed result (tests). Returns QA."""
    from pixelphilly import bridges

    st = structures if structures is not None else bridges.suspension_structures_cached(cfg, frame)
    if not st["buildings"] and not st["tubes"]:
        return {}
    qa = {}
    for eid, info in st.get("qa", {}).items():
        nb = sum(1 for b in st["buildings"] if b["id"].startswith(f"bridge-{eid}-"))
        nt = sum(1 for t in st["tubes"] if t["id"].startswith(f"bridge-{eid}-"))
        print(f"  bridge structure: {eid} buildings {nb} tubes {nt}", flush=True)
        qa[eid] = {"buildings": nb, "tubes": nt,
                   **{k: info[k] for k in ("deck_top_m", "segments", "floating", "approach") if k in info}}
    buildings.extend(st["buildings"])
    tubes.extend(st["tubes"])
    return {"bridge_structures": qa}

def add_landmarks(cfg, frame, buildings, tubes, qa):
    """The hand-modeled landmarks (pixelphilly.landmarks3d; "landmarks3d":
    [slugs]): remove the parts each model replaces from `buildings`, add its
    prisms and tubes, and return its colored triangles for the scene's
    roof_facets. Called after the bridge structures and before
    add_front_slopes (the models carry no facade, so it leaves them alone).
    Adds QA to `qa`. Without the flag: nothing, and an empty list."""
    if not cfg.get("landmarks3d"):
        return []
    from pixelphilly import landmarks3d

    facets, lm_qa = landmarks3d.add_landmarks(cfg, frame, buildings, tubes)
    qa.update(lm_qa)
    return facets


def landmark_ground(cfg, frame, ground):
    """Paint the landmarks' field markings into the ground texture
    (pixelphilly.landmarks3d.paint_ground). QA; {} without the flag."""
    if not cfg.get("landmarks3d"):
        return {}
    from pixelphilly import landmarks3d

    return landmarks3d.paint_ground(cfg, frame, ground)


def colored(buildings, ground, cfg, cache=None):
    """Attach wall colors from the ground mosaic. With a cache (tiled areas),
    each building is colored once, so it looks the same in every tile."""
    out = []
    for b in buildings:
        if cache is not None and b["id"] in cache:
            color, roof = cache[b["id"]]
        elif b.get("fixed_color"):
            # Bridge tower legs: published paint color for walls and roof
            # (fixed_color is not written to the scene)
            color = roof = list(b["fixed_color"])
            if cache is not None:
                cache[b["id"]] = (color, roof)
        else:
            # The two pieces of a front-slope cut take the whole footprint's
            # color (_color_polys), so the cut doesn't change the walls
            roof = mean_color(ground["mosaic_arr"], b.get("_color_polys", b["polys"]), ground["to_px"]) or [150, 140, 130]
            color = wall_color(roof, b["h"], cfg.get("wall_tint"), terrace=b.get("terrace", False),
                               structure=b.get("structure", False))
            if cache is not None:
                cache[b["id"]] = (color, roof)
        facade = b.get("facade")
        if facade and facade.get("u"):
            # Tall "MASONRY" with no OSM colour: its own aerial colour, untinted
            # (pale stone stays pale; facades.facade_spec)
            facade = {**{k: v for k, v in facade.items() if k != "u"}, "w": list(roof)}
        # z0 (raised base) and roof_rgb (flat top color) are bridge-deck
        # options read by render/render.js; written only when set, so other
        # scenes stay byte-identical
        out.append({"id": b["id"], "h": b["h"], "color": color, "polys": b["polys"],
                    **({"facade": facade} if facade else {}),
                    **({"z0": b["z0"]} if b.get("z0") else {}),
                    **({"roof_rgb": list(b["roof_rgb"])} if b.get("roof_rgb") else {}),
                    # Fitted gables and hips ("roof_fit": "lidar"; pixelphilly.roofs.roof3d_building)
                    **({"roof3d": b["roof3d"]} if b.get("roof3d") else {})})
    return out


def add_front_slopes(cfg, buildings):
    """Cut the marked buildings (attach_facades, "front_slopes" in the
    config) into a full-height main block and a lower street-side strip,
    with a shingled slope over the strip (pixelphilly.roofs; docs/
    building_age_plan.md, Phase B). Runs after the LiDAR shapes, so a
    stepped building's parts are cut one by one, and only along walls on
    the building's outline. Returns (buildings, facets, QA). Without the
    option, nothing changes."""
    if not cfg.get("front_slopes"):
        return buildings, [], {}
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    from pixelphilly import roofs

    out, facets, qa, refused = [], [], Counter(), Counter()
    for b in buildings:
        mark = b.pop("_front_slope", None)
        if mark is None:
            out.append(b)
            continue
        qa["parts_marked"] += 1
        direction, outline = mark
        poly = unary_union([Polygon(p[0], p[1:]) for p in b["polys"]]).buffer(0)
        fs = None if b.get("z0") else roofs.front_slope(poly, b["h"], direction, b["id"], outer=outline,
                                                        reasons=refused)
        if fs is None:
            out.append(b)
            continue
        qa["parts_cut"] += 1
        # The strip's id keeps the footprint's objectid first, as
        # pixelphilly.qa_scan.footprint_id expects: 5608 -> 5608-f,
        # LiDAR part 5902-0 -> 5902-f0
        sid = str(b["id"]).replace("-", "-f", 1) if "-" in str(b["id"]) else f"{b['id']}-f"
        rest = {k: v for k, v in b.items() if k not in ("id", "h", "polys")}
        out.append({**rest, "id": b["id"], "h": b["h"], "polys": roofs.to_polys(fs["main"]),
                    "_color_polys": b["polys"]})
        out.append({**rest, "id": sid, "h": round(fs["strip_h"], 2), "polys": roofs.to_polys(fs["strip"]),
                    "_color_polys": b["polys"]})
        facets.append(roofs.facet_record(fs))
    print(f"  front slopes: {qa['parts_cut']:,} of {qa['parts_marked']:,} marked parts cut", flush=True)
    return out, facets, {"front_slope_parts_marked": qa["parts_marked"], "front_slope_parts_cut": qa["parts_cut"],
                         "front_slope_refused": dict(refused.most_common())}


def facets_in_reach(facets, reach):
    """The front slopes whose triangles meet one render tile's reach."""
    from shapely.geometry import MultiPoint

    return [f for f in facets if MultiPoint([p[:2] for t in f["t"] for p in t]).intersects(reach)]


def tubes_in_reach(tubes, reach):
    """The tubes (cables, hangers) to write into one render tile's scene:
    those whose bounding box, in local meters, meets the tile's reach. A
    bbox test can include a tube that just misses the reach; the renderer
    clips it, and missing a cable in one tile would be worse."""
    from shapely.geometry import box

    out = []
    for t in tubes:
        e = [p[0] for p in t["pts"]]
        n = [p[1] for p in t["pts"]]
        if box(min(e) - t["r"], min(n) - t["r"], max(e) + t["r"], max(n) + t["r"]).intersects(reach):
            out.append(t)
    return out


def load_trees(cfg, frame):
    raw_trees = json.loads((RAW / f"{cfg['name']}_trees.geojson").read_text())
    tlon, tlat, tr = [], [], []
    for feat in raw_trees["features"]:
        if not feat.get("geometry"):
            continue
        lon, lat = feat["geometry"]["coordinates"][:2]
        tlon.append(lon)
        tlat.append(lat)
        tr.append(tree_radius_m(feat["properties"].get("tree_dbh")))
    te, tn = frame.to_local(tlon, tlat)
    return [[round(e, 2), round(n, 2), round(r, 2)] for e, n, r in zip(te, tn, tr)]


def camera_params(cfg, cam):
    """Camera placement for three.js. The camera sits `camera_distance_m`
    back along the view direction with a far plane at twice that. 3 km is
    plenty for a 1 km neighborhood, but a 7 km area needs more: at 3 km the
    far edge of downtown fell past the far plane and was cut off."""
    return cam.three_js_params(cfg.get("camera_distance_m", 3000.0))


def scene_dict(cfg, frame, cam, frames, ground, ground_rel, buildings, trees, tubes=None, facets=None):
    """tubes: [{"id", "pts": [[east, north, z], ...], "r", "color"}] for
    render/render.js; the key is left out when there are none, so scenes
    without bridges are unchanged. facets: front slopes ({"t": triangles
    [[e, n, z] x 3], "c": [r, g, b]}, pixelphilly.roofs), likewise only when
    there are some."""
    mpp = cam.meters_per_pixel
    cu, cv = ground["uv"]
    scene = {
        "name": cfg["name"],
        "origin_wgs84": [frame.lon0, frame.lat0],
        "camera": camera_params(cfg, cam),
        "meters_per_pixel": mpp,
        "frame_px": cfg["camera"]["frame_px"],
        "frames": [{"name": f.name, "col": f.col, "row": f.row, **f.frustum(mpp)} for f in frames],
        "ground": {
            "image": ground_rel,
            "extent_m": ground["extent_m"],
            "uv_poly": {"u": cu, "v": cv},
        },
        "buildings": buildings,
        "trees": trees,
    }
    if tubes:
        scene["tubes"] = tubes
    if facets:
        scene["roof_facets"] = facets
    return scene


def write_qa(cfg, info, buildings_count, tallest, trees_count, extra):
    qa = {
        "buildings_downloaded": info["downloaded"],
        "buildings_in_scene": buildings_count,
        "buildings_dropped": info["dropped"],
        "height_source_counts": dict(info["sources"]),
        "height_outliers_max_gt_ratio_x_approx": info["outliers"],
        "tallest_buildings_m": tallest,
        "trees_in_scene": trees_count,
        **({"height_overrides": info["height_overrides"]} if info.get("height_overrides") else {}),
        **extra,
    }
    (PROCESSED / f"{cfg['name']}_qa.json").write_text(json.dumps(qa, indent=2) + "\n")
    print(json.dumps({k: v for k, v in qa.items() if not isinstance(v, list) or len(v) < 6}, indent=2))
    print(f"height outliers: {len(info['outliers'])}; dropped: {len(info['dropped'])}")


def main_single(cfg, frame, cam, frames):
    """One scene for the whole area (areas whose mosaic fits the GPU)."""
    name = cfg["name"]
    ground = prepare_ground(cfg, frame)
    buildings, info = load_buildings(cfg, frame)
    lawn_qa = lawn_correct_ground(cfg, frame, ground, buildings)
    lawn_qa.update(bridge_shadow_ground(cfg, frame, ground))
    lawn_qa.update(bridge_deck_ground(cfg, frame, ground))
    lawn_qa.update(landmark_ground(cfg, frame, ground))
    ground_path = PROCESSED / f"{name}_ground.jpg"
    ground["ground"].save(ground_path, quality=92)
    facade_qa = attach_facades(cfg, frame, buildings)
    lidar_qa = {}
    if cfg.get("building_shapes") == "lidar":
        buildings, lidar_qa = lidar_shaped(cfg, frame, buildings)
    lidar_qa.update(add_bridge_towers(cfg, frame, buildings))
    # Cables, hangers, truss and bracing of the modeled bridges
    tubes = []
    lidar_qa.update(add_bridge_structures(cfg, frame, buildings, tubes))
    lm_facets = add_landmarks(cfg, frame, buildings, tubes, lidar_qa)
    buildings, facets, slope_qa = add_front_slopes(cfg, buildings)
    facets += lm_facets
    lidar_qa.update(slope_qa)
    buildings = colored(buildings, ground, cfg)
    trees = woods_trees(cfg, frame, buildings, load_trees(cfg, frame))
    scene = scene_dict(cfg, frame, cam, frames, ground, f"data/processed/{ground_path.name}", buildings, trees,
                       tubes, facets)
    (PROCESSED / f"{name}_scene.json").write_text(json.dumps(scene, separators=(",", ":")))
    tallest = sorted(({"id": b["id"], "h": b["h"]} for b in buildings), key=lambda b: -b["h"])[:10]
    write_qa(cfg, info, len(buildings), tallest, len(trees), {
        "ground_texture_px": list(ground["ground"].size),
        "ground_texture_source_px": list(ground["source_px"]),
        "uv_fit_max_residual_m": ground["residual_m"],
        "ground_median_filter_px": ground["median_px"],
        "frames": len(frames),
        **lidar_qa,
        **facade_qa,
        **lawn_qa,
    })


# Buildings up to this far outside a render tile's ground can still appear
# in its frames (a 360 m tower leans ~360 m up-screen at 45 degrees), so each
# tile's scene and ground mosaic include them.
TILE_REACH_M = 360.0


def main_tiled(cfg, frame, cam, frames):
    """One scene per render tile of N x N frames, each with its own ground
    mosaic small enough for the GPU and its own UV fit. Writes
    data/processed/<area>/tiles/t_CC_RR.json + _ground.jpg and an index at
    data/processed/<area>_tiles.json."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    name = cfg["name"]
    n_tile = cfg["render_tile_frames"]
    z = cfg["imagery_zoom"]
    out_dir = PROCESSED / name / "tiles"
    out_dir.mkdir(parents=True, exist_ok=True)

    buildings, info = load_buildings(cfg, frame)
    facade_qa = attach_facades(cfg, frame, buildings)
    # Shape every footprint once, before tiling: render tiles overlap (each
    # reaches 360 m past its frames), so per-tile shaping would repeat work
    # and could split one building differently in two tiles
    lidar_qa = {}
    if cfg.get("building_shapes") == "lidar":
        buildings, lidar_qa = lidar_shaped(cfg, frame, buildings)
    lidar_qa.update(add_bridge_towers(cfg, frame, buildings))
    # Cables, hangers, truss and bracing of the modeled bridges; each tile
    # gets the ones within its reach (tubes_in_reach). Their deck and pier
    # prisms go into the footprint index below with every other building
    tubes = []
    lidar_qa.update(add_bridge_structures(cfg, frame, buildings, tubes))
    lm_facets = add_landmarks(cfg, frame, buildings, tubes, lidar_qa)
    buildings, facets, slope_qa = add_front_slopes(cfg, buildings)
    facets += lm_facets
    lidar_qa.update(slope_qa)
    trees = woods_trees(cfg, frame, buildings, load_trees(cfg, frame))
    # Spatial indexes over footprints (by exterior bbox) and trees
    b_boxes = [box(*Polygon(b["polys"][0][0]).bounds) for b in buildings]
    b_tree = STRtree(b_boxes)
    t_pts = np.array([[t[0], t[1]] for t in trees]) if trees else np.zeros((0, 2))

    groups = {}
    for f in frames:
        groups.setdefault((f.col // n_tile, f.row // n_tile), []).append(f)

    color_cache, index, residuals, tex_sizes, in_scene = {}, [], [], [], set()
    lawn_qa = {}
    for (tc, tr), tile_frames in sorted(groups.items()):
        quads = []
        for f in tile_frames:
            e, n = cam.screen_to_ground([f.x0, f.x0 + f.size, f.x0 + f.size, f.x0],
                                        [f.y0, f.y0, f.y0 + f.size, f.y0 + f.size], 0.0)
            quads.append(Polygon(zip(e, n)))
        reach = unary_union(quads).buffer(TILE_REACH_M)
        # z19 tile range covering the reach region
        lon, lat = frame.to_wgs84(*outline_coords(reach).T)
        px, py = merc_px(lon, lat, z)
        tile_range = (int(px.min() // TILE), int(px.max() // TILE), int(py.min() // TILE), int(py.max() // TILE))
        ground = prepare_ground(cfg, frame, tile_range)
        for k, v in {**lawn_correct_ground(cfg, frame, ground, buildings),
                     **bridge_shadow_ground(cfg, frame, ground),
                     **bridge_deck_ground(cfg, frame, ground),
                     **landmark_ground(cfg, frame, ground)}.items():
            lawn_qa[k] = lawn_qa.get(k, 0) + v  # summed over tiles (tiles overlap)
        tex_sizes.append(max(ground["ground"].size))
        residuals.append(ground["residual_m"])
        stem = f"t_{tc:02d}_{tr:02d}"
        ground["ground"].save(out_dir / f"{stem}_ground.jpg", quality=92)

        idx = b_tree.query(reach)
        tile_b = colored([buildings[i] for i in sorted(idx)], ground, cfg, color_cache)
        in_scene.update(b["id"] for b in tile_b)
        xmin, ymin, xmax, ymax = reach.bounds
        sel = (t_pts[:, 0] >= xmin) & (t_pts[:, 0] <= xmax) & (t_pts[:, 1] >= ymin) & (t_pts[:, 1] <= ymax)
        tile_t = [trees[i] for i in np.nonzero(sel)[0]]

        scene = scene_dict(cfg, frame, cam, tile_frames, ground,
                           f"data/processed/{name}/tiles/{stem}_ground.jpg", tile_b, tile_t,
                           tubes_in_reach(tubes, reach), facets_in_reach(facets, reach))
        (out_dir / f"{stem}.json").write_text(json.dumps(scene, separators=(",", ":")))
        index.append({"tile": stem, "scene": f"data/processed/{name}/tiles/{stem}.json",
                      "frames": [f.name for f in tile_frames], "buildings": len(tile_b), "trees": len(tile_t),
                      "texture_px": list(ground["ground"].size)})
        print(f"{stem}: {len(tile_frames)} frames, {len(tile_b)} buildings, {len(tile_t)} trees, "
              f"texture {ground['ground'].size}")

    (PROCESSED / f"{name}_tiles.json").write_text(json.dumps(index, indent=2) + "\n")
    tallest = sorted(({"id": b["id"], "h": b["h"]} for b in buildings), key=lambda b: -b["h"])[:10]
    write_qa(cfg, info, len(in_scene), tallest, len(trees), {
        "render_tiles": len(index),
        "max_ground_texture_px": max(tex_sizes),
        "uv_fit_max_residual_m": max(residuals),
        "ground_median_filter_px": (cfg.get("ground_filter") or {}).get("median_px"),
        "frames": len(frames),
        **lidar_qa,
        **facade_qa,
        **lawn_qa,
    })


def refresh_camera(cfg, cam):
    """Rewrite only the camera block of existing scene files (after a camera
    setting change), instead of rebuilding mosaics and buildings."""
    from pixelphilly.scenes import scene_paths

    for rel in scene_paths(cfg):
        path = REPO_ROOT / rel
        scene = json.loads(path.read_text())
        scene["camera"] = camera_params(cfg, cam)
        path.write_text(json.dumps(scene, separators=(",", ":")))
        print(f"camera updated: {rel}")


def main():
    import sys

    cfg = load_config()
    frame, cam, frames = area_setup(cfg)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    if "--camera-only" in sys.argv:
        refresh_camera(cfg, cam)
        return
    if cfg.get("render_tile_frames"):
        main_tiled(cfg, frame, cam, frames)
    else:
        main_single(cfg, frame, cam, frames)


if __name__ == "__main__":
    main()
