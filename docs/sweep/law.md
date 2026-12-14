# Sweep: law (lane B) — G15 stopped and fined, G14 police cars and roadblocks

Owner: lane B (branch `gameplay/lane-b`). Wiring requests: `LEAD-REQUESTS.md` at the root of the branch.

## Done

- **G15** (`content/arrest.ts`, `features/policeStop.ts`, `modules/policeStop.ts`, `ui/features/policeStop/`): at heat
  one officers walk up with guns down and call a stop; 2 s standing still with empty hands (or in a stopped car)
  pays 5 % of cash (1,000–25,000 IQD, never more than held) and clears the heat; 8 s of running or a raised gun refuses
  it (they fight, and ask for level two). Nothing is called or counted in a quiet zone.
- **G14** (`content/policeCars.ts`, `systems/policeCarMath.ts`, `TrafficSystem.ts`, `features/policeCars.ts`,
  `modules/policeCars.ts`, `ui/features/policeCars/`, ADR-043): 1–4 pursuers by level from 180–260 m out of view,
  roadblock of two cars (one where the road is narrow) 250–400 m ahead from level three always leaving an inner lane,
  traffic pulls over, cars see the player within 90 m, officers get out of a car stopped near a stopped player,
  ramming is assault (with the Combat line), all drive off at heat 0. Radar chevrons, one-time tip.

## Checks

- Unit: `tests/unit/policeStop.test.ts` (9), `tests/unit/policeCars.test.ts` (8).
- In game (port 5202, headless Chrome): stop on foot and pay; refuse by running; patrol cars spawning and closing in;
  roadblock ahead on the 120 m road; fine in a car; screenshots `~/Documents/ErbilLandmarks/ingame/gameplay-B-*.png`.
- Cost: traffic step 0.13 ms with 4 patrol cars and with none (45 traffic cars, desktop High); +2 draw calls.

## For G

- Wording of the stop and the fine (ckb / ar drafts), the officer's line, the livery (teal body, orange stripe), the
  light colours (red / blue lenses).
