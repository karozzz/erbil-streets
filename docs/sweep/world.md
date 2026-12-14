# Sweep — World look (session `claude/sweep-world`)

Owner area: lighting, sky, materials, terrain, facades, roads, props, post-processing, landmarks.
Screenshots are CPU SwiftShader (≈0.4 fps at 1080p): correctness and look only, not FPS.

## Done

- **Photo spots**: `grand_millennium` looked at empty land ~700 m short of the tower; `amna_suraka` faced a
  neighbouring wall. Both re-framed (`src/content/photoSpots.ts` — outside my area, two values).
  `Game.goToSpot` now moves the streaming focus at once (one line in `Game.ts`), so `chunksSettled()` can no
  longer report the previous spot before the next frame (flaky screenshots / e2e).
- **Facade bump artefacts**: dark dashed lines along every floor slab line and jaggy window frames. Cause: the
  slab band's lower edge sat exactly on `fract()`'s wrap (hard step → per-quad bump gradient). Band now uses the
  signed distance to the nearest floor line; `bumpNormal` also caps the tilt (`FACADE_LOOK.bumpMaxSlope`,
  `STREET_SURFACES.bumpMaxSlope`).
- **Lighting**: shaded walls read charcoal (Saray north face). Hemisphere fill 0.85 → 1.2 with a warm sunlit-sand
  ground bounce; sun 3.3 → 3.1.
- **Clouds**: procedural fair-weather cumulus (`LIGHTING.clouds`, octaves per tier 5/4/2), deeper zenith blue.
  Drawn by a camera-locked dome at the far plane after opaques (`CloudDome`), so only visible sky pixels pay;
  the full-screen background and the environment bake stay the cheap cloud-free gradient.
- **Post-processing** (ADR-031, `src/engine/render/PostFX.ts`, `src/content/postfx.ts`): AA on every tier (High
  MSAA 4x into the scene target, Medium/Low FXAA) + one-pass colour grade (contrast, saturation, warm/cool split,
  vignette off on Low). Canvas MSAA removed. Needs a real-GPU check: MSAA on a half-float target (High) and the
  extra full-screen passes on Low phones — High can switch to FXAA in content with no code change.
- **Glass**: distant facade glass keeps its sky reflection (towers no longer navy boxes); landmark glass reflects
  along the real reflected ray (`LANDMARK_GLASS`) — the Grand Millennium reads as glass, not a dark slab.
- **Shop awnings** (facade shader, `FACADE_LOOK.awning*`): fabric (plain/striped, scalloped) and metal-roll
  canopies on ~35–50 % of shop bays, hung over the opening below the sign board, soft shadow beneath, fade far.

- **Mosque finials → alem (culture fix, handed over by the lead)**: the baked rod + flat gold disc read as a
  cross. `MosqueFinials.ts` drops those triangles per chunk and places an alem (rod, two gold spheres,
  upward-opening crescent facing the qibla, 1.3× taller); the flag mast's gold ball is kept. Shared spec in
  `content/landmarkModels.ts` (`ALEM`, `alemLayout`); pipeline `minaret()` / `domeOnDrum()` fixed for the next
  bake (then the runtime pass can go). 26–30 finials replaced around the Great Mosque; zoomed shots verified.
- **Fences/railings**: iron bars are a procedural, fwidth-anti-aliased mask (`barMaterial.ts`, `bars` block in
  content) that fades to a steady ~37 % translucent band far away — no more solid navy slabs or vanishing fences.
- **Window rooms** (interior mapping, `interiorNodes.ts` + CPU twin `interiorMapping.ts`, `FACADE_LOOK.room`):
  punched windows show a seeded room (back/side walls, floor, ceiling, door or furniture, curtains in front),
  daylight-dim; High/Medium only, fades out 30–95 m, Low/LOD unchanged.

