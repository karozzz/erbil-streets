# Gameplay backlog — what to add to Erbil Streets

_Research pass, 2026-11-13, branch `erbil-landmarks-v2`. Read against the code as it stands (not the docs). Builds on
`docs/FEATURE_GAP.md` (2026-10-11, written for Slemani); section 8 says what changed. Other games are named only in
the survey and the sources, as references for mechanics: every design below is this game's own (CLAUDE.md "Don't")._

## 0. Short version

- The Erbil build is a free-roam sandbox whose loops are open at both ends. You can earn money (taxi, delivery,
  errands) but can spend it only at the tailor and barber. XP never moves (only missions grant it and Erbil has
  none). All four guns are free from the first second and their ammo cannot be refilled. A crash costs nothing.
  The police walk, so a car ends every chase. A new player lands in Shar Park with no goal.
- So the best additions are not exotic. They close those loops: **a list of things to do today, food and a workshop
  and a supply shop to spend money at, car damage so driving has stakes, police cars so heat means something, and
  Erbil missions**. Around them: time trials on the ring roads, people who greet you, a landmark photo album, a
  tea-tray run through the bazaar lanes, the cable car.
- 58 candidates are ranked in section 4; the top 25 have specs in section 5; section 6 groups them into packages
  that never share a file, behind one "seams" commit that has to land first.
- The weapon wheel (hold Tab, slow motion) is being built by another agent right now: listed, not specified.

## 1. Conventions

- **Impact 1–5**: how much more alive, fun or "real city" the game feels. **Effort**: S ≤ 1 day, M 2–4 days, L more,
  judged against this codebase. **Rank** = impact per effort, lowered for risk and for anything blocked on G.
  Two L items (police cars, missions) rank above their ratio because pillar 3 of the GDD does not work without them;
  the table says so.
- **Status**: have / partly / missing, checked in code.
- **G** = the owner as culture reviewer (CLAUDE.md, `docs/CULTURE.md`). Every string is a translation key; the specs
  give the English reference text, the `chore` agent drafts ckb and ar, G proofreads (CULTURE §10.5). Working titles
  in Latin-script Sorani are suggestions for G, not approved names.
- **Rules every spec inherits** (not repeated per spec):
  - Feature code follows ADR-036: pure logic in `src/game/features/*` with a unit test, numbers in zod-validated
    `src/content/*.ts`, UI in `src/ui/features/<name>/` with its own CSS file, state in `Progress.extras`.
  - Save budget: `extras.stats` holds ≤ 64 numeric keys (19 used), `extras.found` ≤ 160 keys of the form
    `<kind>:<id>` ≤ 40 characters (24 used by poem pages), whole save ≤ 16 KB (server limit). Each spec names its keys.
  - Panels: one column at ≤ 480 px, targets ≥ 48 px, usable at 375 × 667 (portrait) and 667 × 375 (landscape), RTL
    mirrored, closes with Esc / B button / a visible Close; the game pauses behind it through `syncPause()`.
  - Places are used with **B** (existing "use this place" key, `PlaceInvite`), a context button on touch, and
    **D-pad down** on a pad (new, added once in the seams commit: today a pad cannot use any place).
  - No feature starts, spawns or pays inside a no-weapon zone unless the spec says it is a peaceful one made for it.
    Zones come from `LANDMARKS` (`src/content/landmarks.ts`), never from a private list.
  - Budget unless stated: ≤ 2 draw calls per feature (instanced), ≤ 0.1 ms per fixed step, no per-frame allocation,
    nothing drawn beyond 160 m.
  - Done means `npm run typecheck && npm run lint && npm test && npm run e2e` green and an entry in the lane's
    `docs/sweep/<lane>.md`.
- **Limits of this pass.** The game was not run: the inventory comes from reading the code and its tests, effort
  figures are estimates, and Erbil facts come from the web sources in section 9, not from someone who lives there.

## 2. What the player can do today (code inventory)

