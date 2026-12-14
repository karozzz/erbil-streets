"""Family Mall, Erbil (+ the Family Fun ferris wheel) — built in live Blender from refs/family-mall (25 photos).

Absolute world heights (groundY 0), world-aligned in the site frame of sites/family_mall.json. The mass follows
the OSM outline (banded beige walls, blue glass drum, glazed park side); on the white roof: the geodesic main
dome, ten leaf skylights, the green dome with its lattice spire, a pyramid and a barrel-vault skylight; on the
west: the glazed entrance with fan canopy, white lens blade (no lettering) and the broad stair; the ferris wheel
stands east of the building. No brand names anywhere.
"""
import json
import math
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'family_mall'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/family_mall.json'))
_TR = SITE['terrain']
FP = [tuple(p) for p in SITE['footprint']['blender']]
OFF = (-24.2, 8.2)                 # OSM-centroid frame of the brief -> site frame
ZF = 19.0                          # entrance floor level (west ground 17.2 + the stair)
ZR = ZF + 17.0                     # roof parapet
BASE = _TR['outline']['min'] - 1.5
ENT = (-144.6, -36.0)              # middle of the west entrance front
ENT_ROT = -82.0
PYLON = (-170.0, 5.0)              # blank sign pylon on the west frontage (its old spot lay under the real footbridge's deck)

PAL = dict({
    'Beige': dict(colour='#d5c8b4', jitter=0.03, noise=0.05),
    'BeigeDark': dict(colour='#b3a680', jitter=0.03, noise=0.05),
    'GlassBlue': dict(colour='#045d84'),
    'GlassDome': dict(colour='#41504c'),
    'GlassGreen': dict(colour='#355b5e'),
    'GlassSky': dict(colour='#5b7a7e'),
    'White': dict(colour='#f2f2f0', rough=0.5),
    'Roof': dict(colour='#f4f4f1', rough=0.7, noise=0.03),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
    'Granite': dict(colour='#a38a80', rough=0.6, jitter=0.03),
    'Gold': dict(colour='#d9b23a', rough=0.45),
    'Paving': dict(colour='#998569', jitter=0.03, noise=0.05),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.04),
    'Shade': dict(colour='#1d1c1a', rough=0.95),
    'Red': dict(colour='#c8322e', rough=0.5),
    'Gondola': dict(colour='#e9e3d0', rough=0.5, jitter=0.25),
    'Lamp': dict(colour='#fff1c9', emit=1.0),
}, **FLAG_PAL)


