import { readFileSync, writeFileSync } from 'node:fs';
import { makeProjection } from '../../src/engine/geo/projection.ts';
import { orientedFrame } from '../../src/game/world/LandmarkFootprint.ts';
import { ORIGIN } from '../city/00-config.ts';
import { ERBIL_CITADEL, ringDistance } from '../city/lib/tell.ts';
import type { XZ } from '../city/lib/geom.ts';

/**
 * Writes tools/landmarks/erbil_citadel.json, the frame build_erbil_citadel.py builds on: the crown ring and tell
 * shape (tools/city/lib/tell.ts), the landmark footprint (crown grown by `SLOPE_REACH` so the override also drops
 * the baked houses standing on the slope), and the Overture houses and lanes on the plateau.
 *
 *     npx tsx tools/landmarks/citadel_input.ts
 */
const SLOPE_REACH = 30;
const proj = makeProjection(ORIGIN);
const round = (v: number): number => Math.round(v * 10) / 10;
const local = ([lon, lat]: number[]): XZ => {
  const q = proj.toLocal(lat as number, lon as number);
  return [round(q.x), round(q.z)];
};

interface Row {
  geometry: { type: string; coordinates: unknown };
  props: { names?: { primary?: string }; class?: string; subtype?: string; height?: number };
}
const rows = (layer: string): Row[] =>
  (JSON.parse(readFileSync(`data/overture/${layer}.json`, 'utf8')) as { rows: Row[] }).rows;

const crown = ERBIL_CITADEL.ring;
let cx = 0;
let cz = 0;
for (const [x, z] of crown) {
  cx += x;
  cz += z;
}
cx /= crown.length;
cz /= crown.length;
// Radial growth is enough: the crown is close to convex.
const footprint: XZ[] = crown.map(([x, z]) => {
  const r = Math.hypot(x - cx, z - cz);
  return [round(x + ((x - cx) / r) * SLOPE_REACH), round(z + ((z - cz) / r) * SLOPE_REACH)];
});

const houses = rows('buildings')
  .filter((r) => r.geometry.type === 'Polygon')
  .map((r) => ({
    ring: (r.geometry.coordinates as number[][][])[0]!.slice(0, -1).map(local),
    name: r.props.names?.primary ?? null,
    cls: r.props.class ?? null,
  }))
  .filter((h) => {
    const mx = h.ring.reduce((s, q) => s + q[0], 0) / h.ring.length;
    const mz = h.ring.reduce((s, q) => s + q[1], 0) / h.ring.length;
    return ringDistance(crown, mx, mz) > 1;
  });
const lanes = rows('segments')
  .filter((r) => r.geometry.type === 'LineString')
  .map((r) => ({
    pts: (r.geometry.coordinates as number[][]).map(local),
    cls: r.props.class ?? r.props.subtype ?? null,
  }))
  .filter((l) => l.pts.some(([x, z]) => ringDistance(crown, x, z) > -2));

writeFileSync(
  'tools/landmarks/erbil_citadel.json',
  JSON.stringify({
    frame: orientedFrame(footprint),
    footprint,
    holes: [],
    groundY: 0,
    tell: ERBIL_CITADEL,
    houses,
    lanes,
  }),
);
console.log(`${houses.length} houses, ${lanes.length} lanes`);
