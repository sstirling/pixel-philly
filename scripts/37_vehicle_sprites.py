"""Draw the vehicle sprites for the live transit layer (viewer/transit.js).

Each vehicle is a box at its real size, projected with the map's own camera
(pixelphilly.projection.IsoCamera: the same bearing, 45° tilt and meters per
pixel as the map version's frames: 0.293 for v18, 0.2 for v19), so a bus has the map's angle and scale exactly.
Boxes are filled without antialiasing and outlined in dark pixels, like the
map's pixel art. They are drawn at 72 compass headings (every 5°); the
viewer works out each car's compass bearing on the ground and picks the
closest.

Sizes are approximate published dimensions (meters), rounded:
- bus: New Flyer 40 ft (12.2 x 2.6 x 3.2), SEPTA white with blue and red bands
- trolley: Kawasaki LRV (15.2 x 2.6 x 3.4), cream with red and blue bands
- el: M-4 car (16.8 x 2.8 x 3.7), stainless with a Market-Frankford blue band
- rail: Silverliner IV car (25.9 x 3.2 x 4.4), stainless with red and blue bands
Trains are drawn one car at a time: the viewer lays cars out in ground meters
along the track, each facing along the chord between its two trucks
(TRUCKS), so they bend through curves the way real cars do.

Output: output/philly/transit/sprites.png and sprites.json for v18;
output/philly/transit/<version>/ for later versions (v19 on), so v18's
hosted sheet is never overwritten:
  {"ground_to_px": [[..], [..]], "kinds": {kind: {"cars": n, "length_m": .., "gap_m": ..,
   "trucks": [front, rear], "sprites": [{"bearing", "angle", "len_px", "x", "y", "w", "h", "ax", "ay"}]}}}
  ground_to_px: map px = matrix @ (east m, north m) at ground level, the
  camera's own projection (the viewer inverts it to measure in meters);
  trucks: where the car rests, as fractions of its length from the front;
  angle: screen direction of travel, radians (atan2 of map px dy, dx);
  len_px: the car's length on screen along that direction; (ax, ay): where
  the car's ground center sits inside its cell.

City service vehicles (--set city, Dec. 5, 2026) are a separate sheet in the
same format, at output/philly/city/<version>/ for every version (the transit
sheet's paths and kinds are unchanged). Each is drawn as a few boxes instead
of one: a cab, a body and the part that makes the vehicle recognizable. Sizes
are approximate, rounded, from published specs for typical models; colors are
read from photos of the City's own trucks:
- trash: rear-loading compactor, 9.6 x 2.44 x 3.4. Body from the Heil PT1000
  25 cu. yd. spec table (overall length 269 in, width 96 in, height above frame
  94 in; heil.com/wp-content/uploads/2021/09/PT1000-brochure-2025.pdf), plus
  an assumed ~1 m frame height and ~2.8 m cab. The hopper and tailgate (rear
  1.9 m) stand 0.15 m taller than the body. White cab and body with a red
  reflective stripe and a bare steel tailgate, as in the City's Vision Zero
  truck photo (phila.gov/2019-01-17-city-fleet-rolling-out-vision-zero-trash-trucks/).
- broom: Elgin Broom Bear mechanical sweeper on a Freightliner M2, 6.91 x 2.44
  x 2.92 (overall length 272 in, height 115 in, wheelbase 136 in, 46 in gutter
  brooms; Elgin's 2023 Broom Bear brochure and spec sheet at
  federalsignal.com). The 96 in width is the chassis, assumed. The City's
  sweepers are conventional-cab Freightliner M2s with gutter brooms behind the
  front wheels and white bodies (phila.gov photo, Apr. 1, 2026 mechanical
  cleaning post); Elgin lists a white body and grey undercarriage.
- plow: tri-axle dump truck with a reversible blade, 11.4 x 2.59 x 3.0 overall.
  Truck about 9.1 m with a 16 ft (4.9 m) dump body; blade 11 ft (3.35 m) wide
  and 42 in (1.07 m) tall, angled 30 degrees (typical municipal reversible
  plows, e.g. Henderson RSP 11 ft). These truck sizes are typical, not from one
  spec sheet. White Freightliner 108SD cab, dark steel dump body and an orange
  blade with a black cutting edge, as in an Inquirer photo of a Streets
  Department plow, Jan. 24, 2026 (inquirer.com, "snow winter storm plowing
  salt philadelphia city workers 20260125").
Details that make each one readable at 0.2 m/px (Dec. 5): the rear loader's
tailgate steps down toward the rear with a dark loading opening in its back
face (PT1000 hopper opening 80 x 67 in) and a dark seam where it meets the
body; the sweeper has a dark main-broom housing across its rear, dark vents
on the rear of its hopper and a seam behind the cab. Positions of these are
read off the photos and drawings, approximate. The sweeper's gutter brooms
are deliberately EXAGGERATED: drawn 1.4 m long and 0.7 m past the body on each
side, where the real 46 in brooms reach only about 0.3 m past it, because at
true size they were one or two pixels and didn't read on the map.
Axle positions (TRUCKS) for these are rough fractions read off the same
photos and drawings.

Usage: uv run python scripts/37_vehicle_sprites.py [--version v19] [--set city]
       (defaults: v18, transit)
"""

