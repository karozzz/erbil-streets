# Blender landmark fixes: handoff (2026-11-17, worktree `~/dev/erbil-streets-lanes/release`, branch `overnight/improve`, uncommitted, not deployed)

Owner: "Fix all the places we made with Blender: errors, big holes, big stuff. Especially the place next to the Citadel /
Shar Park: a huge hole inside, no front, you just walk inside. Then build the AVA TV office with its logo. Then keep
looping." This session fixed the first two landmarks and stopped at its context limit. Blender ran **headless**
(`Blender -b`): the Blender MCP was not connected.

## Session 4 (2026-11-17, fourth agent): gates, sinks, walk-throughs, clashes, Royal Mall slots

Same worktree, still uncommitted and not deployed; Blender still headless. Stopped at the turn limit, inside step 6
(landmarks not yet looked at). The owner said mid-session: save tokens, no videos or contact sheets, one small view per
fix at most; the promo-video watcher is stopped. New scratch tool in `blfix/`: `lk.py <x,z> <dist> <height> <bearings>`
(spot strings for `shot.mjs`: cameras round a target, looking at it). `shot.mjs` now exits by itself (it hung once).

### Done

| landmark | what was wrong | what changed | walk test before -> after (SINK / FLOAT / THROUGH / WALL / PIT) |
|---|---|---|---|
| `divan_erbil` | The west gate (plan feature 10) was shut by the fence's 0.6 m masonry base: `eplan._barrier` drew the base in 12 m pieces and tested only each piece's middle against the gates. A cypress of the surveyed tree belt stood 1.8 m inside each west gate. The parked sliding leaves of all six gates had no collider. Five lawn trees stood with their crowns through baked buildings. | `eplan.py` (shared): `_cut_gates` cuts a fence line pier to pier at its gates, the base goes only under bays that got a fence (`_barrier_run`), `_leaf_solid` gives open swing and sliding leaves a collider plane, no tree within gate width / 2 + 1.5 m of a gate. `sites/divan_erbil.plan.json`: five tree points moved to `removed` (features 38, 39). Rebuilt: 33,694 -> 33,436 triangles, far 4,518 -> 4,322, collider 2,868 -> 2,784. | 37 / 1 / 21 / 23 / 0 -> 0 / 1 / 4 / 31 / 0 |
| `shanadar_park` | Red gazebo at Blender (-81, 91.5): 0.2 m plinth and eight posts with no collider. Lattice pylon collider was an unturned box 1 m off the legs. Open swing gate leaf at (88.4, -74.3) not solid. | `build_shanadar_park.py`: gazebo plinth + posts in the collider; lattice pylon box turned and centred on the legs. Leaf: the `eplan` change. Drawn triangles 24,126 -> 24,120, collider 4,407 -> 4,545. | 26 / 0 / 9 / 9 / 0 -> 1 / 0 / 0 / 7 / 0 |
| `kurdistan_parliament` | The four recessed base walls ran 1.6 m past each other at the corners (stubs one walked through) while the collider stood 1.6 m proud of the two side walls (an invisible wall along both sides). Flagpole plinth collider not turned with the drawn plinth and 5 m high. | `build_kurdistan_parliament.py`: base walls corner to corner (2.2 m in on all sides), collider the same box; plinth collider turned 20 degrees, 0.6 m high, plus a 0.9 m box for the pole. 25,356 -> 25,284 triangles, collider 592 -> 604. | 6 / 0 / 21 / 27 / 0 -> 3 / 1 / 0 / 2 / 0 |
| `jalil_khayat` | The ablution kiosk's eight piers had no collider. A baked 48 m2, 10 m block stood alone on the south-east garden oval. | `build_jalil_khayat.py`: eight pier boxes (collider 886 -> 982, drawn model unchanged). `landmarkModels.ts`: `areas` entry hides the block. | 0 / 0 / 25 / 4 / 0 -> 0 / 1 / 1 / 3 / 0 |
| `royal_mall` | Three near-black slots 21 m high: `tower()` took the chamfer of the block's outer corner for an inside face and left it open below the parapet; the two podium walls stopped 1.8 m short of the block's flat faces. | `build_royal_mall.py`: inside test 2 m out instead of 0.4 m; `service()` walls run on by the chamfer `CH`. 13,498 -> 13,748 triangles. | 0 / 0 / 0 / 11 / 0 -> 0 / 0 / 0 / 7 / 0 |
| `empire_world` | Baked 233 m2 block (not in OSM) on the round forecourt's ring, in front of a tower entrance. | `landmarkModels.ts`: `areas` entry. | not re-run (no model change) |
| `majidi_mall` | Walkers stepped onto the two fountain troughs (0.45 m rim) and through the jets. | `build_majidi_mall.py`: trough collider 0.45 m over the rim, as at the lakes. | 0 / 0 / 7 / 0 / 0 -> 0 / 0 / 0 / 0 / 0 |
| `mudhafaria_minaret` | The plaza's iron lamp posts were walked through. | `esolid.py` (shared): `'Iron'` added to the minaret's `SOLID_MATERIALS` (auto solids 175 -> 238). Rebuilt (also picks up the `eplan` change). | 0 / 0 / 8 / 0 / 0 -> 0 / 0 / 0 / 0 / 0 |
| `franso_hariri_stadium` | - | Nothing; its report was overwritten with stale numbers (below) and re-run. | 3 / 33 / 7 / 160 / 0 (session 3's state) |

Backups (`.bak14`): `blender/{eplan,esolid,build_shanadar_park,build_kurdistan_parliament,build_jalil_khayat,build_royal_mall,build_majidi_mall}.bak14.py`,
`models/{divan_erbil,shanadar_park,kurdistan_parliament,jalil_khayat,royal_mall,majidi_mall,mudhafaria_minaret}.bak14.{blend,json}`,
`sites/divan_erbil.plan.bak14.json`. Repo copies of every builder, `eplan.py` and `esolid.py` are current.

Pictures (`~/Documents/ErbilLandmarks/ingame/`): `fix120-divan_erbil-west-gate-{before,after}.jpg`,
`fix120-royal_mall-corner-slots-before-after.jpg`, `fix120-jalil_khayat+empire_world-baked-blocks-before-after.jpg`,
`fix120-kurdistan_parliament-base-corner-after.jpg`. Collider-only fixes have no picture (walk test numbers instead).

### Decisions made for the owner (he was asleep: "don't ask, don't stop")

1. `eplan.py` and `esolid.py` are shared: the gate / base / leaf / tree rules reach a model only when it is rebuilt. Rebuilt
   with them: Divan, Shanadar, Parliament, Jalil Khayat, Royal Mall, Majidi, the minaret. Other plans with gates
   (`sami_abdulrahman_park`, and any `sites/*.plan.json` with a `gate`) still have the old geometry.
2. Divan clash candidates, all kept: i=4 (348 m2, OSM way 806343715: the gatehouse between the entry and exit gates),
   i=0 (car wash), and the machine-traced i=7, 8, 9, 10, 11, 18 on the lawns (they read as street-front neighbours; only
   the five trees against them were removed). MRF Quattro's three (not in OSM, on the model's paving, no wall touched):
   kept. Nishtiman Mall i=0 (abuts the mall's end wall) and Naz City i=1 / i=19: kept.
3. Jalil Khayat i=21 hidden without an OSM answer (Overpass timed out): a shop tower alone in a mosque garden is wrong
   either way. Empire i=49 hidden (not in OSM). To undo either: delete its `areas` entry.
4. Open gate leaves are solid now. The walk test counts them as invisible walls (thin bars): that is Divan's WALL 23 -> 31.
5. Parliament: one can now walk behind the battered piers on all four sides (1.6 m strip under the overhang).
6. I stopped the previous agent's `WALK=--all` run at 03:16. The walk check caches every model on its first walk
   (`placedCache`), so that run kept testing the 02:29 models and overwrote the reports of models fixed since. Its
   orphaned worker went on until 03:39. **Rule: one `WALK=` run at a time, and never rebuild a model while one runs.**
   Reports written by it for untouched models are valid; the fixed models were re-run afterwards.
7. Stadium seat mosaic: already under pending G reviews in `docs/STATE.md` (line 119). Not changed.
8. Not fixed on purpose: `erbil_international_hotel` podium slots are a dark glass (`GlassLobby`), not a hole; the
   minaret / citadel leftovers below are one to five frames each.

### Next, in this order

1. **Step 6 goes on** (looked at this session only from the air: `family_mall`, `erbil_airport`, the hotel; fine).
   Not looked at: citadel + inside, `gulan_park`, `mrf_quattro`, `sami_abdulrahman_park`, `diamond_towers`,
   `ster_tower`, `tulip_towers`, `naz_city`, `rotana_erbil`, `nishtiman_mall`, control tower. Their walk reports are
   small (worst: citadel THROUGH 5 at Blender (10.2, -130.1), a door trim beside the steps of a house inside;
   `ster_tower` THROUGH 9 in ones and twos).
2. Face audit of every model (`blfix/faces-all.log`, 03:16 state): FLIPPED 0 everywhere. INWARD (a normal pointing into
   the building) worth a look: `family_mall` 168 triangles / 846 m2, `erbil_airport` 120 / 547 m2, `shanadar_park`
   48 / 279 m2, `gulan_park` 8 / 73 m2 (the reports list no place for them: `faces.ts` prints OPEN, ZFIGHT and FLIPPED
   clusters only). `sami_abdulrahman_park`'s walk report (0 of everything) reached only 322 cells from 1932 starts: check
   that its walkers are not shut in.
3. Stadium FLOAT clusters 2-3.5 m up (session 3 list), Divan's fountain rims (THROUGH 4), Parliament SINK 3 at Blender
   (-26.2, -18.4).
4. Still open from sessions 1-3: Royal Mall back block (flat grey window squares), Empire tower base (dark lobby
   glass, more visible now that the block is gone), AVA ideas, `nishtiman_mall` cemetery-side doors, bazaar cloth
   rolls, the cemetery far model, `npm run e2e`.

### Checks

- `npm run typecheck` 0 errors; `npx eslint src/content/landmarkModels.ts` clean; `npx vitest run` 186 files / 2162
  passed (1 file skipped: the walk check); `tests/unit/frameBudget.test.ts` passes after the last rebuild; `npm run lint`
  (whole repo) exit 0. Not run: `npm run e2e`.
- Street check (headless rebuild): Divan 0 of 2610 rays, Parliament 0 of 183, Jalil Khayat 0 of 798, Royal Mall 0 of
  666, minaret 0 of 6, Shanadar 15 of 13,716 (the same 15 with the old builder).

## Session 3 (2026-11-17, third agent): AVA TV built, baked clashes cleared, what is next

Same worktree, still uncommitted and not deployed; Blender still headless. Stopped at the turn limit, in the middle of
step 3 (the rest of the landmarks). New scratch tools in the same `blfix/` folder:

- `clash.sh <id> [site id]` (+ `clash.py`, `ov.ts`): baked buildings of the site sheet that the override does not hide and
  that stand in or under the model (`under_model` / `pokes` = inside its walls, `on_model_ground` = on its paving).
  All landmarks: `blfix/clash-all.log`. `osmb.py <lat> <lon> <r>`: OSM buildings round a point in world x/z (is a
  baked house a mapped one or a machine-traced one?).
- `ava/measure.py` (logo shapes and colours, `/usr/bin/python3`), `blk.ts` (view-test probe).

### Done

| landmark | what was wrong | what changed | walk test before -> after |
|---|---|---|---|
| `ava_media` rev 1 (new) | Not built. | Model, override, map place `tv_station`, 6 locale strings, STATE + CREDITS lines: see "AVA TV" below. | new: SINK 0, FLOAT 0, THROUGH 0, WALL 3 -> 1, PIT 0 |
| `franso_hariri_stadium` | A baked 1828 m2 block (machine-traced main stand, not in OSM) stood through the west stand and hid the model's own entrance block. The statue's 6 x 6 m paved pad had no collider (the 45-frame THROUGH cluster east of the bowl). | `landmarkModels.ts`: `areas` entry with its outline. `build_franso_hariri_stadium.py`: pad + pedestal collider, turned with the statue (drawn triangles unchanged, collider +12). | SINK 2 -> 3, FLOAT 32 -> 33, THROUGH 54 -> 7, WALL 157 -> 160, PIT 0 |
| `kurdistan_parliament` | A baked 60 m2 hut stood on the round plinth; a baked 145 m2 / 13 m block stood 2 m into the ring road's lane; an orange wedge on the plinth and a salmon blotch north-east of the ring (two low-confidence `brick` pavings of the site plan, one in the plinth's own plane). | Two `areas` entries. `sites/kurdistan_parliament.plan.json`: the two pavings moved to `removed` (with the reason); rebuilt (25,462 -> 25,356 triangles). | SINK 6 -> 6, FLOAT 0, THROUGH 21 -> 21, WALL 29 -> 27, PIT 0 |
| `st_joseph` | Three baked blocks walled the church in; the two on the west stood on the marble forecourt and hid the whole front from Kani Street behind a 6 m slot. | Three `areas` entries (clearProps, `groundColor` dry lawn). No model change. | unchanged (no model change): SINK 0, FLOAT 4, THROUGH 4, WALL 8, PIT 0 |
| `empire_world` | A baked 26 m2 kiosk (not in OSM) on the round plinth at a tower's foot. | `areas` entry. | not re-run (no model change) |
| `shanadar_park` | Two baked park-shelter boxes (OSM ways 499333622, 499334778) stood through the model's own gazebo and pavilion. | Two `areas` entries. | not re-run (no model change) |
| `mudhafaria_minaret` | Session 1 listed "a baked house at the foot". | Nothing: it is the Minaret Gallery (OSM way 499339373, `tourism=gallery`), 3.6 m outside the ring fence. Kept. | - |

