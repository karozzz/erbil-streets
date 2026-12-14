# Sweep — Vehicles (player car, traffic, lights, FX, handling, engine sound)

Branch `claude/sweep-vehicles` (from `claude/gallant-franklin-hikaom`). Notes for the lead; STATE.md untouched.

## Audit (before)

- Player sedan: wheels **invisible** — tyres sat 2.5 cm inside a body with no wheel arches; flat-sided wedge,
  one black glass block, slab lights.
- Traffic (sedan/SUV/pickup/minibus): box stacks, wheels hidden under full-width lower boxes, tiny taxi sign;
  every non-taxi sedan also carried a (body-coloured) roof sign.
- Handling probe (flat world, `saray_sedan`): 1.2–1.45 g lateral, body roll only 0.6–0.9°, slip angle ≤ 2° at
  speed; telemetry `slip` stayed ≈ 0.07 in every manoeuvre → tyre squeal never fired except handbrake/hard brake.
- Engine synth: per-frame object allocations; same level on/off throttle except a small throttle term.

## Done

- **Player sedan** (`createVehicleMesh.ts`): 3-box profile with true wheel-arch cut-outs + liners, rounded
  tyres, 5-spoke alloys (visual track 0.77 m vs physics 0.76 m, documented), separate windscreen / side / rear
  glass, bumpers, grille, lamp clusters, mirrors on stalks, door seams/handles, plain plates (no text), exhaust.
  31 meshes, ~4k triangles. Shared materials only. `body` Group for visual lean.
- **Lights**: `setLights({brake, reverse, left, right, head})`, shared on/off materials, swaps only on change.
  Auto turn signals (|steer| > 0.35 below 9 m/s, held 0.25 s, 1.5 Hz), reverse lamps, third brake light.
  Parked/abandoned cars show no lamps.
- **Liveries** (`content/vehicles.ts`): + navy, champagne, graphite, pearl; optional roughness/metalness.
- **Traffic** (`createTrafficVehicleGeometry.ts`, additive `meshKit` helpers): real silhouettes with arches and
  visible wheels, glass panes, bumpers, lights, mirrors; SUV roof rails, pickup bed, Coaster-style minibus with
  kerb-side door. 1.55–1.64k vertices per model. Taxi sign/stripe only on taxis (`CityLife.ts` one-line change).
- **Skid model** (`Vehicle.ts`): filtered lateral/longitudinal g + slip angle → per-wheel skid from limit
  cornering, sliding (> 8 m/s), locked brakes, launch wheelspin (driven wheels) and handbrake (rear).
  Telemetry `slip` = worst wheel (drives the existing squeal). Tunables `SKID_TUNING` (engine can't import content).
- **Tyre FX** (`game/fx/TyreFx.ts`, `content/vehicleFx.ts`): skid-mark ring buffer (768 quads, one draw,
  partial uploads) + 72 pooled smoke puffs; one pool per scene; `Game.ts` passes frame dt and ages it once.
- **Body lean**: sprung visual roll (2.6°/g, max 4°) and pitch (1.6°/g, max 2.5°) on the body group.
- **Chase camera**: looks ~45 % along the travel direction in a drift; holds in spins / crawling / reverse.
- **Engine sound**: load-driven soft-clip growl, rpm-dependent level, overrun pops off-throttle at high revs,
  no per-frame garbage.

- **Round 2**: tinted see-through glass over a low-poly interior (dash, seats, console, door cards, headliner)
  with a steering wheel that turns with the front wheels (×4.5, ±2.6 rad); hollow cabin, exterior unchanged
  (~6k triangles, 35 meshes). Limit cornering squeals/marks without smoke (smoke needs a real slide, lock-up or
  wheelspin). Steering returns to centre faster than it winds on (`steerReturnRate` 4.2 vs 2.6 rad/s). Engine
  note dips at each upshift (telemetry throttle carries the shift torque cut).

- **Round 3**: in-car view from the driver's seat (`bonnetEye` −0.34, 0.6, 0) — wheel, dashboard and A-pillar
  visible, eye clear of the 0.3 m near plane across body lean and FOV; in-car shake limited to 3 cm in car axes;
  speed + crash FOV capped at +6° there. Interior materials have a 35 % emissive fill so seats read through the
  glass. `PlayerCar.headlights` flag. Shipped via PR #7 (in-car view); everything earlier went out in PR #5.

## Measured

- Unit tests: vehicle area grew from 16 tests to ~130 (new: vehicleMesh, playerCarLights, playerCarLean,
  vehicleTrafficGeometry, vehicleTyreFx, vehicleSkid, vehicleEngineSound, vehicleChaseCamera). Whole suite green
  at every push; typecheck + lint clean.
- Player car: ~6k triangles / 35 meshes (budget 12k / 60). Traffic models: 1.55–1.64k vertices each.
- Skid probe: cruise 50 → 0; gentle turn → 0; soft brake → 0; hard brake 80 → 0.6 all wheels (marks + squeal, no
  smoke); launch → front wheels only; handbrake → rear 0.85+; limit cornering ≤ 0.6 (no smoke), real slides → 1.
- e2e (`npx playwright test`, CPU SwiftShader, 32 min): 29 passed, 6 skipped, 1 failed — desktop
  `story.spec.ts` (dialogue "Karwan" never appears). Fails identically on an integration-branch build →
  pre-existing, not from this sweep; mobile run of the same test passes.
- Screenshots (salim_street, saray; 1280×720 and 915×412): no console errors; marks, smoke, lean visible.

## Remaining / ideas

- No night cycle yet: headlights glow dim by day. **For the day/night session:** set `PlayerCar.headlights = true`
  at dusk (swaps the lamps to the bright shared `headOn` material; no new shader). AI traffic has no lamps that
  can switch (see below).
- Traffic lamps are fixed vertex colours (no brake lights on AI cars — instanced material has no emissive slot).
- Some door-seam/stripe positions in the player mesh are absolute metres (fine for the one class).
- Handling grip is arcade-high (≈1.3 g); a slightly lower, progressive limit would make slides more frequent —
  needs retuning the brake/corner tests, left for a dedicated feel pass.
- Taxi livery (white + yellow sign/stripe) is UNVERIFIED — G must confirm the real Slemani taxi livery.