| Area        | In the game now                                                                                                                                                                                  | Where                                                                                                                          | Gaps seen in code                                                                                                          |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------- |
| On foot     | walk / run 4.2 / sprint 6.8 m/s (no stamina), jump with coyote time 0.12 s and buffer 0.15 s, crouch (capsule 1.15 m, spread × 0.65), first / third person, step-out animation from a car        | `src/game/player/OnFootPlayer.ts`, `footMotion.ts`, `src/content/footMovement.ts`, `PLAYER_BALANCE` in `src/content/combat.ts` | no vault / climb, no cover, no swim, no footstep sound                                                                     |
| Guns        | fists, pistol, SMG, shotgun, rifle; hitscan with falloff, bloom, recoil, headshots, reload, 0.35 s swap, buffered semi-auto press                                                                | `src/game/combat/Arsenal.ts`, `Combat.ts`, `Ballistics.ts`, `CombatFx.ts`                                                      | all owned from boot, ammo never refills, nothing saved; no melee weapons, no thrown weapons, no drive-by (`armed: onFoot`) |
| Aim         | mouse pointer lock, zoom-scaled look; touch: soft pull (8° cone, 55 m) and slow-down toward hostiles only                                                                                        | `src/game/combat/aimAssist.ts`, `Game.aimLook`, `AIM_TUNING`                                                                   | pad gets no assist (`aimLook` returns early unless the pointer is coarse); no auto-fire, no magnetism                      |
| Health      | 100 health, 100 armour (start 50, soaks 66 %), regen to 50 % after 6 s, tea / first-aid / vest pickups, knockout 3.5 s then wake 140 m away with −10 % cash and heat cleared                     | `Combat.ts`, `src/game/features/Pickups.ts`, `src/content/pickups.ts`                                                          | no food to buy, no hospital, no arrest                                                                                     |
| Heat        | 5 levels, points per witnessed crime, search circle and escape timer (3 × faster outside the circle)                                                                                             | `src/game/systems/Heat.ts`, `HEAT_RULES`                                                                                       | the circle is never drawn (`Heat.searchArea` and `escapeProgress` have no reader)                                          |
| Police      | fictional officers on foot, 2–10 by level, flank, strafe, peek, hold fire for bystanders, stay out of zones                                                                                      | `src/game/systems/Police.ts`, `POLICE_BALANCE`                                                                                 | no cars, no roadblocks, no arrest; run speed 4.6 m/s so any car escapes                                                    |
| Crews       | fictional crew squads with bosses, alert / hear / retreat logic                                                                                                                                  | `src/game/systems/Crews.ts`                                                                                                    | only spawned by missions, and Erbil has none                                                                               |
| Driving     | one Rapier raycast car (`saray_sedan`, 9 liveries), 5-speed auto, handbrake drift, anti-flip, chase / far / bonnet / in-car cameras, lamps, auto indicators, skid marks and smoke, reset to road | `src/game/PlayerCar.ts`, `src/engine/physics/Vehicle.ts`, `src/content/vehicles.ts`, `src/engine/render/ChaseCamera.ts`        | no damage, no repair, no paint, no radio; one class                                                                        |
| Car theft   | take a moving sedan or taxi (driver flees, heat if witnessed), two abandoned cars kept                                                                                                           | `Game.carjack`, `TrafficSystem.takeCarNear`                                                                                    | SUVs, pickups and minibuses cannot be entered (`carjackable: m.model === 'sedan'`); every taken car becomes a sedan        |
| Traffic     | lane graph, junction turn plans, U-turns at dead ends, emergency braking for walkers, crash hold and honk                                                                                        | `src/game/systems/TrafficSystem.ts`, `trafficMath.ts`, `src/content/traffic.ts`                                                | no signals, no reaction to the horn, same density at 3 am and 6 pm                                                         |
| People      | adults in 8 outfits, families with children, chats, seats and stools, flee gunfire, hands up when aimed at, falls and flinches; cats and dogs                                                    | `src/game/systems/WalkerCrowd.ts`, `CityLife.ts`, `src/content/pedestrians.ts`                                                 | never speak, never greet; a car that reaches someone passes through them (no contact)                                      |
| Map         | full map, waypoint, GPS route on map and radar, free fast travel anywhere at any time, fly mode                                                                                                  | `src/ui/map/*`, `Game.fastTravel`                                                                                              | no feature icons except places; no search circle                                                                           |
| Side jobs   | taxi shift (fares, tip for speed), kulicha delivery (3 timed drops), from the phone                                                                                                              | `src/game/features/jobDirector.ts`, `Jobs.ts`, `src/content/jobs.ts`                                                           | no races (`races` stat exists, nothing counts it)                                                                          |
| Street life | three "kindness" events (tea from an elder, lost wallet, bread for a neighbour)                                                                                                                  | `streetEventDirector.ts`, `StreetEvents.ts`                                                                                    | quiet zones are stale (see 2.2)                                                                                            |
| Shops       | tailor and barber reusing the studio panels                                                                                                                                                      | `Shops.ts`, `src/content/shops.ts`, `src/ui/features/places/*`                                                                 | the only things money buys                                                                                                 |
| Mini-game   | teahouse dominoes vs an AI, no stake                                                                                                                                                             | `dominoes.ts`, `src/ui/features/dominoes/*`                                                                                    |                                                                                                                            |
| Collecting  | 24 poem pages, 19 milestones, lifetime stats page, photo mode with looks and PNG export                                                                                                          | `PoemPages.ts`, `FeatureLedger.ts`, `photoSession.ts`, `src/content/features.ts`                                               | pages are Slemani's poets; photos are counted but no landmark album                                                        |
| Phone       | messages, contacts, map, camera, progress, jobs                                                                                                                                                  | `src/ui/features/phone/*`                                                                                                      |                                                                                                                            |
| Missions    | runner with talk / goto / car / eliminate / escape steps, checkpoints, retry, staging, companions, voices                                                                                        | `src/game/systems/Missions.ts`, `src/content/missions.ts`                                                                      | switched off: `STORY_AVAILABLE = false` (`src/content/story.ts`)                                                           |
| Interiors   | five room kinds with door markers                                                                                                                                                                | `src/game/world/Interiors.ts`, `src/content/interiors.ts`                                                                      | none in Erbil (`INTERIORS = []`; the door coordinates are still Slemani's)                                                 |
| Time        | 16 / 32 / 48 minute day, sun and moon, lamps, lit windows, freeze-time setting                                                                                                                   | `src/game/world/TimeOfDay*.ts`                                                                                                 | no effect on play; no weather                                                                                              |
| Saving      | cash, XP, finished missions, checkpoint, play time, extras (stats, milestones, found); local profile or Google + D1; backup slot                                                                 | `src/game/state/PlayerProgress.ts`, `Account.ts`, `SaveMigrations.ts`                                                          | position, health, weapons, ammo, car and clock are not saved                                                               |
| Settings    | quality, view, volume, voices, voice volume, sensitivity, day speed, freeze time, story switch, phone graphics, FPS cap                                                                          | `src/game/state/Settings.ts`, `src/ui/screens/SettingsPanel.tsx`                                                               | no invert-Y, hold / toggle, effects volume, left-handed, haptics, reduced violence                                         |
| Input       | keyboard + mouse, standard gamepad, touch (floating stick, look drag, buttons, Fire doubles as a look pad)                                                                                       | `src/engine/input/*`, `src/ui/touch/*`                                                                                         | pad cannot use places, phone or photo mode; landscape only (no portrait handling in CSS)                                   |
| Sound       | procedural engine, horn, skid, rumble, impact, gears, guns, ambience, UI, Sorani voice clips for dialogue                                                                                        | `src/engine/audio/*`                                                                                                           | no footsteps, no music, cash pickup plays the reload sound                                                                 |
| Onboarding  | title, guest-first accounts, character studio, context tips (move, look, sprint, car, map, drive, talk, aim)                                                                                     | `src/ui/onboarding/*`                                                                                                          | free roam gives no first goal                                                                                              |

### 2.1 Where the docs and the code disagree (the code is right)

1. GDD §14 describes one action map in `engine/input/Actions.ts` with contexts. It does not exist: input is three
   readers (`DriveInput`, `FootInput`, `FreeFlyInput`) merged with `padControls` and `virtualControls`.
2. GDD §6.4 lists bat, dagger, grenade, molotov and drive-by. Code has fists and four guns, on foot only.
3. GDD §6.5 describes delayed witness calls, roadblocks, pursuit, a van, a helicopter, an arrest screen and a
   hospital respawn. Code: a crime counts at once if anyone is within 60 m; officers on foot; no arrest; you wake
   up 140 m from where you fell.
4. GDD §6.3 lists ten vehicle classes, damage and radio. Code: one drivable class, four traffic bodies, neither.
5. ADR-015 says traffic signals are a pure function of time. There are no signals.
6. GDD "Mobile" promises a rotate overlay, haptics, a movable button layout and a left-handed swap, and the
   definition of done an installable PWA. None is in the code (no manifest, no service worker, no `vibrate`).
7. `src/ui/onboarding/tips/logic.ts` says "the game has no gamepad play yet". It has (`GamepadInput.ts`); tips and
   the pause-menu controls table simply show keyboard glyphs to pad players.
8. `docs/FEATURE_GAP.md` counts 8 chapters and 5 interiors. True for Slemani, both off in Erbil.
9. `docs/STATE.md` below its top sections, CLAUDE.md's "Must" list and several comments still describe Slemani
   (Great Mosque, Amna Suraka, Salim Street, the Slemani taxi livery).

### 2.2 Half-built or stale things found (worth fixing whatever else is built)

- **Stale quiet zones (culture-relevant).** `EVENT_ZONES` in `src/content/streetEvents.ts` is still
  `great_mosque` and `amna_suraka`, moved to Erbil coordinates by the city offset: one lands about 250 m west of
  the Citadel, the other about 450 m from Parliament in ordinary streets. `StreetEvents.ts` and `Jobs.ts` both use
  this list and not `LANDMARKS`, so an errand or a fare can start at Jalil Khayat Mosque, the cathedral or the
  1 February memorial, and a 300 m dead zone sits on two places that are nothing. Fix in one place: build the list
  from `LANDMARKS` zones (seams commit, section 6).
- **XP is frozen.** `addXp` has one caller, mission completion. In Erbil the level never leaves 1.
- **The arsenal is neither earned nor saved.** `new Arsenal()` owns every weapon with full start ammo; nothing
  sells or drops ammo; a reload of the page refills it.
- **`races` stat** is on the stats page and no feature writes it.
- **The heat circle is real but invisible** (see the Heat row).
- **Continue always restarts at Shar Park** with full health and the default clock.
- **Cash pickup sound** is `audio.reload('in')` (`Combat.step`).
- **Poem pages** honour Slemani's poets in Erbil's streets; pickup and shop ids keep Slemani names
  (`tea_azadi`, `salim_barber`). Content for G, not a code fault.
- **Taxi livery** comment in `src/content/vehicles.ts` asks G about Slemani's taxi colour; Erbil's needs its own
  answer (sources: an official colour code exists; beige, red or white sedans are reported [19]).

## 3. What the genre does, and what it means here

Numbers marked † are starting values proposed here for tuning, not taken from a source.

| Area           | What good games do                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | For this game                                                                                                                          |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Wanted         | One level sends one or two patrol cars that try to arrest; fleeing raises it. From level two they shoot. Level three adds roadblocks and a helicopter. Out of sight, the icons flash, search cones show on the radar, being seen resets the timer, slower flashing means nearly free. Saving does not clear it [1]. An older design used a visible search circle.                                                                                                                                                                                                                                                                                                                                                                            | We already have the circle rule; draw it (G02). Add the missing first step, a stop and a fine (G15), and cars (G14). Skip helicopters. |
| Pursuit AI     | A 2025 talk on a rebuilt police system describes chase cars given different roles, in the spirit of the four ghosts of a maze game: each pursues differently, and blockades are spawned dynamically ahead [14]. A small studio's devlog places roadblocks so they slow the player without boxing in the police, driven by a dispatcher reacting to chase timers [15]. Players notice at once when cars appear in front of them from nowhere.                                                                                                                                                                                                                                                                                                 | Roles (tail, cut-off, blocker), spawn out of view only, a gap in every roadblock (G14).                                                |
| Traffic law    | One period crime game lets the player choose how strict the police are: on the strict setting speeding, red lights and collisions bring a pull-over and a fine, and a speed limiter key avoids tickets [8].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | A fine is the right first consequence for this game's tone (G15). Speed cameras are a cheap follow-up (rank 26).                       |
| Aim assist     | Two parts. Friction slows the stick while a target is near the reticle (pad only: on a mouse it breaks muscle memory). Magnetism moves the hit point toward a target inside a small circle, with a smaller circle that prefers the head; bullets are not curved, hitboxes are not enlarged, and help grows with distance up to the weapon's range then drops [2][3][4].                                                                                                                                                                                                                                                                                                                                                                      | Touch has pull and slow-down; add magnetism 1.2°† and give the pad friction (G16). Hostiles only, as now.                              |
| Touch shooting | Mobile shooters ship a simple mode that fires by itself when the reticle rests on an enemy, with a range limit, and an advanced mode with a separate hip-fire button [7]. Touch guidance: two inputs at a time is the limit; rank actions by frequency; primary under the right thumb, quick actions around it, rare ones along the top; one touch can aim and fire; show controls only when the situation needs them; a joystick threshold can switch walk to sprint; gyro aim is strongest for fine aim; dead zone 5 % in the vendor sample, 10–15 % elsewhere; keep away from edge-gesture strips [5][22]. One platform reports 20 % of its streaming players use touch only, and touch-enabled games are played about twice as much [5]. | Auto-fire option (G16). Our layout already follows the left-move / right-act split and the Fire button already looks while held.       |
| Vehicle damage | The usual ladder: fine, light smoke, dark smoke with power loss, fire, explosion. A popular realism mod sets, on a 1000-point engine, degrading below 800, cascading failure below 260 and failure at 100 [16].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Condition 100 with stages at 60 / 30 / 10 / 0†, no explosion in v1, no deformation (G09).                                              |
| Taxis          | Hail a cab at the kerb, pick any point, see the fare before confirming, ride or skip; the skip costs more (sources disagree whether double or slightly more), and the arrival is still by cab [9].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | A paid ride beside the free map teleport the owner asked for (G20).                                                                    |
| Feel           | Hit stop of a few frames, shake of 50–150 ms that decays, scaled to importance and never on routine actions; a fast-firing gun with shake on every shot is tiring [17].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Recoil kick and hit markers exist. Add sound first (G22); no hit stop for guns.                                                        |
| Side content   | Designers who worked on the largest open worlds now warn about fatigue: too many icons cause paralysis, players stop exploring, the fix is to show less and let activities find the player; collectibles work when collecting uses the core verb [13][23].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Three tasks a day, not thirty icons (G05). Activities that are the city's own verbs: driving the rings, carrying tea, taking photos.   |
| Browser play   | Portals measure load to the first moment of real play; under 100 ms feels instant, a second is fine, at ten seconds players need feedback; initial download caps of 50 MB (20 MB for a mobile front page) and a target under 8 MB on another portal; many small files load slowly [10][11].                                                                                                                                                                                                                                                                                                                                                                                                                                                  | We stream the city and start on the first ring: keep it. Give the first minute a goal (G05) and the phone the whole screen (G07).      |
| Web platform   | The Vibration API works in Chromium on Android; Safari on iOS does not implement it [12].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | Haptics are an Android extra, never a requirement (G07, G19).                                                                          |
| Accessibility  | Basics: remappable or at least simple controls, sensitivity, haptics toggle, large well-spaced touch targets, no information by colour alone, separate volumes, subtitles, saved settings, an interactive tutorial [6].                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Settings pack (G19); every new HUD cue pairs colour with a shape or a word.                                                            |
| Erbil          | Ring roads named by width: 30, 40, 60, 100, 120 Meter Road, a 150 under construction [18]. A 1.5 km cable car joins Shanidar Park and Minaret Park (reported since 2010, not always running) [20]. Qaysari Bazaar sells textiles, jewellery, food and handicrafts, burned in May 2024 and was restored [21].                                                                                                                                                                                                                                                                                                                                                                                                                                 | Ring laps (G11), the cable car (G24), a tea-tray run and fabric errands in the lanes (G18, G17).                                       |

## 4. All candidates, ranked

Now: H have, P partly, M missing. G column: what G must review before it ships. Rows 1–25 have specs (section 5).

| #     | Feature                                                                                                                                                                                                       | Now         | Impact | Effort | Risk   | G                        | Why here                                              |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------- | ------ | ------ | ------ | ------------------------ | ----------------------------------------------------- |
| —     | Weapon wheel with slow motion                                                                                                                                                                                 | in progress | 4      | M      | —      | —                        | Another agent is building it; not specified here      |
| 1     | Street food stalls                                                                                                                                                                                            | M           | 4      | S      | low    | dish names, lines        | First real thing to buy; heals; pure Erbil            |
| 2     | Search circle on radar and map                                                                                                                                                                                | P           | 3      | S      | low    | —                        | The rule exists, the picture does not                 |
| 3     | XP that works in free roam                                                                                                                                                                                    | P           | 3      | S      | low    | —                        | One table; unfreezes levels                           |
| 4     | Resume where you left off                                                                                                                                                                                     | M           | 3      | S      | low    | —                        | Continue stops meaning "start over"                   |
| 5     | Welcome list and Today's list                                                                                                                                                                                 | M           | 5      | S–M    | low    | task wording             | Gives free roam a first goal and a reason to return   |
| 6     | Greetings, barks and reactions                                                                                                                                                                                | M           | 4      | S–M    | low    | every line               | The crowd is silent today; cheapest "alive" win       |
| 7     | Phone screen pass (rotate, fullscreen, install)                                                                                                                                                               | M           | 4      | S–M    | medium | —                        | Phones lose a third of the screen to browser bars     |
| 8     | Landmark photo album                                                                                                                                                                                          | P           | 4      | S–M    | low    | album list               | Pays off the hand-modelled landmarks                  |
| 9     | Vehicle damage and breakdown                                                                                                                                                                                  | M           | 4      | M      | medium | —                        | Crashes cost nothing today                            |
| 10    | Workshop: repair and respray                                                                                                                                                                                  | M           | 4      | S–M    | low    | sign                     | Money sink, heat escape; liveries already exist       |
| 11    | Ring laps and checkpoint runs                                                                                                                                                                                 | M           | 4      | M      | low    | Citadel loop             | Erbil's rings are a race track drawn by the city      |
| 12    | Supply shop and earned arsenal                                                                                                                                                                                | M           | 4      | M      | medium | shop, wording            | Guns become something you work towards                |
| 13    | Homes: buy, rest, lie low                                                                                                                                                                                     | M           | 4      | M      | low    | names                    | The big purchase; a place to start from               |
| 14    | Police cars and roadblocks                                                                                                                                                                                    | M           | 5      | L      | high   | livery                   | Keystone: without it heat ends when you find a car    |
| 15    | Stopped and fined                                                                                                                                                                                             | M           | 3      | S–M    | low    | wording                  | A first level of heat that is not a firefight         |
| 16    | Touch combat v2 and pad assist                                                                                                                                                                                | P           | 4      | M      | medium | —                        | Two thumbs cannot move, look and fire                 |
| 17    | Erbil mission pack 1                                                                                                                                                                                          | M           | 5      | L      | medium | everything               | Keystone content: the runner is built and idle        |
| 18    | Tea-tray run in the bazaar lanes                                                                                                                                                                              | M           | 4      | M      | low    | wording                  | A skill job made for the no-weapon bazaar             |
| 19    | Controls and comfort settings                                                                                                                                                                                 | P           | 3      | S–M    | low    | reduced-violence default | Accessibility basics we lack                          |
| 20    | Taxi rides                                                                                                                                                                                                    | M           | 3      | S–M    | low    | livery, lines            | In-world travel beside the free teleport              |
| 21    | Day and night rhythm                                                                                                                                                                                          | M           | 3      | S–M    | low    | —                        | The clock changes the light and nothing else          |
| 22    | Sound pack 2                                                                                                                                                                                                  | P           | 3      | S–M    | low    | —                        | No footsteps; cash sounds like a reload               |
| 23    | People and cars: knock-downs                                                                                                                                                                                  | M           | 4      | M      | high   | decision first           | Cars pass through people today                        |
| 24    | Cable car ride                                                                                                                                                                                                | M           | 3      | S–M    | low    | —                        | A postcard nobody else has                            |
| 25    | Drivable SUV, pickup and minibus                                                                                                                                                                              | P           | 4      | L      | medium | names                    | Three of four traffic bodies cannot be entered        |
| 26    | Speed cameras on the ring roads                                                                                                                                                                               | M           | 3      | S–M    | low    | wording                  | Real-city flavour and a sink, but it is a penalty     |
| 27    | Erbil interiors: teahouse, flat, shop                                                                                                                                                                         | P           | 4      | M      | medium | —                        | System exists; doors on procedural facades are fiddly |
| 28    | Line taxi / minibus line job                                                                                                                                                                                  | M           | 3      | S–M    | low    | lines                    | Third job kind; best with the minibus from 25         |
| 29    | Street football and penalties at the stadium                                                                                                                                                                  | M           | 3      | M      | medium | no club names            | Fun, but a new mini physics game                      |
| 30    | Street events pack 2 (stranded driver, lost visitor, wedding convoy)                                                                                                                                          | P           | 3      | M      | low    | lines                    | Framework exists; each event is small                 |
| 31    | Car radio with real loops                                                                                                                                                                                     | M           | 4      | M–L    | high   | music                    | Only worth it with good music; see section 7          |
| 32    | Call my car / kept car                                                                                                                                                                                        | M           | 3      | S–M    | low    | —                        | After 10                                              |
| 33    | Gamepad parity (glyphs, menus by pad)                                                                                                                                                                         | P           | 2      | M      | low    | —                        | Few browser players use pads                          |
| 34    | Stall shares: small daily income                                                                                                                                                                              | M           | 2      | S      | low    | —                        | After 13, if money needs another use                  |
| 35    | Dusty day and foggy morning presets                                                                                                                                                                           | M           | 2      | S–M    | low    | —                        | Haze uniforms exist; no particles                     |
| 36    | Ammo and first-aid drops from crews                                                                                                                                                                           | M           | 2      | S      | low    | —                        | After 12 and 17                                       |
| 37    | An Erbil collectible set                                                                                                                                                                                      | P           | 3      | S–M    | low    | content                  | The 24 pages are Slemani's poets                      |
| 38    | Tailor v2: a wardrobe you own                                                                                                                                                                                 | P           | 2      | S      | low    | outfits                  | Small                                                 |
| 39    | Ghost of your best lap, shared best times                                                                                                                                                                     | M           | 3      | M      | medium | —                        | Shared times need a new API: owner approval           |
| 40    | Traffic lights on the rings                                                                                                                                                                                   | M           | 3      | L      | high   | —                        | Jam risk; revisit after 14 and 23                     |
| 41–58 | Deformation, ragdoll, cover, swimming, fuel, stamina, motorbikes, helicopter and van, rain, backgammon, skills, explosives, drive-by, melee weapons, vault and climb, key remapper, portrait play, car tuning | M           | 1–3    | M–XL   | —      | —                        | Not worth it now: reasons in section 7                |

## 5. Specs for the top 25

Prices are in IQD and marked † where they are a first guess. Income today is about 1,000 IQD a minute on a taxi
shift (`JOB_TUNING`: 500 + 750 per km). `host.*` and "module" refer to the seams in section 6.

### G01 · Street food stalls (impact 4, S)

**Now.** Tea pickups are free and float in the air; nothing sells food. **Why.** The first loop closer: earn, eat, heal.

- **Player.** Eight stalls (steam wisp marker, map icon): by Shar Park, outside the bazaar gates, the stadium, the
  parks, the 60 Meter Road. Walk up, use the place, pick one of three: tea 250† (+15 health), samoon with kebab
  2,500† (+50), a plate of dolma 5,000† (full health). 1.2 s of eating, then a line from the seller. At full health
  the seller says so and takes no money. Free tea pickups stay (hospitality is free).
- **Controls.** B · D-pad down · context button. In the panel: arrows or stick and Enter / A, tap on touch.
- **Text** (`food.*`): "Food stall", "Tea", "Samoon and kebab", "Dolma plate", "{{price}} IQD", "Not enough money",
  "You look well fed already", seller thanks (reuse "Noshî gyan", CULTURE B.6 no. 35), "Closed, back at 7" (G21).
- **Content.** `src/content/food.ts`: `FoodItemSchema {id, nameKey, price, health}`, `FoodStallSchema {id, lat, lon}`.
- **Code.** Module `src/game/features/modules/food.ts` (ring and reach copied from `Shops.ts`, placement through
  `placement.ts` / `walkSnap.ts`), panel `src/ui/features/food/`, `host.spend`, `host.heal`, `host.sound('coin')`.
- **Save.** Stat `meals`. Milestone "First kebab".
- **Checks.** At a stall with 3,000 IQD and 40 health: buying kebab leaves 500 and 90; a second one is refused for
  money; at 100 health nothing is charged; no stall within 80 m of a sacred or memorial zone.
  **Unit:** `buyFood(cash, health, item)` covers the three refusals and the cap at max health.
- **G.** Dish names, seller lines, stall positions. No real restaurant names; sellers are dignified adults.
- **Depends.** Seams. Skipped: a "well fed" regen buff (needs `Combat`); add if eating feels flat.

### G02 · Search circle on radar and map (impact 3, S)

**Now.** `Heat` keeps a last-seen point, a radius per level (120–340 m) and runs the escape timer three times
faster outside it. None of this is drawn; the HUD only says "searching".

- **Player.** When the police lose sight, a pomegranate-red ring appears on the radar and the map around where they
  last saw you; the heat meter's rim empties as the search runs out, faster once you are outside the ring. A
  one-time tip: "Leave the circle".
- **Controls.** None.
- **Text.** `hud.searchHint` "They lost you. Leave the circle."
- **Code.** `liveHeat = {x, z, radius, progress, searching}` beside `liveBlips` in `src/game/state/GameStore.ts`,
  written in `Game.publish`; drawn by a `drawSearchArea` in `src/ui/map/drawMap.ts` through the map overlay hook;
  rim in `HeatMeter` (`src/ui/hud/CombatHud.tsx`). Ring and rim use shape and motion, not colour alone.
- **Checks.** Probe heat 2, break line of sight: `data-searching="true"` on the radar and a ring of the right
  radius in pixels; walking out of it empties the rim three times faster; seen again, the ring goes.
  **Unit:** world radius to radar pixels at two zoom levels, clamped at the rim.
- **Depends.** Weapon wheel landed (`GameStore.ts`, `CombatHud.tsx` are in its hands now).

### G03 · XP that works in free roam (impact 3, S)

**Now.** Only `Game.completeMission` calls `addXp`. Level 1 forever in Erbil.

- **Player.** Everything the city thanks you for gives XP: a fare 15†, a delivery drop 10†, a street errand 20†, a
  list task 20†, a lap medal 30 / 50 / 80†, an album stamp 25†, a dominoes win 15†. Levels open things: workshop
  paints (3), SMG (3), shotgun (5), rifle (8), second and third flat (6, 10), and add 2 % to job pay per level up
  to 20 %†. The existing level toast announces each.
- **Code.** One table, `XP_PER_STAT` and `LEVEL_PERKS` in `src/content/progression.ts`; `FeatureHub.record` already
  sees every event, so it awards there and nowhere else; `host.addXp`.
- **Save.** Existing `Progress.xp`.
- **Checks.** A paid fare moves the XP bar; crossing a threshold shows the toast; pay at level 6 is 10 % higher.
  **Unit:** `xpFor(stat, amount)`, `perksAt(level)`, pay multiplier capped.
- **G.** Nothing rewards harm to people (same rule as milestones).
- **Depends.** Seams.

### G04 · Resume where you left off (impact 3, S)

**Now.** Position, health, clock and car are not saved; Continue starts at Shar Park.

- **Player.** Continue puts you where you stopped, on foot or beside your car, at the same hour, with the health
  you had. Never wanted, never knocked out, never inside a room that no longer exists.
- **Code.** `src/game/state/ResumePoint.ts`: zod `{x, z, yaw, mode, hour, health, armor, livery?}` in
  `localStorage` under the profile id, written with every save and on `pagehide`; read by the `startPoint` hook.
  Local only on purpose: the server schema stays as it is (ponytail: move it into `ProgressSchema` when
  cross-device continue matters).
- **Checks.** Walk 200 m, reload, Continue: within 15 m of the spot, clock within a minute. A point outside the
  city bounds or a corrupt entry falls back to Shar Park. **Unit:** parse / reject / clamp cases.
- **Depends.** Seams. G13 can override it ("start at home").

### G05 · Welcome list and Today's list (impact 5, S–M)

**Now.** Tips teach keys; nothing says what to do. **Why.** A short list is the standard answer to "what now?" and
to "why come back tomorrow?", and it makes every other feature discoverable without more map icons.

- **Player.** New profile: a chip under the heat meter, "Welcome to Hewlêr 0/6": take a glass of tea, get in a
  car, set a waypoint on the map, eat something, photograph the Citadel, finish one fare or delivery. Each row has
  "Show me" (sets the GPS to the nearest right place). All six: 3,000† and a milestone. After that, three tasks a
  day from a pool ("Drive 5 km", "Two fares", "Win at dominoes", "Photo of today's landmark", "Help a neighbour",
  "A lap under silver", "Three teas", "Greet five people"), 500–1,500† each, 2,000† for all three, and a count of
  days in a row. A broken run is never scolded. New tasks at local midnight; works offline.
- **Controls.** J · D-pad left · tap the chip, to open and close. (Skipped: a "List" app in the phone; the chip is
  always on screen.)
- **Text** (`list.*`): titles, one line per task (about 20), "Show me", "Done", "All done for today", "{{n}} days in
  a row".
- **Content.** `src/content/dayList.ts`: `TaskSchema {id, stat, amount, reward, showMe?, requires?}`; `requires`
  hides tasks whose feature is not built yet.
- **Code.** Pure `src/game/features/dayList.ts` (`pickTasks(day, seed, pool)`, progress = stat now minus stat at
  day start), module `modules/dayList.ts`, chip and sheet in `src/ui/features/list/`. At 375 px the chip is an icon
  with a count; the sheet is a full-width bottom sheet.
- **Save.** Stats `d_day`, `d_b0`–`d_b2` (baselines), `d_done` (bits), `d_streak`, `welcome` (bits): 7 keys.
- **Checks.** Fresh profile shows six rows; a tea ticks row one within a second; after six, the reward and three
  tasks; system date + 1 gives new tasks and keeps the streak; + 2 resets it without a message.
  **Unit:** same day and seed give the same three, no repeats, deltas complete a task, rollover and streak rules.
- **G.** Wording. No task rewards violence.
- **Depends.** Seams. Better with G01, G06, G08, G11 (their tasks join the pool when present).

### G06 · Greetings, barks and reactions (impact 4, S–M)

**Now.** People dodge, flee, chat with each other and raise their hands, in silence. `docs/sweep/npc.md` lists
greetings as not done; CULTURE B.6 already holds 38 draft lines.

- **Player.** Walking past someone within 2.5 m: now and then a short bubble over their head ("Slaw!", "Choni?",
  "Êware bash" in the evening; an elder: "Chayek?"). Press interact near an adult with nothing else in reach to
  greet: they stop, turn, answer; that is the game's first verb toward a stranger that is not harm. Sprint into
  someone or pass them in a car within 1.5 m above 20 km/h: "Agadar be!", "Hêwash!". Horn within 15 m: heads turn,
  people on the road step off sooner. A drawn gun: nobody talks. Inside sacred zones: greetings only, never shouts.
- **Controls.** F / E · Y · context button "Slaw" (lowest priority, after talk, door, car).
- **Text.** New namespace `barks` (CULTURE §10.5): greetings by time of day, replies, near-miss and horn lines,
  each tagged by who may say it (elder, adult, child; children only greet).
- **Content.** `src/content/barks.ts`: `{id, kind, hours?, who}` and cooldowns (global 20–40 s†, once per person).
- **Code.** `WalkerCrowd` pushes `{index, kind}` into an 8-slot ring where it already detects a close pass, a bump
  and a car threat; `modules/barks.ts` picks a line and feeds `src/ui/features/barks/` (three pooled DOM bubbles
  placed each frame from `standingAt(index)`, no React per frame); greet through the `interact` hook and
  `chatWith`. Voice later through `Speech` for lines that have clips.
- **Save.** Stat `greetings`.
- **Checks.** Two minutes in Shar Park give at least two bubbles, never overlapping; a 40 km/h pass gives a shout;
  none inside the Jalil Khayat zone. **Unit:** `pickBark(kind, hour, who, rnd)` never returns a shout for a child
  or in a sacred zone; cooldown gate.
- **G.** Every line, in all three languages. Mild, about driving, never religious, ethnic or about women.
- **Depends.** Seams; `WalkerCrowd.ts` belongs to the city-life package.

### G07 · Phone screen pass: rotate, fullscreen, install (impact 4, S–M)

**Now.** The CSS has only `max-height` / `max-width` queries; the e2e phone is 915 × 412 landscape; there is no
manifest, service worker, wake lock or vibration. In a phone browser the bars eat a third of a landscape screen.

- **Player.** Menus, studio, phone, map and every panel work upright at 375 px. When play starts on an upright
  phone, a card says "Turn your phone sideways" and the game waits (`Loop.hold`). A fullscreen button in the top
  bar where the browser allows it (it also asks for landscape lock). "Install" in the pause menu where the browser
  offers it; on iPhones a line explains Add to Home Screen. The screen stays awake while playing. Short buzzes on
  Android for a hit taken, a crash, a pickup (off in settings).
- **Text** (`screen.*`): "Turn your phone sideways to play", "Fullscreen", "Install the game", "On iPhone: Share,
  then Add to Home Screen".
- **Code.** `public/manifest.webmanifest` (display fullscreen, orientation landscape), a small service worker for
  the hashed app shell only (never `/api`, never city chunks: the HTTP cache keeps those), registration in
  `src/main.tsx` for production, `src/ui/screens/RotateCard.tsx`, a button in `src/ui/hud/TopBar.tsx`, portrait
  rules in `src/ui/styles/global.css`, `src/engine/input/haptics.ts` (no-op without `navigator.vibrate`), a
  `mobile-portrait` 375 × 667 project in `playwright.config.ts`. Needs an ADR (new moving part: cache versions).
- **Checks.** 375 × 667: title and studio have no sideways scroll and targets ≥ 48 px; starting play shows the card
  and the clock does not advance; at 667 × 375 the card is gone and no HUD buttons overlap (extend
  `tests/e2e/hudLayout.spec.ts`); a new build replaces the cached shell on the next load.
  **Unit:** `needsRotate(width, height, coarse)`.
- **Depends.** Nothing. Skipped: playing upright (section 7).

### G08 · Landmark photo album (impact 4, S–M)

**Now.** Photo mode counts photos. `src/content/photoSpots.ts` has 22 camera poses used for screenshots only.
**Why.** A dozen landmarks are being modelled by hand; nothing in the game asks the player to go and look.

- **Player.** Take a photo with a landmark in frame and near enough: a stamp card ("Citadel, 3 of 14"), XP, and
  the album page fills in. Missing ones are silhouettes with "Show on map".
- **Controls.** Photo mode as today (P, pause menu, phone camera).
- **Text** (`album.*`): "Hewlêr album", "Added to your album", "{{n}} of {{total}}", "Show on map"; names reuse
  `place.*`.
- **Content.** `src/content/album.ts`: `{id, place, minM, maxM}` for about 14 places (Citadel, Qaysari gates,
  Minaret, Jalil Khayat from outside, Sami Abdulrahman lakes, Shanidar and its cable car, the stadium, the neutral
  malls and towers).
- **Code.** Pure `src/game/features/photoAlbum.ts`: `inShot(camera, fov, list)` = within distance and inside 80 % of
  the view cone (ponytail: no occlusion test, so a photo through a wall counts; add a ray if players abuse it);
  called from the `onPhoto` hook; `hub.markFound('photo:<id>')`; album section in
  `src/ui/features/progress/ProgressTab.tsx`.
- **Save.** `found` keys `photo:<id>` (≤ 20). Milestones at 1, 7, all.
- **Checks.** `goToSpot` at the Citadel pose, capture: stamp and count 1; again: no second stamp; facing away: none.
  **Unit:** ahead at 200 m counts; behind, too far or too near does not; roll does not matter.
- **G.** The list (is Parliament in or out? default out), respectful naming of sacred places, exteriors only.
- **Depends.** Seams. Follows the landmark agent's place ids, read-only.

### G09 · Vehicle damage and breakdown (impact 4, M)

**Now.** `Vehicle.state.impact` drives the camera shake and a sound. The car is indestructible.

- **Player.** A wrench gauge of four segments by the speedometer. Hits above about 11 km/h cost condition, growing
  with the square of the speed lost (about −8 at 30 km/h, −50 at 60, a write-off head-on at 90)†. Below 60: grey
  wisps, top speed −10 %. Below 30: dark smoke, a third less pull, a sputter. Below 10: hazards on, 25 km/h. At 0
  the engine dies and the car rolls to a stop. No explosion. A hard crash also hurts the driver (never below 5
  health). Once per car, standing at the bonnet and holding interact for 4 s brings it back to 35: enough to limp
  to a workshop. Taken cars start between 70 and 100.
- **Controls.** Hold F / E · hold Y · hold the context button, at the bonnet of a stopped car.
- **Text** (`car.*`): "Engine failing", "The car is done", "Hold to patch it up", "Patched. Find a workshop."
- **Content.** `src/content/vehicleDamage.ts`: threshold, curve, stage limits and scales, driver injury, patch rule.
- **Code.** Pure `src/game/vehicles/carCondition.ts`; `PlayerCar` owns the value and a pooled smoke emitter (reuse
  the `TyreFx` puff pool); `Vehicle` takes `powerScale` and `speedCap` in its input; the gauge in
  `src/ui/hud/Speedometer.tsx`; a `carCondition` field in the store; sputter in `Sfx`.
- **Save.** In the resume point (G04).
- **Budget.** Smoke ≤ 24 sprites, one draw call, nothing above condition 60.
- **Checks.** A wall at 60 km/h takes 30–60; smoke shows; top speed falls; at 0 throttle does nothing; the patch
  works once. **Unit:** curve is zero under the threshold and monotonic; stage edges; scales; patch clamps.
- **Depends.** Vehicles package owns `PlayerCar.ts` and `Vehicle.ts`. Feeds G10, G14, G23.

### G10 · Workshop: repair and respray (impact 4, S–M)

**Now.** `saray_sedan` has nine liveries and no way to choose one. Nothing repairs a car.

- **Player.** Two mechanic's yards in garage streets (map icon). Drive onto the marked bay, stop, use the place:
  Repair, 60† per point missing (at least 1,000); Respray, eight colours, 3,000†, previewed on the car while you
  browse. While wanted and unseen (the search is running), a respray costs double and clears the heat: new paint,
  nobody knows the car. Seen: the mechanic refuses.
- **Controls.** B · D-pad down · context button; the panel as G01. The car is held while it is open.
- **Text** (`workshop.*`): "Car workshop", "Repair", "Respray", colour names, "They can see you. Not now.",
  "Good as new".
- **Content.** `src/content/workshop.ts`: spots, prices, which liveries are sold (never `taxi`), level gate (G03).
- **Code.** Module `modules/workshop.ts`, panel `src/ui/features/workshop/`, `PlayerCar.setLivery`,
  `host.car()` (`condition`, `repair()`, `setLivery()`, `stopped`), `host.clearHeatIfUnseen()`.
- **Save.** Livery in the resume point; stats `repairs`, `resprays`.
- **Checks.** Condition 40: repair costs 3,600 and stops the smoke; maroon changes the body colour; heat 2 unseen
  goes to 0 after a respray; seen, the button is disabled with the reason. **Unit:** price function, refusal when
  seen, taxi excluded.
- **G.** Generic sign, no brands, yard positions.
- **Depends.** G09 for repair (respray alone works without it).

### G11 · Ring laps and checkpoint runs (impact 4, M)

**Now.** No races; the `races` stat waits. **Why.** Erbil's plan is rings around the Citadel [18]: the city drew
the track.

- **Player.** Start gates (a banner arch in kilim colours, map icon) for: the Citadel loop, a lap of the 30 Meter
  Road, a lap of the 60 Meter Road, the 100 Meter Road as an endurance lap, two sprints (stadium to Shanidar; park
  to park), and one run on foot. Stop in the gate, use it, 3-2-1. The next checkpoint is a bright pillar of light,
  the one after a dim one; pass within 14 m. A split shows against your best at each. Reset puts you at the last
  checkpoint with +5 s. Traffic stays: it is the lap. Heat ends the run. Bronze, silver and gold times pay
  1,500 / 3,000 / 6,000† the first time each.
- **Controls.** B · D-pad down · context button to start; R · D-pad up · the reset button, as today.
- **Text** (`lap.*`): route names, "Ready", "Go", "Checkpoint {{n}} of {{total}}", "Missed a gate", "Best",
  "Bronze / Silver / Gold", "Lap ended: police".
- **Content.** `src/content/races.ts`: per route `{id, onFoot, anchors: lat/lon[], medals: [s, s, s]}`; 8–12
  anchors a route, the GPS line between them comes from the existing route planner through `setWaypoint`.
- **Code.** Pure `src/game/features/raceDirector.ts`; module `modules/races.ts` (gate, instanced pillars for the
  next two checkpoints only); chip and result card in `src/ui/features/races/`.
- **Save.** Stats `races` (existing) and per route `lap_<id>_cs` (best, centiseconds) and `lap_<id>_m` (medal 0–3):
  14 keys for 7 routes.
- **Checks.** A probe drive through the anchors finishes the Citadel loop with a medal and a stored best; a slower
  run leaves it; skipping a pillar does not count; heat 1 ends it. **Unit:** order enforced, penalty added, medal
  edges, best only improves.
- **G.** Is a timed lap around the foot of the Citadel acceptable? Its gate stands inside the Citadel's zone.
- **Depends.** Seams. G03 for XP, G09 makes clean laps matter.

### G12 · Supply shop and earned arsenal (impact 4, M)

**Now.** Free roam starts with four guns and full ammo; nothing refills it; nothing is saved.

- **Player.** A new profile starts with fists and a pistol. Two fictional outdoor-supply shops (map icon) sell the
  SMG 25,000†, shotgun 35,000†, rifle 50,000† (levels 3, 5, 8 with G03), magazines 300–800†, a vest 5,000†, first
  aid 2,000†. What you own and the rounds you carry survive a reload. Existing players keep everything they had.
- **Controls.** B · D-pad down · context button; panel as G01. Weapons stay holstered inside.
- **Text** (`supply.*`): "Outdoor supply", item names (reuse `weapon.*`), "Level {{n}} needed", "Full", "Owned".
- **Content.** `src/content/armoury.ts`: spots, prices, level gates, minimum distance from sacred places, schools
  and memorials (300 m).
- **Code.** `Arsenal` gains `grant(id)` and an owned list from the save (the constructor already takes one);
  `host.weapons()`; module `modules/armoury.ts`; panel `src/ui/features/armoury/`. The weapon wheel must list
  owned weapons only.
- **Save.** `found` keys `weapon:<id>`; stats `ammo_<id>` (reserve, written on purchase and with each save); a
  profile with play time and no weapon keys is granted all four once (nobody loses guns).
- **Checks.** New profile: two slots; buying the SMG adds slot 2 and survives a reload; ammo stops at
  `maxReserve` and charges only for what fits. **Unit:** gates, funds, partial fill, grandfather rule, round trip.
- **G.** Shop name and sign, positions, and the open question in STATE about reduced violence.
- **Depends.** Weapon wheel landed; combat package owns `Arsenal.ts` and `Combat.ts`.

### G13 · Homes: buy, rest, lie low (impact 4, M)

**Now.** No property, no place that is yours, nothing large to save for.

- **Player.** Three flats for sale (map icon): a room near the bazaar 90,000†, a flat off the 60 Meter Road
  250,000† (level 6), a tower flat 600,000† (level 10). At the door: view and buy. At your own door: Rest until
  morning (07:00) or evening (19:00): the clock moves, health is full, the game saves. Lie low: while wanted and
  unseen, the heat is gone after a three-second fade. Start here: Continue begins at this door instead of the
  resume point. No interior in v1; with row 27 the door leads into the existing apartment room.
- **Controls.** B · D-pad down · context button; panel as G01.
- **Text** (`home.*`): "For sale", "Buy for {{price}} IQD", "Your home", "Rest until morning / evening", "Lie low",
  "They are watching the door", "Start from here".
- **Content.** `src/content/homes.ts`: `{id, nameKey, lat, lon, price, level}`.
- **Code.** Module `modules/homes.ts`, panel `src/ui/features/home/`, `host.setHour`, `host.clearHeatIfUnseen`,
  `host.saveNow`, the `startPoint` hook, map blips.
- **Save.** `found` keys `home:<id>`; stats `homeStart` (index + 1, 0 = off) and `nights`.
- **Checks.** Buying turns the icon into a home; Rest sets 07:00, health 100 and the sync chip to saved; heat 2
  unseen clears, seen is refused with the reason; "Start here" survives a save round trip.
  **Unit:** buy rules, lie-low rule, rest result. **Economy test:** minutes of taxi work to afford each price stay
  inside stated bounds (CLAUDE.md lists economy among the maths to test).
- **G.** Neutral building names.
- **Depends.** G04 (shares the start-point code), G03 for the level gates.

### G14 · Police cars and roadblocks (impact 5, L, keystone)

**Now.** Officers run at 4.6 m/s and spawn 45–85 m away on foot. In a car the escape timer (10–36 s) is the only
thing between the player and a clean record. Pillar 3 of the GDD ("cause trouble, heat, escape") has no middle.

- **Player.** Wanted and in a car (or far from any officer): patrol cars come, 1 at level one up to 4 at level
  five†. They arrive from out of view, sirens on, and take roles: a tail follows your road, a cut-off heads for
  the junction ahead of you, and from level three two blockers park across an arterial 250–400 m ahead, always
  leaving a gap a car wide. Traffic pulls right for the siren. Stop near them and officers get out (then G15 or
  the existing firefight). A patrol car that can see you within 90 m counts as "seen", so the timer runs only once
  you break their line: corners, lanes, the bazaar edge. Ramming one is assault on an officer. They never enter a
  sacred or memorial zone; they wait at its edge.
- **Controls.** None new.
- **Text.** `hud.policeNear` (radar label for screen readers), tip "Break their line of sight".
- **Content.** `src/content/policeCars.ts`: cars per level, spawn band 180–260 m†, pursuit speed
  `min(player × 1.08 + 3, 42) m/s`†, acceleration 6 and braking 10 m/s²†, roadblock distance and gap, re-board
  time 4 s†, sight range.
- **Code.** New `src/game/systems/PoliceCars.ts` and pure `policeCarMath.ts` (role by heat, spawn pick, speed,
  roadblock placement), owned by `PoliceSystem` so `Combat` is untouched; kinematic on the lane graph with
  `TrafficSystem`'s lane maths and crash test (cars are boxes the player's Rapier car hits, as traffic is today);
  greedy choice of the next edge toward the player's position two seconds ahead (ponytail: no path search, so a
  car can circle in a dead-end grid; move the route search out of `src/ui/map/RouteGraph.ts` if that shows);
  light bar variant in `createTrafficVehicleGeometry.ts`; two-tone siren in `Sfx`; chevrons on the radar. ADR.
