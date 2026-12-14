"""Jalil Khayat Mosque, Erbil — built in live Blender from refs/jalil-khayat-mosque (28 photos, OSM, aerials).

Ottoman-style prayer hall (44 x 46 m) on the qibla axis (193°): central cream dome on a windowed drum with four
turrets, half-domes on the four sides, two ~65 m minarets with three muqarnas balconies at the north corners,
an arcaded court with rows of small white domes on the west, a narrower one on the east with a turquoise-domed
pavilion, the ablution kiosk and tiled gate on the north courtyard. Local frame: origin = hall centre,
+Y = entrance side (bearing 13°), -Y = qibla; Z = 0 is the courtyard paving.
"""
import json
import math
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot, tan

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'jalil_khayat'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/jalil_khayat.json'))
GROUND_Y = round(SITE['terrain']['groundY_max'] + 0.04, 2)
BASE = round(SITE['terrain']['outline']['min'] - GROUND_Y - 1.2, 1)
HALL_C = (4.2, -17.7)         # Blender XY of the hall centre (the OSM notch = the hall's north face)
ROT = -13.0                   # local +Y -> bearing 13 deg
HW, HD = 22.0, 23.0           # hall half width / half depth
H_PAR = 29.0                  # hall parapet
G = (2.6, 1.3)

PAL = {
    # warm golden sandstone and sand-cream domes, as in photos 05, 06, 09 (the old cool white read as plaster)
    'Stone': dict(colour='#cba270', jitter=0.04, noise=0.07, detail='brick'),
    'StoneLight': dict(colour='#dcbf8f', jitter=0.035, noise=0.05, detail='brick'),
    'StoneDark': dict(colour='#b18e60', jitter=0.04, noise=0.06, detail='brick'),
    'Cream': dict(colour='#e6d3ab', rough=0.6, jitter=0.02, noise=0.04),
    'CreamShade': dict(colour='#cdb68c', rough=0.65, jitter=0.02),
    'Turq': dict(colour='#55bca6', rough=0.3, jitter=0.07),
    'TurqDark': dict(colour='#2f8f86', rough=0.3, jitter=0.06),
    'Cobalt': dict(colour='#2b3f9a', rough=0.35, jitter=0.05),
    'White': dict(colour='#f2f2ee', rough=0.5),
    'Gold': dict(colour='#c9a24a', rough=0.35, jitter=0.05),
    'GoldDome': dict(colour='#c9b17a', rough=0.5, jitter=0.05),
    'Lattice': dict(colour='#efe9d8', rough=0.6),
    'GlassDark': dict(colour='#2c3640'),
    'Shade': dict(colour='#1d1a16', rough=0.95),
    'Wood': dict(colour='#8a5a2b', rough=0.6, jitter=0.06),
    'Marble': dict(colour='#e8e2d6', rough=0.3, jitter=0.03, noise=0.04),
    'MarbleDark': dict(colour='#8c5c44', rough=0.35),
    'Fence': dict(colour='#b89a6a', rough=0.5),
    'Roof': dict(colour='#bfb199', jitter=0.03, noise=0.06),
    'Iron': dict(colour='#2a2a28', rough=0.6),
    'Lamp': dict(colour='#fff1c9', emit=1.2),
}


# ------------------------------------------------------------------------------ pieces

def lattice_window(b, cx, z0, w, h, y=0.0, depth=0.3, lod=False):
    """Pointed window with a white pierced screen, set in a wall face at y (front = -Y)."""
    rise = w * 0.6
    out = arch_poly(cx, z0, w, h - rise, rise, 4 if lod else 6, 'four')
    if lod:
        b.fill(out, y - 0.03, 'Lattice')
        return
    b.fill(out, y - 0.04, 'Lattice')
    # dark slots of the screen
    nx = max(2, int(w / 0.45))
    nz = max(2, int((h - rise) / 0.6))
    for i in range(nx):
        for j in range(nz):
            if (i + j) % 2:
                continue
            xx = cx - w / 2 + w * (i + 0.5) / nx
            zz = z0 + 0.15 + (h - rise - 0.2) * (j + 0.5) / nz
            b.add([(xx - 0.07, y - 0.055, zz - 0.1), (xx + 0.07, y - 0.055, zz - 0.1), (xx + 0.07, y - 0.055, zz + 0.1),
                   (xx - 0.07, y - 0.055, zz + 0.1)], [(0, 1, 2, 3)], 'Shade', jitter=False)
    b.frame(out, y - 0.07, 0.12, 0.07, 'StoneLight', flat=False)


def tall_panel(b, cx, z0, w, h, rows, y=0.0, lod=False):
    """Tall recessed pointed panel holding `rows` lattice windows (the hall's side bays)."""
    rise = w * 0.55
    out = arch_poly(cx, z0, w, h - rise, rise, 4 if lod else 8, 'four')
    b.fill(out, y - 0.02, 'StoneDark', tint=0.93)
    if not lod:
        b.frame(out, y - 0.05, 0.16, 0.06, 'StoneLight')
    ww = w * 0.5
    step = (h - rise - 0.8) / rows
    for r in range(rows):
        lattice_window(b, cx, z0 + 0.6 + step * r, ww, min(step - 0.7, 2.6), y=y - 0.02, lod=lod)


