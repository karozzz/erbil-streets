"""Erbil Citadel (Qelay Hewlêr) — built in live Blender from refs/erbil-citadel (38 photos, brief, OSM).

The tell is part of the game's terrain bake, so this model is everything that stands on it, in absolute
world heights (Blender Z = world y, groundY 0), world-aligned around the site frame centre:
  * the ring of perimeter houses on the crown (restored S/SW/W, mixed N, ruined E), plinths down the slope;
  * the South (Grand) Gate complex at the ramp head with its vaulted passage and inner gatehouse;
  * the main street buildings: mosque + tiled minaret, hammam domes, museums, Ahmadi Gate, flagpole;
  * the lane fabric: frontage walls and courtyard houses along every baked lane.
"""
import json
import os
import math
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot, floor, ceil

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'erbil_citadel'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/erbil_citadel.json'))
REPO = json.load(open('/Users/karoz/Desktop/erbil-streets/tools/landmarks/erbil_citadel.json'))
CX, CZ = REPO['frame']['cx'], REPO['frame']['cz']
TELL = REPO['tell']
TOP = TELL['top']

PAL = {
    'BrickNew': dict(colour='#b8a07e', jitter=0.045, noise=0.07, detail='brick'),
    'BrickW': dict(colour='#c4ae8b', jitter=0.045, noise=0.08, detail='brick'),
    'BrickOld': dict(colour='#9e9484', jitter=0.055, noise=0.10, detail='brick'),
    'BrickDark': dict(colour='#85705a', jitter=0.05, noise=0.09, detail='brick'),
    'Mud': dict(colour='#7d7163', jitter=0.06, noise=0.12),
    'Plaster': dict(colour='#d6cab2', jitter=0.03, noise=0.08),
    'Trim': dict(colour='#cdb892', jitter=0.03),
    # Trim's colour on props the lighter variant must keep (export_lite drops small Trim / Iron parts)
    'Planter': dict(colour='#cdb892', jitter=0.03, texture='plaster'),
    'Step': dict(colour='#cdb892', jitter=0.03, texture='plaster'),
    'CannonIron': dict(colour='#2b2a28', rough=0.6),
    'Shade': dict(colour='#1f1a15', rough=0.95),
    'Lattice': dict(colour='#5b4c3b', rough=0.95),
    'Timber': dict(colour='#6e3a14', rough=0.75, jitter=0.08),
    'TimberLight': dict(colour='#94683a', rough=0.75, jitter=0.08),
    'Paving': dict(colour='#c7bfac', jitter=0.03, noise=0.06),
    'Roof': dict(colour='#a89c84', jitter=0.03, noise=0.08),
    'RoofMud': dict(colour='#8a7c68', jitter=0.04, noise=0.10),
    'StonePitch': dict(colour='#b7b099', jitter=0.09, noise=0.1),
    'Ochre': dict(colour='#c4a868', rough=0.8, noise=0.08),
    'OchreWall': dict(colour='#d9a66c', rough=0.85, noise=0.10),
    'MosqueWall': dict(colour='#a8996f', jitter=0.04, noise=0.07, detail='brick'),
    'DomeWhite': dict(colour='#dde6e9', rough=0.5),
    'TileTurq': dict(colour='#3fa7a0', rough=0.3, jitter=0.06),
    'TileYellow': dict(colour='#c9a74a', rough=0.35, jitter=0.06),
    'TileBlue': dict(colour='#2c5f9e', rough=0.3, jitter=0.06),
    'Iron': dict(colour='#2b2a28', rough=0.6),
    'StatueStone': dict(colour='#d9c7a6', rough=0.75),
    'GlassDark': dict(colour='#2b3338'),
    'Lamp': dict(colour='#ffe9b0', emit=1.4),
    'Yard': dict(colour='#8f806a', jitter=0.04, noise=0.08),
    'Earth': dict(colour='#a8977a', jitter=0.03, noise=0.08),
    'AlleyPave': dict(colour='#b9ab90', noise=0.05),
    'Drain': dict(colour='#877d6b'),
    'AlleyEarth': dict(colour='#b6a587', noise=0.06),
    'Sett': dict(colour='#b6ab99', jitter=0.02, noise=0.05),          # the granite setts laid 2024-25 on the street, squares and paved lanes
    'TimberGlass': dict(colour='#3a2a1c'),
    'Crate': dict(colour='#b08a55', jitter=0.05),
    'RampRoad': dict(colour='#8f8a80', jitter=0.02, noise=0.05),
    'Shelter': dict(colour='#e9e7df', rough=0.6),
    'RetWall': dict(colour='#b9ab94', jitter=0.03, noise=0.06),
    'Rubble': dict(colour='#6f6557', jitter=0.12, noise=0.1),
}
PAL.update(FLAG_PAL)

# ------------------------------------------------------------------------------ site data


def bxy(p):
    return (p[0] - CX, -(p[1] - CZ))


CROWN = [tuple(p) for p in SITE['crown']]                 # CCW, Blender XY
GATE_P = tuple(SITE['gate']['crownVertex'])
GATE_AX = tuple(SITE['gate']['axis'])                     # unit vector into the citadel
GATE_ROT = degrees(atan2(-GATE_AX[0], GATE_AX[1]))        # RZ that maps local +Y onto the axis
# baked roads inside the footprint (carriageway + sidewalks must stay clear) and the footways
LANES = [dict(pts=[tuple(p) for p in r['points']], cls=r['cls'], hw=r['width'] / 2 + r['sidewalk'])
         for r in SITE['baked']['roads'] if r['insideM'] > 0]
LANES += [dict(pts=[tuple(p) for p in w['points']], cls=w['kind'], hw=w['width'] / 2)
          for w in SITE['baked']['walks'] if w['insideM'] > 0 and w['kind'] != 'sidewalk']
HOUSES = [dict(ring=[bxy(p) for p in h['ring']], name=h['name'], cls=h['cls']) for h in REPO['houses']]
LANE_W = {'living_street': 5.0, 'residential': 6.5, 'service': 4.0, 'pedestrian': 6.0}
_TR = SITE['terrain']
_FINE = eplan.fine_terrain(SITE)    # 1 m ground grid: this site is steep, the 5 m sheet is up to 1.5 m off
# the surveyed plan of the top (orthophoto + OSM + the on-site plot map): main street, squares, alleys, the named places,
# every mapped building, and for the rest of the fabric whether it stands as ruin, rubble or restored house
_INSIDE = ROOT + '/sites/erbil_citadel.inside.json'
INSIDE = json.load(open(_INSIDE)) if os.path.exists(_INSIDE) else None


def terrain(x, y):
    ox, oy = _FINE['origin']
    st, rows = _FINE['step'], _FINE['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    c, r = int(fx), int(fy)
    tx, ty = fx - c, fy - r
    return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
            (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)


def seg_dist(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    l2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2))
    return hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def ring_dist(p, ring):
    return min(seg_dist(p, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring)))


def inset(x, y):
    """Distance inside the crown ring (negative outside)."""
    d = ring_dist((x, y), CROWN)
    return d if point_in_poly(x, y, CROWN) else -d


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def plateau(x, y):
    """Ground height on top of the tell (the bake's shape: crown + a gentle dome)."""
    return TOP + TELL['dome'] * smooth01(inset(x, y) / 120.0)


def lane_clear(p, skip=None):
    """Smallest (distance to a lane centreline - that lane's half width)."""
    best = 1e9
    for li, l in enumerate(LANES):
        if li == skip:
            continue
        hw = l['hw']
        pts = l['pts']
        for a, c in zip(pts, pts[1:]):
            d = seg_dist(p, a, c) - hw
            if d < best:
                best = d
    return best


def side_of(x, y):
    """Compass sector of a crown point: 'S', 'SW', 'W', 'N', 'E' (restoration state differs)."""
    a = degrees(atan2(x, y)) % 360          # bearing from the centre
    if 150 <= a < 215:
        return 'S'
    if 215 <= a < 262:
        return 'SW'
    if 262 <= a < 335:
        return 'W'
    if a >= 335 or a < 35:
        return 'N'
    return 'E'


# ------------------------------------------------------------------------ facade pieces

RELIEF = True       # windows and doors in raised frames with sills and lintels (real depth, not flat decals)


def arched_decal(b, cx, z0, w, h, y=-0.05, mat='Shade', tint=None, hood='Trim', kind='round'):
    """Window or door on a wall face. With RELIEF and a `hood` (restored work): the opening sits in a frame that stands
    0.14 m proud of the wall, with a projecting sill and a lintel, so it reads recessed and casts a shadow. Without a
    hood (ruins, plain walls) it stays a flat dark opening."""
    rise = w / 2 if kind == 'round' else (w * 0.62 if kind == 'pointed' else 0.0)
    out = arch_poly(cx, z0, w, h - rise, rise, 5, kind) if rise else rect_poly(cx, z0, w, h)
    b.add([(x, y, z) for x, z in out], [tuple(range(len(out)))], mat, tint=tint, jitter=False)
    if hood and RELIEF:
        fr = 0.12 if w < 1.4 else 0.16                       # frame width
        yf = -0.16                                           # the frame's front, 16 cm proud of the wall
        if rise:
            b.frame(out[2:], yf, fr, -yf, hood, closed=False)                 # the arch rim
            for sx in (-1, 1):                                                # the jambs down to the sill
                xa, xb = sorted((cx + sx * w / 2, cx + sx * (w / 2 + fr)))
                b.box(xa, yf, z0, xb, 0.0, z0 + h - rise, hood, bottom=False)
        else:
            b.frame(out, yf, fr, -yf, hood, closed=True)
        if mat != 'Timber':                                  # a sill under every window (doors have their step)
            b.box(cx - w / 2 - fr - 0.06, yf - 0.1, z0 - 0.1, cx + w / 2 + fr + 0.06, 0.0, z0, hood)
        b.box(cx - w / 2 - fr - 0.04, yf - 0.04, z0 + h + (0.0 if rise else fr), cx + w / 2 + fr + 0.04, 0.0,
              z0 + h + (0.0 if rise else fr) + 0.12, hood)    # the lintel / drip course over it
        return
    if hood:
        b.add([(cx - w / 2 - 0.12, y, z0 + h + 0.1), (cx + w / 2 + 0.12, y, z0 + h + 0.1),
               (cx + w / 2 + 0.12, y, z0 + h + 0.24), (cx - w / 2 - 0.12, y, z0 + h + 0.24)], [(0, 1, 2, 3)], hood)
        b.add([(cx - w / 2 - 0.1, y, z0 - 0.12), (cx + w / 2 + 0.1, y, z0 - 0.12),
               (cx + w / 2 + 0.1, y, z0), (cx - w / 2 - 0.1, y, z0)], [(0, 1, 2, 3)], hood)


def lattice(b, x0, x1, z, rows=2, size=0.3, pitch=0.72, y=-0.04):
    """Rows of dark diamonds: the open-brickwork bands under the parapets."""
    n = max(1, int((x1 - x0) / pitch))
    step = (x1 - x0) / n
    for r in range(rows):
        zz = z + r * size * 1.5
        for k in range(n):
            cx = x0 + step * (k + 0.5 + (0.5 if r % 2 else 0.0))
            if cx + size > x1:
                continue
            b.add([(cx, y, zz - size), (cx + size, y, zz), (cx, y, zz + size), (cx - size, y, zz)], [(0, 1, 2, 3)],
                  'Lattice', jitter=False)


def buttress(b, cx, zb, zt, r):
    """Half-round brick buttress standing against a wall (front = -Y)."""
    with b.at(T(cx, 0, 0)):
        b.lathe([(r * 1.12, zb), (r, zb + (zt - zb) * 0.55), (r * 0.9, zt - 1.3), (r * 0.6, zt - 0.4), (0.0, zt)], 8,
                'BrickOld', smooth=True, arc=(180, 360))


# Solids drawn without a collider of their own (benches, planters, lamp posts, rubble heaps): the walk check found the
# player walking through them and standing inside rubble. Recorded in world space on the full pass only, added to the
# collider by build().
SOLIDS = []
RECORD = [False]


def solid_box(b, x0, y0, z0, x1, y1, z1):
    if RECORD[0]:
        SOLIDS.append(('box', [tuple(b.M @ Vector(q)) for q in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                                              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]))


def solid_heap(b, r, n=6):
    """A rubble heap's collider on the drawn lathe profile (r, 0) (0.55 r, 0.3 r) (0, 0.42 r): a plain cone sank the
    walker 0.2 m into the heap's shoulder."""
    if RECORD[0]:
        ring = lambda rr, z: [tuple(b.M @ Vector((rr * cos(2 * pi * k / n), rr * sin(2 * pi * k / n), z))) for k in range(n)]
        SOLIDS.append(('heap', ring(r, 0.0) + ring(0.55 * r, 0.3 * r) + [tuple(b.M @ Vector((0.0, 0.0, 0.42 * r)))]))


def solid_face(b, quad):
    """A drawn floor face the player stands on (no collider of its own)."""
    if RECORD[0]:
        SOLIDS.append(('face', [tuple(b.M @ Vector(q)) for q in quad]))


def solids_collider(c):
    for kind, V in SOLIDS:
        if kind == 'face':
            c.add(V, [tuple(range(len(V)))], None)
            continue
        if kind == 'box':
            F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        else:                               # heap: two rings of n and the apex
            n = (len(V) - 1) // 2
            F = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [(n + k, n + (k + 1) % n, 2 * n) for k in range(n)]
        c.add(V, F, None)


def balcony(b, x0, x1, z, depth=1.25, iron=False):
    """Projecting timber balcony (shanashil-like) on brackets, front = -Y."""
    m = 'Timber'
    b.box(x0, -depth, z - 0.14, x1, 0.0, z, m)
    n = max(2, int((x1 - x0) / 1.3) + 1)
    for k in range(n):
        x = x0 + (x1 - x0) * k / (n - 1)
        b.bar((x, -0.02, z - 1.0), (x, -depth + 0.1, z - 0.14), 0.09, m)
        b.box(x - 0.045, -depth, z, x + 0.045, -depth + 0.09, z + (0.95 if iron else 2.25), 'Iron' if iron else m,
              bottom=False)
    if iron:
        for zz in (z + 0.95, z + 0.5):
            b.box(x0, -depth, zz - 0.03, x1, -depth + 0.05, zz + 0.03, 'Iron')
        for x in (x0, x1 - 0.05):
            b.box(x, -depth, z + 0.92, x + 0.05, 0.0, z + 0.98, 'Iron')
    else:
        b.box(x0, -depth, z, x1, -depth + 0.06, z + 0.85, 'TimberLight', grid=(0.6, None))
        for x in (x0, x1 - 0.06):
            b.box(x, -depth, z, x + 0.06, 0.0, z + 0.85, 'TimberLight')
        b.box(x0 - 0.2, -depth - 0.3, z + 2.25, x1 + 0.2, 0.0, z + 2.38, m)


def cornice(b, x0, x1, z, proj=0.1, h=0.18, mat='Trim', y0=0.0):
    b.box(x0, y0 - proj, z, x1, y0, z + h, mat)


# ---------------------------------------------------------------------------- perimeter

FRONT = 2.5        # facades stand this far outside the crown line, on the slope
GATE_ZONE = 34.0   # crown length kept free either side of the South Gate vertex
STYLE = {
    #        materials (weights)                          height above plateau, ruin chance
    'S': dict(mats=[('BrickNew', 1.0)], h=(11.0, 14.0), ruin=0.0, lattice=0.25, blind=0.1, balcony=0.05),
    'SW': dict(mats=[('BrickW', 0.6), ('BrickOld', 0.4)], h=(9.5, 13.0), ruin=0.05, lattice=0.75, blind=0.1, balcony=0.2),
    'W': dict(mats=[('BrickW', 0.65), ('BrickOld', 0.25), ('Plaster', 0.1)], h=(8.0, 12.5), ruin=0.04, lattice=0.6,
              blind=0.2, balcony=0.12),
    'N': dict(mats=[('BrickOld', 0.5), ('BrickW', 0.3), ('Mud', 0.2)], h=(6.5, 11.5), ruin=0.25, lattice=0.45, blind=0.15,
              balcony=0.12),
    'E': dict(mats=[('Mud', 0.55), ('BrickOld', 0.35), ('BrickW', 0.1)], h=(4.0, 9.5), ruin=0.5, lattice=0.2, blind=0.1,
              balcony=0.05),
}


def pick(rng, weighted):
    t = rng.random() * sum(w for _, w in weighted)
    for v, w in weighted:
        t -= w
        if t <= 0:
            return v
    return weighted[-1][0]