- **Budget.** ≤ 6 cars, each one instance in a traffic batch plus one batch for light bars; < 0.15 ms a step.
  Spawns only on loaded lane edges.
- **Checks.** Heat 2 on the 60 Meter Road: a car behind within 12 s that stays within 80 m for 20 s at 60 km/h; a
  side street and the escape time clear the heat; at heat 3 a two-car block with a drivable gap; no patrol car
  inside the Citadel or mosque zones, ever. **Unit:** roles by level, no spawn in view or in a zone or within
  120 m, speed cap, the gap, all gone at heat 0.
- **G.** Livery (teal with an orange stripe, to match `POLICE_LOOK`; nothing like a real force), light colours.
- **Depends.** G02; better with G09 and G15. Risk high: streaming edges, jams behind a block.

### G15 · Stopped and fined (impact 3, S–M)

**Now.** Level one already means officers running in and shooting. There is no outcome but flight or a fight.

- **Player.** At level one officers approach with guns down: "Stop!". Stand still, unarmed, within 3 m for 2 s (in
  a car with G14: stop and stay in it): a card, "Stopped. Fine paid", 5 % of your cash between 1,000 and 25,000†,
  the heat is gone, you keep everything. Run for 8 s or draw a gun and it is level two, as today.
- **Controls.** None: it is what you do not do.
- **Text.** `hud.fined`, `hud.finedSub` ("{{amount}} IQD"), officer line `police.stop`. Not the genre's word:
  G picks the Sorani (CULTURE open question 9).
