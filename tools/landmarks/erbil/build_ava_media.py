"""AVA Media (AVA TV) office, Erbil: a STAND-IN on Pirmam Street at the north-east edge of the built map.

Every source gives the address only as "Pirmam Road, Erbil" (refs/ava-media/brief.md), and the road OSM names so begins
1.4 km beyond the map's north edge; no map pin and no photo of the outside was found (the one press photo is the studio
floor: navy and violet light, refs/ava-media/studio-interior-thenewregion.jpg). So neither the plot nor the facade is
surveyed: a free plot on the outbound side of the same road (Pirmam Street, 300 m before the map edge) and a plausible
modern broadcaster's office: a two-storey glazed office wing in a white frame ("modern two floored studio", The New
Region), a windowless navy studio hall, a service block, dishes and a mast, a forecourt car park.
The mark is the real one (refs/ava-media/logo.jpg, CC0), measured on the 2048 px file: three round-ended strokes and
three dots on a navy field, blue at the lower left running to magenta at the upper right, with the three faint legs
behind them. The owner asked for it by name (docs/STATE.md pending review: the repo rule is no real logos).

Absolute world heights (groundY 0) in the frame of sites/ava_media.json (Blender X east, Y north). The plot is turned to
the road: everything is built in a local frame (x = right seen from the road, -y = towards the road) under RZ(TH).
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot, sqrt, floor, ceil

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'ava_media'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/ava_media.json'))
_NAT = json.load(open(ROOT + '/sites/ava_media.ground.json'))['native']
_P0, _P1 = SITE['footprint']['blender'][0], SITE['footprint']['blender'][1]      # the plot's road-side edge, running outbound
TH = degrees(atan2(_P0[1] - _P1[1], _P0[0] - _P1[0]))
_C, _S = cos(radians(TH)), sin(radians(TH))

PX = 28.0                       # half width of the plot along the road
YF, YB = -30.2, 22.0            # road side (0.3 m short of the baked sidewalk) and back of the plot
OX0, OX1, OY1, OH = -21.0, 9.0, 14.0, 9.2        # office wing: front on y = 0
SX0, SX1, SY0, SY1, SH = 9.0, 21.0, -3.0, 17.0, 13.0   # studio hall, 3 m proud of the office front
RY1, RH = 20.0, 7.4             # service block behind the office
EX0, EX1 = -12.6, -3.4          # entrance stairs
MARK_W = 9.6                    # the mark on the hall's two street faces

PAL = {
    'Asphalt': dict(colour='#56585c', jitter=0.03, noise=0.05),
    'ConcretePave': dict(colour='#b4b1a8', jitter=0.04, noise=0.04),
    'Line': dict(colour='#e8e6dc', rough=0.7),
    'Granite': dict(colour='#4a4c52', jitter=0.05, noise=0.04),
    'Alu': dict(colour='#eceef0', rough=0.45, jitter=0.02),
    'Render': dict(colour='#d3d5d4', jitter=0.03, noise=0.04),      # yard wall (takes the plaster texture)
    'PanelWhite': dict(colour='#dcdedd', rough=0.5, jitter=0.03),   # smooth facade panels: vertex colour only
    'Clad': dict(colour='#0a2060', rough=0.4, jitter=0.16),        # the hall's navy metal panels
    'Field': dict(colour='#001446', rough=0.4),                    # the mark's own field colour
    'Spandrel': dict(colour='#14245a', rough=0.4, jitter=0.03),
    'GlassAva': dict(colour='#3a6f9e', jitter=0.12),
    'GlassDoor': dict(colour='#1f3140', jitter=0.03),
    'Mullion': dict(colour='#2a2e35', rough=0.5),
    'Steel': dict(colour='#8d9399', rough=0.45, jitter=0.03),
    'RoofGrey': dict(colour='#8f918f', jitter=0.03, noise=0.04),
    'Dish': dict(colour='#e6e7e4', rough=0.5, jitter=0.02),
    'Mark': dict(colour='#ffffff', rough=0.5, emit=1.2),           # tinted per face with the logo's gradient
    'Neon': dict(colour='#9a4dff', rough=0.4, emit=1.8),           # violet light lines, as on the studio floor
    'Lamp': dict(colour='#ff5a4a', emit=1.5),
    'Hedge': dict(colour='#4f7a3c', jitter=0.08, noise=0.06),
}
PAL.update(FLAG_PAL)


def loc(x, y):
    """Plot frame -> the sheet's Blender XY."""
    return (x * _C - y * _S, x * _S + y * _C)


