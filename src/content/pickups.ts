import { z } from 'zod';

/**
 * World pickups (FEATURE_GAP #3, ADR-036): a glass of tea at teahouses and parks ("Chayak?", GDD §6.2), first-aid
 * kits, and armour vests in the fictional crews' turf. Positions are lat/lon GUESSES near real places, snapped at
 * runtime to the nearest walkable spot within `snapRadius`. Never inside mosques, shrines or Amna Suraka; vests
 * only near crew turf. The kit is a green box with a white leaf — no red cross / crescent (protected emblems).
 */

export const PickupKindSchema = z.enum(['tea', 'firstAid', 'armour']);
export type PickupKind = z.infer<typeof PickupKindSchema>;

export const PickupRuleSchema = z.object({
  /** Health restored (tea, first aid) — `Infinity` is not allowed; use the max health for "full". */
  health: z.number().nonnegative(),
  armor: z.number().nonnegative(),
  /** Seconds until it is back after being taken. */
  respawnSeconds: z.number().positive(),
  /** Stat counted when taken. */
  stat: z.enum(['teaCups', 'firstAid', 'armour']),
});
export type PickupRule = z.infer<typeof PickupRuleSchema>;

export const PICKUP_RULES: Readonly<Record<PickupKind, PickupRule>> = z
  .object({ tea: PickupRuleSchema, firstAid: PickupRuleSchema, armour: PickupRuleSchema })
  .parse({
    tea: { health: 25, armor: 0, respawnSeconds: 90, stat: 'teaCups' },
    firstAid: { health: 100, armor: 0, respawnSeconds: 240, stat: 'firstAid' },
    armour: { health: 0, armor: 100, respawnSeconds: 420, stat: 'armour' },
  });

export const PICKUP_TUNING = z
  .object({
    /** Walk within this distance (m, horizontal) on foot to take it. */
    reach: z.number().positive(),
    /** Snap the guessed position to a walkable spot within this radius (m). */
    snapRadius: z.number().positive(),
    /** Drawn only within this distance (m) of the player. */
    drawDistance: z.number().positive(),
    /** Spin (rad/s) and bob (m) of the floating pickup. */
    spin: z.number(),
    bob: z.number().nonnegative(),
    /** Height (m) of the pickup above the ground. */
    lift: z.number().nonnegative(),
  })
  .parse({ reach: 1.5, snapRadius: 60, drawDistance: 160, spin: 1.4, bob: 0.08, lift: 0.75 });

export const PickupSpotSchema = z.object({
  id: z.string().regex(/^[a-z0-9_]+$/),
  kind: PickupKindSchema,
  lat: z.number().min(36.1).max(36.3),
  lon: z.number().min(43.9).max(44.12),
});
export type PickupSpot = z.infer<typeof PickupSpotSchema>;

export const PICKUP_SPOTS: readonly PickupSpot[] = z
  .array(PickupSpotSchema)
  .superRefine((list, ctx) => {
    const ids = new Set<string>();
    for (const p of list) {
      if (ids.has(p.id)) ctx.addIssue({ code: 'custom', message: `duplicate pickup ${p.id}` });
      ids.add(p.id);
    }
  })
  .parse([
    // Tea: teahouses, squares, parks.
    { id: 'tea_bazaar', kind: 'tea', lat: 36.18905, lon: 44.00834 },
    { id: 'tea_sara', kind: 'tea', lat: 36.18955, lon: 44.0093 },
    { id: 'tea_azadi', kind: 'tea', lat: 36.1932, lon: 43.99882 },
    { id: 'tea_salim', kind: 'tea', lat: 36.1881, lon: 43.99801 },
    { id: 'tea_stadium', kind: 'tea', lat: 36.1803, lon: 43.99519 },
    { id: 'tea_sarchnar', kind: 'tea', lat: 36.2124, lon: 43.96102 },
    // First aid: busy streets around the centre.
    { id: 'aid_salim_east', kind: 'firstAid', lat: 36.1874, lon: 44.00235 },
    { id: 'aid_park_north', kind: 'firstAid', lat: 36.1914, lon: 44.00104 },
    { id: 'aid_south', kind: 'firstAid', lat: 36.1841, lon: 44.00608 },
    { id: 'aid_tower', kind: 'firstAid', lat: 36.1959, lon: 43.9837 },
    { id: 'aid_stadium', kind: 'firstAid', lat: 36.1819, lon: 43.99075 },
    // Armour: fictional crews' turf (depot backstreets, tower building sites, south-west yards).
    { id: 'vest_depot', kind: 'armour', lat: 36.1856, lon: 44.00366 },
    { id: 'vest_tower', kind: 'armour', lat: 36.1979, lon: 43.97916 },
    { id: 'vest_stadium', kind: 'armour', lat: 36.1794, lon: 43.99378 },
    { id: 'vest_southwest', kind: 'armour', lat: 36.1701, lon: 43.98067 },
  ]);
