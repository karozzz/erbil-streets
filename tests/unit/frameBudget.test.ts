import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { BUDGET, frameBudget } from '../../tools/perf/frameBudget';

/**
 * Medium / Low triangles stay within the §13 budget at every focus point except Citadel top on Low, where the
 * Citadel's two low models still draw ~104k: its ceiling locks in today's value (275k, colliders excluded) so it cannot get worse.
 */
const TRIS_CEILING = { medium: BUDGET.medium.tris, low: BUDGET.low.tris } as const;
// 276k (2026-11-16): landmark collider meshes are no longer counted as drawn (they never are), which takes the
// Citadel top from 291k to 275k with the free wall ends the low models now keep.
const CITADEL_CEILING = { medium: BUDGET.medium.tris, low: 276_000 } as const;

describe.skipIf(!existsSync('public/city/manifest.json'))('frame budget (baked city)', () => {
  it('keeps Medium and Low within the §13 draw-call budget and within the triangle budget (Citadel top: ceiling)', async () => {
    const rows = (await frameBudget('public/city')).filter((r) => r.tier !== 'high');
    expect(rows.length).toBe(8);
    for (const r of rows) {
      const tier = r.tier as 'medium' | 'low';
      expect(r.total.draws, `${r.focus} ${tier} draws`).toBeLessThanOrEqual(BUDGET[tier].draws);
      expect(r.total.tris, `${r.focus} ${tier} tris`).toBeLessThanOrEqual(
        (r.focus === 'Citadel top' ? CITADEL_CEILING : TRIS_CEILING)[tier],
      );
    }
  }, 20_000);
});
