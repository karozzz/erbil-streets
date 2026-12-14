/** City pipeline configuration (handoff §7–§8). Every tunable lives here. */
export const ORIGIN = { lat: 36.1898, lon: 44.009 } as const; // Shar Park plaza, between the Citadel and Qaysari Bazaar

export interface BBox {
  readonly minLat: number;
  readonly minLon: number;
  readonly maxLat: number;
  readonly maxLon: number;
}

/**
 * Whole city of Erbil (Hewlêr) inside the 120 m ring road: Ankawa (N) → Daratu (S), Bnaslawa road (E) →
 * Kasnazan road (W). ≈ 15 × 15 km, the same scale as the Slemani build.
 */
export const CITY: BBox = { minLat: 36.125, minLon: 43.925, maxLat: 36.26, maxLon: 44.095 };
/** The area the pipeline builds. */
export const BUILD_AREA: BBox = CITY;
/** Fetch margin so roads/buildings crossing the slice edge are complete. */
export const FETCH_MARGIN_DEG = 0.004;

export const CHUNK_SIZE = 250;
/** Terrain vertices: 64 cells per 250 m chunk → 3.9 m grid (handoff: ~4 m). */
export const TERRAIN_CELLS_PER_CHUNK = 64;
export const FAR_RADIUS = 25000;
export const FAR_CELL = 125;

export const OVERTURE_BUCKET = 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com';
export const OVERTURE_RELEASE = '2026-09-23.0';

/** Copernicus GLO-30 tiles (1°×1°) the city and its 25 km far terrain cover: Erbil sits on the 44°E line. */
export const DEM_TILES = ['N35_00_E043_00', 'N35_00_E044_00', 'N36_00_E043_00', 'N36_00_E044_00'] as const;
export const demUrl = (tile: string): string =>
  `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_${tile}_DEM/Copernicus_DSM_COG_10_${tile}_DEM.tif`;

/**
 * Copernicus GLO-30 is a surface model (it includes rooftops and trees).
 * Inside the city we remove those bumps with a morphological opening (min then max filter) then blur.
 */
export const DEM_GROUND_OPEN_RADIUS_PX = 3;
export const DEM_GROUND_BLUR_PX = 2;

/** Road widths by class (handoff §8.2 — never invent per-road widths ad hoc). Metres, full carriageway. */
export const ROAD_WIDTH_M: Record<string, number> = {
  motorway: 22,
  trunk: 20,
  primary: 14,
  secondary: 11,
  tertiary: 8,
  residential: 6.5,
  living_street: 5,
  unclassified: 6,
  service: 4,
  pedestrian: 6,
  footway: 2.5,
  sidewalk: 2,
  crosswalk: 3,
  steps: 2,
  path: 2,
  cycleway: 2,
  track: 3,
  bridleway: 2,
  unknown: 5,
};
/** Named-road overrides (handoff §8.2). Matched case-insensitively against primary/en names. */
export const NAMED_ROAD_WIDTH_M: ReadonlyArray<{ match: RegExp; width: number }> = [
  { match: /salim|سالم/i, width: 16 },
  { match: /malik mahmud|مەلیک مەحموود/i, width: 24 },
];

export const FLOOR_HEIGHT_M = 3.2;

/** Budgets for one chunk (handoff §8.7, §13 — desktop). The validator fails above these. */
export const CHUNK_BUDGET = { triangles: 120_000, bytes: 1_500_000 } as const;
/** Whole-city streamed chunk data budget (gzipped). Handoff §8.7 set 25 MB for Slice A alone; the whole city is ~17× larger. */
export const CITY_BUDGET_BYTES = 120_000_000;

export const ATTRIBUTION = [
  '© OpenStreetMap contributors (ODbL)',
  'Overture Maps Foundation',
  'Microsoft Global ML Building Footprints (CDLA-Permissive-2.0)',
  'Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA',
] as const;

export const PATHS = {
  raw: 'data/overture',
  dem: 'data/dem',
  work: 'data/work',
  out: 'public/city',
} as const;