def dome(b, r, h=None, mat='Cream', seg=24, n=8, kind='hemi', finial=True, ribs=0, rib_mat='Gold'):
    h = r if h is None else h
    b.lathe(dome_prof(r, h, kind, n), seg, mat)
    if ribs:
        for k in range(ribs):
            a = 2 * pi * k / ribs
            pts = [((rr + 0.04) * cos(a), (rr + 0.04) * sin(a), zz) for rr, zz in dome_prof(r, h, kind, n)[:-1]]
            b.tube(pts, 0.07, rib_mat, seg=4, caps=False)
    if finial:
        s = max(0.5, r * 0.16)
        b.lathe([(0.1 * s, h - 0.02), (0.05 * s, h + s * 0.6), (0.2 * s, h + s * 0.9), (0.05 * s, h + s * 1.3), (0.0, h + s * 1.6)],
                6, 'Gold')


def small_domed_bay(b, w, d, h_arch, lod=False, mat='Cream', arches='f', depth_y=1):
    """One riwaq bay standing on local x 0..w, y 0..d: pointed arches on piers, cornice, dome on a square base."""
    pier = 0.55
    zc = h_arch + 2.4
    for side in arches:
        if side == 'f':
            tr = (T(0, 0, 0),)
        elif side == 'b':
            tr = (T(w, d, 0), RZ(180))
        elif side == 'l':
            tr = (T(0, d, 0), RZ(-90))
        else:
            tr = (T(w, 0, 0), RZ(90))
        L = w if side in 'fb' else d
        with b.at(*tr):
            outl = b.wall(L, zc, pier, 'Stone', z0=0.0, n=4 if lod else 6, grid=None,
                          openings=[(L / 2, L - 2 * pier, h_arch - (L - 2 * pier) * 0.42, (L - 2 * pier) * 0.42, 'four')], back=True)
            if not lod:
                b.frame(outl[0][2:], -0.04, 0.14, 0.05, 'Turq', closed=False)
                b.box(0, -0.08, zc - 0.5, L, 0.0, zc - 0.25, 'Cobalt')
                b.box(0, -0.1, zc - 0.22, L, 0.0, zc, 'StoneLight')
    # roof slab, drum and dome
    b.box(0, 0, zc - 0.1, w, d, zc, 'Roof', bottom=False)
    # ceiling: landmarks render front faces only, so the bay needs a soffit to read as roofed from the court
    b.rect((0, d, zc - 0.45), (w, 0, 0), (0, -d, 0), 'StoneLight', None, 0.8)
    rr = min(w, d) * 0.42
    with b.at(T(w / 2, d / 2, zc)):
        b.lathe([(rr + 0.15, 0.0), (rr + 0.15, 0.5), (rr, 0.5)], 8, 'Cream', smooth=False, rot=pi / 8)
        with b.at(T(0, 0, 0.5)):
            dome(b, rr, rr * 0.92, mat, seg=8 if lod else 12, n=3 if lod else 5, finial=False)


def riwaq(b, x0, y0, x1, y1, bay=4.2, depth=4.4, h_arch=6.0, sides='wsen', open_to='in', lod=False, wall_out=True, dome_mat='Cream',
          c=None):
    """Arcaded cloister round the rectangle x0..x1 / y0..y1 (local), arches facing the court. `c`: its piers and back
    wall go in the collider too (the walk check walked through them)."""
    def run(ax, ay, bx, by, inward):
        L = hypot(bx - ax, by - ay)
        n = max(1, round(L / bay))
        w = L / n
        ang = degrees(atan2(by - ay, bx - ax))
        if c is not None:
            with c.at(T(ax, ay, 0), RZ(ang)):
                y_a = (depth - 0.55, depth) if inward > 0 else (0.0, 0.55)      # the arched face ('b' or 'f')
                for k in range(n + 1):
                    xa, xb = max(0.0, w * k - 0.55), min(L, w * k + 0.55)
                    c.box(xa, y_a[0], BASE, xb, y_a[1], h_arch, None, bottom=False)
                if wall_out:
                    yb_ = 0.0 if inward > 0 else depth
                    c.box(0, yb_ - 0.1, BASE, L, yb_ + 0.1, h_arch + 2.4, None, bottom=False)
        if b is None:
            return
        with b.at(T(ax, ay, 0), RZ(ang)):
            for k in range(n):
                with b.at(T(w * k, 0, 0)):
                    # local frame of the run: x along, y towards +90deg; the court side is `inward`
                    small_domed_bay(b, w, depth, h_arch, lod, arches='b' if inward > 0 else 'f', mat=dome_mat)
            if wall_out:
                # solid back wall with small windows towards the outside
                zc = h_arch + 2.4
                yb = 0.0 if inward > 0 else depth
                if inward > 0:
                    b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zc - BASE), 'Stone', None if lod else G)
                    b.rect((L, 0.06, 0), (-L, 0, 0), (0, 0, zc), 'Stone', None, 0.82)      # the wall seen from inside the arcade
                    if not lod:
                        for k in range(n):
                            lattice_window(b, w * (k + 0.5), 2.4, 1.0, 2.6, y=0.0)
                else:
                    b.rect((L, depth, BASE), (-L, 0, 0), (0, 0, zc - BASE), 'Stone', None if lod else G)
                    b.rect((0, depth - 0.06, 0), (L, 0, 0), (0, 0, zc), 'Stone', None, 0.82)
                    if not lod:
                        with b.at(T(L, depth, 0), RZ(180)):
                            for k in range(n):
                                lattice_window(b, w * (k + 0.5), 2.4, 1.0, 2.6, y=0.0)
    if 's' in sides:
        run(x0, y0, x1, y0, 1)                 # south arm, court is to the north (+y)
    if 'n' in sides:
        run(x0, y1 - depth, x1, y1 - depth, -1)
    if 'w' in sides:
        run(x0 + depth, y0 + depth, x0 + depth, y1 - depth, -1)     # heading +y: the bays lie to the west, the court to the east
    if 'e' in sides:
        run(x1 - depth, y1 - depth, x1 - depth, y0 + depth, -1)


