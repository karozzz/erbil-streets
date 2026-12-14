# ADR-040 — Sculpt the Erbil Citadel's tell into the city terrain

**Status:** accepted (2026-11-12)

## Context

The Citadel stands on a 26–32 m tell with steep sides. GLO-30 is a 30 m surface model and the bake's ground estimate
(morphological opening + blur) melts it into a soft 20 m hump that spreads over the lower town. A hand-made model
alone can't fix that: roads, walk paths, crowds, traffic and physics all follow the baked ground, so a mound in the
landmark mesh would bury walkers and leave the real lanes on the plateau underground.

## Decision

`tools/city/lib/tell.ts` restores the tell inside the bake's single ground function (`05-terrain.ts`), so every
stage (roads, buildings, nav, props, far terrain) sees the same shape:

- inside the crown outline (Overture's "Citadel of Erbil" wall) a plateau at `top` with a gentle dome;
- outside, a 0.85 slope down to the lower town, levelled to the plain's height and eased back into the DEM by 190 m;
- the two ramps to the Grand Gate (Overture footways) as embankments climbing evenly from the plain to the crown.

`build_erbil_citadel.py` builds the crown houses, Grand Gate and plateau houses on the same shape
(`tools/landmarks/erbil_citadel.json`, written by `citadel_input.ts`); its landmark footprint is the crown grown 30 m
so the baked houses on the slope give way too.

## Consequences

- Re-baking only rewrites the chunks around the Citadel (~60); the Worker's `/city` copy must be re-uploaded with them.
- The tell shape lives in one place; changing it needs a re-bake and a rebuild of the Citadel model.
