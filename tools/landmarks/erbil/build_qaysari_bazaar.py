"""Qaysari Bazaar, Erbil — built in live Blender from refs/qaysari-bazaar (25 photos + aerial).

Absolute world heights (groundY 0) in the frame of sites/qaysari_bazaar.json (Blender XY = site frame).
The whole block south of the citadel: a two-storey buff-brick arcade of pointed arches on the north and east
fronts with the diamond "XXXX" band under the parapet and tall framed portals where the lanes come out, plain
shop fronts on the west and south; inside, every baked footway becomes a covered lane between two-storey shop
walls under a pointed brick vault with skylight slots (the lanes stay open and walkable on the baked ground),
and a round domed room stands wherever lanes end, meet or cross; flat roofs of different heights between the
lanes, the grid of small domes in the south, a stepped corner block.
The fronts stand on the block's outline pulled back behind the sidewalks of the streets round it (the OSM
outline overlaps the baked streets). Everything stands on the ground of its own spot; walls run below the lowest
ground. No lettering.
"""
import bisect
import json
import random

import numpy as np
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'qaysari_bazaar'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/qaysari_bazaar.json'))
_TR = SITE['terrain']
_FINE = eplan.fine_terrain(SITE)    # 1 m ground grid: this site is steep, the 5 m sheet is up to 1.5 m off
FP_RAW = [tuple(p) for p in SITE['footprint']['blender']]
BASE = _TR['inside']['min'] - 1.5
LANE_W, SPRING, CROWN = 3.0, 6.5, 3.3            # half width of a lane, springing height, rise of the vault
H_FRONT = 9.0

PAL = {
    'Brick': dict(colour='#c9aa76', jitter=0.05, noise=0.05, detail='brick'),       # warm buff yellow brick (photos 05-07, 12-17)
    'BrickIn': dict(colour='#c19f6a', jitter=0.06, noise=0.05, detail='brick'),
    'BrickLight': dict(colour='#dcc596', jitter=0.03),
    'BrickShade': dict(colour='#867669', jitter=0.04),
    'VaultOut': dict(colour='#b3af9b', jitter=0.04, noise=0.04),
    'RoofFlat': dict(colour='#bbbaa9', jitter=0.07, noise=0.05),
    'ShopDark': dict(colour='#2b2620'),
    'Pane': dict(colour='#5d6d7a', rough=0.25),                  # upper-floor window glass
    'Shutter': dict(colour='#9a9c98', jitter=0.08),
    'Timber': dict(colour='#8a5a2b', rough=0.7),
    'Sky': dict(colour='#fff6dc', emit=1.0),
    'Tarp': dict(colour='#2f5fb0', jitter=0.08),
    'Grey': dict(colour='#8f9498', rough=0.6, jitter=0.06),
    'Dome': dict(colour='#d6d2c0', jitter=0.03, texture='plaster'),
    'Lamp': dict(colour='#ffcf73', emit=2.5),
    'Iron': dict(colour='#3a3530', rough=0.5, metal=0.6),
    # goods in the shop bays: generic, no lettering
    'GoodsRed': dict(colour='#a8402a', jitter=0.08),      # paprika, chilli
    'GoodsYellow': dict(colour='#d39b26', jitter=0.08),   # turmeric, sweets
    'GoodsGreen': dict(colour='#6d7a3a', jitter=0.08),    # dried herbs
    'GoodsSack': dict(colour='#cdb98f', jitter=0.06),     # jute sacks
    'GoodsHoney': dict(colour='#c07a14', rough=0.3),      # honey jars
    'GoodsCloth': dict(colour='#7a3d6e', jitter=0.35),    # fabric rolls (jitter gives each roll its own colour)
}
PAL.update(SHOP_PAL)                                  # elib.shop_bay: lit shop niches, shutters, shelf goods


def goods(b, L, k):
    """A stall in front of a shop bay (local frame of a lane wall, lane side at -y): spice sacks, fabric rolls, or a table
    of honey jars and sweets trays. Out to 1.1 m from the wall, so the middle of the 6 m lane stays clear."""
    x = L / 2
    kind = k % 4
    if kind == 0:
        for i, m in enumerate(('GoodsRed', 'GoodsYellow', 'GoodsGreen')):
            b.cbox(x - 0.9 + 0.6 * i, -0.65, Z0[0], 0.5, 0.5, 0.55, 'GoodsSack', top=m, bottom=False)
    elif kind == 1:
        for i in range(3):
            b.bar((x - 0.7 + 0.7 * i, -0.35, Z0[0]), (x - 0.7 + 0.7 * i, -0.55, Z0[0] + 1.6), 0.3, 'GoodsCloth')
    elif kind == 2:
        b.cbox(x, -0.6, Z0[0], 2.0, 0.8, 0.8, 'Timber', bottom=False)
        b.rect((x - 0.9, -0.9, Z0[0] + 0.86), (0.8, 0, 0), (0, 0.6, 0), 'GoodsYellow')
        for i in range(2):
            b.cyl(x + 0.3 + 0.35 * i, -0.6, Z0[0] + 0.8, 0.1, 0.24, 'GoodsHoney', seg=4)
    # kind 3: an open bay with nothing out front


def goods_solid(c, L, k):
    """The collider of goods(b, L, k): the player walked through sacks, cloth rolls and the sweets tables."""
    x, z = L / 2, Z0[0]
    kind = k % 4
    if kind == 0:
        c.box(x - 1.15, -0.9, z - 0.3, x + 0.55, -0.4, z + 0.55, None, bottom=False)
    elif kind == 1:
        c.box(x - 0.85, -0.7, z - 0.3, x + 0.85, -0.2, z + 1.6, None, bottom=False)
    elif kind == 2:
        c.box(x - 1.0, -1.0, z - 0.3, x + 1.0, -0.2, z + 0.86, None, bottom=False)


Z0 = [0.0]                                                # ground under the bay being dressed (goods() reads it)
def terrain(x, y):
    ox, oy = _FINE['origin']
    st, rows = _FINE['step'], _FINE['rows']
    fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
    fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
    c, r = int(fx), int(fy)
    tx, ty = fx - c, fy - r
    return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
            (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)


def dseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    l2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def resample(pts, step):
    out = [pts[0]]
    for a, c in zip(pts, pts[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, round(L / step))
        out += [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


# The OSM outline of the block overlaps the baked streets round it (on the east it reaches past the centre line), so the
# fronts stand on a pulled-back outline: behind the carriageway + sidewalk of every perimeter street and behind the
# walks that run along the edge. Lanes (footways through the block) do not count: they get portals.
def _raw_depth(p):
    """How far inside the raw outline a point lies (0 outside it)."""
    if not point_in_poly(p[0], p[1], FP_RAW):
        return 0.0
    return min(dseg(p, a, c) for a, c in zip(FP_RAW, FP_RAW[1:] + FP_RAW[:1]))


def _is_lane(w):
    """A footway that goes through the block. One that only runs along its edge (never 10 m in: the paths along the
    south, east and west sides) is the pavement in front of the facade and the fronts stand behind it. Read as lanes,
    those paths ran on the front line itself, so bay after bay of the park-side front was left open with no piers and
    no back wall, and one walked straight into the hollow middle of the block."""
    return (w.get('kind') == 'footway' and w.get('insideM', 0) > 5
            and max(_raw_depth(p) for p in resample([tuple(q) for q in w['points']], 2.0)) > 10.0)


_OB = np.array([(a[0], a[1], c[0], c[1], d) for pts, d in
                [(r['points'], r['width'] / 2 + r.get('sidewalk', 0) + 1.0) for r in SITE['baked']['roads'] if r.get('insideM', 0) <= 5] +
                [(w['points'], w.get('width', 2.5) / 2 + 1.5) for w in SITE['baked']['walks']
                 if not _is_lane(w)]
                for a, c in zip(pts, pts[1:])])


def street_clear(x, y, extra=0.0):
    ax, ay, cx, cy, d = _OB.T
    dx, dy = cx - ax, cy - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0.0, 1.0)
    return bool(np.all(np.hypot(x - ax - t * dx, y - ay - t * dy) >= d + extra))


def _simplify(pts, tol):
    """Douglas-Peucker on an open run of points."""
    if len(pts) < 3:
        return pts
    k, dmax = 0, 0.0
    for i in range(1, len(pts) - 1):
        d = dseg(pts[i], pts[0], pts[-1])
        if d > dmax:
            k, dmax = i, d
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return _simplify(pts[:k + 1], tol)[:-1] + _simplify(pts[k:], tol)


def _pulled_back(raw, n=720, step=0.2, tol=0.6):
    """Seen from the middle of the block, the farthest point on every ray that is inside the raw outline and clear of the
    streets; the block is star-shaped from there, so the result cannot cross itself. Clockwise, like the raw outline."""
    cx, cy = sum(p[0] for p in raw) / len(raw), sum(p[1] for p in raw) / len(raw)
    assert point_in_poly(cx, cy, raw) and street_clear(cx, cy)
    out = []
    for k in range(n):
        a = -2 * pi * k / n
        ux, uy = cos(a), sin(a)
        r = 0.0
        for p, q in zip(raw, raw[1:] + raw[:1]):                 # farthest crossing of the ray with the raw outline
            ex, ey = q[0] - p[0], q[1] - p[1]
            den = ux * ey - uy * ex
            if abs(den) < 1e-9:
                continue
            t = ((p[0] - cx) * ey - (p[1] - cy) * ex) / den
            u = ((p[0] - cx) * uy - (p[1] - cy) * ux) / den
            if t > r and -1e-6 <= u <= 1 + 1e-6:
                r = t
        while r > 5.0 and not (point_in_poly(cx + ux * r, cy + uy * r, raw) and street_clear(cx + ux * r, cy + uy * r)):
            r -= step
        out.append((cx + ux * r, cy + uy * r))
    h = len(out) // 2
    ring = _simplify(out[:h + 1], tol)[:-1] + _simplify(out[h:] + out[:1], tol)[:-1]
    return [(round(x, 2), round(y, 2)) for x, y in ring]


FP = _pulled_back(FP_RAW)

# lanes = the baked footways (crowd walks) that run through the block; the service road on the west is one too
LANES = [[tuple(p) for p in w['points']] for w in SITE['baked']['walks'] if _is_lane(w)]
N_WALKS = len(LANES)
LANES += [[tuple(p) for p in r['points']] for r in SITE['baked']['roads'] if r.get('insideM', 0) > 5]
GALLERY = 7.6                                    # depth of the open gallery behind the perimeter fronts
PLAIN_T = SHOP_D + 0.04                          # a plain shop front is this thick: its back skin stands behind the niches


def edge_dist(p):
    return min(dseg(p, a, c) for a, c in zip(FP, FP[1:] + FP[:1]))


def inside(p, margin=0.0):
    return point_in_poly(p[0], p[1], FP) and (margin <= 0 or edge_dist(p) > margin)


def _arcade_side(p):
    """Is the nearest front of the block an arcade front (one that faces north or east, with the open gallery behind
    it)? The other fronts are plain shop fronts with nothing open behind them."""
    best, out = 1e9, False
    for a, c in zip(FP, FP[1:] + FP[:1]):
        d = dseg(p, a, c)
        if d < best:
            L = hypot(c[0] - a[0], c[1] - a[1]) or 1.0
            best, out = d, ((c[0] - a[0]) / L > 0.55 or -(c[1] - a[1]) / L > 0.5)
    return out


# Only the "deep" parts of the lanes get walls and a vault: behind an arcade front they begin behind its gallery, behind
# a plain front 1 m in (begun 8 m in there too, the lane had no walls on that stretch and stood open to the hollow
# middle of the block on both sides). Where a lane crosses the outline there is a portal.
_PTS = [resample(l, 1.5) for l in LANES]
_DEEP = [[inside(p, GALLERY + 0.6 if _arcade_side(p) else 1.0) for p in pts] for pts in _PTS]
_SEGS = [(i, a, c) for i, pts in enumerate(_PTS) for k, (a, c) in enumerate(zip(pts, pts[1:])) if _DEEP[i][k] and _DEEP[i][k + 1]]
_HUG = [p for i, pts in enumerate(_PTS) for k, p in enumerate(pts) if inside(p) and not _DEEP[i][k]]
CROSS = [((a[0] + c[0]) / 2, (a[1] + c[1]) / 2) for pts in _PTS for a, c in zip(pts, pts[1:]) if inside(a) != inside(c)]


_ALL = [(a, c) for pts in _PTS for a, c in zip(pts, pts[1:])]


def crosses(p, q):
    """Does any piece of a baked walk cross the segment p-q?"""
    def side(a, b_, c):
        return (b_[0] - a[0]) * (c[1] - a[1]) - (b_[1] - a[1]) * (c[0] - a[0])
    for a, c in _ALL:
        if max(a[0], c[0]) < min(p[0], q[0]) - 0.1 or min(a[0], c[0]) > max(p[0], q[0]) + 0.1:
            continue
        if side(p, q, a) * side(p, q, c) <= 0 and side(a, c, p) * side(a, c, q) <= 0:
            return True
    return False


def touches(p, q, d=1.1):
    """Does a baked walk pass within d of the segment p-q (crossing it or grazing its ends)?"""
    return any(dseg(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2), p, q) < d for a, c in _ALL)


def walk_dist(p):
    return min(dseg(p, a, c) for a, c in _ALL)


def lane_dist(p, skip=None):
    return min((dseg(p, a, c) for i, a, c in _SEGS if i != skip), default=1e9)


def own_dist(p, li):
    return min((dseg(p, a, c) for i, a, c in _SEGS if i == li), default=1e9)


RD, HC = 5.1, CROWN + 0.9                         # smallest drum radius of a crossing room, its height above the springing
HAUNCH = 4.5                                      # width of the flat soffit beside a vault
ROOF_CLEAR = LANE_W + 2.25                        # a 3 m roof cell whose centre is this far from a lane cannot reach into it


