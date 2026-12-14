# FPS-LOOP handoff (fps agent)

Log with numbers: `FPS-LOOP.md`. Probes are in the scratchpad `fps/` (spots.mjs, ro.mjs, ab.mjs, cmp.sh); copy them, they import playwright from the `release` worktree.

Shipped: phase 1 (far shadow cascade takes big casters only via `BIG_CASTER_LAYER` + `LIGHTING.shadow.bigCastersFromCascade`; empty `InstanceBatch` meshes hidden).

Phase 2 shipped (see log): rooms under the street, parked event people and far givers no longer draw. Shared-geometry pool judged not worth it now (see log).

Next, in order: see "Ranked plan" in `FPS-LOOP.md` (shared-geometry crowd first).

Gotchas: `?tier=` forces a tier and turns the governor off (stable numbers). `renderer.renderObject` can be wrapped to count draws per pass (`ro.mjs`); `info.render.drawCalls` does not count empty instanced draws. The machine load (10-25) makes wall time useless: use same-block A/B and counts. A visibility change on a mesh that `compileAsync` should compile must be checked with `late.mjs` (post-HUD program links: High 2, Low 0).