def terrain(x, y):
    ox, oy = _TR['origin']
    st, rows = _TR['step'], _TR['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    c, r = int(fx), int(fy)
    tx, ty = fx - c, fy - r
    return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
            (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)


def P(e, n):
    return (e + OFF[0], n + OFF[1])


def walls(b, lod=False):
    """Extruded OSM outline with a facade style per edge."""
    ring = ccw(FP)
    drum = P(-102, -88)
    n = len(ring)
    for i in range(n):
        a, c = ring[i], ring[(i + 1) % n]
        L = hypot(c[0] - a[0], c[1] - a[1])
        if L < 0.3:
            continue
        mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        nx, ny = (c[1] - a[1]) / L, -(c[0] - a[0]) / L
        ang = degrees(atan2(c[1] - a[1], c[0] - a[0]))
        if hypot(mid[0] - drum[0], mid[1] - drum[1]) < 21.0:
            style = 'drum'
        elif mid[0] < -138 and -62 < mid[1] < -12 and nx < -0.5:
            style = 'entrance'
        elif mid[0] > 58 and ny > 0.15:
            style = 'park'
        else:
            style = 'banded'
        with b.at(T(a[0], a[1], 0), RZ(ang)):
            if style == 'entrance':
                b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZF - BASE), 'Granite')
                b.rect((0, 0, ZF), (L, 0, 0), (0, 0, 12.0), 'GlassBlue', None if lod else (3.2, 4.0))
                b.rect((0, 0, ZF + 12.0), (L, 0, 0), (0, 0, ZR - ZF - 12.0), 'Beige')
            elif style == 'drum':
                b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZF - BASE), 'Beige')
                for k in range(4):
                    z0 = ZF + 0.3 + k * 4.2
                    b.rect((0, 0, z0), (L, 0, 0), (0, 0, 3.4), 'GlassBlue')
                    b.rect((0, 0, z0 + 3.4), (L, 0, 0), (0, 0, 0.8), 'White')
                b.rect((0, 0, ZF), (L, 0, 0), (0, 0, 0.3), 'White')
            elif style == 'park':
                b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZF + 1.0 - BASE), 'Beige')
                for k in range(2):
                    z0 = ZF + 1.0 + k * 6.6
                    b.rect((0, 0, z0), (L, 0, 0), (0, 0, 5.4), 'GlassBlue', None if lod else (4.0, None))
                    b.rect((0, 0, z0 + 5.4), (L, 0, 0), (0, 0, 1.2), 'Gold')
                b.rect((0, 0, ZF + 14.2), (L, 0, 0), (0, 0, ZR - ZF - 14.2), 'White')
            else:
                b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZF - BASE), 'BeigeDark')
                if lod:
                    b.rect((0, 0, ZF), (L, 0, 0), (0, 0, ZR - ZF), 'Beige')
                else:
                    nb = 10
                    h = (ZR - ZF) / nb
                    for k in range(nb):
                        b.rect((0, 0, ZF + h * k), (L, 0, 0), (0, 0, h * 0.72), 'Beige', (9.0, None))
                        b.rect((0, 0, ZF + h * k + h * 0.72), (L, 0, 0), (0, 0, h * 0.28), 'BeigeDark')
                    # shopfront / service doors at ground level on longer runs
                    if L > 9:
                        m = int(L / 9)
                        for j in range(m):
                            xx = L * (j + 0.5) / m
                            b.add([(xx - 2.2, -0.04, ZF + 0.2), (xx + 2.2, -0.04, ZF + 0.2), (xx + 2.2, -0.04, ZF + 3.6), (xx - 2.2, -0.04, ZF + 3.6)],
                                  [(0, 1, 2, 3)], 'GlassBlue' if (i + j) % 3 else 'Grey', tint=0.8)
            b.rect((0, 0, ZR), (L, 0, 0), (0, 0, 0.9), 'White')
    b.cap(ring, ZR + 0.3, 'Roof')
    inner = offset_closed(ring, -0.6)
    b.loft([[(x, y, ZR + 0.9) for x, y in ring], [(x, y, ZR + 0.9) for x, y in inner], [(x, y, ZR + 0.3) for x, y in inner]], 'White')
    return ring


def geodesic_dome(b, r, rise, glass, seg=24, rings=6, lod=False):
    """Low glass dome with a white triangulated lattice."""
    R = (r * r + rise * rise) / (2 * rise)
    a_max = math.asin(r / R)
    prof = [(R * sin(a_max * (1 - k / rings)), R * cos(a_max * (1 - k / rings)) - (R - rise)) for k in range(rings + 1)]
    prof[-1] = (0.0, rise)
    b.lathe(prof, seg, glass, smooth=False)
    b.lathe([(r + 0.5, -0.6), (r + 0.5, 0.25), (r, 0.3)], seg, 'White', smooth=False)
    if lod:
        return
    for k in range(rings):
        r0, z0 = prof[k]
        r1, z1 = prof[k + 1]
        for j in range(seg):
            a0 = 2 * pi * (j + 0.5 * (k % 2)) / seg
            a1 = a0 + 2 * pi / seg
            am = a0 + pi / seg
            p0 = ((r0 + 0.05) * cos(a0), (r0 + 0.05) * sin(a0), z0 + 0.05)
            p1 = ((r0 + 0.05) * cos(a1), (r0 + 0.05) * sin(a1), z0 + 0.05)
            pm = ((r1 + 0.05) * cos(am), (r1 + 0.05) * sin(am), z1 + 0.05)
            b.bar(p0, p1, 0.16, 'White', d=0.1)
            if r1 > 0.5:
                b.bar(p0, pm, 0.14, 'White', d=0.1)
                b.bar(p1, pm, 0.14, 'White', d=0.1)
    with b.at(T(0, 0, rise)):
        b.lathe([(1.6, -0.15), (1.6, 0.5), (1.2, 0.9), (0.0, 1.1)], 12, 'White')


