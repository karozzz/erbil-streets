"""Franso Hariri Stadium, Erbil — built in live Blender from refs/franso-hariri-stadium (25 photos + OSM).

Local stadium frame: origin = pitch centre, u (X) = east side, v (Y) = long axis pointing 352° (8° west of
north). The main roofed stand is on the west (-u), the lettered stand on the east (+u). Z = 0 is the
pitch/track level; everything outside goes down to BASE so it meets the un-flattened terrain.
"""
import json
import math
import os
from math import sin, cos, pi, radians, degrees, atan2, hypot, floor, ceil

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'franso_hariri_stadium'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
REF = ROOT + '/refs/franso-hariri-stadium/footprint.json'
SITE = ROOT + '/sites/franso_hariri_stadium.json'
AXIS = 8.0      # long axis is 8 deg west of north
BASE = -4.0     # plinth depth below pitch level (updated from the site sheet)

# inner rim of the stands (edge of the blue apron): rounded rectangle
AU, AV, RC = 55.5, 90.5, 38.0
# stand section
ROWS, TREAD, RISE, Z1 = 19, 0.78, 0.39, 1.1
ZTOP = Z1 + ROWS * RISE          # concourse level behind the last row (8.51)
PARAPET = 1.2
PAR_T = 0.25
MAIN_HALF = 25.5                 # the roofed main stand takes v in [-25.5, 25.5] on the west side
GATE_H = 3.3
GATE_ROW = 7                     # rows below this are cut away at gates
CELL = 1.5                       # seat cell of the letter fields

PAL = {
    'Concrete': dict(colour='#cbbf9f', jitter=0.035, noise=0.07),
    'ConcreteDark': dict(colour='#8d877b', jitter=0.03, noise=0.06),
    'Render': dict(colour='#e3e7de', jitter=0.02, noise=0.05),
    'RedTrim': dict(colour='#b8382c', rough=0.6),
    'PinkFrame': dict(colour='#b9756b', jitter=0.03, noise=0.05),
    'Grass': dict(colour='#5b8a47', rough=0.95),
    'Line': dict(colour='#eef0ea', rough=0.8),
    'Track': dict(colour='#4f86c4', rough=0.9, noise=0.04),
    'Apron': dict(colour='#6ea0d2', rough=0.9, noise=0.05),
    'Sand': dict(colour='#d8c69a', rough=0.95),
    'SeatYellow': dict(colour='#d9b53a', rough=0.7, jitter=0.07),
    'SeatGrey': dict(colour='#4c4f55', rough=0.7, jitter=0.07),
    'SeatCream': dict(colour='#e3dcc6', rough=0.7, jitter=0.06),
    'SeatRed': dict(colour='#8e2626', rough=0.6, jitter=0.05),
    'BarYellow': dict(colour='#e2b833', rough=0.55),
    'BarNavy': dict(colour='#232a45', rough=0.55),
    'Steel': dict(colour='#b9bdc2', rough=0.45),
    'SteelWhite': dict(colour='#ecece7', rough=0.5),
    'RoofGrey': dict(colour='#a5a6a1', rough=0.7, noise=0.05),
    'Cladding': dict(colour='#687780', rough=0.45, jitter=0.02),
    'CladLight': dict(colour='#8f9aa0', rough=0.45, jitter=0.02),
    'Perf': dict(colour='#7d8990', rough=0.5, jitter=0.035),
    'Timber': dict(colour='#b8864e', rough=0.7, jitter=0.09),
    'GlassDark': dict(colour='#26323d'),
    'GlassBox': dict(colour='#6f8791'),
    'Lamp': dict(colour='#fff4d2', emit=2.0, rough=0.3),
    'Screen': dict(colour='#141a26', emit=0.25, rough=0.3),
    'ScreenLit': dict(colour='#e6c84a', emit=1.6, rough=0.3),
    'Paving': dict(colour='#9a9a96', jitter=0.03, noise=0.05),
    'Statue': dict(colour='#e6e2d6', rough=0.6),
    'Black': dict(colour='#1d1d1d', rough=0.6),
    'Net': dict(colour='#f4f4f0', rough=0.7),
    'RedCarpet': dict(colour='#9c2a2a', rough=0.9),
    'Door': dict(colour='#5a4630', rough=0.6),
}


# ----------------------------------------------------------------------------- site frame

def site_frame():
    """From the site sheet: Blender XY of the pitch centre, the long-axis angle, the footprint
    ring and a terrain sampler (world y) in Blender XY."""
    site = json.load(open(SITE))
    fp = json.load(open(REF))
    fr = site['frame']
    k = 6378137.0 * pi / 180.0
    kx = k * cos(radians(36.1898))      # the game projects around its own origin latitude

    def bxy(lat, lon):
        return ((lon - fr['lon']) * kx, (lat - fr['lat']) * k)
    pr = [bxy(*p) for p in fp['features'][1]['ring_latlon'][:4]]
    pc = (sum(p[0] for p in pr) / 4, sum(p[1] for p in pr) / 4)
    edges = sorted(((hypot(pr[(i + 1) % 4][0] - pr[i][0], pr[(i + 1) % 4][1] - pr[i][1]), i) for i in range(4)), reverse=True)
    i = edges[0][1]
    dx, dy = pr[(i + 1) % 4][0] - pr[i][0], pr[(i + 1) % 4][1] - pr[i][1]
    if dy < 0:
        dx, dy = -dx, -dy
    axis = degrees(atan2(-dx, dy))
    tr = site['terrain']
    ox, oy = tr['origin']
    step, rows = tr['step'], tr['rows']

    def terrain(x, y):
        fx = min(max((x - ox) / step, 0.0), len(rows[0]) - 1.001)
        fy = min(max((y - oy) / step, 0.0), len(rows) - 1.001)
        c, r = int(fx), int(fy)
        tx, ty = fx - c, fy - r
        return ((rows[r][c] * (1 - tx) + rows[r][c + 1] * tx) * (1 - ty) +
                (rows[r + 1][c] * (1 - tx) + rows[r + 1][c + 1] * tx) * ty)
    return pc, axis, [tuple(p) for p in site['footprint']['blender']], terrain, tr


# ------------------------------------------------------------------------- rim stations

def walkway(nu):
    """Front walkway and rear concourse widths; they vary round the bowl (west / ends / east)."""
    c2 = nu * nu
    side_f, side_r = (2.0, 3.0) if nu > 0 else (0.7, 0.0)
    return side_f * c2 + 1.5 * (1 - c2), side_r * c2 + 2.2 * (1 - c2)


def split_groups(L, group=10.8, aisle=1.2, seats=4):
    """Bays along a run of length L: aisle, seats x4, aisle, ..., aisle."""
    g = max(1, round((L - aisle) / group))
    seat = ((L - aisle) / g - aisle) / seats
    out = []
    for _ in range(g):
        out.append(('aisle', aisle))
        out += [('seat', seat)] * seats
    out.append(('aisle', aisle))
    return out


