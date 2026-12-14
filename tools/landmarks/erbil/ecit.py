"""Citadel interior: house plots along the alleys, laid out on an occupancy grid.

The top of the Erbil Citadel is a honeycomb of courtyard houses between narrow alleys. Only some of them are mapped, so
the rest is laid out here: every alley gets a row of plots on each side, each plot as deep as the block allows, none
overlapping an alley, a mapped building, a square or another plot. `make_plots` returns the plots; the builder turns
each one into a ruin or a house.

Grid values: 0 free, 1 kept clear (alleys, streets, squares, the rim), 2 taken by a plot, 3 a mapped building.
Needs numpy, so it runs inside Blender (the system python has none).
"""
from math import hypot

import numpy as np

FREE, KEEP, PLOT, HOUSE = 0, 1, 2, 3


class Grid:
    def __init__(self, x0, y0, x1, y1, step=0.5):
        self.x0, self.y0, self.s = x0, y0, step
        self.nx, self.ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        self.a = np.zeros((self.ny, self.nx), np.uint8)

    def _win(self, xa, ya, xb, yb):
        i0, i1 = max(0, int((xa - self.x0) / self.s)), min(self.nx, int((xb - self.x0) / self.s) + 2)
        j0, j1 = max(0, int((ya - self.y0) / self.s)), min(self.ny, int((yb - self.y0) / self.s) + 2)
        X = self.x0 + (np.arange(i0, i1) + 0.5) * self.s
        Y = self.y0 + (np.arange(j0, j1) + 0.5) * self.s
        return slice(j0, j1), slice(i0, i1), X[None, :], Y[:, None]

    def mask(self, poly):
        """(window slices, boolean mask) of the cells whose centre lies in the polygon (even-odd)."""
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        sj, si, X, Y = self._win(min(xs), min(ys), max(xs), max(ys))
        m = np.zeros((sj.stop - sj.start, si.stop - si.start), bool)
        n = len(poly)
        for k in range(n):
            (xa, ya), (xb, yb) = poly[k], poly[(k + 1) % n]
            if ya == yb:
                continue
            m ^= ((ya > Y) != (yb > Y)) & (X < (xb - xa) * (Y - ya) / (yb - ya) + xa)
        return sj, si, m

    def fill_poly(self, poly, v=KEEP):
        sj, si, m = self.mask(poly)
        self.a[sj, si][m] = v

    def fill_path(self, pts, hw, v=KEEP):
        """Mark everything within hw of a polyline."""
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            sj, si, X, Y = self._win(min(xa, xb) - hw, min(ya, yb) - hw, max(xa, xb) + hw, max(ya, yb) + hw)
            dx, dy = xb - xa, yb - ya
            t = np.clip(((X - xa) * dx + (Y - ya) * dy) / (dx * dx + dy * dy or 1e-9), 0.0, 1.0)
            self.a[sj, si][np.hypot(X - xa - t * dx, Y - ya - t * dy) <= hw] = v

    def keep_outside(self, poly, inset=0.0):
        """Mark everything outside a polygon, and a band `inset` wide inside its edge."""
        sj, si, m = self.mask(poly)
        out = np.ones_like(self.a, bool)
        out[sj, si] = ~m
        self.a[out] = KEEP
        if inset > 0:
            self.fill_path(list(poly) + [poly[0]], inset)

    def at(self, x, y):
        i, j = int((x - self.x0) / self.s), int((y - self.y0) / self.s)
        return int(self.a[j, i]) if 0 <= i < self.nx and 0 <= j < self.ny else KEEP

    def taken(self, poly):
        """Share of a polygon's cells that are not free."""
        sj, si, m = self.mask(poly)
        k = int(m.sum())
        return (float((self.a[sj, si][m] != FREE).sum()) / k) if k else 1.0


def offset_line(pts, d):
    """Polyline moved d to the left of its direction (mitred, the mitre capped at 2.5 d)."""
    out = []
    n = len(pts)
    for i in range(n):
        a, p, c = pts[max(i - 1, 0)], pts[i], pts[min(i + 1, n - 1)]
        u1 = (p[0] - a[0], p[1] - a[1]) if i else (c[0] - p[0], c[1] - p[1])
        u2 = (c[0] - p[0], c[1] - p[1]) if i < n - 1 else u1
        l1, l2 = hypot(*u1) or 1.0, hypot(*u2) or 1.0
        n1, n2 = (-u1[1] / l1, u1[0] / l1), (-u2[1] / l2, u2[0] / l2)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = hypot(mx, my) or 1.0
        k = d / max(0.4, (mx * n1[0] + my * n1[1]) / ml)
        out.append((p[0] + mx / ml * k, p[1] + my / ml * k))
    return out


