# Sweep — NPCs (pedestrians, animals, police, crews)

_Owner: NPC sweep session (branch `claude/sweep-npc`). The lead integrates this into `docs/STATE.md`._

## Audit (2026-10-11)

- On-foot player: walkers walked straight through the player — the player was passed as a zero-velocity "threat"
  that the crowd drops below 1.5 m/s, and the personal-space grid only held walkers.
- Everyone walked alone: no families, couples or friends; idle people stood alone facing the path.
- Bodies read as stacked boxes (slab torso, no hands); police and crews shot without a visible gun; the aim pose
  snapped instantly.
- Police ran straight at the player and stopped in the open; police gunfire did not frighten bystanders.

## Done (round 1–2)

- **Crowd vs on-foot player** (`WalkerCrowd`, `CROWD_MOTION.person*`): walkers slow and step round the player, are
  pushed clear on contact, dodge a sprinting player, keep ~4 m from a drawn gun; animals back off.
  `Game.updateLife` passes the on-foot player's real velocity (outside my files; minimal plumbing).
- **Groups**: couples/friends abreast, families (adult + child), trios; followers mirror stops, face each other when
  standing, detach on panic/knock-out; idle loners pair up to chat. Child share kept to `CROWD_MIX` (family children
  come out of the child budget — measured core 5.7 % vs 6 %, city 10.3 % vs 11 %). A child whose adult is shot runs
  off and despawns. Churn test (12 seeds × 1500 steps) checks reference integrity every step.
- **Meshes** (`createPedestrianGeometry`, `pedestrianHead.ts`, `meshKit.loft/tube/grid`): sex-specific builds from
  `BODY_SHAPES` (`content/pedestrians.ts`: shoulder / chest / waist / hip, legs, arms, hands, shoes, neck, jaw; the
  woman has narrower shoulders, a defined waist and wider hips, no bust shaping), sloped man's shoulders, a modelled
  head (jaw taper, flush eyes with irises, brows, nose, lips, ears; no floating boxes), hair styles
  short/sidepart/full/buzz/elder (men) and long/ponytail/bun/braid/bob (women) as shells that reach the temples,
  surface-following moustache and beard; jacket with lapel prisms, collar, tote bags, school backpack; kras bodice
  with an open-front vest, abaya front line; one-piece kras/abaya hems. Triangles per ped (detailed): 2.2–2.5k
  (budget 3,000, hair ≤ 400, face features ≈ 330, hands ≈ 110). The cheap mesh keeps its 624–948 triangles (never
  more than before the redesign: sex-specific torso, hip and arm numbers, a curtain box each side for long hair, flat
  eye and brow bands instead of boxes). Women are about 0.95 of a man's height through the crowd's per-outfit scale ranges; the player keeps
  scale 1 (camera, guns and aim are tied to the fixed joint heights).
- **NPC guns**: police/boss hold a pistol, crews a rifle (baked on the right-arm limb); muzzle origins from
  `aimedMuzzle()`. Aim pose eases in/out (0.2 s) — weight packed into `iParams.z` (no new attribute, ADR-024); the
  support arm yaws in for rifles.
- **Falls & reactions**: back / forward (shot from behind) / crumple-left/right falls with stagger, ease and settle
  (ground-contact unit test over every frame); side flinches lean away from the hit; aiming a gun at an adult for
  0.4 s → hands up 2.2 s → flee; children and animals just flee. `CIVILIAN_BALANCE.aim*`.
- **Police/crews**: flank slots, 10–22 m engage band, strafing, burst-and-reposition rhythm, duck when aimed at,
  shared last-known position + search (no wallhack), hold fire when a bystander (incl. children) is in the line;
  crews spread out, boss stays back, nervy survivors fall back. Police gunfire panics bystanders.
- **Player look**: creator characters never get the crowd beard (`appearance.ts`, outside my files, one line).
- Dev tool: `tools/lineup/lineup.html` (served by `npx vite`) renders every outfit/look with poses and falls.

## Crowd LOD

