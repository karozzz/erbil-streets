# Sweep: performance, streaming, stability, audio, e2e

Owner: perf sweep session (branch `claude/sweep-perf`). Lead integrates; STATE.md is the lead's.

## Method

CPU-only container (SwiftShader, 4 cores): FPS is meaningless here (1–5 s per frame at 1080p), so measurements are
main-thread JS: CDP CPU profiles (boot + one teleport, `?tier=low`, 480×270), sampling heap profiles, long tasks,
`renderer.info`, boot milestones. Probe scripts were kept outside the repo (Playwright, `/?probe&mode=fly`).

## Baseline (integration branch at 543d693d)

- Boot (prod preview, 640×360, `tier=high`): game created 3.9 s, HUD 30.5 s, 22 long tasks (16.2 s total, worst
  4.3 s — mostly shader compiles `_completeCompile` and full-scene draws behind the opaque loading screen).
- Teleport sara_square → grand_millennium settle: 157 s (every frame still drew; 4–5 s per frame).
- Main thread, boot + hop (dev, tier=low): `buildTerrainGeometry` 404–638 ms (shading 284–341 ms, normals ~150 ms),
  prop merge 45–80 ms, `_completeCompile` 1.45 s, far-terrain recolour 84 ms in one task.
- Entry JS before anything renders: all of it (~2.1 MB gz, rapier 1.67 MB gz).
- Draw calls at Sara Square (high): 243; 5 per chunk (terrain, buildings, roads, sidewalks, props) × 32 chunks.
- Allocation (foot, bazaar): 2.35 MB/s sampled, dominated by street-dressing builds (one-off) and per-step
  `WalkerCrowd.update` / `TrafficSystem.drive→clearance` (other owners).

## Done (round 1)

| Change                                                                                                                                                   | Files                                                                                 | Evidence                                                                                               |
| -------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Chunk decode in a module worker pool (fetch, terrain decode, grid + normals, prop merge, nav) — ADR-030; worker failures hand jobs on / fall back inline | `engine/streaming/{ChunkDecoder,chunkDecode,chunkWorker}.ts`, `render/terrainGrid.ts` | main-thread prop merge 45 → 0 ms; `ChunkManager.update` 276 → 203 ms per boot+hop; worker asset 4.7 kB |
| Terrain shading in 8-row bands under the frame budget                                                                                                    | `ChunkManager.ts`                                                                     | a chunk's ~8–10 ms shade stage → ~1 ms steps                                                           |
| No drawing behind the loading screen / travel cover / a held `goToSpot`; 40 ms build budget while covered                                                | `Game.ts`                                                                             | HUD 30.5 → 7.2 s; spot hop 157 → 10.5 s                                                                |
| Shaders precompiled (`compileAsync`, 15 s cap) before the loading screen lifts                                                                           | `Game.ts`                                                                             | 26 programs before HUD, 0 late compiles in a foot session                                              |
| Far-terrain recolour in 4 ms slices with banded GPU uploads                                                                                              | `TerrainMesh.ts`, `City.ts` (outside area, `loadFarCover` only)                       | longest run 83 → 28 ms (rest is the map decode)                                                        |
| Governor: a 30/50 Hz rAF cap is a target, not GPU overload                                                                                               | `ResolutionGovernor.ts`                                                               | unit tests: cap, cap lost, GPU-bound under cap, steady 40 fps still tiers down                         |
| Noise samples generated in idle time before the first gesture                                                                                            | `audio/AudioManager.ts`, `graph.ts`                                                   | first gesture only copies buffers                                                                      |
| Context loss: loop detached, AudioContext closed, visibility can't restart                                                                               | `Game.ts`                                                                             | reviewed                                                                                               |
| Boot: Physics WASM in parallel with the renderer; game/renderer dynamic imports                                                                          | `Game.ts`, `main.tsx`                                                                 | entry 2.1 MB → 138 kB gz; loading UI 1.8 → 0.7 s                                                       |
| e2e: build before preview, `--enable-unsafe-swiftshader`, focus moves on `goToSpot`, one drawn frame per spot, story auto-start wait                     | `playwright.config.ts`, `tests/e2e/*`                                                 | photo spots > 20 min → 11.5 min; story spec failed on every CPU run → passes (3.8 min)                 |

