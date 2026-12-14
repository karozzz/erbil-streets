"""Builds the Mudhafaria (Choli) Minaret of Erbil: a two-tier octagonal base with pointed-arch niches, a chamfered
corner on every edge, and a tall tapering baked-brick cylinder carrying diamond-lattice bands and a corbelled balcony
band, broken off at an uneven rim. Geometry and vertex colour only; no inscriptions. Run inside Blender via run.py."""
import math

import bpy
from blender_kit import Builder, Edge, collider, scene_setup

COLOURS = {
    'Ochre': (0.55, 0.36, 0.2),
    'Ochre2': (0.5, 0.31, 0.17),
    'Light': (0.66, 0.46, 0.27),
    'Weather': (0.42, 0.3, 0.2),
    'Dark': (0.2, 0.115, 0.065),
    'Shade': (0.03, 0.022, 0.018),
    'Stone': (0.36, 0.31, 0.25),
}
JITTER = {'Ochre': 0.09, 'Ochre2': 0.09, 'Light': 0.05, 'Weather': 0.08, 'Dark': 0.05, 'Stone': 0.07}

APOTHEM = 4.75
R8 = APOTHEM / math.cos(math.pi / 8)
CHAMFER = 0.3
SHAFT0, TOP = 12.8, 36.0
R_BOT, R_TOP = 3.45, 2.5
SEGS = 40

# (z0, z1, row height): diamond-lattice bands in the shaft
BANDS = [(14.9, 17.1, 0.44), (18.5, 20.3, 0.36), (22.3, 24.9, 0.5), (31.0, 33.2, 0.44)]
BALCONY = (28.0, 29.4)


def shaft_r(z):
    return R_BOT + (R_TOP - R_BOT) * (z - SHAFT0) / (TOP - SHAFT0)


def rim_height(i):
    """Uneven broken top: smooth wobble plus a deep notch on one side."""
    a = 2 * math.pi * i / SEGS
    h = TOP - 0.55 + 0.45 * math.sin(2 * a + 1.0) + 0.3 * math.sin(5 * a + 0.4)
    return h - 1.6 * max(0.0, math.cos(a - 2.2)) ** 6


