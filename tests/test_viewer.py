"""The viewer's JavaScript projection must agree with the generator's."""

import json

import numpy as np
import pytest

from pixelphilly.projection import REPO_ROOT, area_setup, load_config
from pixelphilly.viewer_geo import fit_lonlat_to_px


def test_python_fit_matches_projection():
    cfg = load_config("downtown")
    fit = fit_lonlat_to_px(cfg)
    assert fit["max_error_px"] < 0.5


def test_javascript_matches_python_projection():
    from playwright.sync_api import sync_playwright

    cfg = load_config("downtown")
    fit = fit_lonlat_to_px(cfg)
    frame, cam, frames = area_setup(cfg)
    size = cfg["camera"]["frame_px"]
    x_origin = min(f.x0 - f.col * size for f in frames)
    y_origin = min(f.y0 - f.row * size for f in frames)
    rng = np.random.default_rng(0)
    w, s, e, n = cfg["bbox_wgs84"]
    pts = list(zip(rng.uniform(w, e, 20), rng.uniform(s, n, 20)))
    # City Hall, by name, as a landmark
    pts.append((-75.16359, 39.95233))
    le, ln = frame.to_local([p[0] for p in pts], [p[1] for p in pts])
    sx, sy = cam.world_to_screen(le, ln, 0.0)
    expected = np.column_stack([sx - x_origin, sy - y_origin])

    js = (REPO_ROOT / "viewer" / "projection.js").read_text().replace("export ", "")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(f"<script>{js}</script>")
        got = page.evaluate("([fit, pts]) => pts.map(([lon, lat]) => lonLatToPx(fit, lon, lat))",
                            [json.loads(json.dumps(fit)), [list(map(float, p)) for p in pts]])
        browser.close()
    err = np.hypot(*(np.asarray(got) - expected).T)
    assert err.max() < 0.5, err.max()


def test_union_fit_matches_each_area_fit_plus_its_offset():
    # One map from South and North Philly: a point in either area lands on
    # that area's own pixel, shifted by where its lattice sits in the union
    from pixelphilly.regions import union_lattice
    from pixelphilly.viewer_geo import fit_lonlat_to_px_union, lonlat_to_px

    cfgs = [load_config("south_lidar"), load_config("north_lidar")]
    u = union_lattice([(c["name"], area_setup(c)[2]) for c in cfgs])
    ufit = fit_lonlat_to_px_union(cfgs, u["x0"], u["y0"])
    assert ufit["max_error_px"] < 0.5
    for cfg in cfgs:
        _, _, frames = area_setup(cfg)
        size = cfg["camera"]["frame_px"]
        ox = min(f.x0 - f.col * size for f in frames) - u["x0"]
        oy = min(f.y0 - f.row * size for f in frames) - u["y0"]
        fit = fit_lonlat_to_px(cfg)
        w, s, e, n = cfg["bbox_wgs84"]
        rng = np.random.default_rng(1)
        lon, lat = rng.uniform(w, e, 25), rng.uniform(s, n, 25)
        ax, ay = lonlat_to_px(fit, lon, lat)
        ux, uy = lonlat_to_px(ufit, lon, lat)
        assert np.max(np.hypot(ux - (ax + ox), uy - (ay + oy))) < 0.5


def test_old_links_convert_between_map_versions():
    # v19 (Dec. 3): #x/y/z links are in map px, and v19 is v18's camera at
    # 0.2 m/px instead of 0.293. A v18 link opened on v19 must land on the
    # same ground: checked at City Hall, Germantown and the Navy Yard against
    # each version's own lon/lat fit
    from playwright.sync_api import sync_playwright

    tiles = REPO_ROOT / "output" / "philly" / "tiles"
    m18 = json.loads((tiles / "v18" / "map.json").read_text())
    m19 = json.loads((tiles / "v19" / "map.json").read_text())
    pts = [(-75.16355, 39.9524), (-75.1745, 40.0370), (-75.1780, 39.8920)]
    js = (REPO_ROOT / "viewer" / "projection.js").read_text().replace("export ", "")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(f"<script>{js}</script>")
        got = page.evaluate("""([m18, m19, pts]) => pts.map(([lon, lat]) => {
            const [x, y] = lonLatToPx(m18.fit, lon, lat);
            const c = convertPx({x, y, z: 1}, m18, m19);
            const [ex, ey] = lonLatToPx(m19.fit, lon, lat);
            return [c.x - ex, c.y - ey, c.z, mapMpp(m18), mapMpp(m19)];
        })""", [m18, m19, pts])
        browser.close()
    for dx, dy, z, a, b in got:
        assert abs(dx) < 1 and abs(dy) < 1
        assert z == pytest.approx(0.2 / 0.293)  # same ground per screen px
        assert (a, b) == (0.293, 0.2)