## Measured after (prod preview, 640×360, `tier=high`, same probe)

Game created 3.9 → 2.0 s · HUD 30.5 → 7.2 s · boot long tasks 22 / 16.2 s / worst 4.3 s → 16 / 3.8 s / worst 0.9 s ·
spot hop 157 → 10.5 s · boot requests 172 → 151 · idle script 12 ms/frame (p95 17), 194 draw calls · no page errors.
e2e desktop (CPU): onfoot 3 passed (254 s), map 2 passed (114 s), story passed (3.8 min), photo spots 11.5 min.

## Remaining (for the lead / owners)

- **Traffic/NPC render interpolation** (alpha between physics steps): needs prev/current transforms in
  `TrafficSystem` / `WalkerCrowd` (other owners); not done here.
- **Shading in the worker**: shading is still on main (banded). Moving it needs the terrain look as data
  (`terrainTint.ts` + far tile in the worker `init`).
- **Per-step allocations** (owners of systems): `WalkerCrowd.update`, `TrafficSystem.drive → clearance → obbAheadInLane`;
  street-dressing builds (`dressingPlacement.planChunkSteps`, `createStreetDressingGeometry` bounding boxes) are the
  biggest one-off allocators while streaming.
- **Draw calls**: 5 per chunk (terrain/buildings/roads/sidewalks/props); props could join the buildings mesh (same
  material) if attribute layouts are unified; the player car is 15 meshes.
- **Bundle**: Rapier compat is 4.3 MB (1.67 MB gz, base64 WASM); the non-compat build with a real `.wasm` would save
  ~0.5 MB gz and allow streaming compile (needs a Vite WASM plugin → ADR).
- Precompile covers only visible, in-frustum objects (three skips `visible=false`); hidden pools compile on first use.
- WebGPU device loss has no handler (WebGPU is opt-in). Loading bar shows 100 % while shaders compile (needs a key).
- Photo-spot spec still ~11.5 min on CPU (15 spots × 1080p SwiftShader draws).

## Round 2: "1080p screenshot ~31 s" (lead request, integration at 9a204af8)

Same SwiftShader container, 1920×1080, `tier=medium`, Sara Square, prod builds side by side.

| Build                                | Frame (rAF, loop running) | Draw incl. GPU sync | Screenshot (loop running) |
| ------------------------------------ | ------------------------- | ------------------- | ------------------------- |
| 9b60ef75 (before wave 1)             | 1.9 s                     | 2.5 s               | 24.6 s                    |
| 543d693d (wave 1)                    | 1.4–2.3 s                 | 2.6 s               | 23.8 s                    |
| de2229fb (this sweep, before pass 2) | —                         | —                   | 29.3 s                    |
| 9a204af8 + this branch (now)         | 2.3–3.0 s                 | 3.0 s               | 26–35 s                   |

- **No 10× GPU regression reproduces here**: a frame is ~1.2–1.3× costlier than before wave 1. A 1080p capture was
  already ~24 s before wave 1 in this container (a blank 1080p page captures in 0.26 s, a WebGL clear loop in 0.95 s).
- **Why a capture is ~10 frames**: while the loop runs, every capture waits on fresh WebGL frames (~3 s each). With the
  game paused the first capture still drains (~27 s), later ones take ~4.4 s. So capture time scales with frame cost,
  and any frame increase is multiplied ~10×.
- **What got heavier** (renderer.info, same view, same 170 peds / 26 cars):
  - **Crowd geometry**: crowd batches 140k → 336k triangles (×2.4); a giver 880 → 1,904 triangles, the player is
    now a 2,150-triangle skinned mesh. Shadow casters too on medium/high. Owner: NPC/on-foot sessions — please add a
    crowd LOD (Low/Medium at the old density, the full rig only near the camera).
  - **Scene total** 1.17M → 1.59M triangles (rAF view incl. shadow pass); draw calls ~160 → ~164.
  - **Post-processing** (ADR-031) adds an offscreen scene pass + grade + FXAA (medium/low) per frame; with sync timing
    it was within noise of a direct render here (fill-rate cost on phones still worth a real-device check).
  - **Per-pass sync cost** (now, medium): city chunk materials ~1.0 s of a ~2.3 s direct frame, shadows 0.05–0.29 s,
    sky background ~0.04 s, clouds/grass/crowd within noise (±0.1 s) at this resolution.