def terrain(x, y):
    """The visible ground exactly: flat triangles on the game's 3.90625 m lattice, each cell split SW-NE."""
    ox, oy = _NAT['origin']
    st, rows = _NAT['step'], _NAT['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    cc, r = int(fx), int(fy)
    tx, ty = fx - cc, fy - r
    sw, se, nw, ne = rows[r][cc], rows[r][cc + 1], rows[r + 1][cc], rows[r + 1][cc + 1]
    return sw + (se - sw) * tx + (ne - se) * ty if tx >= ty else sw + (ne - nw) * tx + (nw - sw) * ty


def tl(x, y):
    """Ground under a point of the plot frame."""
    return terrain(*loc(x, y))


_UNDER = [tl(x, y) for x in range(-21, 22, 3) for y in range(-3, 21, 3)]
Z0 = round(max(_UNDER) + 0.12, 2)          # ground floor: just over the highest ground under the building
ZB = min(_UNDER) - 1.2                     # walls run down to here

# ----------------------------------------------------------------------------- the mark
# refs/ava-media/logo.jpg, 2048 px, x right / y down (blfix/ava/measure.py): cap centres on two rows, stroke radius 96.
_ROW_T, _ROW_B, _R = 868.0, 1180.0, 96.0
_STROKES = (((376.0, _ROW_B), (557.0, _ROW_T), '#1073fd', '#9742ff'),       # "/"  (first A)
            ((845.0, _ROW_T), (1023.0, _ROW_B), '#4465ff', '#b84aff'),      # "\"  (V)
            ((1489.0, _ROW_T), (1667.0, _ROW_B), '#1971ff', '#e33eff'))     # "\"  (second A)
_DOTS = ((738.0, _ROW_B), (1206.0, _ROW_T), (1308.0, _ROW_B))
# the faint second leg of each letter: from the stroke's end (dark) to the dot (lit)
_LEGS = (((557.0, _ROW_T), (738.0, _ROW_B), '#a03ad0'), ((1023.0, _ROW_B), (1206.0, _ROW_T), '#4f5fe8'), ((1489.0, _ROW_T), (1308.0, _ROW_B), '#a341e4'))
_MID, _DOT_LO, _DOT_HI, _LEG_FAR = '#7e58fe', '#1a71ff', '#e03efc', '#1b2470'
_MX0, _MX1 = 376.0 - _R, 1667.0 + _R       # the mark's extent in the file
_GRAD = (cos(radians(30.0)), sin(radians(30.0)))      # blue -> magenta runs to the upper right


def _lin(h):
    return tuple(srgb_to_lin(v) for v in hex_rgb(h))


def _mix(a, c, t):
    return tuple(a[i] + (c[i] - a[i]) * t for i in range(3))


def _capsule(b, a, e, r, y, n, m, colour):
    """A round-ended bar from a to e (x, z) of radius r at depth y, facing -Y: m strips across, n cells along, each face
    tinted colour(x, z) at its centre."""
    L = hypot(e[0] - a[0], e[1] - a[1])
    ax, az = ((e[0] - a[0]) / L, (e[1] - a[1]) / L) if L > 1e-6 else (1.0, 0.0)
    px, pz = -az, ax
    cx, cz = (a[0] + e[0]) / 2, (a[1] + e[1]) / 2
    cols = []
    for j in range(m + 1):
        c = -r * cos(pi * j / m)                       # across: round steps, so the caps come out as arcs
        ext = L / 2 + sqrt(max(r * r - c * c, 0.0))
        cols.append([(cx + px * c + ax * ext * (2.0 * i / n - 1.0), cz + pz * c + az * ext * (2.0 * i / n - 1.0)) for i in range(n + 1)])
    for j in range(m):
        for i in range(n):
            q = [cols[j][i], cols[j][i + 1], cols[j + 1][i + 1], cols[j + 1][i]]
            mx, mz = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            b.face_to([(p[0], y, p[1]) for p in q], 'Mark', (mx, y - 5.0, mz), tint=colour(mx, mz), jitter=False, gid=-1)   # gid -1: no AO on a light


def mark(b, w, lod=False):
    """The logo in a facade frame: centred on x = 0, z = 0, facing -Y, `w` wide; strokes 7 cm proud of the wall."""
    s = w / (_MX1 - _MX0)
    u0, v0 = (_MX0 + _MX1) / 2, (_ROW_T + _ROW_B) / 2
    r = _R * s

    def P(p):
        return ((p[0] - u0) * s, (v0 - p[1]) * s)

    def ramp(a, e, lo, hi):
        """lo -> _MID -> hi along _GRAD over the shape's own extent."""
        a, e = P(a), P(e)
        cx, cz = (a[0] + e[0]) / 2, (a[1] + e[1]) / 2
        ext = abs((e[0] - a[0]) * _GRAD[0] + (e[1] - a[1]) * _GRAD[1]) / 2 + r
        lo, mid, hi = _lin(lo), _lin(_MID), _lin(hi)

        def f(x, z):
            t = max(-1.0, min(1.0, ((x - cx) * _GRAD[0] + (z - cz) * _GRAD[1]) / ext))
            return _mix(mid, hi, t) if t >= 0 else _mix(mid, lo, -t)
        return a, e, f
    n, m = (2, 4) if lod else (6, 8)
    for a, e, near in _LEGS:
        a, e = P(a), P(e)
        far, near = _lin(_LEG_FAR), _lin(near)
        L2 = (e[0] - a[0]) ** 2 + (e[1] - a[1]) ** 2
        _capsule(b, a, e, r, -0.03, n, 4, lambda x, z: _mix(far, near, max(0.0, min(1.0, ((x - a[0]) * (e[0] - a[0]) + (z - a[1]) * (e[1] - a[1])) / L2))))
    for a, e, lo, hi in _STROKES:
        a, e, f = ramp(a, e, lo, hi)
        _capsule(b, a, e, r, -0.07, n, m, f)
    for d in _DOTS:
        a, e, f = ramp(d, d, _DOT_LO, _DOT_HI)
        _capsule(b, a, e, r, -0.09, 2 if lod else 4, m, f)
    return (_ROW_B - _ROW_T + 2 * _R) * s            # its height


# ----------------------------------------------------------------------------- building

def walls(b, x0, y0, x1, y1, z0, z1, mat, grid=None, skip=''):
    """The four faces of a block: f(ront, -y), r(ight, +x), b(ack), l(eft)."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if 'f' not in skip:
        b.rect((x0, y0, z0), (dx, 0, 0), (0, 0, dz), mat, grid)
    if 'r' not in skip:
        b.rect((x1, y0, z0), (0, dy, 0), (0, 0, dz), mat, grid)
    if 'b' not in skip:
        b.rect((x1, y1, z0), (-dx, 0, 0), (0, 0, dz), mat, grid)
    if 'l' not in skip:
        b.rect((x0, y1, z0), (0, -dy, 0), (0, 0, dz), mat, grid)


def roof(b, x0, y0, x1, y1, z, mat, lod):
    """Flat roof half a metre under the wall top, inside a parapet (the far model: one flat top)."""
    if lod:
        b.rect((x0, y0, z), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'RoofGrey')
        return
    t = 0.25
    b.rect((x0 + t, y0 + t, z - 0.5), (x1 - x0 - 2 * t, 0, 0), (0, y1 - y0 - 2 * t, 0), 'RoofGrey')
    for a in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
        b.box(a[0], a[1], z - 0.5, a[2], a[3], z, mat, top='Alu', bottom=False)


def glazing(b, x0, x1, za, zb_, y=0.0, pane=1.5):
    """A band of glass with a mullion at every pane and a transom at mid height."""
    n = max(1, round((x1 - x0) / pane))
    b.rect((x0, y, za), (x1 - x0, 0, 0), (0, 0, zb_ - za), 'GlassAva', (pane, (zb_ - za) / 2))
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        b.bar((x, y - 0.05, za), (x, y - 0.05, zb_), 0.07, 'Mullion', d=0.12)
    b.bar((x0, y - 0.04, (za + zb_) / 2), (x1, y - 0.04, (za + zb_) / 2), 0.06, 'Mullion', d=0.08)


def office(b, c, lod):
    """Two glazed storeys in a white frame, entrance under a canopy."""
    walls(b, OX0, 0.0, OX1, OY1, ZB, Z0 + OH, 'PanelWhite', None if lod else (3.0, 1.5), skip='fr' if not lod else 'r')
    roof(b, OX0, 0.0, OX1, OY1, Z0 + OH, 'PanelWhite', lod)
    c.box(OX0, 0.0, ZB, OX1, OY1, Z0 + OH, None, bottom=False)
    if lod:
        b.rect((OX0 + 0.8, -0.02, Z0 + 0.2), (OX1 - OX0 - 0.8, 0, 0), (0, 0, 8.1), 'GlassAva')
        return
    # the white frame, 0.9 m proud: left fin, head, and a thin one against the hall
    b.box(OX0, -0.9, ZB, OX0 + 0.8, 0.0, Z0 + OH, 'Alu', bottom=False)
    b.box(OX0 + 0.8, -0.9, Z0 + 8.3, OX1, 0.0, Z0 + OH, 'Alu')
    c.box(OX0, -0.9, ZB, OX0 + 0.8, 0.0, Z0 + OH, None, bottom=False)
    gx0, gx1 = OX0 + 0.8, OX1
    b.rect((gx0, 0.0, ZB), (gx1 - gx0, 0, 0), (0, 0, Z0 + 0.2 - ZB), 'Granite', (3.0, 0))          # plinth
    glazing(b, gx0, EX0 + 1.4, Z0 + 0.2, Z0 + 3.8)
    glazing(b, EX1 - 1.4, gx1, Z0 + 0.2, Z0 + 3.8)
    b.rect((gx0, 0.0, Z0 + 3.8), (gx1 - gx0, 0, 0), (0, 0, 0.9), 'Spandrel', (3.0, 0))
    b.box(gx0, -0.05, Z0 + 4.19, gx1, 0.0, Z0 + 4.31, 'Neon', bottom=False)                        # light line between the floors
    glazing(b, gx0, gx1, Z0 + 4.7, Z0 + 8.3)
    # entrance: a steel portal with two glass leaves
    dx0, dx1 = EX0 + 1.4, EX1 - 1.4
    b.rect((dx0, 0.0, Z0), (dx1 - dx0, 0, 0), (0, 0, 3.8), 'GlassDoor', (1.6, 0))
    for x0, x1, za, zb_ in ((dx0, dx0 + 0.16, Z0, Z0 + 3.8), (dx1 - 0.16, dx1, Z0, Z0 + 3.8), (dx0, dx1, Z0 + 2.6, Z0 + 2.76), (dx0, dx1, Z0 + 3.64, Z0 + 3.8)):
        b.box(x0, -0.14, za, x1, 0.0, zb_, 'Steel', bottom=False)
    xm = (dx0 + dx1) / 2
    b.box(xm - 0.05, -0.1, Z0, xm + 0.05, 0.0, Z0 + 2.6, 'Steel', bottom=False)
    for s in (-1, 1):                                                                              # pull handles
        b.box(xm + s * 0.22 - 0.03, -0.2, Z0 + 0.9, xm + s * 0.22 + 0.03, -0.14, Z0 + 1.7, 'Steel')
    # canopy: a navy slab with a lit edge, hung on two rods
    cx0, cx1 = EX0 + 0.4, EX1 - 0.4
    b.box(cx0, -3.4, Z0 + 3.25, cx1, 0.0, Z0 + 3.5, 'Clad')
    b.box(cx0 - 0.03, -3.45, Z0 + 3.3, cx1 + 0.03, -3.4, Z0 + 3.45, 'Neon')
    for x in (cx0 + 0.6, cx1 - 0.6):
        b.tube([(x, -3.0, Z0 + 3.5), (x, -0.05, Z0 + 5.6)], 0.035, 'Steel', seg=5)
    # landing and stairs (the ground falls a metre along the front; the lowest steps are in the ground)
    riser, tread, n = 0.15, 0.32, 5
    b.box(EX0 - 0.4, -2.4, ZB, EX1 + 0.4, 0.0, Z0, 'Granite', bottom=False)
    c.box(EX0 - 0.4, -2.4, ZB, EX1 + 0.4, 0.0, Z0, None, bottom=False)
    for bb in (b, c):
        with bb.at(T(EX0, -2.4, 0), S(1, -1, 1)):                                                  # steps fall towards the road
            for i in range(n):
                bb.box(0.0, 0.0, ZB, EX1 - EX0, (i + 1) * tread, Z0 - (i + 1) * riser, 'Granite' if bb is b else None, bottom=False)
    for x in (EX0 - 0.4, EX1):                                                                     # cheek walls
        b.box(x, -2.4 - n * tread, ZB, x + 0.4, 0.0, Z0 + 0.45, 'Granite', top='Alu', bottom=False)
        c.box(x, -2.4 - n * tread, ZB, x + 0.4, 0.0, Z0 + 0.45, None, bottom=False)
    # side wall: two window bands
    with b.at(T(OX0, OY1, 0), RZ(-90)):
        for za, zb_ in ((Z0 + 1.0, Z0 + 3.4), (Z0 + 5.0, Z0 + 7.6)):
            glazing(b, 1.5, OY1 - 1.5, za, zb_, y=-0.03, pane=1.4)


def studio(b, c, lod):
    """The windowless hall: navy panels, the mark on the two faces the street sees, light lines on its edges."""
    walls(b, SX0, SY0, SX1, SY1, Z0 + 0.6, Z0 + SH, 'Clad', None if lod else (2.0, 1.55))
    walls(b, SX0, SY0, SX1, SY1, ZB, Z0 + 0.6, 'Granite', None if lod else (3.0, 0))
    roof(b, SX0, SY0, SX1, SY1, Z0 + SH, 'Clad', lod)
    c.box(SX0, SY0, ZB, SX1, SY1, Z0 + SH, None, bottom=False)
    zc = Z0 + 8.4
    for M in ((T((SX0 + SX1) / 2, SY0, zc),), (T(SX1, (SY0 + SY1) / 2, zc), RZ(90))):          # front, and the side that meets outbound traffic
        with b.at(*M):
            h = mark(b, MARK_W, lod)
            if not lod:
                b.rect((-MARK_W / 2 - 0.5, -0.012, -h / 2 - 0.5), (MARK_W + 1.0, 0, 0), (0, 0, h + 1.0), 'Field')
    if lod:
        return
    e = 0.06
    for x, y in ((SX0, SY0), (SX1, SY0), (SX1, SY1)):                                             # corners
        b.box(x - e, y - e, Z0 + 0.6, x + e, y + e, Z0 + SH, 'Neon', bottom=False)
    b.box(SX0, SY0 - e, Z0 + SH - 0.14, SX1, SY0, Z0 + SH, 'Neon')                                # head of the front and the street side
    b.box(SX1, SY0, Z0 + SH - 0.14, SX1 + e, SY1, Z0 + SH, 'Neon')
    # scenery door on the back
    b.box((SX0 + SX1) / 2 - 2.0, SY1, Z0 + 0.6, (SX0 + SX1) / 2 + 2.0, SY1 + 0.05, Z0 + 5.0, 'Steel', bottom=False)


def service(b, c, lod):
    """Plain rendered block behind the office: plant, stores, a roller door to the yard."""
    walls(b, OX0, OY1, OX1, RY1, ZB, Z0 + RH, 'PanelWhite', None if lod else (3.0, 1.5), skip='f')    # its right wall shows behind the hall
    roof(b, OX0, OY1, OX1, RY1, Z0 + RH, 'PanelWhite', lod)
    c.box(OX0, OY1, ZB, OX1, RY1, Z0 + RH, None, bottom=False)
    if lod:
        return
    with b.at(T(OX1, RY1, 0), RZ(180)):                                                           # back wall, x from the hall's side
        for k in range(6):
            x = 3.0 + k * 4.4
            if k == 2:
                b.box(x - 1.6, -0.05, Z0 - 0.3, x + 1.6, 0.0, Z0 + 3.4, 'Steel', bottom=False)    # roller door
                continue
            b.rect((x - 0.9, -0.03, Z0 + 4.3), (1.8, 0, 0), (0, 0, 1.5), 'GlassAva')
            b.frame(rect_poly(x, Z0 + 4.3, 1.8, 1.5), -0.03, 0.08, 0.06, 'Mullion')


def rooftop(b, c):
    """Uplink dishes, plant and a lattice mast: what makes an office read as a broadcaster."""
    zr = Z0 + OH - 0.5
    for x, y, r, az in ((-15.0, 5.0, 1.9, 150.0), (-8.5, 9.0, 1.5, 200.0), (-2.0, 5.5, 1.2, 120.0)):
        b.cyl(x, y, zr, 0.14, r * 0.9, 'Steel', seg=6)
        with b.at(T(x, y, zr + r * 0.9), RZ(az), RX(-52), S(r)):
            prof = [(0.0, 0.0), (0.35, 0.03), (0.7, 0.12), (1.0, 0.26)]
            b.lathe(prof, 14, 'Dish')                                                             # back of the bowl
            b.lathe([(rr, zz + 0.012) for rr, zz in prof][::-1], 14, 'Dish', tint=0.8)           # its face
            for k in range(3):
                a = 2 * pi * k / 3
                b.tube([(0.95 * cos(a), 0.95 * sin(a), 0.24), (0.0, 0.0, 0.62)], 0.015, 'Steel', seg=4)
            b.cyl(0.0, 0.0, 0.58, 0.07, 0.1, 'Steel', seg=6)
    for x, y in ((3.0, 9.0), (5.5, 9.0), (-18.0, 11.0)):                                           # air handling
        b.box(x - 1.0, y - 0.8, zr, x + 1.0, y + 0.8, zr + 1.3, 'Steel', bottom=False)
    # mast on the service block
    mx, my, z0, H = -16.0, 17.0, Z0 + RH - 0.5, 17.0
    half = lambda t: 0.75 - 0.5 * t
    lev = 8
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        b.bar((mx + sx * half(0), my + sy * half(0), z0), (mx + sx * half(1), my + sy * half(1), z0 + H), 0.09, 'Steel')
    for k in range(lev):
        t0, t1 = k / lev, (k + 1) / lev
        h0, h1 = half(t0), half(t1)
        ring0 = [(mx + sx * h0, my + sy * h0, z0 + H * t0) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        ring1 = [(mx + sx * h1, my + sy * h1, z0 + H * t1) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        for i in range(4):
            b.bar(ring0[i], ring1[(i + 1) % 4] if k % 2 == 0 else ring1[i - 1], 0.045, 'Steel')
            b.bar(ring1[i], ring1[(i + 1) % 4], 0.045, 'Steel')
    for zz, r in ((z0 + H * 0.72, 0.5), (z0 + H * 0.86, 0.38)):                                    # link drums
        with b.at(T(mx - 0.75, my, zz), RY(-90)):
            b.cyl(0.0, 0.0, 0.0, r, 0.3, 'Dish', seg=10)
    b.cyl(mx, my, z0 + H, 0.03, 2.2, 'Steel', seg=5)
    b.cbox(mx, my, z0 + H + 2.2, 0.16, 0.16, 0.2, 'Lamp')
    c.cbox(mx, my, z0, 1.5, 1.5, 3.0, None, bottom=False)


# ----------------------------------------------------------------------------- the plot

def _built(x, y, pad):
    return OX0 + pad < x < SX1 - pad and pad < y < RY1 - pad


def ground(b, lod):
    """Asphalt car park and yard on the plot, a concrete walk along the front; both lie on the ground."""
    plot = [(-PX, YF), (PX, YF), (PX, YB), (-PX, YB)]
    walk = lambda x, y: -8.0 < y < 0.0 and -24.0 < x < 24.0
    if lod:
        eplan.drape(b, plot, tl, 'Asphalt', off=0.3, step=28.0)
        return
    eplan.drape(b, plot, tl, 'Asphalt', off=0.08, step=4.0, keep=lambda x, y: not walk(x, y) and not _built(x, y, 2.0))
    eplan.drape(b, [(-24.0, -8.0), (24.0, -8.0), (24.0, 0.0), (-24.0, 0.0)], tl, 'ConcretePave', off=0.1, step=4.0)
    # two rows of bays either side of an aisle, entered at both ends of the front
    for y0, y1 in ((-13.6, -8.6), (-27.4, -22.4)):
        xs = [-21.6 + 2.7 * k for k in range(17)]
        for x in xs:
            eplan._strip(b, [(x, y0), (x, (y0 + y1) / 2), (x, y1)], 0.12, tl, 'Line', 0.12)
        ye = y1 if y0 > -20 else y0
        eplan._strip(b, [(xx, ye) for xx in xs], 0.12, tl, 'Line', 0.12)


def site(b, c, lod):
    if lod:
        return
    # yard wall on both sides and the back; the car park stays open to the road
    ring = [(-PX, -8.0), (-PX, YB), (PX, YB), (PX, -8.0)]
    for a, e in zip(ring, ring[1:]):
        n = max(1, round(hypot(e[0] - a[0], e[1] - a[1]) / 7.0))
        for k in range(n):
            p = (a[0] + (e[0] - a[0]) * k / n, a[1] + (e[1] - a[1]) * k / n)
            q = (a[0] + (e[0] - a[0]) * (k + 1) / n, a[1] + (e[1] - a[1]) * (k + 1) / n)
            eplan._wall(b, c, p, q, 0.25, None, 1.8, tl, 'Render', cap='Alu')
    # planted kerb strips along the road between the two entries and the middle path
    for x0, x1 in ((-19.0, -2.0), (2.0, 19.0)):
        n = 4
        for k in range(n):
            eplan._wall(b, c, (x0 + (x1 - x0) * k / n, -29.0), (x0 + (x1 - x0) * (k + 1) / n, -29.0), 1.3, None, 0.45, tl, 'ConcretePave', cap='Hedge')
    # totem at the corner outbound traffic reaches first: the mark on both faces, lit edges
    tx, ty, th = 24.6, -27.2, 7.6
    zt = tl(tx, ty)
    b.box(tx - 0.3, ty - 1.5, zt - 0.5, tx + 0.3, ty + 1.5, zt + th, 'Clad', bottom=False)
    c.box(tx - 0.3, ty - 1.5, zt - 0.5, tx + 0.3, ty + 1.5, zt + th, None, bottom=False)
    for s in (1, -1):
        with b.at(T(tx + s * 0.3, ty, zt + th - 1.5), RZ(90 * s)):
            mark(b, 2.5, lod=True)
        b.box(tx + s * 0.3 - 0.02, ty - 1.5, zt + th - 0.1, tx + s * 0.3 + 0.02, ty + 1.5, zt + th, 'Neon')
    # flag
    fx, fy = -22.0, -27.2
    with b.at(T(fx, fy, 0)):
        kurdistan_flag(b, tl(fx, fy), pole_h=12.0, fw=3.6, fh=2.4, base=0.6)
    c.cbox(fx, fy, tl(fx, fy) - 0.5, 0.5, 0.5, 3.0, None, bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=21)
        with b.at(RZ(TH)), c.at(RZ(TH)):
            cc = c if not lod else B()                # the far model adds nothing to the collider
            if lod:
                cc.stack = list(c.stack)
            ground(b, lod)
            office(b, cc, lod)
            studio(b, cc, lod)
            service(b, cc, lod)
            if not lod:
                rooftop(b, cc)
            site(b, cc, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao and not lod:
            bake_ao(o, dist=4.0, rays=10, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    ring = [loc(x, y) for x, y in ((-PX, YF), (PX, YF), (PX, YB), (-PX, YB))]
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), revision=1,
                floor=Z0, top=round(Z0 + SH, 2), heading_deg=round(TH, 2),
                outline=[(round(x, 2), round(y, 2)) for x, y in ring],
                origin='frame centre of sites/ava_media.json (world x %.2f, z %.2f), heading 180, absolute world heights'
                       % (SITE['frame']['cx'], SITE['frame']['cz']),
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['STAND-IN: the real office is on Pirmam Road beyond the built map and no photo of its outside was found. Plot = a '
                       'free field on the outbound side of Pirmam Street 300 m before the map edge; facade = a plausible modern '
                       'broadcaster (glazed two-storey office, navy studio hall, dishes, mast).',
                       'The mark is the real AVA logo (shape and colours measured on refs/ava-media/logo.jpg), three times: hall front, '
                       'hall side towards outbound traffic, roadside totem. No lettering anywhere. G to review (no-real-logos rule).',
                       'Override: footprint = `outline` (clears the roadside trees inside), nothing baked to hide.'])
    print(info)
    return out[0][0], info
