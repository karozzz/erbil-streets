# Sweep: day and night cycle

Owner: day/night sweep session (branch `claude/sweep-daynight`). The lead integrates; STATE.md belongs to the lead.
Design: [ADR-034](../adr/034-day-night-cycle.md).

## Done

- **Clock** (`game/world/TimeOfDay.ts` `GameClock`, `content/timeOfDay.ts`):
  - Day length is 48, 32 or 16 real minutes per in-game day (setting: slow / normal / fast). New sessions start
    at 16:30.
  - "Freeze time of day" holds the clock at an hour picked with a slider (Display tab).
  - Probes hold the clock at 15:30, so other sessions' photo spots keep the old afternoon look. `?time=HH[:MM]`
    overrides that, and `window.__shar.game.setTime(h)` sets the hour and holds it there (`game.timeHours` reads it).
- **Sun and moon** for 35.56 °N, day 120 (end of April), solar noon at 11:57:
  - Sunrise is about 05:10 and sunset about 18:40, so 18:30 is golden hour.
  - The moon is full and on a tilted path, up all night.
  - One shadow light hands over from sun to moon at zero intensity. Its elevation is clamped to ≥ 10°.
- **Look by sun elevation**: 8 keys from deep night to noon cover sky zenith, horizon and haze, sun glow, light
  colour and intensity, hemisphere light, exposure, cloud colours, stars, and the colour grade (contrast, saturation,
  split tints, lift). The noon keys reuse `LIGHTING` and `POSTFX`.
- **Sky** (`Sky.ts`):
  - Uniform-driven gradient with a fade into the haze colour at the horizon, a moon disc and halo, and a hashed
    star field that fades near the horizon and the moon.
  - Clouds are tinted by the time of day. At night the undersides are faintly warm from the city glow.
  - Fog follows the haze colour. At night the haze is darker than the sky glow, so the mountains keep their
    silhouette.
- **Grade and exposure**: `PostFX.setGrade` uses uniforms (no rebuild), and `toneMappingExposure` is set per frame.
  Night has cool shadows and warm highlights, with exposure 1.65 so it stays dark but readable.
- **City at night** (`FacadeMaterial.ts`, additive edits only):
  - The lit-window share follows the clock: 3.5 % by day, about 36 % at 22:00, 8 % at 03:00. It has its own hash,
    so curtained rooms glow too. The glow is warm and tungsten-coloured.
  - Daylit rooms go dark at night.
  - Far facades show whole lit window cells, which average out beyond ~1.3 km.
  - The open-shop share follows the clock: all open until 22:30, 45 % at midnight, 18 % at 02:00. Open shopfronts
    and backlit signs glow. Glass reflections follow the sky's brightness.
- **Street lamps** (`TimeOfDayLamps.ts`): lamps are found in each chunk's merged props mesh by their head vertex
  colour.
  - Emissive heads on every tier.
  - Medium and High add one merged additive light-pool mesh and one billboard halo mesh for all loaded lamps
    (2 draw calls), both hidden by day.
  - High adds 4 real point lights on the nearest lamps. The count is fixed per tier, so dusk causes no recompile.
  - The lamps ease on over 1.6 s when the night factor passes 0.18.
- **Headlights**: `nightLightsOn()` / `nightFactor()` in `nightUniforms.ts`. `PlayerCar` is NOT edited, because the
  vehicles branch adds `car.headlights`. Once that is on integration, the lead adds one line in
  `Game.stepTimeOfDay`: `if (this.car) this.car.headlights = nightLightsOn();`. Traffic lamps are fixed vertex
  colours with no switch, so a night emissive term for them is still open.
- Settings rows plus 6 i18n keys in ckb / en / ar (`settings.daySpeed*`, `settings.freezeTime`,
  `settings.timeOfDay`). The ckb and ar keys are drafts for G.

## Shared files touched (minimal, additive)

`FacadeMaterial.ts` (night inputs), `Game.ts` (rig and lamps hook, `setTime`, settings), `main.tsx` (`fixedHour`),
`state/Settings.ts` (3 fields), `ui/screens/SettingsPanel.tsx` (2 rows), and the locales.
`RoadMaterial.ts` is not touched: the lamp pools are their own mesh.

## Measured (SwiftShader CPU rendering, 640×360, sara_square; FPS here is not representative)

| Tier   | Draw calls 12:00 | Draw calls 21:00                                                          | Triangles 21:00 vs 12:00 | Clock step   |
| ------ | ---------------- | ------------------------------------------------------------------------- | ------------------------ | ------------ |
| Low    | 104              | 104 (no extra pass / mesh)                                                | ±0                       | < 0.1 ms p95 |
| Medium | 157              | 159 (pools + halos)                                                       | +1.4 k                   | < 0.1 ms p95 |
| High   | 210              | 237 (the moon's shadow frustum covers other chunks, plus pools and halos) | +27 k                    | < 0.1 ms p95 |

- Draw calls by day are unchanged from before the cycle, because the lamp meshes are hidden and everything else
  is uniform reads.
- Per-frame JS for the clock, the uniforms and the lamp update is < 0.1 ms p95, with no per-frame allocation in the
  model.
- High re-bakes the environment map at most every 4 s while the sky moves (dawn and dusk).
- No shader recompiles over the hours: every time-dependent value is a uniform, and the light count is fixed per tier.

## Adversarial review (fixed)

- Shadow direction popped at dawn and dusk, because sun and moon handed over at about 0.1 intensity. The light is
  now zero exactly at the flip, and a test sweeps the whole day.
- Per-frame garbage removed: the grade closure, direction arrays and key pair, and the `hourCurve` sort.
- The environment re-bake reuses one scene, material and PMREM target (`SkyEnvironmentBaker`), so dusk causes no
  graph rebuilds.
- `setTime` and a tier change bake the sky light at once instead of up to 4 s late.
- Lamp pools and halos skip the scene fog and fade with the haze factor instead. Before, fog turned them into
  orange squares at dusk.
- The silver lining of clouds by day is exactly as before.
- Settings changes such as volume no longer drop a `setTime` hold.

## Open questions for the lead

- At the probe hour (15:30, day 120) the sky, exposure and grade equal the old look, but the shadow direction is not
  the old `SUN_DIRECTION`: about 38° elevation from the west, against the old 44.6° from the south-west. No hour on
  day 120 matches it, so photo-spot shadows move. Change `dayOfYear` / `probeHour` in `content/timeOfDay.ts` if
  that matters.
- With `?time=` active, the Settings freeze toggle does nothing (the probe wins).

## Screenshots

Contact sheets in `docs/screenshots/daynight/` (`<spot>-1920.jpg`, `<spot>-915.jpg`; columns 06:00, 12:00, 18:30,
21:00, 00:00) for sara_square, salim_street, great_mosque_street and city_panorama, tier Medium, all with no console
errors. Golden hour at 18:30, warm lit windows and shops, lamp pools and halos, stars, and the mountain silhouettes
at night all read well. Weakest view: city_panorama at night, where the far city is a moonlit grey mass with few
visible lights.

## Remaining

- Real-GPU check of the night frame cost on a phone (Medium: 2 additive meshes; pool overdraw is small).
- Moon phases, weather, per-lamp switch-on stagger, lamp pools on sloped streets (pools are flat discs 0.18 m
  above the estimated ground).
- Lamp detection depends on the lamp head colour in `tools/city/11-chunk-bake.ts`. Keep it in sync with
  `STREET_LIGHTS.headVertexColor`.
- G review: the ckb / ar setting strings; whether 16:30 is the right start hour; night brightness on a real phone.
