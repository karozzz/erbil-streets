import { z } from 'zod';

/**
 * City map look and fast-travel places (minimap + full-screen map). Colours are CSS colours; the raster classes
 * follow `MapClass` in engine/streaming/MapFormat.ts and road classes follow `RoadClassCode`.
 */
const Rgb = z.tuple([
  z.number().int().min(0).max(255),
  z.number().int().min(0).max(255),
  z.number().int().min(0).max(255),
]);

export const MapStyleSchema = z.object({
  /** Raster colour per MapClass (index 0–15). */
  classColors: z.array(Rgb).length(16),
  /** Brightness at hillshade 0 and 15 (flat ground is 10). */
  shadeMin: z.number().positive(),
  shadeMax: z.number().positive(),
  /** Road colour and minimum on-screen width (px) per road class 0–7. */
  roads: z.array(z.object({ color: z.string(), minPx: z.number().positive() })).length(8),
  roadCasing: z.string(),
  /** GPS route line: width in px (minimap, full map) and opacity. */
  route: z.object({
    minimapPx: z.number().positive(),
    mapPx: z.number().positive(),
    alpha: z.number().min(0).max(1),
    /** Line colour to a mission objective: cool, so it stands out from the warm main roads. */
    objective: z.string(),
  }),
  waypoint: z.string(),
  /** Current job objective marker and job givers. */
  objective: z.string(),
  job: z.string(),
  /** Hostile crew members (story fights). */
  enemy: z.string(),
  player: z.string(),
  /** Minimap radius shown at rest and at top speed (m). */
  minimapRadiusM: z.tuple([z.number().positive(), z.number().positive()]),
  /** Speed (m/s) at which the minimap is fully zoomed out. */
  minimapZoomSpeed: z.number().positive(),
  /**
   * The minimap draws its map (base image and roads) into a north-up layer and turns that bitmap each frame. The layer
   * is made again when the zoom leaves its step or the view comes within the margin of its edge.
   */
  minimapLayer: z
    .object({
      /** Ratio between neighbouring layer zoom steps; a frame's zoom stretches the layer by at most its square root. */
      zoomStep: z.number().gt(1).max(2),
      /** Layer half-width as a multiple of the view radius at its zoom step. */
      margin: z.number().gt(1.2).max(4),
      /** A layer keeps serving until the zoom is this many steps away (above 0.5, so a zoom on a boundary doesn't flip). */
      hold: z.number().gt(0.5).max(2),
    })
    .refine((l) => l.margin > l.zoomStep ** l.hold, {
      message: 'margin must cover the stretch a held layer can reach (zoomStep ** hold)',
    }),
  /** Full map zoom limits (screen px per metre). */
  maxZoom: z.number().positive(),
  /** Above this zoom the full map draws vector roads over the raster. */
  vectorZoom: z.number().positive(),
});
export type MapStyle = z.infer<typeof MapStyleSchema>;

export const MAP_STYLE: MapStyle = MapStyleSchema.parse({
  classColors: [
    [58, 66, 70], // bare / urban ground
    [52, 82, 58], // grass
    [42, 92, 128], // water
    [66, 73, 78], // paved
    [44, 74, 50], // trees
    [92, 86, 66], // sand
    [70, 80, 56], // farmland
    [96, 104, 110], // buildings
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
    [24, 31, 36], // outside the city
  ],
  shadeMin: 0.55,
  shadeMax: 1.25,
  roads: [
    { color: '#f0b544', minPx: 2.6 }, // trunk
    { color: '#f3c766', minPx: 2.4 }, // primary
    { color: '#f2dc9b', minPx: 2 }, // secondary
    { color: '#ece7dc', minPx: 1.7 }, // tertiary
    { color: '#d9dde1', minPx: 1.3 }, // residential
    { color: '#d0d5d9', minPx: 1.2 }, // unclassified
    { color: '#c7ccd1', minPx: 1 }, // living street
    { color: '#a9b1b8', minPx: 0.8 }, // service
  ],
  roadCasing: 'rgb(16 22 26 / 70%)',
  route: { minimapPx: 4, mapPx: 5, alpha: 0.95, objective: '#3fd0ff' },
  waypoint: '#b35cf2',
  objective: '#ffc04a',
  job: '#e2a53a',
  enemy: '#e8453c',
  player: '#ffffff',
  minimapRadiusM: [130, 300],
  minimapZoomSpeed: 30,
  minimapLayer: { zoomStep: 1.2, margin: 1.7, hold: 0.75 },
  maxZoom: 3,
  vectorZoom: 0.32,
});

