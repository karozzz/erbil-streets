# FPS-LOOP: runtime frame cost (fps agent, branch fps/loop, 2026-11-18)

Lane: frame ms, draw calls, GPU cost per tier. Perf agent owns loading/streaming/boot. Probes live outside the repo
(scratchpad `fps/`): `spots.mjs` (rAF + `drawScene` ms + `renderer.info` at photo spots, optional CDP CPU throttle),
`ro.mjs` (every `renderObject` call of one frame, grouped by mesh name, main vs shadow pass), `ab.mjs` (same-page
interleaved A/B toggle), `cmp.sh` (old build vs new build, alternating). Forced tier (`?tier=`) turns the governor off,
so numbers are stable per tier. M4 shared with 4 other agents (load average 16-25): wall times swing 2-3x, so only
interleaved A/B and counts are trusted.

## Baseline (build 55a93411, qaysari_bazaar spot, draw calls = `renderObject` calls in one frame)

| Tier (viewport)        | main pass | shadow pass | total |
| ---------------------- | --------- | ----------- | ----- |
| High (1280x720)        | 337       | 347 (3 cascades) | 684 |
| Medium (915x412 @3x)   | 264       | 87          | 351   |
| Low (915x412 @3x)      | 226       | 2           | 228   |

Findings that set the order:
1. High shadow pass = 3 cascades, each re-draws every caster; crowd kinds, props, far trees draw 3x. Shadow object time is ~55 % of draw CPU on High.
2. 45 of 91 instanced crowd/job batches were empty (`instanceCount` 0) yet still went through three.js `renderObject` (Low: 62 kinds x near/far).
3. LOD tiles (scene `mesh`, 31 draws / 0.9 M tris at the bazaar on High) and the per-kind crowd (62 kinds incl. interior patrons and givers sharing geometry) are next.

## Phase 1: far cascades see big casters only, empty batches hidden

