# Archived STATE notes — Erbil landmarks (November 2026)

## 2026-11-12 — Erbil landmarks in Blender

- **Citadel**: tell restored in the terrain bake (ADR-040, `tools/city/lib/tell.ts`, ramps to the Grand Gate) and a
  Blender model (`build_erbil_citadel.py`): crown ring of brick house fronts, Grand Gate, plateau houses (Overture +
  infill), mosque + minaret, hammam domes. 56k triangles, 415 kB.
- **Mudhafaria Minaret, clock tower (Shar Park, spot is a GUESS), Jalil Khayat Mosque, St Joseph Cathedral (Ankawa)**
  as Blender models on their Overture outlines (`LANDMARK_OVERRIDES`).
- No-weapon zones: Citadel now covers the whole mound (`zoneRadius`), cathedral added (`sacred`).
- Re-bake changed ~60 chunks around the Citadel: the Worker's `/city` copy needs them.
- Next candidates: Qaysari Bazaar facades, Sami Abdulrahman Park monument, Parliament, Franso Hariri Stadium.

## 2026-11-13 (later) — landmark rev 2 batch (branch `erbil-landmarks-v2`, not pushed)

- **Rev 2 re-exported**: Citadel (101.8k tris, 637 kB gz; LOD 16.4k, 147 kB; flag two-sided, lanes clear, Ahmadi
  gate 6.6 m, South Gate floor), Jalil Khayat (70.3k, 476 kB; LOD 106 kB; 0 road overlap), Shar Park (37.0k, 192 kB;
  arcade 6 m, its `areas` strip narrowed).
- **New**: St Joseph (11.2k, 54 kB, LOD 250 m, forecourt area), **Kurdistan Parliament** (23.2k, 88 kB; podium +
  outbuilding areas; flagpole ~82 m WNW; spot `kurdistan_parliament`), **domed mall** (`family_mall`, 23.1k, 142 kB;
  entrance / ferris wheel / flags / pylon areas; LOD 450 m). Map places + taxi lines: `place.kurdistan_parliament`,
  `place.domed_mall` (neutral; ckb/ar drafts).
- `areas[].clearCrowd`: baked crowd walks cut out of an area when a chunk's nav loads (`engine/nav/clearWalks.ts`);
  on for Shar Park's 3 pools (walk points inside: 26 → 0).
- Site sheets (group frames + `refOutlines`): empire_world, divan_erbil, rotana_erbil, gulan_park, mrf_quattro,
  shanadar_park. Model fixes pending in Blender: see `~/Documents/ErbilLandmarks/INTEGRATION-HANDOFF.md`.

## 2026-11-13 (evening) — landmark rev 3 batch + Majidi Mall (branch `erbil-landmarks-v2`, not pushed)

- **Re-exported**: Citadel rev 3 (101.8k, 637 kB; north sidewalk clear, flag square gone), Jalil Khayat rev 3 (70.4k,
  481 kB; riwaq ceilings + inner back walls), Parliament rev 2 (23.2k, 86 kB; 1.8 m plinth, service road clear; podium
  area cut to the porch steps), domed mall rev 2 (23.1k, 138 kB; flags + pylon areas moved; entrance `clearCrowd`:
  walk points inside 18 → 0).
- **New: Majidi Mall** (`majidi_mall`, 22.4k, 108 kB; LOD 2.0k, 19 kB, 400 m): wing / plaza / dark-block areas, map
  place `place.clock_tower_mall` + taxi line (neutral; ckb/ar drafts). Footway walkable through the arcade, between the
  dark block and the wall, and through the clock tower base; the plaza's east lantern-pillar row stands on the footway
  (Blender fix pending, see `~/Documents/ErbilLandmarks/INTEGRATION-HANDOFF.md`).

## 2026-11-13 (night) — Majidi rev 2 + three towers/hotels (branch `erbil-landmarks-v2`, not pushed)

- **Majidi Mall rev 2** (22.4k, 108 kB): east lantern-pillar row + flagpoles off the footway; photo spot `majidi_mall`.
- **New**: five-tower complex `empire_world` (43.8k, 145 kB; LOD 1.5k, 15 kB, 900 m), tower hotel `divan_erbil`
  (25.2k, 107 kB; LOD 16 kB, 900 m; court / rotunda / pool / canal areas, `clearCrowd` on court, pool, canal),
  canopy hotel `rotana_erbil` (11.4k, 46 kB; LOD 8 kB, 600 m; roof + porte-cochère areas). Group-sheet models
  set `asset.origin` (their sheet's frame centre): the footprint only says which baked roof goes.
- Places + taxi lines + photo spots `five_towers`, `tower_hotel`, `canopy_hotel` (neutral; ckb/ar drafts).
- Model fix pending: the hotel canopy's north column stands on a baked service road (see the handoff).

## 2026-11-13 (late) — parks, airport, lens towers (branch `erbil-landmarks-v2`, not pushed)

- **New**: Sami Abdulrahman Park features `sami_abdulrahman_park` (12.5k, 80 kB; LOD 2.2k, 18 kB, 700 m; 2 lakes in
  kerbs, fountain, swan dock, stage, 1 Feb 2004 memorial, east gate), Shanidar Park + cable car `shanadar_park` (8.5k,
  53 kB; LOD 2.8k, 18 kB, 800 m; 2 baked stations + 2 lake buildings go), airport terminal `erbil_airport` (6.1k,
  31 kB; LOD 11 kB, 1.5 km; cars drive both hall tunnels and under the deck), control tower (440, 5 kB; 1.5 km),
  three lens towers `diamond_towers` (8.3k, 31 kB; LOD 4 kB, 1.5 km; Empire World sheet).
- LOD distance is now measured from the footprint's centre, not `asset.origin` (Sami's sheet centre is ~800 m off).
- Memorial no-weapon zone `sami_park_memorial`; `place.airport` + taxi (neutral, drafts); 4 spots; Blender fixes: handoff.

