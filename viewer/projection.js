// Lon/lat -> map image pixels, evaluating the cubic fitted in
// src/pixelphilly/viewer_geo.py (same term order). tests/test_viewer.py
// checks this against the Python projection.
export function lonLatToPx(fit, lon, lat) {
  const u = (lon - fit.lon0) / fit.su;
  const v = (lat - fit.lat0) / fit.sv;
  const t = [1, u, v, u * u, u * v, v * v, u * u * u, u * u * v, u * v * v, v * v * v];
  let x = 0, y = 0;
  for (let i = 0; i < t.length; i++) {
    x += fit.cx[i] * t[i];
    y += fit.cy[i] * t[i];
  }
  return [x, y];
}

export function inBounds(fit, lon, lat) {
  const [w, s, e, n] = fit.bounds_wgs84;
  return lon >= w && lon <= e && lat >= s && lat <= n;
}

// Meters of ground per map px, by version. Every version shares one camera and
// projection origin, so versions differ only by this scale and by where their
// lattice starts (map.json lattice_origin_px). v18 and earlier: 0.293; v19
// (Dec. 3, 2026): 0.2. A map.json that records meters_per_pixel wins.
const MAP_MPP = { v19: 0.2 };
export function mapMpp(meta) {
  return meta.meters_per_pixel ?? MAP_MPP[meta.version] ?? 0.293;
}

// A view {x, y, z} (map px, map px per screen px) in one version's map, as the
// same ground and ground-per-screen-px in another's: shift to the shared
// projection origin, rescale, shift into the other lattice. Old #x/y/z links
// carry v18 px, so this keeps them working on later versions.
export function convertPx({ x, y, z }, from, to) {
  const k = mapMpp(from) / mapMpp(to);
  const [fx, fy] = from.lattice_origin_px, [tx, ty] = to.lattice_origin_px;
  return { x: (x + fx) * k - tx, y: (y + fy) * k - ty, z: z / k };
}