def crown_units(rng):
    """House plots round the crown: (a, c, side) with a -> c anticlockwise along the facade line."""
    n = len(CROWN)
    gi = min(range(n), key=lambda i: hypot(CROWN[i][0] - GATE_P[0], CROWN[i][1] - GATE_P[1]))
    units = []
    for i in range(n):
        a, c = CROWN[i], CROWN[(i + 1) % n]
        L = hypot(c[0] - a[0], c[1] - a[1])
        if L < 3.0:
            continue
        t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        nrm = (t[1], -t[0])                                   # outward for a CCW ring
        # house widths vary 9-20 m along the crest (brief §4: 10-25 m segments), not an even split of the edge
        ws = []
        while sum(ws) < L - 6.0:
            ws.append(rng.uniform(9.0, 20.0))
        ws = ws or [L]
        cuts = [0.0] + [L * sum(ws[:j]) / sum(ws) for j in range(1, len(ws))] + [L]
        for u0, u1 in zip(cuts, cuts[1:]):
            pa = (a[0] + t[0] * u0 + nrm[0] * FRONT, a[1] + t[1] * u0 + nrm[1] * FRONT)
            pc = (a[0] + t[0] * u1 + nrm[0] * FRONT, a[1] + t[1] * u1 + nrm[1] * FRONT)
            mid = ((pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2)
            # the gate complex (gate-local x -35 ... 47, y -1 ... 28) takes this stretch of the rim; houses run up to it
            gx, gy_ = mid[0] - GATE_P[0], mid[1] - GATE_P[1]
            lx = gx * cos(radians(GATE_ROT)) + gy_ * sin(radians(GATE_ROT))
            ly = -gx * sin(radians(GATE_ROT)) + gy_ * cos(radians(GATE_ROT))
            if -33.0 < lx < 45.0 and -12.0 < ly < 30.0:
                continue
            # the foot of the battered plinth (1 m outside the facade) must stay off baked roads and sidewalks
            clear = min(lane_clear((q[0] + nrm[0] * 1.0, q[1] + nrm[1] * 1.0)) for q in (pa, mid, pc))
            if clear < 0.3:
                sh = min(0.3 - clear, 6.0)
                pa = (pa[0] - nrm[0] * sh, pa[1] - nrm[1] * sh)
                pc = (pc[0] - nrm[0] * sh, pc[1] - nrm[1] * sh)
                mid = ((pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2)
            units.append(dict(a=pa, c=pc, mid=mid, side=side_of(*mid), L=hypot(pc[0] - pa[0], pc[1] - pa[1])))
    return units


def perimeter_house(b, u, rng, lod=False, col=None, prev_h=None):
    """prev_h: the neighbour's height, so every joint shows as a step in the top line (brief §4)."""
    st = STYLE[u['side']]
    L = u['L']
    ang = degrees(atan2(u['c'][1] - u['a'][1], u['c'][0] - u['a'][0]))
    z0 = TOP
    # the plinth runs into the slope: its foot is taken from the ground at the facade line and 1 and 3 m further down
    # the slope (the audit found plinth feet floating up to 2.8 m on the steep east crown)
    Lu = hypot(u['c'][0] - u['a'][0], u['c'][1] - u['a'][1]) or 1.0
    ox_, oy_ = (u['c'][1] - u['a'][1]) / Lu, -(u['c'][0] - u['a'][0]) / Lu
    tz = min(ground(q[0] + ox_ * o, q[1] + oy_ * o) for q in (u['a'], u['c'], u['mid']) for o in (0.0, 1.0, 3.0))
    zb = tz - 3.0
    mat_ = pick(rng, st['mats'])
    ruin = rng.random() < st['ruin']
    H = rng.uniform(*st['h']) * (0.55 if ruin else 1.0)
    if prev_h is not None and abs(H - prev_h) < 0.9:
        H = prev_h + (1.2 if H < sum(st['h']) / 2 else -1.2)
    depth = rng.uniform(6.5, 9.0)
    tint = rng.uniform(0.9, 1.07)
    u.update(H=H, depth=depth, ang=ang, ruin=ruin, zb=zb)
    with b.at(T(u['a'][0], u['a'][1], 0), RZ(ang)):
        # foot of the back wall: on the slope the ground behind a house can lie metres below the plateau level
        zk = min(z0 - 0.6, min(terrain((b.M @ Vector((x_, depth, 0.0))).x, (b.M @ Vector((x_, depth, 0.0))).y) for x_ in (0.0, L / 2, L)) - 1.0)
        # a solid footing under the whole house down into the slope: on the steep east and north crown the ground
        # falls metres below the floor, and the walls above stood on nothing (floating up to 2.8 m)
        b.box(0.0, 0.0, zb, L, depth, z0 + 0.6, mat_, tint=tint * 0.88, bottom=False)
        # battered plinth and the wall above it
        b.add([(0, -0.9, zb), (L, -0.9, zb), (L, 0, z0 + 0.6), (0, 0, z0 + 0.6)], [(0, 1, 2, 3)], mat_, tint=tint * 0.9)
        for x, flip in ((0.0, True), (L, False)):
            tri = [(x, -0.9, zb), (x, 0.0, z0 + 0.6), (x, 0.0, zb)]
            b.add(tri if flip else tri[::-1], [(0, 1, 2)], mat_, tint=tint * 0.85)
        if ruin:
            # broken wall: a few stepped pieces of mud-brick, sometimes a gap
            k = max(2, int(L / 4.5))
            xs = [L * j / k for j in range(k + 1)]
            for j in range(k):
                # broken tops, but no gaps: seen from inside the citadel the rim must stay a closed wall of houses
                hh = H * rng.uniform(0.6, 1.0)
                b.box(xs[j], 0.0, z0 + 0.6, xs[j + 1], 0.85, z0 + hh, mat_, tint=tint, grid=None if lod else (2.6, 1.4))
                if not lod and hh > 4.5 and rng.random() < 0.5:
                    arched_decal(b, (xs[j] + xs[j + 1]) / 2, z0 + hh - 2.6, 0.9, 1.5, hood=None)
            b.box(0, depth - 0.7, zk, L, depth, z0 + H * 0.5, mat_, tint=tint * 0.95, bottom=False)
            return
        zt = z0 + H
        if lod:
            b.box(0, 0, z0 + 0.6, L, depth, zt, mat_, top='Roof', tint=tint, bottom=False)
            return
        storeys = 3 if H > 10.8 else 2
        blind = rng.random() < st['blind'] and L > 10
        # outer wall: gridded brick, optionally a row of tall blind arches low down
        if blind:
            n = max(3, int(L / 3.2))
            bw = L / n
            outl = b.wall(L, 5.0, 0.3, mat_, z0=z0 + 0.6, grid=(2.6, 1.3), tint=tint,
                          windows=[(bw * (j + 0.5), 0.5, bw * 0.72, 2.6, bw * 0.36, 'round') for j in range(n)])
            for o in outl:
                b.fill(o, 0.3, mat_, tint=tint * 0.8)
            b.rect((0, 0, z0 + 5.6), (L, 0, 0), (0, 0, zt - z0 - 5.6), mat_, grid=(2.6, 1.3), tint=tint)
        else:
            b.rect((0, 0, z0 + 0.6), (L, 0, 0), (0, 0, H - 0.6), mat_, grid=(2.6, 1.3), tint=tint)
        # the joint to the neighbour: a dark vertical crack up the facade
        b.add([(0.0, -0.04, z0 + 0.6), (0.12, -0.04, z0 + 0.6), (0.12, -0.04, zt), (0.0, -0.04, zt)], [(0, 1, 2, 3)], 'Shade', tint=0.9)
        # windows: an arched row on the top storey, small square ones below
        top_sill = zt - 3.5
        n_top = max(2, int(L / rng.uniform(2.6, 3.8)))
        margin = 1.3
        for j in range(n_top):
            cx = margin + (L - 2 * margin) * (j + 0.5) / n_top
            if rng.random() < 0.12:
                continue
            arched_decal(b, cx, top_sill, 0.85, 1.55)
        if storeys == 3:
            n_mid = max(2, int(L / rng.uniform(3.0, 4.6)))
            for j in range(n_mid):
                cx = margin + (L - 2 * margin) * (j + 0.5) / n_mid
                if rng.random() < 0.2:
                    continue
                arched_decal(b, cx, zt - 7.0, 0.7, 1.05, kind='rect')
        n_low = max(2, int(L / 2.4))
        for j in range(n_low):
            if rng.random() < 0.45:
                continue
            cx = 0.9 + (L - 1.8) * (j + 0.5) / n_low
            arched_decal(b, cx, zt - (9.6 if storeys == 3 else 6.3), 0.34, 0.4, hood=None, kind='rect')
        # lattice bands, parapet band and cornice
        if rng.random() < st['lattice']:
            lattice(b, 0.5, L - 0.5, zt - 1.55, rows=2)
            if rng.random() < 0.4:
                lattice(b, 0.5, L - 0.5, zt - 4.6, rows=1, size=0.24, pitch=0.6)
        b.add([(0.15, -0.03, zt - 0.6), (L - 0.15, -0.03, zt - 0.6), (L - 0.15, -0.03, zt - 0.28), (0.15, -0.03, zt - 0.28)],
              [(0, 1, 2, 3)], 'Lattice', tint=1.5)
        cornice(b, -0.05, L + 0.05, zt - 0.2, 0.12, 0.2, 'Trim' if mat_ != 'Mud' else mat_)
        # sides, back, roof with a low parapet
        for x, flip in ((0.0, True), (L, False)):
            q = [(x, 0, zb), (x, depth, min(zb + 2.0, zk)), (x, depth, zt), (x, 0, zt)]
            b.add(q if flip else q[::-1], [(0, 1, 2, 3)], mat_, tint=tint * 0.95)
        b.rect((L, depth, zk), (-L, 0, 0), (0, 0, zt - zk), mat_, grid=(3.5, 2.0), tint=tint * 0.97)
        b.add([(0, 0.35, zt - 0.5), (L, 0.35, zt - 0.5), (L, depth - 0.35, zt - 0.5), (0, depth - 0.35, zt - 0.5)],
              [(0, 1, 2, 3)], 'Roof')
        b.add([(0, 0.35, zt - 0.5), (0, 0.35, zt), (L, 0.35, zt), (L, 0.35, zt - 0.5)], [(0, 1, 2, 3)], mat_, tint=tint * 0.8)
        b.add([(0, depth - 0.35, zt), (0, depth - 0.35, zt - 0.5), (L, depth - 0.35, zt - 0.5), (L, depth - 0.35, zt)],
              [(0, 1, 2, 3)], mat_, tint=tint * 0.8)
        b.add([(0, 0, zt), (L, 0, zt), (L, 0.35, zt), (0, 0.35, zt)], [(0, 1, 2, 3)], mat_, tint=tint)
        b.add([(0, depth - 0.35, zt), (L, depth - 0.35, zt), (L, depth, zt), (0, depth, zt)], [(0, 1, 2, 3)], mat_, tint=tint)
        # inner face: door and a couple of windows towards the lane
        with b.at(T(L, depth, 0), RZ(180)):
            arched_decal(b, L * rng.uniform(0.3, 0.7), z0 + 0.15, 1.1, 2.2, hood='Trim')
            for j in range(max(1, int(L / 5))):
                arched_decal(b, 1.5 + (L - 3.0) * (j + 0.5) / max(1, int(L / 5)), z0 + 4.4, 0.8, 1.3)
        # specials
        if u['side'] == 'SW' and rng.random() < 0.6:
            nb = max(3, int(L / 2.6))
            for j in range(nb):
                bx_, bz_, br_ = L * (j + 0.5) / nb, z0 + rng.uniform(3.2, 5.0), rng.uniform(0.95, 1.25)
                buttress(b, bx_, zb + 0.5, bz_, br_)
                u.setdefault('butt', []).append((bx_, bz_, br_))
        if rng.random() < st['balcony'] and L > 9:
            x0 = rng.uniform(1.0, L * 0.35)
            balcony(b, x0, min(L - 1.0, x0 + rng.uniform(5.0, 9.0)), top_sill - 0.25, iron=rng.random() < 0.4)


AHMADI_GAP = (-37.0, 175.0)


def build_perimeter(b, rng, lod=False):
    units = [u for u in crown_units(rng) if seg_dist(AHMADI_GAP, u['a'], u['c']) > 10.0]      # the whole facade, not just its middle, keeps clear of the gate road
    for i, u in enumerate(units):
        perimeter_house(b, u, random.Random(7000 + i), lod, prev_h=units[i - 1].get('H') if i else None)
    return units


# ----------------------------------------------------------------------------- the gate

ZG = float(TOP)     # terrace / passage level at the South Gate
G_TOWER, G_LOGGIA, G_LROOF, G_EAST, G_ATTIC, G_CURT = 17.2, 11.1, 16.4, 18.7, 21.7, 12.8
G_GRID = (2.6, 1.3)


def box_faces(b, x0, y0, x1, y1, z0, z1, mat, grid=None, tint=None, skip='', top=None):
    """Box walls: f = front (-y), r = +x, b = back (+y), l = -x, t = top."""
    if 'f' not in skip:
        b.rect((x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), mat, grid, tint)
    if 'r' not in skip:
        b.rect((x1, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), mat, grid, tint)
    if 'b' not in skip:
        b.rect((x1, y1, z0), (x0 - x1, 0, 0), (0, 0, z1 - z0), mat, grid, tint)
    if 'l' not in skip:
        b.rect((x0, y1, z0), (0, y0 - y1, 0), (0, 0, z1 - z0), mat, grid, tint)
    if 't' not in skip:
        b.rect((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), top or mat, None, tint)


def roof_parapet(b, x0, y0, x1, y1, z, mat, h=0.6, t=0.4, tint=None):
    """Flat roof sunk behind a parapet (walls below must stop at z + h)."""
    b.rect((x0 + t, y0 + t, z), (x1 - x0 - 2 * t, 0, 0), (0, y1 - y0 - 2 * t, 0), 'Roof')
    b.rect((x0 + t, y0 + t, z), (0, y1 - y0 - 2 * t, 0), (0, 0, h), mat, None, 0.85)
    b.rect((x1 - t, y1 - t, z), (0, -(y1 - y0 - 2 * t), 0), (0, 0, h), mat, None, 0.85)
    b.rect((x1 - t, y0 + t, z), (-(x1 - x0 - 2 * t), 0, 0), (0, 0, h), mat, None, 0.85)
    b.rect((x0 + t, y1 - t, z), (x1 - x0 - 2 * t, 0, 0), (0, 0, h), mat, None, 0.85)
    for (ax, ay, bx, by) in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t),
                             (x1 - t, y0 + t, x1, y1 - t)):
        b.rect((ax, ay, z + h), (bx - ax, 0, 0), (0, by - ay, 0), mat, None, tint)


def window_panel(b, x0, y, L, z0, H, t, mat, wins, tint=None, hoods=True, glass='Shade'):
    """Front-facing wall panel with real window openings; wins = (cx, sill, w, h, kind)."""
    with b.at(T(x0, y, 0)):
        ws = []
        for cx, sill, w, h, kind in wins:
            rise = w / 2 if kind == 'round' else 0.0
            ws.append((cx, sill, w, h - rise, rise, 'round' if rise else 'rect'))
        outl = b.wall(L, H, t, mat, z0=z0, windows=ws, grid=G_GRID, tint=tint)
        for o, (cx, sill, w, h, kind) in zip(outl, wins):
            b.fill(o, t * 0.7, glass)
            if hoods and w > 0.6:
                b.box(cx - w / 2 - 0.2, -0.1, z0 + sill + h + 0.12, cx + w / 2 + 0.2, 0.0, z0 + sill + h + 0.27, 'Trim')
                b.box(cx - w / 2 - 0.12, -0.08, z0 + sill - 0.14, cx + w / 2 + 0.12, 0.0, z0 + sill, 'Trim')


