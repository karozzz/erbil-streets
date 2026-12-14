# Landmark holes up close — handoff (2026-11-14, branch `fix/landmark-holes`, rebased on `release/erbil-1` at 46a470b, not merged)

Owner: "the landmarks are not nicely fit into the world — when you get close they have holes inside them".

## Causes found

Shots: ~/Documents/ErbilLandmarks/ingame/holes-before-N.png / holes-after-N.png, N = 1–46 (1–12 Citadel rev 7 walk
spots: gate passage both ways, theatre, alleys, courtyards, east crown; 13–46 two views per landmark placed by the face
audit on the back side of its biggest OPEN cluster). "before" = the release build emulated in the page (front faces,
camera sees colliders only, centre-only LOD), "after" = this branch.

1. **Single-sided faces drawn front only** — 13 of the 34 audit views (13, 17, 18, 21, 23–26, 35, 37, 39, 41, 42):
   bazaar roof and walls gone from inside, Jalil Khayat court wall showing sky, stadium canopy soffits, hotel/tulip
   canopies, airport tunnel ceiling. elib builds walls with `back=False`, bands, soffits, canopies as single faces.
   Face audit: ~100k OPEN triangles over 27 models vs 4 FLIPPED (winding against normal), so the packer cannot re-wind
   it away. Fixed: both sides drawn (`side = shadowSide = DoubleSide`).
2. **Camera inside drawn geometry**: (a) camera rays saw only the simplified collider shell → fixed, rays also stop
   at the drawn full model. (b) NOT fixed: `OrbitCamera.clearDistance` returns `max(minDistance 0.6, hit − 0.3)`, so
   in a nook with a wall < 0.9 m behind the shoulder the camera is pushed through it (views 19, 20, 29, 36, 40; e.g.
   shar_park arcade at world (154.6, 48.4): wall 0.22 m east, camera ends inside a pier, every ray from it hits back
   faces). Before: see-through; after: a blank wall fills the screen. Fix = let the wall win over `minDistance`
   (contradicts the tested "never closer than minDistance" in tests/unit/orbitCamera.test.ts: owner's call), and/or
   a lateral near-plane check (near half-width 0.32 m > probeRadius 0.18 m).
3. **LOD at the rim of wide models**: lodDistance counts from the centre; erbil_citadel_inside (235 m, reaches 233 m)
   and sami_abdulrahman_park (700 m, reaches 1.66 km). Fixed: full model within 60 m of its bounds (walk shot
   erbil_citadel_inside-1 at world (-197.5, -210): LOD before, full after).
   Ruled out: frustum culling (every bounding sphere holds all its vertices), LOD swap gap (both flip in one call),
   z-fighting (audit ZFIGHT clusters shot front vs both sides: no visible flicker), Citadel gate plug (rev 5 had a face
   across the gate passage at Blender (22.2, -139.1); rev 7 removed it).

## Commits

53f032b face audit `npm run landmark:faces` · 74e01b3 LOD edge guard · b799d6d camera rays stop at drawn landmarks ·
9225a62 double-sided landmark material · this note + STATE.
Frame median on foot, 1080p High, Metal, vsync off (front → both sides): Citadel plaza 15.2 → 15.5 ms, bazaar lane
14.7 → 14.5, gate ramp 16.3 → 17.2 (run-to-run noise ±0.5 ms).

## Left

- Cause 2b above (camera minDistance through walls), needs the owner's yes.
- Modeller: FLIPPED faces qaysari_bazaar Blender (-88.0, 22.35, Z -3.0), sami_abdulrahman_park (536.6, 291.4).
  Probes in `/private/tmp/claude-501/-Users-karoz/067dac4f-9693-42ca-a8e7-95cc55c89b58/scratchpad/holes/`: `look.mjs`
  (views json; `BEFORE=1`, `VARIANTS=as-is,double,nocull,full,near01|cur`, `NAME=holes-after-N.png`), `views_final.json`,
  `walkshots.mjs` + `runwalk.sh`, `mkviews.py`, `frame.mjs`, `bounds.mjs`, `hitq.mjs`, `inside.mjs`,
  `vite.nowatch.mjs` (port 5225; restart after edits).