Backups (`.bak13`): `blender/build_franso_hariri_stadium.bak13.py`, `models/{franso_hariri_stadium,kurdistan_parliament}.bak13.{blend,json}`,
`sites/kurdistan_parliament.plan.bak13.json`. Repo builder copies of the two are current; `build_ava_media.py` is new in both places.

Pictures (`~/Documents/ErbilLandmarks/ingame/`): `fix119-ava_media-{site-before,front,front-night,entrance,aerial,back,approach-outbound-rev1}.jpg`,
`fix119-franso_hariri_stadium-baked-block-{before,after-1,after-2}.jpg`, `fix119-franso_hariri_stadium-west-block-after.jpg`,
`fix119-kurdistan_parliament-plaza-{before,after}.jpg`, `fix119-st_joseph-{top,front}-{before,after}.jpg`,
`fix119-empire_world+shanadar_park-areas-after.jpg`, `fix119-mudhafaria_minaret-gallery-kept.jpg`,
`fix119-survey-before-royal-hotel-shanadar-empire.jpg` (the survey sheet with the Empire kiosk before).

### AVA TV: a stand-in, not the real building

- **Search result:** nothing new. Kurdish and Arabic names, OSM (Overpass + Nominatim: no AVA feature in Erbil),
  Kurdistan24 (AVA Zone opening: "in the city of Erbil" only) and The New Region. The one press photo is the studio
  floor (`refs/ava-media/studio-interior-thenewregion.jpg`). The address stays "Pirmam Road", which OSM starts at world
  (7970, -9210): 1.4 km beyond the map's north edge (z -7815). So it is **not inside the built map**.