- **Recommendation**: crowd LOD (biggest new GPU load, also matters for phones); keep Low without shadows and with
  FXAA only. For e2e: photo-spot captures cost ~10 frames each; run the look screenshots at the mobile size or `tier=low`
  where the look allows, or accept ~30 s per 1080p capture on CPU.

### Round 2 follow-up: cheap photo-spot captures

- Root cause of the ~30 s capture: the rAF loop runs ahead of SwiftShader and queues ~10 frames of GPU work
  (rAF 0.2–0.5/s, ~33 s to drain); every capture waits behind that queue. Hiding the UI or the minimap changes
  nothing; with the loop stopped the queue drains and captures of an unchanged frame take ~4 s.
- `goToSpot(id, true)` draws nothing until the ring is in, draws exactly one frame and stops the loop; `isFrozen`,
  `freezeFrame()` and `unfreeze()` are the probe hooks (Game.ts, ~25 lines).
- `tests/e2e/photoSpots.spec.ts`: one serial test per spot (4 min each), one shared page (`tier=medium`), at both
  required sizes. Desktop 1920×1080: 14 passed in 3.2 min (was 11.5 min as one test, and > 20 min before round 1);
  mobile 915×412: 14 passed in 2.2 min. The old single test is gone from `boot.spec.ts`.

## Round 3 (lead's list after the pass-2 integration)

Status of the list: far-terrain slicing (83 → 28 ms longest run), governor 30/50 Hz cap, idle-time noise
samples, context-loss stop and the boot split all landed in round 1 and survived the merge (checked).

### Traffic / pedestrian / animal render interpolation

- Before: traffic, walkers and animals wrote their instance poses once per 60 Hz simulation step and were drawn
  as-is, so at other refresh rates they stood still on some frames and jumped two steps on others.
- `InstanceBatch` (opt-in `interpolate`): keeps (x, y, z, yaw) of the previous and current step per slot and draws
  the blend by the loop's alpha (ADR-008); shortest-way yaw; a jump > 4 m in one step (respawn, recycle,
  teleport) snaps; new and compacted slots keep their own history. Game calls `InstanceBatch.beginStep()` at the
  top of `step` and `interpolateAll(alpha)` at the top of `render`. Opted in: traffic models (`CityLife.batch`),
  pedestrians and animals (`LodBatch` near/far). Givers / police / crews unchanged (written outside the step or
  not yet audited). Files outside the area: one line each in `CityLife.ts`, `LodBatch.ts`.
- Measured with the real `FixedStepAccumulator` (car at 10 m/s, 60 Hz steps), drawn speed standard deviation:
  144 Hz 11.8 → 0 m/s (58 % frozen frames → 0), 120 Hz 10.0 → 0 (50 % → 0), 75 Hz 5.0 → 0 (20 % → 0),
  50 Hz 3.3 → 0, 60 Hz with ±1.5 ms frame jitter 2.1 → 0. Cost: one 4-float lerp per live instance per frame
  (~250 instances at Sara Square).
- Browser check (prod, SwiftShader): 80 peds, 10 animals, 14 cars spawned; all 452 drawn transform values finite; no
  page errors. Unit tests: `tests/unit/instanceInterpolation.test.ts` (blend, fresh slot, yaw wrap, snap,
  swapRemove history, non-interpolated batches untouched).

### Round 3: startup and allocations after the pass-2 integration

- Prod probe (640×360, `tier=high`): game created 1.4 s, HUD 6.4 s, spot hop 10.7 s, idle script 12 ms/frame.
  Entry JS ~175 kB gz (main + react + the shared chunk Rollup names `LegalDocument`, which the new privacy/terms pages
  share with the game page).