def build_gate(b, lod=False):
    m = 'BrickNew'

    def tz(x, y):
        q = b.M @ Vector((x, y, 0.0))
        return terrain(q.x, q.y)
    base_f = min(tz(x, -1.5) for x in range(-34, 48, 4)) - 2.5      # front walls run into the slope
    base = ZG - 1.2

    # ---- curtain walls either side (set back from the tower / block fronts)
    for (x0, x1, yf, top, slits) in ((-35.0, -9.4, 3.5, G_CURT, (-21.5, -19.6, -17.7, -14.8)),
                                      (31.4, 47.0, 2.0, 13.5, (33.4, 35.4, 37.4))):
        if lod:
            box_faces(b, x0, yf, x1, yf + 6.5, base_f, ZG + top, m, top='Roof')
            continue
        b.rect((x0, yf, base_f), (x1 - x0, 0, 0), (0, 0, ZG - base_f), m, G_GRID)
        window_panel(b, x0, yf, x1 - x0, ZG, top, 0.5, m, [(sx - x0, top - 4.4, 0.55, 2.5, 'round') for sx in slits], hoods=False)
        # sides and back go down into the slope like the front: inside the gate the forecourt lies 2-3 m under ZG
        box_faces(b, x0, yf, x1, yf + 6.5, base_f, ZG + top, m, G_GRID, skip='ft')
        roof_parapet(b, x0, yf, x1, yf + 6.5, ZG + top - 0.6, m)
        cornice(b, x0, x1, ZG + top - 0.22, 0.1, 0.22, 'Trim', y0=yf)

    # ---- west tower
    tx0, tx1, ty0, ty1 = -9.4, -2.67, -0.4, 9.0
    b.rect((tx0, ty0, base_f), (tx1 - tx0, 0, 0), (0, 0, ZG - base_f), m, G_GRID)
    if lod:
        box_faces(b, tx0, ty0, tx1, ty1, ZG, ZG + G_TOWER, m, top='Roof')
    else:
        window_panel(b, tx0, ty0, tx1 - tx0, ZG, G_TOWER, 0.45, m,
                     [(3.4, 12.0, 1.0, 2.0, 'round'), (2.0, 8.4, 0.55, 0.85, 'rect'), (4.75, 8.4, 0.55, 0.85, 'rect')])
        box_faces(b, tx0, ty0, tx1, ty1, base_f, ZG + G_TOWER, m, G_GRID, skip='ft')
        roof_parapet(b, tx0, ty0, tx1, ty1, ZG + G_TOWER - 0.6, m)
        cornice(b, tx0 - 0.05, tx1 + 0.05, ZG + G_TOWER - 0.25, 0.1, 0.25, 'Trim', y0=ty0)

    # ---- gate bay: recessed wall with the pointed arch, frame mouldings
    gy = 1.2
    with b.at(T(-2.67, gy, 0)):
        Lb = 6.4          # runs on behind the bastion so no gap shows beside it
        if lod:
            outl = b.wall(Lb, G_LOGGIA, 1.6, m, z0=ZG, openings=[(2.67, 4.2, 4.9, 2.7, 'four')], n=4)
        else:
            outl = b.wall(Lb, G_LOGGIA, 1.6, m, z0=ZG, openings=[(2.67, 4.2, 4.9, 2.7, 'four')], grid=G_GRID, n=10,
                          reveal_tint=0.78)
            b.frame(outl[0][2:], -0.06, 0.2, 0.1, 'Trim', closed=False)
            b.frame([(5.12, ZG), (5.12, ZG + 8.35), (0.15, ZG + 8.35), (0.15, ZG)], -0.05, 0.16, 0.08, 'Trim', closed=False)
        b.rect((0, 0, base_f), (0.53, 0, 0), (0, 0, ZG - base_f), m)
        b.rect((4.77, 0, base_f), (Lb - 4.77, 0, 0), (0, 0, ZG - base_f), m)

    # ---- east block: lower storeys with the rounded bastion, upper storey, attic
    ex0, ex1, ey0, ey1 = 2.6, 31.4, -1.0, 16.0
    bcx, bcy, br = 7.8, 4.2, 5.2
    zs = [base_f + (ZG + G_LOGGIA - base_f) * k / 12 for k in range(13)]
    with b.at(T(bcx, bcy, 0)):
        b.lathe([(br, z) for z in zs], 6 if lod else 12, m, smooth=True, arc=(180, 270))
    b.rect((ex0, ey1, base), (0, bcy - ey1, 0), (0, 0, ZG + G_LOGGIA - base), m, None if lod else G_GRID)
    b.rect((bcx, ey0, base_f), (ex1 - bcx, 0, 0), (0, 0, ZG - base_f), m, None if lod else G_GRID)
    if lod:
        b.rect((bcx, ey0, ZG), (ex1 - bcx, 0, 0), (0, 0, G_EAST), m)
    else:
        wins = [(1.75 + 3.9 * k, 7.8, 0.9, 1.3, 'rect') for k in range(6)]
        wins += [(1.4 + 2.25 * k, 5.9, 0.32, 0.5, 'rect') for k in range(10)]
        window_panel(b, bcx, ey0, ex1 - bcx, ZG, G_LOGGIA, 0.5, m, wins)
        window_panel(b, 7.85, ey0, ex1 - 7.85, ZG + G_LOGGIA, G_EAST - G_LOGGIA, 0.5, m,
                     [(1.65 + 3.15 * k, 1.6, 1.1, 2.0, 'round') for k in range(7)])
        cornice(b, 7.85, ex1, ZG + G_LOGGIA - 0.1, 0.08, 0.16, 'Trim', y0=ey0)
        cornice(b, 7.8, ex1 + 0.05, ZG + G_EAST - 0.25, 0.1, 0.25, 'Trim', y0=ey0)
    box_faces(b, ex0, ey0, ex1, ey1, base_f, ZG + G_LOGGIA, m, None if lod else G_GRID, skip='flt')
    box_faces(b, 7.85, ey0, ex1, ey1, ZG + G_LOGGIA, ZG + G_EAST, m, None if lod else G_GRID, skip='ft')
    ax0 = 23.9
    box_faces(b, ax0, ey0, ex1, 9.0, ZG + G_EAST - 0.6, ZG + G_ATTIC, m, None if lod else G_GRID, skip='t')
    if lod:
        b.rect((7.85, ey0, ZG + G_EAST), (ex1 - 7.85, 0, 0), (0, ey1 - ey0, 0), 'Roof')
        b.rect((ax0, ey0, ZG + G_ATTIC), (ex1 - ax0, 0, 0), (0, 9.0 - ey0, 0), 'Roof')
    else:
        roof_parapet(b, 7.85, ey0, ex1, ey1, ZG + G_EAST - 0.6, m)
        roof_parapet(b, ax0, ey0, ex1, 9.0, ZG + G_ATTIC - 0.6, m)
        for sx in (4.4, 6.0):          # slits in the bastion
            a = radians(205 + (sx - 4.4) * 22)
            with b.at(T(bcx + (br + 0.03) * cos(a), bcy + (br + 0.03) * sin(a), 0), RZ(degrees(a) + 90)):
                arched_decal(b, 0, ZG + 6.0, 0.32, 0.5, y=0.0, hood=None, kind='rect')

    # ---- loggia over the gate bay and the bastion
    lz = ZG + G_LOGGIA
    arc = [(bcx + (br + 0.3) * cos(radians(a)), bcy + (br + 0.3) * sin(radians(a))) for a in range(180, 271, 15)]
    edge = [(-2.67, gy - 0.3), (2.3, gy - 0.3)] + arc[1:] + [(7.85, ey0 - 0.3)]
    floor = edge + [(7.85, 5.0), (-2.67, 5.0)]
    b.prism(floor, lz - 0.28, lz, 'Trim', bottom=True)
    back_y = 5.0
    if lod:
        b.rect((-2.67, back_y, lz), (10.52, 0, 0), (0, 0, G_LROOF - G_LOGGIA), 'Shade')
    else:
        window_panel(b, -2.67, back_y, 10.52, lz, G_LROOF - G_LOGGIA, 0.3, m,
                     [(1.9, 0.05, 1.3, 2.6, 'round'), (5.26, 0.05, 1.3, 2.6, 'round'), (8.6, 0.05, 1.3, 2.6, 'round')], hoods=False)
        # iron rail along the edge
        for i in range(len(edge) - 1):
            p0, p1 = edge[i], edge[i + 1]
            n = max(1, int(hypot(p1[0] - p0[0], p1[1] - p0[1]) / 0.55))
            for k in range(n):
                x = p0[0] + (p1[0] - p0[0]) * k / n
                y = p0[1] + (p1[1] - p0[1]) * k / n
                b.box(x - 0.02, y - 0.02, lz, x + 0.02, y + 0.02, lz + 1.0, 'Iron', bottom=False)
            b.bar((p0[0], p0[1], lz + 1.0), (p1[0], p1[1], lz + 1.0), 0.06, 'Iron')
        # timber posts with brackets, beamed roof with rafter ends
        for px, py in ((-2.35, 1.2), (0.6, 1.2), (3.4, 0.85), (6.1, -0.55)):
            b.box(px - 0.11, py - 0.11, lz, px + 0.11, py + 0.11, ZG + G_LROOF - 0.35, 'Timber', bottom=False)
            b.box(px - 0.2, py - 0.2, ZG + G_LROOF - 0.6, px + 0.2, py + 0.2, ZG + G_LROOF - 0.35, 'Timber')
        for k in range(20):
            x = -2.55 + 10.3 * k / 19
            b.box(x - 0.06, -2.0, ZG + G_LROOF - 0.22, x + 0.06, back_y, ZG + G_LROOF, 'Timber')
    b.box(-2.67, -2.15, ZG + G_LROOF, 7.85, back_y, ZG + G_LROOF + 0.2, 'TimberLight')
    b.rect((-2.67, back_y, ZG + G_LROOF + 0.2), (10.52, 0, 0), (0, 0, 0.7), m)

    # ---- west range and rear wing closing the passage, tunnel roof
    box_faces(b, -9.4, 9.0, -2.1, 20.0, base, ZG + 11.0, m, None if lod else G_GRID, skip='f', top='Roof')
    # the rear wing is two pieces: between them, behind the east block, lies the open-air theatre (interior photos i04, i05)
    box_faces(b, 2.1, 16.0, 5.5, 20.0, base, ZG + 9.5, m, None if lod else G_GRID, top='Roof', skip='l')
    box_faces(b, 23.0, 16.0, 31.4, 27.6, base, ZG + 9.5, m, None if lod else G_GRID, top='Roof')
    b.rect((-2.1, gy + 1.6, ZG + 9.0), (4.2, 0, 0), (0, 20.0 - gy - 1.6, 0), 'Roof')
    if not lod:
        with b.at(T(31.4, 27.6, 0), RZ(180)):
            for k in range(2):
                arched_decal(b, 2.2 + 4.0 * k, ZG + 5.2, 0.9, 1.5)
                arched_decal(b, 2.2 + 4.0 * k, ZG + 1.2, 0.9, 1.5)
        with b.at(T(23.0, 27.6, 0), RZ(-90)):                    # the block's face to the theatre: an arched timber door, lanterns
            arched_decal(b, 5.8, ZG + 0.1, 1.5, 2.6, mat='Timber', hood='Trim')
            for k in range(3):
                arched_decal(b, 2.4 + 3.4 * k, ZG + 5.0, 0.9, 1.5)
            for sx in (4.3, 7.3):
                b.box(sx - 0.11, -0.46, ZG + 2.7, sx + 0.11, -0.24, ZG + 3.05, 'Lamp')
    theatre(b, None, lod)

    # ---- the vaulted passage
    y0t, y1t = gy + 1.6, 20.0
    curve = [(x, ZG + 4.9 + z) for x, z in arch_curve(4.2, 2.7, 4 if lod else 10, 'four')]
    axis = lambda y: (0.0, y, ZG + 3.0)
    Lt = y1t - y0t
    if lod:
        for sx in (-1, 1):
            b.face_to([(2.1 * sx, y0t, base), (2.1 * sx, y1t, base), (2.1 * sx, y1t, ZG + 4.9), (2.1 * sx, y0t, ZG + 4.9)], m,
                      axis((y0t + y1t) / 2), tint=0.8)
        for (xa, za), (xb, zb) in zip(curve, curve[1:]):
            b.face_to([(xa, y0t, za), (xb, y0t, zb), (xb, y1t, zb), (xa, y1t, za)], m, axis((y0t + y1t) / 2), tint=0.7)
    else:
        nb = 6
        bay = Lt / nb
        for sx, rot, ox, oy in ((-1, 90, -2.1, y0t), (1, -90, 2.1, y1t)):
            with b.at(T(ox, oy, 0), RZ(rot)):
                outl = b.wall(Lt, 4.9 + 1.2, 0.35, m, z0=base, grid=G_GRID, tint=0.92,
                              windows=[(bay * (k + 0.5), 1.8, 1.5, 2.2, 0.75, 'pointed') for k in range(nb)])
                for o in outl:
                    b.fill(o, 0.35, m, tint=0.72)
                for k in range(nb + 1):
                    xx = min(max(bay * k, 0.2), Lt - 0.2)
                    b.box(xx - 0.2, -0.22, base, xx + 0.2, 0.0, ZG + 4.9, m, tint=0.95, bottom=False)
                for k in range(0, nb, 2):
                    xx = bay * (k + 1)
                    b.box(xx - 0.09, -0.34, ZG + 3.4, xx + 0.09, -0.22, ZG + 3.75, 'Lamp')
        inner = [(x * 0.895, ZG + 4.9 + (z - ZG - 4.9) * 0.92) for x, z in curve]
        for k in range(nb):
            ya, yb = y0t + bay * k, y0t + bay * (k + 1)
            for (xa, za), (xb, zb) in zip(curve, curve[1:]):
                b.face_to([(xa, ya, za), (xb, ya, zb), (xb, yb, zb), (xa, yb, za)], m, axis((ya + yb) / 2), tint=0.82)
        for k in range(nb + 1):
            yc = min(max(y0t + bay * k, y0t + 0.2), y1t - 0.2)
            for (xa, za), (xb, zb), (ua, wa), (ub, wb) in zip(inner, inner[1:], curve, curve[1:]):
                b.face_to([(xa, yc - 0.2, za), (xb, yc - 0.2, zb), (xb, yc + 0.2, zb), (xa, yc + 0.2, za)], m, axis(yc), tint=0.95)
                # rib sides one-sided, facing out along the passage: back-to-back pairs z-fight
                for dy in (-0.2, 0.2):
                    if (k == 0 and dy < 0) or (k == nb and dy > 0):
                        continue                    # the end ribs lie against the gate bay / gatehouse walls
                    b.face_to([(xa, yc + dy, za), (xb, yc + dy, zb), (ub, yc + dy, wb), (ua, yc + dy, wa)], m,
                              (0.0, yc + dy * 20, ZG + 4.0), tint=0.85)

    # ---- paved floor through the passage, a few cm above the baked ground
    ys = [-2.5 + 3.0 * k for k in range(12)]
    for ya, yb in zip(ys, ys[1:]):
        hw = 2.1 if ya > 1.0 else 2.6
        za = max(tz(o_, ya) for o_ in (-hw, -hw / 2, 0, hw / 2, hw)) + 0.12
        zb = max(tz(o_, yb) for o_ in (-hw, -hw / 2, 0, hw / 2, hw)) + 0.12
        b.add([(-hw, ya, za), (hw, ya, za), (hw, yb, zb), (-hw, yb, zb)], [(0, 1, 2, 3)], 'Paving')
        solid_face(b, [(-hw, ya, za), (hw, ya, za), (hw, yb, zb), (-hw, yb, zb)])       # walked on, not the ground under it
        b.add([(-hw, ya, za - 0.6), (-hw, ya, za), (-hw, yb, zb), (-hw, yb, zb - 0.6)], [(3, 2, 1, 0)], 'Paving')
        b.add([(hw, ya, za - 0.6), (hw, ya, za), (hw, yb, zb), (hw, yb, zb - 0.6)], [(0, 1, 2, 3)], 'Paving')
    b.add([(-2.6, ys[0], tz(0, ys[0]) - 0.5), (2.6, ys[0], tz(0, ys[0]) - 0.5), (2.6, ys[0], tz(0, ys[0]) + 0.09), (-2.6, ys[0], tz(0, ys[0]) + 0.09)],
          [(0, 1, 2, 3)], 'Paving')
    b.add([(-2.1, ys[-1], tz(0, ys[-1]) - 0.5), (2.1, ys[-1], tz(0, ys[-1]) - 0.5), (2.1, ys[-1], tz(0, ys[-1]) + 0.09), (-2.1, ys[-1], tz(0, ys[-1]) + 0.09)],
          [(3, 2, 1, 0)], 'Paving')

    # ---- inner gatehouse closing the north end
    ix0, ix1, iy0, iy1, ih = -5.5, 5.5, 20.0, 27.6, 11.0
    with b.at(T(ix1, iy1, 0), RZ(180)):
        Li = ix1 - ix0
        if lod:
            b.wall(Li, ih, 1.2, m, z0=ZG, openings=[(Li / 2, 4.2, 4.6, 2.6, 'four')], n=4)
        else:
            outl = b.wall(Li, ih, 1.2, m, z0=ZG, openings=[(Li / 2, 4.2, 4.6, 2.6, 'four')], grid=G_GRID, n=10,
                          windows=[(Li / 2, 7.9, 3.0, 2.2, 0.0, 'rect'), (1.6, 8.2, 0.7, 0.85, 0.35, 'round'),
                                   (Li - 1.6, 8.2, 0.7, 0.85, 0.35, 'round')])
            b.frame(outl[0][2:], -0.06, 0.2, 0.1, 'Trim', closed=False)
            for o in outl[1:]:
                b.fill(o, 0.9, 'Shade')
            b.box(Li / 2 - 1.5, 0.02, ZG + 7.9, Li / 2 + 1.5, 0.1, ZG + 8.0, 'Timber')
            for k in range(7):
                xx = Li / 2 - 1.45 + 2.9 * k / 6
                b.box(xx - 0.02, 0.03, ZG + 7.9, xx + 0.02, 0.07, ZG + 8.85, 'Iron', bottom=False)
            b.box(Li / 2 - 1.5, 0.02, ZG + 8.82, Li / 2 + 1.5, 0.08, ZG + 8.88, 'Iron')
            cornice(b, -0.05, Li + 0.05, ZG + ih - 0.25, 0.1, 0.25, 'Trim')
        b.rect((0, 0, base), ((Li - 4.2) / 2, 0, 0), (0, 0, ZG - base), m)
        b.rect(((Li + 4.2) / 2, 0, base), ((Li - 4.2) / 2, 0, 0), (0, 0, ZG - base), m)
    box_faces(b, ix0, iy0, ix1, iy1, base, ZG + ih, m, None if lod else G_GRID, skip='fb', top='Roof')
    # its south face, where the tunnel enters: open over the passage, so the flag shows through the inner arch (photo i03)
    b.rect((ix0, iy0, base), (-2.1 - ix0, 0, 0), (0, 0, ZG + ih - base), m, None if lod else G_GRID)
    b.rect((2.1, iy0, base), (ix1 - 2.1, 0, 0), (0, 0, ZG + ih - base), m, None if lod else G_GRID)
    b.rect((-2.1, iy0, ZG + 7.2), (4.2, 0, 0), (0, 0, ih - 7.2), m, None if lod else G_GRID)
    # reveal walls of the exit passage inside the gatehouse
    for sx in (-1, 1):
        b.face_to([(2.1 * sx, iy0, base), (2.1 * sx, iy1 - 1.2, base), (2.1 * sx, iy1 - 1.2, ZG + 4.6), (2.1 * sx, iy0, ZG + 4.6)], m,
                  (0, 24, ZG + 2), tint=0.8)
    cv = [(x, ZG + 4.6 + z) for x, z in arch_curve(4.2, 2.6, 4 if lod else 10, 'four')]
    for (xa, za), (xb, zb) in zip(cv, cv[1:]):
        b.face_to([(xa, iy0, za), (xb, iy0, zb), (xb, iy1 - 1.2, zb), (xa, iy1 - 1.2, za)], m, (0, 24, ZG + 2), tint=0.75)
    # spandrel wall above the tunnel mouth inside the gatehouse (south face of the vault change)
    return dict(base=base_f)


def build_gate_collider(c):
    base = ZG - 12.0
    for (x0, y0, x1, y1, top) in ((-35.0, 3.5, -9.4, 10.0, G_CURT), (31.4, 2.0, 47.0, 8.5, 13.5), (-9.4, -0.4, -2.67, 9.0, G_TOWER),
                                   (-9.4, 9.0, -2.1, 20.0, 11.0), (2.1, 16.0, 5.5, 20.0, 9.5), (23.0, 16.0, 31.4, 27.6, 9.5), (7.8, -1.0, 31.4, 16.0, G_EAST),
                                   (2.6, 4.2, 7.8, 16.0, G_LOGGIA), (-5.5, 20.0, -2.1, 27.6, 11.0), (2.1, 20.0, 5.5, 27.6, 11.0),
                                   (-2.67, 1.2, -2.1, 2.8, G_LOGGIA), (2.1, 1.2, 2.6, 2.8, G_LOGGIA)):
        c.box(x0, y0, base, x1, y1, ZG + top, None)
    with c.at(T(7.8, 4.2, 0)):
        c.lathe([(5.2, base), (5.2, ZG + G_LOGGIA)], 8, None, smooth=False, arc=(180, 270))
    for sx in (-1, 1):
        c.box(2.1 * sx - 0.15, 2.8, base, 2.1 * sx + 0.15, 20.0, ZG + 5.0, None)
    theatre(None, c)


THEATRE = (8.5, 29.5)       # gate-local: the stage; the tiers fan out to the south-east, up against the east block


def theatre(b, c=None, lod=False):
    """Open-air theatre behind the east block of the gate (gate-local frame): a low stage, five curved tiers of
    concrete with timber benches (risers 0.36 m, so the player can climb them), a curved brick wall with blind arches
    behind the top tier."""
    cx, cy = THEATRE
    a0, a1 = radians(-88.0), radians(-2.0)
    seg = 5 if lod else 14

    def sector(r0, r1):
        inner = [(cx + r0 * cos(a0 + (a1 - a0) * k / seg), cy + r0 * sin(a0 + (a1 - a0) * k / seg)) for k in range(seg + 1)]
        outer = [(cx + r1 * cos(a0 + (a1 - a0) * k / seg), cy + r1 * sin(a0 + (a1 - a0) * k / seg)) for k in range(seg + 1)]
        return outer + inner[::-1]
    # heights from the ground it stands on; every rise is 0.3 m or less, so the player walks up from the forecourt
    M_ = (b if b is not None else c).M
    zt = max(ground((M_ @ Vector((cx + r_ * cos(a_), cy + r_ * sin(a_), 0.0))).x, (M_ @ Vector((cx + r_ * cos(a_), cy + r_ * sin(a_), 0.0))).y)
             for r_ in (0.5, 4.0, 8.0, 12.0) for a_ in (a0, (a0 + a1) / 2, a1)) - 0.1
    tiers = [(0.0, 4.2, 0.2)] + [(4.2 + 1.7 * i, 5.9 + 1.7 * i, 0.2 + 0.3 * (i + 1)) for i in range(5)]
    am = (a0 + a1) / 2                                         # the aisle: straight up the middle, in half steps

    def arc(r0, r1, b0, b1):
        k = max(1, int(seg * (b1 - b0) / (a1 - a0)))
        inner = [(cx + r0 * cos(b0 + (b1 - b0) * j / k), cy + r0 * sin(b0 + (b1 - b0) * j / k)) for j in range(k + 1)]
        outer = [(cx + r1 * cos(b0 + (b1 - b0) * j / k), cy + r1 * sin(b0 + (b1 - b0) * j / k)) for j in range(k + 1)]
        return outer + inner[::-1]
    prev = 0.0
    for r0, r1, h in tiers:
        poly = sector(max(r0, 0.05), r1)
        if c is not None:
            c.prism(poly, ZG - 0.6, zt + h, None)
        if b is not None:
            b.prism(poly, ZG - 0.6, zt + h, 'Paving', top='Paving')
        if r0 > 1.0:
            da = 0.75 / ((r0 + r1) / 2)                        # half the aisle's width, as an angle
            # a half step in front of the tier's riser (on the tier below), in the aisle
            hs = arc(r0 - 0.8, r0, am - da, am + da)
            for bb in (b, c):
                if bb is not None:
                    bb.prism(hs, zt + prev, zt + (prev + h) / 2, None if bb is c else 'Paving', top=None if bb is c else 'Paving')
            # the plank bench along the back of the tier, either side of the aisle: solid, so nobody walks through it
            for b0, b1 in ((a0, am - da), (am + da, a1)):
                bench = arc(r1 - 0.55, r1 - 0.2, b0, b1)
                if c is not None:
                    c.prism(bench, zt + h, zt + h + 0.42, None)
                if b is not None and not lod:
                    b.prism(bench, zt + h, zt + h + 0.42, 'TimberLight')
        prev = h
    r_w, h_w = 12.7, 0.3 * 5 + 0.2 + 4.6
    wall = sector(r_w, r_w + 0.5)
    if c is not None:
        c.prism(wall, ZG - 0.6, zt + h_w, None)
    if b is None:
        return
    b.prism(wall, ZG - 0.6, zt + h_w, 'BrickNew', top='Trim', grid=None if lod else (2.0, 1.1))
    if not lod:
        n = 7
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            # a frame on the wall's inner face, looking at the stage
            with b.at(T(cx + r_w * cos(a), cy + r_w * sin(a), 0), RZ(degrees(a) + 90.0)):
                arched_decal(b, 0.0, zt + 0.3 * 5 + 1.1, 1.3, 2.6, y=-0.05, mat='BrickDark', hood='Trim')


# ------------------------------------------------------------------- main street buildings

def named(key):
    table = {'mosque': 'مزگەوتی قەلای هەرکی', 'hammam': 'گەرماوی قەڵا', 'ahmadi': 'دەروازەی ئەحمەدیە',
             'gate': 'دەروازەی گەورە'}
    return next(h for h in HOUSES if h['name'] == table[key])


def centroid(ring):
    return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))


def pull_in(rr, clear=0.3, steps=(0.93, 0.86, 0.78, 0.7, 0.55)):
    """Shrink an outline towards its centre until no vertex / edge midpoint stands in a lane corridor.
    Returns None if it never clears."""
    c = centroid(rr)

    def worst(r2):
        pr = list(r2) + [((r2[i][0] + r2[(i + 1) % len(r2)][0]) / 2, (r2[i][1] + r2[(i + 1) % len(r2)][1]) / 2) for i in range(len(r2))]
        return min(lane_clear(q) for q in pr)
    if worst(rr) >= clear:
        return rr
    for f in steps:
        r2 = [(c[0] + (x - c[0]) * f, c[1] + (y - c[1]) * f) for x, y in rr]
        if worst(r2) >= clear:
            return r2
    return None


