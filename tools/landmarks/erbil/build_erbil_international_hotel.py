"""Erbil International Hotel (locally "Sheraton"), Erbil - built in live Blender from refs/erbil-international-hotel
(18 photos: 01 orthophoto, 03-05 drone views, 07 west garden, 08 / 13 the south end, 16-18 crops).

Absolute world heights (groundY 0) in the group frame of sites/erbil_international_hotel.json (Blender X east, Y north).
A 15-storey slab, 59 x 22.5 m, its long sides saw-toothed in plan and all blue glass, its south end a silver panelled
pier with dark green glass strips standing two storeys up on round columns over the entrance; a leaning steel frame and
a mast on the roof. West of it the three-storey beige podium wing with a ribbed silver dome; east the low service
blocks. In the garden: the pool, a round fountain, the lawn island of the entrance drive, three octagonal pavilions under
red tiled roofs, two long car shelters on the south boundary.
Every building stands on the highest ground under it; walls run below the lowest ground. No lettering, no emblems.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'erbil_international_hotel'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/erbil_international_hotel.json'))
_TR = SITE['terrain']
_REF = {o['osm']: [tuple(p) for p in o['blender'][:-1]] for o in SITE['refOutlines']}
_OBS = eplan.site_obstacles(SITE)
TC = (sum(p[0] for p in _REF['way/1029272121']) / len(_REF['way/1029272121']),
      sum(p[1] for p in _REF['way/1029272121']) / len(_REF['way/1029272121']))
ROT = 12.0                         # the slab's long axis points to bearing 348 deg
HW, HL = 11.25, 29.5               # half width, half length of the slab
H_PIL, FL, NF = 8.5, 3.4, 13       # two-storey pilotis zone, 13 room floors
H_ROOF = H_PIL + FL * NF           # 52.7 m
# garden features measured on orthophoto 01 (0.241 m/px), Blender XY
PAVILIONS = ((-63.7, -39.5, 12.0), (-71.4, -54.4, 8.4), (-52.6, -53.9, 7.7))
SHEDS = ((-34.0, -71.3, -1.5, -64.8), (-71.4, -81.4, -1.5, -75.6))
LAWNS = ((-18.0, -37.0, 8.0, -20.0), (-18.0, -58.5, 6.0, -42.0), (-83.0, -25.0, -54.5, -3.0))     # x0, y0, x1, y1

PAL = {
    'GlassBlue': dict(colour='#345a80', jitter=0.14),
    'GlassGreen': dict(colour='#2f4a44', jitter=0.05),
    'GlassLobby': dict(colour='#26323a', jitter=0.04),
    'Silver': dict(colour='#aeb6bb', jitter=0.03, rough=0.45, metal=0.2),
    'Beige': dict(colour='#dcd3c2', jitter=0.025, noise=0.03, detail='stone'),
    'Soffit': dict(colour='#b8b4a8', jitter=0.02),
    'Column': dict(colour='#b8b8b4', rough=0.5),
    'Roof': dict(colour='#8f918f', jitter=0.03),
    'Plant': dict(colour='#9c9e9c', jitter=0.05),
    'Steel': dict(colour='#c4c8cb', rough=0.4),
    'DomeSilver': dict(colour='#b9bcc0', rough=0.35, metal=0.3),
    'RedTile': dict(colour='#b5432e', jitter=0.06, noise=0.05),
    'White': dict(colour='#ecebe6', jitter=0.02),
    'Water': dict(colour='#3fb4c4', rough=0.08),
    'Deck': dict(colour='#d9cfbe', jitter=0.03),
    'Grass': dict(colour='#5f8f45', jitter=0.05),
    'Kerb': dict(colour='#c9c2b4', jitter=0.03),
    'Shed': dict(colour='#8d9499', rough=0.5, jitter=0.03),
    'Jet': dict(colour='#e8f1f2', rough=0.3, emit=0.3),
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


_CA, _SA = cos(radians(ROT)), sin(radians(ROT))


def W(u, v):
    """Tower frame (u across, v along the slab towards the north end) -> Blender XY."""
    return (TC[0] + u * _CA - v * _SA, TC[1] + u * _SA + v * _CA)


def zg(u, v):
    return terrain(*W(u, v))


def tower(b, c, z0, zb, lod=False):
    zp, zr = z0 + H_PIL, z0 + H_ROOF
    nst = 14
    sl = 2 * HL / nst
    # long sides: saw-toothed blue glass, a stack of panels on every tooth
    for s in (-1, 1):
        for k in range(nst):
            va, vb = -HL + sl * k, -HL + sl * (k + 1)
            pa, pb, pr = (s * (HW - 1.2), va), (s * HW, vb), (s * (HW - 1.2), vb)
            for f in range(1 if lod else NF):
                za = zp + (zr - zp) * f / (1 if lod else NF)
                zc = zp + (zr - zp) * (f + 1) / (1 if lod else NF)
                tint = 1.0 if lod else (1.12 if (k + f) % 2 else 0.9)
                b.face_to([(pa[0], pa[1], za), (pb[0], pb[1], za), (pb[0], pb[1], zc), (pa[0], pa[1], zc)], 'GlassBlue', (s * 80, (va + vb) / 2, za), tint=tint)
            b.face_to([(pb[0], pb[1], zp), (pr[0], pr[1], zp), (pr[0], pr[1], zr), (pb[0], pb[1], zr)], 'GlassBlue', (s * HW, vb + 50, zp), tint=0.8)
        # base under the glass, behind the pilotis zone: beige stone down into the ground
        b.face_to([(s * HW, -HL + 12.0, zb), (s * HW, HL, zb), (s * HW, HL, zp), (s * HW, -HL + 12.0, zp)], 'Beige', (s * 80, 0, zp))
    # the two ends: silver panelled piers with dark green glass strips; the south one starts above the pilotis
    for s, zlo in ((-1, zp), (1, zb)):
        y0, y1 = sorted((s * (HL - 1.0), s * (HL + 1.0)))
        b.box(-HW - 0.3, y0, zlo, HW + 0.3, y1, zr + 0.6, 'Silver', grid=None if lod else (1.5, 1.7), bottom=(s < 0))
        with b.at(T(0, s * (HL + 1.0), 0), RZ(0 if s < 0 else 180)):
            for xx, wd in ((-5.6, 1.0), (5.6, 1.0), (-10.9, 0.5), (10.9, 0.5)):
                b.fill(rect_poly(xx, zlo + 0.6, wd, zr - zlo - 1.2), -0.03, 'GlassGreen')
    # under the south end: soffit, round columns, the glazed lobby wall behind them
    b.add([(-HW, -HL, zp), (HW, -HL, zp), (HW, -HL + 12.0, zp), (-HW, -HL + 12.0, zp)], [(3, 2, 1, 0)], 'Soffit')
    b.add([(-HW, -HL + 12.0, zb), (HW, -HL + 12.0, zb), (HW, -HL + 12.0, zp), (-HW, -HL + 12.0, zp)], [(0, 1, 2, 3)], 'GlassLobby')
    cols = [(-8.0, -HL + 1.6), (-2.7, -HL + 1.6), (2.7, -HL + 1.6), (8.0, -HL + 1.6), (-8.0, -HL + 8.4), (8.0, -HL + 8.4)]
    for u, v in cols:
        g = zg(u, v)
        b.cyl(u, v, g - 0.3, 0.6, zp - g + 0.3, 'Column', seg=8 if lod else 14, caps=False)
        if c is not None:
            c.cyl(u, v, g - 0.3, 0.6, zp - g + 0.3, None, seg=6)
    # roof: slab, plant, the leaning frame round the edge, the mast
    b.rect((-HW, -HL, zr), (2 * HW, 0, 0), (0, 2 * HL, 0), 'Roof')
    b.cbox(0.0, 6.0, zr, 12.0, 16.0, 3.2, 'Plant')
    b.cbox(2.0, -14.0, zr, 9.0, 7.0, 2.4, 'Plant')
    ring = [(-HW, -HL - 1.0), (HW, -HL - 1.0), (HW, HL + 1.0), (-HW, HL + 1.0)]
    if not lod:
        for i in range(4):
            (xa, ya), (xb, yb) = ring[i], ring[(i + 1) % 4]
            L = hypot(xb - xa, yb - ya)
            nx, ny = (yb - ya) / L, -(xb - xa) / L
            m = max(2, int(L / 3.0))
            for k in range(m + 1):
                x, y = xa + (xb - xa) * k / m, ya + (yb - ya) * k / m
                b.bar((x, y, zr + 0.5), (x + nx * 0.9, y + ny * 0.9, zr + 3.0), 0.08, 'Steel')
            for off, z in ((0.9, 3.0), (0.45, 1.75)):
                b.bar((xa + nx * off, ya + ny * off, zr + z), (xb + nx * off, yb + ny * off, zr + z), 0.09, 'Steel')
        # lattice mast, a little west of the middle
        with b.at(T(-2.0, 4.0, zr + 3.2)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.bar((sx * 0.7, sy * 0.7, 0.0), (sx * 0.15, sy * 0.15, 11.0), 0.07, 'Steel')
            for k in range(1, 5):
                r = 0.7 - 0.55 * k / 5
                zz = 11.0 * k / 5
                for (xa, ya), (xb, yb) in (((-r, -r), (r, -r)), ((r, -r), (r, r)), ((r, r), (-r, r)), ((-r, r), (-r, -r))):
                    b.bar((xa, ya, zz), (xb, yb, zz), 0.05, 'Steel')
            b.cyl(0, 0, 11.0, 0.05, 2.5, 'Steel', seg=4)
    else:
        b.cyl(-2.0, 4.0, zr + 3.2, 0.25, 12.0, 'Steel', seg=4, r1=0.05)
    if c is not None:
        c.box(-HW, -HL + 12.0, zb, HW, HL + 1.0, zr, None, bottom=False)
        c.box(-HW, -HL - 1.0, zp, HW, -HL + 12.0, zr, None)


def podium(b, c, z0, zb, lod=False):
    """West wing: three storeys of beige stone with tall dark windows, the ribbed silver dome on its roof."""
    u0, u1, v0, v1, h = -HW - 23.0, -HW, -21.0, 19.0, 11.0
    b.box(u0, v0, zb, u1, v1, z0 + h, 'Beige', top='Roof', grid=None if lod else (3.3, 3.6), bottom=False)
    for M, L in ((T(u0, v1, 0) @ RZ(-90), v1 - v0), (T(u0, v0, 0), u1 - u0), (T(u1, v1, 0) @ RZ(180), u1 - u0)):
        with b.at(M):
            n = max(2, int(L / 3.3))
            for k in range(n):
                xm = L * (k + 0.5) / n
                if lod:
                    continue
                for zz, hh in ((1.0, 3.0), (5.4, 4.6)):
                    b.fill(rect_poly(xm, z0 + zz, 1.5, hh), -0.03, 'GlassLobby')
            if lod:
                b.fill(rect_poly(L / 2, z0 + 1.0, L - 2.0, 9.0), -0.03, 'GlassLobby', tint=1.5)
    if not lod:
        b.box(u0 - 0.2, v0 - 0.2, z0 + h, u1, v1 + 0.2, z0 + h + 0.7, 'Beige', bottom=False)
    dc = (u0 + 11.0, -5.0)
    with b.at(T(dc[0], dc[1], z0 + h)):
        b.cyl(0, 0, 0, 8.3, 0.9, 'White', seg=10 if lod else 20)
        prof = [(8.0, 0.9), (7.2, 2.4), (5.4, 3.8), (2.6, 4.7), (0.0, 4.9)]
        b.lathe(prof, 10 if lod else 20, 'DomeSilver', smooth=False)
        if not lod:
            for k in range(20):
                a = 2 * pi * k / 20
                b.tube([(r * cos(a) * 1.01, r * sin(a) * 1.01, z + 0.05) for r, z in prof], 0.07, 'Steel', seg=3, caps=False)
    if c is not None:
        c.box(u0, v0, zb, u1, v1, z0 + h, None, bottom=False)


def low_block(b, c, ring, h, lod=False):
    P = ccw(ring)
    zs = [terrain(*p) for p in P]
    z0, zb = max(zs) + 0.05, min(zs) - 1.5
    b.prism(P, zb, z0 + h, 'Beige', top='Roof', grid=None if lod else (3.3, 3.4))
    if not lod:
        n = len(P)
        for i in range(n):
            a, e = P[i], P[(i + 1) % n]
            L = hypot(e[0] - a[0], e[1] - a[1])
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
                for k in range(max(1, int(L / 4.0))):
                    b.fill(rect_poly(L * (k + 0.5) / max(1, int(L / 4.0)), z0 + 1.2, 1.6, min(h - 2.6, 5.5)), -0.03, 'GlassLobby')
    if c is not None:
        c.prism(P, zb, z0 + h, None)


def garden(b, c, lod=False):
    # pool: water inside a stone rim on a pale deck
    P = ccw(_REF['way/303625262'])
    zw = max(terrain(*p) for p in P) + 0.12
    b.cap(P, zw, 'Water')
    out = offset_closed(P, 0.4)
    deck = offset_closed(P, 5.0)
    n = len(P)
    for i in range(n):
        j = (i + 1) % n
        b.add([(P[i][0], P[i][1], zw + 0.1), (P[j][0], P[j][1], zw + 0.1), (out[j][0], out[j][1], zw + 0.1), (out[i][0], out[i][1], zw + 0.1)], [(3, 2, 1, 0)], 'Kerb')
        b.add([(P[j][0], P[j][1], zw - 0.3), (P[i][0], P[i][1], zw - 0.3), (P[i][0], P[i][1], zw + 0.1), (P[j][0], P[j][1], zw + 0.1)], [(0, 1, 2, 3)], 'Kerb', tint=0.85)
        b.add([(out[i][0], out[i][1], zw + 0.1), (out[j][0], out[j][1], zw + 0.1), (deck[j][0], deck[j][1], zw + 0.1), (deck[i][0], deck[i][1], zw + 0.1)], [(3, 2, 1, 0)], 'Deck')
        g = min(terrain(*deck[i]), terrain(*deck[j])) - 0.5
        b.add([(deck[i][0], deck[i][1], g), (deck[j][0], deck[j][1], g), (deck[j][0], deck[j][1], zw + 0.1), (deck[i][0], deck[i][1], zw + 0.1)], [(0, 1, 2, 3)], 'Kerb')
    if c is not None:
        c.prism(deck, zw - 0.6, zw + 0.1, None)
    # round fountain in the west garden, the lawn island of the entrance drive
    F = _REF['way/1352429713']
    fx, fy = sum(p[0] for p in F) / len(F), sum(p[1] for p in F) / len(F)
    zf = max(terrain(fx + 4.4 * cos(a), fy + 4.4 * sin(a)) for a in (0, 1.57, 3.14, 4.71))
    b.cyl(fx, fy, zf - 0.6, 4.6, 1.1, 'Kerb', seg=10 if lod else 20)
    b.cyl(fx, fy, zf + 0.5, 4.2, 0.03, 'Water', seg=10 if lod else 20)
    if not lod:
        for k in range(9):
            a = 2 * pi * k / 8
            r = 0.0 if k == 8 else 2.4
            with b.at(T(fx + r * cos(a), fy + r * sin(a), zf + 0.5)):
                b.lathe([(0.08, 0.0), (0.05, 1.6 if r else 2.8), (0.14, 2.1 if r else 3.5), (0.0, 2.3 if r else 3.8)], 5, 'Jet')
    if c is not None:
        c.cyl(fx, fy, zf - 0.6, 4.6, 1.1, None, seg=8)
    I = _REF['way/1352429696']
    ix, iy = sum(p[0] for p in I) / len(I), sum(p[1] for p in I) / len(I)
    ir = 12.0
    seg = 12 if lod else 28
    ring = [(ix + ir * cos(2 * pi * k / seg), iy + ir * sin(2 * pi * k / seg)) for k in range(seg)]
    eplan.drape(b, ring, terrain, 'Grass', off=0.14, step=6.0)
    for k in range(seg):
        a, e = ring[k], ring[(k + 1) % seg]
        eplan._wall(b, None, a, e, 0.35, None, 0.22, terrain, 'Kerb', solid=False)
    # lawns of the west garden (orthophoto 01) and the round lawn the fountain stands in; baked walks keep their surface
    pool_c = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))

    def lawn_ok(x, y):
        return (all(eplan.obstacle_hit((x + dx_, y + dy_), _OBS, 0.5) is None for dx_ in (-0.8, 0.0, 0.8) for dy_ in (-0.8, 0.0, 0.8))
                and hypot(x - fx, y - fy) > 4.8
                and not (abs(x - pool_c[0]) < 18.5 and abs(y - pool_c[1]) < 13.5)
                and all(hypot(x - px, y - py) > pr + 0.4 for px, py, pr in PAVILIONS))
    st = 9.0 if lod else 1.6
    for x0, y0, x1, y1 in LAWNS:
        eplan.drape(b, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], terrain, 'Grass', off=0.14, step=st, keep=lawn_ok)
    eplan.drape(b, [(fx + 12.0 * cos(2 * pi * k / 20), fy + 12.0 * sin(2 * pi * k / 20)) for k in range(20)], terrain, 'Grass',
                off=0.14, step=st, keep=lawn_ok)
    if not lod:
        palms = [(fx + 10.3 * cos(a), fy + 10.3 * sin(a)) for a in (0.4, 1.5, 2.6, 3.7, 4.8, 5.9)]
        palms += [(-15.0, -38.5), (-6.0, -38.5), (3.0, -38.5), (-12.0, -21.5), (2.0, -21.5), (-80.0, -8.0), (-70.0, -22.0), (-58.0, -6.0)]
        for x, y in palms:
            if eplan.obstacle_hit((x, y), _OBS, 0.6) is None:
                eplan._tree(b, c, x, y, terrain(x, y), 'palm', 7.5, 4.6, lod)
    # two long car shelters on the south boundary: sheet roofs on posts
    for x0, y0, x1, y1 in SHEDS:
        zs = max(terrain(x0, y0), terrain(x1, y1), terrain((x0 + x1) / 2, (y0 + y1) / 2))
        b.box(x0, y0, zs + 2.5, x1, y1, zs + 2.7, 'Shed')
        if not lod:
            m = int((x1 - x0) / 6.0)
            for k in range(m + 1):
                x = x0 + (x1 - x0) * k / m
                for y in (y0 + 0.3, y1 - 0.3):
                    if eplan.obstacle_hit((x, y), _OBS, 0.2) is None:
                        b.cyl(x, y, terrain(x, y) - 0.2, 0.07, zs + 2.5 - terrain(x, y) + 0.2, 'Steel', seg=4, caps=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    levels = {}
    for lod in (False, True):
        b = B(seed=16)
        cc = None if lod else c
        zs = [zg(u, v) for u in (-HW - 23, -HW, 0, HW) for v in (-HL, -10, 10, HL)]
        z0, zb = max(zs) + 0.05, min(zs) - 1.5
        with b.at(T(TC[0], TC[1], 0), RZ(ROT)):
            if cc is not None:
                with cc.at(T(TC[0], TC[1], 0), RZ(ROT)):
                    tower(b, cc, z0, zb, lod)
                    podium(b, cc, z0, zb, lod)
            else:
                tower(b, None, z0, zb, lod)
                podium(b, None, z0, zb, lod)
            # porte-cochere: a flat white canopy on two round columns, east of the entrance
            b.box(HW, -HL + 2.5, z0 + 5.0, HW + 15.0, -HL + 8.5, z0 + 5.45, 'White')
            for v in (-HL + 3.4, -HL + 7.6):
                g = zg(HW + 13.6, v)
                b.cyl(HW + 13.6, v, g - 0.3, 0.3, z0 + 5.0 - g + 0.3, 'Column', seg=8, caps=False)
                if cc is not None:
                    with cc.at(T(TC[0], TC[1], 0), RZ(ROT)):
                        cc.cyl(HW + 13.6, v, g - 0.3, 0.3, 3.0, None, seg=6)
        low_block(b, cc, _REF['way/781289136'], 9.0, lod)
        low_block(b, cc, _REF['way/781289446'], 7.0, lod)
        for x, y, r in PAVILIONS:
            zs_ = [terrain(x + r * cos(a), y + r * sin(a)) for a in (0, 1.57, 3.14, 4.71)]
            zp_, zl_ = max(zs_) + 0.05, min(zs_) - 1.0
            wall, rise = 3.6, r * 0.42
            with b.at(T(x, y, 0), RZ(22.5)):
                b.cyl(0, 0, zl_, r - 1.2, zp_ + wall - zl_, 'Beige', seg=8, smooth=False, caps=False)
                with b.at(T(0, 0, zp_)):
                    b.lathe([(r, wall - 0.25), (r, wall), (r * 0.3, wall + rise), (r * 0.3, wall + rise + 0.9), (0.0, wall + rise + 0.9 + r * 0.14)],
                            8, 'RedTile', smooth=False)
                    b.cyl(0, 0, wall - 0.25, r, 0.02, 'Soffit', seg=8, smooth=False)
                if not lod:
                    for k in range(8):
                        with b.at(RZ(45.0 * k)):
                            wd = 2 * (r - 1.2) * sin(pi / 8) * 0.55
                            b.fill(rect_poly(0.0, zp_ + 0.6, wd, 2.4), -(r - 1.2) * cos(pi / 8) - 0.03, 'GlassLobby')
            if cc is not None:
                cc.cyl(x, y, zl_, r - 1.2, zp_ + wall - zl_, None, seg=8)
        garden(b, cc, lod)
        levels = dict(floor=round(z0, 2), roof=round(z0 + H_ROOF, 2))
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
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), levels=levels,
                origin='frame centre of the group sheet sites/erbil_international_hotel.json (world x 202.82, z 954.83), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Hotel tower (roof %.1f world, about 53 m above the ground), west podium wing with the dome, the two low east blocks '
                       '(OSM ways 781289136, 781289446), pool, fountain, lawn island, three red-roofed pavilions and two car shelters in '
                       'one model. Hide the three baked roofs inside the group outline (1054, 858 and 229 m2) and clear the props under '
                       'every part; the garden lawns, palms and paths stay baked.' % (levels['roof'],),
                       'The south end of the tower stands on six round columns over the entrance (8.5 m clear, columns in the collider): '
                       'walk under it. Garden features at Blender XY: pavilions %s (x, y, radius), pool on OSM way 303625262, fountain on '
                       'way 1352429713, lawn island on way 1352429696, car shelters %s (x0, y0, x1, y1): check each against baked walks - '
                       'seven baked footways cross the garden.' % (PAVILIONS, SHEDS),
                       'The two long car shelters are real (orthophoto 01). OSM maps their roofs as buildings, so the bake shows '
                       'them as shops: hide the baked buildings under both shelters, at about (-17.8, -68.1) and along y -78.5 from '
                       'x -71 to -1.5 (among them the two-storey one at (-32.9, -78.5) and the 128 m2 one at (-66.2, -78.7)).',
                       'West garden: three lawns %s (x0, y0, x1, y1) and a round lawn of 12 m radius about the fountain, draped on '
                       'the ground with the baked walks left open, and fourteen palms.' % (LAWNS,),
                       'No lettering and no emblems (the sign squares on the south end, the roof sculptures and the hotel name are left '
                       'out). Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