- Worst boot long task 0.9 → 1.75 s: the City constructor (dev profile ~700 ms), i.e. far-terrain mesh + shading
  (~370 ms) and landmark models (~255 ms; Grand Millennium 173 ms). It is behind the loading screen and the spinner is
  CSS-animated; candidates if it matters: shade the far mesh in slices like `loadFarCover`, build landmark models when
  their tile arrives (world owner).
- Allocations at Sara Square (fly, sampled): `beginStep` view allocations (mine, ~40 kB/s) fixed. Remaining top
  allocators for their owners: `WalkerCrowd.update/step` (~0.5 MB/s: keepApart, followLeader, swingNormal,
  buildSpaceGrid), Rapier `mapNewColliders`/`mapNewSoftBodies` on collider churn (~0.25 MB/s), minimap
  `drawMapView → strokeRoads / roadsIn` (~0.15 MB/s), `TrafficSystem.drive → place/clearance`.
- Rapier: switching to `@dimforge/rapier3d` (real `.wasm`, 1.17 MB gz vs 1.67 MB gz base64 JS, streaming compile)
  saves ~0.5 MB gz on first load but needs WASM ESM integration in Vite (a plugin dependency + ADR) — proposed, not done.

### For the lead to route: WalkerCrowd allocations (NPC sweep finished)

`WalkerCrowd.update → step` is the largest per-step allocator at Sara Square (~0.5 MB/s sampled): `keepApart`,
`followLeader`, `swingNormal` (small result objects per walker per step), `buildSpaceGrid` (fresh grid buckets each
step) and `positions` (new arrays). Suggested: out-parameters / scratch objects for the vector helpers, clear-and-reuse
the space grid buckets (`PointGrid` already supports reuse), and a reused `PointList` for `positions`.
Minimap note handed to `docs/sweep/ui.md`.

### Round 4: Rapier as a streamed `.wasm` (ADR-033) and the per-step collider re-map

- Switch (lead-approved): `@dimforge/rapier3d` 0.21.0 + `vite-plugin-wasm` 3.6.0, exact pins, credits updated.
  Same prod build served with gzip for JS and WASM alike (like Vercel), SwiftShader, 640×360, `tier=low`:

  |                  | Physics on the wire | JS+WASM on the wire | HUD unthrottled | HUD 20 Mbps | HUD 8 Mbps | physics-init                      |
  | ---------------- | ------------------- | ------------------- | --------------- | ----------- | ---------- | --------------------------------- |
  | compat (base64)  | 1,606 kB            | 2,222 kB            | 4.0 s           | 5.7 s       | 7.0 s      | 71–81 ms (after parse)            |
  | streamed `.wasm` | 1,202 kB            | 1,820 kB            | 4.3 s           | 5.2 s       | 6.7 s      | 77–100 ms (incl. fetch + compile) |

  Unthrottled differences are within noise. Unit tests create Rapier worlds through Vite in node (inline + alias).
  e2e desktop: boot, on-foot, photo spots — 21 passed (11.2 min).

- `World.step()` in Rapier 0.21 re-maps every body and collider after each step (soft-body tear support:
  `forEachColliderHandle` through WASM callbacks + `map.getAll()` arrays) — the "collider churn" allocator seen in
  round 3. `Physics.step` now runs `physicsPipeline.step` directly (identical simulation) unless a soft body exists.
  Node benchmark, 3,000 static + 60 dynamic colliders: 1.647 → 0.075 ms per step (×22), i.e. ~95 ms of main thread
  per second saved at 60 Hz, plus the per-step garbage.

## Final summary (perf sweep closed 2026-10-11)

**Done (rounds 1–4, all merged by the lead):** chunk decode worker (ADR-030); banded terrain shading; no drawing
behind covers + shader precompile; far-terrain recolour slicing; governor frame-cap detection; idle-time audio noise;
context-loss stop; engine code-split + parallel physics init; traffic/ped/animal render interpolation; Rapier as a
streamed `.wasm` (ADR-033) and the per-step re-map bypass; e2e: build-before-preview, explicit SwiftShader opt-in,
one test per photo spot from a frozen frame, story auto-start wait.