- **Content.** `src/content/arrest.ts`.
- **Code.** A no-fire "approach" state in `Police.ts`, pure `arrestProgress(dt, armed, speed, distance)`; `Combat`
  charges and clears on the police event (one hook, owned by the combat package); card in `CombatHud.tsx`.
- **Checks.** Heat 1, standing: officers arrive, card, cash down by the fine, heat 0. Firing instead: heat 2.
  **Unit:** progress builds only while every condition holds; fine clamp; escalation.
- **G.** Wording and the officer's manner (polite).
- **Depends.** Nothing. Pairs with G14.

### G16 · Touch combat v2 and pad assist (impact 4, M)

**Now.** Touch: pull 3/s inside 8° and 55 m, slow-down to 0.45 inside 3°. Pad: nothing. Firing needs the right
thumb on Fire, which also has to look.

- **Player.** Auto fire (setting, on by default on touch): when a hostile rests inside 1.6°† of the reticle, in
  80 % of the weapon's range and in sight for 0.18 s†, the gun fires and stops 0.1 s after they leave. Magnetism
  (touch and pad): a shot within 1.2°† of a hostile's chest lands on them; no curved bullets, no bigger hitboxes,
  help grows with distance to the weapon's falloff start then fades [2]. Pad: friction 0.6† inside 3° and a pull of
  1.5/s†. Pressing Aim with a hostile within 12° eases the camera onto them once, in 0.15 s. Assist: off / low /
  normal in settings. Never toward civilians, children, animals; nothing fires in a no-weapon zone (as today).