def minaret(b, lod=False):
    """~65 m Ottoman-style minaret: square shaft, three muqarnas balconies, open lantern, ovoid cap."""
    seg = 8
    s = 2.5                                         # half width of the square shaft
    b.box(-s, -s, BASE, s, s, 30.0, 'Stone', grid=None if lod else G)
    if not lod:
        for a in (0, 90, 180, 270):
            with b.at(RZ(a), T(0, -s, 0)):
                out = arch_poly(0, 12.0, 2.2, 10.0, 1.4, 6, 'four')
                b.fill(out, -0.03, 'Turq', tint=0.9)
                b.frame(out, -0.06, 0.18, 0.06, 'StoneLight')
                b.fill(arch_poly(0, 13.0, 1.2, 7.4, 0.8, 5, 'four'), -0.05, 'Cobalt')
                b.box(-s, -0.08, 28.6, s, 0.0, 29.0, 'Turq')

    def balcony(z, r_in, r_out, sides, h=3.0):
        rot = pi / sides
        steps = 2 if lod else 5
        # stepped tiers (shelf + riser) so the corbel reads as muqarnas, not a smooth cone (photos 06, 10)
        prof = [(r_in, z)]
        for k in range(steps):
            zk = z + h * 0.62 * (k + 1) / steps
            prof += [(r_in + (r_out - r_in) * (k / steps) ** 0.8, zk), (r_in + (r_out - r_in) * ((k + 1) / steps) ** 0.8, zk)]
        b.lathe(prof, sides, 'Cream', smooth=False, rot=rot)
        zf = z + h * 0.62
        b.lathe([(r_out, zf), (r_out, zf + 0.25), (r_out - 0.25, zf + 0.25)], sides, 'Cream', smooth=False, rot=rot, cap1=True)
        # balustrade with dark openings and ball finials
        b.lathe([(r_out - 0.05, zf + 0.25), (r_out - 0.05, zf + 1.25), (r_out - 0.3, zf + 1.25), (r_out - 0.3, zf + 0.25)], sides, 'Cream',
                smooth=False, rot=rot)
        if not lod:
            for k in range(sides):
                a0 = rot + 2 * pi * k / sides
                a1 = rot + 2 * pi * (k + 1) / sides
                p0 = ((r_out - 0.02) * cos(a0), (r_out - 0.02) * sin(a0))
                p1 = ((r_out - 0.02) * cos(a1), (r_out - 0.02) * sin(a1))
                L = hypot(p1[0] - p0[0], p1[1] - p0[1])
                with b.at(T(p0[0], p0[1], 0), RZ(degrees(atan2(p1[1] - p0[1], p1[0] - p0[0])))):
                    n = max(1, int(L / 0.8))
                    for j in range(n):
                        xx = L * (j + 0.5) / n
                        b.add([(xx - 0.2, -0.03, zf + 0.45), (xx + 0.2, -0.03, zf + 0.45), (xx + 0.2, -0.03, zf + 1.05),
                               (xx - 0.2, -0.03, zf + 1.05)], [(0, 1, 2, 3)], 'TurqDark', jitter=False)
                with b.at(T(r_out * cos(a0), r_out * sin(a0), zf + 1.25)):
                    b.lathe([(0.0, 0.0), (0.16, 0.12), (0.2, 0.3), (0.12, 0.46), (0.0, 0.52)], 6, 'Cream')
        return zf + 0.25
    # balcony 1 (square), octagonal shafts with tiled pointed panels, balconies 2 and 3
    z1 = balcony(30.0, s * 1.414, s * 1.414 + 1.2, 4)
    ro = 1.9 / cos(pi / 8)
    b.lathe([(ro, z1), (ro, 38.0)], 8, 'StoneLight', smooth=False, rot=pi / 8)
    if not lod:
        for k in range(8):
            with b.at(RZ(45 * k), T(0, -1.9, 0)):
                out = arch_poly(0, z1 + 1.6, 0.95, 3.2, 0.7, 5, 'four')
                b.fill(out, -0.02, 'StoneDark', tint=0.9)
                b.frame(out, -0.04, 0.1, 0.04, 'Turq')
    z2 = balcony(38.0, ro, ro + 1.3, 8, h=3.4)
    ro2 = 1.6 / cos(pi / 8)
    b.lathe([(ro2, z2), (ro2, 48.0)], 8, 'StoneLight', smooth=False, rot=pi / 8)
    z3 = balcony(48.0, ro2, ro2 + 1.0, 8, h=2.8)
    # open lantern, cap, finial
    for k in range(8):
        a = 2 * pi * k / 8
        b.cyl(1.25 * cos(a), 1.25 * sin(a), z3, 0.12, 4.0, 'Cream', seg=5, caps=False)
    b.cyl(0, 0, z3, 0.45, 4.0, 'CreamShade', seg=6, caps=False)
    zt = z3 + 4.0
    b.lathe([(1.5, zt), (1.6, zt + 0.25), (1.45, zt + 0.5), (1.2, zt + 0.5)], 8, 'Cream', smooth=False, rot=pi / 8)
    b.lathe([(1.15, zt + 0.5), (1.5, zt + 1.6), (1.55, zt + 2.6), (1.3, zt + 3.8), (0.8, zt + 4.8), (0.3, zt + 5.5), (0.1, zt + 5.8)],
            10 if lod else 16, 'Cream')
    b.lathe([(0.1, zt + 5.8), (0.06, zt + 6.6), (0.22, zt + 6.9), (0.05, zt + 7.4), (0.0, zt + 8.0)], 6, 'Gold')


