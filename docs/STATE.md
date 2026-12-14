# STATE — Erbil Streets

_Last updated: 2026-11-18 · keep ≤ 150 lines; archive old notes to `docs/history/` (Slemani-era state: `2026-11-18-state.md`)._

## Where we are

Erbil (Hewlêr) free roam, live at https://erbil-streets.vercel.app (alias gtahawlerkaroz.vercel.app). No story yet:
`STORY_AVAILABLE = false` (`src/content/story.ts`); the Slemani story, interiors and missions stay as test data only.

- **World**: whole city inside the 120 m ring, baked (`public/city`, served by the Worker `erbil-streets`, ADR-039).
  27 hand-made Blender landmarks (Citadel shell + walkable inside, bazaar, parks, towers, malls, stadium, airport),
  realism textures on landmarks (ADR-044), living water and fountain jets (ADR-052), trees by species (ADR-051).
- **Play**: on foot / drive / fly, 5 drivable car classes, weapons + wheel, heat with police on foot and in cars,
  side jobs (tea tray, bread round, guest ride), time trials, tailor / barber / workshop, homes, food stalls, XP and
  levels, phone, photo mode, map with landmark fast travel, city events (Fridays, Newroz).
- **Rooms**: Bazaar teahouse, Shar Park family café, bazaar spice shop, Citadel Textile House museum.
- **Saves**: local profile with backup slot. Accounts are OFF (`/api/auth/config` → `enabled:false`): Google OAuth
  client for erbil-streets.vercel.app + `wrangler secret put GOOGLE_CLIENT_ID/SECRET` still owed (owner).

## Deploy

Vercel is NOT connected to GitHub. From a checkout with `.vercel/project.json`: push `main`, then
`rm -rf dist test-results && vercel deploy --prod --yes`. A `public/city` change also needs `npm run worker:deploy`.
Never `vercel build` locally. Loop lanes, lock and gates: `~/dev/erbil-streets-lanes/LOOP-RULES.md`.

## Numbers (2026-11-18, live site, M4 Mac, Chrome real GPU, WebGL2)

| Tier                              | HUD    | MB before HUD | Bazaar fps / draws / tris           | Citadel          | Sami Park        | JS heap |
| --------------------------------- | ------ | ------------- | ----------------------------------- | ---------------- | ---------------- | ------- |
| High                              | 11.7 s | 7.0           | 51 / 349 / 2.5 M (one 417 ms hitch) | 34 / 396 / 4.2 M | 40 / 315 / 2.1 M | 388 MB  |
| Low                               | 5.3 s  | 4.8           | 60 / 118 / 0.6 M                    | 60 / 137 / 0.7 M | 60 / 93 / 0.6 M  | 258 MB  |
| Medium, phone viewport (emulated) | 6.7 s  | 6.7           | 60 / 188 / 0.9 M                    | 60 / 238 / 1.4 M | 60 / 169 / 1.0 M | 383 MB  |

Unit 2,247 passed; e2e (real GPU) 130 passed / 28 skipped (Slemani story specs) / 0 failed. **Never measured on a
real phone.** Main bundle 83 KB gz + Game chunk 278 KB gz; city 164 MB on disk.

## Next (ranked)

1. ~~Spawn in the Citadel quiet zone~~ (owner, 2026-11-18): new games start at `FRONT_DOOR.start` (36.1896,
   44.0123), ~300 m east of the Shar Park plaza and ~58 m clear of every quiet zone; `activityZones.test.ts` guards it.
