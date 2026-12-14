"""Colliders for the small props a builder draws without one (kerbs, benches, basins, bollards, planters, posts).

The walk check (tools/landmarks/walkcheck.ts in the repo) found players walking through them, or wading in them up to the
knee. `solidify(model_id, ground_y)` runs from elib.finish. For the materials listed for the model in SOLID_MATERIALS,
in the `Export` meshes: every upward face 0.12-UP_MAX m over the site sheet's terrain and under MAX_SPAN m across
becomes a prism down into the ground, and every thin standing part without one (a pole: foot within FOOT m of the
ground, under 1 m across, over 0.5 m tall) its convex hull, in a mesh `Collider_auto` in the `Collider` collection.
"""
import json
import os

import bmesh
import bpy

ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SOLID_MATERIALS = {
    'erbil_international_hotel': ('Kerb', 'Steel'),
    'naz_city': ('Cream',),
    'jalil_khayat': ('Stone', 'StoneLight', 'Marble'),
    'st_joseph': ('Marble', 'Hedge', 'Stone', 'StoneLight', 'White'),
    'erbil_airport': ('Rubber', 'Steel'),
    'tulip_towers': ('PodWhite',),
    'mudhafaria_minaret': ('Hedge', 'White', 'Wood', 'Iron'),      # Iron: the plaza lamp posts were walked through
    'family_mall': ('White', 'Granite', 'Pole'),
    'majidi_mall': ('Pole',),
    'shar_park': ('Wood', 'Iron', 'Coping'),
    'empire_world': ('StoneW', 'Bronze'),
    'kurdistan_parliament': ('Stone',),
    'franso_hariri_stadium': ('PinkFrame', 'GlassBox', 'Net', 'Black'),
    'divan_erbil': ('StoneDark',),
}
# Upright faces of these materials standing on the ground (piers, low walls, glass shop fronts, frames, nets): the
# walk check walked through them. Each such face goes into the collider as it is drawn.
SOLID_WALLS = {
    'divan_erbil': ('StoneLight', 'Bronze'),
    'qaysari_bazaar': ('Brick',),
    'majidi_mall': ('GlassShop', 'Steel'),
    'family_mall': ('GlassBlue', 'White', 'Beige'),
    'franso_hariri_stadium': ('Concrete', 'GlassBox', 'Net', 'PinkFrame'),
    'erbil_international_hotel': ('Beige', 'Steel'),
    'rotana_erbil': ('Stone',),
    'mrf_quattro': ('GlassIn',),
    'gulan_park': ('StoneM',),
    'mudhafaria_minaret': ('Hedge', 'Bark', 'White'),
    'st_joseph': ('Stone', 'StoneLight'),
    'empire_world': ('StoneW', 'GlassLobby'),
    'jalil_khayat': ('Stone', 'StoneLight', 'Marble'),
}
WALL_MIN = 0.8
FOOT = 0.5
# Upward faces higher than this are canopies, sills and tables people pass under or beside: no block under them.
UP_MAX = 1.3
MAX_SPAN = 12.0


def _parts(bm):
    """Loose parts: faces joined by edges within one material."""
    seen = set()
    for f in bm.faces:
        if f in seen:
            continue
        part, stack = [], [f]
        seen.add(f)
        while stack:
            g = stack.pop()
            part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen and h.material_index == g.material_index:
                        seen.add(h)
                        stack.append(h)
        yield part