def _seg_x(a, c, e, f):
    d1x, d1y, d2x, d2y = c[0] - a[0], c[1] - a[1], f[0] - e[0], f[1] - e[1]
    den = d1x * d2y - d1y * d2x
    if abs(den) < 1e-9:
        return None
    t = ((e[0] - a[0]) * d2y - (e[1] - a[1]) * d2x) / den
    u = ((e[0] - a[0]) * d1y - (e[1] - a[1]) * d1x) / den
    return (a[0] + t * d1x, a[1] + t * d1y) if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0 else None


def _nodes():
    """Where lanes end, meet or cross, deep inside the block: each gets a domed crossing room."""
    out = []

    def add(p):
        if inside(p, GALLERY + 0.6) and all(hypot(p[0] - q[0], p[1] - q[1]) > 4.0 for q in out):
            out.append((round(p[0], 2), round(p[1], 2)))
    for pts in _PTS:
        add(pts[0])
        add(pts[-1])
    for k, (i, a, c) in enumerate(_SEGS):
        for j, e, f in _SEGS[k + 1:]:
            if j == i or max(a[0], c[0]) < min(e[0], f[0]) or min(a[0], c[0]) > max(e[0], f[0]) \
                    or max(a[1], c[1]) < min(e[1], f[1]) or min(a[1], c[1]) > max(e[1], f[1]):
                continue
            x = _seg_x(a, c, e, f)
            if x:
                add(x)
    return out


NODES = _nodes()


def _arc(pts):
    S = [0.0]
    for a, q in zip(pts, pts[1:]):
        S.append(S[-1] + hypot(q[0] - a[0], q[1] - a[1]))
    return S


_S = [_arc(pts) for pts in _PTS]