2. Real-phone session (iPhone + mid Android): fps, heat, memory (heap ~385 MB on Medium), touch feel.
3. Erbil missions: spec G17 "A day in Hewlêr" in `docs/GAMEPLAY_BACKLOG.md`.
4. High-tier frame cost (fps lane ranked plan in `docs/sweep/FPS-LOOP.md`: shared crowd geometry first).
5. Load: start view now warms with parallel program builds and waits for no landmark model (ADR-053; cached boot 1.3–4.3 s locally). A returning player skips the title and the Continue glide: play starts where they stopped, that spot loading first behind the loading screen (title only for a new player or a sign-in notice; Quit to title still reaches it). Left: 1.1 MB Rapier wasm ahead of the first chunks, main-thread shader generation hitches (100–280 ms) as new kinds stream in (`docs/sweep/PERF-LOOP.md`).
6. Blender fixes owed: `docs/sweep/BLENDER-FIX-HANDOFF.md` "Next, in this order" (11 landmarks not yet looked at).
7. Nav re-bake for buildings standing in car lanes (`docs/sweep/WORLD-LOOP.md`; touches `public/city`: owner go).
8. WebGPU: crowd pipelines exceed 8 vertex buffers (ADR-024, opt-in only).
9. Realism roll-out to city terrain and baked facades (`docs/sweep/REALISM-HANDOFF.md`).
10. Housekeeping: split `src/game/Game.ts` (4.1k lines); port the skipped story e2e specs once Erbil missions exist.

## Pending G reviews

- [ ] **Erbil text in place of Slemani** (2026-11-18): `studio.nameHint` en "2–20 letters." (Mam Rahim removed);
      `intro.arrive` en "Welcome to Hewlêr. The tea is always warm here." ckb «بەخێربێیت بۆ هەولێر. لێرە چا هەمیشە
      گەرمە.» ar «أهلاً بك في أربيل. الشاي هنا دافئ دائمًا.»; barber `shop.barber.title` "Neighbourhood barber" ckb
      «سەرتاشی گەڕەک» ar «حلّاق الحي». Poem pages still honour Slemani's poets (`poet.*.line`): keep, or Erbil poets?