**Headline numbers (prod, SwiftShader container):** HUD 30.5 → ~4 s; spot hop 157 → ~11 s; worst boot long task
4.3 → ~1.8 s; entry JS 2.1 MB → ~175 kB gz; physics download 1.67 → 1.20 MB gz; physics step with 3,000 colliders
1.65 → 0.075 ms; photo-spot spec > 20 min → ~3 min (desktop), 2.2 min (mobile).

**Remaining (for owners / a later round):** crowd LOD (crowd triangles ×2.4 since wave 1 — NPC); WalkerCrowd and
minimap allocations (routed above / `ui.md`); terrain shading in the worker (needs the look as data); far-terrain +
landmark build in the City constructor (~0.6 s boot task); 5 draw calls per chunk; WebGPU device-loss handler;
loading bar shows 100 % while shaders compile (needs a key); real-GPU FPS still unmeasured.

## Round 3 (features sweep): "make the game faster"

Integration at 35e414e4 (features sweep). Same CPU-only container (SwiftShader, 4 cores), prod-shaped builds served by
`vite preview`; for attributable profiles an unminified build of the same source (`--minify false`).

### Method

- **Frame JS**: the page wraps `Game.step`, `updateLife`, `render` and `drawScene` with `performance.now()` (they are
  instance properties the loop calls through) and reports mean/p50/p95 per call over 15 s after 5 s of warm-up. GL draw
  calls (`drawElements*`, `drawArrays*`) are no-ops in the probe, so the 4-core software rasteriser does not dominate
  the wall clock and the JS side of every frame is what is measured. "fps" is then rAF frames in 15 s with that stub.
- **Where it goes**: CDP `Profiler` (0.5 ms sampling) and `HeapProfiler` sampling (incl. collected objects) over the same
  window; trees/inclusive times attributed per function from the unminified build.
- Scenes: on foot at Sara Square, driving north-east on Salim Street (W held), fly over the bazaar; tier high and low,
  640x360. A/B runs interleave the old and the new build; each pair in the same block (the machine drifts by ~10 %
  between blocks, so only same-block pairs are compared).
- Not measurable here: real GPU time. Everything below is main thread (and, for the minimap, the extra Canvas2D work the
  browser does for it).

### Baseline (before this round)

Per 60 Hz frame, JS only, median of runs (step = one 60 Hz simulation step, draw = `drawScene` = three.js JS for the
main + shadow pass + post pipeline, other = rest of `render`):

| scene               | tier | rAF frames in 15 s (draws stubbed) | step    | draw     | other   | JS per frame |
| ------------------- | ---- | ---------------------------------- | ------- | -------- | ------- | ------------ |
| foot, Sara Square   | high | 8.5 fps                            | 1.21 ms | 8.64 ms  | 1.31 ms | 11.2 ms      |
| drive, Salim Street | high | 12.2 fps                           | 1.42 ms | 12.21 ms | 2.96 ms | 16.6 ms      |
| fly, bazaar         | high | 7.8 fps                            | 0.87 ms | 9.17 ms  | 1.69 ms | 11.6 ms      |
| foot                | low  | 22.3 fps                           | 0.59 ms | 3.58 ms  | 0.66 ms | 4.8 ms       |
| drive               | low  | 24.1 fps                           | 0.67 ms | 4.25 ms  | 1.39 ms | 6.3 ms       |

Findings that set the order of work:

1. **The minimap was the biggest cost and it does not show in main-thread JS.** With draws stubbed the game should run
   at the 60 Hz cap, but ran at 8-24 fps. Hiding only `.minimap-wrap` (same old build, low tier foot) gave 60 fps; the
   the whole HUD hidden on top of the new build moved high-tier frames only 366 → 416 (within run noise). The radar redrew the whole-city base image (rotated, high-quality
   smoothing) plus every road in range with `strokeRoads` 20 times a second; the Canvas2D raster/flush it causes is
   charged to the browser, not to our JS (~0.5 ms of recorded JS per draw, about half of it `strokeRoads`, `roadsIn` and an `i18next.t()` per draw).
   On a phone without GPU canvas raster this is the same effect.