def resample(pts, step):
    out = [pts[0]]
    carry = 0.0
    for a, c in zip(pts, pts[1:]):
        L = hypot(c[0] - a[0], c[1] - a[1])
        s = step - carry
        while s < L:
            out.append((a[0] + (c[0] - a[0]) * s / L, a[1] + (c[1] - a[1]) * s / L))
            s += step
        carry = L - (s - step)
    out.append(pts[-1])
    return out


def make_plots(lanes, grid, rng, width=(7.0, 13.0), depth=(8.0, 14.0), gap=0.15):
    """Plots along both sides of every lane (dict pts, hw), most important lane first. Each plot: p0, p1 on the alley
    edge (p0 -> p1 has the plot on its left), n the unit normal into the plot, L, D."""
    plots = []
    for li, lane in enumerate(lanes):
        for side in lane.get('sides', (1, -1)):                 # (-1,) for a counter-clockwise ring: plots outside it only
            pts = lane['pts'] if side > 0 else lane['pts'][::-1]
            edge = resample(offset_line(pts, lane['hw'] + gap), 0.5)
            i = 0
            while i < len(edge) - 5:
                k = min(len(edge) - 1, i + int(rng.uniform(*width) / 0.5))
                # stop the unit where the edge bends more than a wall can follow
                for j in range(i + 6, k):
                    ax, ay = edge[j][0] - edge[i][0], edge[j][1] - edge[i][1]
                    bx, by = edge[k][0] - edge[j][0], edge[k][1] - edge[j][1]
                    if abs(ax * by - ay * bx) / (hypot(ax, ay) * hypot(bx, by) or 1.0) > 0.26:
                        k = j
                        break
                p0, p1 = edge[i], edge[k]
                L = hypot(p1[0] - p0[0], p1[1] - p0[1])
                i = k
                if L < 2.5:
                    continue
                t = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
                n = (-t[1], t[0])
                # keep the longest stretch of the front that is free just behind the wall line
                free = [grid.at(p0[0] + t[0] * s * 0.5 + n[0] * 0.45, p0[1] + t[1] * s * 0.5 + n[1] * 0.45) == FREE
                        for s in range(int(L / 0.5) + 1)]
                best, run = (0, 0), 0
                for s, f in enumerate(free + [False]):
                    if f:
                        run += 1
                    else:
                        if run > best[1]:
                            best = (s - run, run)
                        run = 0
                if best[1] * 0.5 < 2.5:
                    continue
                p0 = (p0[0] + t[0] * best[0] * 0.5, p0[1] + t[1] * best[0] * 0.5)
                L = (best[1] - 1) * 0.5
                p1 = (p0[0] + t[0] * L, p0[1] + t[1] * L)
                room = 1e9
                for f in (0.12, 0.5, 0.88):
                    d = 0.75
                    while d < depth[1] and grid.at(p0[0] + t[0] * L * f + n[0] * d, p0[1] + t[1] * L * f + n[1] * d) == FREE:
                        d += 0.5
                    room = min(room, d - 0.5)
                # a shallow block goes to this plot whole, a block two plots deep is shared with the row behind
                if room <= depth[1]:
                    D = room
                elif room <= 2 * depth[1]:
                    D = room * rng.uniform(0.42, 0.58)
                else:
                    D = rng.uniform(*depth)
                while D >= 3.0 and grid.taken([p0, p1, (p1[0] + n[0] * D, p1[1] + n[1] * D), (p0[0] + n[0] * D, p0[1] + n[1] * D)]) > 0.1:
                    D *= 0.8
                if D < 3.0:
                    continue          # a mapped building or another plot already stands right behind this front
                quad = [p0, p1, (p1[0] + n[0] * D, p1[1] + n[1] * D), (p0[0] + n[0] * D, p0[1] + n[1] * D)]
                grid.fill_poly(quad, PLOT)
                plots.append(dict(p0=p0, p1=p1, n=n, L=L, D=D, lane=li, quad=quad))
    return plots


def demo():
    """Two parallel alleys 30 m apart: the block between them fills with plots that stay off both alleys."""
    import random
    g = Grid(-10, -10, 110, 50)
    lanes = [dict(pts=[(0.0, 0.0), (100.0, 0.0)], hw=1.6), dict(pts=[(0.0, 30.0), (100.0, 30.0)], hw=1.6)]
    for l in lanes:
        g.fill_path(l['pts'], l['hw'])
    plots = make_plots(lanes, g, random.Random(1))
    inner = [p for p in plots if 0 < p['p0'][1] < 30]
    assert len(inner) >= 14, len(inner)
    assert all(1.6 <= q[1] <= 28.4 for p in inner for q in p['quad']), 'a plot stands on an alley'
    sj, si, m = g.mask([(5, 2), (95, 2), (95, 28), (5, 28)])
    cover = float((g.a[sj, si][m] == PLOT).mean())
    assert cover > 0.9, cover
    return len(plots), round(cover, 2)
