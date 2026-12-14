"""Mudhafaria (Choli) Minaret, Erbil — built in live Blender from refs/mudhafaria-minaret (30 photos).

36 m: an octagonal brick base (two tiers of framed pointed niches, 4-arch frieze, parapet at 15 m) carrying a
tapering round shaft of raised hazarbaf brickwork in four patterned sections, with a broken top. It stands on a
round paved plaza with a low wall, hedges and lamp posts. Origin = minaret centre (site frame), Z = 0 on the
plaza, faces of the octagon look to the cardinal directions, the door is on the east face.
"""
import json
import math
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot, floor, tan

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'mudhafaria_minaret'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/mudhafaria_minaret.json'))
GROUND_Y = round(SITE['terrain']['groundY_max'] + 0.04, 2)
BASE = -1.6

FLATS = 7.25                       # octagon across flats
SIDE = FLATS * tan(radians(22.5))  # 3.0 m
APO = FLATS / 2
Z_SOCLE, Z_T1, Z_STR, Z_T2, Z_PLAIN, Z_FRIEZE, Z_PAR = 1.2, 6.6, 7.3, 12.0, 12.9, 14.1, 15.0
Z_BALC = 14.2
H_TOP = 36.0
R0, R1 = 2.5, 2.15                 # shaft radius at the balcony and at the top
PLAZA_C = (0.74, 1.58)
PLAZA_R = 13.0

PAL = {
    # warm orange-tan baked brick as in the late-day photos (12, 15); shaft in the same family as the base
    'Brick': dict(colour='#ae8a5e', jitter=0.06, noise=0.08, detail='brick'),
    'BrickLight': dict(colour='#bd9b6c', jitter=0.05, noise=0.07, detail='brick'),
    'BrickShaft': dict(colour='#94754f', jitter=0.07, noise=0.06, detail='brick'),
    'BrickRaised': dict(colour='#c19d6c', jitter=0.08, detail='brick'),
    'Joint': dict(colour='#4e3f2e', rough=0.95),
    'Plaster': dict(colour='#b08a5f', jitter=0.04, noise=0.12),
    'Leaf': dict(colour='#4d6b33', rough=0.95, jitter=0.12, noise=0.1),
    'Bark': dict(colour='#5a4632', rough=0.9),
    'TileTurq': dict(colour='#3e8fa8', rough=0.35, jitter=0.1),
    'Iron': dict(colour='#1a1a1a', rough=0.6),
    'Shade': dict(colour='#17130f', rough=0.95),
    'Paving': dict(colour='#ad9e78', jitter=0.04, noise=0.05),
    'PavingDark': dict(colour='#8f8262', jitter=0.04),
    'Hedge': dict(colour='#3c5a2c', rough=0.95, jitter=0.08, noise=0.1),
    'Steel': dict(colour='#8a8f94', rough=0.5),
    'Lamp': dict(colour='#fff1c9', emit=1.2),
    'Wood': dict(colour='#7a5632', rough=0.8, jitter=0.06),
    'White': dict(colour='#e9e6dd', rough=0.6),
}