/** Route finding over the road polylines (GPS line on the minimap and full map). */
export const RouteSchema = z.object({
  /** Cost multiplier per road class 0–7 (lower = preferred); edge cost = length × factor. */
  classCost: z.array(z.number().positive()).length(8),
  /** Vertices closer than this (m) are one junction. */
  snapM: z.number().positive(),
  /** No route when the player or the goal is farther than this (m) from any road. */
  maxSnapM: z.number().positive(),
  /**
   * When the start and goal snap to roads that aren't connected (an isolated service road), one of them may move to
   * a connected road at most this much (m) farther away.
   */
  rejoinM: z.number().nonnegative(),
  /** The route is recomputed when the player is farther than this (m) from it. */
  driftM: z.number().positive(),
  /** Minimum time between recomputes while the goal is unchanged (ms). */
  minIntervalMs: z.number().positive(),
  /**
   * Weighted A*: heuristic × this. 1 = always the cheapest route; 1.3 halves the search on the real city (p95
   * ~6 → ~3 ms) for routes on average as long (worst seen +6 %).
   */
  heuristicWeight: z.number().min(1).max(3),
});
export type RouteTunables = z.infer<typeof RouteSchema>;

export const ROUTE: RouteTunables = RouteSchema.parse({
  classCost: [0.8, 0.85, 0.92, 1, 1.05, 1.1, 1.3, 1.5],
  snapM: 1.5,
  maxSnapM: 150,
  rejoinM: 40,
  driftM: 25,
  minIntervalMs: 500,
  heuristicWeight: 1.3,
});

export const MapPlaceSchema = z.object({
  id: z.string().regex(/^[a-z0-9_]+$/),
  /** Translation key (common namespace). */
  nameKey: z.string().startsWith('place.'),
  kind: z.enum(['square', 'mosque', 'church', 'market', 'park', 'street', 'memorial', 'stadium', 'district', 'fun']),
  lat: z.number(),
  lon: z.number(),
  /**
   * A hand-modelled landmark (LANDMARK_OVERRIDES ids in `models`: one place per real site, so a group sheet's models
   * share it): drawn as a landmark marker with its name, listed under Landmarks, and fast travel lands on foot at
   * `view` (a crowd walk point, off the carriageway) facing compass `heading`.
   */
  landmark: z
    .object({
      models: z.array(z.string().regex(/^[a-z0-9_]+$/)).min(1),
      view: z.object({
        lat: z.number(),
        lon: z.number(),
        heading: z.number().min(0).max(360),
        /** Look pitch on arrival (deg, up +): frames the landmark top to base (tests/unit/landmarkViews.test.ts). */
        pitch: z.number().min(-30).max(40).optional(),
      }),
    })
    .optional(),
});
export type MapPlace = z.infer<typeof MapPlaceSchema>;

/** A landmark place entry: `view` = [lat, lon, compass heading] of its on-foot arrival point. */
function lm(
  id: string,
  kind: MapPlace['kind'],
  lat: number,
  lon: number,
  models: string[],
  view: [number, number, number, number?],
): MapPlace {
  return {
    id,
    nameKey: `place.${id}`,
    kind,
    lat,
    lon,
    landmark: { models, view: { lat: view[0], lon: view[1], heading: view[2], pitch: view[3] } },
  };
}

/**
 * Named places on the map and fast-travel destinations. Ids and keys keep their old neutral wording, but the names shown
 * are the real ones (the owner's call, 2026-11-17, over the no-real-business-names rule; pending G review in STATE.md).
 */