def hall_face(b, kind, lod=False):
    """One elevation of the prayer hall, 44 m wide: local x 0..44, front = -Y. kind: 'q' qibla, 'n' entrance, 's' flank."""
    W = 2 * HW if kind in 'qn' else 2 * HD
    b.rect((0, 0, BASE), (W, 0, 0), (0, 0, H_PAR - BASE), 'Stone', None if lod else G)
    # corner pilasters, plinth, turquoise frieze and parapet
    for x in (0.0, W - 1.6):
        b.box(x, -0.25, BASE, x + 1.6, 0.0, H_PAR + 0.3, 'StoneLight', grid=None if lod else (None, 1.3), bottom=False)
    b.box(0, -0.18, BASE, W, 0.0, 1.4, 'StoneDark', bottom=False)
    b.box(0, -0.12, H_PAR - 1.5, W, 0.0, H_PAR - 0.9, 'Turq')
    b.box(0, -0.2, H_PAR - 0.5, W, 0.0, H_PAR, 'StoneLight')
    cx = W / 2
    side_x = (4.6, 9.4, 14.2)
    for sx in side_x:
        for xx in (sx, W - sx):
            tall_panel(b, xx, 3.2, 3.4, 21.5, 4, lod=lod)
    if kind == 'q':
        # projecting mihrab bay with its own half dome, inscription panel above
        with b.at(T(cx, 0, 0)):
            b.box(-7.0, -3.2, BASE, 7.0, 0.0, 14.5, 'Stone', grid=None if lod else G, bottom=False)
            b.box(-7.2, -3.4, 14.5, 7.2, 0.0, 15.0, 'StoneLight')
            with b.at(T(0, -3.2, 0)):
                out = arch_poly(0, 1.6, 6.0, 5.4, 3.2, 8, 'four')
                b.fill(out, -0.03, 'StoneDark', tint=0.9)
                if not lod:
                    b.frame(out, -0.06, 0.2, 0.07, 'Turq')
                    for xx in (-1.6, 1.6):
                        lattice_window(b, xx, 3.0, 1.1, 3.2, y=-0.03)
                b.add([(-5.5, -0.04, 11.4), (5.5, -0.04, 11.4), (5.5, -0.04, 13.0), (-5.5, -0.04, 13.0)], [(0, 1, 2, 3)], 'Cobalt')
            with b.at(T(0, -0.2, 15.0)):
                b.lathe([(5.6, 0.0), (5.6, 1.2), (5.3, 1.2)], 12, 'Cream', smooth=False, arc=(180, 360))
                with b.at(T(0, 0, 1.2)):
                    b.lathe(dome_prof(5.3, 4.2, 'hemi', 6), 12 if lod else 20, 'Cream', arc=(180, 360))
            for xx in (-4.4, 4.4):
                tall_panel(b, xx, 17.0, 2.6, 8.5, 2, lod=lod)
            b.add([(-3.0, -0.04, 20.5), (3.0, -0.04, 20.5), (3.0, -0.04, 23.5), (-3.0, -0.04, 23.5)], [(0, 1, 2, 3)], 'Cobalt')
    elif kind == 'n':
        # entrance: three tall pointed arches on tiled columns, cobalt inscription bands, arched windows above
        with b.at(T(cx - 9.5, -2.4, 0)):
            outl = b.wall(19.0, 13.5, 2.4, 'Stone', z0=0.0, n=4 if lod else 8, grid=None if lod else G, ends=True, top=True,
                          openings=[(3.5 + 6.0 * k, 4.6, 6.4, 2.6, 'four') for k in range(3)])
            if not lod:
                for o in outl:
                    b.frame(o[2:], -0.05, 0.22, 0.07, 'Turq', closed=False)
                for k in range(4):
                    xx = 0.5 + 6.0 * k
                    b.box(xx - 0.5, -0.12, 0.0, xx + 0.5, 0.0, 6.4, 'Cobalt', grid=(None, 0.5), bottom=False)
                b.box(0, -0.1, 9.6, 19.0, 0.0, 12.0, 'Cobalt', grid=(1.2, None))
                b.box(0, -0.14, 12.2, 19.0, 0.0, 12.7, 'Turq')
            b.rect((0, 2.38, 0.0), (19.0, 0, 0), (0, 0, 13.5), 'Shade') if False else None
        for k in range(3):
            xx = cx - 6.0 + 6.0 * k
            b.fill(rect_poly(xx, 0.3, 3.2, 5.6), -0.02, 'Wood')
            out = arch_poly(xx, 15.0, 3.6, 2.6, 2.0, 6, 'four')
            b.fill(out, -0.03, 'GlassDark')
            if not lod:
                b.frame(out, -0.06, 0.16, 0.06, 'StoneLight')
        b.add([(cx - 5.5, -0.04, 21.4), (cx + 5.5, -0.04, 21.4), (cx + 5.5, -0.04, 24.4), (cx - 5.5, -0.04, 24.4)], [(0, 1, 2, 3)], 'Cobalt')
        for xx in (cx - 8.2, cx + 8.2):
            b.fill(circle_pts(1.3, 12, cx=xx, cy=22.9), -0.04, 'Cobalt')
        # steps down to the courtyard
        with b.at(T(cx - 11.0, -2.4, 0)):
            for k in range(4):
                b.box(-0.4 * k, -0.42 * (4 - k), -0.05, 22.0 + 0.4 * k, 0.0, 0.16 * (k + 1), 'Marble', bottom=False)
    else:
        with b.at(T(cx, 0, 0)):
            out = arch_poly(0, 2.0, 7.0, 13.0, 3.6, 8, 'four')
            b.fill(out, -0.03, 'StoneDark', tint=0.92)
            if not lod:
                b.frame(out, -0.06, 0.22, 0.07, 'StoneLight')
            for xx in (-1.9, 1.9):
                for r in range(3):
                    lattice_window(b, xx, 3.4 + 4.2 * r, 1.5, 3.2, y=-0.03, lod=lod)
            b.add([(-4.5, -0.04, 21.0), (4.5, -0.04, 21.0), (4.5, -0.04, 23.4), (-4.5, -0.04, 23.4)], [(0, 1, 2, 3)], 'Cobalt')


