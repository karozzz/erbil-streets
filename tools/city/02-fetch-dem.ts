import { mkdir, writeFile, access } from 'node:fs/promises';
import { DEM_TILES, PATHS, demUrl } from './00-config.ts';

/** Step 02 — download the Copernicus GLO-30 tiles around the city (AWS open data, no account). */
export const DEM_FILES = DEM_TILES.map((tile) => `${PATHS.dem}/${tile}.tif`);

export async function fetchDem(log: (m: string) => void): Promise<void> {
  await mkdir(PATHS.dem, { recursive: true });
  for (const [i, tile] of DEM_TILES.entries()) {
    const file = DEM_FILES[i] ?? '';
    try {
      await access(file);
      log(`02 dem: ${tile} cached`);
      continue;
    } catch {
      log(`02 dem: downloading ${tile}`);
    }
    const res = await fetch(demUrl(tile));
    if (!res.ok) throw new Error(`DEM download failed for ${tile}: HTTP ${res.status}`);
    const buf = new Uint8Array(await res.arrayBuffer());
    await writeFile(file, buf);
    log(`02 dem: ${tile} ${(buf.byteLength / 1e6).toFixed(1)} MB`);
  }
}
