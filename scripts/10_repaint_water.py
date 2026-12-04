"""Repaint open water in the stitched AI redraws with one consistent style.

Gemini picks its own river color in every frame (blue, brown, olive, tan),
which leaves the Delaware as a patchwork, and it sometimes invents objects on
open water. tiny.london fixed the same problems with a water check against
OpenStreetMap and a local repair. This does the deterministic equivalent on
the whole mosaic; the rules and style are in src/pixelphilly/waterpaint.py.

It then clears everything where the city has no aerial imagery (the New
Jersey side of the river on the downtown map) to the viewer's background
color. The scene is flat grey there, and the model invents content on
featureless input; see src/pixelphilly/nodata.py.

Writes output/postprocessed/<prompt>/water/<frame>.png, mosaic.png,
water_mask.png and report.json (including the render's water color model,
which 13_build_trainset.py reuses for training targets), and prints seam
ratios before and after.

Usage: uv run python scripts/10_repaint_water.py --prompt redraw_v3

Regions (an area drawn next to one already finished, 15_joint_sample.py
--known-area): only frames with a redraw are repainted and written; the
known band's frames belong to the known area. Their FINISHED frames
(output/<known>/postprocessed/<prompt>/<stage>/) give the halo context, and
ripples are placed in the known area's mosaic coordinates so they continue
across the join. The known area comes from the run's result.json, or from
--known-area. The mosaic.png is skipped for regions: 16_build_tiles.py
--areas reads per-frame files.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from shapely.ops import unary_union

from pixelphilly import bridges, nodata, waterpaint
from pixelphilly.projection import REPO_ROOT, area_dir, area_setup, load_config, scaled_px
from pixelphilly.qa import seam_ratio
from pixelphilly.regions import PlacedFrame, known_sources, place_frames, ripple_offset, ripple_root


def load_mosaic(frames, size, folder, cols, rows, mode="RGB"):
    m = Image.new(mode, (cols * size, rows * size))
    for f in frames:
        m.paste(Image.open(folder / f"{f.name}.png").convert(mode), (f.col * size, f.row * size))
    return m


HALO = 32  # px of neighboring frames read around each frame in the tiled path


def existing_only(paths: dict) -> dict:
    """{frame name: path} without the paths that don't exist."""
    return {n: p for n, p in paths.items() if Path(p).exists()}