def roof_features(b, lod=False):
    z = ZR + 0.3
    ax = 10.0                                   # the spine runs 10 deg north of east
    # nine leaf skylights, 35 x 5 m, slanting alternately: four west of the big dome and five east of it, each row
    # lying level east-west (positions and size measured on the 2025 orthophoto, checks/family_mall.md)
    leaves = [(-123.0, -31.5), (-111.5, -31.5), (-99.5, -31.5), (-87.5, -31.5),
              (-38.0, -22.0), (-26.5, -22.0), (-15.0, -22.0), (-3.5, -22.0), (9.0, -22.0)]
    for k, (lx, ly) in enumerate(leaves):
        with b.at(T(lx, ly, z), RZ(14 if k % 2 == 0 else -14)):
            n = 4 if lod else 8
            right = [(2.5 * sin(pi * j / n), -17.5 + 35 * j / n) for j in range(n + 1)]
            left = [(-x, y) for x, y in reversed(right[1:-1])]
            lens = right + left
            b.prism(lens, 0.0, 0.7, 'White', top='GlassSky')
            if not lod:
                b.box(-0.12, -17.0, 0.7, 0.12, 17.0, 0.95, 'White')
    dc = P(-37, -36)
    with b.at(T(dc[0], dc[1], z)):
        geodesic_dome(b, 18.5, 12.0, 'GlassDome', seg=12 if lod else 24, rings=3 if lod else 6, lod=lod)
    gc = (-34.8, 45.0)                          # the green dome is an oval, 30.5 m east-west by 22 m, on the orthophoto
    with b.at(T(gc[0], gc[1], z)):
        with b.at(S(1.0, 0.72, 1.0)):
            geodesic_dome(b, 15.25, 9.0, 'GlassGreen', seg=10 if lod else 20, rings=3 if lod else 5, lod=lod)
        # lattice spire
        zt = 9.0
        legs = [(1.4 * cos(a), 1.4 * sin(a)) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]
        for lx, ly in legs:
            b.bar((lx, ly, zt - 0.5), (lx * 0.12, ly * 0.12, zt + 17.0), 0.14, 'Gold')
        if not lod:
            for j in range(8):
                f0, f1 = 1 - 0.88 * j / 8, 1 - 0.88 * (j + 1) / 8
                z0, z1 = zt - 0.5 + 17.5 * j / 8, zt - 0.5 + 17.5 * (j + 1) / 8
                for q in range(4):
                    a, c = legs[q], legs[(q + 1) % 4]
                    b.bar((a[0] * f0, a[1] * f0, z0), (c[0] * f1, c[1] * f1, z1), 0.07, 'Gold')
                    b.bar((a[0] * f1, a[1] * f1, z1), (c[0] * f1, c[1] * f1, z1), 0.07, 'Gold')
        b.lathe([(0.12, zt + 17.0), (0.05, zt + 20.0), (0.0, zt + 20.5)], 5, 'Gold')
    pc = (41.4, -19.8)                          # pyramid skylight: 21.4 x 37.8 m, turned 5 deg
    with b.at(T(pc[0], pc[1], z), RZ(5.0)):
        b.loft([[(-10.7, -18.9, 0), (10.7, -18.9, 0), (10.7, 18.9, 0), (-10.7, 18.9, 0)], [(0, -6, 8.0), (0.01, -6, 8.0), (0.01, 6, 8.0), (0, 6, 8.0)]], 'GlassSky')
        if not lod:
            for (xa, ya) in ((-10.7, -18.9), (10.7, -18.9), (10.7, 18.9), (-10.7, 18.9)):
                b.bar((xa, ya, 0.05), (0, -6 if ya < 0 else 6, 8.05), 0.2, 'White')
            b.bar((0, -6, 8.05), (0, 6, 8.05), 0.2, 'White')
    vc = (14.4, 82.2)                           # barrel-vault skylight: 45.8 x 17 m, turned 4 deg
    with b.at(T(vc[0], vc[1], z), RZ(4.0)):
        n = 4 if lod else 8
        prof = [(8.5 * cos(pi * k / n), 8.5 * sin(pi * k / n) * 0.75) for k in range(n + 1)]
        b.loft([[(-22.9, y, zz) for y, zz in prof], [(22.9, y, zz) for y, zz in prof]], 'GlassSky', closed=False)
        b.add([(-22.9, y, zz) for y, zz in prof], [tuple(range(n, -1, -1))], 'White')
        b.add([(22.9, y, zz) for y, zz in prof], [tuple(range(n + 1))], 'White')
    # plant on the roofs
    rng = random.Random(4)
    spots = [P(-130, 60), P(-118, 50), P(-104, 62), P(-96, 48), P(30, 50), P(60, 95), P(20, 100), P(-40, -70), P(-10, -72), P(20, -66),
             P(110, -40), P(150, -60), P(120, -70), P(170, -75), P(-60, 55), P(70, 20)]
    for i, (x, y) in enumerate(spots if not lod else spots[::3]):
        if point_in_poly(x, y, FP):
            w, d, h = rng.uniform(2.5, 6), rng.uniform(2, 4), rng.uniform(1.2, 2.6)
            b.cbox(x, y, z, w, d, h, 'Grey')


