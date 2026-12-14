"""MRF Quattro Towers, Gulan Street, Erbil — built in live Blender from refs/mrf-quattro (20 photos + aerials).

Absolute world heights (groundY 0) in the group frame of sites/mrf_quattro.json. Four identical 30-storey L-shaped
towers (122 m) mirrored about both site axes round a courtyard, with slots between them: street faces with a grid
of punched windows in grey panels, terracotta corner strips with dark bands, three projecting blue glass bays per
face in a chequer and a two-storey blue glass crown; courtyard faces with a wavy balcony on every floor round a
curved inner corner; a wavy pool and a round fountain in the courtyard. Each tower stands on top of the highest
ground under its own footprint; walls run down below the lowest ground.
Local frame: +X along Gulan Street towards the north-east (bearing 64 deg), +Y towards the street.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'mrf_quattro'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/mrf_quattro.json'))
_TR = SITE['terrain']
ROT = 26.0
_CA, _SA = cos(radians(ROT)), sin(radians(ROT))
CY = -0.9                                   # the four towers mirror about local x = 0 and y = CY
BASE = _TR['inside']['min'] - 1.5
X0, X1, XI = 8.0, 65.5, 45.2                # slot edge, outer face, courtyard face of the short leg
Y0, Y1, YI = 7.0, 55.5, 35.2
GF, FL, NFL, CROWN = 5.5, 3.9, 27, 8.4
H_ROOF = GF + FL * NFL + CROWN              # 119.2, + parapet = 122

PAL = {
    'Panel': dict(colour='#b0b2b0', jitter=0.04, noise=0.03),
    'Terra': dict(colour='#d19d72', jitter=0.04),
    'TerraDark': dict(colour='#5a5552'),
    'GlassBay': dict(colour='#45848a', jitter=0.07),
    'GlassCrown': dict(colour='#59a5c1', jitter=0.05),
    'GlassWin': dict(colour='#34464f'),
    'GlassIn': dict(colour='#3a4a50', jitter=0.05),
    'GlassShop': dict(colour='#2c373d'),
    'Slab': dict(colour='#e3d6bf', jitter=0.03),
    'SlabUnder': dict(colour='#9a927f'),
    'Roof': dict(colour='#b9b6ab', jitter=0.03),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.05),
    'Canopy': dict(colour='#d9b94a', rough=0.6),
    'Water': dict(colour='#96c8e3', rough=0.08),
    'Stone': dict(colour='#cfc8b8', jitter=0.03),
    'Jet': dict(colour='#eef7fa', rough=0.3, emit=0.35),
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


def street_face(b, L, z0, lod, flip):
    """Street face in a face frame (wall on y = 0 facing -y). u = distance from the outer corner."""
    X = (lambda u: L - u) if flip else (lambda u: u)
    zt = z0 + GF + FL * NFL
    b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zt - BASE), 'Panel', None if lod else (3.7, FL * 3))
    # blue glass bays: low and high near the slot, middle near the corner
    bays = ((L - 16.5, L - 3.5, 1, 9), (5.5, 18.5, 9, 19), (L - 16.5, L - 3.5, 18, 25))
    for ua, ub, f0, f1 in bays:
        x0, x1 = sorted((X(ua), X(ub)))
        za, zb = z0 + GF + FL * f0, z0 + GF + FL * f1
        b.box(x0, -1.0, za, x1, 0.0, zb, 'GlassBay', grid=None if lod else (3.25, FL))
    # crown: two storeys of glass inside a brown frame, thin roof canopy
    b.rect((0, -0.02, zt), (L, 0, 0), (0, 0, CROWN), 'GlassCrown', None if lod else (3.7, CROWN / 2))
    b.box(0, -0.35, zt + CROWN, L, 0.0, zt + CROWN + 2.8, 'Terra')
    b.box(-0.3, -1.4, zt + CROWN + 2.5, L + 0.3, 0.0, zt + CROWN + 2.8, 'Panel')
    # terracotta strip at the outer corner with a dark band every three floors
    x0, x1 = sorted((X(0.0), X(4.2)))
    b.box(x0, -0.25, BASE, x1, 0.0, zt + CROWN, 'Terra', bottom=False)
    if lod:
        return
    for k in range(1, 10):
        zz = z0 + GF + FL * 3 * k
        b.box(x0, -0.32, zz - 0.35, x1, -0.25, zz + 0.35, 'TerraDark')
        b.box(0, -0.1, zz - 0.12, L, 0.0, zz + 0.12, 'Terra')
    # punched windows, one per bay and floor, left out where a glass bay stands
    n = max(1, round((L - 4.2) / 3.7))
    for j in range(n):
        u = 4.2 + (L - 4.2) * (j + 0.5) / n
        for f in range(NFL):
            if any(ua - 0.5 < u < ub + 0.5 and f0 <= f < f1 for ua, ub, f0, f1 in bays):
                continue
            b.fill(rect_poly(X(u), z0 + GF + FL * f + 1.0, 2.1, 2.0), -0.03, 'GlassWin')
        b.fill(rect_poly(X(u), z0 + 0.1, 3.0, 4.2), -0.03, 'GlassShop')


def end_face(b, z0, lod):
    """End of a leg (20.3 m wall on y = 0 facing -y): terracotta with dark bands and a blue glass strip."""
    W = Y1 - YI
    zt = z0 + GF + FL * NFL
    b.rect((0, 0, BASE), (W, 0, 0), (0, 0, zt + CROWN + 2.8 - BASE), 'Terra', None if lod else (None, FL * 3))
    b.fill(rect_poly(W / 2, z0 + GF, 4.2, FL * NFL + CROWN), -0.04, 'GlassBay')
    if not lod:
        for k in range(1, 10):
            zz = z0 + GF + FL * 3 * k
            b.box(0, -0.08, zz - 0.35, W / 2 - 2.1, 0.0, zz + 0.35, 'TerraDark')
            b.box(W / 2 + 2.1, -0.08, zz - 0.35, W, 0.0, zz + 0.35, 'TerraDark')


def court_path(step=3.0):
    """Courtyard side of the L: (x, y, nx, ny) samples from the slot end of the long leg, round the curved inner
    corner, to the slot end of the short leg; n points into the courtyard."""
    R = 9.0
    pts = []
    n1 = max(1, round((XI - R - X0) / step))
    for k in range(n1 + 1):
        pts.append((X0 + (XI - R - X0) * k / n1, YI, 0.0, -1.0))
    na = max(3, round(pi / 2 * R / step))
    for k in range(1, na):
        a = radians(90 - 90 * k / na)
        pts.append((XI - R + R * cos(a), YI - R + R * sin(a), -cos(a), -sin(a)))
    n2 = max(1, round((YI - R - Y0) / step))
    for k in range(n2 + 1):
        pts.append((XI, YI - R - (YI - R - Y0) * k / n2, -1.0, 0.0))
    return pts


def court_face(b, z0, lod):
    """Wavy balconies: on every floor a cream slab whose edge swings in and out along the face."""
    path = court_path(6.0 if lod else 2.0)
    zt = z0 + GF + FL * NFL + CROWN
    s = 0.0
    wave = []
    for i, (x, y, nx, ny) in enumerate(path):
        if i:
            s += hypot(x - path[i - 1][0], y - path[i - 1][1])
        wave.append(1.9 + 1.1 * sin(2 * pi * s / 12.0))
    for i in range(len(path) - 1):
        (xa, ya, nxa, nya), (xb, yb, nxb, nyb) = path[i], path[i + 1]
        b.add([(xa, ya, BASE), (xb, yb, BASE), (xb, yb, zt - CROWN), (xa, ya, zt - CROWN)], [(0, 1, 2, 3)], 'GlassIn')
        b.add([(xa, ya, zt - CROWN), (xb, yb, zt - CROWN), (xb, yb, zt), (xa, ya, zt)], [(0, 1, 2, 3)], 'GlassCrown')
        b.add([(xa, ya, zt), (xb, yb, zt), (xb, yb, zt + 2.8), (xa, ya, zt + 2.8)], [(0, 1, 2, 3)], 'Terra')
        if lod:
            continue
        ea = (xa + nxa * wave[i], ya + nya * wave[i])
        eb = (xb + nxb * wave[i + 1], yb + nyb * wave[i + 1])
        for f in range(1, NFL + 1):
            z = z0 + GF + FL * f
            b.add([(xa, ya, z), (xb, yb, z), (eb[0], eb[1], z), (ea[0], ea[1], z)], [(3, 2, 1, 0)], 'Slab')
            b.add([(eb[0], eb[1], z - 0.45), (ea[0], ea[1], z - 0.45), (ea[0], ea[1], z + 0.2), (eb[0], eb[1], z + 0.2)], [(0, 1, 2, 3)], 'Slab')
            b.add([(xa, ya, z - 0.45), (xb, yb, z - 0.45), (eb[0], eb[1], z - 0.45), (ea[0], ea[1], z - 0.45)], [(0, 1, 2, 3)], 'SlabUnder')
    if lod:
        return
    # yellow-edged canopy along the base of the courtyard faces
    for i in range(len(path) - 1):
        (xa, ya, nxa, nya), (xb, yb, nxb, nyb) = path[i], path[i + 1]
        ea, eb = (xa + nxa * 3.0, ya + nya * 3.0), (xb + nxb * 3.0, yb + nyb * 3.0)
        z = z0 + GF - 0.4
        b.add([(xa, ya, z), (xb, yb, z), (eb[0], eb[1], z), (ea[0], ea[1], z)], [(3, 2, 1, 0), (0, 1, 2, 3)], 'Slab')
        b.add([(eb[0], eb[1], z - 0.3), (ea[0], ea[1], z - 0.3), (ea[0], ea[1], z + 0.1), (eb[0], eb[1], z + 0.1)], [(0, 1, 2, 3)], 'Canopy')


def tower(b, c, z0, lod=False):
    """One L tower in the canonical quadrant (+x, +y); the other three are its mirror images."""
    with b.at(T(X1, Y1, 0), RZ(180)):
        street_face(b, X1 - X0, z0, lod, False)
    with b.at(T(X1, Y0, 0), RZ(90)):
        street_face(b, Y1 - Y0, z0, lod, True)
    with b.at(T(X0, Y1, 0), RZ(-90)):
        end_face(b, z0, lod)
    with b.at(T(XI, Y0, 0), RZ(0)):
        end_face(b, z0, lod)
    court_face(b, z0, lod)
    zt = z0 + H_ROOF
    poly = [(X0, YI), (XI, YI), (XI, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    b.cap(poly, zt + 0.3, 'Roof')
    if not lod:
        b.cbox((X0 + XI) / 2, (YI + Y1) / 2, zt + 0.3, 16.0, 8.0, 3.2, 'Grey')
        b.cbox((XI + X1) / 2, (Y0 + YI) / 2 + 3.0, zt + 0.3, 8.0, 12.0, 3.0, 'Grey')
    if c is not None:
        c.prism(poly, BASE, zt + 2.8, None)


def courtyard(b, c, lod=False):
    """Wavy pool along the courtyard and a round fountain basin, standing on the ground inside stone rims."""
    pts = [(-17.0, CY - 3.0), (-8.0, CY + 1.5), (0.0, CY - 1.5), (8.0, CY + 2.0), (17.0, CY - 2.0)]
    zw = max(zg(x, y) for x, y in pts) + 0.15
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = hypot(xb - xa, yb - ya)
        tr = (T(xa, ya, 0), RZ(degrees(atan2(yb - ya, xb - xa))))
        with b.at(*tr):
            b.box(-1.6, -4.6, zw - 1.2, L + 1.6, 4.6, zw + 0.3, 'Stone', bottom=False)
            b.rect((-1.0, -4.0, zw + 0.31), (L + 2.0, 0, 0), (0, 8.0, 0), 'Water')
        if c is not None:
            with c.at(*tr):
                c.box(-1.6, -4.6, zw - 1.2, L + 1.6, 4.6, zw + 0.3, None, bottom=False)
    fx, fy = 0.0, CY + 19.0
    zf = zg(fx, fy) + 0.1
    b.cyl(fx, fy, zf - 1.0, 6.2, 1.5, 'Stone', seg=10 if lod else 24)
    b.cyl(fx, fy, zf + 0.5, 5.6, 0.03, 'Water', seg=10 if lod else 24)
    if not lod:
        for k in range(8):
            a = 2 * pi * k / 8
            with b.at(T(fx + 3.6 * cos(a), fy + 3.6 * sin(a), zf + 0.5)):
                b.lathe([(0.08, 0.0), (0.05, 1.6), (0.14, 2.2), (0.0, 2.5)], 5, 'Jet')
        with b.at(T(fx, fy, zf + 0.5)):
            b.lathe([(0.12, 0.0), (0.07, 3.2), (0.25, 4.3), (0.0, 4.8)], 6, 'Jet')
    if c is not None:
        c.cyl(fx, fy, zf - 1.0, 6.2, 1.5, None, seg=10)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    quads = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    grounds = {}
    for sx, sy in quads:
        corners = [(X0, YI), (XI, YI), (XI, Y0), (X1, Y0), (X1, Y1), (X0, Y1), ((X0 + X1) / 2, (YI + Y1) / 2), ((XI + X1) / 2, (Y0 + Y1) / 2)]
        grounds[(sx, sy)] = round(max(zg(sx * x, CY + sy * y) for x, y in corners) + 0.05, 2)
    for lod in (False, True):
        b = B(seed=31)
        with b.at(RZ(ROT)):
            for sx, sy in quads:
                tr = (T(0, CY, 0), S(sx, sy, 1))
                with b.at(*tr):
                    if lod:
                        tower(b, None, grounds[(sx, sy)], True)
                    else:
                        with c.at(RZ(ROT), *tr):
                            tower(b, c, grounds[(sx, sy)], False)
            if lod:
                courtyard(b, None, True)
            else:
                with c.at(RZ(ROT)):
                    courtyard(b, c, False)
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
                ground={'%+d%+d' % k: v for k, v in grounds.items()},
                origin='frame centre of the group sheet sites/mrf_quattro.json (world x -491.98, z -2922.8), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Four towers in one model, no lettering. Hide the four baked tower roofs (OSM ways 614259391-94) and the 237 m2 and '
                       '149 m2 baked boxes on the site; clear props in the courtyard.',
                       'Each tower stands on top of the highest ground under its own footprint (floor levels in `ground`, keyed by the sign of '
                       'local x and y); all walls run down to %.1f, below the lowest ground of the site.' % BASE,
                       'Courtyard: a wavy pool (Blender %s to %s) and a round fountain basin (Blender %s, 6.2 m radius) inside stone rims, '
                       'rims in the collider: baked crowd walks crossing them need clearCrowd.' % (LB(-17.0, CY - 3.0), LB(17.0, CY - 2.0), LB(0.0, CY + 19.0)),
                       'Baked roads touch the outline on the south-west (tertiary, 0.2 m) and south-east (residential, 0 m) sides and a service '
                       'stub enters the west slot: check the street faces and the 3 m courtyard canopy there.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
