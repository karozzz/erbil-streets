"""Dumps a scripted landmark scene (e.g. build_saray.py) for `npm run landmark <id>` (ADR-037).

Run inside Blender with LANDMARK_ID set. Meshes in the collection `Export` (or `LANDMARK_COLLECTION`) become the vertex-coloured `model`
(material base colour times the per-face `Tint` attribute; roughness from the material; materials named
`Glass*` use the game's glass shading); meshes in `Collider` become the collider (`LANDMARK_COLLIDER=` empty writes none: a distance LOD, ADR-041). A textured model (a
photogrammetry scan, see import_scan.py) also writes its UVs and its texture (WebP) next to the dump: every Export
mesh then needs a UV map, and the texture is the first image texture of its material. Blender X east / Y north / Z up
around the footprint centre turn into glTF x east / y up / z south. Objects named as signs, emblems or logos are
refused (no real business names or logos in the game).
"""
import json
import os
import re

import bpy
import numpy as np

ID = os.environ['LANDMARK_ID']
OUT = os.environ.get('LANDMARK_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'landmarks')
MODEL = os.environ.get('LANDMARK_COLLECTION', 'Export')
COLLIDER = os.environ.get('LANDMARK_COLLIDER', 'Collider')
BANNED = ('sign', 'emblem', 'logo')
# World-projected PBR texture set per material (ADR-044), written as a per-vertex class id the game maps to a layer
# of its texture array (src/content/surfaceTextures.ts, same order; 0 = vertex colour only). A material's custom
# property `texture` (one of these names) wins; otherwise the first name pattern that matches.
TEXTURE_CLASSES = ('none', 'brick', 'mud', 'plaster', 'stone', 'sett', 'asphalt', 'concrete', 'timber')
TEXTURE_RULES = (
    (r'^(Glass|Lamp|Shade|Iron|Tile|Dome|Water|Jet|Pool|Flag|Black|Dial|Steel|Shelter|Shop|Bridge)', 'none'),
    (r'^(Brick|MosqueWall|Buff)', 'brick'),
    (r'^(Mud|RoofMud|Rubble|Yard|Earth|AlleyEarth)', 'mud'),
    (r'^(Plaster|Trim|Roof|Ochre|Render|Cornice|Wall$)', 'plaster'),
    (r'^(Stone|RetWall|StatueStone|Drain|Marble|Coping|Granite|Rock|Plinth)', 'stone'),
    (r'^(Sett|Paving|AlleyPave|Plaza|TopPave)', 'sett'),
    (r'^(RampRoad|Asphalt|Road)', 'asphalt'),
    (r'^(Concrete|Kerb|Curb|Slab|Soffit)', 'concrete'),
    (r'^(Timber|Wood|Crate|Lattice)', 'timber'),
    # eplan.py site materials are named by colour (`P<hex>`): its default wall/kerb, the plans' masonry walls,
    # concrete and asphalt pavings. Other plan colours (fences, gates, grass, gravel, water) stay vertex colour.
    (r'^P(d9cfbd|eeeeea)$', 'plaster'),
    (r'^P(cfc8b8|c8c2b4|c9c2b4|9a968c)$', 'concrete'),
    (r'^P(3d3f42|4a4a48|55555a|a8473a)$', 'asphalt'),
)


def surface(mat):
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    glass = mat.name.startswith('Glass')
    emit = min(1.0, p.inputs['Emission Strength'].default_value * 0.5)
    return np.array(p.inputs['Base Color'].default_value[:3]), (0.18 if glass else p.inputs['Roughness'].default_value, float(glass), emit)


def texture_class(mat):
    name = mat.get('texture') or next((c for pattern, c in TEXTURE_RULES if re.match(pattern, mat.name)), 'none')
    return TEXTURE_CLASSES.index(name)


def texture_image(collection):
    """The image of the first image-texture node on the Export meshes' materials, or None (vertex colours only)."""
    for ob in bpy.data.collections[collection].all_objects:
        for slot in ob.material_slots:
            if slot.material and slot.material.node_tree:
                for node in slot.material.node_tree.nodes:
                    if node.type == 'TEX_IMAGE' and node.image:
                        return node.image
    return None


def dump(collection, coloured, textured=False):
    dg = bpy.context.evaluated_depsgraph_get()
    pos, nrm, col, srf, idx, uvs, parts, rigs, cls = [], [], [], [], [], [], [], [], []
    base = 0
    for ob in bpy.data.collections[collection].all_objects:
        if ob.type != 'MESH':
            continue
        assert not any(w in ob.name.lower() for w in BANNED), ob.name
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        n = len(me.loops)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        vi = np.empty(n, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        m = np.array(ob.matrix_world)
        pos.append(co.reshape(-1, 3)[vi] @ m[:3, :3].T + m[:3, 3])
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get('loops', tri)
        if coloured and textured:
            if not me.uv_layers.active:
                raise RuntimeError(f'{ob.name}: textured export needs a UV map')
            uv = np.empty(n * 2, np.float32)
            me.uv_layers.active.data.foreach_get('uv', uv)
            uv = uv.reshape(-1, 2)
            uv[:, 1] = 1 - uv[:, 1]  # glTF's V runs down the image
            uvs.append(uv)
        if coloured:
            nr = np.empty(n * 3, np.float32)
            me.corner_normals.foreach_get('vector', nr)
            nrm.append(nr.reshape(-1, 3) @ np.linalg.inv(m[:3, :3]))
            # A loop triangle of a twisted quad (or a sliver) can wind against its face's normal and draw unlit:
            # wind every triangle with its corners' shading normal.
            t = tri.reshape(-1, 3)
            p = pos[-1]
            winding = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            against = (winding * nrm[-1][t].sum(axis=1)).sum(axis=1) < 0
            t[against] = t[against][:, [0, 2, 1]]
            slot = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', slot)
            total = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('loop_total', total)
            tint = np.ones(len(me.polygons) * 4, np.float32)
            if 'Tint' in me.attributes:
                me.attributes['Tint'].data.foreach_get('color', tint)
            table = [surface(mat) for mat in me.materials]
            face_rgb = np.array([t[0] for t in table])[slot] * tint.reshape(-1, 4)[:, :3]
            col.append(np.repeat(face_rgb, total, axis=0))
            # Instanced props (vehicles) take some colours per instance: a material's `game_part` names the
            # colour slot (game/factories/meshKit Part; 7 = this fixed colour).
            slot_part = np.array([int(mat.get('game_part', 7)) for mat in me.materials])[slot]
            parts.append(np.repeat(slot_part, total))
            # Characters (build_bodies.py): the limb each vertex swings with and how strongly, limb * 32 + weight * 31.
            rig = np.full(len(me.vertices), 31, np.int32)
            if 'game_rig' in me.attributes:
                me.attributes['game_rig'].data.foreach_get('value', rig)
            rigs.append(rig[vi])
            srf.append(np.repeat(np.array([t[1] for t in table])[slot], total, axis=0))
            cls.append(np.repeat(np.array([texture_class(mat) for mat in me.materials])[slot], total))
        idx.append(tri + base)
        base += n
        ob.evaluated_get(dg).to_mesh_clear()
    to_game = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    out = [to_game(np.concatenate(pos)), np.concatenate(idx)]
    if coloured:
        normals = to_game(np.concatenate(nrm))
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        out += [
            normals,
            np.clip(np.concatenate(col), 0, 1),
            np.concatenate(srf),
            np.concatenate(uvs) if uvs else None,
            np.concatenate(parts),
            np.concatenate(rigs),
            np.concatenate(cls),
        ]
    return out


image = texture_image(MODEL)
pos, idx, nrm, col, srf, uv, part, rig, cls = dump(MODEL, True, textured=image is not None)
has_parts = bool((part != 7).any())
has_rig = bool((rig != 31).any())
has_classes = bool((cls != 0).any())
if image is not None:
    # The texture carries the colour: vertex colours stay white unless the material tints them.
    col = np.ones_like(col)
cpos, cidx = dump(COLLIDER, False) if COLLIDER else (np.zeros((0, 3), np.float32), np.zeros(0, np.uint32))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, f'{ID}.bin'), 'wb') as f:
    for block, kind in ((pos, '<f4'), (nrm, '<f4'), (col * 255, 'u1'), (srf * 255, 'u1'), (idx, '<u4'), (cpos, '<f4'), (cidx, '<u4')):
        f.write(np.ascontiguousarray(np.round(block) if kind == 'u1' else block).astype(kind).tobytes())
    if uv is not None:
        f.write(np.ascontiguousarray(uv).astype('<f4').tobytes())
    if has_parts:
        f.write(np.ascontiguousarray(part).astype('u1').tobytes())
    if has_rig:
        f.write(np.ascontiguousarray(rig).astype('u1').tobytes())
    if has_classes:
        f.write(np.ascontiguousarray(cls).astype('u1').tobytes())
if image is not None:
    # WebP for the game (CLAUDE.md: no uncompressed PNGs); a copy so the source image is left untouched.
    out = image.copy()
    out.filepath_raw = os.path.join(OUT, f'{ID}.webp')
    out.file_format = 'WEBP'
    out.save()
    bpy.data.images.remove(out)
meta = {
    'vertices': len(pos),
    'triangles': len(idx) // 3,
    'colliderVertices': len(cpos),
    'colliderTriangles': len(cidx) // 3,
    'height': float(pos[:, 1].max()),
    'reach': float(np.hypot(pos[:, 0], pos[:, 2]).max()),
    'source': os.path.basename(bpy.data.filepath) or 'scripted',
    'uvs': uv is not None,
    'parts': has_parts,
    'rig': has_rig,
    'classes': has_classes,
    'texture': f'{ID}.webp' if image is not None else None,
}
with open(os.path.join(OUT, f'{ID}.json'), 'w') as f:
    json.dump(meta, f, indent=2)
print(json.dumps(meta))