- **Where:** world (6790, -7526), on the outbound (south-east) side of Pirmam Street (OSM trunk road 3), 300 m before
  the map edge, on a field with no baked building. Plot 56 m along the road x 52 m deep, turned to the road
  (`refs/ava-media/footprint.json`, sheets `sites/ava_media.{json,ground.json,md,png}`).
- **What:** two glazed storeys in a white frame with a canopied entrance and steps, a windowless navy studio hall 13 m
  high, a plain service block, three dishes and a 17 m lattice mast, an asphalt car park with bays, a yard wall, a
  Kurdistan flag on a 12 m pole, violet light lines (as on the studio floor). 7,185 triangles, far model 356,
  collider 390; `lodDistance` 500. No lettering anywhere.
- **Logo:** the real mark, redrawn as geometry from `logo.jpg` (cap centres on rows y 868 / 1180, radius 96, measured
  per-shape gradients, the three faint legs), three times: hall front, hall side facing outbound traffic, a 7.6 m
  roadside totem (both faces). Emissive (`Mark`, emit 1.2).
- **Game side:** override `ava_media` (footprint = the plot, `clearProps`), map place `tv_station` ("TV Station" /
  «وێستگەی تەلەڤیزیۆن» / «محطة التلفزيون», taxi lines too) with an arrival view on the sidewalk opposite the door.
  `docs/STATE.md` has its own pending-review bullet; `docs/CREDITS.md` has the logo source.
