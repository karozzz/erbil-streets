# World loop log (agent `world`, branch `world/loop`, ports 5303/4179)

Ranked by (severity x how many players see it). Probes live in the agent scratchpad `w/` (`scan.mjs` lane points,
`scan2.mjs` ground grid beside every lane, `scan4.mjs` instance bases, `q.mjs`/`q2.mjs` point queries); they walk
every nav lane point or a 14 m grid within 40 m of one, load the chunks around it, and test every visible mesh triangle
under each point.

## Scans done (2026-11-18)

| scan | result |
|---|---|
| Lane points (4,385): nav y vs drawn surface | No lane point without a drawn road/terrain within 0.35 m. Road mesh sits 0.07-0.2 m over the lane (junction overlays and road lift, by design). |
| Lane points: nav y vs physics ground | 306 points differ > 0.3 m; all are class-1 centrelines where the median fence collider stands (1.2 m): cars drive 3.2 m (width/4) off the centreline, so not a fault. |
| Ground grid (5,372 points): physics ground vs drawn | 46 points where the baked road sheet stood 0.3-0.86 m over the terrain collider (**fixed, phase 1**). Others: Citadel collider 0.5-0.6 m over the drawn model (Blender list), transient fence/car hits. |

## Findings

1. **Road sheets over the terrain collider on steep side slopes** (FIXED, phase 1). The bake drapes a road on the
   lattice's highest ground; the terrain heightfield (physics ground for walkers and cars) lay up to 0.86 m under it, so
   feet and wheels sank into the asphalt. Repro (world x, z): (42, -392) 0.86 m, (98, -392) 0.86, (-196, -224) 0.80,
   (266, -238) 0.78, (56, -392) 0.84; 46 grid points in 23 clusters, all south and west of the Citadel and along the
   east ring. Fix: `BuildingColliders` builds a `roads` part, only the road triangles whose corners/midpoints/centre stand
   0.25-1.8 m over the terrain (`ROAD_COLLIDER`, `colliderMesh.ts`). Before/after, same 46 points: 46 -> 0 over 0.3 m.

2. **Citadel collider 0.5 m over the drawn floor** (open, Blender). 30 of 70 sample points on the Citadel top (e.g. world
   (0, 0): collider 25.72, drawn 25.21; (84, -14) 0.6; (140, -28), (-126, -56), (224, -126), (-98, -266) all 0.49-0.51;
   (56, -364) 1.4). Cause in `build_erbil_citadel.py` `build_collider`: the ruin footing is built to `TOP + 0.6` while the
   drawn floor is lower. Walkers stand half a metre over the cobbles. No game-side fix (a global offset would sink
   the 38 points that match). Blender: lower the footing to the drawn floor or draw it up to the footing.
3. **Cars' lane paths into building colliders** (open, mostly baked). Rays along every lane at the car's +-width/4 offsets,
   0.5 and 1.2 m high: 641 static building/landmark hits, 88 % on cls 4/6/7 alleys; main roads (cls 1-3) only on edges
   106 (127.9, 238.7), 619 (-190.1, -453.9), 982-987 (east, x 327..475, z -80..-19), 599 (-234.9, -372.4), 1045
   (395.7, 111.8): a building wall inside the right lane. Baked footprints touching the road; needs a bake/OSM look.
4. **Not faults** (checked, ignore): median fence colliders on class-1 lane centrelines; traffic plates 0.3-0.7 m over the
   ground (on cars); rooftop props over the ground (on roofs); instanced light props (bins, chairs, carts, pots)
   0-0.37 m over the surface (151 of 590 instances > 0.3: pottedTree 1, bin 2).

## Phases

| phase | what | evidence | deploy |
|---|---|---|---|
| 1 | Road sheet colliders on steep slopes (`ROAD_COLLIDER`, `BuildingColliders` `roads` part, `colliderMesh` `liftedOver`) | 46 grid points with road 0.3-0.86 m over physics ground -> 0 (same points re-scanned); `groundHeight` (42,-392) -12.45 -> -11.58, (-196,-224) -15.27 -> -14.47; unit test; typecheck, lint, 2172 unit tests, build; e2e 108 passed, 3 failed (fists/crouch x2 known; taxi shift failed under load, passes alone) | https://erbil-streets.vercel.app (deployment erbil-streets-ng7tkajwc) |

## Blender list for the lead

- `erbil_citadel`: collider ruin footings 0.5 m over the drawn floor (finding 2), Blender XY of the sample points
  above are world; Blender = world with x kept, y = -z (check with the walk reports).

## Round 2 (2026-11-18): landmark collider vs drawn floor