## 2026-11-13 (small hours) — rev 2 batch with site plans (branch `erbil-landmarks-v2`, not pushed)

- Builders now carry surveyed **site plans** (`eplan.py`: car parks, pavings, walls, fences, open gates, trees as extra
  `<id>_site` meshes); export / pack / audit already take every mesh of a collection.
- **Qaysari Bazaar rev 2** (47.1k, 382 kB) is unblocked: fronts behind every sidewalk, domed rooms at lane crossings,
  piers in the collider; driven round, six lanes walked. Control tower rev 2 off the loop road. Shanidar rev 2 (P3 mast
  on the lawn, steps + deck to the footbridge island), Sami rev 2 (smaller lakes: promenade keeps trees and walkers),
  Majidi + Empire World with site plans (Empire's central tower resurveyed 28.5 × 37 m; 50.6k, 204 kB).

## 2026-11-13 (late night) — crescent towers, four towers, Qaysari Bazaar (branch `erbil-landmarks-v2`, not pushed)

- **New**: crescent-towers mall `gulan_park` (20.7k, 75 kB; LOD 4.3k, 19 kB, 900 m; tower-roof + retail-block areas),
  four-tower complex `mrf_quattro` (37.3k, 128 kB; LOD 1.0k, 10 kB, 900 m; tower-roof, site-box, courtyard areas),
  **Qaysari Bazaar** `qaysari_bazaar` (48.6k, 358 kB; LOD 10.3k, 63 kB, 500 m; collider 3.2k; 40 roofs, tanks and
  lamps gone, crowd kept: the 26 lanes are walkable). Canopy hotel rev 2 (canopy on tie rods; a car drives the
  drive and its branch).
- Places + taxi lines + spots `crescent_towers`, `four_towers` (neutral; ckb/ar drafts); the bazaar keeps its own.

## 2026-11-13 — hand-modelled Erbil landmarks (ADR-041)

- **Franso Hariri Stadium** from live Blender (`tools/landmarks/erbil/`): 82k triangles (459 kB gz, over the
  ~400 kB guide), LOD 17.7k (113 kB), walkable collider 6.9k. Photo spots `franso_hariri_outside`, `franso_hariri_pitch`.
- Export from a saved `.blend`: `Blender -b models/<id>.blend -P tools/landmarks/export_blend.py -- <id>`, then
  `npm run landmark <id>` and `<id>_lod`. Runtime distance LOD (`asset.lodUrl`, `lodDistance` 350 m) and
  `clearProps` (whole baked trees/tanks inside the footprint dropped in the chunk worker).
- Measured (M-series Mac, headless Chrome/Metal, High, 1080p, stadium outside spot): ~51 FPS, 253 draw calls.
- Replaced with hand models: **Citadel** (116.8k tris, 709 kB gz, LOD 600 m), **Mudhafaria Minaret** (39.8k, plaza
  via margin 10), **Jalil Khayat** (89.5k, 570 kB; its platform covers ~10–25 m of the north trunk road and the west
  residential road: Blender side to pull back). `clearProps` also keeps grass tufts out.

## 2026-11-08 — teleport any time + free roam (owner request)

- **Fast travel (map) is never blocked**: pick any place or point on the map → Fast travel, also mid-mission and while
  wanted. A running story mission carries on from the new spot; a side job (taxi/delivery) ends; heat stays.
  Fly mode keeps its old block (`flyBlockFor`, renamed from `travelBlockFor`; store field `flyBlock`).
- **Free roam** (`settings.storyMissions`, default on): the studio's confirm step has "Free roam" next to "Start the
  story"; the pause menu (Game tab) has a "Story missions" switch. Off = no chapter auto-starts, givers offer nothing,
  no story objective/markers; switching off mid-mission abandons it (no reward). Per-chapter Skip (PR #13) stays.
- Strings `settings.storyMissions*`, `studio.confirm.freeRoam*` (ckb/ar drafts — G please review).
- Deploy: this branch carries PR #13 (bug hunt, never merged, so it wasn't live) and merges to `main` for Vercel.
  No GitHub CI exists; Vercel status isn't reachable from the cloud session (*.vercel.app blocked).
- e2e locally: the repo's Playwright wants chromium 1194, the container has 1243 → run with an `executablePath`
  override (`/opt/pw-browsers/chromium`).
