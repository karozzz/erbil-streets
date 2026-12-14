# Handoff — realistic characters (branch `feature/realistic-characters`, not merged)

## Session 5 (2026-11-15, branch `ov/creator`) — player hair, beard, build

- Character save: `beard` (bool) + `build` (0–2) with zod defaults (old saves parse clean; `salvageCharacter` no longer
  counts a defaulted field as usable). Creator facial hair radio (none / moustache / beard) replaces the moustache switch;
  build radio under clothing (tailor). Barber charges `moustache` once per facial-hair change; tailor `build` 600.
- Realistic player: `playerLook` maps the creator hair style to a model tag (`REAL_HAIR`; `none` = shaved, brows stay),
  facial hair (men) and build; `playerGeometry` = lod0 (tags 0/1) + only the lod1 pieces shown (tags 2–5, decimated like
  the near crowd), widened in x/z with the joints scaled to match. No re-pack, no Blender, model bytes unchanged.
- Procedural player now shows the beard too (`characterLook`).
- Left: alt hair/beard on the player are near-crowd density (fine at play distance, coarse in photo mode close-up: a
  lod0-density `variety()` pass needs one Blender run); age face tint (realistic player ignores skin tone today); beard
  edge softening; in-game check of the looks.

## Session 4 (2026-11-15, branch `ov/cast-variety`) — crowd variety
- Each crowd person draws a **look** (`pickLook`, content/realisticHumans): one of up to 3 hair styles, facial hair
  (none / moustache / moustache + beard; men 35/30/35, shal elders 15/45/40), and a build (width 0.93 / 1 / 1.09,
  30/40/30; height already varies by outfit scale). Packed into the free colour slot 7 (`encodeLook`); the crowd
  shader collapses the other looks' pieces (`_RIG` z = tag: 1–3 hair, 4 moustache, 5 beard) and widens x/z
  (`createCrowdMaterial({ shape })`). Hair, brows and beard now take the person's hair colour (`hairGain`; the
  build levels every hair texture to mean 0.25 sRGB), so elders from `HAIR_ELDER` read grey.
- Build: `variety()` adds 2 alt CC0 hairs per modern man (short01–04), 1 for the bareheaded shal, bob01 + ponytail01
  for woman_modern; `step_beard` copies the face skin (chin/jaw/cheeks or upper lip) 2.5–4 mm out with a streak
  texture. Alt pieces live in lod1/lod2 only (lod0 = player unchanged); LOD budgets apply to one look.
- Cost: download +132 kB geometry, +327 kB albedo (+0.46 MB, all ten); GPU textures unchanged (same atlases);
  lod1 vertices +5–50 % on models with alt hair (woman_modern 7.9k tris carried, 5.2k shown). Not measured in game.
- Previews: `data/characters/<id>_preview_{front,side,back,v2_front,v2_three,v3_front,v3_three}.png` (v2 = hair 2 +
  moustache, v3 = hair 3 + full beard).
- Left: beard edges follow the coarse face mesh (jagged up close; crowd only); no beards/hair choice for the player
  in the creator; no age skins (old faces) beyond grey hair; in-game check + perf run of the new looks.

## Session 3 (2026-11-14) — cloth, headscarf, item 6 measured

- `014e9317` **Matte cloth**: cloth slots 2/3/5/6/7 roughness 0.96, metalness 0 (`clothRoughness`); the build writes
  albedo alpha < 1 (down to `SHINE_ALPHA` 0.7) on shiny texels only — kras sequins/embroidery/hem band, kawa gold braid,
  coins — read as roughness 0.42 + metalness 0.35 (`shine*` in content). CC0 alpha is binarised so nothing else shines.
  Weave normal 6-texel plain + 12-texel twill (survives the half-size normal atlas), added over re-cut CC0 folds. Eyes
  moved to slot 0. Sharwal shape untouched. Blender previews now use the same roughness + normal map (darker, honest).
- `c575e440` **Headscarf** (`step_scarf`): loose smoothed shell over crown and gathered hair, relaxed oval face opening,
  a fall that starts under the chin at the front and at the bun at the back, hangs straight past the nape, over the
  shoulder tops, settles on back/chest with folds, longer end over the left shoulder. Burgundy + olive added to the
  hijab crowd palette (7 colours). Test `headscarf` fails on a nape-hugging scarf (nape/bun depth 0.47 old, 0.74 new).