def build_minaret(b, z0, lod=False):
    """Mulla Effendi minaret: brick base, shaft clad in turquoise / yellow glazed tile, balcony, lantern."""
    seg = 8 if lod else 16
    r = 1.25
    b.lathe([(1.55, z0 - 1.0), (1.55, z0 + 2.2), (1.42, z0 + 2.5), (1.3, z0 + 2.8)], seg, 'MosqueWall', smooth=True)
    rows = 6 if lod else 26
    h_shaft = 13.0
    prof = [(r - 0.12 * k / rows, z0 + 2.8 + h_shaft * k / rows) for k in range(rows + 1)]

    def tile(i, k):
        if lod:
            return 'TileTurq' if i % 2 else 'TileYellow'
        if i % 13 == 0:
            return 'TileBlue'
        return 'TileTurq' if ((k + i) % 4 == 0 or (k - i) % 4 == 0) else 'TileYellow'
    b.tiled_lathe(prof, seg, tile)
    zb = z0 + 2.8 + h_shaft
    # corbelled balcony
    b.lathe([(1.13, zb), (1.3, zb + 0.35), (1.55, zb + 0.75), (1.85, zb + 1.1), (1.85, zb + 1.25), (1.13, zb + 1.25)], seg,
            'TileYellow', smooth=False)
    if not lod:
        for k in range(16):
            a = 2 * pi * k / 16
            b.box(1.8 * cos(a) - 0.025, 1.8 * sin(a) - 0.025, zb + 1.25, 1.8 * cos(a) + 0.025, 1.8 * sin(a) + 0.025, zb + 2.2,
                  'TileTurq', bottom=False)
        b.lathe([(1.84, zb + 2.15), (1.84, zb + 2.25), (1.76, zb + 2.25), (1.76, zb + 2.15)], 16, 'TileTurq', smooth=False)
    # upper shaft, open lantern, cap
    prof2 = [(0.98, zb + 1.25 + 4.2 * k / (2 if lod else 8)) for k in range((2 if lod else 8) + 1)]
    b.tiled_lathe(prof2, seg, lambda i, k: 'TileYellow' if (i + k) % 2 else 'TileTurq')
    zl = zb + 5.45
    b.lathe([(0.98, zl), (1.12, zl + 0.2), (1.12, zl + 0.35), (0.9, zl + 0.35)], seg, 'TileBlue', smooth=False)
    for k in range(8):
        a = 2 * pi * k / 8
        b.cyl(0.8 * cos(a), 0.8 * sin(a), zl + 0.35, 0.09, 1.5, 'TileYellow', seg=5, caps=False)
    b.lathe([(0.95, zl + 1.85), (1.05, zl + 2.0), (0.95, zl + 2.2), (0.8, zl + 2.7), (0.5, zl + 3.15), (0.12, zl + 3.45),
             (0.05, zl + 4.1), (0.0, zl + 4.2)], seg, 'TileTurq', smooth=True)
    b.cyl(0, 0, zl + 0.35, 0.3, 1.5, 'MosqueWall', seg=6)


def build_mosque(b, lod=False):
    ring = named('mosque')['ring']
    cx, cy = centroid(ring)
    z0 = plateau(cx, cy)
    m = 'MosqueWall'
    # enclosure / prayer hall block from the OSM ring (kept off the baked lane on its east side)
    rr = pull_in(ccw(ring)) or ccw(ring)
    H = 7.6
    b.prism(rr, z0 - 0.8, z0 + H, m, top='Roof', grid=None if lod else (2.8, 1.3))
    if not lod:
        for i in range(len(rr)):
            a, c = rr[i], rr[(i + 1) % len(rr)]
            L = hypot(c[0] - a[0], c[1] - a[1])
            if L < 6:
                continue
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(c[1] - a[1], c[0] - a[0])))):
                n = max(1, int(L / 4.2))
                for k in range(n):
                    cxw = L * (k + 0.5) / n
                    arched_decal(b, cxw, z0 + 3.4, 1.0, 2.2, mat='TileTurq', hood='Trim')
                    arched_decal(b, cxw, z0 + 1.0, 0.8, 1.1, kind='rect')
                lattice(b, 0.6, L - 0.6, z0 + H - 1.3, rows=2, size=0.28)
                cornice(b, 0, L, z0 + H - 0.2, 0.1, 0.2, 'Trim')
    # white main dome on a low drum, and a smaller one
    for (dx, dy, r, hh) in ((33.2, 22.0, 4.6, 4.4), (24.5, 30.5, 2.6, 2.4)):
        with b.at(T(dx, dy, z0 + H)):
            b.lathe([(r + 0.25, 0.0), (r + 0.25, 1.1), (r, 1.1)], 8 if lod else 16, m, smooth=False)
            with b.at(T(0, 0, 1.1)):
                b.lathe(dome_prof(r, hh, 'pointed' if hh > r else 'hemi', 5 if lod else 10), 10 if lod else 24, 'DomeWhite')
                b.lathe([(0.12, hh - 0.05), (0.06, hh + 0.5), (0.16, hh + 0.75), (0.03, hh + 1.2), (0.0, hh + 1.3)], 6,
                        'TileYellow')
    with b.at(T(17.3, 13.6, 0)):
        build_minaret(b, z0, lod)
    return [rr]


def build_hammam(b, lod=False):
    ring = ccw(named('hammam')['ring'])
    ring = pull_in(ring) or ring
    cx, cy = centroid(ring)
    z0 = plateau(cx, cy)
    b.prism(ring, z0 - 0.8, z0 + 3.4, 'OchreWall', top='Ochre', grid=None if lod else (3.0, 1.7))
    # 2025 restoration (i40): the main dome is smooth cream plaster on a white cubic base, the small domes plastered too
    with b.at(T(5.0, 17.5, z0 + 3.4)):
        b.box(-4.9, -4.9, 0.0, 4.9, 4.9, 2.3, 'DomeWhite', bottom=False)
    for (dx, dy, r, hh, drum) in ((5.0, 17.5, 4.5, 3.0, 2.3), (11.5, 20.5, 2.2, 1.5, 1.0), (0.5, 21.5, 2.0, 1.4, 1.0),
                                   (5.5, 10.5, 1.9, 1.3, 0.9)):
        with b.at(T(dx, dy, z0 + 3.4)):
            if r < 4:
                b.lathe([(r + 0.2, 0.0), (r + 0.2, drum), (r, drum)], 8, 'OchreWall', smooth=False, rot=pi / 8)
            with b.at(T(0, 0, drum)):
                b.lathe(dome_prof(r, hh, 'hemi', 4 if lod else 8), 10 if lod else 24, 'Plaster')
                if not lod:
                    for k in range(6):
                        a = 2 * pi * k / 6
                        b.cyl(r * 0.55 * cos(a), r * 0.55 * sin(a), hh * 0.78, 0.16, 0.14, 'GlassDark', seg=6)
    if not lod:
        a, c = ring[0], ring[1]
        with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(c[1] - a[1], c[0] - a[0])))):
            arched_decal(b, 3.0, z0 + 0.1, 1.1, 2.1, hood='Trim')
    return [ring]


def build_ahmadi(b, lod=False):
    """North (Ahmadi) Gate: a brick screen wall with one round arch over the lane."""
    cxa, cya = centroid(named('ahmadi')['ring'])
    ax = (-0.305, 0.952)
    rot = degrees(atan2(-ax[0], ax[1]))
    z0 = plateau(cxa, cya)
    m = 'BrickDark'
    with b.at(T(cxa, cya, 0), RZ(rot)):
        W, D, H = 11.4, 4.4, 9.2
        for yf, rz, ox in ((-D / 2, 0, -W / 2), (D / 2, 180, W / 2)):
            with b.at(T(ox, yf, 0), RZ(rz)):
                outl = b.wall(W, H, D / 2, m, z0=z0 - 0.6, openings=[(W / 2, 6.6, 3.1 + 0.6, 3.3, 'round')], grid=None if lod else (2.4, 1.2),
                              n=4 if lod else 10)
                if not lod:
                    b.frame(outl[0][2:], -0.06, 0.25, 0.1, 'Trim', closed=False)
                    b.frame([(W / 2 + 4.1, z0), (W / 2 + 4.1, z0 + 7.6), (W / 2 - 4.1, z0 + 7.6), (W / 2 - 4.1, z0)], -0.05, 0.14,
                            0.08, 'Trim', closed=False)
                    for sx in (0.75, W - 0.75):
                        arched_decal(b, sx, z0 + 2.0, 0.7, 3.4, mat=m, tint=0.8, hood=None)
                    cornice(b, -0.05, W + 0.05, z0 + H - 0.85, 0.1, 0.25, 'Trim')
        b.rect((-W / 2, -D / 2, z0 + H - 0.6), (W, 0, 0), (0, D, 0), 'Roof')
        b.face_to([(-W / 2, -D / 2, z0 - 0.6), (-W / 2, D / 2, z0 - 0.6), (-W / 2, D / 2, z0 + H - 0.6), (-W / 2, -D / 2, z0 + H - 0.6)],
                  m, (-W, 0, z0))
        b.face_to([(W / 2, -D / 2, z0 - 0.6), (W / 2, D / 2, z0 - 0.6), (W / 2, D / 2, z0 + H - 0.6), (W / 2, -D / 2, z0 + H - 0.6)],
                  m, (W, 0, z0))
    return dict(c=(cxa, cya), rot=rot, w=11.4, d=4.4)


def build_flag(b, z0, lod=False):
    """Giant flagpole with the Kurdistan flag: red / white / green, golden 21-ray sun in the centre."""
    b.cyl(0, 0, z0 - 0.6, 1.9, 0.95, 'Paving', seg=8 if lod else 20)          # round base ring (6 m in reality; the baked loop leaves 4.4)
    b.cbox(0, 0, z0 + 0.35, 1.6, 1.6, 1.15, 'Trim')
    kurdistan_flag(b, z0 + 1.5, pole_h=36.5, fw=13.5, fh=9.0, lod=lod, base=0.2)


def build_statue(b, z0, zlo=None):
    """Seated scholar (Ibn al-Mustawfi) with turban and open book on a brick pedestal, facing -Y; zlo = lowest ground under it."""
    zb = min(z0 - 1.5, (z0 if zlo is None else zlo) - 0.4)
    b.cbox(0, 0, zb, 3.4, 3.2, z0 + 0.4 - zb, 'BrickNew', grid=(None, 0.6))
    b.cbox(0, 0, z0 + 0.4, 3.0, 2.8, 1.6, 'BrickNew', grid=(None, 0.55))
    b.cbox(0, 0, z0 + 2.0, 3.2, 3.0, 0.2, 'Trim')
    solid_box(b, -1.7, -1.6, zb, 1.7, 1.6, z0 + 2.2)
    m = 'StatueStone'
    zs = z0 + 2.2

    def ell(rx, ry, z, cy=0.0, seg=12):
        return [(rx * cos(2 * pi * k / seg), cy + ry * sin(2 * pi * k / seg), zs + z) for k in range(seg)]
    b.loft([ell(1.25, 1.1, 0.0, -0.1), ell(1.2, 1.05, 0.9, -0.1), ell(1.0, 0.8, 1.5, 0.15)], m, smooth=True, cap0=True)   # robe / lap
    b.loft([ell(0.95, 0.7, 1.4, 0.2), ell(0.9, 0.62, 2.3, 0.25), ell(1.0, 0.6, 2.9, 0.25), ell(0.6, 0.45, 3.25, 0.2),
            ell(0.26, 0.26, 3.4, 0.15)], m, smooth=True)                                                             # torso
    with b.at(T(0, 0.1, zs + 3.85)):
        b.lathe([(0.0, -0.5), (0.3, -0.42), (0.42, -0.15), (0.42, 0.12), (0.3, 0.3), (0.0, 0.36)], 12, m)             # head
        b.lathe([(0.44, 0.1), (0.62, 0.22), (0.66, 0.45), (0.5, 0.68), (0.2, 0.78), (0.0, 0.8)], 12, m)                # turban
        b.lathe([(0.0, -0.95), (0.2, -0.8), (0.3, -0.5), (0.26, -0.3)], 8, m, sy=0.7)                                 # beard
    for sx in (-1, 1):
        b.tube([(0.95 * sx, 0.25, zs + 2.8), (1.05 * sx, -0.3, zs + 2.0), (0.5 * sx, -0.85, zs + 1.65)], 0.24, m, seg=8)
    b.box(-0.6, -1.25, zs + 1.55, 0.6, -0.55, zs + 1.68, m)                                                           # open book
    for sx in (-1, 1):
        b.loft([[(0.55 * sx + 0.3 * cos(t), -1.0 + 0.32 * sin(t), zs + 0.0) for t in [2 * pi * k / 8 for k in range(8)]],
                [(0.55 * sx + 0.3 * cos(t), -1.15 + 0.32 * sin(t), zs + 1.2) for t in [2 * pi * k / 8 for k in range(8)]]], m,
               smooth=True, cap1=True)                                                                                 # knees


# ------------------------------------------------------------------------- lane fabric

# name prefix -> H (m), parapet ('slots' vertical slot bands / 'cren' crenellated / 'lattice' / 'plain'), feature
PLACES = {
    'Kurdish Textile Museum': (8.6, 'slots', 'cornerbay'),          # chamfered corner bay on a corbel, three big casements
    'Erbil Stones': (8.0, 'holes', 'oriel'),                         # timber oriel box, planter boxes by the door
    'Citadel Antiques': (4.5, 'plain', 'drum'),                      # one storey with a drum-shaped front, steps to a pointed door
    'Erbil Citadel Cultural': (10.0, 'cren', 'arched_row'),          # row of round-arched upper windows, slot frieze, crenellated
    'IFPO': (7.2, 'plain', None),
    'Handmade Carpets': (5.5, 'lattice', 'shopfronts'),              # four arched glazed doors under a canopy, four blind arches
    'Traditional Kurdish Costumes': (4.8, 'plain', 'recess'),
    'Citadel Visitor': (10.2, 'cren', None),
    'Interpretation': (7.4, 'plain', None),
    'Kurdistan Tourism': (4.6, 'plain', None),
    'Kurdish Music': (4.6, 'slots', None),
    'Exhibition of Miniature': (4.4, 'plain', 'recess'),
    'HCECR': (8.0, 'slots', None),
}


def place_spec(name):
    return next((v for k, v in PLACES.items() if (name or '').startswith(k)), None)


def slots(b, x0, x1, z, h=0.9, y=-0.04):
    """The parapet band of the restored houses: groups of five vertical slots."""
    n = max(1, int((x1 - x0) / 2.6))
    for k in range(n):
        xm = x0 + (x1 - x0) * (k + 0.5) / n
        for j in range(-2, 3):
            b.fill(rect_poly(xm + j * 0.3, z, 0.12, h), y, 'Shade')


def place_feature(b, feat, xd, L, z0, H, rng, mat_):
    """The thing a named place is known by, on its street front (facade frame, door at xd)."""
    if feat == 'oriel':                                   # timber box of six glazed bays on a corbel, at one end of the front
        x0 = 0.8
        b.box(x0, -1.0, z0 + 3.9, x0 + 4.0, 0.0, z0 + 6.4, 'Timber')
        b.box(x0 + 0.3, -0.7, z0 + 3.5, x0 + 3.7, 0.0, z0 + 3.9, 'Timber', tint=0.8)
        for k in range(6):
            b.fill(rect_poly(x0 + 0.38 + 0.65 * k, z0 + 4.5, 0.48, 1.5), -1.03, 'GlassDark')
        b.box(x0 - 0.15, -1.15, z0 + 6.4, x0 + 4.15, 0.0, z0 + 6.52, 'TimberLight')
        for sx in (-1.9, 1.3):                            # planter boxes by the door
            b.box(xd + sx, -0.55, z0, xd + sx + 0.9, -0.15, z0 + 0.42, 'Crate')
            b.box(xd + sx + 0.05, -0.5, z0 + 0.42, xd + sx + 0.85, -0.2, z0 + 0.75, eplan._m('#5c7f3f', jitter=0.1))
    elif feat == 'cornerbay':                             # chamfered bay over the corner, on a corbel
        x0 = L - 3.6
        prof = [(x0, 0.0), (x0 + 0.7, -0.9), (L - 0.7, -0.9), (L, 0.0)]
        for (xa, ya), (xb, yb) in zip(prof, prof[1:]):
            b.add([(xa, ya, z0 + 3.6), (xb, yb, z0 + 3.6), (xb, yb, z0 + H - 0.9), (xa, ya, z0 + H - 0.9)], [(0, 1, 2, 3)], mat_)
        b.add([(q[0], q[1], z0 + H - 0.9) for q in prof], [(0, 1, 2, 3)], mat_)
        b.add([(x0 + 0.5, 0.0, z0 + 3.0), (L - 0.5, 0.0, z0 + 3.0), (L - 0.7, -0.9, z0 + 3.6), (x0 + 0.7, -0.9, z0 + 3.6)], [(0, 1, 2, 3)], 'Trim')
        for k in range(3):
            xw = x0 + 0.95 + 0.85 * k
            b.fill(rect_poly(xw, z0 + 4.5, 0.62, 1.7), -0.93, 'TimberGlass')
            b.fill(rect_poly(xw, z0 + 4.6, 0.5, 1.5), -0.95, 'GlassDark')
    elif feat == 'arched_row':                            # the row of round-arched windows of the upper floor
        n = max(4, int(L / 2.6))
        for k in range(n):
            arched_decal(b, L * (k + 0.5) / n, z0 + 5.6, 1.0, 2.2, hood='Trim')
    elif feat == 'shopfronts':                            # arched glazed timber doors under a canopy, then blind arches
        n = max(4, int(L / 2.6))
        for k in range(n):
            xm = L * (k + 0.5) / n
            if k < n // 2:
                arched_decal(b, xm, z0 + 0.1, 1.6, 2.7, mat='TimberGlass', hood='Trim')
                if k % 2 == 0:
                    lantern(b, xm + 1.25, z0 + 2.8)
            else:
                arched_decal(b, xm, z0 + 0.5, 1.5, 2.6, mat=mat_, tint=0.82, hood='Trim')
        b.box(0.4, -1.3, z0 + 3.5, L * 0.5, 0.0, z0 + 3.62, 'Timber')
    elif feat == 'drum':                                  # the drum front: a round bulge with the door in its middle
        hc = min(3.6, L / 2 - 0.3)                         # half its chord, so it fits the front wall
        sag = 1.5 * hc / 3.6
        R_ = (hc ** 2 + sag ** 2) / (2 * sag)
        with b.at(T(xd, R_ - sag, 0)):
            th = degrees(math.asin(min(1.0, hc / R_)))
            b.lathe([(R_, z0 - 0.6), (R_, z0 + H)], 10, mat_, arc=(-90 - th, -90 + th), smooth=True)
            b.lathe([(R_ + 0.08, z0 + H - 0.2), (R_ + 0.08, z0 + H)], 10, 'Trim', arc=(-90 - th, -90 + th))
        with b.at(T(0, -sag, 0)):
            arched_decal(b, xd, z0 + 0.7, 1.3, 2.4, mat='Shade', hood='Trim', kind='pointed')
            for k in range(4):
                b.box(xd - 1.3, -0.3 * (4 - k), z0 - 0.6, xd + 1.3, 0.0, z0 + 0.175 * (k + 1), 'Step', bottom=False)
                solid_box(b, xd - 1.3, -0.3 * (4 - k), z0 - 0.6, xd + 1.3, 0.0, z0 + 0.175 * (k + 1))
            for sx in (-2.4, 2.4):
                b.fill(rect_poly(xd + sx, z0 + 1.6, 0.7, 0.8), 0.28, 'GlassDark')


