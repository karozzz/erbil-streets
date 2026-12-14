"""The old cemetery inside the L of Nishtiman Bazaar, downtown Erbil (OSM way 365039720, refs/nishtiman-mall 01, 02).

Absolute world heights (groundY 0) in the frame of sites/nishtiman_cemetery.json (Blender X east, Y north).
In the game this ground was a green meadow with trees, and read as a hole in the middle of the mall. In the city it is
the old Muslim burial ground the mall is wrapped round: dry earth, hundreds of low masonry tombs in rough rows, a few
walled family plots, old trees, a plain wall with open gates wherever it is not shut in by buildings.
The earth lies on the game's own ground triangles (sites/nishtiman_cemetery.ground.json `native`); the baked trees stay.
Tombs are plain: no lettering, no symbols. They are solid, the gates are too narrow for a car, and the place is a
no-weapon zone (src/content/landmarks.ts): nobody drives or fights over the graves.
"""
import json
import random
from math import sin, cos, pi, radians, degrees, atan2, hypot, floor, ceil

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'nishtiman_cemetery'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/nishtiman_cemetery.json'))
_NAT = json.load(open(ROOT + '/sites/nishtiman_cemetery.ground.json'))['native']
RAW = ccw([tuple(p) for p in SITE['footprint']['blender']])
EDGE = 1.2                                   # the earth and the wall keep this far inside the surveyed outline
NEAR = 9.0                                   # no boundary wall this close to a building: the building shuts the ground in
# the mall model's own back walls (its outline in its own frame, moved into this one)
_MF = json.load(open(ROOT + '/sites/nishtiman_mall.json'))['frame']
_MALL = [(x + _MF['cx'] - SITE['frame']['cx'], y - _MF['cz'] + SITE['frame']['cz'])
         for x, y in json.load(open(ROOT + '/models/nishtiman_mall.json'))['outline']]