def build_hall(b, lod=False):
    # four elevations
    with b.at(T(-HW, -HD, 0)):
        hall_face(b, 'q', lod)
    with b.at(T(HW, HD, 0), RZ(180)):
        hall_face(b, 'n', lod)
    with b.at(T(HW, -HD, 0), RZ(90)):
        hall_face(b, 's', lod)
    with b.at(T(-HW, HD, 0), RZ(-90)):
        hall_face(b, 's', lod)
    # roof terrace
    b.rect((-HW, -HD, H_PAR - 0.5), (2 * HW, 0, 0), (0, 2 * HD, 0), 'Roof')
    seg = 16 if lod else 32
    # the central square rises above the roof and carries the drum
    cs = 10.5
    b.box(-cs, -cs, H_PAR - 0.5, cs, cs, 34.0, 'StoneLight', grid=None if lod else G, bottom=False)
    for a in (0, 90, 180, 270):
        with b.at(RZ(a)):
            # half dome on each side of the central square, with a lower apse of three small domes in front
            with b.at(T(0, -cs, 30.2)):
                b.lathe([(8.2, -1.2), (8.2, 0.0)], 10 if lod else 20, 'StoneLight', smooth=True, arc=(180, 360))
                b.lathe(dome_prof(8.2, 6.4, 'hemi', 4 if lod else 8), 10 if lod else 20, 'Cream', arc=(180, 360))
                if not lod:
                    for k in range(7):
                        aa = radians(195 + 150 * k / 6)
                        with b.at(T(8.22 * cos(aa), 8.22 * sin(aa), 0), RZ(degrees(aa) + 90)):
                            lattice_window(b, 0, -1.05, 0.7, 1.0, y=0.0, lod=True)
            for sx in (-1, 0, 1):
                with b.at(T(sx * 7.4, -cs - 6.6 + (1.2 if sx else 0.0), H_PAR - 0.5)):
                    rr = 3.4 if sx else 4.0
                    b.lathe([(rr + 0.2, 0.0), (rr + 0.2, 1.0), (rr, 1.0)], 8, 'StoneLight', smooth=False, rot=pi / 8)
                    with b.at(T(0, 0, 1.0)):
                        dome(b, rr, rr * 0.85, 'Cream', seg=8 if lod else 16, n=3 if lod else 6, finial=not lod)
            # corner dome of the roof and the turret at the drum's diagonal
            with b.at(T(HW - 5.2, HD - 5.4, H_PAR - 0.5)):
                b.lathe([(4.3, 0.0), (4.3, 1.4), (4.0, 1.4)], 8, 'StoneLight', smooth=False, rot=pi / 8)
                with b.at(T(0, 0, 1.4)):
                    dome(b, 4.0, 3.5, 'Cream', seg=8 if lod else 20, n=3 if lod else 7, finial=not lod)
            with b.at(T(cs - 0.6, cs - 0.6, 34.0)):
                b.lathe([(1.7, 0.0), (1.7, 5.2), (1.9, 5.3), (1.9, 5.6), (1.6, 5.6)], 8, 'Cream', smooth=False, rot=pi / 8)
                with b.at(T(0, 0, 5.6)):
                    dome(b, 1.6, 1.5, 'Cream', seg=8 if lod else 12, n=3 if lod else 5, finial=not lod)
                if not lod:
                    for k in range(8):
                        with b.at(RZ(45 * k + 22.5), T(0, -1.72, 0)):
                            b.fill(arch_poly(0, 2.6, 0.5, 1.2, 0.4, 3, 'pointed'), 0.0, 'Shade')
    # drum with 16 windows, cornice, main dome
    rd = 8.9
    b.lathe([(rd + 0.5, 34.0), (rd + 0.5, 34.8), (rd, 34.8), (rd, 39.2), (rd + 0.35, 39.4), (rd + 0.35, 39.9), (rd - 0.2, 39.9)],
            seg, 'Cream', smooth=True)
    if not lod:
        for k in range(16):
            with b.at(RZ(22.5 * k + 11.25), T(0, -rd - 0.01, 0)):
                lattice_window(b, 0, 35.4, 1.3, 3.2, y=0.0)
    # abstract tile band under the drum cornice: turquoise ground with cobalt lozenges, turquoise ring at the springing
    b.lathe([(rd + 0.04, 38.5), (rd + 0.04, 39.2)], seg, 'Turq', smooth=True)
    b.lathe([(8.75, 39.9), (8.75, 40.35), (8.6, 40.35)], seg, 'Turq', smooth=True)
    if not lod:
        for k in range(32):
            a = 2 * pi * (k + 0.5) / 32
            rr, zm = rd + 0.07, 38.85
            t = (-sin(a), cos(a))
            b.add([(rr * cos(a) - t[0] * 0.45, rr * sin(a) - t[1] * 0.45, zm), (rr * cos(a), rr * sin(a), zm - 0.3),
                   (rr * cos(a) + t[0] * 0.45, rr * sin(a) + t[1] * 0.45, zm), (rr * cos(a), rr * sin(a), zm + 0.3)], [(0, 3, 2, 1)],
                  'Cobalt')
        # buttress piers between the drum windows
        for k in range(16):
            with b.at(RZ(22.5 * k)):
                b.box(-0.35, -rd - 0.55, 34.8, 0.35, -rd + 0.1, 38.5, 'StoneLight')
    with b.at(T(0, 0, 39.9)):
        dome(b, 8.7, 7.9, 'Cream', seg=seg, n=6 if lod else 12, finial=True)


