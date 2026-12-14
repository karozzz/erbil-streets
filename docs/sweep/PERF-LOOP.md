# PERF-LOOP: professional-style optimisation, phase by phase

Branch `perf/loop`. Machine: Apple M4, Chrome (real GPU via ANGLE/Metal), headless, 1280x720 desktop / 915x412 @3x phone.
The Mac is shared with other agents' browsers (load average 6-9), so **wall-clock times swing 2-3x between runs**.
Decisions therefore rest on CPU-profile self time (CDP sampler, unminified build) and counts, not on single HUD times.
Probes (outside the repo): `load.mjs` (time to HUD, requests), `prof.mjs` (boot CPU profile, top self time + callers),
`fps.mjs <url> <tier> [phone]` (rAF frame time, `renderer.info`, heap).

## Techniques studios use (and where they apply here)

| Technique | Source | Here |
| --- | --- | --- |
| Profile first, budget per frame (16.6 ms: CPU sim / render submit / GPU) | Guerrilla Decima visibility talk (GCAP 2017), Meta Quest perf docs | profile-driven phases; every change has a before/after |
| Stream world in tiles on a background thread, main thread only activates ready tiles | [Guerrilla, Horizon Zero Dawn visibility](https://www.guerrilla-games.com/media/News/Files/GCAP2017_DecimaVisibility.pdf) | already: chunk decode worker pool (ADR-030), nearest-first LOD tiles |
| Fast first playable: load the spawn area, stream the rest | [Meta: open world asset streaming](https://developers.meta.com/horizon/documentation/unity/po-assetstreaming/) | start radius 350 m (lead); next: defer the 8 MB character set |
| HLOD / impostors / far silhouettes | Witcher 3 Umbra talk (GDC), Virtuos GDC 2024 | LOD tiles, tree far silhouettes exist; crowd LOD exists |
| Cull + batch: draw calls are CPU cost per object (~33 us each in three.js here) | [three.js perf guides](https://www.utsubo.com/blog/threejs-best-practices-100-tips), perf.md round 3 | 521 draws on High: biggest steady-state lever |
| Instancing / BatchedMesh for same-material, varied geometry | three.js docs (BatchedMesh r159+) | props+buildings share a material but consumers look meshes up by name (see perf.md) |
| PSO / pipeline precaching so first use never compiles | [Unreal PSO precaching](https://forums.unrealengine.com/t/pso-precaching-for-open-worlds/2349922/2) | `PostFX.compileAsync` at scene call depth (lead d7e2bf34); ~10 programs still late |
| Shader variant reduction | industry-wide | 80 programs; fewer material variants shortens compile everywhere |
| GPU-compressed textures (KTX2/BC7/ASTC) + mip streaming | Khronos KTX2 | already KTX2 for surfaces and characters |
| Memory/GC control: no per-frame allocation | GDC "zero-alloc" talks | measured earlier: GC 0.3 % of wall, low priority |
| Dynamic resolution + quality tiers + thermal limits on phones | console/mobile practice | `ResolutionGovernor` + tiers exist |
| Network: compression, immutable caching, priority, code splitting | web.dev | `/assets` immutable; `/city` + `/models` 1 h SWR; entry JS 175 kB gz |

## Baseline (build of 0843ad42 + lead's d7e2bf34, local prod build)

- Time to HUD, local, 3 runs: 20.3 s, 29.9 s (shader precompile hit its 15 s cap), 26.9 s while other agents loaded the GPU. Lead's quiet-machine best: 7.5 s. Live (before d7e2bf34): 34-39 s.
- Bytes before the game exists: 11.3 MB (4.6 MB characters, 3.1 MB Rapier wasm uncompressed, 1.0 MB Basis wasm, 1.6 MB surface KTX2, rest city).
- Boot main-thread profile (unminified, 29 s run): `insideFootprint` + `pointInPolygon` + `distanceToPolygonEdge` **5.0 s self**, `_completeCompile` 4.7 s, GL `bufferData` waits 7.5 s (GPU-process contention).
- Steady state (HUD + 4 s, `renderer.info`, last frame): desktop High 521 draw calls / 4.99 M triangles / 498 MB JS heap; phone Medium 232 / 1.38 M / 248 MB; phone Low 112 / 0.67 M / 200 MB. rAF p50 16.7 ms everywhere (60 Hz vsync cap: M4 has headroom; High p95 33 ms = occasional dropped frame). GPU ms per pass is not measurable headless; real phones are untested.

## Phase plan (ranked by gain / effort)

1. **Boot CPU hot spots** (done, below).
2. Shared KTX2 loader (done, below).
3. Defer the 10 character models: crowd starts with the procedural cast, realistic batches join via a `CityLife.addRealistic`, player model first. Saves ~4.6 MB (+ normals) before play. Needs WalkerCrowd kinds to grow at runtime (`bySlot`, mix weights): moderate risk.
4. Precompile the CSM shadow-depth and post quads in `compileAsync`. **Re-measured: only 2 programs (High) / 0 (Low) link after the HUD in 15 s of flying (69 / 59 before it), so low value; drop unless a gameplay path (night, weapons, police) shows more.**
5. Draw calls on High (521): merge props into the buildings mesh per chunk (consumers find meshes by name), shared-geometry crowd (-40 draws), junction surface + marks (20).
6. Shadow pass every other frame for far casters; phone GPU cost (needs a real device).
7. `addPolygon` scanline raster (574 ms of boot) and far-terrain shading slices.
8. `/models` cache `max-age` up (names are not hashed: needs hashed filenames first).

## Phase log

### Phase 1: boot polygon tests (commit 068a615b)
- Cause: `insideFootprint` = `pointInPolygon || distanceToPolygonEdge` (full second scan with `hypot`) per terrain vertex / raster cell, and `StreetDressing.footprints` tested every roof triangle against every landmark ring even in chunks nowhere near one.
- Change: one-pass test with squared distance and early exit; rings filtered by chunk bounds; randomized test vs the old composition.
- Before -> after (same profile method, unminified): insideFootprint self time 5.0 s -> 1.0 s; sampled boot 31.5 s -> 6.5 s HUD (machine noise included; the profile numbers are the evidence).

### Phase 2: one KTX2 loader
- `src/game/world/sharedKtx2.ts`; "Multiple active KTX2 loaders" warning gone (3 boots, no warning). HUD of 3 boots after both changes: 10.6, 7.4, 5.6 s (baseline 20-30 s, same noisy machine).

## Round 2 (perf agent, 2026-11-18)

Probe: `thr.mjs` = local prod build behind CDP network throttling (10 Mbps down, 80 ms latency), HUD time + KB by type before the HUD. Live probes (`reqs.mjs`) swing too much to judge a change: three runs of a7b5ca8e live gave game 8.9 / 10.6 / 38.6 s and HUD 34 / 44 / 129 s.

### Phase 3: spawn ring first, far LOD tiles held (commit 5086d27c)
- Cause: LOD tiles (1 km, up to 14.5 MB before the HUD) were requested from the first frame and shared the connection with the start-ring chunks.
- Change: `City.lodHold` is true while `phase === 'loading'` and the shader precompile has not started (= the 350 m ring is in); the tiles then stream during the compile and after.
- 10 Mbps / 80 ms, HUD: before 34.3, 34.3, 28.2 s; after 30.4, 27.7, 22.1 s. LOD MB before the HUD 13.6 / 14.5 / 9.4 -> 9.4 / 7.4 / 4.4.

### Phase 4: realistic cast after the ring (commit 21b48aa9)
- Cause: `Game.create` awaited all 10 character meshes + albedo maps (4.6 MB), which also shared the connection with the ring chunks.
- Change: the game starts with the procedural crowd and player; when the spawn ring is in (the moment the precompile starts) the cast loads, then `CityLife.addRealistic` appends the kinds (`WalkerCrowd.addKinds`, mix weights rebuilt in place) and `foot.useRealistic` swaps the player body. Realistic walkers replace the procedural ones as those despawn (first ones after ~25 s in the fly-mode probe).
- 10 Mbps / 80 ms, with phase 3: game object 11.7 s -> 4.9 s; HUD 28.9, 15.2, 13.8 s (first run an outlier: 3 MB of LOD before the HUD on a loaded machine). Shader links after the HUD: 0.
- e2e (real-GPU Chrome, 136 tests): 92 passed, 26 failed; all on the known list except `boot.spec:59` (mobile; asserted `grounded` the instant the ring settles: failed 2 of 9 runs under load on this build, 0 of 8 on a7b5ca8e; the test now waits for `grounded`) and `features.spec:405` (taxi shift: fails on a7b5ca8e on mobile; desktop passed in isolation).

## Round 3 (perf agent, 2026-11-18)

### Phase 1: player first, map after the ring (commits "Hold the 870 KB far-terrain map..." and "Load the player's own character...")
- Player: the player's model (~0.75 MB) loads when the ring settles and the shader precompile awaits it, so play starts with the realistic body; the other nine models (`splitCast`) stream after. `OnFootPlayer.useRealistic` only adds missing models. New e2e `boot.spec` "the player wears the realistic body when the HUD appears" (`Game.playerWearsRealistic`).
- Map: `City.loadFarCover` (map.binz, 870 KB) is scheduled 3 s after `lodHold` clears instead of at construction.
- Measured at 10 Mbps / 80 ms (`thr2.mjs`: adds `playerReal` = realistic bodies the player has at HUD, and the map request time), same-day baseline build of origin/main (55a93411) vs this build:
  - map.binz request, baseline 7.9 / 8.1 / 7.9 / 7.8 s (ring settled 12.1-12.3 s: requested 4 s BEFORE the ring) -> new 14.9 / 14.8 / 14.5 / 14.8 s (2.5-3 s after the ring). Deterministic.
  - Player body at the HUD (baseline `foot.realistic.length`): 0 in the two quick runs (a body pop after play starts), 10 in the slow ones (the cast had arrived by then). New: 1 (player only) in the quick runs, 10 in slow ones: never 0.
  - HUD time, baseline 45.4 / 24.6 / 16.3 / 15.7 / 32.0 s; new 42.0 / 31.3 / 17.6 / 45.8 s. Spread 16-45 s on this shared Mac is larger than any effect: **no HUD-time win claimed**. The win is the body (no pop) and the map no longer competing with the ring.
  - Probe note: a few background-launched probe runs hung (both builds); foreground runs did not.

### Phase 2: realistic crowd replaces procedural walkers faster
- `WalkerCrowd.recycleBehind`: after the cast is added, procedural walkers that exist at that moment, whose outfit has a realistic stand-in, are removed one per frame (only while the crowd is at its target) when they are >= 45 m from the focus and > 80 degrees off the camera axis, and idle (not in a group, seated, fleeing, hurt or dead). Spawn refills them from the new mix (`CROWD_MIX` and `crowdShare` untouched). It ends by itself once those walkers are gone (uid mark).

### Worker / map.binz findings and hashed-filename proposal (proposal only; Worker and `public/city` are off limits)
- `/city/*` is served as Worker static assets with `max-age=0, must-revalidate`: every visit revalidates each of ~hundreds of chunk files; a Cloudflare HIT is fast from here, a revalidation still costs one round trip (80 ms on a phone link) per file, in the critical path of the spawn ring.
- Live timing swings 3-10x between runs (`map.binz` 870 KB took 8-11 s at times), so the Worker/cache edge is the dominant live variable, not the client.
- Proposal: bake content-hashed names (`chunks/<x>_<z>.<hash>.binz`, `map.<hash>.binz`, `/models/<id>.<hash>.glb`) plus a small manifest (hashed, or `max-age=0` itself) that the client reads first; then every `/city/*` and `/models/*` file can be `public, max-age=31536000, immutable` (zero revalidation round trips on repeat visits) and a deploy changes only the files that changed. The client change is one lookup in `ChunkStore` / the model loader; the bake change is the manifest writer. Also worth checking: the manifest could carry the byte sizes so the loader can prioritise the ring first without guessing.

### Phase 4: boot CPU (`addPolygon`, `clearWalks`)
- Boot profile (unminified, CDP sampler, same method as round 1): `insideFootprint` 1196 ms self, of which `FootprintGrid.addPolygon` 843 ms (every cell tested against every vertex) and `clearWalks.cleared` 139 ms (every walk point tested against every landmark ring).
- Change: `addPolygon` = scanline fill for the inside + per-edge distance marking within `margin` (cost follows area and outline); `clearWalks` rejects points outside a ring's grown bounding box first. A randomized test checks `addPolygon` marks exactly the cells `insideFootprint` accepts (40 concave outlines, margin 0 and > 0).
- After: `insideFootprint` 273 ms self; neither function is in the top of the profile. Next in the ranking: `landmarkVertexMask` via `hideIn` ~220 ms (chunkReady + tileLoaded), `streetInFront` ~225 ms, then `_completeCompile` (GPU/driver, not CPU we control).

## Round 4 (perf agent, 2026-11-18)

### Phase 1: character retries, player model never blocks play
- Cause: `loadRealisticModels` did one `fetchBinary` + KTX2 load per model with no retry; one dropped request lost the player body (or the whole cast) for the session, and `precompile` awaited the player's model with no bound.
- Change: `retryAsync` (backoff.ts, same `STREAMING.retry` policy as the chunks) wraps each model's geometry + albedo load (`modelAttempts` 6, request timeout `fetchTimeoutMs`). `Game.playerModelWait` caps play's wait for the player's model at `playerModelWaitMs` (8 s); the load keeps retrying in the background, then `foot.useRealistic` swaps the body, and if the cast was already added `life.addRealistic` gets the player's kinds. Unit test: `retryAsync` in `backoff.test.ts`.
- CDP proof (`retry.mjs`, 10 Mbps / 80 ms, Playwright route on `/models/characters/*.glbz`):
  - first two requests of every model aborted (connection reset): play started at 25.8 s with the realistic body worn (the retries finished first), 10/10 models in the crowd 60 s later, 3 attempts per file.
  - first request of every model hung 25 s: no block, HUD at 31.2 s with the procedural body (`wearsRealistic false`), the 20 s timeout then the retry, realistic body worn and 10/10 models 60 s later.
- Known limit: the late swap replaces the body in view (no fade). The pop only happens on a link slow enough to miss the 8 s cap.

### Phase 2: boot CPU
- Profile (dev server, unminified, CDP sampler): `LandmarkOverrides.hideIn` world-vertex loop 357 ms + `Vector3.fromBufferAttribute`/`getX`/`getY` ~300 ms; `streetInFront` 215 ms.
- Change: `hideIn` reads `Float32Array` positions directly and applies the matrix elements inline (style ids only read when the filter has styles); `streetInFront` rejects a segment by its box and compares squared distances before a sqrt.
- After (2 runs each, same method): `hideIn` callback 155-170 ms, no `fromBufferAttribute`, `getX/getY` 60 ms; `streetInFront` out of the top. About 600 ms of main-thread boot CPU gone.

### Phase 3: bytes and ordering
- Bytes (brotli, what Vercel sends): entry JS chain before the game ~0.6 MB (main 68 KB, three 251 KB, react 75 KB, FreeFlyInput 85 KB), Game chunk 223 KB, Rapier wasm 852 KB (3.1 MB raw; live is served `content-encoding: br`, checked), Basis wasm 204 KB. City, models and textures before the HUD are 8-10 MB, so the code is not the lever. `promo.mp4` is only fetched when the follow ad shows.
- Ordering bug found with `tl.mjs` (request timeline): `/city/manifest.json`, `far.binz` and `props.glbz` were only requested after the Rapier wasm finished (4.3 s at 10 Mbps on a local uncompressed server), because `City.load` ran after `Promise.all([renderer, physics])`. Now `City.load` starts at once and awaits the physics promise only for its constructor: manifest at 1.5 s instead of 4.3 s.
- 10 Mbps / 80 ms, `thr2.mjs`, same-day baseline (origin/main 8c64e252) vs this build, 3 alternating runs each: ring settled 11.56 / 11.57 / 11.57 s -> 11.26 / 11.39 / 11.37 s; HUD 16.4 / 17.0 / 16.1 s -> 15.6 / 15.6 / 13.8 s. (Local `vite preview` does not compress, so the wasm cost is overstated against live.) Includes the boot-CPU change.
- HTTP caching: live `/assets/*` is `immutable` already (checked). `/textures/*.ktx2` (1.4 MB of surface atlases, needed for the ring) was `max-age=0, must-revalidate`: now `max-age=3600, stale-while-revalidate=604800` with `/audio`, like `/models`.
- Not done, proposal: safe long cache for the unhashed `/models/*` and `/textures/*`. A tiny build step (Vite plugin or a script in `tools/`) writes `{ "<path>": "<sha1 first 10>" }` for `public/models` + `public/textures` into a generated TS constant; one `assetUrl(path)` helper (used by `realisticHumans`, `LandmarkAsset`, `LodManager` model URLs, `surfaceTextures`) appends `?v=<hash>`; the headers become `public, max-age=31536000, immutable`. A changed file gets a new URL, unchanged files stay cached across deploys, no Worker change. Same idea for `/city/*` needs the bake to emit hashes (Worker/`public/city` off limits).
- Considered and rejected: delaying the 1.4 MB surface textures until the ring settles. The materials change when the textures land, so the shader precompile would have to wait for them: it moves the same bytes from before the ring to after it, no net HUD gain, and risks a late program compile.
- Next: `<link rel="modulepreload">` for the Game chunk (it is requested ~0.7 s after the entry because the chunk hash is only known at build; needs a small Vite `transformIndexHtml` hook); `streamRealisticCast` still starts all nine models at once (3.2 MB) while landmarks are decoding.

## Round 5 (perf agent, 2026-11-18)

### 1. modulepreload for the Game chunk: measured, not shipped
- Built a Vite `transformIndexHtml` plugin that preloads the Game and Renderer chunks (plus their static imports) from index.html. At 10 Mbps / 80 ms (`thr2.mjs`, same-day baseline, 3 alternating runs) the game object appeared at 4.74 / 4.78 / 4.81 s (baseline) vs 4.90 / 4.96 / 5.09 s (preload): no gain.
- Why: the request timeline (`tl.mjs`) shows the Game and Renderer chunks are requested at 0.84 s, right after `main`, and finished by 1.2 s. The long pole is the Rapier wasm (1.77 s to 4.98 s locally, uncompressed 3.1 MB; ~0.7 s on live with brotli). Dropped; nothing to preload that is not already early.

### 2. Cast loads after the loading screen is gone
- `streamRealisticCast` now also waits for `phase !== 'loading'` (`Game.loadingScreenGone`), so the nine models (3.2 MB) never share the connection with the ring, landmarks or the precompile; the player's own model is unchanged (still awaited by play, 8 s cap).
- 10 Mbps / 80 ms, alternating 4 runs: HUD 15.1 / 13.2 / 13.7 / 15.1 s vs baseline 37.3 / 13.2 / 14.9 / 15.1 s. Ring settled 11.34-11.36 s in both. Honest reading: the typical HUD time is unchanged (~13-15 s); the slow mode (26-42 s HUD with the cast already in at the HUD, seen in 4 of 11 baseline/preload-build runs) did not appear in the 4 staggered runs, which is suggestive, not proven, on a shared Mac.

### 3. Long caching for `/models` and `/textures`
- `vite.config.ts` hashes every file under `public/models` and `public/textures` (sha1, 10 hex) into the `__ASSET_HASHES__` define (works in dev, build and vitest). `assetUrl(path)` (`src/engine/streaming/assetUrl.ts`) returns `path?v=hash` and throws for an unknown path. Routed through it: `LandmarkAsset.parseLandmark` (full + LOD), `realisticHumans.loadRealisticModels` (geometry, albedo, normal), `SurfaceDetail.loadSurfaceTextures`. `fetchBinary` now looks at the path before `?` to decide whether to gunzip.
- `tests/unit/assetUrl.test.ts`: every `/models` / `/textures` literal in `src/content` has a hash; no file outside `src/content` and `assetUrl.ts` names such a path (a raw URL elsewhere fails the test).
- `vercel.json`: `/models/*` and `/textures/*` are `public, max-age=31536000, immutable`; `/audio` stays SWR (not routed through the helper).
- Probes that route-match model URLs need a trailing `*` now (`**/models/characters/*.glbz*`).

### 4. Late player-model swap
- If the swap happens after the loading screen and the player is on foot, `loadPlayerModel` bumps `blink` first (the black flash doors use, instant black fading over 0.5 s), so the body changes behind it. Play is not delayed. Proof (`retry3.mjs`: first request of every model hangs, link 10 Mbps, on foot): HUD with the procedural body, later realistic, exactly 1 `.blink` element mounted; in fly mode (no body visible) no flash.

### Deploy and live proof
- Deployed erbil-streets-c74j746pn (9bbccdc5). Live `/textures/*` is `immutable`; the Game chunk contains `assetUrl`. Fresh browser context, 25 s of play each visit: first visit 61 `/models`+`/textures` requests all from the network; second visit 61 resources, 0 with transfer (no revalidation), no page errors (`second.mjs`). A changed file gets a new `?v=` by construction (hash of content, unit-tested table).
- e2e: full run before the rebase 80 passed / 28 skipped / 9 failed during the network outage (1.7 h run); the 9 re-ran clean on the rebased build (67 passed, 2 skipped).

## Round 6 (perf agent, 2026-11-18)

### 1. Bimodal HUD time: it is the shader compile, not the network
- `performance.mark('boot:ringSettled' | 'boot:playerModel' | 'boot:compileEnd')` added (read with `performance.getEntriesByType('mark')`; `thr4.mjs`). 10 Mbps / 80 ms, local preview, 6 runs: ring settled 11.2 s every time (14 MB before the HUD at 10 Mbps = 11.2 s: bandwidth bound), player model +1.6 s, compile end +1.8 s, HUD 13.3 s. The slow mode is the compile: first run after a fresh build 14.5 s (compile 3.3 s); in a second series 3 of 5 runs had compile 5-7 s (HUD 18.7-19.4 s). The 15 s cap was never hit here (live slow runs of 26-42 s would be ring + cap + player wait). Cause not the network and not what the compile queues behind on our side: the slow runs also had `lodHold` kept through the compile (nothing downloading but the player model), and the cast already waits for the loading screen. It is the GPU driver / Metal shader cache (cold after a build, contended by 5 agents on a shared GPU). Not fixable from the app except by compiling fewer programs; left as is.
- Tried: keep LOD tiles held until the HUD (they download during the compile, 1.1-3 MB): HUD unchanged (13.8-14.0 s vs 13.3 s) because the compile, not the bytes, is the pole then. Reverted.

### 2. Rapier wasm preload on live: no gain
- Live (brotli), 10 Mbps / 80 ms, `thr5.mjs` injecting `<link rel=preload as=fetch crossorigin>` for the wasm through a route on index.html, 3 alternating runs: game object 3232 / 3308 / 3194 ms (baseline) vs 3269 / 3245 / 3736 ms (preload). Not shipped.

### 3. Streaming hitches
- `GroundField`: casts per frame are now capped by time too (`GRIME.rayBudgetMs`, 1 ms, checked every 64 rays, each frame still advances); `raysPerFrame` stays as the ceiling. Medium phone x4, 60 s drive from qaysari_bazaar (`hitch4.mjs`, 2 alternating runs each, main with the world agent's walk trimming vs this build): long tasks 197 / 153 -> 138 / 129, max 432 / 410 -> 391 / 381 ms. Noisy (shared Mac); the remaining long tasks are three.js render, GC and `FreeFlyInput`-bundled helpers, the fps lane.
- `City.onChunkReady` (walk trimming, world agent c20b3d3b), timed per chunk on desktop (38 chunks): `pedestrianNav` 0.9 ms, `roofIndex` 2.3 ms, `cutCrowd` 2.5 ms, `cutNeighbours` 0.8 ms (about 6.5 ms per chunk, 20 ms max). `roofIndex` now does the matrix maths inline instead of a Vector3 per vertex: 2.3 -> 0.4 ms (same triangles; `tests/unit/roofIndex.test.ts` checks the world position and that walls are skipped). Per chunk now about 3.6 ms. `cutCrowd` (2 m sampling x up to 9 roof indexes) is the next cost.
- `createStreetDressingGeometry`: not a main-thread hitch as found. `DressingGeometryBuilder.step(deadline)` already slices by time (checked every 32 items) from `StreetDressing`'s plan then mesh steps; the one-shot `createStreetDressingGeometry` is only used for light-prop templates. Left alone.

### 4. Cast one model at a time: not done (out of budget; the cast already waits for the loading screen, so it does not affect the first thing the player sees).

## Round 7 (perf agent, 2026-11-18)

### 1. Fewer programs: one CSM shadow graph for every material
- Count (`progs.mjs` hooks `Pipelines._getRenderPipeline`, 20 Mbps, local preview): 66 render pipelines by 8 s after the HUD (41 before `compileEnd`, 25 after: the sync first frame builds ~13, then the cast crowd builds ~11 during play, one every 0.3-0.5 s).
- Cause of the duplicates: three's `CSMShadowNode.setup` builds new `reference` nodes for every material builder, so the generated fragment (and instanced vertex) text differs only by node ids (`NodeBuffer_76591` vs `NodeBuffer_81633`). Identical graphs compiled as separate programs: 10 realistic-crowd outfits (same 52240-char fragment, 10 programs), 6 `light_*` dressing bins, `props` vs `buildings`, `roads` vs `junction_surface`.
- Change: `SharedCsmShadowNode` (`src/engine/render/SharedCsmShadowNode.ts`) caches `setup`'s graph, used in `Game.applyCascades`. Test: `tests/unit/sharedCsmShadowNode.test.ts`.
- Result: 66 -> 50 pipelines (unique fragments 55 -> 38); in-play pipelines 69 -> 53 six seconds after the HUD (the ten crowd-outfit compiles during play are gone: crowd 11 -> 2 programs). Boot-time programs 41 -> ~36.
- Pixels: `shot.mjs` png at 3 spots (fly, tier high, time 11), 2 runs of each build. The Mac makes two runs of the SAME build differ (walkers, cars, water): restricting to pixels equal across both base runs and both new runs, base vs new differs in 0.1-0.2 % of them (261 / 596 / 368 px, almost all <= 27 levels, scattered, no region). Not bit-exact provable on this scene; no visible change expected (same lighting maths, only shared nodes).
- Compile time / HUD: no demonstrable change. Warm: compile 1.8-3.8 s both builds (bimodal on a shared Mac), HUD 3.7-6.1 s base vs 4.1-5.8 s new. Cold (a fragment tweak per run): 4.4-7.7 s vs 4.4-10.8 s. Cold Metal cache could not be cleared (the 3.9 GB cache under the Chrome helper is not mine to delete). The win is fewer programs and no compile hitches in the first minute of play.
- Tried and dropped: (a) un-culling every object for the precompile: no extra programs found (the late ones are not culled, they do not exist yet); (b) a second `compileAsync` pass after the first (dressing, junction and LOD meshes are built while the first compile runs): moves 5-8 programs from the sync first frame to a parallel pass but adds 0.2-1.2 s, HUD unchanged warm. The sync first frame is 0.4-0.5 s warm but 1.2-6 s when cold (the shadow-depth variants, GTAO and output pipeline are only ever built there, `compileAsync` does not do the shadow pass).
- Not done / ideas: (1) shadow-depth programs copy the whole `colorNode` just to read `.a` (props shadow fragment 111 k chars, buildings 168 k): patch `Renderer._getShadowNodes` to skip the colour for opaque materials; changes nothing visible but touches a private; (2) remaining duplicates differ only in the instance-matrix buffer id (debris_* x6, MeshStandard `Mesh` x5, junction roads): needs one shared instance buffer; (3) compile shadow pass in the precompile.

### 2. `cutCrowd`
- Re-measured in page on 17 chunks after boot: 0.8-1.2 ms per chunk (the 2.5 ms of round 6 was cold JIT). ~1000 walks, 15 k points; `TriIndex.covers` is the cost. Filtering roofs by the walks' bounding box and a plain loop instead of `some`: inside the noise (same build varies 350-740 ms in the profile). Dropped; nothing shipped. Defer-by-frames not done: it would need walkers held off uncut walks for ~1 ms of saving per chunk.

## Round 8 (perf agent, 2026-11-18)

### 1. Opaque materials no longer copy their colour graph into the shadow-depth program
- r186's `Renderer._getShadowNodes` builds the shadow fragment as `vec4(0,0,0,material.colorNode.a)`, so props / buildings / landmarks compiled their whole colour graph (props 111k chars, landmark 41k) to read an alpha that only matters with alphaTest / transparency. No public API skips it (`castShadowNode` still multiplies `colorNode.a`). `skipOpaqueShadowColor` (`src/engine/render/OpaqueShadowNodes.ts`, installed in `createRenderer`) wraps the private hook and nulls `colorNode` for materials that are not transparent, alphaTest, alphaHash, alphaToCoverage, transmission or masked; the shadow material's own constant colour is used. If the hook is gone it warns and does nothing. Test: `tests/unit/opaqueShadowNodes.test.ts`.
- Shadow fragments after: props 1079 chars, qaysari 1075, signalHeads / Mesh 1083 (were 111875 / 41179 / 3136). Pipeline count unchanged (51 vs 53, same unique programs).
- Sync first frame (`drawScene` #1), COLD (random fragment tweak per run, `tm.mjs`), 4 alternating runs: base 1378 / 1220 / 1447 / 1563 ms, new 573 / 477 / 804 / 633 ms. HUD is bimodal on the scene-pass compile (1.7 s or 3.0 s, both builds), so HUD medians stay inside that noise (base 3.8-7.2 s, new 3.7-5.6 s).
- Pixels: shot.mjs at 3 spots, 2 runs per build, pixels equal across both runs of each build: base vs new differs in 0.1-0.3 % (max 27 levels), while a third run of the same build differs from the first two in 0.5-7 % (walkers, cars, water). No shadow change detectable.

### 2. Precompiling the shadow pass: not done, nothing left worth it
- With the shadow fragments tiny, what the sync first frame still builds is ~11 scene programs for meshes created after `compileAsync` collected its list (`buildings_lod` 143k chars, dressing, junction roads/marks) plus GTAO and the output quad (both 9k chars, ~10 ms). `compileAsync` of the shadow pass would also not work as is: r186 queues the override material and builds it later, after `renderObject` has restored its colorNode/positionNode, so the program would be the default one. Round 7 already measured a second scene `compileAsync` pass: no HUD gain.

### 3. Instance-buffer duplicates: not done
- The 6 `debris_*`, 5 `Mesh` and the junction-road duplicates differ only by `NodeBuffer_<id>` / `buffer<id>` in the instanced vertex shader (UBO of mat4[count]), the fragment is identical. They are separate programs because the program cache keys on the vertex text, and the id is the UBO's name bound at link time; sharing needs one instance buffer for several InstancedMeshes (different counts) or rewriting generated GLSL. Not worth the risk for ~12 programs of 25-100 ms.

## Round 9 (perf agent, 2026-11-18)

### 1. Bytes before the HUD: full landmark models and far tiles wait
- Request timeline at 10 Mbps / 80 ms (`tl2.mjs`, `items2.mjs`; local preview, so Rapier wasm is 3 MB uncompressed instead of ~1 MB br): before the HUD ~14.4 MB arrived. The spawn ring (850 KB of chunks) was requested at 8.9 s, after the wasm, LOD models, 1.5 MB of surface textures and **3.2 MB of landmark full models** (citadel_inside 1195 KB, qaysari 707, citadel 598, shar_park 256, nishtiman x2 300, shanadar 143) were already in flight, so the ring settled at 11.3 s only because of bandwidth sharing. After the ring the 21 LOD tiles (up to 4.7 MB) started too and slowed the player model.
- Change: (a) `LandmarkOverrides.holdFull`: while the loading screen is up no deferred full model is requested; the LOD stands in. (b) At ring-settled `allowInView(frustum)` releases the full models of landmarks whose footprint is inside the camera frustum (at spawn: Citadel + Citadel inside, 1.8 MB, they download beside the compile and the player model); `precompile` waits for them with the player model's cap (`landmarksInViewWait`), so nothing in view pops at spawn. Landmarks behind the camera (Shar Park, Qaysari, Nishtiman, Shanadar, 1.4 MB) swap after the HUD. (c) `lodHold` now lasts until the HUD (round 6 tried it when the compile was the pole; now bytes are).
- 10 Mbps / 80 ms, 4 alternating runs vs a same-day build of cb8909dd (`thr9.mjs`): ring settled 11.29 / 11.29 / 11.31 / 11.36 s -> 8.4 s in all four; HUD 13.7-13.8 s -> 11.6 s (3 runs; one new run hit the compile's bimodal slow mode, 13.7 s, a base run did the same earlier at 18.8 s). Bytes before the HUD 14.3-14.6 MB -> 12.2 MB (LOD tiles 1.4-1.7 MB -> 0, they come in right after the HUD).
- Trade-offs: far (LOD) city tiles appear right after the HUD instead of partly before it; a player who turns around in the first seconds sees the Shar Park / Qaysari LOD models for the 1-3 s until the full ones swap in (the same LOD-to-full swap the distance rule already does everywhere). Test: `tests/unit/landmarkFullHold.test.ts`.

### 2. Sync first frame programs: dead end again
- Tried waiting (up to 2 s) for the dressing / junction build jobs to finish before `compileAsync` collects its list: `pending` never drops during the loading phase (the jobs run in play frames), so it waits the whole cap, HUD +2 s, and the first frame still builds 49-50 programs (cold first frame 385-600 ms unchanged). Reverted. Making those meshes exist earlier would need the dressing/junction builds to run during loading, which adds their CPU before the HUD; not pursued.

## Round 10 (perf agent, 2026-11-18)

### 1. Loaded full landmark models never pop in view
- `LandmarkOverrides.update(eye, frustum)`: a full model that has downloaded while its footprint is inside the camera frustum keeps the LOD (`swapSince`) and swaps at the first frame it is outside, or after `STREAMING.landmarkSwapWaitMs` (4 s) of being stared at (`swapDue`). Not applied while `holdFull` (behind the loading screen) or before the first frustum is known. Tests: `landmarkFullHold.test.ts` (`swapDue`, in-view/out-of-view; both mutation-checked).

### 2. Citadel inside waits for the HUD (`lodAtSpawn`)
- Frozen real-GPU spawn frame (1280x720, high tier, camera 201 m from its centre, `r10/cit.mjs` + `diff.mjs`): `erbil_citadel_inside` full vs LOD vs hidden = **0 differing pixels** in all three pairs (the mound slope hides the crown from the spawn pose; hiding `erbil_citadel` instead changes 50% of the frame, so the probe does work). So it is not an owner look decision: `lodAtSpawn: true` on its asset keeps it out of `allowInView`. Saves 1.2 MB before the HUD. A saved game that spawns on the ramps sees the LOD until the full model downloads (same swap rule as item 1).

### 3. Distance LODs of the landmarks wait too
- ~1 MB of `*_lod.glbz` was requested the moment the city was built (4.8 s), ahead of the ring chunks. Now `adoptLod` runs only when `holdFull` is off or the landmark has a loaded chunk/tile (`lodPending`). The far LOD tiles are held until the HUD as well, so no far hole opens: models are requested the frame the HUD opens, before the tiles (1.4-4.7 MB) can land.

### Numbers (10 Mbps / 80 ms, local preview, `thr9.mjs`)
- Before (round 9): ring 8.4 s, HUD 11.6 s, 12.2 MB before HUD.
- After: ring 7.93 / 7.98 / 7.97 s, HUD 10.7 (items 1+2 only) then 10.2 / 10.1 s, 10.2 MB before HUD. One run hit the compile's slow mode (compile 3.3 s, HUD 16.6 s), unrelated.

### 4. Surface textures behind the ring: not worth it
- Timeline: surface ktx2 (1.5 MB) finish 6.2-7.9 s, interleaved with the ring chunks (6.1-8.5 s); ringSettled 8.3 s. Precompile cannot start before the textures are in anyway, so moving them behind the chunks moves the ring earlier by what the textures cost (~1.2 s) and the precompile start not at all. Skipped.
- Remaining pole before the ring is the 3 MB (uncompressed locally, ~1 MB br live) Rapier wasm at 1.7-4.8 s: nothing else is requested until it lands (chunks start at 6 s); it needs a code-level change to physics boot, not tried.