def niche(b, cx, z0, w_frame, h_frame, w, h, back='Plaster', door=False, tile=False, lod=False):
    """A rectangular frame recess (alfiz) holding a pointed-arch niche; local frame = one octagon face."""
    if lod:
        b.fill(arch_poly(cx, z0 + 0.2, w, h - w * 0.55, w * 0.55, 4, 'four'), -0.02, 'Shade' if door else back)
        return
    # the alfiz: a frame recessed 7 cm
    x0, x1 = cx - w_frame / 2, cx + w_frame / 2
    b.rect((x0, 0.07, z0), (w_frame, 0, 0), (0, 0, 0.0001), 'Brick')
    rise = w * 0.58
    with b.at(T(x0, 0.07, 0)):
        outl = b.wall(w_frame, h_frame, 0.26, 'BrickLight', z0=z0, n=8, grid=(0.65, 0.5),
                      windows=[(w_frame / 2, 0.22, w, h - rise - 0.22, rise, 'four')])
        b.fill(outl[0], 0.26, back, tint=0.92)
        if door:
            # the doorway is a small pointed opening at the foot of the niche, not the whole niche (photo 15)
            dw, dz = 0.95, z0 + 0.22
            door_arch = arch_poly(w_frame / 2, dz, dw, 2.5, 0.6, 5, 'pointed')
            b.fill(door_arch, 0.25, 'Shade')
            b.frame(door_arch, 0.22, 0.08, 0.04, 'BrickLight')
        b.frame(outl[0], -0.03, 0.09, 0.06, 'Brick')
        if tile:
            # remnants of turquoise glazed inlay in the spandrels
            for sx in (-1, 1):
                for k in range(3):
                    px = w_frame / 2 + sx * (w * 0.32 + 0.1 * k)
                    pz = z0 + h - rise * 0.35 + 0.16 * k
                    b.add([(px - 0.07, -0.01, pz), (px + 0.07, -0.01, pz), (px + 0.07, -0.01, pz + 0.12), (px - 0.07, -0.01, pz + 0.12)],
                          [(0, 1, 2, 3)], 'TileTurq')
        if door:
            for k in range(4):
                xx = w_frame / 2 - dw / 2 + dw * (k + 0.5) / 4
                b.box(xx - 0.02, 0.19, dz, xx + 0.02, 0.23, dz + 2.8, 'Iron', bottom=False)
            for zz in (dz + 0.9, dz + 2.0):
                b.box(w_frame / 2 - dw / 2, 0.19, zz, w_frame / 2 + dw / 2, 0.23, zz + 0.05, 'Iron')
    # reveal faces of the alfiz
    for (xa, xb, za, zb) in ((x0, x0, z0, z0 + h_frame), (x1, x1, z0, z0 + h_frame)):
        b.face_to([(xa, 0.0, za), (xa, 0.07, za), (xa, 0.07, zb), (xa, 0.0, zb)], 'Brick', (cx, -1.0, (za + zb) / 2), tint=0.85)
    b.face_to([(x0, 0.0, z0 + h_frame), (x1, 0.0, z0 + h_frame), (x1, 0.07, z0 + h_frame), (x0, 0.07, z0 + h_frame)], 'Brick',
              (cx, -1.0, z0), tint=0.8)
    b.face_to([(x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.07, z0), (x0, 0.07, z0)], 'Brick', (cx, -1.0, z0 + 2), tint=1.0)


