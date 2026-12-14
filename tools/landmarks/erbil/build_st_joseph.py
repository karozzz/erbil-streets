"""St Joseph's Chaldean Cathedral (Mar Yousif), Ankawa — built in live Blender from refs/st-joseph-cathedral.

Current (re-clad, cream coursed limestone) look: a crenellated nave block, the castle-like west front with
towers, oculi and round-arched porch, the stepped ziggurat tower with crenellated tiers and the tall red
cross, a pillared portico along the north side, marble forecourt with steps and hedges.
Local frame F: front faces -Y (west-south-west), +Y runs along the nave to the east end.
"""
import json
import math
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'st_joseph'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/st_joseph.json'))
GROUND_Y = round(SITE['terrain']['groundY_max'] + 0.04, 2)
BASE = round(SITE['terrain']['outline']['min'] - GROUND_Y - 1.0, 1)
_GROUND = eplan.site_terrain(SITE, GROUND_Y)       # ground height in model Z
ROT = -78.7                 # local +Y -> the nave axis (bearing 78.7 deg)
G = (2.0, 0.8)

PAL = {
    'Stone': dict(colour='#c9ae86', jitter=0.05, noise=0.06, detail='stone'),
    'StoneLight': dict(colour='#d9c4a0', jitter=0.04, noise=0.05, detail='stone'),
    'StoneDark': dict(colour='#ad9470', jitter=0.04, noise=0.06, detail='stone'),
    'GlassTeal': dict(colour='#3e5560'),
    'Shade': dict(colour='#1d1b18', rough=0.95),
    'Red': dict(colour='#b02a2e', rough=0.45),
    'Marble': dict(colour='#e3ddd2', rough=0.35, jitter=0.03),
    'Granite': dict(colour='#4a3a38', rough=0.5, jitter=0.04),
    'Wood': dict(colour='#6b4526', rough=0.6, jitter=0.05),
    'Hedge': dict(colour='#3f6130', rough=0.95, jitter=0.08, noise=0.1),
    'White': dict(colour='#eeeeea', rough=0.5),
    'Roof': dict(colour='#bfae93', jitter=0.03, noise=0.05),
    'Steel': dict(colour='#2b2f2e', rough=0.5),
    'Lamp': dict(colour='#fff1c9', emit=1.0),
}


def merlons_round(b, x0, y0, x1, y1, z, mat, mw=0.5, gap=0.42, h=0.6, t=0.35, sides='fblr', lod=False):
    """Crenellation along the edges of a rectangle (f = -y edge, b = +y, l = -x, r = +x)."""
    if lod:
        for s_ in sides:
            if s_ == 'f':
                b.box(x0, y0, z, x1, y0 + t, z + h * 0.6, mat, bottom=False)
            elif s_ == 'b':
                b.box(x0, y1 - t, z, x1, y1, z + h * 0.6, mat, bottom=False)
            elif s_ == 'l':
                b.box(x0, y0, z, x0 + t, y1, z + h * 0.6, mat, bottom=False)
            else:
                b.box(x1 - t, y0, z, x1, y1, z + h * 0.6, mat, bottom=False)
        return
    if 'f' in sides:
        b.merlons(x1 - x0, mw, gap, h, t, mat, x0=x0, z0=z, y0=y0)
    if 'b' in sides:
        b.merlons(x1 - x0, mw, gap, h, t, mat, x0=x0, z0=z, y0=y1 - t)
    for s_, xx in (('l', x0), ('r', x1 - t)):
        if s_ in sides:
            with b.at(T(xx + t, y0, 0), RZ(90)):
                b.merlons(y1 - y0, mw, gap, h, t, mat, x0=0.0, z0=z, y0=0.0)