- `fd4d876d` **Crowd share 1.0** + **lazy normal maps** (`RealisticModel.normal()` loads on `wear()`; crowd never
  used normals) + lineup tool shows all ten (`tools/lineup/lineup.html?set=real`).
- Numbers (dev server, Chrome/Metal uncapped, street by Shar Park, 600 frames, A/B interleaved; other agents' Chromes
  were loading the GPU, runs > 20 ms dropped as contended):
  | config            | median ms (pairs)                                         | tris   | draws |
  | ----------------- | --------------------------------------------------------- | ------ | ----- |
  | High 320, old     | 12.7 / 13.1 · 9.9 / 11.3                                  | 2.29 M | 253   |
  | High, share 0.6   | 13.3 / 13.3 / 13.9                                        | 2.48 M | 277   |
  | High, share 0.8   | 11.2 / 13.0                                               | 2.67 M | 280   |
  | High, share 1.0   | 10.5 / 12.9 (pairs with 9.9 / 11.3 old) → **+0.6–1.6 ms** | 2.80 M | 263   |
  | Medium 170, old   | 7.8 / 8.0                                                 | 1.56 M | 191   |
  | Medium, share 1.0 | 8.2 / 8.3 → **+0.3 ms**                                   | 1.80 M | 202   |
- Download (`?chars=real`): geometry 2.71 MB + albedo 4.01 MB + one normal ≈ 0.16–0.2 MB ≈ **6.9 MB** (was 8.1 MB with
  all ten normals). GPU: textures +11 (10 albedo + 1 normal; was +20); albedo 2048² ETC1S+alpha → ETC2/BC7 ≈ 5.6 MB
  each with mips ⇒ ≈ 56 MB + 1.4 MB normal (was ≈ 70 MB, estimate from format sizes, not read from the driver);
  realistic geometry on GPU 4.7 MB (`realGeoMB`, measured from the attribute arrays).
- Shots `~/Documents/ErbilLandmarks/ingame/`: cast-1 lineup of all ten (front/side/back, lineup tool, near-crowd LOD);
  desktop 1920×1080 High: cast-2/3/4 shal u shapik walking at the Citadel (front/side/back), cast-5/6/7 kras player
  walking in the crowd (side/front/back), cast-8/9/10 headscarf, cast-11 busy street; phone 915×412 Medium: cast-12..21
  in the same order. Scripts: scratchpad `c3/{perf,cast,lineup,close}.cjs`.
- Honest look vs refs: cloth now reads matte wool/cotton; the shal silhouette (wide sharwal, sash, jamana) reads
  Kurdish from the street; the scarf frames the face and falls over the shoulders like p16/p21. Still wrong: **the
  player woman's shoe pokes out behind the hem at full stride** (cast-5/8; skinned shins under a long skirt, known
  problem 5 — weight more of the shin to `hem`, or shorten the player's stride in skirts); the Citadel spot is an open
  square rather than the main lane; crowd faces all alike (one body per model); hair is a single proxy per model.

### Next

1. Phone tier: 1024 albedo (¼ of the 56 MB) — a second KTX2 per model or `basisu -resample`.
2. Hair styles (MakeHuman proxies for the 11 creator styles), beards/moustache cards, body/age variety, creator previews
   of the realistic bodies, jamana crown from above, kawa velvet sheen.
3. G: culture review of the new scarf and the colours; e2e not run this session.

## Session 2 (2026-11-14) — outfits; stopped at ~95 turns before measuring (item 6)

- Commits `ab5d1d5e` (build script + 10 models) and `6fe0ba7e` (runtime, creator, tests). All gates green: typecheck,
  lint, 1831 unit tests, build. e2e not run.