New tools: `tools/landmarks/floorcheck.ts` (`FLOOR="<id>…" [FLOOR_STEP=3 FLOOR_MAXUP=9 FLOOR_LIST=40] npx vitest run
tests/unit/floorcheck.run.test.ts --silent=false --disableConsoleIntercept`: topmost collider vs topmost drawn surface on a
grid, packed model, world + Blender XY) and `tools/landmarks/floor_by_material.py` (same in headless Blender on the
`.blend`, grouped by the drawn material of the first face: this is the one that tells floors from roofs).

**Finding 2 of round 1 (Citadel collider 0.5 m over the drawn floor) is a false alarm: those are roofs.**
- Reproduced: world (0,0) collider 25.72 / drawn 25.21, (84,-14) 31.70 / 31.10, (140,-28) 18.57 / 18.06. All three are
  Blender (-41,-161), (39,-152), (99,-134): the drawn face is a `Roof` quad (the rim houses and gate blocks), the collider
  is their box top, 0.5-0.6 m higher (drawn roof sits under the parapet line). The earlier probe took the first drawn hit
  within -1.5..+4 m of the physics ground, which on a 12-19 m tall block is its roof. Not the ruin footing (`TOP + 0.6`).
- Citadel shell, 2 m grid: 1,485 `Roof` points at +0.5/+0.6; 34 others, all ruin wall tops (`BrickOld`, `Mud`, `BrickW`
  0.2-1.5 m: stepped broken wall vs a straight collider top); **0 points on any floor material** (Paving, RampRoad,
  gate passage, Sett). Inside model: 0 floor points (only `Rubble` +0.1 and the same ruin wall tops).
- The walk test agrees: `erbil_citadel` SINK 0 / FLOAT 1 / THROUGH 13 / WALL 8 / PIT 0 and `erbil_citadel_inside` 1 / 0 / 12 / 3 /
  0 (Nov 17 reports; 25,812 walks): nobody stands on a roof. No Blender change made, no model re-exported.
- One packed-only difference: world (56..62, -364) collider 19.30 vs drawn 17.90-18.29 (1.0-1.4 m, 6 m over terrain). Not in the
  `.blend` (Blender (18,202) is flat 13.6 on both), so it comes from the pack step's ground-following of the `_site` meshes
  (site walls / kerbs), not from a builder. Not chased.

**All 27 `.blend` models, same check, non-roof mismatches (grid ~3 m, max 30k points):** no floor-material offset anywhere
except by design:
- `shar_park` `Water` +0.22 (186 pts): the basin collider is a lid level with the coping, behind a solid railing (builder
  comment: it stops one walking into the water). Kept.
- `divan_erbil` `StoneLight` +0.45 / `Water` +0.1, hotel `Water` +0.1: kerbs 0.45 over the rim by design (round 1 of the Blender
  job).
- Franso Hariri stadium `Concrete` +0.5..0.8 (286): the seat rake, where the collider is a smooth sawtooth over seat
  fronts/backs and the first drawn face is a riser; steepest part of the stands. By design for the capsule.
- Everything else is under/over a roof, glass roof, vault, awning or tarp (airport `Vault`, family mall `GlassRoof`, Qaysari
  `RoofFlat`/`VaultOut`/`Tarp`, Majidi `RoofWhite`/`GlassSky`, Naz `RoofRed`, Ster, MRF, Gulan, Royal Mall). Nobody reaches
  those. Qaysari, Jalil Khayat, minaret, Sami Park: 0 floor mismatches.

So items 1 and 2 need no Blender change; the Blender fix list for the lead is empty from this check.

**Item 4 (building walls in car lanes: edges 106, 619, 982-987, 599, 1045; 641 hits, 88% alleys): bake proposal, no runtime fix.**
No safe single runtime route exists: `TrafficSystem` follows the nav lane polylines kinematically (the lane point is the
centre line plus the right-hand offset), and the building colliders are streamed per chunk, so when a car picks an edge the
collider that would block it may not be loaded. A skip-lane test would give different answers by streaming state and
could strand cars. Proposal for the bake (`tools/city`, nav build): after the lane polylines exist, ray-test each lane
at the car half width (+-0.9 m) against the baked building footprints (the same rays as `scan6.mjs`), and for a hit either
(a) shift that edge's lane offset toward the centre line up to the free width, or (b) mark the edge `noTraffic` (alleys) so
spawning and routing skip it. Needs the owner's go (touches `public/city`).

Not done this round: props/trees base re-scan (`scan5.mjs`), landmark footprint edges against the baked streets, walk paths.
Street-check numbers from the Blender job (Shar Park 25 of ~13.7k rays, Shanadar 15, bazaar 2) are the standing list.

## Round 3 (2026-11-18): Citadel offset, walk-report hits, props, footprint edges, walk paths

No runtime or model change this round (nothing to gate); probes in the agent scratchpad `w/`.