def solidify(model_id, ground_y=0.0):
    mats = SOLID_MATERIALS.get(model_id, ())
    walls = SOLID_WALLS.get(model_id, ())
    sheet = '%s/sites/%s.json' % (ROOT, model_id)
    if not (mats or walls) or not os.path.exists(sheet):
        return 0
    import eplan
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    site = eplan.site_terrain(json.load(open(sheet)), ground_y)
    # the builder's own collider floors (a raised pitch, a mosque platform) are ground too
    floors = []
    for o in bpy.data.collections['Collider'].all_objects:
        if o.type == 'MESH' and o.name != 'Collider_auto':
            fb = bmesh.new()
            fb.from_mesh(o.data)
            fb.transform(o.matrix_world)
            floors.append(BVHTree.FromBMesh(fb))
            fb.free()

    def terrain(x, y, below=None):
        """Ground under (x, y): the site terrain, or a collider surface above it and under `below`."""
        g = site(x, y)
        if below is not None:
            for t in floors:
                hit = t.ray_cast(Vector((x, y, below - 0.02)), Vector((0, 0, -1)), below - g)
                if hit[0] is not None:
                    g = max(g, hit[0].z)
        return g
    old = bpy.data.objects.get('Collider_auto')
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    out = bmesh.new()
    count = 0
    for ob in bpy.data.collections['Export'].all_objects:
        if ob.type != 'MESH':
            continue
        names = [s.material.name if s.material else '' for s in ob.material_slots]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        # Upward faces (bench seats, kerb and step tops, planter rims, bollard caps) 0.12-1.3 m over the ground, each as a
        # prism down into it: per face, because builders often draw a box as six unconnected faces, and a kerb ring
        # stays a ring (a hull would fill the lawn inside it).
        for f in bm.faces:
            if names[f.material_index] in walls and abs(f.normal.z) < 0.3:
                zs = [v.co.z for v in f.verts]
                cx_ = sum(v.co.x for v in f.verts) / len(f.verts)
                cy_ = sum(v.co.y for v in f.verts) / len(f.verts)
                g = terrain(cx_, cy_, min(zs) + 0.3)
                if min(zs) - g <= FOOT and max(zs) - min(zs) >= WALL_MIN:
                    vs_ = [out.verts.new(v.co) for v in f.verts]
                    out.faces.new(vs_)
                    out.faces.new(list(reversed([out.verts.new(v.co) for v in f.verts])))
                    count += 1
                continue
            if names[f.material_index] not in mats or f.normal.z <= 0.5:
                continue
            xs, ys, zs = [v.co.x for v in f.verts], [v.co.y for v in f.verts], [v.co.z for v in f.verts]
            g = terrain((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))
            if not 0.12 <= max(zs) - g <= UP_MAX or max(max(xs) - min(xs), max(ys) - min(ys)) > MAX_SPAN:
                continue
            top = [out.verts.new(v.co) for v in f.verts]
            bot = [out.verts.new((v.co.x, v.co.y, g - 0.3)) for v in f.verts]
            out.faces.new(top)
            for i in range(len(top)):
                j = (i + 1) % len(top)
                out.faces.new((bot[i], bot[j], top[j], top[i]))
            count += 1
        # Thin standing parts without an upward face (poles, posts): their convex hull.
        for part in _parts(bm):
            if names[part[0].material_index] not in mats or names[part[0].material_index] in walls or any(f.normal.z > 0.5 for f in part):
                continue
            vs = list({v for f in part for v in f.verts})
            xs, ys, zs = [v.co.x for v in vs], [v.co.y for v in vs], [v.co.z for v in vs]
            g = terrain((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs) + 0.3)
            if min(zs) - g > FOOT or max(zs) - min(zs) < 0.5 or max(max(xs) - min(xs), max(ys) - min(ys)) > 1.0:
                continue
            new = [out.verts.new(v.co) for v in vs]
            hull = bmesh.ops.convex_hull(out, input=new)
            # the hull's interior points stay as loose verts: drop them
            bmesh.ops.delete(out, geom=[v for v in hull.get('geom_interior', []) if isinstance(v, bmesh.types.BMVert)], context='VERTS')
            count += 1
        bm.free()
    if count:
        me = bpy.data.meshes.new('Collider_auto')
        out.to_mesh(me)
        col = bpy.data.objects.new('Collider_auto', me)
        bpy.data.collections['Collider'].objects.link(col)
        col.hide_render = True
        col.hide_set(True)
    out.free()
    print('esolid', model_id, count, 'props')
    return count
