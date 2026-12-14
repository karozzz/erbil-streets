# Sweep — open-world features (branch `claude/sweep-features`)

Owner: features sweep session. Gap list and order: `docs/FEATURE_GAP.md` (easiest → hardest). Architecture:
ADR-036 (feature layer; ADR numbers 036–049 are reserved for this session).

## Done

- Gap list (`docs/FEATURE_GAP.md`).
- **#1 Stats + #2 Slemani Milestones** — `game/features/{FeatureHub,FeatureLedger,travelMeter,featureStore}.ts`,
  `content/features.ts`, pause-menu tab "My Slemani" (`ui/features/progress/*`), milestone toast (top centre on
  phones, side on desktop). Saved in `Progress.extras` (local + server column `progress.extras jsonb`; run
  `npm run db:migrate` once on the live DB). Old saves get chapters / side jobs counted from finished missions.
  Escapes counted from the police search running out (`Combat.escapes`), not from heat cleared by a retry.
  Top speed is low-passed (a crash spike can't set it). Strings in the new `features` i18n namespace.
  e2e `tests/e2e/features.spec.ts` 2/2 (desktop + mobile).

- **#3 Pickups** — tea glasses at teahouses/squares (+25 health, "Noshi gyan!"), first-aid kits (full health; green
  box with a white diamond — no red cross/crescent), vests in crew turf (+100 armour). `content/pickups.ts`,
  `game/features/{Pickups,pickupField,PickupView,placement,walkSnap}.ts`. Placed on the closest pavement (walk
  polylines, with their height) once the area is streamed in; taken on foot only when useful; respawn 90–420 s
  (not saved). Chip in the feature-toast column. Positions are GUESSES near real places — G please check.
- **#4 Poem pages** — 24 hidden pages, 3 each of Nali, Salim, Kurdi, Mahwi, Sheikh Raza, Piramerd, Abdulla Goran,
  Sherko Bekas (all deceased; no quoted verse; pen names only — no party, movement or family names). Poet card on
  find (name, century, one line), album in My Slemani,
  saved as `page:<id>` in extras. Drawn only within 70 m.
- **#5 Photo mode** (implementer) — P or pause-menu "Take photos": frozen sim (`Loop.hold`), orbit camera with pan,
  roll, FOV, looks (warm / mono / film), hidden HUD, PNG download with a vignette and our title as watermark;
  counts `photos`. Review fixes: camera floor from terrain only (`Physics.terrainHeight`), no photo mode indoors,
  held keys released on exit, shadow box centred on the player, toasts hidden (not unmounted) so they never replay.
  Known: Safari saves the PNG without the look (`ctx.filter` unsupported); the player's idle animation keeps
  playing while frozen (render paths divide by dt, so dt = 0 is not safe); no wall occlusion for the photo camera.
- **#7 Phone** — T or the new top-bar button; the game pauses behind it (like the map). Apps: Messages (invitation
  from the next chapter's contact + thanks for finished chapters, derived from progress), Contacts (story people met
  so far; "Call" → busy, they'll text — never the rival crew boss), Map, Camera (photo mode), My Slemani (pause tab).
  Original handset look, "Slemani Mobile" carrier name (fictional). `ui/features/phone/*`; Esc goes back / closes.
- **#6 Street events** (implementer) — "Kindness on the street": an elder in rank u choxa offers tea (full health),
  a lost wallet or a shopkeeper's warm bread to carry to a neighbour 120–250 m away (GPS waypoint, goal chip with
  distance, +150 IQD, `streetHelp`). Seeded scheduler (`streetEventDirector.ts`): on foot only, not in a mission,
  wanted, indoors, or within 300 m of the Great Mosque / Amna Suraka; first after 60 s, then every 120–200 s.
  Dropped on sign-in / new game. Known: an errand overwrites a player-set waypoint (restores nothing); people may
  stand on a crossing when that is the nearest walk; Kak Ahmad shrine has no coordinates yet (zone missing).
- **#8 Taxi and delivery side jobs** — phone "Jobs" app starts / ends a taxi shift (drive; fares wait on the pavement,
  stop within 8 m to board, "Bo <place>?" line, GPS waypoint, stop within 15 m to be paid; base + per-km, tip when
  quick) or a three-drop kulicha delivery (timer per drop, on-time bonus, late still pays). Stats `fares`,
  `deliveries`, `cashEarned`. `jobDirector.ts` (pure, `tests/unit/jobs.test.ts`), `Jobs.ts`, `JobChip.tsx`,
  `content/jobs.ts`. Known: far destinations are raw points until streamed in (marker height follows the player
  until then); a place with no pavement within 40 m is used as is; no traffic or police reaction to fares.
- **#11 Teahouse dominoes** — double-six draw game vs Mam Sabir, first to 30, offered at tea spots (B / button);
  pure rules + AI (`dominoes.ts`, simulated-game invariants tested), match store (`dominoMatch.ts`), wooden table UI
  (tile rows LTR in every language). No money at stake (culture filter). Stat `dominoWins`, milestone "Teahouse
  champion". Review fixes: a fresh match is dealt before the table opens (a win is never counted twice); one
  `syncPause()` keeps the game paused while any of map / pause menu / phone / table is open; T / M / B blocked
  behind another overlay.
