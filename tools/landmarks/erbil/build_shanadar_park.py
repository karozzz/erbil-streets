"""Shanadar Park and the Erbil cable car — built in live Blender from refs/shanadar-park (30 photos + aerials).

Absolute world heights (groundY 0) in the group frame of sites/shanadar_park.json (Blender XY = site frame).
The park ground and trees stay baked; this model adds what stands in it:
  * the artificial rock hill (33 m drum of piled limestone blocks, 8 m high) with its moat, the gallery doorway on
    the west, the waterfall on the north face, the stair annex on the east, the paved top with parapet boulders,
    stone kiosks and ibex statues;
  * the peanut-shaped lake on its OSM outline with a kerb and a footbridge;
  * the 760 m cable car: two stations, six pylons (P4 a lattice tower, the others monopoles), two ropes with sag,
    and forty small coloured cabins;
  * the rust-red water tower with the red gazebo beside it and the red-and-white lattice mast.
Everything stands on the ground of its own spot.
"""
import json
import random
from math import sin, cos, asin, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'shanadar_park'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/shanadar_park.json'))
_TR = SITE['terrain']
HILL = (-22.0, 140.0, 16.5, 8.0)
LINE0 = [(184.1, -202.6), (140.5, -146.9), (88.6, -80.7), (23.5, 2.3), (-49.9, 96.0), (-131.7, 200.4), (-237.8, 335.7), (-284.8, 395.8)]
_OBS = eplan.site_obstacles(SITE)


def _place(k):
    """Where pylon k stands. Its surveyed node may lie on a baked road or path: the rope support then moves a little
    along the line, or - if the paths hem it in - the mast steps aside onto the lawn and carries the ropes on a long arm.
    Returns (node on the line, sideways offset of the mast: left of the line is positive)."""
    (x, y), (ax, ay), (bx, by) = LINE0[k], LINE0[k - 1], LINE0[k + 1]
    L = hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    need = 3.0 if k == 4 else 1.4                 # the lattice tower P4 stands on a 4.4 m base
    best = None
    for si in range(-30, 31):
        for oi in range(-18, 19):
            sh, off = si * 0.5, oi * 0.5
            if eplan.obstacle_hit((x + ux * sh - uy * off, y + uy * sh + ux * off), _OBS, need) is None:
                cost = abs(off) + 0.6 * abs(sh)
                if best is None or cost < best[0]:
                    best = (cost, sh, off)
    sh, off = (best[1], best[2]) if best else (0.0, 0.0)
    return (round(x + ux * sh, 1), round(y + uy * sh, 1)), off


_PL = [_place(k) for k in range(1, len(LINE0) - 1)]
LINE = [LINE0[0]] + [p for p, _ in _PL] + [LINE0[-1]]
MAST_OFF = [o for _, o in _PL]

