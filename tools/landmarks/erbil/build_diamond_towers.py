"""Diamond Towers (Empire World west), Erbil — built in live Blender from refs/empire-world (photos 27, 28, 30).

Absolute world heights (groundY 0) in the group frame of sites/empire_world.json. Three lens-plan residential
towers (44 x 30 m; the middle one 82 m to the roof, the others 76 m): the middle of each long face is a grid of
dark glazing between white slab edges, the ends are wrapped in grey shells that rise above the roof as curved
wings, and a needle stands between them; each tower on a low glazed base. Each stands on top of the highest
ground under it. No lettering.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot, sqrt

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'diamond_towers'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/empire_world.json'))
_TR = SITE['terrain']
A, BQ = 22.0, 15.0                                 # half length, half width of the lens
RAD = (A * A + BQ * BQ) / (2 * BQ)
TOWERS = (('way/637627012', 22.8, 82.0), ('way/637627013', 157.7, 76.0), ('way/637627014', 69.6, 76.0))
FL = 3.3

PAL = {
    'Shell': dict(colour='#8f8f8a', jitter=0.05, noise=0.04, detail='stone'),
    'ShellBack': dict(colour='#6f6f6b', jitter=0.03),
    'GlassDT': dict(colour='#39434a', jitter=0.07),
    'Slab': dict(colour='#e4e4e0', jitter=0.02),
    'GlassShop': dict(colour='#2c373d'),
    'Canopy': dict(colour='#3f7a52', rough=0.6),
    'Roof': dict(colour='#9a9a94', jitter=0.03),
    'Needle': dict(colour='#c9cdd0', rough=0.4),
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


def yy(x):
    return sqrt(max(RAD * RAD - x * x, 0.0)) - (RAD - BQ)


def wing(x, H):
    """Top of the grey shell above the roof: highest at its inner edge, sweeping down to the tip of the lens."""
    t = (abs(x) - A / 2) / (A / 2)
    return H + 9.0 * (1 - max(t, 0.0) ** 1.7)


def tower(b, c, osm, bearing, H, lod=False):
    o = next(o for o in SITE['refOutlines'] if o['osm'] == osm)
    pts = o['blender'][:-1]
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ca, sa = cos(radians(90 - bearing)), sin(radians(90 - bearing))
    world = lambda x, y: (cx + x * ca - y * sa, cy + x * sa + y * ca)
    zs = [terrain(*world(x, y)) for x, y in ((-A, 0), (A, 0), (0, BQ), (0, -BQ), (0, 0))]
    z0, zb = max(zs) + 0.05, min(zs) - 1.5
    n = 8 if lod else 22
    xs = [-A + 2 * A * k / n for k in range(n + 1)]
    nf = int((H - 8.5) / FL)
    with b.at(T(cx, cy, 0), RZ(90 - bearing)):
        for s in (1, -1):
            for xa, xb in zip(xs, xs[1:]):
                pa, pb = (xa, s * yy(xa)), (xb, s * yy(xb))
                if s > 0:
                    pa, pb = pb, pa                                   # keep the outward side to the right
                xm = (xa + xb) / 2
                if abs(xm) > A / 2:
                    ha, hb = z0 + wing(pa[0], H), z0 + wing(pb[0], H)
                    rows = 1 if lod else 6
                    for r in range(rows):
                        za0, zb0 = zb + (ha - zb) * r / rows, zb + (hb - zb) * r / rows
                        za1, zb1 = zb + (ha - zb) * (r + 1) / rows, zb + (hb - zb) * (r + 1) / rows
                        b.add([(pa[0], pa[1], za0), (pb[0], pb[1], zb0), (pb[0], pb[1], zb1), (pa[0], pa[1], za1)], [(0, 1, 2, 3)], 'Shell')
                    # back of the wing above the roof
                    b.add([(pb[0], pb[1], z0 + H), (pa[0], pa[1], z0 + H), (pa[0], pa[1], ha), (pb[0], pb[1], hb)], [(0, 1, 2, 3)], 'ShellBack')
                else:
                    b.add([(pa[0], pa[1], zb), (pb[0], pb[1], zb), (pb[0], pb[1], z0 + 8.5), (pa[0], pa[1], z0 + 8.5)], [(0, 1, 2, 3)], 'GlassShop')
                    if lod:
                        b.add([(pa[0], pa[1], z0 + 8.5), (pb[0], pb[1], z0 + 8.5), (pb[0], pb[1], z0 + H), (pa[0], pa[1], z0 + H)], [(0, 1, 2, 3)], 'GlassDT')
                        continue
                    for f in range(nf):
                        za = z0 + 8.5 + (H - 8.5) * f / nf
                        zc = z0 + 8.5 + (H - 8.5) * (f + 1) / nf
                        b.add([(pa[0], pa[1], za), (pb[0], pb[1], za), (pb[0], pb[1], za + 0.55), (pa[0], pa[1], za + 0.55)], [(0, 1, 2, 3)], 'Slab')
                        b.add([(pa[0], pa[1], za + 0.55), (pb[0], pb[1], za + 0.55), (pb[0], pb[1], zc), (pa[0], pa[1], zc)], [(0, 1, 2, 3)], 'GlassDT')
            # the inner edge of each wing above the roof
            for e in (-1, 1):
                x = e * A / 2
                v = [(x, 0.0, z0 + H), (x, s * yy(x), z0 + H), (x, s * yy(x), z0 + wing(x, H)), (x, 0.0, z0 + wing(x, H))]
                b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'ShellBack')
        if not lod:
            # white mullions over the glazing: with the slab edges they make the window grid
            for s in (1, -1):
                for x in xs:
                    if abs(x) < A / 2 + 0.1:
                        y = s * (yy(x) + 0.07)
                        b.bar((x, y, z0 + 8.5), (x, y, z0 + H), 0.24, 'Slab', d=0.1)
        ring = [(x, yy(x)) for x in xs] + [(x, -yy(x)) for x in reversed(xs[1:-1])]
        b.cap(ring[::-1], z0 + H, 'Roof')
        b.cyl(0, 0, z0 + H, 0.9, 13.0, 'Needle', seg=6 if lod else 10, r1=0.05)
        if not lod:
            b.cbox(0, 0, z0 + H, 9.0, 6.0, 2.4, 'ShellBack')
            # green canopy band over the glazed base
            for s in (1, -1):
                for xa, xb in zip(xs, xs[1:]):
                    if abs((xa + xb) / 2) > A / 2:
                        continue
                    pa, pb = (xa, s * yy(xa)), (xb, s * yy(xb))
                    b.add([(pa[0], pa[1], z0 + 4.4), (pb[0], pb[1], z0 + 4.4), (pb[0], pb[1] + s * 2.2, z0 + 4.2), (pa[0], pa[1] + s * 2.2, z0 + 4.2)],
                          [(0, 1, 2, 3), (3, 2, 1, 0)], 'Canopy')
    if c is not None:
        with c.at(T(cx, cy, 0), RZ(90 - bearing)):
            ring = [(x, yy(x)) for x in xs[::2]] + [(x, -yy(x)) for x in reversed(xs[::2][1:-1])]
            c.prism(ring[::-1], zb, z0 + H, None)
    return round(z0, 2), (round(cx, 1), round(cy, 1))


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    info_t = {}
    for lod in (False, True):
        b = B(seed=14)
        for osm, brg, H in TOWERS:
            info_t[osm] = tower(b, None if lod else c, osm, brg, H, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=8.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                towers={k: dict(floor=v[0], centre=v[1]) for k, v in info_t.items()},
                origin='frame centre of the group sheet sites/empire_world.json (world x -3574.23, z -1214.56), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Three towers in one model in the Empire World group frame (same sheet as empire_world). Hide the three baked tower roofs '
                       '(OSM ways 637627012, 637627013, 637627014 in refOutlines); the baked podium between them stays.',
                       'Each tower stands on top of the highest ground under its own lens (floor levels in `towers`); walls run 1.5 m below the '
                       'lowest ground. Long LOD range. No lettering.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