- [ ] **Real place names on the map** (2026-11-17, owner's request, against the no-real-business-names rule): the hand-made landmarks show their real names (Family Mall, Majidi Mall, Royal Mall, Nishtiman Bazaar, Gulan Park, Empire World, Diamond Towers, Divan Erbil, Erbil Rotana, Erbil International Hotel, MRF Quattro, Tulip Towers, Naz City, E1 Tower, Erbil International Airport, Ava TV Studios) in `place.*` and the taxi lines; keys keep the old neutral ids. ckb/ar spellings are drafts.
- [ ] **Old cemetery inside the white bazaar block** (2026-11-17, hand model `nishtiman_cemetery`, uncommitted): the meadow in the middle of the L is now the real old Muslim burial ground (bare earth, ~900 plain tombs without lettering or symbols, walled family plots, boundary wall with 2.2 m gates). Tombs are solid, no car fits the gates, and landmark `nishtiman_cemetery` is a no-weapon + sacred zone (r 120 m). OK to show a cemetery at all, and is the zone right?
- [ ] **TV broadcaster's office with a real logo** (2026-11-17, hand model `ava_media`, map place `tv_station` "Ava TV Studios", uncommitted): built at the owner's request with the real AVA Media mark (hall front, hall side, roadside totem; no lettering), against the no-real-logos rule: confirm before it ships. Plot and facade are a stand-in: the real office is on Pirmam Road beyond the built map and no photo of its outside was found, so it stands on a free field on Pirmam Street 300 m before the north-east map edge as a plausible modern broadcaster. A map pin and a photo would let it be redone like the real one. ckb/ar place names are drafts.
- [ ] **Textile House museum** (ov/museum, free roam): name for G: `interior.citadel_textile_house` en "Textile House", ckb «ماڵی چنین», ar «بيت النسيج» (generic, no real institution). Door 36.190234, 44.009989 facing 298° on the real WNW façade of the Citadel's restored textile-museum house, on the lane that leaves the main street at Blender (16,-103) (the house is set back ~45 m east of the main street, so the door is not on the main street itself: OK?). Inside the Citadel quiet zone via `quietZoneOk` (museums only; weapons stay off). Hours 09–17, first visit +30 XP once per profile, purple map square. ckb/ar drafts in `src/ui/features/museum/strings/`: `museum.read` («تابلۆکە بخوێنەوە» / «اقرأ اللوحة»), `museum.firstVisit`, `museum.plaque1-3` (kilims flat-woven on simple looms, often by women at home; geometric motifs passed mother to daughter; plant dyes: madder red, indigo blue): accurate and respectful? Glass cases are open brass frames (no transparent glass material).
- [ ] **Car customisation** (ov/custom, workshop tabs) ckb/ar drafts in `src/ui/features/workshop/strings/`: `workshop.custom|fitFor|tab.*|kind.*|mod.*|note.fitted|locked`, paints `sand|olive|sky|copper`; ckb «جەنت» for rims, «ڕەشکردنی جام» for tint, «دایبنێ» for "Fit". Prices (IQD) and unlock levels in `content/workshop.ts` are guesses.
- [ ] **Photo mode** (ov/photo2) ckb/ar drafts in `public/locales/*/features.json`: new `photo.hintPad` (gamepad controls), `photo.hintTouch` second half (two fingers move the view).
- [ ] **Erbil teahouse + family café** (ov/teahouse, ov/teahouse2, free roam): `interior.erbil_chaikhana` ckb «چایخانە» / ar «مقهى شاي»; door 36.18713, 44.00916 facing N south of the Qaysari Bazaar; patrons men of all ages (choxa elders, tracksuit, casual, suit). New `interior.shar_family_cafe` ckb «کافێی خێزانی» / ar «مقهى عائلي», door 36.1892, 44.00697 facing E onto the path on Shar Park's west edge (~330 m from the Citadel's centre); seats two women friends (hijab + modern), a husband and wife (suit + abaya), a mother (kras) with her child: dignified enough? `prompt.doorClosed` ckb «داخراوە — کاتژمێر {{time}} دەکرێتەوە» / ar «مغلق — يفتح الساعة {{time}}». Hours = food stalls (shut 02–07); the counter's food panel now titles itself with the room's name.
- [ ] **Bazaar spice shop** (ov/shop, free roam): `interior.erbil_spice_shop` ckb «دوکانی بەهارات» / ar «محل بهارات», door 36.18706, 44.00892 facing N on the lane south of the Qaysari Bazaar, hours 09–21 (closed prompt reuses `prompt.doorClosed`), a choxa elder behind the counter.
      `bazaarShop.*` drafts in `src/ui/features/bazaarShop/strings/`: kleicha «کلێچە»/«كليجة», mountain honey, spices, black tea; prices 1,500–6,000 IQD are guesses; refusals incl. `carrying` (cap 5). Right goods/prices for a bazaar shop?
- [ ] **Time trials** (G11, `races.*` ckb/ar drafts in `src/ui/features/races/strings/`): route names «شەقامی ٦٠ مەتری / ١٠٠ مەتری / گوڵان / ڕێگای فڕۆکەخانە» and which OSM street is which ring (60 m = Kurdistan St ring r≈1.5 km, 100 m = Peshawa Qazi St r≈3–4.8 km: GUESS from map.binz); medal times are first guesses; «پێشبڕکێی کات» for "time trial". Follow-ups `races.busy` / `races.retry` (ckb «دووبارە», ar «إعادة») are drafts too; the two airport interchange checkpoints follow the one-way GPS route round the loop ramp.
- [ ] **Overnight 2026-11-15 (from OVERNIGHT.md)**: ckb/ar draft strings (`controls.*` rebinding, `job.*`/`xp.perk.smartWear`/`shop.locked`, `food.offerTea`, `map.legendYou/Enemy`, `settings.resolution/shadows/crowd`, world-sign trades + ads + plate region word); new tailor word «بەرگدروو»; Mudhafaria park's 6 white busts; Jalil Khayat turquoise/cobalt tile bands and the night floodlights on the mosques; taxi livery (still unverified); fictional plate layout; Iraqi flag pole on Parliament (left bare: add or not); Citadel east side y -110..-60 (survey says ruin, photo shows restored shop-houses: override?); quiet zones cooling heat while watched?; numbered streets shown as "Street 13" (or blank?); bakery spots are guesses.
- [ ] **Creator facial hair + build** ckb/ar drafts: `creator.facialHair` (ckb «ڕیش و سمێڵ»), `creator.facialHairs.none|
moustache|beard` (ckb «تاشراو / سمێڵ / ڕیش»), `creator.build`, `creator.builds.slim|average|heavy` (ckb «باریک /
      مامناوەند / پتەو», ar «نحيف / متوسط / ممتلئ»: "heavy" kept polite as sturdy). `creator.moustache` removed.