def entrance(b, lod=False, c=None):
    """West entrance: stair, glazed bow front, fan canopy on white ribs, lens-shaped white blade (blank)."""
    W = 22.0
    # stair and landing
    # as many 15 cm risers as it takes to reach the ground in front (the forecourt lies 2.5 m below the floor): every
    # step is a block down into the ground, so nothing hangs in the air at the foot
    q = b.M @ Vector((0.0, -11.0 - 0.36 * 14, 0.0))
    n = max(12, int((ZF - terrain(q.x, q.y)) / 0.15) + 2)
    for k in range(n):
        b.box(-17.5, -11.0 - 0.36 * (n - k), BASE, 17.5, -3.0 if k == n - 1 else -11.0 - 0.36 * (n - k - 1), ZF - 0.15 * (n - 1 - k), 'Granite', bottom=False)
    b.box(-19.5, -11.0 - 0.36 * n - 0.3, BASE, -17.5, -3.0, ZF + 0.9, 'Beige', bottom=False)
    b.box(17.5, -11.0 - 0.36 * n - 0.3, BASE, 19.5, -3.0, ZF + 0.9, 'Beige', bottom=False)
    b.box(-W, -3.0, BASE, W, 1.5, ZF, 'Granite', bottom=False)
    if c is not None:
        c.stack.append(b.M.copy())
        for k in range(n):
            c.box(-17.5, -11.0 - 0.36 * (n - k), BASE, 17.5, -3.0, ZF - 0.15 * (n - 1 - k), None, bottom=False)
        c.box(-W, -3.0, BASE, W, 1.5, ZF, None, bottom=False)
        c.stack.pop()
    # bowed curtain wall with mullions and doors
    R = 70.0
    nb = 6 if lod else 14
    pts = [(R * sin(radians(-18 + 36 * k / nb)), -(R * cos(radians(-18 + 36 * k / nb)) - R * cos(radians(18))) - 2.6) for k in range(nb + 1)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        b.add([(xa, ya, ZF), (xb, yb, ZF), (xb, yb, ZF + 12.0), (xa, ya, ZF + 12.0)], [(0, 1, 2, 3)], 'GlassBlue')
        if not lod:
            b.box(xa - 0.06, ya - 0.1, ZF, xa + 0.06, ya, ZF + 12.0, 'White', bottom=False)
            for zz in (3.6, 7.4):
                b.bar((xa, ya - 0.06, ZF + zz), (xb, yb - 0.06, ZF + zz), 0.12, 'White', d=0.08)
    b.add([(x, y, ZF + 12.0) for x, y in pts] + [(pts[-1][0], 1.5, ZF + 12.0), (pts[0][0], 1.5, ZF + 12.0)], [tuple(range(nb + 3))], 'White')
    # fan canopy: glass plane rising outwards on radial white ribs
    zc = ZF + 7.2
    tips = [(26.0 * sin(radians(-40 + 80 * k / 6)), -3.2 - 11.0 * cos(radians(-40 + 80 * k / 6)) * 1.0) for k in range(7)]
    roots = [(14.0 * sin(radians(-40 + 80 * k / 6)), -3.0) for k in range(7)]
    for k in range(6):
        q = [(roots[k][0], roots[k][1], zc), (tips[k][0], tips[k][1], zc + 2.6), (tips[k + 1][0], tips[k + 1][1], zc + 2.6), (roots[k + 1][0], roots[k + 1][1], zc)]
        b.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], 'GlassSky')
    for k in range(7):
        b.bar((roots[k][0], roots[k][1], zc + 0.1), (tips[k][0], tips[k][1], zc + 2.75), 0.28, 'White', d=0.4)
        if not lod and 0 < k < 6:
            b.cyl(tips[k][0] * 0.82, tips[k][1] * 0.82 - 0.4, ZF, 0.16, 8.6, 'White', seg=6, caps=False)
    # the white lens blade over the front (carries no lettering)
    nb2 = 6 if lod else 16
    for k in range(nb2):
        u0, u1 = -1 + 2 * k / nb2, -1 + 2 * (k + 1) / nb2

        def pt(u, top):
            x = 23.5 * u
            y = -4.2 - 3.4 * (1 - u * u)
            lift = 2.2 * u * u
            thick = 0.35 + 2.4 * (1 - u * u)
            return (x, y, ZF + 13.2 + lift + (thick if top else 0.0))
        b.add([pt(u0, 0), pt(u1, 0), pt(u1, 1), pt(u0, 1)], [(0, 1, 2, 3)], 'White', smooth=True)
        b.add([(pt(u0, 1)[0], pt(u0, 1)[1], pt(u0, 1)[2]), (pt(u1, 1)[0], pt(u1, 1)[1], pt(u1, 1)[2]), (pt(u1, 1)[0], 1.0, pt(u1, 1)[2]),
               (pt(u0, 1)[0], 1.0, pt(u0, 1)[2])], [(0, 1, 2, 3)], 'White')
        b.add([(pt(u0, 0)[0], pt(u0, 0)[1], pt(u0, 0)[2]), (pt(u0, 0)[0], 1.0, pt(u0, 0)[2]), (pt(u1, 0)[0], 1.0, pt(u1, 0)[2]),
               (pt(u1, 0)[0], pt(u1, 0)[1], pt(u1, 0)[2])], [(0, 1, 2, 3)], 'White', tint=0.85)


