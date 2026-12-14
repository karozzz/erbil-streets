"""Divan Erbil hotel — built in live Blender from refs/divan-erbil (21 photos + aerials).

Absolute world heights (groundY 0) in the group frame of sites/divan_erbil.json. A beige stone tower (30 m square,
95 m to the top cornice) with a stepped classical crown: shaft with punched windows and a central ribbon bay,
a loggia stage with a three-storey dark glass panel between corner turrets, an attic gallery, a glazed crown with
corner pavilions, pyramid roof and lattice spire; on a two-storey podium whose two front wings frame the entrance
court with its porte-cochere and axial fountain; the glass rotunda at the south corner; the pool with its island
kiosk and the canal behind the hotel. Tower width from the aerial and the telephoto view (photo 20); the official
front view (03) is stretched sideways. Local frame: +X along the front (bearing 23 deg), +Y = front (north-west).
No lettering: the plaque on the top cornice is left out.
"""
import bisect
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'divan_erbil'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/divan_erbil.json'))
_TR = SITE['terrain']
ROT = 67.0
_CA, _SA = cos(radians(ROT)), sin(radians(ROT))
Z0 = -29.4                        # floor datum: on top of the highest ground under the podium (-29.49)
BASE = -33.4
H_POD = 11.0
TWR = (0.5, -39.0, 15.0)          # tower centre and half width (2.5 m nearer the front after the orthophoto check)
G = (3.0, 1.1)

PAL = {
    'Stone': dict(colour='#c9a98a', jitter=0.03, noise=0.04, detail='stone'),
    'StoneLight': dict(colour='#dcc4a5', jitter=0.025, noise=0.03, detail='stone'),
    'StoneDark': dict(colour='#a98d72', jitter=0.03),
    'GlassD': dict(colour='#3c4a5e'),
    'GlassBlue': dict(colour='#2f4466'),
    'GlassRot': dict(colour='#3d5f78', jitter=0.06),
    'RoofMetal': dict(colour='#909196', rough=0.45, jitter=0.03),
    'RoofFlat': dict(colour='#b9b3a6', jitter=0.03, noise=0.04),
    'RoofBrown': dict(colour='#7a5a44', rough=0.6),
    'Bronze': dict(colour='#9a7b4f', rough=0.35),
    'Paving': dict(colour='#bdb6aa', rough=0.55, jitter=0.035, noise=0.03),
    'PavingDark': dict(colour='#8f8a82', rough=0.55, jitter=0.03),
    'Water': dict(colour='#4fa8c8', rough=0.08),
    'Jet': dict(colour='#eef7fa', rough=0.3, emit=0.35),
    'Lamp': dict(colour='#fff1c9', emit=1.2),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.04),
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


