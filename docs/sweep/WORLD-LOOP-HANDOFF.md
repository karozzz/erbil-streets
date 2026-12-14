# World loop handoff (agent `world`, 2026-11-18, branch `world/loop`)

Shipped: phase 1 (road sheet colliders), live. Details, repro coordinates and rejected suspects: `WORLD-LOOP.md`.

## Next, in order
1. Rerun the 14 m ground grid (`scan2.mjs`, whole city, ~35 min) after any bake change; the road-lift count must stay 0.
2. Building walls inside the right lane on main roads (finding 3): look at edges 106, 619, 982-987, 599, 1045.
3. Spawn at Shar Park and the Citadel ring: sample walkers' real foot height against the drawn floor in play (the Citadel
   collider is 0.5 m high on 30 of 70 samples, Blender fix).
4. Props and trees baked into merged meshes: the component-bottom scan (`scan5.mjs`) is too noisy on roofs; needs the
   roof surfaces as ground (`buildings` mesh) and tree crowns separated from trunks before its numbers mean anything.
5. Landmark footprint edges and walk paths (not scanned this round).

## State
Committed and pushed to main and `world/loop`; deploy lock released; no dev/preview/browser processes left running.
Probes (not in the repo): agent scratchpad `w/` (`scan.mjs`, `scan2.mjs` with `GRID=14`, `scan4.mjs`, `scan5.mjs`,
`scan6.mjs` lane rays, `q*.mjs` point queries). They import playwright from `release/node_modules`.

## Round 2 update (2026-11-18)
- Citadel "0.5 m collider over floor" is roofs, not floors (see `WORLD-LOOP.md` round 2): no Blender fix needed; use
  `floor_by_material.py` / `floorcheck.ts` before believing a first-hit-vs-collider number.
- Item 4: bake proposal written (needs owner go: `public/city`). Items 3 (props base, footprint edges, walk paths) still open.

## Round 3 update (2026-11-18)
- Items 1-5 of the round 3 list all done as measurements, no code shipped (see `WORLD-LOOP.md` Round 3). The Citadel
  (56..62,-364) offset is a ruin wall top (BrickW), not the pack step. Props/trees: 0 off-ground. Edges: no holes.
- Open for the owner/bake: walk polylines inside colliders (ids 78, 84 at Shar Park (164,96)/(166,100), 685 Citadel (-78,-298),
  and 11 in baked buildings). Probe: scratchpad `w/scan7.mjs`; scan only covered +-540 m of the origin (R=360, step 180).

## Round 5 update (2026-11-18)
- Shipped: walks bent round posts / cut out of fences at chunk load (66a8eeeb, live); stadium rear collider (see `WORLD-LOOP.md` Round 5).
- Still open: stadium THROUGH cluster at Blender (20..27,-107, z 9) (n 2 -> 4, south stand); the sidewalk-walk-under-road case at
  (-219.8,-179) is gone. Whole-city re-scan of the prop fix not done (9 cells + 1 only); `scan10.mjs` (scratchpad `w/`) takes
  `OX/OZ` env offsets. Parked/moving traffic cars are rigid bodies: scans must skip colliders with a parent body.
- Prop dodge ignores props of chunks farther than a neighbour; cars/crowd walkers do not dodge each other (other lanes).
- Nav-bake proposal for building walls in car lanes: still waiting on the owner.
