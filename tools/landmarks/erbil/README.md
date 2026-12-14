# Hand-modelled Erbil landmarks (ADR-041)

Builders run in live Blender (`exec(open('build_<id>.py').read())` with this folder on `sys.path`); `elib.py` is
their shared kit. They read their inputs from `~/Documents/ErbilLandmarks` (not in the repo):
`sites/<id>.json` (frame, footprint, terrain grid, baked surroundings: `npm run landmark:site`) and
`refs/<slug>/` (reference photos, OSM outline). They save `models/<id>.blend` with the collections `Export`,
`ExportLOD` (optional), `Collider` and `_preview` (ignored).

`eplan.py` builds `sites/<id>.plan.json` (surveyed fences, walls, open gates, kerbs, pavings, car parks, lamps, trees)
into extra objects `<id>_site` (collection `Export`), `<id>_site_lod` (`ExportLOD`) and `Collider_site` (`Collider`),
so a collection can hold several meshes. `edrive.run(id, save=True)` builds, runs the street check and saves.

From a saved `.blend` to the game:

```bash
Blender -b ~/Documents/ErbilLandmarks/models/<id>.blend -P tools/landmarks/export_blend.py -- <id>
npm run landmark <id> && npm run landmark <id>_lod   # → public/models/<id>.glbz, <id>_lod.glbz
```

Then add a `LANDMARK_OVERRIDES` entry (`src/content/landmarkModels.ts`: footprint from the site sheet, `groundY`
from `models/<id>.json`, heading 180, `asset.lodUrl`, `clearProps`) and a photo spot.

`esolid.py` (called from `elib.finish`) gives the small drawn props of the models listed in its `SOLID_MATERIALS`
(kerbs, benches, basins, bollards, planters, posts) a collider mesh `Collider_auto`. Check a model the way a player meets
it with the walk test (the game's own Rapier capsule on the packed model + collider + baked terrain):

```bash
WALK="<id> [<id> …]" npx vitest run tests/unit/walkcheck.run.test.ts          # or WALK=--all; WALK_LOW=1 for _low
```

It writes `~/Documents/ErbilLandmarks/audit/<id>.walk.json` (SINK / FLOAT / THROUGH / WALL / PIT clusters with Blender
coordinates and what the walker stood on).
