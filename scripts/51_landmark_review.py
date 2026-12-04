"""Phase 2 review sheet for the pilot landmarks (docs/landmarks_plan.md).

For each spot config/atlas_lm_<slug>.json, one row of crops around the
landmark, every one covering the same ground through the spot's camera:
  v18 map            output/landmarks/selection/<slug>_map.jpg (49_landmark_index)
  render, model      output/<area>/renders_model/ (52_landmark_pilot), else renders/
  drawing, baseline  run qwen_joint_light8_lmbase (PP_LANDMARKS3D=off)
  drawing, model     run qwen_joint_light8_lm
  reference photo    output/landmarks/selection/<slug>_ref.jpg
plus the landmark's QA (prisms, parts replaced, landmark_fit) and, for each
drawing, the quality measures the scale test uses (48_scale_test.py:
border seam, flat share, invented color, worst registration shift and
invented-water blobs). A crop is left out until its drawing exists.

Writes output/landmarks/pilot_review/index.html and its images.

With --paint (the bespoke paint pass, Nov. 27), a renders-only sheet in
output/landmarks/paint_review/: the v18 map, the pilot's render
(renders_model/), the new render (renders/, after rebuilding the spot), the
pilot's drawing with the model and the reference photo. Nothing is drawn.

Usage (Phase 3): uv run python scripts/51_landmark_review.py --batch classical
Usage (everything): uv run python scripts/51_landmark_review.py --all
Usage: uv run python scripts/51_landmark_review.py [slugs]
       uv run python scripts/51_landmark_review.py --paint [slugs]
"""

import argparse
import html
import importlib.util
import json
import shutil

import numpy as np
from PIL import Image

from pixelphilly import landmarks3d as lm
from pixelphilly.projection import REPO_ROOT, IsoCamera, area_dir, area_setup, load_config
from pixelphilly.regions import mosaic_origin

PILOT = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]["pilot"]
RUNS = [("base", "qwen_joint_light8_lmbase", "Drawing without the model (baseline)"),
        ("model", "qwen_joint_light8_lm", "Drawing with the model")]
OUT = REPO_ROOT / "output" / "landmarks" / "pilot_review"
SEL = REPO_ROOT / "output" / "landmarks" / "selection"
CROP_PAD_PX = 60
SHOW_PX = 900
CSS = """:root{--bg:#fafaf8;--fg:#1d1d1b;--mut:#5c5c58;--card:#fff;--line:#ddd}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#161614;--fg:#eee;--mut:#aaa;--card:#22221f;--line:#3a3a36}}
body{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0;padding:16px}
h1{font-size:22px;margin:0 0 6px}h2{font-size:19px;margin:28px 0 6px}p{max-width:950px;color:var(--mut)}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
figure img{width:100%;display:block}figcaption{padding:6px 10px;font-size:13px;color:var(--mut)}
table{border-collapse:collapse;font-size:13px;margin:8px 0}td,th{padding:3px 10px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}"""


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def landmark_box(slug, cfg, frames):
    """Mosaic-pixel box around the landmark model, padded."""
    frame, _, _ = area_setup(cfg)
    cam = IsoCamera.from_config(cfg)
    res = lm.build_one(slug, frame)
    pts = [(p[0], p[1], z) for b in res["buildings"] for p in b["polys"][0][0] for z in (b.get("z0", 0.0), b["h"])]
    pts += [tuple(p) for f in res["facets"] for t in f["t"] for p in t]
    pts += [tuple(p) for t in res["tubes"] for p in t["pts"]]
    P = np.asarray(pts, float)
    sx, sy = cam.world_to_screen(P[:, 0], P[:, 1], P[:, 2])
    ox, oy = mosaic_origin(frames)
    sx, sy = np.asarray(sx) - ox, np.asarray(sy) - oy
    return (int(sx.min()) - CROP_PAD_PX, int(sy.min()) - CROP_PAD_PX, int(sx.max()) + CROP_PAD_PX,
            int(sy.max()) + CROP_PAD_PX)