def kiosk(b, r, mat_dome, lod=False, piers=8, h=4.2, canopy=None):
    """Open domed pavilion: piers, flat canopy or cornice, drum and dome."""
    for k in range(piers):
        a = 2 * pi * (k + 0.5) / piers
        b.cyl(r * 0.86 * cos(a), r * 0.86 * sin(a), 0.0, 0.3, h, 'Turq' if not lod else 'Stone', seg=6, caps=False)
    rc = canopy or r
    b.lathe([(rc, h), (rc + 0.4, h + 0.15), (rc + 0.4, h + 0.55), (r * 0.8, h + 0.75)], piers, 'Stone', smooth=False, cap0=True)
    b.lathe([(r * 0.62, h + 0.75), (r * 0.62, h + 1.7), (r * 0.56, h + 1.7)], piers, 'StoneLight', smooth=False)
    with b.at(T(0, 0, h + 1.7)):
        dome(b, r * 0.56, r * 0.5, mat_dome, seg=10 if lod else 20, n=4 if lod else 8)
    b.cyl(0, 0, 0.0, r * 0.35, 0.9, 'Marble', seg=8, smooth=False)


def gate(b, lod=False):
    """Tiled courtyard gate: tall turquoise-bordered frame with a pointed opening, two lower side towers."""
    with b.at(T(-6.0, 0, 0)):
        outl = b.wall(12.0, 12.0, 1.4, 'Stone', z0=0.0, n=4 if lod else 8, grid=None if lod else G, back=True, ends=True, top=True,
                      openings=[(6.0, 5.4, 5.6, 2.6, 'four')])
        if not lod:
            b.frame(outl[0][2:], -0.05, 0.2, 0.07, 'Turq', closed=False)
            b.frame([(11.6, 0.0), (11.6, 11.6), (0.4, 11.6), (0.4, 0.0)], -0.06, 0.5, 0.08, 'Turq', closed=False)
            b.add([(3.2, -0.04, 9.0), (8.8, -0.04, 9.0), (8.8, -0.04, 10.6), (3.2, -0.04, 10.6)], [(0, 1, 2, 3)], 'Cobalt')
    for sx in (-1, 1):
        with b.at(T(sx * 9.2 - 2.0, 0.2, 0)):
            b.box(0, 0, 0.0, 4.0, 1.0, 8.0, 'Stone', grid=None if lod else G, bottom=False)
            if not lod:
                b.fill(arch_poly(2.0, 0.4, 1.6, 3.2, 1.0, 5, 'four'), -0.02, 'Shade')
                b.add([(0.9, -0.03, 5.4), (3.1, -0.03, 5.4), (3.1, -0.03, 7.0), (0.9, -0.03, 7.0)], [(0, 1, 2, 3)], 'Cobalt')
                b.box(-0.05, -0.08, 7.6, 4.05, 0.0, 8.0, 'Turq')


