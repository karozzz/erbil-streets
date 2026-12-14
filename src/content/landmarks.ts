import { z } from 'zod';
import { LandmarkSchema, type Landmark } from './schemas';

/**
 * Landmark registry (handoff §7.4, Appendix A.4). Erbil (Hewlêr); positions from OpenStreetMap (Nominatim, 2026-11-10);
 * `npm run city:validate` reports where each landmark was found in the map data.
 */
const LANDMARKS_RAW: Landmark[] = [
  {
    id: 'erbil_citadel',
    nameKey: 'world:landmark.erbil_citadel',
    slice: 'A',
    expected: { lat: 36.1914, lon: 44.0093 },
    match: ['erbil citadel', 'citadel', 'قەڵای هەولێر', 'قلعة أربيل', 'qalat'],
    layers: ['places', 'buildings', 'land_use'],
    modelId: 'greybox:citadel',
    zones: ['noWeapons'],
    // The whole mound: the crown is ≈ 430 × 366 m around this point.
    zoneRadius: 225,
  },
  {
    id: 'shar_park',
    nameKey: 'world:landmark.shar_park',
    slice: 'A',
    expected: { lat: 36.1898, lon: 44.009 },
    match: ['shar park', 'پارکی شار', 'حديقة شار'],
    layers: ['places', 'land_use', 'segments'],
    modelId: 'greybox:plaza',
    zones: [],
  },
  {
    id: 'qaysari_bazaar',
    nameKey: 'world:landmark.qaysari_bazaar',
    slice: 'A',
    expected: { lat: 36.1885, lon: 44.0092 },
    match: ['qaysari', 'qaisari', 'قەیسەری', 'القيصرية', 'bazaar', 'بازاڕ'],
    layers: ['places', 'land_use', 'buildings'],
    modelId: 'greybox:bazaar',
    zones: ['vendorHub', 'noWeapons'],
  },
  {
    id: 'jalil_khayat_mosque',
    nameKey: 'world:landmark.jalil_khayat_mosque',
    slice: 'A',
    expected: { lat: 36.2012, lon: 44.0185 },
    match: ['jalil khayat', 'جەلیل خەیات', 'جليل خياط'],
    layers: ['places', 'buildings'],
    modelId: 'greybox:mosque',
    zones: ['noWeapons', 'sacred'],
    // The hand model's complex reaches ~95 m from this point (its outline's half-diagonal is 72 m, 21 m off-centre).
    zoneRadius: 95,
  },
  {
    // The 12th-century minaret itself (hand model), ~185 m south-west of the park centre above: the park's circle
    // alone left it outside every zone.
    id: 'mudhafaria_minaret',
    nameKey: 'world:landmark.mudhafaria_minaret',
    slice: 'A',
    expected: { lat: 36.1875, lon: 43.99971 },
    match: ['mudhafaria minaret', 'chola minaret', 'منارەی چۆلی', 'منارة المظفرية'],
    layers: ['places', 'buildings'],
    modelId: 'greybox:minaret',
    zones: ['noWeapons', 'memorial'],
    zoneRadius: 45,
  },
  {
    // The Khanaqa mosque (dome and minaret) in Shar Park's hand model, at local (193, 105). G to review the radius.
    id: 'shar_park_khanaqa',
    nameKey: 'world:landmark.shar_park_khanaqa',
    slice: 'A',
    expected: { lat: 36.18886, lon: 44.01114 },
    match: ['khanaqa', 'خانەقا', 'خانقاه'],
    layers: ['places', 'buildings'],
    modelId: 'greybox:mosque',
    zones: ['noWeapons', 'sacred'],
    zoneRadius: 35,
  },
  {
    // The old cemetery inside the L of the white bazaar block south of Shar Park (hand model `nishtiman_cemetery`):
    // graves are treated like a shrine. The circle covers the body of the burial ground and stops short of the streets
    // north and west of the block; its south-west tip lies outside. G to review the radius.
    id: 'nishtiman_cemetery',
    nameKey: 'world:landmark.nishtiman_cemetery',
    slice: 'A',
    expected: { lat: 36.186282, lon: 44.012651 },
    match: ['cemetery', 'گۆڕستان', 'مقبرة'],
    layers: ['land_use'],
    modelId: 'greybox:park',
    zones: ['noWeapons', 'sacred'],
    zoneRadius: 120,
  },
  {
    id: 'minaret_park',
    nameKey: 'world:landmark.minaret_park',
    slice: 'A',
    expected: { lat: 36.186, lon: 44.0006 },
    match: ['minaret park', 'mudhafaria', 'منارە', 'المنارة', 'المظفرية'],
    layers: ['places', 'land_use'],
    modelId: 'greybox:minaret',
    zones: ['noWeapons'],
  },
  {
    id: 'sami_abdulrahman_park',
    nameKey: 'world:landmark.sami_abdulrahman_park',
    slice: 'A',
    expected: { lat: 36.1909, lon: 43.9832 },
    match: ['sami abdulrahman', 'سامی عەبدولڕەحمان', 'سامي عبد الرحمن'],
    layers: ['places', 'land_use'],
    modelId: 'greybox:park',
    zones: [],
  },
  {
    // Memorial of 1 February 2004 in Sami Abdulrahman Park (hand model, no lettering): treated like a shrine. The circle
    // takes in the platform with the book and plaque and the two rough stones ~90 m north-east of it. G to review.
    id: 'sami_park_memorial',
    nameKey: 'world:landmark.sami_park_memorial',
    slice: 'A',
    expected: { lat: 36.191923, lon: 43.990581 },
    match: ['1 february', '1ی شوبات', '1 شباط'],
    layers: ['places', 'land_use'],
    modelId: 'greybox:plaza',
    zones: ['noWeapons', 'memorial'],
    zoneRadius: 60,
  },
  {
    id: 'franso_hariri_stadium',
    nameKey: 'world:landmark.franso_hariri_stadium',
    slice: 'A',
    expected: { lat: 36.1726, lon: 44.0117 },
    match: ['franso hariri', 'فرانسۆ هەریری', 'فرانسو حريري'],
    layers: ['places', 'buildings', 'land_use'],
    modelId: 'greybox:stadium',
    zones: [],
  },
  {
    id: 'st_joseph_cathedral',
    nameKey: 'world:landmark.st_joseph_cathedral',
    slice: 'A',
    expected: { lat: 36.22737, lon: 43.99228 },
    match: ['saint joseph', 'st joseph', 'mar youssef', 'مار يوسف', 'ماريوسف'],
    layers: ['places', 'buildings'],
    modelId: 'greybox:church',
    zones: ['noWeapons', 'sacred'],
  },
  {
    // Exterior scenery only: no interiors, no missions (culture rules).
    id: 'kurdistan_parliament',
    nameKey: 'world:landmark.kurdistan_parliament',
    slice: 'A',
    expected: { lat: 36.19319, lon: 43.99608 },
    match: ['kurdistan parliament', 'parliament', 'پەرلەمانی کوردستان', 'برلمان كوردستان'],
    layers: ['places', 'buildings'],
    modelId: 'greybox:block',
    zones: [],
  },
];

export const LANDMARKS: readonly Landmark[] = z.array(LandmarkSchema).parse(LANDMARKS_RAW);