- To redo it like the real one the owner has to give a map pin and a photo of the outside.

### Decisions made for the owner (he was asleep: "don't ask, don't stop")

1. AVA TV location and facade are invented (above). The real logo is on it, as he asked; the map name is the neutral
   "TV Station" (repo rule: no real business names on the map; he decides).
2. The logo file is marked CC0 on Wikimedia Commons; that says nothing about trademark. Written in `docs/CREDITS.md`.
3. St Joseph: all three neighbouring baked blocks are hidden, although OSM maps them (ways 742873182, 680359316,
   680359313). Reasons: every photo shows the front open to the street gate (refs 07, 08); the site plan drawn from the
   2025 image has lawns and a square garden where two of them stand; a block cannot be cut, only hidden whole. Cost:
   the real south parish wing is gone too. The cleared plots take a dry-lawn ground colour. To undo: delete the three
   `areas` entries after the gate entry.
4. Stadium: the two real neighbours that touch the rim are kept (OSM ways 334134728 north-west, 10 m2 under the rim;
   1016779477 south-east, 95 m2 tucked under the overhang).
5. Parliament: the two salmon pavings were removed from the plan rather than lifted (both "confidence low"). The
   baked 190 m2 block north-east of the ring, 0.9 m into the lane, is kept.
6. `tests/unit/landmarkViews.test.ts`: its "blocked view" example was St Joseph's old arrival spot, blocked by one of
   the blocks now hidden. It uses a spot behind the block across Kani Street instead (6 rays blocked).
7. Shanadar: the baked shelters are hidden, not the model's (the model's are the detailed ones).

### Next, in this order

1. **Step 3 goes on** (worst first by the walk reports of 2026-11-16 in `audit/<id>.walk.json`):
   `divan_erbil` SINK 24 + THROUGH 14 at Blender (-87.5, -68.5): plan feature 10, the open sliding gate at (-82.72, -69.72)
   in fence feature 4. The fence's 0.6 m masonry base seems to be drawn across the open gateway while its collider
   stops there, so walkers wade through it: look at `eplan._gate` / `_barrier` (shared code) or cut the fence path,
   `shanadar_park` SINK 16 at (-82.9, 89.0) and SINK 7 + THROUGH 4 at (88.4, -74.3), `jalil_khayat` THROUGH 25,
   `kurdistan_parliament` THROUGH 21, stadium FLOAT clusters 2-3.5 m up at (56.4, 63.6), (71.4, -43.6), (14.9, -95.0).
