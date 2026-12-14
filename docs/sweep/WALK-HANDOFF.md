# Landmark walk test + on-foot feel — handoff (2026-11-15/16, worktree `~/dev/erbil-streets-lanes/release`, branch `overnight/improve`, uncommitted, not deployed)

Owner: "no spaces, nobody falling into the ground or going through stuff; the Citadel must be perfect" — then "the
character moves weirdly; fix movement and sound effects".

## Walk test

`tools/landmarks/walkcheck.ts` (run: `WALK="<id>…" | --all npx vitest run tests/unit/walkcheck.run.test.ts`,
`WALK_LOW=1` for the `_low` models): the game's `CharacterBody` on the baked terrain + every landmark collider in the
area, flood-filled from open-sky street points around the model; each frame is compared with the drawn models.
SINK = legs inside a drawn floor, FLOAT = standing 10+ frames with nothing drawn under the capsule, THROUGH = body
crosses a drawn wall, WALL = a collider blocks with nothing drawn ahead, PIT = fell > 1.5 m under a drawn floor.

| all 27 models | first run | now |
|---|---|---|
| SINK | 50,032 | 269 |
| FLOAT | 7,073 | 48 |
| THROUGH | 5,534 | 1,480 |
| WALL | 1,187 | 527 |
| PIT | 390 | 0 |

## Causes fixed (builders in `~/Documents/ErbilLandmarks/blender`, copies in `tools/landmarks/erbil`)

- **Citadel**: ruined rim houses' footing (drawn to TOP + 0.6) had no collider floor — walkers walked a metre under it;
  battered plinths, SW buttresses, gate passage paving, cannon pads + cannons, statue pedestal, named-place steps,
  benches / planters / lamp posts / plaza frames / rubble heaps (`SOLIDS` → `Collider_solids`), raised north-ramp
  skirts (walkers got under the ramp deck), flagpole base collider at the dome height. `export_lite.py` now drops a
  prop's collider with its drawn part and keeps free wall-end caps (Medium/Low saw into walls and hit their colliders).
  `tools/perf/frameBudget.ts` no longer counts landmark collider meshes as drawn: Citadel top on Low is 275k
  (ceiling in `tests/unit/frameBudget.test.ts` now 276k, was 290k with colliders counted).
- **Stadium**: in-bowl walkway had no floor (1 m drop under it, the 382 PIT falls); stand collider now follows the
  seat tops with closed ends at the aisles; raking-frame columns.
- **Divan**: pool lid let players walk on water -> kerbs (Sami convention), island edge, bridge parapets, canal ends.
- **Shanadar**: bridge / deck railings, island edge, moat kerb (open only over the bridge) and moat ends, battered hill
  collider (was a plain cylinder 0.65 m inside the drawn foot).
- **Citadel now**: SINK 0 / 1 (shell / inside) on High and on Low; rubble-heap colliders follow the drawn heap
  profile, house doorsteps are solid.
- **Jalil Khayat**: riwaq arcade piers and back walls (THROUGH 282 -> 138).
- **Qaysari**: stall goods (sacks, cloth rolls, sweets tables). **Parliament**: porch steps, tapered piers.
  **Tulip**: canopy columns. **St Joseph**: north portico floor as a stepped plinth (+18 drawn tris).
- **Shared `eplan.py`**: walls / hedges collide at their drawn thickness (was a plane down the middle), basin kerbs
  0.45 m over the rim, bench / sign / statue colliders turn with the object.
- **`esolid.py`** (new, from `elib.finish`): small drawn props of listed materials get colliders (upward faces
  0.12–1.3 m up as prisms to the ground; thin poles as hulls).

Every rebuild kept the drawn triangle counts identical (only colliders changed) except St Joseph (+18). Backups:
`models/<id>.bak10.blend|json`, `blender/*.bak10.py`.

## Left (small, listed in `~/Documents/ErbilLandmarks/audit/<id>.walk.json`)

THROUGH clusters at Divan (193), Qaysari (164), Majidi (157), Jalil Khayat (138), Family Mall (127), stadium (116); WALL 528 (mostly colliders a little wider than the drawing). Builders that differ from
the repo copy from earlier work were left as they were (diamond, empire, hotel, family, gulan, majidi, mrf, naz,
nishtiman, rotana, sami, shar, ster).

## On foot

- **Lost steps**: Rapier's character controller sometimes stops at its first ground contact and drops the rest of
  the step (≈1 step per metre, seen as a stutter). `CharacterBody.retryGroundStalls` re-runs such a step
  horizontally; on for the player only (police / crews tests are tuned to the old movement — turn it on there and
  re-tune `tests/unit/police.test.ts` / `crews.test.ts`). Test: `tests/unit/characterStall.test.ts`. Browser: 16 -> 1
  stalled frames in 590.
- **Leg snap**: stride and stance timing now follow a slower speed (`rates.stride` 4/s), so a 2-frame stop no longer
  snaps the swinging leg (knee jumped 1.18 rad in one frame). Test in `footAnimator.test.ts`.
- **Tuning**: run arm swing 0.95 -> 0.6, run elbow 1.3 -> 1.5 (hands no longer above the head), sprint cadence
  1.7 -> 2.1 Hz (foot skate 1.18 -> 0.61 m/s).
- **Footsteps**: sound on the animated footfalls (`FeatureWorld.gaitPhase`, `footfall()`), not a separate timer;
  recorded CC0 steps (Kenney Impact Sounds, `public/audio/steps/*.mp3`, 100 KB, credited) with the synthesised step
  as fallback. Tests: `footsteps.test.ts`, `stepSamples.test.ts`.

Probes (scratchpad, not in the repo): `motion/video.mjs` (CDP screencast + contact sheets), `motion/telemetry.mjs` +
`analyze.py` (bone telemetry: foot slide, hand height, stalls).

Checks: typecheck 0, eslint 0 on touched files, `npx vitest run` 186 files / 2152 passed. Nothing committed, pushed or
deployed; `public/models/*.glbz` and `public/audio/steps/` changed (Vercel deploy when the owner says go).