def crop_of(style, cfg, folder, box, out):
    if folder is None or not folder.exists():
        return False
    img, have = style.mosaic(cfg, folder)
    if not have:
        return False
    # A bridge's approach decks run up to 6 km (50_landmark_measure.py
    # APPROACH_MAX_M), far past its 500 m spot, so the model's box can be
    # hundreds of megapixels; only the part the spot rendered is worth showing.
    box = (max(box[0], 0), max(box[1], 0), min(box[2], img.width), min(box[3], img.height))
    c = img.crop(box)
    c.thumbnail((SHOW_PX, SHOW_PX))
    c.save(out, quality=88)
    return True


def quality(style, cfg, folder, renders):
    from pixelphilly.qa import flat_share, registration_shift
    from pixelphilly.trainset_clean import invented_color_share

    _, _, frames = area_setup(cfg)
    if not all((folder / f"{f.name}.png").exists() for f in frames):
        return None
    s = cfg["camera"]["frame_px"]
    img, have = style.mosaic(cfg, folder)
    flats, colors, shifts = [], [], []
    for f in frames:
        d = np.asarray(Image.open(folder / f"{f.name}.png").convert("RGB"))
        r = np.asarray(Image.open(renders / f"{f.name}.png").convert("RGB"))
        flats.append(flat_share(d))
        colors.append(invented_color_share(r, d))
        shifts.append(max(abs(x) for x in registration_shift(Image.fromarray(r), Image.fromarray(d))))
    water = None
    rep = folder / "report.json"
    if rep.exists():
        iw = json.loads(rep.read_text()).get("invented_water")
        if iw:
            water = sum(1 for b in iw["blobs"] if not b["exempt"])
    return {"seam": round(style.border_seam(img, have, s), 3), "flat": round(float(np.mean(flats)), 3),
            "invented_color_pct": round(100 * float(np.mean(colors)), 2), "max_shift_px": int(max(shifts)),
            "invented_water_blobs": water}


def paint_sheet(style, slugs, out=None, title="Landmark paint: renders before and after", first="Pilot drawing",
                tag="paint", later="Paint drawing (Nov. 27)"):
    """The renders-and-drawings sheet: for each landmark the v18 map, the
    pilot render, the current render (or the one the paint drawing was made
    from), the drawings that exist, the reference photo and each drawing's
    quality measures. Written to output/landmarks/paint_review/ or, for a
    Phase 3 batch (--batch), output/landmarks/review_<batch>/. tag names
    the later round of drawings (run qwen_joint_light8_lm_<tag>, from
    52_landmark_pilot.py --tag, with its render set aside as
    renders_model_<tag>); later is its caption."""
    out = out or REPO_ROOT / "output" / "landmarks" / "paint_review"
    out.mkdir(parents=True, exist_ok=True)
    man = {x["slug"]: x for x in json.loads((REPO_ROOT / "data/landmarks/manifest.json").read_text())["landmarks"]}
    h = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Landmark Paint Review</title><style>{CSS}</style>",
         f"<h1>{html.escape(title)}</h1>",
         "<p>Each row covers the same ground at 0.2 m/px. The pilot render and drawing are from Nov. 26; the new "
         "render has the bespoke paint (Nov. 27). Where the paint has been drawn (run "
         "qwen_joint_light8_lm_paint, 52_landmark_pilot.py --tag paint), the drawing follows it, with its "
         "quality measures next to the pilot drawing's.</p>"]
    for slug in slugs:
        cfg = load_config(f"atlas_lm_{slug}")
        _, _, frames = area_setup(cfg)
        box = landmark_box(slug, cfg, frames)
        name = man.get(slug, {}).get("name", slug)
        cells = []
        if (SEL / f"{slug}_map.jpg").exists():
            shutil.copy(SEL / f"{slug}_map.jpg", out / f"{slug}_map.jpg")
            cells.append((f"{slug}_map.jpg", "v18 map"))
        paint_run = f"{RUNS[1][1]}_{tag}"
        drawn = style.drawn_dir(cfg, paint_run)
        # the render the paint drawing was made from, if drawn (52 copies it
        # aside); otherwise the current render
        painted = area_dir(cfg, f"renders_model_{tag}")
        for folder, cell, cap in ((area_dir(cfg, "renders_model"), "pilot_render", "Pilot render (Nov. 26)"),
                                 (painted if painted.exists() else area_dir(cfg, "renders"), "render", "New render, with paint"),
                                 (style.drawn_dir(cfg, RUNS[1][1]), "pilot_drawing", f"{first} with the model"),
                                 (drawn, f"{tag}_drawing", later)):
            if crop_of(style, cfg, folder, box, out / f"{slug}_{cell}.jpg"):
                cells.append((f"{slug}_{cell}.jpg", cap))
        for run, label in ((RUNS[1][1], first), (paint_run, later)):
            q = quality(style, cfg, style.drawn_dir(cfg, run), area_dir(cfg, "renders"))
            if q:
                cells.append((None, f"{label}: " + ", ".join(f"{k} {v}" for k, v in q.items())))
        if (SEL / f"{slug}_ref.jpg").exists():
            shutil.copy(SEL / f"{slug}_ref.jpg", out / f"{slug}_ref.jpg")
            cells.append((f"{slug}_ref.jpg", "Reference photo"))
        h.append(f"<h2>{html.escape(name)}</h2><div class=row>")
        h += [f"<figure><img src='{src}' alt='{html.escape(name)}: {html.escape(cap)}'><figcaption>{html.escape(cap)}"
              f"</figcaption></figure>" for src, cap in cells if src]
        h += [f"<p class=q>{html.escape(cap)}</p>" for src, cap in cells if not src]
        h.append("</div>")
    (out / "index.html").write_text("\n".join(h))
    print("->", out / "index.html")