Pedestrians (and mission givers) draw with the detailed mesh near the viewer and the cheap pre-detail mesh
(`createPedestrianLowGeometry`, the geometry from before cabe1236) farther away, via `LodBatch` (stable outward slots,
near/far `InstanceBatch` pair, hysteresis). Rules per tier live in `CROWD_LOD` (`src/content/pedestrians.ts`): high
near 40 m, medium 25 m, low 0 (all cheap, no crowd shadows); only the near mesh casts shadows; the viewer is the
focus point fed to `CityLife.update`. Givers are always detailed within `giverNear` (12 m) so they read when talked to.
`Givers.ts` (owned by the world session) was edited for this: its batch is a `LodBatch` and `Givers.setTier` is called
from `Game.applyTier`. Animals, police, crews: unchanged.

Measured at `sara_square`, fly mode, 1920x1080, swiftshader; crowd triangles = visible instance meshes (instances x
triangles). "Before" = same build with near distance forced to infinity (the old behaviour).

| tier   | peds | crowd tris before / after | crowd shadow-casting tris before / after | giver tris before / after | renderer.info triangles |
| ------ | ---- | ------------------------- | ---------------------------------------- | ------------------------- | ----------------------- |
| medium | 170  | 297.5k / 121.4k           | 297.5k / 6.9k                            | 10.6k / 6.4k              | 1.55M / 1.07M           |
| high   | 320  | 556.2k / 238.4k           | 556.2k / 36.6k                           | 10.6k / 6.4k              | 2.49M / 1.58M           |

The probe camera is a fly camera high above the square, so most of the crowd is far; on foot more people are inside
the near radius, but the near mesh count is still bounded by the radius. Screenshots: `/tmp/claude-0/shots/lod_medium.png`,
`lod_high.png`.

## Done (round 3–5)

- **Hair from behind**: rounded hair shell for every style (the third-person camera used to see a flat black slab).
- **Animals**: slimmer cat, deeper-chested dog with jointed legs; cats sit and dogs lie when idle (gait codes
  5000–7000), tail rests on the ground; they get up when scared or when the player comes close.
- **Seated elders**: men in rank u choxa / suits sit on low stools on old-core sidewalks (building side, facing the
  road) for 20–60 s; stools are a separate batch owned by `CityLife`; anchored while seated; rise on panic, aim,
  bump or hit. Never children, women, groups; never on crossings or footpaths.
- **Police and crews fall and flinch like pedestrians** (`fallPose`, gun arm drops).
- **Review fixes**: shader step decode made robust to GPU division error (`STEP_BIAS`); knee rings on both
  meshes so seated legs fold right; police/crew misses can never land in or cross a no-weapon zone (fuzz-tested on
  every shot); the bystander line check catches anyone within 0.6 m of the line, children included; burst timing
  retuned so police damage stays ~0.8–0.95× the old rate (DPS table in the review notes above).
- **Polish**: seamless sleeve-to-torso shoulders.

## Measured

- WalkerCrowd update, 320 walkers: 0.13 ms before the sweep → ~0.13–0.16 ms after (groups, chat, player avoidance,
  sit, hands-up, LodBatch); allocation-free per frame.
- Crowd triangles: see "Crowd LOD" (medium 297k → 121k, shadow casters 297k → 7k).
- Unit tests 525 → 1075 on the merged branch (all green); e2e boot + on-foot, desktop + mobile: 14/14 (one desktop
  run timed out on a SwiftShader screenshot, passed on re-run). No console errors at bazaar / Sara Square.

## Remaining (not done)

- NPC greetings / tea offers / barks (needs HUD subtitles and i18n keys — outside this area).
- Women sitting (no skirt handling in the rig); seated men's hands rest at a fixed angle.
- `NavWorld.nearestEdge` scans all loaded edges per sit start (rare); index it if sitting becomes common.
- Police on foot only (no cars/roadblocks); officers still turn and walk away when heat ends.
- The cheap LOD mesh has no hair-style/weapon variants (far only).
- G review: outfit shapes (choxa, kras, hijab, abaya), the seated-elder scene, hands-up wording-free reaction.