def octagon_base(b):
    verts = [(R8 * math.cos(math.pi / 8 + k * math.pi / 4), R8 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    b.prism(0, 0, 0, 0.25, R8 * 1.2, 8, 'Stone', rot=math.pi / 8)
    b.prism(0, 0, 0.25, 0.5, R8 * 1.1, 8, 'Stone', rot=math.pi / 8)
    shrunk = []
    for k in range(8):
        a, c = verts[k], verts[(k + 1) % 8]
        e0 = Edge(b, a, c)
        e = Edge(b, (a[0] + e0.t.x * CHAMFER, a[1] + e0.t.y * CHAMFER), (c[0] - e0.t.x * CHAMFER, c[1] - e0.t.y * CHAMFER))
        shrunk.append(e)
        L = e.len
        # lower tier: tall pointed niche (one is a dark doorway), then plain wall to the cornice
        top = e.opening(0, L, 0.5, 7.4, 0.45, L - 0.45, 1.0, 5.0, 'pointed', 'Ochre', 0.5, 'Dark', 'Shade' if k == 0 else 'Dark')
        e.box(0.3, L - 0.3, top + 0.05, top + 0.2, 0, 0.05, 'Light')
        # upper tier: smaller niche
        e.opening(0, L, 7.8, 12.5, 0.8, L - 0.8, 8.5, 10.5, 'pointed', 'Ochre2', 0.4, 'Dark', 'Dark')
        e.box(0.5, L - 0.5, 7.8, 8.0, 0, 0.06, 'Light')
    for k in range(8):
        e, nxt = shrunk[k], shrunk[(k + 1) % 8]
        p, q = e.p(e.len, 0, 0), nxt.p(0, 0, 0)
        b.face([(p[0], p[1], 0.5), (q[0], q[1], 0.5), (q[0], q[1], 12.5), (p[0], p[1], 12.5)], 'Ochre')
    b.prism(0, 0, 7.4, 7.8, R8 + 0.22, 8, 'Light', rot=math.pi / 8)
    b.prism(0, 0, 12.5, 12.8, R8 + 0.35, 8, 'Light', rot=math.pi / 8)
    return verts


def course_ring(b, z0, z1, mat_pool, off=0.0, mat=None, limit=None):
    for i in range(SEGS):
        j = i + 1
        a0, a1 = 2 * math.pi * i / SEGS, 2 * math.pi * j / SEGS
        top = z1 if limit is None else min(z1, limit(i))
        if top - z0 < 0.02:
            continue
        r0, r1 = shaft_r(z0) + off, shaft_r(top) + off
        m = mat or b.rng.choice(mat_pool)
        b.face([(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0),
                (r1 * math.cos(a1), r1 * math.sin(a1), top), (r1 * math.cos(a0), r1 * math.sin(a0), top)], m)


def lattice(b, z0, z1, row):
    rows = max(2, round((z1 - z0) / row))
    h = (z1 - z0) / rows
    course_ring(b, z0, z1, None, mat='Dark')
    for j in range(rows):
        za = z0 + j * h
        for i in range(SEGS):
            if (i + j) % 2:
                continue
            a0, a1, am = (2 * math.pi * (i + f) / SEGS for f in (0, 1, 0.5))
            pts = []
            for ang, z in ((am, za), (a1, za + h / 2), (am, za + h), (a0, za + h / 2)):
                r = shaft_r(z) + 0.07
                pts.append((r * math.cos(ang), r * math.sin(ang), z))
            b.face(pts, b.rng.choice(('Light', 'Ochre')))


def ring_trim(b, z0, z1, out):
    b.lathe(0, 0, [(shaft_r(z0) + out, z0), (shaft_r(z0) + out, z1)], 'Light', segs=SEGS, caps=False)
    b.lathe(0, 0, [(shaft_r(z0) + out, z1), (shaft_r(z1), z1)], 'Light', segs=SEGS, caps=False)
    b.lathe(0, 0, [(shaft_r(z0), z0), (shaft_r(z0) + out, z0)], 'Weather', segs=SEGS, caps=False)


def shaft(b):
    zones = sorted(BANDS + [(BALCONY[0], BALCONY[1], 0)])
    z = SHAFT0
    edges = [z]
    for z0, z1, _ in zones:
        edges += [z0, z1]
    edges.append(TOP + 1.5)
    # flared collar over the octagon
    b.lathe(0, 0, [(3.95, SHAFT0), (3.95, SHAFT0 + 0.35), (R_BOT + 0.12, SHAFT0 + 0.5), (R_BOT, SHAFT0 + 0.6)], 'Light', segs=SEGS, caps=False)
    plain = [(a, c) for a, c in zip(edges[::2], edges[1::2])]
    for a, c in plain:
        zz = a + (0.6 if a == SHAFT0 else 0)
        n = max(1, round((c - zz) / 0.4))
        for s in range(n):
            course_ring(b, zz + (c - zz) * s / n, zz + (c - zz) * (s + 1) / n, ('Ochre', 'Ochre', 'Ochre2', 'Weather'), limit=rim_height)
    for z0, z1, row in BANDS:
        lattice(b, z0, z1, row)
        ring_trim(b, z0 - 0.2, z0, 0.1)
        ring_trim(b, z1, z1 + 0.2, 0.1)
    # balcony band: dark recessed strip over a corbel course
    z0, z1 = BALCONY
    course_ring(b, z0, z1, None, mat='Dark', off=-0.04)
    for i in range(SEGS):
        a = 2 * math.pi * (i + 0.5) / SEGS
        if i % 2 == 0:
            r = shaft_r(z0) + 0.08
            w = 0.14
            tx, ty = -math.sin(a) * w, math.cos(a) * w
            b.face([(r * math.cos(a) - tx, r * math.sin(a) - ty, z0 + 0.2), (r * math.cos(a) + tx, r * math.sin(a) + ty, z0 + 0.2),
                    (r * math.cos(a) + tx, r * math.sin(a) + ty, z1 - 0.2), (r * math.cos(a) - tx, r * math.sin(a) - ty, z1 - 0.2)], 'Shade')
    for k, (r, z) in enumerate([(0.55, 26.6), (0.4, 26.9), (0.25, 27.2)]):
        b.lathe(0, 0, [(shaft_r(z) + r, z), (shaft_r(z) + r, z + 0.3)], 'Light' if k % 2 else 'Weather', segs=SEGS, caps=False)
        b.lathe(0, 0, [(shaft_r(z) + r, z + 0.3), (shaft_r(z + 0.3) + (0.4 if k < 2 else 0.5), z + 0.3)], 'Light', segs=SEGS, caps=False)
    b.lathe(0, 0, [(shaft_r(27.5) + 0.55, 27.5), (shaft_r(28.0) + 0.55, 28.0), (shaft_r(28.0) + 0.55, 28.0)], 'Light', segs=SEGS, caps=False)
    ring_trim(b, 29.4, 29.65, 0.22)
    # weathered slits on the plain zones
    for z in (17.8, 21.2, 25.6, 30.2, 34.0):
        for i in range(SEGS):
            if (i * 7 + int(z)) % 13 != 0:
                continue
            a0, a1 = (2 * math.pi * (i + f) / SEGS for f in (0.3, 0.7))
            r = shaft_r(z) + 0.01
            b.face([(r * math.cos(a0), r * math.sin(a0), z), (r * math.cos(a1), r * math.sin(a1), z),
                    (r * math.cos(a1), r * math.sin(a1), z + 0.8), (r * math.cos(a0), r * math.sin(a0), z + 0.8)], 'Shade')
    # broken rim: top annulus following the ragged height, hollow inside, floor
    ri = lambda h: shaft_r(h) - 0.6
    for i in range(SEGS):
        j = (i + 1) % SEGS
        a0, a1 = 2 * math.pi * i / SEGS, 2 * math.pi * j / SEGS
        h0, h1 = rim_height(i), rim_height(j)
        ro0, ro1 = shaft_r(h0), shaft_r(h1)
        ri0, ri1 = ri(h0), ri(h1)
        c = lambda r, a, h: (r * math.cos(a), r * math.sin(a), h)
        b.face([c(ro0, a0, h0), c(ro1, a1, h1), c(ri1, a1, h1), c(ri0, a0, h0)], 'Weather')
        lo0, lo1 = h0 - 2.5, h1 - 2.5
        b.face([c(ri0, a0, h0), c(ri1, a1, h1), c(ri(lo1), a1, lo1), c(ri(lo0), a0, lo0)], 'Dark')


def main():
    scene_setup('Mudhafaria Minaret')
    b = Builder(COLOURS, JITTER, 1190, {'Shade': 1.0})
    verts = octagon_base(b)
    shaft(b)
    b.finish('Mudhafaria Minaret', bpy.data.collections['Export'])
    ccw_oct = [(R8 * 1.02 * math.cos(math.pi / 8 + k * math.pi / 4), R8 * 1.02 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    collider([ccw_oct], 0, SHAFT0)
    collider([[(R_BOT * math.cos(2 * math.pi * k / 16), R_BOT * math.sin(2 * math.pi * k / 16)) for k in range(16)]], SHAFT0, TOP)
    print('minaret', len(bpy.data.objects['Mudhafaria Minaret'].data.polygons), 'faces')


main()
