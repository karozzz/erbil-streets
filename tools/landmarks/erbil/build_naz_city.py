"""Naz City, Gulan Street, Erbil - built in live Blender from refs/naz-city (27 photos: 01 orthophoto, 06-07 the
facade of tower K, 09-18 the Gulan Street row, 23 the entrance porch, 26 the perimeter wall).

Absolute world heights (groundY 0) in the group frame of sites/naz_city.json (Blender X east, Y north).
A gated compound of fourteen identical 13-storey slabs in two staggered rows along Gulan Street, with tower K at the
north-east end turned a quarter. Each: charcoal-grey rendered walls ruled with a white line at every floor, single
windows in white frames, a broad stack of cream balconies on each long face, cream ends with two balcony stacks, a
white eave and a low red hip roof round a dark light-well, a small two-column porch with a pediment on the court side.
Round the compound a 2.5 m wall of concrete panels between dark posts, left open wherever a baked road passes.
Each tower stands on the highest ground under it; walls run below the lowest ground. No lettering.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'naz_city'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/naz_city.json'))
_TR = SITE['terrain']
_OBS = eplan.site_obstacles(SITE)
TOWERS = [[tuple(p) for p in o['blender'][:-1]] for o in SITE['refOutlines'] if (o.get('role') or '').startswith('tower')]
COMPOUND = [tuple(p) for o in SITE['refOutlines'] if 'compound' in (o.get('role') or '') for p in o['blender'][:-1]]
HU, HV = 16.75, 11.5               # half size of the walls (the OSM ring is the balcony line, 1.5 m further out)
FL, NF = 3.2, 13
H = FL * NF + 0.4                  # eave 42 m

PAL = {
    'Grey': dict(colour='#898680', jitter=0.03, noise=0.03),
    'Cream': dict(colour='#ede7d2', jitter=0.02, noise=0.02),
    'Line': dict(colour='#f2f0ea'),
    'Recess': dict(colour='#4a4744', jitter=0.05),
    'GlassNaz': dict(colour='#3e4650', jitter=0.08),
    'RoofRed': dict(colour='#a36754', jitter=0.05, noise=0.05),
    'Well': dict(colour='#3a3836'),
    'Panel': dict(colour='#bdb8ab', jitter=0.04),
    'Post': dict(colour='#3f3d3a'),
    'Lamp': dict(colour='#fff3d0', emit=0.8),
}


def terrain(x, y):
    ox, oy = _TR['origin']
    st, rows = _TR['step'], _TR['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    c, r = int(fx), int(fy)
    tx, ty = fx - c, fy - r
    return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
            (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)


def balcony(b, x0, x1, z, lod):
    """One cream balcony front (the face frame: x along the wall, the wall at y = 0, outwards is -y)."""
    b.add([(x0, -1.5, z), (x1, -1.5, z), (x1, -1.5, z + 1.15), (x0, -1.5, z + 1.15)], [(0, 1, 2, 3)], 'Cream')
    if lod:
        return
    b.add([(x0, 0.0, z), (x1, 0.0, z), (x1, -1.5, z), (x0, -1.5, z)], [(0, 1, 2, 3)], 'Cream', tint=0.8)          # soffit
    for x in (x0, x1):
        v = [(x, 0.0, z), (x, -1.5, z), (x, -1.5, z + 1.15), (x, 0.0, z + 1.15)]
        b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Cream', tint=0.9)


def tower(b, c, z0, zb, court, lod=False):
    """One slab in its own frame: x along the long faces. `court` = +1 / -1: the long face (+y / -y) with the porch."""
    zt = z0 + H
    faces = ((T(-HU, -HV, 0), 2 * HU, True, -1), (T(HU, HV, 0) @ RZ(180), 2 * HU, True, 1),
             (T(HU, -HV, 0) @ RZ(90), 2 * HV, False, 0), (T(-HU, HV, 0) @ RZ(-90), 2 * HV, False, 0))
    for M, L, long_face, side in faces:
        with b.at(M):
            b.rect((0, 0, zb), (L, 0, 0), (0, 0, zt - zb), 'Grey' if long_face else 'Cream')
            if long_face:
                stacks, wins = ((5.0, 15.0),), (2.5, 17.5, 21.5, 25.5, 30.5)
                b.fill(rect_poly(10.0, z0 + FL, 10.0, zt - z0 - FL - 0.6), -0.02, 'Recess')        # the shaded loggia behind the balconies
            else:
                stacks, wins = ((1.6, 8.6), (14.4, 21.4)), (11.5,)
            for f in range(1, NF):
                z = z0 + FL * f
                if not lod and long_face:
                    b.add([(0, -0.03, z - 0.07), (L, -0.03, z - 0.07), (L, -0.03, z + 0.07), (0, -0.03, z + 0.07)], [(0, 1, 2, 3)], 'Line', jitter=False)
                for x0, x1 in stacks:
                    balcony(b, x0, x1, z, lod)
                if lod:
                    continue
                for xm in wins:
                    b.fill(rect_poly(xm, z + 0.95, 1.7, 1.9), -0.03, 'Line')
                    b.fill(rect_poly(xm, z + 1.1, 1.4, 1.6), -0.05, 'GlassNaz')
            if lod:
                for xm in wins:
                    b.fill(rect_poly(xm, z0 + FL + 1.0, 1.5, zt - z0 - FL - 2.0), -0.03, 'GlassNaz', tint=1.3)
            # ground floor: plain, with the porch on the court side
            if long_face and side == court and not lod:
                q = b.M @ Vector((22.0, -3.0, 0.0))
                g = terrain(q.x, q.y)
                b.fill(rect_poly(22.0, z0 + 0.05, 1.8, 2.5), -0.03, 'Recess')
                b.box(19.6, -3.2, z0 + 3.0, 24.4, 0.0, z0 + 3.35, 'Cream')
                b.add([(19.6, -3.2, z0 + 3.35), (24.4, -3.2, z0 + 3.35), (22.0, -3.2, z0 + 4.4)], [(0, 1, 2)], 'Cream')
                b.add([(19.6, -3.2, z0 + 3.35), (22.0, -3.2, z0 + 4.4), (22.0, 0.0, z0 + 4.4), (19.6, 0.0, z0 + 3.35)], [(0, 1, 2, 3)], 'RoofRed')
                b.add([(22.0, -3.2, z0 + 4.4), (24.4, -3.2, z0 + 3.35), (24.4, 0.0, z0 + 3.35), (22.0, 0.0, z0 + 4.4)], [(0, 1, 2, 3)], 'RoofRed')
                for xx in (20.0, 24.0):
                    b.cyl(xx, -2.9, g - 0.2, 0.2, z0 + 3.0 - g + 0.2, 'Cream', seg=8, caps=False)
                for k in range(4):
                    b.box(20.2, -3.0 - 0.32 * (k + 1), min(g, z0 - 0.17 * (k + 1)) - 0.4, 23.8, -3.0 - 0.32 * k, z0 - 0.17 * k, 'Cream', bottom=False)
                b.box(20.2, -3.0, g - 0.4, 23.8, 0.0, z0, 'Cream', bottom=False)
    # white eave, red hip roof round the dark well
    b.box(-HU - 0.7, -HV - 0.7, zt, HU + 0.7, HV + 0.7, zt + 0.45, 'Line')
    outer = [(-HU - 0.5, -HV - 0.5), (HU + 0.5, -HV - 0.5), (HU + 0.5, HV + 0.5), (-HU - 0.5, HV + 0.5)]
    inner = [(-HU + 6.0, -HV + 6.0), (HU - 6.0, -HV + 6.0), (HU - 6.0, HV - 6.0), (-HU + 6.0, HV - 6.0)]
    b.loft([[(x, y, zt + 0.45) for x, y in outer], [(x, y, zt + 2.7) for x, y in inner]], 'RoofRed')
    b.add([(x, y, zt + 1.6) for x, y in inner], [(0, 1, 2, 3)], 'Well')
    b.loft([[(x, y, zt + 2.7) for x, y in inner][::-1], [(x, y, zt + 1.6) for x, y in inner][::-1]], 'Well')
    if not lod:
        b.cbox(0.0, 0.0, zt + 1.6, 5.0, 4.0, 2.4, 'Cream')
    if c is not None:
        c.box(-HU, -HV, zb, HU, HV, zt, None, bottom=False)


def perimeter(b, c, lod=False):
    """The compound wall: concrete panels between dark posts with a globe lamp on every third post; no wall on any
    baked road, sidewalk or walk, so the roads into the compound stay open."""
    if not COMPOUND:
        return 0
    ring = COMPOUND + COMPOUND[:1]
    pts = eplan._path(ring, 3.0)
    n = 0
    for k, (a, e) in enumerate(zip(pts, pts[1:])):
        m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
        if any(eplan.obstacle_hit(q, _OBS, 0.4) is not None for q in (a, m, e)):
            continue
        n += 1
        if lod:
            if k % 4 == 0:
                e2 = pts[min(k + 4, len(pts) - 1)]
                if eplan.obstacle_hit(e2, _OBS, 0.4) is None:
                    eplan._wall(b, None, a, e2, 0.2, None, 2.5, terrain, 'Panel')
            continue
        eplan._wall(b, c, a, e, 0.14, None, 2.4, terrain, 'Panel')
        za = terrain(*a)
        b.box(a[0] - 0.15, a[1] - 0.15, za - 0.3, a[0] + 0.15, a[1] + 0.15, za + 2.6, 'Post', bottom=False)
        if k % 3 == 0:
            with b.at(T(a[0], a[1], za + 2.6)):
                b.lathe([(0.0, 0.0), (0.2, 0.12), (0.2, 0.32), (0.0, 0.44)], 6, 'Lamp')
    return n


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    floors = []
    cc_x, cc_y = (sum(p[0] for p in COMPOUND) / len(COMPOUND), sum(p[1] for p in COMPOUND) / len(COMPOUND)) if COMPOUND else (0.0, 0.0)
    for lod in (False, True):
        b = B(seed=14)
        cc = None if lod else c
        floors = []
        for ring in TOWERS:
            cx, cy = sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4
            k = max(range(4), key=lambda i: hypot(ring[(i + 1) % 4][0] - ring[i][0], ring[(i + 1) % 4][1] - ring[i][1]))
            ang = degrees(atan2(ring[(k + 1) % 4][1] - ring[k][1], ring[(k + 1) % 4][0] - ring[k][0]))
            zs = [terrain(*p) for p in ring] + [terrain(cx, cy)]
            z0, zb = max(zs) + 0.05, min(zs) - 1.5
            floors.append(round(z0, 2))
            # the porch looks to the court: the long face on the side of the compound's middle line
            ny = (-sin(radians(ang)), cos(radians(ang)))
            court = 1 if (cc_x - cx) * ny[0] + (cc_y - cy) * ny[1] > 0 else -1
            with b.at(T(cx, cy, 0), RZ(ang)):
                if cc is not None:
                    with cc.at(T(cx, cy, 0), RZ(ang)):
                        tower(b, cc, z0, zb, court, lod)
                else:
                    tower(b, None, z0, zb, court, lod)
        wall_pieces = perimeter(b, cc, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), towers=len(TOWERS), floors=floors,
                origin='frame centre of the group sheet sites/naz_city.json (world x -1869.59, z -2368.32), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Fourteen identical 13-storey towers (eave 42 m) on their OSM outlines, and the compound wall. Hide the fourteen baked '
                       'tower roofs (855-964 m2, drawn 42 m tall) inside the compound and clear their roof tanks; the low baked buildings in '
                       'the compound (pool block 1349 m2 and the small ones) stay.',
                       'Each tower stands on the highest ground under it (floor levels in `floors`); the two-column porch with its steps is on '
                       'the court side of every tower.',
                       'Compound wall: 2.5 m concrete panels on the OSM boundary (way 343260068), built in 3 m pieces and left out wherever a '
                       'piece would stand on a baked road, sidewalk or walk - those gaps are the ways in. Check it along Gulan Street.',
                       'No lettering. Colours are the current grey and cream scheme, the same on every tower. Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