- **Controls.** Existing. The Fire button shows a small "A" while auto fire holds the trigger.
- **Text.** `settings.autoFire`, `settings.aimAssist`, `settings.aimAssistOff / Low / Normal`, `touch.auto`.
- **Content.** `AIM_TUNING` in `src/content/combat.ts`.
- **Code.** `src/game/combat/aimAssist.ts` gains pure `magnetise(dir, targets, cone)` and `autoFire(state, dt,
onTarget)`; `Combat.fire` applies the nudge; `Game.aimLook` stops returning early for pads (last input device
  from `useInputDevice`); indicator in `FootControls.tsx`.
- **Checks.** Phone project, crew 20 m ahead and 1° off: shots start within 0.3 s untouched and land; a civilian
  in the cone: nothing. **Unit:** never past the cone, never a non-hostile, dwell and release times, snap target.
- **Depends.** Weapon wheel landed; settings keys from G19.

### G17 · Erbil mission pack 1, "A day in Hewlêr" (impact 5, L, keystone content)

**Now.** `STORY_AVAILABLE = false`. The runner, crews, checkpoints, retry, staging, companions and voices are
built, tested and idle. The eight Slemani chapters cannot be moved: their places are Slemani's.

- **Player.** Six short jobs (3–6 minutes) from three people, the first three without a weapon.
  1. _First glass_: walk with the tea seller from Shar Park to his stall under the Citadel wall; learn to greet,
     drink, read the list.
  2. _Thread and silk_: carry three bolts of cloth through the Qaysari lanes to three stalls before closing
     (timer; the bazaar is weapon-free, so it is pure way-finding in the hand-modelled lanes).
  3. _Late for the match_: drive a family to the stadium before kick-off.
  4. _The borrowed taxi_: the dispatcher's cab was taken; find it in a yard off the 100 Meter Road, deal with three
     of the crew, bring it back.
  5. _Collectors_: the crew leans on stalls outside the bazaar; chase four of them off, then lose the police.
  6. _Newroz lights_: carry wood and torches to the fire in a park; stop saboteurs in the approach streets (2 + 3);
     end by the fire with everyone (the `staging` mechanism and `Bonfire` exist). No fight at the celebration.
