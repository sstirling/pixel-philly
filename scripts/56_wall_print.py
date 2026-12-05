"""A wall print: a rectangle of a map version at full resolution, with no
text or margin, plus a downscaled copy at a set print size and DPI.

The rectangle is given in map px (the map is drawn from a rotated 45-degree
camera, so a lon/lat box would come out as a tilted shape; a px rectangle is
what prints square). Use pixelphilly.viewer_geo.lonlat_to_px with the version's
map.json "fit" to find the px of places you want in frame.

Default frame, "old_city_art_museum" (Stephen, Dec. 5, 2026): Old City and
the Ben Franklin Bridge on the right, the Philadelphia Museum of Art and the
Schuylkill on the left, Center City in the middle, 2:1. Its edges, from v19's
fit: Penn's Landing at Market Street is x 85,610; the museum x 67,958; the
north end of Boathouse Row x 64,224; Independence Hall y 86,627; the
Schuylkill's west bank by the museum y 91,955. Towers are drawn upward from
their bases (smaller y), so the frame sits a little above the middle of those.

Outputs: output/philly/prints/<version>/wall/<name>/
  full.jpg     map px 1:1 (22,800 x 11,400 for the default at v19: 0.2 m/px,
               so about 4.6 x 2.3 km of ground)
  print.jpg    --width px wide in the --inches shape (default 11,800 x 5,900
               for 48 x 24 in, so about 246 dpi), Lanczos downscale, JPEG
               quality --print-quality (default 92), with the DPI written in
               the file. The defaults meet Stephen's printer limits (Dec. 5,
               2026): under 12,000 px wide and under 50 MB (41.3 MB at
               quality 92; quality 95 was 50.9 MB)
  preview.jpg  2,400 px wide, for looking at
full.jpg is quality 95; all JPEGs have no chroma subsampling.

Usage:
  uv run python scripts/56_wall_print.py                  # the default frame, v19
  uv run python scripts/56_wall_print.py --name x --rect 64000,81900,86800,93300 --inches 40x20 --width 11800
"""

import argparse
import json

import pyvips

from pixelphilly import versions
from pixelphilly.projection import REPO_ROOT

TILE = 512
FRAMES = {"old_city_art_museum": (64000, 81900, 86800, 93300)}
JPEG = {"Q": 95, "subsample_mode": "off", "optimize_coding": True, "strip": False}


def map_crop(tiles_dir, x0, y0, x1, y1) -> pyvips.Image:
    """Full-resolution map for [x0, x1) x [y0, y1), joined from level-17 tiles
    (same method as 41_neighborhood_prints.map_crop); pyvips streams it."""
    tx0, ty0, tx1, ty1 = x0 // TILE, y0 // TILE, (x1 - 1) // TILE + 1, (y1 - 1) // TILE + 1
    tiles = [pyvips.Image.new_from_file(str(tiles_dir / f"{tx}_{ty}.webp"))
             for ty in range(ty0, ty1) for tx in range(tx0, tx1)]
    big = pyvips.Image.arrayjoin(tiles, across=tx1 - tx0)
    return big.crop(x0 - tx0 * TILE, y0 - ty0 * TILE, x1 - x0, y1 - y0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="v19")
    ap.add_argument("--name", default="old_city_art_museum")
    ap.add_argument("--rect", help="x0,y0,x1,y1 in map px (default: the named frame)")
    ap.add_argument("--inches", default="48x24", help="print size, W x H in inches")
    ap.add_argument("--width", type=int, default=11800, help="print.jpg width in px")
    ap.add_argument("--print-quality", type=int, default=92, help="print.jpg JPEG quality")
    args = ap.parse_args()

    rect = tuple(int(v) for v in args.rect.split(",")) if args.rect else FRAMES[args.name]
    x0, y0, x1, y1 = rect
    w_in, h_in = (float(v) for v in args.inches.lower().split("x"))
    meta = json.loads(versions.map_json(args.version).read_text())
    if not (0 <= x0 < x1 <= meta["width"] and 0 <= y0 < y1 <= meta["height"]):
        raise SystemExit(f"rect {rect} is outside the {args.version} canvas")

    out = REPO_ROOT / "output" / "philly" / "prints" / args.version / "wall" / args.name
    out.mkdir(parents=True, exist_ok=True)
    tiles = versions.map_dir(args.version) / "map_files" / "17"
    art = map_crop(tiles, x0, y0, x1, y1)
    if art.bands == 4:  # webp tiles can carry alpha; a print has none
        art = art.flatten(background=[0xCC, 0xD6, 0xE3])

    art.jpegsave(str(out / "full.jpg"), **JPEG)
    full = pyvips.Image.new_from_file(str(out / "full.jpg"))
    # The print size's own shape wins; a frame of another shape is cropped to
    # it from the center rather than stretched
    pw, ph = args.width, round(args.width * h_in / w_in)
    dpi = pw / w_in
    scale = max(pw / full.width, ph / full.height)
    r = full.resize(scale, kernel="lanczos3")
    r = r.crop((r.width - pw) // 2, (r.height - ph) // 2, pw, ph)
    ppmm = dpi / 25.4  # libvips stores resolution in px per mm
    r = r.copy(xres=ppmm, yres=ppmm)
    r.jpegsave(str(out / "print.jpg"), **{**JPEG, "Q": args.print_quality})
    full.resize(2400 / full.width, kernel="lanczos3").jpegsave(str(out / "preview.jpg"), Q=88, strip=True)

    info = {"version": args.version, "rect_map_px": rect, "inches": [w_in, h_in], "dpi": round(dpi, 1), "print_quality": args.print_quality,
            "files": {f: [pyvips.Image.new_from_file(str(out / f)).width, pyvips.Image.new_from_file(str(out / f)).height,
                          (out / f).stat().st_size] for f in ("full.jpg", "print.jpg", "preview.jpg")}}
    (out / "info.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
