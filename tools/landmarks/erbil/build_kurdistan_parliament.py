"""Kurdistan Parliament, Erbil — built in live Blender from refs/kurdistan-parliament (20 photos, exterior only).

A brutalist tan-brick block 41 x 50 m, ~31 m: solid corner piers, full-height paired fins, a 6 x 4 field of
pointed-arch windows, dark glazed slots, a heavy overhanging cornice carrying a row of pointed niches, the base
set back behind battered piers, a double canopy porch with (blank) blue boards, and the giant flagpole.
Local frame: main front faces -Y (bearing 286 deg), +X is to the right of someone facing the building.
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

ID = 'kurdistan_parliament'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/kurdistan_parliament.json'))
GROUND_Y = round(SITE['terrain']['groundY_max'] + 0.04, 2)
BASE = round(SITE['terrain']['outline']['min'] - GROUND_Y - 1.0, 1)
ROT = -106.0
HX, HY = 22.75, 23.3          # half width / half depth of the walls, measured on the orthophoto (it was 20.5 / 24.9)
Z_BASE, Z_ROOF, Z_TOP = 9.5, 27.5, 31.0
G = (2.4, 1.2)

PAL = dict({
    'Brick': dict(colour='#c39f6a', jitter=0.045, noise=0.07, detail='brick'),
    'BrickDark': dict(colour='#ae8b5d', jitter=0.04, noise=0.06, detail='brick'),
    'Stone': dict(colour='#d0b88b', jitter=0.03, noise=0.05),
    'Cornice': dict(colour='#c6a673', jitter=0.03, noise=0.06),
    'CorniceShade': dict(colour='#957b58', jitter=0.03),
    'GlassSlot': dict(colour='#1b1f1b'),
    'GlassWin': dict(colour='#3a4650'),
    'White': dict(colour='#f0f0ec', rough=0.5),
    'Blue': dict(colour='#22408f', rough=0.4),
    'Canopy': dict(colour='#d9d9d6', rough=0.6),
    'Shade': dict(colour='#1e1b17', rough=0.95),
    'Roof': dict(colour='#a9a294', jitter=0.03, noise=0.05),
    'Paving': dict(colour='#a99992', jitter=0.03, noise=0.05),
    'Steel': dict(colour='#bfc2c4', rough=0.4),
}, **FLAG_PAL)


def fin(b, x, z0, z1, lod=False, w=0.5, proj=0.55):
    """Paired thin pilaster ribs standing proud of the wall (front = -Y)."""
    if lod:
        b.box(x - w / 2, -proj, z0, x + w / 2, 0.0, z1, 'Stone', bottom=False)
        return
    for sx in (-1, 1):
        b.box(x + sx * w / 2 - 0.12, -proj, z0, x + sx * w / 2 + 0.12, 0.0, z1, 'Stone', grid=(None, 2.2), bottom=False)
    b.rect((x - w / 2 + 0.12, -proj * 0.45, z0), (w - 0.24, 0, 0), (0, 0, z1 - z0), 'BrickDark')


def window(b, cx, z0, lod=False, w=1.45, h=2.3, rect=False):
    """White-framed window (pointed head, or square-headed on the front) in a stone surround with panels above and below."""
    lo, hi = (0.6, 0.5) if rect else (0.95, 0.75)
    b.add([(cx - 1.05, -0.04, z0 - lo), (cx + 1.05, -0.04, z0 - lo), (cx + 1.05, -0.04, z0 + h + hi), (cx - 1.05, -0.04, z0 + h + hi)],
          [(0, 1, 2, 3)], 'Stone')
    out = arch_poly(cx, z0, w, h, 0, kind='rect') if rect else arch_poly(cx, z0, w, h - 0.45, 0.45, 3 if lod else 5, 'four')
    b.add([(x, -0.07, z) for x, z in out], [tuple(range(len(out)))], 'GlassWin', jitter=False)
    if lod:
        return
    b.frame(out, -0.1, 0.1, 0.05, 'White', flat=True)
    b.box(cx - 0.03, -0.1, z0, cx + 0.03, -0.07, z0 + h - (0.0 if rect else 0.3), 'White', bottom=False)
    b.box(cx - w / 2, -0.1, z0 + h * 0.55, cx + w / 2, -0.07, z0 + h * 0.55 + 0.05, 'White')
    b.box(cx - 0.9, -0.09, z0 - lo + 0.15, cx + 0.9, -0.04, z0 - 0.2, 'BrickDark')


def pier_xs(W, bays):
    """x of the tapered piers along a face of width W (face() and the collider)."""
    pier, slot_w = 6.0, 4.2
    x_f0, x_f1 = pier + slot_w, W - pier - slot_w
    bay = (x_f1 - x_f0) / bays
    return [1.2, pier - 1.2, pier + slot_w] + [x_f0 + bay * k for k in range(1, bays)] + [x_f1, W - pier + 1.2, W - 1.2]


FACES = (((-HX, -HY, 0), 0, 2 * HX, 7), ((HX, HY, 0), 180, 2 * HX, 6), ((HX, -HY, 0), 90, 2 * HY, 8), ((-HX, HY, 0), -90, 2 * HY, 8))


def face(b, W, bays, porch=False, lod=False, rows=4):
    """One elevation, local x 0..W, front = -Y: corner piers, glazed slots, window field between fins, cornice."""
    pier = 6.0
    slot_w = 4.2
    x_f0, x_f1 = pier + slot_w, W - pier - slot_w
    bay = (x_f1 - x_f0) / bays
    floor_h = (Z_ROOF - Z_BASE) / rows
    # upper wall plane (the window field is recessed behind the piers and fins)
    b.rect((0, 0, Z_BASE), (pier, 0, 0), (0, 0, Z_ROOF - Z_BASE), 'Brick', None if lod else G)
    b.rect((W - pier, 0, Z_BASE), (pier, 0, 0), (0, 0, Z_ROOF - Z_BASE), 'Brick', None if lod else G)
    for xs in (pier, x_f1):
        b.rect((xs, 0.35, Z_BASE), (slot_w, 0, 0), (0, 0, Z_ROOF - Z_BASE), 'Brick', None if lod else G)
        b.add([(xs + slot_w / 2 - 0.8, 0.31, Z_BASE + 0.6), (xs + slot_w / 2 + 0.8, 0.31, Z_BASE + 0.6), (xs + slot_w / 2 + 0.8, 0.31, Z_ROOF - 0.5),
               (xs + slot_w / 2 - 0.8, 0.31, Z_ROOF - 0.5)], [(0, 1, 2, 3)], 'GlassSlot')
        if not lod:
            for f in range(rows):
                zz = Z_BASE + floor_h * (f + 1) - 0.5
                b.box(xs + slot_w / 2 - 0.8, 0.25, zz, xs + slot_w / 2 + 0.8, 0.31, zz + 0.25, 'Stone')
    b.rect((x_f0, 0.6, Z_BASE), (x_f1 - x_f0, 0, 0), (0, 0, Z_ROOF - Z_BASE), 'Brick', None if lod else G)
    with b.at(T(0, 0.6, 0)):
        for k in range(bays):
            for f in range(rows):
                if rows == 4:
                    window(b, x_f0 + bay * (k + 0.5), Z_BASE + floor_h * f + 1.3, lod)
                else:
                    window(b, x_f0 + bay * (k + 0.5), Z_BASE + floor_h * f + 0.9, lod, w=1.3, h=1.9, rect=True)
    # fins: on the piers, beside the slots, between the window bays
    for x in (1.2, pier - 1.2, W - pier + 1.2, W - 1.2):
        fin(b, x, Z_BASE - 0.4, Z_ROOF + 0.2, lod, proj=0.35)
    for k in range(bays + 1):
        with b.at(T(0, 0.6, 0)):
            fin(b, x_f0 + bay * k, Z_BASE - 0.4, Z_ROOF + 0.2, lod, proj=1.0)
    for xs in (pier, x_f1 + slot_w):
        with b.at(T(0, 0.35, 0)):
            fin(b, xs, Z_BASE - 0.4, Z_ROOF + 0.2, lod, proj=0.7)
    # base: recessed ground + first floor behind battered piers
    # corner to corner of the recessed base: 1.6 m longer at each end, the four walls crossed and left stubs to walk through
    b.rect((2.2, 2.2, BASE), (W - 4.4, 0, 0), (0, 0, Z_BASE - BASE), 'BrickDark', None if lod else G)
    b.rect((0, 2.2, Z_BASE), (W, 0, 0), (0, -2.2, 0), 'CorniceShade')
    if not lod:
        with b.at(T(0, 2.2, 0)):
            n = int((W - 6) / 2.6)
            for k in range(n):
                xx = 3.0 + (W - 6.0) * (k + 0.5) / n
                b.add([(xx - 0.45, -0.03, 6.1), (xx + 0.45, -0.03, 6.1), (xx + 0.45, -0.03, 7.6), (xx - 0.45, -0.03, 7.6)], [(0, 1, 2, 3)], 'GlassWin')
                b.add([(xx - 0.55, -0.03, 1.0), (xx + 0.55, -0.03, 1.0), (xx + 0.55, -0.03, 3.6), (xx - 0.55, -0.03, 3.6)], [(0, 1, 2, 3)], 'GlassWin')
    xs_piers = pier_xs(W, bays)
    for x in xs_piers:
        # tapered pier: slim at the ground, wide where it meets the block
        b.loft([[(x - 0.3, -0.1, BASE), (x + 0.3, -0.1, BASE), (x + 0.3, 0.5, BASE), (x - 0.3, 0.5, BASE)],
                [(x - 0.3, -0.1, 0.2), (x + 0.3, -0.1, 0.2), (x + 0.3, 0.5, 0.2), (x - 0.3, 0.5, 0.2)],
                [(x - 0.55, -0.45, Z_BASE - 0.4), (x + 0.55, -0.45, Z_BASE - 0.4), (x + 0.55, 1.6, Z_BASE - 0.4), (x - 0.55, 1.6, Z_BASE - 0.4)]],
               'Stone', cap1=True)
    # cornice: coved underside, tall face with a row of pointed niches
    ov = 2.0
    b.add([(-ov, -ov, Z_ROOF + 0.4), (W + ov, -ov, Z_ROOF + 0.4), (W, 0.0, Z_ROOF - 0.9), (0, 0.0, Z_ROOF - 0.9)], [(3, 2, 1, 0)], 'CorniceShade')
    b.rect((-ov, -ov, Z_ROOF + 0.4), (W + 2 * ov, 0, 0), (0, 0, Z_TOP - Z_ROOF - 0.4), 'Cornice', None if lod else (2.2, None))
    if not lod:
        n = int((W + 2 * ov) / 1.1)
        for k in range(n):
            xx = -ov + (W + 2 * ov) * (k + 0.5) / n
            with b.at(T(0, -ov, 0)):
                b.fill(arch_poly(xx, Z_ROOF + 1.0, 0.72, 1.3, 0.45, 3, 'pointed'), -0.02, 'CorniceShade', tint=0.85)
        b.box(-ov, -ov - 0.08, Z_TOP - 0.3, W + ov, -ov, Z_TOP, 'Cornice')
        b.box(-ov, -ov - 0.06, Z_ROOF + 0.4, W + ov, -ov, Z_ROOF + 0.65, 'Cornice')
    if porch:
        cx = W / 2
        for zz, wd, dp in ((4.6, 14.0, 6.0), (9.0, 13.0, 4.6)):
            b.box(cx - wd / 2, -dp, zz, cx + wd / 2, 2.2, zz + 0.45, 'Canopy')
            b.box(cx - 5.2, -dp - 0.12, zz + 0.45, cx + 5.2, -dp + 0.1, zz + 1.85, 'Blue')
        for sx in (-4.2, -1.4, 1.4, 4.2):
            b.cyl(cx + sx, -4.9, BASE, 0.22, 4.6 - BASE, 'White', seg=8, caps=False)
        b.fill(rect_poly(cx, 0.1, 6.0, 3.4), 2.17, 'GlassSlot')
        for k in range(3):
            b.box(cx - 8.0 - 0.3 * k, -7.5 - 0.35 * k, BASE, cx + 8.0 + 0.3 * k, 2.2, 0.45 - 0.15 * k, 'Paving', bottom=False)


def build_all(b, lod=False):
    with b.at(T(-HX, -HY, 0)):
        face(b, 2 * HX, 7, porch=True, lod=lod, rows=5)          # the front: 7 x 5 square-headed windows (04, 06, 08)
    with b.at(T(HX, HY, 0), RZ(180)):
        face(b, 2 * HX, 6, lod=lod)
    with b.at(T(HX, -HY, 0), RZ(90)):
        face(b, 2 * HY, 8, lod=lod)
    with b.at(T(-HX, HY, 0), RZ(-90)):
        face(b, 2 * HY, 8, lod=lod)
    # cornice corners / top, roof with plant boxes and skylights
    ov = 2.0
    b.rect((-HX - ov, -HY - ov, Z_TOP), (2 * HX + 2 * ov, 0, 0), (0, 2 * HY + 2 * ov, 0), 'Roof')
    for (x0, y0, x1, y1, h) in ((-12, -6, -4, 6, 2.6), (4, -8, 12, -1, 2.2), (-3, 8, 9, 14, 1.4), (-2.5, -16, 2.5, -4, 1.2), (12, 10, 16, 16, 3.0)):
        b.box(x0, y0, Z_TOP, x1, y1, Z_TOP + h, 'Canopy' if h < 1.5 else 'Stone', bottom=False)
    if not lod:
        b.cyl(-2.0, -HY - 0.5, Z_TOP, 0.06, 6.0, 'Steel', seg=6)
    # the Kurdistan flag on the right-hand roof pole (photos 04, 07, 09), the shared helper at quarter scale
    with b.at(T(2.0, -HY - 0.5, Z_TOP), S(0.25)):
        kurdistan_flag(b, 0.0, pole_h=24.0, fw=6.0, fh=4.0, lod=lod, base=0.0)
    # low paved plinth round the block
    # (1.8 m wide: the baked service road passes 2.1 m from the outline on the east and south-east)
    b.box(-HX - 1.8, -HY - 1.8, BASE, HX + 1.8, HY + 1.8, 0.08, 'Paving', bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    # the giant forecourt flagpole stands north-west of the forecourt (Blender XY from the brief's estimate)
    flag_at = (-75.3, 21.1)                               # where its shadow starts on the 2025 orthophoto
    for lod in (False, True):
        b = B(seed=8)
        with b.at(RZ(ROT)):
            build_all(b, lod)
        with b.at(T(flag_at[0], flag_at[1], 0), RZ(20)):
            b.cbox(0, 0, BASE, 3.0, 3.0, 0.6 - BASE, 'Paving')
            kurdistan_flag(b, 0.5, pole_h=46.0, fw=10.5, fh=7.0, lod=lod, base=2.5)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=14, strength=0.5, ground_z=0.0)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    c = B()
    with c.at(RZ(ROT)):
        # the recessed base as drawn, 2.2 m in on all four sides (it stood 1.6 m proud of the two side walls)
        c.box(-HX + 2.2, -HY + 2.2, BASE, HX - 2.2, HY - 2.2, Z_BASE, None, bottom=False)
        c.box(-HX - 1.8, -HY - 1.8, BASE, HX + 1.8, HY + 1.8, 0.08, None, bottom=False)      # the drawn plinth, no wider: it made a ledge across the ring lane
        for sx in (-4.2, -1.4, 1.4, 4.2):
            c.box(sx - 0.25, -HY - 5.15, 0.0, sx + 0.25, -HY - 4.65, 4.6, None, bottom=False)
        for (o, ang, W, bays) in FACES:      # the tapered piers under the overhang: the player walked through them
            with c.at(T(*o), RZ(ang)):
                for x in pier_xs(W, bays):
                    c.box(x - 0.4, -0.2, BASE, x + 0.4, 0.6, Z_BASE - 0.4, None, bottom=False)
        for k in range(3):                  # the porch steps (face(): cx = HX in its frame -> x 0 here); the player waded in them
            c.box(-8.0 - 0.3 * k, -HY - 7.5 - 0.35 * k, BASE, 8.0 + 0.3 * k, -HY + 2.2, 0.45 - 0.15 * k, None, bottom=False)
    with c.at(T(flag_at[0], flag_at[1], 0), RZ(20)):      # turned like the drawn plinth, and no higher: its corners were walked into
        c.cbox(0, 0, BASE, 3.0, 3.0, 0.6 - BASE, None)
        c.cbox(0, 0, 0.6, 0.9, 0.9, 4.4, None)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=GROUND_Y, base=BASE, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/kurdistan_parliament.json (world x -1160.7, z -377.13), heading 180',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Exterior only; the two blue boards over the porch are blank (no lettering, no emblem).',
                       'Giant flagpole with the Kurdistan flag at Blender (-75.3, 21.1), ~78 m WNW of the building (base found on the 2025 orthophoto; '
                       'aerial): check it does not stand on a baked road; cloth must stay non-damageable, only the pole base is in the collider.',
                       'Government building: no interiors, treat as scenery (no missions) per the culture rules.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