def castle_box(b, x0, y0, x1, y1, z1, mat='Stone', skip='', lod=False, sides='fblr', z0=None):
    """Coursed stone block with a crenellated parapet and a sunk flat roof."""
    z0 = BASE if z0 is None else z0
    g = None if lod else G
    if 'f' not in skip:
        b.rect((x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), mat, g)
    if 'r' not in skip:
        b.rect((x1, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), mat, g)
    if 'b' not in skip:
        b.rect((x1, y1, z0), (x0 - x1, 0, 0), (0, 0, z1 - z0), mat, g)
    if 'l' not in skip:
        b.rect((x0, y1, z0), (0, y0 - y1, 0), (0, 0, z1 - z0), mat, g)
    b.rect((x0, y0, z1 - 0.05), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'Roof')
    merlons_round(b, x0, y0, x1, y1, z1 - 0.05, 'StoneLight', sides=sides, lod=lod)
    if not lod:
        b.box(x0 - 0.06, y0 - 0.06, z1 - 0.3, x1 + 0.06, y0, z1 - 0.05, 'StoneLight') if 'f' in sides else None


def oculus(b, cx, z, r, y=0.0, lod=False):
    seg = 8 if lod else 16
    c = [(cx + r * cos(2 * pi * k / seg), z + r * sin(2 * pi * k / seg)) for k in range(seg)]
    b.add([(x, y - 0.02, zz) for x, zz in c], [tuple(range(seg))], 'GlassTeal', jitter=False)
    if not lod:
        b.frame(c, y - 0.05, 0.14, 0.05, 'StoneLight')
        sq = r * 1.5
        b.frame([(cx - sq, z - sq), (cx + sq, z - sq), (cx + sq, z + sq), (cx - sq, z + sq)], y - 0.03, 0.1, 0.03, 'StoneLight')


def arch_open(b, cx, z0, w, h, y=0.0, mat='Shade', lod=False, frame=True):
    out = arch_poly(cx, z0, w, h - w / 2, w / 2, 4 if lod else 8, 'round')
    b.fill(out, y - 0.02, mat)
    if frame and not lod:
        b.frame(out[2:], y - 0.05, 0.16, 0.05, 'StoneLight', closed=False)
        b.frame([(cx + w / 2 + 0.16, z0), (cx + w / 2 + 0.16, z0 + h - w / 2), (cx + w / 2, z0 + h - w / 2), (cx + w / 2, z0)], y - 0.05, 0.0, 0.0,
                'StoneLight', closed=False) if False else None


WY, EY = -16.2, 19.1              # west / east end of the nave: 35.3 m long on the orthophoto (it was 33.7)