- Models (`content/realisticHumans.ts`): man_casual, man_shirt, man_jacket, man_suit, man_shal (jamana),
  man_shal_stripe (bareheaded), woman_hijab (blouse + long skirt + scarf), woman_coat (manto/abaya + trousers +
  long scarf), woman_modern (tunic + trousers, hair), woman_kras (dress, hanging sleeves, kawa with gold trim, coin
  belt, braid). Each lists the crowd outfits it stands in for (colours + `crowdShare` 0.6 of that outfit's mix) and
  the player outfits it is worn with. Tracksuit and children stay procedural.
- Build (`build_character.py`): garment `STEPS` per spec (cut, retex, undershirt, hide_legs, skirt, trousers, shal,
  sash, belt, jamana, scarf, vest, sleeves). Runner: `BLENDER_USER_RESOURCES=<scratch>/bl_user Blender -b -P ...`
  (no `--factory-startup`: it disables MPFB). Rings are measured on body + CC0 clothes (MPFB masks skin under clothes).
- Skirt fix: crowd legs of `longSkirt` bodies pivot at knee + 0.1 m (`limbPivot`); the player's skirt hem takes up
  to 40 % of the nearer shin (two bones max). Test `long skirts in the crowd` fails with the old hip pivot.
  Blouse hem flares over the skirt's top ring: no seam line.
- Colour: `clothColor` tints slots 2/3/5/6 per person (crowd: instance colours; player: creator colours via
  uniforms), near-white texels (shirts, light stripes, coins) keep their colour.
- Creator/tailor: new player outfits `m_shirt`, `m_jacket`, `m_rank_choxa_stripe`, `f_coat` (append-only), cards
  `realistic: true` shown only with `?chars=real` (`offerRealisticOutfits`), procedural fallback via `baseOutfit()`.
  Labels drafted in en/ckb/ar — **G proofreads** (کراس و جینز، چاکەت، ڕانک و چۆخەی هێڵدار، مانتۆ).
- Download: 10 models ≈ 2.7 MB geometry + 3.8 MB albedo + 1.8 MB normal (1024) = 8.3 MB. GPU estimate: albedo
  2048² ≈ 5.6 MB each with mips (56 MB) + normals 1024² ≈ 1.4 MB each (14 MB) — high; next step: load normals only
  for the model the player wears, consider 1024 albedo on the phone tier.
- Blender previews: `~/Documents/ErbilLandmarks/ingame/cast-preview-{sharwal,men,women}.png`.

### Next (in order)

1. Item 6: measure with 320 peds on desktop High (old vs `?chars=real`; lower `crowdShare` until within +3 ms; there
   are now 20 realistic batches), download + `renderer.info` memory; shots `ingame/cast-N.png`: lineup of every
   outfit front/side/back (`?set=real` lineup tool — extend it to all ten), woman walking in the crowd, headscarf
   close-up, traditional dress on the Citadel main street, busy street. Compare with refs honestly.
2. Headscarf: still tight on the skull with a stiff bib drape; wants a looser shell over the head and a softer,
   asymmetric fall (one end over the shoulder).
3. Jamana crown still reads cap-like from above; sharwal approved direction (owner asked for it) — check in game.
4. Hair styles (MakeHuman proxies for the 11 creator styles), beards/moustache cards, body/age variety (only per-model
   macro sliders now), creator previews of the realistic bodies, kawa sheen (one roughness for all parts).

### For G (culture)

- Shal colourways come from the crowd palette (grey, brown, olive, khaki, cream, charcoal) + stripes; jamana check
  tinted by headwear (black/white, grey; red-white reads Badinan/Erbil — confirm which to use in Erbil). Sash colours
  from the existing accent palette. No political colours.
- Kras: jewel colours (turquoise, crimson, gold, emerald, burgundy, violet), kawa in the accent palette (gold, navy,
  red, green), gold trim and coin belt, hair in a braid without a veil — confirm the uncovered hair is fine.
- Women: hijab (blouse + long skirt), long coat / black abaya with scarf, modern tunic over trousers uncovered.
  All long-sleeved, ankle or below-knee length.
- New outfit labels in Sorani/Arabic above.

Stopped at ~110 turns (the per-agent limit). Stage 1 is done; stage 2 is a working prototype behind `?chars=real`.

## Where things are

- References (private): `~/Documents/ErbilLandmarks/refs/people/` — `p01–p30.jpg`, `sources.txt`, `sheet-1/2.jpg`, `brief.md`.
- Route + licences: `docs/adr/045-realistic-characters-makehuman.md`, `docs/CREDITS.md` (MakeHuman CC0).
- Build: `tools/characters/build_character.py` (headless Blender + MPFB2 2.0.18) → `data/characters/` (gitignored) →
  `npm run character -- <id>` (`tools/characters/pack.ts`) → `public/models/characters/<id>.glbz|_albedo.ktx2|_normal.ktx2`.
  MPFB + the CC0 asset pack must sit in an isolated Blender user dir (`BLENDER_USER_RESOURCES=...`, never the live one):
  `Blender --command extension install-file -r user_default -e mpfb-2.0.18.zip`, then unzip
  `makehuman_system_assets_cc0.zip` into `<dir>/extensions/.user/user_default/mpfb/data/`. ~6 s per character.
- Runtime: `src/game/factories/realisticHumans.ts`, `content/realisticHumans.ts`, `OnFootPlayer.useRealistic`, the extra
  walker kinds in `CityLife`, `GameOptions.realisticHumans` from `?chars=real` in `main.tsx`. Lineup: `?set=real`.
- Test: `tests/unit/realisticHumans.test.ts` (loads the shipped files: two bones per vertex, bones at the joints, pelvis
  0.92, left limbs on −X, LOD budgets, player switch by sex).

## Shots and numbers

- `~/Documents/ErbilLandmarks/ingame/chars-1..4.png` (old row above new row: front, side, back, walk; desktop Citadel,
  desktop street, phone Citadel, phone street), `chars-5/6.png` (crowd lineup standing / walking: front, side, back),
  `chars-7.png` (Blender previews).
- Frame time, desktop 1920×1080 High, 320 peds, street by Shar Park, Chrome/Metal uncapped: old 9.4 ms median / 10.1 p95,
  new (40 % realistic) 11.1 / 13.5 ms. Triangles drawn 2.37 M → 2.66 M; draw calls 258 → 260; textures 10 → 13.
- Per model: lod0 39.6k (man) / 21.5k (woman), lod1 5.2k, lod2 1.1k tris (old near mesh ~1.5–2k). Download: man
  319 kB glbz + 340 kB albedo + 656 kB normal; woman 207 + 338 + 715 kB (2.5 MB both).
- GPU memory (estimate): 2048² ETC1S → BC7/ASTC ≈ 5.6 MB with mips per texture, 4 textures ≈ 22 MB; geometry ≈ 3 MB.

## Known problems (fix next, in this order)

1. **Long skirt in the crowd**: legs swing about the hip, so feet kick out beyond the hem (chars-6). Give skirt
   models a lower leg pivot (knee + 0.1 m) in `realisticCrowdGeometry` via a `skirt` flag in content.
2. Woman: the blouse/skirt seam is a hard line; the headscarf is a lifted copy of the head (reads as a tight hood, no
   drape or volume at the back). Model a proper scarf mesh (drape over shoulders, bun volume).
3. Normal map is used on the player only; the crowd material ignores it (fine at distance).
4. Normal KTX2 is UASTC 2048 (~700 kB): try 1024 or ETC1S + RG split as the realism branch does.
5. Player's woman: feet also pass through the skirt at full stride (skinned thighs deleted under it) — same fix idea:
   weight the shins partly to `hem`.
6. The creator's outfit/hair/colours are ignored while `?chars=real` is on (one body per sex).

## Plan to replace the whole cast (estimate)

- Outfits (8 player + crowd): 2–3 days. Casual/formal/tracksuit from MakeHuman CC0 clothes + retints; **shal u
  shapik** (wide trousers, short jacket, sash, jamana) and **kras** (long dress, vest) hand-modelled in the build
  script like the skirt (1 day each). Abaya: long loose garment + scarf.
- Hair: MakeHuman short01–04, bob, ponytail, braid, long (CC0) → the 11 creator styles map onto 8 proxies + painted
  buzz; 0.5 day. Beards/moustache: alpha cards on the face, 0.5 day.
- Crowd variety: 3 body shapes × age (young/middle/old skins) × the outfits, colours by the existing slot tint;
  children (smaller MakeHuman age) after G approves; 1–2 days + a budget check (keep ≤ 8 realistic batches).
- Animations: keep the procedural animator (no Mixamo); add knee bend to the crowd shader with a second pivot, 1 day.
- Creator + tailor/barber: swap previews to the realistic bodies, 1 day. Culture review by G of every outfit.
- Total ≈ 8–10 working days; then drop the procedural near mesh, keep it as the failed-load fallback.
