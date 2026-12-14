# Realism test patch (Citadel + Shar Park) — handoff

Branch `test/realism-citadel` in `~/dev/erbil-streets-lanes/realism`. Not pushed, not merged. Fourth session (2026-11-14
evening) gave the surfaces relief, fixed the mud, brought in Citadel rev 8 and release/erbil-1 20f2578a, and measured.
**Compare for the owner: `~/Documents/ErbilLandmarks/ingame/realism-compare2.png`** (rows park / street / alley /
brick close-up; columns release 20f2578a | last round | this round).

## Session 4 — relief (ADR-046)

| commit             | what                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 978c1eb6           | Height array (ambientCG Displacement, 256², ETC1S, 149 KB; setts rebuilt from their joints). High: world-space parallax occlusion (8 height taps, linear refine) + 4 sun self-shadow taps; Medium: offset parallax (1 tap); Low unchanged. Fades out 30-40 m and at grazing view. Branch-free projection picks (a `select` put dFdx in if/else and untextured Medium's walls). Frames as data + handedness test (`tests/unit/surfaceFrames.test.ts`). World-to-view normal by the camera only (was also turned by the model matrix). |
| c7329c25           | Cavity: relief depth share into `aoNode` (joints read in shade). Brick bump 1.3 -> 0.9 (Bricks053 normal X has vertical streaks that read as wood grain in grazing light).                                                                                                                                                                                                                                                                                                                                                           |
| f1c1c579           | Mud plaster: per-layer `wall: { tint, detail }` blended by verticality; mud walls `#7d7163` -> ~`#b7ab9a`, pebbles at half contrast; mud lanes/yards keep the earth.                                                                                                                                                                                                                                                                                                                                                                 |
| ced3117a, a989a2ff | Citadel rev 8 (frames/sills/lintels; then rim-house footings), headless `export_blend.py` from `~/Documents/ErbilLandmarks/models/*.blend`: shell 99,124 / 8,700 / 5,430, inside 137,882 / 8,511 / 6,904. Builder copied to `tools/landmarks/erbil/`.                                                                                                                                                                                                                                                                                |
| e9f10aea           | Merge release/erbil-1 20f2578a (re-baked city, building bases; DoubleSide landmarks). One import conflict in LandmarkOverrides.                                                                                                                                                                                                                                                                                                                                                                                                      |
| 9b19eace           | Distance fix: the self-shadow read only from `receivedShadowNode` was re-emitted inside each CSM cascade branch and darkened the crown seen from the park; now a `toVar` evaluated in the colour pass. Cavity divided by its value at the layer's `heightMean` (average sky light unchanged). Projections use the geometry normal (back-face aware).                                                                                                                                                                                 |

Each: typecheck, lint, unit tests (146 files / 1809 passed after the merge), build — green.

### Numbers (headless Chrome WebGL2/ANGLE-Metal, 1920×1080, vsync off, 10:00; median of 3 run-medians, 400 frames)

Builds: **before** = release 20f2578a; **last** = 9d371598 as shot last round (old city); **lastnew** = HEAD with last
round's surface shader and rev 7 models (same city/code as HEAD); **norev8** = HEAD with rev 7 models; **head** = 9b19eace.
Frame ms median (p95) · draw calls. Scripts and raw `all5.txt` in `~/Documents/ErbilLandmarks/realism/r4/`.

| view          | before            | last              | lastnew           | norev8            | head              |
| ------------- | ----------------- | ----------------- | ----------------- | ----------------- | ----------------- |
| High park     | 11.9 (12.7) · 241 | 20.8 (23.4) · 350 | 21.4 (23.7) · 352 | 22.5 (25.0) · 352 | 22.8 (25.0) · 352 |
| High street   | 9.6 (11.5) · 207  | 18.7 (35.9) · 297 | 19.4 (35.0) · 301 | 20.7 (35.2) · 301 | 21.6 (23.8) · 297 |
| High alley    | 9.5 (11.2) · 208  | 18.5 (36.2) · 304 | 19.0 (36.1) · 308 | 21.6 (29.7) · 308 | 21.8 (23.4) · 312 |
| Medium park   | 7.9 (9.2) · 200   | 13.0 (14.2) · 246 | 13.7 (15.3) · 246 | 14.2 (32.6) · 243 | 13.7 (15.5) · 237 |
| Medium street | 6.0 (7.3) · 165   | 10.6 (12.1) · 202 | 11.0 (12.4) · 211 | 11.4 (12.9) · 208 | 11.4 (13.1) · 211 |
| Medium alley  | 6.0 (7.2) · 165   | 10.0 (10.9) · 210 | 10.8 (13.6) · 216 | 10.6 (11.6) · 216 | 11.5 (13.3) · 210 |

- **Relief + mud (lastnew -> norev8):** High +1.1 / +1.3 / +2.6 ms (alley worst: walls fill the screen), Medium
  +0.5 / +0.4 / -0.2 (noise ~±0.7). No draw calls. Download +149,168 B (height array) + 1,034 B gzip code. GPU +0.35 MB
  (8 × 256² ETC2 RGB with mips; `texturesSize` does not count compressed arrays).
- **Rev 8 (norev8 -> head):** High +0.3 / +0.9 / +0.2 ms, Medium -0.5 / 0 / +0.9 — inside the noise. Download
  +508,435 B (shell +251 KB, inside +251 KB, LODs +6 KB), GPU geometry +5.6 MB (`info.memory.total` 263.5 -> 269.1 MB High).
- p95 spikes of 30-36 ms in street/alley come and go between builds (hitches, not the shader); head happened to have none.
- Same old city, earlier run (`all-oldcity.txt`): parallax measured +0.9..+1.4 ms High with the cascade bug, rev 8 ±0.4.

### Shots

`ingame/realism4-<park|street|alley>[-phone].png` (this round), `realism4-before-<view>.png` (release 20f2578a),
close-ups `realism4-close-<brick|mud|sett>-<3|10>m[-before|-last].png` (fly camera 1.7 m up, 40° off the wall's normal;
poses in `r4/close-poses.json`, `closeup.mjs`). Compare: `python3 ~/Documents/ErbilLandmarks/realism/r4/compare2.py brick-3m`.

### Honest look

- Brick: joints now sit in the wall and shade at 3 m; from 10 m it reads as coursed brick rather than a print. At
  compare scale the step from last round is real but moderate — the big step was step 1.
- Mud walls: pale, softly lumpy plaster instead of dark cork (alley, close-ups) — closest to the photos so far. Their
  up-facing caps keep the darker earth look (a visible seam on low walls).
- Setts: raised with dark joints; the anti-tiling second copy still shows as a double pattern where it blends.
- New with rev 8's native export: the hammam's `Ochre` plaster is now textured (rev 7's tag transfer left it bare) and
  Plaster003 at detail 1.4 reads blotchy on such big surfaces — lower plaster `detail` (~0.9) if the owner minds.
- Rev 8 frames + footings add real depth at openings and stop the floating rim houses; cost is download, not frame time.
- Still not the photos: geometry rhythm of the crown, vegetation, crowd (unchanged from last round).

## Earlier sessions

## Commits

| commit   | what                                                                                                                                                                                                                                                                                                                                 |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 36c86e16 | Merge `release/erbil-1` (46a470bb, Citadel rev 7). glbz conflicts: took theirs, re-applied `_CLASS` with `transfer.mts` from a **fresh headless export of the rev 7 builder** (`~/Documents/ErbilLandmarks/realism/build7.py`, dumps in `dumps-rev7/`): 0 unmatched vertices (the old rev-5 dumps left 35 % of the inside untagged). |
| 25271410 | Step 1 fix (ADR-044 addendum).                                                                                                                                                                                                                                                                                                       |
| 0df1a388 | Step 2 light (ADR-045).                                                                                                                                                                                                                                                                                                              |
| 4ab7577b | Step 3 grime, haze, grade (ADR-045).                                                                                                                                                                                                                                                                                                 |
| cd3f773c | Mound: earth photo + flank patches/scrub on the terrain inside the `groundColor` area (ADR-044 addendum).                                                                                                                                                                                                                            |
| e453ebc9 | Grime tint 0.5 → 0.3 (reads at 10–20 m in daylight).                                                                                                                                                                                                                                                                                 |

Each: typecheck, lint, unit tests (143 files / 1796 passed), build — all green at commit time.

## Step 1 — why the textures did not show (evidence in `~/Documents/ErbilLandmarks/ingame/realism2-wip/`)

None of the four first suspects. Debug views (texture alone `tex-*`, forced mip 0 `lod0-setts`, UVs `uv-setts`,
class per face `cls*`):

- **Wrap mode**: the KTX2 arrays kept clamp-to-edge; world UVs run to hundreds → every surface showed one edge
  texel (`tex-wall`, `lod0-setts`: flat colour even at mip 0 while `uv-setts` was fine). Fix `RepeatWrapping`.
- **Interpolated class**: mixed-class triangles ran the id through every layer between (`cls-alley`, concentric
  bands). Fix: flat varying (`cls3-alley` clean).
- sRGB was fine (albedo transcodes to SRGB ETC2 RGBA, normal linear). Contrast of the photos is low by design (brick
  ±8 % in sRGB), so `detail` may now exceed 1 (extrapolates = more contrast); tuned per layer.
- Anti-tiling: ±12 % world-noise brightness on all textured surfaces; High's ground blends a second copy turned 35°,
  scale 0.83, through 7 m noise blobs (+2 taps). Walls keep one copy (courses stay level).
- Result `t2-sheet.png`: brick courses, mud, setts, asphalt read clearly at 3–30 m.

## Step 2 / 3 — what is in the tree (details in ADR-045)

- GTAO (half res, denoised) High 16 / Medium 8 samples, radius 3 m; CSM cascades High 22/90/350 m @2048, Medium
  30/250 m @1024; env light High 0.5 / Medium 0.3; Low unchanged. AO-only view `ao4-alley.png`.
- Grime: `src/game/world/GroundField.ts` (ray-cast ground field around the player) + `grime()` in SurfaceDetail.
  Debug view `grime-alley.png` (red = wall-foot dirt ×4, pink = floor beside walls). In the lit shot it is subtle
  (`s3b-alleyclose.png`); raise `GRIME.strength`/darken `tint` if the owner wants more.
- Haze density into `content/lighting.hazeDensity` (×6), buff horizon, photo-matched grade (`s3a-sheet.png`).
- WebGPU (headless Chrome `--enable-unsafe-webgpu`): pipelines for the crowd and shadows fail with "vertex buffer
  count (9) exceeds 8" — **also on release/erbil-1**, not this patch; WebGPU screenshots come out blank headless.
  All shots/numbers are WebGL2 (as in session 1).

## Mound (cd3f773c)

The top between the houses and the flanks are the game's terrain inside the Citadel's `groundColor` area. Those terrain
vertices now carry `weeds = LANDMARK_GROUND (-1)` in the float colour alpha; `applyTerrainDetail` takes the surface
arrays on High (triplanar) / Medium (one axis), Low unchanged. Earth layer = Ground109 (`SURFACE_TEXTURES.ground`), plus
9 m light/dark patches and dry-scrub patches on the flanks that do not fade (from the park the photo has averaged out),
and no limestone strata on the tell. Stone pitching under the Grand Gate is the model's own `StonePitch` skin (stone
class, already textured). Zero extra download. The terrain shader samples the arrays on **every** terrain pixel (no
branch around texture taps) — that is the cost below.

## Numbers (2026-11-14, headless Chrome WebGL2/ANGLE-Metal on this Mac, 1920×1080, vsync off, 10:00)

Median of 3 per-run medians (400 frames each), builds run one at a time, interleaved per round. `views3.mjs` /
`table.py` / raw `all.txt` in `~/Documents/ErbilLandmarks/realism/r3/`. Street view moved 15 m north (off the pergola).
Frame ms median (p95) · draw calls:

| view          | before 46a470bb   | step1 25271410    | step2 0df1a388    | step3 4ab7577b    | step3+mound e453ebc9 |
| ------------- | ----------------- | ----------------- | ----------------- | ----------------- | -------------------- |
| High park     | 12.7 (14.1) · 241 | 13.4 (14.8) · 239 | 22.0 (24.9) · 348 | 21.6 (25.0) · 348 | 22.3 (25.2) · 352    |
| High street   | 9.7 (11.4) · 205  | 10.6 (12.1) · 205 | 17.9 (35.0) · 297 | 16.9 (34.4) · 297 | 20.1 (32.4) · 301    |
| High alley    | 9.7 (11.6) · 212  | 10.2 (12.0) · 208 | 18.6 (34.8) · 310 | 17.5 (34.7) · 308 | 19.8 (23.6) · 308    |
| Medium park   | 8.0 (9.5) · 198   | 9.0 (10.5) · 202  | 13.4 (14.8) · 237 | 13.1 (14.5) · 243 | 13.4 (15.2) · 243    |
| Medium street | 5.8 (7.5) · 165   | 6.6 (8.1) · 165   | 10.1 (12.1) · 208 | 9.6 (11.0) · 208  | 11.2 (12.9) · 211    |
| Medium alley  | 5.6 (7.2) · 165   | 6.2 (7.5) · 167   | 10.1 (12.1) · 214 | 10.5 (12.2) · 213 | 11.0 (13.1) · 210    |

Run-to-run noise ~±1 ms (other lanes' dev servers were up). step2 round 3 hung once in a page wait and was rerun.

- **Download:** step1 +1,244,527 B textures + 285,822 B gzip code (basis transcoder wasm/js); step2 +7,172 B; step3 and
  mound +1,210 B. Total ≈ +1.54 MB.
- **GPU memory** (`renderer.info.memory.texturesSize`, which counts render targets but not the compressed arrays):
  High 87.3 → 171.5 MB at step2 (+84 MB: MSAA×4 normal MRT, AO + denoise targets, 3 × 2048² cascades), Medium 83.0 →
  112.5 MB (+29.5 MB). The arrays add 5.6 MB (2 × 8 × 512² × 1 B × 4/3, ETC2), the ground field 64 KB, the mound 0.
  At real DPR (High 1.5, Medium 1.25) the screen-size targets scale by DPR².
- Cost by part: textures +0.5–1 ms; **GTAO + cascades +5–9 ms and +40–110 draw calls (the whole budget)**; grime/haze
  ≈ 0; mound terrain taps +0.5–3 ms (most where the screen is terrain: High street +3.2 ms).

## Shots

`~/Documents/ErbilLandmarks/ingame/realism3-<before|step1|step2|mound>-<park|street|alley>[-phone].png` (desktop High
1920×1080, phone Medium 915×412 @2x) and `realism-compare.png` (3 views × before | after). Rebuild the compare with
`/usr/bin/python3 ~/Documents/ErbilLandmarks/realism/r3/compare.py`.

## Honest look

After reads as material (brick courses, setts, mud, asphalt, earth with scrub on the tell, damp at wall feet, warm air)
where before was flat shading; the tell from the park now resembles photos 05/09. Still not the photos: the crown is a
uniform tan box rhythm (no tall smooth perimeter wall, no ochre-to-grey brick variation, no lattice friezes of i23),
the mud-plaster layer reads dark brown "cork" next to the photos' pale mud walls (lower its `detail` or brighten the
vertex colour), trees and props are low-poly, the crowd is stylised. Surfaces are no longer the weakest link; geometry
and vegetation are.

## Roll-out plan (not done)

1. Every landmark: re-export with `export_landmark.py` (writes `_CLASS` natively; names already match the patterns),
   check the class histogram, one shot each. No download, no draw calls; ~0.5 h each.
2. City terrain: drop the landmark marker and weight the earth photo by the `bare` share → no extra GPU cost (the taps
   are already paid). Grass/park ground needs a 9th layer (+~150 KB, +0.7 MB GPU) and a second tap set (+8 High /
   +2 Medium) or a flat per-vertex layer pick.
3. Baked facades: sample the same arrays in FacadeMaterial by facade style (style → layer table in content), no re-bake;
   +6–8 taps High / +2 Medium on building pixels. Grime follows automatically.
4. Phones (Medium): textures lite + grime + haze/grade + terrain earth are cheap (+1–3 ms here). GTAO and cascades are
   not: keep them off on phones (or AO quarter-res 4 samples, 2 × 1024 cascades) until measured on a real phone.

STATE.md not updated (test branch).