def restored_house(b, ring, z0, H, mat_, rng, lod=False, place=False, name=None):
    """A roofed courtyard house on an OSM footprint: gridded walls, parapet, door and windows."""
    rr = ccw(ring)
    tint = rng.uniform(0.92, 1.06)
    spec = place_spec(name) if place else None
    # a big house is a ring of rooms round a courtyard (the honeycomb the top shows from above)
    cx, cy = centroid(rr)
    yard = [(cx + (p[0] - cx) * 0.46, cy + (p[1] - cy) * 0.46) for p in rr] if abs(area2(rr)) > 170 else None
    if yard and not all(point_in_poly(q[0], q[1], rr) for q in yard):
        yard = None
    if not yard:
        b.prism(rr, z0 - 0.7, z0 + H, mat_, top='Roof', grid=None if lod else (5.0, 2.4), tint=tint)
    else:
        b.prism(rr, z0 - 0.7, z0 + H, mat_, cap=False, grid=None if lod else (5.0, 2.4), tint=tint)
        b.cap(rr, z0 + H, 'Roof', holes=[yard], tint=tint)
        b.cap(yard, z0 + 0.06, 'Yard')
        for i in range(len(yard)):
            e, a = yard[i], yard[(i + 1) % len(yard)]                 # walked backwards: the wall looks into the yard
            Ly = hypot(e[0] - a[0], e[1] - a[1])
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
                b.rect((0, 0, z0), (Ly, 0, 0), (0, 0, H), mat_, None, tint * 0.95)
                if not lod:
                    for k in range(max(1, int(Ly / 3.4))):
                        arched_decal(b, Ly * (k + 0.5) / max(1, int(Ly / 3.4)), z0 + 0.1, 1.5, 2.3, hood=None)
    if lod:
        return
    done_door = False
    # a named place shows its front to the main street: a broad door between two lanterns under a blank board,
    # a timber balcony over it if the house has an upper floor
    front = None
    if place and INSIDE:
        cl = [tuple(q) for q in INSIDE['main_street']['centreline']]
        cand = [i for i in range(len(rr)) if hypot(rr[(i + 1) % len(rr)][0] - rr[i][0], rr[(i + 1) % len(rr)][1] - rr[i][1]) >= 5.0]
        if cand:
            mid_ = lambda i: ((rr[i][0] + rr[(i + 1) % len(rr)][0]) / 2, (rr[i][1] + rr[(i + 1) % len(rr)][1]) / 2)
            if (name or '').startswith('Citadel Antiques'):
                # its drum front looks onto the forecourt inside the gate (photos i07, i08), not onto the street
                front = min(cand, key=lambda i: hypot(mid_(i)[0] - 19.9, mid_(i)[1] + 129.7))
            else:
                front = min(cand, key=lambda i: min(seg_dist(mid_(i), p_, q_) for p_, q_ in zip(cl, cl[1:])))
            done_door = True
    for i in range(len(rr)):
        a, c = rr[i], rr[(i + 1) % len(rr)]
        L = hypot(c[0] - a[0], c[1] - a[1])
        if L < 4.5:
            continue
        with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(c[1] - a[1], c[0] - a[0])))):
            if i == front:
                xd = L / 2
                par, feat = (spec[1], spec[2]) if spec else ('lattice', None)
                if feat == 'drum' and L >= 5.0:
                    place_feature(b, feat, xd, L, z0, H, rng, mat_)
                    continue
                if feat == 'shopfronts':
                    place_feature(b, feat, xd, L, z0, H, rng, mat_)
                else:
                    if feat == 'recess':                                                   # a door set deep in a square frame
                        b.fill(rect_poly(xd, z0 + 0.1, 2.0, 3.0), -0.03, mat_, tint=0.8)
                        arched_decal(b, xd, z0 + 0.1, 1.2, 2.4, y=-0.06, mat='Timber', hood=None, kind='rect')
                    else:
                        arched_decal(b, xd, z0 + 0.1, 1.6 if H > 6 else 1.2, 2.7 if H > 6 else 2.4, mat='Timber', hood='Trim')
                    b.box(xd - 1.2, -0.45, z0 - 0.6, xd + 1.2, 0.0, z0 + 0.16, 'Step', bottom=False)
                    solid_box(b, xd - 1.2, -0.45, z0 - 0.6, xd + 1.2, 0.0, z0 + 0.16)
                    b.box(xd + 1.5, -0.05, z0 + 1.5, xd + 2.1, 0.0, z0 + 1.9, 'Plaster')         # the board by the door: blank
                    for sx in (-1.3, 1.3):
                        lantern(b, xd + sx, z0 + 2.9 if H > 6 else z0 + 2.5)
                    nw = max(1, int(L / 2.8))
                    for k in range(nw):
                        xw = L * (k + 0.5) / nw
                        if abs(xw - xd) > 2.2 and not (feat in ('oriel',) and xw < 5.2):
                            b.fill(rect_poly(xw, z0 + 1.2, 1.0, 1.8), -0.04, 'TimberGlass')          # tall timber casements
                            b.fill(rect_poly(xw, z0 + 1.3, 0.84, 1.6), -0.06, 'GlassDark')
                        if H > 6.2 and feat != 'arched_row' and not (feat == 'oriel' and xw < 5.2) and not (feat == 'cornerbay' and xw > L - 4.0):
                            b.fill(rect_poly(xw, z0 + 4.7, 1.0, 1.8), -0.04, 'TimberGlass')
                            b.fill(rect_poly(xw, z0 + 4.8, 0.84, 1.6), -0.06, 'GlassDark')
                    if feat:
                        place_feature(b, feat, xd, L, z0, H, rng, mat_)
                if par == 'slots':
                    slots(b, 0.6, L - 0.6, z0 + H - 1.15)
                elif par == 'lattice':
                    lattice(b, 0.5, L - 0.5, z0 + H - 0.9, rows=1, size=0.24, pitch=0.62)
                elif par == 'holes':
                    for k in range(max(3, int(L / 1.1))):
                        b.fill(rect_poly(0.6 + (L - 1.2) * k / max(2, int(L / 1.1) - 1), z0 + H - 1.3, 0.16, 0.16), -0.04, 'Shade')
                cornice(b, 0, L, z0 + H - 0.16, 0.08, 0.16, 'Trim')
                if par == 'cren':
                    slots(b, 0.6, L - 0.6, z0 + H - 1.25)
                    b.merlons(L, 0.9, 0.55, 0.7, 0.35, mat_, z0=z0 + H, y0=0.0)
                continue
            if spec and spec[1] == 'cren':
                b.merlons(L, 0.9, 0.55, 0.7, 0.35, mat_, z0=z0 + H, y0=0.0)
            n = max(1, int(L / 4.5))
            timber = mat_ in ('BrickW', 'BrickNew') and rng.random() < 0.6      # restored work: timber casements (i10, i93)
            wmat, wkind = ('TimberGlass', 'rect') if timber else ('Shade', 'round')
            for k in range(n):
                cxw = L * (k + 0.5) / n
                if not done_door and k == n // 2:
                    arched_decal(b, cxw, z0 + 0.1, 1.2, 2.3, mat='Timber', hood='Trim')
                    done_door = True
                elif rng.random() < 0.6:
                    arched_decal(b, cxw, z0 + 1.3, 0.8, 1.3, mat=wmat, hood='Trim' if rng.random() < 0.6 else None, kind=wkind)
                if H > 6.2 and rng.random() < 0.7:
                    arched_decal(b, cxw, z0 + 4.6, 0.8, 1.35, mat=wmat, kind=wkind)
            if H > 6.2 and mat_ in ('BrickW', 'BrickNew') and L > 6.0 and rng.random() < 0.3:
                shanasheel(b, L * rng.uniform(0.3, 0.7), z0 + 3.6, rng.uniform(2.0, 3.0))
            u = rng.random()
            if u < 0.45 and mat_ != 'Mud':                     # the brick slot bands of i10 / i18 under the parapet
                slots(b, 0.6, L - 0.6, z0 + H - 1.15)
            elif u < 0.7:
                lattice(b, 0.5, L - 0.5, z0 + H - 0.9, rows=1, size=0.24, pitch=0.62)
            cornice(b, 0, L, z0 + H - 0.16, 0.08, 0.16, 'Trim' if mat_ != 'Mud' else mat_)


def special_zones():
    """Polygons (Blender XY) the lane fabric must keep out of."""
    zones = []
    g = GATE_P
    ca, sa = cos(radians(GATE_ROT)), sin(radians(GATE_ROT))

    def gl(x, y):
        return (g[0] + x * ca - y * sa, g[1] + x * sa + y * ca)
    zones.append([gl(-37, -6), gl(49, -6), gl(49, 34), gl(-37, 34)])          # gate complex + forecourt inside
    for key in ('mosque', 'hammam'):
        zones.append(offset_closed(ccw(named(key)['ring']), 2.0))
    zones.append([(-44.0, -62.0), (-4.0, -62.0), (-2.0, 2.0), (-44.0, 2.0)])    # the paved plaza west of the street
    # the main plaza as surveyed on the orthophoto (flagpole square): no frontage walls may stand on it
    plan = ROOT + '/sites/erbil_citadel.plan.json'
    if os.path.exists(plan):
        for f in json.load(open(plan))['features']:
            if f['type'] == 'paving' and 'main plaza' in (f.get('note') or ''):
                zones.append([(q[0], q[1]) for q in f['polygon']])
    return zones


def lane_units(rng, zones, houses):
    """Frontage plots along both sides of every lane: (p0, p1, outward normal) segments."""
    units = []
    for li, l in enumerate(LANES):
        hw = l['hw'] + 0.4
        pts = l['pts']
        for side in (-1, 1):
            carry = rng.uniform(0.0, 6.0)
            for a, c in zip(pts, pts[1:]):
                L = hypot(c[0] - a[0], c[1] - a[1])
                if L < 0.5:
                    continue
                t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
                nrm = (-t[1] * side, t[0] * side)                 # away from the lane
                s = -carry
                while s < L:
                    w = rng.uniform(7.0, 13.0)
                    s0, s1 = max(s, 0.0), min(s + w, L)
                    if s1 - s0 > 2.5:
                        p0 = (a[0] + t[0] * s0 + nrm[0] * hw, a[1] + t[1] * s0 + nrm[1] * hw)
                        p1 = (a[0] + t[0] * s1 + nrm[0] * hw, a[1] + t[1] * s1 + nrm[1] * hw)
                        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
                        deep = (mid[0] + nrm[0] * 3.0, mid[1] + nrm[1] * 3.0)
                        nseg = max(2, int((s1 - s0) / 2.0))
                        front = [(p0[0] + (p1[0] - p0[0]) * q / nseg, p0[1] + (p1[1] - p0[1]) * q / nseg) for q in range(nseg + 1)]
                        clear = min(min(lane_clear(f) for f in front),
                                    min(lane_clear((f[0] + nrm[0] * 3.3, f[1] + nrm[1] * 3.3)) for f in front),
                                    min(lane_clear((f[0] + nrm[0] * 7.2, f[1] + nrm[1] * 7.2)) for f in front))
                        ok = (inset(*mid) > 11.0 and clear > 0.25
                              and not any(point_in_poly(mid[0], mid[1], z) for z in zones)
                              and not any(point_in_poly(deep[0], deep[1], h) for h in houses))
                        if ok:
                            units.append(dict(p0=p0, p1=p1, n=nrm, mid=mid))
                    s += w + (rng.uniform(1.5, 5.0) if rng.random() < 0.12 else 0.0)
                carry = max(0.0, s - L) if s > L else 0.0
    return units


def build_fabric(b, rng, zones, lod=False):
    """Roofed OSM houses plus mud-brick frontage walls (ruined courtyards) along the lanes."""
    rings = []
    for h in HOUSES:
        if h['name'] in ('مزگەوتی قەلای هەرکی', 'گەرماوی قەڵا', 'دەروازەی ئەحمەدیە', 'دەروازەی گەورە'):
            continue
        c = centroid(h['ring'])
        if inset(*c) < 10.0 or any(point_in_poly(c[0], c[1], z) for z in zones[:1]):
            continue
        rr = pull_in(ccw(h['ring']))
        if rr is None or abs(area2(rr)) < 14:
            continue
        rings.append((h, rr))
    for hi, (h, rr) in enumerate(rings):
        rng = random.Random(9000 + hi)
        c = centroid(rr)
        z0 = plateau(*c)
        big = abs(area2(rr)) > 150
        mat_ = 'BrickW' if (h['name'] or rng.random() < 0.35) else pick(rng, [('BrickOld', 0.45), ('Mud', 0.4), ('Plaster', 0.15)])
        H = rng.uniform(6.5, 8.5) if (h['name'] or (big and rng.random() < 0.5)) else rng.uniform(3.4, 5.6)
        h['H'] = H
        restored_house(b, rr, z0, H, mat_, rng, lod)
    units = lane_units(random.Random(33), zones, [rr for _, rr in rings])
    for ui, u in enumerate(units):
        rng = random.Random(11000 + ui)
        L = hypot(u['p1'][0] - u['p0'][0], u['p1'][1] - u['p0'][1])
        # facade frame: local +Y = away from the lane (the plot), front (-Y) faces the lane
        nx_, ny_ = u['n']
        ang = degrees(atan2(-nx_, ny_))
        along = (u['p1'][0] - u['p0'][0]) * ny_ + (u['p1'][1] - u['p0'][1]) * (-nx_)
        u['org'] = u['p0'] if along > 0 else u['p1']
        z0 = plateau(*u['mid'])
        ruin = rng.random() < 0.62
        mat_ = pick(rng, [('Mud', 0.5), ('BrickOld', 0.35), ('BrickW', 0.15)]) if ruin else pick(rng, [('BrickOld', 0.4), ('BrickW', 0.4), ('Mud', 0.2)])
        tint = rng.uniform(0.88, 1.06)
        u.update(L=L, ang=ang, ruin=ruin)
        with b.at(T(u['org'][0], u['org'][1], 0), RZ(ang)):
            if ruin:
                k = max(1, int(L / 4.0))
                hs = [rng.uniform(1.6, 4.6) for _ in range(k)]
                u['h'] = max(hs)
                stub = (rng.random() < 0.6, rng.uniform(3.0, 6.5), rng.choice((0.0, L - 0.5)), rng.uniform(1.2, 3.2))
                for j in range(k):
                    x0, x1 = L * j / k, L * (j + 1) / k
                    b.box(x0, 0.0, z0 - 0.6, x1, 0.6, z0 + hs[j], mat_, tint=tint * rng.uniform(0.94, 1.05), bottom=False)
                    if not lod and hs[j] > 3.0 and rng.random() < 0.45:
                        arched_decal(b, (x0 + x1) / 2, z0 + 0.1, 1.0, 2.1, hood=None, kind='rect' if rng.random() < 0.5 else 'round')
                # a stub of side wall running back into the plot
                if stub[0]:
                    b.box(stub[2], 0.6, z0 - 0.6, stub[2] + 0.5, 0.6 + stub[1], z0 + stub[3], mat_, tint=tint * 0.95, bottom=False)
            else:
                H = rng.uniform(3.6, 6.8)
                D = rng.uniform(4.5, 7.0)
                u['h'] = H
                b.box(0.0, 0.0, z0 - 0.6, L, D, z0 + H, mat_, top='RoofMud' if mat_ == 'Mud' else 'Roof', tint=tint, bottom=False,
                      grid=None if lod else (None, 2.2))
                if not lod:
                    arched_decal(b, L * rng.uniform(0.3, 0.7), z0 + 0.1, 1.1, 2.2, mat='Timber', hood='Trim')
                    for j in range(max(1, int(L / 4.0))):
                        if rng.random() < 0.55:
                            arched_decal(b, 1.2 + (L - 2.4) * (j + 0.5) / max(1, int(L / 4.0)), z0 + (4.2 if H > 5.6 else 1.5), 0.75, 1.2)
                    cornice(b, 0, L, z0 + H - 0.15, 0.08, 0.15, 'Trim' if mat_ != 'Mud' else mat_)
    return rings, units


# ------------------------------------------------------- rev 5: the honeycomb of courtyard houses
# The top is a honeycomb of courtyard houses between alleys two to three metres wide, most of them roofless. ecit lays
# the plots out along the alley network; each becomes a ruin or a house here. HONEY = False gives the rev 4 fabric
# (frontage walls behind the baked 5 m roads and their sidewalks) back.

HONEY = True
# clear half widths. The survey reads about 2 m between walls in the alleys (1-2.5 m in the brief); 2.8 m is used so that
# the player's camera and the crowd fit. The main street and the squares are polygons of the survey, not lanes.
ALLEY_HW = {'living_street': 1.4, 'residential': 2.4, 'service': 1.4, 'pedestrian': 4.5, 'footway': 1.3}
SPECIAL = ('Grand Gate', 'Grand Mosque', 'Traditional Hammam', 'Ahmadi Gate')      # these have their own builders


def alleys():
    """The alley network at its clear widths, widest first."""
    lanes = [dict(pts=l['pts'], hw=ALLEY_HW.get(l['cls'], 1.7), cls=l['cls']) for l in LANES]
    lanes.sort(key=lambda l: (-l['hw'], -sum(hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(l['pts'], l['pts'][1:]))))
    return lanes


def top_ground(b, lod=False):
    """The ground of the top: bare earth everywhere, a paved band down every alley, a wider one down the streets.
    (The game no longer draws its own roads up here.)"""
    # The bare earth is the game's own ground (it colours the whole mound as dry earth), so the model paves only: the
    # stone setts of the main street and the squares, as surveyed, 9 cm up and in the collider; the alley bands 6 cm up.
    # (An earth skin over the whole top sank up to 0.9 m under the crest all round the rim.) The far model lifts its
    # paving: the depth buffer is only good for about 7 cm at 600 m and 20 cm at 1 km.
    if INSIDE:
        for ring in [INSIDE['main_street']['ring']] + [q['ring'] for q in INSIDE['plazas']]:
            eplan.drape(b, [tuple(q) for q in ring], terrain, None if getattr(b, 'is_collider', False) else 'Sett',
                        off=0.5 if lod else 0.09, step=18.0 if lod else 4.0)
    if getattr(b, 'is_collider', False):
        return
    if lod:
        return
    for l in alleys():
        wide = l['hw'] > 2.0
        if wide and INSIDE:
            continue
        for a, c in zip(l['pts'], l['pts'][1:]):
            L = hypot(c[0] - a[0], c[1] - a[1])
            if L < 0.05 or inset(*a) < 3.0 or inset(*c) < 3.0:
                continue
            w = l['hw'] + 0.25
            nx, ny = -(c[1] - a[1]) / L * w, (c[0] - a[0]) / L * w
            ex, ey = (c[0] - a[0]) / L * w * 0.5, (c[1] - a[1]) / L * w * 0.5       # run on a little: bends stay closed
            q = [(a[0] - nx - ex, a[1] - ny - ey), (c[0] - nx + ex, c[1] - ny + ey), (c[0] + nx + ex, c[1] + ny + ey), (a[0] + nx - ex, a[1] + ny - ey)]
            off = 0.09 if wide else 0.06
            v = [(x, y, terrain(x, y) + off) for x, y in q]
            # setts in the restored south and south-east (the brief: paved lanes there, earth and rubble elsewhere)
            paved_lane = INSIDE and ((a[1] + c[1]) / 2 < -60.0 or ((a[0] + c[0]) / 2 > 0.0 and (a[1] + c[1]) / 2 < 0.0))
            b.face_to(v, 'Paving' if wide else ('Sett' if paved_lane else 'AlleyEarth' if INSIDE else 'AlleyPave'),
                      (v[0][0], v[0][1], v[0][2] + 50.0), jitter=False, gid=-1)
            if not wide and not INSIDE:     # the open drain down the middle of a paved alley
                dx, dy = nx / w * 0.16, ny / w * 0.16
                v = [(a[0] - dx, a[1] - dy), (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), (a[0] + dx, a[1] + dy)]
                v = [(x, y, terrain(x, y) + off + 0.025) for x, y in v]
                b.face_to(v, 'Drain', (v[0][0], v[0][1], v[0][2] + 50.0), jitter=False, gid=-1)


def rwall(b, a, e, t, zb, ha, he, mk, tint=None, ends=(True, True), grid=None):
    """Wall from a to e (plan points), t thick to the left of a -> e, its top running from ha to he (eroded tops slope).
    grid = (du, dv) cuts the face on the right of a -> e (the one the alley sees) into courses that each take their own shade."""
    L = hypot(e[0] - a[0], e[1] - a[1]) or 1e-6
    nx, ny = -(e[1] - a[1]) / L * t, (e[0] - a[0]) / L * t
    v = [(a[0], a[1], zb), (e[0], e[1], zb), (e[0] + nx, e[1] + ny, zb), (a[0] + nx, a[1] + ny, zb),
         (a[0], a[1], ha), (e[0], e[1], he), (e[0] + nx, e[1] + ny, he), (a[0] + nx, a[1] + ny, ha)]
    f = [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 6, 7)]
    if grid:
        hm = min(ha, he)
        b.rect((a[0], a[1], zb), (e[0] - a[0], e[1] - a[1], 0), (0, 0, hm - zb), mk, grid, tint)
        if max(ha, he) - hm > 0.03:
            b.add([(a[0], a[1], hm), (e[0], e[1], hm), (e[0], e[1], he), (a[0], a[1], ha)], [(0, 1, 2, 3)], mk, tint=tint)
        f = f[1:]
    if ends[0]:
        f.append((3, 0, 4, 7))
    if ends[1]:
        f.append((1, 2, 6, 5))
    b.add(v, f, mk, tint=tint)