def drape(b, c, xs, ys, cell_mat, off=0.10, skip=None):
    """Paving laid on the baked ground; the collider uses the same cells."""
    H = [[zg(x, y) + off for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            xa, xb, ya, yb = xs[i], xs[i + 1], ys[j], ys[j + 1]
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            if skip and skip(mx, my):
                continue
            v = [(xa, ya, H[i][j]), (xb, ya, H[i + 1][j]), (xb, yb, H[i + 1][j + 1]), (xa, yb, H[i][j + 1])]
            b.add(v, [(0, 1, 2, 3)], cell_mat(mx, my))
            if c is not None:
                c.add(v, [(0, 1, 2, 3)], None)


def win(b, x, z, w, h, frame=True, mat='GlassD', y=-0.03):
    o = rect_poly(x, z, w, h)
    b.fill(o, y, mat)
    if frame:
        b.frame(o, y, 0.18, 0.1, 'StoneLight')


def slab(b, cx, cy, half, z0, z1, mat='StoneLight'):
    b.box(cx - half, cy - half, z0, cx + half, cy + half, z1, mat)


# ---------------------------------------------------------------------------------------------- tower
def tower_face(b, lod=False):
    """One face of the tower in its own frame: x -15..15, the wall on y = 0 facing -y, heights absolute."""
    S = TWR[2]
    z = lambda h: Z0 + h
    b.rect((-S, 0, z(H_POD - 0.5)), (2 * S, 0, 0), (0, 0, 81.55 - H_POD + 0.5), 'Stone', None if lod else (None, 3.4))
    cols = (-9.7, -6.1, 6.1, 9.7)
    if lod:
        for x in cols:
            b.fill(rect_poly(x, z(18.9), 1.6, 50.0), -0.04, 'GlassD', tint=1.5)
        b.fill(rect_poly(0, z(18.9), 7.0, 46.6), -0.04, 'GlassD', tint=1.3)
        b.fill(rect_poly(0, z(65.9), 7.5, 11.9), -0.05, 'GlassBlue')
        for x in (-13.25, 13.25):
            b.box(x - 1.75, -0.35, z(H_POD), x + 1.75, 0.0, z(68.4), 'StoneLight', bottom=False)
        return
    # corner piers with a slit window per floor, pilasters either side of the ribbon bay
    for x in (-13.25, 13.25):
        b.box(x - 1.75, -0.35, z(H_POD), x + 1.75, 0.0, z(68.4), 'StoneLight', bottom=False, grid=(None, 3.4))
        for k in range(15):
            b.fill(rect_poly(x, z(18.9 + 3.4 * k), 0.6, 1.7), -0.38, 'GlassD')
    for x in (-4.0, 4.0):
        b.box(x - 0.25, -0.3, z(18.0), x + 0.25, 0.0, z(77.8), 'StoneLight', bottom=False)
    # base of the shaft: two taller floors under a balcony band
    for x in cols + (-1.9, 1.9):
        win(b, x, z(12.2), 1.9, 4.6)
    b.box(-S - 0.3, -0.55, z(17.6), S + 0.3, 0.0, z(18.2), 'StoneLight')
    # typical floors: square punched windows in stone surrounds
    for x in cols:
        for k in range(15):
            win(b, x, z(18.9 + 3.4 * k), 1.6, 1.7)
    # ribbon bay: four narrow windows a floor between white mullions and spandrels
    b.fill(rect_poly(0, z(18.2), 7.5, 47.3), -0.02, 'GlassD')
    for k in range(5):
        x = -3.75 + 1.875 * k
        b.box(x - 0.17, -0.25, z(18.2), x + 0.17, 0.0, z(65.5), 'StoneLight', bottom=False)
    for k in range(15):
        b.box(-3.75, -0.14, z(18.2 + 3.4 * k - 0.55), 3.75, 0.0, z(18.2 + 3.4 * k + 0.55), 'StoneLight')
    # loggia stage: three-storey dark panel, small windows either side, cornice over the punched bays
    b.box(-4.25, -0.5, z(65.5), 4.25, 0.0, z(65.9), 'StoneLight')
    b.fill(rect_poly(0, z(65.9), 7.5, 11.9), -0.05, 'GlassBlue')
    for x in (-1.25, 1.25):
        b.box(x - 0.06, -0.12, z(65.9), x + 0.06, -0.05, z(77.8), 'StoneDark', bottom=False)
    for zz in (69.9, 73.9):
        b.box(-3.75, -0.12, z(zz) - 0.06, 3.75, -0.05, z(zz) + 0.06, 'StoneDark')
    for s in (-1, 1):
        b.box(s * 4.25 if s > 0 else -11.5, -0.5, z(71.4), 11.5 if s > 0 else s * 4.25, 0.0, z(72.0), 'StoneLight')
        for x in (6.1, 9.7):
            for k in range(3):
                win(b, s * x - 0.45, z(72.6 + 1.75 * k), 0.6, 1.2, frame=False)
                win(b, s * x + 0.45, z(72.6 + 1.75 * k), 0.6, 1.2, frame=False)
    # attic gallery: ten small openings between colonnettes
    for k in range(10):
        b.fill(rect_poly(-12.4 + 24.8 * k / 9, z(79.0), 1.3, 1.9), -0.03, 'GlassD')


def tower(b, c, lod=False):
    cx, cy, S = TWR
    z = lambda h: Z0 + h
    for a in (0, 90, 180, 270):
        with b.at(T(cx, cy, 0), RZ(a), T(0, -S, 0)):
            tower_face(b, lod)
    with b.at(T(cx, cy, 0)):
        # corner turrets of the loggia stage: ledge, shaft with slits, flared capital
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, x1 = sorted((sx * 11.5, sx * 16.0))
                y0, y1 = sorted((sy * 11.5, sy * 16.0))
                b.box(x0, y0, z(68.4), x1, y1, z(81.0), 'StoneLight', grid=None if lod else (None, 3.15))
                if not lod:
                    b.box(x0 - 0.25, y0 - 0.25, z(68.0), x1 + 0.25, y1 + 0.25, z(68.6), 'StoneLight')
                    b.box(x0 - 0.3, y0 - 0.3, z(80.4), x1 + 0.3, y1 + 0.3, z(81.0), 'StoneLight')
        if not lod:
            for a in (0, 90, 180, 270):
                with b.at(RZ(a)):
                    for s in (-1, 1):
                        for k in range(3):
                            b.fill(rect_poly(s * 13.75, z(69.6 + 3.5 * k), 0.7, 2.0), -16.03, 'GlassD')
        # cornices, roof of the stage
        slab(b, 0, 0, 16.3, z(77.8), z(78.5))
        slab(b, 0, 0, 16.9, z(81.0), z(82.1))
        slab(b, 0, 0, 17.4, z(82.1), z(83.2))
        # glazed crown: tall middle box between stone piers, lower pavilions on the corners
        for a in (0, 90, 180, 270):
            with b.at(RZ(a), T(0, -9.0, 0)):
                b.rect((-9.0, 0, z(83.2)), (18.0, 0, 0), (0, 0, 9.2), 'GlassBlue', None if lod else (2.25, 3.07))
                for x in (-8.55, -4.2, 4.2, 8.55):
                    b.box(x - 0.45, -0.3, z(83.2), x + 0.45, 0.0, z(92.4), 'StoneLight', bottom=False)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, x1 = sorted((sx * 8.4, sx * 11.6))
                y0, y1 = sorted((sy * 8.4, sy * 11.6))
                b.box(x0, y0, z(83.2), x1, y1, z(88.2), 'GlassBlue', bottom=False)
                b.box(x0 - 0.3, y0 - 0.3, z(88.2), x1 + 0.3, y1 + 0.3, z(88.9), 'StoneLight')
                if not lod:
                    for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                        b.cbox(px, py, z(83.2), 0.5, 0.5, 5.0, 'StoneLight')
        for k, half in enumerate((10.0, 10.8, 11.6)):
            slab(b, 0, 0, half, z(92.4 + 0.86 * k), z(92.4 + 0.86 * (k + 1)))
        # pyramid roof and the lattice spire
        zr = z(95.0)
        b.loft([[(-10.0, -10.0, zr), (10.0, -10.0, zr), (10.0, 10.0, zr), (-10.0, 10.0, zr)], [(0, 0, zr + 6.5)]], 'RoofMetal')
        zs = zr + 6.3
        if lod:
            b.cyl(0, 0, zs, 0.35, 9.5, 'Steel', seg=4, r1=0.05)
        else:
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                b.bar((sx * 1.0, sy * 1.0, zs), (sx * 0.12, sy * 0.12, zs + 8.0), 0.09, 'Steel')
            for k in range(1, 5):
                r = 1.0 - 0.88 * k / 5
                zz = zs + 8.0 * k / 5
                ring = [(-r, -r, zz), (r, -r, zz), (r, r, zz), (-r, r, zz)]
                for p0, p1 in zip(ring, ring[1:] + ring[:1]):
                    b.bar(p0, p1, 0.06, 'Steel')
            b.cyl(0, 0, zs + 8.0, 0.05, 2.4, 'Steel', seg=5)
            b.cbox(0, 0, zs + 10.4, 0.35, 0.35, 0.35, 'Lamp')


# ---------------------------------------------------------------------------------------------- podium
def bay_wall(b, x0, x1, z0, h, nb, lod, rows=2, blind=(), mat='StoneLight'):
    """Two-storey stone front in the current frame (wall on y = 0 facing -y): piers, big square windows, blind panels."""
    b.rect((x0, 0, BASE), (x1 - x0, 0, 0), (0, 0, z0 + h - BASE), mat, None if lod else G)
    bay = (x1 - x0) / nb
    for k in range(nb):
        xm = x0 + bay * (k + 0.5)
        if k in blind:
            if not lod:
                o = rect_poly(xm, z0 + 1.2, bay - 1.6, h - 3.0)
                b.fill(o, -0.03, 'Stone', tint=0.95)
                b.frame(o, -0.03, 0.2, 0.08, 'StoneLight')
            continue
        for r in range(rows):
            zz = z0 + 0.9 + (h - 2.2) * r / rows
            hh = (h - 2.2) / rows - 1.0
            if lod:
                b.fill(rect_poly(xm, zz, bay - 1.5, hh), -0.04, 'GlassD')
            else:
                win(b, xm, zz, bay - 1.5, hh)
    if not lod:
        for k in range(nb + 1):
            xx = x0 + bay * k
            b.box(max(x0, xx - 0.4), -0.25, BASE, min(x1, xx + 0.4), 0.0, z0 + h - 0.9, 'StoneLight', bottom=False)
        b.box(x0 - 0.2, -0.45, z0 + h - 0.9, x1 + 0.2, 0.0, z0 + h, 'StoneLight')


def box_roof(b, x0, y0, x1, y1, z1, lod):
    if lod:
        b.rect((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'RoofFlat')
        return
    t = 0.45
    b.rect((x0 + t, y0 + t, z1 - 0.6), (x1 - x0 - 2 * t, 0, 0), (0, y1 - y0 - 2 * t, 0), 'RoofFlat')
    for (ax, ay, bx, by) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
        b.rect((ax, ay, z1), (bx - ax, 0, 0), (0, by - ay, 0), 'StoneLight')
    b.rect((x0 + t, y0 + t, z1 - 0.6), (0, y1 - y0 - 2 * t, 0), (0, 0, 0.6), 'StoneLight', None, 0.85)
    b.rect((x1 - t, y1 - t, z1 - 0.6), (0, -(y1 - y0 - 2 * t), 0), (0, 0, 0.6), 'StoneLight', None, 0.85)
    b.rect((x1 - t, y0 + t, z1 - 0.6), (-(x1 - x0 - 2 * t), 0, 0), (0, 0, 0.6), 'StoneLight', None, 0.85)
    b.rect((x0 + t, y1 - t, z1 - 0.6), (x1 - x0 - 2 * t, 0, 0), (0, 0, 0.6), 'StoneLight', None, 0.85)


def block(b, c, x0, y0, x1, y1, h, lod, fronts):
    """Podium block; fronts = {side: (bays, blind bays)} for 'n' (+y), 's' (-y), 'e' (+x), 'w' (-x)."""
    z1 = Z0 + h
    sides = {'s': ((x0, y0), 0, x1 - x0), 'e': ((x1, y0), 90, y1 - y0), 'n': ((x1, y1), 180, x1 - x0), 'w': ((x0, y1), 270, y1 - y0)}
    for k, (org, ang, L) in sides.items():
        if k not in fronts:
            continue
        nb, blind = fronts[k]
        with b.at(T(org[0], org[1], 0), RZ(ang)):
            bay_wall(b, 0, L, Z0, h, nb, lod, blind=blind)
    box_roof(b, x0, y0, x1, y1, z1, lod)
    if c is not None:
        c.box(x0, y0, BASE, x1, y1, z1, None, bottom=False)


def podium(b, c, lod=False):
    # middle block under the tower (the entrance front is on y = -8), with ears where the wings meet it
    block(b, c, -27.0, -62.0, 28.0, -8.0, H_POD, lod, {'s': (11, ()), 'e': (9, (0, 8)), 'w': (9, (0, 8)), 'n': (11, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10))})
    block(b, c, -27.0, -8.0, -21.5, 4.0, H_POD, lod, {'w': (2, ())})
    block(b, c, 22.5, -8.0, 28.0, 5.0, H_POD, lod, {'e': (2, ())})
    # the two front wings: big windows and blind panels to the street, window bays to the court
    block(b, c, -52.2, 4.0, -21.5, 47.0, H_POD, lod, {'n': (6, (0, 1)), 'e': (8, ()), 'w': (8, (3, 4)), 's': (6, (0, 1, 2, 3, 4, 5))})
    block(b, c, 22.5, 5.0, 53.2, 47.0, H_POD, lod, {'n': (6, (4, 5)), 'w': (8, ()), 'e': (8, (3, 4)), 's': (6, (0, 1, 2, 3, 4, 5))})
    # entrance pavilion: pilastered front with three tall glazed bays, cornice
    px0, px1, py = -10.0, 11.0, -2.5
    zt = Z0 + 12.6
    with b.at(T(px1, py, 0), RZ(180)):
        W = px1 - px0
        b.rect((0, 0, BASE), (W, 0, 0), (0, 0, zt - BASE), 'StoneLight', None if lod else G)
        for k in range(3):
            xm = W * (k + 0.5) / 3
            b.fill(rect_poly(xm, Z0 + 0.1, 4.6, 8.2), -0.04, 'GlassD')
            if not lod:
                b.frame(rect_poly(xm, Z0 + 0.1, 4.6, 8.2), -0.04, 0.22, 0.12, 'Bronze', closed=False)
                b.box(xm - 2.3, -0.1, Z0 + 4.3, xm + 2.3, -0.04, Z0 + 4.5, 'Bronze')
        if not lod:
            for k in range(4):
                xx = W * k / 3
                for dx in (-0.75, 0.75):
                    if 0.2 < xx + dx < W - 0.2:
                        b.box(xx + dx - 0.3, -0.35, Z0, xx + dx + 0.3, 0.0, zt - 1.4, 'StoneLight', bottom=False)
            b.box(-0.3, -0.7, zt - 1.4, W + 0.3, 0.0, zt - 0.7, 'StoneLight')
            b.box(-0.5, -1.0, zt - 0.7, W + 0.5, 0.0, zt, 'StoneLight')
    b.rect((px0, py, BASE), (0, -8.0 - py, 0), (0, 0, zt - BASE), 'StoneLight')
    b.rect((px1, -8.0, BASE), (0, py + 8.0, 0), (0, 0, zt - BASE), 'StoneLight')
    b.rect((px0, -8.0, zt), (px1 - px0, 0, 0), (0, py + 8.0, 0), 'RoofFlat')
    # porte-cochere: flat canopy on round bronze columns, globe lamps underneath
    cy0, cy1, zc = py, 9.5, Z0 + 6.3
    b.box(px0 + 0.5, cy0, zc, px1 - 0.5, cy1, zc + 0.8, 'StoneLight')
    if not lod:
        b.box(px0 + 0.3, cy0, zc + 0.8, px1 - 0.3, cy1 + 0.2, zc + 1.0, 'Bronze')
    for x in (px0 + 1.6, px1 - 1.6):
        for y in (1.5, 8.3):
            b.cyl(x, y, zg(x, y), 0.45, zc - zg(x, y), 'Bronze', seg=8 if lod else 14, caps=False)
            if c is not None:
                c.cbox(x, y, BASE, 0.9, 0.9, zc - BASE, None)
    if not lod:
        for x in (-5.0, 0.5, 6.0):
            for y in (1.5, 6.0):
                b.cyl(x, y, zc - 0.9, 0.03, 0.9, 'Steel', seg=4, caps=False)
                with b.at(T(x, y, zc - 1.25)):
                    b.lathe([(0.0, -0.35), (0.25, -0.25), (0.35, 0.0), (0.25, 0.25), (0.0, 0.35)], 8, 'Lamp')
    if c is not None:
        c.box(px0, -8.0, BASE, px1, py, zt, None, bottom=False)
        c.box(px0 + 0.5, cy0, zc, px1 - 0.5, cy1, zc + 0.8, None)


def court(b, c, lod=False):
    """Paved entrance court between the wings and the forecourt beyond, with the long cascade fountain on the axis."""
    xs = [-21.5, -14.0, -7.0, -2.5, 3.5, 8.0, 15.0, 22.5]
    ys = [-8.0, -2.5, 4.0, 11.0, 18.0, 25.0, 32.0, 39.0, 43.0, 50.0, 58.0]

    def skip(x, y):
        return -10.0 < x < 11.0 and y < -2.5

    drape(b, None if lod else c, xs, ys, lambda x, y: 'PavingDark' if (-2.5 < x < 3.5 or abs(y - 46.5) < 3.6) else 'Paving', skip=skip)
    # fountain: round head basin, then three stepped troughs
    # (measured on the orthophoto: basin of 5 m radius at v 28, three troughs from v 31 to 51)
    zf = max(zg(0.0, y) for y in (28.0, 34.0, 44.0, 51.0)) + 0.1
    with b.at(T(0.0, 28.0, 0)):
        b.cyl(0, 0, zf - 0.6, 5.0, 1.2, 'StoneLight', seg=10 if lod else 20)
        b.cyl(0, 0, zf + 0.6, 4.5, 0.03, 'Water', seg=10 if lod else 20)
        if not lod:
            b.cyl(0, 0, zf + 0.6, 0.9, 0.9, 'StoneLight', seg=10)
            with b.at(T(0, 0, zf + 1.5)):
                b.lathe([(0.12, 0.0), (0.07, 1.4), (0.2, 2.1), (0.0, 2.4)], 6, 'Jet')
    for k in range(3):
        y0, y1 = 33.2 + 6.1 * k, 38.9 + 6.1 * k
        zt = zf + 0.45 - 0.12 * k
        b.box(-2.5, y0, zf - 0.6, 2.5, y1, zt, 'StoneLight', bottom=False)
        b.rect((-2.1, y0 + 0.4, zt + 0.01), (4.2, 0, 0), (0, y1 - y0 - 0.8, 0), 'Water')
        if not lod:
            for j in range(4):
                with b.at(T(0.0, y0 + 1.2 + (y1 - y0 - 2.4) * j / 3, zt)):
                    b.lathe([(0.07, 0.0), (0.05, 0.8), (0.12, 1.2), (0.0, 1.35)], 5, 'Jet')
        if c is not None:
            c.box(-2.5, y0, zf - 0.6, 2.5, y1, zt, None, bottom=False)
    if c is not None:
        c.cbox(0.0, 28.0, zf - 0.6, 10.0, 10.0, 1.2, None)
    if not lod:
        for x in (-15.0, 16.0):
            for y in (8.0, 22.0, 36.0, 52.0):
                z = zg(x, y) + 0.1
                b.cyl(x, y, z, 0.09, 4.2, 'Bronze', seg=6)
                b.cbox(x, y, z + 4.2, 0.5, 0.5, 0.5, 'Lamp')


ROTUNDA = (-53.0, -56.0)           # centre of the glass drum, from the roof ring on the orthophoto (it was -57, -58)


def rotunda(b, c, lod=False):
    """Three-storey glass drum at the south corner (replaces the round baked building)."""
    cx, cy, r, h = ROTUNDA[0], ROTUNDA[1], 15.0, 12.5
    z0 = max(zg(cx + r * cos(a), cy + r * sin(a)) for a in (0, 1.57, 3.14, 4.71)) + 0.1
    seg = 12 if lod else 28
    bands = ((BASE - z0, 1.0, 'StoneLight'), (1.0, 4.1, 'GlassRot'), (4.1, 5.0, 'Bronze'), (5.0, 8.1, 'GlassRot'), (8.1, 9.0, 'Bronze'),
             (9.0, 11.6, 'GlassRot'), (11.6, h, 'StoneLight'))
    with b.at(T(cx, cy, 0)):
        for za, zb_, m in bands:
            b.cyl(0, 0, z0 + za, r, zb_ - za, m, seg=seg, caps=False, smooth=False)
        b.cyl(0, 0, z0 + h - 0.6, r - 0.4, 0.02, 'RoofFlat', seg=seg)
        b.cyl(0, 0, z0 + h - 0.6, 5.0, 2.4, 'Grey', seg=10 if lod else 16)
        if not lod:
            for k in range(seg):
                a = 2 * pi * (k + 0.5) / seg
                b.box(r * cos(a) - 0.1, r * sin(a) - 0.1, z0 + 1.0, r * cos(a) + 0.1, r * sin(a) + 0.1, z0 + 11.6, 'Bronze', bottom=False)
    if c is not None:
        c.cyl(cx, cy, BASE, r, z0 + h - BASE, None, seg=12)


POOL = [(38, -28), (48, -21), (60, -21), (70, -30), (74, -45), (71, -62), (64, -76), (54, -86), (42, -87), (33, -72), (32, -55), (34, -38)]
CANAL = [(42.0, -86.0), (35.0, -84.0), (20.0, -79.0), (0.0, -75.5), (-20.0, -77.5), (-40.0, -81.0), (-62.0, -86.0)]


def pool(b, c, lod=False):
    """Pool behind the hotel with its island kiosk, and the canal along the back in three stepped reaches."""
    # kidney-shaped lake traced on the orthophoto (it was a 46 x 38 m ellipse 13 m too far south-east)
    ring = ccw(smooth_closed(POOL, 1 if lod else 2))
    seg = len(ring)
    zw = max(zg(x, y) for x, y in ring) + 0.2
    b.cap(ring, zw, 'Water')
    out = offset_closed(ring, 0.7)
    for k in range(seg):
        k1 = (k + 1) % seg
        b.add([(ring[k][0], ring[k][1], zw + 0.3), (ring[k1][0], ring[k1][1], zw + 0.3), (out[k1][0], out[k1][1], zw + 0.3), (out[k][0], out[k][1], zw + 0.3)],
              [(3, 2, 1, 0)], 'StoneLight')
        b.add([(out[k][0], out[k][1], zw - 1.6), (out[k1][0], out[k1][1], zw - 1.6), (out[k1][0], out[k1][1], zw + 0.3), (out[k][0], out[k][1], zw + 0.3)],
              [(0, 1, 2, 3)], 'StoneLight')
        b.add([(ring[k][0], ring[k][1], zw - 0.2), (ring[k1][0], ring[k1][1], zw - 0.2), (ring[k1][0], ring[k1][1], zw + 0.3), (ring[k][0], ring[k][1], zw + 0.3)],
              [(3, 2, 1, 0)], 'StoneLight', tint=0.85)
    if c is not None:
        # a kerb, as at Sami Abdulrahman: 0.45 m over the rim, so nobody steps in; no lid (the player walked on the water)
        for k in range(seg):
            k1 = (k + 1) % seg
            c.add([(out[k][0], out[k][1], zw - 1.6), (out[k1][0], out[k1][1], zw - 1.6), (out[k1][0], out[k1][1], zw + 0.75),
                   (out[k][0], out[k][1], zw + 0.75)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
            c.add([(ring[k][0], ring[k][1], zw - 0.2), (ring[k1][0], ring[k1][1], zw - 0.2), (ring[k1][0], ring[k1][1], zw + 0.75),
                   (ring[k][0], ring[k][1], zw + 0.75)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
    # island: ring terrace, round kiosk under a cone roof, footbridge to the hotel side
    ix, iy = 44.0, -63.0
    with b.at(T(ix, iy, 0)):
        b.cyl(0, 0, zw - 0.3, 10.0, 0.7, 'StoneLight', seg=10 if lod else 24)
        b.cyl(0, 0, zw + 0.4, 3.6, 0.25, 'Paving', seg=10 if lod else 16)
        for k in range(8):
            a = 2 * pi * k / 8
            b.cyl(3.0 * cos(a), 3.0 * sin(a), zw + 0.65, 0.16, 3.2, 'StoneLight', seg=6, caps=False)
        with b.at(T(0, 0, zw + 3.85)):
            b.lathe([(4.0, 0.0), (3.9, 0.25), (0.5, 2.3), (0.0, 2.9)], 8 if lod else 16, 'RoofBrown', smooth=False)
        if not lod:
            for k in range(12):
                a = 2 * pi * k / 12
                b.cbox(9.0 * cos(a), 9.0 * sin(a), zw + 0.4, 1.0, 1.0, 0.5, 'StoneDark')
    d = (-1.0, 0.0)                                      # the bridge leaves the island towards the hotel's deck
    with b.at(T(ix, iy, 0), RZ(degrees(atan2(d[1], d[0])))):
        b.box(9.7, -1.2, zw + 0.25, 14.5, 1.2, zw + 0.5, 'Paving')
        b.box(12.8, -1.2, zw - 1.6, 14.5, 1.2, zw + 0.25, 'StoneLight', bottom=False)   # shore abutment: the far end sat 0.9 m over the ground
        if not lod:
            for s in (-1.2, 1.1):
                b.box(9.7, s, zw + 0.5, 14.5, s + 0.1, zw + 1.4, 'StoneLight', bottom=False)
    if c is not None:
        with c.at(T(ix, iy, 0), RZ(180.0)):
            c.box(9.7, -1.2, zw - 0.3, 14.5, 1.2, zw + 0.5, None)
            for s_ in (-1.2, 1.1):                      # the bridge parapets keep walkers out of the water
                c.box(9.7, s_, zw + 0.5, 14.5, s_ + 0.1, zw + 1.4, None, bottom=False)
        c.cyl(ix, iy, zw - 0.3, 10.0, 0.7, None, seg=10)
        for k in range(20):                             # island edge kerb, open where the bridge lands (towards -x)
            a0, a1 = 2 * pi * k / 20, 2 * pi * (k + 1) / 20
            if abs(((a0 + a1) / 2) - pi) < radians(14):
                continue
            q0 = (ix + 9.9 * cos(a0), iy + 9.9 * sin(a0))
            q1 = (ix + 9.9 * cos(a1), iy + 9.9 * sin(a1))
            c.add([(q0[0], q0[1], zw + 0.4), (q1[0], q1[1], zw + 0.4), (q1[0], q1[1], zw + 0.85), (q0[0], q0[1], zw + 0.85)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], None)
    if not lod:
        for jx, jy in ((62.0, -40.0), (64.0, -60.0), (52.0, -36.0)):
            with b.at(T(jx, jy, zw)):
                b.lathe([(0.15, 0.0), (0.08, 2.6), (0.3, 3.6), (0.0, 4.0)], 6, 'Jet')
    # canal
    pts = CANAL                                          # 11 m of water, from the lake to the foot of the rotunda
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = hypot(xb - xa, yb - ya)
        zc = max(zg(xa, ya), zg(xb, yb), zg((xa + xb) / 2, (ya + yb) / 2)) + 0.15
        tr = (T(xa, ya, 0), RZ(degrees(atan2(yb - ya, xb - xa))))
        with b.at(*tr):
            b.rect((-0.8, -5.5, zc), (L + 1.6, 0, 0), (0, 11.0, 0), 'Water')
            for s in (-6.1, 5.5):
                b.box(-0.9, s, zc - 1.4, L + 0.9, s + 0.6, zc + 0.3, 'StoneLight', bottom=False)
            if (xb, yb) == pts[-1]:
                b.box(L - 0.3, -6.1, zc - 1.4, L + 0.3, 6.1, zc + 0.3, 'StoneLight', bottom=False)
        if c is not None:
            with c.at(*tr):
                for s in (-6.1, 5.5):                   # kerb 0.45 m over the drawn wall: walkers got into the canal
                    c.box(-0.9, s, zc - 1.4, L + 0.9, s + 0.6, zc + 0.75, None, bottom=False)
                for x_ in (-0.9, L + 0.3):              # both ends of each reach closed
                    c.box(x_, -6.1, zc - 1.4, x_ + 0.6, 6.1, zc + 0.75, None, bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=5)
        with b.at(RZ(ROT)):
            if lod:
                podium(b, None, True)
                tower(b, None, True)
                court(b, None, True)
                rotunda(b, None, True)
                pool(b, None, True)
            else:
                with c.at(RZ(ROT)):
                    podium(b, c, False)
                    tower(b, c, False)
                    court(b, c, False)
                    rotunda(b, c, False)
                    pool(b, c, False)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=10, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                lake=[tuple(round(v, 1) for v in LB(x, y)) for x, y in POOL], canal=[tuple(round(v, 1) for v in LB(x, y)) for x, y in CANAL],
                origin='frame centre of the group sheet sites/divan_erbil.json (world x -2878.98, z -816.84), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Hotel: no lettering (the plaque on the top cornice is left out). Neutral in-game name needed.',
                       'Hide baked roofs / clear props under: the hotel outline (OSM way 804271104, 5561 m2 baked) with the 267 m2 roof and the '
                       '34 m2 box on it; the round 638 m2 building at Blender %s (now the glass rotunda); the entrance court + forecourt paving '
                       '(Blender corners %s %s %s %s); the lake (`lake`, Blender XY outline) and the canal behind the hotel (12 m wide '
                       'along `canal`).' % (LB(*ROTUNDA), LB(-21.5, -8), LB(22.5, -8), LB(22.5, 58), LB(-21.5, 58)),
                       'rev 2 (orthophoto check): kidney lake 42 x 66 m with the island kiosk at its west side and a bridge to the bank; '
                       'canal moved 13 m towards the hotel and lengthened to the rotunda; court basin at v 28 with three troughs to v 51; '
                       'front wings 5 m longer; rotunda centre moved 4.5 m, radius 15; tower 2.5 m nearer the front. Not built yet: the '
                       'timber deck behind the tower and the blue-glass half-ring annex at the foot of the rotunda (no measured outline).',
                       'The court paving is draped 10 cm over the baked ground (collider included); pool and canal are water surfaces 15-20 cm '
                       'above the ground inside stone rims (rims in the collider): baked crowd walks crossing them need clearCrowd.',
                       'Tower centre Blender %s, 30 m square, top cornice 95 m, spire tip ~113 m above the floor datum %.1f.' % (LB(TWR[0], TWR[1]), Z0)])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
