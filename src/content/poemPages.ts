import { z } from 'zod';

/**
 * Hidden collectibles (FEATURE_GAP #4, ADR-036): 24 loose poem pages, three for each of eight Slemani poets of the
 * past. Only poets who are no longer living (CLAUDE.md: no real living people), shown by their pen name with no
 * party, movement or family name. Pages carry no quoted verse — the in-game card shows the poet's name, century and
 * one line about them (`features:poet.<id>.*`, drafts for G). Page
 * positions are spread over the centre (≥ 250 m from the Great Mosque and Amna Suraka) and snapped at runtime to the
 * nearest pavement.
 */

export const PoetIdSchema = z.enum(['nali', 'salim', 'kurdi', 'mahwi', 'sheikh_raza', 'piramerd', 'goran', 'sherko']);
export type PoetId = z.infer<typeof PoetIdSchema>;

export const PoetSchema = z.object({
  id: PoetIdSchema,
  /** Century the poet is known for (shown instead of life years, which vary by source until G confirms them). */
  century: z.union([z.literal(19), z.literal(20)]),
  /** Only poets who are no longer living may appear (CLAUDE.md). */
  deceased: z.literal(true),
});
export type Poet = z.infer<typeof PoetSchema>;

/** In album order (roughly by birth). */
export const POETS: readonly Poet[] = z.array(PoetSchema).parse([
  { id: 'nali', century: 19, deceased: true },
  { id: 'salim', century: 19, deceased: true },
  { id: 'kurdi', century: 19, deceased: true },
  { id: 'mahwi', century: 19, deceased: true },
  { id: 'sheikh_raza', century: 19, deceased: true },
  { id: 'piramerd', century: 20, deceased: true },
  { id: 'goran', century: 20, deceased: true },
  { id: 'sherko', century: 20, deceased: true },
]);

export const PAGE_TUNING = z
  .object({
    reach: z.number().positive(),
    snapRadius: z.number().positive(),
    /** Hidden: drawn only this close (m). */
    drawDistance: z.number().positive(),
    lift: z.number().nonnegative(),
  })
  .parse({ reach: 1.8, snapRadius: 45, drawDistance: 70, lift: 0.9 });

export const PageSchema = z.object({
  id: z.string().regex(/^[a-z0-9_]+$/),
  poet: PoetIdSchema,
  lat: z.number().min(36.1).max(36.3),
  lon: z.number().min(43.9).max(44.12),
});
export type PoemPage = z.infer<typeof PageSchema>;

const POSITIONS: ReadonlyArray<readonly [number, number]> = [
  [36.17985, 44.00734],
  [36.19395, 44.00012],
  [36.19914, 44.00126],
  [36.19005, 43.99179],
  [36.175, 43.99642],
  [36.19246, 43.98608],
  [36.19871, 43.99166],
  [36.18188, 43.98515],
  [36.20483, 44.00902],
  [36.20346, 43.99633],
  [36.17865, 44.0155],
  [36.18849, 44.00262],
  [36.20396, 44.01433],
  [36.19754, 44.00984],
  [36.17857, 44.00003],
  [36.18719, 43.99622],
  [36.17571, 43.98689],
  [36.19644, 44.01773],
  [36.19141, 44.00934],
  [36.18535, 44.01547],
  [36.20374, 44.00394],
  [36.20001, 43.98548],
  [36.18264, 43.99364],
  [36.17561, 44.00405],
];

/** Page n (1–3) of each poet, dealt round-robin over the positions so each poet's pages are far apart. */
export const POEM_PAGES: readonly PoemPage[] = z
  .array(PageSchema)
  .length(24)
  .parse(
    POSITIONS.map(([lat, lon], i) => {
      const poet = POETS[i % POETS.length] as Poet;
      return { id: `${poet.id}_${Math.floor(i / POETS.length) + 1}`, poet: poet.id, lat, lon };
    }),
  );

export const PAGES_PER_POET = POEM_PAGES.length / POETS.length;
