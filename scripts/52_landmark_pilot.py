"""Phase 2 of docs/landmarks_plan.md: draw the pilot landmark spots, each
once without its model (the baseline) and once with it.

For each spot config/atlas_lm_<slug>.json and each variant, in order:
  base   PP_LANDMARKS3D=off: the scene as v18 would build it, at 0.2 m/px
  model  the hand-built landmark (pixelphilly.landmarks3d)
the steps are the atlas-spot workflow: 05 build, 06 color and mask renders,
09 alignment (a FAIL stops that spot before any GPU spend), then the drawing
(15_joint_sample.py --full --volume --detach with the map's settings:
Lightning 8, the qe2511_oldcity_r16_v1 style LoRA, seed 0, the standard
prompt), --collect until it's in, and 10_repaint_water.py --invented-water
fix. A spot's renders are copied to renders_<variant>/ and masks_<variant>/
before the next variant overwrites them (the review sheet reads them).

All spots move through each phase together, so the GPU runs overlap:
build and launch every base, collect and repair them, then the same for
every model. Resumable: a drawing already launched (call.json) is never
launched again, and finished steps are skipped (output/landmarks/
pilot_state.json).

Without --go it only prints the plan and the cost estimate (frames x $0.011,
the region runner's per-frame estimate); nothing is built or drawn.

A second round of drawings needs --tag (for example --tag paint, after the
bespoke paint of Nov. 27): the model variant then draws as run
qwen_joint_light8_lm_<tag>, with its own renders_model_<tag>/ copies and
state keys, since a launched run is never launched again.

Usage: uv run python scripts/52_landmark_pilot.py                 # plan and cost
       uv run python scripts/52_landmark_pilot.py --no-base --tag paint --go city_hall
       uv run python scripts/52_landmark_pilot.py --go            # all eight
       uv run python scripts/52_landmark_pilot.py --go city_hall  # a subset
       uv run python scripts/52_landmark_pilot.py --batch classical --no-base   # a Phase 3 batch: plan and cost
       uv run python scripts/51_landmark_review.py                # the sheet
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from pixelphilly.projection import REPO_ROOT, area_dir, area_setup, load_config
from pixelphilly.region_runner import USD_PER_FRAME

BATCHES = REPO_ROOT / "config" / "landmarks" / "batches.json"


def batch(name):
    """The slugs of a batch in config/landmarks/batches.json."""
    return json.loads(BATCHES.read_text())["batches"][name]


PILOT = batch("pilot")
RUN = {"base": "qwen_joint_light8_lmbase", "model": "qwen_joint_light8_lm"}
STYLE = "/runs/lora/qe2511_oldcity_r16_v1/qe2511_oldcity_r16_v1.safetensors"
PROMPT = "Redraw this render as isometric pixel art in the pixel philly style."
STATE = REPO_ROOT / "output" / "landmarks" / "pilot_state.json"


def sh(area, args, env_extra=None):
    env = dict(os.environ, PP_AREA=area, **(env_extra or {}))
    print(f"$ {' '.join(f'{k}={v}' for k, v in (env_extra or {}).items())} PP_AREA={area} uv run python "
          f"{' '.join(args)}", flush=True)
    return subprocess.run(["uv", "run", "python", *args], cwd=REPO_ROOT, env=env).returncode


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1) + "\n")


def run_of(variant):
    """The run name: "base", "model" or "model_<tag>" (a later round)."""
    base, _, tag = variant.partition("_")
    return RUN[base] + (f"_{tag}" if tag else "")


def build(slug, variant, st):
    """05, 06 color and mask, 09; copy renders and masks aside. False on a
    failure (alignment FAIL included)."""
    area = f"atlas_lm_{slug}"
    key = f"{slug}/{variant}/built"
    if st.get(key):
        return True
    env = {"PP_LANDMARKS3D": "off"} if variant == "base" else {}
    for args in (["scripts/05_build_scene.py"], ["scripts/06_render.py"], ["scripts/06_render.py", "--mode", "mask"],
                 ["scripts/09_check_alignment.py"]):
        if sh(area, args, env) != 0:
            print(f"STOP {slug} {variant}: {args[0]} failed", flush=True)
            return False
    cfg = load_config(area)
    for kind in ("renders", "masks"):
        dst = area_dir(cfg, f"{kind}_{variant}")
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(area_dir(cfg, kind), dst)
    st[key] = True
    save_state(st)
    return True


def launch(slug, variant):
    area = f"atlas_lm_{slug}"
    cfg = load_config(area)
    if (area_dir(cfg, "joint", run_of(variant)) / "call.json").exists():
        return True  # launched before; never twice
    return sh(area, ["scripts/15_joint_sample.py", "--full", "--volume", "--detach", "--name", run_of(variant),
                     "--lightning", "8", "--style", STYLE, "--prompt-text", PROMPT]) == 0


def collected(slug, variant):
    cfg = load_config(f"atlas_lm_{slug}")
    return (area_dir(cfg, "joint", run_of(variant)) / "result.json").exists()


def repair(slug, variant, st):
    """10_repaint_water.py on the drawing; it reads the current renders and
    masks, so it runs before the spot's next variant is built."""
    key = f"{slug}/{variant}/repaired"
    if st.get(key):
        return True
    env = {"PP_LANDMARKS3D": "off"} if variant == "base" else {}
    ok = sh(f"atlas_lm_{slug}", ["scripts/10_repaint_water.py", "--prompt", run_of(variant), "--invented-water", "fix"],
            env) == 0
    if ok:
        st[key] = True
        save_state(st)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*", default=PILOT)
    ap.add_argument("--go", action="store_true", help="build, draw (GPU) and repair; without it, plan only")
    ap.add_argument("--poll-s", type=float, default=60.0)
    ap.add_argument("--no-base", action="store_true", help="draw only the model variant")
    ap.add_argument("--tag", help="a later round of model drawings: run qwen_joint_light8_lm_<tag>")
    ap.add_argument("--batch", help="the slugs of a batch in config/landmarks/batches.json (instead of listing them)")
    a = ap.parse_args()
    if a.batch:
        a.slugs = batch(a.batch)
    model = f"model_{a.tag}" if a.tag else "model"
    variants = [model] if a.no_base else ["base", model]
    missing = [s for s in a.slugs if not (REPO_ROOT / "config" / f"atlas_lm_{s}.json").exists()]
    if missing:
        print(f"no spot config for {', '.join(missing)}; write them first: "
              f"uv run python scripts/53_landmark_spot.py --write {' '.join(missing)}")
        return 1
    frames = {s: len(area_setup(load_config(f"atlas_lm_{s}"))[2]) for s in a.slugs}
    total = sum(frames.values()) * len(variants)
    print(f"{len(a.slugs)} spots x {len(variants)} variants ({', '.join(variants)}): {total} frames drawn, "
          f"about ${total * USD_PER_FRAME:.2f} of GPU time (estimate, ${USD_PER_FRAME} a frame)")
    for s in a.slugs:
        print(f"  {s}: {frames[s]} frames")
    if not a.go:
        print("plan only; add --go to build and draw")
        return
    st = load_state()
    for variant in variants:
        ready = []
        for s in a.slugs:
            if build(s, variant, st) and launch(s, variant):
                ready.append(s)
        waiting = [s for s in ready if not collected(s, variant)]
        while waiting:
            for s in list(waiting):
                sh(f"atlas_lm_{s}", ["scripts/15_joint_sample.py", "--collect", "--name", run_of(variant)])
                if collected(s, variant):
                    waiting.remove(s)
            if waiting:
                print(f"waiting on {len(waiting)} drawing(s): {', '.join(waiting)}", flush=True)
                time.sleep(a.poll_s)
        for s in ready:
            repair(s, variant, st)
    print("done; next: uv run python scripts/51_landmark_review.py")


if __name__ == "__main__":
    sys.exit(main())