def shanasheel(b, cx, z, w):
    """Timber oriel window on a corbel (the wooden mashrabiya-like bays of the restored houses), plot/facade frame."""
    b.box(cx - w / 2, -0.7, z, cx + w / 2, 0.0, z + 2.0, 'Timber', bottom=False)
    b.box(cx - w / 2 + 0.2, -0.5, z - 0.3, cx + w / 2 - 0.2, 0.0, z, 'Timber', tint=0.8)
    n = max(2, int(w / 0.7))
    for k in range(n):
        b.fill(rect_poly(cx - w / 2 + w * (k + 0.5) / n, z + 0.45, w / n - 0.16, 1.25), -0.72, 'GlassDark')
    b.box(cx - w / 2 - 0.1, -0.8, z + 2.0, cx + w / 2 + 0.1, 0.0, z + 2.1, 'TimberLight')


def scaffold(b, x0, x1, y, zb, zt):
    """Tube scaffold with a sheeted bay (houses under restoration, i10), standing on the plot side of a wall."""
    n = max(1, int((x1 - x0) / 2.0))
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    for x in xs:
        for yy in (y, y + 1.0):
            b.box(x - 0.03, yy - 0.03, zb, x + 0.03, yy + 0.03, zt, 'Iron', bottom=False)
    z = zb + 2.0
    while z < zt:
        for yy in (y, y + 1.0):
            b.box(x0 - 0.1, yy - 0.03, z - 0.03, x1 + 0.1, yy + 0.03, z + 0.03, 'Iron')
        b.box(x0, y, z - 0.08, x1, y + 1.0, z - 0.03, 'TimberLight')                # the boards of the lift
        z += 2.0
    k = len(xs) // 2
    b.add([(xs[k - 1], y + 1.05, zb + 1.0), (xs[k], y + 1.05, zb + 1.0), (xs[k], y + 1.05, zt), (xs[k - 1], y + 1.05, zt)],
          [(0, 1, 2, 3)], 'Shelter')                                # one-sided: it faces the alley


def lantern(b, x, z):
    """Wall lantern on an iron bracket (plot frame, on the alley face)."""
    b.box(x - 0.03, -0.38, z + 0.3, x + 0.03, 0.0, z + 0.36, 'Iron')
    b.box(x - 0.11, -0.46, z - 0.02, x + 0.11, -0.24, z + 0.3, 'Lamp')
    b.box(x - 0.14, -0.49, z + 0.3, x + 0.14, -0.21, z + 0.34, 'Iron')


def ruin_plot(b, L, D, z0, rng, mk, tint, lod, low=False):
    """Roofless courtyard house (plot frame: x along the alley front, y into the plot): eroded outer walls, the stumps
    of a row of rooms at the back, rubble; `low` = walls mostly gone. Returns its greatest wall height."""
    zb = z0 - 0.6
    top = rng.uniform(0.9, 1.7) if low else rng.uniform(2.4, 4.8)

    def h(lo=0.3):
        return z0 + max(0.8, top * rng.uniform(lo, 1.0))
    if lod:
        b.box(0, 0, zb, L, D, z0 + top * 0.6, mk, top='Yard', tint=tint, bottom=False)
        return top
    k = max(2, int(L / 3.5))
    xs = [L * i / k for i in range(k + 1)]
    hs = [h(0.45) for _ in range(k + 1)]
    for i in range(k):
        step = rng.uniform(-0.9, 0.0) if rng.random() < 0.3 else 0.0           # now and then the top breaks in a step
        rwall(b, (xs[i], 0.0), (xs[i + 1], 0.0), 0.5, zb, hs[i], max(z0 + 0.8, hs[i + 1] + step), mk, tint, (True, True), grid=(2.2, 1.1))
    j = max(range(k), key=lambda i: min(hs[i], hs[i + 1]))
    if min(hs[j], hs[j + 1]) - z0 > 2.5:
        arched_decal(b, (xs[j] + xs[j + 1]) / 2, z0 + 0.05, 1.0, 2.0, hood=None, kind='rect' if rng.random() < 0.5 else 'round')
        if min(hs[j], hs[j + 1]) - z0 > 3.1 and rng.random() < 0.3:
            lantern(b, (xs[j] + xs[j + 1]) / 2 + 1.1, z0 + 2.6)
    ha, hb, hc, hd = h(), h(), h(), h()
    rwall(b, (0.4, 0.5), (0.4, D), 0.4, zb, hs[0], ha, mk, tint, (False, False))
    rwall(b, (L, 0.5), (L, D), 0.4, zb, hs[-1], hb, mk, tint, (False, False))
    rwall(b, (L, D), (L / 2, D), 0.4, zb, hb, hc, mk, tint, (True, False))
    rwall(b, (L / 2, D), (0.0, D), 0.4, zb, hc, ha, mk, tint, (False, True))
    rd = min(4.2, D * 0.45)
    if D > 6.0:
        yr = D - rd
        gap = rng.uniform(0.25, 0.7) * L
        hp = h(0.2)
        rwall(b, (L - 0.4, yr), (min(L - 0.4, gap + 1.1), yr), 0.35, zb, hp, h(0.2), mk, tint * 0.95)
        if gap - 0.4 > 1.0:
            rwall(b, (gap, yr), (0.4, yr), 0.35, zb, h(0.2), hp, mk, tint * 0.95)
        for x in ([L * 0.5] if L < 9 else [L * 0.34, L * 0.67]):
            rwall(b, (x + 0.17, yr), (x + 0.17, D - 0.4), 0.35, zb, h(0.2), hc, mk, tint * 0.95, (False, False))
    if not low and L > 5.0 and rng.random() < 0.14:          # under restoration: scaffold inside the front wall
        scaffold(b, 0.8, L - 0.8, 0.5, z0 - 0.05, max(hs) + 1.0)
    for _ in range(rng.randint(1, 3)):
        r = rng.uniform(0.7, 1.6)
        with b.at(T(rng.uniform(1.5, max(1.6, L - 1.5)), rng.uniform(1.5, max(1.6, D - rd - 0.5)), z0 - 0.05)):
            b.lathe([(r, 0.0), (r * 0.55, r * 0.3), (0.0, r * 0.42)], 5, 'Rubble', smooth=False, rot=rng.uniform(0, 1.2))
            solid_heap(b, r)
    return top


def house_plot(b, L, D, z0, rng, mk, tint, lod, restored):
    """A standing courtyard house: a roofed range across the back, sometimes a side wing, the yard walled to the alley."""
    zb = z0 - 0.6
    H = rng.uniform(6.6, 8.0) if (restored and rng.random() < 0.4) else rng.uniform(3.4, 4.6)
    rd = min(5.0, D * 0.5)
    roof = 'Roof' if restored else 'RoofMud'
    if lod:
        b.box(0, 0, zb, L, D, z0 + H * 0.8, mk, top=roof, tint=tint, bottom=False)
        return H
    yw = rng.uniform(2.7, 3.3)                                    # the yard wall on the alley
    whole = D < 6.5 or rng.random() < 0.25                        # a small plot is roofed right up to the alley
    if whole:
        b.box(0, 0, zb, L, D, z0 + H, mk, top=roof, tint=tint, bottom=False, grid=(2.6, 1.25))
        front_h = H
    else:
        b.box(0, D - rd, zb, L, D, z0 + H, mk, top=roof, tint=tint, bottom=False, grid=(2.6, 1.25))
        rwall(b, (0.0, 0.0), (L, 0.0), 0.5, zb, z0 + yw, z0 + yw, mk, tint, grid=(2.6, 1.25))
        rwall(b, (0.4, 0.5), (0.4, D - rd), 0.4, zb, z0 + yw, z0 + yw, mk, tint, (False, False))
        if L > 8.5 and rng.random() < 0.6:                         # a wing along one side of the yard
            b.box(L - 3.8, 0.5, zb, L, D - rd, z0 + min(H, 4.2), mk, top=roof, tint=tint * 0.97, bottom=False)
        else:
            rwall(b, (L, 0.5), (L, D - rd), 0.4, zb, z0 + yw, z0 + yw, mk, tint, (False, False))
        front_h = yw
        with b.at(T(0, D - rd, 0)):                                # the range looks into the yard through arches
            n = max(1, int(L / 3.2))
            for i in range(n):
                arched_decal(b, L * (i + 0.5) / n, z0 + 0.1, 1.5, 2.3, hood=None)
    xd = L * rng.uniform(0.3, 0.7)
    arched_decal(b, xd, z0 + 0.05, 1.1, 2.2, mat='Timber', hood='Trim' if restored else None)
    b.box(xd - 0.8, -0.32, zb, xd + 0.8, 0.0, z0 + 0.14, 'Trim', bottom=False)        # the doorstep
    solid_box(b, xd - 0.8, -0.32, zb, xd + 0.8, 0.0, z0 + 0.14)
    if rng.random() < (0.55 if restored else 0.25):
        lantern(b, xd + 1.0, z0 + 2.45)
    if front_h > 3.6:
        for i in range(max(1, int(L / 4.0))):
            if rng.random() < 0.6:
                arched_decal(b, 1.2 + (L - 2.4) * (i + 0.5) / max(1, int(L / 4.0)), z0 + front_h - 2.2, 0.75, 1.2)
    if restored:
        cornice(b, 0, L, z0 + front_h - 0.15, 0.08, 0.15, 'Trim')
        if not whole and rng.random() < 0.6:                         # brick slot band along the yard wall (i17, i18)
            slots(b, 0.6, L - 0.6, z0 + front_h - 1.1, h=0.75)
        if whole and rng.random() < 0.5:
            lattice(b, 0.5, L - 0.5, z0 + H - 0.9, rows=1, size=0.24, pitch=0.62)
    return H


def ruin_ring(b, rr, z0, rng, mk, tint, lod, low=False):
    """A mapped building that stands as a roofless ruin (or, `low`, as rubble): eroded walls on its outline."""
    zb = z0 - 0.6
    top = rng.uniform(0.7, 1.5) if low else rng.uniform(2.6, 5.2)
    if lod:
        b.prism(rr, zb, z0 + top * 0.6, mk, top='Yard', tint=tint)
        return top
    n = len(rr)
    hs = [z0 + max(0.4, top * rng.uniform(0.35, 1.0)) for _ in range(n)]
    for i in range(n):
        a, e = rr[i], rr[(i + 1) % n]
        L_ = hypot(e[0] - a[0], e[1] - a[1])
        if L_ < 0.6:
            continue
        # a ring on the rim edge: the ground falls away outside it, so its foot follows the ground down there
        nx, ny = (e[1] - a[1]) / L_, -(e[0] - a[0]) / L_
        zf = min(ground(p[0] + nx * o, p[1] + ny * o) for p in (a, e, ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)) for o in (0.0, 0.6))
        rwall(b, a, e, 0.45, min(zb, zf - 0.3), hs[i], hs[(i + 1) % n], mk, tint, (False, False), grid=None if low else (2.2, 1.1))
    cx, cy = centroid(rr)
    for i in sorted(range(n), key=lambda i: -hypot(rr[(i + 1) % n][0] - rr[i][0], rr[(i + 1) % n][1] - rr[i][1]))[:2 if abs(area2(rr)) > 60 else 1]:
        m = ((rr[i][0] + rr[(i + 1) % n][0]) / 2, (rr[i][1] + rr[(i + 1) % n][1]) / 2)
        rwall(b, m, (cx, cy), 0.35, zb, z0 + top * rng.uniform(0.3, 0.8), z0 + top * rng.uniform(0.2, 0.6), mk, tint * 0.95, (False, True))
    for _ in range(3 if low else 2):
        r = rng.uniform(0.8, 1.7)
        with b.at(T(cx + rng.uniform(-2.5, 2.5), cy + rng.uniform(-2.5, 2.5), z0 - 0.05)):
            b.lathe([(r, 0.0), (r * 0.55, r * 0.3), (0.0, r * 0.42)], 5, 'Rubble', smooth=False, rot=rng.uniform(0, 1.2))
            solid_heap(b, r)
    return top


