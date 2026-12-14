"""Driver for the live Blender session: build a landmark from its builder, check it against the baked streets, save it.

    import edrive, importlib; importlib.reload(edrive)
    ns, info = edrive.run('majidi_mall')            # build + checks, no save
    edrive.run('majidi_mall', save=True)            # ... and write models/<id>.blend + .json
"""
import contextlib
import io
import time
from math import hypot

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = '/Users/karoz/Documents/ErbilLandmarks'


def _resample(pts, step):
    out = [pts[0]]
    for a, c in zip(pts, pts[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, round(L / step))
        out += [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def street_check(ns, info, quiet=False):
    """Nothing may stand on a baked carriageway, sidewalk or walk. Rays along every road lane edge / centre line and every
    walk at knee and head height against the model and the collider; faces lying up to 0.3 m high (paving, lines, kerbs)
    do not count, nor does anything above 4.5 m (canopies, bridges)."""
    import eplan
    site = ns['SITE']
    terrain = eplan.site_terrain(site, info.get('groundY') or 0.0)
    trees = []
    for cname in ('Export', 'Collider'):
        bm = bmesh.new()
        for ob in bpy.data.collections[cname].all_objects:
            if ob.type == 'MESH' and not ob.name.startswith('_'):
                tmp = bmesh.new()
                tmp.from_mesh(ob.data)
                tmp.transform(ob.matrix_world)
                me = bpy.data.meshes.new('_tmp')
                tmp.to_mesh(me)
                bm.from_mesh(me)
                bpy.data.meshes.remove(me)
                tmp.free()
        trees.append((cname, BVHTree.FromBMesh(bm), bm))
    hits = []

    def cast(a, c, kind):
        L = hypot(c[0] - a[0], c[1] - a[1])
        if L < 0.2:
            return
        for cname, tr, _ in trees:
            for h in (0.6, 1.6, 3.0):
                o = Vector((a[0], a[1], terrain(*a) + h))
                e = Vector((c[0], c[1], terrain(*c) + h))
                if tr.ray_cast(o, (e - o).normalized(), (e - o).length)[0] is not None:
                    hits.append((round(a[0], 1), round(a[1], 1), kind, cname, h))
                    return
    n = 0
    for r in site['baked']['roads']:
        pts = _resample([tuple(p) for p in r['points']], 2.0)
        half = r['width'] / 2 + r.get('sidewalk', 0) - 0.15
        for a, c in zip(pts, pts[1:]):
            L = hypot(c[0] - a[0], c[1] - a[1]) or 1.0
            nx, ny = -(c[1] - a[1]) / L, (c[0] - a[0]) / L
            for off in (-half, 0.0, half):
                n += 1
                cast((a[0] + nx * off, a[1] + ny * off), (c[0] + nx * off, c[1] + ny * off), 'road ' + r.get('cls', ''))
    for w in site['baked']['walks']:
        pts = _resample([tuple(p) for p in w['points']], 1.5)
        for a, c in zip(pts, pts[1:]):
            n += 1
            cast(a, c, 'walk ' + str(w.get('kind')))
    for _, _, bm in trees:
        bm.free()
    if not quiet:
        print('street check: %d rays, %d blocked' % (n, len(hits)), hits[:12])
    return hits


def run(model_id, save=False, check=True, ao=True):
    t0 = time.time()
    ns = {}
    path = '%s/blender/build_%s.py' % (ROOT, model_id)
    exec(compile(open(path).read(), 'build_' + model_id, 'exec'), ns)
    with contextlib.redirect_stdout(io.StringIO()) as out:
        ob, info = ns['build']() if ao else ns['build'](ao=False)
    site = [ln for ln in out.getvalue().splitlines() if ln.startswith('site ')]
    print(model_id, 'built in %.1f s' % (time.time() - t0), {k: info.get(k) for k in ('tris', 'lod_tris', 'collider_tris')}, site)
    hits = street_check(ns, info) if check and 'SITE' in ns else []
    if save:
        ns['finish'](model_id, info)
        print('saved', model_id)
    return ns, info