export const MAP_PLACES: readonly MapPlace[] = z.array(MapPlaceSchema).parse([
  // Landmarks first, most important first: on a crowded map their names are placed in this order.
  // Citadel: the main plaza on top, the flagpole, the mosque's tiled minaret and the hammam domes ahead (the foot of
  // the west ramp shows mostly bare slope and retaining walls). Bazaar: inside a covered lane. Others: a walk with an
  // open view, 40–200 m off (tests/unit/landmarkMap.test.ts checks the ground). The 4th number is the look pitch:
  // top to base in frame with no baked building in the way (tests/unit/landmarkViews.test.ts; spots from
  // `npx tsx tools/landmarks/views-probe.ts`).
  lm(
    'erbil_citadel',
    'square',
    36.1914,
    44.0093,
    ['erbil_citadel', 'erbil_citadel_inside'],
    [36.190843, 44.009431, 357],
  ),
  lm('shar_park', 'square', 36.1898, 44.009, ['shar_park'], [36.188259, 44.010608, 77]),
  lm('qaysari_bazaar', 'market', 36.1885, 44.0092, ['qaysari_bazaar'], [36.188284, 44.009119, 90]),
  lm('jalil_khayat_mosque', 'mosque', 36.2012, 44.0185, ['jalil_khayat'], [36.200596, 44.01968, 302, 14]),
  lm('mudhafaria_minaret', 'mosque', 36.187491, 43.999717, ['mudhafaria_minaret'], [36.186974, 43.999716, 359, 13.5]),
  lm('sami_abdulrahman_park', 'park', 36.1909, 43.9832, ['sami_abdulrahman_park'], [36.191308, 43.987843, 340]),
  lm('shanidar_park', 'park', 36.182, 44.0018, ['shanadar_park'], [36.181679, 44.001772, 353, 2.5]),
  lm('franso_hariri_stadium', 'stadium', 36.1726, 44.0117, ['franso_hariri_stadium'], [36.171897, 44.010736, 48, 3.5]),
  lm('kurdistan_parliament', 'square', 36.19319, 43.99608, ['kurdistan_parliament'], [36.193768, 43.994139, 110, 5]),
  lm('st_joseph_cathedral', 'church', 36.22737, 43.99228, ['st_joseph'], [36.227241, 43.991876, 70, 11]),
  lm(
    'airport',
    'district',
    36.233574,
    43.95528,
    ['erbil_airport', 'erbil_airport_control_tower'],
    [36.233547, 43.956368, 272, 5],
  ),
  lm('tall_tower', 'district', 36.174835, 44.006956, ['ster_tower'], [36.17389, 44.008486, 299, 15]),
  lm('domed_mall', 'market', 36.20998, 44.04634, ['family_mall'], [36.209601, 44.04439, 77, 7.5]),
  lm('clock_tower_mall', 'market', 36.1957, 44.06441, ['majidi_mall'], [36.196305, 44.063792, 140, 3.5]),
  lm('red_stone_mall', 'market', 36.20184, 44.02019, ['royal_mall'], [36.202075, 44.020861, 246, 15]),
  lm(
    'arcade_bazaar',
    'market',
    36.187056,
    44.012859,
    ['nishtiman_mall', 'nishtiman_cemetery'],
    [36.187513, 44.012976, 190, 13.5],
  ),
  lm('crescent_towers', 'market', 36.212153, 43.992404, ['gulan_park'], [36.213482, 43.994648, 234, 9]),
  lm('five_towers', 'district', 36.199089, 43.970424, ['empire_world'], [36.200387, 43.969809, 159, 15]),
  // The lens towers share the five towers' group sheet but stand ~440 m away at their own crossroads.
  lm('three_towers', 'district', 36.201505, 43.966581, ['diamond_towers'], [36.201833, 43.965366, 109, 15]),
  lm('tower_hotel', 'district', 36.196996, 43.977383, ['divan_erbil'], [36.198088, 43.976, 134, 15]),
  lm('canopy_hotel', 'district', 36.187661, 43.973947, ['rotana_erbil'], [36.188214, 43.974644, 225, 13]),
  lm('glass_hotel', 'district', 36.181223, 44.011258, ['erbil_international_hotel'], [36.180743, 44.010843, 43, 15]),
  lm('four_towers', 'district', 36.216056, 44.003524, ['mrf_quattro'], [36.217012, 44.00456, 221, 15]),
  lm('bridge_towers', 'district', 36.200901, 43.981588, ['tulip_towers'], [36.199522, 43.982519, 331, 15]),
  lm('fourteen_towers', 'district', 36.211075, 43.98819, ['naz_city'], [36.21181, 43.988121, 164, 10.5]),
  // Ava TV Studios: stand-in plot and facade on Pirmam Street at the north-east edge (see the `ava_media` override).
  lm('tv_station', 'district', 36.257407, 44.084577, ['ava_media'], [36.257597, 44.084319, 132, 15]),
  { id: 'minaret_park', nameKey: 'place.minaret_park', kind: 'park', lat: 36.186, lon: 44.0006 },
  { id: 'ankawa', nameKey: 'place.ankawa', kind: 'district', lat: 36.2284, lon: 43.9953 },
]);

/** The places that are hand-modelled landmarks, in map order. */
export const LANDMARK_PLACES: readonly MapPlace[] = MAP_PLACES.filter((p) => p.landmark);

/** Blip colour per place kind (plain dots: no religious or brand symbols on the map). */
export const PLACE_COLORS: Readonly<Record<MapPlace['kind'], string>> = {
  square: '#e2a53a',
  mosque: '#4caf7a',
  church: '#4caf7a',
  market: '#e07a3a',
  park: '#7cc46a',
  street: '#d8cfbf',
  memorial: '#c9c9c9',
  stadium: '#4a9be0',
  district: '#9aa7b2',
  fun: '#e25c8a',
};