import argparse
import json
import math

import numpy as np
from PIL import Image, ImageDraw

from pixelphilly.projection import REPO_ROOT, IsoCamera, load_config
from pixelphilly.versions import map_mpp

OUT = REPO_ROOT / "output" / "philly" / "transit"
CITY_OUT = REPO_ROOT / "output" / "philly" / "city"


def out_dir(version, vehicle_set="transit"):
    # v18's transit sheet stays where the hosted viewer loads it; later versions
    # get their own folder because a sheet is drawn at one map scale. The city
    # sheet is new (Dec. 5), so every version gets a folder, v18 included
    if vehicle_set == "city":
        return CITY_OUT / version
    return OUT if version == "v18" else OUT / version


def camera(version):
    # The region configs carry the newest scale (0.2 since Dec. 1), so the
    # camera is pinned to the version's own scale instead
    cfg = load_config("south_lidar")
    cfg = {**cfg, "camera": {**cfg["camera"], "meters_per_pixel": map_mpp(version)}}
    return IsoCamera.from_config(cfg)
# 72 headings (5° apart): a vehicle is never more than 2.5° off its road. With
# 16, it could be 11° off, which looked slanted on the city's streets (Nov. 14)
HEADINGS = 72
PAD = 3
SHEET_WIDTH = 2048  # rows wrap here; a few browsers limit very wide images

VEHICLES = {
    #        length, width, height (m), cars in a train, colors
    "bus": dict(size=(12.2, 2.6, 3.2), cars=1, body=(236, 236, 232), roof=(208, 210, 210),
                bands=[(0.12, 0.22, (200, 16, 46)), (0.22, 0.34, (34, 84, 160))], window=(52, 62, 76)),
    "trolley": dict(size=(15.2, 2.6, 3.4), cars=1, body=(232, 226, 206), roof=(196, 196, 190),
                    bands=[(0.14, 0.24, (34, 84, 160)), (0.24, 0.32, (200, 16, 46))], window=(52, 62, 76)),
    "el": dict(size=(16.8, 2.8, 3.7), cars=6, body=(186, 192, 198), roof=(150, 156, 162),
               bands=[(0.30, 0.40, (0, 151, 214))], window=(44, 54, 66)),
    "rail": dict(size=(25.9, 3.2, 4.4), cars=4, body=(190, 194, 198), roof=(140, 146, 152),
                 bands=[(0.26, 0.31, (200, 16, 46)), (0.31, 0.36, (34, 84, 160))], window=(44, 54, 66)),
}
OUTLINE = (34, 30, 38)
# Truck (or axle) positions as fractions of length from the front, approximate:
# bus axles sit near the ends' overhangs; rail cars' trucks about 15% in
TRUCKS = {"bus": [0.2, 0.75], "trolley": [0.2, 0.8], "el": [0.15, 0.85], "rail": [0.15, 0.85]}

# City service vehicles (sources in the module docstring). size is the overall
# envelope, which sets the anchor, len_px and length_m; boxes are what gets
# drawn. A box spans x (meters along the vehicle, + forward, from its center),
# y (meters to the right) and z (meters up); bands are fractions of the box's
# own height, as above. window is a strip on every face (cabs only) or None.
# quad replaces the x/y rectangle with any convex footprint, for the angled
# plow blade
WHITE, WHITE_ROOF = (236, 236, 232), (214, 214, 212)
DARK = (54, 54, 58)               # wheels and undercarriage, seen side-on
REFLECT_RED = (200, 30, 40)       # red reflective tape along the body sides
CAB_GLASS = (52, 62, 76)


