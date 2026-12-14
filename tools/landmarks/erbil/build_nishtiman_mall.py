"""Nishtiman Bazaar (Nishtiman Mall), downtown Erbil - built in live Blender from refs/nishtiman-mall (22 photos: 13, 22
the north front behind the clock tower; 15, 21 the arcade and the X frieze; 01, 03 the roofs).

Absolute world heights (groundY 0) in the frame of sites/nishtiman_mall.json (Blender X east, Y north).
The big white block south of Shar Park: an L wrapped round the north and west sides of the old cemetery. On the street
sides a two-storey base of red-brown granite with a row of round-headed shop arches in white surrounds, a white frieze
of small square windows alternating with red X panels, four white floors of small square windows broken by glazed stair
bays, a thin roof rail with plant rooms, tank domes and blank billboard frames; glazed barrel roofs over the atria run
down the middle of both wings. The cemetery sides are plain white with the same windows.
Cornice lines are level; every shop arch stands on the ground of its own bay. The outline keeps off the baked
sidewalks. No lettering (sign boxes and billboards are blank).
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'nishtiman_mall'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/nishtiman_mall.json'))
_TR = SITE['terrain']
RAW = [tuple(p) for p in SITE['refOutlines'][0]['blender'][:-1]]
H_BASE, H_FRIEZE, H_TOP = 10.5, 14.0, 27.6        # top of the granite base, of the X frieze, of the main parapet
BAY = 5.5

PAL = {
    'Granite': dict(colour='#8a5a4a', jitter=0.06, noise=0.05, detail='stone'),
    'White': dict(colour='#e6e3da', jitter=0.02, noise=0.03),
    'WhiteTrim': dict(colour='#f0eee8', jitter=0.01),
    'RedX': dict(colour='#b04a3c', jitter=0.04),
    'GlassWin': dict(colour='#383939', jitter=0.08),
    'GlassShop': dict(colour='#2a3034', jitter=0.05),
    'GlassStair': dict(colour='#4d5a60', jitter=0.05),
    'GlassAtrium': dict(colour='#5a6b6b', jitter=0.05),
    'Roof': dict(colour='#b3ac98', jitter=0.03, noise=0.04),
    'Plant': dict(colour='#9a9890', jitter=0.05),
    'Rail': dict(colour='#8f9498', rough=0.5),
    'Board': dict(colour='#d7d9da', jitter=0.02),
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


# The OSM outline reaches up to 1.5 m into the baked sidewalk of the street on the north: the walls stand on an outline
# pushed back out of every baked road and walk strip (0.3 m clear).
_OBS = eplan.site_obstacles(SITE)
_ROADS = eplan.site_obstacles(SITE, walks=False)


def _outline():
    dense = []
    n = len(RAW)
    for i in range(n):
        a, e = RAW[i], RAW[(i + 1) % n]
        m = max(1, int(hypot(e[0] - a[0], e[1] - a[1]) / 3.0))
        dense += [(a[0] + (e[0] - a[0]) * k / m, a[1] + (e[1] - a[1]) * k / m) for k in range(m)]
    cen = (sum(p[0] for p in RAW) / n, sum(p[1] for p in RAW) / n)
    moved = eplan.push_clear(dense, _OBS, cen, extra=0.3)
    half = len(moved) // 2
    ring = eplan._dp(moved[:half + 1], 0.25)[:-1] + eplan._dp(moved[half:] + moved[:1], 0.25)[:-1]
    return ccw(ring)


FP = _outline()
Z0 = max(terrain(*p) for p in FP) + 0.05
BASE = min(terrain(*p) for p in FP) - 1.5


HULL = [tuple(p) for p in SITE['footprint']['blender']]


def street_side(a, e):
    """Every face is a street front except those that look into the hollow of the L - onto the cemetery."""
    m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
    L = hypot(e[0] - a[0], e[1] - a[1]) or 1.0
    q = (m[0] + (e[1] - a[1]) / L * 15.0, m[1] - (e[0] - a[0]) / L * 15.0)      # 15 m out from the face (CCW outline)
    return not (point_in_poly(q[0], q[1], HULL) and not point_in_poly(q[0], q[1], FP))


def face(b, a, e, lod=False):
    L = hypot(e[0] - a[0], e[1] - a[1])
    if L < 0.3:
        return
    street = street_side(a, e)
    ang = degrees(atan2(e[1] - a[1], e[0] - a[0]))
    zb, zf, zt = Z0 + H_BASE, Z0 + H_FRIEZE, Z0 + H_TOP
    with b.at(T(a[0], a[1], 0), RZ(ang)):
        b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zb - BASE), 'Granite' if street else 'White', None if lod else (BAY, 3.5))
        b.rect((0, 0, zb), (L, 0, 0), (0, 0, zt - zb), 'White')
        if lod:
            if street and L > 8:
                b.fill(rect_poly(L / 2, Z0 + 0.3, L - 2.0, 5.5), -0.04, 'GlassShop')
            b.fill(rect_poly(L / 2, zf + 1.2, L - 3.0, zt - zf - 2.6), -0.04, 'GlassWin', tint=1.6)
            return
        # cornices: under the frieze, over it, and the roof edge
        for z, pr in ((zb, 0.25), (zf, 0.12), (zt - 0.25, 0.2)):
            b.box(-0.05, -pr, z, L + 0.05, 0.0, z + 0.25, 'WhiteTrim')
        if L < 3.0:
            return
        nb = max(1, round(L / BAY))
        w = L / nb
        for k in range(nb):
            xm = w * (k + 0.5)
            q = b.M @ Vector((xm, -0.5, 0.0))
            zg = terrain(q.x, q.y)
            if street:
                # shop arch in a white surround, standing on the ground of its own bay; a blank sign box in its head
                out = arch_poly(xm, zg + 0.05, 3.0, 4.9, 1.5, 6, 'round')
                b.fill(out, -0.04, 'GlassShop')
                b.frame(out, -0.05, 0.3, 0.1, 'WhiteTrim', closed=False)
                b.fill(rect_poly(xm, zg + 4.2, 2.0, 0.9), -0.07, 'Board')
                # frieze: a small square window and a red X panel in a square frame
                b.fill(rect_poly(xm - w * 0.25, zb + 1.0, 1.3, 1.3), -0.04, 'GlassWin')
                sq = rect_poly(xm + w * 0.25, zb + 0.85, 1.6, 1.6)
                b.frame(sq, -0.04, 0.12, 0.05, 'RedX')
                x0, z0_ = xm + w * 0.25 - 0.68, zb + 0.97
                for (xa, za), (xb, zb_) in (((x0, z0_), (x0 + 1.36, z0_ + 1.36)), ((x0, z0_ + 1.36), (x0 + 1.36, z0_))):
                    b.bar((xa, -0.06, za), (xb, -0.06, zb_), 0.13, 'RedX', d=0.04)
            # upper floors: small square windows; every sixth bay of a street front is a glazed stair bay
            stair = street and nb >= 5 and k % 6 == 3
            if stair:
                b.fill(rect_poly(xm, zf + 0.4, 3.6, zt - zf - 1.4), -0.05, 'GlassStair')
                for zz in (3.5, 6.9, 10.3):
                    b.box(xm - 1.8, -0.09, zf + zz, xm + 1.8, -0.05, zf + zz + 0.14, 'WhiteTrim')
                continue
            nf = 4 if street else 6
            for f in range(nf):
                zz = (zf if street else Z0 + 4.0) + 0.9 + f * ((zt - zf - 1.2) / 4 if street else (zt - Z0 - 5.6) / 6)
                for dx in (-w * 0.25, w * 0.25):
                    b.fill(rect_poly(xm + dx, zz, 1.45, 1.45), -0.04, 'GlassWin')


def roofscape(b, lod=False):
    b.cap(FP, Z0 + H_TOP, 'Roof')
    zt = Z0 + H_TOP

    def barrel(cx, cy, ang, L, W):
        n = 3 if lod else 6
        prof = [(W / 2 * cos(pi * k / n), 2.6 * sin(pi * k / n)) for k in range(n + 1)]
        with b.at(T(cx, cy, zt), RZ(ang)):
            b.box(-L / 2 - 0.4, -W / 2 - 0.4, 0, L / 2 + 0.4, W / 2 + 0.4, 0.8, 'White', bottom=False)
            b.loft([[(-L / 2, y, 0.8 + z) for y, z in prof], [(L / 2, y, 0.8 + z) for y, z in prof]], 'GlassAtrium', closed=False)
            b.add([(-L / 2, y, 0.8 + z) for y, z in prof], [tuple(range(n, -1, -1))], 'White')
            b.add([(L / 2, y, 0.8 + z) for y, z in prof], [tuple(range(n + 1))], 'White')
            if not lod:
                for k in range(1, 5):
                    xx = -L / 2 + L * k / 5
                    b.tube([(xx, y, 0.86 + z) for y, z in prof], 0.07, 'Steel', seg=4, caps=False)
    # five atrium roofs along the spine of the north wing, three down the west wing (positions from the orthophoto)
    for t in (0.06, 0.28, 0.5, 0.72, 0.94):
        barrel(-112.0 + (20.0 + 112.0) * t, 3.5 + (38.0 - 3.5) * t, 26.0 if t < 0.6 else 8.0, 24.0, 11.0)
    for t in (0.12, 0.5, 0.88):
        barrel(-143.0 + 6.0 * t, -88.0 + (-30.0 + 88.0) * t, 100.0, 28.0, 11.0)
    if lod:
        return
    rng = __import__('random').Random(4)
    spots = [(-150, -70), (-135, -45), (-148, -20), (-95, 12), (-60, 30), (-20, 34), (10, 38), (60, 32), (90, 24), (130, 14), (160, 2)]
    for i, (x, y) in enumerate(spots):
        if not point_in_poly(x, y, FP):
            continue
        b.cbox(x, y, zt, rng.uniform(5, 9), rng.uniform(4, 6), 3.4, 'Plant' if i % 2 else 'White')
        if i % 3 == 0:
            with b.at(T(x + 7.0, y + 1.0, zt)):
                b.lathe([(1.5, 0.0), (1.5, 1.0), (1.0, 1.8), (0.0, 2.1)], 8, 'WhiteTrim')        # water-tank dome
    # blank billboard frames on the street edge of the roof
    for (x, y, ang) in ((-70.0, 31.0, 27.0), (-10.0, 44.0, 0.0), (-160.0, -50.0, 100.0)):
        if point_in_poly(x, y, FP):
            with b.at(T(x, y, zt), RZ(ang)):
                for sx in (-4.6, 4.6):
                    b.box(sx - 0.1, -0.1, 0, sx + 0.1, 0.1, 5.2, 'Rail', bottom=False)
                b.box(-5.0, -0.12, 1.4, 5.0, 0.12, 5.2, 'Board')


def canopy(b, c, x, y, ang, lod=False):
    """Glass barrel-vault entrance canopy on steel arches, standing out from a street front."""
    zg = terrain(x, y)
    n = 3 if lod else 6
    prof = [(4.0 * cos(pi * k / n), 2.4 * sin(pi * k / n)) for k in range(n + 1)]
    with b.at(T(x, y, 0), RZ(ang)):
        b.loft([[(u, 0.0, zg + 6.0 + z) for u, z in prof], [(u, -5.0, zg + 6.0 + z) for u, z in prof]], 'GlassAtrium', closed=False)
        b.loft([[(u, -5.0, zg + 6.0 + z) for u, z in prof], [(u, 0.0, zg + 6.0 + z) for u, z in prof]], 'GlassAtrium', closed=False)
        for sx in (-4.0, 4.0):
            for sy in (-0.3, -4.8):
                b.cyl(sx, sy, zg - 0.2, 0.14, 6.2, 'Steel', seg=6, caps=False)
                if c is not None:
                    q = c.M @ Vector((sx, sy, 0.0))
                    c.cbox(q.x, q.y, zg - 0.2, 0.4, 0.4, 3.0, None)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=8)
        n = len(FP)
        for i in range(n):
            face(b, FP[i], FP[(i + 1) % n], lod)
        roofscape(b, lod)
        # entrance canopies: one on the north front opposite the Shar Park plaza, one midway along the west front
        for (x, y) in ((-10.0, 46.9), (-160.5, -58.0)):
            j = min(range(n), key=lambda i: hypot((FP[i][0] + FP[(i + 1) % n][0]) / 2 - x, (FP[i][1] + FP[(i + 1) % n][1]) / 2 - y))
            a, e = FP[j], FP[(j + 1) % n]
            L = hypot(e[0] - a[0], e[1] - a[1])
            t = max(0.15, min(0.85, ((x - a[0]) * (e[0] - a[0]) + (y - a[1]) * (e[1] - a[1])) / (L * L)))
            px, py = a[0] + (e[0] - a[0]) * t, a[1] + (e[1] - a[1]) * t
            nx, ny = (e[1] - a[1]) / L, -(e[0] - a[0]) / L
            # only where the canopy stays off the baked sidewalk and off every baked building that is kept
            spots = [(px + nx * d + (e[0] - a[0]) / L * s_, py + ny * d + (e[1] - a[1]) / L * s_) for d in (1.5, 3.5, 5.2) for s_ in (-3.5, 0.0, 3.5)]
            kept = [[tuple(q) for q in bb['outline']] for bb in SITE['baked']['buildings'] if not bb.get('inside')]
            if (eplan.obstacle_hit((px + nx * 5.2, py + ny * 5.2), _OBS, 0.2) is None
                    and not any(point_in_poly(q[0], q[1], ring) for q in spots for ring in kept)):
                canopy(b, None if lod else c, px, py, degrees(atan2(e[1] - a[1], e[0] - a[0])), lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    c.prism(FP, BASE, Z0 + H_TOP, None)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), floor=round(Z0, 2),
                outline=[(round(x, 1), round(y, 1)) for x, y in FP],
                origin='frame centre of sites/nishtiman_mall.json (world x 346.72, z 305.48), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['The whole L-shaped block (OSM way 488841446): hide the three baked roofs inside it (9747, 312 and 91 m2) and clear '
                       'the roof tanks; the trees the sheet lists inside the hull stand in the cemetery and stay.',
                       'The walls stand on `outline` (Blender XY): the OSM ring pushed back up to 2 m where it reached into the baked '
                       'sidewalk of the street on the north. The old cemetery inside the L stays open ground - do not hide or clear it.',
                       'Cornices are level (parapet %.1f world); each shop arch stands on the ground of its own bay (the site falls 3 m '
                       'to the south). Two glass entrance canopies stand out 5 m from the north and west fronts only if they clear the '
                       'baked sidewalk.' % (Z0 + H_TOP),
                       'No lettering: the sign boxes in the arches and the roof billboards are blank. The red X panels are the '
                       "building's own ornament. Neutral in-game name needed."])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