def ferris_wheel(b, z0, lod=False, R=17.5):
    """Wheel in the local XZ plane, axle along Y; A-frame legs, truss rim, spokes, gondolas."""
    hub = R + 4.5
    seg = 12 if lod else 28
    for sy in (-1.3, 1.3):
        for sx in (-1, 1):
            b.bar((sx * 9.0, sy * 3.2, z0 - 1.0), (0, sy, z0 + hub), 0.7 if not lod else 0.9, 'White' if sx < 0 else 'Red')
        rim = [(R * cos(2 * pi * k / seg), sy, z0 + hub + R * sin(2 * pi * k / seg)) for k in range(seg + 1)]
        b.tube(rim, 0.14, 'White', seg=4, caps=False)
        if not lod:
            rim2 = [((R - 1.6) * cos(2 * pi * k / seg), sy, z0 + hub + (R - 1.6) * sin(2 * pi * k / seg)) for k in range(seg + 1)]
            b.tube(rim2, 0.1, 'White', seg=4, caps=False)
        for k in range(seg):
            if lod and k % 2:
                continue
            a = 2 * pi * k / seg
            b.bar((0.6 * cos(a), sy * 0.5, z0 + hub + 0.6 * sin(a)), (R * cos(a), sy, z0 + hub + R * sin(a)), 0.09, 'White')
    b.tube([(0, -2.0, z0 + hub), (0, 2.0, z0 + hub)], 0.7, 'Red', seg=8)
    b.box(-11.0, -5.0, z0 - 1.5, 11.0, 5.0, z0 + 0.6, 'Grey', bottom=False)
    for k in range(seg):
        a = 2 * pi * (k + 0.5) / seg
        gx, gz = R * cos(a), z0 + hub + R * sin(a)
        if lod:
            b.box(gx - 0.8, -0.8, gz - 2.2, gx + 0.8, 0.8, gz - 0.6, 'Gondola')
            continue
        b.bar((gx, -1.3, gz), (gx, 1.3, gz), 0.08, 'White')
        b.box(gx - 0.8, -0.85, gz - 2.3, gx + 0.8, 0.85, gz - 0.7, 'Gondola')
        b.box(gx - 0.82, -0.87, gz - 1.6, gx + 0.82, 0.87, gz - 0.95, 'GlassSky')
        b.box(gx - 0.9, -0.95, gz - 0.7, gx + 0.9, 0.95, gz - 0.55, 'Red' if k % 2 else 'Gold')


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    wheel_at = P(190, -35)
    flags = [P(-146, -40), P(-143, -46), P(-140, -52)]
    for lod in (False, True):
        b = B(seed=3)
        ring = walls(b, lod)
        roof_features(b, lod)
        with b.at(T(ENT[0], ENT[1], 0), RZ(ENT_ROT)):
            entrance(b, lod, None if lod else c)
        wz = terrain(*wheel_at)
        with b.at(T(wheel_at[0], wheel_at[1], 0), RZ(-16.0)):
            ferris_wheel(b, wz, lod)
        # flag plaza: three poles with the Kurdistan flag, and the blank sign pylon on the verge
        for i, (fx, fy) in enumerate(flags):
            with b.at(T(fx, fy, 0), RZ(200)):
                kurdistan_flag(b, terrain(fx, fy), pole_h=14.0, fw=3.6, fh=2.4, lod=lod, base=1.5)
        px_, py_ = PYLON
        pz = terrain(px_, py_)
        b.cbox(px_, py_, pz - 1.5, 3.2, 2.2, 21.5, 'White', grid=None if lod else (None, 3.0))
        b.cbox(px_, py_, pz + 15.8, 3.5, 2.5, 3.2, 'Grey')
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=10, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    c.prism(ccw(FP), BASE, ZR + 0.9, None)
    wz = terrain(*wheel_at)
    with c.at(T(wheel_at[0], wheel_at[1], 0), RZ(-16.0)):
        c.box(-11.0, -5.0, wz - 1.5, 11.0, 5.0, wz + 0.6, None, bottom=False)
    px_, py_ = PYLON
    c.cbox(px_, py_, terrain(px_, py_) - 1.5, 3.2, 2.2, 21.5, None)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/family_mall.json (world x 3354.55, z -2246.09), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Generic mall: no brand lettering (blade, pylon and drum are blank). Neutral in-game name needed.',
                       'Ferris wheel of the amusement park stands at Blender (165.8, -26.8), outside the mall footprint (Family Fun site): '
                       'check what baked buildings/props it lands on.',
                       'Revision 2: flags moved to the forecourt at Blender (-170.2, -31.8) (-167.2, -37.8) (-164.2, -43.8); sign pylon moved '
                       'off the trunk road.',
                       'Revision 3 (orthophoto check): nine leaf skylights of 35 x 5 m in two level rows (the tenth did not exist); green '
                       'dome an oval 30.5 x 22 m at (-34.8, 45.0); pyramid and barrel-vault skylights turned 5 and 4 deg; sign pylon at '
                       'Blender (-170.0, 5.0), clear of the real footbridge; the entrance stair runs down to the forecourt ground.',
                       'The west entrance stair is real (floor 1.8 m above the west ground) and covers the baked footway at Blender '
                       'x -158..-147, y -55..-24: set clearCrowd on the entrance area.'], revision=2)
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
