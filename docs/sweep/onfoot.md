# Sweep — on-foot player (branch `claude/sweep-onfoot`)

Area: character model, procedural animation, movement feel, on-foot camera, aiming.

## Done

- **Skinned player rig** (`game/player/playerRig.ts`): the player no longer uses the crowd GPU shader (whole-limb
  swings only). The procedural ped geometry is sliced at knee / elbow / torso planes, skinned to an 18-bone skeleton
  (pelvis, spine, chest, head, upper arm / forearm / hand, thigh / shin / foot, hem) with baked vertex colours.
  Pedestrians are unchanged.
- **Procedural foot animator** (`game/player/footAnimator.ts`, tunables `content/footAnimation.ts`): pure,
  allocation-free. Matched gait (walk: planted feet don't slide; run/sprint: capped swing + cadence with a flight
  phase), knees and elbows, torso counter-rotation, bob, lean with speed and acceleration, bank into turns, idle
  breathing / weight shift, stepping when turning on the spot, jump tuck, fall arms, landing dip scaled by impact,
  real crouch (bent knees), aim poses following the aim pitch, knockout fall.
- **Movement feel** (`game/player/footMotion.ts`, `content/footMovement.ts`): acceleration / deceleration /
  turn-around rates, air momentum (pushing against it brakes weakly), coyote time 0.12 s, jump buffer 0.15 s, turn
  rate falling with speed, `horizontalSpeed` = real velocity. Telemetry for the animator: actual velocity from the
  capsule's displacement, landing counter + impact speed.
- **On-foot camera** (`engine/render/OrbitCamera.ts`, `content/camera.ts` `ORBIT_TUNING`): 5-ray probe fan keeps the
  near plane out of walls, pulls in at once and eases back out (no popping past poles), sprint widens the FOV and
  backs off a little, frame-rate-independent follow, all rig numbers moved to content.
- **Weapon holds** (round 2): fists guard + jab, long-gun low ready with the left hand on the foregrip and the gun
  oriented from both hand bones, long-gun aim (shoulder pocket, support hand on the barrel), two-handed pistol grip,
  head (+ a quarter of the chest) follows the camera view (±1.1 rad, fades when the camera is behind the back).
- **Adversarial review fixes**: `setLook` leaked render objects on every creator change (now `disposeObject`);
  a jump blocked by a ceiling locked jumping; zero coyote/buffer windows disabled jumps; stale crouch state swallowed
  the first jump after a car; Space while knocked out stood up / buffered a jump; first-person crouch popped 0.45 m;
  gun meshes not disposed.
- **Render polish**: body yaw interpolated between fixed steps (no stepping at 120/144 Hz, steady yaw rate for the
  animator); no per-frame closures/arrays; the parked body (car / fly) stops being drawn and skinned after 3 warm-up
  frames.
- **Car exit** (round 3, `game/player/footExit.ts`): render-only step-out over 0.5 s — starts seated on the driver's
  side, turns to the door, door-side leg first, stands up; physics/input are live at once, moving or jumping finishes
  it within 0.15 s.
- **First-person view model** (`game/player/viewModel.ts`, `content/viewModel.ts`): per-weapon hip / sights
  placements (three-quarter view, clear of the crosshair), 0.12 s hip↔aim blend (only while the aim button is held —
  hip-fire stays at the hip), figure-eight bob with speed, look sway, landing dip, recoil kick (`OnFootPlayer.kick`).
- **Crouch capsule** (round 4): crouching shrinks the Rapier capsule to 1.15 m (feet fixed), so the player fits under
  low things; standing up (C or jump) is refused without headroom (`standBlocked`); teleports land standing.
- **Weapon swap** (round 4, `game/player/weaponSwap.ts`, `content/weaponSwap.ts`): old gun lowers (0.12 s), new one
  raises (0.18 s), faster while aiming; third person (hands to the hip) and first person (gun drops out of view).
- **Camera lift over obstacles** (round 5, lead's report): a car roof or low wall close under the camera lifts it to
  0.85 m clearance (≤ 0.8 m, ceiling-capped, ground ignored) — aiming beside a parked car now shows the street, not
  the roof (`docs/screenshots/latest/desktop-on-foot-aiming.png` regenerated).

## Measured

- Player mesh ≈ 1,240–2,150 triangles (outfit dependent), 18 bones; rig rebuild ≈ 7.7 ms (Node); `render()` ≈ 7 µs
  per call, no heap growth over 10k calls; camera 6 ray casts ≈ 0.025 ms/frame.
- `renderer.info.memory` flat over 24 `setLook` calls (uniformBuffers 140, geometries 110, attributes 509).
- e2e `onfoot.spec.ts`: 6/6 passed (desktop + mobile-landscape) with everything above merged.
- Curb step-ups: the controller already spreads a 0.36 m step over ~4 fixed steps (≤ 0.12 m per step), so no extra
  render smoothing was added (tried, measured, reverted).
- Landmark screenshots on foot (saray, bazaar, great_mosque_street) at 915×412 and 1920×1080: no page errors.

## Edits outside the owned files (minimal)

- `src/engine/physics/CharacterBody.ts`: `move(..., airJump = false)` so coyote/buffer jumps work (police/crews keep
  the default); `setHeight(h)` / `canStand(h)` for the crouch capsule (unused by police/crews).
- `src/game/Game.ts`: `new OrbitCamera(camera, ORBIT_TUNING)`; `new OnFootPlayer(physics, root)`; the on-foot
  `render` call passes the view pitch.
- `src/game/Game.ts` (later rounds): `exitCar()` calls `foot.playExit(seat…)`; the recoil block also calls
  `foot.kick()`; the on-foot `render` call passes camera yaw and the aim button (`sights`).

## Remaining / suggestions for the lead

- `Game.ts` allocates per step/frame on the on-foot path (`{ ...this.footMove, jump }`, a new `footMove` object and a
  ray-cast closure per frame) — small, but easy to hoist.
- Footstep audio could key off the animator's gait phase (`FootPose.phase`, a step every π) so steps match the feet;
  no footstep sound exists yet, so no hook was added.
- Swap / hold / view-model numbers are tuned from stills only (SwiftShader ≈ 1 fps); worth a pass on real hardware.
- If C is pressed while standing is blocked, `crouched` reads false for one fixed step before reconciling.
- Seat position for the car-exit animation was tuned on the pickup only (`SEAT_FLOOR_DROP` in Game.ts,
  `exit.seatDrop` in content).
- Not verified by eye at speed (SwiftShader ≈ 1 fps): the jab motion and head look are covered by unit tests only.
