"""Site plans: turns sites/<id>.plan.json (surveyed fences, walls, gates, kerbs, paving, car parks, lamps, trees ...) into
geometry lying on the baked ground, as extra objects `<id>_site`, `<id>_site_lod` and `Collider_site` in the model's
Export / ExportLOD / Collider collections (the exporter takes every mesh of a collection).

Everything here is placed from measured data; nothing is invented. Solid things never stand on a baked road, sidewalk or
walk: the surveyors checked their plans against the whole bake, and each feature is checked again against the site sheet.
Gates are always built open, boards carry no lettering, the only flag is the Kurdistan flag.
"""
import json
import os
from math import sin, cos, pi, radians, degrees, atan2, hypot, floor, ceil

import elib
from elib import B, T, RZ, mat, palette, ccw, area2, tess2d, offset_closed, point_in_poly, FLAG_PAL, kurdistan_flag

ROOT = '/Users/karoz/Documents/ErbilLandmarks'
GROUND = {'asphalt': '#3d3f42', 'concrete': '#b9b6ad', 'stone': '#c6baa4', 'brick': '#a8724f', 'gravel': '#a89b85',
          'grass': '#6d8c49'}
PAVE, LINE = 0.07, 0.11                           # height of pavings / painted lines above the ground


# ------------------------------------------------------------------------------- ground and obstacles

def fine_terrain(site):
    """The 1 m ground grid sites/<id>.fine.json where a site has one (steep ground: the 5 m sheet is up to 1.5 m off
    there), else the sheet's own grid. Same frame and structure (origin, step, rows)."""
    path = '%s/sites/%s.fine.json' % (ROOT, site.get('id'))
    if os.path.exists(path):
        return json.load(open(path))['terrain']
    return site['terrain']


def site_terrain(site, ground_y=0.0):
    """Bilinear ground height of a site sheet in model Z (sheet heights are world heights; the model's Z 0 is ground_y)."""
    tr = fine_terrain(site)
    ox, oy = tr['origin']
    st, rows = tr['step'], tr['rows']

    def f(x, y):
        fx = min(max((x - ox) / st, 0.0), len(rows[0]) - 1.001)
        fy = min(max((y - oy) / st, 0.0), len(rows) - 1.001)
        c, r = int(fx), int(fy)
        tx, ty = fx - c, fy - r
        return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
                (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty) - ground_y
    # outside the grid the ground is unknown: nothing is built there
    f.known = lambda x, y: ox <= x <= ox + st * (len(rows[0]) - 1) and oy <= y <= oy + st * (len(rows) - 1)
    return f


def site_obstacles(site, walks=True):
    """Baked roads (carriageway + sidewalk) and walks of a site sheet as (centre line, half width) pairs."""
    obs = [([tuple(p) for p in r['points']], r['width'] / 2 + r.get('sidewalk', 0)) for r in site['baked']['roads']]
    if walks:
        obs += [([tuple(p) for p in w['points']], w.get('width', 2.5) / 2) for w in site['baked']['walks']]
    return obs


class _Unknown:
    """Pseudo-obstacle: every point outside the sheet's terrain grid."""
    def __init__(self, known):
        self.known = known


def obstacle_hit(p, obs, extra=0.0):
    """The baked road / walk the point lies deepest in: (how far inside, nearest point of its centre line, clearance)."""
    worst = None
    for o in obs:
        if isinstance(o, _Unknown):
            if not o.known(p[0], p[1]):
                return (1e9, (p[0], p[1]), 0.0)
            continue
        pts, d = o
        d += extra
        for a, c in zip(pts, pts[1:]):
            dx, dy = c[0] - a[0], c[1] - a[1]
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            n = (a[0] + t * dx, a[1] + t * dy)
            dist = hypot(p[0] - n[0], p[1] - n[1])
            if dist < d and (worst is None or d - dist > worst[0]):
                worst = (d - dist, n, d)
    return worst


def push_clear(ring, obs, toward, extra=0.0, rounds=8):
    """Move the vertices of a ring (lake, plaza) that lie on a baked road or walk off it, to the side `toward` is on."""
    out = []
    for p in ring:
        p = (p[0], p[1])
        for _ in range(rounds):
            h = obstacle_hit(p, obs, extra)
            if h is None:
                break
            _, n, d = h
            vx, vy = p[0] - n[0], p[1] - n[1]
            tx, ty = toward[0] - n[0], toward[1] - n[1]
            if hypot(vx, vy) < 1e-6 or vx * tx + vy * ty < 0:      # on the far side of the path: cross to the near one
                vx, vy = tx, ty
            ln = hypot(vx, vy) or 1.0
            p = (n[0] + vx / ln * (d + 0.05), n[1] + vy / ln * (d + 0.05))
        if not out or hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.4:
            out.append(p)
    if len(out) > 2 and hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.4:
        out.pop()
    return out


def inset_ring(ring, d):
    """Pull a closed outline inwards by d - but never by more than 45 % of the width across it there, so a narrow
    channel gets narrower instead of turning inside out."""
    p = ccw([(q[0], q[1]) for q in ring])
    n = len(p)
    out = []
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = p[i - 1], p[i], p[(i + 1) % n]
        la, lb = hypot(x1 - x0, y1 - y0) or 1.0, hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -((y1 - y0) / la + (y2 - y1) / lb), (x1 - x0) / la + (x2 - x1) / lb      # inwards for a CCW outline
        ln = hypot(nx, ny) or 1.0
        nx, ny = nx / ln, ny / ln
        w = 1e9
        for j in range(n):
            if j in (i, (i - 1) % n):
                continue
            (ax, ay), (bx, by) = p[j], p[(j + 1) % n]
            ex, ey = bx - ax, by - ay
            den = nx * ey - ny * ex
            if abs(den) < 1e-9:
                continue
            t = ((ax - x1) * ey - (ay - y1) * ex) / den
            u = ((ax - x1) * ny - (ay - y1) * nx) / den
            if t > 0.05 and 0.0 <= u <= 1.0:
                w = min(w, t)
        m = min(d, 0.45 * w)
        out.append((x1 + nx * m, y1 + ny * m))
    return out


# ------------------------------------------------------------------------------------------ helpers

