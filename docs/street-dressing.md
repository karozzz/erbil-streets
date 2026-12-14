# Street dressing (medians, railings, bollards, compound walls, bus stops, kiosks)

Owner request: "the fences, the streets, the walls should look like Sulaymaniyah". The baked city has no street
furniture, so it is generated at runtime per chunk from the streamed nav data (`src/game/world/dressingPlacement.ts`).

## Research notes

Web search from the build container returned almost nothing specific to Slemani street furniture (generic municipal
pages, one blocked news site). What is written here is therefore **mostly UNVERIFIED** general knowledge of Iraqi /
Kurdistan-region cities; G should correct it with photos (see "Reference photos wanted").

| Item                                                                            | What the game does                                                                                                                                                                                          | Confidence                                                                                                                                                  |
| ------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Raised central median on dual carriageways (Salim St, Malik Mahmud, ring roads) | ~1.2 m wide kerb strip, soil top, metal fence on the centreline, shrubs, an occasional tree                                                                                                                 | median + fence common: UNVERIFIED; exact fence style: UNVERIFIED                                                                                            |
| Kerb paint                                                                      | some medians get alternating black / white kerb blocks (1.2 m)                                                                                                                                              | black-white kerb paint is used across Iraq/Kurdistan: UNVERIFIED for Slemani                                                                                |
| Median fence colours                                                            | black, dark green, white, dark blue                                                                                                                                                                         | UNVERIFIED                                                                                                                                                  |
| Planting                                                                        | low shrubs, flowering oleander-like blobs (pink / white / yellow), cypress and round-crown trees                                                                                                            | Slemani is green and cool for Iraq so planted medians are plausible; species UNVERIFIED. No palms (less typical in the highland city)                       |
| Pedestrian railings                                                             | black / silver / blue tubular railings with vertical bars along some stretches of arterial kerbs, with gaps                                                                                                 | UNVERIFIED                                                                                                                                                  |
| Bollards                                                                        | striped concrete / steel posts across the ends of pedestrian streets (bazaar), centre left open                                                                                                             | generic: UNVERIFIED                                                                                                                                         |
| Residential compound walls                                                      | 1.9-2.5 m painted concrete-block walls (cream, ochre, grey, sage, terracotta), dark plinth, coping, pillars every ~3.6 m, iron car gates (3.4 m) or small doors, some "mixed" walls (1 m block + iron bars) | walled villa/house compounds with metal gates are the norm in Kurdistan-region residential districts: reasonably confident; colours and heights: UNVERIFIED |

Sources consulted (none gave Slemani-specific street-furniture detail): PUKmedia reconstruction article (blocked
from this container), general kerb-paint / bollard standards pages (NZ/IE/UK, not applicable), Texas Tech open
architecture archive (historic Kirkuk metal gates, not Slemani). Nothing here is copied from any source.

## How it works