- **People** (fictional; names for G): an elder tea seller in rank u choxa with the red-and-white jamana CULTURE
  B.1 gives to Erbil; a woman who owns a fabric stall, sharp and respected; a taxi dispatcher at Shar Park; a
  fictional crew with its own name and colours (not the Slemani story's).
- **Controls.** Existing.
- **Text.** About 120 keys (titles, objectives, dialogue) in a `missions` namespace, three languages.
- **Content.** An Erbil list in `src/content/missions.ts` with the existing `MissionSchema` and step kinds
  (talk, goto, car, eliminate, escape, timers, carry); giver positions and looks; `src/content/story.ts` turns on.
- **Code.** None expected. The unit test that keeps fights away from sacred places must read `LANDMARKS` zones.
- **Checks.** `tests/unit/missions.test.ts` green for the new list; each job played start to finish in a browser
  (STATE notes the Slemani chapters 3–8 never were); `tests/e2e/story.spec.ts` runs job 1.
- **G.** Everything: names, crew, every line, the Newroz site. No parties, forces, living people; no fight within
  250 m of a sacred or memorial zone.
- **Depends.** Nothing technical. Blocked only by review time, so the writing can start at once.

### G18 · Tea-tray run in the bazaar lanes (impact 4, M)

**Why.** The bazaar is a no-weapon zone with 26 walkable lanes and a crowd. It needs play made for it.

- **Player.** Start at the bazaar tea spot (Jobs app or the place). Carry a tray of six glasses to three to five
  stalls against a clock. A sway bar: walking is safe; sprinting, jumping, turning faster than 180°/s† or brushing
  a person at speed fills it; full, a glass goes. No glasses, no pay, a joke from the teahouse owner. 250† a glass
  served, a tip for a full tray and for time.
- **Controls.** Movement only. Sprint is the temptation.
- **Text** (`tray.*`): "Tea run", "Glasses {{n}}/6", "Steady!", "Spilled", "All delivered", "Start again?".
- **Content.** `JobKind` gains `teaTray` in `src/content/jobs.ts` with sway tunables and pay.
- **Code.** Pure `traySway(speed, turnRate, bump, dt)` and a `stepTray` in `jobDirector.ts`; tray mesh following
  the player in `Jobs.ts`; sway bar (bar plus shake, not colour alone) in `JobChip.tsx`; `FeatureWorld` gains
  `speed` and `yaw`.
- **Save.** Stats `teaRuns`, `glasses`.
- **Checks.** A calm probe walk delivers six; three seconds of sprint spills at least one.
  **Unit:** 60 s at 2 m/s never spills; sprint plus turns spill within 1.5 s; pay table.
- **G.** Wording; generic stall names.
- **Depends.** The bazaar model and its walk paths (present).

### G19 · Controls and comfort settings (impact 3, S–M)

**Now.** Fourteen settings; none of the accessibility basics in [6] beyond sensitivity and saved settings.

- **Player.** New options: invert look; aim, crouch and sprint as hold or toggle; separate volumes for effects and
  ambience (buses exist); aim assist and auto fire (G16); haptics (Android); left-handed touch (stick and buttons
  swap sides, as CULTURE §10.5 asks); larger text for dialogue and objectives; reduced violence (people who are
  hit go down and get up again; default for G to decide, STATE has the open question).
- **Text.** `settings.*` for each, with one-line hints.
- **Code.** `src/game/state/Settings.ts` (new keys default safely for old saves), a "Comfort" block in
  `src/ui/screens/SettingsPanel.tsx`, invert and the left-handed split in `FreeFlyInput.ts`, a pure `latch(mode,
pressed, held)`, a CSS class that mirrors `.foot-controls` and `.drive-controls`, bus volumes in
  `Game.applySettings`. Skipped: a key remapper (section 7).
- **Checks.** Invert flips the pitch sign; left-handed at 667 × 375 has no overlap; effects at 0 silence a gunshot
  but not a voice line. **Unit:** old settings object loads with defaults; latch state machine.
- **G.** The reduced-violence default.
- **Depends.** Nothing.

### G20 · Taxi rides (impact 3, S–M)

**Now.** Fast travel from the map is free and instant, by the owner's choice (STATE, 2026-11-08). It stays.

- **Player.** By a taxi in traffic or at one of three ranks: "Taxi". The map opens to pick a place or a point,
  shows the fare (the job's own formula: 500 + 750 per km, so 3 km is 2,750), and on confirm a short fade with
  "Bo kwê?" and you step out at the kerb there, the clock moved on by the drive. Wanted: the driver waves you off.
  Holding interact for 0.6 s still takes the car.
- **Controls.** F / E · Y · context button; hold for the old behaviour.
- **Text** (`taxi.*`): "Taxi", "Where to?", "Fare {{price}} IQD", "Not with the police after you", arrival line.
- **Code.** Module `modules/taxiRide.ts` through the `prompt` and `interact` hooks, a `taxiNear()` on
  `TrafficSystem`, a pick mode in `src/ui/map/WorldMap.tsx`, `host.spend`, the existing `fastTravel`.
- **Checks.** Heat 0 by a taxi: prompt reads Taxi; choosing the stadium costs the fare and lands within 40 m of
  it; heat 1: refusal. **Unit:** fare and time for a distance; refusal order.
- **G.** Erbil's taxi colour (the livery is still the unverified Slemani placeholder), driver lines.
- **Depends.** Seams. Skipped: watching the ride.

### G21 · Day and night rhythm (impact 3, S–M)

**Now.** The same crowd at 03:00 and 18:00.

- **Player.** The bazaar and old streets fill in late morning and again in the evening and empty after midnight;
  parks belong to families from 17:00 to 22:00; stalls, workshop and supply shop close from midnight to 07:00
  ("Closed, back at 7"); the teahouse stays open late; a night taxi costs a quarter more; fewer witnesses at
  night follow by themselves.
- **Content.** `src/content/rhythm.ts`: 24 values per kind of place for people, opening hours per feature.
- **Code.** `CityLife` multiplies its spawn target by the curve at the focus point; `isOpen(kind, hour)` used by
  G01, G10, G12; `FeatureWorld.hour`. Traffic by hour is one setter for the law package when it is in that file.
- **Checks.** 03:00 at Shar Park: at most a fifth of the 18:00 head count after 30 s; a stall shows Closed.
  **Unit:** interpolation, wrap from 23 to 0, floor of 0.05, opening table.
- **G.** Prayer times, Fridays and Ramadan are deliberately not simulated.
- **Depends.** Nothing.

### G22 · Sound pack 2 (impact 3, S–M)

**Now.** Everything is synthesised (no files). There are no footsteps; cash plays the reload click.

- **Player.** Footsteps that follow the gait and the ground (pavement, asphalt, grass, indoors), quieter crouched;
  a coin sound for pay and cash; a sip; a chime for a checkpoint, a medal, a task; a clink and a spill (G18); a
  sputter (G09); a siren (G14).
- **Code.** Short patches in `src/engine/audio/Sfx.ts`; pure `footstepInterval(speed)` in `mapping.ts`; a footfall
  event from `footAnimator.ts`; `host.sound(kind)`.
- **Budget.** ≤ 6 short voices at once.
- **Checks.** At run speed an audio probe counts a step at least every 0.6 s and none standing still; paying at a
  stall plays the coin. **Unit:** interval is monotonic and clamped; every ground class maps to a patch.
- **Depends.** Nothing.

### G23 · People and cars: knock-downs (impact 4, M, needs G's decision first)

**Now.** People dodge the player's car; when they cannot, the car passes through them.

- **Proposal.** An adult hit above 15 km/h falls (the existing fall animations) and, by default, gets up after a
  few seconds and limps off; above 60 km/h they stay down as people who are shot do. The car loses speed and
  condition (G09). Witnessed, it is the same crime as an assault. Children are never touched: they always get an
  early side step with guaranteed room, as do animals, and so does everyone inside a no-weapon zone, so no harm
  with a car is possible there.
- **If G says no.** Adults become solid: the car stops against them, nobody falls (S).
- **Content.** `CAR_HIT` tunables in a new `src/content/carHit.ts`.
- **Code.** A contact pass in `WalkerCrowd.update` against the player box it already receives; `Combat.reportCrime`.
- **Checks.** 30 km/h into a standing adult: one more person down, up again within 8 s, heat if seen; a child:
  no contact; inside the Jalil Khayat zone: no contact. **Unit:** speed threshold, exclusions, heat only if seen.
- **Depends.** G09; `Combat.ts` hook from the combat package.

### G24 · Cable car ride (impact 3, S–M)

**Now.** The Shanidar Park model includes the cable car line; nothing uses it. The real line runs to Minaret
Park, 1.5 km [20].

- **Player.** At a station: "Ride, 500 IQD"†. The camera rides a cabin along the line for about two minutes at
  12 m/s†, free to look around, HUD hidden except "Hold to skip"; place names pass as cards; photo mode works, so
  album stamps can be taken from the air. You step out at the other station. No boarding while wanted; no weapons
  on board.
- **Controls.** B · D-pad down · context button to board; hold F / Y / the button to skip.
- **Text** (`ride.*`): "Cable car", "Ride for {{price}} IQD", "Hold to skip".
- **Content.** `src/content/cableCar.ts`: the two stations and cabin height, from the landmark model's data. If the
  Minaret end is not modelled, v1 is a round trip from Shanidar: ask the landmark agent.
- **Code.** Module `modules/cableCar.ts` with pure `ridePose(t)` and the `camera` hook (as photo mode lends the
  camera today); HUD in `src/ui/features/ride/`.
- **Checks.** Board at Shanidar: the camera moves along the line; at the end or on skip the player stands within
  5 m of the other platform and has paid. **Unit:** pose at 0 and 1, monotonic, skip, refusal without money.
- **Depends.** Landmark data (another agent's files, read-only).

### G25 · Drivable SUV, pickup and minibus (impact 4, L)

**Now.** Traffic draws four bodies; `VEHICLES` has one class; `carjackable` is true for sedans only and every
taken car is rebuilt as a sedan. The GDD's definition of done asks for four classes.

- **Player.** Any car can be taken and is what it looks like: a heavy four-wheel-drive that shrugs off kerbs, a
  tail-happy pickup, a slow tall minibus with a wide turn (and, later, the line job of row 28).
- **Content.** Three classes in `src/content/vehicles.ts` (fictional names for G; mass, drive, torque, steering,
  body size) and the model-to-class table.
- **Code.** Player bodies built from `createTrafficVehicleGeometry` (it already makes all four shapes) with the
  existing wheels and lamps, instead of three more hand-written meshes; `TakenCar` carries the model; chase camera
  distance scales with body length. Handling feel is lead work (CLAUDE.md routing).
- **Checks.** Taking an SUV gives an SUV that drives like one; a taxi stays a sedan; frame rate unchanged.
  **Unit** per class: top speed within 5 %, braking distance from 100 km/h, upright through a 40 km/h slalom,
  collider inside a 3.3 m lane.
- **G.** Names; no brand shapes; plate format for Erbil.
- **Depends.** G09 scales damage by mass.

## 6. Batch plan

**Before anything:** the weapon wheel lands. It holds `src/engine/core/Loop.ts`, `src/engine/input/FootInput.ts`,
`GamepadInput.ts`, `VirtualControls.ts`, `src/game/combat/Combat.ts`, `src/game/state/GameStore.ts`,
`src/content/weaponWheel.ts`, `src/game/combat/weaponWheel.ts`. The landmark agent keeps
`src/content/landmarkModels.ts`, `src/game/world/LandmarkOverrides.ts`, `tools/landmarks/`, `public/models/` and
`docs/STATE.md`.

### S0 · Seams (one implementer, lead reviews, lands alone, about 3 days, ADR)

`Game.ts` is 3,191 lines and every feature above wants a line in it, in `FeatureHub.ts`, `featureStore.ts`,
`host.ts`, `content/features.ts` and the locale files. S0 adds the hooks once so that the packages below add files
and edit nothing shared.

1. **Feature modules by folder.** A `FeatureModule` interface (`bind`, `step`, `render`, `flush`, `sync`,
   `dispose`, and optional `place`, `prompt`, `interact`, `onPhoto`, `startPoint`, `camera`, `blips`); `FeatureHub`
   loads `import.meta.glob('./modules/*.ts', { eager: true })`. Existing features are not rewritten.
2. **Host.** `FeatureHost` gains `cash`, `spend`, `addXp`, `hour`, `setHour`, `heat`, `clearHeatIfUnseen`, `car`,
   `weapons`, `sound`, `saveNow`, `zones`; `FeatureWorld` gains `hour`, `speed`, `yaw`.
3. **Game hooks.** `interactOnFoot`, `promptNow`, the photo capture, Continue and `directCamera` ask the hub.
4. **Places, panels, HUD slots.** `placeNear` and the open panel become `{kind, labelKey}`; `PlaceInvite` shows
   any; panels and HUD slots are found by folder (`src/ui/features/*/panel.tsx`, `slot.tsx`).
5. **Map.** `src/ui/map/overlays.ts`, called by the radar and the map, draws feature blips and the search ring.
   **G02 is built here**: it proves the hook.
6. **Strings.** Per-feature bundles `src/ui/i18n/bundles/<feature>.<lng>.json` merged into the `features`
   namespace at start; `barks` and `missions` registered as namespaces.
7. **Stats.** Every stat id and milestone row named in section 5, in one commit to `src/content/features.ts`; a
   stat row names its module and the stats page hides rows whose module is absent (this also hides `races` today).
   Budget after all 25: 52 of 64 stat keys (33 new), about 51 of 160 `found` keys.
8. **Input.** D-pad down = use place, D-pad left and J = list, through `virtualControls`.
9. **Zones fix (2.2).** `EVENT_ZONES` is replaced by a list built from `LANDMARKS`.
10. **Small truths.** `TakenCar.model`; the model-to-class table in `content/vehicles.ts` replaces
    `carjackable: m.model === 'sedan'` in `CityLife.ts`.

After S0, **only the lead edits** `Game.ts`, `GameStore.ts`, `FeatureHub.ts`, `featureStore.ts`, `host.ts`,
`src/ui/hud/Hud.tsx`, `src/ui/App.tsx`, `src/content/features.ts` and `public/locales/*/common.json`. A lane that
needs a line there writes a wiring
request (at most ten lines) in its sweep note; the lead applies them one at a time.

### Packages (after S0; no two share a file)

| Lane                        | Specs, in order              | Owns                                                                                                                                                                                                                                                                                                   |
| --------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A · Street loop             | G01, G03, G05, G04, then G13 | `content/{food,progression,dayList,homes}.ts`, `features/modules/{food,xp,dayList,resume,homes}.ts`, `features/dayList.ts`, `state/ResumePoint.ts`, `ui/features/{food,list,home}/`                                                                                                                    |
| B · Law                     | G15, then G14                | `systems/{Police,PoliceCars,policeCarMath,TrafficSystem,trafficMath}.ts`, `content/{arrest,policeCars,traffic}.ts`, `factories/createTrafficVehicleGeometry.ts`, `ui/map/overlays.ts`, `ui/hud/Minimap.tsx`, `ui/map/drawMap.ts`                                                                       |
| C · Combat                  | G16, G12                     | `game/combat/*`, `content/{combat,armoury}.ts`, `engine/input/{FootInput,GamepadInput,VirtualControls}.ts`, `ui/touch/FootControls.tsx`, `ui/hud/CombatHud.tsx`, `features/modules/armoury.ts`, `ui/features/armoury/`                                                                                 |
| D · Vehicles                | G09, G10, then G25           | `game/PlayerCar.ts`, `engine/physics/Vehicle.ts`, `game/vehicles/`, `game/fx/TyreFx.ts`, `factories/createVehicleMesh.ts`, `engine/render/ChaseCamera.ts`, `content/{vehicles,vehicleDamage,workshop,vehicleFx}.ts`, `ui/hud/Speedometer.tsx`, `features/modules/workshop.ts`, `ui/features/workshop/` |
| E · City life               | G06, G21, then G23           | `systems/{WalkerCrowd,CityLife}.ts`, `content/{pedestrians,barks,rhythm,carHit}.ts`, `features/modules/{barks,rhythm}.ts`, `ui/features/barks/`                                                                                                                                                        |
| F · Screen, settings, sound | G07, G19, G22                | `index.html`, `public/manifest.webmanifest`, the service worker, `src/main.tsx`, `ui/styles/*`, `ui/screens/*`, `ui/hud/TopBar.tsx`, `state/Settings.ts`, `engine/audio/*`, `engine/input/{FreeFlyInput,haptics}.ts`, `game/player/footAnimator.ts`, `playwright.config.ts`                            |
| G · Activities              | G11, G08, G18, then G20, G24 | `content/{races,album,jobs,cableCar}.ts`, `features/{raceDirector,photoAlbum,jobDirector,Jobs}.ts`, `features/modules/{races,album,taxiRide,cableCar}.ts`, `ui/features/{races,progress,photo,jobs,phone,ride,taxi}/`, `ui/map/WorldMap.tsx`                                                           |
| H · Missions                | G17                          | `content/{missions,story,interiors}.ts`, `systems/Missions.ts`, `world/{Givers,Interiors}.ts`, the mission bundles, `tests/unit/missions.test.ts`                                                                                                                                                      |

(Paths are under `src/` and `src/game/` as in section 2.)

### Seams that need care (one owner each; the others ask)

| File                                                | Owner                           | Who asks, for what                                                           |
| --------------------------------------------------- | ------------------------------- | ---------------------------------------------------------------------------- |
| `game/combat/Combat.ts`                             | C                               | B: charge the fine on a police event (G15). E: a public `reportCrime` (G23). |
| `state/Settings.ts`, `ui/screens/SettingsPanel.tsx` | F                               | C: `aimAssist`, `autoFire` keys (G16).                                       |
| `engine/input/FootInput.ts`                         | C                               | F: hold / toggle through the pure `latch` helper (G19).                      |
| `systems/TrafficSystem.ts`                          | B                               | G: `taxiNear` (G20). E: density by hour (G21 follow-up).                     |
| `ui/hud/CombatHud.tsx`                              | C                               | B: the fine card (G15).                                                      |
| `Game.ts` and the lead-only files                   | lead                            | F: bus volumes in `applySettings`, footstep wiring. D: none after S0.        |
| `docs/STATE.md`                                     | lead (the landmark agent today) | Lanes write `docs/sweep/<lane>.md`; the lead folds them in.                  |

### Order

- **Wave 1 (all lanes at once):** A: G01, G03, G05, G04 · B: G15 · C: G16, G12 · D: G09, G10 · E: G06, G21 ·
  F: G07, G19, G22 · G: G11, G08, G18 · H: G17 writing.
- **Wave 2:** A: G13 · B: G14 · D: G25 · E: G23 (after G's decision) · G: G20, G24 · H: G17 review rounds.
- **One by one instead** (the owner's words were "one by one"): S0 with G02, then G01, G03, G05, G04, G06, G07,
  G08, G09, G10, G11, G12, G13, G15, G14, G16, G18, G19, G20, G21, G22, G24, G25, with G17 written alongside from
  the first day and G23 whenever G has decided. (G15 goes before G14: it is the cheap half of the same change.)
- **Routing** (CLAUDE.md): S0, the design of G14, the feel of G09 and G25 with the lead; the rest to `implementer`;
  string bundles and content rows to `chore`; screenshots and frame rates to `verifier`.
- **ADRs:** S0 (modules, hooks, string bundles), G04 (local resume point, amends ADR-016), G07 (manifest and
  service worker), G09 (vehicle condition), G14 (police cars).
- **One review list for G:** all strings; the decisions in G08 (album list), G11 (Citadel loop), G12 (shop),
  G14 (livery), G15 (wording), G17 (story), G19 (reduced-violence default), G20 (taxi colour), G23 (yes or no);
  and from 2.2 the Slemani poets in Erbil.

## 7. Not worth it (now), and why

- **Body deformation.** L to XL on procedural meshes for each class, and expensive on phones. Smoke, a gauge and
  lost power (G09) carry most of the feeling.
- **Ragdoll.** XL. The animated falls exist, are tested and cost nothing; Rapier chains on a phone do.
- **Cover system.** Needs cover data on every procedural building. Crouch already steadies aim and enemies
  already peek.
- **Swimming.** Erbil inside the ring has park lakes and no river. Keep water as a soft edge.
- **Fuel, hunger, sleep as needs.** Chores. Sessions are short; food and rest are offers, not duties.
- **Stamina.** It taxes the verb players use most and gives nothing back.
- **Motorbikes and bicycles.** New physics and a rider animation: XL for one more vehicle.
- **Helicopter and armoured van.** XL each. Cars and roadblocks are the part players meet; cap the response there.
- **Rain and wet roads.** L in the shaders and paid for on every phone frame, in a city that is dry most of the
  year. Dust and fog presets through the haze (row 35) are the cheap part.
- **Procedural radio.** FEATURE_GAP planned three synthesised stations. Honest view: generated maqam-style music
  is likely to sound poor, and poor music is worse than engine and street sound. Do radio only with real loops
  (a composer or CC0 recordings, credited, reviewed by G), which makes it M–L and outside this list (row 31).
- **Backgammon.** L (rules, a fair AI, a board) for a second sit-down game. Dominoes holds that place.
- **Skills that grow with use.** No depth at this size; levels (G03) do the job.
- **Grenades and molotovs.** Projectiles, fire and area damage are three new systems, and the tone needs G.
- **Drive-by shooting.** Steering, aiming and firing with two thumbs does not work on a phone. Revisit for
  keyboard and pad once G14 gives it a purpose.
- **Bat and dagger.** New animations for a small gain; the dagger is culture-facing.
- **Vault and climb.** M with physics risk in a flat city where the controller already steps up kerbs.
- **Key remapper.** M of UI for a browser game with two documented key tables. On request.
- **Playing upright.** A second HUD and control layout: L. The rotate card (G07) is enough.
- **Car tuning.** Only if money still has nowhere to go after G10, G12 and G13.
- **Shared best times.** Needs new API routes; CLAUDE.md allows accounts and nothing else without the owner.
- **Still excluded by the culture filter** (FEATURE_GAP, unchanged): strip clubs, prostitution, drugs, alcohol as
  a feature, gambling for money, real brands, people, parties or forces, anything that harms children, combat in
  sacred or memorial places, and any challenge or milestone that rewards harm to people.

## 8. What changed since `docs/FEATURE_GAP.md`

That list was written on 2026-10-11 for Slemani, easiest first. Since then:

- **Built:** 1 stats, 2 milestones (19 now), 3 pickups, 4 poem pages, 5 photo mode, 6 street events (three kinds),
  7 phone, 8 taxi and delivery, 10 tailor and barber, 11 dominoes.
- **Not built, kept:** 9 checkpoint runs → G11, redrawn on Erbil's rings. 12 safe houses → G13. 13 garage → G10
  (it only needs `setLivery`; repair is new and depends on G09). 18 ride as a passenger → G20 for taxis, row 28
  for the line. 19 police cars → G14, re-estimated from XL to L by keeping the cars kinematic on the lane graph.
- **Changed:** 20 deformation → G09, condition without deformation. 14 radio → row 31, only with real music.
  15 weather → row 35, presets only. 16 ambient life → people now sit and there are cats and dogs; G06 and G21
  cover the rest of the feeling; birds and carts are not listed. 6's missing "stranded driver" and "visitor asking
  the way" → row 30.
- **Dropped for now:** 17 backgammon, 21 motorbikes, 22 ragdoll (section 7).
- **New here:** G01–G08, G12, G15–G19, G21–G25, and the faults in 2.2.
- **Its inventory is no longer true for Erbil:** no chapters, no interiors, one drivable class.

## 9. Sources

1. GTA Wiki, "Wanted Level in GTA V": https://gta.wiki/wiki/Wanted_Level_in_GTA_V
2. The Astronauts, "Witchfire: aim assist" (A. Chmielarz, 2019): https://www.theastronauts.com/2019/02/witchfire-aim-assist
3. Halopedia, "Aim assist": https://www.halopedia.org/Aim_assist
4. GDC Vault, "Techniques for Building Aim Assist in Console Shooters" (N. Weihs, 2013; listing only, talk not read): https://gdcvault.com/play/1017942/Techniques-for-Building-Aim-Assist
5. Microsoft Learn, "A designer's guide to building touch controls": https://learn.microsoft.com/en-us/gaming/gdk/docs/features/common/game-streaming/building-touch-layouts/game-streaming-tak-designers-guide
6. Game Accessibility Guidelines, "Basic": https://gameaccessibilityguidelines.com/basic/
7. Activision, "Getting a Grip on the Call of Duty: Mobile Controls": https://blog.activision.com/call-of-duty/2019-10/Getting-a-Grip-on-the-Call-of-Duty-Mobile-Controls
8. Gamepressure, "Mafia Definitive Edition: Police": https://www.gamepressure.com/mafia-definitive-edition/police-how-to-avoid/zad994 and COGconnected on the police strictness setting: https://cogconnected.com/2020/06/mafia-definitive-edition-will-allow-players-control-strict-cops/
9. GTA Wiki, "Trip Skip": https://gta.wiki/w/Trip_Skip and Grand Theft Wiki, "Taxi Rides": https://www.grandtheftwiki.com/Taxi_Rides (read through search summaries; sources disagree on what a skip costs)
10. CrazyGames docs, "Getting to the first frame": https://docs.crazygames.com/resources/getting-to-the-first-frame/ and "Technical requirements": https://docs.crazygames.com/requirements/technical/
11. Poki, requirements: https://sdk.poki.com/new-requirements and "How we made Cannon Clash load fast": https://poki.com/blog/how-we-made-cannon-clash-load-fast-and-boosted-conversion (the 8 MB figure was seen in search results, not on the page itself)
12. Can I use, `navigator.vibrate`: https://caniuse.com/mdn-api_navigator_vibrate and WebHaptics browser support: https://www.mintlify.com/lochie/web-haptics/advanced/browser-support
13. PC Gamer on a GDC talk about open-world fatigue: https://www.pcgamer.com/games/action/players-dont-explore-former-grand-theft-auto-6-and-red-dead-online-designer-lays-out-the-perils-of-open-world-fatigue and "Open world games are better if you can turn off your Gamer Brain": https://pcgamer.com/open-world-games-are-better-if-you-can-turn-off-your-gamer-brain
14. GDC Vault, "Heat, MaxTac, and Blockades: Expanding the Police System" (M. Celmer; listing only): https://gdcvault.com/play/1035509/Heat-MaxTac-and-Blockades-Expanding and press coverage: https://www.aol.com/articles/cyberpunk-2077s-revamped-police-chase-164525079.html
15. Police Chase Simulator devlog, "Deep dive on the road blocks feature": https://gamesalutes.itch.io/police-chase-simulator/devlog/557757/deep-dive-on-the-road-blocks-feature
16. FiveM forum, "Realistic Vehicle Failure" (a mod's thresholds, not the base game's): https://forum.fivem.net/t/release-realistic-vehicle-failure/57801?page=6
17. Godot forum, "Game feel checklist" (secondary; values to tune by feel): https://forum.godotengine.org/t/game-feel-checklist-for-godot-4-hit-stop-trauma-shake-coyote-time-and-more/145340
18. Rudaw, "Last portion of Erbil's 120 ring road now open": https://rudaw.net/english/lifestyle/17122019 and Kurdistan 24 on the 150 Meter Road: https://www.kurdistan24.net/en/story/385372
19. 964media on the Kurdistan Region's taxi colour code: https://en.964media.com/35435/ (no source read names Erbil's taxi colour in plain words; G to confirm)
20. Erbil Governorate, "Shanidar Park": https://www.erbil.gov.krd/app/en/node/457 and Kurdistan Chronicle, "The Minaret": https://kurdistanchronicle.com/b/3990
21. Wikipedia, "Qaysari Bazaar": https://en.wikipedia.org/wiki/Qaysari_Bazaar and Kurdistan 24 on its restoration: https://www.kurdistan24.net/en/story/833587
22. Bugnet, "QA testing for touch controls on mobile": https://bugnet.io/blog/qa-testing-for-touch-controls-on-mobile
23. "Show less, randomise more" (a designer on open-world fatigue): https://robotsoverdinosaurs.net/show-less-randomise-more-a-cyberpunk-2077-designer-on-how-to-stop-open-worlds-feeling-exhausting

Not found, so not claimed: per-level escape times in other games, session-length figures for browser portals, and
any published tuning numbers for aim assist. Where the specs give numbers for those, they are marked †.
