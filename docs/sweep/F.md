# Lane F sweep — screen, settings, sound (G07, G19, G22)

_2026-11-13, branch `gameplay/lane-f`. Wiring for files lane F does not own: `LEAD-REQUESTS.md` (F1–F9)._

- **G07** rotate card on upright phones (`ui/screens/RotateCard.tsx`, mounted as the `screen` HUD slot), fullscreen +
  landscape lock in the top bar, install row in the pause menu (iPhone: Add to Home Screen line), screen wake lock,
  map list as a bottom sheet upright, 48 px menu targets upright, `haptics.ts`, `mobile-portrait` Playwright project
  (`tests/e2e/screen.spec.ts`). No service worker and no ADR: the manifest existed and nothing new is cached.
- **G19** Comfort block (Controls tab) + effects / city volumes (Sound tab); keys in `Settings.ts`, read back key by key
  (`parseSettings`); invert, keyboard sprint hold / toggle, left-handed touch, larger text applied via
  `ui/screens/comfort.ts`. Reduced violence: off by default (today's behaviour) for G.
- **G22** footsteps by speed and surface (`modules/footsteps.ts`, `footstepInterval` in `mapping.ts`), patches `sip`,
  `chime`, `clink`, `spill`, `sputter`. Siren (G14) left for lane B's wave.