- [ ] **Tips** ckb/ar drafts: `tips.map.keyboard|touch` second half (pick a landmark / fast travel), `comfort.replayTips*`.
- [ ] **Side jobs** ckb/ar drafts: `job.*` tea/bread/guest/quiet/locked/today/streak, `xp.perk.guestJob|breadJob`.
- [ ] **UI polish pass** (ov/ui, no new strings): in ckb / ar check the map tabs (now ellipsis when narrow), the
      tailor / barber panel as a bottom sheet on an upright phone, and safe-area padding on a notched phone held in RTL.
- [ ] **Gameplay strings** (ckb / ar drafts): `food.*`, `home.*`, `list.*`, `xp.*`, `policeStop.*`, `policeCars.*`,
      `carCondition.*`, `workshop.*`, `screen.*`, `comfort.*`, `stats.meals/nights/repairs/resprays`, the two milestones and
      `common:vehicle.zagros_suv/bazaar_pickup/line_minibus` (fictional names). Patrol livery + lens colours, siren tone.
- [ ] **Reduced violence** setting default (off as shipped); stall food names and prices; home prices and levels.
- [ ] **Names for G to decide** (`place.domed_mall`, `five_towers`, `crescent_towers`, `tall_tower` …): moved to `docs/history/2026-11-15-state.md`.
- [ ] **Landmark map strings** (ckb/ar drafts): `place.mudhafaria_minaret` (ckb «منارەی چۆلی»), `place.st_joseph_cathedral`,
      `place.three_towers` (new neutral name for the lens towers) + taxi line, `map.landmarks`, `map.landmarkTravel`.
- [ ] Sami Park **memorial** (no lettering, 21-ray sun, no-weapon r 60 m); **name for G**: `place.airport` + taxi.
- [ ] Kurdistan Parliament: neutral exterior-only scenery, flag on its pole; ckb/ar place + taxi strings are drafts.
- [ ] Kurdistan flags (21-ray sun) on the Citadel, Parliament, both malls: read correctly, no AO square any more.
- [ ] Franso Hariri Stadium: the east stand spells "ERBIL" and "CLUB" in seat colours, as the real one does
      (no logo or signboard text elsewhere). Keep, or plain seats?
- [ ] Combat wording (ckb/ar drafts): weapon names, "knocked out", heat, prompts — `public/locales/*/common.json`
      (`weapon.*`, `hud.*`, `prompt.*`, `touch.*`); police uniform colours (`POLICE_LOOK`); is shooting adults OK as
      shipped, or should a "reduced violence" setting be default (GDD §6.4)?
- [ ] Map place names (`place.*` keys in ckb/ar/en; neutral "Tower District" / "Amusement Park" instead of business
      names) and the new `map.*` strings; screenshots `docs/screenshots/latest/*-map.png`, `*-fast-travel.png`.
