"""Majidi Mall (Koya Road), Erbil — built in live Blender from refs/majidi-mall (14 photos + aerials).

Absolute world heights (groundY 0) in the site frame of sites/majidi_mall.json. Layout measured on the Esri
aerial (photo 02) against the OSM outline, heights from the shadow lengths and photo 03:
a cream-stone box 166 x 55 m, the stone portal with its 9 x 4 grid window, the walk-through clock tower with
steel lattice frames, the arcaded north wing with loggia recesses, a dark barrel-roofed block north-east of it,
pyramid skylights, and the banded plaza with two fountain troughs, lantern pillars and flagpoles.
Local frame: +X runs west along the north face, -Y = north (the plaza side), +Y = south. No lettering anywhere.
"""
import bisect
import json
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'majidi_mall'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/majidi_mall.json'))
_TR = SITE['terrain']
ROT = 189.5
_CA, _SA = cos(radians(ROT)), sin(radians(ROT))
ZD = 34.3                         # height datum: the ground at the clock tower
BASE = _TR['outline']['min'] - 1.6
H_MAIN, H_EBOX, H_PORTAL, H_TOWER, H_B = 12.4, 13.4, 13.4, 25.2, 9.5
YN, YS, YW = -21.7, 33.3, -28.2   # north / south faces of the main block, face of the arcaded wing
PX0, PX1, PYF = 46.8, 64.1, -34.1  # portal (OSM bump)
TWR = (33.0, -35.5, 3.2)          # clock tower centre and half width: the baked footway runs through its base
BX0, BX1, BY0, BY1 = -80.5, -28.5, -40.5, -28.0   # dark-roofed block; the baked footway passes south of it
G = (3.0, 1.0)