def latest_drawing(cfg):
    """(run, folder, rounds) of the spot's newest drawing with the model: the
    most recently created qwen_joint_light8_lm* run (not the lmbase
    baseline), and how many such runs there are. (None, None, 0) if none."""
    red = area_dir(cfg, "redraws")
    runs = [d for d in red.glob(RUNS[1][1] + "*") if d.is_dir()] if red.exists() else []
    if not runs:
        return None, None, 0
    run = max(runs, key=lambda d: d.stat().st_mtime).name
    return run, style_drawn_dir(cfg, run), len(runs)


def style_drawn_dir(cfg, run):
    post = area_dir(cfg, "postprocessed", run, "water")
    return post if post.exists() else area_dir(cfg, "redraws", run)


def all_sheet(style, out=REPO_ROOT / "output" / "landmarks" / "review_all"):
    """One page for every landmark in config/landmarks/batches.json, batch by
    batch: the v18 map, the current render (renders/, today's code), the
    newest drawing with the model and the reference photo, plus a summary
    table of each newest drawing's quality measures."""
    out.mkdir(parents=True, exist_ok=True)
    batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
    man = {x["slug"]: x for x in json.loads((REPO_ROOT / "data/landmarks/manifest.json").read_text())["landmarks"]}
    rows, sections, measures = [], [], {}
    for batch, slugs in batches.items():
        sec = []
        for slug in slugs:
            name = man.get(slug, {}).get("name", slug)
            cfg = load_config(f"atlas_lm_{slug}")
            _, _, frames = area_setup(cfg)
            box = landmark_box(slug, cfg, frames)
            cells = []
            if (SEL / f"{slug}_map.jpg").exists():
                shutil.copy(SEL / f"{slug}_map.jpg", out / f"{slug}_map.jpg")
                cells.append((f"{slug}_map.jpg", "v18 map"))
            if crop_of(style, cfg, area_dir(cfg, "renders"), box, out / f"{slug}_render.jpg"):
                cells.append((f"{slug}_render.jpg", "Current render"))
            run, folder, rounds = latest_drawing(cfg)
            q = None
            if run and crop_of(style, cfg, folder, box, out / f"{slug}_drawing.jpg"):
                cells.append((f"{slug}_drawing.jpg", f"Newest drawing ({run.replace(RUNS[1][1], 'lm') or 'lm'})"))
                tag = run[len(RUNS[1][1]):]
                rd = area_dir(cfg, f"renders_model{tag}")
                q = quality(style, cfg, folder, rd if rd.exists() else area_dir(cfg, "renders"))
            if (SEL / f"{slug}_ref.jpg").exists():
                shutil.copy(SEL / f"{slug}_ref.jpg", out / f"{slug}_ref.jpg")
                cells.append((f"{slug}_ref.jpg", "Reference photo"))
            measures[slug] = {"batch": batch, "run": run, "rounds": rounds, "quality": q}
            rows.append((slug, name, batch, run, rounds, q))
            sec.append((slug, name, cells))
            print(slug, run, rounds, q, flush=True)
        sections.append((batch, sec))
    (out / "measures.json").write_text(json.dumps(measures, indent=2) + "\n")
    drawn = sum(1 for r in rows if r[3])
    h = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Landmark Review</title><style>{CSS}"
         ".wrap{overflow-x:auto}a{color:inherit}</style>",
         "<h1>v19 landmarks: every model so far</h1>",
         f"<p>{len(rows)} landmarks in {len(batches)} batches; {drawn} drawn with their models. Each row covers the "
         "same ground: the v18 map, today's render (the current code, which may be newer than the drawing), the newest "
         "drawing with the model and the reference photo. Quality measures are the scale test's: border seam (lower is "
         "better), flat share, invented color, worst registration shift and invented-water blobs.</p>",
         "<div class=wrap><table><tr><th>Landmark</th><th>Batch</th><th>Rounds</th><th>Seam</th><th>Flat</th>"
         "<th>Invented color %</th><th>Max shift px</th><th>Invented water</th></tr>"]
    for slug, name, batch, run, rounds, q in rows:
        q = q or {}
        h.append(f"<tr><td><a href='#{slug}'>{html.escape(name)}</a></td><td>{batch}</td><td>{rounds}</td>"
                 + "".join(f"<td>{q.get(k, '')}</td>" for k in
                           ("seam", "flat", "invented_color_pct", "max_shift_px", "invented_water_blobs")) + "</tr>")
    h.append("</table></div>")
    for batch, sec in sections:
        h.append(f"<h2 style='margin-top:40px'>Batch: {html.escape(batch)}</h2>")
        for slug, name, cells in sec:
            h.append(f"<h3 id='{slug}'>{html.escape(name)}</h3><div class=row>")
            h += [f"<figure><img loading=lazy src='{src}' alt='{html.escape(name)}: {html.escape(cap)}'>"
                  f"<figcaption>{html.escape(cap)}</figcaption></figure>" for src, cap in cells]
            h.append("</div>")
    (out / "index.html").write_text("\n".join(h))
    print("->", out / "index.html")