2. **Clash candidates not judged** (`blfix/clash-all.log`): `divan_erbil` (seven baked buildings on the site paving; i=0 is
   a mapped car wash, way 804271105: keep), `mrf_quattro` (three, 52-65 m2 each on model ground), `jalil_khayat` i=21,
   `empire_world` i=49 (233 m2), `nishtiman_mall` i=0, `naz_city` i=1 / i=19. `qaysari_bazaar` and `shar_park` rows are
   stale sheets, not clashes. A building standing on paving is not wrong by itself: check OSM, then look.
3. **Seen on the survey sheets, not fixed:** `royal_mall` back block (flat grey window squares) and two near-black
   vertical slots at the office block's corners where it meets the podium: `tower()` skips the faces inside the podium
   outline and the dark `Core` prism shows through (`blfix/l3/royal-back-sheet.jpg`), `erbil_international_hotel` podium (flat dark window slots), `empire_world` tower base (dark
   lobby glass). Stadium seat mosaic spells a real club's name: G to decide.
4. AVA ideas: lit windows at night (the office is dark, only the mark and the lines glow), an outside-broadcast van,
   a `nightWash`. Its one WALL left is a single frame at a planter end (Blender -20.8, 21.3); the other two were a
   missing wall face of the service block behind the hall, drawn now.
5. Sessions 1 and 2 leftovers still open (below): `nishtiman_mall` cemetery-side doors, bazaar cloth rolls, the
   cemetery far model, `npm run lint` and `npm run e2e`.

### Checks

- `npm run typecheck` 0 errors; `npm run lint` (whole repo, first time in the three sessions) exit 0; `npx vitest run`
  186 files / 2162 passed (1 skipped: the walk check). Not run: `npm run e2e`.
- `tests/unit/landmarkViews.test.ts` + `landmarkMap.test.ts` pass with the new `tv_station` place (arrival spot on the
  sidewalk, pitch 15: the mast makes the model 27 m tall); `frameBudget.test.ts` passes (AVA is 8 km from its spots).
- Face audit (`npm run landmark:faces`): `ava_media`, `franso_hariri_stadium`, `kurdistan_parliament` FLIPPED 0.
  A run over every model was started (`blfix/faces-all.log`) behind a `WALK=--all` run (`blfix/walk-all.log`, reports
  in `audit/<id>.walk.json`): check their dates before trusting a report, the runs may not have finished.
- Street check (headless rebuild): AVA 0 blocked of 51 rays, parliament 0 of 183.
- In game: looked at day and night stills of AVA (front, entrance, aerial, back, approach, far model at 690 m) and at
  before / after stills of every `areas` change.

## Session 2 (2026-11-17, second agent): done, decisions, what is next

Same worktree, still uncommitted and not deployed. Blender still headless. Scratch tools as below, plus in the same
`blfix/` folder: `wsum.py <id> [KINDS]` (table of `audit/<id>.walk.json`), `probe.py` / `probe2.py` (faces of the
`.blend` round a Blender XY point, by material / with vertices), `rebuild2.py` (rebuild.py with a builder path, e.g. a
`.bak`), `patch12*.py` (the edits made). `cycle.sh` copies the builder only: copy `elib.py` to the repo by hand.

### Done

| landmark | what was wrong | what changed | walk test before -> after |
|---|---|---|---|
| `qaysari_bazaar` rev 4 | Plain shop fronts were one skin thick: where the east gallery ends against the south front (south-east corner) and where a lane starts behind a front, one stood behind the wall, saw through it and walked into the shop niches. Gallery back-wall bays next to a lane mouth kept a whole shop bay whose counter stood in the lane, through the lane wall (east portal). Lane-wall niches reached into a neighbouring lane or crossing room. Counters hung over the low end of a sloping bay. | `build_qaysari_bazaar.py`: `PLAIN_T` back skin + second collider plane behind every plain front; `open_back` also where the 6 m lane only overlaps a bay; niche test at three points and against the crossing rooms. `elib.shop_bay`: counter runs 0.3 m into the ground. | SINK 24 -> 0, THROUGH 22 -> 0, WALL 32 -> 31, FLOAT 0, PIT 0 |
| `shar_park` rev 5 | Pool railings had no collider (one stepped over, walked on the water and through the jets); the arcade's two end walls and the star fountain's middle tier were not solid; pier colliders narrower than the piers; drum / minaret colliders were 8- and 6-gons inside 16-gons. The baked house behind the arcade's south end had lost its west wall (it lies on the hidden baked hull's outline): its cornice and a roof tank floated in the sky (the "curved band with a water tank"). | `build_shar_park.py`: `railing(..., c)` solid + a mid rail drawn; end walls, tier, piers, drums; a plain wall from the arcade's back corner along the house line to (56.2, -26.6), top -5.0. | SINK 7 -> 0, THROUGH 116 -> 0, FLOAT 1 -> 0, WALL 81 -> 73, PIT 0 |
| bazaar footprint | `landmarkModels.ts` had the rev 2 outline. | Footprint = rev 4 `outline`. Slivers of baked buildings then stood at the south-east and south-west corners, so the rev 2 outline stays as an `areas` entry (hides buildings, does not clear props: the strip lamps stay). | - |
| `nishtiman_cemetery` rev 1 (new) | "Huge hole" in the middle of Nishtiman Mall: a baked meadow. | New model + override + no-weapon zone, see decisions. | new: SINK 0, FLOAT 0, THROUGH 0, WALL 1, PIT 0 |