def _station(li, nd, tol=1.5):
    """Arc length along lane li of its point nearest to nd, or None if the lane does not pass through nd."""
    pts, S, best = _PTS[li], _S[li], None
    for k, (a, q) in enumerate(zip(pts, pts[1:])):
        d = dseg(nd, a, q)
        if d < tol and (best is None or d < best[0]):
            dx, dy = q[0] - a[0], q[1] - a[1]
            tt = max(0.0, min(1.0, ((nd[0] - a[0]) * dx + (nd[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            best = (d, S[k] + tt * (S[k + 1] - S[k]))
    return best[1] if best else None


def _pt(li, sv):
    pts, S = _PTS[li], _S[li]
    k = min(max(bisect.bisect_right(S, sv) - 1, 0), len(pts) - 2)
    f = (sv - S[k]) / ((S[k + 1] - S[k]) or 1.0)
    return (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f), k, f


def _node_radius(nd):
    """Two 6 m lanes that cross at an angle th overlap up to LANE_W / sin(th / 2) from the crossing: the room holds that."""
    arms = []
    for li in range(len(_PTS)):
        sn = _station(li, nd)
        if sn is None:
            continue
        for sgn in (1, -1):
            se = min(max(sn + sgn * 7.0, 0.0), _S[li][-1])
            if abs(se - sn) > 2.0:
                e = _pt(li, se)[0]
                arms.append(atan2(e[1] - nd[1], e[0] - nd[0]))
    th = pi
    for i in range(len(arms)):
        for j in range(i + 1, len(arms)):
            d = abs((arms[i] - arms[j] + pi) % (2 * pi) - pi)
            if d > radians(8):                                # the same footway drawn twice: not a crossing
                th = min(th, d)
    return round(min(max(LANE_W / sin(th / 2) + 0.9, RD), 9.5), 2)


NODE_R = {nd: _node_radius(nd) for nd in NODES}


def lanes(b, c, lod=False):
    """Shop walls either side of every lane and the pointed vault over it. Both run between the crossing rooms: they
    stop where a room begins, and a collar closes the wall round each mouth."""
    prof = [(LANE_W, 0.0), (LANE_W * 0.62, CROWN * 0.72), (0.0, CROWN), (-LANE_W * 0.62, CROWN * 0.72), (-LANE_W, 0.0)]
    for li, pts in enumerate(_PTS):
        nrm = []
        for k, p in enumerate(pts):
            a, q = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
            L = hypot(q[0] - a[0], q[1] - a[1]) or 1.0
            nrm.append((-(q[1] - a[1]) / L, (q[0] - a[0]) / L))
        S = _S[li]

        def at(sv):
            pp, k, f = _pt(li, sv)
            n0, n1 = nrm[k], nrm[k + 1]
            nx, ny = n0[0] + (n1[0] - n0[0]) * f, n0[1] + (n1[1] - n0[1]) * f
            ln = hypot(nx, ny) or 1.0
            return pp, (nx / ln, ny / ln)

        # the deep stretches of the lane, cut back at every crossing room
        runs, k = [], 0
        while k < len(pts):
            k1 = k
            while _DEEP[li][k] and k1 + 1 < len(pts) and _DEEP[li][k1 + 1]:
                k1 += 1
            if k1 > k:
                runs.append((S[k], S[k1], None, None))
            k = k1 + 1
        for nd in NODES:
            sn = _station(li, nd)
            if sn is None:
                continue
            rc = (NODE_R[nd] ** 2 - LANE_W ** 2) ** 0.5 - 0.5      # walls and vault end just inside the drum
            ca, cb, nxt = sn - rc, sn + rc, []
            for sa, sb, na, nb in runs:
                if cb <= sa or ca >= sb:
                    nxt.append((sa, sb, na, nb))
                    continue
                if ca > sa:
                    nxt.append((sa, ca, na, nd))
                if cb < sb:
                    nxt.append((cb, sb, nd, nb))
            runs = nxt
        runs = [r for r in runs if r[1] - r[0] > 0.4]

        # walls: 1.5 m pieces kept only where they do not stand in another lane; shop bays every three pieces
        for sa, sb, na, nb in runs:
            nw = max(1, round((sb - sa) / 1.5))
            st = [at(sa + (sb - sa) * i / nw) for i in range(nw + 1)]
            for side in (1, -1):
                run = []
                for i in range(nw):
                    (p0, n0), (p1, n1) = st[i], st[i + 1]
                    w0 = (p0[0] + side * LANE_W * n0[0], p0[1] + side * LANE_W * n0[1])
                    w1 = (p1[0] + side * LANE_W * n1[0], p1[1] + side * LANE_W * n1[1])
                    m = ((w0[0] + w1[0]) / 2, (w0[1] + w1[1]) / 2)
                    ok = lane_dist(m, li) > LANE_W - 0.15 and own_dist(m, li) > LANE_W - 0.2
                    if ok:
                        run.append((w0, w1))
                    if (not ok or i == nw - 1) and run:
                        for j in range(0, len(run), 3):
                            wa, wb = run[j][0], run[min(j + 2, len(run) - 1)][1]
                            if side < 0:
                                wa, wb = wb, wa                       # a wall faces the right of wa -> wb: turn it to the lane
                            L = hypot(wb[0] - wa[0], wb[1] - wa[1])
                            z0 = terrain((wa[0] + wb[0]) / 2, (wa[1] + wb[1]) / 2)
                            if not lod:
                                with b.at(T(wa[0], wa[1], 0), RZ(degrees(atan2(wb[1] - wa[1], wb[0] - wa[0])))):
                                    if L > 3.6:
                                        # a niche needs room behind the wall: where another lane runs there, a shutter
                                        # (tested at both ends of the bay too, and against the crossing rooms: a lane or room that closes in at an angle cut the niche)
                                        mb = [(wa[0] + (wb[0] - wa[0]) * t_ - (wb[1] - wa[1]) / L * (SHOP_D + 0.3),
                                               wa[1] + (wb[1] - wa[1]) * t_ + (wb[0] - wa[0]) / L * (SHOP_D + 0.3)) for t_ in (0.1, 0.5, 0.9)]
                                        shop_bay(b, L, BASE, z0 + SPRING, z0, j // 3 + li, min(3.1, L - 1.0), 2.6, 1.3, 'pointed', 'BrickIn', None,
                                                  shut=(j + li) % 3 == 0 or min(lane_dist(m_) for m_ in mb) < LANE_W + 0.1
                                                  or any(hypot(m_[0] - q_[0], m_[1] - q_[1]) < NODE_R[q_] + 0.3 for m_ in mb for q_ in NODES))
                                        b.fill(arch_poly(L / 2, z0 + 4.5, 1.0, 0.8, 0.5, 2, 'pointed'), -0.03, 'Pane')
                                    else:
                                        b.rect((0, 0, BASE), (L, 0, 0), (0, 0, z0 + SPRING - BASE), 'BrickIn', (None, 3.2))
                                    if L > 3.6:
                                        Z0[0] = z0
                                        if (j + li) % 3:
                                            if li < N_WALKS:                  # not on the narrow service road
                                                goods(b, L, j // 3 + li)
                                                if c is not None:
                                                    with c.at(T(wa[0], wa[1], 0), RZ(degrees(atan2(wb[1] - wa[1], wb[0] - wa[0])))):
                                                        goods_solid(c, L, j // 3 + li)
                            if c is not None:
                                c.add([(wa[0], wa[1], BASE), (wb[0], wb[1], BASE), (wb[0], wb[1], z0 + SPRING), (wa[0], wa[1], z0 + SPRING)],
                                      [(0, 1, 2, 3), (3, 2, 1, 0)], None)
                        run = []

        # vault: inner brick shell with skylight slots, outer pale shell
        count = 0
        for sa, sb, na, nb in runs:
            npc = max(1, round((sb - sa) / (6.0 if lod else 3.0)))
            for i in range(npc):
                (p0, n0), (p1, n1) = at(sa + (sb - sa) * i / npc), at(sa + (sb - sa) * (i + 1) / npc)
                z0, z1 = terrain(*p0) + SPRING, terrain(*p1) + SPRING
                axis = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 + 0.5)
                count += 1
                if not lod:
                    # haunch: a flat soffit out from the springing on each side. Behind a lane wall it is buried in the
                    # shops; where the wall stops (lanes side by side) it closes the gap up to the roof shoulders.
                    pm, nm = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), ((n0[0] + n1[0]) / 2, (n0[1] + n1[1]) / 2)
                    for side in (1, -1):
                        # as wide as it can be without reaching into another lane: 4.5 m, 2.25 m or nothing
                        free = [lane_dist((pm[0] + nm[0] * side * d, pm[1] + nm[1] * side * d), li) > LANE_W + 0.5
                                for d in (LANE_W + 1.1, LANE_W + 3.4)]
                        if not free[0]:
                            continue
                        oa, ob = side * LANE_W, side * (LANE_W + (HAUNCH if free[1] else HAUNCH / 2))
                        q = [(p0[0] + n0[0] * oa, p0[1] + n0[1] * oa, z0), (p0[0] + n0[0] * ob, p0[1] + n0[1] * ob, z0),
                             (p1[0] + n1[0] * ob, p1[1] + n1[1] * ob, z1), (p1[0] + n1[0] * oa, p1[1] + n1[1] * oa, z1)]
                        mx, my = sum(v[0] for v in q) / 4, sum(v[1] for v in q) / 4
                        b.face_to(q, 'BrickIn', (mx, my, z0 - 6.0), tint=0.7)
                        if c is not None:              # solid like the flat roofs (see roofs)
                            c.add(q, [(0, 1, 2, 3)], None)
                        b.face_to([(v[0], v[1], v[2] + 0.06) for v in q], 'RoofFlat', (mx, my, z0 + 60.0))
                for j in range(4):
                    (oa, ha), (ob, hb) = prof[j], prof[j + 1]
                    q = [(p0[0] + n0[0] * oa, p0[1] + n0[1] * oa, z0 + ha), (p0[0] + n0[0] * ob, p0[1] + n0[1] * ob, z0 + hb),
                         (p1[0] + n1[0] * ob, p1[1] + n1[1] * ob, z1 + hb), (p1[0] + n1[0] * oa, p1[1] + n1[1] * oa, z1 + ha)]
                    cen = [sum(v[i_] for v in q) / 4 for i_ in range(3)]
                    if not lod:
                        b.face_to(q, 'BrickIn', axis, tint=0.8 if count % 2 else 1.0)
                        if j in (0, 3):
                            # slot skylight in the haunch of every bay, long across the lane (photos 13, 16, 17)
                            u = [(q[3][i_] - q[0][i_]) / 2 for i_ in range(3)]
                            w = [(q[1][i_] - q[0][i_]) / 2 for i_ in range(3)]
                            sk = [tuple(cen[i_] + su * 0.18 * u[i_] + sw * 0.75 * w[i_] + (axis[i_] - cen[i_]) * 0.03 for i_ in range(3))
                                  for su, sw in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
                            b.face_to(sk, 'Sky', axis, jitter=False)
                        # transverse rib at the start of the bay
                        r = [tuple(v[i_] + (axis[i_] - v[i_]) * 0.06 for i_ in range(3)) for v in q[:2]]
                        r += [tuple(r[1 - i_][k_] + (q[3][k_] - q[0][k_]) * 0.1 for k_ in range(3)) for i_ in range(2)]
                        b.face_to(r, 'BrickLight', axis)
                    up = [(v[0] + (v[0] - axis[0]) * 0.12, v[1] + (v[1] - axis[1]) * 0.12, v[2] + 0.35) for v in q]
                    out = (cen[0] + (cen[0] - axis[0]) * 20, cen[1] + (cen[1] - axis[1]) * 20, cen[2] + 40)
                    b.face_to(up, 'VaultOut', out)
                if not lod and count % 3 == 0:
                    # brass lantern hanging from the crown
                    cz = axis[2] - 0.5 + CROWN
                    b.bar((axis[0], axis[1], cz), (axis[0], axis[1], cz - 1.3), 0.04, 'Iron')
                    b.cyl(axis[0], axis[1], cz - 1.75, 0.17, 0.45, 'Lamp', seg=4, r1=0.1)
            for sv, nd in ((sa, na), (sb, nb)):
                (pc, nc), W = at(sv), LANE_W + 2.2
                zc = terrain(*pc) + SPRING
                if nd is None:
                    # the lane walls begin up to 2 m behind the gallery's back wall (or the plain front): a stub each
                    # side carries them out to it, or a slit is left there into the hollow middle of the block
                    back = at(sv + (0.6 if sv == sa else -0.6))[0]
                    dl = hypot(pc[0] - back[0], pc[1] - back[1]) or 1.0
                    ux, uy = (pc[0] - back[0]) / dl, (pc[1] - back[1]) / dl
                    for sx in (1, -1):
                        e0 = (pc[0] + nc[0] * sx * LANE_W, pc[1] + nc[1] * sx * LANE_W)
                        st_, tgt = 0.0, GALLERY - 0.35 if _arcade_side(e0) else 0.05      # a plain front has no gallery
                        while st_ < 5.0 and inside((e0[0] + ux * st_, e0[1] + uy * st_), tgt):
                            st_ += 0.1
                        if 0.0 < st_ < 5.0:
                            e1 = (e0[0] + ux * st_, e0[1] + uy * st_)
                            if not lod:
                                b.face_to([(e0[0], e0[1], BASE), (e1[0], e1[1], BASE), (e1[0], e1[1], zc), (e0[0], e0[1], zc)], 'BrickIn',
                                          (pc[0] + ux * st_ / 2, pc[1] + uy * st_ / 2, zc - 3.0))
                            if c is not None:
                                c.add([(e0[0], e0[1], BASE), (e1[0], e1[1], BASE), (e1[0], e1[1], zc), (e0[0], e0[1], zc)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
                    if lod:
                        continue
                    # open end towards the gallery / portal: closed above the gallery ceiling, or the sky shows there
                    back = at(sv + (0.6 if sv == sa else -0.6))[0]
                    v = [(pc[0] + nc[0] * lat, pc[1] + nc[1] * lat, zc + h) for lat, h in
                         ((-LANE_W, -1.2), (LANE_W, -1.2), (LANE_W, 0.0), (LANE_W * 0.62, CROWN * 0.72), (0.0, CROWN),
                          (-LANE_W * 0.62, CROWN * 0.72), (-LANE_W, 0.0))]
                    b.face_to(v, 'BrickIn', (back[0], back[1], zc), tint=0.9)
                    b.face_to(v, 'BrickShade', (2 * pc[0] - back[0], 2 * pc[1] - back[1], zc))
                    continue
                # mouth into a crossing room: a collar round the vault and a wing wall each side down to the ground
                toward = (nd[0], nd[1], zc + 1.0)
                for sx in (1, -1):
                    def P(lat, h):
                        return (pc[0] + nc[0] * sx * lat, pc[1] + nc[1] * sx * lat, zc + h)
                    if not lod:
                        b.face_to([P(W, BASE - zc), P(LANE_W, BASE - zc), P(LANE_W, 0), P(W, 0)], 'BrickIn', toward, tint=0.9)
                        b.face_to([P(W, 0), P(LANE_W, 0), P(LANE_W * 0.62, CROWN * 0.72), P(W, CROWN * 0.72)], 'BrickIn', toward, tint=0.9)
                        b.face_to([P(W, CROWN * 0.72), P(LANE_W * 0.62, CROWN * 0.72), P(0, CROWN), P(W, CROWN)], 'BrickIn', toward, tint=0.9)
                        b.face_to([P(W, CROWN), P(0, CROWN), P(0, HC), P(W, HC)], 'BrickIn', toward, tint=0.9)
                    if c is not None:
                        c.add([P(W, BASE - zc), P(LANE_W, BASE - zc), P(LANE_W, 0), P(W, 0)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def crossings(b, c, lod=False):
    """The domed room over every place where lanes end, meet or cross: a round brick room from the ground up past the
    vault crowns, open where a lane comes in, under a shallow dome. Seen from above they are the bazaar's crossing domes."""
    for x, y in NODES:
        R = NODE_R[(x, y)]
        seg = 6 if lod else max(16, round(2 * pi * R / 1.9))
        z = terrain(x, y) + SPRING
        floor = (x, y, z - SPRING)
        ring = [(cos(2 * pi * k / seg), sin(2 * pi * k / seg)) for k in range(seg)]
        for k in range(seg):
            (c0, s0), (c1, s1) = ring[k], ring[(k + 1) % seg]
            v0, v1 = (x + R * c0, y + R * s0), (x + R * c1, y + R * s1)
            vm = ((v0[0] + v1[0]) / 2, (v0[1] + v1[1]) / 2)
            mouth = min(lane_dist(v0), lane_dist(v1), lane_dist(vm)) < LANE_W + 0.3
            other = any(q != (x, y) and hypot(vm[0] - q[0], vm[1] - q[1]) < NODE_R[q] - 0.3 for q in NODES)
            if not mouth and not other:
                if not lod:
                    Lp = hypot(v1[0] - v0[0], v1[1] - v0[1])
                    with b.at(T(v1[0], v1[1], 0), RZ(degrees(atan2(v0[1] - v1[1], v0[0] - v1[0])))):
                        shop_bay(b, Lp, BASE, z + HC, terrain(*vm), k, Lp - 0.5, 2.4, 1.1, 'pointed', 'BrickIn', shut=k % 3 == 0, flat=True)
                if c is not None:
                    c.add([(v0[0], v0[1], BASE), (v1[0], v1[1], BASE), (v1[0], v1[1], z), (v0[0], v0[1], z)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
            elif mouth and not other:
                # only the part of this piece that lies in the lane is open: the rest is wall. Left out whole, it was a
                # slit beside the mouth into the hollow middle of the block (seen from the room, and walked through).
                sub = [(v0[0] + (v1[0] - v0[0]) * t / 6, v0[1] + (v1[1] - v0[1]) * t / 6) for t in range(7)]
                t0 = None
                for t in range(7):
                    clear = t < 6 and lane_dist(((sub[t][0] + sub[t + 1][0]) / 2, (sub[t][1] + sub[t + 1][1]) / 2)) > LANE_W + 0.02
                    if clear and t0 is None:
                        t0 = t
                    if not clear and t0 is not None:
                        (ax, ay), (bx, by) = sub[t0], sub[t]
                        if not lod:
                            b.face_to([(ax, ay, BASE), (bx, by, BASE), (bx, by, z + HC), (ax, ay, z + HC)], 'BrickIn', floor, tint=0.9)
                        if c is not None:
                            c.add([(ax, ay, BASE), (bx, by, BASE), (bx, by, z), (ax, ay, z)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
                        t0 = None
            e, zl = 1.04, z + (CROWN + 0.45 if mouth and not lod else 0.2)      # over a mouth only the band above the vault
            q = [(x + R * e * c0, y + R * e * s0, zl), (x + R * e * c1, y + R * e * s1, zl),
                 (x + R * e * c1, y + R * e * s1, z + HC), (x + R * e * c0, y + R * e * s0, z + HC)]
            b.face_to(q, 'VaultOut', (x + (q[0][0] - x) * 30, y + (q[0][1] - y) * 30, z))
            for (r0, h0), (r1, h1) in (((R, HC), (R * 0.62, HC + 1.15)), ((R * 0.62, HC + 1.15), (0.0, HC + 1.6))):
                q = [(x + r0 * c0, y + r0 * s0, z + h0), (x + r0 * c1, y + r0 * s1, z + h0),
                     (x + r1 * c1, y + r1 * s1, z + h1), (x + r1 * c0, y + r1 * s0, z + h1)]
                if r1 < 1e-6:
                    q = q[:3]
                if not lod:
                    b.face_to(q, 'BrickIn', floor, tint=0.85)
                up = [(v[0] + (v[0] - x) * 0.05, v[1] + (v[1] - y) * 0.05, v[2] + 0.3) for v in q]
                b.face_to(up, 'Dome', (x + (up[0][0] - x) * 30, y + (up[0][1] - y) * 30, z + 80))
    return NODES


def seal(b, c):
    """Joins every loose end of a tall wall to the nearest other wall. Lane walls stop short where lanes pass close to
    each other or to a crossing room, and each such gap, however narrow, let one see and walk into the hollow middle of
    a block (the collider is these walls and nothing else). A joining wall never crosses a lane, a room or a gallery."""
    segs = {}
    for f in c.f:
        P = [c.v[i] for i in f[0]]
        if max(p[2] for p in P) - min(p[2] for p in P) < 3.0:
            continue
        xy = []
        for p in P:
            if not any(hypot(p[0] - q[0], p[1] - q[1]) < 1e-3 for q in xy):
                xy.append((p[0], p[1]))
        if len(xy) == 2:
            segs[tuple(sorted((round(x, 2), round(y, 2)) for x, y in xy))] = (xy[0], xy[1])      # both faces of a wall: once
    segs = list(segs.values())

    def walkable(p):
        # 1.3 m of slack: a wall straight across the outside of a lane's bend, or across the tip of the wedge between
        # two lanes that run together, passes that much nearer a centre line (the lane keeps 4.7 m)
        if walk_dist(p) < LANE_W - 1.3 or not inside(p):
            return True
        if any(hypot(p[0] - q[0], p[1] - q[1]) < NODE_R[q] - 0.25 for q in NODES):
            return True
        return _arcade_side(p) and edge_dist(p) < GALLERY - 0.45

    added = 0
    for i, (a, e) in enumerate(segs):
        for E in (a, e):
            if any(j != i and dseg(E, s0, s1) < 0.2 for j, (s0, s1) in enumerate(segs)):
                continue
            best = None
            for j, (s0, s1) in enumerate(segs):
                if j == i:
                    continue
                dx, dy = s1[0] - s0[0], s1[1] - s0[1]
                t = max(0.0, min(1.0, ((E[0] - s0[0]) * dx + (E[1] - s0[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
                Tp = (s0[0] + dx * t, s0[1] + dy * t)
                d = hypot(Tp[0] - E[0], Tp[1] - E[1])
                if d > 8.0 or (best is not None and d >= best[0]):
                    continue
                if any(walkable((E[0] + (Tp[0] - E[0]) * u, E[1] + (Tp[1] - E[1]) * u)) for u in (0.2, 0.4, 0.6, 0.8)):
                    continue
                best = (d, Tp)
            if best is None:
                continue
            Tp = best[1]
            zt = terrain((E[0] + Tp[0]) / 2, (E[1] + Tp[1]) / 2) + SPRING
            q = [(E[0], E[1], BASE), (Tp[0], Tp[1], BASE), (Tp[0], Tp[1], zt), (E[0], E[1], zt)]
            b.add(q, [(0, 1, 2, 3)], 'BrickIn', tint=0.9)
            c.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], None)
            added += 1
    return added


def roofs(b, lod=False, c=None):
    """Flat roofs between the lanes on a 3 m grid, clear of the lane walls; skirts close their edges."""
    xs = [p[0] for p in FP]
    ys = [p[1] for p in FP]
    g = 3.0
    x0, y0 = min(xs), min(ys)
    nx, ny = int((max(xs) - x0) / g) + 1, int((max(ys) - y0) / g) + 1
    rng = random.Random(5)
    hb = {}

    def height(i, j):
        k = (i // 5, j // 5)
        if k not in hb:
            hb[k] = rng.choice((7.6, 8.2, 8.8, 9.4, 9.4, 10.4))
        return hb[k]

    solid = {}
    for i in range(nx):
        for j in range(ny):
            p = (x0 + g * (i + 0.5), y0 + g * (j + 0.5))
            if inside(p, 1.6) and lane_dist(p) > ROOF_CLEAR:
                solid[(i, j)] = round(terrain(*p) + height(i, j), 2)
    for j in range(ny):
        i = 0
        while i < nx:
            if (i, j) not in solid:
                i += 1
                continue
            z = solid[(i, j)]
            i1 = i
            while (i1 + 1, j) in solid and solid[(i1 + 1, j)] == z:
                i1 += 1
            b.rect((x0 + g * i, y0 + g * j, z), (g * (i1 - i + 1), 0, 0), (0, g, 0), 'RoofFlat')
            if c is not None:
                # the roofs are solid too: without them the sealed middle of a block still counted as open ground under
                # the sky (the walk test dropped its walkers in there), and a camera ray went through the roofscape
                c.rect((x0 + g * i, y0 + g * j, z), (g * (i1 - i + 1), 0, 0), (0, g, 0), None)
            i = i1 + 1
    # shoulders at the springing level between the vaults and the flat roofs (and over the junctions, where the lane
    # walls stop): seen from above they close the roofscape, from below they are the soffit beside the vault
    for j in range(ny):
        i = 0
        while i < nx:
            p = (x0 + g * (i + 0.5), y0 + g * (j + 0.5))
            if (i, j) in solid or not inside(p, GALLERY + 0.6) or lane_dist(p) < ROOF_CLEAR:
                i += 1
                continue
            z = round(terrain(*p) + SPRING + 0.05, 1)
            i1 = i
            while True:
                q = (x0 + g * (i1 + 1.5), y0 + g * (j + 0.5))
                if (i1 + 1, j) in solid or not inside(q, GALLERY + 0.6) or lane_dist(q) < ROOF_CLEAR or i1 + 1 >= nx:
                    break
                i1 += 1
            v = [(x0 + g * i, y0 + g * j, z), (x0 + g * (i1 + 1), y0 + g * j, z), (x0 + g * (i1 + 1), y0 + g * (j + 1), z), (x0 + g * i, y0 + g * (j + 1), z)]
            b.add(v, [(0, 1, 2, 3)], 'RoofFlat')
            if c is not None:
                c.add(v, [(0, 1, 2, 3)], None)
            if not lod:
                b.add(v, [(3, 2, 1, 0)], 'BrickIn', tint=0.7)
            i = i1 + 1
    if lod:
        return
    for (i, j), z in solid.items():
        for di, dj, pa, pb in ((1, 0, (1, 0), (1, 1)), (-1, 0, (0, 1), (0, 0)), (0, 1, (1, 1), (0, 1)), (0, -1, (0, 0), (1, 0))):
            zn = solid.get((i + di, j + dj))
            if zn is not None and zn >= z - 0.05:
                continue
            a = (x0 + g * (i + pa[0]), y0 + g * (j + pa[1]))
            q = (x0 + g * (i + pb[0]), y0 + g * (j + pb[1]))
            zb = zn if zn is not None else terrain(*a) + SPRING
            b.add([(a[0], a[1], zb), (q[0], q[1], zb), (q[0], q[1], z), (a[0], a[1], z)], [(0, 1, 2, 3)], 'BrickShade')
    cells = list(solid.items())
    rng.shuffle(cells)
    for (i, j), z in cells[:70]:
        x, y = x0 + g * (i + 0.5), y0 + g * (j + 0.5)
        if rng.random() < 0.3:
            b.rect((x - 1.4, y - 1.4, z + 0.12), (2.8, 0, 0), (0, 2.8, 0), 'Tarp')
        else:
            b.cbox(x, y, z, rng.uniform(1.0, 2.2), rng.uniform(1.0, 2.0), rng.uniform(0.8, 1.6), 'Grey')


def fronts(b, c, lod=False):
    """Perimeter, on the pulled-back outline (so it stands behind the sidewalks): pointed-arch arcade with the diamond
    band wherever the street side faces north or east or a footway runs just inside the outline (the gallery stays
    open to walk); plain shop fronts elsewhere; a tall framed portal wherever a lane crosses the outline."""
    ring = resample(FP + FP[:1], 4.4)

    def kind(p, q):
        L = hypot(q[0] - p[0], q[1] - p[1])
        t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (-t[1], t[0])                                   # outwards (the outline runs clockwise)
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        gate = L > 2.6 and (any(hypot(m[0] - x[0], m[1] - x[1]) < 3.3 for x in CROSS) or crosses(p, q))
        arcade = n[1] > 0.55 or n[0] > 0.5                   # as in _arcade_side
        # a lane that runs along the front line itself: no pier may stand in it, so the bay is left open like a portal
        return gate or (arcade and L > 2.6 and touches(p, q, 1.3)), arcade, n, m, L

    segs = [(p, q) + kind(p, q) for p, q in zip(ring, ring[1:]) if hypot(q[0] - p[0], q[1] - p[1]) >= 0.05]
    for si, (p, q, gate, arcade, n, m, L) in enumerate(segs):
        z0 = terrain(*m)
        a2 = (p[0] - n[0] * GALLERY, p[1] - n[1] * GALLERY)
        q2 = (q[0] - n[0] * GALLERY, q[1] - n[1] * GALLERY)
        # a lane leaves the gallery here: no back wall. Also the bays either side of that one, as far as the 6 m lane
        # reaches into them: they kept a whole shop bay, and its counter stood in the lane mouth, through the lane wall
        open_back = crosses(a2, q2) or min(walk_dist((a2[0] + (q2[0] - a2[0]) * t_ / 8, a2[1] + (q2[1] - a2[1]) * t_ / 8))
                                           for t_ in range(9)) < LANE_W - 0.05
        narrow = L <= 2.6                                 # too short for an arch or a shop front: plain brick
        zt = z0 + H_FRONT
        ang = degrees(atan2(p[1] - q[1], p[0] - q[0]))
        with b.at(T(q[0], q[1], 0), RZ(ang)):
            if gate:
                # portal: two piers and a deep head rising above the parapet; the gallery passes through behind the piers
                piers = [walk_dist(e) > 1.4 for e in (q, p)]  # no pier where a walk runs along the front line itself
                for (x, e), ok in zip(((0.0, q), (L - 0.9, p)), piers):
                    if ok:
                        b.box(x, -0.5, BASE, x + 0.9, 1.0, z0 + 11.5, 'Brick', bottom=False, grid=None if lod else (None, 2.4))
                framed = all(piers)
                b.box(0, -0.5, z0 + (7.9 if framed else 7.4), L, GALLERY + 1.2, z0 + 11.5, 'Brick')
                # pishtaq: a projecting frame with a tall pointed arch through both storeys (photos 05, 06, 08); where a
                # walk runs along the front there are no piers, so only the arch head comes down, from 4 m
                with b.at(T(0, -0.66, 0)):                  # back face 6 cm off the arcade front it overlaps
                    if framed:
                        b.wall(L + 1.8, z0 + 11.9 - BASE, 0.6, 'Brick', z0=BASE, x0=-0.9, n=2 if lod else 5,
                               openings=[(L / 2, L - 0.4, z0 + 5.6 - BASE, 2.2, 'pointed')], back=True)
                    elif not (si + 1 < len(segs) and segs[si + 1][2]):
                        # last bay of a run of open portal bays: one arch over the whole run (the earlier bays lie at +x)
                        W, k_ = 0.0, si
                        while k_ >= 0 and segs[k_][2] and not all(walk_dist(e) > 1.4 for e in segs[k_][:2]):
                            W, k_ = W + segs[k_][6], k_ - 1
                        b.wall(W, 7.9, 0.6, 'Brick', z0=z0 + 4.0, n=2 if lod else 5,      # four-centred: a wide, low arch
                               openings=[(W / 2, W - 0.1, 0.3, 3.1, 'pointed' if W < 6.2 else 'four')], back=True)
                if not lod:
                    yf = -0.78
                    b.box(-1.0 if framed else -0.1, yf, z0 + 11.5, L + (1.0 if framed else 0.1), yf + 0.12, z0 + 11.9, 'BrickLight')
                    for k_ in ((-1, 1) if framed else (0,)):
                        cx_ = L / 2 + k_ * 1.4
                        for sx in (-1, 1):
                            b.bar((cx_ - sx * 1.1, yf, z0 + 9.2), (cx_ + sx * 1.1, yf, z0 + 10.6), 0.16, 'BrickLight', d=0.08)
            elif arcade and not narrow:
                if lod:
                    b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zt - BASE), 'Brick')
                    b.fill(arch_poly(L / 2, z0 + 0.05, L - 1.5, 3.3, 1.5, 2, 'pointed'), -0.04, 'BrickShade')
                else:
                    b.wall(L, zt - BASE, 0.8, 'Brick', z0=BASE, n=4, openings=[(L / 2, L - 1.5, z0 + 3.3 - BASE, 1.5, 'pointed')], back=True)
                    b.fill(rect_poly(L / 2, z0 + 5.9, 0.8, 0.8), -0.03, 'Pane')
                    for sx in (-1, 1):
                        b.bar((L / 2 - sx * 1.3, -0.05, z0 + 7.3), (L / 2 + sx * 1.3, -0.05, z0 + 8.4), 0.16, 'BrickLight', d=0.08)
                    if open_back:
                        b.rect((0, GALLERY, z0 + 4.4), (L, 0, 0), (0, 0, 1.0), 'BrickShade')
                    else:
                        with b.at(T(0, GALLERY, 0)):
                            shop_bay(b, L, BASE, z0 + 5.4, z0, si, L - 1.6, 2.5, 1.2, 'pointed', 'BrickShade', shut=si % 4 == 0)
                    b.rect((0, GALLERY, z0 + 5.2), (L, 0, 0), (0, -(GALLERY - 0.8), 0), 'Timber')
                # roof of the gallery range up to the flat roofs behind
                b.rect((0, 0, zt), (L, 0, 0), (0, GALLERY + 1.2, 0), 'RoofFlat')
            else:
                if lod or narrow:
                    b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zt - BASE), 'Brick')
                    if not narrow:
                        b.fill(rect_poly(L / 2, z0 + 0.05, L - 1.2, 3.2), -0.04, 'ShopBack' if int(m[0] + m[1]) % 3 else 'Shutter')
                else:
                    shop_bay(b, L, BASE, zt, z0, si, L - 1.2, 3.2, 0.0, kind='rect', mat='Brick', grid=(None, 3.0), shut=int(m[0] + m[1]) % 3 == 0)
                    b.fill(rect_poly(L / 2 - 0.9, z0 + 5.4, 1.0, 1.4), -0.04, 'Pane')
                    b.fill(rect_poly(L / 2 + 0.9, z0 + 5.4, 1.0, 1.4), -0.04, 'Pane')
                    # the back of the front: where a gallery ends against it, or a lane starts behind it, one stood behind
                    # this wall, saw through it and walked into the shop niche from the back
                    b.rect((L, PLAIN_T, BASE), (-L, 0, 0), (0, 0, zt - BASE), 'BrickShade')
                b.rect((0, 0, zt), (L, 0, 0), (0, (GALLERY + 1.2) if arcade else 2.0, 0), 'RoofFlat')
            if not lod and not gate:
                b.box(-0.05, -0.12, zt - 0.3, L + 0.05, 0.0, zt, 'BrickLight')
        if gate or (arcade and not narrow and open_back):
            # the back of the gallery (a plain front: the front line itself) stays open only as wide as the lane that
            # leaves through it: the rest is wall
            (la, lb), wtop, wmat = ((q2, a2), z0 + 5.4, 'BrickShade') if arcade else ((q, p), z0 + 7.5, 'Brick')
            sub = [(la[0] + (lb[0] - la[0]) * t / 10, la[1] + (lb[1] - la[1]) * t / 10) for t in range(11)]
            t0 = None
            for t in range(11):
                clear = t < 10 and walk_dist(((sub[t][0] + sub[t + 1][0]) / 2, (sub[t][1] + sub[t + 1][1]) / 2)) > LANE_W - 0.05
                if clear and t0 is None:
                    t0 = t
                if not clear and t0 is not None:
                    (ax, ay), (bx, by) = sub[t0], sub[t]
                    if not lod:
                        b.face_to([(ax, ay, BASE), (bx, by, BASE), (bx, by, wtop), (ax, ay, wtop)], wmat, (m[0] + n[0] * 20, m[1] + n[1] * 20, z0))
                    if c is not None:
                        c.add([(ax, ay, BASE), (bx, by, BASE), (bx, by, zt), (ax, ay, zt)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
                    t0 = None
        if c is not None:
            if gate:
                for e in (p, q):
                    if walk_dist(e) > 1.4:
                        c.cbox(e[0], e[1], BASE, 0.9, 0.9, zt - BASE, None)
            elif arcade and not narrow:
                if not open_back:
                    c.add([(a2[0], a2[1], BASE), (q2[0], q2[1], BASE), (q2[0], q2[1], zt), (a2[0], a2[1], zt)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)
                if walk_dist(q) > 1.6:                     # the pier at the start of the bay (the next bay brings the other one)
                    with c.at(T(q[0], q[1], 0), RZ(ang)):
                        c.box(-0.75, 0.0, BASE, 0.75, 0.8, z0 + 4.6, None, bottom=False)
            else:
                for d_ in (0.0,) if narrow else (0.0, PLAIN_T):
                    pb, qb = (p[0] - n[0] * d_, p[1] - n[1] * d_), (q[0] - n[0] * d_, q[1] - n[1] * d_)
                    c.add([(pb[0], pb[1], BASE), (qb[0], qb[1], BASE), (qb[0], qb[1], zt), (pb[0], pb[1], zt)], [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def extras(b, c, lod=False):
    """The grid of small domes on the hall in the south, and the stepped corner block on the south-east."""
    for i in range(6):
        for j in range(3):
            x, y = 2.5 + 7.0 * i, -89.0 + 7.0 * j
            if not inside((x, y), 3.0) or lane_dist((x, y)) < LANE_W + 2.5:
                continue
            with b.at(T(x, y, terrain(x, y) + 10.3)):
                b.cyl(0, 0, -0.9, 3.0, 0.9, 'Dome', seg=8, caps=False)
                b.lathe([(2.9, 0.0), (2.5, 1.0), (1.5, 1.9), (0.0, 2.3)], 8 if lod else 12, 'Dome')
    x0, y0, x1, y1 = 92.0, -90.0, 108.0, -74.0
    zc = terrain(100.0, -82.0)
    for k, (ins, h) in enumerate(((0.0, 15.0), (1.6, 19.5), (3.2, 23.5))):
        b.box(x0 + ins, y0 + ins, BASE if k == 0 else zc + 14.0, x1 - ins, y1 - ins, zc + h, 'Brick', grid=None if lod else (None, 3.4))
    if not lod:
        for a in (0, 90, 180, 270):
            with b.at(T(100.0, -82.0, 0), RZ(a)):
                for k in range(5):
                    xx = -6.0 + 3.0 * k
                    b.box(xx - 0.25, -8.5, zc + 9.2, xx + 0.25, -8.0, zc + 16.0, 'BrickLight')
                    for f in range(3):
                        b.fill(rect_poly(xx + 1.5 if k < 4 else xx - 1.5, zc + 9.9 + 3.4 * f - 9.9 + 10.0, 1.3, 1.6), -8.03, 'Pane')
    if c is not None:
        c.box(x0, y0, BASE, x1, y1, zc + 23.5, None, bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=17)
        fronts(b, None if lod else c, lod)
        lanes(b, None if lod else c, lod)
        domes = crossings(b, None if lod else c, lod)
        if not lod:
            sealed = seal(b, c)
        roofs(b, lod, None if lod else c)
        extras(b, None if lod else c, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=8, strength=0.5)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), lanes=len(LANES),
                origin='frame centre of sites/qaysari_bazaar.json (world x 21.52, z 140.28), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                outline=FP, crossing_domes=len(domes), sealed_gaps=sealed, revision=4,
                notes=['Replaces the whole block: hide all 40 baked roofs inside the footprint and clear the roof tanks and lamps.',
                       'rev 2: the fronts stand on a pulled-back outline (`outline`, Blender XY), at least 1 m behind the sidewalk of '
                       'every street round the block and 1.5 m clear of the walks that run along its edge; arcade piers and portal piers '
                       'are in the collider now; lane walls face the lanes (in rev 1 they faced away and could not be seen from inside). A domed '
                       'crossing room stands over every place where lanes end, meet or cross.',
                       'The %d baked footways (and the service stub on the west) through the block are the bazaar lanes: they stay open on the '
                       'baked ground, 6 m wide between shop walls, under a brick vault; crowd walks must keep working - walk every lane and '
                       'tell me where a wall stands in one (Blender XY).' % len(LANES),
                       'Where a lane crosses the outline there is a portal (two piers and a head, no door). Pointed-arch arcade on the north '
                       'and east fronts and wherever a baked footway runs just inside the outline: that footway is the gallery behind the '
                       'arches (6.8 m clear, open to walk); plain shop fronts elsewhere. Lane walls and vaults start 8.2 m inside the pulled-back outline.',
                       'Everything stands on the ground of its own spot (walls from %.1f, below the lowest ground); lane floors and gallery '
                       'floors are the baked ground itself.' % BASE,
                       'Mosque / shrine rule does not apply here; no lettering on any shop.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