def _m(colour, **kw):
    key = 'P' + colour.lstrip('#').lower() + ('e' if kw.get('emit') else '')
    if key not in elib.MATS:
        kw.setdefault('jitter', 0.03)
        mat(key, colour, **kw)
    return key


def _path(pts, step, closed=False):
    pts = [(p[0], p[1]) for p in pts]
    if closed and pts[0] != pts[-1]:
        pts.append(pts[0])
    out = [pts[0]]
    for a, c in zip(pts, pts[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, int(ceil(L / step - 1e-6)))
        out += [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def _dp(pts, tol):
    """Douglas-Peucker: drop the vertices of a surveyed line that lie within tol of the straight run."""
    if len(pts) < 3:
        return list(pts)
    a, e = pts[0], pts[-1]
    dx, dy = e[0] - a[0], e[1] - a[1]
    L = hypot(dx, dy)
    k, dmax = 0, 0.0
    for i in range(1, len(pts) - 1):
        q = pts[i]
        d = abs((q[0] - a[0]) * dy - (q[1] - a[1]) * dx) / L if L > 1e-9 else hypot(q[0] - a[0], q[1] - a[1])
        if d > dmax:
            k, dmax = i, d
    if dmax <= tol:
        return [a, e]
    return _dp(pts[:k + 1], tol)[:-1] + _dp(pts[k:], tol)


def _clip(poly, x0, y0, x1, y1):
    """Sutherland-Hodgman: the part of a polygon inside an axis-aligned box."""
    for axis, lim, keep_less in ((0, x0, False), (0, x1, True), (1, y0, False), (1, y1, True)):
        out = []
        n = len(poly)
        for i in range(n):
            a, c = poly[i], poly[(i + 1) % n]
            ia = (a[axis] <= lim) if keep_less else (a[axis] >= lim)
            ic = (c[axis] <= lim) if keep_less else (c[axis] >= lim)
            if ia:
                out.append(a)
            if ia != ic:
                t = (lim - a[axis]) / ((c[axis] - a[axis]) or 1e-12)
                out.append((a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def _low(terrain, a, e, step=1.0):
    """Lowest ground under the straight run a-e (sampled every `step`): a base set there never hangs over a dip."""
    n = max(1, int(ceil(hypot(e[0] - a[0], e[1] - a[1]) / step)))
    return min(terrain(a[0] + (e[0] - a[0]) * k / n, a[1] + (e[1] - a[1]) * k / n) for k in range(n + 1))


SLIVER = 0.03          # m: a triangle thinner than this flips under the packer's 16-bit quantisation (and is invisible)


def drape(b, poly, terrain, mk, off=PAVE, step=8.0, keep=None, tint=None):
    """A surface lying on the ground: the polygon cut into `step` cells, every vertex at terrain + off.
    keep(x, y) -> False leaves a cell out (roads keep their own surface)."""
    poly = ccw([(p[0], p[1]) for p in poly])
    if len(poly) < 3 or abs(area2(poly)) < 1.0:
        return
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, y0 = floor(min(xs) / step) * step, floor(min(ys) / step) * step
    V, F, idx = [], [], {}

    def vid(p):
        k = (round(p[0], 2), round(p[1], 2))
        if k not in idx:
            idx[k] = len(V)
            V.append((p[0], p[1], terrain(p[0], p[1]) + off))
        return idx[k]
    for i in range(int(ceil((max(xs) - x0) / step))):
        for j in range(int(ceil((max(ys) - y0) / step))):
            cell = _clip(poly, x0 + i * step, y0 + j * step, x0 + (i + 1) * step, y0 + (j + 1) * step)
            if len(cell) < 3 or abs(area2(cell)) < 0.1:
                continue
            cx, cy = sum(p[0] for p in cell) / len(cell), sum(p[1] for p in cell) / len(cell)
            if keep and not keep(cx, cy):
                continue
            try:
                pts, tris = tess2d(ccw(cell))
            except Exception:
                pts, tris = cell, [(0, k, k + 1) for k in range(1, len(cell) - 1)]
            ids = [vid(p) for p in pts]
            for t in tris:
                f = tuple(ids[k] for k in t)
                if len(set(f)) < 3:
                    continue
                (ax, ay, _), (bx, by, _), (cx_, cy_, _) = (V[i] for i in f)
                longest = max(hypot(bx - ax, by - ay), hypot(cx_ - bx, cy_ - by), hypot(ax - cx_, ay - cy_))
                if abs((bx - ax) * (cy_ - ay) - (by - ay) * (cx_ - ax)) / longest < SLIVER:
                    continue
                F.append(f)
    if not F:
        return
    b.add(V, F, mk, tint=tint, group=True)
    # the outline (and the edge of every cell left out for a road) gets a skirt down into the ground: the surface lies
    # PAVE above the ground at its vertices only, so between them its edge would hang over every dip
    uses, opp = {}, {}
    for f in F:
        for i in range(3):
            u, v = sorted((f[i], f[(i + 1) % 3]))
            uses[(u, v)] = uses.get((u, v), 0) + 1
            opp[(u, v)] = f[(i + 2) % 3]
    for (u, v), n in uses.items():
        if n != 1:
            continue
        pu, pv, pw = V[u], V[v], V[opp[(u, v)]]
        zb = _low(terrain, pu, pv) - 0.15
        mx, my = (pu[0] + pv[0]) / 2, (pu[1] + pv[1]) / 2
        b.face_to([pu, pv, (pv[0], pv[1], zb), (pu[0], pu[1], zb)], mk, (2 * mx - pw[0], 2 * my - pw[1], pu[2]), tint=tint)


def _strip(b, pts, width, terrain, mk, off):
    """A painted line / narrow band lying on the ground along a polyline."""
    known = getattr(terrain, 'known', lambda x, y: True)
    for a, c in zip(pts, pts[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        if L < 0.05 or not known((a[0] + c[0]) / 2, (a[1] + c[1]) / 2):
            continue
        nx, ny = -(c[1] - a[1]) / L * width / 2, (c[0] - a[0]) / L * width / 2
        q = [(a[0] - nx, a[1] - ny), (c[0] - nx, c[1] - ny), (c[0] + nx, c[1] + ny), (a[0] + nx, a[1] + ny)]
        v = [(x, y, terrain(x, y) + off) for x, y in q]
        b.face_to(v, mk, (v[0][0], v[0][1], v[0][2] + 50.0), jitter=False)


def _wall(b, c, a, e, thick, h0, h1, terrain, mk, cap=None, solid=True, tint=None):
    """One straight piece of wall / hedge / kerb from a to e: bottom h0 and top h1 above the ground at each end
    (h0 None = buried), following the slope."""
    L = hypot(e[0] - a[0], e[1] - a[1])
    if L < 0.05:
        return
    nx, ny = -(e[1] - a[1]) / L * thick / 2, (e[0] - a[0]) / L * thick / 2
    za, ze = terrain(*a), terrain(*e)
    ba, be = (_low(terrain, a, e) - 0.4,) * 2 if h0 is None else (za + h0, ze + h0)
    for s in (1, -1):
        q = [(a[0] + s * nx, a[1] + s * ny, ba), (e[0] + s * nx, e[1] + s * ny, be),
             (e[0] + s * nx, e[1] + s * ny, ze + h1), (a[0] + s * nx, a[1] + s * ny, za + h1)]
        b.face_to(q, mk, (a[0] + s * nx * 40, a[1] + s * ny * 40, za), tint=tint)
    top = [(a[0] - nx, a[1] - ny, za + h1), (e[0] - nx, e[1] - ny, ze + h1), (e[0] + nx, e[1] + ny, ze + h1), (a[0] + nx, a[1] + ny, za + h1)]
    b.face_to(top, cap or mk, (a[0], a[1], za + h1 + 50.0), tint=tint)
    if h0 is not None and h0 > 0.05:
        bot = [(x, y, z - (h1 - h0)) for x, y, z in top]
        b.face_to(bot, mk, (a[0], a[1], za - 50.0), tint=tint)
    if c is not None and solid:
        top_a, top_e = za + min(h1, 2.4), ze + min(h1, 2.4)
        if thick < 0.2:
            c.add([(a[0], a[1], za - 0.4), (e[0], e[1], ze - 0.4), (e[0], e[1], top_e), (a[0], a[1], top_a)],
                  [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        else:
            # as thick as drawn: a plane down the middle let the player walk half a hedge deep into it
            V = [(a[0] + s_ * nx, a[1] + s_ * ny, z_) for s_ in (1, -1) for z_ in (za - 0.4, top_a)] + \
                [(e[0] + s_ * nx, e[1] + s_ * ny, z_) for s_ in (1, -1) for z_ in (ze - 0.4, top_e)]
            # V: a+ low, a+ top, a- low, a- top, e+ low, e+ top, e- low, e- top
            c.add(V, [(0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5)], None)


def _post(b, x, y, z, w, h, mk):
    if w > 0.2:
        b.box(x - w / 2, y - w / 2, z - 0.3, x + w / 2, y + w / 2, z + h, mk, bottom=False)
    else:
        b.cyl(x, y, z - 0.3, w * 0.6, h + 0.3, mk, seg=3, caps=False)      # a fence post is three faces


def _rail(b, a, e, za, ze, r, mk):
    """A fence rail as a ribbon seen from both sides (a box bar costs three times as much)."""
    b.add([(a[0], a[1], za + r - 0.03), (e[0], e[1], ze + r - 0.03), (e[0], e[1], ze + r + 0.03), (a[0], a[1], za + r + 0.03)],
          [(0, 1, 2, 3), (3, 2, 1, 0)], mk)


# ------------------------------------------------------------------------------------------ features

def _barrier(b, c, f, terrain, gates, obs, lod):
    kind, style = f['type'], f.get('style') or ''
    h = float(f.get('height') or (1.0 if kind == 'railing' else 1.2 if kind == 'hedge' else 2.0))
    sp = float(f.get('post_spacing') or 3.0)
    if kind == 'hedge':
        mk = _m(f.get('colour') or '#4f7038', jitter=0.08)
    else:
        mk = _m(f.get('colour') or ('#8a8d8f' if kind in ('fence', 'railing') else '#cfc8b8'))
    solid = kind in ('wall', 'hedge') or style in ('masonry', 'panel')
    line = [(q[0], q[1]) for q in f['path']]
    if f.get('closed') and line[0] != line[-1]:
        line.append(line[0])
    line = _dp(line, 1.0 if lod else 0.15)
    total = sum(hypot(q[0] - p_[0], q[1] - p_[1]) for p_, q in zip(line, line[1:]))
    # a short fence keeps its surveyed post spacing; a park perimeter of kilometres gets fewer posts and rails
    step = min(max(sp, 2.5), 4.0) if total <= 150.0 else 6.0 if total <= 600.0 else 9.0
    for run in _cut_gates(line, gates):
        _barrier_run(b, c, f, run, kind, style, h, mk, solid, step, total, terrain, gates, obs, lod)


def _cut_gates(line, gates):
    """The runs of a fence line outside its gate openings, pier centre to pier centre. Testing only the middle of each
    piece left a 12 m base (and could leave a 9 m bay of a long fence) standing across an open gateway."""
    cum = [0.0]
    for a, e in zip(line, line[1:]):
        cum.append(cum[-1] + hypot(e[0] - a[0], e[1] - a[1]))
    cuts = []
    for gx, gy, gw in gates:
        best = None
        for i, (a, e) in enumerate(zip(line, line[1:])):
            dx, dy = e[0] - a[0], e[1] - a[1]
            t = max(0.0, min(1.0, ((gx - a[0]) * dx + (gy - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
            d = hypot(gx - a[0] - t * dx, gy - a[1] - t * dy)
            if best is None or d < best[0]:
                best = (d, cum[i] + t * (cum[i + 1] - cum[i]))
        if best and best[0] < 1.5:
            cuts.append((best[1] - gw / 2 - 0.3, best[1] + gw / 2 + 0.3))

    def at(s):
        for i in range(len(line) - 1):
            if s <= cum[i + 1] or i == len(line) - 2:
                t = (s - cum[i]) / ((cum[i + 1] - cum[i]) or 1e-9)
                return (line[i][0] + (line[i + 1][0] - line[i][0]) * t, line[i][1] + (line[i + 1][1] - line[i][1]) * t)
    runs, s0 = [], 0.0
    for lo, hi in sorted(cuts):
        if lo > s0 + 0.05:
            runs.append((s0, lo))
        s0 = max(s0, hi)
    if cum[-1] > s0 + 0.05:
        runs.append((s0, cum[-1]))
    if not cuts:
        return [line]
    return [[at(lo)] + [p for p, s in zip(line, cum) if lo + 0.05 < s < hi - 0.05] + [at(hi)] for lo, hi in runs]


def _barrier_run(b, c, f, line, kind, style, h, mk, solid, step, total, terrain, gates, obs, lod):
    pts = _path(line, (12.0 if lod else 6.0) if solid else step)
    base = []                                                     # the bays that got a fence: the low wall goes under these only
    for a, e in zip(pts, pts[1:]):
        m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
        if any(hypot(m[0] - g[0], m[1] - g[1]) < g[2] / 2 + 0.3 for g in gates):
            continue                                              # the opening of a gate
        if obstacle_hit(m, obs) is not None:
            continue                                              # never across a baked road, sidewalk or walk
        if kind == 'hedge':
            _wall(b, c, a, e, 0.9, None, h, terrain, mk)
        elif kind == 'wall' or style == 'masonry':
            t = float(f.get('thickness') or 0.3)
            _wall(b, c, a, e, t, None, h, terrain, mk)
            if not lod:                                           # coping: a lighter top face a little wider than the wall
                L_ = hypot(e[0] - a[0], e[1] - a[1]) or 1.0
                nx_, ny_ = -(e[1] - a[1]) / L_ * (t / 2 + 0.05), (e[0] - a[0]) / L_ * (t / 2 + 0.05)
                za_, ze_ = terrain(*a) + h + 0.02, terrain(*e) + h + 0.02
                b.face_to([(a[0] - nx_, a[1] - ny_, za_), (e[0] - nx_, e[1] - ny_, ze_), (e[0] + nx_, e[1] + ny_, ze_), (a[0] + nx_, a[1] + ny_, za_)],
                          mk, (a[0], a[1], za_ + 50.0), tint=1.12)
        elif style == 'panel':
            _wall(b, c, a, e, 0.08, 0.05, h, terrain, mk)
        else:
            # open fence: posts and rails (bars and mesh read as rails at game distance); a low wall under it if surveyed
            bh = float(f.get('base_height') or 0.0) if style == 'masonry+bars' else 0.0
            if c is not None:
                za, ze = terrain(*a), terrain(*e)
                c.add([(a[0], a[1], za - 0.4), (e[0], e[1], ze - 0.4), (e[0], e[1], ze + min(h, 2.4)), (a[0], a[1], za + min(h, 2.4))],
                      [(0, 1, 2, 3), (3, 2, 1, 0)], None)
            if lod:
                continue
            za, ze = terrain(*a), terrain(*e)
            _post(b, a[0], a[1], za, 0.3 if bh else 0.08, h, _m('#cfc8b8') if bh else mk)
            rails = (bh + 0.12, h - 0.06) if style in ('mesh', '') or kind == 'railing' or total > 150.0 else (bh + 0.12, (bh + h) / 2, h - 0.06)
            for r in rails:
                _rail(b, a, e, za, ze, r, mk)
            if bh > 0.05:
                # one piece with the bay before it while they run straight on and stay under 12 m (long pieces: fewer faces)
                p = base[-1] if base else None
                if p and p[1] == a and hypot(e[0] - p[0][0], e[1] - p[0][1]) <= 12.0 and \
                        abs((a[0] - p[0][0]) * (e[1] - a[1]) - (a[1] - p[0][1]) * (e[0] - a[0])) < 0.02 * hypot(e[0] - a[0], e[1] - a[1]):
                    base[-1] = (p[0], e)
                else:
                    base.append((a, e))
    for a, e in base:
        _wall(b, None, a, e, 0.3, None, float(f['base_height']), terrain, _m('#cfc8b8'))
    if not lod and not solid and kind != 'hedge' and pts:
        e = pts[-1]
        if obstacle_hit(e, obs) is None:
            _post(b, e[0], e[1], terrain(*e), 0.08, h, mk)


def _leaf_solid(c, a, e, h):
    """An open gate leaf stops a walker like the fence it belongs to (walkers waded through the parked leaves)."""
    if c is not None:
        c.add([(a[0], a[1], a[2] - 0.2), (e[0], e[1], e[2] - 0.2), (e[0], e[1], e[2] + min(h, 2.4)), (a[0], a[1], a[2] + min(h, 2.4))],
              [(0, 1, 2, 3), (3, 2, 1, 0)], None)


def _gate(b, c, f, terrain, lines, obs, lod):
    x, y = f['at'][0], f['at'][1]
    w, h = float(f.get('width') or 6.0), float(f.get('height') or 2.2)
    pw = float((f.get('piers') or {}).get('w') or 0.5)
    ph = float((f.get('piers') or {}).get('h') or h + 0.3)
    # the leaf line: along the nearest fence / wall if one passes here, else square to the direction of travel
    best = None
    for a, e in lines:
        dx, dy = e[0] - a[0], e[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1e-9)))
        d = hypot(x - a[0] - t * dx, y - a[1] - t * dy)
        if d < 5.0 and (best is None or d < best[0]):
            best = (d, atan2(dy, dx))
    ang = best[1] if best else radians(90.0 - float(f.get('heading') or 0.0)) + pi / 2
    ux, uy = cos(ang), sin(ang)
    mk = _m(f.get('colour') or '#4a4d50')
    pm = _m('#cfc8b8') if pw >= 0.6 else mk
    z = terrain(x, y)
    style = f.get('style') or 'swing'
    for s in (1, -1):
        px, py = x + s * ux * (w / 2 + pw / 2), y + s * uy * (w / 2 + pw / 2)
        if obstacle_hit((px, py), obs) is not None:
            continue
        zp = terrain(px, py)
        with b.at(T(px, py, 0), RZ(degrees(ang))):
            b.box(-pw / 2, -pw / 2, zp - 0.4, pw / 2, pw / 2, zp + ph, pm, bottom=False)
            if pw >= 0.6 and not lod:
                b.box(-pw / 2 - 0.06, -pw / 2 - 0.06, zp + ph, pw / 2 + 0.06, pw / 2 + 0.06, zp + ph + 0.12, pm)
        if c is not None:
            c.cbox(px, py, zp - 0.4, max(pw, 0.3), max(pw, 0.3), min(ph, 2.6) + 0.4, None)
        if lod:
            continue
        if style == 'swing':
            # the leaf on this side, swung open at right angles to the line
            hx, hy = x + s * ux * w / 2, y + s * uy * w / 2
            # leaves open INTO the site: towards the sheet centre, where the building stands (a plan's `heading` is
            # given both ways round, so it cannot say which side is inside); if a baked street lies there, the other way
            sw = 1.0 if (-uy * -x + ux * -y) >= 0 else -1.0
            ex, ey = hx - sw * uy * (w / 2 - 0.1), hy + sw * ux * (w / 2 - 0.1)
            if obstacle_hit(((hx + ex) / 2, (hy + ey) / 2), obs) is not None:
                ex, ey = hx + sw * uy * (w / 2 - 0.1), hy - sw * ux * (w / 2 - 0.1)
            if obstacle_hit(((hx + ex) / 2, (hy + ey) / 2), obs) is None:
                ze = terrain(ex, ey)
                for r in (0.15, h * 0.55, h - 0.05):
                    b.bar((hx, hy, zp + r), (ex, ey, ze + r), 0.06, mk)
                for t in (0.0, 0.5, 1.0):
                    qx, qy = hx + (ex - hx) * t, hy + (ey - hy) * t
                    b.bar((qx, qy, zp + 0.15), (qx, qy, zp + h - 0.05), 0.05, mk)
                _leaf_solid(c, (hx, hy, zp), (ex, ey, ze), h)
        elif style == 'boom' and s > 0:
            b.box(px - 0.18, py - 0.18, zp, px + 0.18, py + 0.18, zp + 1.1, pm)
            b.bar((px, py, zp + 1.0), (px - s * ux * w * cos(radians(78)), py - s * uy * w * cos(radians(78)), zp + 1.0 + w * sin(radians(78))), 0.1, mk)
        elif style == 'sliding' and s > 0:
            # the leaf rolled aside behind the fence
            ax_, ay_ = px + ux * 0.3 - uy * 0.25, py + uy * 0.3 + ux * 0.25
            bx_, by_ = ax_ + ux * w, ay_ + uy * w
            if obstacle_hit(((ax_ + bx_) / 2, (ay_ + by_) / 2), obs) is None:
                zb = terrain(bx_, by_)
                for r in (0.2, h * 0.55, h - 0.05):
                    b.bar((ax_, ay_, zp + r), (bx_, by_, zb + r), 0.06, mk)
                for t in (0.0, 0.33, 0.66, 1.0):
                    qx, qy = ax_ + (bx_ - ax_) * t, ay_ + (by_ - ay_) * t
                    b.bar((qx, qy, zp + 0.2), (qx, qy, zp + h - 0.05), 0.05, mk)
                _leaf_solid(c, (ax_, ay_, zp), (bx_, by_, zb), h)
    if style == 'arch':
        # a beam across between the pier heads; nothing hangs below 4.2 m over the way through
        bz = max(z + ph - 0.9, z + 4.2)
        with b.at(T(x, y, 0), RZ(degrees(ang))):
            b.box(-w / 2 - pw, -pw / 2, bz, w / 2 + pw, pw / 2, bz + 0.9, pm)
            if not lod:
                b.box(-w / 2 - pw - 0.08, -pw / 2 - 0.08, bz + 0.9, w / 2 + pw + 0.08, pw / 2 + 0.08, bz + 1.05, pm)


def _parking(b, f, terrain, keep, lod):
    poly = [(p[0], p[1]) for p in f['polygon']]
    drape(b, poly, terrain, _m(f.get('colour') or GROUND['asphalt'], rough=0.95), PAVE, 20.0 if lod else 10.0, keep)
    if lod:
        return
    bw, bl = (f.get('bay') or [2.5, 5.0])[:2]
    aisle = float(f.get('aisle') or 6.0)
    if 'aisle_heading' in f:
        ang = radians(90.0 - float(f['aisle_heading']))
    else:                                                          # along the longest side
        n = len(poly)
        k = max(range(n), key=lambda i: hypot(poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1]))
        ang = atan2(poly[(k + 1) % n][1] - poly[k][1], poly[(k + 1) % n][0] - poly[k][0])
    ux, uy, vx, vy = cos(ang), sin(ang), -sin(ang), cos(ang)
    us = [p[0] * ux + p[1] * uy for p in poly]
    vs = [p[0] * vx + p[1] * vy for p in poly]
    mk = _m(f.get('line_colour') or '#e8e8e2', rough=0.9, jitter=0.0)
    module = 2 * bl + aisle
    rows = max(1, int((max(vs) - min(vs)) / module + 0.5))
    v0 = (min(vs) + max(vs)) / 2 - rows * module / 2 + aisle / 2
    nlines = rows * (int((max(us) - min(us)) / bw) + 1)
    every = max(1, int(ceil(nlines / 90.0)))                       # a big car park shows every second or third line

    def ok(u, v):
        x, y = u * ux + v * vx, u * uy + v * vy
        return point_in_poly(x, y, poly) and keep(x, y)
    for r in range(rows):
        va = v0 + r * module
        k = 0
        u = min(us) + 0.6
        while u < max(us) - 0.3:
            if k % every == 0:
                # one line across the two rows that stand nose to nose; a single row where only one fits the outline
                spans = [(va, va + 2 * bl)] if ok(u, va + 0.2) and ok(u, va + bl) and ok(u, va + 2 * bl - 0.2) else \
                    [(v_lo, v_hi) for v_lo, v_hi in ((va, va + bl), (va + bl, va + 2 * bl))
                     if ok(u, v_lo + 0.2) and ok(u, v_hi - 0.2) and ok(u, (v_lo + v_hi) / 2)]
                for v_lo, v_hi in spans:
                    _strip(b, [(u * ux + v_lo * vx, u * uy + v_lo * vy), (u * ux + v_hi * vx, u * uy + v_hi * vy)], 0.12, terrain, mk, LINE)
            u += bw
            k += 1


def _tree(b, c, x, y, z, kind, h, crown, lod):
    seg = 4 if lod else 6
    trunk = _m('#7d6648', jitter=0.06)
    s = b.rng.uniform(0.9, 1.1)
    h, crown = h * s, crown * s
    with b.at(T(x, y, z), RZ(b.rng.uniform(0, 360))):
        if kind == 'palm':
            leaf = _m('#55793c', jitter=0.1)
            b.cyl(0, 0, -0.2, 0.2, h - 0.3, trunk, seg=seg, r1=0.14, caps=False)
            for k in range(5 if lod else 8):
                a = 2 * pi * k / (5 if lod else 8)
                ca, sa = cos(a), sin(a)
                r1, r2, wd = crown * 0.28, crown * 0.55, crown * 0.11
                p = [(0, 0, h - 0.4), (r1 * ca, r1 * sa, h + 0.3), (r2 * ca, r2 * sa, h - 0.5)]
                for (xa, ya, za), (xb, yb, zb) in zip(p, p[1:]):
                    q = [(xa + sa * wd, ya - ca * wd, za), (xb + sa * wd, yb - ca * wd, zb), (xb - sa * wd, yb + ca * wd, zb), (xa - sa * wd, ya + ca * wd, za)]
                    b.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], leaf)
        elif kind == 'cypress':
            leaf = _m('#3f5f38', jitter=0.08)
            b.cyl(0, 0, -0.2, 0.12, h * 0.15 + 0.2, trunk, seg=seg, caps=False)
            b.lathe([(crown * 0.32, h * 0.1), (crown * 0.5, h * 0.3), (crown * 0.3, h * 0.72), (0.0, h)], seg, leaf)
        elif kind == 'shrub':
            leaf = _m('#5c7f3f', jitter=0.1)
            b.lathe([(crown * 0.35, 0.0), (crown * 0.5, h * 0.45), (crown * 0.3, h * 0.9), (0.0, h)], seg, leaf)
        else:
            leaf = _m('#57793b', jitter=0.1)
            b.cyl(0, 0, -0.2, 0.16, h * 0.4 + 0.2, trunk, seg=seg, r1=0.11, caps=False)
            b.lathe([(crown * 0.22, h * 0.32), (crown * 0.5, h * 0.55), (crown * 0.42, h * 0.8), (0.0, h)], seg, leaf)
    if c is not None:
        # a cypress or shrub is leaves down to knee height: solid at its lower crown, or the player walks through it
        r_ = crown * 0.4 if kind in ('cypress', 'shrub') else 0.2
        c.cyl(x, y, z - 0.2, r_, min(h, 2.4) + 0.2, None, seg=6)


def _known_poly(poly, known):
    return known(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def _points(f):
    return [(p[0], p[1]) for p in (f.get('points') or ([f['at']] if 'at' in f else []))]


def build_features(b, c, feats, terrain, obs, roads, lod=False):
    """Add every feature of a plan to builder b (and its solid parts to collider c). Returns counts by type."""
    counts = {}
    known = getattr(terrain, 'known', lambda x, y: True)
    # a road or walk is an obstacle, and so is ground whose height the sheet does not know
    obs = list(obs) + [_Unknown(known)]

    def keep(x, y):
        return known(x, y) and obstacle_hit((x, y), roads) is None
    gates = [(f['at'][0], f['at'][1], float(f.get('width') or 6.0)) for f in feats if f['type'] == 'gate']
    lines = [(a, e) for f in feats if f['type'] in ('fence', 'wall', 'railing', 'hedge') and f.get('path')
             for a, e in zip(_path(f['path'], 1e9, f.get('closed', False)), _path(f['path'], 1e9, f.get('closed', False))[1:])]
    for f in feats:
        k = f['type']
        n0 = len(b.f)
        if k in ('fence', 'wall', 'railing', 'hedge') and f.get('path'):
            if lod and not (k in ('wall', 'hedge') or f.get('style') in ('masonry', 'panel')):
                continue
            _barrier(b, c, f, terrain, gates, obs, lod)
        elif k == 'gate' and known(f['at'][0], f['at'][1]):
            _gate(b, c, f, terrain, lines, obs, lod)
        elif k == 'kerb' and f.get('path') and not lod:
            mk = _m(f.get('colour') or '#bdb9ae')
            pts = _path(f['path'], 4.0, f.get('closed', False))
            for a, e in zip(pts, pts[1:]):
                if known((a[0] + e[0]) / 2, (a[1] + e[1]) / 2):
                    _wall(b, None, a, e, float(f.get('width') or 0.3), None, float(f.get('height') or 0.15), terrain, mk, solid=False)
        elif k == 'paving' and f.get('polygon'):
            mk = _m(f.get('colour') or GROUND.get(f.get('material'), GROUND['concrete']), rough=0.95, jitter=0.02, noise=0.03)
            drape(b, f['polygon'], terrain, mk, PAVE + float(f.get('lift', 0.0 if f.get('material') == 'grass' else 0.01)), 20.0 if lod else 10.0, keep)
        elif k == 'parking' and f.get('polygon'):
            _parking(b, f, terrain, keep, lod)
        elif k == 'marking' and f.get('path') and not lod:
            _strip(b, _path(f['path'], 4.0, f.get('closed', False)), float(f.get('width') or 0.15), terrain,
                   _m(f.get('colour') or '#e8e8e2', rough=0.9, jitter=0.0), LINE)
        elif k == 'lamp' and not lod:
            mk, head = _m(f.get('colour') or '#8c9092', rough=0.5), _m('#fff3d0', emit=0.8, jitter=0.0)
            h, arms = float(f.get('height') or 8.0), int(f.get('arms') if f.get('arms') is not None else 1)
            for x, y in _points(f):
                if obstacle_hit((x, y), obs, 0.2) is not None:
                    continue
                z = terrain(x, y)
                with b.at(T(x, y, z)):
                    b.cyl(0, 0, -0.3, 0.09, h + 0.3, mk, seg=5, r1=0.06, caps=False)
                    if arms == 0:
                        b.lathe([(0.0, h), (0.22, h + 0.15), (0.22, h + 0.4), (0.0, h + 0.55)], 6, head)
                    for s in ((1,) if arms == 1 else (1, -1) if arms else ()):
                        b.bar((0, 0, h - 0.1), (s * 1.4, 0, h + 0.1), 0.07, mk)
                        b.box(s * 1.1, -0.14, h, s * 1.7, 0.14, h + 0.1, head)
                if c is not None:
                    c.cbox(x, y, z - 0.3, 0.3, 0.3, 3.0, None)
        elif k == 'flagpole':
            h = float(f.get('height') or 10.0)
            for x, y in _points(f):
                if obstacle_hit((x, y), obs, 0.2) is not None:
                    continue
                z = terrain(x, y)
                with b.at(T(x, y, 0)):
                    if f.get('flag') == 'kurdistan':
                        if 'FlagRed' not in elib.MATS:
                            palette(FLAG_PAL)
                        kurdistan_flag(b, z, pole_h=h, fw=h * 0.34, fh=h * 0.225, lod=lod or len(_points(f)) > 2, base=0.4)
                    elif not lod:
                        b.cyl(0, 0, z - 0.3, 0.09, h + 0.3, _m('#d9dadb', rough=0.4), seg=6, r1=0.05, caps=False)
                if c is not None:
                    c.cbox(x, y, z - 0.3, 0.4, 0.4, 3.0, None)
        elif k == 'tree':
            for x, y in _points(f):
                # a surveyed row of trees does not know about the gates: none in the way through one
                if obstacle_hit((x, y), obs, 0.3) is None and not any(hypot(x - g[0], y - g[1]) < g[2] / 2 + 1.5 for g in gates):
                    _tree(b, c, x, y, terrain(x, y), f.get('kind') or 'broadleaf', float(f.get('height') or 6.0), float(f.get('crown') or 4.0), lod)
        elif k == 'bollard' and not lod:
            mk = _m(f.get('colour') or '#6f7275')
            for x, y in _points(f):
                if obstacle_hit((x, y), obs, 0.1) is None:
                    z = terrain(x, y)
                    b.cyl(x, y, z - 0.2, 0.11, float(f.get('height') or 0.9) + 0.2, mk, seg=6)
                    if c is not None:
                        c.cbox(x, y, z - 0.2, 0.3, 0.3, 1.2, None)
        elif k == 'booth' and f.get('polygon') and _known_poly(f['polygon'], known):
            poly = ccw([(p[0], p[1]) for p in f['polygon']])
            zs = [terrain(*p) for p in poly]
            z0, h = max(zs), float(f.get('height') or 3.0)
            b.prism(poly, min(zs) - 0.4, z0 + h, _m(f.get('colour') or '#d8d4c8'))
            if not lod:
                b.prism(offset_closed(poly, 0.03), z0 + 1.0, z0 + 2.1, _m('#2f3a40', jitter=0.0), cap=False)
                b.prism(offset_closed(poly, 0.35), z0 + h, z0 + h + 0.16, _m('#b9b5aa'), bottom=True)
            if c is not None:
                c.prism(poly, min(zs) - 0.4, z0 + h, None)
        elif k == 'canopy' and f.get('polygon') and _known_poly(f['polygon'], known):
            poly = ccw([(p[0], p[1]) for p in f['polygon']])
            z0 = max(terrain(*p) for p in poly)
            h, t = float(f.get('height') or 5.0), float(f.get('thickness') or 0.4)
            mk = _m(f.get('colour') or '#e6e2d8')
            b.prism(poly, z0 + h - t, z0 + h, mk, bottom=True)
            if 'tent' in (f.get('note') or '').lower() or f.get('roof') == 'tent':
                cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
                rise = 0.35 * min(max(p[0] for p in poly) - min(p[0] for p in poly), max(p[1] for p in poly) - min(p[1] for p in poly))
                n = len(poly)
                for i in range(n):
                    b.face_to([(poly[i][0], poly[i][1], z0 + h), (poly[(i + 1) % n][0], poly[(i + 1) % n][1], z0 + h), (cx, cy, z0 + h + rise)],
                              mk, (poly[i][0] * 2 - cx, poly[i][1] * 2 - cy, z0 + h + 60.0))
            for p in f.get('columns') or []:
                if obstacle_hit((p[0], p[1]), obs, 0.2) is not None:
                    continue
                zc = terrain(p[0], p[1])
                b.cyl(p[0], p[1], zc - 0.3, 0.2, z0 + h - t - zc + 0.3, mk, seg=5 if lod else 8, caps=False)
                if c is not None:
                    c.cbox(p[0], p[1], zc - 0.3, 0.5, 0.5, 3.0, None)
        elif k == 'water' and f.get('polygon') and _known_poly(f['polygon'], known):
            ring = ccw([(p[0], p[1]) for p in f['polygon']])
            rim = float(f.get('rim_height') or 0.4)
            zt = max(terrain(*p) for p in ring) + rim
            out = offset_closed(ring, 0.3)
            b.cap(ring, zt - 0.12, _m(f.get('colour') or '#2f7f78', rough=0.08, jitter=0.0))
            kerb = _m('#c9c2b4')
            n = len(ring)
            for i in range(n):
                j = (i + 1) % n
                zg = _low(terrain, out[i], out[j]) - 0.4
                b.add([(ring[i][0], ring[i][1], zt), (ring[j][0], ring[j][1], zt), (out[j][0], out[j][1], zt), (out[i][0], out[i][1], zt)], [(3, 2, 1, 0)], kerb)
                b.add([(out[i][0], out[i][1], zg), (out[j][0], out[j][1], zg), (out[j][0], out[j][1], zt), (out[i][0], out[i][1], zt)], [(0, 1, 2, 3)], kerb)
                b.add([(ring[j][0], ring[j][1], zt - 0.4), (ring[i][0], ring[i][1], zt - 0.4), (ring[i][0], ring[i][1], zt), (ring[j][0], ring[j][1], zt)], [(0, 1, 2, 3)], kerb, tint=0.85)
                if c is not None:       # 0.45 m over the rim, as at the lakes: walkers stepped into the basins
                    c.add([(out[i][0], out[i][1], zg), (out[j][0], out[j][1], zg), (out[j][0], out[j][1], zt + 0.45), (out[i][0], out[i][1], zt + 0.45)],
                          [(0, 1, 2, 3), (3, 2, 1, 0)], None)
        elif k == 'planter' and (f.get('polygon') or f.get('points')):
            mk, green = _m(f.get('colour') or '#c2bbab'), _m('#5c7f3f', jitter=0.1)
            polys = [ccw([(p[0], p[1]) for p in f['polygon']])] if f.get('polygon') else []
            w, d, h = (list(f.get('size') or [1.2, 1.2, 0.5]) + [0.5, 0.5])[:3]
            polys += [[(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)] for x, y in _points(f)]
            for poly in polys:
                if obstacle_hit((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)), obs) is not None:
                    continue
                zs = [terrain(*p) for p in poly]
                b.prism(poly, min(zs) - 0.3, max(zs) + h, mk, cap=False)
                b.cap(poly, max(zs) + h - 0.05, green)
                if c is not None:
                    c.prism(poly, min(zs) - 0.3, max(zs) + h, None)
        elif k in ('bench', 'sign_board', 'statue') and not lod:
            w, d, h = (list(f.get('size') or []) + [1.8, 0.5, 0.9])[:3]
            mk = _m(f.get('colour') or ('#8a6a45' if k == 'bench' else '#e9e7e0'))
            for x, y in _points(f):
                if obstacle_hit((x, y), obs, 0.2) is not None:
                    continue
                z = terrain(x, y)
                with b.at(T(x, y, z), RZ(90.0 - float(f.get('heading') or 0.0))):
                    if k == 'bench':
                        b.box(-w / 2, -d / 2, 0.38, w / 2, d / 2, 0.46, mk)
                        b.box(-w / 2, d / 2 - 0.06, 0.46, w / 2, d / 2, h, mk)
                        for s in (-1, 1):
                            b.box(s * (w / 2 - 0.12) - 0.04, -d / 2, -0.1, s * (w / 2 - 0.12) + 0.04, d / 2, 0.38, _m('#55585a'))
                    elif k == 'sign_board':                        # a blank board on two posts: no lettering
                        for s in (-1, 1):
                            b.box(s * w / 2 - 0.05, -0.05, -0.3, s * w / 2 + 0.05, 0.05, h, _m('#8c9092'))
                        b.box(-w / 2, -0.04, h * 0.45, w / 2, 0.04, h, mk)
                    else:                                          # a plain bust on a plinth
                        b.box(-w / 2, -d / 2, -0.2, w / 2, d / 2, h * 0.62, mk)
                        b.lathe([(w * 0.42, h * 0.62), (w * 0.3, h * 0.74), (w * 0.14, h * 0.8), (w * 0.2, h * 0.9), (0.0, h)], 6, mk)
                if c is not None:               # turned with the bench (an axis box stood across a turned bench)
                    with c.at(T(x, y, z), RZ(90.0 - float(f.get('heading') or 0.0))):
                        c.box(-max(w, 0.4) / 2, -max(d, 0.4) / 2, -0.2, max(w, 0.4) / 2, max(d, 0.4) / 2, min(h, 2.0), None)
        else:
            continue
        if len(b.f) > n0:
            counts[k] = counts.get(k, 0) + 1
    return counts


def add_site(model_id, site, info, skip=(), only=None):
    """Build sites/<id>.plan.json next to a finished model and add its numbers to `info`. Does nothing without a plan."""
    path = '%s/sites/%s.plan.json' % (ROOT, model_id)
    if not os.path.exists(path):
        return None
    plan = json.load(open(path))
    feats = [f for f in plan['features'] if f['type'] not in skip and (only is None or f['type'] in only)]
    terrain = site_terrain(site, info.get('groundY') or 0.0)
    obs, roads = site_obstacles(site), site_obstacles(site, walks=False)
    # a plan that mostly lies beyond the sheet's terrain grid would come out in fragments: it waits for a larger sheet
    xy = [q for f in feats for q in (f.get('path') or []) + (f.get('polygon') or []) + (f.get('points') or []) + ([f['at']] if 'at' in f else [])]
    share = sum(1 for q in xy if terrain.known(q[0], q[1])) / max(1, len(xy))
    if share < 0.6:
        info.setdefault('notes', []).append('Site plan %s is NOT built: only %d %% of it lies inside the terrain grid of the site sheet; '
                                            'it needs a larger sheet.' % (os.path.basename(path), round(share * 100)))
        print('site', model_id, 'skipped: %d %% inside the terrain grid' % round(share * 100))
        return None
    cb = B(seed=5)
    tris, counts = {}, {}
    for lod in (False, True):
        b = B(seed=11)
        got = build_features(b, None if lod else cb, feats, terrain, obs, roads, lod)
        if not lod:
            counts = got
        if b.f:
            b.emit(model_id + ('_site_lod' if lod else '_site'), 'ExportLOD' if lod else 'Export')
        tris[lod] = b.tris()
    if cb.f:
        col = cb.emit('Collider_site', 'Collider')
        col.hide_render = True
        col.hide_set(True)
    info['tris'] = info.get('tris', 0) + tris[False]
    info['lod_tris'] = info.get('lod_tris', 0) + tris[True]
    info['collider_tris'] = info.get('collider_tris', 0) + cb.tris()
    info['site'] = dict(plan=os.path.basename(path), features=counts, tris=tris[False], lod_tris=tris[True], collider_tris=cb.tris())
    info.setdefault('notes', []).append(
        'Site plan %s is part of the model: objects %s_site (Export), %s_site_lod (ExportLOD) and Collider_site (Collider) - '
        'the surveyed fences, walls, gates (open), kerbs, pavings, car parks, lamps and trees round the building, lying on the '
        'baked ground. Clear baked props and trees only where they stand inside one of these features.'
        % (os.path.basename(path), model_id, model_id))
    print('site', model_id, counts, tris, cb.tris())
    return info['site']