def onion_post(b, h=2.6, lod=False):
    b.box(-0.45, -0.45, 0.0, 0.45, 0.45, h, 'StoneLight', bottom=False)
    b.box(-0.5, -0.5, h, 0.5, 0.5, h + 0.5, 'White')
    b.box(-0.47, -0.47, h + 0.15, 0.47, 0.47, h + 0.32, 'Turq')
    with b.at(T(0, 0, h + 0.5)):
        b.lathe(dome_prof(0.5, 1.15, 'onion', 4 if lod else 9), 6 if lod else 12, 'Turq')
        if not lod:
            b.tube([(0, 0, 1.1), (0, 0, 1.7)], 0.03, 'Iron', seg=4)
            b.lathe([(0.1, 1.7), (0.17, 1.78), (0.14, 2.05), (0.2, 2.08), (0.0, 2.25)], 6, 'Iron', smooth=False)
            b.lathe([(0.13, 1.8), (0.12, 2.03)], 6, 'Lamp', smooth=False)


def fence_run(b, p0, p1, lod=False, c=None):
    L = hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(1, round(L / 5.5))
    ang = degrees(atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for bb in (b, c):
        if bb is None:
            continue
        with bb.at(T(p0[0], p0[1], 0), RZ(ang)):
            if bb is c:
                bb.box(0, -0.2, BASE, L, 0.2, 2.6, None, bottom=False)
                continue
            b.box(0, -0.2, BASE, L, 0.2, 0.55, 'StoneDark', bottom=False)
            for k in range(n + 1):
                with b.at(T(L * k / n, 0, 0)):
                    onion_post(b, 2.5, lod)
            if lod:
                continue
            for k in range(n):
                xa, xb = L * k / n + 0.5, L * (k + 1) / n - 0.5
                m = max(3, int((xb - xa) / 0.32))
                for j in range(m + 1):
                    xx = xa + (xb - xa) * j / m
                    b.box(xx - 0.02, -0.02, 0.55, xx + 0.02, 0.02, 2.3, 'Fence', bottom=False)
                for zz in (0.7, 2.2):
                    b.box(xa, -0.03, zz, xb, 0.03, zz + 0.06, 'Fence')


# Platform outline in mosque-local coords: inside the OSM footprint and clear of the baked roads
# (trunk road + sidewalk along the north-east: Yl = 45.1 - 0.31 Xl; residential road on the west; service
# roads east and south).
PLAT = [(-56.0, 6.5), (-26.5, 6.5), (-26.5, -25.5), (22.0, -25.5), (26.5, -21.0), (26.5, -3.0), (43.5, -3.0), (43.5, 31.6),
        (-40.0, 57.5), (-49.5, 57.5)]
ROAD_SLOPE = -0.31
FENCES = (((-26.3, -25.3), (-8.0, -25.3)), ((8.0, -25.3), (21.8, -25.3)), ((-22.3, 51.6), (-8.2, 47.25)), ((16.0, 39.75), (22.6, 37.7)))


def north_edge(x):
    return 45.1 + ROAD_SLOPE * x


def build_all(b, lod=False, c=None):
    """Everything in the mosque-local frame."""
    b.prism(PLAT, BASE, 0.05, 'Marble', bottom=False, grid=None)
    if not lod:
        for (xa, ya, xb, yb) in ((-21.0, 27.9, 21.0, 28.4), (-21.0, 27.9, -20.5, 42.5), (20.5, 27.9, 21.0, 37.5)):
            b.rect((xa, ya, 0.065), (xb - xa, 0, 0), (0, yb - ya, 0), 'MarbleDark')
    build_hall(b, lod)
    for sx in (-1, 1):
        with b.at(T(sx * (HW - 2.6), HD - 0.4, 0)):
            minaret(b, lod)
    # west court: cloister with the gilded octagonal pavilion to its north
    riwaq(b, -51.0, 7.0, -30.0, 42.0, lod=lod)
    with b.at(T(-40.0, 50.0, 0)):
        R = 6.0
        b.lathe([(R, BASE), (R, 6.4), (R + 0.3, 6.6), (R + 0.3, 7.1), (R - 0.8, 7.1)], 8, 'Stone', smooth=False, rot=pi / 8, cap1=True)
        if not lod:
            for k in range(8):
                with b.at(RZ(45 * k), T(0, -R * cos(pi / 8) - 0.01, 0)):
                    tall_panel(b, 0, 1.0, 2.3, 4.9, 1)
        b.lathe([(4.7, 7.1), (4.7, 8.7), (4.3, 8.7)], 8, 'StoneLight', smooth=False, rot=pi / 8)
        with b.at(T(0, 0, 8.7)):
            dome(b, 4.3, 3.7, 'GoldDome', seg=10 if lod else 24, n=4 if lod else 9, ribs=0 if lod else 12)
    # arcade along the west side of the north courtyard, east court with the turquoise pavilion
    riwaq(b, -29.0, 23.5, -22.5, 50.0, sides='w', lod=lod, dome_mat='TurqDark')
    riwaq(b, 23.5, -2.5, 43.0, 31.0, sides='wn', lod=lod)
    with b.at(T(37.5, 12.0, 0)):
        b.box(-5.5, -5.5, BASE, 5.5, 5.5, 9.0, 'Stone', grid=None if lod else G, bottom=False)
        with b.at(T(-5.5, 0, 0), RZ(-90), T(-5.5, -0.9, 0)):
            outl = b.wall(11.0, 11.5, 0.9, 'Stone', z0=0.0, n=4 if lod else 8, grid=None if lod else G, ends=True, top=True,
                          openings=[(5.5, 5.4, 5.2, 2.6, 'four')])
            b.fill(outl[0], 0.85, 'Cobalt', tint=0.8)
            if not lod:
                b.frame(outl[0][2:], -0.05, 0.22, 0.07, 'Turq', closed=False)
                b.frame([(10.6, 0.0), (10.6, 11.1), (0.4, 11.1), (0.4, 0.0)], -0.06, 0.45, 0.08, 'Turq', closed=False)
        b.lathe([(4.9, 9.0), (4.9, 10.8), (4.5, 10.8)], 8 if lod else 16, 'Turq', smooth=True)
        with b.at(T(0, 0, 10.8)):
            dome(b, 4.5, 4.6, 'Turq', seg=10 if lod else 24, n=4 if lod else 9, kind='pointed', ribs=0 if lod else 12, rib_mat='White')
            if not lod:
                # cobalt band of abstract lozenges round the base of the tiled dome (photo 09)
                b.lathe([(4.53, 0.0), (4.5, 0.55), (4.42, 1.1)], 24, 'Cobalt', smooth=True)
    # north courtyard: ablution kiosk, the tiled gate on the street line, onion-domed posts at the steps
    with b.at(T(-10.0, 35.0, 0.05)):
        kiosk(b, 3.0, 'Turq', lod, canopy=4.0)
    with b.at(T(4.0, north_edge(4.0) - 1.2, 0), RZ(degrees(atan2(ROAD_SLOPE, 1.0)))):
        gate(b, lod)
    for sx in (-11.5, -4.0, 4.0, 11.5):
        with b.at(T(sx, HD + 6.4, 0.05)):
            onion_post(b, 1.6, lod)
    for p0, p1 in FENCES:
        fence_run(b, p0, p1, lod, c)
    return PLAT


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    for lod in (False, True):
        b = B(seed=9)
        with b.at(T(HALL_C[0], HALL_C[1], 0), RZ(ROT)):
            build_all(b, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=12, strength=0.5, ground_z=0.0)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    c = B()
    with c.at(T(HALL_C[0], HALL_C[1], 0), RZ(ROT)):
        c.prism(PLAT, BASE, 0.05, None)
        c.box(-HW, -HD, BASE, HW, HD, H_PAR, None, bottom=False)
        c.box(-7.0, -HD - 3.2, BASE, 7.0, -HD, 14.5, None, bottom=False)
        for sx in (-1, 1):
            c.box(sx * (HW - 2.6) - 2.5, HD - 2.9, BASE, sx * (HW - 2.6) + 2.5, HD + 2.1, 30.0, None, bottom=False)
        # cloisters: solid outer walls; the arcades stay open to walk through
        for (x0, y0, x1, y1) in ((-51.0, 7.0, -30.0, 7.4), (-51.0, 41.6, -30.0, 42.0), (-51.0, 7.0, -50.6, 42.0), (-30.4, 7.0, -30.0, 42.0),
                                  (23.5, 30.6, 43.0, 31.0), (-29.0, 23.5, -28.6, 50.0)):
            c.box(x0, y0, BASE, x1, y1, 8.4, None, bottom=False)
        c.cyl(-40.0, 50.0, BASE, 6.0, 6.4 - BASE, None, seg=8, smooth=False)
        for k in range(8):                  # the ablution kiosk's eight piers (kiosk(): r 3.0): the player walked through them
            a = 2 * pi * (k + 0.5) / 8
            c.cbox(-10.0 + 2.58 * cos(a), 35.0 + 2.58 * sin(a), 0.0, 0.56, 0.56, 4.2, None)
        c.box(32.0, 6.5, BASE, 43.0, 17.5, 9.0, None, bottom=False)
        with c.at(T(4.0, north_edge(4.0) - 1.2, 0), RZ(degrees(atan2(ROAD_SLOPE, 1.0)))):
            for sx in (-1, 1):
                c.box(sx * 4.4 - 1.6, 0.0, 0.0, sx * 4.4 + 1.6, 1.4, 12.0, None, bottom=False)
                c.box(sx * 9.2 - 2.0, 0.2, 0.0, sx * 9.2 + 2.0, 1.2, 8.0, None, bottom=False)
        for k in range(4):
            c.box(-11.4 - 0.4 * k, HD + 2.4, -0.05, 11.4 + 0.4 * k, HD + 2.4 + 0.42 * (4 - k), 0.16 * (k + 1), None, bottom=False)
        for p0, p1 in FENCES:
            fence_run(None, p0, p1, True, c)
        # the cloister arcades' piers and back walls, as build_all draws them
        riwaq(None, -51.0, 7.0, -30.0, 42.0, c=c)
        riwaq(None, -29.0, 23.5, -22.5, 50.0, sides='w', c=c)
        riwaq(None, 23.5, -2.5, 43.0, 31.0, sides='wn', c=c)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=GROUND_Y, base=BASE, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), revision=3,
                origin='frame centre of sites/jalil_khayat.json (world x 874.76, z -1265.46), heading 180',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Revision 3: every riwaq bay has a ceiling and the back wall has an inner face, so the arcades read as roofed and closed from the courts.', 'Revision 2: hall centre moved to Blender (4.2, -17.7); the platform now stays inside the OSM footprint and clear of '
                       'the trunk road + sidewalk (north-east), the west residential road and the east/south service roads.',
                       'Walk-in: the north gate on the street line, and the gaps in the fences.',
                       'Mosque: no-weapon zone per the culture rules.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