def build_all(b, lod=False):
    # ---- nave block: central part higher than the outer bands
    castle_box(b, -11.0, WY, 11.0, EY, 7.6, lod=lod)
    castle_box(b, -7.5, WY, 7.5, EY, 9.2, lod=lod, z0=7.3)
    # south wall: blind niches with relief panels near both ends; north wall: windows behind the portico
    if not lod:
        with b.at(T(11.0, WY, 0), RZ(90)):
            for xx in (4.0, EY - WY - 4.0):
                out = arch_poly(xx, 0.6, 2.5, 2.9, 1.25, 8, 'round')
                b.fill(out, -0.02, 'StoneDark', tint=0.9)
                b.frame(out, -0.05, 0.16, 0.05, 'StoneLight')
                b.fill(rect_poly(xx, 1.3, 1.3, 2.2), -0.05, 'StoneLight')
            for k in range(6):
                b.box(3.0 + 5.5 * k, -0.25, 7.6, 3.35 + 5.5 * k, 0.1, 7.9, 'Steel')
        with b.at(T(-11.0, EY, 0), RZ(-90)):
            for k in range(7):
                arch_open(b, 3.6 + 4.4 * k, 0.9, 1.3, 3.0, mat='GlassTeal')
    # ---- north portico: square pillars carrying a flat roof
    px0, px1 = -14.0, -11.0
    b.box(px0, -12.5, 4.5, px1, 17.0, 5.0, 'StoneLight')
    for k in range(8):
        yy = -12.2 + (28.9) * k / 7
        b.box(px0, yy - 0.3, BASE, px0 + 0.6, yy + 0.3, 4.5, 'Stone', grid=None if lod else (None, 0.8), bottom=False)
    # the floor as a plinth with a step in front: a bare face floated up to 0.4 m over the falling ground (walk check)
    b.box(px0, -12.5, BASE, px1, 17.0, 0.02, 'Marble', bottom=False)
    b.box(px0 - 0.35, -12.5, BASE, px0, 17.0, -0.19, 'Marble', bottom=False)
    # ---- west front
    fy = WY - 2.7
    # low wings with an open round arch each (the right one has the white spiral stair)
    for sx in (-1, 1):
        x0, x1 = (sx * 12.4, sx * 8.2) if sx < 0 else (sx * 8.2, sx * 12.4)
        castle_box(b, x0, fy + 2.0, x1, WY, 4.8, lod=lod, sides='flr')
        with b.at(T(x0, fy + 2.0, 0)):
            arch_open(b, (x1 - x0) / 2, 0.15, 2.2, 3.4, lod=lod)
    # stepped outer towers with an oculus and a tall narrow window
    for sx in (-1, 1):
        x0, x1 = (sx * 8.2, sx * 4.6) if sx < 0 else (sx * 4.6, sx * 8.2)
        castle_box(b, x0, fy + 0.8, x1, WY + 0.5, 8.0, lod=lod, sides='flr')
        with b.at(T(x0, fy + 0.8, 0)):
            oculus(b, (x1 - x0) / 2, 5.7, 0.62, lod=lod)
            arch_open(b, (x1 - x0) / 2, 1.2, 0.7, 2.7, mat='GlassTeal', lod=lod)
    # central block: two tower tops, recessed glazed slot under the cross, porch and side arches with oculi
    castle_box(b, -4.6, fy, -1.3, WY + 1.0, 10.0, lod=lod)
    castle_box(b, 1.3, fy, 4.6, WY + 1.0, 10.0, lod=lod)
    b.rect((-1.3, fy + 0.5, BASE), (2.6, 0, 0), (0, 0, 9.3 - BASE), 'StoneLight', None if lod else G)
    b.rect((-1.3, fy + 0.5, 9.3), (2.6, 0, 0), (0, 4.0, 0), 'Roof')
    with b.at(T(0, fy + 0.5, 0)):
        b.fill(rect_poly(0, 5.6, 2.1, 3.6), -0.03, 'GlassTeal')
        if not lod:
            for xx in (-0.35, 0.35):
                b.box(xx - 0.03, -0.07, 5.6, xx + 0.03, -0.03, 9.2, 'Steel', bottom=False)
            for zz in (6.8, 8.0):
                b.box(-1.05, -0.07, zz - 0.03, 1.05, -0.03, zz + 0.03, 'Steel')
        # the dark red cross on the parapet (photos 07, 08)
        b.box(-0.08, -0.06, 9.3, 0.08, 0.06, 11.7, 'Red', bottom=False)
        b.box(-0.6, -0.06, 10.75, 0.6, 0.06, 10.93, 'Red')
    with b.at(T(0, fy, 0)):
        for sx in (-1, 1):
            arch_open(b, sx * 2.95, 0.55, 1.0, 3.2, lod=lod)
            oculus(b, sx * 2.95, 6.5, 0.66, lod=lod)
    # porch: projecting round-arched portal with wooden doors behind
    with b.at(T(-1.6, fy - 0.9, 0)):
        if lod:
            b.box(0, 0, BASE, 3.2, 1.4, 5.2, 'StoneLight', bottom=False)
            b.fill(arch_poly(1.6, 0.55, 2.1, 3.55, 1.05, 4, 'round'), -0.02, 'Shade')
        else:
            outl = b.wall(3.2, 5.2 - BASE, 1.4, 'StoneLight', z0=BASE, n=8, grid=G, ends=True, top=True,
                          openings=[(1.6, 2.1, 3.55 + 0.55 - BASE, 1.05, 'round')])
            b.frame(outl[0][2:], -0.05, 0.18, 0.06, 'Stone', closed=False)
            b.fill(rect_poly(1.6, 0.55, 1.5, 2.7), 1.38, 'Wood')
            b.box(-0.08, -0.08, 5.0, 3.28, 0.0, 5.2, 'Stone')
    # ---- ziggurat over the sanctuary with crenellated tiers and the red cross
    zc = (-0.8, 6.3)
    tiers = ((6.25, 9.2, 11.0), (4.75, 11.0, 12.8), (3.25, 12.8, 14.4), (1.75, 14.4, 15.6))
    with b.at(T(zc[0], zc[1], 0)):
        for hw, za, zb_ in tiers:
            b.box(-hw, -hw, za - 0.05, hw, hw, zb_, 'Stone', grid=None if lod else G, bottom=False, top='Roof')
            merlons_round(b, -hw, -hw, hw, hw, zb_, 'StoneLight', mw=0.42, gap=0.36, h=0.5, t=0.3, lod=lod)
        b.box(-0.75, -0.75, 15.6, 0.75, 0.75, 16.5, 'StoneLight', bottom=False)
        # a slim mast carrying the red cross, not a spire (photos 06, 08)
        b.box(-0.12, -0.12, 16.5, 0.12, 0.12, 22.0, 'Red', bottom=False)
        b.box(-0.12, -1.0, 20.4, 0.12, 1.0, 20.65, 'Red')
    # ---- forecourt: marble terrace, granite steps, planters and clipped hedges
    b.box(-9.0, fy - 14.0, BASE, 9.0, fy + 0.6, 0.5, 'Marble', bottom=False)
    for k in range(3):
        b.box(-9.0 - 0.4 * (k + 1), fy - 14.0 - 0.4 * (k + 1), BASE, 9.0 + 0.4 * (k + 1), fy + 0.6, 0.5 - 0.165 * (k + 1), 'Granite', bottom=False)
    lower_steps(b, fy, 'Granite')
    for sx in (-1, 1):
        b.box(sx * 2.4 - 1.0 if sx > 0 else sx * 2.4 - 1.2, fy - 2.6, 0.5, sx * 2.4 + 1.2 if sx > 0 else sx * 2.4 + 1.0, fy - 1.5, 1.05, 'StoneLight', bottom=False)
        b.box(sx * 2.4 - 0.9, fy - 2.5, 1.05, sx * 2.4 + 0.9, fy - 1.6, 1.4, 'Hedge', bottom=False)
        x0, x1 = (sx * 8.6, sx * 5.4) if sx < 0 else (sx * 5.4, sx * 8.6)
        b.box(x0, fy - 13.0, 0.5, x1, fy - 3.4, 1.7, 'Hedge', bottom=False)       # clipped about 1.2 m high (07)
    if not lod:
        # white spiral stair by the right wing
        with b.at(T(13.6, fy + 3.6, 0)):
            b.cyl(0, 0, BASE, 0.12, 5.3 - BASE, 'White', seg=6)
            # the ground at the stair lies well below the floor datum: the flight starts on the ground, not in the air
            q = b.M @ Vector((0.0, 0.0, 0.0))
            down = int(max(0.0, 0.15 - _GROUND(q.x, q.y)) / 0.22) + 1
            for k in range(-down, 22):
                a = radians(k * 26.0)
                zz = 0.15 + k * 0.22
                b.add([(0.1 * cos(a), 0.1 * sin(a), zz), (1.1 * cos(a), 1.1 * sin(a), zz), (1.1 * cos(a + 0.42), 1.1 * sin(a + 0.42), zz),
                       (0.1 * cos(a + 0.42), 0.1 * sin(a + 0.42), zz)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'White')
                b.box(1.08 * cos(a) - 0.02, 1.08 * sin(a) - 0.02, zz, 1.08 * cos(a) + 0.02, 1.08 * sin(a) + 0.02, zz + 0.95, 'White', bottom=False)


def lower_steps(bb, fy, mk):
    """The ground falls away in front of the forecourt, so the granite flight goes on down until its lowest step is on
    the ground (a walker steps 0.38 m at most; the gate walk met a 0.7 m ledge here)."""
    pts = [(x, fy - 14.0 - 2.0) for x in (-10.5, -5.0, 0.0, 5.0, 10.5)] + [(sx * 11.0, fy - 14.0 + d) for sx in (-1, 1) for d in (0.0, 5.0, 10.0)]
    gmin = min(_GROUND((bb.M @ Vector((x, y, 0.0))).x, (bb.M @ Vector((x, y, 0.0))).y) for x, y in pts)
    j = 4
    while 0.5 - 0.165 * (j - 1) > gmin + 0.08 and j <= 14:
        bb.box(-9.0 - 0.4 * j, fy - 14.0 - 0.4 * j, BASE, 9.0 + 0.4 * j, fy + 0.6, 0.5 - 0.165 * j, mk, bottom=False)
        j += 1
    return j - 4


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    for lod in (False, True):
        b = B(seed=6)
        with b.at(RZ(ROT)):
            build_all(b, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=4.0, rays=14, strength=0.5, ground_z=0.0)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    c = B()
    with c.at(RZ(ROT)):
        fy = WY - 2.7
        c.box(-11.0, WY, BASE, 11.0, EY, 9.2, None, bottom=False)
        c.box(-4.6, fy, BASE, 4.6, WY + 1.0, 10.0, None, bottom=False)
        c.box(-1.6, fy - 0.9, BASE, -1.05, fy + 0.5, 5.2, None, bottom=False)
        c.box(1.05, fy - 0.9, BASE, 1.6, fy + 0.5, 5.2, None, bottom=False)
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 8.2, sx * 4.6))
            c.box(x0, fy + 0.8, BASE, x1, WY + 0.5, 8.0, None, bottom=False)
            x0, x1 = sorted((sx * 12.4, sx * 8.2))
            c.box(x0, fy + 2.0, BASE, x0 + 0.9, WY, 4.8, None, bottom=False)
            c.box(x1 - 0.9, fy + 2.0, BASE, x1, WY, 4.8, None, bottom=False)
        for k in range(8):
            yy = -12.2 + 28.9 * k / 7
            c.box(-14.0, yy - 0.3, BASE, -13.4, yy + 0.3, 4.5, None, bottom=False)
        c.box(-9.0, fy - 14.0, BASE, 9.0, fy + 0.6, 0.5, None, bottom=False)
        c.box(-14.0, -12.5, BASE, -11.0, 17.0, 0.02, None, bottom=False)          # north portico floor and its step
        c.box(-14.35, -12.5, BASE, -14.0, 17.0, -0.19, None, bottom=False)
        for k in range(3):
            c.box(-9.0 - 0.4 * (k + 1), fy - 14.0 - 0.4 * (k + 1), BASE, 9.0 + 0.4 * (k + 1), fy + 0.6, 0.5 - 0.165 * (k + 1), None, bottom=False)
        print('extra forecourt steps', lower_steps(c, fy, None))
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 8.6, sx * 5.4))
            c.box(x0, fy - 13.0, 0.5, x1, fy - 3.4, 1.7, None, bottom=False)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=GROUND_Y, base=BASE, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/st_joseph.json (world x -1496.32, z -4182.85), heading 180',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Front (castle facade) faces west-south-west; the marble forecourt reaches 14 m beyond the footprint on that side.',
                       'Church: treat like the mosques (no-weapon zone) if the old override did.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