1. **Citadel (56..62, -364) collider 19.30 vs drawn 17.9: not a pack bug.** The pack step does no ground following (`pack.ts`
   copies the `.blend` meshes). The round 2 "flat 13.6" read the wrong Blender XY: the point is Blender (17, 203) (heading 180
   flips x and y), and the `.blend` itself has Export 17.9 (`BrickW`, a ruin wall top 4.3 m over the 13.6 floor) and Collider
   19.31. It is a ruin wall top, same family as the other 34 non-roof points; floor is 13.6 on both. `floor_by_material.py`
   already covers every `_site` mesh (`Collider_site` is in the Collider collection), so no other landmark has a site offset.
2. **Walk report THROUGH / WALL**: sampled every cluster of shar_park, both Citadels, stadium, empire_world, divan, hotel,
   qaysari against nearest collider/drawn distance in the `.blend` (`cls2.py`). Citadel THROUGH (13+12) are 1-5-hit grazes at
   gate-arch and corner geometry (e.g. Blender (29.6,-156.6): collider diagonal vs a BrickNew lintel face 0.04 m apart), not
   openings. Shar Park WALL (73, the spawn park): all sit on `Collider_auto` prisms (bench/table/pole) or `Collider_site`
   kerbs 0.1-0.3 m outside a thin drawn kerb/paving; solid things, drawn thin. Stadium WALL (160): one 51 m chord quad for the
   main stand, 0.2-0.8 m in front of the drawn curved wall (horizontal rays at 0.6/2.5 m, Blender y -34..8). Not real holes;
   worst real invisible-wall width 0.8 m (stadium chord). Empire World / hotel WALL are tower collider prisms with the drawn
   facade 0.3-0.8 m behind. No fix made.
3. **Props and trees base (data check, no browser)**: decoded all 549,814 baked prop records and compared `y` with the baked
   terrain tile: trees (types 5-7) -0.19..+0.10 m, 0 off by >0.3; lamps (4) +0.08..+0.34 (the sidewalk lift); tanks (0-3) are
   on roofs by design. Nothing to fix.
4. **Footprint edges vs baked streets** (in-game scene, 7 samples at -6..+6 m across each footprint edge, all upward hits):
   0 holes (no sample whose top hit is far terrain) on Shar Park, Shanadar, bazaar, Gulan, Majidi, minaret, Jalil Khayat,
   Divan, Family Mall, Citadel; pokes only Shar Park 3 road + 16 sidewalk samples (0.02-0.25 m, kerbs) and Family Mall 6 road
   (0.03 m). Shar Park SE edge (x 178-195, z 160-200) has 79 samples where the baked road and the landmark paving are within
   2 cm; a frozen frame from 20 m shows no flicker, so left alone (a landmark material polygonOffset would be the fix if it
   ever shows).
5. **Walk paths vs building/landmark colliders** (723 walks within 540 m of the origin, rays along each segment at 0.5/1.2 m):
   205 walks touch a building collider (mostly sidewalk polylines hugging a facade, hit within 0.1-0.2 m of a point), 14 walks have a
   point inside or touching one: ids 471 (-335,-94), 211 (-227,106), 243 (-187,245), 59 (48,58), 253 (-23,50), 22 (24,246),
   61 (116,129), 4986 (96,441), 99 (225,-44), 4691 (338,-126), 4709 (412,-190) in baked buildings, and **78 / 84 at Shar Park
   (164,96) / (166,100) and 685 at the Citadel (-78,-298) in a landmark collider**. Crowd walkers follow these polylines, so
   they walk into the wall there. Needs a nav bake / `pedestrianNav` change (`public/city`): owner go.

## Round 4 (2026-11-18): crowd walks cut at run time, no bake

Shipped (c20b3d3b, live erbil-streets.vercel.app): `City.onChunkReady` now runs `trimWalks` after `clearWalks`/`pedestrianNav`.
- Blocked = inside a baked building's roof footprint (`roofIndex`, upward `buildings` triangles, same set StreetDressing rasterises; own chunk plus loaded neighbours; neighbours loaded earlier are re-cut when a chunk arrives) or under a landmark collider face between knee and head above the walker (`LandmarkOverrides.solidsIn`, bench/wall tops, low ceilings; walkers re-cut via `NavWorld.replaceWalks` when a hand-made collider replaces the procedural one).
- Walks are clipped (2 m samples), not dropped: only the blocked stretch goes; pieces < 2 m go. Lane edges untouched. `public/city` untouched.
- Scan (`scan7.mjs`, rays 0.5/1.2 m along segments, toi <= 0.05): 540 m area building+landmark walks 14 inside (11 bld + 3 lm) -> 0; whole city R=900 (3195 walks): 0 at <= 0.05, 1 graze at 0.2 m (-366,-88). Remaining hits are 'other' colliders (dressing props, 499 walks) and one road sheet at (-219.8,-179) (not this lane).
- Cost: walk length cut 17% in the origin 18 chunks (all verified under real roofs 5-15 m up; baked sidewalks do run through footprints). Per chunk load: 0.4 ms before, ~3 ms mean after (max 12-16 ms, dense old-core chunk) incl. roof index ~0.6 ms. For the perf agent.
- Tried and rejected: pad outside the footprint (26% cut), inset inside (more wall hits, not fewer), whole-point cutting (17-26% length lost, no better).
- Unit: tests/unit/trimWalks.test.ts. Gate: typecheck, lint, unit (2 timing flakes under load, pass alone), build, real-GPU e2e 115 pass / 1 fail (known flaky onfoot fists/crouch/jump).
- Item 2 (lanes in walls): not done; same reasoning as round 2, no provably safe run-time route (colliders stream separately from lane use). Bake proposal stands.
- Item 3 (stadium chord): not done.