2. **three.js per-object cost dominates the rest**: 70-80 % of frame JS is `drawScene`. At Sara Square on foot, high:
   242 draws (47 in the shadow pass): crowd 61 (near 48 incl. shadows, far 13), LOD tiles 31, buildings 23, props 21,
   junctions 20, traffic/other 21, dressing 15, terrain 12, roads 11, sidewalks 11 (rest < 5). About 33 µs of JS per draw
   in `renderObject` (uniform-buffer updates, bindings, VAO keys), so draws are the lever, not shader work.
3. Simulation is small: `Game.step` 1.0-1.4 ms of which `WalkerCrowd.update` 0.33 ms (320 walkers), traffic 0.16 ms,
   Rapier 0.18 ms, character controller 0.19 ms. Not the bottleneck at 60 Hz.
4. Allocation (sampled, all objects): 85-111 MB / 15 s at 7 fps (about 6-7 MB/s), GC itself only 27-46 ms per 15 s
   (0.2-0.3 % of wall). Top: `WalkerCrowd.step` 24-27 MB (V8 boxing doubles passed to non-inlined helpers; not fixable by
   restructuring without losing the readable helpers), iterator `next` 8-10 MB (of which `TrafficSystem.clearance`
   2.9 MB), `keepApart` 4.8 MB, three.js internals. Allocation is real but a negligible share of time, so it was not the
   target (this corrects the round-3 note above, which ranked it first).
5. Per-frame bookkeeping in `City.update`: `GrassField.update` scanned all ~8,000 slots every frame (66 ms per 15 s while
   driving), `ChunkManager.update` built two sorted key lists + a Set and `LodManager.update` ~100 template-string keys
   every frame, and `nearSettled` asked for a third list: 0.3-0.8 ms per frame.
6. Boot (high, 640x360): HUD at 7-14 s, 10-24 long tasks / 4.4-7.7 s, worst 2.6-5.1 s. That worst task is
   `compileAsync` (`_completeCompile` 3.1 s + `_setupBindings` 1.3 s self = program link/validate on the CPU rasteriser);
   it is behind the loading screen and the driver cost on a GPU is far smaller. The City constructor is 330 ms
   (`buildTerrainGeometry` 196 ms, landmark models 86 ms) as before. Not changed this round.

### Changes

| Change                                                                                                                                                                                                                                                                                                                                                                                                                | Files                                                                                                           | Why / evidence                                                                                                                                                                             |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Minimap draws its map into a cached north-up layer (base image + roads) and only turns the bitmap each frame; layer is remade when the zoom leaves its step (x1.2, held to 0.75 steps so a boundary never flips) or the view comes within 1.7x radius margin of the edge; label looked up per language, not per draw. Pure decision logic `layerServes/specFor/layerZoomFor`, tunables `MAP_STYLE.minimapLayer` (zod) | `src/ui/map/roadLayer.ts` (new), `src/ui/hud/Minimap.tsx`, `src/content/map.ts`, `tests/unit/roadLayer.test.ts` | frames in 15 s with draws stubbed: foot low 22 → 59 fps, drive low 24 → 60, foot high 8.5 → 21, fly high 7.8 → 26, drive high 12 → 17; screenshots of the radar before/after look the same |
| `GrassField.update` skips the slot scan while the window cell is unchanged and every slot is placed (pending terrain keeps it scanning)                                                                                                                                                                                                                                                                               | `src/game/world/GrassField.ts`, `tests/unit/grassFieldSettle.test.ts`                                           | removes the per-frame ~8,000-slot scan (66 ms / 15 s driving)                                                                                                                              |
| `ChunkManager.wanted` reuses its (sorted list, Set) per radius while the focus stays within 1 m; the unload pass no longer copies the live keys; `LodManager` reruns its tile search only after the focus moved 4 m, a radius change, a freed load slot or 250 ms                                                                                                                                                     | `src/engine/streaming/ChunkManager.ts`, `LodManager.ts`, `tests/unit/chunkManager.test.ts`                      | removes ~3 list builds + ~100 string keys per frame                                                                                                                                        |
| `for…of` over cars/walkers → indexed loops in the per-step paths (`TrafficSystem.clearance/threats`, `WalkerCrowd.positions/buildSpaceGrid`)                                                                                                                                                                                                                                                                          | `TrafficSystem.ts`, `WalkerCrowd.ts`                                                                            | `Iterator.next` from `clearance` (largest `next` allocator, 2.9 MB per 525 steps) is gone from the heap profile                                                                            |