Per chunk, `StreetDressing` waits 0.4 s after the chunk is ready (neighbouring chunks' nav must be in place), then
plans (resumable generator, one step per edge) and meshes (`DressingGeometryBuilder`) within a 3 ms per-frame budget.
Only chunks within 480 m of the focus are built. Everything is deterministic in the chunk key and the nav data.

- **Median**: edges of class trunk / primary / secondary with width >= 13.5 m (so primary 14, trunk 20, Salim 16,
  Malik Mahmud 24). Placed on the centreline. Half-width is narrowed to `laneWidth/2 - 1.05 m` (max 0.6 m) so the
  inner traffic lane (drawn by `TrafficSystem` at `laneWidth * (lane + 0.5)` from the centreline) always clears it;
  unit-tested. Stops `6 + 0.5 * otherRoadWidth` m short of real junction nodes (ids < 1 000 000), keeps running
  through in-road splits (ids >= 1 000 000) and through degree-2 nodes that are far enough from the chunk border for
  every incident edge to be loaded.
- **Railings**: trunk / primary only, on the carriageway side of the sidewalk (`+0.12 m` behind the kerb, clear of the
  street lamps at +0.45 m), runs of 10-26 m with 4-9 m gaps, only where a baked sidewalk walk path exists.
- **Bollards**: a row of 4 across the end of a pedestrian street where a carriageway is within 16 m; even count, so the
  centre line stays open for people.
- **Compound walls**: tertiary / residential / unclassified / living-street edges, outer side of the sidewalk
  (`halfWidth + sidewalk + 0.12 m`), only if the sidewalk exists (nearest sidewalk walk path), the wall line and 1.2 m
  of yard behind it are free of building roofs (footprint raster of the chunk's `buildings` mesh), and no other
  carriageway is within 0.6 m. 70 % of lots (28 % in the old core within 600 m of the origin), one gate per lot (car
  gate 3.4 m or door 1.1 m).
- **Bus / minibus stops** (`src/game/world/streetProps.ts`): arterials of class primary / secondary / tertiary, on the kerb
  side of the sidewalk (front of the prop 0.55 m behind the carriageway edge, clear of the lamp line). A shelter (4 posts,
  glass-grey back panel, crowned roof in green / blue / red / grey, bench) when the sidewalk table leaves >= 1.5 m
  free beside it (primary / secondary: 3 m), otherwise just a pole (tertiary 2.5 m). The pole carries a blank blue plate
  with a bus pictogram built from boxes (white body, dark windows and wheels) on both faces; no text anywhere.
  Candidates come from the road edges in world coordinates (about one per 50 m of edge per side, never within 25 m of
  a real junction node) with hash priorities; they are taken in priority order and kept unless a kept one sits on the
  same side of the street within 300 m (random sequential selection, so spacing is >= 300 m and averages ~400 m per
  side on a clear street) and the same candidates give the same choices in every chunk that sees them. Skipped when a sample of the footprint misses the sidewalk, touches a building, a carriageway, another dressing
  collider (0.5 m margin: railings, walls, bollards) or the ground varies by more than 0.35 m.
- **Kiosks** (same file): tea / snack / news boxes 2.0 x 1.25 m (+0.15 m counter shelf) x 2.4 m on primary / secondary /
  trunk sidewalks, pushed against the building side (3 cm gap) so 1.5 m of walkway stays free (3 m table width); only
  at a real junction end (degree >= 3), 14-54 m along the edge, 10 % chance per end per side, at most one per 150 m
  of the same side, at least 12 m from a bus stop. Front shutter raised as a slightly drooping awning flap, coloured
  fascia band (palette in content), counter with 4-7 vertex-coloured goods blocks and sometimes a kettle.
  Squares are covered by their junction ends; kiosks are not placed on pedestrian streets.
- Props are planned after all other dressing of the chunk (so they can read its colliders), emit prisms / cylinders into
  the same `solid` mesh and one box collider per body (shelter, kiosk, each pole). `DressingPlan.props` lists the placed
  props for tests and tooling. Cross-chunk limits: the spacing rule sees edges of the 3 x 3 chunk neighbourhood only, and
  a prop does not see dressing planned by the neighbouring chunk.
- **Meshes**: two per chunk, `dressing` (vertex colours, flat shaded) and `dressing_bars` (alpha-tested iron-bar
  texture, double sided). Two shared materials in total, no per-chunk shaders. Capped at 6000 boxes per chunk.
- **Colliders**: `DressingColliders` builds yaw-rotated Rapier cuboids for chunks within 220 m of the focus (like
  `BuildingColliders`: nearest chunk first, 40 boxes per frame, `prime` after fast travel) and drops them beyond 330 m. Medians and
  walls block the car and the player; people and traffic are not physical so walk paths are unaffected. Walk paths are
  sidewalk centrelines, which no dressing touches.

### Trees

Seven procedural species (`src/game/world/treeModels.ts`): date palm and fan palm (two-sided frond / pleated-fan
cards, real silhouettes), mulberry, olive, eucalyptus (jittered clump clusters with gaps), cypress, Aleppo pine. The
baked `tree_*` instances carry no species: the chunk decoder (`src/engine/streaming/treeSpecies.ts`) re-types each one
from the chunk's road graph — boulevard (trunk/primary/secondary, mostly palms), street (mixed broadleaf, some
palms) or park (broadleaf, pines, cypress) — hashed from the position, weights in `src/content/trees.ts`. Median trees
are palms/cypress from the same meshes. Wind: the buildings material sways leaf vertices by a per-vertex weight in
the prop `_facade` seed (+2 marks leaf cards, which skip the crown lumps); `LOOK.foliage.sway/swaySpeed/flutter`.
Median trees sit in the plain dressing material and do not sway.

All tunables: `src/content/streetDressing.ts` (zod). The sidewalk widths there mirror `SIDEWALK_WIDTH` in
`tools/city/06-roads.ts`; keep them in sync.

## Known limits

- Roads are single centrelines: the dressing cannot widen a median beyond what the traffic lanes allow (1.2 m).
- Walls are placed from roads and building roofs only; a building crossing a chunk border is not seen from the other
  chunk, and parcels are not baked, so lot boundaries and gate positions are invented.
- Style (fence colour, painted kerb) changes per 500 m cell, not per named street.
- Not verified against real Slemani photos. **Reference photos wanted**: Salim Street median, Sara Square railings,
  a Sarchnar / Bakhtiary residential street (wall colours, gate styles), kerb paint.

## Clutter

`src/game/world/streetClutter.ts`, tunables in `STREET_DRESSING.clutter`. Planned after bus stops and kiosks, deterministic in world positions:

- **Roof kit** on flat roof triangles (≥ 25 m², normal y ≥ 0.97): satellite dishes, AC condensers, water tanks, solar water heaters, generator boxes. Baked roofs under hand-made landmarks / `noDressing` areas get none.
- **Walls** facing a street: AC units from the first storey up; on main streets (classes 0–3) shop bays with coloured awnings (above head height) and rolled-up or closed shutters.
- **Power lines** on side streets (classes 4–6): poles on the kerb line with a crossarm and sagging cables between neighbours (pole colliders).
- **Light props** (bins, fruit / tea / corn carts, plastic chairs beside tea carts, potted trees) at the back of sidewalks, only where `minClear` of the sidewalk stays free; drawn by `LightPropInstances` (one InstancedMesh per kind, one slot per prop). A car above `knock.minKmh` (15 km/h) knocks them over (`LightPropDebris`): the slot hides, its static collider switches off and a light dynamic Rapier box tumbles for `knock.lifetime` (8 s), at most `knock.maxDebris` (12) at once, oldest first out; the prop is back when the chunk is rebuilt. Slower cars and people on foot meet the static collider. Tumbling props skip standing ones (collision groups) so they never wedge into a wall. Never in quiet zones.
- **Quality tiers** (`clutter.tiers`): roof kit and wall clutter (ACs, awnings, shutters) are a separate per-chunk mesh, shown on chunks within `clutterRadius` of the focus (distance to the chunk square): High every built chunk, Medium only the chunk(s) the player is within 60 m of, Low none (not even meshed). Light props off on Low. Power poles stay in the main mesh (they have colliders) and keep `poleClearance` from the chunk's lamp posts and trunks, sliding along the kerb to find room.
- Triangles near Shar Park (tsx probe over 36 real chunks, focus at a chunk centre): High 9 chunks 50.9k dressing + 115.5k clutter + 22.3k light-prop instances = 188.7k; Medium 5 chunks 28.3k + 17.2k + 10.4k = 55.9k (was 106.4k); Low 1 chunk 4.1k (was 25.9k).
- Nothing within `zoneMargin` of protected zones (mosques, shrines, memorials); budgets `maxMergedPerChunk` (merged items) and `maxLightPerChunk`. No flags anywhere in the clutter (flags must never be damageable).

Triangles per chunk on baked chunks (merged dressing, before → after, plus light-prop instances): 0_0 3.7k → 21.2k + 3.8k; 1_0 7.6k → 23.4k + 3.0k; 4_4 15.7k → 36.1k + 3.4k.