- **Photo spots re-aimed (for G's review)**: `grand_millennium` 35.57039, 45.40957, 30 m, heading 300°, pitch 12°
  (was 700 m short of the tower); `amna_suraka` 35.56143, 45.42557, 30 m, 0°, −10° (was facing a wall);
  `salim_street` 35.555, 45.43193, 22 m, 50°, −12° (looks down the avenue past the tower to the mountains; was
  across roofs); `bazaar` 35.556, 45.4413, 14 m, 30°, −14° (two shop rows and the lane between, minarets behind;
  was an empty paved square). Note: the baked bazaar is sparse low shop blocks, not the real covered maze.
- **Roofs**: four flat-roof finishes per building (tiles, screed, bitumen strips, silver bitumen) — overhead
  views no longer one grey tile grid.
- **Haze**: geometry fades fully into the horizon haze before the far plane (`HazeFog`, `LIGHTING.farFade`);
  wide views lost the clipped bright edge where far terrain met the sky.

- **Street props** (`streetProps.ts`, `busStop` / `kiosk` in `content/streetDressing.ts`): bus/minibus stops on
  primary–tertiary roads (shelter + bench where the sidewalk keeps ≥ 1.5 m free, else a pole; blue plate with a
  bus pictogram, no text), and tea/snack kiosks with a raised flap, fascia band and goods near junctions on 3 m
  sidewalks; static colliders; deterministic per chunk. ~1–3 stops and 2–6 kiosks per spot's built chunks.

- **Trees**: baked canopies get leaf clumps, sun-bleached tips, darker undersides, a clump bump and lumpy
  silhouettes (vertex displacement) — `FACADE_LOOK.foliage`; park lawns a little less neon (`terrain.ts`).

## Measured

- Unit tests: 1205 passing (after merging the integration branch). Build OK, JS ≈ 6.5 MB raw (was ~6.1 MB before
  the sweep wave; most growth is other areas). `tests/e2e/photoSpots.spec.ts` 28/28 (desktop + mobile-landscape),
  `boot.spec.ts` 5/5 desktop; no console errors besides font 403s from the dev server's allow list.
- FPS: not measurable here (SwiftShader). Shader cost added per lit fragment on High/Medium: window rooms
  (≤ 30–95 m), awnings, roof finishes, foliage noise; Low skips rooms/stripes/scallops/bump and has 2-octave clouds.
  Extra passes: one scene target + output pass on every tier (FXAA adds one on Medium/Low).

## Remaining (next sweep)

- Real-GPU check of PostFX cost (MSAA on half-float target on High; extra passes on Low phones).
- Saray / Great Mosque details remain reconstructions — need G's photos. Baked bazaar is sparse (data).
- Tree crowns are still two domes per tree; a proper low-poly crown in the pipeline would read better.
- Window rooms could use night lighting when a day/night cycle exists.
- Re-bake the city once data/ is available, verify the baked alem, then remove the runtime finial pass.

## Round 2 (lead, 2026-10-11 afternoon): building frames + accurate streets

- Research for frames (web, 2026-10-11): little Slemani-specific material online beyond the existing
  `docs/slemani-streets-look.md` sources. Confirmed: Malkandi stone as the 1960s–80s facing; brick from the
  1950s; concrete block + softer local limestone after the 1956 cement plant —
  [SJES: building materials and architectural identity, Sulaymaniyah](https://sjes.univsul.edu.iq/article?id=88).
  Contemporary local work keeps light brick/stone (e.g. [Bakrajo House, Zakaa](https://www.dezeen.com/2022/07/16/flowing-brick-facade-bakrajo-house-zakaa/)).
  Window surrounds / aluminium frame colours / railing colours remain UNVERIFIED regional knowledge — G's photos needed.
- **Streets audit + junctions** (`docs/street-audit.md`): per-class widths/lanes measured on the baked nav
  (50,555 edges); residential/living streets lose the dashed centre line; arterials ≥ 12 m paint an even lane
  count so the double yellow sits between lanes. Runtime junction overlay (`junctionGeometry.ts` pure + `Junctions.ts`):
  rounded junction asphalt over the overlapping ribbons, zebra crosswalks on major arms, right-hand stop lines;
  ~400 junctions / ~350 crosswalks around Sara Square; built at chunk load under a 2 ms budget. Same geometry is
  bakeable (`CITY_BAKE_JUNCTIONS=1`, runtime skips baked chunks). Adversarial review fixed slope cracks, empty-edge
  crash, stale neighbour set, per-frame allocations, post-travel pop-in. Open: roundabouts (no flag in data, no
  islands), all edges two-way, nav vs painted lane counts on 11/24 m roads, narrow residential sidewalks.
- **Building frames** (`FacadeFrameSchema` per style in `content/facades.ts`, FacadeMaterial): one frame language
  per style — window surrounds (plaster, dressed stone on render by `stoneShare`, smooth stone on ashlar, cream
  stone on brick) with a dark reveal, deeper head and projecting sill + shadow; arched surrounds on arched styles;
  window-frame and railing colours drawn only from the style's own set (no more global random palette); balcony
  slab edges in the surround material; cornice band with shadow line; shopfront piers, steel guide rails and a
  grey/wall-matched shutter box. Review fixed arch-edge aliasing, cornice over top-floor windows, two hard edges,
  and cut the per-style select chains 420 → 290 (`styleRuns`). Before/after at sara_square, salim_street,
  great_mosque_street, bazaar + close poses. All frame colours/sizes are UNVERIFIED art direction (G's photos).
  Known, pre-existing: window bays ignore building corners (a window can wrap a corner); some buildings keep a
  storey of blank wall under the roof (`floorFits`). No quoins (the shader can't see corners).

## Notes

- Unit test `walkerCrowd.test.ts` failed once under heavy CPU load (4 browsers) and passed on rerun — timing-
  sensitive, not in my area.
- After merging the integration branch, `npm ci` is needed (`@fontsource/roboto` was added there).