- **#10 Tailor and barber** — bazaar tailor (outfit + colours) and Salim Street barber (hair, colour, moustache);
  B at the shop ring opens the studio's own panels over the still world, camera turned to face the player; pay the
  difference (`content/shops.ts`, unit-tested pricing), Leave restores the old look. Spot positions are GUESSES.
  B is now one "use this place" key (teahouse table, tailor, barber: `PlaceInvite`).
- e2e `tests/e2e/features.spec.ts` 12/12 on a production build (desktop + mobile): stats, tea, photo, phone, wallet
  errand, dominoes. Earlier: 6/6 (desktop + mobile): stats/milestones, tea pickup, photo mode.

## Edits outside my folders (small, additive)

- `Game.ts`: `features` hub field, `stepFeatures()`, `onMissionComplete`, `flush()` before saves, `sync()` after loads.
- `Combat.ts`: `escapes` counter (+1 when the heat search runs out).
- `PlayerProgress.ts` / `SaveMigrations.ts` / `Account.ts` (backup merge + guest import keep extras) /
  `character.ts` (`extras` in `ProgressSchema`) / `server/db.ts` / `db/schema.sql`.
- `Combat.ts`: `heal()` / `addArmor()`. `engine/core/Loop.ts`: `hold()` (photo mode). `ui/map/useMapKeys.ts`: Esc/M
  ignored in photo mode. `Physics.terrainHeight`, `DriveInput/FreeFlyInput.releaseAll`. `Game.ts`: `features.bind(host)` (scene root, projection, pavement, settled, player
  effects), `features.render`, photo mode block.
- `TopBar.tsx`: phone button. `pauseTabs.ts`: T (phone) / P (photo) rows in the controls table (`controls.action.phone`
  / `.photo` in common.json).
- `i18n/index.ts`: optional `features` namespace. `SettingsPanel.tsx` / `pauseTabs.ts`: "progress" tab. `App.tsx`.

## Strings for G (ckb / ar drafts)

- `public/locales/{ckb,ar}/features.json` — all of it (stats labels, 18 milestone titles + lines). Please check
  the milestone names: "چایەک؟" (first tea), "گەڕانەوە بۆ سلێمانی" (whole story), "دراوسێی باش".
- `features.json` `pickup.*` (ckb "نۆشی گیان!"), `photo.*` (ckb "دۆخی وێنەگرتن", watermark "شەقامەکانی سلێمانی"),
  `poet.*` — **culture-facing**: poet names and one-line bios. Life years are NOT shown (sources vary: Nali, Mahwi,
  Sheikh Raza) — the card shows the century until G confirms years. "Goran" always shown as "Abdulla Goran" (a
  party shares the short name). Should any page show a short verse? Only G can pick public-domain lines (Nali, Salim, Kurdi, Mahwi,
  Sheikh Raza, Piramerd); Abdulla Goran and Sherko Bekas are still under copyright.
- `features.json` `event.*` (names مام حەسەن, کاک دارا, پورە شیلان, مام کەریم; tea / bread / wallet lines),
  `dominoes.*` (مام سابیر). Arabic uses العم for the events but مام for dominoes — G to pick one.
- `features.json` `phone.*` (ckb "مۆبایل", carrier "مۆبایلی سلێمانی", message wording).
- `common.json` `pause.tabProgress`: ckb "سلێمانیی من", ar "سليمانيتي".

## Owner bug round (2026-10-11 evening): "fix all the bugs, avatars, faster, I want to aim, Sorani voice"

- **Voice**: Sorani lines speak only with a real `ckb` voice (no Persian/Arabic/Kurmanji reading Sorani text);
  real clips need `huggingface.co` allowed in the environment network policy + the owner's model choice.
- **People inside-out** (`meshKit.ts`): loft and tube walls were wound inward; with double-sided materials every
  garment and hairstyle was lit from the inside and washed out to tan. Fixed; `meshWinding.test.ts`.
- **Aiming**: `FootInput.enabled` was never set in a normal on-foot start, so clicks never captured the mouse and
  the wheel didn't switch weapons (now per step while playing on foot; off while the shop / photo mode hold the
  world). Capturing click doesn't fire; refused lock falls back to click-to-fire. Hip reticle with a gun, fists
  aim dot, weapon-keys hint, "Aim and shoot" tip, free shoulder 0.5 m, zoom-scaled aim look, touch: slower aim
  look + soft assist toward hostiles only (crews; police only while wanted), Fire button drags to look, Aim
  toggle resets. `aimAssist.ts`, `AIM_TUNING`, e2e `aiming.spec.ts`.
- **Jobs review fixes**: taxi drop-offs at Sara Square / the bazaar (inside the Great Mosque quiet zone) never
  finished; drops kept inside the city; fly mode ends a job; quit to title closes shop / photo / phone / table.
- In progress: avatar redesign (female body, faces, hair styles, clothing) and a measured perf round.
