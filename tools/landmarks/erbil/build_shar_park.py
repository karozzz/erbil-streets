"""Shar Park (Erbil main square) with the Erbil clock tower — built in live Blender from refs/shar-park (27 photos).

Absolute world heights (groundY 0), world-aligned around the site frame of sites/shar_park.json. The lawns and
paths stay the game's terrain; this model adds what stands on it: the lobed north pool with its footbridge and
fountains, the star fountain, the round south pool, lamp posts, the long two-storey brick arcade on the east
promenade with the Khanaqa mosque dome and minaret behind it, and the clock tower at its south end.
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
import edrive

ID = 'shar_park'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/shar_park.json'))
_TR = SITE['terrain']
_FINE = eplan.fine_terrain(SITE)    # 1 m ground grid: this site is steep, the 5 m sheet is up to 1.5 m off
AXIS = 157.6                       # bearing of the park / arcade axis (N end -> S end)
ARC_A, ARC_B = (-1.8, 96.8), (45.2, -21.2)     # park-side face of the arcade (baked footprint)
CLOCK = (52.6, -36.3)
DOME = (49.3, 19.0)
MINARET = (35.8, 23.7)
G = (2.4, 1.2)

PAL = {
    'Brick': dict(colour='#cbbd9c', jitter=0.045, noise=0.07, detail='brick'),
    'BrickDark': dict(colour='#a49677', jitter=0.045, noise=0.07, detail='brick'),
    'BrickLight': dict(colour='#d9cdb0', jitter=0.03, noise=0.05, detail='brick'),
    'Lattice': dict(colour='#6b5f4b', rough=0.95),
    'Shade': dict(colour='#1e1a15', rough=0.95),
    'Shop': dict(colour='#3a3128', rough=0.9, jitter=0.15),
    'Pane': dict(colour='#5d6d7a', rough=0.25),           # upper-floor window glass (was a black square)
    'Marble': dict(colour='#ecebe6', rough=0.4),
    'Dial': dict(colour='#b4c3bc', rough=0.4, emit=0.25),
    'Black': dict(colour='#1b1b1b', rough=0.5),
    'Wood': dict(colour='#7a5a35', rough=0.8, jitter=0.06),
    'Iron': dict(colour='#2a2622', rough=0.6),
    'Lamp': dict(colour='#fff1c9', emit=1.2),
    'Water': dict(colour='#7fc4c8', rough=0.08),
    'PoolFloor': dict(colour='#5aa7a6', rough=0.5, noise=0.05),
    'Coping': dict(colour='#d8d2c2', rough=0.6, jitter=0.03),
    'Paving': dict(colour='#a5a09a', jitter=0.04, noise=0.05),
    'Jet': dict(colour='#eef7fa', rough=0.3, emit=0.35),
    'BridgeBlue': dict(colour='#8ecbe0', rough=0.25),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
    'DomeWhite': dict(colour='#e6e6e0', rough=0.5),
    'Buff': dict(colour='#c9b48e', jitter=0.04, noise=0.06, detail='brick'),
    'Roof': dict(colour='#b3a88f', jitter=0.03, noise=0.06),
    'RailWhite': dict(colour='#e8e8e4', rough=0.5),
    'UmbRed': dict(colour='#c8423a', rough=0.8),
    'UmbBlue': dict(colour='#3d6fb0', rough=0.8),
    'UmbWhite': dict(colour='#ece8de', rough=0.8),
}
PAL.update(SHOP_PAL)                                  # elib.shop_bay: lit shop niches behind the arcade


def terrain(x, y):
    ox, oy = _FINE['origin']
    st, rows = _FINE['step'], _FINE['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    c, r = int(fx), int(fy)
    tx, ty = fx - c, fy - r
    return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
            (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)


def px(i, j):
    """Orthophoto pixel (refs/shar-park/01.jpg, 0.241 m/px) -> Blender XY, anchored on the mosque dome."""
    return (-74.1 + 0.241 * i, 102.9 - 0.241 * j)


# ------------------------------------------------------------------------- clock tower

def clock_face(b, z, r=1.32, lod=False):
    """Dial on a wall face (front = -Y): raised brick ring, pale dial, numerals ticks, hands."""
    seg = 12 if lod else 24
    ring_o = [(1.22 * r * cos(2 * pi * k / seg), z + 1.22 * r * sin(2 * pi * k / seg)) for k in range(seg)]
    dial = [(r * cos(2 * pi * k / seg), z + r * sin(2 * pi * k / seg)) for k in range(seg)]
    b.add([(x, -0.16, zz) for x, zz in dial], [tuple(range(seg))], 'Dial', jitter=False)
    b.frame(dial, -0.2, 0.22 * r, 0.2, 'BrickLight')
    if lod:
        return
    for k in range(12):
        a = 2 * pi * k / 12
        c, s = cos(a), sin(a)
        r0, r1, w = 0.74 * r, 0.93 * r, 0.05 * r
        b.add([(r0 * c - w * s, -0.17, z + r0 * s + w * c), (r0 * c + w * s, -0.17, z + r0 * s - w * c),
               (r1 * c + w * s, -0.17, z + r1 * s - w * c), (r1 * c - w * s, -0.17, z + r1 * s + w * c)], [(0, 1, 2, 3)], 'Black',
              jitter=False)
    # petal tracery (eight thin spokes) and the two hands
    for k in range(8):
        a = 2 * pi * k / 8 + pi / 8
        b.bar((0.12 * r * cos(a), -0.172, z + 0.12 * r * sin(a)), (0.62 * r * cos(a), -0.172, z + 0.62 * r * sin(a)), 0.03, 'Coping', d=0.01)
    for a, ln, w in ((radians(60), 0.55 * r, 0.07), (radians(-20), 0.8 * r, 0.05)):
        b.bar((0, -0.18, z), (ln * cos(a), -0.18, z + ln * sin(a)), w, 'Black', d=0.015)
    b.cyl(0, 0, 0, 0.0001, 0.0001, 'Black', seg=3)


def clock_tower(b, z0, lod=False):
    """Square buff-brick tower, ~26 m: arch through the base, lancets, four dials, pinnacles, stepped spire."""
    hb, hs = 3.45, 3.0                  # half widths: base, shaft
    hc = 3.2                            # clock stage
    zb, zs0, zc0, zc1, zp = 6.8, 7.9, 14.8, 20.3, 22.2
    base = z0 - 1.5
    for a in (0, 90, 180, 270):
        with b.at(RZ(a)):
            thru = True                 # an arch on every face: the arcade walk and the promenade cross under the tower
            with b.at(T(-hb, -hb, 0)):
                if thru:
                    outl = b.wall(2 * hb, zb + 1.5, 0.9, 'Brick', z0=base, n=4 if lod else 8, grid=None if lod else G,
                                  openings=[(hb, 3.0, 3.2 + 1.5, 1.7, 'pointed')])
                    if not lod:
                        b.frame(outl[0][2:], -0.05, 0.2, 0.07, 'BrickLight', closed=False)
                        b.add([(hb - 1.7, -0.03, z0 + 4.95), (hb + 1.7, -0.03, z0 + 4.95), (hb + 1.7, -0.03, z0 + 5.95),
                               (hb - 1.7, -0.03, z0 + 5.95)], [(0, 1, 2, 3)], 'Marble')
                else:
                    b.rect((0, 0, base), (2 * hb, 0, 0), (0, 0, zb + 1.5), 'Brick', None if lod else G)
                    if not lod:
                        b.fill(arch_poly(hb, z0 + 0.3, 2.4, 2.6, 1.3, 6, 'pointed'), -0.02, 'BrickDark', tint=0.88)
                # dentil cornice and the battered set-back up to the shaft
                b.box(-0.08, -0.12, z0 + zb - 0.35, 2 * hb + 0.08, 0.0, z0 + zb, 'BrickLight')
                if not lod:
                    for k in range(14):
                        xx = 0.15 + (2 * hb - 0.3) * k / 14
                        b.box(xx, -0.08, z0 + zb - 0.6, xx + 0.22, 0.0, z0 + zb - 0.35, 'BrickLight', bottom=False)
            b.add([(-hb, -hb, z0 + zb), (hb, -hb, z0 + zb), (hs, -hs, z0 + zs0), (-hs, -hs, z0 + zs0)], [(0, 1, 2, 3)], 'Brick')
            # lower shaft with two lattice lancets, chequer band, fluted panel
            with b.at(T(-hs, -hs, 0)):
                W = 2 * hs
                if lod:
                    b.rect((0, 0, z0 + zs0), (W, 0, 0), (0, 0, zc0 - zs0), 'Brick')
                else:
                    outl = b.wall(W, zc0 - zs0, 0.35, 'Brick', z0=z0 + zs0, grid=G, n=5,
                                  windows=[(W / 2 - 0.9, 1.0, 0.8, 2.75, 0.4, 'round'), (W / 2 + 0.9, 1.0, 0.8, 2.75, 0.4, 'round')])
                    for o in outl:
                        b.fill(o, 0.2, 'Wood', tint=0.8)
                        b.frame(o, -0.03, 0.1, 0.05, 'BrickLight')
                        cx = sum(p[0] for p in o) / len(o)
                        for k in range(3):
                            b.box(cx - 0.3 + 0.3 * k - 0.015, 0.12, z0 + zs0 + 1.0, cx - 0.3 + 0.3 * k + 0.015, 0.18, z0 + zs0 + 3.8, 'Shade',
                                  bottom=False)
                    # chequerboard of open / closed bricks
                    for i in range(14):
                        for j in range(3):
                            if (i + j) % 2 == 0:
                                xx = W / 2 - 1.75 + 0.25 * i
                                zz = z0 + zs0 + 4.75 + 0.2 * j
                                b.add([(xx, -0.02, zz), (xx + 0.25, -0.02, zz), (xx + 0.25, -0.02, zz + 0.2), (xx, -0.02, zz + 0.2)],
                                      [(0, 1, 2, 3)], 'Lattice', jitter=False)
                    b.rect((W / 2 - 1.9, -0.03, z0 + zs0 + 5.75), (3.8, 0, 0), (0, 0, 0.6), 'BrickDark', (0.12, None), 0.92)
                    b.rect((W / 2 - 1.9, -0.03, z0 + zs0 + 0.2), (3.8, 0, 0), (0, 0, 0.45), 'BrickDark', (0.12, None), 0.92)
            # clock stage: cornice, corner pilasters, dial in a square panel
            b.box(-hc - 0.12, -hc - 0.12, z0 + zc0 - 0.35, hc + 0.12, -hc + 0.2, z0 + zc0, 'BrickLight')
            with b.at(T(-hc, -hc, 0)):
                W = 2 * hc
                b.rect((0, 0, z0 + zc0), (W, 0, 0), (0, 0, zc1 - zc0), 'Brick', None if lod else G)
                for xa in (0.0, W - 0.55):
                    b.box(xa, -0.1, z0 + zc0, xa + 0.55, 0.0, z0 + zc1, 'BrickLight', grid=None if lod else (None, 0.6), bottom=False)
                if not lod:
                    b.frame([(W / 2 + 2.0, z0 + zc0 + 0.75), (W / 2 + 2.0, z0 + zc1 - 0.6), (W / 2 - 2.0, z0 + zc1 - 0.6), (W / 2 - 2.0, z0 + zc0 + 0.75),
                             (W / 2 + 2.0, z0 + zc0 + 0.75)], -0.04, 0.12, 0.05, 'BrickLight', closed=False)
                with b.at(T(W / 2, 0, 0)):
                    clock_face(b, z0 + (zc0 + zc1) / 2 + 0.05, lod=lod)
            # crown: cornice, parapet with four small blind arches, corner pinnacle
            b.box(-hc - 0.22, -hc - 0.22, z0 + zc1 - 0.1, hc + 0.22, -hc + 0.3, z0 + zc1 + 0.35, 'BrickLight')
            with b.at(T(-hc + 0.2, -hc + 0.2, 0)):
                W = 2 * hc - 0.4
                b.rect((0, 0, z0 + zc1 + 0.35), (W, 0, 0), (0, 0, zp - zc1 - 0.35), 'Brick')
                if not lod:
                    for k in range(4):
                        b.fill(arch_poly(W * (k + 0.5) / 4, z0 + zc1 + 0.6, 0.75, 0.55, 0.38, 5, 'round'), -0.02, 'BrickDark', tint=0.75)
            with b.at(T(-hc + 0.1, -hc + 0.1, z0 + zc1 + 0.35)):
                b.box(-0.42, -0.42, 0.0, 0.42, 0.42, 2.0, 'BrickLight', grid=None if lod else (None, 0.5), bottom=False)
                b.lathe([(0.62, 2.0), (0.62, 2.15), (0.5, 2.15), (0.0, 3.1)], 4, 'BrickLight', smooth=False, rot=pi / 4)
    # stepped pyramidal spire with a gabled dormer on each face
    zr = z0 + zp - 0.4
    steps = 3 if lod else 9
    hsq = hc - 0.55
    for k in range(steps):
        r0 = hsq * (1 - k / steps)
        r1 = hsq * (1 - (k + 1) / steps)
        za, zc_ = zr + 4.0 * k / steps, zr + 4.0 * (k + 1) / steps
        b.loft([[(-r0, -r0, za), (r0, -r0, za), (r0, r0, za), (-r0, r0, za)],
                [(-r1 - 0.0, -r1, zc_), (r1, -r1, zc_), (r1, r1, zc_), (-r1, r1, zc_)]], 'Brick', cap1=(k == steps - 1))
        if not lod:
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):       # crow steps on the hips
                b.box(sx * r0 - 0.16, sy * r0 - 0.16, za, sx * r0 + 0.16, sy * r0 + 0.16, za + 0.32, 'BrickLight', bottom=False)
    b.lathe([(0.1, zr + 4.0), (0.05, zr + 4.5), (0.14, zr + 4.65), (0.0, zr + 5.0)], 6, 'Iron')
    if not lod:
        for a in (0, 90, 180, 270):
            with b.at(RZ(a), T(0, -hsq * 0.72, zr + 0.55)):
                b.box(-0.6, -0.25, 0.0, 0.6, 0.9, 1.45, 'BrickLight', bottom=False)
                b.add([(-0.7, -0.3, 1.45), (0.7, -0.3, 1.45), (0.0, -0.3, 2.2)], [(0, 1, 2)], 'BrickLight')
                b.add([(-0.7, -0.3, 1.45), (0.0, -0.3, 2.2), (0.0, 1.2, 2.2), (-0.7, 1.2, 1.45)], [(0, 1, 2, 3)], 'Brick')
                b.add([(0.7, -0.3, 1.45), (0.7, 1.2, 1.45), (0.0, 1.2, 2.2), (0.0, -0.3, 2.2)], [(0, 1, 2, 3)], 'Brick')
                b.fill(arch_poly(0, 0.25, 0.5, 0.7, 0.4, 4, 'pointed'), -0.26, 'Shade')


# ------------------------------------------------------------------------------ arcade

def x_motif(b, cx, z, s=0.55):
    for sx in (-1, 1):
        b.bar((cx - s * sx, -0.02, z - s), (cx + s * sx, -0.02, z + s), 0.14, 'Lattice', d=0.02)


def lamp_post(b, heads=5):
    """Ornate black cast-iron post with a ring of lanterns."""
    b.lathe([(0.26, 0.0), (0.26, 0.35), (0.14, 0.6), (0.1, 1.5), (0.13, 1.6), (0.07, 1.8), (0.06, 4.6), (0.12, 4.7), (0.06, 4.85)], 8, 'Iron')
    for k in range(heads - 1):
        a = 2 * pi * k / (heads - 1)
        p = (0.75 * cos(a), 0.75 * sin(a))
        b.tube([(0, 0, 4.2), (p[0] * 0.5, p[1] * 0.5, 4.75), (p[0], p[1], 4.55)], 0.028, 'Iron', seg=4)
        with b.at(T(p[0], p[1], 4.55)):
            b.lathe([(0.06, 0.0), (0.15, 0.06), (0.13, 0.38), (0.17, 0.4), (0.02, 0.58)], 6, 'Iron', smooth=False)
            b.lathe([(0.11, 0.08), (0.1, 0.36)], 6, 'Lamp', smooth=False)
    with b.at(T(0, 0, 4.85)):
        b.lathe([(0.07, 0.0), (0.18, 0.08), (0.16, 0.46), (0.2, 0.48), (0.02, 0.7)], 6, 'Iron', smooth=False)
        b.lathe([(0.135, 0.1), (0.125, 0.44)], 6, 'Lamp', smooth=False)


def arcade(b, lod=False, c=None):
    """Two-storey brick arcade along the east promenade, local x from A to B, front (-Y) towards the park."""
    L = hypot(ARC_B[0] - ARC_A[0], ARC_B[1] - ARC_A[1])
    ang = degrees(atan2(ARC_B[1] - ARC_A[1], ARC_B[0] - ARC_A[0]))
    nb = round(L / 4.05)
    bay = L / nb
    h1, h2 = 5.2, 8.6
    depth, body = 4.2, 6.0          # the baked buildings behind start 6.2 m from the park-side face
    with b.at(T(ARC_A[0], ARC_A[1], 0), RZ(ang)):
        M = b.M.copy()
        # one floor level for the whole arcade (highest ground along it), so bays meet without seams
        z_arc = max(terrain(*(M @ Vector((bay * (j + 0.5), 2.0, 0))).to_2d()) for j in range(nb)) + 0.12
        k = 0
        while k < nb:
            # the two baked streets from the east run through the arcade 32 m and 102 m along it: the tall portals stand
            # over them and are open right through (they stood two bays off, and the streets ended at a shop wall)
            portal = k in (7, 24) and k + 1 < nb
            n = 2 if portal else 1
            x0, w = bay * k, bay * n
            z0 = z_arc
            base = z0 - 1.8
            hh = h2 + (2.6 if portal else 0.0)
            with b.at(T(x0, 0, 0)):
                if portal:
                    outl = b.wall(w, hh + 1.8, 0.75, 'Brick', z0=base, n=4 if lod else 8, grid=None if lod else G,
                                  openings=[(w / 2, 6.6, 5.4 + 1.8, 2.6, 'pointed')])      # 6.6 m: the 5 m street and its kerbs
                    if not lod:
                        b.frame(outl[0][2:], -0.05, 0.22, 0.07, 'BrickLight', closed=False)
                        b.frame([(w - 0.5, z0), (w - 0.5, z0 + hh - 0.5), (0.5, z0 + hh - 0.5), (0.5, z0)], -0.06, 0.3, 0.08, 'BrickLight', closed=False)
                        for sx in (1.6, w - 1.6):
                            x_motif(b, sx, z0 + hh - 1.6, 0.5)
                else:
                    wins = [] if lod else [(w / 2, h1 + 1.8 + 1.0, 0.8, 0.9, 0.0, 'rect')]
                    outl = b.wall(w, hh + 1.8, 0.75, 'Brick', z0=base, n=4 if lod else 7, grid=None if lod else G, windows=wins,
                                  openings=[(w / 2, 3.0, 3.0 + 1.8, 1.55, 'pointed')])
                    if not lod:
                        b.frame(outl[0][2:], -0.04, 0.15, 0.05, 'BrickLight', closed=False)
                        b.fill(outl[1], 0.5, 'Pane')
                        if k % 2 == 0:
                            x_motif(b, w / 2 - 1.25, z0 + h2 - 0.95, 0.42)
                            x_motif(b, w / 2 + 1.25, z0 + h2 - 0.95, 0.42)
                # string course, parapet cornice
                b.box(0, -0.08, z0 + h1 + 0.25, w, 0.0, z0 + h1 + 0.5, 'BrickLight')
                b.box(-0.02, -0.12, z0 + hh - 0.28, w + 0.02, 0.0, z0 + hh, 'BrickLight')
                # gallery: floor, ceiling, shopfront wall; body of the building behind
                if not portal:                 # the street keeps its own surface through a portal
                    b.rect((0, 0.75, z0 - 0.05), (w, 0, 0), (0, depth - 0.75, 0), 'Paving')
                b.rect((0, body if portal else depth, z0 + h1 + 0.2), (w, 0, 0), (0, 0.75 - (body if portal else depth), 0), 'BrickDark', None, 0.8)
                if portal:
                    for xs, sg in ((0.0, 1), (w, -1)):         # passage walls through the body, facing the street
                        b.rect((xs, depth if sg > 0 else body, base), (0, sg * (body - depth), 0), (0, 0, h1 + 0.2 + 1.8), 'BrickDark', None, 0.9)
                # shopfront wall at the back of the gallery: a lit shop niche or a roller shutter in every bay (the flat
                # dark fill that stood for the shops read as a row of black holes through the arches)
                with b.at(T(0, depth, 0)):
                    for h_ in range(0 if portal else n):
                        with b.at(T(bay * h_, 0, 0)):
                            shop_bay(b, bay, base, z0 + h1 + 0.2, z0, k + h_, bay - 1.1, 3.4, mat='BrickDark', shut=(k + h_) % 5 == 3, flat=lod)
                if not lod and not portal:
                    b.box(0.3, depth - 0.12, z0 + 3.6, w - 0.3, depth, z0 + 4.2, 'Wood')
                b.rect((0, 0.0, z0 + hh), (w, 0, 0), (0, body, 0), 'Roof')
                if portal:
                    b.rect((w, body, z0 + h1 + 0.2), (-w, 0, 0), (0, 0, hh - h1 - 0.2), 'Brick', None if lod else (None, 2.4))
                else:
                    b.rect((w, body, base), (-w, 0, 0), (0, 0, hh + 1.8), 'Brick', None if lod else (None, 2.4))
                if k == 0:
                    b.rect((0, body, base), (0, -body, 0), (0, 0, hh + 1.8), 'Brick', None if lod else G)
                if k + n >= nb:
                    b.rect((w, 0, base), (0, body, 0), (0, 0, hh + 1.8), 'Brick', None if lod else G)
                if portal:
                    b.rect((0, body, z0 + h2), (0, -body, 0), (0, 0, hh - h2), 'Brick')
                    b.rect((w, 0, z0 + h2), (0, body, 0), (0, 0, hh - h2), 'Brick')
                if c is not None:
                    pw = 0.5 if not portal else (w - 6.6) / 2 - 0.02      # as wide as the drawn pier (0.4 let one clip its edge)
                    for xa in (0.0, w - pw):
                        c.stack.append(b.M.copy())
                        c.box(xa, 0.0, base, xa + pw, 0.75, z0 + 4.0, None, bottom=False)
                        c.stack.pop()
                    for end, xe in ((k == 0, 0.0), (k + n >= nb, w - 0.15)):      # the end walls (one walked in through them)
                        if end:
                            c.stack.append(b.M.copy())
                            c.box(xe, 0.0, base, xe + 0.15, body, z0 + hh, None, bottom=False)
                            c.stack.pop()
                    if not portal:                 # a portal is open through: the bays beside it wall the passage
                        c.stack.append(b.M.copy())
                        c.box(0, depth, base, w, body, z0 + hh, None, bottom=False)
                        c.box(0, 0.0, z0 - 0.3, w, depth, z0 - 0.02, None, bottom=False)
                        c.stack.pop()
            k += n
        # lamp posts along the front of the arcade
        if not lod:
            for j in range(1, nb, 4):
                q = M @ Vector((bay * j, -2.4, 0))
                with b.at(T(bay * j, -2.4, terrain(q.x, q.y))):
                    lamp_post(b, 5)
    # The baked house behind the south end shares its west wall line with the baked arcade hull, so that wall went with
    # the hull (landmarkModels.ts drops every baked triangle on the hull's outline): its cornice and a roof tank hung in
    # the sky right of the arcade's end. A plain wall stands in for it, from the arcade's back corner along that line.
    dx, dy = (ARC_B[0] - ARC_A[0]) / L, (ARC_B[1] - ARC_A[1]) / L
    run = [(ARC_B[0] - dy * body, ARC_B[1] + dx * body), (52.9, -19.0), (56.2, -26.6)]      # site sheet: house outline, roof -5.27
    zb = min(terrain(*p) for p in run) - 1.8
    for a, e in zip(run, run[1:]):
        q = [(a[0], a[1], zb), (e[0], e[1], zb), (e[0], e[1], -5.0), (a[0], a[1], -5.0)]
        b.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Brick')
        if c is not None:
            c.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def khanaqa(b, lod=False):
    """Behind the arcade: the Khanaqa mosque's white ribbed dome on a drum and its buff minaret."""
    z0 = terrain(*DOME)
    with b.at(T(DOME[0], DOME[1], 0)):
        b.lathe([(5.4, z0 - 1.5), (5.4, z0 + 9.0), (5.7, z0 + 9.2), (5.7, z0 + 9.7), (5.0, z0 + 9.7)], 8 if lod else 16, 'Buff', smooth=False)
        with b.at(T(0, 0, z0 + 9.7)):
            b.lathe([(5.0, 0.0), (5.0, 1.6)], 10 if lod else 24, 'DomeWhite')
            with b.at(T(0, 0, 1.6)):
                b.lathe(dome_prof(5.0, 5.2, 'pointed', 5 if lod else 10), 10 if lod else 24, 'DomeWhite')
                if not lod:
                    for k in range(24):
                        a = 2 * pi * k / 24
                        b.tube([((r + 0.04) * cos(a), (r + 0.04) * sin(a), zz) for r, zz in dome_prof(5.0, 5.2, 'pointed', 8)[:-1]], 0.07,
                               'Coping', seg=3, caps=False)
                b.lathe([(0.12, 5.1), (0.06, 5.8), (0.2, 6.0), (0.0, 6.6)], 6, 'Iron')
    z0 = terrain(*MINARET)
    seg = 8 if lod else 16
    with b.at(T(MINARET[0], MINARET[1], 0)):
        b.lathe([(1.85, z0 - 1.5), (1.85, z0 + 3.0), (1.65, z0 + 3.3), (1.45, z0 + 21.0)], seg, 'Buff')
        b.lathe([(1.45, z0 + 21.0), (1.7, z0 + 21.5), (2.15, z0 + 22.0), (2.15, z0 + 22.2), (1.4, z0 + 22.2)], seg, 'BrickLight', smooth=False)
        if not lod:
            for k in range(16):
                a = 2 * pi * k / 16
                b.box(2.08 * cos(a) - 0.03, 2.08 * sin(a) - 0.03, z0 + 22.2, 2.08 * cos(a) + 0.03, 2.08 * sin(a) + 0.03, z0 + 23.2, 'BrickLight',
                      bottom=False)
            b.lathe([(2.12, z0 + 23.15), (2.12, z0 + 23.25), (2.02, z0 + 23.25), (2.02, z0 + 23.15)], 16, 'BrickLight', smooth=False)
            for zz in (8.0, 14.0, 19.0):
                b.lathe([(1.72 - 0.019 * (zz - 3.3), z0 + zz), (1.78 - 0.019 * (zz - 3.3), z0 + zz + 0.1), (1.78 - 0.019 * (zz - 3.3), z0 + zz + 0.4),
                         (1.7 - 0.019 * (zz - 3.3), z0 + zz + 0.5)], seg, 'BrickLight')
        b.lathe([(1.2, z0 + 22.2), (1.15, z0 + 26.5), (1.3, z0 + 26.7), (1.3, z0 + 27.0), (1.0, z0 + 27.0)], seg, 'Buff')
        b.lathe([(1.0, z0 + 27.0), (0.95, z0 + 27.8), (0.6, z0 + 28.7), (0.15, z0 + 29.2), (0.06, z0 + 29.9), (0.0, z0 + 30.1)], seg, 'DomeWhite')


