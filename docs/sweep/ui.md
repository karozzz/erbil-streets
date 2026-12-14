# Sweep — UI, HUD, missions & story (branch `claude/sweep-ui`)

Owner: UI sweep session. Scope: in-game HUD, missions / story chapters 1–8, map, pause/settings, phone-landscape and RTL
layout. (Front door — splash, title, sign-in, creator, tutorial — moved to `claude/sweep-onboarding`.)

## Playthrough (browser, SwiftShader, `?probe&newPlayer&tier=low`)

Driven by a script that jumps the story with `probeStory`, teleports to each objective, clicks every dialogue line,
clears fights (`crews.damage`) and escapes (`heat.clear`).

| Chapter        | Result                | Notes                                                                                  |
| -------------- | --------------------- | -------------------------------------------------------------------------------------- |
| 1 Homecoming   | completes, pays (e2e) | auto-start stalled at low frame rates → now wall-clock                                 |
| 2 Collectors   | completes, pays       | absent speakers → phone calls                                                          |
| 3 Hama's Taxi  | completes, pays       | —                                                                                      |
| 4 The Ledger   | completes, pays       | —                                                                                      |
| 5 Tip-off      | completes, pays       | "Get a car" had no hint → hint added                                                   |
| 6 The Tower    | completes, pays       | crew spawned on the far side of a compound fence (Crews spawn placement — not my area) |
| 7 Azmar Road   | completes, pays       | "Get a car" hint                                                                       |
| 8 Newroz Night | every step reached    | finale family now staged around the fire                                               |

## Done

- **Mission flow**: abandon from the pause menu (two-step confirm, toast, crew + blips cleared, heat kept); the
  checkpoint is saved in progress (`checkpoint` optional field, salvage/migration aware) and resumed on reload; resume
  while the city is still loading no longer waits on the stale boot spawn (`travelSpawns`).
- **No fast travel mid-mission or while wanted**: `travelBlockFor`; map button disabled with the reason.
- **GPS route** on minimap and full map (road graph built in the map worker: 51.7k nodes, ~90 ms; weighted A*
  with edge projection, p95 ~4 ms; 97.9 % of nodes in one component). Distance label = route length. Mission routes
  in a cool colour so they don't vanish into the yellow main roads.
- **HUD feedback**: heat is a single original gauge (beacon icon, 5-segment bar, number; pulse while searching, pop
  when it rises, "You lost them" chip) instead of a row of 5 icons; cash change pop with count-up; low-health vignette;
  damage trail on the health bar; all with `prefers-reduced-motion` fallbacks.

- **Phone calls**: talk lines from a character who isn't within 15 m show a handset, "On the phone" and ring once.
- **Story staging**: mission-level `staging` places givers at a scene; ch8's family stands around the Newroz fire.
- **Pause menu**: "Paused", Game / Display / Sound / Controls tabs (RTL arrow keys, focus trap), mission card with
  abandon, open map, key-cap controls table (touch list on phones).
- **Car steps** without a spawned car say "Walk up to any car and press F"; retry/resume faces the objective.
- **Auto-start** of a chapter waits in wall-clock time (it stalled for minutes at software-render frame rates).
- **e2e** (`tests/e2e/story.spec.ts`, desktop, 4/4 pass): chapter 1 end to end, fast travel blocked + abandon,
  resume after reload (`?probe&persist`), pause tabs. boot + map specs 7/7 pass.

- **Newroz finale**: procedural bonfire (3 draw calls, no light) on the Azadi Park lawn (the fire point was in the pond).
- **Coordinate audit** of every mission / door / place point against the baked map: 5 moved out of buildings or off a
  road centreline; no combat target within 500 m of the Great Mosque or Amna Suraka.
- **No flying off** mid-mission or while wanted (landing teleported the player) — toast explains.
- Side jobs: all five (tea delivery, taxi fare, bazaar package, stadium run, office papers) complete and pay.

## Outside my files (minimal)

- `src/main.tsx`: `?probe&persist` keeps the local profile (for the resume e2e).
- `src/engine/audio/Sfx.ts`, `src/game/systems/VehicleAudio.ts`: `phoneRing()` one-shot; `src/game/world/Givers.ts`:
  `positionOf`, `setStages`.
- `src/content/character.ts` (optional `checkpoint` in `ProgressSchema`), `src/game/Game.ts`, `GameStore.ts`,
  `PlayerProgress.ts`, `SaveMigrations.ts`.
