"""Erbil Rotana hotel — built in live Blender from refs/rotana-erbil (17 photos + aerials).

Absolute world heights (groundY 0) in the frame of sites/rotana_erbil.json. A twelve-storey V-plan slab whose apex
points east: stone-framed fronts with ribbon windows, a full-height notch cut into the apex and bridged by the
top two floors over a sloped soffit, a glazed half-octagon atrium shaft standing in the notch on a glass
skylight; two-storey podium with round columns, the lobby block with its glass porte-cochere over the hotel
drive (the baked service road), a round glass drum and the cypress roof garden.
Local frame: origin at the V apex, +Y = out of the apex (bearing 98 deg, towards the street), +X = south.
No lettering: the sign bands and the logo roundel are left out.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'rotana_erbil'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/rotana_erbil.json'))
_TR = SITE['terrain']
APEX = (18.1, -1.7)
ROT = -98.45
Z0 = -37.35                       # ground floor: on top of the highest ground under the podium (-37.4)
BASE = -40.4
H_POD, FLOOR, NFL = 9.5, 3.4, 10
ZR = Z0 + H_POD + FLOOR * NFL     # main roof
LA, DEP = 44.0, 14.0              # arm length along the front, arm depth
CX, SX = 0.859, 0.511             # an arm runs back from the apex along (-/+CX, -SX)
NOTCH = 5.5                       # half width of the notch
G = (3.0, 1.1)

PAL = {
    'Stone': dict(colour='#d8d3c6', jitter=0.03, noise=0.04, detail='stone'),
    'StoneShade': dict(colour='#b3b0a4', jitter=0.03),
    'Soffit': dict(colour='#8c8a7e'),
    'GlassRib': dict(colour='#638890', jitter=0.08),
    'GlassDark': dict(colour='#3a4e53', jitter=0.06),
    'GlassPod': dict(colour='#2c3a40'),
    'Metal': dict(colour='#e6e8ea', rough=0.35),
    'Steel': dict(colour='#c9cdd0', rough=0.4),
    'Roof': dict(colour='#b9b6ab', jitter=0.03, noise=0.04),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.04),
    'Cypress': dict(colour='#2f5a34', jitter=0.12, rough=0.9),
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


def LB(x, y):
    return (round(APEX[0] + x * _CA - y * _SA, 1), round(APEX[1] + x * _SA + y * _CA, 1))


def zg(x, y):
    return terrain(*LB(x, y))


def front(b, lod, mirror):
    """Street face of one arm, in a face frame (wall on y = 0 facing -y). s = distance from the apex."""
    X = (lambda s: LA - s) if mirror else (lambda s: s)
    z1 = Z0 + H_POD
    s_n = NOTCH / CX                                    # the notch eats the first 6.4 m of each face
    xa, xb = sorted((X(s_n), X(LA)))
    b.rect((xa, 0, z1), (xb - xa, 0, 0), (0, 0, ZR + 1.2 - z1), 'Stone', None if lod else G)
    # ribbon zone: a band of ten panes per floor, taller on the top floor
    r0, r1 = sorted((X(18.7), X(41.4)))
    for k in range(NFL):
        zs = z1 + FLOOR * k + 0.95
        hh = 2.1 if k < NFL - 1 else 2.7
        if lod:
            b.fill(rect_poly((r0 + r1) / 2, zs, r1 - r0, hh), -0.04, 'GlassRib')
            continue
        for j in range(10):
            b.fill(rect_poly(r0 + (r1 - r0) * (j + 0.5) / 10, zs, (r1 - r0) / 10 - 0.08, hh), -0.02, 'GlassRib')
        # two wide punched windows beside the notch
        for s in (10.0, 15.1):
            o = rect_poly(X(s), zs, 3.0, 2.0)
            b.fill(o, -0.03, 'GlassRib')
            b.frame(o, -0.03, 0.14, 0.08, 'StoneShade')
            b.box(X(s) - 0.05, -0.1, zs, X(s) + 0.05, -0.03, zs + 2.0, 'Metal', bottom=False)
    if lod:
        for s in (10.0, 15.1):
            b.fill(rect_poly(X(s), z1 + 0.95, 3.0, FLOOR * NFL - 1.6), -0.04, 'GlassRib', tint=0.8)
        return
    # projecting stone frame round the ribbons, thin sills
    for (sa, sb) in ((41.4, LA), (18.2, 18.7)):
        x0, x1 = sorted((X(sa), X(sb)))
        b.box(x0, -0.3, z1, x1, 0.0, ZR + 1.2, 'Stone', bottom=False, grid=(None, FLOOR))
    b.box(r0, -0.3, ZR + 0.1, r1, 0.0, ZR + 1.2, 'Stone')
    for k in range(NFL):
        b.box(r0, -0.16, z1 + FLOOR * k + 0.8, r1, 0.0, z1 + FLOOR * k + 0.95, 'StoneShade')


def back(b, lod, L):
    """Garden face of an arm (frame: wall on y = 0 facing -y): stone with punched windows."""
    z1 = Z0 + H_POD
    b.rect((0, 0, BASE), (L, 0, 0), (0, 0, ZR + 1.2 - BASE), 'Stone', None if lod else G)
    n = 9
    for j in range(n):
        x = L * (j + 0.5) / n
        if lod:
            b.fill(rect_poly(x, z1 + 0.95, 2.0, FLOOR * NFL - 1.6), -0.04, 'GlassRib', tint=0.8)
            continue
        for k in range(NFL):
            b.fill(rect_poly(x, z1 + FLOOR * k + 0.95, 2.2, 1.9), -0.03, 'GlassRib')
        for k in range(2):
            b.fill(rect_poly(x, Z0 + 0.9 + 4.4 * k, 2.6, 3.0), -0.03, 'GlassPod')


def end(b, lod):
    """Arm end (frame: 14 m wall on y = 0 facing -y): stone with a glazed vertical bay."""
    b.rect((0, 0, BASE), (DEP, 0, 0), (0, 0, ZR + 1.2 - BASE), 'Stone', None if lod else G)
    b.fill(rect_poly(DEP / 2, Z0 + H_POD + 0.6, 3.2, FLOOR * NFL - 1.0), -0.04, 'GlassRib' if lod else 'GlassDark')
    if not lod:
        for k in range(1, NFL):
            b.box(DEP / 2 - 1.6, -0.1, Z0 + H_POD + FLOOR * k - 0.1, DEP / 2 + 1.6, -0.04, Z0 + H_POD + FLOOR * k + 0.1, 'Metal')


def slab(b, c, lod=False):
    z1 = Z0 + H_POD
    FN, FS = (-LA * CX, -LA * SX), (LA * CX, -LA * SX)                     # far ends of the fronts
    BN, BS = (FN[0] + DEP * SX, FN[1] - DEP * CX), (FS[0] - DEP * SX, FS[1] - DEP * CX)
    J = (0.0, -DEP / CX)                                                   # inner corner of the V
    Lb = hypot(BN[0] - J[0], BN[1] - J[1])
    with b.at(RZ(210.75)):
        front(b, lod, False)
    with b.at(T(FS[0], FS[1], 0), RZ(149.25)):
        front(b, lod, True)
    with b.at(T(BN[0], BN[1], 0), RZ(30.75)):
        back(b, lod, Lb)
    with b.at(T(J[0], J[1], 0), RZ(-30.75)):
        back(b, lod, Lb)
    with b.at(T(FN[0], FN[1], 0), RZ(-59.25)):
        end(b, lod)
    with b.at(T(BS[0], BS[1], 0), RZ(59.25)):
        end(b, lod)
    # the notch: stone returns and back wall, the bridge of the top two floors with its sloped soffit
    yn, yb = -NOTCH * SX / CX, -9.5
    zf, zk = ZR - 2 * FLOOR, ZR - 2 * FLOOR - 4.0
    for s in (-1, 1):
        v = [(s * NOTCH, yn, z1), (s * NOTCH, yb, z1), (s * NOTCH, yb, zk), (s * NOTCH, yn, zf)]
        b.add(v if s > 0 else v[::-1], [(0, 1, 2, 3)], 'Stone')
    b.rect((-NOTCH, yb, z1), (2 * NOTCH, 0, 0), (0, 0, zk - z1), 'StoneShade')
    b.add([(-NOTCH, yn, zf), (0, 0, zf), (NOTCH, yn, zf)], [(0, 1, 2)], 'Soffit')
    b.add([(-NOTCH, yn, zf), (NOTCH, yn, zf), (NOTCH, yb, zk), (-NOTCH, yb, zk)], [(0, 1, 2, 3)], 'Soffit')
    for s in (-1, 1):
        pa, pb = (s * NOTCH, yn), (0.0, 0.0)
        for k in range(2):
            za = zf + FLOOR * k
            v = [(pa[0], pa[1], za), (pb[0], pb[1], za), (pb[0], pb[1], za + 0.95), (pa[0], pa[1], za + 0.95)]
            b.add(v[::-1] if s < 0 else v, [(0, 1, 2, 3)], 'Stone')
            v = [(pa[0], pa[1], za + 0.95), (pb[0], pb[1], za + 0.95), (pb[0], pb[1], za + FLOOR), (pa[0], pa[1], za + FLOOR)]
            b.add(v[::-1] if s < 0 else v, [(0, 1, 2, 3)], 'GlassRib')
        v = [(pa[0], pa[1], ZR), (pb[0], pb[1], ZR), (pb[0], pb[1], ZR + 1.2), (pa[0], pa[1], ZR + 1.2)]
        b.add(v[::-1] if s < 0 else v, [(0, 1, 2, 3)], 'Stone')
    # glazed atrium shaft in the notch, standing on a glass lean-to skylight
    sh = [(-3.75, yb), (-2.2, -6.5), (2.2, -6.5), (3.75, yb)]
    nf = 1 if lod else 8
    for (xa, ya), (xb, yb_) in zip(sh, sh[1:]):
        for k in range(nf):
            za, zb_ = z1 + (zk - z1) * k / nf, z1 + (zk - z1) * (k + 1) / nf
            b.add([(xb, yb_, za), (xa, ya, za), (xa, ya, zb_), (xb, yb_, zb_)], [(0, 1, 2, 3)], 'GlassDark')
        if not lod:
            b.box(xa - 0.08, ya - 0.08, z1, xa + 0.08, ya + 0.08, zk, 'Metal', bottom=False)
    b.add([(NOTCH - 0.6, -1.0, z1 + 0.1), (-NOTCH + 0.6, -1.0, z1 + 0.1), (-2.2, -6.5, z1 + 4.6), (2.2, -6.5, z1 + 4.6)], [(0, 1, 2, 3)], 'GlassDark')
    for s in (-1, 1):
        v = [(s * (NOTCH - 0.6), -1.0, z1 + 0.1), (s * 2.2, -6.5, z1 + 4.6), (s * (NOTCH - 0.6), -6.5, z1 + 0.1)]
        b.add(v if s > 0 else v[::-1], [(0, 1, 2)], 'GlassDark')
    # roofs: slab roof behind the parapet, thin metal edge with outriggers, lift core
    roof = [(0.0, 0.0), FN, BN, J, BS, FS]
    b.cap(roof, ZR + 0.6, 'Roof')
    for (p, q) in ((BN, J), (J, BS)):
        b.add([(q[0], q[1], ZR + 0.6), (p[0], p[1], ZR + 0.6), (p[0], p[1], ZR + 1.2), (q[0], q[1], ZR + 1.2)], [(0, 1, 2, 3)], 'Stone', tint=0.85)
    for (p, q, nx_, ny_) in (((0.0, 0.0), FN, -SX, CX), (FS, (0.0, 0.0), SX, CX)):
        v = [(p[0], p[1], ZR + 1.2), (q[0], q[1], ZR + 1.2), (q[0] + 1.3 * nx_, q[1] + 1.3 * ny_, ZR + 1.5), (p[0] + 1.3 * nx_, p[1] + 1.3 * ny_, ZR + 1.5)]
        b.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], 'Metal')
        if not lod:
            for k in range(1, 12):
                t = k / 12
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                b.bar((x, y, ZR + 0.2), (x + 1.3 * nx_, y + 1.3 * ny_, ZR + 1.45), 0.08, 'Metal')
    b.box(-5.0, -24.5, BASE, 5.0, -13.0, ZR + 3.6, 'Stone', grid=None if lod else G)
    if not lod:
        for (x, y) in ((-20.0, -19.0), (19.0, -18.0)):
            b.cbox(x, y, ZR + 0.6, 7.0, 4.0, 2.2, 'Grey')
    if c is not None:
        c.prism([(0.0, 0.0), FN, BN, J, BS, FS], z1, ZR + 1.2, None, bottom=True)
        c.box(-5.0, -24.5, BASE, 5.0, -13.0, ZR + 3.6, None, bottom=False)


PODIUM = [(-9.0, 1.6), (9.0, 1.6), (28.8, -10.2), (25.8, -15.3), (37.8, -22.5), (30.6, -34.5), (0.0, -16.3),
          (-30.6, -34.5), (-37.8, -22.5), (-25.8, -15.3), (-28.8, -10.2)]


def podium(b, c, lod=False):
    """Two-storey podium in front of and under the arms; lobby block, porte-cochere, glass drum, roof garden."""
    z1 = Z0 + H_POD
    poly = PODIUM
    b.cap(poly[::-1], z1, 'Roof')
    if c is not None:
        c.prism(poly[::-1], BASE, z1, None)
    # street fronts (walked anticlockwise so the wall faces outwards): deep stone fascia over dark glazing set back
    # behind round stone columns, all on a stone plinth that fills the fall of the ground
    for i in (1, 2, 3, 8, 9, 10):
        (xb, yb), (xa, ya) = poly[i], poly[(i + 1) % len(poly)]
        L = hypot(xb - xa, yb - ya)
        with b.at(T(xa, ya, 0), RZ(degrees(atan2(yb - ya, xb - xa)))):
            b.rect((0, 0, z1 - 3.0), (L, 0, 0), (0, 0, 3.0), 'Stone', None if lod else G)
            b.rect((0, 0, BASE), (L, 0, 0), (0, 0, Z0 - BASE), 'Stone')
            b.rect((0, 0, Z0), (L, 0, 0), (0, 1.2, 0), 'StoneShade')
            b.rect((0, 1.2, Z0), (L, 0, 0), (0, 0, z1 - 3.0 - Z0), 'GlassPod')
            b.rect((0, 1.2, z1 - 3.0), (L, 0, 0), (0, -1.2, 0), 'StoneShade')
            if L > 8:
                n = max(2, round(L / 6.5))
                for k in range(n + 1):
                    b.cyl(L * k / n if 0 < k < n else (0.5 if k == 0 else L - 0.5), 0.55, Z0, 0.45, z1 - 3.0 - Z0, 'Stone',
                          seg=6 if lod else 12, caps=False)
    # lobby block in front of the notch: stone frame, glazed middle, steps down to the drive
    zl = Z0 + 11.0
    yl = PODIUM[0][1]
    b.box(-9.0, -1.0, BASE, 9.0, yl, zl, 'Stone', grid=None if lod else G)
    with b.at(T(9.0, yl, 0), RZ(180)):
        b.fill(rect_poly(9.0, Z0 + 0.05, 8.4, 6.4), -0.04, 'GlassPod')
        if not lod:
            b.frame(rect_poly(9.0, Z0 + 0.05, 8.4, 6.4), -0.04, 0.2, 0.1, 'Metal', closed=False)
            for k in range(1, 4):
                b.box(4.8 + 2.1 * k - 0.05, -0.1, Z0, 4.8 + 2.1 * k + 0.05, -0.04, Z0 + 6.4, 'Metal', bottom=False)
            b.fill(rect_poly(9.0, Z0 + 7.3, 8.4, 2.0), -0.04, 'GlassRib')
    zd = min(zg(x, yl + 2.0) for x in (-6.0, 0.0, 6.0))            # the drive in front of the lobby
    ns_ = max(1, int((Z0 - zd) / 0.16 + 0.999))
    for k in range(ns_):
        b.box(-6.5, yl, BASE, 6.5, yl + 0.32 * (ns_ - k), Z0 - 0.16 * (ns_ - k), 'Stone', bottom=False)
        if c is not None:
            c.box(-6.5, yl, BASE, 6.5, yl + 0.32 * (ns_ - k), Z0 - 0.16 * (ns_ - k), None, bottom=False)
    if c is not None:
        c.box(-9.0, -1.0, BASE, 9.0, yl, zl, None, bottom=False)
    # porte-cochere: glass space-frame canopy spanning the drive
    zc = zd + 6.0
    b.add([(-7.5, yl, zc + 0.5), (7.5, yl, zc + 0.5), (7.5, 10.4, zc + 0.5), (-7.5, 10.4, zc + 0.5)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'GlassRib')
    for y in (yl + 0.12, 10.4):
        b.box(-7.5, y - 0.12, zc, 7.5, y + 0.12, zc + 0.5, 'Steel')
    for x in (-7.5, 7.5):
        b.box(x - 0.12, yl, zc, x + 0.12, 10.4, zc + 0.5, 'Steel')
        # the canopy hangs from the lobby front on tie rods: no columns, the drive and its branch stay clear
        b.bar((x, yl - 0.1, zl - 0.6), (x, 9.6, zc + 0.5), 0.12, 'Steel')
        b.bar((x * 0.4, yl - 0.1, zl - 0.6), (x * 0.4, 9.6, zc + 0.5), 0.1, 'Steel')
    if not lod:
        for k in range(1, 8):
            b.box(-7.5 + 15.0 * k / 8 - 0.04, yl, zc + 0.2, -7.5 + 15.0 * k / 8 + 0.04, 10.4, zc + 0.5, 'Steel')
        for k in range(1, 5):
            b.box(-7.5, yl + (10.4 - yl) * k / 5 - 0.04, zc + 0.2, 7.5, yl + (10.4 - yl) * k / 5 + 0.04, zc + 0.5, 'Steel')
    # round glass drum south of the lobby, cypress roof garden along the podium edge
    b.cyl(13.5, -2.6, BASE, 4.05, Z0 + 0.3 - BASE, 'Stone', seg=10 if lod else 20, caps=False, smooth=False)
    b.cyl(13.5, -2.6, Z0 + 0.3, 4.0, 6.3, 'GlassRib', seg=10 if lod else 20, caps=False, smooth=False)
    b.cyl(13.5, -2.6, Z0 + 6.6, 4.3, 1.2, 'Stone', seg=10 if lod else 20)
    if c is not None:
        c.cyl(13.5, -2.6, BASE, 4.0, Z0 + 7.8 - BASE, None, seg=8)
    if not lod:
        for i in (1, 10):
            (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % len(poly)]
            for k in range(1, 10):
                t = k / 10
                with b.at(T(xa + (xb - xa) * t, ya + (yb - ya) * t - 1.0, z1)):
                    b.lathe([(0.2, 0.0), (0.75, 0.5), (0.5, 1.8), (0.0, 3.2)], 6, 'Cypress', smooth=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=9)
        with b.at(T(APEX[0], APEX[1], 0), RZ(ROT)):
            if lod:
                podium(b, None, True)
                slab(b, None, True)
            else:
                with c.at(T(APEX[0], APEX[1], 0), RZ(ROT)):
                    podium(b, c, False)
                    slab(b, c, False)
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
    poly = PODIUM[:6] + [(0.0, -24.5)] + PODIUM[7:]
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), revision=2,
                origin='frame centre of sites/rotana_erbil.json (world x -3149.23, z 238.12), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Hotel: no lettering and no logo (sign bands and the roundel are left out). Neutral in-game name needed.',
                       'Hide the baked 1458 m2 roof (OSM way 856111295) and clear props under the model outline, Blender: %s.'
                       % ([LB(x, y) for x, y in poly],),
                       'The whole building stands on top of the highest ground under it (floor %.2f); the fall of the ground is filled by a '
                       'stone plinth, and steps lead from the lobby down to the drive.' % Z0,
                       'Revision 2: the glass porte-cochere now hangs from the lobby front on tie rods - no columns on the drive or its branch '
                       '(the north column stood on a service-road branch). Canopy underside 6 m above the drive.',
                       'Service roads touch the north end of the slab and pass 4 m east of the south arm: check the podium fronts. '
                       'The red-roofed restaurant and the garden wings behind stay baked.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
