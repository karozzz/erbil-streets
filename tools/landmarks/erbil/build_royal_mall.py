"""Royal Mall, 60 Meter Road, Erbil - built in live Blender from refs/royal-mall (17 photos: 01-02 orthophoto,
03-04 the flyover front, 05-07 the side-street front, 08 / 10 / 12 from the flyover, 13 the office block).

Absolute world heights (groundY 0) in the frame of sites/royal_mall.json (Blender X east, Y north).
A four-level mall clad in red stone on the OSM quadrilateral (each face moved in until it is off the baked streets):
two street fronts that mirror each other about the rounded south corner - a glazed colonnade of white piers at street
level, above it a recess of dark ribbon glass in which a two-storey stone box with a row of small windows hangs under a
steel louvre canopy, then a three-storey arched glass portal in a bowed wall, then an end bay. The south corner is a drum
of three stacked hoardings (plain colour fields here: no lettering, no brands). On the north corner a twelve-level office
block banded in stone and dark glass under a flared copper cornice. Roof: the atrium skylight, the white metal roof of
the east hall, white louvre screens along the street fronts.
What the photos correct in the brief: the two portals stand at the far ends of the fronts (west end of the flyover
front, east end of the side-street front), not at the south corner; the corner is the hoarding drum; the office block
stands flush in the north corner (the reference point in the sheet is 15 m out); the east 26 m of the side-street front
stands 4.4 m in front of the rest.
The floor is the highest ground under the building; walls run below the lowest ground.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot, ceil, tan, acos

from mathutils import Vector

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'royal_mall'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/royal_mall.json'))
_TR = SITE['terrain']
_OBS = eplan.site_obstacles(SITE)

H = 21.0                    # podium parapet above the floor
H_T = 45.8                  # office block
STEP = 4.4                  # the south part of the side-street front stands this far behind the east block
HALL_U = 26.4               # width of the east block (portal + end bay) on the side-street front
TW_NE, TW_NW = 27.0, 26.0   # office block along the NE and the NW face, from the north corner
YG, YS = 1.6, 1.5           # glass plane of the upper floors / of the shopfronts, behind the outline
G = (1.5, 0.7)              # stone cladding module

PAL = {
    'Stone': dict(colour='#a9644f', jitter=0.035, noise=0.03, detail='stone'),
    'StonePale': dict(colour='#d2a88f', jitter=0.03, noise=0.02),
    'Gold': dict(colour='#c9a24e', jitter=0.02, rough=0.45, metal=0.3),
    'White': dict(colour='#e6e2da', jitter=0.02),
    'Plinth': dict(colour='#b7aea2', jitter=0.03),
    'Paving': dict(colour='#c4b9a8', jitter=0.03),
    'Core': dict(colour='#20272c'),
    'GlassRibbon': dict(colour='#2c3d50', jitter=0.08),
    'GlassBlue': dict(colour='#476188', jitter=0.1),
    'GlassShop': dict(colour='#6f8894', jitter=0.1),
    'ShopLit': dict(colour='#e6d7ae', emit=0.35, jitter=0.08),
    'GlassPortal': dict(colour='#7d9aa8', jitter=0.05),
    'GlassTower': dict(colour='#243447', jitter=0.08),
    'GlassSky': dict(colour='#2f5560', jitter=0.1),
    'Steel': dict(colour='#b9bcc0', rough=0.4),
    'Louvre': dict(colour='#e4e6e6', jitter=0.05),
    'Roof': dict(colour='#cdbfae', jitter=0.03),
    'RoofWhite': dict(colour='#e8e8e4', jitter=0.03),
    'Plant': dict(colour='#6f7275', jitter=0.08),
    'Copper': dict(colour='#c08258', jitter=0.03),
    'Door': dict(colour='#5b6166'),
    'AdGreen': dict(colour='#4f7a3a'),
    'AdOlive': dict(colour='#8a8f3c'),
    'AdBlue': dict(colour='#4b9fc4'),
    'AdTile': dict(colour='#f2efe6', jitter=0.06),
    'MastRed': dict(colour='#c8392f'),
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


# ------------------------------------------------------------------------------------------ plan

def _u(a, e):
    L = hypot(e[0] - a[0], e[1] - a[1])
    return ((e[0] - a[0]) / L, (e[1] - a[1]) / L), L


def _x(p1, u1, p2, u2):
    """Intersection of two lines given as point + direction."""
    den = u1[0] * u2[1] - u1[1] * u2[0]
    s = ((p2[0] - p1[0]) * u2[1] - (p2[1] - p1[1]) * u2[0]) / den
    return (p1[0] + u1[0] * s, p1[1] + u1[1] * s)


def _shift(a, e, t0, t1, extra=0.3):
    """How far the stretch t0..t1 of the face a -> e has to move inwards to stand off every baked road, sidewalk and walk."""
    (ux, uy), _ = _u(a, e)
    nx, ny = -uy, ux
    m = max(2, int(t1 - t0))
    d = 0.0
    while d < 15.0:
        if all(eplan.obstacle_hit((a[0] + ux * (t0 + (t1 - t0) * k / m) + nx * d, a[1] + uy * (t0 + (t1 - t0) * k / m) + ny * d),
                                  _OBS, extra) is None for k in range(m + 1)):
            break
        d += 0.25
    return d


def _plan():
    raw = ccw([tuple(p) for p in SITE['refOutlines'][0]['blender'][:-1]])
    k = min(range(4), key=lambda i: raw[i][1])
    s, e, n, w = raw[k:] + raw[:k]                       # south, east, north, west corner of the OSM outline
    (use, lse), (une, lne), (unw, lnw), (usw, lsw) = _u(s, e), _u(e, n), _u(n, w), _u(w, s)
    inw = lambda u: (-u[1], u[0])
    # each face is tested short of its ends: a street along the next face only touches the corner, and moving that
    # next face in is what clears it (the street check afterwards proves the corners)
    d_se2 = _shift(s, e, lse - HALL_U - 0.5, lse - 3.0)
    d_se1 = max(d_se2 + STEP, _shift(s, e, 8.0, lse - HALL_U))
    d_sw = _shift(w, s, 3.0, lsw - 12.0)
    d_ne, d_nw = _shift(e, n, 3.0, lne - 3.0), _shift(n, w, 3.0, lnw - 3.0)
    off = lambda p, u, d: (p[0] + inw(u)[0] * d, p[1] + inw(u)[1] * d)
    p_se2, p_se1, p_sw, p_ne, p_nw = off(s, use, d_se2), off(s, use, d_se1), off(w, usw, d_sw), off(e, une, d_ne), off(n, unw, d_nw)
    E, N, W = _x(p_se2, use, p_ne, une), _x(p_ne, une, p_nw, unw), _x(p_nw, unw, p_sw, usw)
    S2 = _x(p_sw, usw, p_se1, use)
    K0 = (E[0] - use[0] * HALL_U, E[1] - use[1] * HALL_U)
    K1 = (K0[0] + inw(use)[0] * (d_se1 - d_se2), K0[1] + inw(use)[1] * (d_se1 - d_se2))
    th = acos(max(-1.0, min(1.0, -(usw[0] * use[0] + usw[1] * use[1]))))        # interior angle at the south corner
    r = 7.0
    while True:                                           # round the corner; a larger radius if the arc stands on a walk
        tl = r / tan(th / 2)
        t1 = (S2[0] - usw[0] * tl, S2[1] - usw[1] * tl)
        t2 = (S2[0] + use[0] * tl, S2[1] + use[1] * tl)
        cc = (t1[0] + inw(usw)[0] * r, t1[1] + inw(usw)[1] * r)
        a1, a2 = atan2(t1[1] - cc[1], t1[0] - cc[0]), atan2(t2[1] - cc[1], t2[0] - cc[0])
        if a2 < a1:
            a2 += 2 * pi
        arc = [(cc[0] + r * cos(a1 + (a2 - a1) * i / 10), cc[1] + r * sin(a1 + (a2 - a1) * i / 10)) for i in range(11)]
        if r >= 14.0 or all(eplan.obstacle_hit(p, _OBS, 0.3) is None for p in arc):
            break
        r += 0.5
    return dict(E=E, N=N, W=W, S2=S2, K0=K0, K1=K1, use=use, une=une, unw=unw, usw=usw, R=r, TL=tl, CC=cc, A1=a1, A2=a2,
                arc=arc, shifts=dict(se_east=d_se2, se_south=d_se1, sw=d_sw, ne=d_ne, nw=d_nw))


PL = _plan()
E_, N_, W_, S2, K0, K1 = PL['E'], PL['N'], PL['W'], PL['S2'], PL['K0'], PL['K1']
uSE, uNE, uNW, uSW = PL['use'], PL['une'], PL['unw'], PL['usw']
R, TL, CC, A1, A2 = PL['R'], PL['TL'], PL['CC'], PL['A1'], PL['A2']
PODIUM = PL['arc'] + [K1, K0, E_, N_, W_]
L_SW, L_SE1, L_NE, L_NW = _u(W_, S2)[1], _u(S2, K1)[1], _u(E_, N_)[1], _u(N_, W_)[1]
_B = (N_[0] - uNE[0] * TW_NE, N_[1] - uNE[1] * TW_NE)
_D = (N_[0] + uNW[0] * TW_NW, N_[1] + uNW[1] * TW_NW)
TOWER = [_B, N_, _D, (_B[0] + uNW[0] * TW_NW, _B[1] + uNW[1] * TW_NW)]


def _chamfer(P, ch):
    out = []
    n = len(P)
    for i in range(n):
        (ui, _), (uo, _) = _u(P[i - 1], P[i]), _u(P[i], P[(i + 1) % n])
        out += [(P[i][0] - ui[0] * ch, P[i][1] - ui[1] * ch), (P[i][0] + uo[0] * ch, P[i][1] + uo[1] * ch)]
    return out


CH = 1.8                    # chamfer of the office block's corners
TOWER8 = _chamfer(TOWER, CH)


def FM(a, u):
    return T(a[0], a[1], 0), RZ(degrees(atan2(u[1], u[0])))


# ------------------------------------------------------------------------------------------ parts
# face frame: x along the wall, the outline at y = 0, outwards is -y

def wr(b, xa, xb, y, za, ze, mk, grid=None, tint=None):
    b.rect((xa, y, za), (xb - xa, 0, 0), (0, 0, ze - za), mk, grid, tint)


def up(b, xa, xb, ya, yb, z, mk):
    b.rect((xa, ya, z), (xb - xa, 0, 0), (0, yb - ya, 0), mk)


def dn(b, xa, xb, ya, yb, z, mk):
    b.rect((xa, yb, z), (xb - xa, 0, 0), (0, ya - yb, 0), mk)


def canopy(b, xa, xb, z, y_in, y_out):
    """Steel louvre canopy: blades between two rails."""
    n = max(2, int((xb - xa) / 1.6))
    for k in range(n + 1):
        x = xa + (xb - xa) * k / n
        b.bar((x, y_in, z), (x, y_out, z), 0.06, 'Steel', d=0.24)
    for y in (y_out, (y_in + y_out) / 2):
        b.bar((xa, y, z + 0.1), (xb, y, z + 0.1), 0.1, 'Steel')


def ground(b, xa, xb, z0, zb, lod):
    """Street level: glazed shopfronts behind white piers with two red bands, under a white fascia."""
    wr(b, xa, xb, 0.0, zb, z0, 'Plinth')
    if lod:
        wr(b, xa, xb, 0.2, z0, z0 + 5.0, 'GlassShop')
        wr(b, xa, xb, 0.0, z0 + 5.0, z0 + 5.9, 'White')
        return
    up(b, xa, xb, 0.0, YS, z0, 'Paving')
    wr(b, xa, xb, YS, z0, z0 + 5.0, 'GlassShop', (2.6, 0))
    nb = max(1, int((xb - xa) / 5.2))                       # every other bay shows a lit shop behind the glass
    for k in range(0, nb, 2):
        xm = xa + (xb - xa) * (k + 0.5) / nb
        b.fill(rect_poly(xm, z0 + 0.5, min(3.6, (xb - xa) / nb - 1.2), 3.4), YS - 0.04, 'ShopLit')
    b.box(xa, 0.0, z0 + 5.0, xb, YS, z0 + 5.9, 'White')
    n = max(1, round((xb - xa) / 5.2))
    for k in range(n + 1):
        x = min(max(xa + (xb - xa) * k / n, xa + 0.4), xb - 0.4)
        b.box(x - 0.35, 0.1, z0, x + 0.35, 0.8, z0 + 5.0, 'White', bottom=False)
        for zz in (4.0, 4.5):
            b.box(x - 0.38, 0.07, z0 + zz, x + 0.38, 0.83, z0 + zz + 0.22, 'Stone')


def pier(b, xa, xb, z0, lod, hi=0.5):
    b.box(xa, 0.0, z0 + 5.9, xb, YG, z0 + H + hi, 'Stone', grid=None if lod else G, bottom=False)
    if not lod:
        for zz in (9.4, 13.3, 17.2):
            wr(b, xa, xb, -0.02, z0 + zz, z0 + zz + 0.55, 'StonePale')


def field(b, xa, xb, z0, nwin, lod):
    """The long bay: ribbon glass in a deep recess, a two-storey stone box with small windows hung in front of it."""
    g = None if lod else G
    wr(b, xa, xb, 0.3, z0 + 5.9, z0 + 7.2, 'Stone', g)
    wr(b, xa, xb, 0.3, z0 + 17.5, z0 + H, 'Stone', g)
    wr(b, xa, xb, YG, z0 + 7.2, z0 + 8.8, 'GlassRibbon', None if lod else (2.2, 0))
    wr(b, xa, xb, YG, z0 + 15.2, z0 + 17.5, 'GlassRibbon', None if lod else (2.2, 0))
    xa2, xb2 = xa + 0.5, xb - 0.5
    for za, ze, mk in ((8.6, 11.3, 'Stone'), (11.3, 13.3, 'StonePale'), (13.3, 15.4, 'Stone')):
        wr(b, xa2, xb2, 0.5, z0 + za, z0 + ze, mk, g)
    if lod:
        return
    up(b, xa, xb, 0.3, YG, z0 + 7.2, 'Stone')
    dn(b, xa, xb, 0.3, YG, z0 + 17.5, 'Stone')
    dn(b, xa2, xb2, 0.5, YG, z0 + 8.6, 'Stone')
    up(b, xa2, xb2, 0.5, YG, z0 + 15.4, 'Stone')
    b.rect((xa2, YG, z0 + 8.6), (0, 0.5 - YG, 0), (0, 0, 6.8), 'Stone')
    b.rect((xb2, 0.5, z0 + 8.6), (0, YG - 0.5, 0), (0, 0, 6.8), 'Stone')
    for k in range(nwin):
        xm = xa2 + (xb2 - xa2) * (k + 0.5) / nwin
        b.fill(rect_poly(xm, z0 + 11.65, 0.8, 1.3), 0.47, 'GlassRibbon')
        b.fill(rect_poly(xm, z0 + 12.7, 0.8, 0.25), 0.45, 'White')
    canopy(b, xa + 0.4, xb - 0.4, z0 + 17.65, 0.3, -1.7)


def portal(b, xc, z0, zb, mk, lod):
    """Entrance bay, 12 m wide: a bowed wall over white jambs, a segmental arch three storeys high, a glass wall 1.5 m in."""
    W2, OW, BG, DEP = 6.0, 7.5, 0.8, 1.5      # the glass wall has to stay in front of the dark core behind the fronts
    zt = z0 + H + 1.3
    q = b.M @ Vector((xc, -0.6, 0.0))
    g = min(terrain(q.x, q.y), z0)
    for s in (-1, 1):
        xa, xb = sorted((xc + s * W2, xc + s * OW / 2))
        b.box(xa, 0.0, zb, xb, DEP, z0 + 5.9, 'White', bottom=False)
        if not lod:
            for zz in (4.0, 4.5):
                wr(b, xa, xb, -0.03, z0 + zz, z0 + zz + 0.22, 'Stone')
    arch = arch_poly(xc, z0, OW, 10.2, 2.3, 4 if lod else 8, 'segmental')
    if lod:
        wr(b, xc - W2, xc + W2, 0.0, z0 + 5.9, zt, mk)
        b.fill(arch, -0.03, 'GlassPortal')
        up(b, xc - W2, xc + W2, 0.0, YG, zt, mk)
        return
    with b.at(T(xc - 4.2, -BG, 0)):
        b.wall(8.4, zt - z0 - 5.9, DEP + BG, mk, openings=[(4.2, OW, 10.2 - 5.9, 2.3, 'segmental')], reveal=mk, z0=z0 + 5.9, n=8,
               grid=(1.4, 0.7))
    for s in (-1, 1):
        pa, pb = (xc + s * W2, 0.0), (xc + s * 4.2, -BG)
        if s > 0:
            pa, pb = pb, pa
        b.add([(pa[0], pa[1], z0 + 5.9), (pb[0], pb[1], z0 + 5.9), (pb[0], pb[1], zt), (pa[0], pa[1], zt)], [(0, 1, 2, 3)], mk)
        b.face_to([(xc + s * W2, 0.0, z0 + 5.9), (xc + s * OW / 2, 0.0, z0 + 5.9), (xc + s * OW / 2, -BG, z0 + 5.9),
                   (xc + s * 4.2, -BG, z0 + 5.9)], mk, (xc, -1.0, z0 - 60.0))
    b.add([(xc - W2, 0.0, zt), (xc - 4.2, -BG, zt), (xc + 4.2, -BG, zt), (xc + W2, 0.0, zt), (xc + W2, YG, zt), (xc - W2, YG, zt)],
          [(0, 1, 2, 3, 4, 5)], mk)
    b.rect((xc + W2, YG, z0 + H), (-2 * W2, 0, 0), (0, 0, zt - z0 - H), mk)
    b.rect((xc - W2, YG, z0 + 5.9), (0, -YG, 0), (0, 0, zt - z0 - 5.9), mk)
    b.rect((xc + W2, 0.0, z0 + 5.9), (0, YG, 0), (0, 0, zt - z0 - 5.9), mk)
    b.fill(arch, DEP - 0.05, 'GlassPortal', tint=1.5)
    b.fill(rect_poly(xc, z0, 5.0, 3.0), DEP - 0.1, 'GlassShop', tint=1.3)
    ra = (OW * OW / 4 + 2.3 * 2.3) / 4.6                      # white mullions of the glass wall, up to the arch
    for k in range(-2, 3):
        x = xc + 1.5 * k
        wr(b, x - 0.06, x + 0.06, DEP - 0.14, z0, z0 + 10.2 + (ra * ra - (x - xc) ** 2) ** 0.5 - (ra - 2.3), 'White')
    for zz in (3.0, 5.4, 7.8, 10.2):
        wr(b, xc - OW / 2, xc + OW / 2, DEP - 0.14, z0 + zz - 0.06, z0 + zz + 0.06, 'White')
    b.box(xc - 3.2, 0.5, z0 + 4.3, xc + 3.2, DEP, z0 + 4.5, 'Steel')
    ns = min(5, ceil(max(0.0, z0 - g) / 0.17))
    for i in range(ns):
        b.box(xc - OW / 2, 0.3 * i, zb, xc + OW / 2, DEP, g + (z0 - g) * (i + 1) / ns, 'Paving', bottom=False)
    if not ns:
        b.box(xc - OW / 2, 0.0, zb, xc + OW / 2, DEP, z0, 'Paving', bottom=False)


def glass_bay(b, xa, xb, z0, lod):
    """West end of the flyover front: a blue curtain wall in a stone frame."""
    L = xb - xa
    if lod:
        wr(b, xa, xb, 0.0, z0 + 5.9, z0 + H + 0.5, 'Stone')
        b.fill(rect_poly((xa + xb) / 2, z0 + 7.2, L - 3.2, 11.2), -0.03, 'GlassBlue')
        return
    b.wall(L, H + 0.5 - 5.9, 0.6, 'Stone', windows=[((xa + xb) / 2, 1.3, L - 3.2, 11.2, 0, 'rect')], reveal='Stone', x0=xa,
           z0=z0 + 5.9, grid=G)
    b.rect((xa + 1.6, 0.6, z0 + 7.2), (L - 3.2, 0, 0), (0, 0, 11.2), 'GlassBlue', (2.0, 2.24))
    canopy(b, xa + 1.0, xb - 1.0, z0 + 18.7, 0.0, -1.6)
    up(b, xa, xb, 0.0, YG, z0 + H + 0.5, 'Stone')


def window_bay(b, xa, xb, z0, lod):
    """East end of the side-street front: stone with two stacks of windows."""
    wr(b, xa, xb, 0.0, z0 + 5.9, z0 + H + 0.5, 'Stone', None if lod else G)
    if lod:
        return
    for zz in (9.4, 13.3, 17.2):
        wr(b, xa, xb, -0.02, z0 + zz, z0 + zz + 0.55, 'StonePale')
    for cx in (xa + (xb - xa) * 0.36, xa + (xb - xa) * 0.64):
        for zz in (7.4, 11.0, 14.9):
            b.fill(rect_poly(cx, z0 + zz, 1.0, 1.7), -0.04, 'GlassRibbon')
    canopy(b, xa + 1.0, xb - 1.0, z0 + 18.7, 0.0, -1.6)
    up(b, xa, xb, 0.0, YG, z0 + H + 0.5, 'Stone')


def service(b, xa, xb, z0, zb, lod, doors=()):
    """The plain sides to the car parks."""
    wr(b, xa, xb, 0.0, zb, z0 + H, 'Stone', None if lod else G)
    if lod:
        return
    for zz in (5.9, 17.5):
        wr(b, xa, xb, -0.02, z0 + zz, z0 + zz + 0.45, 'StonePale')
    n = max(1, int((xb - xa) / 5.5))
    for k in range(n):
        xm = xa + (xb - xa) * (k + 0.5) / n
        for zz in (8.2, 12.8):
            b.fill(rect_poly(xm, z0 + zz, 1.3, 1.6), -0.03, 'GlassRibbon')
    for xm in doors:
        b.fill(rect_poly(xm, z0, 3.6, 4.2), -0.03, 'Door')


def screen(b, xa, xb, z, lod):
    b.box(xa, YG, z, xb, YG + 0.3, z + 2.6, 'Louvre', grid=None if lod else (0, 0.37), bottom=False)


def arc_wall(b, r, a0, a1, za, ze, mk, seg, tint=None):
    v, f = [], []
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        v += [(CC[0] + r * cos(a), CC[1] + r * sin(a), za), (CC[0] + r * cos(a), CC[1] + r * sin(a), ze)]
    for k in range(seg):
        f.append((2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1))
    b.add(v, f, mk, tint=tint)


def arc_ring(b, r0, r1, z, mk, seg, top=True):
    v, f = [], []
    for k in range(seg + 1):
        a = A1 + (A2 - A1) * k / seg
        v += [(CC[0] + r0 * cos(a), CC[1] + r0 * sin(a), z), (CC[0] + r1 * cos(a), CC[1] + r1 * sin(a), z)]
    for k in range(seg):
        q = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)
        f.append(q if top else q[::-1])
    b.add(v, f, mk)


def corner(b, z0, zb, lod):
    """The rounded south corner: glazed at street level, above it a drum of three hoardings (colour fields only)."""
    seg = 4 if lod else 10
    arc_wall(b, R, A1, A2, zb, z0, 'Plinth', seg)
    arc_wall(b, R - (0.2 if lod else YS), A1, A2, z0, z0 + 5.0, 'GlassShop', seg)
    arc_wall(b, R, A1, A2, z0 + 5.0, z0 + 5.9, 'White', seg)
    arc_wall(b, R, A1, A2, z0 + 5.9, z0 + H + 1.0, 'Gold', seg)
    arc_ring(b, R - 1.7, R, z0 + H + 1.0, 'Gold', seg)
    m = radians(7.0)
    boards = ((6.6, 10.9, 'AdBlue'), (11.5, 15.0, 'AdOlive'), (15.6, 20.6, 'AdGreen'))
    for za, ze, mk in boards:
        arc_wall(b, R + 0.12, A1 + m, A2 - m, z0 + za, z0 + ze, mk, max(3, seg - 2))
    arc_wall(b, R - 1.7, A1, A2, z0 + H + 1.0, z0 + H + 3.4, 'Louvre', seg)
    if lod:
        return
    arc_ring(b, R - YS, R, z0, 'Paving', seg)
    arc_ring(b, R - YS, R, z0 + 5.0, 'White', seg, top=False)
    arc_wall(b, R - 1.7, A2, A1, z0 + H, z0 + H + 1.0, 'Gold', seg)
    arc_wall(b, R - 1.9, A2, A1, z0 + H + 1.0, z0 + H + 3.4, 'Louvre', seg)
    for t in (0.25, 0.5, 0.75):
        a = A1 + (A2 - A1) * t
        with b.at(T(CC[0] + (R - 0.45) * cos(a), CC[1] + (R - 0.45) * sin(a), 0), RZ(degrees(a))):
            b.box(-0.35, -0.35, z0, 0.35, 0.35, z0 + 5.0, 'White', bottom=False)
    tints = ((1.0, 0.86, 0.5), (0.95, 0.95, 0.95), (1.0, 0.7, 0.55), (0.75, 0.9, 1.0), (0.9, 1.0, 0.7))
    a0, a1 = A1 + m + radians(3), A2 - m - radians(3)

    def tiles(rows, cols, za, ze):
        for r in range(rows):
            for cnum in range(cols):
                ta = a0 + (a1 - a0) * (cnum + 0.12) / cols
                te = a0 + (a1 - a0) * (cnum + 0.88) / cols
                zl = za + (ze - za) * (r + 0.14) / rows
                zh = za + (ze - za) * (r + 0.86) / rows
                arc_wall(b, R + 0.2, ta, te, z0 + zl, z0 + zh, 'AdTile', 1, tints[(r * 2 + cnum) % len(tints)])
    tiles(3, 6, 7.0, 10.5)
    tiles(1, 5, 12.0, 14.5)
    arc_wall(b, R + 0.2, a0 + (a1 - a0) * 0.15, a0 + (a1 - a0) * 0.85, z0 + 16.7, z0 + 19.5, 'AdTile', 4, (0.72, 0.9, 0.5))


def tower(b, z0, zb, lod):
    """The office block: stone and dark glass bands round a chamfered square, a flared copper cornice."""
    P = TOWER if lod else TOWER8
    n = len(P)
    bands = [(zb - z0, 6.5, 'Stone')]
    for k in range(9):
        bands.append((6.5 + 4.2 * k, 8.0 + 4.2 * k, 'GlassTower'))
        bands.append((8.0 + 4.2 * k, 10.7 + 4.2 * k if k < 8 else 43.4, 'Stone'))
    for i in range(n):
        a, e = P[i], P[(i + 1) % n]
        L = hypot(e[0] - a[0], e[1] - a[1])
        nx, ny = (e[1] - a[1]) / L, -(e[0] - a[0]) / L
        # 2 m out: at 0.4 m the chamfer of the outer corner still counted as inside the podium and was left open below
        # the parapet (a near-black slot 21 m high, the core showing)
        inner = point_in_poly((a[0] + e[0]) / 2 + nx * 2.0, (a[1] + e[1]) / 2 + ny * 2.0, PODIUM)
        for za, ze, mk in bands:
            if inner and ze <= H:
                continue
            za = max(za, H - 0.3) if inner else za
            g = None
            if not lod and L > 4:
                g = (3.0, 1.35) if mk == 'Stone' else (2.25, 0)
            b.rect((a[0], a[1], z0 + za), (e[0] - a[0], e[1] - a[1], 0), (0, 0, ze - za), mk, g, 0.93 if mk == 'Stone' else None)
    Q = offset_closed(P, 1.4)
    b.loft([[(x, y, z0 + 43.4) for x, y in P], [(x, y, z0 + 45.2) for x, y in Q], [(x, y, z0 + H_T) for x, y in Q]], 'Copper')
    b.cap(Q, z0 + H_T, 'Roof')
    cx, cy = sum(p[0] for p in TOWER) / 4, sum(p[1] for p in TOWER) / 4
    with b.at(T(cx, cy, z0 + H_T), RZ(degrees(atan2(uNE[1], uNE[0])))):
        if not lod:
            b.cbox(-3.0, 2.0, 0.0, 9.0, 6.0, 2.6, 'Plant')
            b.cbox(6.5, -5.0, 0.0, 4.0, 4.0, 1.8, 'Plant')
        for k in range(5):
            b.cyl(6.5, 5.0, 2.4 * k, 0.45 - 0.07 * k, 2.4, 'MastRed' if k % 2 == 0 else 'White', seg=4, r1=0.45 - 0.07 * (k + 1),
                  smooth=False, caps=False)


def roofscape(b, z, lod):
    # the white metal roof of the east hall: a low gable between the side-street front and the office block
    hv = L_NE - TW_NE
    a, e = K0, E_
    f, g = (E_[0] + uNE[0] * hv, E_[1] + uNE[1] * hv), (K0[0] + uNE[0] * hv, K0[1] + uNE[1] * hv)
    b.prism([a, e, f, g], z, z + 1.0, 'RoofWhite', cap=False)
    m0, m1 = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2), ((g[0] + f[0]) / 2, (g[1] + f[1]) / 2)
    zr = z + 2.3
    sky = ((a[0] + f[0]) / 2, (a[1] + f[1]) / 2, z + 400.0)
    b.face_to([(a[0], a[1], z + 1.0), (m0[0], m0[1], zr), (m1[0], m1[1], zr), (g[0], g[1], z + 1.0)], 'RoofWhite', sky, tint=0.9)
    b.face_to([(e[0], e[1], z + 1.0), (m0[0], m0[1], zr), (m1[0], m1[1], zr), (f[0], f[1], z + 1.0)], 'RoofWhite', sky)
    b.face_to([(a[0], a[1], z + 1.0), (e[0], e[1], z + 1.0), (m0[0], m0[1], zr)], 'RoofWhite', (m0[0] - uNE[0] * 90, m0[1] - uNE[1] * 90, zr))
    b.face_to([(g[0], g[1], z + 1.0), (f[0], f[1], z + 1.0), (m1[0], m1[1], zr)], 'RoofWhite', (m1[0] + uNE[0] * 90, m1[1] + uNE[1] * 90, zr))
    # the atrium skylight, in the frame of the side-street front at the east corner (x along the front, y into the building)
    with b.at(*FM(E_, uSE)):
        u0, u1, v0, v1, ins = -52.3, -29.4, 21.9, 51.5, 3.5
        b.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z, z + 1.0, 'White', cap=False)
        b.loft([[(u0, v0, z + 1.0), (u1, v0, z + 1.0), (u1, v1, z + 1.0), (u0, v1, z + 1.0)],
                [(u0 + ins, v0 + ins, z + 3.2), (u1 - ins, v0 + ins, z + 3.2), (u1 - ins, v1 - ins, z + 3.2), (u0 + ins, v1 - ins, z + 3.2)]],
               'GlassSky')
        b.rect((u0 + ins, v0 + ins, z + 3.2), (u1 - u0 - 2 * ins, 0, 0), (0, v1 - v0 - 2 * ins, 0), 'GlassSky', None if lod else (3.2, 3.2))
    if lod:
        return
    with b.at(*FM(N_, uNW)):                       # plant along the car-park side
        x = TW_NW + 5.0
        for w, h in ((9.0, 2.4), (6.0, 1.8), (11.0, 2.8), (7.0, 2.0)):
            if x + w < L_NW - 5.0:
                b.box(x, 3.0, z, x + w, 8.5, z + h, 'Plant', bottom=False)
            x += w + 3.0


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    xs_, ys_ = [p[0] for p in PODIUM], [p[1] for p in PODIUM]
    zs = [terrain(*p) for p in PODIUM]
    x = min(xs_)
    while x < max(xs_):
        y = min(ys_)
        while y < max(ys_):
            if point_in_poly(x, y, PODIUM):
                zs.append(terrain(x, y))
            y += 5.0
        x += 5.0
    z0, zb = max(zs) + 0.05, min(zs) - 1.5
    for lod in (False, True):
        b = B(seed=21)
        b.prism(offset_closed(PODIUM, -YG - 0.15), zb, z0 + H, 'Core', cap=False)
        b.cap(PODIUM, z0 + H, 'Roof')
        with b.at(*FM(W_, uSW)):                   # flyover front: curtain wall, portal, long bay
            L = L_SW - TL
            ground(b, 0.0, 9.5, z0, zb, lod)
            ground(b, 21.5, L, z0, zb, lod)
            glass_bay(b, 0.0, 9.5, z0, lod)
            portal(b, 15.5, z0, zb, 'Stone', lod)
            pier(b, 21.5, 24.0, z0, lod)
            field(b, 24.0, L - 2.5, z0, 10, lod)
            pier(b, L - 2.5, L, z0, lod)
            screen(b, 12.0, L, z0 + H, lod)
        with b.at(*FM(S2, uSE)):                   # side-street front, the long bay
            ground(b, TL, L_SE1, z0, zb, lod)
            pier(b, TL, TL + 2.5, z0, lod)
            field(b, TL + 2.5, L_SE1, z0, 12, lod)
            screen(b, TL, L_SE1 - 2.0, z0 + H, lod)
        with b.at(*FM(K1, _u(K1, K0)[0])):         # the side of the east block
            d = _u(K1, K0)[1]
            wr(b, 0.0, d, 0.0, zb, z0 + H + 0.5, 'Stone', None if lod else G)
            if not lod:
                for zz in (9.4, 13.3, 17.2):
                    wr(b, 0.0, d, -0.02, z0 + zz, z0 + zz + 0.55, 'StonePale')
        with b.at(*FM(K0, uSE)):                   # side-street front, the east block: pier, portal, end bay
            ground(b, 0.0, 3.0, z0, zb, lod)
            ground(b, 15.0, HALL_U, z0, zb, lod)
            pier(b, 0.0, 3.0, z0, lod)
            portal(b, 9.0, z0, zb, 'Gold', lod)
            window_bay(b, 15.0, HALL_U, z0, lod)
        with b.at(*FM(E_, uNE)):
            # the podium wall runs on past the block's chamfered corner to its flat face (else: a slot onto the core)
            service(b, 0.0, L_NE - TW_NE + (0.0 if lod else CH), z0, zb, lod, doors=(8.0, 20.0))
        with b.at(*FM(N_, uNW)):
            service(b, TW_NW - (0.0 if lod else CH), L_NW, z0, zb, lod, doors=(TW_NW + 9.0, TW_NW + 24.0, TW_NW + 38.0))
        corner(b, z0, zb, lod)
        tower(b, z0, zb, lod)
        roofscape(b, z0 + H, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    c.prism(PODIUM, zb, z0 + H, None)
    c.prism(TOWER, zb, z0 + H_T, None)
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    rnd = lambda P: [[round(x, 2), round(y, 2)] for x, y in P]
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                levels=dict(floor=round(z0, 2), parapet=round(z0 + H, 2), tower=round(z0 + H_T, 2)),
                outline=rnd(PODIUM), tower_outline=rnd(TOWER), corner_radius=R,
                moved_in={k: round(v, 2) for k, v in PL['shifts'].items()},
                origin='frame centre of sites/royal_mall.json (world x 1005.16, z -1339.17), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Mall and its office block in one model. Hide the baked roof on the OSM outline (4524 m2) and clear the three '
                       'tanks on it. The walls stand on `outline` (Blender XY): the OSM quadrilateral with every face moved in by '
                       '`moved_in` metres until it is clear of the baked roads, sidewalks and walks, the south corner rounded, and the '
                       'south 45 m of the side-street front 4.4 m behind the east block as on the orthophoto.',
                       'Entrances: an arched glass portal near the west end of the flyover front and one near the east end of the '
                       'side-street front (not at the south corner as the brief says: photos 03, 04, 05, 10, 12 agree). No interior: '
                       'the portals are recesses 1.5 m deep; the collider is the plain outline.',
                       'The office block (%.1f m world at the top) stands flush in the north corner on `tower_outline`.' % (z0 + H_T,),
                       'No lettering and no brands: the three hoardings on the south corner and the sign bands are plain colour '
                       'fields. Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
