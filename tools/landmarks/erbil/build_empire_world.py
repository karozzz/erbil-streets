"""Empire Business Towers (Empire World), Erbil — built in live Blender from refs/empire-world (30 photos + aerials).

Absolute world heights (groundY 0) in the group frame of sites/empire_world.json. Five green-glass towers:
EBT1 in the middle (27 floors, 117 m shaft + stone drum and green cone dome), a deep slab with lens-shaped broad
faces carrying a bay of stone fins, lower end wings with stone edge strips and a set-back glass head; and four
identical 23-floor arc towers on a circle round it, each a curved slab with a taller finned bay on the street side.
Layout: everything is centred on the baked ring roads (their fitted centre is 7.6 m north of the OSM outline of
EBT1); the four arc towers sit at bearings 69 / 159 / 249 / 339 deg, 68-87 m out. No lettering, no logo graphics.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'empire_world'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/empire_world.json'))
_TR = SITE['terrain']
CR = (108.5, -180.5)              # centre of the complex = centre of the baked ring roads (Blender XY)
AXIS = 24.15                      # bearing of the north gap / long axis of EBT1
ARC = (69.15, 159.15, 249.15, 339.15)
RIN, ROUT, SPAN, BAY = 68.25, 86.75, 19.0, 8.2
H_WING, H_BAY = 94.0, 100.0       # arc towers: glass wings, finned bay
E_WING, E_BAY, E_HEAD = 93.2, 101.6, 115.2   # EBT1: end wings, fin bay, roof of the head

PAL = {
    'GlassEW': dict(colour='#2f665e', jitter=0.10),
    'GlassEWSp': dict(colour='#234a45', jitter=0.05),
    'GlassLobby': dict(colour='#1f3338'),
    'StoneW': dict(colour='#c8c4b8', jitter=0.035, noise=0.04, detail='stone'),
    'StoneShade': dict(colour='#a9a59a', jitter=0.03),
    'Bronze': dict(colour='#8a6a45', rough=0.4, jitter=0.04),
    'Copper': dict(colour='#4f8a86', rough=0.55, jitter=0.03),
    'CopperRib': dict(colour='#3f7672', rough=0.5),
    'RoofEW': dict(colour='#74777a', jitter=0.03),
    'Plant': dict(colour='#9a9da0', rough=0.6, jitter=0.04),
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


def world(bearing, x, y):
    """Local point of a frame whose +Y points along `bearing` from CR -> Blender XY."""
    a = radians(bearing)
    return (CR[0] + x * cos(a) + y * sin(a), CR[1] - x * sin(a) + y * cos(a))


def ground(bearing, pts):
    zs = [terrain(*world(bearing, x, y)) for x, y in pts]
    return max(zs) + 0.05, min(zs) - 1.5


def pol(phi, r):
    """Arc-tower frame (+Y = radial through the tower's middle): point at angle phi (deg, clockwise) and radius r."""
    return (r * sin(radians(phi)), r * cos(radians(phi)))


def facet(b, fa, fb, zs, lod=False, lobby=True, split=2, bronze_above=None):
    """Curtain wall between two plan points (functions of z, so walls may lean); the normal points to the right of
    a -> b. zs = floor levels: a dark spandrel strip and `split` panes of glass per floor."""
    def q(za, zb, mat, k0=0.0, k1=1.0):
        (xa, ya), (xb, yb), (xc, yc), (xd, yd) = fa(za), fb(za), fb(zb), fa(zb)
        v = [(xa + (xb - xa) * k0, ya + (yb - ya) * k0, za), (xa + (xb - xa) * k1, ya + (yb - ya) * k1, za),
             (xd + (xc - xd) * k1, yd + (yc - yd) * k1, zb), (xd + (xc - xd) * k0, yd + (yc - yd) * k0, zb)]
        b.add(v, [(0, 1, 2, 3)], mat)
    if lod:
        n = max(1, round((zs[-1] - zs[0]) / 30.0))
        for k in range(n):
            q(zs[0] + (zs[-1] - zs[0]) * k / n, zs[0] + (zs[-1] - zs[0]) * (k + 1) / n,
              'Bronze' if bronze_above is not None and zs[0] >= bronze_above else 'GlassEW')
        return
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        if i == 0 and lobby:
            q(za, zb, 'GlassLobby')
        elif bronze_above is not None and za >= bronze_above - 0.01:
            q(za, zb, 'Bronze')
        else:
            zm = min(za + 0.9, zb)
            q(za, zm, 'GlassEWSp')
            for k in range(split):
                q(zm, zb, 'GlassEW', k / split, (k + 1) / split)


def const(p):
    return lambda z: p


def levels(z0, zb, lobby, top, n):
    return [zb, z0 + lobby] + [z0 + lobby + (top - lobby) * k / n for k in range(1, n + 1)]


# ---------------------------------------------------------------------------------------------- arc towers
def arc_tower(b, c, bearing, lod=False):
    """One of the four outer towers, in its own frame (+Y radial through the middle, +X clockwise)."""
    foot = [pol(p, r) for p in (-SPAN, 0, SPAN) for r in (RIN, ROUT)]
    z0, zb = ground(bearing, foot)
    nw, nc = (2, 3) if lod else (5, 9)
    wing = [SPAN - (SPAN - BAY) * k / nw for k in range(nw + 1)]          # SPAN .. BAY
    cen = [BAY - 2 * BAY * k / nc for k in range(nc + 1)]                 # BAY .. -BAY
    zs_w = levels(z0, zb, 7.5, H_WING, 21)
    ro = ROUT + 0.8                                                       # the finned bay stands 0.8 m proud

    def crown(phi):
        return z0 + H_BAY - 1.4 * (phi / BAY) ** 2

    # street side (outer arc, anticlockwise so the normal points away from the centre) and the inner arc
    for a0, a1 in zip(wing, wing[1:]):
        for s in (1, -1):
            pa, pb = (pol(a0, ROUT), pol(a1, ROUT)) if s > 0 else (pol(-a1, ROUT), pol(-a0, ROUT))
            facet(b, const(pa), const(pb), zs_w, lod)
            qa, qb = (pol(a1, RIN), pol(a0, RIN)) if s > 0 else (pol(-a0, RIN), pol(-a1, RIN))
            facet(b, const(qa), const(qb), zs_w, lod)
    for i, (a0, a1) in enumerate(zip(cen, cen[1:])):
        top = min(crown(a0), crown(a1)) - 0.5
        zs_c = zs_w + [z0 + H_WING + 3.0, top]
        facet(b, const(pol(a0, ro)), const(pol(a1, ro)), zs_c, lod, bronze_above=z0 + H_WING)
        core = (not lod and i == 6) or (lod and i == 2)
        if core:
            (xa, ya), (xb, yb) = pol(a1, RIN), pol(a0, RIN)
            b.add([(xa, ya, zb), (xb, yb, zb), (xb, yb, z0 + H_BAY - 0.5), (xa, ya, z0 + H_BAY - 0.5)], [(0, 1, 2, 3)], 'Bronze')
        else:
            facet(b, const(pol(a1, RIN)), const(pol(a0, RIN)), zs_w + [z0 + H_WING + 3.0, z0 + H_BAY - 0.5], lod)
    # ends, steps between the bay and the wings, sides of the bay above the wing roofs
    nr = 1 if lod else 6
    rs = [RIN + (ROUT - RIN) * k / nr for k in range(nr + 1)]
    for r0, r1 in zip(rs, rs[1:]):
        facet(b, const(pol(SPAN, r0)), const(pol(SPAN, r1)), zs_w, lod)
        facet(b, const(pol(-SPAN, r1)), const(pol(-SPAN, r0)), zs_w, lod)
    for s in (1, -1):
        pa, pb = pol(s * BAY, ROUT), pol(s * BAY, ro)
        v = [(pa[0], pa[1], zb), (pb[0], pb[1], zb), (pb[0], pb[1], z0 + H_BAY - 0.5), (pa[0], pa[1], z0 + H_BAY - 0.5)]
        b.add(v if s > 0 else v[::-1], [(0, 1, 2, 3)], 'StoneW')
        qa, qb = pol(s * BAY, RIN), pol(s * BAY, ROUT)
        v = [(qa[0], qa[1], z0 + H_WING), (qb[0], qb[1], z0 + H_WING), (qb[0], qb[1], z0 + H_BAY - 0.5), (qa[0], qa[1], z0 + H_BAY - 0.5)]
        b.add(v if s > 0 else v[::-1], [(0, 1, 2, 3)], 'GlassEWSp')
    # roofs
    for s in (1, -1):
        ring = [pol(s * a, ROUT) for a in wing] + [pol(s * a, RIN) for a in reversed(wing)]
        b.cap(ring if s < 0 else ring[::-1], z0 + H_WING, 'RoofEW')
    ring = [pol(a, ro) for a in cen] + [pol(a, RIN) for a in reversed(cen)]
    b.cap(ring[::-1], z0 + H_BAY - 0.5, 'RoofEW')
    # stone fins from the ground to the crown, tied by a frame beam along the top
    tops = []
    for k, a in enumerate(cen):
        with b.at(RZ(-a)):
            b.box(-0.42, ro, zb, 0.42, ro + (1.1 if not lod else 0.9), crown(a), 'StoneW', bottom=False,
                  grid=None if lod else (None, 8.0))
        tops.append(pol(a, ro + 0.45) + (crown(a) - 0.3,))
    if not lod:
        for p0, p1 in zip(tops, tops[1:]):
            b.bar(p0, p1, 0.6, 'StoneW', d=1.0)
        # stone edge strip on each end face, lobby portal, roof plant
        for s in (1, -1):
            with b.at(RZ(-s * SPAN)):
                b.box(0 if s > 0 else -0.25, ROUT - 4.2, zb, 0.25 if s > 0 else 0, ROUT - 1.7, z0 + H_WING, 'StoneW', bottom=False,
                      grid=(None, 8.0))
            x, y = pol(s * 14.0, (RIN + ROUT) / 2)
            with b.at(T(x, y, 0), RZ(-s * 14.0)):
                b.cbox(0, 0, z0 + H_WING, 7.0, 5.0, 2.6, 'Plant')
                b.cyl(2.0, 3.6, z0 + H_WING, 0.05, 5.0, 'Steel', seg=5)
        b.box(-4.4, ro, zb, 4.4, ro + 1.9, z0 + 7.7, 'StoneW', bottom=False, grid=(None, 1.1))
        with b.at(T(4.4, ro + 1.9, 0), RZ(180)):
            b.fill(rect_poly(4.4, z0 + 0.05, 5.6, 5.2), -0.04, 'GlassLobby')
            b.frame(rect_poly(4.4, z0 + 0.05, 5.6, 5.2), -0.04, 0.16, 0.08, 'Bronze', closed=False)
        b.cbox(0, (RIN + ROUT) / 2, z0 + H_BAY - 0.5, 9.0, 6.0, 2.4, 'Plant')
    # two-storey podium blocks at both ends of the arc
    for s in (1, -1):
        blk = [pol(s * SPAN, RIN + 2.2), pol(s * SPAN, ROUT - 1.7), pol(s * (SPAN + 4.5), ROUT - 1.7), pol(s * (SPAN + 4.5), RIN + 2.2)]
        blk = blk if s < 0 else blk[::-1]
        b.prism(blk, zb, z0 + 9.0, 'StoneW', top='RoofEW')
        if not lod:
            pa, pb = pol(s * (SPAN + 0.6), ROUT - 1.62), pol(s * (SPAN + 3.9), ROUT - 1.62)
            v = [(pa[0], pa[1], z0 + 1.0), (pb[0], pb[1], z0 + 1.0), (pb[0], pb[1], z0 + 7.4), (pa[0], pa[1], z0 + 7.4)]
            b.add(v[::-1] if s > 0 else v, [(0, 1, 2, 3)], 'GlassLobby')
        if c is not None:
            c.prism(blk, zb, z0 + 9.0, None)
    if c is not None:
        nodes = [SPAN - 2 * SPAN * k / 8 for k in range(9)]
        ring = [pol(a, ROUT + 1.9) for a in nodes] + [pol(a, RIN) for a in reversed(nodes)]
        c.prism(ring[::-1], zb, z0 + H_WING, None)
    return z0


# ---------------------------------------------------------------------------------------------- EBT1
def U(h):
    """Half width across the broad (finned) faces at height h: the lens profile seen on the narrow faces."""
    # measured on the orthophotos (checks/empire_world.md): 28.5 m at the ground and at the roof, 33.6 m at mid-height
    return 16.8 - 2.55 * ((h - 55.0) / 55.0) ** 2 if h < 55.0 else 16.8 - 2.55 * ((h - 55.0) / 62.0) ** 2


def ebt1(b, c, lod=False):
    """Central tower in its own frame: +Y = long axis (towards the north gap), +X = across the broad faces."""
    # half length 18.5 (the tower is about 37 m along its axis, not 56), half fin bay = half the 28.5 m square head,
    # stone edge strips on the end faces (outer / inner)
    HN, HB, SE, SI = 18.5, 14.25, 13.85, 11.3
    z0, zb = ground(AXIS, [(-17, -HN), (17, -HN), (17, HN), (-17, HN), (0, 0)])
    zs_w = levels(z0, zb, 8.0, E_WING, 20)
    zs_b = zs_w + [z0 + E_WING + 4.2, z0 + E_BAY]

    def side(s, n):                                    # point on a broad face at height z
        return lambda z: (s * U(z - z0), n)

    nwing, nbay = (1, 3) if lod else (1, 8)
    # broad faces: wing - fin bay - wing (the fin bay two floors higher, bronze spandrels above the wings)
    for s in (1, -1):
        cols = [(-HN + (HN - HB) * k / nwing, -HN + (HN - HB) * (k + 1) / nwing, zs_w, None) for k in range(nwing)]
        cols += [(-HB + 2 * HB * k / nbay, -HB + 2 * HB * (k + 1) / nbay, zs_b, z0 + E_WING) for k in range(nbay)]
        cols += [(HB + (HN - HB) * k / nwing, HB + (HN - HB) * (k + 1) / nwing, zs_w, None) for k in range(nwing)]
        for n0, n1, zs, br in cols:
            fa, fb = (side(s, n0), side(s, n1)) if s > 0 else (side(s, n1), side(s, n0))
            facet(b, fa, fb, zs, lod, bronze_above=br)
        # fins following the lens profile
        hs = [zb - z0] + [E_BAY * k / (4 if lod else 12) for k in range(0 if lod else 1, (4 if lod else 12) + 1)]
        if lod:
            hs = [zb - z0, 30.0, 55.0, 80.0, E_BAY]
        for k in range(nbay + 1):
            n = -HB + 2 * HB * k / nbay
            rings = []
            for h in hs:
                u0, u1 = U(max(h, 0.0)), U(max(h, 0.0)) + 0.9
                ring = [(s * u0, n - 0.5, z0 + h), (s * u1, n - 0.5, z0 + h), (s * u1, n + 0.5, z0 + h), (s * u0, n + 0.5, z0 + h)]
                rings.append(ring if s > 0 else ring[::-1])
            b.loft(rings, 'StoneW', cap1=True)
        if not lod:
            b.box(s * U(E_BAY) if s > 0 else s * U(E_BAY) - 0.9, -HB - 0.5, z0 + E_BAY - 0.6, s * U(E_BAY) + 0.9 if s > 0 else s * U(E_BAY),
                  HB + 0.5, z0 + E_BAY, 'StoneW')
    # narrow faces on the end wings: stone edge strips, glass between, glass cheeks out to the lens profile
    ncol = 3 if lod else 9
    for s in (1, -1):
        y = s * HN
        zs = [z0 + 8.0] + zs_w[2:]
        for k in range(ncol):
            u0, u1 = -SI + 2 * SI * k / ncol, -SI + 2 * SI * (k + 1) / ncol
            fa, fb = (const((u1, y)), const((u0, y))) if s > 0 else (const((u0, y)), const((u1, y)))
            facet(b, fa, fb, zs, lod, lobby=False)
        for e in (1, -1):
            x0, x1 = sorted((e * SI, e * SE))
            b.box(x0, y if s > 0 else y - 0.3, zb, x1, y + 0.3 if s > 0 else y, z0 + E_WING + 1.5, 'StoneW', bottom=False,
                  grid=None if lod else (None, 4.26))
            ck = lambda z, e=e: (e * U(z - z0), y)
            st = const((e * SE, y))
            fa, fb = (ck, st) if e * s > 0 else (st, ck)
            facet(b, fa, fb, zs_w, lod, split=1)
        # lobby: recessed glazing behind two stone piers, transfer beam
        yi = y - s * 2.6
        v = [(-SI, yi, zb), (SI, yi, zb), (SI, yi, z0 + 7.2), (-SI, yi, z0 + 7.2)]
        b.add(v[::-1] if s > 0 else v, [(0, 1, 2, 3)], 'GlassLobby')
        v = [(-SI, y, z0 + 7.2), (SI, y, z0 + 7.2), (SI, yi, z0 + 7.2), (-SI, yi, z0 + 7.2)]
        b.add(v if s > 0 else v[::-1], [(0, 1, 2, 3)], 'StoneShade')
        y0, y1 = sorted((y, y + s * 0.3))
        b.box(-SI, y0 - (0.8 if s > 0 else 0), z0 + 7.2, SI, y1 + (0 if s > 0 else 0.8), z0 + 8.0, 'StoneW')
        for px in (-4.4, 4.4):
            ya, yb_ = sorted((y, y - s * 1.6))
            b.box(px - 0.8, ya, zb, px + 0.8, yb_, z0 + 7.2, 'StoneW', bottom=False, grid=None if lod else (None, 1.2))
        for e in (1, -1):
            xa, xb = sorted((e * SI, e * SI - e * 0.3))
            ya, yb_ = sorted((y, yi))
            b.box(xa, ya, zb, xb, yb_, z0 + 7.2, 'StoneW', bottom=False)
        # wing roof, the wall of the middle block above it
        uw = U(E_WING)
        ya, yb_ = sorted((s * HB, s * HN))
        b.rect((-uw, ya, z0 + E_WING), (2 * uw, 0, 0), (0, yb_ - ya, 0), 'RoofEW')
    b.rect((-U(E_BAY), -HB, z0 + E_BAY), (2 * U(E_BAY), 0, 0), (0, 2 * HB, 0), 'RoofEW')
    # set-back glass head: bowed broad sides with a pair of stone pilasters, arched top edge, stone corner strips
    HH = HB
    nodes = [-HH, -13.25, 0.0, 13.25, HH] if lod else [-HH, -13.25, -10.0, -6.7, -3.45, -1.3, 1.3, 3.45, 6.7, 10.0, 13.25, HH]
    zh0 = z0 + E_BAY

    def bow(n):
        return 0.4 * (1 - (n / HH) ** 2)

    def ztop(n):
        return z0 + E_HEAD + 1.8 * (1 - (n / HH) ** 2)

    for s in (1, -1):
        for n0, n1 in zip(nodes, nodes[1:]):
            stone = abs(n0) > 13.3 or abs(n1) > 13.3
            rows = 1 if lod else 4
            for j in range(rows):
                pts = []
                for n in ((n0, n1) if s > 0 else (n1, n0)):
                    za = zh0 + (ztop(n) - zh0) * j / rows
                    zb_ = zh0 + (ztop(n) - zh0) * (j + 1) / rows
                    pts.append((n, za, zb_))
                (na, za0, za1), (nb_, zb0, zb1) = pts
                v = [(s * (U(za0 - z0) + bow(na)), na, za0), (s * (U(zb0 - z0) + bow(nb_)), nb_, zb0),
                     (s * (U(zb1 - z0) + bow(nb_)), nb_, zb1), (s * (U(za1 - z0) + bow(na)), na, za1)]
                b.add(v, [(0, 1, 2, 3)], 'StoneW' if stone else ('GlassEWSp' if j == 0 else 'GlassEW'))
        if not lod:
            for pn in (-1.3, 1.3):
                rings = []
                for z in (zh0, ztop(pn)):
                    u0 = U(z - z0) + bow(pn) - 0.1
                    ring = [(s * u0, pn - 0.25, z), (s * (u0 + 0.45), pn - 0.25, z), (s * (u0 + 0.45), pn + 0.25, z), (s * u0, pn + 0.25, z)]
                    rings.append(ring if s > 0 else ring[::-1])
                b.loft(rings, 'StoneW', cap1=True)
        y = s * HH
        zw = z0 + E_WING                      # this face starts on the wing roof
        zs = [zw + (z0 + E_HEAD - zw) * k / (1 if lod else 5) for k in range((1 if lod else 5) + 1)]
        for k in range(ncol):
            u0, u1 = -SI + 2 * SI * k / ncol, -SI + 2 * SI * (k + 1) / ncol
            fa, fb = (const((u1, y)), const((u0, y))) if s > 0 else (const((u0, y)), const((u1, y)))
            facet(b, fa, fb, zs, lod, lobby=False)
        for e in (1, -1):
            x0, x1 = sorted((e * SI, e * SE))
            b.box(x0, y if s > 0 else y - 0.25, zw, x1, y + 0.25 if s > 0 else y, z0 + E_HEAD + 0.9, 'StoneW', bottom=False)
            ck = lambda z, e=e: (e * U(z - z0), y)
            st = const((e * SE, y))
            fa, fb = (ck, st) if e * s > 0 else (st, ck)
            facet(b, fa, fb, zs, lod, lobby=False, split=1)
    ring = [(U(E_HEAD) + bow(n), n) for n in nodes] + [(-(U(E_HEAD) + bow(n)), n) for n in reversed(nodes)]
    b.cap(ring, z0 + E_HEAD, 'RoofEW')
    # crown: plain stone drum (the sign band stays blank), green copper cone dome with ribs, lantern and finial
    zd = z0 + E_HEAD
    b.cbox(0, 0, zd, 16.1, 16.1, 4.7, 'StoneW', grid=None if lod else (2.5, 1.2))
    b.cbox(0, 0, zd + 4.7, 16.75, 16.75, 0.35, 'StoneW')
    prof = [(7.5, 0.0), (7.13, 0.35), (6.72, 1.0), (5.43, 3.3), (3.59, 5.6), (1.56, 7.5), (0.55, 8.2), (0.55, 8.9), (0.8, 9.0), (0.0, 9.6)]
    with b.at(T(0, 0, zd + 5.05)):
        b.lathe(prof, 8 if lod else 16, 'Copper', smooth=False)
        if not lod:
            for k in range(16):
                a = 2 * pi * k / 16
                pts = [(r * cos(a) * 1.01, r * sin(a) * 1.01, z + 0.04) for r, z in prof[1:7]]
                b.tube(pts, 0.09, 'CopperRib', seg=4, caps=False)
        b.cyl(0, 0, 9.6, 0.06, 2.2, 'Steel', seg=5)
    if c is not None:
        c.box(-16.8, -HN, zb, 16.8, HN, z0 + E_WING, None, bottom=False)
        c.box(-16.8, -HB, z0 + E_WING, 16.8, HB, z0 + E_HEAD, None)
    return z0


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    info_z = {}
    for lod in (False, True):
        b = B(seed=11)
        with b.at(T(CR[0], CR[1], 0), RZ(-AXIS)):
            if lod:
                ebt1(b, None, True)
            else:
                with c.at(T(CR[0], CR[1], 0), RZ(-AXIS)):
                    info_z['ebt1'] = round(ebt1(b, c, False), 2)
        for k, brg in enumerate(ARC):
            with b.at(T(CR[0], CR[1], 0), RZ(-brg)):
                if lod:
                    arc_tower(b, None, brg, True)
                else:
                    with c.at(T(CR[0], CR[1], 0), RZ(-brg)):
                        info_z['arc%d' % int(brg)] = round(arc_tower(b, c, brg, False), 2)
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
    a = radians(AXIS)
    corners = [world(AXIS, x, y) for x, y in ((-16.8, -18.5), (16.8, -18.5), (16.8, 18.5), (-16.8, 18.5))]
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), ground=info_z,
                origin='frame centre of the group sheet sites/empire_world.json (world x -3574.23, z -1214.56), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Five towers in one model, centred on the baked ring roads: complex centre Blender %s. Hide the five baked tower roofs '
                       '(OSM ways 949626527, 551668969, 551668968, 551668967, 551668966 in refOutlines).' % (tuple(round(v, 1) for v in CR),),
                       'rev 2: EBT1 is 28.5 m wide at the ground and the roof (33.6 m at mid-height) and 37 m long, measured on five '
                       'orthophotos (it was 39 x 56 m); its head is the 28.5 m square of the roof parapet. Blender corners %s. '
                       'A 26 m2 baked kiosk 8 m off its south face and the 233 m2 building on the north axis stay; check nothing baked pokes '
                       'through the tower.' % ([tuple(round(v, 1) for v in p) for p in corners],),
                       'Arc towers: 38 deg sectors, radius 68.25-86.75 m from the centre at bearings 69 / 159 / 249 / 339 deg, plus a 9 m '
                       'podium block 4.5 deg beyond each end; check the service roads near the arc ends (EBT4 had one 0.4 m from its outline).',
                       'No lettering and no logo graphic (crown band, lobby bands and glass are plain). Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