## Round 5 (2026-11-18): walkers round street props, stadium chord

1. **Walkers through street props (shipped 66a8eeeb, live).** Root cause: props are placed runtime (baked lamps/trunks at chunk
   load, dressing fences/railings/bollards/light props ~0.4 s later) but walks were baked without them. Fix in `City`:
   `withProps` after `cutCrowd` (walk base keeps `crowd` = roof/landmark cut, `cut` = final).
   - `engine/nav/dodgeProps.ts`: posts (collider half-side <= 0.8 m: lamps, trunks, bollards, light props) are walked round (vertex
     pushed out, 2-point detour on the side the walk leans to; clearance 0.35 m). Bars (fences, railings, compound walls) are cut
     out with `trimWalks` at 0.4 m steps (they are 0.1 m thick; 2 m steps stepped over most crossings).
   - `StreetDressing.onPlannedColliders` -> `City.setPlannedProps` hands over the planned colliders once built; the chunk and the
     loaded neighbours they reach (a fence on a border) are re-cut from `crowd`. Baked poles are applied at chunk ready.
   - Measured (`scan10.mjs`, 9 cells of 180 m around the origin, rays 0.5/1.2 m along every walk segment, static colliders only):
     63 hits on 20 walks -> 0 (cells (+-180,+-180) and (60,240)). Hits left in that scan were moving traffic cars (rigid bodies).
   - Cost: `withProps` mean 0.44 ms, max 1.2 ms per chunk (88 prop boxes/chunk), called at chunk ready, on plan arrival and for
     neighbours a prop reaches (<= ~4 calls per chunk). Walk length cut 0.27% (52.4 km -> 52.3 km, 23 chunks). trimWalks unchanged.
   - Unit: `tests/unit/dodgeProps.test.ts`. Gate: typecheck, lint, unit 2215 pass, build, real-GPU e2e desktop 70 pass + known fists
     fail, mobile-landscape 62 pass + known fists fail. Live: Game chunk has `onPlannedColliders`/`setPlannedProps`, boot has no page errors.
2. **Road sheet at (-219.8,-179): not a standing sheet.** Rays at y = -14.2 sit exactly on the road top (-14.2): the old sidewalk
   walk point was 0.5 m under the road surface (walk y -14.7), so the ray started inside the sheet. A single sample of 3195 walks,
   gone from the walk set now (cut/bent by rounds 4-5). No fix.
3. **Stadium main-stand collider chord (shipped, `franso_hariri_stadium.glbz` only).** The rear block's collider was one flat
   quad 0.7 m behind the drawn west facade (drawn facade is flat with 0.06 m trim; the cladding steps out 0.25-0.7 m only over
   the middle 3/4). Builder (`build_main_collider`): rear box at BLOCK_Y+0.08 plus 7 step boxes following the cladding. Applied to
   the hand-edited `.blend` headlessly (backup `models/franso_hariri_stadium.prechord.blend`; same edit in the builder), then
   `export_blend.py` + `npm run landmark franso_hariri_stadium` (the `_lod` pack not re-run, it has no collider). Rays along x at
   z 0.6 m: collider-to-drawn gap was 0.0-0.70 m, now 0.00-0.08 m. Visual identical: model 158985 verts / 83970 tris, same
   quantised bounds; collider 33843 -> 33927 tris (+7 boxes), same bounds. Walkcheck (`WALK=franso_hariri_stadium`): WALL 160 -> 126
   (west-facade clusters 27 -> 0), SINK 3 -> 3, FLOAT 33 -> 31, PIT 0; THROUGH 7 -> 9: both extra samples in the existing
   cluster at Blender (20..27,-107, z 9), the south stand ~190 m from the edit (one more cell reached: 3486 -> 3487), not examined.
