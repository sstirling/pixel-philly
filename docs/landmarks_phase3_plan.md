# Plan: v19 landmarks Phase 3 — the remaining 39 structures

## Context

Stephen confirmed 47 structures to model on Nov. 26 (`config/landmarks/selection.json`, "review"). The pilot eight are modeled and painted, and five are redrawn; the other three are drawing now. That leaves 39. Stephen asked about them on Nov. 27: "The goal was 50."

**What the pilot taught us:**
1. The drawing model keeps only what the render shows. A generic kit isn't enough: each landmark needs real geometry (cornice slabs, columns, stepped stages) plus paint at 1 m or more on the faces the camera sees.
2. Done the way City Hall was, about a day per landmark, 39 would take two months.
3. The detail that worked repeats across buildings: window bays with surrounds, pilasters, cornice and string-course slabs, columns and porticos, pediments, dormers, louvers, statues, regular stadium decks and truss ribs.

**So Phase 3 has two parts:**
- **3a:** turn the pilot's paint into a shared, data-driven toolkit, so that most landmarks are a dossier plus a short recipe.
- **3b:** five batches by kit type, each with Stephen's two gates (renders, then drawings).

**Rules carry over:**
- Every value is sourced, or an estimate with a reason.
- Reference photos must be public domain, CC0 or CC BY.
- GPU runs only on Stephen's go.
- Nothing touches `viewer/` or the regions; that's Phase 4.
- Nothing is committed unless Stephen asks.

## The 39, by batch