def _cab(x0, x1, w, h):
    return dict(x=(x0, x1), y=(-w / 2, w / 2), z=(0, h), body=WHITE, roof=WHITE_ROOF,
                bands=[(0.0, 0.2, DARK)], window=CAB_GLASS, window_band=(0.58, 0.9))


def _blade(front, width, angle_deg, thickness, z0, z1):
    # Angled so the right end trails and snow rolls off toward the curb
    a = math.radians(angle_deg)
    dx, dy = width / 2 * math.sin(a), width / 2 * math.cos(a)
    nx, ny = thickness * math.cos(a) / 2, thickness * math.sin(a) / 2  # half the thickness, forward
    cx = front - dx - nx  # so the leading corner touches the envelope's front
    left, right = (cx + dx, -dy), (cx - dx, dy)
    quad = [(left[0] - nx, left[1] - ny), (right[0] - nx, right[1] - ny),
            (right[0] + nx, right[1] + ny), (left[0] + nx, left[1] + ny)]
    return dict(quad=quad, z=(z0, z1), body=(206, 104, 44), roof=(176, 88, 38),
                bands=[(0.0, 0.16, (40, 38, 40))], window=None)


# trash: 9.6 m overall; hopper/tailgate 0-1.9 m from the rear (stepped: full
# height from 0.7 m forward, lower behind it), a seam, body to 6.83 m (PT1000
# 25 yd overall length), bare frame to 7.2 m, cab to the front
_T = 9.6 / 2
# broom: 6.91 m overall; main-broom housing 0-0.55 m from the rear, hopper with
# vents 0.55-2.4, water tank and hopper front 2.4-4.3, seam, cab 4.4-5.9, hood
_B = 6.91 / 2
# plow: 11.4 m overall; dump body 0-4.9 m, frame to 5.3, cab to 7.5, hood to 9.1,
# hitch to 9.7, then the blade
_P = 11.4 / 2
STEEL, STEEL_ROOF = (178, 182, 184), (150, 154, 156)
SEAM = (60, 62, 66)
CITY_VEHICLES = {
    "trash": dict(size=(9.6, 2.44, 3.4), cars=1, boxes=[
        # Tailgate, lower rear: the loading opening fills most of its back face
        dict(x=(0 - _T, 0.7 - _T), y=(-1.22, 1.22), z=(0, 2.5), body=STEEL, roof=STEEL_ROOF,
             bands=[(0.0, 0.16, DARK), (0.16, 0.22, REFLECT_RED)], window=None,
             back=[(0.24, 0.9, (30, 30, 34), 0.1)]),
        dict(x=(0.7 - _T, 1.9 - _T), y=(-1.22, 1.22), z=(0, 3.4), body=STEEL, roof=STEEL_ROOF,
             bands=[(0.0, 0.12, DARK), (0.12, 0.17, REFLECT_RED)], window=None),
        dict(x=(1.9 - _T, 2.05 - _T), y=(-1.18, 1.18), z=(0, 3.25), body=SEAM, roof=SEAM, bands=[], window=None),
        dict(x=(2.05 - _T, 6.83 - _T), y=(-1.22, 1.22), z=(0, 3.25), body=WHITE, roof=WHITE_ROOF,
             bands=[(0.0, 0.3, DARK), (0.3, 0.35, REFLECT_RED)], window=None),
        dict(x=(6.83 - _T, 7.2 - _T), y=(-1.0, 1.0), z=(0, 1.1), body=DARK, roof=DARK, bands=[], window=None),
        _cab(7.2 - _T, 9.6 - _T, 2.44, 2.8),
    ]),
    "broom": dict(size=(6.91, 2.44, 2.92), cars=1, boxes=[
        # Main broom housing (60 in broom, 34 in diameter) across the rear
        dict(x=(0 - _B, 0.55 - _B), y=(-1.15, 1.15), z=(0, 1.0), body=(40, 40, 44), roof=(70, 70, 74),
             bands=[], window=None),
        dict(x=(0.55 - _B, 2.4 - _B), y=(-1.22, 1.22), z=(0, 2.92), body=WHITE, roof=WHITE_ROOF,
             bands=[(0.0, 0.26, (96, 98, 102)), (0.26, 0.31, REFLECT_RED), (0.56, 0.76, (122, 126, 132))],
             window=None, back=[(0.56, 0.76, (122, 126, 132), 0.15)]),
        dict(x=(2.4 - _B, 4.3 - _B), y=(-1.22, 1.22), z=(0, 2.92), body=WHITE, roof=WHITE_ROOF,
             bands=[(0.0, 0.26, (96, 98, 102)), (0.26, 0.31, REFLECT_RED)], window=None),
        dict(x=(4.3 - _B, 4.4 - _B), y=(-1.1, 1.1), z=(0, 2.7), body=SEAM, roof=SEAM, bands=[], window=None),
        _cab(4.4 - _B, 5.9 - _B, 2.44, 2.6),
        dict(x=(5.9 - _B, 6.91 - _B), y=(-1.0, 1.0), z=(0, 1.6), body=WHITE, roof=WHITE_ROOF,
             bands=[(0.0, 0.35, DARK)], window=None),
        # Gutter brooms behind the front wheels, EXAGGERATED (see the module
        # docstring): 1.4 m long, 0.7 m past the body. Steel disc on top, dark
        # bristles on the sides. They start at the body's side so they never
        # share floor space with the cab (that would leave no clear draw order)
        *[dict(x=(3.85 - _B, 5.25 - _B), y=y, z=(0, 0.35), body=(46, 40, 34), roof=(138, 134, 128), bands=[],
               window=None) for y in ((1.22, 1.92), (-1.92, -1.22))],
    ]),
    "plow": dict(size=(11.4, 2.59, 3.0), cars=1, boxes=[
        dict(x=(0 - _P, 4.9 - _P), y=(-1.295, 1.295), z=(0, 3.0), body=(64, 66, 70), roof=(40, 40, 42),
             bands=[(0.0, 0.3, (34, 34, 36))], window=None),
        dict(x=(4.9 - _P, 5.3 - _P), y=(-1.0, 1.0), z=(0, 1.1), body=DARK, roof=DARK, bands=[], window=None),
        _cab(5.3 - _P, 7.5 - _P, 2.5, 2.95),
        dict(x=(7.5 - _P, 9.1 - _P), y=(-1.1, 1.1), z=(0, 2.0), body=WHITE, roof=WHITE_ROOF,
             bands=[(0.0, 0.4, DARK)], window=None),
        dict(x=(9.1 - _P, 9.7 - _P), y=(-0.6, 0.6), z=(0.3, 0.9), body=DARK, roof=DARK, bands=[], window=None),
        _blade(11.4 - _P, 3.35, 30, 0.25, 0.1, 1.17),
    ]),
}
# Axle fractions from the front, approximate: a cab-over trash truck's front
# axle sits under the cab, the sweeper's 136 in wheelbase behind a short hood,
# the plow's front axle about 1 m behind its bumper (blade and hitch ahead)
CITY_TRUCKS = {"trash": [0.13, 0.72], "broom": [0.13, 0.63], "plow": [0.29, 0.87]}