Backups: `~/Documents/ErbilLandmarks/blender/{build_qaysari_bazaar,build_shar_park,elib}.bak12.py`,
`models/{qaysari_bazaar,shar_park}.bak12.{blend,json}`. Repo copies of the builders and `elib.py` are current;
`tools/landmarks/erbil/build_nishtiman_cemetery.py` is new.

Pictures (`~/Documents/ErbilLandmarks/ingame/`): `fix118-qaysari_bazaar-east-portal-{before,after}.jpg`,
`fix118-qaysari_bazaar-se-corner-{before,after}.jpg`, `fix118-qaysari_bazaar-footprint-{before-and-without-area,after}.jpg`,
`fix118-shar_park-star-fountain-after.jpg`, `fix118-shar_park-floating-band-{before,after}.jpg`,
`fix118-nishtiman_cemetery-{before,after,after-same-views,west-gate}.jpg`.

### Decisions made for the owner (he was asleep: "don't ask, don't stop")

1. **Nishtiman Mall's middle is the old Muslim cemetery, not a courtyard.** The refs (`refs/nishtiman-mall/brief.md`,
   `01.jpg`, OSM way 365039720) show the mall is an L wrapped round a burial ground: there are no inner ranges and no
   roof. So the mall model is unchanged and the ground is built as it is in the city: model `nishtiman_cemetery`
   (`build_nishtiman_cemetery.py`, sheets `sites/nishtiman_cemetery.{json,ground.json}`): bare earth on the terrain's own
   triangles (+6 cm), 908 plain tombs in rows across the qibla, 22 walled family plots, a boundary wall with three open
   2.2 m gates where no building shuts the ground in; the baked trees stay. 21,754 triangles, LOD 535 (the earth alone,
   coarse, 0.4 m up), collider 10,820. It shares the mall's map marker (`arcade_bazaar` in `src/content/map.ts`).
2. **Culture safeguards for it:** no lettering or symbols on any tomb; tombs are solid and 0.55 m+ high (no stepping
   onto them); gates too narrow for a car; landmark `nishtiman_cemetery` in `src/content/landmarks.ts` is a
   `noWeapons` + `sacred` zone, r 120 m (covers the body, not the streets; its south-west tip lies outside). A line is in
   `docs/STATE.md` under pending G reviews. If the owner does not want a cemetery in the game: delete the override
   entry, the landmark entry and the two `.glbz`; nothing else depends on it.
3. Its override has a 1 m footprint of open earth near the middle (nothing baked is hidden or cleared); LOD 450 m.
4. Shop counter stays 2 cm proud of the wall face (set back, the walk test counted 48 more invisible walls).
5. The plain wall behind the Shar Park arcade's south end is a stand-in for the baked house's lost wall (buff brick,
   the house is pink): changing the hide rule for shared walls would have touched the engine.
6. **AVA TV not started** (context limit). The instruction now is: one focused search for the real office (Kurdish /
   Arabic names, map listings, satellite, news photos); if it is inside the built map, model it there; otherwise put
   it on the road towards Pirmam at the map's north-east edge with a plausible modern media-office facade and the real
   logo (shape and colours in `refs/ava-media/brief.md`), and say here that location and facade are a stand-in. The
   STATE.md line about the real logo is already written (same bullet as the cemetery).

### Next, in this order

1. **AVA TV** (above). Needs: a spot on the north-east edge (`tools/city/00-config.ts` CITY bbox, a baked road heading
   to Pirmam), `npm run landmark:site -- ava_media <footprint.json> 0`, a builder, an override entry.
2. **Baked buildings clashing with models** (sheets `blfix/sheets/combo1.jpg`, `combo2.jpg`): stadium, parliament,
   minaret, St Joseph. Fix with `areas`. Mind the rule found here: an area drops every baked triangle whose three
   vertices lie in it, including a neighbour's wall on a shared edge.
3. **Other landmarks** not looked at yet (list in "Next" of session 1 below, items 4 and the owed fixes in
   `INTEGRATION-HANDOFF.md`): flat dark `'Shop'` / `'Shade'` fills are black holes, swap for `shop_bay` / `Pane`.
4. `nishtiman_mall`'s cemetery faces are plain window grids from the ground to the roof; fine in the refs (no photo),
   but a door or two onto the cemetery side would read better. Its walk test was not looked at.
