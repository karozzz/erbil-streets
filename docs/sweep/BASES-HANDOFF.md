# Building bases on slopes — handoff (2026-11-14, branch `fix/building-bases` off `release/erbil-1`, not merged)

Owner: "the base of the buildings… shouldn't be see-through… where there are hills it should be the same level with
the ground". Worktree `~/dev/erbil-streets-lanes/bases` (data/ is an APFS clone of the main checkout's data/, node_modules
a symlink; Vite on 5235).

## Causes found

1. **Every storey was counted from the lowest ground under the outline** (`_FACADE.x` = min − 0.4 m, 07-buildings.ts),
   while the roof sat on the highest ground. On a slope the uphill side buried the shop row, doors and the first
   windows: their tops poke out of the ground as dark slits / half shutters / balcony rails at the kerb (the
   "see-through" base; shots bases-before-3/-4). Release bake: **10,818 buildings** with the ground > 1 m over their
   storey line, 407 > 2 m, 50 > 4 m (`npx tsx tools/city/probe-bases.ts <root> --steep`).
2. **Base sampled at the outline corners on the smooth DEM**, not on the 3.90625 m terrain triangles the game draws:
   a dip mid-wall leaves a gap. Release bake: 12 buildings > 5 cm (worst 0.59 m), all under the Citadel areas (hidden);
   LOD boxes (minimum-area rectangle, wider than the footprint): 29 > 5 cm, 4 > 1 m, worst 4.26 m at the tell.
3. Landmarks: `npm run landmark:audit -- --all` FLOAT clusters are tree crowns (site colour P57793b, cypresses
   P3f5f38), open sheds/cabins/stairs (by design) and 0.10–0.14 m paving lips; the real floating pieces are local
   model geometry (list below). No game-side skirt: a generic one would close the sheds, cabins and crowns.

## Fix (pipeline + shader, re-bake)

- `tools/city/lib/geom.ts` `latticeHeight` / `ringGroundRange`: exact min/max of the drawn terrain along every ring
  edge (vertices + every lattice line / diagonal crossing); test `tests/unit/buildingGround.test.ts`.
- 07-buildings: walls from lattice min − 0.4, floor line (`_FACADE.x`) = lattice max − 0.4, roof = max + height; LOD box
  base also covers its own rectangle; each vertex's ground drop under the floor line goes into its colour alpha
  (`FACADE_DROP_RANGE` 25.5 m, 8 bit = 0.1 m; `MeshBuilder.alphas`, 11-chunk-bake writes it).
- FacadeMaterial: storeys counted from the floor line, plus whole storeys below it where the wall's own ground falls
  away (shop row on the street-level storey, in steps), stone plinth under the lowest one.
- Re-bake: `npm run city` 201 s baseline (byte-identical to the committed bake except manifest time: deterministic),
  ~240 s with the fix; ~6,000 files change (3,078 chunk GLBs, 245 LOD tiles, ~2,666 prop files: roof tanks follow
  the roof), ~79 MB of the 89.8 MB bake.
- First bake of the fix (solid plinth, no lower storeys): probe 0 gaps, 0 buried floor lines; but a 210 m building
  with 7.3 m rise got a 7 m blank plinth (bases-after-4) → lower storeys from the per-vertex drop added.

## Done / left (stopped at the turn budget)

Commits: a398e6a pipeline + shader + test · 975dc2f re-bake (92.3 MB gzipped total, was 89.9; chunks 70.8 → 72.3 MB,
budgets OK; ~6,000 files) · 63ba2b1 probe `npx tsx tools/city/probe-bases.ts [root] [--lod] [--steep]`.
Probe before (release) → after: full chunks gap > 5 cm 12 buildings (worst 0.59 m) → 0; LOD 29 (worst 4.26 m) → 0;
ground > 1 m over the storey line 10,818 (> 2 m 407, > 4 m 50) → 0 (LOD tiles: 10, their rectangles overhang).
Checks: typecheck 0, lint 0, `npm test` 144 files / 1801 passed, bake validate "budgets + attribution OK".
Shots: ingame/bases-before-N / bases-after-N, N = 1–16 (8 buildings × uphill + downhill side; looked at 3, 4: shops at
the ground on both sides now). Earlier exploration shots bases-look-N.
**Left:** look at all 16 after-shots; `npm run build`; frame + chunk-load time (`node <scratch>/bases/perf.mjs` here,
then `git switch --detach release/erbil-1`, restart Vite on 5235, run again, switch back); `npm run e2e`;
one STATE.md line; LOD tile floor line could use its own rectangle's max (10 boxes show ground > 1 m over it, far only).
`<scratch>` = /private/tmp/claude-501/-Users-karoz/067dac4f-9693-42ca-a8e7-95cc55c89b58/scratchpad (spots in
bases/spots-bases.txt, shots.mjs on port 5235; release bake for before-probes in bases/rel/public/city).

## Model problems for Blender (landmark FLOAT, structural, > 0.3 m)

- erbil_citadel east crown Mud/BrickOld wall pieces bottom Z 13.6: Blender (179.7, -43.6) 2.79 m, (199.9, 48.5) 2.71,
  (185.8, -30.1) 2.50, (161.1, -73.7) 2.52; north BrickOld (14.6, 203.0) 2.50; BrickW (-25.2, 186.5) 2.05.
- erbil_citadel BrickNew pier (-8.4, -161.4) Z 11.8: 1.9–2.7 m; Paving (-119.9, 138.7) Z 3.73: 1.9–2.2 m;
  Paving (88.8, -167.0) 1.2 m; RampRoad (20.8, -164.7) 0.96 m.
- erbil_citadel_inside south crown Mud strip (38.7…47.4, 200.4) Z 12.45: 1.0–1.6 m along ~28 m.
- st_joseph spiral stair (-12.6, -15.3): lowest tread 2.5 m up; franso_hariri_stadium west passage paving
  (-59.8, 20.5) 1.67 m; divan_erbil Paving (70.6, 2.1) 0.91 m.