def face(b, idx, lod=False):
    """One face of the octagon, local x 0..SIDE, front = -Y."""
    L = SIDE
    g = None if lod else (0.75, 0.42)
    pil = 0.42
    door = idx == 0
    # socle
    b.box(-0.02, -0.09, BASE, L + 0.02, 0.0, Z_SOCLE, 'Brick', grid=None if lod else (0.75, 0.4), bottom=False)
    # two niche tiers: wall with the alfiz cut out, corner pilasters proud of it
    for (za, zb, wf, hf, wn, hn, tile) in ((Z_SOCLE, Z_T1, 1.9, 4.95, 1.4, 4.5, False), (Z_STR, Z_T2, 1.85, 4.3, 1.3, 3.95, True)):
        if lod:
            b.rect((0, 0, za), (L, 0, 0), (0, 0, zb - za), 'Brick')
            niche(b, L / 2, za + 0.15, wf, hf, wn, hn, door=door and za < 2, lod=True)
        else:
            x0 = (L - wf) / 2
            b.panel([(0, za), (L, za), (L, zb), (0, zb)], 0.0, 'Brick', grid=g,
                    holes=[[(x0, za + 0.2), (x0 + wf, za + 0.2), (x0 + wf, za + 0.2 + hf), (x0, za + 0.2 + hf)]])
            niche(b, L / 2, za + 0.2, wf, hf, wn, hn, door=door and za < 2, tile=tile and idx % 2 == 1)
            for xa in (0.0, L - pil):
                b.box(xa, -0.06, za, xa + pil, 0.0, zb, 'BrickLight', grid=(None, 0.45), bottom=False)
    # string course between the tiers
    b.box(-0.03, -0.12, Z_T1, L + 0.03, 0.0, Z_T1 + 0.18, 'BrickLight')
    b.rect((0, 0, Z_T1 + 0.18), (L, 0, 0), (0, 0, Z_STR - Z_T1 - 0.36), 'Brick', None if lod else (0.75, 0.2))
    b.box(-0.03, -0.1, Z_STR - 0.18, L + 0.03, 0.0, Z_STR, 'BrickLight')
    if not lod:
        for k in range(10):
            xx = 0.12 + (L - 0.24) * k / 10
            b.box(xx, -0.06, Z_T1 + 0.24, xx + 0.14, 0.0, Z_STR - 0.24, 'BrickLight', bottom=False)
    # plain plaster band, the blind arcade frieze, parapet
    b.rect((0, 0, Z_T2), (L, 0, 0), (0, 0, Z_PLAIN - Z_T2), 'Plaster', None if lod else (1.0, 0.45))
    b.box(-0.02, -0.06, Z_PLAIN - 0.12, L + 0.02, 0.0, Z_PLAIN, 'BrickLight')
    if lod:
        b.rect((0, 0, Z_PLAIN), (L, 0, 0), (0, 0, Z_PAR - Z_PLAIN), 'Brick')
    else:
        bw = L / 4
        outl = b.wall(L, Z_FRIEZE - Z_PLAIN, 0.09, 'BrickLight', z0=Z_PLAIN, n=5, grid=(0.75, 0.4),
                      windows=[(bw * (k + 0.5), 0.2, 0.52, 0.42, 0.3, 'pointed') for k in range(4)])
        for o in outl:
            b.fill(o, 0.09, 'Plaster', tint=0.9)
        b.box(-0.03, -0.08, Z_FRIEZE - 0.1, L + 0.03, 0.0, Z_FRIEZE, 'BrickLight')
        b.panel([(0, Z_FRIEZE), (L, Z_FRIEZE), (L, Z_PAR - 0.12), (0, Z_PAR - 0.12)], 0.05, 'Brick', grid=(0.75, 0.39),
                holes=[[(0.4, Z_FRIEZE + 0.14), (L - 0.4, Z_FRIEZE + 0.14), (L - 0.4, Z_PAR - 0.3), (0.4, Z_PAR - 0.3)]])
        b.rect((0.4, 0.05, Z_FRIEZE + 0.14), (L - 0.8, 0, 0), (0, 0, Z_PAR - 0.44 - Z_FRIEZE), 'Brick', (0.14, None), 0.88)
    b.box(-0.04, -0.07, Z_PAR - 0.12, L + 0.04, 0.38, Z_PAR, 'BrickLight')
    # inner face of the parapet
    b.rect((L, 0.38, Z_BALC), (-L, 0, 0), (0, 0, Z_PAR - 0.12 - Z_BALC), 'Brick', None, 0.85)