def _to_mall(ring):
    """The surveyed outline runs 3-7 m off the mall's back walls: within NEAR of them the earth goes right up to the wall
    (0.3 m short of it), so no strip of meadow is left behind the building."""
    out = []
    for a, e in zip(ring, ring[1:] + ring[:1]):
        n = max(1, round(hypot(e[0] - a[0], e[1] - a[1]) / 5.0))
        for k in range(n):
            p = (a[0] + (e[0] - a[0]) * k / n, a[1] + (e[1] - a[1]) * k / n)
            best = None
            for s0, s1 in zip(_MALL, _MALL[1:] + _MALL[:1]):
                dx, dy = s1[0] - s0[0], s1[1] - s0[1]
                t = max(0.0, min(1.0, ((p[0] - s0[0]) * dx + (p[1] - s0[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
                q = (s0[0] + dx * t, s0[1] + dy * t)
                d = hypot(p[0] - q[0], p[1] - q[1])
                if best is None or d < best[0]:
                    best = (d, q)
            d, q = best
            out.append((q[0] + (p[0] - q[0]) / d * 0.3, q[1] + (p[1] - q[1]) / d * 0.3) if 0.3 < d < NEAR else p)
    return out


RING = _to_mall(eplan.inset_ring(RAW, EDGE))
EARTH_OFF = 0.06                             # earth above the baked ground (it lies on the same triangles: no z-fight)
AXIS = -14.0                                 # long axis of a tomb, degrees from east: across the qibla (about 194 deg from Erbil)
WALL_H, GATE_W = 1.9, 2.2                    # boundary wall; a gate a person walks through and a car does not fit

PAL = {
    'Earth': dict(colour='#93805e', jitter=0.05, noise=0.08),
    'Tomb0': dict(colour='#b9b2a2', jitter=0.08, noise=0.05),       # weathered cement render
    'Tomb1': dict(colour='#d8d2c2', jitter=0.06, noise=0.04),       # whitewash
    'Tomb2': dict(colour='#a3957c', jitter=0.08, noise=0.06),       # bare old brick and mud plaster
    'Stone': dict(colour='#c4bba6', jitter=0.05, noise=0.04),
    'WallStone': dict(colour='#b7a98c', jitter=0.05, noise=0.05, detail='stone'),
    'WallCap': dict(colour='#cfc6b2', jitter=0.03),
}

_TREES = [tuple(p['at']) for p in SITE['baked']['props'] if p['type'].startswith('tree')]
_BUILT = [[tuple(q) for q in bb['outline']] for bb in SITE['baked']['buildings']] + [_MALL]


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


def dseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
    return hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def ring_dist(p, ring):
    return min(dseg(p, a, c) for a, c in zip(ring, ring[1:] + ring[:1]))


def built_dist(p):
    """Distance to the nearest baked building (0 inside one)."""
    best = 1e9
    for o in _BUILT:
        if point_in_poly(p[0], p[1], o):
            return 0.0
        best = min(best, ring_dist(p, o))
    return best


def _half(poly, a, c):
    """Sutherland-Hodgman: the part of a polygon left of the line a -> c."""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        sp = (c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0])
        sq = (c[0] - a[0]) * (q[1] - a[1]) - (c[1] - a[1]) * (q[0] - a[0])
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def earth(b, off, coarse=1):
    """Bare earth over the whole ground, cut on the terrain's own triangles so it lies `off` above them everywhere.
    `coarse` (the far model): every `coarse`-th lattice line only; it then follows the ground roughly, which `off` has
    to cover."""
    ox, oy = _NAT['origin']
    st = _NAT['step'] * coarse
    xs, ys = [p[0] for p in RING], [p[1] for p in RING]
    V, F, idx = [], [], {}

    def vid(p):
        k = (round(p[0], 2), round(p[1], 2))
        if k not in idx:
            idx[k] = len(V)
            V.append((p[0], p[1], terrain(p[0], p[1]) + off))
        return idx[k]
    for i in range(int(floor((min(xs) - ox) / st)), int(ceil((max(xs) - ox) / st))):
        for j in range(int(floor((min(ys) - oy) / st)), int(ceil((max(ys) - oy) / st))):
            x0, y0 = ox + i * st, oy + j * st
            cell = eplan._clip(RING, x0, y0, x0 + st, y0 + st)
            if len(cell) < 3:
                continue
            for a, c in (((x0, y0), (x0 + st, y0 + st)), ((x0 + st, y0 + st), (x0, y0))):      # the two triangles of the cell
                tri = _half(cell, a, c)
                if len(tri) < 3 or abs(area2(tri)) < 0.02:
                    continue
                ids = [vid(p) for p in ccw(tri)]
                for k in range(1, len(ids) - 1):
                    f = (ids[0], ids[k], ids[k + 1])
                    (ax, ay, _), (bx, by, _), (cx_, cy_, _) = (V[q] for q in f)
                    longest = max(hypot(bx - ax, by - ay), hypot(cx_ - bx, cy_ - by), hypot(ax - cx_, ay - cy_), 1e-6)
                    if len(set(f)) == 3 and abs((bx - ax) * (cy_ - ay) - (by - ay) * (cx_ - ax)) / longest > eplan.SLIVER:
                        F.append(f)
    b.add(V, F, 'Earth', group=True)


def boundary(b, c, lod):
    """A plain stone wall on every stretch that no building shuts in, with an open gate in the middle of each long run.
    Returns the gates (x, y)."""
    pts = []
    for a, e in zip(RING, RING[1:] + RING[:1]):
        n = max(1, round(hypot(e[0] - a[0], e[1] - a[1]) / 4.0))
        pts += [(a[0] + (e[0] - a[0]) * k / n, a[1] + (e[1] - a[1]) * k / n) for k in range(n)]
    n = len(pts)
    free = [built_dist(((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2)) > NEAR for i in range(n)]
    if all(free) or not any(free):
        runs = [list(range(n))] if all(free) else []
    else:
        start = next(i for i in range(n) if free[i] and not free[i - 1])
        runs, cur = [], []
        for k in range(n):
            i = (start + k) % n
            if free[i]:
                cur.append(i)
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
    gates = []
    for run in runs:
        line = [pts[i] for i in run] + [pts[(run[-1] + 1) % n]]
        S = [0.0]
        for a, e in zip(line, line[1:]):
            S.append(S[-1] + hypot(e[0] - a[0], e[1] - a[1]))
        gate = (S[-1] / 2 - GATE_W / 2, S[-1] / 2 + GATE_W / 2) if S[-1] > 24.0 else None

        def at(s):
            k = max(0, min(len(line) - 2, next((q for q in range(len(S) - 1) if S[q + 1] >= s), len(line) - 2)))
            t = (s - S[k]) / ((S[k + 1] - S[k]) or 1.0)
            return (line[k][0] + (line[k + 1][0] - line[k][0]) * t, line[k][1] + (line[k + 1][1] - line[k][1]) * t)
        cuts = sorted(set(S + (list(gate) if gate else [])))
        for s0, s1 in zip(cuts, cuts[1:]):
            if s1 - s0 < 0.05 or (gate and gate[0] - 1e-6 <= s0 and s1 <= gate[1] + 1e-6):
                continue
            eplan._wall(b, c, at(s0), at(s1), 0.35, None, WALL_H, terrain, 'WallStone', cap='WallCap')
        if gate:
            gates.append(at(S[-1] / 2))
            for s in gate:                                   # gate piers
                x, y = at(s)
                z = terrain(x, y)
                b.box(x - 0.3, y - 0.3, z - 0.4, x + 0.3, y + 0.3, z + WALL_H + 0.45, 'WallStone', top='WallCap', bottom=False)
                if c is not None:
                    c.box(x - 0.3, y - 0.3, z - 0.4, x + 0.3, y + 0.3, z + WALL_H + 0.45, None, bottom=False)
    return gates


def tombs(b, c, paths):
    """Low masonry tombs in rough rows across the qibla, block by block; some blocks are family plots inside a low
    wall. Paths from the gates, the trees and the small buildings stay clear."""
    rng = random.Random(11)
    ca, sa = cos(radians(AXIS)), sin(radians(AXIS))
    inner = RING

    def loc(u, v):
        return (u * ca - v * sa, u * sa + v * ca)

    def clear(p, r):
        return (point_in_poly(p[0], p[1], inner) and ring_dist(p, inner) > r + 2.0 and all(hypot(p[0] - t[0], p[1] - t[1]) > r + 0.9 for t in _TREES)
                and built_dist(p) > r + 1.2 and all(dseg(p, a, e) > r + 1.5 for a, e in paths))

    BU, BV = 13.4, 11.2
    count = plots = 0
    for bi in range(-16, 17):
        for bj in range(-16, 17):
            dens = rng.choice((0.0, 0.15, 0.3, 0.5, 0.8))
            walled = dens >= 0.5 and rng.random() < 0.35
            u0, v0 = bi * BU, bj * BV
            if walled:
                # a family plot: a low wall round the block, open for 1.6 m on its south side
                cr = [loc(u0 + 0.7, v0 + 0.5), loc(u0 + BU - 0.7, v0 + 0.5), loc(u0 + BU - 0.7, v0 + BV - 0.5), loc(u0 + 0.7, v0 + BV - 0.5)]
                g0, g1 = loc(u0 + BU / 2 - 0.8, v0 + 0.5), loc(u0 + BU / 2 + 0.8, v0 + 0.5)
                if all(clear(p, 0.3) for p in cr) and all(clear(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), 0.3) for p, q in zip(cr, cr[1:] + cr[:1])):
                    for a, e in ((cr[0], g0), (g1, cr[1]), (cr[1], cr[2]), (cr[2], cr[3]), (cr[3], cr[0])):
                        eplan._wall(b, c, a, e, 0.25, None, 0.75, terrain, 'Tomb2', cap='Stone')
                    plots += 1
                else:
                    walled = False
            for i in range(3):
                for j in range(4):
                    if rng.random() > dens:
                        continue
                    u = u0 + 1.9 + 3.6 * i + 1.05 + rng.uniform(-0.25, 0.25)
                    v = v0 + 1.5 + 2.4 * j + 0.45 + rng.uniform(-0.2, 0.2)
                    p = loc(u, v)
                    if not clear(p, 1.2):
                        continue
                    L, W = rng.uniform(1.8, 2.2), rng.uniform(0.7, 0.95)
                    h = rng.choice((0.55, 0.55, 0.6, 0.7, 0.8))      # over the 0.38 m a walker steps up: nobody climbs onto a tomb
                    m = 'Tomb%d' % rng.randrange(3)
                    zs = [terrain(p[0] + du * ca - dv * sa, p[1] + du * sa + dv * ca) for du in (-L / 2, L / 2) for dv in (-W / 2, W / 2)]
                    z0, z1 = min(zs) - 0.25, max(zs) + h
                    with b.at(T(p[0], p[1], 0), RZ(AXIS + rng.uniform(-4.0, 4.0))):
                        Mt = b.M.copy()
                        b.box(-L / 2, -W / 2, z0, L / 2, W / 2, z1, m, bottom=False)
                        # head stone (and on most a smaller foot stone): thin plain slabs, nothing written on them
                        hs = rng.uniform(0.35, 0.6)
                        b.add([(-L / 2 + 0.08, -W * 0.3, z1), (-L / 2 + 0.08, W * 0.3, z1), (-L / 2 + 0.08, W * 0.3, z1 + hs), (-L / 2 + 0.08, -W * 0.3, z1 + hs)],
                              [(0, 1, 2, 3), (3, 2, 1, 0)], 'Stone')
                        if rng.random() < 0.6:
                            b.add([(L / 2 - 0.08, -W * 0.22, z1), (L / 2 - 0.08, W * 0.22, z1), (L / 2 - 0.08, W * 0.22, z1 + hs * 0.6), (L / 2 - 0.08, -W * 0.22, z1 + hs * 0.6)],
                                  [(0, 1, 2, 3), (3, 2, 1, 0)], 'Stone')
                    c.stack.append(Mt)
                    c.box(-L / 2, -W / 2, z0, L / 2, W / 2, z1, None, bottom=False)
                    c.stack.pop()
                    count += 1
    return count, plots


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    count = plots = 0
    gates = []
    for lod in (False, True):
        b = B(seed=4)
        # the far model is the earth alone, on every fourth lattice line and 0.4 m up (it follows the ground only roughly):
        # about 450 triangles. With the wall and a finer cut it broke the triangle ceilings of the Low tier seen from the
        # Citadel and of Medium at Shar Park (tests/unit/frameBudget.test.ts).
        earth(b, 0.4 if lod else EARTH_OFF, 4 if lod else 1)
        if not lod:
            gates = boundary(b, c, lod)
            # a path from every gate to the middle of the ground stays free of tombs
            mid = (sum(p[0] for p in RING) / len(RING), sum(p[1] for p in RING) / len(RING))
            hub = min(((mid[0] + dx, mid[1] + dy) for dx in range(-40, 41, 10) for dy in range(-40, 41, 10)
                       if point_in_poly(mid[0] + dx, mid[1] + dy, RING)), key=lambda q: hypot(q[0] - mid[0], q[1] - mid[1]))
            count, plots = tombs(b, c, [(g, hub) for g in gates])
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao and not lod:
            bake_ao(o, dist=2.5, rays=8, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), tombs=count, family_plots=plots,
                gates=[(round(x, 1), round(y, 1)) for x, y in gates], revision=1,
                outline=[(round(x, 1), round(y, 1)) for x, y in RING],
                origin='frame centre of sites/nishtiman_cemetery.json (world x %.2f, z %.2f), heading 180, absolute world heights'
                       % (SITE['frame']['cx'], SITE['frame']['cz']),
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['The old Muslim cemetery inside the L of Nishtiman Bazaar (OSM way 365039720), as on the 2025 orthophoto: bare '
                       'earth, low plain tombs, walled family plots, a boundary wall with open gates where no building shuts it in.',
                       'Hide nothing and clear nothing: the baked trees and the four small baked buildings inside stay. The earth lies '
                       '%.2f m over the baked ground on the terrain\'s own triangles.' % EARTH_OFF,
                       'Culture: tombs are plain (no lettering, no symbols) and solid; gates %.1f m wide (no cars); a no-weapon zone '
                       'covers the ground (landmarks.ts). G to review.' % GATE_W])
    print(info)
    return out[0][0], info