Tried and dropped (not measurable, so not kept): hoisting `scene.updateMatrixWorld()` to once per frame
(`matrixWorldAutoUpdate = false`; shadow + post pass each walk the graph again): draw 7.15 → 7.20 ms, within noise;
allocation-free `obbAheadInLane/obbOverlap` iteration: the remaining allocation there is double boxing, unchanged.

### After (same-block A/B, old vs new build, minimap on)

| scene | tier | fps (draws stubbed) old → new | step        | draw          | other       | JS per frame old → new |
| ----- | ---- | ----------------------------- | ----------- | ------------- | ----------- | ---------------------- |
| foot  | high | 8.5 → 21.1                    | 1.21 → 1.29 | 8.64 → 8.77   | 1.31 → 0.83 | 11.2 → 10.9 ms         |
| drive | high | 12.2 → 16.7                   | 1.42 → 1.38 | 12.21 → 10.94 | 2.96 → 1.81 | 16.6 → 14.1 ms         |
| fly   | high | 7.8 → 25.7                    | 0.87 → 0.89 | 9.17 → 8.40   | 1.69 → 0.55 | 11.6 → 9.8 ms          |
| foot  | low  | 22.3 → 59.4                   | 0.59 → 0.62 | 3.58 → 3.16   | 0.66 → 0.37 | 4.8 → 4.1 ms           |
| drive | low  | 24.1 → 59.5                   | 0.67 → 0.65 | 4.25 → 3.42   | 1.39 → 0.54 | 6.3 → 4.6 ms           |

JS-only effect of the bookkeeping changes, minimap hidden in both builds (same block): `other` foot 0.88 → 0.65 ms,
drive 1.93 → 1.05 ms, fly 1.21 → 0.53 ms (-26 % / -46 % / -56 %); step and draw unchanged within noise. The unmodified
three.js draw time is the same in both builds (7.2 vs 7.2 ms foot); the draw column above moves with machine drift
and with the minimap competing for cores. A later run of the final build (no old build in that block): foot high 30 fps,
JS 9.1 ms; drive high 27 fps, 10.3 ms; fly high 31 fps, 8.8 ms; foot/drive low 60 fps, 3.2 / 4.0 ms.

### Remaining

- **Draw calls are now the whole story** (33 µs of JS each): crowd kinds (61 draws, 48 of them near meshes drawn
  twice with the shadow pass), LOD tiles (31), props (21, same material as buildings but consumers
  `BuildingColliders`, `StreetDressing`, `LandmarkOverrides`, `MosqueFinials`, `TimeOfDayLamps` look chunk meshes up by
  name; merging them into the buildings mesh also needs dequantising the glTF-quantised building attributes), junction
  surface + marks (20). A shared-geometry crowd (one draw per LOD instead of per outfit kind) would save ~40 draws.
- Shadow pass re-renders every frame (47 draws, ~11 % of frame JS); updating it every other frame for far casters is a
  quality trade for the owner of lighting.
- Boot: `compileAsync` is 3-4 s on this rasteriser, 80 programs; fewer material variants would shorten it everywhere.
  City constructor (far terrain shading 143 ms in one task) could be sliced like `loadFarCover`.
- `WalkerCrowd.step` boxes doubles passed to helper calls (24-27 MB / 15 s sampled): only worth restructuring if GC shows
  up on real devices (here GC is ~0.3 % of wall time).
- React: `publish()` every 100 ms re-renders Speedometer etc. (~60 ms / 15 s in drive); fine.
- The first minimap draw and every layer remake cost one road stroke over the ~3x larger layer square (not timed
  separately; roughly every 100 m of travel, or at a zoom step); if a phone shows a hitch there, remake it in an idle callback.
- `npm run typecheck` fails on the integration branch before this round: `tests/unit/jobs.test.ts:450` passes an
  `inCity` property that `StreetEventDirector`'s `Pick<FeatureHost, …>` no longer has (not touched here).