5. Bazaar: the east-portal cloth rolls lean through a lane-wall corner (`fix118-qaysari_bazaar-east-portal-after.jpg`).
   Cemetery: the far model was not looked at in game (beyond 450 m on High, 180 m on Medium, 54 m on Low it is only the
   earth, 0.4 m up, no wall and no tombs); the boundary wall is a flat colour.
6. `npm run lint` and `npm run e2e` were not run in either session.

### Checks

Final state on disk, all run after the last rebuild:

- Walk test: `qaysari_bazaar` SINK 0 / FLOAT 0 / THROUGH 0 / WALL 31 / PIT 0; `shar_park` 0 / 0 / 0 / 73 / 0;
  `nishtiman_cemetery` 0 / 0 / 0 / 1 / 0. `nishtiman_mall` was walked once against an earlier cemetery build (its 11
  THROUGH were all cemetery tombs a walker had stepped onto, fixed since by the tomb height): not re-run.
- `npm run typecheck` 0 errors; `npx eslint` on `landmarkModels.ts`, `landmarks.ts`, `map.ts` clean; `npx vitest run`
  186 files / 2162 passed (1 skipped: the walk check). Not run: `npm run lint` (whole repo), `npm run e2e`.
- Frame budget: the first cemetery far model (6,302 triangles) broke Medium at Shar Park (451,021 > 450,000) and a
  2,056 one the Low ceiling from the Citadel top (277,283 > 276,000); at 535 both pass. Headroom is a few hundred
  triangles on Low from the Citadel: anything new near the centre needs a far model of almost nothing.