def state_at():
    """Lookup: what the survey says stands at a point of the unmapped fabric ('ruin', 'rubble', 'restored', 'bare')."""
    if not INSIDE:
        return lambda x, y: None
    cells = {}
    for h in INSIDE['houses']:
        ring = [tuple(q) for q in h['ring']]
        xs, ys = [q[0] for q in ring], [q[1] for q in ring]
        for i in range(int(min(xs) // 15), int(max(xs) // 15) + 1):
            for j in range(int(min(ys) // 15), int(max(ys) // 15) + 1):
                cells.setdefault((i, j), []).append((ring, h['state']))

    def f(x, y):
        for ring, st in cells.get((int(x // 15), int(y // 15)), ()):
            if point_in_poly(x, y, ring):
                return st
        return None
    return f


def plaza_things(b, lod=False):
    """What the survey sees on the squares: four square timber frames on the main plaza (two rows), a row of lamps
    and planters along its street edge, a row of planters with benches on the north-west plaza."""
    if lod or not INSIDE:
        return
    for cx, cy in ((-33.0, -50.5), (-19.5, -50.5), (-33.0, -35.5), (-19.5, -35.5)):
        z = terrain(cx, cy) + 0.16
        with b.at(T(cx, cy, z)):
            for sx in (-4.5, 4.5):
                for sy in (-4.5, 4.5):
                    b.box(sx - 0.12, sy - 0.12, 0.0, sx + 0.12, sy + 0.12, 2.9, 'TimberLight', bottom=False)
                    solid_box(b, sx - 0.12, sy - 0.12, -0.3, sx + 0.12, sy + 0.12, 2.9)
            for k in range(7):
                t = -4.5 + 9.0 * k / 6
                b.box(-4.7, t - 0.07, 2.9, 4.7, t + 0.07, 3.08, 'TimberLight')
            for sx in (-4.5, 4.5):
                b.box(sx - 0.08, -4.7, 2.72, sx + 0.08, 4.7, 2.9, 'TimberLight')
            b.box(-4.5, -4.5, 0.0, 4.5, 4.5, 0.12, 'Trim', bottom=False)
            solid_box(b, -4.5, -4.5, -0.4, 4.5, 4.5, 0.12)
    for k in range(7):                                  # lamp and planter row: (-14.5, -60) -> (-14.5, -10)
        x, y = -14.5, -58.0 + 8.0 * k
        z = terrain(x, y) + 0.16
        with b.at(T(x, y, z)):
            b.cyl(0, 0, 0.0, 0.07, 3.6, 'Iron', seg=5, r1=0.05, caps=False)
            b.box(-0.16, -0.16, 3.6, 0.16, 0.16, 4.05, 'Lamp')
            b.box(-0.2, -0.2, 4.05, 0.2, 0.2, 4.12, 'Iron')
            b.box(0.9, -0.45, 0.0, 1.8, 0.45, 0.5, 'Planter', bottom=False)
            solid_box(b, 0.9, -0.45, -0.3, 1.8, 0.45, 0.5)
            solid_box(b, -0.1, -0.1, -0.3, 0.1, 0.1, 3.6)
            b.lathe([(0.35, 0.5), (0.5, 0.8), (0.3, 1.2), (0.0, 1.35)], 5, eplan._m('#5c7f3f', jitter=0.1))
    # lamp posts down both edges of the main street, a bench by every other one (i17, i19); not on the squares (they
    # have their own row), the flag loop or the narrow mouth inside the gate
    ring = [tuple(q) for q in INSIDE['main_street']['ring']]
    squares = [[tuple(q) for q in q_['ring']] for q_ in INSIDE['plazas']]
    import ecit
    cl = ecit.resample([tuple(q) for q in INSIDE['main_street']['centreline']], 12.0)
    for i in range(1, len(cl) - 1):
        (ax, ay), (cx_, cy_) = cl[i - 1], cl[i + 1]
        L = hypot(cx_ - ax, cy_ - ay) or 1.0
        nx, ny = -(cy_ - ay) / L, (cx_ - ax) / L
        x0, y0 = cl[i]
        if y0 < -112 or hypot(x0 + 7.0, y0 + 6.0) < 16.0:
            continue
        for side in (1, -1):
            d = 0.0
            while d < 12.0 and point_in_poly(x0 + nx * side * (d + 0.25), y0 + ny * side * (d + 0.25), ring):
                d += 0.25
            d -= 0.7
            if d < 3.5:
                continue
            x, y = x0 + nx * side * d, y0 + ny * side * d
            if any(point_in_poly(x, y, q_) for q_ in squares) or lane_clear((x, y)) < 0.3:
                continue
            z = terrain(x, y) + 0.09
            with b.at(T(x, y, z), RZ(degrees(atan2(ny * side, nx * side)) - 90)):
                b.cyl(0, 0, 0.0, 0.07, 3.6, 'Iron', seg=5, r1=0.05, caps=False)
                b.box(-0.16, -0.16, 3.6, 0.16, 0.16, 4.05, 'Lamp')
                b.box(-0.2, -0.2, 4.05, 0.2, 0.2, 4.12, 'Iron')
                solid_box(b, -0.1, -0.1, -0.3, 0.1, 0.1, 3.6)
                if (i + side) % 4 == 0:                                     # bench beside the lamp, its back to the wall
                    b.box(0.6, 0.1, 0.0, 2.4, 0.55, 0.45, 'TimberLight', bottom=False)
                    b.box(0.6, 0.5, 0.45, 2.4, 0.6, 0.9, 'TimberLight')
                    solid_box(b, 0.6, 0.1, -0.3, 2.4, 0.6, 0.9)
    for k in range(5):                                  # planters and benches: (-25.5, 55) -> (-25.5, 88)
        x, y = -25.5, 58.0 + 7.0 * k
        z = terrain(x, y) + 0.16
        with b.at(T(x, y, z)):
            b.box(-0.5, -0.5, 0.0, 0.5, 0.5, 0.5, 'Planter', bottom=False)
            b.lathe([(0.35, 0.5), (0.5, 0.8), (0.3, 1.2), (0.0, 1.35)], 5, eplan._m('#5c7f3f', jitter=0.1))
            b.box(-0.9, 1.2, 0.0, 0.9, 1.7, 0.45, 'TimberLight', bottom=False)
            solid_box(b, -0.5, -0.5, -0.3, 0.5, 0.5, 0.5)
            solid_box(b, -0.9, 1.2, -0.3, 0.9, 1.7, 0.45)


def dig_ring(ring):
    """The dig's outline drawn in until it stands 1.8 m clear of every alley centreline (its fence is solid)."""
    rr = ccw(ring)
    cx, cy = centroid(rr)
    lanes = alleys()
    for f in (1.0, 0.94, 0.88, 0.82, 0.76, 0.7, 0.62):
        r2 = [(cx + (q[0] - cx) * f, cy + (q[1] - cy) * f) for q in rr]
        pts = r2 + [((r2[i][0] + r2[(i + 1) % len(r2)][0]) / 2, (r2[i][1] + r2[(i + 1) % len(r2)][1]) / 2) for i in range(len(r2))]
        if all(min(seg_dist(q, a_, c_) for l in lanes for a_, c_ in zip(l['pts'], l['pts'][1:])) > 1.8 for q in pts):
            return r2
    return r2


def excavation(b, ring, lod=False):
    """The archaeological dig under its shelter: trenches between low mud-brick stumps, a white sheet roof on steel posts,
    a rail round it."""
    rr = ccw(ring)
    cx, cy = centroid(rr)
    z0 = min(ground(*q) for q in rr)
    eplan.drape(b, rr, ground, 'Yard', off=0.05, step=6.0 if lod else 3.0, tint=0.82)
    top = max(ground(*q) for q in rr) + 4.0
    b.cap(rr, top, 'Shelter')
    b.cap(rr, top - 0.08, 'Shelter', up=False, tint=0.8)
    if lod:
        return
    per = eplan._path(rr + rr[:1], 6.0)
    for a, e in zip(per, per[1:]):
        za, ze = ground(*a), ground(*e)
        b.cyl(a[0], a[1], za - 0.2, 0.09, top - za + 0.12, 'Iron', seg=5, caps=False)
        for zz in (0.55, 1.05):
            b.bar((a[0], a[1], za + zz), (e[0], e[1], ze + zz), 0.05, 'Iron')
    rng = random.Random(4)
    for _ in range(9):                                   # the stumps of the walls being dug out
        x, y = cx + rng.uniform(-11, 11), cy + rng.uniform(-9, 9)
        if not point_in_poly(x, y, rr):
            continue
        a_ = rng.uniform(0, pi)
        L = rng.uniform(3.0, 7.0)
        e = (x + cos(a_) * L, y + sin(a_) * L)
        if point_in_poly(e[0], e[1], rr):
            rwall(b, (x, y), e, 0.5, z0 - 0.3, z0 + rng.uniform(0.4, 1.0), z0 + rng.uniform(0.3, 0.8), 'Mud', rng.uniform(0.85, 1.0))


# The game now colours the mound's own ground as dry earth (branch citadel/pedestrian-top), so the model adds only the
# cobble pitching under the gate: 'pitch'. True = the whole hillside as a skin (if the tint is ever dropped), False = none.
SLOPE_SKIN = 'pitch'
STONE_PITCH = [(32.5, -170.0), (84.0, -165.5), (92.0, -176.0), (60.0, -192.0), (36.0, -197.0), (33.0, -184.0)]   # cobbled face under the gate
# the tea-house block at the ramp foot (photos 19-21): the bake has it as a plain 151 m2 building, which is hidden
TEA = next(([tuple(q) for q in bb['outline']] for bb in SITE['baked']['buildings']
            if abs(sum(q[0] for q in bb['outline']) / len(bb['outline']) - 18.0) < 3 and abs(sum(q[1] for q in bb['outline']) / len(bb['outline']) + 189.6) < 3), None)


def teahouse(b, c=None, lod=False):
    """The old tea house built into the foot of the mound west of the cobbled face: a brick block with round-arched
    windows and a lattice band, a set-back upper room and a roof terrace under a light canopy. No lettering."""
    if not TEA:
        return
    rr = ccw(TEA)
    gs = [ground(*q) for q in rr]
    zb, z1 = min(gs) - 1.2, max(gs) + 4.3
    if c is not None:
        c.prism(rr, zb, z1 + 3.0, None)
    if b is None:
        return
    b.prism(rr, zb, z1, 'BrickDark', top='Paving', grid=None if lod else (2.0, 1.0))
    cx, cy = centroid(rr)
    up = [(cx + (q[0] - cx) * 0.62, cy + (q[1] - cy) * 0.62 + 1.2) for q in rr]            # upper room, back from the street side
    b.prism(up, z1, z1 + 3.0, 'BrickDark', top='Roof', grid=None if lod else (2.0, 1.0))
    if lod:
        return
    for ring, z0_, h in ((rr, max(gs), 4.3), (up, z1, 3.0)):
        for i in range(len(ring)):
            a, e = ring[i], ring[(i + 1) % len(ring)]
            L = hypot(e[0] - a[0], e[1] - a[1])
            if L < 3.2:
                continue
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
                for k in range(max(1, int(L / 2.6))):
                    arched_decal(b, L * (k + 0.5) / max(1, int(L / 2.6)), z0_ + 0.9, 1.3, 2.0, mat='GlassDark', hood='Trim')
                ge = max(ground(*a), ground(*e))
                if ring is rr and z0_ - ge > 3.2:              # where the mound falls away the block shows a lower floor of shop arches
                    for k in range(max(1, int(L / 3.4))):
                        arched_decal(b, L * (k + 0.5) / max(1, int(L / 3.4)), ge + 0.25, 2.2, 2.6, mat='Shade', hood='Trim')
                    cornice(b, 0, L, z0_ - 0.1, 0.08, 0.14, 'Trim')
                lattice(b, 0.4, L - 0.4, z0_ + h - 0.75, rows=1, size=0.22, pitch=0.6)
                cornice(b, 0, L, z0_ + h - 0.14, 0.08, 0.14, 'Trim')
    # the terrace canopy on thin posts along the street edge of the lower roof
    south = min(range(len(rr)), key=lambda i: rr[i][1] + rr[(i + 1) % len(rr)][1])
    a, e = rr[south], rr[(south + 1) % len(rr)]
    L = hypot(e[0] - a[0], e[1] - a[1])
    with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
        b.box(0.3, 0.3, z1 + 2.5, L - 0.3, 3.4, z1 + 2.62, 'Shelter')
        for k in range(max(2, int(L / 3.0)) + 1):
            x = 0.4 + (L - 0.8) * k / max(2, int(L / 3.0))
            b.cyl(x, 0.45, z1, 0.05, 2.5, 'Iron', seg=5, caps=False)
            b.box(x - 0.03, 0.42, z1 + 0.95, min(L - 0.4, x + (L - 0.8) / max(2, int(L / 3.0))) + 0.03, 0.48, z1 + 1.0, 'Iron')




def slope_skin(b, lod=False):
    """The sides of the mound: bare dry earth, and the cobble pitching on the face below the Grand Gate (photos 19-21).
    A copy of the game's own terrain triangles (`native` of the ground file) 8 cm above them, so it can neither sink
    into the ground nor stand off it; left out on top (the earth skin is there) and wherever a baked road runs."""
    if not os.path.exists(_GROUND) or 'native' not in _G:
        return
    nat = _G['native']
    ox, oy, st, rows = nat['origin'][0], nat['origin'][1], nat['step'], nat['rows']
    run = {'S': 31.0, 'SW': 38.0, 'W': 42.0, 'N': 43.0, 'E': 26.0}        # crest to kerb on each side (brief, section 2)
    roads = eplan.site_obstacles(SITE, walks=False)
    # the ring road ends the mound: nothing beyond it is skinned. (Roads that climb the mound itself do not count.)
    ring_roads = [o for o in roads if all(inset(q[0], q[1]) < -6.0 for q in o[0])]
    c0 = centroid(CROWN)

    def beyond_road(x, y):
        L_ = hypot(c0[0] - x, c0[1] - y) or 1.0
        ux, uy = (c0[0] - x) / L_, (c0[1] - y) / L_
        d = 3.0
        while d < 70.0 and inset(x + ux * d, y + uy * d) < 0.0:
            if eplan.obstacle_hit((x + ux * d, y + uy * d), ring_roads, 0.0) is not None:
                return True
            d += 3.0
        return False
    k = 3 if lod else 1                                     # the far model takes every third lattice line
    V, idx, F = [], {}, {'Earth': [], 'StonePitch': []}

    def vid(c_, r_):
        if (c_, r_) not in idx:
            idx[(c_, r_)] = len(V)
            V.append((ox + c_ * st, oy + r_ * st, rows[r_][c_] + (0.3 if lod else 0.08)))
        return idx[(c_, r_)]
    for r_ in range(0, len(rows) - k, k):
        for c_ in range(0, len(rows[0]) - k, k):
            for tri in (((c_, r_), (c_ + k, r_), (c_ + k, r_ + k)), ((c_, r_), (c_ + k, r_ + k), (c_, r_ + k))):
                pts = [(ox + q[0] * st, oy + q[1] * st) for q in tri]
                cx, cy = sum(q[0] for q in pts) / 3, sum(q[1] for q in pts) / 3
                d_in = inset(cx, cy)
                if d_in > 2.0 or -d_in > run[side_of(cx, cy)] + 14.0:      # the ring road's sidewalk cuts it off before that
                    continue
                if any(eplan.obstacle_hit(q, roads, 0.3) is not None for q in pts + [(cx, cy)]) or beyond_road(cx, cy):
                    continue
                mk = 'StonePitch' if point_in_poly(cx, cy, STONE_PITCH) else 'Earth'
                if mk == 'Earth' and SLOPE_SKIN == 'pitch':
                    continue
                F[mk].append(tuple(vid(*q) for q in tri))
    for mk, faces in F.items():
        if faces:
            b.add(V, faces, mk, tint=0.97 if mk == 'Earth' else None, group=True)


def build_honeycomb(b, rng, zones, lod=False):
    """Mapped houses as before, then a ruin or a house on every plot ecit finds along the alleys."""
    import ecit
    importlib.reload(ecit)
    rings = []
    if INSIDE:
        mapped = [dict(ring=[tuple(q) for q in p_['ring']], name=p_['name'], state='restored', place=True) for p_ in INSIDE['places']
                  if not any(p_['name'].startswith(k) for k in SPECIAL) and 'Excavation' not in p_['name']]
        place_osm = {p_.get('osm') for p_ in INSIDE['places'] if p_.get('osm')}
        mapped += [dict(ring=[tuple(q) for q in h['ring']], name=None, state=h['state']) for h in INSIDE['houses']
                   if h.get('osm') and h.get('osm') not in place_osm]          # a named place is built once, as itself
        zones = zones + [[tuple(q) for q in INSIDE['main_street']['ring']]] + [[tuple(q) for q in q_['ring']] for q_ in INSIDE['plazas']]
        zones += [[tuple(q) for q in o['ring']] for o in INSIDE['open'] if (o.get('area_m2') or 0) > 60]
        zones += [[tuple(q) for q in p_['ring']] for p_ in INSIDE['places'] if 'Excavation' in p_['name']]
    else:
        mapped = [dict(ring=h['ring'], name=h['name'], state='restored') for h in HOUSES
                  if h['name'] not in ('مزگەوتی قەلای هەرکی', 'گەرماوی قەڵا', 'دەروازەی ئەحمەدیە', 'دەروازەی گەورە')]
    for h in mapped:
        c = centroid(h['ring'])
        # named places are always built (the antiques house stands just inside the gate complex's keep-out box)
        if not h.get('place') and (inset(*c) < 10.0 or any(point_in_poly(c[0], c[1], z) for z in zones[:3])):
            continue
        rr = ccw(h['ring'])
        if abs(area2(rr)) < 14:
            continue
        rings.append((h, rr))
    lanes = alleys()
    xs, ys = [p[0] for p in CROWN], [p[1] for p in CROWN]
    g = ecit.Grid(min(xs) - 5, min(ys) - 5, max(xs) + 5, max(ys) + 5)
    g.keep_outside(CROWN, inset=10.0)
    for l in lanes:
        g.fill_path(l['pts'], l['hw'])
    for z in zones:
        g.fill_poly(z)
    for _, rr in rings:
        g.fill_poly(rr, ecit.HOUSE)
    # a mapped house whose outline lies on the surveyed street or a square is moved off it (OSM and the orthophoto
    # disagree by a few metres here and there; the paving is the surer of the two) ...
    paved = ([[tuple(q) for q in INSIDE['main_street']['ring']]] + [[tuple(q) for q in q_['ring']] for q_ in INSIDE['plazas']]) if INSIDE else []
    street = [tuple(q) for q in INSIDE['main_street']['centreline']] if INSIDE else []

    def on_paving(r_):
        pts_ = list(r_) + [((r_[i][0] + r_[(i + 1) % len(r_)][0]) / 2, (r_[i][1] + r_[(i + 1) % len(r_)][1]) / 2) for i in range(len(r_))]
        return any(point_in_poly(q[0], q[1], pv) for pv in paved for q in pts_) or any(point_in_poly(q[0], q[1], r_) for pv in paved for q in pv)
    moved = []
    for h, rr in rings:
        if paved and on_paving(rr):
            cx, cy = centroid(rr)
            best = min(((seg_dist((cx, cy), a_, c_), a_, c_) for a_, c_ in zip(street, street[1:])), key=lambda t_: t_[0])
            a_, c_ = best[1], best[2]
            dx, dy = c_[0] - a_[0], c_[1] - a_[1]
            t_ = max(0.0, min(1.0, ((cx - a_[0]) * dx + (cy - a_[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            vx, vy = cx - (a_[0] + t_ * dx), cy - (a_[1] + t_ * dy)
            vl = hypot(vx, vy)
            if vl < 0.5:
                vx, vy, vl = -dy, dx, hypot(dx, dy)
            for k in range(1, 25):
                r2 = [(q[0] + vx / vl * 0.5 * k, q[1] + vy / vl * 0.5 * k) for q in rr]
                if not on_paving(r2):
                    h['moved'] = round(0.5 * k, 1)
                    rr = r2
                    break
            else:
                continue
        moved.append((h, rr))
    rings = moved
    # ... and one that reaches into an alley is drawn back out of it
    keep = []
    for h, rr in rings:
        r2 = rr
        for f in (1.0, 0.93, 0.86, 0.78, 0.7):
            cx, cy = centroid(rr)
            r2 = [(cx + (p[0] - cx) * f, cy + (p[1] - cy) * f) for p in rr]
            if all(min(seg_dist(p, a, c) - l['hw'] for l in lanes for a, c in zip(l['pts'], l['pts'][1:])) > 0.2 for p in r2):
                break
        else:
            continue
        keep.append((h, r2))
    rings = keep
    for hi, (h, rr) in enumerate(rings):
        r = random.Random(9000 + hi)
        z0 = plateau(*centroid(rr))
        big = abs(area2(rr)) > 150
        if h['state'] == 'restored' and not h.get('place') and centroid(rr)[0] < -40.0 and r.random() < 0.7:
            h['state'] = 'ruin'
        if h['state'] in ('ruin', 'rubble', 'bare'):
            h['H'] = ruin_ring(b, rr, z0, r, pick(r, [('Mud', 0.55), ('BrickOld', 0.45)]), r.uniform(0.88, 1.05), lod, low=h['state'] != 'ruin')
            continue
        mat_ = 'BrickW' if (h['name'] or r.random() < 0.35) else pick(r, [('BrickOld', 0.45), ('Mud', 0.4), ('Plaster', 0.15)])
        H = r.uniform(6.5, 8.5) if (h['name'] or (big and r.random() < 0.5)) else r.uniform(3.4, 5.6)
        sp = place_spec(h['name']) if h.get('place') else None
        if sp:
            H = sp[0]
            mat_ = 'BrickDark' if 'Carpets' in h['name'] else 'BrickW'
        h['H'] = H
        restored_house(b, rr, z0, H, mat_, r, lod, place=bool(h.get('place')), name=h['name'])
    if INSIDE:      # houses front the main street and the squares too: their edges come first, as one-sided lanes
        edges = [INSIDE['main_street']['ring']] + [q_['ring'] for q_ in INSIDE['plazas']]
        lanes = [dict(pts=(lambda r_: r_ + r_[:1])(ccw([tuple(q) for q in e_])), hw=0.1, sides=(-1,)) for e_ in edges] + lanes
    plots = ecit.make_plots(lanes, g, random.Random(33))
    what = state_at()
    for pi_, p in enumerate(plots):
        r = random.Random(12000 + pi_)
        mx, my = (p['p0'][0] + p['p1'][0]) / 2 + p['n'][0] * p['D'] / 2, (p['p0'][1] + p['p1'][1]) / 2 + p['n'][1] * p['D'] / 2
        z0 = plateau(mx, my)
        st = what(mx, my)
        if st in (None, 'restored') and mx < -40.0 and r.random() < 0.8:
            st = 'ruin'
        kind = ({'restored': 'restored', 'rubble': 'ruin', 'bare': 'ruin'}.get(st) or pick(r, [('ruin', 0.88), ('old', 0.12)])) if INSIDE else \
            pick(r, [('ruin', 0.62), ('old', 0.23), ('restored', 0.15)])
        p['low'] = st in ('rubble', 'bare')
        mat_ = (pick(r, [('Mud', 0.55), ('BrickOld', 0.35), ('BrickW', 0.1)]) if kind == 'ruin' else
                pick(r, [('BrickOld', 0.5), ('Mud', 0.3), ('Plaster', 0.2)]) if kind == 'old' else pick(r, [('BrickW', 0.7), ('BrickNew', 0.3)]))
        tint = r.uniform(0.88, 1.06)
        with b.at(T(p['p0'][0], p['p0'][1], 0), RZ(degrees(atan2(p['p1'][1] - p['p0'][1], p['p1'][0] - p['p0'][0])))):
            p['h'] = ruin_plot(b, p['L'], p['D'], z0, r, mat_, tint, lod, low=p['low']) if kind == 'ruin' else house_plot(b, p['L'], p['D'], z0, r, mat_, tint, lod, kind == 'restored')
        p['z0'] = z0
    return rings, plots


# ------------------------------------------------------- rev 5: the two ramps as built structures
# The way up: a paved road with a pale footway on its downhill side, a brick parapet that steps down with the slope
# (photo 27), and a plain retaining wall where the road is cut into the mound. The surface is the model's own - never
# below the ground - and is in the collider, so the player walks on it. `ground` is the visible ground as the game
# samples it (sites/erbil_citadel.ground.json); until that file exists it is the 1 m grid.

RAMPS2 = True
_GROUND = ROOT + '/sites/erbil_citadel.ground.json'


def _grid_fn(tr):
    ox, oy = tr['origin']
    st, rows = tr['step'], tr['rows']

    def f(x, y):
        fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
        fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
        cc, r = int(fx), int(fy)
        tx, ty = fx - cc, fy - r
        return ((rows[r][cc] * (1 - tx) + rows[r][cc + 1] * tx) * (1 - ty) + (rows[r + 1][cc] * (1 - tx) + rows[r + 1][cc + 1] * tx) * ty)
    return f


def _native_fn(nat):
    """The visible ground exactly: flat triangles on the game's own 3.90625 m lattice, each cell split along its
    south-west to north-east diagonal (the drawn terrain mesh and the physics heightfield are this same surface)."""
    ox, oy = nat['origin']
    st, rows = nat['step'], nat['rows']
    nc, nr = len(rows[0]), len(rows)

    def f(x, y):
        fx = min(max((x - ox) / st, 0.0), nc - 1.001)
        fy = min(max((y - oy) / st, 0.0), nr - 1.001)
        cc, r = int(fx), int(fy)
        tx, ty = fx - cc, fy - r
        sw, se, nw, ne = rows[r][cc], rows[r][cc + 1], rows[r + 1][cc], rows[r + 1][cc + 1]
        return sw + (se - sw) * tx + (ne - se) * ty if tx >= ty else sw + (ne - nw) * tx + (nw - sw) * ty
    return f


if os.path.exists(_GROUND):
    _G = json.load(open(_GROUND))
    ground = _native_fn(_G['native']) if 'native' in _G else _grid_fn(_G['terrain'])
    terrain = ground                # everything in this builder stands on the exact ground from here on
else:
    ground = terrain


def _ramp_stations(path, step=1.5):
    out = []
    for a, c in zip(path, path[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, round(L / step))
        for k in range(n):
            out.append((a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n))
    out.append(tuple(path[-1]))
    return out


def build_ramp(b, c, path, width, others=(), lod=False, end_z=None):
    """One ramp along `path` (foot first). `others` = (path, width) of ramps that join it: no wall across their mouths.
    The road follows the ramp the game's terrain already has: its height is the ground along the middle 3 m, eased, so it
    is as steep as the ground and no steeper, and meets the ground at both ends. Where a bank of the mound comes up
    through the road, the road ends there and the retaining wall stands at that edge. Returns (stations, heights)."""
    P = _ramp_stations([tuple(q) for q in path])
    n = len(P)
    hw = width / 2
    T_ = []
    for i in range(n):
        a, e = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        L = hypot(e[0] - a[0], e[1] - a[1]) or 1.0
        T_.append(((e[0] - a[0]) / L, (e[1] - a[1]) / L))
    N_ = [(-t[1], t[0]) for t in T_]                       # left of travel
    raw = [max(ground(P[i][0] + T_[i][0] * d_ + N_[i][0] * o, P[i][1] + T_[i][1] * d_ + N_[i][1] * o)
               for d_ in (-0.75, 0.0, 0.75) for o in (-1.5, -0.75, 0.0, 0.75, 1.5)) + 0.08 for i in range(n)]
    z = raw[:]
    for _ in range(3):                                     # ease out the creases of the ground, never dip below it
        z = [max(raw[i], (z[max(i - 1, 0)] + z[i] + z[min(i + 1, n - 1)]) / 3) for i in range(n)]
    # Where the mound has no level bench under the ramp (the whole east arm crosses a 34 degree slope), the road stands
    # up to 1.5 m above the ground on its centre line. At the foot it comes down to that ground over the first 6 m, so
    # nobody meets a ledge stepping on.
    dist = [0.0]
    for i in range(1, n):
        dist.append(dist[-1] + hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
    for i in range(n):
        cg = ground(*P[i]) + 0.08
        z[i] = cg + (z[i] - cg) * min(1.0, dist[i] / 6.0)
        if end_z is not None:                              # the top end meets the surface of the ramp it joins
            z[i] = end_z + (z[i] - end_z) * min(1.0, (dist[-1] - dist[i]) / 6.0)
    # the downhill side: the lower ground beside the road, by majority along the ramp
    low_left = sum(1 for i in range(n) if ground(P[i][0] + N_[i][0] * (hw + 3), P[i][1] + N_[i][1] * (hw + 3)) <
                   ground(P[i][0] - N_[i][0] * (hw + 3), P[i][1] - N_[i][1] * (hw + 3)))
    dn = 1.0 if low_left > n / 2 else -1.0                  # +1: downhill is to the left of travel

    def at(i, o):
        return (P[i][0] + N_[i][0] * o * dn, P[i][1] + N_[i][1] * o * dn)     # o > 0 towards the downhill side

    def reach(i, sgn):
        o = 1.5
        while o < hw and ground(*at(i, sgn * (o + 0.5))) <= z[i] + 0.04:
            o += 0.5
        return max(2.0, min(hw, o))
    ed = [reach(i, 1.0) for i in range(n)]                  # half widths: downhill, uphill
    eu = [reach(i, -1.0) for i in range(n)]
    ed = [min(ed[max(i - 1, 0)], ed[i], ed[min(i + 1, n - 1)]) for i in range(n)]
    eu = [min(eu[max(i - 1, 0)], eu[i], eu[min(i + 1, n - 1)]) for i in range(n)]

    def mouth(q):
        return any(min(seg_dist(q, a_, c_) for a_, c_ in zip(pth, pth[1:])) < w_ / 2 + 1.8 for pth, w_ in others)
    for i in range(n - 1):
        j = i + 1
        f0, f1 = max(-eu[i] + 1.5, ed[i] - 2.0), max(-eu[j] + 1.5, ed[j] - 2.0)      # the footway: the last 2 m downhill
        for (oa, ob), (oc, od), mk in (((-eu[i], f0), (-eu[j], f1), 'RampRoad'), ((f0, ed[i]), (f1, ed[j]), 'Paving')):
            (xa, ya), (xb, yb), (xc, yc), (xd, yd) = at(i, oa), at(j, oc), at(j, od), at(i, ob)
            # at the foot the road is eased down to the centre-line ground, and a cross-slope there buried its uphill
            # edge (1.6 m at the north way): no corner lies under the ground, the road tilts with the bank instead
            v = [(x_, y_, max(z_, ground(x_, y_) + 0.08)) for x_, y_, z_ in
                 ((xa, ya, z[i]), (xb, yb, z[j]), (xc, yc, z[j]), (xd, yd, z[i]))]
            for bb in (b, c):
                if bb is not None and not (bb is c and lod):
                    bb.face_to(v, None if bb is c else mk, (xa, ya, z[i] + 50.0))
        # the skirts are solid too: where the road stands above the ground the player walked in under it
        for bb, mk in ((b, 'BrickNew'), (c, None)):
            if bb is None or (bb is c and lod):
                continue                                   # the skirt down into the ground on the downhill side
            (xa, ya), (xb, yb) = at(i, ed[i]), at(j, ed[j])
            zb = min(ground(xa, ya), ground(xb, yb)) - 1.2
            bb.face_to([(xa, ya, zb), (xb, yb, zb), (xb, yb, z[j]), (xa, ya, z[i])], mk, at(i, ed[i] * 3) + (z[i],))
            (xa, ya), (xb, yb) = at(i, -eu[i]), at(j, -eu[j])          # uphill too, where the ground dips (by the gate)
            zb = min(ground(xa, ya), ground(xb, yb))
            if zb < min(z[i], z[j]) - 0.1:
                bb.face_to([(xa, ya, zb - 1.2), (xb, yb, zb - 1.2), (xb, yb, z[j]), (xa, ya, z[i])], mk, at(i, -eu[i] * 3) + (z[i],))
    for bb, mk in ((b, 'BrickNew'), (c, None)):            # both ends: a skirt under the cross edge (it floated 1-2 m)
        if bb is None or (bb is c and lod):
            continue
        for i, out in ((0, -3.0), (n - 1, 3.0)):
            (xa, ya), (xb, yb) = at(i, -eu[i]), at(i, ed[i])
            zb = min(ground(xa, ya), ground(xb, yb)) - 1.2
            bb.face_to([(xa, ya, zb), (xb, yb, zb), (xb, yb, max(z[i], ground(xb, yb) + 0.08)), (xa, ya, max(z[i], ground(xa, ya) + 0.08))],
                       mk, (P[i][0] + T_[i][0] * out, P[i][1] + T_[i][1] * out, z[i]))
    k = 0
    while k < n - 1:                                        # walls in 3 m pieces
        j = min(k + 2, n - 1)
        # downhill: the stepped brick parapet
        a, e = at(k, ed[k]), at(j, ed[j])
        if not mouth(((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)) and 1 <= k and j <= n - 2:
            top = max(z[k], z[j]) + 1.0
            zb = min(ground(*at(k, ed[k] + 0.6)), ground(*at(j, ed[j] + 0.6))) - 1.2
            for bb in (b, c):
                if bb is None:
                    continue
                p0, p1 = (e, a) if dn > 0 else (a, e)       # thickness to the outside
                rwall(bb, p0, p1, 0.45, zb, top, top, None if bb is c else 'BrickNew', grid=None if (lod or bb is c) else (1.5, 0.9))
            if b is not None and not lod and (k // 2) % 4 == 1:     # a lantern post on every fourth step
                q = at(k, ed[k] + 0.22)
                b.cyl(q[0], q[1], top, 0.05, 2.0, 'Iron', seg=5, caps=False)
                b.cbox(q[0], q[1], top + 2.0, 0.26, 0.26, 0.36, 'Lamp')
                b.cbox(q[0], q[1], top + 2.36, 0.34, 0.34, 0.05, 'Iron')
        # uphill: a plain retaining wall where the mound stands above the road
        a, e = at(k, -eu[k]), at(j, -eu[j])
        gh = max(ground(*at(k, -eu[k] - 1.5)), ground(*at(j, -eu[j] - 1.5)))
        if gh > max(z[k], z[j]) + 0.6 and not mouth(((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)) and 1 <= k and j <= n - 2:
            for bb in (b, c):
                if bb is None:
                    continue
                p0, p1 = (a, e) if dn > 0 else (e, a)
                rwall(bb, p0, p1, 0.4, min(z[k], z[j]) - 0.5, gh + 0.45, gh + 0.45, None if bb is c else 'RetWall')
        k = j
    return P, z


def build_ramps(b, c=None, lod=False):
    west, east = SITE['ramps'][0], SITE['ramps'][1]
    wp = [tuple(q) for q in west['path'][:-1]]              # foot -> junction -> gate vertex
    ep = [tuple(q) for q in east['path'][:3]]               # foot -> junction (the last stretch is the west arm's)
    Pw, zw = build_ramp(b, c, wp, west['width'], others=[(ep, east['width'])], lod=lod)
    j = min(range(len(Pw)), key=lambda i: hypot(Pw[i][0] - ep[-1][0], Pw[i][1] - ep[-1][1]))
    build_ramp(b, c, ep, east['width'], others=[(wp, west['width'])], lod=lod, end_z=zw[j])
    # the north way: the sett road that climbs the north-west flank to the Ahmadi Gate. The game's own road is not drawn
    # from Blender (-118.8, 136.8) upwards (pedestrian area), so the model carries it from there to the gate.
    north = next((r for r in SITE['baked']['roads'] if hypot(r['points'][0][0] + 118.8, r['points'][0][1] - 136.8) < 1.0), None)
    if north:
        pts = [tuple(q) for q in north['points']]
        k = min(range(len(pts)), key=lambda i: hypot(pts[i][0] + 38.2, pts[i][1] - 172.5))
        build_ramp(b, c, pts[:k + 1], 6.0, lod=lod)


# -------------------------------------------------------------------- ramps, small things

def ramp_walls(b, c=None, lod=False):
    """Brick parapet / retaining walls on the downhill edge of the two baked ramps."""
    for ramp in SITE['ramps']:
        path = [tuple(p) for p in ramp['path'][:-2]]
        off = ramp['width'] / 2 + 0.3
        for a, d in zip(path, path[1:]):
            L = hypot(d[0] - a[0], d[1] - a[1])
            t = ((d[0] - a[0]) / L, (d[1] - a[1]) / L)
            n = (t[1], -t[0])
            mid = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2)
            if n[0] * mid[0] + n[1] * mid[1] < 0:        # point away from the centre of the tell
                n = (-n[0], -n[1])
            k = max(1, int(L / 4.0))
            for j in range(k):
                p0 = (a[0] + t[0] * L * j / k, a[1] + t[1] * L * j / k)
                p1 = (a[0] + t[0] * L * (j + 1) / k, a[1] + t[1] * L * (j + 1) / k)
                q0 = (p0[0] + n[0] * off, p0[1] + n[1] * off)
                q1 = (p1[0] + n[0] * off, p1[1] + n[1] * off)
                top = max(terrain(*p0), terrain(*p1)) + 0.95
                bot = min(terrain(q0[0] + n[0], q0[1] + n[1]), terrain(q1[0] + n[0], q1[1] + n[1])) - 1.5
                ang = degrees(atan2(q1[1] - q0[1], q1[0] - q0[0]))
                Ls = hypot(q1[0] - q0[0], q1[1] - q0[1])
                for bb in (b, c):
                    if bb is None:
                        continue
                    with bb.at(T(q0[0], q0[1], 0), RZ(ang)):
                        bb.box(0, -0.25, bot, Ls, 0.25, top, None if bb is c else 'BrickNew', bottom=False,
                               grid=None if (lod or bb is c) else (2.0, 1.2))


def build_cannon(b, z0):
    """Small display cannon, muzzle towards -Y."""
    b.box(-0.45, -0.5, z0, 0.45, 0.9, z0 + 0.45, 'Timber')
    solid_box(b, -0.65, -0.5, z0, 0.65, 0.9, z0 + 0.95)
    for sx in (-0.55, 0.55):
        with b.at(T(sx, 0.1, z0 + 0.45), RY(90)):
            b.cyl(0, 0, -0.06, 0.45, 0.12, 'Timber', seg=10, smooth=False)
    b.tube([(0, 0.8, z0 + 0.7), (0, -1.5, z0 + 0.82)], 0.16, 'CannonIron', seg=8)


# ------------------------------------------------------------------------------ collider

def build_collider(c, units, mosque_rings, hammam_rings, ah, rings, lane, gate=True, minaret=True):
    for u in units:
        with c.at(T(u['a'][0], u['a'][1], 0), RZ(u['ang'])):
            L, zb = u['L'], u['zb']
            if u['ruin']:
                # the solid footing is drawn up to TOP + 0.6 under the whole ruin: without it the player walked the
                # terrain a metre under the drawn floor between the front and back walls
                c.box(0, 0, zb, L, u['depth'], TOP + 0.6, None, bottom=False)
                c.box(0, 0, TOP + 0.6, L, 0.85, TOP + u['H'], None, bottom=False)
                c.box(0, u['depth'] - 0.7, TOP + 0.6, L, u['depth'], TOP + u['H'] * 0.5, None, bottom=False)
            else:
                c.box(0, 0, zb, L, u['depth'], TOP + u['H'], None, bottom=False)
            # the battered plinth 0.9 m in front of the facade (walked into from the slope)
            c.add([(0, -0.9, zb), (L, -0.9, zb), (L, 0, TOP + 0.6), (0, 0, TOP + 0.6), (0, 0, zb), (L, 0, zb)],
                  [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2)], None)
            for bx_, bz_, br_ in u.get('butt', ()):
                r_ = br_ * 1.12
                half = [(bx_ + r_ * cos(radians(a_)), r_ * sin(radians(a_))) for a_ in range(180, 361, 30)]
                c.prism(half, zb, bz_, None)
    if gate:
        with c.at(T(GATE_P[0], GATE_P[1], 0), RZ(GATE_ROT)):
            build_gate_collider(c)
    for rr in mosque_rings:
        z0 = plateau(*centroid(rr))
        c.prism(rr, z0 - 1.0, z0 + 7.6, None)
    for rr in hammam_rings:
        z0 = plateau(*centroid(rr))
        c.prism(rr, z0 - 1.0, z0 + 3.4, None)
    if minaret:
        with c.at(T(17.3, 13.6, 0)):
            c.cbox(0, 0, TOP - 1.0, 3.1, 3.1, 8.0, None)
    if ah:
        with c.at(T(ah['c'][0], ah['c'][1], 0), RZ(ah['rot'])):
            z0 = plateau(*ah['c'])
            for sx in (-1, 1):
                x0, x1 = sorted((ah['w'] / 2 * sx, 3.3 * sx))
                c.box(x0, -ah['d'] / 2, z0 - 1.0, x1, ah['d'] / 2, z0 + 8.6, None, bottom=False)
    for h, rr in rings:
        z0 = plateau(*centroid(rr))
        c.prism(rr, z0 - 0.8, z0 + h['H'], None)
    for u in lane:
        if 'quad' in u:                 # a honeycomb plot: solid, so nobody slips behind the alley walls
            c.prism(u['quad'], u['z0'] - 0.6, u['z0'] + u['h'], None, cap=False)
            continue
        z0 = plateau(*u['mid'])
        with c.at(T(u['org'][0], u['org'][1], 0), RZ(u['ang'])):
            c.box(0, 0, z0 - 0.6, u['L'], 0.6 if u['ruin'] else 5.0, z0 + u['h'], None, bottom=False)


# ------------------------------------------------------------------------------- driver

# The orthophoto shows the pole's base ring at about (-6.5, -6) (it stood 42 m further south); the bake has a small
# roundabout there, so the pole stands in the centre of that loop and its base ring keeps inside the loop's sidewalk.
FLAG_AT = (-7.0, -6.0) if INSIDE else (-4.3, -8.8)      # the survey's base ring; the baked roundabout is gone with its roads
STATUE_AT = (14.5, -4.3)       # gate-local: by the inner edge of the east ramp


# The Citadel is two models on one frame, so that the 100k triangles of the inside are only drawn in full by a player who
# is on the mound: `erbil_citadel` (this file: the rim houses, both gates, the ramps, the tea house, the cobble face) and
# `erbil_citadel_inside` (build_erbil_citadel_inside.py sets PART: the ground of the top, the fabric, mosque, hammam,
# squares). PART = 'all' builds the two together.
PART = 'shell'


def build(ao=True, only=None):
    reset()
    palette(PAL)
    zones = special_zones()
    shell, inside = PART in ('all', 'shell'), PART in ('all', 'inside')
    out = []
    keep = {}
    SOLIDS.clear()
    for lod in (False, True):
        RECORD[0] = not lod
        b = B(seed=5)
        units, ah = [], None
        if shell:
            units = build_perimeter(b, random.Random(21), lod)
            with b.at(T(GATE_P[0], GATE_P[1], 0), RZ(GATE_ROT)):
                build_gate(b, lod)
                def gate_ground(cx_, cy_, hw_, hd_):
                    return [ground(*(b.M @ Vector((cx_ + ox_, cy_ + oy_, 0.0))).xy)
                            for ox_ in (-hw_, 0.0, hw_) for oy_ in (-hd_, 0.0, hd_)]
                # the pedestal sits on the slope: its top clears the uphill side, its foot reaches below the downhill side
                zs_ = gate_ground(STATUE_AT[0], STATUE_AT[1], 1.7, 1.6)
                with b.at(T(STATUE_AT[0], STATUE_AT[1], 0)):
                    build_statue(b, max(zs_), min(zs_))
                if not lod:
                    for cx_ in (6.5, 21.5):
                        # the ground here is the carved ramp edge, never level: each cannon stands on its own small pad
                        zs_ = gate_ground(cx_, -4.4, 0.8, 1.6)
                        b.box(cx_ - 0.8, -6.0, min(zs_) - 0.3, cx_ + 0.8, -2.8, max(zs_) + 0.12, 'Paving', bottom=False)
                        solid_box(b, cx_ - 0.8, -6.0, min(zs_) - 0.3, cx_ + 0.8, -2.8, max(zs_) + 0.12)
                        with b.at(T(cx_, -4.6, 0)):
                            build_cannon(b, max(zs_) + 0.12)
            ah = build_ahmadi(b, lod)
            if HONEY:
                teahouse(b, None, lod)
                if SLOPE_SKIN:
                    slope_skin(b, lod)
            (build_ramps if RAMPS2 else ramp_walls)(b, None, lod)
        mosque_rings, hammam_rings, rings, lane = [], [], [], []
        if inside:
            mosque_rings = build_mosque(b, lod)
            hammam_rings = build_hammam(b, lod)
            with b.at(T(FLAG_AT[0], FLAG_AT[1], 0)):
                build_flag(b, plateau(*FLAG_AT), lod)
            rings, lane = (build_honeycomb if HONEY else build_fabric)(b, random.Random(77), zones, lod)
            if HONEY:
                top_ground(b, lod)
                plaza_things(b, lod)
                for p_ in (INSIDE['places'] if INSIDE else []):
                    if 'Excavation' in p_['name']:
                        excavation(b, dig_ring([tuple(q) for q in p_['ring']]), lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=12, strength=0.5)
        out.append((o, b.tris()))
        if not lod:
            keep = dict(units=units, mosque=mosque_rings, hammam=hammam_rings, ah=ah, rings=rings, lane=lane)
    RECORD[0] = False
    collection_named('ExportLOD').hide_viewport = True
    c = B()
    build_collider(c, keep['units'], keep['mosque'], keep['hammam'], keep['ah'], keep['rings'], keep['lane'], gate=shell, minaret=inside)
    if shell:
        (build_ramps if RAMPS2 else ramp_walls)(None, c)
        if HONEY:
            teahouse(None, c)
    if inside:
        with c.at(T(FLAG_AT[0], FLAG_AT[1], 0)):
            zf_ = plateau(*FLAG_AT)                 # as build_flag draws it (TOP put the ring under the dome's ground)
            c.cyl(0, 0, zf_ - 0.6, 1.9, 0.95, None, seg=8)
            c.cbox(0, 0, zf_ - 0.6, 1.6, 1.6, 6.0, None)
        for p_ in (INSIDE['places'] if (INSIDE and HONEY) else []):
            if 'Excavation' in p_['name']:
                rr_ = dig_ring([tuple(q) for q in p_['ring']])
                c.prism(rr_, min(ground(*q) for q in rr_) - 0.6, max(ground(*q) for q in rr_) + 1.2, None, cap=False)
        if HONEY:                               # the player stands on the setts, not 9 cm inside them
            c.is_collider = True
            top_ground(c)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    # props solid on their own (export_lite.py drops a prop's collider with its drawn part on the lighter variants)
    cs = B()
    solids_collider(cs)
    solids_tris = cs.tris()
    if SOLIDS:
        sc = cs.emit('Collider_solids', 'Collider')
        sc.hide_render = True
        sc.hide_set(True)
    info = dict(id=ID, groundY=0, part=PART, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris() + solids_tris, solids=len(SOLIDS), perimeter_units=len(keep['units']),
                houses=len(keep['rings']), lane_units=len(keep['lane']),
                origin='frame centre of sites/erbil_citadel.json (world x 40.95, z -160.93), heading 180, absolute heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'})
    if shell:
        # the surveyed foot walls and trees; its pavings (ramps, terrace, main plaza) are rebuilt by this builder in rev 5
        eplan.add_site('erbil_citadel', SITE, info, skip=('paving',) if (HONEY and RAMPS2) else ())
    print(info)
    return out[0][0], info