PAL = dict({
    'Stone': dict(colour='#d3c09c', jitter=0.045, noise=0.05, detail='stone'),
    'StoneShade': dict(colour='#b4a083', jitter=0.04, noise=0.05, detail='stone'),
    'StoneLight': dict(colour='#e0d2b4', jitter=0.03, noise=0.04, detail='stone'),
    'GlassGrid': dict(colour='#647680'),
    'GlassShop': dict(colour='#2f3a40'),
    'Frame': dict(colour='#574136', rough=0.5),
    'Cage': dict(colour='#5f4c3c', rough=0.55),
    'Dial': dict(colour='#f1f0e8', rough=0.4, emit=0.3),
    'Black': dict(colour='#1b1b1b', rough=0.5),
    'Plaza': dict(colour='#d7dbd1', rough=0.4, jitter=0.035, noise=0.03),
    'PlazaBand': dict(colour='#848683', rough=0.45, jitter=0.03),
    'Water': dict(colour='#7fb7c4', rough=0.08),
    'Jet': dict(colour='#eef7fa', rough=0.3, emit=0.35),
    'Roof': dict(colour='#cdc8b6', jitter=0.03, noise=0.05),
    'RoofWhite': dict(colour='#f2f2ef', rough=0.7),
    'RoofDark': dict(colour='#3e4144', rough=0.5, jitter=0.03),
    'GlassSky': dict(colour='#5b7a7e'),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.04),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
    'LampBox': dict(colour='#9a9c9b', rough=0.5, emit=0.25),
    'Canopy': dict(colour='#d9d9d6', rough=0.6),
    'Board': dict(colour='#e3c95a', rough=0.7),
    'BannerW': dict(colour='#f2f1ec', rough=0.8, emit=0.4),
    'BannerY': dict(colour='#e8c64a', rough=0.8, emit=0.4),
    'BannerP': dict(colour='#d98aa6', rough=0.8, emit=0.4),
    'Shade': dict(colour='#1d1c1a', rough=0.95),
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


def LB(x, y):
    """Local (building) frame -> Blender XY of the site frame."""
    return (round(x * _CA - y * _SA, 1), round(x * _SA + y * _CA, 1))


def zg(x, y):
    """Baked ground height under a local point."""
    return terrain(x * _CA - y * _SA, x * _SA + y * _CA)


def drape(b, c, xs, ys, cell_mat, fx=(), fy=(), off=0.10, skip=None, skirt=True):
    """Paving laid on the baked ground (which is never flattened): heights come from the coarse xs x ys grid,
    `fx`/`fy` only split cells for the pattern, so the collider (coarse cells) and the paving share one surface."""
    H = [[zg(x, y) + off for y in ys] for x in xs]

    def zp(x, y):
        i = max(0, min(len(xs) - 2, bisect.bisect_right(xs, x) - 1))
        j = max(0, min(len(ys) - 2, bisect.bisect_right(ys, y) - 1))
        tx = (x - xs[i]) / (xs[i + 1] - xs[i])
        ty = (y - ys[j]) / (ys[j + 1] - ys[j])
        return (H[i][j] * (1 - tx) + H[i + 1][j] * tx) * (1 - ty) + (H[i][j + 1] * (1 - tx) + H[i + 1][j + 1] * tx) * ty

    X = sorted(set(xs) | {v for v in fx if xs[0] < v < xs[-1]})
    Y = sorted(set(ys) | {v for v in fy if ys[0] < v < ys[-1]})
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            xa, xb, ya, yb = X[i], X[i + 1], Y[j], Y[j + 1]
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            if skip and skip(mx, my):
                continue
            b.add([(xa, ya, zp(xa, ya)), (xb, ya, zp(xb, ya)), (xb, yb, zp(xb, yb)), (xa, yb, zp(xa, yb))], [(0, 1, 2, 3)], cell_mat(mx, my))
            if not skirt:
                continue
            for di, dj, p, q in ((-1, 0, (xa, yb), (xa, ya)), (1, 0, (xb, ya), (xb, yb)), (0, -1, (xa, ya), (xb, ya)), (0, 1, (xb, yb), (xa, yb))):
                if not (0 <= i + di < len(X) - 1 and 0 <= j + dj < len(Y) - 1):
                    za, zb = zp(*p), zp(*q)
                    b.add([(p[0], p[1], za - 0.6), (q[0], q[1], zb - 0.6), (q[0], q[1], zb), (p[0], p[1], za)], [(0, 1, 2, 3)], 'PlazaBand')
    if c is not None:
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                xa, xb, ya, yb = xs[i], xs[i + 1], ys[j], ys[j + 1]
                if skip and skip((xa + xb) / 2, (ya + yb) / 2):
                    continue
                c.add([(xa, ya, H[i][j]), (xb, ya, H[i + 1][j]), (xb, yb, H[i + 1][j + 1]), (xa, yb, H[i][j + 1])], [(0, 1, 2, 3)], None)
    return zp


def stone_box(b, x0, y0, x1, y1, z1, lod=False, top='Roof', skip='', mat='Stone'):
    """Ashlar box down to BASE. skip: f = north (y0) face, r = west (x1), b = south (y1), l = east (x0), t = roof."""
    z0 = BASE
    g = None if lod else G
    if 'f' not in skip:
        b.rect((x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), mat, g)
    if 'r' not in skip:
        b.rect((x1, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), mat, g)
    if 'b' not in skip:
        b.rect((x1, y1, z0), (x0 - x1, 0, 0), (0, 0, z1 - z0), mat, g)
    if 'l' not in skip:
        b.rect((x0, y1, z0), (0, y0 - y1, 0), (0, 0, z1 - z0), mat, g)
    if 't' in skip:
        return
    if lod:
        b.rect((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), top)
        return
    t = 0.4
    b.rect((x0 + t, y0 + t, z1 - 0.5), (x1 - x0 - 2 * t, 0, 0), (0, y1 - y0 - 2 * t, 0), top)
    for (ax, ay, bx, by) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
        b.rect((ax, ay, z1), (bx - ax, 0, 0), (0, by - ay, 0), 'StoneLight')
    b.rect((x0 + t, y0 + t, z1 - 0.5), (0, y1 - y0 - 2 * t, 0), (0, 0, 0.5), mat, None, 0.85)
    b.rect((x1 - t, y1 - t, z1 - 0.5), (0, -(y1 - y0 - 2 * t), 0), (0, 0, 0.5), mat, None, 0.85)
    b.rect((x1 - t, y0 + t, z1 - 0.5), (-(x1 - x0 - 2 * t), 0, 0), (0, 0, 0.5), mat, None, 0.85)
    b.rect((x0 + t, y1 - t, z1 - 0.5), (x1 - x0 - 2 * t, 0, 0), (0, 0, 0.5), mat, None, 0.85)


def pyramid(b, cx, cy, z, s=3.0, h=2.6, lod=False):
    b.loft([[(cx - s, cy - s, z), (cx + s, cy - s, z), (cx + s, cy + s, z), (cx - s, cy + s, z)], [(cx, cy, z + h)]], 'GlassSky')
    if not lod:
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            b.bar((cx + sx * s, cy + sy * s, z + 0.03), (cx, cy, z + h + 0.03), 0.12, 'Steel')


def portal(b, c, lod=False):
    """Stone frame around the 9 x 4 grid window; recessed glazed door zone with three revolving doors below."""
    W = PX1 - PX0
    zgp = zg((PX0 + PX1) / 2, PYF) + 0.1
    zt = ZD + H_PORTAL
    gw, g0, g1 = 11.5, zgp + 3.8, zgp + 10.2
    x0g = W / 2 - gw / 2
    with b.at(T(PX0, PYF, 0)):
        if lod:
            b.rect((0, 0, BASE), (W, 0, 0), (0, 0, zt - BASE), 'Stone')
            b.fill(rect_poly(W / 2, g0, gw, g1 - g0), -0.04, 'GlassGrid')
            b.fill(rect_poly(W / 2, zgp, gw, 3.45), -0.04, 'GlassShop')
        else:
            b.wall(W, zt - BASE, 0.6, 'Stone', z0=BASE, grid=G, windows=[(W / 2, zgp - 0.4 - BASE, gw, 10.6, 0.0, 'rect')])
            b.fill(rect_poly(W / 2, g0, gw, g1 - g0), 0.72, 'GlassGrid')
            b.fill(rect_poly(W / 2, g0, gw, g1 - g0), 1.1, 'Shade')
            for k in range(10):
                xx = x0g + gw * k / 9
                b.box(xx - 0.07, 0.56, g0, xx + 0.07, 0.74, g1, 'Frame', bottom=False)
            for k in range(5):
                zz = g0 + (g1 - g0) * k / 4
                b.box(x0g, 0.56, zz - 0.07, x0g + gw, 0.74, zz + 0.07, 'Frame')
            b.box(x0g, 0.45, g0 - 0.35, x0g + gw, 1.1, g0, 'Frame')
            # door zone: glazing 2 m further in, soffit and side returns
            zs = g0 - 0.35
            b.fill(rect_poly(W / 2, zgp - 0.4, gw, zs - zgp + 0.4), 2.6, 'GlassShop')
            b.rect((x0g, 2.6, zs), (gw, 0, 0), (0, -1.5, 0), 'StoneShade')
            b.rect((x0g, 0.6, zgp - 0.4), (0, 2.0, 0), (0, 0, zs - zgp + 0.4), 'Stone', None, 0.85)
            b.rect((x0g + gw, 2.6, zgp - 0.4), (0, -2.0, 0), (0, 0, zs - zgp + 0.4), 'Stone', None, 0.85)
            for k in range(4):
                xx = x0g + gw * k / 3
                b.box(xx - 0.1, 2.45, zgp, xx + 0.1, 2.6, zs, 'Frame', bottom=False)
            b.box(x0g, 2.45, zgp + 2.7, x0g + gw, 2.6, zgp + 2.85, 'Frame')
            for k in range(3):
                xx = x0g + gw * (k + 0.5) / 3
                b.cyl(xx, 2.3, zgp, 1.25, 2.6, 'GlassShop', seg=12, caps=False)
                b.cyl(xx, 2.3, zgp + 2.6, 1.32, 0.22, 'Frame', seg=12)
            b.box(-0.1, -0.1, zt - 0.35, W + 0.1, 0.0, zt, 'StoneLight')
    stone_box(b, PX0, PYF, PX1, YN + 0.5, zt, lod, skip='f')
    if c is not None:
        c.box(PX0, PYF, BASE, PX0 + 2.9, YN, zt, None, bottom=False)
        c.box(PX1 - 2.9, PYF, BASE, PX1, YN, zt, None, bottom=False)
        c.box(PX0, PYF + 2.6, BASE, PX1, YN, zt, None, bottom=False)
        c.box(PX0, PYF, zgp + 3.45, PX1, PYF + 2.6, zt, None)


def clock_tower(b, c, lod=False):
    """Stone tower on four corner piers (open at the ground), steel lattice frames in both stages, an inner
    stair, and a narrower clock cube with a dial on each face."""
    cx, cy, s = TWR
    z0 = zg(cx, cy) + 0.1
    pw, q = 1.4, 2.35
    hw = s - pw
    with b.at(T(cx, cy, 0)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                xa, xb = sorted((sx * s, sx * hw))
                ya, yb = sorted((sy * s, sy * hw))
                b.box(xa, ya, BASE, xb, yb, z0 + 19.9, 'Stone', grid=None if lod else (None, 1.0), bottom=False)
                if c is not None:
                    c.box(cx + xa, cy + ya, BASE, cx + xb, cy + yb, z0 + 10.0, None, bottom=False)
        for a in (0, 90, 180, 270):
            with b.at(RZ(a)):
                for za, zb in ((8.75, 9.95), (18.85, 19.9)):
                    b.box(-hw, -s, z0 + za, hw, -hw, z0 + zb, 'Stone')
                yg = -(s - 0.35)
                for za, zb, nc in ((3.9, 8.4, 2), (13.5, 18.85, 3)):
                    if lod:
                        b.add([(-hw, yg, z0 + za), (hw, yg, z0 + za), (hw, yg, z0 + zb), (-hw, yg, z0 + zb)], [(0, 1, 2, 3)], 'Cage')
                        continue
                    for k in range(nc + 1):
                        xx = -hw + 2 * hw * k / nc
                        b.box(xx - 0.07, yg, z0 + za, xx + 0.07, yg + 0.14, z0 + zb, 'Cage', bottom=False)
                    for k in range(4):
                        zz = z0 + za + (zb - za) * k / 3
                        b.box(-hw, yg, zz - 0.07, hw, yg + 0.14, zz + 0.07, 'Cage')
                with b.at(T(0, -q - 0.03, 0)):
                    zc, r = z0 + 22.45, 1.1
                    seg = 10 if lod else 24
                    dial = [(r * cos(2 * pi * k / seg), zc + r * sin(2 * pi * k / seg)) for k in range(seg)]
                    b.fill(dial, 0.0, 'Dial')
                    if not lod:
                        b.frame(dial, -0.02, 0.13, 0.05, 'Frame')
                        for k in range(12):
                            aa = 2 * pi * k / 12
                            b.bar((0.8 * cos(aa), -0.04, zc + 0.8 * sin(aa)), (1.0 * cos(aa), -0.04, zc + 1.0 * sin(aa)), 0.06, 'Black', d=0.02)
                        for aa, ln in ((radians(55), 0.55), (radians(-30), 0.85)):
                            b.bar((0, -0.05, zc), (ln * cos(aa), -0.05, zc + ln * sin(aa)), 0.07, 'Black', d=0.02)
        b.box(-s, -s, z0 + 19.9, s, s, z0 + 20.15, 'StoneLight')
        b.box(-q, -q, z0 + 20.15, q, q, z0 + 24.8, 'Stone', grid=None if lod else (None, 0.93), bottom=False)
        b.box(-q - 0.25, -q - 0.25, z0 + 24.8, q + 0.25, q + 0.25, z0 + H_TOWER, 'StoneLight')
        b.cyl(0, 0, z0 + H_TOWER, 0.05, 1.6, 'Steel', seg=5)
        if not lod:
            # stair hung inside the frames; nothing below 3.9 m, the footway runs through the base
            b.box(-hw, -hw, z0 + 9.95, hw, hw, z0 + 10.07, 'Cage')
            b.cyl(0, 0, z0 + 3.9, 0.14, 15.6, 'Cage', seg=6)
            n = 48
            for k in range(n):
                a = radians(k * 30.0)
                zz = z0 + 4.1 + 14.6 * k / n
                with b.at(RZ(degrees(a))):
                    b.prism([(0.12, -0.05), (1.45, -0.3), (1.45, 0.3), (0.12, 0.05)], zz - 0.06, zz, 'Cage', bottom=True)


def north_wing(b, c, lod=False):
    """Full-height wing east of the tower: walk-through arcade on stone piers with shopfronts behind, a deep
    square loggia recess over every bay."""
    x0, x1 = -32.8, 31.6
    L, nb = x1 - x0, 11
    bay = L / nb
    zf, zt = ZD + 5.0, ZD + H_MAIN
    dg, dw = 4.5, YN - YW                 # glass line and main wall, measured in from the face
    with b.at(T(x0, YW, 0)):
        for k in range(nb + 1):
            xa, xb = max(0.0, bay * k - 0.55), min(L, bay * k + 0.55)
            b.box(xa, 0.0, BASE, xb, 0.9, zf, 'Stone', grid=None if lod else (None, 1.0), bottom=False)
            if c is not None:
                c.box(x0 + xa, YW, BASE, x0 + xb, YW + 0.9, zf, None, bottom=False)
        if lod:
            b.rect((0, 0, zf), (L, 0, 0), (0, 0, zt - zf), 'Stone')
            for k in range(nb):
                b.fill(rect_poly(bay * (k + 0.5), zf + 2.2, 3.4, 3.0), -0.04, 'StoneShade', tint=0.45)
        else:
            outl = b.wall(L, zt - zf, 1.5, 'Stone', z0=zf, grid=G, windows=[(bay * (k + 0.5), 2.2, 3.4, 3.0, 0.0, 'rect') for k in range(nb)])
            for o in outl:
                b.fill(o, 1.5, 'StoneShade', tint=0.7)
            b.box(-0.05, -0.1, zt - 0.3, L + 0.05, 0.0, zt, 'StoneLight')
        b.rect((0, dg, zf), (L, 0, 0), (0, -dg, 0), 'StoneShade')
        b.rect((0, dg, BASE), (L, 0, 0), (0, 0, zf - BASE), 'GlassShop')
        b.rect((0, dw, zf), (0, -dw, 0), (0, 0, zt - zf), 'Stone', None if lod else G)
        b.rect((L, 0, zf), (0, dw, 0), (0, 0, zt - zf), 'Stone', None if lod else G)
        b.rect((0, dw, BASE), (0, dg - dw, 0), (0, 0, zf - BASE), 'Stone')
        b.rect((L, dg, BASE), (0, dw - dg, 0), (0, 0, zf - BASE), 'Stone')
        b.rect((0, 0, zt), (L, 0, 0), (0, 0.4, 0), 'StoneLight')
        b.rect((L, 0.4, zt - 0.5), (-L, 0, 0), (0, 0, 0.5), 'Stone', None, 0.85)
        b.rect((0, 0.4, zt - 0.5), (L, 0, 0), (0, dw - 0.4, 0), 'RoofWhite')
        if not lod:
            for k in range(nb + 1):
                xa, xb = max(0.0, bay * k - 0.3), min(L, bay * k + 0.3)
                b.box(xa, dg - 0.25, BASE, xb, dg, zf, 'Stone', bottom=False)
            for k in range(nb):
                xm = bay * (k + 0.5)
                zl = zg(x0 + xm, YW + dg) + 0.1
                for sx in (-1, 1):
                    b.box(xm + sx * 0.95 - 0.05, dg - 0.1, zl, xm + sx * 0.95 + 0.05, dg, zf - 1.0, 'Frame', bottom=False)
                b.box(xm - bay / 2 + 0.3, dg - 0.12, zf - 1.0, xm + bay / 2 - 0.3, dg, zf - 0.86, 'Frame')
    if c is not None:
        c.box(x0, YW + dg, BASE, x1, YN, zt, None, bottom=False)
        c.box(x0, YW, zf, x1, YW + dg, zt, None)
    drape(b, c, [x0 + bay * k for k in range(nb + 1)], [YW, YW + dg], lambda x, y: 'Plaza', skirt=False)


def block_b(b, c, lod=False):
    """Two-storey block north-east of the wing with a dark, shallow barrel roof (aerial + far left of photo 03)."""
    ze, rise = ZD + H_B, 1.8
    g = None if lod else G
    b.rect((BX0, BY0, BASE), (BX1 - BX0, 0, 0), (0, 0, ze - BASE), 'Stone', g)
    b.rect((BX1, BY1, BASE), (BX0 - BX1, 0, 0), (0, 0, ze - BASE), 'Stone', g)
    n = 4 if lod else 10
    arc = [(BY0 + (BY1 - BY0) * k / n, ze + rise * (1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)]
    b.add([(BX1, BY0, BASE), (BX1, BY1, BASE)] + [(BX1, y, z) for y, z in reversed(arc)], [tuple(range(n + 3))], 'Stone')
    b.add([(BX0, BY1, BASE), (BX0, BY0, BASE)] + [(BX0, y, z) for y, z in arc], [tuple(range(n + 3))], 'Stone')
    for k in range(n):
        (ya, za), (yb, zb) = arc[k], arc[k + 1]
        b.add([(BX0 - 0.3, ya, za + 0.05), (BX1 + 0.3, ya, za + 0.05), (BX1 + 0.3, yb, zb + 0.05), (BX0 - 0.3, yb, zb + 0.05)], [(0, 1, 2, 3)],
              'RoofDark', smooth=True)
    nb = 9
    bay = (BX1 - BX0) / nb
    for k in range(nb):
        xm = BX0 + bay * (k + 0.5)
        zl = zg(xm, BY0) + 0.05
        b.fill(rect_poly(xm, zl, bay - 1.5, 3.6), BY0 - 0.04, 'GlassShop')
        if not lod:
            b.box(xm - bay / 2 + 0.75, BY0 - 0.12, zl + 3.6, xm + bay / 2 - 0.75, BY0, zl + 3.8, 'Frame')
            b.fill(rect_poly(xm, ze - 3.3, 1.6, 1.6), BY0 - 0.04, 'GlassShop')
    if not lod:
        b.box(BX0 - 0.05, BY0 - 0.1, ze - 0.3, BX1 + 0.05, BY0, ze, 'StoneLight')
        # blank board on the west end wall and a door below it
        with b.at(T(BX1, BY0, 0), RZ(90)):
            zl = zg(BX1, (BY0 + BY1) / 2) + 0.05
            board = rect_poly(6.9, zl + 3.6, 5.2, 4.0)
            b.fill(board, -0.06, 'Board')
            b.frame(board, -0.06, 0.12, 0.08, 'Frame')
            b.fill(rect_poly(2.2, zl, 1.6, 2.4), -0.04, 'GlassShop')
    if c is not None:
        c.box(BX0, BY0, BASE, BX1, BY1, ze + 1.0, None, bottom=False)


def pillar(b, c, x, y, lod=False):
    """Stone lantern pillar with a louvred lamp head."""
    z = zg(x, y) + 0.1
    b.box(x - 0.55, y - 0.55, z - 0.5, x + 0.55, y + 0.55, z + 2.7, 'Stone', grid=None if lod else (None, 0.45), bottom=False)
    b.box(x - 0.47, y - 0.47, z + 2.7, x + 0.47, y + 0.47, z + 3.45, 'LampBox', bottom=False)
    if not lod:
        b.box(x - 0.58, y - 0.58, z + 3.45, x + 0.58, y + 0.58, z + 3.6, 'Stone')
    if c is not None:
        c.box(x - 0.55, y - 0.55, z - 0.5, x + 0.55, y + 0.55, z + 3.6, None, bottom=False)


def banner(b, x, y, mat):
    """Flagpole with a plain vertical banner (no emblem)."""
    z = zg(x, y) + 0.1
    b.cyl(x, y, z, 0.075, 13.0, 'Steel', seg=6)
    if mat is None:
        return
    with b.at(T(x, y, z), RZ(200)):
        b.bar((0, 0, 12.5), (1.15, 0, 12.5), 0.05, 'Steel')
        b.add([(0.12, -0.02, 9.0), (1.05, -0.02, 9.0), (1.05, -0.02, 12.45), (0.12, -0.02, 12.45)], [(0, 1, 2, 3)], mat, jitter=False)
        b.add([(0.12, 0.02, 9.0), (1.05, 0.02, 9.0), (1.05, 0.02, 12.45), (0.12, 0.02, 12.45)], [(3, 2, 1, 0)], mat, jitter=False)


def plaza(b, c, lod=False):
    """Banded paving on the baked ground north-west of the mall, two fountain troughs, lantern pillars, poles."""
    xs = [27.5, 31.6, 37.5, 43.6, PX0, 52.6, 58.3, PX1, 70.2, 76.3, 82.4, 88.5]
    ys = [-67.0, -61.5, -56.0, -50.5, -45.0, -39.5, PYF, YW, YN]
    by = [-66.0 + 4.0 * k for k in range(11)]
    bx = [55.45 + 11.6 * k - 0.3 for k in (-2, -1, 0, 1, 2)]

    def cell(x, y):
        return 'PlazaBand' if any(v < y < v + 0.6 for v in by) or any(v < x < v + 0.6 for v in bx) else 'Plaza'

    def skip(x, y):
        return (PX0 < x < PX1 and y > PYF) or (x < 31.6 and y > YW) or (40.0 < x < PX0 and y > -27.0)

    fx = [] if lod else [v for x in bx for v in (x, x + 0.6)] + [40.0]
    fy = [-27.0] if lod else [v for y in by for v in (y, y + 0.6)] + [-27.0]
    zp = drape(b, c, xs, ys, (lambda x, y: 'Plaza') if lod else cell, fx, fy, skip=skip)
    # troughs running towards the portal
    for (ax, ay, bx_, by_) in ((68.5, -59.0, 66.2, -42.0), (49.9, -59.0, 48.4, -41.5)):
        L = hypot(bx_ - ax, by_ - ay)
        zlo, zhi = min(zp(ax, ay), zp(bx_, by_)), max(zp(ax, ay), zp(bx_, by_))
        tr = (T(ax, ay, 0), RZ(degrees(atan2(by_ - ay, bx_ - ax))))
        with b.at(*tr):
            b.box(0, -1.3, zlo - 0.4, L, 1.3, zhi + 0.45, 'StoneLight', bottom=False, grid=None if lod else (2.0, None))
            b.rect((0.3, -1.0, zhi + 0.46), (L - 0.6, 0, 0), (0, 2.0, 0), 'Water')
            if not lod:
                for k in range(9):
                    with b.at(T(1.5 + (L - 3.0) * k / 8, 0, zhi + 0.45)):
                        b.lathe([(0.07, 0.0), (0.05, 0.7), (0.1, 1.05), (0.0, 1.15)], 5, 'Jet')
        if c is not None:
            with c.at(*tr):
                # 0.45 m over the rim, as at the lakes: walkers stepped onto the trough and through the jets
                c.box(0, -1.3, zlo - 0.4, L, 1.3, zhi + 0.9, None, bottom=False)
    # lantern pillars: outer west row, inner west row and east row (the last two with flagpoles)
    for k in range(7):
        pillar(b, c, 86.5, -64.0 + 4.0 * k, lod)
    rows = ((73.0, 205.0, ('K', 'K', 'BannerW', None, 'BannerY', None, 'BannerP')),
            (29.3, 195.0, ('K', 'BannerW', None, 'BannerY', None, 'BannerW', None)))   # 1.7 m east of the baked footway
    for xr, ang, kinds in rows:
        for k, kind in enumerate(kinds):
            y = -65.0 + 3.4 * k
            pillar(b, c, xr, y, lod)
            py = y + 1.7
            if kind == 'K':
                with b.at(T(xr, py, 0), RZ(ang)):
                    kurdistan_flag(b, zp(xr, py), pole_h=13.0, fw=3.6, fh=2.4, lod=lod, base=0.1)
            elif not lod:
                banner(b, xr, py, kind)


def build_all(b, lod=False, c=None):
    zt = ZD + H_MAIN
    # main block (OSM outline, with the notch at the north-west corner) and the higher white-roofed east box
    stone_box(b, -39.0, YN, 80.0, YS, zt, lod, skip='l')
    stone_box(b, 80.0, -10.3, 83.2, 23.0, zt, lod, skip='l')
    stone_box(b, -83.2, YN, -39.0, YS, ZD + H_EBOX, lod, top='RoofWhite')
    stone_box(b, 40.0, -27.0, PX0, YN, ZD + 7.5, lod, skip='rb')
    zr = zt - 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            pyramid(b, 56.7 + 4.4 * sx, 5.6 + 4.4 * sy, zr, s=4.2, h=3.0, lod=lod)
    for k in range(8):
        pyramid(b, 6.5 + 7.85 * (3.5 - k), 2.5, zr, s=3.7, h=2.8, lod=lod)
    if not lod:
        for k in range(15):
            for yy in (-4.2, 9.2):
                b.cbox(38.0 - 4.5 * k, yy, zr, 1.5, 1.5, 0.35, 'GlassSky')
        rng = random.Random(3)
        for k in range(14):
            xx, yy = rng.uniform(-33, 74), rng.choice((rng.uniform(-17, -8), rng.uniform(15, 28)))
            b.cbox(xx, yy, zr, rng.uniform(2.5, 5), rng.uniform(2, 3.5), rng.uniform(1.2, 2.2), 'Grey')
        for i in range(2):
            for j in range(7):
                b.cbox(-52.0 - 14.0 * i, -13.0 + 6.5 * j, ZD + H_EBOX - 0.5, 1.8, 1.8, 0.45, 'GlassSky')
        with b.at(T(40.0, -27.0, 0)):
            zl = zg(43.4, -27.0) + 0.1
            b.fill(rect_poly(2.2, zl, 1.4, 2.5), -0.04, 'Shade')
            b.fill(rect_poly(2.2, zl + 4.6, 1.5, 1.1), -0.04, 'GlassShop')
        # south side: service doors under low canopies, set on the ground there
        with b.at(T(83.2, YS, 0), RZ(180)):
            for k in range(11):
                xx = 14.0 + 13.5 * k
                zl = zg(83.2 - xx, YS) + 0.05
                b.fill(rect_poly(xx, zl, 3.2, 3.4), -0.04, 'Grey', tint=0.7)
                b.box(xx - 2.6, -1.8, zl + 3.7, xx + 2.6, 0.0, zl + 3.95, 'Canopy')
    portal(b, c, lod)
    north_wing(b, c, lod)
    block_b(b, c, lod)
    clock_tower(b, c, lod)
    plaza(b, c, lod)
    if c is not None:
        c.box(-83.2, YN, BASE, 80.0, YS, zt + 1.0, None, bottom=False)
        c.box(80.0, -10.3, BASE, 83.2, 23.0, zt + 1.0, None, bottom=False)
        c.box(40.0, -27.0, BASE, PX0, YN, ZD + 7.5, None, bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=4)
        with b.at(RZ(ROT)):
            if lod:
                build_all(b, True, None)
            else:
                with c.at(RZ(ROT)):
                    build_all(b, False, c)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=12, strength=0.5)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/majidi_mall.json (world x 4977.92, z -656.56), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Generic mall: no lettering anywhere (portal head plain, one blank board on the east block). Neutral in-game name needed.',
                       'Hide baked roofs / clear props under: the OSM outline, the 411 m2 wing strip, the plaza (Blender corners %s %s %s %s) '
                       'which holds five small baked buildings and a tank prop, and the dark-roofed block (Blender corners %s %s %s %s; '
                       'nothing baked there).' % (LB(27.5, -67), LB(88.5, -67), LB(88.5, YN), LB(27.5, YN),
                                                 LB(BX0, BY0), LB(BX1, BY0), LB(BX1, BY1), LB(BX0, BY1)),
                       'The plaza paving is draped 10 cm over the baked ground (collider included); its north part (beyond 30 m from the '
                       'outline) was not covered by the site sheet: check it does not cover a baked road.',
                       'The baked footway runs through the arcade of the north wing, through the open base of the clock tower '
                       '(Blender %s) and between the dark-roofed block and the main wall: all kept clear.' % (LB(TWR[0], TWR[1]),),
                       'Two small Kurdistan flags on each flag row of the plaza (Blender %s and %s); other poles are bare or carry plain banners.'
                       % (LB(73.0, -63.3), LB(29.3, -63.3))], revision=2)
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