- `LIGHTING.shadow.bigCastersFromCascade` (2): the 90-350 m cascade only draws building shells and landmark models (layer `BIG_CASTER_LAYER`, the shadow camera's layer mask); at ~17 cm/texel props, trees and people added draws and no visible shadow. Cascades 0-1 are unchanged. **High visual change: people/props/trees no longer cast into the 90-350 m cascade.**
- `InstanceBatch.mesh.visible = count > 0`.

Draw calls per frame, `renderObject` calls at qaysari_bazaar (main + shadow): High 337+347 = 684 -> 292+159 = 451 (-34 %); Medium 264+87 -> about 215+87 (empties only); Low 226 -> 175.
Same-block alternating old build vs new build (`cmp.sh`, 2 rounds, `drawScene` JS ms p50 [round1, round2]; rAF is vsync-quantised, so JS ms is the signal):

| Config (CPU throttle)       | Spot     | before             | after              |
| --------------------------- | -------- | ------------------ | ------------------ |
| High desktop x4             | shar_park | 53.3, 60.1        | 40.5, 47.1 (-21 %) |
| High desktop x4             | bazaar   | 45.9, 65.3         | 49.3, 50.4 (noise) |
| High desktop x1             | both     | 18.5-26.5          | 18.4-25.0 (load noise) |
| Medium phone x4             | shar_park | 24.4, 25.6        | 20.1, 21.0 (-17 %) |
| Medium phone x4             | bazaar   | 23.0, 24.1         | 18.4, 19.4 (-20 %), rAF p50 33.3 -> 16.7 ms |
| Low phone x4                | both     | 7.1-8.9            | 5.8-9.1 (noise)    |

`info.render.drawCalls` (actual GL draws) on High: 508/592 -> 418/465. Shader links after the HUD unchanged (High 2, Low 0, `late.mjs`). The machine ran at load 10-25 the whole time.

e2e (real-GPU Chrome, 136 tests): 109 passed, 25 skipped, 2 failed, both on the known list (`features.spec:407` taxi shift on mobile, `onfoot.spec:177` fists/crouch/jump).

## Phase 2: stop drawing people nobody can see (round 2, step 1)

Finding: of the ~46 crowd batches that draw at the bazaar, most were not duplicates but wasted. (a) Interior rooms sit
`depthBelowGround` under the street and every room within 360 m of the player was built, so their geometry and seated
patrons (one `LodBatch` per outfit per room) drew, and cast shadows, from above the ground. (b) Street-event people are
parked at `HIDDEN_Y` with count 1, so they drew every frame. (c) Mission givers (1 instance each, `frustumCulled` off)
drew from anywhere in the city, and givers anchored inside rooms drew underground.

- `Interiors.update`: a room's holder and patron batches are visible only while the player is inside that room (`contains`, shared with `inside`). Test in `interiors.test.ts`. Entering a room shows no extra hitch (frame gaps after the teleport, old vs new, same 4 early frames of 45-120 ms both builds).
- `StreetEvents`: batch object hidden until an event shows the person.
- `Givers`: hidden beyond `CROWD_LOD.singleDrawDistance` (260 m, zod) and, for room-anchored givers, unless the player is within 6 m vertically; the companion is always shown. `Givers.update` takes the player's y now.
- **Visual trade: none inside the 260 m radius** (a person at 260 m is about one pixel). Rooms are unseen from outside.

Draw calls at qaysari_bazaar (`ro.mjs`, same block, old vs new): High main 301 -> 281, shadow 163 -> 129 (-10 % total); `info.render.drawCalls`-style `calls` from `spots.mjs`: High 455 -> 424, Medium 292/281 -> 260/262.
`drawScene` JS ms p50, Medium phone x4, same block: 19.9 -> 11.7 and 15.7 -> 12.7. High desktop x4 timing was swamped by machine load (old 33-50, new 41-50), counts are the evidence there.

Not done and why: the shared-geometry `LodBatch` pool. After the gating above the remaining separate crowd batches at the bazaar are 5 realistic ped models (own geometry and material, nothing to share) and 4 givers (distinct outfits), so a pool would save only a handful of draws for an invasive change (peds use `createPedestrianFarGeometry`, everything else `...LowGeometry`, with different LOD rules). Revisit only if more systems add outfit batches.
LOD tile draws (`scene/mesh`, 31 draws / 0.9 M tris at the bazaar on High) live in `engine/streaming/LodManager` and the baked tiles, the perf agent's lane: merging tiles changes streaming granularity. Left for the lead.
Props merge into the per-chunk buildings mesh: not attempted (needs dequantising the glTF-quantised building attributes and every by-name consumer to be re-pointed; about 10 main + 12 shadow draws on High).
Junctions: already two merged meshes per chunk (surface + marks, different materials), 9 chunks on High; merging across chunks fights chunk unload.

## Ranked plan (next)

1. Shared-geometry crowd: 46 non-empty near/far batches at the bazaar on Low (peds, givers, street events, interior patrons each own a `LodBatch` with the same meshes); one draw per kind per LOD would save ~30-40 draws on every tier.
2. LOD tile draws (31 on High, 0.9 M triangles at the bazaar): fewer, larger tiles or BatchedMesh; masked-index trimming makes this delicate.
3. Props into the buildings mesh per chunk (consumers look meshes up by name, see perf.md).
4. Junction surface + marks (20 draws High).
5. Cascade 1 (22-90 m) could also drop small casters beyond ~60 m; High visual trade, needs owner call.
6. Real-device GPU timing (not measurable headless).

## Round 3 (fps agent)

Probes (scratchpad `fps/`): `gpu.mjs` (GPU ms via `EXT_disjoint_timer_query_webgl2`, works on this Mac's Chrome, toggling LOD tiles), `coarse.mjs` (swap `tier.lodCoarseFrom` at run time, tris + GPU), `ao.mjs` (AO variants, GPU ms), `hitch.mjs` (60 s drive/walk: frame gaps, long tasks, heap sawtooth, CDP CPU + heap sampling, self time inside long tasks).

### 1. LOD tiles
Per tier at the bazaar (`ro.mjs`, scene `mesh` rows): High 31 draws / 898 k tris (no coarse variant, `lodCoarseFrom` Infinity), Medium 8 draws / 42 k, Low 4 draws / 23 k (coarse from 400 m / 0). Medium and Low are already cheap: the tile GPU cost with tiles on vs off is 0.5-0.7 ms there.
High: tiles cost 1.6-3.6 ms GPU of 13-17 (timer query, tiles on vs off, interleaved; machine shared so +-1 ms).
Change: High `lodCoarseFrom` Infinity -> 1500 (the fog's start). Whole-frame triangles at the bazaar 3.54 M -> 2.87-2.95 M (-17..-19 %), at shar_park 3.31 M -> 2.64 M; draws unchanged (same tile count). GPU median on this M4 is within noise (13.3 vs 13.2-13.8), the saving is for weaker GPUs. Also fewer bytes: coarse tiles are 4.7 MB for the whole city vs 27 MB.
**Owner decision (visual):** past 1.5 km on High, small buildings are replaced by the coarse bake (big boxes, flat roofs, arterials), behind fog. Revert = set it back to `Number.POSITIVE_INFINITY` in `QualityTiers.ts`.
Merging live tiles / culling: not attempted, 31 draws is ~10 % of the main pass and the mask-trimmed indices make merging fragile; `LodManager.ts` untouched.

### 2. Traffic and parked cars
Traffic is already instanced per model (`life/...[inst]`). The visible cost is the player's own car: 27 main draws + 4 shadow draws at the bazaar, 0 to 700 tris each. Each part already is one merge per material (`createVehicleMesh`); the only same-material pairs are interior dash + trim + wheel (plastic): merging saves 1-2 draws and breaks the steering wheel. Left as is.

### 3. Hitches (medium phone profile, 60 s drive, no throttle)
Long tasks (>50 ms): 24-32 per minute, max 100-330 ms; 17-19 frames over 50 ms; heap 250 -> 390 MB with ~105 minor-GC drops; allocation sampling shows nothing big (7 MB live sampled: no steady per-frame allocation leak).
Self time inside long tasks pointed at chunk-attach work on the main thread:
- `LandmarkOverrides.isCleared` (grass sampler asking per tuft): ~170 k `insideFootprint` calls per 30 s, each walking a landmark outline (up to 41 points) because the landmark bounds include the LOD margin. Now each clearing outline has its own cached bounds: 25 k calls (-85 %).
- `streetInFront` box reject: the perf agent landed the same fix concurrently (kept theirs); my unit test against a naive version stays.
- `insideFootprint` itself rejects edges by box before the projection (same result, covered by the existing random-point test).
Not fixed, noted for others: `GroundField` fills 128x128 ground rays (2048/frame) every 48 m of travel on Medium+High (`staticGroundHeight` is ~300 ms of long-task time per 50 s drive), `createStreetDressingGeometry.vertex` per chunk, three's `getMaterialCacheKey` + `_getNodeChildren` (~5 % of a driving frame, library). First gesture builds the AudioContext (`ensureContext`, 75-200 ms task in headless; real play clicks "Play" first so it lands on a click).
Shader compiles after HUD: unchanged from phase 1 (`late.mjs`: High 2, Low 0), not re-run.

### 4. GPU
AO on High (16 samples, half resolution): 1.5 ms of 11-14 ms (timer query, alternating, 2 rounds: on 12.8/14.5, off 11.2/12.3). Cutting to 8 samples saved ~0.3 ms, resolution 0.35 nothing measurable: not worth changing the owner-picked look. Shadow map sizes and post were not separated (shadow cost is mostly caster draws, round 1/2).
