import { z } from 'zod';

/** Named camera poses used for screenshots and the photo album (handoff §16). heading: compass degrees (0 = north). */
export const PhotoSpotSchema = z.object({
  id: z.string().regex(/^[a-z0-9_]+$/),
  lat: z.number(),
  lon: z.number(),
  heightAboveGround: z.number().positive(),
  heading: z.number().min(0).max(360),
  pitch: z.number().min(-90).max(90),
});
export type PhotoSpot = z.infer<typeof PhotoSpotSchema>;

export const PHOTO_SPOTS: readonly PhotoSpot[] = z.array(PhotoSpotSchema).parse([
  { id: 'overview_south', lat: 36.175, lon: 44.006, heightAboveGround: 220, heading: 5, pitch: -12 },
  { id: 'shar_park', lat: 36.189, lon: 44.0088, heightAboveGround: 30, heading: 0, pitch: -6 },
  { id: 'erbil_citadel', lat: 36.1914, lon: 44.0093, heightAboveGround: 60, heading: 180, pitch: -15 },
  { id: 'qaysari_bazaar', lat: 36.188, lon: 44.0092, heightAboveGround: 14, heading: 0, pitch: -10 },
  { id: 'minaret_park', lat: 36.186, lon: 44.0006, heightAboveGround: 40, heading: 45, pitch: -10 },
  { id: 'jalil_khayat_mosque', lat: 36.2005, lon: 44.0185, heightAboveGround: 45, heading: 0, pitch: -15 },
  { id: 'sami_abdulrahman_park', lat: 36.1909, lon: 43.9832, heightAboveGround: 60, heading: 90, pitch: -12 },
  { id: 'stadium', lat: 36.1726, lon: 44.0117, heightAboveGround: 70, heading: 0, pitch: -22 },
  // Hand-made Franso Hariri model (ADR-041): from high outside the south-east corner, and from the pitch at the west stand.
  { id: 'franso_hariri_outside', lat: 36.170935, lon: 44.013653, heightAboveGround: 90, heading: 315, pitch: -17 },
  { id: 'franso_hariri_pitch', lat: 36.172516, lon: 44.012028, heightAboveGround: 2.2, heading: 270, pitch: 6 },
  // Kurdistan Parliament: its west-north-west front with the flagpole in front of it.
  { id: 'kurdistan_parliament', lat: 36.194086, lon: 43.994153, heightAboveGround: 18, heading: 120, pitch: 2 },
  // Majidi Mall model: over its north-west plaza (flag rows, pools) towards the clock tower and the arcaded wing.
  { id: 'majidi_mall', lat: 36.196717, lon: 44.063596, heightAboveGround: 30, heading: 140, pitch: -14 },
  // Five-tower model: from high north-east of the ring, the central tower's dome between the arc towers.
  { id: 'five_towers', lat: 36.201182, lon: 43.973026, heightAboveGround: 120, heading: 225, pitch: -16 },
  // Tower hotel model: from high north-west over its entrance court, the pool and rotunda behind the podium.
  { id: 'tower_hotel', lat: 36.198457, lon: 43.975572, heightAboveGround: 90, heading: 135, pitch: -14 },
  // Canopy hotel model: from high north-east over its drive, the V slab with the bridged notch and the glass canopy.
  { id: 'canopy_hotel', lat: 36.18855, lon: 43.975049, heightAboveGround: 60, heading: 225, pitch: -18 },
  // Crescent towers mall model: from high north-west over the street front, both towers and the glass fan roof.
  { id: 'crescent_towers', lat: 36.213498, lon: 43.990178, heightAboveGround: 110, heading: 129, pitch: -22 },
  // Four towers model: from high south-west over the street corner, the courtyard between the towers.
  { id: 'four_towers', lat: 36.214701, lon: 44.001298, heightAboveGround: 120, heading: 51, pitch: -20 },
  // Sami Abdulrahman Park model: from the south over the swan lake, the ring fountain and the round stage behind.
  { id: 'sami_park_lakes', lat: 36.190469, lon: 43.988304, heightAboveGround: 60, heading: 350, pitch: -25 },
  // Shanidar Park model: from high south over the lake and the cable car line, the rock hill and water tower behind.
  { id: 'shanidar_park', lat: 36.181418, lon: 44.002101, heightAboveGround: 40, heading: 5, pitch: -12 },
  // Airport models: from high south-east over the kerb road and deck, the vaulted hall, piers and jet bridges.
  { id: 'airport', lat: 36.231553, lon: 43.959618, heightAboveGround: 200, heading: 300, pitch: -22 },
  // Three lens towers model: from the west across the crossroads, the three towers with their wing shells.
  { id: 'diamond_towers', lat: 36.201399, lon: 43.964562, heightAboveGround: 30, heading: 85, pitch: 6 },
  // Tallest tower model: from high south over the 60 Meter Road, the tower with its crown, podium and the three slab towers.
  { id: 'tall_tower', lat: 36.170793, lon: 44.006734, heightAboveGround: 110, heading: 0, pitch: -8 },
  // Bridge towers model: from high west over the street front, the four towers, their sky bridges and the podium.
  { id: 'bridge_towers', lat: 36.199886, lon: 43.978137, heightAboveGround: 230, heading: 70, pitch: -28 },
  // Arcade bazaar model: over the square south of the Citadel, its north front behind the clock tower.
  { id: 'arcade_bazaar', lat: 36.189081, lon: 44.01067, heightAboveGround: 20, heading: 148, pitch: -4 },
  // Glass hotel model: from the south across the drive loop, the slab on its columns with the domed wing.
  { id: 'glass_hotel', lat: 36.180396, lon: 44.011424, heightAboveGround: 3, heading: 0, pitch: 16 },
  // Fourteen towers model: from high north-west, both rows of towers inside the compound wall.
  { id: 'fourteen_towers', lat: 36.214283, lon: 43.986743, heightAboveGround: 200, heading: 160, pitch: -30 },
  // Red stone mall model: from the south by the flyover, the hoarding drum on the corner between both fronts.
  { id: 'red_stone_mall', lat: 36.201219, lon: 44.020322, heightAboveGround: 3, heading: 340, pitch: 10 },
  { id: 'city_panorama', lat: 36.16, lon: 44.04, heightAboveGround: 260, heading: 315, pitch: -12 },
]);

export const DEFAULT_SPOT = 'shar_park';