- **Server**: `server/db.ts` saves only cash/xp/completed columns → online accounts lose the checkpoint on reload
  (local profiles keep it). Needs a column / jsonb field — owned by the onboarding/accounts session.

## New ckb / ar strings for G's review (drafts)

| Key                                                                 | en                                | ckb                                            | ar                                |
| ------------------------------------------------------------------- | --------------------------------- | ---------------------------------------------- | --------------------------------- |
| `map.travelBlockedMission`                                          | Not during a mission              | لە کاتی ئەرکدا نابێت                           | غير متاح أثناء المهمة             |
| `map.travelBlockedHeat`                                             | Lose the police first             | سەرەتا پۆلیس بەجێبهێڵە                         | تخلّص من الشرطة أولاً             |
| `toast.abandoned`                                                   | Mission abandoned                 | ئەرک وازلێهێنرا                                | تم التخلي عن المهمة               |
| `pause.mission`                                                     | Current mission                   | ئەرکی ئێستا                                    | المهمة الحالية                    |
| `pause.abandon`                                                     | Abandon mission                   | وازهێنان لە ئەرک                               | التخلي عن المهمة                  |
| `pause.abandonConfirm`                                              | Tap again to abandon              | دووبارە کلیک بکە بۆ وازهێنان                   | اضغط مرة أخرى للتخلي              |
| `hud.heatShort`                                                     | Heat                              | گەرمی                                          | الملاحقة                          |
| `hud.heatLost`                                                      | You lost them                     | لێیان دەرچوویت                                 | أفلتّ منهم                        |
| `hud.gear` (changed)                                                | Gear                              | گێڕ                                            | الغيار (was الناقل)               |
| `toast.flyBlocked`                                                  | No flying now                     | ئێستا فڕین نییە                                | لا طيران الآن                     |
| `dialogue.phone`                                                    | On the phone                      | لە تەلەفۆنەوە                                  | على الهاتف                        |
| `mission.hud.carHint`                                               | Walk up to any car and press F    | بچۆ لای هەر ئۆتۆمبیلێک و F دابگرە              | اقترب من أي سيارة واضغط F         |
| `mission.hud.carHintTouch`                                          | Walk up to any car and tap Get in | بچۆ لای هەر ئۆتۆمبیلێک و دوگمەی سوارببە دابگرە | اقترب من أي سيارة واضغط زر الركوب |
| `pause.*`, `controls.group*`, `controls.action.*`, `controls.key.*` | (see locale files)                | drafts                                         | drafts                            |

## Measured

- Unit tests 1254 pass after the final integration merge; typecheck + lint clean.
- e2e desktop: story 4/4, boot + map 7/7; phone layout spec (hudLayout) 6/6.
- Road graph: 51.7k nodes, build ~90 ms in the map worker; route search p50 0.65 ms / p95 3.9 ms (desktop).
- Bonfire: +3 draw calls only while ch8's finale runs.

## Remaining (for the lead / next round)

- Online accounts drop the saved checkpoint (server stores only cash/xp/completed) — accounts session.
- ch6 / Newroz crews sometimes spawn behind compound fences (`pickSpawnPoints`, combat area).
- Route search runs on the main thread (≤ ~9 ms worst on desktop; phones maybe 3–5×) — move to the worker if it hitches.
- Newroz finale has no dancing celebrants (needs an animation hook); `inPerson` talk flag now unused by content.
- 44 neighbourhood mosques have no exposed coordinates, so the no-combat distance check covers only the Great Mosque
  and Amna Suraka.
- Real-GPU / real-phone look of the new HUD pieces unverified (all screenshots from SwiftShader).

## From the perf sweep (allocation hotspot, 2026-10-11)

- Minimap per-frame garbage (Sara Square, fly, sampled heap profile): `Minimap draw → drawMapView → strokeRoads →
path` and `RoadIndex.roadsIn` together ~0.15 MB/s; `roadsIn` returns a fresh array each frame and `strokeRoads`
  builds paths per road. Suggest reusing a result array in `RoadIndex.roadsIn`, and caching the road layer in an
  offscreen canvas that only redraws when the view moves past a margin or the zoom changes (the base image is
  already one `drawImage`). Numbers and method: `docs/sweep/perf.md`, round 3.
