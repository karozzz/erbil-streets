# Lead handoff: gameplay/merged (lanes A, B, D, F)

Worktree `~/dev/erbil-streets-lanes/lead`, branch `gameplay/merged` from `erbil-landmarks-v2` (4275567). Not pushed.
**Finished 2026-11-14** (steps 1–4 done; see `docs/STATE.md` and the status table in `LEAD-REQUESTS.md`). Kept for history:
stopped at the turn budget. Steps 1 and 2 are done; most of step 4 (playing) and all of step 3 (STATE.md) are left.

## Done

Merges (real merge commits, `--no-ff`). The only file two lanes both touched was `LEAD-REQUESTS.md`; it is resolved by keeping all four sections in lane order:
`4b09a77` A, `b1fb20e` B, `5c57d79` D, `acf70e7` F.

| Request                                      | Commit  | Note                                                                                |
| -------------------------------------------- | ------- | ----------------------------------------------------------------------------------- |
| A1 notice chip                               | 28ee651 | `ui/features/progress/NoticeChip.tsx` in FeatureToasts                              |
| A2 job pay x level                           | 12339b0 | `Jobs.paid`; test `tests/unit/jobPay.test.ts`                                       |
| A4 `waypoint()` on host                      | 3be2481 | dayList uses `h.waypoint()`                                                         |
| A6 Continue on nearest walk point, yaw, mode | a3d0cda | `Game.pendingFootExact`, 8 m radius                                                 |
| A7 stat/milestone labels in shared bundles   | 9e996df |                                                                                     |
| D names in common.json                       | 7f1357c | vehicle.zagros_suv / bazaar_pickup / line_minibus                                   |
| B1 heat escalation                           | 957dc5a | Combat.step; test proves it fails without the line                                  |
| B2 + B5 no "You lost them" on a settled heat | 4f452b7 | `Combat.settleHeat()`, `CombatHud.settled` (covers fine, respray, lie-low)          |
| B3 siren                                     | 218eb96 | `Sfx.siren`, `sirenGain` (silent past 250 m), called from `Game.render`             |
| B4 ADR number                                | (none)  | 043 is the only new ADR, so no renumbering was needed                               |
| D1 D2 D3                                     | f3d9259 | driver injury, taken car 70-100, dead engine fades                                  |
| D4 place in car / wanted                     | c35311b | opt-in `placeWhileDrivingOrWanted`; hub test                                        |
| D5 D6 D7                                     | bc48e64 | the body is carried; every TAKEN_CLASS body can be taken; `chase.bodyScale`         |
| F1 F2                                        | 880851a | pause behind rotate card, crash buzz                                                |
| F3                                           | 0e5ca6e | hit buzz (Combat), pickup buzz (Pickups)                                            |
| F4                                           | e4902e1 | sfx/engine/ambience buses                                                           |
| F8                                           | f3725b8 | `GameHost.ground()`, `City.isGrass`                                                 |
| F9                                           | 606c5f9 | food coin+sip, home coin (played on the next unpaused step), car sputter at failing |

Checks at 606c5f9: typecheck 0, lint 0, vitest 138 files / 1778 passed / 1 skipped, build OK.

## Left

- A3: races, album, and the supply shop belong to lane G, which was never built. Workshop paints already gate at level 3 (lane D).
- A5: the D-pad-left close for the list needs a decision. On a keyboard, J would fire twice: the sheet closes, then `featureAction` acts. The pad B button closes it, the same as every other panel.
- F5: crouch hold needs held-state plumbing in FootInput, VirtualControls and FootControls. That is more than a line, and it is lane C's job. `crouchMode` is stored but has no effect.
- F6 (aim mode, aim assist, auto fire) and F7 (reduced violence) are left for lanes C and E.
- F9: the chime goes in lane G (checkpoint, medal, stamp), and the clink and spill go in lane G (tea tray). A tea-pickup sip is not wired either, because Pickups has a FeatureHost with no `sound`.
- Step 3: `docs/STATE.md` is still the base version (148 lines). Do this next:
  1. Move the "2026-11-13 hand-modelled (ADR-041)" and "2026-11-08" sections into `docs/history/2026-11-erbil-landmarks.md`.
  2. Add a gameplay-merged section.
  3. Fix the outdated known issue "Police on foot only ... Carjack = sedans/taxis only."
  4. Add the G review items listed below.
  5. Mark the requests in `LEAD-REQUESTS.md` as applied or left.
- Step 4: e2e and playing:
  - Playwright has no bundled browser on this Mac (`~/Library/Caches/ms-playwright` is missing), and port 4173 is held by the main checkout's preview. So use the untracked `playwright.lead.config.ts` (port 4215, `channel: 'chrome'`): `npx playwright test -c playwright.lead.config.ts`.
  - A full run was started, with its log at `/private/tmp/claude-501/-Users-karoz/067dac4f-9693-42ca-a8e7-95cc55c89b58/scratchpad/e2e-merged.log`.
  - `boot.spec` already fails: it expects the heading "Slemani Streets" in this Erbil copy. Compare every failure on the base: `git worktree add ~/dev/erbil-streets-lanes/base erbil-landmarks-v2`, then run the same config there.
- Play. Start the dev server with `npx vite --config vite.lead.config.ts`. That untracked config uses port 5215 and allows the symlinked node_modules, which fixes the font 403.
  - Lane scripts to adapt (change the port 5201/5202 to 5215): `scratchpad/lib.mjs`, `a-food/a-xp/a-list/a-home/a-resume.mjs`, `laneB/stop.mjs` and `chase.mjs`, `laneD/g09/g10/g25.mjs`, and `laneF/multi.mjs` (footsteps via the audio graph).
  - Run each at 1920x1080 and on touch at 812x375. At 375x667 the rotate card now pauses the game: check that `framesDrawn` and the clock stop.
  - For "XP from a fare", use `game.features.jobs.paid(2000, 0, 'fare')`.
  - Save screenshots to `~/Documents/ErbilLandmarks/ingame/gameplay-merged-N.png`.
- Do not commit `playwright.lead.config.ts`, `vite.lead.config.ts` or the `node_modules` symlink.

## For the owner (G)

- Drafts (ckb, ar): the vehicle names, `xp.perk.*`, `carCondition.*`, `food.*`, `home.*`, `list.*`, `policeStop.*`, `policeCars.*`, `workshop.*`, `screen.*`, `comfort.*`, and the moved `stats.meals/nights/repairs/resprays` and `milestone.first_meal/welcome_done`.
- Decisions: the reduced-violence default (off); A5; the siren pitch (a generic 650/870 Hz hi-lo); the patrol livery and lenses (lane B).

## Hand-off to the owner's session

Do not merge into `erbil-landmarks-v2` until steps 3 and 4 are done and green. After that, from the main checkout with a clean tree:
`git -C ~/Desktop/erbil-streets merge --ff-only gameplay/merged`.
This only works if `erbil-landmarks-v2` has not moved past 4275567. If it has, merge `erbil-landmarks-v2` into `gameplay/merged` first and re-run the checks.