def region_crop(cfg, folder, bounds, max_px=1400):
    """A crop of a region's frames (folder/<frame>.png) covering screen-space
    bounds (x0, y0, x1, y1; the regions' shared screen space), scaled so its
    longer side is at most max_px; None if no frame there is rendered.
    Frames not rendered stay gray."""
    _, _, frames = area_setup(cfg)
    x0, y0, x1, y1 = (int(v) for v in bounds)
    canvas = Image.new("RGB", (x1 - x0, y1 - y0), (128, 128, 128))
    got = 0
    for f in frames:
        if f.x0 + f.size <= x0 or f.x0 >= x1 or f.y0 + f.size <= y0 or f.y0 >= y1:
            continue
        path = folder / f"{f.name}.png"
        if path.exists():
            canvas.paste(Image.open(path).convert("RGB"), (int(f.x0 - x0), int(f.y0 - y0)))
            got += 1
    if not got:
        return None
    k = min(1.0, max_px / max(canvas.size))
    return canvas.resize((max(1, int(canvas.width * k)), max(1, int(canvas.height * k))), Image.LANCZOS) if k < 1 else canvas


def region_sheet(style, out=REPO_ROOT / "output" / "landmarks" / "review_regions"):
    """Phase 4 (Nov. 30): each modeled landmark in every region that draws it
    (config/landmarks/index.json "regions"), at the regions' 0.293 m/px:
    the region's render before the landmarks (renders_pre_landmarks/, the
    v18 renders), its render now, and the landmark's spot render (0.2 m/px)
    for comparison; plus each region's landmark QA (replaced parts, fit)."""
    from pixelphilly import landmark_regions as lr

    out.mkdir(parents=True, exist_ok=True)
    batches = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"]
    idx = {e["slug"]: e for e in json.loads((REPO_ROOT / "config/landmarks/index.json").read_text())["entries"]}
    qa = {}
    for r in lr.region_names():
        q = REPO_ROOT / "data" / "processed" / f"{r}_qa.json"
        if q.exists():
            qa[r] = json.loads(q.read_text())
    sections, table = [], []
    for batch, slugs in batches.items():
        sec = []
        for slug in slugs:
            x0, y0, x1, y1 = lr.screen_shape(slug).bounds
            pad = 0.15 * max(x1 - x0, y1 - y0) + 60
            bounds = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
            for region in idx[slug].get("regions", []):
                cfg = load_config(region)
                cells = []
                for kind, cap in (("renders_pre_landmarks", f"{region}, before (v18 render)"),
                                  ("renders", f"{region}, with the landmark")):
                    im = region_crop(cfg, area_dir(cfg, kind), bounds)
                    if im is not None:
                        name = f"{slug}__{region}_{kind}.jpg"
                        im.save(out / name, quality=85)
                        cells.append((name, cap))
                scfg = load_config(f"atlas_lm_{slug}")
                _, _, sframes = area_setup(scfg)
                if crop_of(style, scfg, area_dir(scfg, "renders"), landmark_box(slug, scfg, sframes),
                           out / f"{slug}_spot.jpg"):
                    cells.append((f"{slug}_spot.jpg", "Spot render (0.2 m/px)"))
                lq = ((qa.get(region) or {}).get("landmarks3d") or {}).get(slug) or {}
                fit = lq.get("landmark_fit") or {}
                table.append((slug, region, lq.get("replaced_parts"), lq.get("prisms"),
                              json.dumps(fit, separators=(",", ":"))[:120] if fit else ""))
                sec.append((slug, idx[slug]["name"], region, cells))
                print(slug, region, len(cells), lq.get("replaced_parts"), flush=True)
        sections.append((batch, sec))
    h = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Landmarks In Regions</title><style>{CSS}.wrap{{overflow-x:auto}}a{{color:inherit}}</style>",
         "<h1>v19 landmarks in the map regions (Phase 4, renders only)</h1>",
         "<p>Each modeled landmark in every region that draws it, at the regions' 0.293 m per pixel: the region's "
         "render before the landmarks (the v18 render), its render now, and the landmark's own spot render at 0.2 m "
         "per pixel. Gray is ground the region doesn't render. Nothing here is drawn or merged.</p>",
         "<div class=wrap><table><tr><th>Landmark</th><th>Region</th><th>Replaced parts</th><th>Prisms</th>"
         "<th>Fit to LiDAR</th></tr>"]
    for slug, region, rp, pr, fit in table:
        h.append(f"<tr><td><a href='#{slug}__{region}'>{html.escape(idx[slug]['name'])}</a></td><td>{region}</td>"
                 f"<td>{'' if rp is None else rp}</td><td>{'' if pr is None else pr}</td><td>{html.escape(fit)}</td></tr>")
    h.append("</table></div>")
    for batch, sec in sections:
        h.append(f"<h2 style='margin-top:40px'>Batch: {html.escape(batch)}</h2>")
        for slug, name, region, cells in sec:
            h.append(f"<h3 id='{slug}__{region}'>{html.escape(name)} ({region})</h3><div class=row>")
            h += [f"<figure><img loading=lazy src='{src}' alt='{html.escape(name)}: {html.escape(cap)}'>"
                  f"<figcaption>{html.escape(cap)}</figcaption></figure>" for src, cap in cells]
            h.append("</div>")
    (out / "index.html").write_text("\n".join(h))
    print("->", out / "index.html")


