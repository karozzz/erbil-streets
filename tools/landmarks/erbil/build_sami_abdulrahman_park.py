"""Sami Abdulrahman Park, Erbil — the built features of the park, in live Blender from refs/sami-abdulrahman-park
(26 photos + aerials).

Absolute world heights (groundY 0) in the frame of sites/sami_abdulrahman_park.json (Blender XY = site frame).
The park itself stays baked ground and trees; this model adds what stands in it:
  * the two lakes on their OSM outlines: level water inside a stone kerb with the blue promenade railing, the ring
    fountain with its tall jet, a pedalo dock with swan boats, a boat dock;
  * the round white "celebrations" stage on the north shore;
  * the 1 February 2004 memorial: white platform, open black-granite book in a steel frame, sloped plaque with the
    golden 21-ray sun, low curved wall, and the two rough "Freedom is not free" stones (all without lettering);
  * the east gate: two round fountain basins on the island, the row of cypresses, the semicircular colonnade
    (plain entablature) and the sundial plaza.
The ground under the lakes falls 1.3 m: each lake's water lies just above the highest ground on its outline and the
kerb wall runs down to the ground all round. A memorial: treat like a shrine (no weapons).
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'sami_abdulrahman_park'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/sami_abdulrahman_park.json'))
REF = json.load(open(ROOT + '/refs/sami-abdulrahman-park/footprint.json'))
_TR = SITE['terrain']
_F = SITE['frame']
LAT0, LON0 = 36.1898, 44.009

PAL = dict({
    'Water': dict(colour='#2f7f78', rough=0.08),
    'Kerb': dict(colour='#c9c2b4', jitter=0.03, noise=0.03),
    'Rail': dict(colour='#3ba9c9', rough=0.45),
    'Jet': dict(colour='#eef7fa', rough=0.3, emit=0.4),
    'White': dict(colour='#e6e1d6', jitter=0.02),
    'Paving': dict(colour='#c8c4bb', jitter=0.03, noise=0.03),
    'PavingDark': dict(colour='#9d998f', jitter=0.03),
    'Granite': dict(colour='#0f0f0f', rough=0.25),
    'Steel': dict(colour='#a8a8a4', rough=0.35),
    'Gold': dict(colour='#c9a54a', rough=0.4, emit=0.25),
    'Rough': dict(colour='#d8cbb0', jitter=0.06, noise=0.08, detail='stone'),
    'Beige': dict(colour='#d9cdb4', jitter=0.03),
    'Cypress': dict(colour='#2f5a34', jitter=0.12, rough=0.9),
    'Swan': dict(colour='#f2f2ee', rough=0.5),
    'SwanBeak': dict(colour='#e08a2c'),
    'Wood': dict(colour='#8a6a45', rough=0.7),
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


def LL(lat, lon):
    x = (lon - LON0) * cos(radians(LAT0)) * 6378137 * pi / 180
    z = -(lat - LAT0) * 6378137 * pi / 180
    return (x - _F['cx'], _F['cz'] - z)


def ring_of(osm):
    f = next(f for f in REF['features'] if f.get('osm') == osm)
    pts = [LL(p[0], p[1]) for p in (f.get('ring_latlon') or f.get('ring'))]
    if hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.01:
        pts = pts[:-1]
    return ccw(pts)


def resample(pts, step):
    out = []
    n = len(pts)
    for i in range(n):
        a, c = pts[i], pts[(i + 1) % n]
        L = hypot(c[0] - a[0], c[1] - a[1])
        k = max(1, round(L / step))
        out += [(a[0] + (c[0] - a[0]) * j / k, a[1] + (c[1] - a[1]) * j / k) for j in range(k)]
    return out


_OBS = eplan.site_obstacles(SITE)
FOUNTAIN = (447.0, 355.0)                         # the jet ring in lake 2: orthophoto position moved into the game's frame (the photo sits 3 m west)


def lake(b, c, osm, inset, lod=False):
    """Level water inside a stone kerb with the blue railing on it. The OSM outline is the outer edge of the paved
    promenade, so the water starts `inset` metres inside it (measured on the orthophoto), and keeps 1 m off every
    baked road and path that passes it."""
    raw = resample(ring_of(osm), 6.0)
    ring = eplan.inset_ring(raw, inset)

    def deep(q):
        return point_in_poly(q[0], q[1], ring) and min(_dseg(q, a_, c_) for a_, c_ in zip(ring, ring[1:] + ring[:1])) > 4.0
    passing = [o for o in _OBS if not any(deep(q) for q in o[0])]
    ring = eplan.push_clear(ring, passing, (sum(q[0] for q in ring) / len(ring), sum(q[1] for q in ring) / len(ring)), extra=1.0)
    zw = max(terrain(*p) for p in ring) + 0.15
    out = offset_closed(ring, 0.9)
    b.cap(ring, zw, 'Water')
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        (xa, ya), (xb, yb), (oa, ob) = ring[i], ring[j], (out[i], out[j])
        zg = min(terrain(*oa), terrain(*ob)) - 0.6
        b.add([(xa, ya, zw + 0.45), (xb, yb, zw + 0.45), (ob[0], ob[1], zw + 0.45), (oa[0], oa[1], zw + 0.45)], [(3, 2, 1, 0)], 'Kerb')
        b.add([(oa[0], oa[1], zg), (ob[0], ob[1], zg), (ob[0], ob[1], zw + 0.45), (oa[0], oa[1], zw + 0.45)], [(0, 1, 2, 3)], 'Kerb')
        b.add([(xb, yb, zw - 0.3), (xa, ya, zw - 0.3), (xa, ya, zw + 0.45), (xb, yb, zw + 0.45)], [(0, 1, 2, 3)], 'Kerb', tint=0.85)
        if c is not None:
            c.add([(oa[0], oa[1], zg), (ob[0], ob[1], zg), (ob[0], ob[1], zw + 0.45), (oa[0], oa[1], zw + 0.45)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        if not lod:
            ma = ((xa + oa[0]) / 2, (ya + oa[1]) / 2)
            mb = ((xb + ob[0]) / 2, (yb + ob[1]) / 2)
            b.cbox(ma[0], ma[1], zw + 0.45, 0.09, 0.09, 1.1, 'Rail')
            for h in (0.6, 1.08):
                b.bar((ma[0], ma[1], zw + 0.45 + h), (mb[0], mb[1], zw + 0.45 + h), 0.06, 'Rail')
    return zw, ring


def _dseg(q, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    t = max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
    return hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)


def swan(b, x, y, z, ang):
    """Swan pedalo."""
    with b.at(T(x, y, z), RZ(ang)):
        b.lathe([(0.0, -0.1), (0.9, 0.0), (1.05, 0.35), (0.8, 0.7), (0.0, 0.75)], 8, 'Swan')
        b.tube([(0.7, 0, 0.5), (1.1, 0, 1.0), (1.0, 0, 1.6), (1.25, 0, 1.75)], 0.13, 'Swan', seg=5)
        b.cbox(1.42, 0, 1.68, 0.3, 0.1, 0.1, 'SwanBeak')


def fountain(b, x, y, zw, lod=False):
    """Ring of jets with the tall central jet (lake 2)."""
    with b.at(T(x, y, zw)):
        b.cyl(0, 0, 0.0, 6.0, 0.25, 'Kerb', seg=10 if lod else 20, caps=True)
        b.lathe([(0.35, 0.25), (0.22, 12.0), (0.5, 24.0), (0.0, 30.0)], 6, 'Jet')
        if not lod:
            for k in range(12):
                a = 2 * pi * k / 12
                with b.at(T(5.1 * cos(a), 5.1 * sin(a), 0.25)):
                    b.lathe([(0.1, 0.0), (0.06, 3.2), (0.22, 4.6), (0.0, 5.2)], 5, 'Jet')


def stage(b, c, lod=False):
    """Round white stage on the north shore: three steps and a labyrinth of rings in the paving."""
    ring = ring_of('way/195248894')
    cx, cy = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
    R = 18.2
    z = max(terrain(cx + R * cos(a), cy + R * sin(a)) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)) + 0.1
    seg = 16 if lod else 40
    for k in range(3):
        b.cyl(cx, cy, z - 1.2, R - 0.45 * k, 1.2 + 0.16 * (k + 1), 'White', seg=seg, caps=False, smooth=False)
        b.add([(cx + (R - 0.45 * k) * cos(2 * pi * i / seg), cy + (R - 0.45 * k) * sin(2 * pi * i / seg), z + 0.16 * (k + 1)) for i in range(seg)],
              [tuple(range(seg))], 'White')
    zt = z + 0.48
    if not lod:
        for k, r in enumerate((14.5, 11.5, 8.5, 5.5, 2.5)):
            pts = [(cx + r * cos(2 * pi * i / seg), cy + r * sin(2 * pi * i / seg)) for i in range(seg)]
            inn = [(cx + (r - 0.9) * cos(2 * pi * i / seg), cy + (r - 0.9) * sin(2 * pi * i / seg)) for i in range(seg)]
            for i in range(seg):
                if (i + 3 * k) % 10 == 0:
                    continue                                    # gaps make the rings read as a labyrinth
                j = (i + 1) % seg
                b.add([(pts[i][0], pts[i][1], zt + 0.02), (pts[j][0], pts[j][1], zt + 0.02), (inn[j][0], inn[j][1], zt + 0.02), (inn[i][0], inn[i][1], zt + 0.02)],
                      [(3, 2, 1, 0)], 'PavingDark')
    if c is not None:
        c.cyl(cx, cy, z - 1.2, R, 1.68, None, seg=16)


def memorial(b, c, lod=False):
    """1 February 2004 memorial: platform, open book, sun plaque, curved wall and the two rough stones."""
    mx, my = 626.9, 242.5
    ang = 45.0                                            # the book faces north-east, towards the path
    z = max(terrain(mx + dx, my + dy) for dx in (-6, 0, 6) for dy in (-6, 0, 6)) + 0.05
    with b.at(T(mx, my, 0), RZ(ang - 90)):                # local +Y = towards the visitor
        b.box(-5.6, -2.9, z - 1.0, 5.6, 2.9, z + 0.45, 'White', bottom=False)
        b.box(-5.2, -2.5, z + 0.45, 5.2, 2.5, z + 0.9, 'White', bottom=False)
        zb = z + 0.9
        # the book: two granite pages in a shallow V inside a brushed-steel frame
        for s in (-1, 1):
            with b.at(T(0, -1.2, 0), RZ(s * 10.0)):
                x0, x1 = (0.05, 2.35) if s > 0 else (-2.35, -0.05)
                b.box(x0, -0.14, zb + 0.15, x1, 0.14, zb + 3.3, 'Granite')
                b.box(x0 - 0.02, -0.2, zb, x1 + 0.02, 0.2, zb + 0.15, 'Steel')
                b.box(x0 - 0.02, -0.2, zb + 3.3, x1 + 0.02, 0.2, zb + 3.42, 'Steel')
                xe = x1 if s > 0 else x0
                b.box(xe - 0.14, -0.2, zb, xe + 0.14, 0.2, zb + 3.42, 'Steel')
        b.box(-0.16, -1.42, zb, 0.16, -0.98, zb + 3.42, 'Steel')
        # sloped plaque with the golden sun: 21 rays
        b.add([(-1.75, 0.3, zb + 0.75), (1.75, 0.3, zb + 0.75), (1.75, 2.2, zb + 0.25), (-1.75, 2.2, zb + 0.25)], [(0, 1, 2, 3)], 'Granite')
        b.box(-1.75, 0.3, zb, 1.75, 2.2, zb + 0.25, 'Granite', bottom=False)
        b.add([(-1.75, 0.3, zb + 0.25), (1.75, 0.3, zb + 0.25), (1.75, 0.3, zb + 0.75), (-1.75, 0.3, zb + 0.75)], [(3, 2, 1, 0)], 'Granite')
        for sx in (-1.75, 1.75):
            v = [(sx, 0.3, zb + 0.25), (sx, 2.2, zb + 0.25), (sx, 0.3, zb + 0.75)]
            b.add(v if sx > 0 else v[::-1], [(0, 1, 2)], 'Granite')

        def on(u, v):
            t = (v - 0.3) / 1.9
            return (u, v, zb + 0.75 - 0.5 * t + 0.012)
        pts = []
        for k in range(42):
            a = 2 * pi * k / 42 + pi / 2
            r = 0.6 if k % 2 == 0 else 0.33
            pts.append(on(r * cos(a), 1.25 + r * sin(a)))
        cen = on(0.0, 1.25)
        for k in range(42):
            b.add([cen, pts[k], pts[(k + 1) % 42]], [(0, 1, 2)], 'Gold', jitter=False, gid=-1)
        # low curved wall behind the platform
        if not lod:
            for k in range(10):
                a0, a1 = radians(200 + 14 * k), radians(200 + 14 * (k + 1))
                p0, p1 = (9.0 * cos(a0), 2.0 + 9.0 * sin(a0)), (9.0 * cos(a1), 2.0 + 9.0 * sin(a1))
                with b.at(T(p0[0], p0[1], 0), RZ(degrees(atan2(p1[1] - p0[1], p1[0] - p0[0])))):
                    b.box(0, -0.2, z - 0.8, hypot(p1[0] - p0[0], p1[1] - p0[1]), 0.2, z + 0.6, 'White', bottom=False)
    if c is not None:
        with c.at(T(mx, my, 0), RZ(ang - 90)):
            c.box(-5.6, -2.9, z - 1.0, 5.6, 2.9, z + 0.9, None, bottom=False)
            c.box(-2.4, -1.5, z + 0.9, 2.4, -0.9, z + 4.3, None)
    # the two rough stones at the head of the path
    for k, (sx, sy, a) in enumerate(((689.0, 305.2, 30.0), (691.2, 307.6, 55.0))):
        zs = terrain(sx, sy)
        with b.at(T(sx, sy, 0), RZ(a)):
            b.add([(-0.55, -0.16, zs - 0.3), (0.5, -0.18, zs - 0.3), (0.56, 0.15, zs - 0.3), (-0.5, 0.17, zs - 0.3),
                   (-0.48, -0.13, zs + 1.55), (0.42, -0.15, zs + 1.75), (0.45, 0.12, zs + 1.7), (-0.44, 0.14, zs + 1.5)],
                  [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], 'Rough')
        if c is not None:
            c.cbox(sx, sy, zs - 0.3, 1.1, 0.5, 2.0, None)


def east_gate(b, c, lod=False):
    """Gate island: two round fountain basins, the cypress row between them, the colonnade and the sundial plaza."""
    W, E = (841.6, 352.8), (900.0, 366.1)
    ax = degrees(atan2(E[1] - W[1], E[0] - W[0]))
    seg = 10 if lod else 24
    for k, (x, y) in enumerate((W, E)):
        z = max(terrain(x + 5.4 * cos(a), y + 5.4 * sin(a)) for a in (0, 1.57, 3.14, 4.71)) + 0.05
        b.cyl(x, y, z - 0.8, 5.4, 1.4, 'Beige', seg=seg, caps=False, smooth=False)
        ring = [(x + 5.4 * cos(2 * pi * i / seg), y + 5.4 * sin(2 * pi * i / seg)) for i in range(seg)]
        inn = [(x + 4.8 * cos(2 * pi * i / seg), y + 4.8 * sin(2 * pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            b.add([(ring[i][0], ring[i][1], z + 0.6), (ring[j][0], ring[j][1], z + 0.6), (inn[j][0], inn[j][1], z + 0.6), (inn[i][0], inn[i][1], z + 0.6)],
                  [(0, 1, 2, 3)], 'Beige')
            b.add([(inn[j][0], inn[j][1], z + 0.1), (inn[i][0], inn[i][1], z + 0.1), (inn[i][0], inn[i][1], z + 0.6), (inn[j][0], inn[j][1], z + 0.6)],
                  [(3, 2, 1, 0)], 'Beige', tint=0.85)
        b.cap(inn, z + 0.42, 'Water')
        b.cbox(x, y, z + 0.1, 1.2, 1.2, 1.3, 'Beige')
        if not lod:
            with b.at(T(x, y, z + 1.4)):
                b.lathe([(0.1, 0.0), (0.06, 2.4), (0.25, 3.4), (0.0, 3.9)], 6, 'Jet')
            for i in range(8):
                a = 2 * pi * i / 8
                with b.at(T(x + 3.6 * cos(a), y + 3.6 * sin(a), z + 0.42)):
                    b.lathe([(0.06, 0.0), (0.04, 0.9), (0.12, 1.3), (0.0, 1.5)], 5, 'Jet')
        if c is not None:
            c.cyl(x, y, z - 0.8, 5.4, 1.4, None, seg=10)
        if k == 1:
            # semicircular colonnade behind the east basin, its plain entablature facing the street
            for i in range(7):
                a = radians(ax + 180 - 78 + 156 * i / 6)
                px, py = x + 8.2 * cos(a), y + 8.2 * sin(a)
                zc = terrain(px, py)
                b.cyl(px, py, zc - 0.3, 0.42, 5.3, 'Beige', seg=6 if lod else 12, caps=False)
                b.cbox(px, py, zc + 5.0, 1.1, 1.1, 0.3, 'Beige')
                if c is not None:
                    c.cbox(px, py, zc - 0.3, 0.9, 0.9, 5.6, None)
            n = 4 if lod else 12
            for i in range(n):
                a0 = radians(ax + 180 - 82 + 164 * i / n)
                a1 = radians(ax + 180 - 82 + 164 * (i + 1) / n)
                for r0, r1, flip in ((7.6, 8.8, False),):
                    p = [(x + r0 * cos(a0), y + r0 * sin(a0)), (x + r0 * cos(a1), y + r0 * sin(a1)), (x + r1 * cos(a1), y + r1 * sin(a1)), (x + r1 * cos(a0), y + r1 * sin(a0))]
                    zt = terrain(x, y) + 5.3
                    b.add([(q[0], q[1], zt + 1.1) for q in p], [(3, 2, 1, 0)], 'Beige')
                    b.add([(q[0], q[1], zt) for q in p], [(0, 1, 2, 3)], 'Beige', tint=0.8)
                    b.add([(p[0][0], p[0][1], zt), (p[1][0], p[1][1], zt), (p[1][0], p[1][1], zt + 1.1), (p[0][0], p[0][1], zt + 1.1)], [(0, 1, 2, 3)], 'Beige')
                    b.add([(p[2][0], p[2][1], zt), (p[3][0], p[3][1], zt), (p[3][0], p[3][1], zt + 1.1), (p[2][0], p[2][1], zt + 1.1)], [(0, 1, 2, 3)], 'Beige')
    if not lod:
        for i in range(12):
            t = 0.14 + 0.66 * i / 11
            x, y = W[0] + (E[0] - W[0]) * t, W[1] + (E[1] - W[1]) * t
            with b.at(T(x, y, terrain(x, y))):
                b.lathe([(0.25, 0.0), (0.95, 0.9), (0.7, 4.0), (0.0, 7.5)], 6, 'Cypress', smooth=False)
    # sundial plaza: round paving with a pie-shaped dial
    sx, sy, R = 873.9, 310.5, 15.0
    zs = max(terrain(sx + R * cos(a), sy + R * sin(a)) for a in (0, 1.57, 3.14, 4.71)) + 0.08
    b.cyl(sx, sy, zs - 0.6, R, 0.6, 'Paving', seg=seg, caps=False, smooth=False)
    b.add([(sx + R * cos(2 * pi * i / seg), sy + R * sin(2 * pi * i / seg), zs) for i in range(seg)], [tuple(range(seg))], 'Paving')
    if not lod:
        for i in range(12):
            a = radians(200 + 11.5 * i)
            b.bar((sx + 2.0 * cos(a), sy + 2.0 * sin(a), zs + 0.03), (sx + 12.5 * cos(a), sy + 12.5 * sin(a), zs + 0.03), 0.25, 'PavingDark', d=0.03)
        b.add([(sx, sy - 0.15, zs), (sx, sy + 0.15, zs), (sx - 2.6, sy, zs + 3.4)], [(0, 1, 2), (2, 1, 0)], 'Steel')
    if c is not None:
        c.cyl(sx, sy, zs - 0.6, R, 0.6, None, seg=12)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    zs = {}
    for lod in (False, True):
        b = B(seed=3)
        cc = None if lod else c
        z2, r2 = lake(b, cc, 'way/195248896', 6.0, lod)           # its promenade is 5.5-6 m wide
        z1, r1 = lake(b, cc, 'way/195248895', 3.0, lod)
        zs = {'lake2': round(z2, 2), 'lake1': round(z1, 2)}
        fountain(b, FOUNTAIN[0], FOUNTAIN[1], z2, lod)
        # pedalo dock at the west end of lake 1 with swan boats; boat dock on lake 2
        b.box(372.0, 236.0, z1 - 0.4, 380.0, 252.0, z1 + 0.5, 'Wood')
        # boat pontoon on lake 2 by its south-west shore: on the WATER (the water ring starts 6 m inside the outline),
        # along the nearest stretch of the ring and 1.5 m out from it
        best = None
        for i in range(len(r2)):
            pa, pe = r2[i], r2[(i + 1) % len(r2)]
            dx, dy = pe[0] - pa[0], pe[1] - pa[1]
            t = max(0.0, min(1.0, ((380.0 - pa[0]) * dx + (305.0 - pa[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            q = (pa[0] + t * dx, pa[1] + t * dy)
            d = hypot(380.0 - q[0], 305.0 - q[1])
            if best is None or d < best[0]:
                best = (d, q, atan2(dy, dx))
        cxr, cyr = sum(q[0] for q in r2) / len(r2), sum(q[1] for q in r2) / len(r2)
        ln = hypot(cxr - best[1][0], cyr - best[1][1]) or 1.0
        px, py = best[1][0] + (cxr - best[1][0]) / ln * 1.6, best[1][1] + (cyr - best[1][1]) / ln * 1.6
        with b.at(T(px, py, 0), RZ(degrees(best[2]))):
            b.box(-9.0, -1.25, z2 - 0.4, 9.0, 1.25, z2 + 0.45, 'Wood')
        if not lod:
            for k, (x, y, a) in enumerate(((384.0, 240.0, 20), (387.0, 246.0, -15), (392.0, 236.0, 60), (430.0, 250.0, 130), (455.0, 232.0, 200))):
                if point_in_poly(x, y, r1):                         # only on the water
                    swan(b, x, y, z1, a)
        stage(b, cc, lod)
        memorial(b, cc, lod)
        east_gate(b, cc, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=4.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), water=zs,
                rings={'lake2': [(round(x, 1), round(y, 1)) for x, y in r2], 'lake1': [(round(x, 1), round(y, 1)) for x, y in r1]},
                origin='frame centre of sites/sami_abdulrahman_park.json (world x -2314.96, z 44.45), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['rev 2: the water of both lakes starts inside the paved promenade (lake 2 by 6 m, lake 1 by 3 m; the OSM outline '
                       'is the promenade\'s outer edge) and keeps 1 m off every baked road and path; the jet fountain stands at Blender '
                       '(447.0, 355.0); the lake-2 boat dock is a pontoon on the water by the south-west shore near (380, 305). The props / crowd cut-outs for '
                       'the lakes should shrink to the new water outlines (`rings`).',
                       'Only the built features of the park; the park ground, avenues and trees stay baked. Parts and their Blender XY: lake 2 '
                       '(centre 498, 386), lake 1 (433, 247), ring fountain (447.0, 355.0), stage (461, 431), memorial (626.9, 242.5), rough '
                       'stones (690, 306), gate basins (841.6, 352.8) and (900.0, 366.1) with the colonnade round the east one, sundial plaza '
                       '(873.9, 310.5).',
                       'Lakes: level water just above the highest ground of each outline (levels in `water`); the kerb wall runs down to the '
                       'ground all round and is in the collider, so nobody walks under the water. Clear props / trees and crowd walks inside both '
                       'lake outlines (OSM ways 195248896, 195248895) and under the stage, memorial platform, basins and sundial plaza.',
                       'Memorial of 1 February 2004: no lettering and no names on the model; the golden sun on the plaque has 21 rays. Treat it '
                       'as a shrine: no-weapon zone, not damageable - for G to review.',
                       'Gate colonnade: plain entablature (no lettering). Check the island against the baked service road that ends at Blender '
                       '(829, 353) and the trunk road east of it.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