- [ ] Kurdish text review: draft strings in `docs/CULTURE.md` → "Kurdish text review".
- [ ] **Quiet zones** now = every no-weapon landmark + 40 m (`landmarkZones`, `quietMargin`): new zones `mudhafaria_minaret` r 45 (the minaret stood outside the park's circle), `shar_park_khanaqa` r 35; Jalil Khayat r 95. Right places, right radii?
- [ ] Search-circle tip `searchCircle.hint` ("They lost you. Leave the circle."), ckb/ar drafts in `src/ui/features/searchCircle/strings/`.
- [ ] New ckb/ar drafts: `prompt.stopping` (car braking to let you out), `controls.action.walk` (Alt).
- [ ] Save toasts ckb/ar drafts: `acct.notice.restored` (backup used), `newerLocal` (browser copy beat the cloud), `storageFull`.
- [ ] Taxi livery (currently white + yellow roof sign, UNVERIFIED), curb paint, Appendix C questions.
- [ ] **Street greetings** (ov/greet) ckb/ar drafts: `barks.*` (20 lines + `barks.dir.*`) in `src/ui/features/barks/strings/`, prompt `features:barks.prompt` («سڵاوکردن»); tone of the 3 driving complaints («هێواشتر برا…»).
- [ ] **Onboarding tips** (ov/onboard) ckb/ar drafts in `public/locales/*/common.json`: `tips.greet|jobs|race.*`, `tips.chip.phone`, `front.facts.hewler|minaret|textiles|samiPark|sharPark` (loading "Did you know?"; check Gökböri/800-year date, Sami Park ex-base), `features:comfort.showTips(Hint)`; `tips.map.*` ckb/ar still lack the new "landmark / fast travel" half (en only); `tips.talk|car|sprint.keyboard` now say `{{key}}` (the bound key) in all three.
- [ ] **Photo mode polish** (ov/photo) ckb/ar drafts in `public/locales/*/features.json`: `photo.time` («کاتی ڕۆژ» / «وقت اليوم»), `photo.grid` («تۆڕی سێیەکان» / «شبكة الأثلاث»), `photo.mark` («ناو لە گۆشە» / «الاسم في الزاوية»), `photo.look.cool` («بەیانی فێنک» / «صباح بارد»); `photo.hint` ckb/ar still lack the new "G grid" key. Saved files now `erbil-streets-*.png`.
- [ ] **Accessibility** (ov/a11y, settings v4) ckb/ar drafts in `src/ui/features/a11y/strings/`: `a11y.*` — «دەستڕاگەیشتن» / «إمكانية الوصول», «ژێرنووس» for captions, colour-blind names (ckb transliterated «دیوتێرانۆپیا…», ar «عمى الأخضر / الأحمر / الأزرق»), «کەمکردنەوەی بریسکە» / «تقليل الوميض».
- [ ] **City events calendar** (ov/events, `content/cityEvents.ts`, `?event=newroz|friday`) ckb/ar drafts: `features:city.today.*` («ئەمڕۆ لە هەولێر» / «اليوم في أربيل») in `src/ui/features/events/strings/`, `barks.newroz.0-2` («نەورۆزت پیرۆز بێت!» / «نوروز مبارك!»). Check: Newroz sites (3 in Sami Park; Shar Park is inside the Citadel/Khanaqa quiet zones, so no fires there), flag drawing (21-ray sun), dancers' look and pace, bulb colours, Friday noon core ×0.55.
- [ ] **Hospitality** (ov/gifts, `content/hospitality.ts`): B by a calm adult gives tea/spices (3 a day earn 15 XP), home pantry (6) = +25 armour per rest, guest ride + tea pack = +1,000 IQD tip. ckb/ar drafts: `features:barks.gift` «دیاری بدە»/«قدّم هدية», `barks.gifted.*`, `barks.gift.0-2` («دەستت خۆش بێت…» / «تسلم إيدك…»), `home.pantry/stock/pantryRest` («کۆگای ماڵ» / «المؤونة»), `job.paid.guestTea`. Warm enough? Right word for pantry?