# -------------------------------------------------------------------------------- pools

def pool(b, outline, c=None, lod=False, islands=()):
    """Raised basin following a 2D outline: level coping, water, floor; walls run into the ground."""
    zs = [terrain(x, y) for x, y in outline]
    rim = max(zs) + 0.45
    low = min(zs) - 0.8
    inner = offset_closed(ccw(outline), -0.5)
    b.prism(outline, low, rim, 'Coping', cap=False)
    b.cap(ccw(outline), rim, 'Coping', holes=[inner])
    b.loft([[(x, y, rim) for x, y in ccw(inner)][::-1], [(x, y, rim - 0.22) for x, y in ccw(inner)][::-1]], 'PoolFloor')
    b.cap(inner, rim - 0.22, 'Water', holes=[ccw(i) for i in islands])
    for isl in islands:
        b.prism(isl, rim - 0.5, rim + 0.05, 'Coping', top='Paving')
    if c is not None:
        c.prism(outline, low, rim, None)
    return rim


def railing(b, outline, rim, gaps=(), lod=False, c=None):
    """Low white railing on the pool coping (photos 03, 04): three-face posts every 2.5 m, a two-sided top rail and a
    mid rail. It is solid (`c`): the basin's collider is level with the coping, so without it one stepped over the
    rail, walked on the water and through the jets."""
    if lod:
        return
    ring = resample_closed(ccw(outline), 2.5)[0]
    for a, e in zip(ring, ring[1:] + ring[:1]):
        if any(hypot((a[0] + e[0]) / 2 - g[0], (a[1] + e[1]) / 2 - g[1]) < 2.6 for g in gaps):
            continue                                       # the bridge lands here
        b.cyl(a[0], a[1], rim, 0.04, 0.85, 'RailWhite', seg=3, caps=False)
        for zr in (0.8, 0.4):
            b.add([(a[0], a[1], rim + zr), (e[0], e[1], rim + zr), (e[0], e[1], rim + zr + 0.08), (a[0], a[1], rim + zr + 0.08)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], 'RailWhite', jitter=False)
        if c is not None:
            c.add([(a[0], a[1], rim - 0.1), (e[0], e[1], rim - 0.1), (e[0], e[1], rim + 0.88), (a[0], a[1], rim + 0.88)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def stalls(b, lod=False):
    """Vendor umbrellas along the east promenade (photos 04-07); plain colours, no names."""
    L = hypot(ARC_B[0] - ARC_A[0], ARC_B[1] - ARC_A[1])
    cols = ('UmbRed', 'UmbBlue', 'UmbWhite', 'UmbRed', 'UmbBlue')
    with b.at(T(ARC_A[0], ARC_A[1], 0), RZ(degrees(atan2(ARC_B[1] - ARC_A[1], ARC_B[0] - ARC_A[0])))):
        M = b.M.copy()
        Mi = M.inverted()
        walks_local = [Mi @ Vector((p[0], p[1], 0)) for w in SITE['baked']['walks'] for p in edrive._resample(w['points'], 0.25)]
        for k in range(int((L - 6.0) / 6.0)):
            x = 5.0 + 6.0 * k + (1.5 if k % 2 else 0.0)
            q = M @ Vector((x, -4.6, 0))
            with b.at(T(x, -4.6, terrain(q.x, q.y))):
                b.lathe([(1.5, 2.2), (0.0, 2.75)], 4 if lod else 8, cols[k % 5], smooth=False, rot=pi / 8)
                if not lod:
                    b.cyl(0, 0, 0, 0.03, 2.2, 'Steel', seg=3, caps=False)
                    b.box(-0.6, -0.4, 0.75, 0.6, 0.4, 0.85, 'Wood')
            if not lod and k % 2:                       # a bench in every other gap, facing the pools
                xb = x + 3.0
                q = M @ Vector((xb, -4.6, 0))
                if any(abs(l.x - xb) < 1.0 and abs(l.y + 4.6) < 0.35 for l in walks_local):
                    continue                            # not across a footway that meets the promenade
                with b.at(T(xb, -4.6, terrain(q.x, q.y))):
                    b.box(-0.9, -0.25, 0.0, 0.9, 0.25, 0.45, 'Wood', bottom=False)
                    b.box(-0.9, 0.2, 0.45, 0.9, 0.3, 0.85, 'Wood')


def jets(b, pts, base, rng, lod=False):
    for x, y, h in pts:
        if lod:
            b.cyl(x, y, base, 0.14, h, 'Jet', seg=4, r1=0.05, caps=False)
            continue
        with b.at(T(x, y, base)):
            b.lathe([(0.1, 0.0), (0.07, h * 0.6), (0.11, h * 0.86), (0.2, h * 0.97), (0.0, h)], 6, 'Jet')
            b.lathe([(0.3, 0.0), (0.14, 0.12), (0.0, 0.16)], 6, 'Jet')


def build_water(b, c=None, lod=False):
    rng = random.Random(5)
    # north pool: lobed outline traced from the orthophoto
    # (north tip and east bulge pulled in 3 m after the 2025 orthophoto check)
    north = [px(i, j) for i, j in ((190, 147), (235, 140), (285, 162), (298, 190), (302, 235), (276, 270), (262, 300), (256, 340), (250, 385),
                                   (238, 385), (225, 345), (205, 310), (180, 275), (158, 240), (150, 205), (160, 165))]
    north = smooth_closed(north, 1 if lod else 2)
    isl = [circle_pts(5.0, 8 if lod else 16, cx=px(255, 178)[0], cy=px(255, 178)[1]), circle_pts(4.6, 8 if lod else 16, cx=px(205, 243)[0], cy=px(205, 243)[1])]
    rim = pool(b, north, c, lod, isl)
    a0, a1 = px(193, 145), px(279, 281)
    railing(b, offset_closed(ccw(north), -0.2), rim, (a0, a1), lod, c)
    jets(b, [(px(i, j)[0], px(i, j)[1], h) for i, j, h in ((255, 178, 7.5), (205, 243, 7.5), (232, 205, 4.5), (275, 215, 3.5), (185, 200, 3.5),
                                                              (230, 290, 5.0), (245, 330, 3.5), (215, 165, 3.0), (280, 184, 3.0), (175, 235, 3.0),
                                                              (240, 250, 4.0), (250, 365, 2.5))], rim - 0.22, rng, lod)
    # the straight light-blue footbridge on the park axis, rail posts
    Lb = hypot(a1[0] - a0[0], a1[1] - a0[1])
    with b.at(T(a0[0], a0[1], 0), RZ(degrees(atan2(a1[1] - a0[1], a1[0] - a0[0])))):
        b.box(-1.0, -1.6, rim - 0.1, Lb + 1.0, 1.6, rim + 0.22, 'BridgeBlue')
        if c is not None:
            c.stack.append(b.M.copy())
            c.box(-1.0, -1.6, rim - 0.1, Lb + 1.0, 1.6, rim + 0.22, None)
            for sy in (-1.6, 1.5):
                c.box(0.0, sy, rim + 0.22, Lb, sy + 0.1, rim + 1.3, None, bottom=False)
            c.stack.pop()
        for sy in (-1.55, 1.55):
            if not lod:
                for k in range(int(Lb / 2.0) + 1):
                    xx = min(Lb, 2.0 * k)
                    b.box(xx - 0.03, sy - 0.03, rim + 0.22, xx + 0.03, sy + 0.03, rim + 1.27, 'Steel', bottom=False)
            b.box(0.0, sy - 0.03, rim + 1.22, Lb, sy + 0.03, rim + 1.3, 'Steel')
            b.add([(0.0, sy, rim + 0.3), (Lb, sy, rim + 0.3), (Lb, sy, rim + 1.15), (0.0, sy, rim + 1.15)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'BridgeBlue',
                  tint=1.15)
        # rows of jets flanking the bridge (photos 06, 07, 24): local frame, so place in world after
        Mb = b.M.copy()
    row = []
    inner = offset_closed(ccw(north), -1.0)
    for sy in (-3.4, 3.4):
        for k in range(1, int(Lb / 3.5)):
            q = Mb @ Vector((3.5 * k, sy, 0))
            if point_in_poly(q.x, q.y, inner) and all(hypot(q.x - i[0], q.y - i[1]) > 5.8 for i in (px(255, 178), px(205, 243))):
                row.append((q.x, q.y, 2.2 + 1.2 * (k % 2)))
    jets(b, row, rim - 0.22, rng, lod)
    # star fountain: eight-pointed basin with a central tier
    sc = (5.5, 10.0)                                   # 20 m across at this spot on the 2025 orthophoto (it was 14.8 m, 5.6 m further north)
    star = [(sc[0] + (10.0 if k % 2 == 0 else 7.3) * cos(2 * pi * k / 16), sc[1] + (10.0 if k % 2 == 0 else 7.3) * sin(2 * pi * k / 16)) for k in range(16)]
    rim2 = pool(b, star, c, lod, [circle_pts(2.2, 8, cx=sc[0], cy=sc[1])])
    railing(b, offset_closed(ccw(star), -0.2), rim2, (), lod, c)
    b.cyl(sc[0], sc[1], rim2, 1.2, 1.3, 'Coping', seg=8, smooth=False)
    if c is not None:
        c.cyl(sc[0], sc[1], rim2 - 0.1, 1.2, 1.4, None, seg=8, smooth=False)
    jets(b, [(sc[0], sc[1], 6.0 + 1.3)] + [(sc[0] + 4.9 * cos(2 * pi * k / 8), sc[1] + 4.9 * sin(2 * pi * k / 8), 2.6) for k in range(8)], rim2 - 0.22, rng, lod)
    # south round pool with a cross-shaped island
    pc = px(392, 562)
    south = circle_pts(15.0, 16 if lod else 36, cx=pc[0], cy=pc[1])
    ca, sa = cos(radians(90 - AXIS)), sin(radians(90 - AXIS))

    def rot(u, v):
        return (pc[0] + u * ca - v * sa, pc[1] + u * sa + v * ca)
    cross = [rot(u, v) for u, v in ((-4.8, -1.6), (-1.6, -1.6), (-1.6, -4.8), (1.6, -4.8), (1.6, -1.6), (4.8, -1.6), (4.8, 1.6), (1.6, 1.6),
                                    (1.6, 4.8), (-1.6, 4.8), (-1.6, 1.6), (-4.8, 1.6))]
    rim3 = pool(b, south, c, lod, [cross])
    railing(b, offset_closed(ccw(south), -0.2), rim3, (), lod, c)
    jets(b, [(rot(u, v)[0], rot(u, v)[1], h) for u, v, h in ((0, 0, 6.5), (9.5, 0, 3.5), (-9.5, 0, 3.5), (0, 9.5, 3.5), (0, -9.5, 3.5), (6.7, 6.7, 2.5),
                                                               (-6.7, 6.7, 2.5), (6.7, -6.7, 2.5), (-6.7, -6.7, 2.5))], rim3 - 0.22, rng, lod)
    # lamp posts round the pools
    if not lod:
        for i, j in ((140, 250), (175, 330), (215, 395), (290, 120), (330, 200), (300, 300), (285, 420), (365, 440), (330, 480), (455, 500), (320, 600),
                     (460, 610), (392, 650)):
            p = px(i, j)
            with b.at(T(p[0], p[1], terrain(*p))):
                lamp_post(b, 5)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=2)
        cc = None if lod else c
        build_water(b, cc, lod)
        arcade(b, lod, cc)
        stalls(b, lod)
        khanaqa(b, lod)
        with b.at(T(CLOCK[0], CLOCK[1], 0), RZ(90 - AXIS + 90)):
            clock_tower(b, terrain(*CLOCK) + 0.1, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=4.0, rays=12, strength=0.5)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    # collider: tower piers (passage open along the promenade), dome drum, minaret
    with c.at(T(CLOCK[0], CLOCK[1], 0), RZ(90 - AXIS + 90)):
        z0 = terrain(*CLOCK)
        for sx in (-1, 1):
            for sy in (-1, 1):
                c.box(min(sx * 3.45, sx * 1.6), min(sy * 3.45, sy * 1.6), z0 - 1.5, max(sx * 3.45, sx * 1.6), max(sy * 3.45, sy * 1.6), z0 + 20.0,
                      None, bottom=False)
    c.cyl(DOME[0], DOME[1], terrain(*DOME) - 1.5, 5.4, 11.0, None, seg=16, smooth=False)
    c.cyl(MINARET[0], MINARET[1], terrain(*MINARET) - 1.5, 1.85, 10.0, None, seg=12, smooth=False)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/shar_park.json (world x 143.44, z 123.64), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                revision=5,
                notes=['Revision 5: pool railings, arcade end walls and the star fountain tier are solid; shop counters inside their niches. Revision 3: white railings on the pool copings, rows of jets beside the footbridge, vendor umbrellas on the east promenade, '
                       'low hedges round the lawn beds (site plan).', 'Revision 2: arcade 6 m deep (was 9.5), one floor level along the arcade (no ceiling seams).', 'Replaces the guessed `clock_tower` override: the tower now stands at the OSM clock node (Blender 52.6, -36.3).',
                       'Hide baked roofs under: the park polygon, the east arcade strip (ARC_A..ARC_B, 9.5 m deep to the east), the clock tower, '
                       'the Khanaqa dome (49.3, 19.0, r 5.4) and minaret (35.8, 23.7).',
                       'Lawns/paths stay terrain. Baked footways cross the pools (older park layout in OSM) - crowd routes there need a look.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