def shaft_pattern(sec, i, k, nseg):
    """True where the hazarbaf brick stands proud. i = course, k = column."""
    if sec == 0:      # big chevrons
        p = 16
        return ((i + abs((k % p) - p // 2)) % 6) < 3
    if sec == 1:      # diagonal lattice with squares
        return (k + i) % 8 < 2 or (k - i) % 8 < 2 or ((k + i) % 8 == 5 and (k - i) % 8 == 5)
    if sec == 2:      # nested diamonds
        return ((abs((k % 8) - 4) + abs((i % 8) - 4)) % 4) < 2
    p = 8             # zig-zag
    return ((i + abs((k % p) - p // 2)) % 4) < 2


def build_shaft(b, lod=False):
    nseg = 16 if lod else 64
    zb = Z_BALC

    def rad(z):
        return R0 + (R1 - R0) * (z - zb) / (H_TOP - zb)
    rng = random.Random(4)
    # ragged top: the height of the broken edge round the shaft
    top = []
    for k in range(nseg):
        a = 2 * pi * k / nseg
        top.append(H_TOP - 0.55 - 0.55 * cos(a - 0.9) - (0.25 * rng.random() if not lod else 0.0) - 0.25 * max(0.0, sin(3 * a)))
    # section boundaries (above ground) with the three dividing bands
    bands = [(20.4, 20.7), (25.4, 26.05), (30.3, 30.6)]
    secs = [(zb + 0.05, 20.4), (20.7, 25.4), (26.05, 30.3), (30.6, H_TOP)]
    if lod:
        for si, (za, zc) in enumerate(secs):
            rows = 5
            for i in range(rows):
                z0, z1 = za + (zc - za) * i / rows, za + (zc - za) * (i + 1) / rows
                for k in range(nseg):
                    a0, a1 = 2 * pi * k / nseg, 2 * pi * (k + 1) / nseg
                    zt0 = min(z1, top[k]) if si == 3 else z1
                    zt1 = min(z1, top[(k + 1) % nseg]) if si == 3 else z1
                    if zt0 <= z0 and zt1 <= z0:
                        continue
                    b.add([(rad(z0) * cos(a0), rad(z0) * sin(a0), z0), (rad(z0) * cos(a1), rad(z0) * sin(a1), z0),
                           (rad(zt1) * cos(a1), rad(zt1) * sin(a1), zt1), (rad(zt0) * cos(a0), rad(zt0) * sin(a0), zt0)],
                          [(0, 1, 2, 3)], 'BrickShaft' if (i + k + si) % 2 else 'BrickRaised', smooth=True)
        for za, zc in bands:
            b.lathe([(rad(za) + 0.06, za), (rad(zc) + 0.06, zc)], nseg, 'BrickLight')
        return top
    # the core carries the joints' shadow colour; courses of bricks float 1 cm / 6 cm proud of it
    course = 0.2
    for si, (za, zc) in enumerate(secs):
        rows = max(1, round((zc - za) / course))
        dz = (zc - za) / rows
        for i in range(rows):
            z0, z1 = za + dz * i, za + dz * (i + 1)
            for k in range(nseg):
                kk = (k + 1) % nseg
                if si == 3 and z0 >= min(top[k], top[kk]):
                    continue
                zt0 = min(z1, top[k]) if si == 3 else z1
                zt1 = min(z1, top[kk]) if si == 3 else z1
                up = shaft_pattern(si, i, k, nseg)
                off = 0.065 if up else 0.012
                a0, a1 = 2 * pi * (k + 0.06) / nseg, 2 * pi * (k + 0.94) / nseg
                r0_, r1_ = rad(z0) + off, rad(z1) + off
                b.add([(r0_ * cos(a0), r0_ * sin(a0), z0 + 0.012), (r0_ * cos(a1), r0_ * sin(a1), z0 + 0.012),
                       (r1_ * cos(a1), r1_ * sin(a1), zt1 - 0.012), (r1_ * cos(a0), r1_ * sin(a0), zt0 - 0.012)], [(0, 1, 2, 3)],
                      'BrickRaised' if up else 'BrickShaft', tint=1.0 if up else 0.8)
    # core, with the ragged rim and the inside of the broken top
    rings_out, rings_in = [], []
    b.loft([[(rad(zb) * cos(2 * pi * k / nseg), rad(zb) * sin(2 * pi * k / nseg), zb) for k in range(nseg)],
            [(rad(top[k]) * cos(2 * pi * k / nseg), rad(top[k]) * sin(2 * pi * k / nseg), top[k]) for k in range(nseg)]],
           'Joint', smooth=True)
    ri = 0.72
    rim_o = [(rad(top[k]) * cos(2 * pi * k / nseg), rad(top[k]) * sin(2 * pi * k / nseg), top[k]) for k in range(nseg)]
    rim_i = [(rad(top[k]) * ri * cos(2 * pi * k / nseg), rad(top[k]) * ri * sin(2 * pi * k / nseg), top[k] - 0.1) for k in range(nseg)]
    low_i = [(rad(30.0) * ri * cos(2 * pi * k / nseg), rad(30.0) * ri * sin(2 * pi * k / nseg), 31.0) for k in range(nseg)]
    b.loft([rim_o, rim_i], 'BrickShaft', smooth=False)
    b.loft([rim_i, low_i], 'Joint', smooth=True)
    b.add(low_i, [tuple(range(nseg))], 'Shade')
    # dividing bands: two proud brick rings with a recessed strip of small rosettes / script between
    for za, zc in bands:
        b.lathe([(rad(za) + 0.02, za), (rad(za) + 0.11, za + 0.02), (rad(za) + 0.11, za + 0.09), (rad(za) + 0.05, za + 0.11),
                 (rad(zc) + 0.05, zc - 0.11), (rad(zc) + 0.11, zc - 0.09), (rad(zc) + 0.11, zc - 0.02), (rad(zc) + 0.02, zc)],
                nseg, 'BrickLight', smooth=True)
        for k in range(nseg // 2):
            a = 2 * pi * (k + 0.5) / (nseg // 2)
            zm = (za + zc) / 2
            hh = (zc - za) * 0.22
            rr = rad(zm) + 0.085
            t = (-sin(a), cos(a))
            b.add([(rr * cos(a) - t[0] * 0.07, rr * sin(a) - t[1] * 0.07, zm), (rr * cos(a), rr * sin(a), zm - hh),
                   (rr * cos(a) + t[0] * 0.07, rr * sin(a) + t[1] * 0.07, zm), (rr * cos(a), rr * sin(a), zm + hh)], [(0, 3, 2, 1)],
                  'BrickRaised')
    return top


def build_model(b, lod=False):
    # octagon: eight faces, face 0 looks east (door)
    for idx in range(8):
        a = idx * 45.0                       # outward normal bearing (0 = +X east)
        nx, ny = cos(radians(a)), sin(radians(a))
        tx, ty = -ny, nx                     # along the face, left -> right seen from outside
        ox, oy = nx * APO - tx * SIDE / 2, ny * APO - ty * SIDE / 2
        with b.at(T(ox, oy, 0), RZ(a + 90)):
            face(b, idx, lod)
    # balcony floor ring
    oct_in = [((APO - 0.38) / cos(radians(22.5)) * cos(radians(22.5 + 45 * k)), (APO - 0.38) / cos(radians(22.5)) * sin(radians(22.5 + 45 * k)))
              for k in range(8)]
    b.cap(oct_in, Z_BALC, 'Paving', holes=[circle_pts(R0 - 0.02, 16 if lod else 32)])
    top = build_shaft(b, lod)
    if not lod:
        # the two stair openings at the foot of the shaft, wrought-iron grilles
        for a in (35.0, 215.0):
            ra = radians(a)
            with b.at(T((R0 + 0.075) * cos(ra), (R0 + 0.075) * sin(ra), 0), RZ(a + 90)):
                b.fill(arch_poly(0, Z_PAR + 0.25, 0.75, 0.7, 0.5, 5, 'pointed'), 0.0, 'Shade')
                b.frame(arch_poly(0, Z_PAR + 0.25, 0.75, 0.7, 0.5, 5, 'pointed'), -0.02, 0.1, 0.05, 'BrickLight')
                for k in range(4):
                    xx = -0.3 + 0.2 * k
                    b.box(xx - 0.012, -0.03, Z_PAR + 0.25, xx + 0.012, -0.01, Z_PAR + 1.3, 'Iron', bottom=False)
        # floodlights on the parapet corners
        for k in range(8):
            a = radians(22.5 + 45 * k)
            rr = (APO + 0.02) / cos(radians(22.5))
            with b.at(T(rr * cos(a), rr * sin(a), Z_PAR), RZ(degrees(a) + 90), RX(-35)):
                b.box(-0.17, -0.1, 0.02, 0.17, 0.12, 0.26, 'Steel')
                b.add([(-0.14, 0.125, 0.05), (0.14, 0.125, 0.05), (0.14, 0.125, 0.23), (-0.14, 0.125, 0.23)], [(3, 2, 1, 0)], 'Lamp')
    return top


def lamp_post(b):
    """Black cast-iron post with three lanterns."""
    b.lathe([(0.17, 0.0), (0.17, 0.25), (0.09, 0.4), (0.06, 1.2), (0.05, 3.1), (0.09, 3.2), (0.05, 3.3)], 8, 'Iron')
    for a in (0, 120, 240):
        ra = radians(a)
        px, py = 0.42 * cos(ra), 0.42 * sin(ra)
        b.tube([(0, 0, 3.05), (px * 0.6, py * 0.6, 3.3), (px, py, 3.25)], 0.022, 'Iron', seg=4)
        with b.at(T(px, py, 3.25)):
            b.lathe([(0.05, 0.0), (0.12, 0.05), (0.1, 0.3), (0.13, 0.32), (0.02, 0.45)], 6, 'Iron', smooth=False)
            b.lathe([(0.085, 0.07), (0.075, 0.28)], 6, 'Lamp', smooth=False)
    with b.at(T(0, 0, 3.3)):
        b.lathe([(0.06, 0.0), (0.14, 0.06), (0.12, 0.36), (0.15, 0.38), (0.02, 0.55)], 6, 'Iron', smooth=False)
        b.lathe([(0.1, 0.08), (0.09, 0.33)], 6, 'Lamp', smooth=False)


def tree(b, h, r, lod=False):
    """Low-poly park tree: trunk and a rounded crown."""
    b.cyl(0, 0, -0.6, 0.14, h * 0.45 + 0.6, 'Bark', seg=4 if lod else 5, smooth=False)     # sunk: the park slopes off the plaza
    b.lathe([(0.0, h * 0.32), (r * 0.8, h * 0.42), (r, h * 0.62), (r * 0.72, h * 0.86), (0.0, h)], 5 if lod else 7, 'Leaf',
            smooth=True)


def bench(b):
    for sx in (-0.75, 0.75):
        b.box(sx - 0.03, -0.25, 0, sx + 0.03, 0.25, 0.42, 'Iron', bottom=False)
        b.box(sx - 0.03, 0.2, 0.42, sx + 0.03, 0.26, 0.85, 'Iron', bottom=False)
    for k in range(4):
        b.box(-0.85, -0.24 + 0.12 * k, 0.42, 0.85, -0.15 + 0.12 * k, 0.46, 'Wood')
    for k in range(3):
        b.box(-0.85, 0.2, 0.52 + 0.12 * k, 0.85, 0.24, 0.61 + 0.12 * k, 'Wood')


def build_plaza(b, c=None, lod=False):
    cx, cy = PLAZA_C
    seg = 24 if lod else 48
    ring = circle_pts(PLAZA_R, seg, cx=cx, cy=cy)
    b.prism(ring, BASE, 0.06, 'Paving', bottom=False)
    if not lod:
        # paving rings and radial joints
        for r in (5.2, 9.0):
            b.cap(circle_pts(r + 0.18, seg, cx=cx, cy=cy), 0.075, 'PavingDark', holes=[circle_pts(r, seg, cx=cx, cy=cy)])
    # low brick wall with four gaps, hedge behind it
    gaps = (0.0, 97.0, 171.0, 262.0)
    n = 36
    for k in range(n):
        a0, a1 = 360.0 * k / n, 360.0 * (k + 1) / n
        am = (a0 + a1) / 2
        if any(abs((am - g + 180) % 360 - 180) < 9.0 for g in gaps):
            continue
        p0 = (cx + (PLAZA_R - 0.4) * cos(radians(a0)), cy + (PLAZA_R - 0.4) * sin(radians(a0)))
        p1 = (cx + (PLAZA_R - 0.4) * cos(radians(a1)), cy + (PLAZA_R - 0.4) * sin(radians(a1)))
        L = hypot(p1[0] - p0[0], p1[1] - p0[1])
        ang = degrees(atan2(p1[1] - p0[1], p1[0] - p0[0]))
        for bb in (b, c):
            if bb is None:
                continue
            with bb.at(T(p0[0], p0[1], 0), RZ(ang)):
                bb.box(0, -0.15, 0.0, L, 0.15, 0.62, None if bb is c else 'Brick', bottom=False, grid=None if (lod or bb is c) else (0.75, 0.31))
                if bb is b:
                    b.box(-0.02, -0.19, 0.62, L + 0.02, 0.19, 0.7, 'BrickLight')
                    if k % 2 == 0:
                        b.box(0.1, -1.1, 0.0, L - 0.1, -0.35, 1.25, 'Hedge', bottom=False)
    if c is None:
        # park trees round the hedge ring, clear of the four paths (photos 05, 06)
        rng = random.Random(11)
        for k in range(16):
            a = 360.0 * (k + 0.5) / 16
            if any(abs((a - g + 180) % 360 - 180) < 14.0 for g in gaps):
                continue
            rr = PLAZA_R + 2.2 + 1.2 * rng.random()
            with b.at(T(cx + rr * cos(radians(a)), cy + rr * sin(radians(a)), 0.0)):
                tree(b, 5.0 + 2.5 * rng.random(), 1.5 + 0.6 * rng.random(), lod)
        # avenue of white busts on plinths leading south into the park (16, 27)
        for sx in (-1, 1):
            for k in range(3):
                with b.at(T(cx + sx * 2.4, cy - PLAZA_R - 1.5 - 3.0 * k, 0.0)):
                    b.box(-0.3, -0.3, 0.0, 0.3, 0.3, 1.15, 'White', bottom=False)
                    if not lod:
                        b.lathe([(0.26, 1.15), (0.26, 1.35), (0.12, 1.45), (0.1, 1.55), (0.14, 1.7), (0.12, 1.85), (0.01, 1.9)],
                                6, 'White', smooth=True)
    if lod:
        return
    for a in (20.0, 75.0, 130.0, 200.0, 240.0, 310.0):
        with b.at(T(cx + (PLAZA_R - 2.2) * cos(radians(a)), cy + (PLAZA_R - 2.2) * sin(radians(a)), 0.06)):
            lamp_post(b)
    with b.at(T(APO + 2.3, -1.6, 0.06)):
        lamp_post(b)
    for a in (48.0, 150.0, 225.0, 290.0):
        with b.at(T(cx + (PLAZA_R - 1.6) * cos(radians(a)), cy + (PLAZA_R - 1.6) * sin(radians(a)), 0.06), RZ(a - 90)):
            bench(b)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    for lod in (False, True):
        b = B(seed=3)
        build_model(b, lod)
        build_plaza(b, None, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=3.0, rays=14, strength=0.55, ground_z=0.0)
        out.append((o, b.tris()))
    lodc = collection_named('ExportLOD')
    lodc.hide_viewport = True
    lodc.hide_render = True
    c = B()
    oct_out = [((APO + 0.1) / cos(radians(22.5)) * cos(radians(22.5 + 45 * k)), (APO + 0.1) / cos(radians(22.5)) * sin(radians(22.5 + 45 * k)))
               for k in range(8)]
    c.prism(oct_out, BASE, Z_PAR, None)
    c.cyl(0, 0, Z_PAR, R0 + 0.1, H_TOP - Z_PAR, None, seg=10, smooth=False)
    c.prism(circle_pts(PLAZA_R, 16, cx=PLAZA_C[0], cy=PLAZA_C[1]), BASE, 0.06, None)
    build_plaza(B(), c, True)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=GROUND_Y, base=BASE, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/mudhafaria_minaret.json (world x -834.68, z 256.43), heading 180',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Model reaches 14 m from the origin (round plaza, centre 0.74 E / 1.58 N of the minaret): use the plaza ring '
                       '(sites/mudhafaria_minaret_plaza.json) for hiding baked roofs/props.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
