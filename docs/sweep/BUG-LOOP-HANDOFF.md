# Bug loop handoff (round 8 phase 1)

Shipped (see BUG-LOOP.md Round 8): workshop save-order fix + test, status chip clear of the radar on landscape phones (+ e2e), keyboard focus returns to the opener (+ e2e). Gameplay driven end to end with no bug found: tailor, barber, bazaar shop, time trial, bread round, weapon wheel, reload, heat.

Open:
1. Gun hit rate at point-blank in my probe was low (SMG 4/27, rifle 0/21; fists fine): unresolved, probably the probe (stale `aimDir`, circling walker). A deterministic check of `Combat.fire` origin vs `WalkerCrowd.hit` would settle it.
2. WebGPU: crowd pipelines exceed 8 vertex buffers, "Vertex format not supported yet", first frame fails (ADR-024, opt-in).
3. Not driven: guest ride, police chase loss, carjack damage in the open, account save then reload with a bought look.

Gotchas: `npm run dev` fails on fonts (symlinked node_modules): use `npx vite preview --port 4178` after `npm run build` (building deletes dist: restart preview). Real-GPU config `playwright.bug.config.ts` (never commit). Never pipe `vercel deploy`; never `git push -f`. Fast travel ends a side job, so job probes must walk in 200 m hops. Console 404 for `_vercel/insights` is local only.
