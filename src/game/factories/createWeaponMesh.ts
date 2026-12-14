import { BoxGeometry, CylinderGeometry, Group, Mesh, MeshStandardMaterial, type BufferGeometry } from 'three/webgpu';
import type { WeaponId } from '../../content/combat';

/** Gun models: a few boxes and cylinders, barrel along −Z, grip at the origin. Lengths in metres. */
interface Part {
  readonly geometry: BufferGeometry;
  readonly at: readonly [number, number, number];
  readonly wood?: boolean;
}

const box = (w: number, h: number, d: number, at: readonly [number, number, number], wood = false): Part => ({
  geometry: new BoxGeometry(w, h, d),
  at,
  wood,
});
const barrel = (r: number, length: number, at: readonly [number, number, number]): Part => ({
  geometry: new CylinderGeometry(r, r, length, 8).rotateX(Math.PI / 2),
  at,
});

const PARTS: Record<WeaponId, readonly Part[]> = {
  fists: [],
  pistol: [box(0.032, 0.035, 0.19, [0, 0.05, -0.06]), box(0.03, 0.1, 0.04, [0, 0, 0])],
  smg: [
    box(0.045, 0.06, 0.3, [0, 0.05, -0.1]),
    box(0.032, 0.12, 0.035, [0, -0.02, -0.02]),
    box(0.028, 0.14, 0.03, [0, -0.04, -0.14]),
    barrel(0.012, 0.1, [0, 0.055, -0.3]),
  ],
  shotgun: [
    box(0.05, 0.06, 0.42, [0, 0.04, -0.2]),
    barrel(0.017, 0.38, [0, 0.07, -0.56]),
    box(0.045, 0.1, 0.26, [0, 0, 0.14], true),
    box(0.05, 0.04, 0.16, [0, 0.025, -0.48], true),
  ],
  rifle: [
    box(0.05, 0.08, 0.42, [0, 0.05, -0.16]),
    barrel(0.013, 0.3, [0, 0.07, -0.52]),
    box(0.03, 0.15, 0.045, [0, -0.04, -0.2]),
    box(0.045, 0.09, 0.24, [0, 0.02, 0.15]),
    box(0.03, 0.03, 0.12, [0, 0.11, -0.1]),
  ],
};

/** Muzzle position along −Z from the grip, per weapon (m). */
export const MUZZLE_OFFSET: Record<WeaponId, number> = {
  fists: 0,
  pistol: 0.17,
  smg: 0.36,
  shotgun: 0.76,
  rifle: 0.68,
};

export function createWeaponMeshes(): Record<WeaponId, Group> {
  const metal = new MeshStandardMaterial({ color: 0x1c1d20, roughness: 0.45, metalness: 0.6 });
  metal.name = 'gun_metal';
  const wood = new MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.7, metalness: 0 });
  wood.name = 'gun_wood';
  const build = (id: WeaponId): Group => {
    const g = new Group();
    g.name = `weapon_${id}`;
    for (const p of PARTS[id]) {
      const m = new Mesh(p.geometry, p.wood ? wood : metal);
      m.position.set(p.at[0], p.at[1], p.at[2]);
      m.castShadow = true;
      g.add(m);
    }
    return g;
  };
  return {
    fists: build('fists'),
    pistol: build('pistol'),
    smg: build('smg'),
    shotgun: build('shotgun'),
    rifle: build('rifle'),
  };
}