- Street check (headless rebuild): bazaar 2 blocked (west service stub, as before), Shar Park 25 (24 before: the
  portal piers on the street's sidewalk edge), cemetery 0.

---

# Session 1 (first agent)

## Done

### 1. `qaysari_bazaar` (the place with no front): rev 3

What was wrong (shots `~/Documents/ErbilLandmarks/ingame/fix117-qaysari_bazaar-before-{1,2,3}.jpg`):

- **No front on the park side.** The baked footpaths along the south, east and west edges were read as bazaar lanes.
  The east one runs on the front line itself, so 15 bays of the park-side front were left open with no piers and no
  back wall, and behind them was the hollow middle of the block (floating roofs, bare ground).
- **Every block was hollow and open.** The collider and the drawing are only the lane walls. They stopped short at
  crossing rooms, at the galleries and behind the plain fronts, so nearly every block could be seen into and walked
  into (flood map: `fix117-qaysari_bazaar-collider-before.png`, white = reachable).
- **Black holes for shops.** Shop bays, upper windows and the gallery shop wall were flat near-black fills.

What changed (`tools/landmarks/erbil/build_qaysari_bazaar.py` = `~/Documents/ErbilLandmarks/blender/`, backup
`build_qaysari_bazaar.bak11.py`, model backup `models/qaysari_bazaar.bak11.blend|json`):

- `_is_lane`: a footway that never goes 10 m into the block is the pavement in front of the facade; the outline is
  pulled back behind it. The park side is now one two-storey arcade with two portals where real lanes come out.
- `_arcade_side`: arcade only on fronts that face north or east; behind a plain front the lane walls start 1 m in.
- Crossing-room pieces beside a lane mouth are walled, lane walls get stubs out to the gallery back wall / plain front,
  gate bays are walled beside the lane, and `seal()` joins every loose wall end to the nearest wall without crossing a
  lane, a room or a gallery. All blocks are closed now (`fix117-qaysari_bazaar-collider-after.png`).
- New shared `elib.shop_bay` + `elib.SHOP_PAL` (`tools/landmarks/erbil/elib.py`, backup `elib.bak11.py`): a 0.36 m lit
  niche with shelves, goods and a counter, or a painted roller shutter. Windows are glass-coloured (`Pane`).
- 61,038 -> 80,969 triangles (LOD 9,285 -> 8,880; collider 6,640 -> 13,502).

After shots: `fix117-qaysari_bazaar-after-1.jpg`, `fix117-qaysari_bazaar+shar_park-after-2.jpg`,
`fix117-qaysari_bazaar+shar_park-final.jpg` (the state on disk).

**Not done for the bazaar:** `src/content/landmarkModels.ts` still has the rev 2 footprint. The new outline is in
`models/qaysari_bazaar.json` (`outline`, Blender XY; world x = 21.52 + X, z = 140.28 - Y). The old footprint is 3-6 m
larger on the south, east and west, so nothing shows wrong, but baked lamps in that strip stay cleared. Left alone on
purpose: a `src/` edit reloads the page of the session recording promo videos on port 5251.

### 2. `shar_park`: rev 4

- The arcade's shop wall was a row of black rectangles seen through the arches: now `shop_bay` niches and shutters.
- The two baked streets from the east ran into a shop wall 32 m and 102 m along the arcade, while the tall portals
  stood two bays off. Portals moved to bays 7 and 24, 6.6 m wide and open right through.
- Builder `build_shar_park.py` (repo copy was stale, now the current one), backups `build_shar_park.bak11.py`,
  `models/shar_park.bak11.blend|json`. 41,695 -> 42,349 triangles.
- Shots: `fix117-shar_park-before-1.jpg`, `fix117-shar_park-after-1.jpg`, `fix117-qaysari_bazaar+shar_park-after-2.jpg`.

### Checks at the end of the session

| walk test (before -> after) | SINK | FLOAT | THROUGH | WALL | PIT |
|---|---|---|---|---|---|
| `qaysari_bazaar` | 0 -> 24 | 0 -> 0 | 10 -> 22 | 34 -> 32 | 0 -> 0 |
| `shar_park` | 0 -> 7 | 1 -> 1 | 89 -> 116 | 85 -> 81 | 0 -> 0 |

`npm run typecheck` 0 errors; `npx vitest run` 186 files / 2162 passed. Not run: lint, e2e.

- Not traced, in `~/Documents/ErbilLandmarks/audit/<id>.walk.json`: bazaar SINK 10 + THROUGH 6 at Blender (110, -88.9)
  (south-east corner, beside the stepped corner block, which may now reach past the pulled-back front), SINK 4 +
  THROUGH 3 at (79.5, 12.8) (east portal of the lane); Shar Park THROUGH 20 at Blender (4.9, 9.1) (star fountain,
  new since the rebuild; the 7 SINK are on bazaar geometry).
- The first rebuild put Shar Park on Medium at 457,705 triangles (budget 450,000, `tests/unit/frameBudget.test.ts`).
  `shop_bay` was trimmed (two wide goods per shelf, no shelf tops) and the bazaar is 80,969 now: the test passes.
- The bazaar's roofs, haunches and shoulders have a collider. Without it the walk test dropped walkers inside the
  sealed blocks (it starts on any ground with no collider overhead), and a player landing from the fly camera would be
  shut in there. Side effect: `physics.groundHeight` over a block is the roof, so a probe "+1.7 m" there is on the roof.

## Tools written (scratchpad, not in the repo)

`/private/tmp/claude-501/-Users-karoz/f534e604-be1d-4e13-a79f-a9c3e51f9197/scratchpad/blfix/`:

- `cycle.sh <id> [flood]`: headless rebuild (`rebuild.py`), copy the builder to the repo, export, pack, optional flood map.
- `coltris.py` + `flood.py`: what a 0.3 m body can reach on the collider walls alone (finds every slit into a model).
- `shot.mjs <prefix> 'x,z,+h,heading,pitch;...' <outdir>`: fly-camera stills from port 5251 (`HIDE=<name>` hides a landmark).
- `survey.mjs <outdir> all`: four oblique views of every landmark; results in `survey1/` and `sheets/<id>.jpg`.
- `sheet.py`: contact sheets (needs `/usr/bin/python3`, the only one with PIL).

## Next, in this order

1. **Trace the walk-test leftovers** listed above, and run `npm run lint` and `npm run e2e`.
2. **`nishtiman_mall`** (world x 181..529, z 259..408, 300 m south-east of Shar Park): the model is only the crescent's
   outer range; the middle of the crescent is a meadow with baked trees (`sheets/combo2.jpg`). Second candidate for
   "a huge hole inside". Check in game on foot, then roof it or build the inner ranges.
3. **Baked buildings clashing with models** (survey sheets `sheets/combo1.jpg`, `combo2.jpg`): stadium (a long baked
   block against the west rim and a flat-roofed block cutting into the south-west end), parliament (a baked house inside
   the round plaza at the model's corner; odd orange paving wedge), minaret (baked house at the foot inside the garden
   ring), St Joseph (baked roofs touch the church on three sides). Fix with `areas` in `landmarkModels.ts`.
4. **Other landmarks not looked at closely yet**: citadel + inside, jalil_khayat (north gate against the trunk road),
   family_mall, majidi_mall, empire_world, divan, rotana, gulan_park, mrf_quattro, sami, shanadar, airport + tower,
   diamond, ster, tulip, hotel, naz_city, royal_mall. Owed model fixes are listed in
   `~/Documents/ErbilLandmarks/INTEGRATION-HANDOFF.md` and the memory note. Any flat dark "shop" or "window" fill in a
   builder is a black hole in game: swap it for `shop_bay` / a glass colour (grep the builders for `'Shop'`, `'Shade'`,
   `'ShopDark'`).
5. **AVA TV**: research and logo are in `~/Documents/ErbilLandmarks/refs/ava-media/` (`brief.md`, `logo.jpg`,
   `sources.txt`). Blocked on two facts the owner has to give: where the office is (every source says only "Pirmam
   Road", which lies outside the built map) and what the building looks like (no photo found).
6. A floating curved band with a blue water tank shows in the sky right of the arcade's south end, seen from world
   (193, 156) looking north-west (`fix117-shar_park-after-1.jpg`, last tile). It is not part of `shar_park`; probably
   the parapet and tank of a baked roof hidden by an `areas` entry. Not traced.
