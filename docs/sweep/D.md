# Sweep — lane D (vehicles)

## G09 · Vehicle damage and breakdown

- Condition 0–100 on `PlayerCar` from crashes: speed lost in one crash (steps < 0.25 s apart merged, capped at the
  speed before it, horizontal only) → `0.02 × (km/h − 11)²` × `√(1250 / mass)`. Sedan: 30 km/h −7, 44 km/h −22,
  60 km/h −48, 90 km/h written off. All numbers: `src/content/vehicleDamage.ts`.
- Stages: < 60 light grey wisps, top speed 90 %; < 30 dark smoke, 67 % pull, sputters (power cuts 0.18 s every
  0.8–2.4 s); < 10 hazards, 25 km/h cap; 0 engine dead (revs wind down), the car rolls to a stop.
- HUD: four wrench segments on the speedometer (`role="meter"`, count + shape + blink when limping, not colour alone).
  Notices "Engine failing" (< 30) and "The car is done" (0).
- Roadside patch: F / Y / touch action at the nose of your own stopped car below 35 → 4 s → 35, once per car
  (a workshop repair gives it back). Press to start; walking off cancels.
- Save: module `carCondition` slice `{condition, patched, livery}` (zod-checked on read-back) restores your car after
  a reload, so a reload is no free repair.
- Wiring requests D1–D3 in `LEAD-REQUESTS.md` (driver injury, taken-car condition, engine falls silent).

## G10 · Workshop: repair and respray

- Two yards (`content/workshop.ts`: `yard_north` 36.20052 / 44.01849, `yard_south` 36.1795 / 44.00852), each a
  yellow ring on the kerb lane and a post with a blue board and a white wrench (no words, no brand; one draw call for
  both); square blue blips on map and radar.
- Stop your car on the ring and use the place (B · D-pad down · the touch invite): repair 60 IQD a missing point, at
  least 1,000 (condition 40 → 3,600); respray 3,000 in eight colours (white, silver, black, maroon, navy; champagne,
  graphite, pearl from level 3; never taxi), previewed on the car on hover / focus / tap. Wanted and unseen: double,
  and the heat is cleared; seen: refused with the reason. Stats `repairs`, `resprays`.
- The dialog is a slot (portal, docked; a bottom sheet ≤ 480 px), not a pausing panel, so the preview renders, as at
  the tailor; the car is `held` meanwhile. Esc / pad B / Leave closes and puts the paid paint back.
- Needs D4 for the in-car and wanted cases; without it: on foot beside the car on the bay, no heat.

## G25 · Drivable SUV, pickup and minibus

- Classes in `content/vehicles.ts` (fictional names for G): `zagros_suv` (2,050 kg, AWD, 360 Nm, soft and high,
  171 km/h), `bazaar_pickup` (1,750 kg, RWD, 330 Nm, low rear grip share, 168 km/h), `line_minibus` (2,700 kg, RWD,
  low centre of mass, 0.5 rad lock, 124 km/h); the sedan's top speed corrected to the measured 196 km/h. All stop from
  100 km/h in 37–38 m and stay upright through a 40 km/h slalom (`tests/unit/vehicleClasses.test.ts`).
- `TAKEN_CLASS` maps each traffic body to its class; a taxi stays a sedan. Every class wears the eight shop paints;
  only the sedan has the taxi livery. Damage scales with mass (√(1250 / mass)).
- Player bodies are the traffic shells (`createTrafficVehicleGeometry`, read-only) with the baked wheels removed, the
  player car's turning wheels added and the lamp faces split into switchable lamps (brake, indicators, hazards,
  head); one draw call for the shell. `ChaseCamera.bodyScale` films longer bodies from further back.
- Needs D5–D7 (`TrafficSystem` model, `CityLife` carjackable, `Game.carjack` class + camera scale).
- Left out: an in-car view per body (the eye stays the sedan's; these shells have no interior) and reverse lamps on
  the traffic shells (they have none).