| Batch | Kit | Structures | Notes |
|---|---|---|---|
| 1 | `colonnade_portico` (8) | 30th Street Station, Franklin Institute, Girard College (Founder's Hall), Parkway Central Library, Rodin Museum, Second Bank, Merchants' Exchange, Fairmount Water Works | Reuses the Art Museum and portico work; most have HABS drawings or photos |
| 2 | `tower_stages` (4), `block_detail` (5), `mansard` (1) | PSFS, Comcast Center, Comcast Technology Center, Divine Lorraine; Academy of Natural Sciences, PAFA, Wanamaker's, Penn Museum, Lit Brothers; Union League | Reuses One Liberty's curtain wall and City Hall's mansard and window bays |
| 3 | `steeple_block` (5), `church` (5) | Independence Hall, Carpenters' Hall, College Hall, Fisher Fine Arts Library, Barbelin Hall; Cathedral Basilica, Christ Church, Baptist Temple, Gloria Dei, Old St. Joseph's | New steeple and spire part (square stages, octagonal belfry, spire, clock); Barbelin answers a criticism |
| 4 | `shed` (2), `walled_complex` (1), `gabled_row` (1) | Reading Terminal (train shed), Convention Center, Eastern State Penitentiary, Elfreth's Alley | New barrel-vault shed and walled-complex parts; Elfreth's Alley reuses Boathouse Row's kit |
| 5 | `bridge_tbd` (7) | Betsy Ross, Girard Point, Platt, University Avenue, Strawberry Mansion, Falls, Connecting Railroad | Type per bridge from sources (truss, arch, bascule, girder, stone arch); builds on `src/pixelphilly/bridges.py` and the Tacony truss |

Batch 1 goes first: it's the largest group sharing one kit, and its parts (columns, pediments, cornices) feed every later batch.

**Gaps to close before each batch:**
- **No reference photo:** Old St. Joseph's, Barbelin Hall, University Avenue, Strawberry Mansion, Falls and Connecting Railroad bridges.
  - Cathedral Basilica and the Penn Museum have only one each.
  - `scripts/19_landmark_refs.py` searches; Stephen picks from a contact sheet, as in Phase 0.
- **Regions outside the LiDAR areas:**
  - Barbelin Hall: `west_north`.
  - Betsy Ross Bridge: `east_riverfront`.
  - Platt Bridge: `southwest`.

  The city LiDAR on PASDA covers the whole city, but `scripts/50_landmark_measure.py` has only run on the LiDAR regions. Before the batch, check that it reads these three, and extend it if not.

## Phase 3a: the shared toolkit (about 3 days; no GPU)

**Split the module.** `src/pixelphilly/landmarks3d.py` (about 2,000 lines) becomes:
- `landmarks3d.py`: loading, kits, replacement and the scene hook;
- new `landmark_parts.py`: geometry and paint parts.

The pilot's kits call the parts. The parts' output must stay identical for the pilot eight: their scene hashes are pinned before the split and checked after it.

**Parts, each driven by dossier data** (extracted from the pilot unless marked new):
- **Already exist (moved):** `Plane`, `wall_plane`, `slope_plane`, `faces_camera`, `st_*` shapes, `roof_field(fill=)`, `split_flat`, `frustum`, `chamfered`, `disc`, `dome`.
- **`facade(P, ring, spec)`:** window rows on the walls the camera sees, from a spec in meters or in shares of the wall height. The spec covers:
  - window shape (rectangle or arch), width, bay spacing and rows;
  - surrounds, pilasters, string courses, frieze and plinth;
  - shadow lines.

  It is generalized from `paint_city_hall`, `paint_museum` and `paint_boathouse`.
- **`cornice(P, ring, z, depth, thickness)`:** projecting slabs (from City Hall's cornice and string course).
- **`columns(P, wall, offsets, z0, z1)` and `portico(P, spec)`:** freestanding columns, entablature and pediment with tympanum (from `kit_colonnade_portico` and `pavilion_columns`).
- **`roof_paint(P, slopes, spec)`:** eave and ridge trim, dormers, portholes and cresting (from City Hall and Boathouse Row).
- **`stages(P, spec)`:** stacked square or octagonal stages with cornices, windows, columns and balconies (from `build_tower`).
- **New `steeple(P, spec)`:** stages, then an octagonal belfry with louvers, then a spire or cupola, with clock dials. For Independence Hall, Christ Church and Carpenters' Hall.
- **`statue(P, spec)`:** a simple figure from published sizes (from `build_penn`).
- **New `vault_shed(P, spec)`:** a barrel roof with ribs and end gables (Reading Terminal's train shed).
- **New `walls(P, spec)`:** perimeter walls with towers and gatehouse (Eastern State).

**Dossier spec.** `kit_params.paint` gains the shared vocabulary above (`facades`, `cornices`, `porticos`, `steeple`, and so on), validated by `landmark_dossier.check` like every other value. A builder (`scripts/dossiers/<slug>.py`) can then describe a landmark without new kit code. Truly unusual details stay as small bespoke functions, as the eagles were.

**Spot generator.** New `scripts/53_landmark_spot.py <slug>` writes `config/atlas_lm_<slug>.json`: a 0.2 m/px spot about 500 m square around the landmark, copying the owning region's settings. The pilot spots were written by hand.

**Driver.** `52_landmark_pilot.py` gains `--batch <name>` (the slugs from a batch list), and its `PILOT` list moves into `config/landmarks/batches.json`.

**Review sheet.** `51_landmark_review.py` gets a `--batch` mode: per landmark, the v18 crop, the render, the drawing (once there is one), the reference photo and the quality measures.

## Phase 3b: per batch (about 3–5 days each)

1. **Research (subagents, one per landmark, run in parallel):** sizes from HABS/HAER drawings and data pages, NHL nominations, NPS and owner pages, and Wikipedia text. Each returns sourced values or labeled photo-scaled estimates. Notes go in the shared notes folder, as with City Hall.
2. **Photos:** fill the gaps with a contact sheet for Stephen's pick. Colors are measured from the picked photo (`photo_color`) or the aerial (`aerial_color`).
3. **Dossier and measurement:** `50_landmark_measure.py` (LiDAR heights, outlines, any domes or stands), then `scripts/dossiers/<slug>.py` writes `config/landmarks/<slug>.json`.
4. **Tests first:** the generic kit tests (ids, footprint, top height, every value sourced) run for every dossier automatically. Each landmark adds one test for its defining feature, such as a steeple's height or a portico's column count.
5. **Spot and renders:** `53_landmark_spot.py`, then 05 → 06 → 09 (must pass) → 18, then the batch render sheet.
6. **Gate 1 (Stephen, renders):** iterate on paint until he accepts.
7. **Gate 2 (GPU, his go):** draw the batch (`52 --batch <name> --no-base --go`), then send the drawing sheet. Re-drawing a landmark costs its frames again.
8. **Record it:** add each landmark to `docs/landmarks.md`, add a CHANGELOG entry per batch, update `data/README.md` provenance and the credits for CC BY photo authors.

## Costs and time (estimates)

- **GPU:** buildings run about 12 frames a spot ($0.13 each); bridges run 12–27 frames.
  - 32 buildings × 12 frames + 7 bridges × about 20 frames ≈ 520 frames ≈ **$5.70**.
  - Budget one redraw for about half the landmarks: about **$3 more**.
  - **About $9 in all** (the original Phase 3 estimate was $8). Each batch's exact frame count and cost is printed by `52 … --batch` (plan mode) before Stephen's go.
- **Time:** 3a takes about 3 days; the five batches take about 3–5 days each. **Total: about 4–5 weeks**, mostly research and the review rounds.

## Verification

- `uv run pytest --deselect tests/test_inertia.py` passes after every change.
- **After the toolkit split:**
  - the pilot eight's scenes rebuild with identical hashes, before and after;
  - `atlas_cityhall_fac` (without the flag) stays byte-identical.
- **Every new spot:** passes 09 (including facets and tubes) and runs 18. Its drawing's quality measures (seam, flat share, invented color, registration shift, invented water) are no worse than the pilot's typical values.
- **Every dossier value:** sourced or an estimate with a reason, enforced by the existing dossier test.
- Stephen approves each batch at both gates.

## Risks

- **Sources thin out** for some structures (Barbelin Hall, the smaller bridges). Mitigation: LiDAR shapes plus photo-scaled estimates, labeled as such; Stephen can drop a structure at the gate.
- **The toolkit split could change the pilot's output.** Mitigation: the hash check before and after.
- **Some details won't survive the drawing** (thin spires, statues), as at City Hall. Mitigation: favor big geometry, and check each batch's drawings before the next.
- **Region boundaries:** Tacony-Palmyra and Girard Point straddle regions. Phase 4 has to place them in both; recorded for that plan.

## Files

- **New:**
  - `src/pixelphilly/landmark_parts.py`, `scripts/53_landmark_spot.py`, `config/landmarks/batches.json`;
  - per landmark: `scripts/dossiers/<slug>.py`, `config/landmarks/<slug>.json`, `config/atlas_lm_<slug>.json`.
- **Changed:**
  - `src/pixelphilly/landmarks3d.py`, `src/pixelphilly/landmark_dossier.py`;
  - `scripts/50_landmark_measure.py`, `scripts/51_landmark_review.py`, `scripts/52_landmark_pilot.py`, `scripts/19_landmark_refs.py`;
  - `tests/test_landmarks3d.py`, `tests/test_landmark_dossiers.py`;
  - `docs/landmarks.md`, `docs/landmarks_plan.md` (point to this plan), `CHANGELOG.md`, `data/README.md`.