class FrameReader:
    """Read any mosaic-coordinate rectangle from per-frame PNGs, without ever
    assembling the whole mosaic (a downtown mosaic is ~570 MP)."""

    def __init__(self, folder, frames, size, mode="RGB", paths=None):
        """paths: optional {frame name: file} overriding folder/<name>.png;
        frames missing from it read as empty (regions: redraws_paths)."""
        self.folder, self.size, self.mode, self.paths = folder, size, mode, paths
        self.by_cell = {(f.col, f.row): f for f in frames if paths is None or f.name in paths}
        self.cache = {}

    def frame(self, col, row):
        if (col, row) not in self.by_cell:
            return None
        if (col, row) not in self.cache:
            if len(self.cache) > 64:
                self.cache.clear()
            f = self.by_cell[(col, row)]
            path = self.folder / f"{f.name}.png" if self.paths is None else self.paths[f.name]
            self.cache[(col, row)] = np.asarray(Image.open(path).convert(self.mode))
        return self.cache[(col, row)]

    def region(self, x0, y0, w, h):
        chans = 3 if self.mode == "RGB" else 1
        out = np.zeros((h, w, chans), np.uint8) if chans == 3 else np.zeros((h, w), np.uint8)
        s = self.size
        for row in range(y0 // s, (y0 + h - 1) // s + 1):
            for col in range(x0 // s, (x0 + w - 1) // s + 1):
                img = self.frame(col, row)
                if img is None:
                    continue
                fx0, fy0 = col * s, row * s
                ax, ay = max(x0, fx0), max(y0, fy0)
                bx, by = min(x0 + w, fx0 + s), min(y0 + h, fy0 + s)
                if ax < bx and ay < by:
                    out[ay - y0:by - y0, ax - x0:bx - x0] = img[ay - fy0:by - fy0, ax - fx0:bx - fx0]
        return out


def frames_to_write(frames, redraw_dir):
    """Frames with a redraw. A region run leaves its known band undrawn
    (South's frames); every frame of a single-area run has one."""
    return [f for f in frames if (redraw_dir / f"{f.name}.png").exists()]


def redraw_paths(frames, redraw_dir, shared=None, known_dir=None, known_paths=None):
    """{frame name: PNG} for the redraw reader: this run's redraw where there
    is one, else, for a known-band frame, the known areas' finished pixel
    for that cell (known_paths: {frame name: PNG}, from
    regions.known_sources, i.e. the merged map's pixels; or, one known area,
    shared + known_dir), so halos at the join see the neighbors' pixels."""
    paths = {}
    for f in frames:
        own = redraw_dir / f"{f.name}.png"
        if own.exists():
            paths[f.name] = own
        elif known_paths and f.name in known_paths:
            paths[f.name] = known_paths[f.name]
        elif shared and f.name in shared:
            paths[f.name] = known_dir / f"{shared[f.name]}.png"
    return paths


class BandContext:
    """Frames and files for repainting the known band in this area's mosaic
    (frames: this area's lattice plus the known areas' frames beyond it,
    placed by screen position; paths: {frame name: PNG})."""

    def __init__(self, frames, paths):
        self.frames, self.paths = frames, paths


def band_context_multi(frames, known, owners, own_path, known_path):
    """Per-cell sources for the band repaint with any number of known areas.

    known: [(area, frames)] in precedence order. owners: {this frame name:
    (owning area, its frame name)} for band cells. own_path(f) and
    known_path(area, frame name) give the files. Cells of this lattice: the
    owner's file for band cells, this area's otherwise. Cells beyond this
    lattice: the first known area that has them (placed by screen position,
    named "known:<area>:<frame>" since lattice names repeat between areas)."""
    out, paths, taken = [], {}, set()
    for f in frames:
        out.append(f)
        taken.add((f.x0, f.y0))
        paths[f.name] = known_path(*owners[f.name]) if f.name in owners else own_path(f)
    for area, kframes in known:
        for p in place_frames(kframes, frames):
            if (p.x0, p.y0) in taken:
                continue
            taken.add((p.x0, p.y0))
            q = PlacedFrame(col=p.col, row=p.row, x0=p.x0, y0=p.y0, size=p.size, name=f"known:{area}:{p.name}")
            out.append(q)
            paths[q.name] = known_path(area, p.name)
    return BandContext(out, paths)


def band_context(frames, kframes, shared, own_dir, known_dir, known_only_dir=None):
    """band_context_multi for one known area: shared {this frame name: known
    frame name}; known_dir for band cells, known_only_dir (default
    known_dir) beyond this lattice."""
    known_only_dir = known_only_dir or known_dir
    owners = {n: ("known", k) for n, k in shared.items()}
    ctx = band_context_multi(frames, [("known", kframes)], owners, lambda f: own_dir / f"{f.name}.png",
                             lambda area, name: known_dir / f"{name}.png")
    for name in list(ctx.paths):
        if name.startswith("known:"):
            ctx.paths[name] = known_only_dir / f"{name.split(':')[-1]}.png"
    return ctx


def repaint_band(cfg, args, frame, cam, frames, known, sources, ripple, x_origin, y_origin, bank=None):
    """Repaint the known band (frames this area shares with known areas) from
    each owning area's PRE-repaint redraws, with context from all areas.

    When a known area (South) was repainted, the frames beyond its lattice
    (now this area's) didn't exist: its water mask stopped at its edge and
    the repaint drew a shore band along that frame edge, now the join (a
    hard dark 4 px line in open water across the Schuylkill, seam ratio
    7.6). Repainting the band with both sides present removes it. Each
    owner's own color model is used, and ripples are placed in the root
    area's coordinates (ripple), so water comes out the same wherever
    nothing else changed. Written to water_band/<owner>/<owner's frame
    name>.png (owners' frame names repeat) with report.json "owners";
    16_build_tiles.py --areas (regions.cell_sources) uses them in place of
    the owners' finished frames."""
    size = cfg["camera"]["frame_px"]
    owners = {n: (o, k) for n, (o, k, _) in sources.items()}
    kmap = {k["cfg"]["name"]: k for k in known}
    models = {}
    for area, k in kmap.items():
        rep = json.loads((REPO_ROOT / "output" / area / "postprocessed" / k["prompt"] / "water" / "report.json").read_text())
        models[area] = (np.asarray(rep["render_water_median_rgb"], float), float(rep["color_threshold"]))
    kframes = [(a, k["frames"]) for a, k in kmap.items()]
    root = lambda area: REPO_ROOT / "output" / area  # noqa: E731
    rctx = band_context_multi(frames, kframes, {}, lambda f: area_dir(cfg, "renders", f"{f.name}.png"),
                              lambda a, n: root(a) / "renders" / f"{n}.png")
    mctx = band_context_multi(frames, kframes, {}, lambda f: area_dir(cfg, "masks", f"{f.name}.png"),
                              lambda a, n: root(a) / "masks" / f"{n}.png")
    dctx = band_context_multi(frames, kframes, owners, lambda f: area_dir(cfg, "redraws", args.prompt, f"{f.name}.png"),
                              lambda a, n: root(a) / "redraws" / kmap[a]["prompt"] / f"{n}.png")
    renders = FrameReader(None, rctx.frames, size, paths=rctx.paths)
    masks = FrameReader(None, mctx.frames, size, "L", paths=mctx.paths)
    # A known area's halo can reach a cell it never drew (its own band, owned
    # by a third area); read those as empty context (lower_northeast, Nov. 4)
    redraws = FrameReader(None, dctx.frames, size, paths=existing_only(dctx.paths))
    cfgs = [cfg] + [k["cfg"] for k in known]
    nhd_geom = unary_union([waterpaint.nhd_geometry(c, frame, cam, x_origin, y_origin) for c in cfgs])
    nd_geom = unary_union([nodata.nodata_geometry(c, frame, cam, x_origin, y_origin) for c in cfgs])
    protect_geom = unary_union([protect_for(c, frame, cam, x_origin, y_origin) for c in cfgs])
    bridge_geom = unary_union([bridges_for(c, frame, cam, x_origin, y_origin) for c in cfgs])
    deck_geom = unary_union([decks_for(c, frame, cam, x_origin, y_origin) for c in cfgs])
    zones = [structure_zones_for(c, frame, cam, x_origin, y_origin) for c in cfgs]
    struct_geom = unary_union([z[0] for z in zones])
    members_geom = unary_union([z[1] for z in zones]).difference(struct_geom)
    ox, oy = ripple
    out_dir = area_dir(cfg, "postprocessed", args.prompt, "water_band")
    band = [f for f in frames if f.name in owners]
    repainted = 0
    # Frames whose river lies wholly inside bridge bands: repainted last,
    # with colors from the nearest frames (main_tiled's bank plus this pass)
    bank = bank if bank is not None else bridges.SampleBank()
    deferred, no_sample = [], []

    def repaint_frame(f, defer_ok):
        nonlocal repainted
        owner, kname = owners[f.name]
        median, threshold = models[owner]
        gx, gy = f.col * size - HALO, f.row * size - HALO
        span = size + 2 * HALO
        render = renders.region(gx, gy, span, span)
        bmask = never_repaint(masks.region(gx, gy, span, span) > 127, protect_geom, struct_geom, gx, gy, span,
                              members_geom)
        nhd = waterpaint.rasterize_view(nhd_geom, gx, gy, 1.0, span, span)
        water = waterpaint.water_mask(render, nhd, bmask, median, threshold)
        raw = redraws.region(gx, gy, span, span)
        bband = protected(bridge_geom, gx, gy, span)
        members = protected(members_geom, gx, gy, span)
        sample = None
        if (bband | members).any() and water.any():
            ring = bridges.ring_sample(water, raw, bband | members)
            if ring is None:
                if defer_ok:
                    return False
                sample = bank.near((f.col, f.row))
                if sample is None:
                    no_sample.append(f.name)
            else:
                bank.add((f.col, f.row), ring)
                sample = ring
        elif water.sum() >= 200:  # as ring_sample: too few px make a poor palette
            bank.add((f.col, f.row), raw[water][::7])  # no bridge here: all its water is drawn river
        water = bridge_water(water, raw, bband, protected(deck_geom, gx, gy, span), members, sample)
        out = paint_water(raw, water, members, gx + ox, gy + oy)
        if not nd_geom.is_empty:
            out[nodata.nodata_mask(nd_geom, gx, gy, span, span)] = nodata.BACKGROUND
        (out_dir / owner).mkdir(parents=True, exist_ok=True)
        Image.fromarray(out[HALO:HALO + size, HALO:HALO + size]).save(out_dir / owner / f"{kname}.png")
        repainted += int(water[HALO:HALO + size, HALO:HALO + size].sum())
        return True

    for f in band:
        if not repaint_frame(f, defer_ok=True):
            deferred.append(f)
    for f in deferred:
        repaint_frame(f, defer_ok=False)
    used = sorted({owners[f.name][0] for f in band}, key=list(kmap).index)
    report = {"owners": used,
              "frames_written": {a: sum(1 for f in band if owners[f.name][0] == a) for a in used},
              "color_models": {a: {"render_water_median_rgb": models[a][0].tolist(), "color_threshold": models[a][1]}
                               for a in used},
              "ripple_offset_px": [ox, oy], "water_px_repainted": repainted,
              "bridge_fallback": {"frames": [f.name for f in deferred], "no_nearby_sample": no_sample},
              "frames": {a: {owners[f.name][1]: f.name for f in band if owners[f.name][0] == a} for a in used}}
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def known_for(cfg, args):
    """[{"cfg", "frames", "prompt", "stage"}] for a region run's known areas
    in precedence order, or []. --known-area (comma list) wins; otherwise
    the run's result.json (written by 15_joint_sample.py --collect) names
    them ("areas", or "area" for runs before several known areas)."""
    areas, prompt, stage = args.known_area, args.known_prompt or args.prompt, args.known_stage or "water"
    if areas:
        areas = [a.strip() for a in areas.split(",") if a.strip()]
    else:
        info = known_info(cfg["name"], args.prompt)
        if not info:
            return []
        areas = info.get("areas") or [info["area"]]
        prompt, stage = args.known_prompt or info["run"], args.known_stage or info.get("stage") or "water"
    out = []
    for a in areas:
        kcfg = load_config(a)
        out.append({"cfg": kcfg, "frames": area_setup(kcfg)[2], "prompt": prompt, "stage": stage})
    return out


def known_info(area, prompt):
    res = REPO_ROOT / "output" / area / "joint" / prompt / "result.json"
    return json.loads(res.read_text()).get("known") if res.exists() else None


def ripple_reference(cfg, args, known):
    """(root area name, offset px): ripples go in the root area's mosaic
    coordinates (regions.ripple_root: follow each run's first known area to
    the area drawn alone, South), the same reference for every region."""
    names = [k["cfg"]["name"] for k in known]

    def known_of(area):
        if area == cfg["name"]:
            return names
        info = known_info(area, args.prompt)
        return (info.get("areas") or [info["area"]]) if info else None

    root = ripple_root(cfg["name"], known_of)
    _, _, frames = area_setup(cfg)
    return root, ripple_offset(frames, area_setup(load_config(root))[2])


def scene_canopies(cfg, cam, x_origin, y_origin, size):
    """canopies(gx, gy, w, h) -> bool mask of the rendered tree canopies
    (scene trees, incl. woods_trees) in a mosaic view; discs bucketed by
    lattice cell so a view only checks its neighborhood."""
    from pixelphilly.scenes import scene_paths

    seen, trees = set(), []
    for rel in scene_paths(cfg):
        for t in json.loads((REPO_ROOT / rel).read_text())["trees"]:
            k = tuple(t)
            if k not in seen:
                seen.add(k)
                trees.append(t)
    buckets = {}
    for d in waterpaint.tree_discs(trees, cam, x_origin, y_origin):
        buckets.setdefault((int(d[0] // size), int(d[1] // size)), []).append(d)

    def canopies(gx, gy, w, h):
        near = [d for cx in range(int(gx // size) - 1, int((gx + w) // size) + 2)
                for cy in range(int(gy // size) - 1, int((gy + h) // size) + 2) for d in buckets.get((cx, cy), [])]
        return waterpaint.tree_mask(near, gx, gy, w, h)

    return canopies


def protect_for(cfg, frame, cam, x_origin, y_origin):
    """Vessels (config/vessels.json) and OSM piers (data/raw/<area>_piers.json)
    in mosaic px: never repainted as water (pixelphilly.vessels; Nov. 5, the
    color test had repainted hull sides, decks and a brick pier)."""
    from shapely.geometry import Polygon

    from pixelphilly import vessels

    if not cfg.get("vessels"):
        return Polygon()  # opt-in per area config ("vessels": true)
    return vessels.protect_geometry(cfg, frame, cam, x_origin, y_origin)


def bridges_for(cfg, frame, cam, x_origin, y_origin):
    """Bridge bands in mosaic px (pixelphilly.bridges): inside them the
    repaint only takes pixels the raw drawing drew as water (Nov. 5). Off
    with "bridge_bands": false."""
    from shapely.geometry import Polygon

    if cfg.get("bridge_bands") is False:
        return Polygon()
    return bridges.band_geometry(cfg, frame, cam, x_origin, y_origin)


def decks_for(cfg, frame, cam, x_origin, y_origin):
    """Bridge decks at water level (pixelphilly.bridges.deck_screen): never repainted."""
    from shapely.geometry import Polygon

    if cfg.get("bridge_bands") is False:
        return Polygon()
    return bridges.deck_screen(cfg, frame, cam, x_origin, y_origin)


def structures_for(cfg, frame, cam, x_origin, y_origin):
    """Whole screen region of the bridges modeled in 3D (pixelphilly.bridges
    .structure_protect_for; "bridge_structures": true), for the checks that
    treat a bridge as one object (invented-water scan, single-mosaic run).
    These bridges are clipped out of bridges_for and decks_for (Nov. 9).
    With "landmarks3d", the hand-modeled landmarks count too."""
    if cfg.get("landmarks3d"):
        return unary_union(structure_zones_for(cfg, frame, cam, x_origin, y_origin))
    return bridges.structure_protect_for(cfg, frame, cam, x_origin, y_origin)


def structure_zones_for(cfg, frame, cam, x_origin, y_origin):
    """(solid, members) of the bridges modeled in 3D (pixelphilly.bridges
    .structure_zones_for), for the per-frame repaint: deck, approach, pier,
    anchorage and tower prisms never repainted; cables and the hanger zone
    repainted where the drawing drew river (bridge_water). With
    "landmarks3d", the hand-modeled landmarks' prisms and roofs are added to
    the solid zone and their tubes (arch ribs, hangers, trusses) to the
    members (pixelphilly.landmarks3d.landmark_zones), so Boathouse Row and
    the Tacony-Palmyra aren't painted over as river."""
    solid, members = bridges.structure_zones_for(cfg, frame, cam, x_origin, y_origin)
    if cfg.get("landmarks3d"):
        from pixelphilly import landmarks3d

        ls, lmem = landmarks3d.landmark_zones(cfg, frame, cam, x_origin, y_origin)
        if ls is not None:  # None under PP_LANDMARKS3D=off (a baseline drawing)
            solid = unary_union([solid, ls])
            members = unary_union([members, lmem]).difference(solid)
    return solid, members


# Render-mask growth near a modeled bridge's solid parts. The default grow (a
# 5 px window, 2 px) is for buildings; the drawn deck edge, piers and towers
# sit a few px off the render's, so mask pixels within this reach of the
# solid region grow this much
STRUCTURE_GROW_PX = 8
# Render-mask growth inside a modeled bridge's members zone (cables and the
# hanger zone). The drawn hangers sit on the render's tubes, and the WWB's
# green-gray hangers are within COLOR_TOL of its drawn olive river, so the
# color test alone painted them out (Nov. 9 scratch run, frame_33_12). Kept
# small: hangers are about 15 px apart, and 8 px kept the whole zone's raw
# river (the tan band)
MEMBER_GROW_PX = 1  # 2 left a 1-2 px rim of raw river along each hanger


def never_repaint(mask_view, protect_geom, struct_geom, gx, gy, span, members_geom=None):
    """Pixels of a span x span view at (gx, gy) the repaint must leave as
    drawn: the render mask grown (2 px; STRUCTURE_GROW_PX near a modeled
    bridge's solid parts), vessels and piers, and the solid region.

    members_geom: a modeled bridge's cables and hanger zone. The render mask
    has the tubes in it, and grown STRUCTURE_GROW_PX around hangers about
    15 px apart it kept the zone's raw river (Nov. 9 review: the tan band
    between cable and deck). Inside it the mask grows only MEMBER_GROW_PX,
    plus vessels and piers (and the solid region, where the rasters touch);
    bridge_water keeps the drawn strokes that lie off the render's tubes."""
    out = waterpaint.grow(mask_view) | protected(protect_geom, gx, gy, span)
    sv = protected(struct_geom, gx, gy, span)
    mv = protected(members_geom, gx, gy, span)
    if sv.any():
        k = 2 * STRUCTURE_GROW_PX + 1
        near = np.asarray(Image.fromarray(sv.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(k))) > 127
        # Cable and hanger tubes are left out: where a cable nears the deck,
        # their 8 px grow reached past the members zone and kept a sliver of
        # raw river above the cable (Nov. 9 scratch run, WWB mid-span)
        out |= waterpaint.grow(mask_view & near & ~mv, k) | sv
    if mv.any():
        # Solid wins where the two zones' rasters touch at a shared edge
        thin = waterpaint.grow(mask_view, 2 * MEMBER_GROW_PX + 1)
        out[mv] = (thin | protected(protect_geom, gx, gy, span) | sv)[mv]
    return out


def bridge_water(water, raw, band, deck, members, sample):
    """The water mask made drawing-aware on bridges: bridge bands through
    bridges.refine (closing over ripple dashes; the water-level deck never
    water), a modeled bridge's members zone through bridges.refine_members
    (no closing, so hangers survive). Both compare with the same drawn-river
    sample."""
    water = bridges.refine(water, raw, band, deck, sample=sample)
    return bridges.refine_members(water, raw, members, sample=sample)


def paint_water(raw, water, members, gx, gy):
    """waterpaint.apply, with the drawn strokes kept inside a modeled
    bridge's members zone (the pixels there bridge_water left out of
    `water`) counted as water for the shore band, then put back as drawn.
    Otherwise every hanger gets a 4 px shore on each side, and the 12-15 px
    bays between hangers read as dark-framed windows (Nov. 9 scratch run)."""
    strokes = members & ~water
    if not strokes.any():
        return waterpaint.apply(raw.copy(), water, gx, gy, 1.0)
    out = waterpaint.apply(raw.copy(), water | strokes, gx, gy, 1.0)
    out[strokes] = raw[strokes]
    return out


def protected(geom, gx, gy, w, h=None):
    """Protection mask for a view (empty geometry: all False)."""
    h = w if h is None else h
    if geom is None or geom.is_empty:
        return np.zeros((h, w), bool)
    return waterpaint.rasterize_view(geom, gx, gy, 1.0, w, h)


def main_tiled(cfg, args, frame, cam, frames):
    """Frame-by-frame repaint for large areas. Each frame is processed with a
    HALO of its neighbors so shore bands and ripples continue across frame
    edges; the color model is sampled from all frames first."""
    size = cfg["camera"]["frame_px"]
    x_origin = min(f.x0 - f.col * size for f in frames)
    y_origin = min(f.y0 - f.row * size for f in frames)
    out_dir = area_dir(cfg, "postprocessed", args.prompt, "water")
    out_dir.mkdir(parents=True, exist_ok=True)
    renders = FrameReader(area_dir(cfg, "renders"), frames, size)
    masks = FrameReader(area_dir(cfg, "masks"), frames, size, "L")
    redraw_dir = area_dir(cfg, "redraws", args.prompt)
    known = known_for(cfg, args)
    if known:
        names = [k["cfg"]["name"] for k in known]
        prompt = known[0]["prompt"]
        found = sorted(p.parts[-5] for p in (REPO_ROOT / "output").glob(f"*/postprocessed/{prompt}/water_band/report.json"))
        sources = known_sources(frames, [(k["cfg"]["name"], k["frames"]) for k in known], prompt, known[0]["stage"],
                                REPO_ROOT, override_from=names + [a for a in found if a not in names + [cfg["name"]]])
        missing = [str(p) for _, _, p in sources.values() if not p.exists()]
        if missing:
            raise SystemExit(f"{len(missing)} finished known frames missing, e.g. {missing[:3]}")
        redraws = FrameReader(redraw_dir, frames, size,
                              paths=redraw_paths(frames, redraw_dir, known_paths={n: p for n, (_, _, p) in sources.items()}))
        root, (ox, oy) = ripple_reference(cfg, args, known)
        todo = frames_to_write(frames, redraw_dir)
        per_area = {a: sum(1 for o, _, _ in sources.values() if o == a) for a in names}
        print(f"region run next to {', '.join(names)}: {len(todo)} frames to repaint, {len(sources)} known-band frames "
              f"({per_area}); ripples in {root}'s coordinates, offset ({ox}, {oy}) px")
    else:
        redraws = FrameReader(redraw_dir, frames, size)
        ox, oy = 0, 0
        todo = frames
    nhd_geom = waterpaint.nhd_geometry(cfg, frame, cam, x_origin, y_origin)
    nd_geom = nodata.nodata_geometry(cfg, frame, cam, x_origin, y_origin)
    protect_geom = protect_for(cfg, frame, cam, x_origin, y_origin)
    bridge_geom = bridges_for(cfg, frame, cam, x_origin, y_origin)
    deck_geom = decks_for(cfg, frame, cam, x_origin, y_origin)
    struct_geom, members_geom = structure_zones_for(cfg, frame, cam, x_origin, y_origin)

    # Color model of open water from the render, sampled across all frames
    samples = []
    for f in frames:
        gx, gy = f.col * size, f.row * size
        nhd = waterpaint.rasterize_view(nhd_geom, gx, gy, 1.0, size, size)
        if nhd.sum() < 5000:
            continue
        core = np.asarray(Image.fromarray(nhd.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(31))) > 127
        b = waterpaint.grow(masks.frame(f.col, f.row) > 127)
        samples.append(renders.frame(f.col, f.row)[core & ~b][::7])
    sample = np.concatenate(samples).astype(int)
    median = np.median(sample, axis=0)
    typical = np.median(np.abs(sample - median).max(axis=1))
    threshold = max(30.0, 4.0 * float(typical))
    # Mapped water outside NHD (City PWD polygons, e.g. the Manayunk Canal),
    # each with its own color model (pixelphilly.waterpaint.body_models)
    pwd = waterpaint.water_geometry(cfg, frame, cam, x_origin, y_origin, "water")
    # Golf water hazards (OSM) count as water bodies too: the body model's
    # uniform-surface test keeps only those the 2024 aerial shows as water
    hz = waterpaint.golf_hazard_geometry(cfg, frame, cam, x_origin, y_origin)
    pwd = unary_union([pwd, hz]) if not hz.is_empty else pwd
    pwd_polys = [] if pwd.is_empty else list(getattr(pwd, "geoms", [pwd]))
    canopies = scene_canopies(cfg, cam, x_origin, y_origin, size) if pwd_polys else None

    def no_water(gx, gy, w, h):
        """Buildings (grown) and rendered tree canopies: never body water."""
        return waterpaint.grow(masks.region(gx, gy, w, h) > 127) | canopies(gx, gy, w, h)

    bodies = waterpaint.body_models(
        pwd_polys, nhd_geom,
        ((f.col * size, f.row * size, renders.frame(f.col, f.row), no_water(f.col * size, f.row * size, size, size))
         for f in frames)) if pwd_polys else []

    repainted = cleared = 0
    # Drawn-river samples by frame, for frames whose river lies wholly inside
    # bridge bands (pixelphilly.bridges.SampleBank; Nov. 8): those are set
    # aside and repainted last, with colors from the nearest frames
    bank = bridges.SampleBank()
    deferred, no_sample = [], []

    def repaint_frame(f, defer_ok):
        """Repaint one frame and write it; returns False (nothing written)
        when defer_ok and its bridge bands have no drawn river nearby."""
        nonlocal repainted, cleared
        gx, gy = f.col * size - HALO, f.row * size - HALO
        span = size + 2 * HALO
        render = renders.region(gx, gy, span, span)
        bmask = never_repaint(masks.region(gx, gy, span, span) > 127, protect_geom, struct_geom, gx, gy, span,
                              members_geom)
        nhd = waterpaint.rasterize_view(nhd_geom, gx, gy, 1.0, span, span)
        water = waterpaint.water_mask(render, nhd, bmask, median, threshold)
        if bodies:
            water |= waterpaint.body_water(bodies, render, bmask | canopies(gx, gy, span, span), gx, gy)
        raw = redraws.region(gx, gy, span, span)
        band = protected(bridge_geom, gx, gy, span)
        members = protected(members_geom, gx, gy, span)
        sample = None
        if (band | members).any() and water.any():
            ring = bridges.ring_sample(water, raw, band | members)
            if ring is None:
                if defer_ok:
                    return False
                sample = bank.near((f.col, f.row))
                if sample is None:
                    no_sample.append(f.name)
            else:
                bank.add((f.col, f.row), ring)
                sample = ring  # the same sample refine() would take itself
        elif water.sum() >= 200:  # as ring_sample: too few px make a poor palette
            bank.add((f.col, f.row), raw[water][::7])  # no bridge here: all its water is drawn river
        water = bridge_water(water, raw, band, protected(deck_geom, gx, gy, span), members, sample)
        out = paint_water(raw, water, members, gx + ox, gy + oy)
        if not nd_geom.is_empty:
            # Mask over the haloed region, so growth reaches in from neighbors
            nd = nodata.nodata_mask(nd_geom, gx, gy, span, span)
            out[nd] = nodata.BACKGROUND
            cleared += int(nd[HALO:HALO + size, HALO:HALO + size].sum())
        Image.fromarray(out[HALO:HALO + size, HALO:HALO + size]).save(out_dir / f"{f.name}.png")
        repainted += int(water[HALO:HALO + size, HALO:HALO + size].sum())
        return True

    for f in todo:
        if not repaint_frame(f, defer_ok=True):
            deferred.append(f)
    for f in deferred:
        repaint_frame(f, defer_ok=False)
    if deferred:
        print(f"bridge bands: {len(deferred)} frames repainted with nearby river colors: "
              f"{[f.name for f in deferred]}; no nearby sample: {no_sample}")

    if not known:
        cols = max(f.col for f in frames) + 1
        rows = max(f.row for f in frames) + 1
        mosaic = Image.new("RGB", (cols * size, rows * size))
        for f in frames:
            mosaic.paste(Image.open(out_dir / f"{f.name}.png"), (f.col * size, f.row * size))
        mosaic.save(out_dir / "mosaic.png")
    report = {"render_water_median_rgb": [round(v, 1) for v in median.tolist()],
              "color_threshold": round(float(threshold), 1), "water_px_repainted": repainted,
              "nodata_px_cleared": cleared, "mode": "per-frame with halo", "halo_px": HALO,
              "water_bodies": [{"median_rgb": [round(v, 1) for v in m.tolist()], "threshold": round(float(t), 1),
                                "area_px": round(g.area)} for g, m, t in bodies]}
    report["bridge_fallback"] = {"frames": [f.name for f in deferred], "no_nearby_sample": no_sample}
    if known:
        band_report = repaint_band(cfg, args, frame, cam, frames, known, sources, (ox, oy), x_origin, y_origin, bank)
        report["known_band_repaint"] = {k: v for k, v in band_report.items() if k != "frames"}
    if known:
        report["region"] = {"known_areas": names, "known_band_frames": per_area, "frames_written": len(todo),
                            "ripple_root": root, "ripple_offset_px": [ox, oy],
                            "mosaic_png": "skipped (16_build_tiles.py --areas)"}
    if args.invented_water == "fix":
        report["invented_water"] = fix_invented_water(cfg, frame, cam, frames, args, out_dir, ripple=(ox, oy))
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


# --- invented water on land (pixelphilly.invented_water) ----------------------
# Sizes in px at v18's 0.293 m/px; each is a ground size, so the functions
# below scale it to the area's camera (projection.scaled_px; v19, Dec. 1)
INVENTED_HALO = 128  # px of context around each frame when looking for blobs (~38 m)
WATER_MARGIN_PX = 24  # mapped water (NHD, PWD) grown by ~7 m: shores and piers stay the repaint's business
POOL_RADIUS_PX = 85  # ~25 m: a blob this close to a City pool point is that pool


def invented_water_context(cfg, frame, cam, x_origin, y_origin):
    """(mapped water grown by WATER_MARGIN_PX, City pool points, NWI wetlands)
    in mosaic px."""
    from shapely.geometry import shape

    water = unary_union([waterpaint.water_geometry(cfg, frame, cam, x_origin, y_origin, s)
                         for s in ("water_nhd", "water")]
                        + [waterpaint.golf_hazard_geometry(cfg, frame, cam, x_origin, y_origin)]).buffer(
        scaled_px(WATER_MARGIN_PX, cfg["camera"]["meters_per_pixel"]))
    pools = []
    path = REPO_ROOT / "data" / "raw" / f"{cfg['name']}_pools.geojson"
    if path.exists():
        for feat in json.loads(path.read_text())["features"]:
            if feat.get("geometry"):
                g = shape(feat["geometry"]).centroid
                e, n = frame.to_local([g.x], [g.y])
                sx, sy = cam.world_to_screen(np.asarray(e), np.asarray(n), 0.0)
                pools.append((float(sx[0]) - x_origin, float(sy[0]) - y_origin))
    wetlands = waterpaint.water_geometry(cfg, frame, cam, x_origin, y_origin, "wetlands")
    return water, pools, wetlands


def courtyard_geometry(cfg, frame, cam, x_origin, y_origin):
    """Courtyard holes of the City's building footprints, in mosaic px at
    ground level (pixelphilly.invented_water.courtyard_lawn)."""
    from shapely.geometry import Polygon, shape

    path = REPO_ROOT / "data" / "raw" / f"{cfg['name']}_buildings.geojson"
    holes = []
    if path.exists():
        for feat in json.loads(path.read_text())["features"]:
            if not feat.get("geometry"):
                continue
            g = shape(feat["geometry"])
            for poly in getattr(g, "geoms", [g]):
                for ring in getattr(poly, "interiors", []):
                    lon, lat = np.asarray(ring.coords).T
                    e, n = frame.to_local(lon, lat)
                    sx, sy = cam.world_to_screen(np.asarray(e), np.asarray(n), 0.0)
                    p = Polygon(np.column_stack([sx - x_origin, sy - y_origin])).buffer(0)
                    if not p.is_empty:
                        holes.append(p)
    return unary_union(holes) if holes else Polygon()


def scan_invented_water(cfg, frames, size, drawing, renders, masks, water_geom, pools, wetlands_geom=None,
                        holds=(), courtyards_geom=None, protect_geom=None, ripple=(0, 0)):
    """Look for invented water frame by frame, each with INVENTED_HALO of
    context. Returns (blobs, repaired): blobs as logged in report.json
    (frame, area_px, bbox in mosaic px, exempt), merged across frames;
    repaired: {frame name: repaired frame array} for frames with a
    non-exempt blob (nothing is written here). ripple: the region's ripple
    offset (ripple_reference), so shore water's ripples match the repaint's."""
    from pixelphilly import invented_water as iw

    mpp = cfg["camera"]["meters_per_pixel"]
    halo = scaled_px(INVENTED_HALO, mpp)
    pool_r = scaled_px(POOL_RADIUS_PX, mpp)
    min_area = scaled_px(iw.MIN_AREA_PX, mpp, power=2)
    reach = scaled_px(iw.COURTYARD_REACH_PX, mpp)
    # Shore water reach is measured from the raw mapped water; `ok` below is
    # already grown by the water margin, so take the margin off
    shore_reach = iw.SHORE_REACH_M / mpp - scaled_px(WATER_MARGIN_PX, mpp)
    found, repaired = [], {}
    for f in frames:
        gx, gy = f.col * size - halo, f.row * size - halo
        span = size + 2 * halo
        d = drawing.region(gx, gy, span, span)
        r = renders.region(gx, gy, span, span)
        bmask = waterpaint.grow(masks.region(gx, gy, span, span) > 127, 9) | protected(protect_geom, gx, gy, span)
        ok = waterpaint.rasterize_view(water_geom, gx, gy, 1.0, span, span) if not water_geom.is_empty else \
            np.zeros((span, span), bool)
        local_pools = [(x - gx, y - gy) for x, y in pools if -500 < x - gx < span + 500 and -500 < y - gy < span + 500]
        wet = (waterpaint.rasterize_view(wetlands_geom, gx, gy, 1.0, span, span)
               if wetlands_geom is not None and not wetlands_geom.is_empty else None)
        blobs = iw.find_blobs(d, r, ok, bmask, pools_px=local_pools, pool_radius_px=pool_r, min_area=min_area,
                              wetlands=wet)
        # Lawn the model invented in a paved courtyard (City Hall, v5); the
        # silhouettes are used ungrown so courtyards stay open
        if courtyards_geom is not None and not courtyards_geom.is_empty:
            holes = waterpaint.rasterize_view(courtyards_geom, gx, gy, 1.0, span, span)
            blobs += iw.courtyard_lawn(d, r, masks.region(gx, gy, span, span) > 127, holes, min_area=min_area,
                                       reach_px=reach)
        blobs = iw.apply_holds(blobs, gx, gy, holds)
        iw.mark_shore_water(blobs, ok, shore_reach)
        h0, h1 = halo, halo + size
        mine = [b for b in blobs if b["bbox"][0] < h1 and b["bbox"][2] > h0 and b["bbox"][1] < h1 and b["bbox"][3] > h0]
        for b in mine:
            x0, y0, x1, y1 = b["bbox"]
            found.append({"frame": f.name, "area_px": b["area_px"], "bbox": [x0 + gx, y0 + gy, x1 + gx, y1 + gy],
                          "exempt": b["exempt"], "kind": b.get("kind", "invented water")})
        if any(not b["exempt"] for b in mine):
            repaired[f.name] = iw.repair(d, r, mine, ripple_origin=(gx + ripple[0], gy + ripple[1]))[h0:h1, h0:h1]
    # One entry per blob: frames that saw the same blob share an overlapping bbox
    merged = []
    for b in sorted(found, key=lambda b: -b["area_px"]):
        x0, y0, x1, y1 = b["bbox"]
        hit = next((m for m in merged if x0 < m["bbox"][2] and x1 > m["bbox"][0] and y0 < m["bbox"][3]
                    and y1 > m["bbox"][1] and m["exempt"] == b["exempt"] and m["kind"] == b["kind"]), None)
        if hit:
            hit["frames"].append(b["frame"])
            hit["bbox"] = [min(x0, hit["bbox"][0]), min(y0, hit["bbox"][1]), max(x1, hit["bbox"][2]),
                           max(y1, hit["bbox"][3])]
        else:
            merged.append({"frames": [b["frame"]], "area_px": b["area_px"], "bbox": list(b["bbox"]),
                           "exempt": b["exempt"], "kind": b["kind"]})
    return merged, repaired


def load_holds(cfg):
    """Reviewed hold list for this area (config/invented_water_holds.json):
    flags a person couldn't confirm as invented, left as drawn."""
    path = REPO_ROOT / "config" / "invented_water_holds.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    holds = data.get(cfg["name"], [])
    # The boxes were reviewed in the area's mosaic px at _meters_per_pixel
    # (v18's 0.293). At another scale the same mosaic px is other ground, and
    # the v19 pilot erased a held garden pond (Dec. 1). The camera is a pure
    # scale about the shared projection origin, so a box maps to a box:
    # screen px scale by old/new mpp, then shift by each lattice's origin.
    # Corners round outward so the box never shrinks.
    mpp, was = cfg["camera"]["meters_per_pixel"], data.get("_meters_per_pixel", 0.293)
    if not holds or mpp == was:
        return holds
    import math

    from pixelphilly.regions import mosaic_origin

    old = {**cfg, "camera": {**cfg["camera"], "meters_per_pixel": was}}
    (ox, oy), (nx, ny) = mosaic_origin(area_setup(old)[2]), mosaic_origin(area_setup(cfg)[2])
    k = was / mpp
    out = []
    for h in holds:
        x0, y0, x1, y1 = h["bbox"]
        box = [math.floor((x0 + ox) * k - nx), math.floor((y0 + oy) * k - ny),
               math.ceil((x1 + ox) * k - nx), math.ceil((y1 + oy) * k - ny)]
        out.append({**h, "bbox": box})
    return out


def fix_invented_water(cfg, frame, cam, frames, args, out_dir, ripple=(0, 0)):
    """--invented-water fix: after the repaint, scan the finished frames and
    rewrite those with invented water. Returns the report entry."""
    size = cfg["camera"]["frame_px"]
    x_origin = min(f.x0 - f.col * size for f in frames)
    y_origin = min(f.y0 - f.row * size for f in frames)
    done = [f for f in frames if (out_dir / f"{f.name}.png").exists()]
    water_geom, pools, wetlands = invented_water_context(cfg, frame, cam, x_origin, y_origin)
    blobs, repaired = scan_invented_water(
        cfg, done, size, FrameReader(out_dir, done, size), FrameReader(area_dir(cfg, "renders"), frames, size),
        FrameReader(area_dir(cfg, "masks"), frames, size, "L"), water_geom, pools, wetlands,
        holds=load_holds(cfg), courtyards_geom=courtyard_geometry(cfg, frame, cam, x_origin, y_origin),
        protect_geom=unary_union([protect_for(cfg, frame, cam, x_origin, y_origin),
                                  bridges_for(cfg, frame, cam, x_origin, y_origin),
                                  structures_for(cfg, frame, cam, x_origin, y_origin)]), ripple=ripple)
    for name, img in repaired.items():
        Image.fromarray(img).save(out_dir / f"{name}.png")
    print(f"invented water: {sum(not b['exempt'] for b in blobs)} blobs repaired in {len(repaired)} frames, "
          f"{sum(bool(b['exempt']) for b in blobs)} exempt; "
          f"{sum(b['kind'] == 'shore water' and not b['exempt'] for b in blobs)} of the repaired painted as shore water")
    from pixelphilly.invented_water import MIN_AREA_PX

    return {"blobs": blobs, "frames_rewritten": sorted(repaired),
            "min_area_px": scaled_px(MIN_AREA_PX, cfg["camera"]["meters_per_pixel"], power=2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="redraw_v3")
    ap.add_argument("--known-area", help="region runs: areas already drawn next to this one, comma list in "
                    "precedence order (default: from the "
                    "run's result.json)")
    ap.add_argument("--known-prompt", help="the known area's run (default: --prompt, or result.json's)")
    ap.add_argument("--known-stage", help="the known area's finished stage (default water)")
    ap.add_argument("--invented-water", choices=["off", "fix"], default="off",
                    help="fix: after the repaint, find water the model drew on open ground and repaint it from "
                    "the render (pixelphilly.invented_water; every blob logged in report.json). Dry run: "
                    "scripts/10b_scan_invented_water.py")
    args = ap.parse_args()

    cfg = load_config()
    if cfg.get("render_tile_frames"):
        frame, cam, frames = area_setup(cfg)
        main_tiled(cfg, args, frame, cam, frames)
        return
    frame, cam, frames = area_setup(cfg)
    size = cfg["camera"]["frame_px"]
    cols = max(f.col for f in frames) + 1
    rows = max(f.row for f in frames) + 1
    x_origin = min(f.x0 for f in frames)
    y_origin = min(f.y0 for f in frames)
    W, H = cols * size, rows * size

    redraw_dir = area_dir(cfg, "redraws", args.prompt)
    out_dir = area_dir(cfg, "postprocessed", args.prompt, "water")
    out_dir.mkdir(parents=True, exist_ok=True)

    redraw = np.asarray(load_mosaic(frames, size, redraw_dir, cols, rows)).copy()
    render = np.asarray(Image.open(area_dir(cfg, "renders", "mosaic.png")).convert("RGB"))
    buildings = waterpaint.grow(np.asarray(load_mosaic(frames, size, area_dir(cfg, "masks"), cols, rows, "L")) > 127)

    nhd_geom = waterpaint.nhd_geometry(cfg, frame, cam, x_origin, y_origin)
    buildings |= protected(protect_for(cfg, frame, cam, x_origin, y_origin), 0, 0, W, H)
    buildings |= protected(structures_for(cfg, frame, cam, x_origin, y_origin), 0, 0, W, H)
    nhd = waterpaint.rasterize_view(nhd_geom, 0, 0, 1.0, W, H)
    median, threshold = waterpaint.color_model(render, nhd, buildings)
    water = waterpaint.water_mask(render, nhd, buildings, median, threshold)

    before = seam_ratio(redraw, size)
    out = waterpaint.apply(redraw, water)
    nd_geom = nodata.nodata_geometry(cfg, frame, cam, x_origin, y_origin)
    cleared = 0
    if not nd_geom.is_empty:
        nd = nodata.nodata_mask(nd_geom, 0, 0, W, H)
        out[nd] = nodata.BACKGROUND
        cleared = int(nd.sum())
    after = seam_ratio(out, size)

    Image.fromarray(out).save(out_dir / "mosaic.png")
    Image.fromarray((water * 255).astype(np.uint8)).save(out_dir / "water_mask.png")
    for f in frames:
        Image.fromarray(out[f.row * size : (f.row + 1) * size, f.col * size : (f.col + 1) * size]).save(
            out_dir / f"{f.name}.png"
        )

    report = {
        "render_water_median_rgb": [round(v, 1) for v in median.tolist()],
        "color_threshold": round(float(threshold), 1),
        "water_px_repainted": int(water.sum()),
        "nhd_px": int(nhd.sum()),
        "nhd_px_kept_not_water": int((nhd & ~water).sum()),
        "nodata_px_cleared": cleared,
        "seam_ratio_before": round(before, 3),
        "seam_ratio_after": round(after, 3),
    }
    if args.invented_water == "fix":
        report["invented_water"] = fix_invented_water(cfg, frame, cam, frames, args, out_dir)
        if report["invented_water"]["frames_rewritten"]:
            mosaic = Image.open(out_dir / "mosaic.png").convert("RGB")
            for f in frames:
                if f.name in report["invented_water"]["frames_rewritten"]:
                    mosaic.paste(Image.open(out_dir / f"{f.name}.png"), (f.col * size, f.row * size))
            mosaic.save(out_dir / "mosaic.png")
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