def rooftop_sheet(style, out=REPO_ROOT / "output" / "landmarks" / "review_rooftops"):
    """Rooftop detail (Dec. 1): each spot whose model gained LiDAR rooftop
    structures, parapets or membrane panels (output/landmarks/
    rooftop_spots.txt, scripts/55_landmark_rooftops.py), its render before
    (renders_pre_rooftops/) and after, with the measured counts."""
    out.mkdir(parents=True, exist_ok=True)
    slugs = (REPO_ROOT / "output" / "landmarks" / "rooftop_spots.txt").read_text().split()
    idx = {e["slug"]: e for e in json.loads((REPO_ROOT / "config/landmarks/index.json").read_text())["entries"]}
    h = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Landmark Rooftops</title><style>{CSS}</style>",
         "<h1>v19 landmarks: rooftop detail (renders only)</h1>",
         "<p>Each model with a flat roof, before and after the rooftop pass: boxes where the 2022 LiDAR shows "
         "rooftop structures, parapets where it shows one, and membrane panels (a drawing convention) on every "
         "large flat roof. Spot renders at 0.2 m per pixel; nothing is drawn.</p>"]
    for slug in slugs:
        cfg = load_config(f"atlas_lm_{slug}")
        _, _, frames = area_setup(cfg)
        box = landmark_box(slug, cfg, frames)
        m = json.loads((REPO_ROOT / "output" / "landmarks" / "measure" / f"{slug}_rooftops.json").read_text())
        cells = []
        for kind, cap in (("renders_pre_rooftops", "Before"), ("renders", "With rooftop detail")):
            name = f"{slug}_{kind}.jpg"
            if crop_of(style, cfg, area_dir(cfg, kind), box, out / name):
                cells.append((name, cap))
        info = (f"{len(m['caps'])} flat roofs, {len(m['structures'])} LiDAR rooftop structures, "
                f"{len(m['parapets'])} parapets; {len(m['skipped'])} masses skipped (too big or tall for a box)")
        h.append(f"<h2>{html.escape(idx[slug]['name'])}</h2><p>{html.escape(info)}</p><div class=row>"
                 + "".join(f"<figure><img src='{n}' alt='{html.escape(idx[slug]['name'])}, {html.escape(c)}'>"
                           f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in cells) + "</div>")
        print(slug, len(cells), info, flush=True)
    (out / "index.html").write_text("\n".join(h))
    print("->", out / "index.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*", default=PILOT)
    ap.add_argument("--paint", action="store_true", help="renders-only sheet: pilot render vs the current render")
    ap.add_argument("--batch", help="a Phase 3 batch from config/landmarks/batches.json: its renders and drawings "
                                    "in output/landmarks/review_<batch>/")
    ap.add_argument("--tag", help="with --batch: also show a later round of drawings (52_landmark_pilot.py --tag)")
    ap.add_argument("--all", action="store_true", help="every landmark in batches.json, newest drawing each, in "
                                                       "output/landmarks/review_all/")
    ap.add_argument("--regions", action="store_true", help="Phase 4: each landmark in the map regions that draw it, "
                                                           "in output/landmarks/review_regions/")
    ap.add_argument("--rooftops", action="store_true", help="rooftop detail (Dec. 1): before/after spot renders, "
                                                            "in output/landmarks/review_rooftops/")
    a = ap.parse_args()
    style = _load("style_compare", "24_style_compare.py")
    if a.rooftops:
        return rooftop_sheet(style)
    if a.regions:
        return region_sheet(style)
    if a.all:
        return all_sheet(style)
    if a.batch:
        slugs = json.loads((REPO_ROOT / "config" / "landmarks" / "batches.json").read_text())["batches"][a.batch]
        return paint_sheet(style, slugs, REPO_ROOT / "output" / "landmarks" / f"review_{a.batch}",
                           f"Landmark batch: {a.batch}", first="Drawing",
                           **({"tag": a.tag, "later": f"Redraw ({a.tag})"} if a.tag else {}))
    if a.paint:
        return paint_sheet(style, a.slugs)
    OUT.mkdir(parents=True, exist_ok=True)
    man = {x["slug"]: x for x in json.loads((REPO_ROOT / "data/landmarks/manifest.json").read_text())["landmarks"]}
    sections, measures = [], {}
    for slug in a.slugs:
        area = f"atlas_lm_{slug}"
        cfg = load_config(area)
        _, _, frames = area_setup(cfg)
        box = landmark_box(slug, cfg, frames)
        cells = []
        for k in ("map",):
            if (SEL / f"{slug}_{k}.jpg").exists():
                shutil.copy(SEL / f"{slug}_{k}.jpg", OUT / f"{slug}_{k}.jpg")
                cells.append((f"{slug}_{k}.jpg", "v18 map"))
        rdir = area_dir(cfg, "renders_model")
        rdir = rdir if rdir.exists() else area_dir(cfg, "renders")
        if crop_of(style, cfg, rdir, box, OUT / f"{slug}_render.jpg"):
            cells.append((f"{slug}_render.jpg", "Render with the model"))
        measures[slug] = {}
        for variant, run, cap in RUNS:
            folder = style.drawn_dir(cfg, run)
            if crop_of(style, cfg, folder, box, OUT / f"{slug}_{variant}.jpg"):
                cells.append((f"{slug}_{variant}.jpg", cap))
                renders = area_dir(cfg, f"renders_{variant}")
                q = quality(style, cfg, folder, renders if renders.exists() else area_dir(cfg, "renders"))
                if q:
                    measures[slug][variant] = q
        if (SEL / f"{slug}_ref.jpg").exists():
            shutil.copy(SEL / f"{slug}_ref.jpg", OUT / f"{slug}_ref.jpg")
            cells.append((f"{slug}_ref.jpg", "Reference photo"))
        qa_path = REPO_ROOT / "data" / "processed" / f"{area}_qa.json"
        qa = json.loads(qa_path.read_text()).get("landmarks3d", {}).get(slug, {}) if qa_path.exists() else {}
        sections.append((slug, man.get(slug, {}).get("name", slug), qa, cells, measures[slug]))
    (OUT / "measures.json").write_text(json.dumps(measures, indent=2) + "\n")

    css = CSS
    h = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Landmark Pilot Review</title><style>{css}</style>",
         "<h1>Landmark pilot: drawings with and without the hand-built models</h1>",
         "<p>Each row covers the same ground. The baseline is the same spot drawn with the model turned off "
         "(PP_LANDMARKS3D=off), at the same 0.2 m/px and settings. Quality measures are the scale test's: border seam "
         "(lower is better), flat share, invented color, worst registration shift and invented-water blobs.</p>"]
    for slug, name, qa, cells, ms in sections:
        fit = qa.get("landmark_fit") or {}
        h.append(f"<h2>{html.escape(name)}</h2><p>{html.escape(qa.get('kit', ''))}: {qa.get('prisms')} prisms, "
                 f"{qa.get('tubes')} tubes, replaced {qa.get('replaced_parts')} parts; fit rms {fit.get('rms_m', 'n/a')} m."
                 f" {html.escape('; '.join(qa.get('notes') or []))}</p><div class=row>")
        h += [f"<figure><img src='{src}' alt='{html.escape(name)}: {html.escape(cap)}'><figcaption>{html.escape(cap)}"
              f"</figcaption></figure>" for src, cap in cells if src]
        h += [f"<p class=q>{html.escape(cap)}</p>" for src, cap in cells if not src]
        h.append("</div>")
        if ms:
            h.append("<table><tr><th>Drawing</th><th>Seam</th><th>Flat</th><th>Invented color %</th>"
                     "<th>Max shift px</th><th>Invented water</th></tr>")
            for variant, q in ms.items():
                h.append(f"<tr><td>{variant}</td><td>{q['seam']}</td><td>{q['flat']}</td><td>{q['invented_color_pct']}"
                         f"</td><td>{q['max_shift_px']}</td><td>{q['invented_water_blobs']}</td></tr>")
            h.append("</table>")
    (OUT / "index.html").write_text("\n".join(h))
    print("->", OUT / "index.html")


if __name__ == "__main__":
    main()