def rim_stations():
    """Stations round the inner rim, anticlockwise from the middle of the east side.
    Each: dict(p=(u, v), n=(nu, nv), kind=<bay from this station to the next>, ...)."""
    st = []

    def straight(p0, d, bays, sec):
        s = 0.0
        n = (d[1], -d[0])
        for bay in bays:
            kind, L = bay[0], bay[1]
            extra = bay[2] if len(bay) > 2 else {}
            st.append(dict(p=(p0[0] + d[0] * s, p0[1] + d[1] * s), n=n, kind=kind, sec=sec, L=L, **extra))
            s += L

    def corner(c, a0, sec, groups=7, aisle_deg=1.5, seats=4, first_gate=0.0):
        seq = []
        for g in range(groups):
            seq.append(('aisle', aisle_deg))
            seq += [('seat', 0.0)] * seats
        if first_gate:
            seq[0] = ('gate', first_gate)
        fixed = sum(d for _, d in seq)
        seat_deg = (90.0 - fixed) / (groups * seats)
        a = a0
        for kind, da in seq:
            da = da or seat_deg
            ra = radians(a)
            n = (cos(ra), sin(ra))
            st.append(dict(p=(c[0] + RC * n[0], c[1] + RC * n[1]), n=n, kind=kind, sec=sec,
                           L=radians(da) * (RC + 9)))
            a += da

    sv = AV - RC   # half length of the straight sides (52.5)
    su = AU - RC   # half length of the straight ends (17.5)
    # east side north half: tunnel, aisle, ERBIL field, aisle, seats (the reader's left is north)
    e_n = [('tunnel', 2.5), ('aisle', 1.2)]
    e_n += [('seat', CELL, dict(word='ERBIL', col=29 - j, cols=30)) for j in range(30)]
    e_n += [('aisle', 1.2)]
    e_n += [('seat', sv - sum(b[1] for b in e_n))]
    straight((AU, 0.0), (0.0, 1.0), e_n, 'E')
    corner((AU - RC, AV - RC), 0.0, 'NE', first_gate=5.0)
    n_bays = split_groups(2 * su)
    n_bays[len(n_bays) // 2] = ('gate', n_bays[len(n_bays) // 2][1] + 2.4)
    n_bays[len(n_bays) // 2 + 1] = ('seat', n_bays[len(n_bays) // 2 + 1][1] - 1.2)
    n_bays[len(n_bays) // 2 - 1] = ('seat', n_bays[len(n_bays) // 2 - 1][1] - 1.2)
    straight((su, AV), (-1.0, 0.0), n_bays, 'N')
    corner((-(AU - RC), AV - RC), 90.0, 'NW')
    # west side going south: bowl, gate, main stand, gate, bowl
    # (the press tower stands on the north end of the main stand, so the stand zone is 4 m longer there)
    w_north = split_groups(sv - MAIN_HALF - 8.0)
    w_south = split_groups(sv - MAIN_HALF - 4.0)
    straight((-AU, sv), (0.0, -1.0),
             w_north + [('gate', 4.0), ('main', 2 * MAIN_HALF + 4.0), ('gate', 4.0)] + w_south, 'W')
    corner((-(AU - RC), -(AV - RC)), 180.0, 'SW')
    s_bays = split_groups(2 * su)
    s_bays[len(s_bays) // 2] = ('gate', s_bays[len(s_bays) // 2][1] + 2.4)
    s_bays[len(s_bays) // 2 + 1] = ('seat', s_bays[len(s_bays) // 2 + 1][1] - 1.2)
    s_bays[len(s_bays) // 2 - 1] = ('seat', s_bays[len(s_bays) // 2 - 1][1] - 1.2)
    straight((-su, -AV), (1.0, 0.0), s_bays, 'S')
    corner((AU - RC, -(AV - RC)), 270.0, 'SE')
    # east side south half: gate, seats, aisle, CLUB field, aisle, tunnel
    tail = [('aisle', 1.2)] + [('seat', CELL, dict(word='CLUB', col=23 - j, cols=24)) for j in range(24)]
    tail += [('aisle', 1.2), ('tunnel', 2.5)]
    rest = sv - sum(b[1] for b in tail) - 4.0
    e_s = [('gate', 4.0)] + [('seat', rest / 3)] * 3 + tail
    straight((AU, -sv), (0.0, 1.0), e_s, 'E')
    run = 0
    for s in st:
        s['wf'], s['wr'] = walkway(s['n'][0])
        if s['kind'] == 'seat':
            run += 1
            s['frame'] = (run % 4 == 3) if s.get('word') else (run == 3)
        else:
            run = 0
            s['frame'] = s['kind'] == 'aisle'
    return st


# ------------------------------------------------------------------------ seat lettering

GLYPH = {
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
    'B': ['####.', '#...#', '#...#', '####.', '#...#', '#...#', '####.'],
    'I': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '#####'],
    'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
    'C': ['.####', '#....', '#....', '#....', '#....', '#....', '.####'],
    'U': ['#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
}


def letter_mask(word, cols, row0=3, cell_rows=2):
    """Set of (col, row) seat cells that are lit. Column 0 is the reader's left; letters are
    5 cells wide + 1 gap, 7 cells x 2 rows tall, leaning one column per 5 rows (italic)."""
    lit = set()
    width = len(word) * 6 - 1
    c0 = (cols - width) // 2
    for li, ch in enumerate(word):
        for gy, line in enumerate(GLYPH[ch]):
            for gx, c in enumerate(line):
                if c != '#':
                    continue
                for rr in range(cell_rows):
                    row = row0 + (6 - gy) * cell_rows + rr
                    lit.add((c0 + li * 6 + gx + (row - row0) // 5 - 1, row))
    return lit


MASKS = {'ERBIL': letter_mask('ERBIL', 30), 'CLUB': letter_mask('CLUB', 24)}


# -------------------------------------------------------------------------------- bowl

TERR = [lambda u, v: 0.0]     # terrain height relative to the pitch, in stadium (u, v) coords


def gz(st):
    """Gate floor heights (at the ground wall line, at the outer end) for a gate station."""
    if 'gz' not in st:
        wf, s_rows, s_out, s_wall = sec(st)
        s_c, s_end = wf + GATE_ROW * TREAD, s_out + 2.0
        e = P(st, s_end + 1.0, 0)
        zt = TERR[0](e[0], e[1])
        zt = zt - 0.15 if zt < 0 else zt + 0.04          # sink the ramp end into the ground, never a step
        st['gz'] = (zt * (s_wall - s_c) / (s_end - s_c), zt) if zt < 0 else (zt, zt)
    return st['gz']


def P(st, s, z):
    return (st['p'][0] + st['n'][0] * s, st['p'][1] + st['n'][1] * s, z)


def sweep(b, A, Bn, prof, mat, tint=None, jitter=True):
    """Quads between two stations along a clockwise (s, z) profile (per-station point lists)."""
    pa, pb = prof(A), prof(Bn)
    for k in range(len(pa) - 1):
        q = [P(A, *pa[k]), P(A, *pa[k + 1]), P(Bn, *pb[k + 1]), P(Bn, *pb[k])]
        b.add(q, [(0, 1, 2, 3)], mat, tint=tint, jitter=jitter)


def end_face(b, st, poly, mat, forward, tint=None, jitter=True):
    """A flat polygon in the (s, z) plane of a station, clockwise list; forward=True faces the
    direction of travel."""
    pts = [P(st, s, z) for s, z in (poly if forward else poly[::-1])]
    b.add(pts, [tuple(range(len(pts)))], mat, tint=tint, jitter=jitter)


def fin(b, st, poly, half, mat, tint=None):
    """A plate of thickness 2*half standing in the (s, z) plane of a station (clockwise outline)."""
    t = (-st['n'][1], st['n'][0])
    base = [P(st, s, z) for s, z in poly]
    lo = [(x - t[0] * half, y - t[1] * half, z) for x, y, z in base]
    hi = [(x + t[0] * half, y + t[1] * half, z) for x, y, z in base]
    n = len(poly)
    k = b.jit(mat) * (tint or 1.0)
    b.add(hi, [tuple(range(n))], mat, tint=k, jitter=False)
    b.add(lo, [tuple(range(n - 1, -1, -1))], mat, tint=k, jitter=False)
    b.add(lo + hi, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, tint=k, jitter=False)


def sec(st):
    wf, wr = st['wf'], st['wr']
    s_rows = wf + ROWS * TREAD
    s_out = s_rows + wr + PAR_T
    return wf, s_rows, s_out, s_out - 6.2


def terrace_prof(r0, half_steps=False):
    def prof(st):
        wf = st['wf']
        pts = []
        for r in range(r0, ROWS):
            s0, z = wf + r * TREAD, Z1 + r * RISE
            if half_steps:
                pts += [(s0, z), (s0 + TREAD / 2, z), (s0 + TREAD / 2, z + RISE / 2), (s0 + TREAD, z + RISE / 2)]
            else:
                pts += [(s0, z), (s0 + TREAD, z)]
        pts.append((wf + ROWS * TREAD, ZTOP))
        return pts
    return prof


def seat_colour(A, row):
    word = A.get('word')
    if word:
        return 'SeatYellow' if (A['col'], row) in MASKS[word] else 'SeatGrey'
    if A['sec'] == 'E':
        return 'SeatGrey'
    return 'SeatYellow'


def straight_runs(st, key):
    """span[i] = number of bays a shared piece starting at bay i covers (0 = covered by an
    earlier bay). Runs are consecutive plain seat bays on a straight; `key(i)` breaks a run."""
    n = len(st)
    span = [1] * n
    i = 0
    while i < n:
        k = 1
        if st[i]['kind'] == 'seat':
            while (i + k < n and st[i + k]['kind'] == 'seat' and st[i + k]['n'] == st[i]['n']
                   and st[(i + k + 1) % n]['n'] == st[i]['n'] and not key(i + k)):
                span[i + k] = 0
                k += 1
            if st[(i + 1) % n]['n'] != st[i]['n']:
                k = 1
            span[i] = k
        i += k
    return span


def build_bowl(b, st, lod=False):
    n = len(st)
    tspan = straight_runs(st, lambda j: False)                  # terrace, podium, back of the stand
    wspan = straight_runs(st, lambda j: st[j].get('frame'))     # ground-floor walls between the frames
    dist = 0.0
    for i in range(n):
        A, Bn = st[i], st[(i + 1) % n]
        prev_kind, next_kind = st[i - 1]['kind'], Bn['kind']
        kind = A['kind']
        L = A['L']
        mid = dist + L / 2
        dist += L
        if kind == 'main':
            continue
        is_gate = kind in ('gate', 'tunnel')
        r0 = GATE_ROW if is_gate else 0
        Bt = st[(i + tspan[i]) % n]

        # --- front: barrier, walkway, podium (or aisle steps / open gate)
        if kind == 'seat':
            west = A['n'][0] < -0.5 and abs(A['n'][1]) < 0.5
            bm = 'Concrete' if west else ('BarYellow' if int(mid // 6.0) % 2 == 0 else 'BarNavy')
            sweep(b, A, Bn, lambda s: [(-0.12, 0.0), (-0.12, 1.0), (0.12, 1.0), (0.12, 0.0)], bm)
            if not lod:
                for S_, fwd in ((A, False), (Bn, True)):
                    end_face(b, S_, [(-0.12, 0.0), (-0.12, 1.0), (0.12, 1.0), (0.12, 0.0)], bm, fwd)
            if tspan[i]:
                sweep(b, A, Bt, lambda s: [(0.12, 0.012), (s['wf'], 0.012)], 'Paving')
                sweep(b, A, Bt, lambda s: [(s['wf'], 0.0), (s['wf'], Z1)], 'Concrete')
        elif kind == 'aisle':
            h = Z1 / 3
            sweep(b, A, Bn, lambda s: [(0.12, 0.012), (s['wf'] - 1.05, 0.012)], 'Paving')
            sweep(b, A, Bn, lambda s: [(s['wf'] - 1.05 + 0.35 * (k // 2), h * ((k + 1) // 2)) for k in range(7)],
                  'Concrete')
            for S_, fwd in ((A, False), (Bn, True)):
                w = S_['wf']
                end_face(b, S_, [(w - 1.05, 0), (w - 1.05, h), (w - 0.7, h), (w - 0.7, 2 * h), (w - 0.35, 2 * h),
                                 (w - 0.35, 3 * h), (w, 3 * h), (w, 0)], 'Concrete', fwd)

        # --- terrace steps (LOD: one slope per bay in the seat colour)
        if lod:
            if A.get('word'):
                for r in range(ROWS):
                    sweep(b, A, Bn, lambda s, r=r: [(s['wf'] + r * TREAD, Z1 + r * RISE + 0.4),
                                                    (s['wf'] + (r + 1) * TREAD, Z1 + (r + 1) * RISE + 0.4)],
                          seat_colour(A, r), jitter=False)
            else:
                m = 'Concrete' if kind == 'aisle' else seat_colour(A, ROWS - 1)
                sweep(b, A, Bn, lambda s: [(s['wf'] + r0 * TREAD, Z1 + r0 * RISE + 0.4),
                                            (s['wf'] + ROWS * TREAD, ZTOP + 0.4)], m)
        else:
            if kind == 'aisle':
                sweep(b, A, Bn, terrace_prof(0, half_steps=True), 'Concrete')
                for r in range(ROWS):
                    for S_, fwd in ((A, False), (Bn, True)):
                        s0, z = S_['wf'] + r * TREAD, Z1 + r * RISE
                        end_face(b, S_, [(s0 + TREAD / 2, z), (s0 + TREAD / 2, z + RISE / 2), (s0 + TREAD, z + RISE / 2),
                                         (s0 + TREAD, z)], 'Concrete', fwd)
            elif is_gate or tspan[i]:
                sweep(b, A, Bn if is_gate else Bt, terrace_prof(r0), 'Concrete')
            # --- seats
            if kind != 'aisle':
                for r in range(r0, ROWS):
                    m = seat_colour(A, r)
                    z = Z1 + r * RISE

                    def wedge(s, r=r, z=z):
                        s0 = s['wf'] + r * TREAD
                        return [(s0 + 0.14, z), (s0 + 0.14, z + 0.40), (s0 + 0.68, z + 0.82), (s0 + 0.68, z)]
                    k = b.jit(m)
                    sweep(b, A, Bn, lambda s: wedge(s)[:2], m, tint=k * 0.66, jitter=False)
                    sweep(b, A, Bn, lambda s: wedge(s)[1:], m, tint=k, jitter=False)
                    pg, ng = prev_kind in ('gate', 'tunnel'), next_kind in ('gate', 'tunnel')
                    if prev_kind in ('aisle', 'main') or (is_gate != pg and r < GATE_ROW):
                        end_face(b, A, wedge(A), m, False, tint=k, jitter=False)
                    if next_kind in ('aisle', 'main') or (is_gate != ng and r < GATE_ROW):
                        end_face(b, Bn, wedge(Bn), m, True, tint=k, jitter=False)

        # --- concourse, parapet, fascia, soffit
        def back(s):
            wf, s_rows, s_out, s_wall = sec(s)
            return [(s_rows, ZTOP), (s_out - PAR_T, ZTOP), (s_out - PAR_T, ZTOP + PARAPET), (s_out, ZTOP + PARAPET),
                    (s_out, ZTOP - 1.9), (s_wall, 3.3)]
        if tspan[i] or kind != 'seat':
            Bb = Bt if kind == 'seat' else Bn
            pa, pb = back(A), back(Bb)
            mats = ['Concrete', 'Concrete', 'Concrete', 'Concrete', 'ConcreteDark']
            for k in range(5):
                b.add([P(A, *pa[k]), P(A, *pa[k + 1]), P(Bb, *pb[k + 1]), P(Bb, *pb[k])], [(0, 1, 2, 3)], mats[k],
                      tint=0.92 if k == 4 else None)

        # --- ground-floor wall or the gate passage
        wf, s_rows, s_out, s_wall = sec(A)
        if is_gate:
            s_c = lambda s: s['wf'] + GATE_ROW * TREAD
            zc = Z1 + GATE_ROW * RISE
            sweep(b, A, Bn, lambda s: [(0.0, 0.012), (s_c(s), 0.012), (sec(s)[3], gz(s)[0]), (sec(s)[2] + 2.0, gz(s)[1]),
                                        (sec(s)[2] + 2.0, BASE)], 'Paving')
            sweep(b, A, Bn, lambda s: [(sec(s)[3], GATE_H), (s_c(s), GATE_H), (s_c(s), zc)], 'Concrete', tint=0.85)
            sweep(b, A, Bn, lambda s: [(sec(s)[3], 3.3), (sec(s)[3], GATE_H)], 'RedTrim')
            for S_, other, fwd in ((A, prev_kind, True), (Bn, next_kind, False)):
                if other in ('gate', 'tunnel'):
                    continue
                w = S_['wf']
                zw, ze = gz(S_)
                cut = [(w, 0.0), (w, Z1)]
                for r in range(GATE_ROW):
                    cut += [(w + (r + 1) * TREAD, Z1 + r * RISE), (w + (r + 1) * TREAD, Z1 + (r + 1) * RISE)]
                cut += [(s_c(S_), 0.0)]
                end_face(b, S_, cut, 'Concrete', fwd, tint=0.9)
                # below the passage floor down to the footing: the ground falls away at the west gate (1.7 m)
                end_face(b, S_, [(0.0, BASE), (0.0, 0.0), (s_c(S_), 0.0), (s_c(S_), BASE)], 'Concrete', not fwd, tint=0.9)
                end_face(b, S_, [(s_c(S_), 0.0), (s_c(S_), GATE_H), (sec(S_)[3], GATE_H), (sec(S_)[3], min(zw, 0.0) - 0.02)],
                         'Render', fwd, tint=0.8)
                end_face(b, S_, [(sec(S_)[3], BASE), (sec(S_)[3], zw), (sec(S_)[2] + 2.0, ze), (sec(S_)[2] + 2.0, BASE)],
                         'Concrete', not fwd)
        elif wspan[i] or kind != 'seat':
            Bw = st[(i + wspan[i]) % n] if kind == 'seat' else Bn
            pA, pB = P(A, s_wall, 0), P(Bw, sec(Bw)[3], 0)
            ang = degrees(atan2(pB[1] - pA[1], pB[0] - pA[0]))
            Lw = hypot(pB[0] - pA[0], pB[1] - pA[1])
            e = P(A, s_wall + 1.0, 0)
            zt = min(TERR[0](e[0], e[1]), 0.45)
            with b.at(T(pA[0], pA[1], 0), RZ(ang)):
                H = 2.95 - BASE
                b.add([(0, 0, 2.95), (Lw, 0, 2.95), (Lw, 0, 3.3), (0, 0, 3.3)], [(0, 1, 2, 3)], 'RedTrim')
                if lod:
                    b.add([(0, 0, BASE), (Lw, 0, BASE), (Lw, 0, 2.95), (0, 0, 2.95)], [(0, 1, 2, 3)], 'Render')
                elif kind == 'seat' and Lw > 1.9:
                    nw = 2 if Lw > 4.2 else 1
                    wins = [(Lw * (2 * q + 1) / (2 * nw), zt + 1.35 - BASE, min(1.5, Lw / nw - 0.9), 1.1, 0, 'rect')
                            for q in range(nw)]
                    wn = b.wall(Lw, H, 0.2, 'Render', z0=BASE, grid=(None, 2.0), windows=wins)
                    for o in wn:
                        b.fill(o, 0.12, 'GlassDark')
                        b.frame(o, -0.02, 0.07, 0.05, 'RedTrim', flat=True)
                else:
                    wn = b.wall(Lw, H, 0.2, 'Render', windows=[(Lw / 2, zt + 0.05 - BASE, 0.9, 2.1, 0, 'rect')], z0=BASE,
                                grid=(None, 2.0))
                    b.fill(wn[0], 0.1, 'Door')
        # --- raking frame (column + beam under the soffit) every ~5 m
        if A.get('frame') and not lod:
            fin(b, A, [(s_wall - 0.1, BASE), (s_wall - 0.1, 3.3), (s_out - 0.02, ZTOP - 1.9),
                       (s_out - 0.02, ZTOP - 2.7), (s_wall + 0.45, 2.75), (s_wall + 0.45, BASE)], 0.22, 'PinkFrame')
    return st


# ------------------------------------------------------------------------------ ground

def track_outline(R, straight=84.39, seg=24):
    h = straight / 2
    pts = []
    for k in range(seg + 1):
        a = pi * k / seg
        pts.append((R * cos(a), h + R * sin(a)))
    for k in range(seg + 1):
        a = pi + pi * k / seg
        pts.append((R * cos(a), -h + R * sin(a)))
    return pts


def build_ground(b, st, lod=False):
    rim = [s['p'] for s in st]
    R_in, R_out = 36.5, 36.5 + 9.76
    outer, inner = track_outline(R_out), track_outline(R_in)
    b.cap(rim, 0.0, 'Apron', holes=[outer])
    b.cap(outer, 0.0, 'Track', holes=[inner])
    gw, gl = 34.5, 53.3
    b.cap(inner, 0.0, 'Apron', holes=[[(-gw, -gl), (gw, -gl), (gw, gl), (-gw, gl)]], tint=1.06)
    bands = 18
    for k in range(bands):
        v0, v1 = -gl + 2 * gl * k / bands, -gl + 2 * gl * (k + 1) / bands
        b.add([(-gw, v0, 0), (gw, v0, 0), (gw, v1, 0), (-gw, v1, 0)], [(0, 1, 2, 3)], 'Grass',
              tint=1.0 if k % 2 else 0.88)
    z = 0.035
    lw = 0.14

    def line(p0, p1, w=lw):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = hypot(dx, dy)
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        b.add([(p0[0] - nx, p0[1] - ny, z), (p1[0] - nx, p1[1] - ny, z), (p1[0] + nx, p1[1] + ny, z),
               (p0[0] + nx, p0[1] + ny, z)], [(0, 1, 2, 3)], 'Line')

    def arc(c, r, a0, a1, seg=20, w=lw):
        pts = [(c[0] + r * cos(radians(a0 + (a1 - a0) * k / seg)), c[1] + r * sin(radians(a0 + (a1 - a0) * k / seg)))
               for k in range(seg + 1)]
        for p0, p1 in zip(pts, pts[1:]):
            line(p0, p1, w)
    W, Lh = 34.0, 52.5
    for p0, p1 in (((-W, -Lh), (W, -Lh)), ((W, -Lh), (W, Lh)), ((W, Lh), (-W, Lh)), ((-W, Lh), (-W, -Lh)),
                   ((-W, 0), (W, 0))):
        line(p0, p1)
    arc((0, 0), 9.15, 0, 360, 40)
    b.cyl(0, 0, z - 0.03, 0.22, 0.03, 'Line', seg=10, smooth=False)
    for sgn in (-1, 1):
        e = sgn * Lh
        for hw, d in ((20.16, 16.5), (9.16, 5.5)):
            line((-hw, e), (-hw, e - sgn * d))
            line((hw, e), (hw, e - sgn * d))
            line((-hw, e - sgn * d), (hw, e - sgn * d))
        b.cyl(0, e - sgn * 11.0, z - 0.03, 0.2, 0.03, 'Line', seg=10, smooth=False)
        a = degrees(math.acos(5.5 / 9.15))
        arc((0, e - sgn * 11.0), 9.15, (-90 if sgn > 0 else 90) - a, (-90 if sgn > 0 else 90) + a, 14)
        for cu in (-1, 1):
            a0 = {(-1, -1): 0, (1, -1): 90, (1, 1): 180, (-1, 1): 270}[(cu, sgn)]
            arc((cu * W, e), 1.0, a0, a0 + 90, 5)
    # lane lines
    for k in range(0 if lod else 9):
        r = R_in + 1.22 * k
        pts = track_outline(r, seg=20)
        for p0, p1 in zip(pts, pts[1:] + pts[:1]):
            line(p0, p1, 0.09)
    # start / finish line and staggered marks on the west straight
    line((-R_out, 42.2), (-R_in, 42.2), 0.12)
    # long-jump runway + sand pit and a throwing circle in the south D, shot-put fan in the north D
    b.add([(-9, -62, 0.02), (9, -62, 0.02), (9, -60.4, 0.02), (-9, -60.4, 0.02)], [(0, 1, 2, 3)], 'Track', tint=1.15)
    b.add([(9, -62.6, 0.02), (16, -62.6, 0.02), (16, -59.8, 0.02), (9, -59.8, 0.02)], [(0, 1, 2, 3)], 'Sand')
    b.cyl(-14, -68, 0.0, 1.25, 0.02, 'ConcreteDark', seg=16, smooth=False)
    b.cyl(12, 66, 0.0, 1.07, 0.02, 'ConcreteDark', seg=16, smooth=False)
    arc((12, 66), 9.0, 235, 305, 10, 0.08)


def build_goals(b):
    for sgn in (-1, 1):
        e = sgn * 52.5
        hw, h, d = 3.66, 2.44, 2.0
        for x in (-hw, hw):
            b.tube([(x, e, 0), (x, e, h)], 0.065, 'Net', seg=8)
            b.tube([(x, e, h), (x, e + sgn * 0.8, h), (x, e + sgn * d, 0)], 0.03, 'Net', seg=5)
        b.tube([(-hw, e, h), (hw, e, h)], 0.065, 'Net', seg=8)
        b.tube([(-hw, e + sgn * d, 0), (hw, e + sgn * d, 0)], 0.03, 'Net', seg=5)
        b.tube([(-hw, e + sgn * 0.8, h), (hw, e + sgn * 0.8, h)], 0.03, 'Net', seg=5)
        for k in range(1, 8):
            x = -hw + 2 * hw * k / 8
            b.tube([(x, e, h), (x, e + sgn * 0.8, h), (x, e + sgn * d, 0)], 0.012, 'Net', seg=3, caps=False)
        for k in range(1, 4):
            zz = h * k / 4
            yy = e + sgn * (0.8 + (d - 0.8) * (1 - k / 4))
            b.tube([(-hw, yy, zz), (hw, yy, zz)], 0.012, 'Net', seg=3, caps=False)
    for cu in (-1, 1):
        for cv in (-1, 1):
            x, y = cu * 34.0, cv * 52.5
            b.tube([(x, y, 0), (x, y, 1.5)], 0.02, 'SteelWhite', seg=4)
            b.add([(x, y, 1.5), (x, y, 1.15), (x + 0.4 * cu, y, 1.32)], [(0, 1, 2), (2, 1, 0)], 'BarYellow')


# -------------------------------------------------------------------------- main stand

ML = 2 * MAIN_HALF          # stand length (51 m)
LT_ROWS, LT_T, LT_R = 10, 0.8, 0.42
LT_TOP_Y = 0.7 + LT_ROWS * LT_T          # 8.7
LT_TOP_Z = Z1 + LT_ROWS * LT_R           # 5.3
UT_Z, UT_Y0, UT_ROWS = 7.0, 9.9, 6
UT_TOP_Y = UT_Y0 + UT_ROWS * LT_T        # 14.7
UT_TOP_Z = UT_Z + UT_ROWS * LT_R         # 9.52
ROOF_Z = 12.5
BLOCK_Y = 23.0
WEST_Z = [0.0]   # terrain outside the west facade, relative to the pitch


def lin(b, x0, x1, prof, mat, tint=None, jitter=True, caps=''):
    """Extrude a clockwise (y, z) profile along local x (stand frame: y = depth away from the pitch)."""
    n = len(prof)
    A = [(x1, y, z) for y, z in prof]
    Bp = [(x0, y, z) for y, z in prof]
    b.add(A + Bp, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], mat, tint=tint, jitter=jitter)
    if 'a' in caps:
        b.add(Bp, [tuple(range(n))], mat, tint=tint, jitter=jitter)
    if 'b' in caps:
        b.add(A, [tuple(range(n - 1, -1, -1))], mat, tint=tint, jitter=jitter)


def tier_rows(b, x0, x1, y0, z0, rows, seat, carpet=False, lod=False):
    """Stepped terrace x0..x1 starting at (y0, z0) with seat wedges cut every ~2.5 m."""
    prof = []
    for r in range(rows):
        y, z = y0 + r * LT_T, z0 + r * LT_R
        if carpet:
            prof += [(y, z), (y + LT_T / 2, z), (y + LT_T / 2, z + LT_R / 2), (y + LT_T, z + LT_R / 2)]
        else:
            prof += [(y, z), (y + LT_T, z)]
    prof.append((y0 + rows * LT_T, z0 + rows * LT_R))
    lin(b, x0, x1, prof, 'RedCarpet' if carpet else 'Concrete')
    if carpet:
        for r in range(rows):
            y, z = y0 + r * LT_T, z0 + r * LT_R
            lin(b, x0, x1, [(y + LT_T / 2, z), (y + LT_T / 2, z + LT_R / 2), (y + LT_T, z + LT_R / 2), (y + LT_T, z)],
                'RedCarpet', caps='ab') if False else None
            q = [(y + LT_T / 2, z), (y + LT_T / 2, z + LT_R / 2), (y + LT_T, z + LT_R / 2), (y + LT_T, z)]
            b.add([(x0, yy, zz) for yy, zz in q], [(0, 1, 2, 3)], 'RedCarpet')
            b.add([(x1, yy, zz) for yy, zz in q], [(3, 2, 1, 0)], 'RedCarpet')
        return
    if not seat:
        return
    if lod:
        m = seat(x0 + 0.1, 0) if callable(seat) else seat
        lin(b, x0, x1, [(y0, z0 + 0.42), (y0 + rows * LT_T, z0 + rows * LT_R + 0.42)], m)
        return
    nseg = max(1, round((x1 - x0) / 2.5))
    for r in range(rows):
        y, z = y0 + r * LT_T, z0 + r * LT_R
        w = [(y + 0.14, z), (y + 0.14, z + 0.40), (y + 0.68, z + 0.82), (y + 0.68, z)]
        for k in range(nseg):
            xa, xb = x0 + (x1 - x0) * k / nseg, x0 + (x1 - x0) * (k + 1) / nseg
            m = seat(xa, r) if callable(seat) else seat
            j = b.jit(m)
            lin(b, xa, xb, w[:2], m, tint=j * 0.66, jitter=False)
            lin(b, xa, xb, w[1:], m, tint=j, jitter=False)
            if k == 0:
                b.add([(xa, yy, zz) for yy, zz in w], [(0, 1, 2, 3)], m, tint=j, jitter=False)
            if k == nseg - 1:
                b.add([(xb, yy, zz) for yy, zz in w], [(3, 2, 1, 0)], m, tint=j, jitter=False)


def build_main_stand(b, lod=False):
    # ---- lower tier: front wall, rows, aisles, central red-carpet stair
    lin(b, 0, ML, [(0.7, 0.0), (0.7, Z1)], 'Concrete')
    lin(b, 0, ML, [(0.12, 0.012), (0.7, 0.012)], 'Paving')
    lin(b, 0, ML, [(-0.12, 0.0), (-0.12, 0.9), (0.12, 0.9), (0.12, 0.0)], 'Concrete', caps='ab')
    cuts = [0.0, 7.9, 9.1, 24.3, 26.7, 41.9, 43.1, ML]

    def lower_seat(x, r):
        return 'SeatRed' if r >= 5 and 17.5 < x < 33.5 else 'SeatCream'
    h3 = Z1 / 3
    for k in range(len(cuts) - 1):
        xa, xb = cuts[k], cuts[k + 1]
        aisle = k % 2 == 1
        if aisle:
            centre = k == 3
            m = 'RedCarpet' if centre else 'Concrete'
            steps = [(0.7 - 1.05 + 0.35 * (i // 2), h3 * ((i + 1) // 2)) for i in range(7)]
            lin(b, xa, xb, steps, m)
            side = [(-0.35, 0), (-0.35, h3), (0.0, h3), (0.0, 2 * h3), (0.35, 2 * h3), (0.35, 3 * h3), (0.7, 3 * h3), (0.7, 0)]
            b.add([(xa, y, z) for y, z in side], [tuple(range(8))], m)
            b.add([(xb, y, z) for y, z in side], [tuple(range(7, -1, -1))], m)
            tier_rows(b, xa, xb, 0.7, Z1, LT_ROWS, None, carpet=True) if centre else tier_rows(b, xa, xb, 0.7, Z1, LT_ROWS, None)
        else:
            tier_rows(b, xa, xb, 0.7, Z1, LT_ROWS, lower_seat, lod=lod)
    # tall yellow fences between the lower-tier sections, a post on every row, stepping down the rake (photos 10, 11, 13)
    if not lod:
        ends = [(1.1, Z1), (0.7 + (LT_ROWS - 0.5) * LT_T, Z1 + (LT_ROWS - 1) * LT_R)]
        for x in cuts[1:-1]:
            for r in range(LT_ROWS):
                y, z = 0.7 + (r + 0.5) * LT_T, Z1 + r * LT_R
                b.box(x - 0.04, y - 0.04, z, x + 0.04, y + 0.04, z + 2.0, 'BarYellow', bottom=False)
            for dz in (2.0, 1.0):
                b.tube([(x, y, z + dz) for y, z in ends], 0.035, 'BarYellow', seg=4)
    # ---- walkway behind the lower tier, striped band, upper tier
    lin(b, 0, ML, [(LT_TOP_Y, LT_TOP_Z), (9.0, LT_TOP_Z)], 'Concrete')
    lin(b, 0, ML, [(9.0, LT_TOP_Z), (9.0, 6.1)], 'Black')
    for k in range(8):
        xa, xb = ML * k / 8, ML * (k + 1) / 8
        lin(b, xa + 0.12, xb - 0.12, [(8.97, 6.1), (8.97, 6.85)], 'BarYellow')
        lin(b, xb - 0.12, min(ML, xb + 0.12), [(8.97, 6.1), (8.97, 6.85)], 'Black')
        lin(b, max(0, xa - 0.12), xa + 0.12, [(8.97, 6.1), (8.97, 6.85)], 'Black') if k == 0 else None
    lin(b, 0, ML, [(8.94, 6.85), (8.94, UT_Z + 0.04), (9.2, UT_Z + 0.04)], 'SteelWhite')
    lin(b, 0, ML, [(9.2, UT_Z), (UT_Y0, UT_Z)], 'Concrete')
    # railing along the upper tier front
    n_post = 0 if lod else 31
    for k in range(n_post):
        x = 0.15 + (ML - 0.3) * k / (n_post - 1)
        b.box(x - 0.025, 9.05, UT_Z, x + 0.025, 9.1, UT_Z + 1.0, 'SteelWhite', bottom=False)
    for zz in (UT_Z + 1.0, UT_Z + 0.55):
        b.tube([(0.1, 9.075, zz), (ML - 0.1, 9.075, zz)], 0.03, 'SteelWhite', seg=5)
    ucuts = [5.7, 16.4, 17.6, 33.4, 34.6, 45.3, 46.5, ML - 0.3]
    for k in range(len(ucuts) - 1):
        xa, xb = ucuts[k], ucuts[k + 1]
        tier_rows(b, xa, xb, UT_Y0, UT_Z, UT_ROWS, None if k % 2 == 1 else 'SeatCream', lod=lod)
    tier_rows(b, 0.3, 5.7, UT_Y0, UT_Z, UT_ROWS, None)
    # ---- glass box on the south end of the upper tier
    gx0, gx1, gy0, gy1, gz1 = 0.5, 5.5, 9.3, 14.5, 10.1
    for (xa, ya, xb, yb) in ((gx0, gy0, gx1, gy0), (gx1, gy0, gx1, gy1), (gx0, gy1, gx0, gy0)):
        b.add([(xa, ya, UT_Z + 0.9), (xb, yb, UT_Z + 0.9), (xb, yb, gz1), (xa, ya, gz1)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'GlassBox')
        b.add([(xa, ya, UT_Z), (xb, yb, UT_Z), (xb, yb, UT_Z + 0.9), (xa, ya, UT_Z + 0.9)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'SteelWhite')
    b.box(gx0 - 0.1, gy0 - 0.1, gz1, gx1 + 0.1, gy1 + 0.1, gz1 + 0.18, 'SteelWhite')
    for xx, yy in ((gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1), ((gx0 + gx1) / 2, gy0)):
        b.box(xx - 0.05, yy - 0.05, UT_Z, xx + 0.05, yy + 0.05, gz1, 'SteelWhite', bottom=False)
    # ---- back wall of the upper tier with doors, rear block
    with b.at(T(0, UT_TOP_Y, 0)):
        wn = b.wall(ML, ROOF_Z - UT_TOP_Z, 0.25, 'Render', z0=UT_TOP_Z, grid=(4.0, 1.5),
                    windows=[(x, 0.02, 1.4, 2.1, 0, 'rect') for x in (8.5, 25.5, 42.5)] +
                            [(x, 0.9, 2.2, 1.2, 0, 'rect') for x in (14, 20, 31, 37)])
        for o in wn[:3]:
            b.fill(o, 0.12, 'Door')
        for o in wn[3:]:
            b.fill(o, 0.12, 'GlassDark')
            b.frame(o, -0.03, 0.07, 0.05, 'RedTrim')
    # ---- columns, roof, fascia, lamps
    for k in range(8):
        x = 0.6 + (ML - 1.2) * k / 7
        b.cyl(x, 9.35, UT_Z, 0.13, ROOF_Z - UT_Z, 'SteelWhite', seg=10, caps=False)
        b.box(x - 0.14, 4.6, ROOF_Z - 0.38, x + 0.14, BLOCK_Y, ROOF_Z, 'SteelWhite')
    rx0, rx1, ry0, ry1 = -0.6, ML + 0.6, 4.2, BLOCK_Y + 0.5
    zt_f, zt_b = ROOF_Z + 1.25, ROOF_Z + 0.55
    v = [(rx0, ry0, ROOF_Z), (rx1, ry0, ROOF_Z), (rx1, ry1, ROOF_Z), (rx0, ry1, ROOF_Z),
         (rx0, ry0, zt_f), (rx1, ry0, zt_f), (rx1, ry1, zt_b), (rx0, ry1, zt_b)]
    b.add(v, [(0, 3, 2, 1)], 'SteelWhite', tint=0.93)
    b.add(v, [(4, 5, 6, 7)], 'RoofGrey')
    b.add(v, [(1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'SteelWhite')
    # striped fascia: yellow panels, black joints and a black lower strip
    nf = 9
    for k in range(nf):
        xa, xb = rx0 + (rx1 - rx0) * k / nf, rx0 + (rx1 - rx0) * (k + 1) / nf
        b.add([(xa, ry0, ROOF_Z + 0.3), (xa + 0.35, ry0, ROOF_Z + 0.3), (xa + 0.35, ry0, zt_f), (xa, ry0, zt_f)],
              [(0, 1, 2, 3)], 'Black')
        b.add([(xa + 0.35, ry0, ROOF_Z + 0.3), (xb, ry0, ROOF_Z + 0.3), (xb, ry0, zt_f), (xa + 0.35, ry0, zt_f)],
              [(0, 1, 2, 3)], 'BarYellow')
    b.add([(rx0, ry0, ROOF_Z), (rx1, ry0, ROOF_Z), (rx1, ry0, ROOF_Z + 0.3), (rx0, ry0, ROOF_Z + 0.3)], [(0, 1, 2, 3)], 'Black')
    for k in range(0 if lod else 44):
        x = rx0 + 0.6 + (rx1 - rx0 - 1.2) * k / 43
        b.box(x - 0.17, ry0 - 0.05, zt_f, x + 0.17, ry0 + 0.3, zt_f + 0.3, 'Black', bottom=False)
        b.add([(x - 0.15, ry0 - 0.055, zt_f + 0.03), (x + 0.15, ry0 - 0.055, zt_f + 0.03), (x + 0.15, ry0 - 0.055, zt_f + 0.27),
               (x - 0.15, ry0 - 0.055, zt_f + 0.27)], [(0, 1, 2, 3)], 'Lamp')
    # blank board hanging under the roof, centred
    b.box(20.0, 9.25, 11.15, 31.0, 9.45, 12.35, 'Black')
    b.add([(20.25, 9.24, 11.35), (30.75, 9.24, 11.35), (30.75, 9.24, 12.15), (20.25, 9.24, 12.15)], [(0, 1, 2, 3)], 'Render')
    # rear block: roof-level floor closure and the west facade
    with b.at(T(ML, BLOCK_Y, 0), RZ(180)):
        H = ROOF_Z - BASE
        zw = WEST_Z[0]
        wins = []
        for xx in [1.9 + 3.4 * i for i in range(3)] + [ML - 1.9 - 3.4 * i for i in range(3)]:
            for sill in (zw + 1.2, zw + 5.3, zw + 9.6):
                wins.append((xx, sill - BASE, 1.7, 1.5, 0, 'rect'))
        wn = b.wall(ML, H, 0.25, 'Render', z0=BASE, windows=wins, grid=(3.4, 1.45))
        for o in wn:
            b.fill(o, 0.14, 'GlassDark')
            b.frame(o, -0.03, 0.08, 0.05, 'RedTrim')
        for zz in (zw + 4.0, zw + 8.3, ROOF_Z - 0.3):
            b.box(0, -0.06, zz, 12.0, 0.0, zz + 0.28, 'RedTrim')
            b.box(39.0, -0.06, zz, ML, 0.0, zz + 0.28, 'RedTrim')
        # 2021 cladding: perforated panels, side blocks, timber strips, centre block with the door
        for xa, xb in ((12.0, 18.0), (33.0, 39.0)):
            b.box(xa, -0.25, BASE, xb, 0.0, 9.5, 'Perf', grid=(0.75, 0.75))
        for xa, xb in ((18.0, 21.2), (29.8, 33.0)):
            b.box(xa, -0.45, BASE, xb, 0.0, 10.4, 'Cladding', grid=(None, 1.05))
        for xa, xb in ((21.2, 22.4), (28.6, 29.8)):
            b.box(xa, -0.3, BASE, xb, 0.0, zw + 3.3, 'CladLight', grid=(None, 0.3))
            b.box(xa, -0.26, zw + 3.3, xb, 0.0, 10.4, 'Black')
            for k in range(7):
                xs = xa + 0.06 + (xb - xa - 0.12) * k / 7
                b.box(xs, -0.36, zw + 3.3, xs + 0.1, -0.26, 10.4, 'Timber')
        cx0, cx1 = 22.4, 28.6
        with b.at(T(cx0, -0.7, 0)):
            outl = b.wall(cx1 - cx0, 11.2 - BASE, 0.3, 'Cladding', z0=BASE, grid=(None, 1.05),
                          windows=[((cx1 - cx0) / 2, zw + 0.05 - BASE, 2.4, 3.1, 0, 'rect')])
            b.fill(outl[0], 0.18, 'GlassDark')
            b.frame(outl[0], -0.02, 0.09, 0.2, 'Steel')
            mx = (cx1 - cx0) / 2
            b.box(mx - 0.035, 0.1, zw + 0.05, mx + 0.035, 0.19, zw + 3.15, 'Steel')
            b.box(mx - 1.2, 0.1, zw + 2.35, mx + 1.2, 0.19, zw + 2.43, 'Steel')
        b.add([(cx0, -0.7, BASE), (cx0, 0, BASE), (cx0, 0, 11.2), (cx0, -0.7, 11.2)], [(3, 2, 1, 0)], 'Cladding')
        b.add([(cx1, -0.7, BASE), (cx1, 0, BASE), (cx1, 0, 11.2), (cx1, -0.7, 11.2)], [(0, 1, 2, 3)], 'Cladding')
        b.add([(cx0, -0.7, 11.2), (cx1, -0.7, 11.2), (cx1, 0, 11.2), (cx0, 0, 11.2)], [(0, 1, 2, 3)], 'Cladding')
    # ---- end walls (south at x = 0, north at x = ML) with raked balustrades
    side = [(0.7, BASE), (0.7, Z1 + 0.9), (LT_TOP_Y, LT_TOP_Z + 0.9), (9.0, LT_TOP_Z + 0.9), (9.0, UT_Z + 1.0),
            (UT_TOP_Y, UT_TOP_Z + 1.0), (UT_TOP_Y, ROOF_Z), (BLOCK_Y, ROOF_Z), (BLOCK_Y, BASE)]
    for x, flip in ((0.0, False), (0.3, True), (ML, True), (ML - 0.3, False)):
        pts = [(x, y, z) for y, z in side]
        b.add(pts, [tuple(range(len(pts))) if not flip else tuple(range(len(pts) - 1, -1, -1))], 'Render')
    for xa in (0.0, ML - 0.3):
        top = side[1:7]
        lin(b, xa, xa + 0.3, top, 'Render')
        lin(b, xa, xa + 0.3, [(0.7, BASE), (0.7, Z1 + 0.9)], 'Render')
    # ---- press / stair tower on the north end
    tx0, tx1, ty0, ty1, tz = ML + 0.3, ML + 4.0, 5.5, 12.5, 14.3
    b.box(tx0, ty0, BASE, tx1, ty1, tz - 0.5, 'Render', grid=(None, 2.0))
    b.box(tx0 - 0.05, ty0 - 0.05, tz - 0.5, tx1 + 0.05, ty1 + 0.05, tz, 'RedTrim')
    for zz in (3.0, 6.5, 10.0):
        b.add([(tx0 + 1.0, ty0 - 0.01, zz), (tx1 - 1.0, ty0 - 0.01, zz), (tx1 - 1.0, ty0 - 0.01, zz + 1.3),
               (tx0 + 1.0, ty0 - 0.01, zz + 1.3)], [(0, 1, 2, 3)], 'GlassDark')
    # ---- dugouts on the apron in front of the stand
    for xa, xb in () if lod else ((7.0, 17.5), (33.5, 44.0), (23.3, 27.7)):
        rr = 2.1
        arc = [(-1.4 - rr * (1 - cos(radians(a))), rr * sin(radians(a))) for a in range(0, 91, 15)] + [(-4.1, rr + 0.05)]
        n = len(arc)
        A = [(xb, y, z) for y, z in arc]
        Bp = [(xa, y, z) for y, z in arc]
        b.add(A + Bp, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], 'SteelWhite', smooth=True)
        b.add(A + Bp, [(n + k, n + k + 1, k + 1, k) for k in range(n - 1)], 'SteelWhite', smooth=True, tint=0.85)
        for xx, rev in ((xa, False), (xb, True)):
            pts = [(xx, -1.4, 0.0)] + [(xx, y, z) for y, z in arc[:-1]] + [(xx, -3.5, 0.0)]
            b.add(pts, [tuple(range(len(pts))), tuple(range(len(pts) - 1, -1, -1))], 'GlassBox')
        b.box(xa + 0.3, -2.3, 0.0, xb - 0.3, -1.8, 0.45, 'Black', bottom=False)


# ------------------------------------------------------------------------- masts etc.

def build_mast(b, base=BASE, height=38.0, lod=False):
    """Floodlight mast, lamps facing local -Y."""
    b.cbox(0, 0, base, 2.0, 2.0, 0.7 - base, 'Concrete')
    b.lathe([(0.55, 0.7), (0.5, 12.0), (0.42, 24.0), (0.3, height)], 12, 'Steel')
    b.cyl(0, 0, height, 0.9, 0.12, 'Steel', seg=12, smooth=False)
    with b.at(T(0, -0.3, height + 0.1), RX(-12)):
        W, Hh = 6.6, 5.6
        for x in (-W / 2, W / 2):
            b.box(x - 0.07, -0.07, 0, x + 0.07, 0.07, Hh, 'Steel')
        for k in range(6):
            zz = 0.1 + (Hh - 0.3) * k / 5
            b.box(-W / 2, -0.06, zz, W / 2, 0.06, zz + 0.1, 'Steel')
        for (xa, za, xb, zb) in ((-W / 2, 0, W / 2, Hh), (W / 2, 0, -W / 2, Hh)):
            b.bar((xa, 0.1, za), (xb, 0.1, zb), 0.06, 'Steel')
        if lod:
            b.box(-W / 2, -0.3, 0.3, W / 2, -0.05, Hh - 0.2, 'Lamp', bottom=False)
        for r in range(0 if lod else 5):
            for c in range(6):
                x = -W / 2 + 0.6 + (W - 1.2) * c / 5
                zz = 0.65 + (Hh - 1.2) * r / 4
                b.box(x - 0.33, -0.34, zz - 0.3, x + 0.33, -0.08, zz + 0.3, 'Black', bottom=False)
                b.add([(x - 0.3, -0.345, zz - 0.27), (x + 0.3, -0.345, zz - 0.27), (x + 0.3, -0.345, zz + 0.27),
                       (x - 0.3, -0.345, zz + 0.27)], [(0, 1, 2, 3)], 'Lamp')
    # service platform and ladder cage hint
    b.cyl(0, 0, height - 2.2, 1.1, 0.08, 'Steel', seg=12, smooth=False)
    for k in range(0 if lod else 12):
        a = 2 * pi * k / 12
        b.box(1.05 * cos(a) - 0.02, 1.05 * sin(a) - 0.02, height - 2.2, 1.05 * cos(a) + 0.02, 1.05 * sin(a) + 0.02,
              height - 1.2, 'Steel', bottom=False)


def build_scoreboard(b):
    """Video board on two posts, screen facing local -Y."""
    for x in (-3.3, 3.3):
        b.box(x - 0.18, -0.18, ZTOP, x + 0.18, 0.18, ZTOP + 2.4, 'Steel')
    z0 = ZTOP + 2.3
    b.box(-4.7, -0.3, z0, 4.7, 0.3, z0 + 4.7, 'Black')
    b.add([(-4.45, -0.305, z0 + 0.25), (4.45, -0.305, z0 + 0.25), (4.45, -0.305, z0 + 4.45), (-4.45, -0.305, z0 + 4.45)],
          [(0, 1, 2, 3)], 'Screen')
    for xa, xb, za, zb in ((-3.6, -1.2, 1.2, 3.6), (1.2, 3.6, 1.2, 3.6), (-0.15, 0.15, 2.9, 3.2), (-0.15, 0.15, 1.6, 1.9)):
        b.add([(xa, -0.31, z0 + za), (xb, -0.31, z0 + za), (xb, -0.31, z0 + zb), (xa, -0.31, z0 + zb)], [(0, 1, 2, 3)],
              'ScreenLit' if xb - xa < 1 else 'Screen', tint=1.0 if xb - xa < 1 else 2.2)


def build_statue(b, base=BASE):
    """White memorial statue with a raised right arm on a stepped pedestal, facing local -Y."""
    b.cbox(0, 0, base, 6.0, 6.0, 0.5 - base, 'Paving')
    b.cbox(0, 0, 0.5, 3.6, 3.6, 0.4, 'Concrete')
    b.cbox(0, 0, 0.9, 2.8, 2.8, 2.3, 'Concrete', grid=(None, 0.6))
    b.cbox(0, 0, 3.2, 3.1, 3.1, 0.25, 'Concrete')
    z0 = 3.45
    m = 'Statue'

    def ell(rx, ry, z, cx=0.0, cy=0.0, seg=12):
        return [(cx + rx * cos(2 * pi * k / seg), cy + ry * sin(2 * pi * k / seg), z0 + z) for k in range(seg)]
    # legs, long coat, torso, shoulders
    for sx in (-0.26, 0.26):
        b.loft([ell(0.2, 0.26, 0.0, sx), ell(0.21, 0.24, 1.3, sx), ell(0.25, 0.27, 2.3, sx)], m, smooth=True, cap0=True)
    b.loft([ell(0.62, 0.42, 1.7), ell(0.56, 0.38, 2.5), ell(0.5, 0.34, 3.1), ell(0.6, 0.36, 3.9), ell(0.72, 0.36, 4.3),
            ell(0.5, 0.3, 4.55), ell(0.2, 0.2, 4.68)], m, smooth=True, cap0=True)
    b.loft([ell(0.16, 0.17, 4.6), ell(0.17, 0.18, 4.8)], m, smooth=True)
    with b.at(T(0, -0.02, z0 + 5.12)):
        b.lathe([(0.0, -0.36), (0.2, -0.3), (0.3, -0.1), (0.31, 0.08), (0.24, 0.26), (0.1, 0.34), (0.0, 0.36)], 12, m)
    # left arm hanging, right arm raised in a wave
    b.tube([(-0.72, 0, z0 + 4.22), (-0.86, 0.02, z0 + 3.4), (-0.84, -0.12, z0 + 2.7)], 0.15, m, seg=8)
    b.tube([(0.72, 0, z0 + 4.22), (1.05, -0.1, z0 + 4.95), (1.2, -0.18, z0 + 5.85)], 0.15, m, seg=8)
    with b.at(T(1.22, -0.2, z0 + 6.05)):
        b.lathe([(0.0, -0.22), (0.13, -0.12), (0.15, 0.05), (0.1, 0.2), (0.0, 0.24)], 8, m, sx=1.0, sy=0.5)


# ------------------------------------------------------------------------------ collider

def seat_tops(s, r0):
    """Collider profile over the seat rows r0.. (their front edges and backs): the player stands on the seats, not
    0.4 m inside them on a slope under the terrace."""
    pts = []
    for r in range(r0, ROWS):
        s0, z = s['wf'] + r * TREAD, Z1 + r * RISE
        pts += [(s0 + 0.14, z + 0.40), (s0 + 0.68, z + 0.82)]
    return pts + [(s['wf'] + ROWS * TREAD, ZTOP)]


def build_collider(c, st):
    rim = [s['p'] for s in st]
    c.cap(rim, 0.0, None)
    n = len(st)
    for i in range(n):
        A, Bn = st[i], st[(i + 1) % n]
        kind = A['kind']
        if kind == 'main':
            continue
        prev_kind, next_kind = st[i - 1]['kind'], Bn['kind']
        is_gate = kind in ('gate', 'tunnel')

        def rear(s):
            wf, s_rows, s_out, s_wall = sec(s)
            return [(s_rows, ZTOP), (s_out - PAR_T, ZTOP), (s_out - PAR_T, ZTOP + PARAPET + 0.5), (s_out, ZTOP + PARAPET + 0.5),
                    (s_out, ZTOP - 1.9), (s_wall, 3.3)]
        if is_gate:
            zc = Z1 + GATE_ROW * RISE
            sweep(c, A, Bn, lambda s: [(0.0, 0.0), (s['wf'] + GATE_ROW * TREAD, 0.0), (sec(s)[3], gz(s)[0]),
                                        (sec(s)[2] + 2.0, gz(s)[1]), (sec(s)[2] + 2.0, BASE)], None)
            sweep(c, A, Bn, lambda s: [(sec(s)[3], GATE_H), (s['wf'] + GATE_ROW * TREAD, GATE_H), (s['wf'] + GATE_ROW * TREAD, zc)] +
                  seat_tops(s, GATE_ROW), None)
            for S_, other, fwd in ((A, prev_kind, True), (Bn, next_kind, False)):
                if other in ('gate', 'tunnel'):
                    continue
                w = S_['wf']
                sc_ = w + GATE_ROW * TREAD
                end_face(c, S_, [(w, 0.0), (w, Z1), (sc_, zc), (sc_, 0.0)], None, fwd)
                end_face(c, S_, [(sc_, 0.0), (sc_, GATE_H), (sec(S_)[3], GATE_H), (sec(S_)[3], min(gz(S_)[0], 0.0) - 0.02)], None, fwd)
                end_face(c, S_, [(sec(S_)[3], BASE), (sec(S_)[3], gz(S_)[0]), (sec(S_)[2] + 2.0, gz(S_)[1]),
                                 (sec(S_)[2] + 2.0, BASE)], None, not fwd)
        else:
            if kind == 'seat':
                sweep(c, A, Bn, lambda s: [(-0.12, 0.0), (-0.12, 1.0), (0.12, 1.0), (0.12, 0.0)], None)
                # the walkway in front of the first row is a floor: the ground under the stand lies up to 1 m lower
                sweep(c, A, Bn, lambda s: [(0.12, 0.0), (s['wf'], 0.0), (s['wf'], Z1)] + seat_tops(s, 0), None)
                for S_, other, fwd in ((A, prev_kind, False), (Bn, next_kind, True)):
                    if other != 'seat':             # closed beside an aisle: nobody slips in under the seat tops
                        end_face(c, S_, [(S_['wf'], 0.0), (S_['wf'], Z1)] + seat_tops(S_, 0) + [(S_['wf'] + ROWS * TREAD, 0.0)],
                                 None, fwd)
            else:
                h = Z1 / 3
                sweep(c, A, Bn, lambda s: [(0.12, 0.0)] + [(s['wf'] - 1.05 + 0.35 * (k // 2), h * ((k + 1) // 2)) for k in range(7)] +
                      [(s['wf'] + ROWS * TREAD, ZTOP)], None)
                for S_, fwd in ((A, False), (Bn, True)):
                    w = S_['wf']
                    end_face(c, S_, [(w - 1.05, 0), (w - 1.05, h), (w - 0.7, h), (w - 0.7, 2 * h), (w - 0.35, 2 * h),
                                     (w - 0.35, 3 * h), (w, 3 * h), (w, 0)], None, fwd)
            sweep(c, A, Bn, lambda s: [(sec(s)[3], 3.3), (sec(s)[3], BASE)], None)
        sweep(c, A, Bn, rear, None)
        if A.get('frame'):                  # the raking frame's column foot outside the wall (walked through)
            w_ = sec(A)[3]
            fin(c, A, [(w_ - 0.1, BASE), (w_ - 0.1, 3.3), (w_ + 0.45, 2.75), (w_ + 0.45, BASE)], 0.22, None)


def build_main_collider(c):
    lin(c, 0, ML, [(-0.12, 0.0), (-0.12, 0.9), (0.12, 0.9), (0.12, 0.0)], None)
    for xa, xb, stair in ((0, 24.3, False), (24.3, 26.7, True), (26.7, ML, False)):
        if stair:
            h3 = Z1 / 3
            lin(c, xa, xb, [(0.7 - 1.05 + 0.35 * (i // 2), h3 * ((i + 1) // 2)) for i in range(7)] + [(LT_TOP_Y, LT_TOP_Z)], None,
                caps='ab')
        else:
            lin(c, xa, xb, [(0.7, 0.0), (0.7, Z1), (LT_TOP_Y, LT_TOP_Z)], None)
    lin(c, 0, ML, [(LT_TOP_Y, LT_TOP_Z), (9.0, LT_TOP_Z), (9.0, UT_Z + 1.0), (9.2, UT_Z + 1.0), (9.2, UT_Z), (UT_Y0, UT_Z),
                   (UT_TOP_Y, UT_TOP_Z), (UT_TOP_Y, ROOF_Z)], None)
    side = [(0.7, BASE), (0.7, Z1 + 0.9), (LT_TOP_Y, LT_TOP_Z + 0.9), (9.0, LT_TOP_Z + 0.9), (9.0, UT_Z + 1.0),
            (UT_TOP_Y, UT_TOP_Z + 1.0), (UT_TOP_Y, ROOF_Z), (BLOCK_Y, ROOF_Z), (BLOCK_Y, BASE)]
    for x, flip in ((0.0, False), (ML, True)):
        pts = [(x, y, z) for y, z in side]
        c.add(pts, [tuple(range(len(pts))) if not flip else tuple(range(len(pts) - 1, -1, -1))], None)
    # the west facade is flat (trim 0.06 proud); the cladding steps out of it only in the middle 3/4 of the stand: follow
    # that, not a straight plane at the deepest step (it stood 0.7 m in front of the drawn wall at both ends)
    c.box(0, BLOCK_Y - 0.2, BASE, ML, BLOCK_Y + 0.08, ROOF_Z, None)
    for xa, xb, depth, top in ((12, 18, 0.25, 9.5), (33, 39, 0.25, 9.5), (18, 21.2, 0.45, 10.4), (29.8, 33, 0.45, 10.4),
                               (21.2, 22.4, 0.3, 10.4), (28.6, 29.8, 0.3, 10.4), (22.4, 28.6, 0.7, 11.2)):
        c.box(xa, BLOCK_Y - 0.1, BASE, xb, BLOCK_Y + depth, top, None)
    c.box(ML + 0.3, 5.5, BASE, ML + 4.0, 12.5, 14.3, None)
    for xa, xb in ((7.0, 17.5), (33.5, 44.0), (23.3, 27.7)):
        c.box(xa, -1.7, 0.0, xb, -1.3, 2.1, None)


# ------------------------------------------------------------------------------- driver

MASTS = ((68.7, 93.4), (68.7, -93.4), (-73.0, 88.0), (-73.0, -88.0))


def build(ao=True):
    global BASE
    reset()
    palette(PAL)
    pc, axis, ring, terrain, tr = site_frame()
    st = rim_stations()
    ca, sa = cos(radians(axis)), sin(radians(axis))

    def world(u, v):
        return pc[0] + u * ca - v * sa, pc[1] + u * sa + v * ca
    # pitch level = highest terrain inside the rim, so no ground pokes through the field
    rim = [s['p'] for s in st]
    top = max(terrain(*world(u, v)) for u in range(-56, 57, 4) for v in range(-91, 92, 4) if point_in_poly(u, v, rim))
    ground_y = round(top + 0.05, 2)
    BASE = round(tr['outline']['min'] - ground_y - 1.2, 1)
    c = B()
    c.stack = [T(pc[0], pc[1], 0) @ RZ(axis)]
    TERR[0] = lambda u, v: terrain(*world(u, v)) - ground_y      # stadium coords -> height above the pitch
    WEST_Z[0] = TERR[0](-AU - BLOCK_Y - 1.5, 0.0) + 0.04
    obs = []
    for lod in (False, True):
        b = B(seed=11)
        b.stack = [T(pc[0], pc[1], 0) @ RZ(axis)]
        build_ground(b, st, lod)
        if not lod:
            build_goals(b)
        build_bowl(b, st, lod)
        with b.at(T(-AU, -MAIN_HALF, 0), RZ(90)):
            build_main_stand(b, lod)
        for u, v in MASTS:
            with b.at(T(u, v, 0), RZ(degrees(atan2(-v * 0.35, -u)) + 90)):
                build_mast(b, BASE, lod=lod)
        with b.at(T(6.0, -(AV + 17.4), 0), RZ(180)):
            build_scoreboard(b)
        with b.at(T(AU + 34.0, 7.0, 0), RZ(-60)):
            build_statue(b, BASE)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=6.0, rays=16, strength=0.55, ground_z=0.0)
        obs.append((o, b.tris()))
    ob = obs[0][0]
    collection_named('ExportLOD').hide_viewport = True
    build_collider(c, st)
    with c.at(T(-AU, -MAIN_HALF, 0), RZ(90)):
        build_main_collider(c)
    for u, v in MASTS:
        c.cbox(u, v, BASE, 1.4, 1.4, 6.0 - BASE, None)
    with c.at(T(AU + 34.0, 7.0, 0), RZ(-60)):
        c.cbox(0, 0, BASE, 6.0, 6.0, 0.5 - BASE, None)          # the paved pad under the statue: walkers crossed its 0.6 m edge
        c.cbox(0, 0, 0.5, 3.6, 3.6, 3.0, None)
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=ground_y, base=BASE, axis=round(axis, 2), pitch_centre=[round(x, 2) for x in pc],
                tris=obs[0][1], lod_tris=obs[1][1], collider_tris=c.tris(), west_z=round(WEST_Z[0], 2))
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return ob, ring, info