SETS = {"transit": (VEHICLES, TRUCKS), "city": (CITY_VEHICLES, CITY_TRUCKS)}


def shade(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def project(cam, pts):
    e, n, h = np.asarray(pts, float).T
    sx, sy = cam.world_to_screen(e, n, h)
    return np.column_stack([sx, sy])


def _default_box(v):
    # A transit vehicle is one box filling its envelope; drawn through the same
    # path as the city boxes, it gives the same pixels as before Dec. 5
    L, W, H = v["size"]
    return dict(x=(-L / 2, L / 2), y=(-W / 2, W / 2), z=(0, H), body=v["body"], roof=v["roof"],
                bands=v["bands"], window=v["window"], window_band=(0.52, 0.86))


def _faces(box, f, r, z):
    """A box's walls as (corners, outward normal, "end"/"side", "front"/"back"/"side") and its top."""
    z0, z1 = box["z"]
    if "quad" in box:
        foot = [f * x + r * y for x, y in box["quad"]]
        mid = sum(foot) / len(foot)
        walls = []
        for i in range(len(foot)):
            p, q = foot[i], foot[(i + 1) % len(foot)]
            n = np.cross(q - p, z)
            n /= np.linalg.norm(n)
            if np.dot(n, (p + q) / 2 - mid) < 0:
                n = -n
            walls.append(([p + z * z0, q + z * z0, q + z * z1, p + z * z1], n, "side", "side"))
        return walls, [p + z * z1 for p in foot]
    (x0, x1), (y0, y1) = box["x"], box["y"]

    def corner(sx, sy, sz):
        return f * sx + r * sy + z * sz

    # Same corner order and face order as the single transit box always had:
    # shared edges take the last face's color, so order shows in the pixels
    walls = [
        ([corner(x1, y0, z0), corner(x1, y1, z0), corner(x1, y1, z1), corner(x1, y0, z1)], f, "end", "front"),
        ([corner(x0, y1, z0), corner(x0, y0, z0), corner(x0, y0, z1), corner(x0, y1, z1)], -f, "end", "back"),
        ([corner(x0, y1, z0), corner(x1, y1, z0), corner(x1, y1, z1), corner(x0, y1, z1)], r, "side", "side"),
        ([corner(x1, y0, z0), corner(x0, y0, z0), corner(x0, y0, z1), corner(x1, y0, z1)], -r, "side", "side"),
    ]
    top = [corner(x0, y0, z1), corner(x1, y0, z1), corner(x1, y1, z1), corner(x0, y1, z1)]
    return walls, top


def _extent(box):
    """(x range, y range) of a box's footprint in vehicle meters."""
    if "quad" in box:
        xs, ys = zip(*box["quad"])
        return (min(xs), max(xs)), (min(ys), max(ys))
    return box["x"], box["y"]


def _paint_order(boxes, f, r, view):
    """Boxes far to near (painter's algorithm) for one heading.

    The boxes of a vehicle don't interpenetrate, so any two are apart along
    its length or across it (or stacked). The one on the far side of that gap
    is drawn first; stacked ones go bottom first. Sorting by center depth
    alone fails for low parts beside tall ones (a gutter broom next to the
    cab), hence the pairwise rule and a topological sort.
    """
    fv, rv = float(np.dot(f, view)), float(np.dot(r, view))
    ext = [_extent(b) for b in boxes]
    eps = 1e-6

    def before(i, j):  # must box i be drawn before box j?
        for axis, toward in ((0, fv), (1, rv)):
            (a0, a1), (b0, b1) = ext[i][axis], ext[j][axis]
            if a1 <= b0 + eps or b1 <= a0 + eps:  # apart along this axis
                if abs(toward) < eps:
                    continue
                i_ahead = a0 >= b1 - eps
                # view points away from the camera: the box further along it is farther
                return i_ahead == (toward > 0)
        return boxes[i]["z"][0] < boxes[j]["z"][0]

    left, order = list(range(len(boxes))), []
    while left:
        # The first box nothing else must precede; fall back to the first left
        nxt = next((i for i in left if not any(before(j, i) for j in left if j != i)), left[0])
        order.append(nxt)
        left.remove(nxt)
    return [boxes[i] for i in order]


def draw_vehicle(cam, kind, bearing_deg, vehicles=VEHICLES):
    """One sprite: (RGBA image, anchor (ax, ay), screen angle, screen length)."""
    v = vehicles[kind]
    L = v["size"][0]
    boxes = v.get("boxes") or [_default_box(v)]
    b = math.radians(bearing_deg)
    f = np.array([math.sin(b), math.cos(b), 0.0])   # forward (east, north, up)
    r = np.array([math.cos(b), -math.sin(b), 0.0])  # to the vehicle's right
    z = np.array([0.0, 0.0, 1.0])

    forward_view = cam.basis[0]
    shapes = [_faces(box, f, r, z) for box in boxes]
    every = [p for walls, top in shapes for pts, *_ in walls for p in pts]
    all_pts = project(cam, every)
    x0, y0 = np.floor(all_pts.min(axis=0)) - PAD
    x1, y1 = np.ceil(all_pts.max(axis=0)) + PAD
    w, h = int(x1 - x0) + 1, int(y1 - y0) + 1
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    off = np.array([x0, y0])

    def poly(pts3, color):
        p = project(cam, pts3) - off
        d.polygon([tuple(np.round(q)) for q in p], fill=color + (255,))

    # Lighting: brighter when a face turns toward the sun (from the south-southeast,
    # as in render/render.js), never darker than 70%
    sun = np.array([0.35, -0.8, 0.0])
    sun /= np.linalg.norm(sun)
    for box in _paint_order(boxes, f, r, forward_view):
        walls, top = _faces(box, f, r, z)
        for pts3, normal, part, which in walls:
            if np.dot(normal, forward_view) >= 0:
                continue  # faces away from the camera
            k = 0.78 + 0.22 * max(0.0, float(np.dot(normal, sun)))
            a, bq, c, dq = pts3  # bottom-left, bottom-right, top-right, top-left (seen from outside)
            poly(pts3, shade(box["body"], k))

            def band(t0, t1, color, inset=0.0):
                lo0, lo1 = a + (dq - a) * t0, bq + (c - bq) * t0
                hi0, hi1 = a + (dq - a) * t1, bq + (c - bq) * t1
                if inset:
                    lo0, lo1 = lo0 + (lo1 - lo0) * inset, lo1 + (lo0 - lo1) * inset
                    hi0, hi1 = hi0 + (hi1 - hi0) * inset, hi1 + (hi0 - hi1) * inset
                poly([lo0, lo1, hi1, hi0], shade(color, k))

            for t0, t1, color in box["bands"]:
                band(t0, t1, color)
            if box["window"]:
                # A window strip: most of the side, the upper part of the end (windshield)
                band(*box.get("window_band", (0.52, 0.86)), box["window"], inset=0.06 if part == "side" else 0.12)
            # Details on one face only, as (t0, t1, color, inset): the rear
            # loader's hopper opening, the sweeper's vents
            for t0, t1, color, inset in box.get(which, ()):
                band(t0, t1, color, inset)
        poly(top, box["roof"])

    # One dark pixel of outline around the silhouette
    alpha = np.asarray(img)[..., 3] > 0
    grown = alpha.copy()
    grown[1:] |= alpha[:-1]
    grown[:-1] |= alpha[1:]
    grown[:, 1:] |= alpha[:, :-1]
    grown[:, :-1] |= alpha[:, 1:]
    arr = np.asarray(img).copy()
    edge = grown & ~alpha
    arr[edge] = OUTLINE + (255,)
    img = Image.fromarray(arr)

    anchor = project(cam, [np.zeros(3)])[0] - off
    fwd = project(cam, [f * L / 2])[0] - project(cam, [-f * L / 2])[0]
    return img, (float(anchor[0]), float(anchor[1])), math.atan2(fwd[1], fwd[0]), float(np.hypot(*fwd))


def build(cam, vehicle_set="transit"):
    """All sprites of one set on one sheet, rows wrapped at SHEET_WIDTH: (sheet image, sprites.json dict)."""
    vehicles, trucks = SETS[vehicle_set]
    ex = cam.world_to_screen(1.0, 0.0, 0.0)
    nx = cam.world_to_screen(0.0, 1.0, 0.0)
    meta = {"meters_per_pixel": cam.meters_per_pixel,
            "ground_to_px": [[float(ex[0]), float(nx[0])], [float(ex[1]), float(nx[1])]], "kinds": {}}
    drawn = []
    for kind in vehicles:
        for i in range(HEADINGS):
            bearing = i * 360 / HEADINGS
            drawn.append((kind, bearing, *draw_vehicle(cam, kind, bearing, vehicles)))
    # Place left to right, wrapping rows
    x = y = row_h = 0
    places = []
    for kind, bearing, img, *_ in drawn:
        if x + img.width > SHEET_WIDTH:
            x, y, row_h = 0, y + row_h, 0
        places.append((x, y))
        x += img.width
        row_h = max(row_h, img.height)
    sheet = Image.new("RGBA", (SHEET_WIDTH, y + row_h), (0, 0, 0, 0))
    for kind in vehicles:
        v = vehicles[kind]
        meta["kinds"][kind] = {"cars": v["cars"], "length_m": v["size"][0], "gap_m": 1.0, "trucks": trucks[kind],
                               "sprites": []}
    for (kind, bearing, img, (ax, ay), angle, length), (px, py) in zip(drawn, places):
        sheet.paste(img, (px, py))
        meta["kinds"][kind]["sprites"].append({"bearing": bearing, "angle": round(angle, 5), "len_px": round(length, 2),
                                               "x": px, "y": py, "w": img.width, "h": img.height,
                                               "ax": round(ax, 2), "ay": round(ay, 2)})
    return sheet, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v18")
    ap.add_argument("--set", dest="vehicle_set", choices=sorted(SETS), default="transit",
                    help="transit (SEPTA) or city (trash, broom, plow)")
    args = ap.parse_args()
    cam = camera(args.version)
    sheet, meta = build(cam, args.vehicle_set)
    out = out_dir(args.version, args.vehicle_set)
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / "sprites.png", optimize=True)
    (out / "sprites.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"{out} at {cam.meters_per_pixel} m/px: sprites.png {sheet.width} x {sheet.height}, {len(meta['kinds']) * HEADINGS} sprites")


if __name__ == "__main__":
    main()