PAL = {
    'Rock': dict(colour='#b4a084', jitter=0.14, noise=0.1, detail='stone'),
    'RockDark': dict(colour='#64594b', jitter=0.06),
    'TopPave': dict(colour='#a4a7aa', jitter=0.04, noise=0.03),
    'Moat': dict(colour='#6c604f', rough=0.12),
    'Lake': dict(colour='#98a07e', rough=0.1),          # milky green, sampled from photo 08
    'Kerb': dict(colour='#c9c2b4', jitter=0.03),
    'Fall': dict(colour='#e8f1f2', rough=0.3, emit=0.3),
    'Wood': dict(colour='#8a6a45', rough=0.7, jitter=0.05),
    'Dark': dict(colour='#1b1a18', rough=0.9),
    'Ibex': dict(colour='#9a8f7c', jitter=0.04),
    'Galv': dict(colour='#98988e', rough=0.45),
    'Lattice': dict(colour='#908b7d', rough=0.5),
    'Rope': dict(colour='#3a3a3a', rough=0.5),
    'CabRed': dict(colour='#c0302c', rough=0.4),
    'CabYellow': dict(colour='#e5b020', rough=0.4),
    'CabOrange': dict(colour='#e07a26', rough=0.4),
    'CabPurple': dict(colour='#a45a9a', rough=0.4),
    'GlassCab': dict(colour='#3d4c55'),
    'White': dict(colour='#e8e8e4', jitter=0.02),
    'Wall': dict(colour='#d2ccbf', jitter=0.03),
    'RoofRed': dict(colour='#a8483c', rough=0.6),
    'Tank': dict(colour='#735d5e', rough=0.6, jitter=0.04),
    'MastRed': dict(colour='#c8322c', rough=0.5),
    'MastWhite': dict(colour='#eeeeea', rough=0.5),
    'MastGreen': dict(colour='#3f7a52', rough=0.5),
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


def ref_ring(osm):
    o = next(o for o in SITE['refOutlines'] if o['osm'] == osm)
    pts = [tuple(p) for p in o['blender']]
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


def hill(b, c, lod=False):
    cx, cy, R, H = HILL
    rng = random.Random(8)
    z0 = max(terrain(cx + R * cos(a), cy + R * sin(a)) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)) + 0.05
    zb = min(terrain(cx + (R + 5) * cos(a), cy + (R + 5) * sin(a)) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)) - 1.2
    seg, rows = (16, 4) if lod else (40, 11)
    # bumpy battered wall: a grid of vertices pushed in and out so the courses read as piled blocks
    hs = [zb] + [z0 + H * k / (rows - 1) for k in range(rows)]
    grid = []
    for j, h in enumerate(hs):
        t = 0.0 if j == 0 else (h - z0) / H
        grid.append([(R + 0.9 * (1 - t) + (0.0 if j in (0, len(hs) - 1) else rng.uniform(-0.3, 0.35))) for i in range(seg)])
    with b.at(T(cx, cy, 0)):
        for j in range(len(hs) - 1):
            for i in range(seg):
                i1 = (i + 1) % seg
                a0, a1 = 2 * pi * i / seg, 2 * pi * (i + 1) / seg      # one angle grid for every course: no slits between them
                v = [(grid[j][i] * cos(a0), grid[j][i] * sin(a0), hs[j]), (grid[j][i1] * cos(a1), grid[j][i1] * sin(a1), hs[j]),
                     (grid[j + 1][i1] * cos(a1), grid[j + 1][i1] * sin(a1), hs[j + 1]), (grid[j + 1][i] * cos(a0), grid[j + 1][i] * sin(a0), hs[j + 1])]
                b.add(v, [(0, 1, 2, 3)], 'Rock')
        zt = z0 + H
        b.add([((R - 0.2) * cos(2 * pi * i / seg), (R - 0.2) * sin(2 * pi * i / seg), zt - 0.05) for i in range(seg)], [tuple(range(seg))], 'TopPave')
        # doorway (dark arch) on the south-west, waterfall sheet on the north
        da = atan2(130.2 - cy, -35.7 - cx)
        with b.at(RZ(degrees(da) + 90)):
            b.fill(arch_poly(0.0, z0, 2.5, 2.1, 1.1, 4, 'round'), -(R + 1.0), 'Dark')
        with b.at(RZ(10.0)):
            b.add([(-1.6, R + 1.0, z0 - 0.2), (1.6, R + 1.0, z0 - 0.2), (1.3, R + 0.35, zt), (-1.3, R + 0.35, zt)], [(3, 2, 1, 0)], 'Fall', jitter=False)
        if not lod:
            # parapet boulders, kiosks with pyramid caps, ibex on the rim
            for i in range(26):
                a = 2 * pi * i / 26 + rng.uniform(-0.05, 0.05)
                with b.at(T((R - 0.7) * cos(a), (R - 0.7) * sin(a), zt - 0.1), RZ(degrees(a) + rng.uniform(-20, 20))):
                    b.cbox(0, 0, 0, rng.uniform(0.9, 1.5), rng.uniform(1.4, 2.4), rng.uniform(0.55, 1.0), 'Rock')
            for a in (0.6, 2.2, 3.9, 5.3):
                x, y = (R - 2.6) * cos(a), (R - 2.6) * sin(a)
                b.cbox(x, y, zt, 0.9, 0.9, 1.9, 'Rock')
                b.loft([[(x - 0.65, y - 0.65, zt + 1.9), (x + 0.65, y - 0.65, zt + 1.9), (x + 0.65, y + 0.65, zt + 1.9), (x - 0.65, y + 0.65, zt + 1.9)],
                        [(x, y, zt + 2.7)]], 'RockDark')
            for a in (1.2, 3.0, 4.6):
                with b.at(T((R - 0.9) * cos(a), (R - 0.9) * sin(a), zt + 0.8), RZ(degrees(a) + 90)):
                    b.box(-0.55, -0.18, 0.55, 0.55, 0.18, 1.05, 'Ibex')
                    for lx in (-0.42, 0.42):
                        b.box(lx - 0.07, -0.12, 0.0, lx + 0.07, 0.12, 0.55, 'Ibex')
                    b.bar((0.45, 0, 0.95), (0.75, 0, 1.4), 0.16, 'Ibex')
                    b.box(0.62, -0.1, 1.3, 0.98, 0.1, 1.5, 'Ibex')
                    for hy in (-0.07, 0.07):
                        b.tube([(0.72, hy, 1.5), (0.6, hy * 2, 1.85), (0.4, hy * 3, 1.95)], 0.035, 'RockDark', seg=3)
    # stair annex on the east: a rock block with a ramp of steps up its south side
    ax0, ax1, ay0, ay1 = cx + R - 2.0, cx + R + 10.0, cy - 5.0, cy + 5.0
    zt = z0 + H
    b.box(ax0, ay0 + 2.2, zb, ax1, ay1, zt, 'Rock', bottom=False, grid=None if lod else (2.0, 0.8))
    n = 6 if lod else 40
    for k in range(n):
        x1 = ax1 - (ax1 - ax0) * k / n
        x0 = ax1 - (ax1 - ax0) * (k + 1) / n
        b.box(x0, ay0, zb, x1, ay0 + 2.2, z0 + H * (k + 1) / n, 'TopPave', bottom=False)
        if c is not None:
            c.box(x0, ay0, zb, x1, ay0 + 2.2, z0 + H * (k + 1) / n, None, bottom=False)
    if not lod:
        b.bar((ax1, ay0 + 0.05, z0 + 1.0), (ax0, ay0 + 0.05, zt + 1.0), 0.09, 'Wood')
    # moat round the south, west and east foot, inside a low kerb
    zm = max(terrain(cx + (R + 3) * cos(a), cy + (R + 3) * sin(a)) for a in (2.8, 3.6, 4.4, 5.2, 6.0)) + 0.1
    ms = 6 if lod else 16
    for k in range(ms):
        a0 = radians(150 + 240 * k / ms)
        a1 = radians(150 + 240 * (k + 1) / ms)
        q = [(cx + (R + 0.5) * cos(a0), cy + (R + 0.5) * sin(a0)), (cx + (R + 0.5) * cos(a1), cy + (R + 0.5) * sin(a1)),
             (cx + (R + 5.0) * cos(a1), cy + (R + 5.0) * sin(a1)), (cx + (R + 5.0) * cos(a0), cy + (R + 5.0) * sin(a0))]
        b.add([(p[0], p[1], zm) for p in q], [(0, 1, 2, 3)], 'Moat')
        o = [(cx + (R + 5.5) * cos(a0), cy + (R + 5.5) * sin(a0)), (cx + (R + 5.5) * cos(a1), cy + (R + 5.5) * sin(a1))]
        b.add([(q[3][0], q[3][1], zm + 0.3), (q[2][0], q[2][1], zm + 0.3), (o[1][0], o[1][1], zm + 0.3), (o[0][0], o[0][1], zm + 0.3)], [(0, 1, 2, 3)], 'Kerb')
        b.add([(o[0][0], o[0][1], zm - 1.2), (o[1][0], o[1][1], zm - 1.2), (o[1][0], o[1][1], zm + 0.3), (o[0][0], o[0][1], zm + 0.3)], [(0, 1, 2, 3)], 'Kerb')
        b.add([(q[2][0], q[2][1], zm - 0.2), (q[3][0], q[3][1], zm - 0.2), (q[3][0], q[3][1], zm + 0.3), (q[2][0], q[2][1], zm + 0.3)], [(0, 1, 2, 3)], 'Kerb', tint=0.85)
    # wooden bridge over the moat to the doorway
    with b.at(T(cx, cy, 0), RZ(degrees(atan2(130.2 - cy, -35.7 - cx)))):
        b.box(R + 0.3, -1.3, zm + 0.25, R + 5.8, 1.3, zm + 0.45, 'Wood')
        if c is not None:
            with c.at(T(cx, cy, 0), RZ(degrees(atan2(130.2 - cy, -35.7 - cx)))):
                c.box(R + 0.3, -1.3, zm - 0.5, R + 5.8, 1.3, zm + 0.45, None, bottom=False)
        if not lod:
            for s in (-1.3, 1.2):
                b.box(R + 0.3, s, zm + 0.45, R + 5.8, s + 0.1, zm + 1.35, 'Wood', bottom=False)
    if c is not None:
        # the battered wall as drawn (R + 0.9 at the foot to R at the top, bumps +-0.3): a plain R + 0.6 cylinder let the
        # player walk 0.65 m into its foot
        n_ = 24
        prof = [(zb, R + 1.1), (z0, R + 1.1), (z0 + H, R + 0.2)]
        with c.at(T(cx, cy, 0)):
            for (za, ra), (zc, rc) in zip(prof, prof[1:]):
                for i in range(n_):
                    a0, a1 = 2 * pi * i / n_, 2 * pi * (i + 1) / n_
                    c.add([(ra * cos(a0), ra * sin(a0), za), (ra * cos(a1), ra * sin(a1), za), (rc * cos(a1), rc * sin(a1), zc),
                           (rc * cos(a0), rc * sin(a0), zc)], [(0, 1, 2, 3)], None)
            c.add([((R + 0.2) * cos(2 * pi * i / n_), (R + 0.2) * sin(2 * pi * i / n_), z0 + H) for i in range(n_)], [tuple(range(n_))], None)
        # the moat's outer kerb (the player walked into the moat), open only over the bridge's width
        ab = atan2(130.2 - cy, -35.7 - cx)
        hw = 1.6 / (R + 5.5)
        mk = 96
        for k in range(mk):
            a0 = radians(150 + 240 * k / mk)
            a1 = radians(150 + 240 * (k + 1) / mk)
            am = (a0 + a1) / 2
            if abs(atan2(sin(am - ab), cos(am - ab))) < hw:
                continue
            o0 = (cx + (R + 5.5) * cos(a0), cy + (R + 5.5) * sin(a0))
            o1 = (cx + (R + 5.5) * cos(a1), cy + (R + 5.5) * sin(a1))
            c.add([(o0[0], o0[1], zm - 1.2), (o1[0], o1[1], zm - 1.2), (o1[0], o1[1], zm + 0.75), (o0[0], o0[1], zm + 0.75)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        for a_ in (radians(150), radians(390)):           # both ends of the moat's arc closed (walkers came in there)
            p0 = (cx + (R + 0.5) * cos(a_), cy + (R + 0.5) * sin(a_))
            p1 = (cx + (R + 5.5) * cos(a_), cy + (R + 5.5) * sin(a_))
            c.add([(p0[0], p0[1], zm - 1.2), (p1[0], p1[1], zm - 1.2), (p1[0], p1[1], zm + 0.75), (p0[0], p0[1], zm + 0.75)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        with c.at(T(cx, cy, 0), RZ(degrees(ab))):        # the bridge's handrails
            for s_ in (-1.3, 1.25):
                rail(c, (R + 0.3, s_), (R + 5.8, s_), zm + 0.45, zm + 0.45, 0.9)
        c.box(ax0, ay0 + 2.2, zb, ax1, ay1, zt, None, bottom=False)


def rail(c, a, e, za, ze, h=1.0):
    """A railing in the collider: the player walked off the bridges and decks into the water."""
    c.add([(a[0], a[1], za - 0.3), (e[0], e[1], ze - 0.3), (e[0], e[1], ze + h), (a[0], a[1], za + h)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def ring_wall(c, cx, cy, r, z0, z1, gaps=(), seg=24):
    """A circular kerb wall in the collider, open over the angle ranges `gaps` ((a0, a1) radians)."""
    for k in range(seg):
        a0, a1 = 2 * pi * k / seg, 2 * pi * (k + 1) / seg
        am = atan2(sin((a0 + a1) / 2), cos((a0 + a1) / 2))
        if any(g0 <= am <= g1 for g0, g1 in gaps):
            continue
        p0, p1 = (cx + r * cos(a0), cy + r * sin(a0)), (cx + r * cos(a1), cy + r * sin(a1))
        c.add([(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z1), (p0[0], p0[1], z1)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)


BRIDGE_Y = -8.8                     # centre line of the footbridge (orthophoto, moved 6.5 m into the game's frame)
ISLAND = (-12.2, -17.0, 2.8)        # the small round island south of the bridge: centre, radius


def lake(b, c, lod=False):
    raw = resample(ref_ring('way/198246709'), 5.0)

    def deep(q):
        return point_in_poly(q[0], q[1], raw) and min(_dseg(q, a_, c_) for a_, c_ in zip(raw, raw[1:] + raw[:1])) > 4.0
    # a baked path that runs into the water is the way onto the footbridge; the others pass by, and the water and its
    # kerb keep off them (the OSM outline runs over them in places)
    enter = [[tuple(q) for q in w['points']] for w in SITE['baked']['walks'] if any(deep(q) for q in w['points'])]
    ring = eplan.push_clear(raw, [o for o in _OBS if o[0] not in enter],
                            (sum(q[0] for q in raw) / len(raw), sum(q[1] for q in raw) / len(raw)), extra=1.0)
    zw = max(terrain(*p) for p in ring) + 0.15
    out = offset_closed(ring, 0.8)
    b.cap(ring, zw, 'Lake')
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        (xa, ya), (xb, yb), oa, ob = ring[i], ring[j], out[i], out[j]
        zg = min(terrain(*oa), terrain(*ob)) - 0.6
        b.add([(xa, ya, zw + 0.35), (xb, yb, zw + 0.35), (ob[0], ob[1], zw + 0.35), (oa[0], oa[1], zw + 0.35)], [(3, 2, 1, 0)], 'Kerb')
        b.add([(oa[0], oa[1], zg), (ob[0], ob[1], zg), (ob[0], ob[1], zw + 0.35), (oa[0], oa[1], zw + 0.35)], [(0, 1, 2, 3)], 'Kerb')
        b.add([(xb, yb, zw - 0.3), (xa, ya, zw - 0.3), (xa, ya, zw + 0.35), (xb, yb, zw + 0.35)], [(0, 1, 2, 3)], 'Kerb', tint=0.85)
        if c is not None:
            c.add([(oa[0], oa[1], zg), (ob[0], ob[1], zg), (ob[0], ob[1], zw + 0.4), (oa[0], oa[1], zw + 0.4)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
    # arched wooden footbridge across the south part
    xs = [p[0] for p in ring if abs(p[1] - BRIDGE_Y) < 4.0]
    x0, x1 = min(xs) - 1.5, max(xs) + 1.5
    m = 4 if lod else 10
    for k in range(m):
        xa, xb = x0 + (x1 - x0) * k / m, x0 + (x1 - x0) * (k + 1) / m
        za = zw + 0.4 + 1.3 * sin(pi * k / m)
        zb_ = zw + 0.4 + 1.3 * sin(pi * (k + 1) / m)
        v = [(xa, BRIDGE_Y - 2.2, za), (xb, BRIDGE_Y - 2.2, zb_), (xb, BRIDGE_Y + 2.2, zb_), (xa, BRIDGE_Y + 2.2, za)]
        b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Wood')
        if c is not None:
            c.add(v, [(0, 1, 2, 3)], None)
            for y in (BRIDGE_Y - 2.2, BRIDGE_Y + 2.2):
                rail(c, (xa, y), (xb, y), za, zb_)
        if not lod:
            for y in (BRIDGE_Y - 2.2, BRIDGE_Y + 2.2):
                b.bar((xa, y, za + 1.0), (xb, y, zb_ + 1.0), 0.07, 'Wood')
                b.bar((xa, y, za), (xa, y, za + 1.0), 0.07, 'Wood')
    # the water stands above the lower bank, so each end of the bridge gets a ramp down to the ground (1 in 3)
    for xe, d in ((x0, -1), (x1, 1)):
        Lr = 1.5
        while Lr < 9.0 and terrain(xe + d * Lr, BRIDGE_Y) < zw + 0.4 - Lr / 3.0:
            Lr += 0.5
        ze = terrain(xe + d * Lr, BRIDGE_Y) - 0.05
        v = [(xe, BRIDGE_Y - 2.2, zw + 0.4), (xe + d * Lr, BRIDGE_Y - 2.2, ze), (xe + d * Lr, BRIDGE_Y + 2.2, ze), (xe, BRIDGE_Y + 2.2, zw + 0.4)]
        b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Wood')
        if c is not None:
            c.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], None)
            for y in (BRIDGE_Y - 2.2, BRIDGE_Y + 2.2):
                rail(c, (xe, y), (xe + d * Lr, y), zw + 0.4, ze)
        if not lod:
            for y in (BRIDGE_Y - 2.2, BRIDGE_Y + 2.2):
                b.bar((xe, y, zw + 1.4), (xe + d * Lr, y, ze + 1.0), 0.07, 'Wood')
                b.bar((xe + d * Lr, y, ze), (xe + d * Lr, y, ze + 1.0), 0.07, 'Wood')
    # the baked path from the south shore: steps up over the kerb, a deck to the footbridge, a round island where they meet
    W, zd = 3.0, zw + 0.4
    for pts in enter:
        if point_in_poly(pts[0][0], pts[0][1], out) and not point_in_poly(pts[-1][0], pts[-1][1], out):
            pts = pts[::-1]
        if point_in_poly(pts[0][0], pts[0][1], out):
            continue                                              # starts in the water at both ends: no shore to land on
        # the path ends on a small round island south of the bridge: the deck stops at its edge
        yend = ISLAND[1] - ISLAND[2] + 0.9
        clipped = [pts[0]]
        for a_, c_ in zip(pts, pts[1:]):
            if c_[1] > yend:
                t_ = (yend - a_[1]) / ((c_[1] - a_[1]) or 1e-9)
                clipped.append((a_[0] + (c_[0] - a_[0]) * t_, yend))
                break
            clipped.append(c_)
        pts = clipped
        fine = [pts[0]]                                           # open polyline every 0.5 m (resample() closes rings)
        for a_, c_ in zip(pts, pts[1:]):
            m_ = max(1, round(hypot(c_[0] - a_[0], c_[1] - a_[1]) / 0.5))
            fine += [(a_[0] + (c_[0] - a_[0]) * i_ / m_, a_[1] + (c_[1] - a_[1]) * i_ / m_) for i_ in range(1, m_ + 1)]
        k0 = next(i for i, q in enumerate(fine) if point_in_poly(q[0], q[1], out))
        k0 = max(k0 - 1, 0)                                       # last point on the bank
        dx, dy = fine[k0 + 1][0] - fine[k0][0], fine[k0 + 1][1] - fine[k0][1]
        ang = degrees(atan2(dy, dx))
        rise = zd - terrain(*fine[k0])
        n = max(2, int(rise / 0.18) + 1)
        with b.at(T(fine[k0][0], fine[k0][1], 0), RZ(ang)):
            for i in range(n):                                    # steps going down away from the water
                b.box(-0.3 * (i + 1), -W / 2, terrain(*fine[k0]) - 0.6, -0.3 * i, W / 2, zd - rise * (i + 1) / n, 'Kerb', bottom=False)
        if c is not None:
            with c.at(T(fine[k0][0], fine[k0][1], 0), RZ(ang)):
                v = [(-0.3 * n, -W / 2, zd - rise), (0, -W / 2, zd), (0, W / 2, zd), (-0.3 * n, W / 2, zd - rise)]
                c.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        deck = fine[k0::4] + ([fine[-1]] if (len(fine) - 1 - k0) % 4 else [])
        for a_, c_ in zip(deck, deck[1:]):
            L = hypot(c_[0] - a_[0], c_[1] - a_[1]) or 1.0
            nx, ny = -(c_[1] - a_[1]) / L * W / 2, (c_[0] - a_[0]) / L * W / 2
            v = [(a_[0] - nx, a_[1] - ny, zd), (c_[0] - nx, c_[1] - ny, zd), (c_[0] + nx, c_[1] + ny, zd), (a_[0] + nx, a_[1] + ny, zd)]
            b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Wood')
            if c is not None:
                c.add(v, [(0, 1, 2, 3)], None)
                for sgn in (-1, 1):
                    rail(c, (a_[0] + sgn * nx, a_[1] + sgn * ny), (c_[0] + sgn * nx, c_[1] + sgn * ny), zd, zd)
            if not lod:
                for sgn in (-1, 1):
                    b.bar((a_[0] + sgn * nx, a_[1] + sgn * ny, zd + 1.0), (c_[0] + sgn * nx, c_[1] + sgn * ny, zd + 1.0), 0.07, 'Wood')
                    b.bar((a_[0] + sgn * nx, a_[1] + sgn * ny, zd), (a_[0] + sgn * nx, a_[1] + sgn * ny, zd + 1.0), 0.07, 'Wood')
        b.cyl(ISLAND[0], ISLAND[1], zw - 0.7, ISLAND[2], 1.05, 'Kerb', seg=8 if lod else 14)
        if c is not None:
            c.cyl(ISLAND[0], ISLAND[1], zw - 0.7, ISLAND[2], 1.05, None, seg=8)
            ad = atan2(deck[-2][1] - ISLAND[1], deck[-2][0] - ISLAND[0]) if len(deck) > 1 else -pi / 2
            hw = asin(min(1.0, (W / 2 + 0.3) / ISLAND[2]))
            ring_wall(c, ISLAND[0], ISLAND[1], ISLAND[2] - 0.1, zw + 0.35, zw + 1.35, gaps=[(ad - hw, ad + hw)])
    return zw


def _dseg(q, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    t = max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
    return hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)


def pylon(b, c, x, y, ang, lattice, lod=False, off=0.0):
    mx, my = x + off * cos(radians(ang)), y + off * sin(radians(ang))      # the mast (local x = across the line)
    z = terrain(mx, my)
    H = 15.0
    with b.at(T(x, y, 0), RZ(ang)):
        if lattice:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.bar((sx * 2.2, sy * 2.2, z - 0.3), (sx * 0.5, sy * 0.5, z + H), 0.16, 'Lattice')
            if not lod:
                for k in range(5):
                    t0, t1 = k / 5, (k + 1) / 5
                    r0, r1 = 2.2 - 1.7 * t0, 2.2 - 1.7 * t1
                    for a in range(4):
                        p0 = (r0 * (1 if a in (0, 3) else -1), r0 * (1 if a < 2 else -1), z + H * t0)
                        p1 = (r1 * (1 if a in (1, 0) else -1) * (1 if a % 2 == 0 else 1), r1 * (1 if a in (3, 0) else -1), z + H * t1)
                        q0 = (r0 * (1 if a in (0, 1) else -1), r0 * (1 if a in (1, 2) else -1), z + H * t0)
                        q1 = (r1 * (1 if a in (1, 2) else -1), r1 * (1 if a in (2, 3) else -1), z + H * t1)
                        b.bar(q0, q1, 0.08, 'Lattice')
            b.box(-0.6, -0.6, z + H, 0.6, 0.6, z + H + 0.5, 'Lattice')
        else:
            b.cyl(off, 0, z - 0.3, 0.42 if not off else 0.5, H + 0.3, 'Galv', seg=6 if lod else 10, r1=0.3, caps=False)
            b.box(off - 0.35, -0.35, z + H, off + 0.35, 0.35, z + H + 1.4, 'Galv')
            if off and not lod:
                b.bar((off, 0, z + H - 3.0), (off + (2.2 if off < 0 else -2.2), 0, z + H + 0.3), 0.2, 'Galv')   # knee brace
        # crossarm with the sheave trains for the two ropes
        b.box(min(-2.4, off - 0.3), -0.18, z + H + 0.2, max(2.4, off + 0.3), 0.18, z + H + 0.55, 'Galv')
        for sx in (-1.9, 1.9):
            b.box(sx - 0.12, -1.3, z + H - 0.25, sx + 0.12, 1.3, z + H + 0.05, 'Galv')
    if c is not None and lattice:
        with c.at(T(x, y, 0), RZ(ang)):         # where the legs stand, turned with them (it was an unturned box 1 m off)
            c.box(-2.2, -2.2, z - 0.3, 2.2, 2.2, z + 5.7, None)
    elif c is not None:
        c.cbox(mx, my, z - 0.3, 1.0, 1.0, 6.0, None)
    return z + H - 0.1


def cabin(b, x, y, z, ang, mat, lod=False):
    with b.at(T(x, y, z), RZ(ang)):
        b.bar((0, 0, 0), (0, 0, -1.8), 0.07, 'Galv')
        b.box(-0.7, -0.75, -3.7, 0.7, 0.75, -1.8, mat)
        if not lod:
            b.box(-0.72, -0.77, -2.9, 0.72, 0.77, -2.2, 'GlassCab')
            b.box(-0.78, -0.82, -1.85, 0.78, 0.82, -1.75, 'White')


def station(b, c, osm, h, axis, lod=False):
    """Station hall on its OSM outline: plain walls, white low-pitched roof, open towards the line."""
    ring = ref_ring(osm)
    z0 = max(terrain(*p) for p in ring) + 0.05
    zb = min(terrain(*p) for p in ring) - 1.2
    n = len(ring)
    cx, cy = sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n
    for i in range(n):
        (xa, ya), (xb, yb) = ring[i], ring[(i + 1) % n]
        L = hypot(xb - xa, yb - ya)
        b.add([(xa, ya, zb), (xb, yb, zb), (xb, yb, z0 + h), (xa, ya, z0 + h)], [(0, 1, 2, 3)], 'Wall')
        ex, ey = (xb - xa) / L, (yb - ya) / L
        if abs(ex * axis[0] + ey * axis[1]) < 0.4 and L > 8 and not lod:
            # the face across the line: a wide dark opening for the cabins
            with b.at(T(xa, ya, 0), RZ(degrees(atan2(yb - ya, xb - xa)))):
                b.fill(rect_poly(L / 2, z0 + 2.6, min(L - 3.0, 9.0), h - 3.4), -0.04, 'Dark')
    b.cap(ring, z0 + h, 'White')
    # low ridge along the line axis
    px, py = -axis[1], axis[0]
    half = max(abs((p[0] - cx) * px + (p[1] - cy) * py) for p in ring)
    lng = max(abs((p[0] - cx) * axis[0] + (p[1] - cy) * axis[1]) for p in ring)
    for s in (-1, 1):
        v = [(cx - axis[0] * lng + s * px * half, cy - axis[1] * lng + s * py * half, z0 + h + 0.05),
             (cx + axis[0] * lng + s * px * half, cy + axis[1] * lng + s * py * half, z0 + h + 0.05),
             (cx + axis[0] * lng, cy + axis[1] * lng, z0 + h + 1.3), (cx - axis[0] * lng, cy - axis[1] * lng, z0 + h + 1.3)]
        b.add(v if s < 0 else v[::-1], [(0, 1, 2, 3)], 'White')
    if c is not None:
        c.prism(ring, zb, z0 + h, None)
    return z0


def tower_and_mast(b, c, lod=False):
    # water tower on four legs, red gazebo beside it
    x, y = -81.3, 100.7
    z = terrain(x, y)
    with b.at(T(x, y, 0)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.bar((sx * 2.6, sy * 2.6, z - 0.3), (sx * 2.0, sy * 2.0, z + 8.5), 0.22, 'Tank')
        if not lod:
            for a in range(4):
                p = [(2.4, 2.4), (-2.4, 2.4), (-2.4, -2.4), (2.4, -2.4)]
                b.bar((p[a][0], p[a][1], z + 3.0), (p[(a + 1) % 4][0], p[(a + 1) % 4][1], z + 6.5), 0.1, 'Tank')
        b.cyl(0, 0, z + 8.5, 3.0, 3.2, 'Tank', seg=8 if lod else 14, smooth=False)
        with b.at(T(0, 0, z + 11.7)):
            b.lathe([(3.2, 0.0), (0.0, 1.6)], 8 if lod else 14, 'Tank', smooth=False)
    gx, gy = -81.0, 91.5
    zg_ = terrain(gx, gy)
    with b.at(T(gx, gy, 0)):
        b.cyl(0, 0, zg_ - 0.3, 3.4, 0.5, 'Kerb', seg=8, smooth=False)
        for k in range(8):
            a = 2 * pi * k / 8
            b.cyl(3.0 * cos(a), 3.0 * sin(a), zg_ + 0.2, 0.1, 2.6, 'White', seg=5, caps=False)
        with b.at(T(0, 0, zg_ + 2.8)):
            b.lathe([(3.8, 0.0), (0.4, 1.5), (0.0, 2.0)], 8, 'RoofRed', smooth=False)
    if c is not None:
        # the gazebo floor is a 0.2 m step and its posts are solid: walkers waded through the plinth
        with c.at(T(gx, gy, 0)):
            c.cyl(0, 0, zg_ - 0.3, 3.4, 0.5, None, seg=8, smooth=False)
            for k in range(8):
                a = 2 * pi * k / 8
                c.cbox(3.0 * cos(a), 3.0 * sin(a), zg_ + 0.2, 0.3, 0.3, 2.6, None)
    # red-and-white lattice mast with a ring platform at the top
    mx, my = 51.7, 8.7
    zm = terrain(mx, my)
    Hm = 45.0
    bands = 5 if lod else 9
    with b.at(T(mx, my, 0)):
        for k in range(bands):
            t0, t1 = k / bands, (k + 1) / bands
            r0, r1 = 4.6 - 3.9 * t0, 4.6 - 3.9 * t1
            mat = 'MastGreen' if k == 0 else ('MastRed' if k % 2 else 'MastWhite')
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.bar((sx * r0, sy * r0, zm + Hm * t0 - (0.3 if k == 0 else 0)), (sx * r1, sy * r1, zm + Hm * t1), 0.2 if not lod else 0.3, mat)
            if not lod:
                p = [(r0, r0), (-r0, r0), (-r0, -r0), (r0, -r0)]
                q = [(r1, r1), (-r1, r1), (-r1, -r1), (r1, -r1)]
                for a in range(4):
                    b.bar((p[a][0], p[a][1], zm + Hm * t0), (q[(a + 1) % 4][0], q[(a + 1) % 4][1], zm + Hm * t1), 0.09, mat)
                    b.bar((q[a][0], q[a][1], zm + Hm * t1), (q[(a + 1) % 4][0], q[(a + 1) % 4][1], zm + Hm * t1), 0.09, mat)
        b.cyl(0, 0, zm + Hm - 3.0, 3.2, 0.5, 'MastRed', seg=8 if lod else 16)
        b.cyl(0, 0, zm + Hm, 0.12, 4.0, 'MastWhite', seg=5)
    if c is not None:
        c.cbox(x, y, z - 0.3, 5.6, 5.6, 6.0, None)
        c.cbox(mx, my, zm - 0.3, 9.4, 9.4, 6.0, None)


def cable_car(b, c, lod=False):
    """Stations, pylons, the two ropes with sag and the cabins."""
    (sx, sy), (ex, ey) = LINE[0], LINE[-1]
    L = hypot(ex - sx, ey - sy)
    ax = ((ex - sx) / L, (ey - sy) / L)
    ang = degrees(atan2(ax[1], ax[0]))
    zse = station(b, c, 'way/307386925', 7.0, ax, lod)
    znw = station(b, c, 'way/307386924', 8.0, ax, lod)
    tops = [zse + 5.6]
    for k, (x, y) in enumerate(LINE[1:-1]):
        tops.append(pylon(b, c, x, y, ang + 90, k == 3, lod, MAST_OFF[k]))
    tops.append(znw + 6.0)
    px, py = -ax[1], ax[0]
    colours = ('CabRed', 'CabYellow', 'CabOrange', 'CabPurple', 'CabYellow', 'CabRed')
    n = 0
    for side in (-1.9, 1.9):
        dist = 12.0 if side < 0 else 30.0
        for i in range(len(LINE) - 1):
            (xa, ya), (xb, yb) = LINE[i], LINE[i + 1]
            za, zb = tops[i], tops[i + 1]
            span = hypot(xb - xa, yb - ya)
            sag = 0.035 * span
            m = 3 if lod else 8
            pts = []
            for j in range(m + 1):
                t = j / m
                pts.append((xa + (xb - xa) * t + px * side, ya + (yb - ya) * t + py * side, za + (zb - za) * t - sag * 4 * t * (1 - t)))
            b.tube(pts, 0.05 if not lod else 0.08, 'Rope', seg=3, caps=False)
            while dist < span:
                t = dist / span
                cabin(b, xa + (xb - xa) * t + px * side, ya + (yb - ya) * t + py * side, za + (zb - za) * t - sag * 4 * t * (1 - t), ang,
                      colours[n % len(colours)], lod)
                n += 1
                dist += 37.0
            dist -= span
    return n


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    n = 0
    for lod in (False, True):
        b = B(seed=12)
        cc = None if lod else c
        hill(b, cc, lod)
        lake(b, cc, lod)
        n = cable_car(b, cc, lod)
        tower_and_mast(b, cc, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=4.0, rays=8, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), cabins=n,
                origin='frame centre of the group sheet sites/shanadar_park.json (world x -582.15, z 893.79), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['rev 2: pylon P3 (node on a path junction) is a cantilever mast 6 m east of the line on the lawn; the lake keeps 1 m '
                       'off the baked paths that pass it; the 6 m path that runs into the lake from the south now climbs 8 steps onto a '
                       'deck to the small round island at Blender (-12.2, -17.0) (clear the crowd from that path north of y = -34: it '
                       'runs under the deck); the footbridge crosses at y = -8.8 and has a ramp to the ground at both ends; the rock courses are watertight; '
                       'the water is the milky green of the photos.',
                       'Built features of Shanadar Park + the cable car; the park ground and trees stay baked. Blender XY: rock hill centre '
                       '(-22, 140) radius 16.5 + moat to 22 m + stair annex to the east; lake = OSM way 198246709; water tower (-81.3, 100.7) '
                       'with the red gazebo (-81, 91.5); red-and-white mast (51.7, 8.7).',
                       'Cable car: straight line through the OSM pylon nodes (refPoints), ropes 13-15 m above the ground, %d fixed cabins. '
                       'It crosses a baked primary road near pylon P5 and a secondary road near P2: check the pylons are off the carriageways '
                       'and the cabins clear the traffic. The two stations replace the baked 257 m2 and 751 m2 buildings (hide them).' % n,
                       'Clear props / trees and crowd walks under the hill, moat, lake, stations, pylons, water tower and mast; the lake kerb '
                       'and the moat kerb are in the collider. No lettering anywhere.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
