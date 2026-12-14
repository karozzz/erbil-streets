"""Gulan Park (Gulan Mall with the two crescent towers), Gulan Street, Erbil — built in live Blender from
refs/gulan-park (24 photos + aerials).

Absolute world heights (groundY 0) in the group frame of sites/gulan_park.json. A 335 m long stone mall podium
along Gulan Street with a round ribbed-dome rotunda at its north-east end, and two identical crescent towers
(quarter rings, 13 m thick, ~95 m) standing back to back on its south edge: convex sides fully glazed with a white
band per floor, concave sides with white spandrel bands, a dark core with a green glass lift strip, white lattice
end piers and a dark green crown ring; a six-storey dark glass annex in each concave court; a fan of glass over the
mall between the towers. The ground falls 4 m along the block: the roof line is level, every wall runs down to the
ground and shopfronts sit on the ground at each bay.
Local frame: +X along Gulan Street towards the north-east (bearing 56 deg), +Y towards the street.
No lettering: sign bands and billboards are left out.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'gulan_park'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/gulan_park.json'))
_TR = SITE['terrain']
ROT = 34.0
_CA, _SA = cos(radians(ROT)), sin(radians(ROT))
BASE = _TR['inside']['min'] - 1.5
ZR = _TR['inside']['max'] + 21.0          # podium roof: 21 m above the highest ground under the block
FL, NFL = 3.7, 18
ZT = ZR + FL * NFL                        # tower roof
MIRROR_X = 22.25                          # the west tower is the east tower mirrored about this line
CE, RIN, ROUT, A0, A1 = (95.5, -38.5), 48.0, 61.0, 89.0, 184.0
MALL = [(-167.4, 49.0), (-153.7, -55.6), (-73.4, -51.6), (-78.9, 7.7), (-49.3, 1.7), (-22.3, -49.4), (62.7, -55.5),
        (59.6, -26.1), (79.3, -1.8), (118.7, 5.4), (124.5, -13.9), (122.7, -29.0), (140.1, -31.2), (142.9, -11.5),
        (147.9, 39.0), (107.2, 46.2), (25.6, 53.6), (-0.5, 55.0), (-99.6, 55.5), (-109.7, 47.5), (-162.1, 48.9)]
ROTUNDA = (151.5, 14.0, 17.7)       # its roof drum is 35.5 m across on the orthophoto (it was 32)
PAV = (101.5, 23.9, 9.0)            # sheet XY + radius of the round domed pavilion east of the retail block (OSM way 1150493557)
PAV_ON = False                      # the game bakes a service-road loop (r 6.5 m) right where it stands: built only once that loop is gone
ANNEX = [(82.1, -41.3), (99.8, -20.9), (71.2, 3.9), (53.5, -16.5)]

PAL = {
    'StoneM': dict(colour='#93816c', jitter=0.06, noise=0.05, detail='stone'),
    'StoneMD': dict(colour='#7d6e5e', jitter=0.04),
    'White': dict(colour='#e6e4da', jitter=0.02),
    'Lattice': dict(colour='#d3d3c8', jitter=0.02),
    'LatticeGap': dict(colour='#8f978c', jitter=0.04),
    'GlassConvex': dict(colour='#5d757c', jitter=0.08),
    'GlassRib': dict(colour='#3b434e', jitter=0.05),
    'GlassGreen': dict(colour='#3f6b55', jitter=0.05),
    'GlassCrown': dict(colour='#425749', jitter=0.04),
    'GlassShop': dict(colour='#2c373d'),
    'GlassAtrium': dict(colour='#a9c3c6', jitter=0.05),
    'Copper': dict(colour='#8a5a3c', rough=0.5),
    'Roof': dict(colour='#d3cdb3', jitter=0.03, noise=0.04),
    'Garden': dict(colour='#6b7d50', jitter=0.06),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.05),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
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


def LB(x, y):
    return (round(x * _CA - y * _SA, 1), round(x * _SA + y * _CA, 1))


def zg(x, y):
    return terrain(x * _CA - y * _SA, x * _SA + y * _CA)


def arc(a, r):
    return (CE[0] + r * cos(radians(a)), CE[1] + r * sin(radians(a)))


def strip(b, pa, pb, zs, mats, lod=False):
    """Vertical strip between two plan points, normal to the right of a -> b. mats(i) gives the material of the
    i-th level; in the LOD one quad per material run."""
    (xa, ya), (xb, yb) = pa, pb
    runs = []
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        m = mats(i)
        if lod and runs and runs[-1][2] == m:
            runs[-1][1] = zb
        else:
            runs.append([za, zb, m])
    for za, zb, m in runs:
        b.add([(xa, ya, za), (xb, yb, za), (xb, yb, zb), (xa, ya, zb)], [(0, 1, 2, 3)], m)


def floors(band):
    """Levels from the ground to the tower roof: per floor a white band of height `band`, then glass.
    Even intervals are white, odd ones glass."""
    zs = [BASE]
    z = ZR - FL * 7
    while z < ZT - 0.01:
        zs += [z + band, z + FL]
        z += FL
    return zs


def crescent(b, c, lod=False):
    """East tower (the west one is its mirror image)."""
    zs = floors(0.9)
    zs_x, zs_c = floors(0.5), floors(1.9)           # convex: thin bands; concave: band and ribbon of equal height
    band = lambda glass: (lambda i: 'White' if i % 2 == 0 else glass)
    step = 9.5 if lod else 4.75
    n = round((A1 - A0) / step)
    angs = [A0 + (A1 - A0) * k / n for k in range(n + 1)]
    # convex side: glass with a white band per floor, white piers at both ends rising a floor higher
    for a, a2 in zip(angs, angs[1:]):
        pier = a < A0 + 2.0 or a2 > A1 - 2.0
        strip(b, arc(a, ROUT), arc(a2, ROUT), zs_x, (lambda i: 'White') if pier else band('GlassConvex'), lod)
    # concave side: edge strip, lattice pier, banded field, dark core with the lift strip, and the mirror of it
    segs = [(A0, A0 + 2.4, 'edge'), (A0 + 2.4, A0 + 10.75, 'lattice'), (A0 + 10.75, A0 + 40.35, 'bands'), (A0 + 40.35, A0 + 54.65, 'core'),
            (A0 + 54.65, A1 - 10.75, 'bands'), (A1 - 10.75, A1 - 2.4, 'lattice'), (A1 - 2.4, A1, 'edge')]
    for a0, a1, kind in segs:
        m = max(1, round((a1 - a0) / (9.9 if lod else 3.3)))
        for k in range(m):
            p0, p1 = arc(a0 + (a1 - a0) * (k + 1) / m, RIN), arc(a0 + (a1 - a0) * k / m, RIN)
            if kind == 'edge':
                strip(b, p0, p1, zs, lambda i: 'GlassGreen', lod)
            elif kind == 'bands':
                strip(b, p0, p1, zs_c, band('GlassRib'), lod)
            elif kind == 'core':
                q0, q1 = arc(a0 + (a1 - a0) * (k + 1) / m, RIN + 1.2), arc(a0 + (a1 - a0) * k / m, RIN + 1.2)
                strip(b, q0, q1, zs, lambda i, k=k, m=m: 'GlassGreen' if m > 2 and k == m // 2 else 'GlassRib', lod)
            else:
                if lod:
                    strip(b, p0, p1, [BASE, ZT], lambda i: 'Lattice', lod)
                else:
                    # white lattice screen: a diamond chequer of solid and open cells
                    cells = 2
                    zz = [BASE] + [ZR - FL * 7 + 1.2 * j for j in range(int((ZT - ZR + FL * 7) / 1.2) + 1)]
                    for j in range(cells):
                        r0 = (p0[0] + (p1[0] - p0[0]) * j / cells, p0[1] + (p1[1] - p0[1]) * j / cells)
                        r1 = (p0[0] + (p1[0] - p0[0]) * (j + 1) / cells, p0[1] + (p1[1] - p0[1]) * (j + 1) / cells)
                        strip(b, r0, r1, zz, lambda i, j=j, k=k: 'Lattice' if (i + j + k) % 2 == 0 or i == 0 else 'LatticeGap')
    for s, a in ((-1, A0 + 40.35), (1, A0 + 54.65)):
        pa, pb = arc(a, RIN), arc(a, RIN + 1.2)
        v = [(pa[0], pa[1], BASE), (pb[0], pb[1], BASE), (pb[0], pb[1], ZT), (pa[0], pa[1], ZT)]
        b.add(v if s < 0 else v[::-1], [(0, 1, 2, 3)], 'White')
    # ends: white stone with a green glass strip
    for a, flip in ((A0, False), (A1, True)):
        rs = [RIN, RIN + 4.5, RIN + 8.5, ROUT]
        for k, (r0, r1) in enumerate(zip(rs, rs[1:])):
            pa, pb = (arc(a, r1), arc(a, r0)) if flip else (arc(a, r0), arc(a, r1))
            strip(b, pa, pb, zs if k == 1 else [BASE, ZT], (lambda i: 'GlassGreen' if i % 2 == 1 else 'White') if k == 1 else (lambda i: 'White'), lod)
    # crown: white parapet all round, dark green glass ring on the concave side, roof garden and plant
    outer = [arc(a, ROUT) for a in angs]
    inner = [arc(a, RIN) for a in angs]
    ring = outer + inner[::-1]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        b.add([(p[0], p[1], ZT), (q[0], q[1], ZT), (q[0], q[1], ZT + 2.4), (p[0], p[1], ZT + 2.4)], [(0, 1, 2, 3)], 'White')
    b.cap(ring, ZT + 0.2, 'Roof')
    mid = [arc(a, RIN + 3.0) for a in angs[1:-1]]
    b.cap([arc(a, RIN + 0.4) for a in angs[1:-1]] + mid[::-1], ZT + 0.25, 'Garden')
    ca = [A0 + 10.75 + (A1 - A0 - 21.5) * k / (4 if lod else 12) for k in range((4 if lod else 12) + 1)]
    for a, a2 in zip(ca, ca[1:]):
        p0, p1 = arc(a2, RIN - 0.9), arc(a, RIN - 0.9)
        strip(b, p0, p1, [ZT - 9.0, ZT - 8.0, ZT - 1.4, ZT - 0.2], lambda i: 'GlassCrown' if i == 1 else 'White', False)
        q0, q1 = arc(a2, RIN), arc(a, RIN)
        b.add([(p0[0], p0[1], ZT - 0.2), (p1[0], p1[1], ZT - 0.2), (q1[0], q1[1], ZT - 0.2), (q0[0], q0[1], ZT - 0.2)], [(0, 1, 2, 3)], 'White')
        b.add([(p1[0], p1[1], ZT - 9.0), (p0[0], p0[1], ZT - 9.0), (q0[0], q0[1], ZT - 9.0), (q1[0], q1[1], ZT - 9.0)], [(0, 1, 2, 3)], 'White')
    if not lod:
        x, y = arc((A0 + A1) / 2, (RIN + ROUT) / 2 + 1.0)
        with b.at(T(x, y, 0), RZ((A0 + A1) / 2 + 90)):
            b.cbox(0, 0, ZT + 0.2, 16.0, 6.0, 3.6, 'White')
            b.cbox(-14.0, 0, ZT + 0.2, 6.0, 4.5, 2.2, 'Grey')
            b.cbox(13.0, 0, ZT + 0.2, 5.0, 4.5, 2.4, 'Grey')
    # six-storey dark glass annex in the concave court
    az = [BASE] + [ZR - FL * 6 + FL * k + d for k in range(6) for d in (0.0, 0.8)] + [ZR - 0.4]
    for p, q in zip(ANNEX, ANNEX[1:] + ANNEX[:1]):
        L = hypot(q[0] - p[0], q[1] - p[1])
        m = 1 if lod else max(1, round(L / 4.5))
        for k in range(m):
            p0 = (p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m)
            p1 = (p[0] + (q[0] - p[0]) * (k + 1) / m, p[1] + (q[1] - p[1]) * (k + 1) / m)
            strip(b, p0, p1, az, lambda i: 'GlassShop' if i == 0 else ('StoneMD' if i % 2 == 1 else 'GlassRib'), lod)
    b.cap(ANNEX, ZR - 0.4, 'Roof')
    if not lod:
        ax, ay = sum(p[0] for p in ANNEX) / 4, sum(p[1] for p in ANNEX) / 4
        with b.at(T(ax, ay, 0), RZ(49.0)):
            b.cbox(0, 0, ZR - 0.4, 22.0, 12.0, 1.6, 'Grey')
    if c is not None:
        c.prism(ring, BASE, ZT + 2.4, None)
        c.prism(ANNEX, BASE, ZR - 0.4, None)


def mall(b, c, lod=False):
    """Podium along the street: stone walls on the OSM outline, glazed shopfronts on the ground at every bay."""
    g = None if lod else (6.0, 3.0)
    n = len(MALL)
    for i in range(n):
        (xa, ya), (xb, yb) = MALL[i], MALL[(i + 1) % n]
        if i == 13:
            continue                                   # the rotunda closes this side
        L = hypot(xb - xa, yb - ya)
        with b.at(T(xa, ya, 0), RZ(degrees(atan2(yb - ya, xb - xa)))):
            b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZR + 1.0 - BASE), 'StoneM', g)
            b.rect((L, 0.5, ZR), (-L, 0, 0), (0, 0, 1.0), 'StoneM', None, 0.85)
            b.rect((0, 0, ZR + 1.0), (L, 0, 0), (0, 0.5, 0), 'StoneMD')
            if L < 14:
                continue
            nb = max(1, round(L / 9.0))
            for k in range(nb):
                xm = L * (k + 0.5) / nb
                wx = xa + (xb - xa) * xm / L
                wy = ya + (yb - ya) * xm / L
                z0 = zg(wx, wy) + 0.05
                b.fill(rect_poly(xm, z0, L / nb - 2.4, 4.6), -0.04, 'GlassShop')
                if not lod:
                    b.box(xm - L / nb / 2 + 0.9, -0.5, z0 + 4.6, xm + L / nb / 2 - 0.9, 0.0, z0 + 5.1, 'StoneMD')
                    b.fill(rect_poly(xm, z0 + 9.0, L / nb - 4.0, 2.4), -0.04, 'GlassShop')
    b.cap(MALL, ZR, 'Roof')
    if c is not None:
        c.prism(MALL, BASE, ZR + 1.0, None)
    # copper canopy over the main street entrance between the towers, plant on the south-west roof
    zc = zg(MIRROR_X, 55.0) + 6.5
    b.box(MIRROR_X - 13.0, 54.6, zc, MIRROR_X + 13.0, 59.5, zc + 0.9, 'Copper')
    if not lod:
        for k in range(18):
            x = -160.0 + (k % 6) * 13.0 + 3.0 * (k // 6)
            y = -38.0 + 26.0 * (k // 6)
            b.cbox(x, y, ZR, 7.0, 4.0, 2.2, 'Grey')
    # rotunda: glass and stone drum under a shallow ribbed dome
    rx, ry, rr = ROTUNDA
    seg = 12 if lod else 28
    zr0 = zg(rx, ry) + 0.05
    with b.at(T(rx, ry, 0)):
        for za, zb_, m in ((BASE, zr0 + 0.6, 'StoneM'), (zr0 + 0.6, zr0 + 6.5, 'GlassShop'), (zr0 + 6.5, zr0 + 9.0, 'StoneM'),
                           (zr0 + 9.0, ZR - 3.0, 'GlassConvex'), (ZR - 3.0, ZR + 1.0, 'StoneM')):
            b.cyl(0, 0, za, rr, zb_ - za, m, seg=seg, caps=False, smooth=False)
        with b.at(T(0, 0, ZR + 1.0)):
            b.lathe([(rr + 0.4, 0.0), (rr + 0.4, 0.4), (rr * 0.9, 1.4), (rr * 0.6, 3.0), (rr * 0.25, 3.9), (0.0, 4.2)], seg, 'White', smooth=False)
            if not lod:
                for k in range(14):
                    a = 2 * pi * k / 14
                    b.tube([(r * cos(a), r * sin(a), z + 0.06) for r, z in ((rr * 0.9, 1.4), (rr * 0.6, 3.0), (rr * 0.25, 3.9), (0.0, 4.2))],
                           0.12, 'Grey', seg=4, caps=False)
    if c is not None:
        c.cyl(rx, ry, BASE, rr, ZR + 1.0 - BASE, None, seg=10)
    # fan of glass over the mall between the convex backs of the towers
    apex = (MIRROR_X, -24.0, ZR + 11.0)
    rim = [(MIRROR_X + 34.0 * sin(radians(t)), -24.0 + 62.0 * cos(radians(t)) * (1.0 if abs(t) < 1 else 1.0), ZR + 1.2) for t in (-42, -28, -14, 0, 14, 28, 42)]
    for p, q in zip(rim, rim[1:]):
        b.add([apex, q, p], [(0, 1, 2)], 'GlassAtrium')
        if not lod:
            b.bar(apex, p, 0.25, 'White')
    if not lod:
        b.bar(apex, rim[-1], 0.25, 'White')


def pavilion(b, c, lod=False):
    """Round pavilion under a shallow grey dome in the east court, in sheet coordinates. The baked service road loops
    round it, so the drum keeps inside that loop's kerb."""
    x, y, r = PAV
    for pts, d in eplan.site_obstacles(SITE, walks=False):
        for a, e in zip(pts, pts[1:]):
            dx, dy = e[0] - a[0], e[1] - a[1]
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            r = min(r, hypot(x - a[0] - t * dx, y - a[1] - t * dy) - d - 0.3)
    r = max(r, 4.0)
    zs = [terrain(x + r * cos(a), y + r * sin(a)) for a in (0.0, 1.57, 3.14, 4.71)]
    z0, zb = max(zs) + 0.05, min(zs) - 1.0
    seg = 10 if lod else 24
    with b.at(T(x, y, 0)):
        for za, zt, m in ((zb, z0 + 0.5, 'StoneM'), (z0 + 0.5, z0 + 4.2, 'GlassShop'), (z0 + 4.2, z0 + 6.2, 'StoneM')):
            b.cyl(0, 0, za, r, zt - za, m, seg=seg, caps=False, smooth=False)
        with b.at(T(0, 0, z0 + 6.2)):
            b.lathe([(r + 0.35, 0.0), (r + 0.35, 0.3), (r * 0.9, 1.0), (r * 0.6, 2.1), (r * 0.25, 2.7), (0.0, 2.9)], seg, 'Grey', smooth=False)
    if c is not None:
        c.cyl(x, y, zb, r, z0 + 6.2 - zb, None, seg=10)
    return round(r, 2)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=21)
        pav_r = pavilion(b, None if lod else c, lod) if PAV_ON else 0.0
        with b.at(RZ(ROT)):
            if lod:
                mall(b, None, True)
                crescent(b, None, True)
                with b.at(T(2 * MIRROR_X, 0, 0), S(-1, 1, 1)):
                    crescent(b, None, True)
            else:
                with c.at(RZ(ROT)):
                    mall(b, c, False)
                    crescent(b, c, False)
                    with b.at(T(2 * MIRROR_X, 0, 0), S(-1, 1, 1)):
                        with c.at(T(2 * MIRROR_X, 0, 0), S(-1, 1, 1)):
                            crescent(b, c, False)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=8.0, rays=10, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    annex_w = [(2 * MIRROR_X - x, y) for x, y in ANNEX]
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of the group sheet sites/gulan_park.json (world x -1491.02, z -2488.3), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['rev 2: the rotunda is 35.4 m across (was 32). OPEN: a real round domed pavilion, 18 m across, stands at sheet XY '
                       '(101.5, 23.9) (OSM way 1150493557; the game shows a 227 m2 generic round building there). It is NOT in the model '
                       'yet, because the bake has a service-road loop of 6.5 m radius through its footprint: if that loop can be taken '
                       'out of the bake, set PAV_ON = True in the builder and hide the baked round building (pavilion radius then %.1f m).' % (pav_r or 9.0),
                       'Mall + two towers in one model: no lettering (sign bands, billboards and the tower logos are left out). Neutral in-game name needed.',
                       'Hide the baked mall (26414 m2), both tower roofs (1201 / 1194 m2) and the 1052 m2 retail block; clear the roof tanks.',
                       'The ground falls 4.3 m along the block: the roof line is level at %.1f (21 m above the highest ground), every wall runs '
                       'down to %.1f and each shopfront sits on the ground of its own bay, so nothing is buried and nothing floats.' % (ZR, BASE),
                       'A west annex (mirror of the baked retail block) stands in the west tower court, Blender corners %s: check the baked '
                       'service roads of the round forecourt there (they end about 8 m west of it).' % ([LB(x, y) for x, y in annex_w],),
                       'Baked service roads run along the north face (0-0.2 m gap) and through the east court; the copper canopy over the '
                       'street entrance (Blender %s) hangs 6.5 m above that road.' % (LB(MIRROR_X, 57.0),)])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
