"""Builds the Jalil Khayat Mosque (Erbil) in Blender on its game footprint, after reference photos: a sandstone
Ottoman-style prayer hall with two tiers of round-arched windows, a central dome on a windowed drum with four
semi-domes and four corner turrets, a portico of pointed arches roofed by a row of turquoise domes, a blue tile
pishtaq portal, and two slender balconied minarets at the front corners. The qibla (mihrab) side faces SSW, the
entrance and minarets face NNE. Tile bands carry abstract light marks, never real calligraphy.

Run inside Blender with LANDMARK_FRAME set to this landmark's frame JSON (see run.py).
"""
import math

import bpy
from blender_kit import Builder, Edge, ccw, collider, load_frame, ring, scene_setup

FRAME = load_frame()
COLOURS = {
    'Stone': (0.72, 0.60, 0.42),
    'Trim': (0.84, 0.74, 0.56),
    'Dome': (0.80, 0.78, 0.72),
    'Roof': (0.46, 0.44, 0.40),
    'Turq': (0.05, 0.35, 0.33),
    'Blue': (0.02, 0.08, 0.35),
    'Mark': (0.80, 0.78, 0.63),
    'Marble': (0.76, 0.74, 0.68),
    'Paving': (0.50, 0.45, 0.37),
    'Shade': (0.04, 0.035, 0.03),
    'Wood': (0.12, 0.06, 0.03),
    'Glass': (0.05, 0.07, 0.09),
    'Lit': (1.0, 0.62, 0.22),
    'Gold': (0.75, 0.52, 0.12),
}
JITTER = {'Stone': 0.05, 'Trim': 0.03, 'Dome': 0.03, 'Turq': 0.05, 'Blue': 0.07, 'Marble': 0.04, 'Paving': 0.06, 'Roof': 0.04}
ROUGH = {'Dome': 0.4, 'Turq': 0.35, 'Blue': 0.35, 'Gold': 0.3, 'Marble': 0.5, 'Lit': 0.6}

QIBLA = 199.0  # compass bearing the mihrab wall and the alem crescents face
FRONT = math.radians((QIBLA + 180) % 360)  # entrance bearing, NNE
FW = (math.sin(FRONT), math.cos(FRONT))
RT = (FW[1], -FW[0])
HU, HV, H = 8.0, -16.0, 19.0  # hall centre in mosque coordinates (u right, v toward the entrance) and half-size
ROOF = 16.0
BASE = -3.0


def L(u, v):
    return (u * RT[0] + v * FW[0], u * RT[1] + v * FW[1])


def P(u, v, z):
    return (*L(u, v), z)


def lbox(b, u0, u1, v0, v1, z0, z1, mat, top=True):
    c = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for a, d in zip(c, c[1:] + c[:1]):
        b.face([P(*a, z0), P(*d, z0), P(*d, z1), P(*a, z1)], mat)
    if top:
        b.cap([[L(*q) for q in c]], z1, mat)


def alem(b, x, y, z, h):
    """Gold rod with two spheres and a flat crescent (horns up) whose face looks toward the qibla."""
    b.prism(x, y, z, z + h * 0.72, 0.05 * h / 2, 8, 'Gold')
    for zc, r in ((z + h * 0.28, 0.13 * h), (z + h * 0.5, 0.1 * h)):
        b.lathe(x, y, [(r * math.sin(math.pi * k / 6), -r * math.cos(math.pi * k / 6)) for k in range(7)], 'Gold', segs=12, z0=zc, caps=False)
    q = math.radians(QIBLA)
    face = (math.sin(q), math.cos(q))
    side = (face[1], -face[0])
    cz, R, r_in, off = z + h * 0.82, 0.18 * h, 0.15 * h, 0.07 * h
    outer = [(R * math.cos(t), R * math.sin(t)) for t in [math.pi + math.pi * k / 12 for k in range(13)]]
    inner = [(r_in * math.cos(t), r_in * math.sin(t) + off) for t in [math.pi + math.pi * k / 12 for k in range(13)]]
    th = 0.025 * h
    for d in (th, -th):
        for k in range(12):
            (a, za), (bb, zb) = outer[k], outer[k + 1]
            (c, zc), (dd, zd) = inner[k + 1], inner[k]
            pts = [(x + side[0] * s + face[0] * d, y + side[1] * s + face[1] * d, cz - zz) for s, zz in ((a, za), (bb, zb), (c, zc), (dd, zd))]
            b.face(pts if d > 0 else pts[::-1], 'Gold')


def dome(b, x, y, z, r, h, mat, segs=24, steps=8, ribs=0):
    prof = [(r * math.cos(math.pi / 2 * k / steps), h * math.sin(math.pi / 2 * k / steps)) for k in range(steps)] + [(0, h)]
    b.lathe(x, y, prof, mat, segs=segs, z0=z, caps=False)
    for i in range(ribs):
        a = 2 * math.pi * i / ribs
        d = 0.025
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            if r1 < 0.15:
                r1 = 0.0
            q = [(x + r0 * 1.012 * math.cos(a + s), y + r0 * 1.012 * math.sin(a + s), z + z0) for s in (-d, d)]
            w = [(x + r1 * 1.012 * math.cos(a + s), y + r1 * 1.012 * math.sin(a + s), z + z1) for s in (d, -d)]
            b.face(q + w, 'Trim')


def drum_windows(b, cx, cy, R, n, z0, spring, w, lit_every, seed_off=0):
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = -ny, nx
        arch = Edge.arch(-w / 2, w / 2, spring, 'round', 6)
        pts = [(-w / 2, z0), (w / 2, z0)] + arch[::-1]
        mat = 'Lit' if (k + seed_off) % lit_every == 0 else 'Glass'
        b.face([(cx + nx * (R + 0.04) + tx * u, cy + ny * (R + 0.04) + ty * u, z) for u, z in pts], mat)


def marks(b, e, u0, u1, v_lo, v_hi, w=0.03):
    """Abstract light marks on a tile band: random dashes, no lettering."""
    u = u0 + 0.3
    while u < u1 - 0.5:
        dash = b.rng.uniform(0.15, 0.5)
        v = b.rng.uniform(v_lo, v_hi - 0.3)
        e.wall(u, min(u + dash, u1 - 0.2), v, v + b.rng.uniform(0.12, 0.3), w + 0.02, 'Mark', tint=0)
        u += dash + b.rng.uniform(0.12, 0.35)


def hall_facade(b, e, front, mihrab):
    n = 7
    bw = e.len / n
    e.wall(0, e.len, BASE, 0, 0, 'Stone')
    for i in range(n):
        u0, u1 = i * bw, (i + 1) * bw
        uc = (u0 + u1) / 2
        solid = mihrab and i == n // 2
        if front or solid:
            e.wall(u0, u1, 0, 8.5, 0, 'Stone')
        else:
            e.opening(u0, u1, 0, 8.5, uc - 1.5, uc + 1.5, 1.6, 5.4, 'round', 'Stone', 0.5, 'Trim', 'Lit' if b.rng.random() < 0.18 else 'Glass')
        if solid:
            e.wall(u0, u1, 8.5, ROOF, 0, 'Stone')
        else:
            e.opening(u0, u1, 8.5, ROOF, uc - 1.5, uc + 1.5, 9.8, 12.6, 'round', 'Stone', 0.5, 'Trim', 'Lit' if b.rng.random() < 0.3 else 'Glass')
        if i:
            e.box(u0 - 0.3, u0 + 0.3, 0, 15.5, 0, 0.25, 'Stone')
    e.wall(0, e.len, 14.4, 15.5, 0.03, 'Blue')
    marks(b, e, 0, e.len, 14.45, 15.45)
    e.box(0, e.len, 8.4, 8.75, 0, 0.15, 'Trim')
    e.box(0, e.len, 15.5, ROOF, 0, 0.4, 'Trim')
    e.box(0, e.len, BASE, 0.6, 0, 0.2, 'Trim')


def portico(b):
    pu0, pu1, pv0, pv1 = HU - H + 1.0, HU + H - 1.0, HV + H, HV + H + 6.0
    W = pu1 - pu0
    n = 7
    bw = W / n
    f = Edge(b, L(pu1, pv1), L(pu0, pv1))
    f.wall(0, W, BASE, 0, 0, 'Stone')
    for i in range(n):
        u0 = i * bw
        uc = u0 + bw / 2
        f.opening(u0, u0 + bw, 0, 7.4, uc - 1.7, uc + 1.7, 0, 4.0, 'pointed', 'Stone', 0.7, 'Trim', 'Shade', 1.5)
        if i:
            x, y = f.p(u0, 0, 0.35)[:2]
            b.prism(x, y, 0, 4.6, 0.28, 10, 'Marble', top=False)
            b.prism(x, y, 4.6, 5.0, 0.45, 10, 'Trim')
        cx, cy = f.p(uc, 0, -3.0)[:2]
        b.prism(cx, cy, 8.8, 9.6, 2.3, 16, 'Stone', top=False)
        dome(b, cx, cy, 9.6, 2.5, 2.8, 'Turq', segs=16, steps=6)
        b.prism(cx, cy, 12.4, 13.5, 0.06, 6, 'Gold')
    f.wall(0, W, 7.4, 8.4, 0.03, 'Blue')
    marks(b, f, 0, W, 7.45, 8.4)
    f.box(0, W, 8.4, 8.8, 0, 0.3, 'Trim')
    for e in (Edge(b, L(pu1, pv0), L(pu1, pv1)), Edge(b, L(pu0, pv1), L(pu0, pv0))):
        e.wall(0, e.len, BASE, 8.4, 0, 'Stone')
        e.box(0, e.len, 8.4, 8.8, 0, 0.3, 'Trim')
    b.cap([[L(pu1, pv0), L(pu1, pv1), L(pu0, pv1), L(pu0, pv0)]], 8.8, 'Roof')

    # pishtaq: deep pointed iwan with blue tile, projecting 3 m from the portico
    p = Edge(b, L(HU + 4.5, pv1 + 3), L(HU - 4.5, pv1 + 3))
    p.wall(0, 9, BASE, 0, 0, 'Stone')
    p.opening(0, 9, 0, 17, 0.9, 8.1, 0, 9.0, 'pointed', 'Stone', 2.6, 'Blue', 'Blue')
    p.wall(3.0, 6.0, 0, 5.2, -2.55, 'Wood')
    p.wall(0.4, 8.6, 14.5, 16.4, 0.04, 'Blue')
    marks(b, p, 0.4, 8.6, 14.55, 16.35, 0.04)
    p.box(-0.25, 9.25, 16.8, 17.3, -0.2, 0.3, 'Trim')
    p.side(0, BASE, 17, 0, -3, 'Stone', -1)
    p.side(9, BASE, 17, 0, -3, 'Stone', 1)
    p.flat(0, 9, 17, 0, -3, 'Trim')


def minaret(b, mx, my):
    rot = math.atan2(RT[1], RT[0]) + math.pi / 4
    b.prism(mx, my, BASE, 12.0, 3.96, 4, 'Stone', rot=rot, top=False)
    b.prism(mx, my, 12.0, 12.6, 4.5, 4, 'Trim', rot=rot)
    b.prism(mx, my, 12.6, 14.0, 2.9, 8, 'Trim', rot=rot)
    for k in range(4):
        a = math.atan2(RT[1], RT[0]) + k * math.pi / 2
        dx, dy = math.cos(a), math.sin(a)
        tx, ty = -dy, dx
        c = (mx + dx * 2.83, my + dy * 2.83)
        b.face([(c[0] - tx * 1.1, c[1] - ty * 1.1, 4.0), (c[0] + tx * 1.1, c[1] + ty * 1.1, 4.0),
                (c[0] + tx * 1.1, c[1] + ty * 1.1, 10.5), (c[0] - tx * 1.1, c[1] - ty * 1.1, 10.5)], 'Blue')
        for j in range(4):
            z = 4.6 + j * 1.5
            b.face([(c[0] - tx * 0.6, c[1] - ty * 0.6, z), (c[0] + tx * 0.6, c[1] + ty * 0.6, z),
                    (c[0] + tx * 0.6 + dx * 0.02, c[1] + ty * 0.6 + dy * 0.02, z + 0.25), (c[0] - tx * 0.6 + dx * 0.02, c[1] - ty * 0.6 + dy * 0.02, z + 0.25)], 'Mark', tint=0)

    def rad(z):
        return 1.95 - 0.65 * (z - 14.0) / 46.0

    b.lathe(mx, my, [(rad(14), 14), (rad(60), 60)], 'Stone', segs=16, caps=False)
    for z in (20, 26, 38, 49):
        b.prism(mx, my, z, z + 0.3, rad(z) + 0.1, 16, 'Trim', top=False)
    for z in (22.5, 40.5):  # slit windows
        for k in range(4):
            a = rot + k * math.pi / 2
            r = rad(z) + 0.03
            b.face([(mx + r * math.cos(a) - 0.1 * math.sin(a), my + r * math.sin(a) + 0.1 * math.cos(a), z),
                    (mx + r * math.cos(a) + 0.1 * math.sin(a), my + r * math.sin(a) - 0.1 * math.cos(a), z),
                    (mx + r * math.cos(a) + 0.1 * math.sin(a), my + r * math.sin(a) - 0.1 * math.cos(a), z + 1.4),
                    (mx + r * math.cos(a) - 0.1 * math.sin(a), my + r * math.sin(a) + 0.1 * math.cos(a), z + 1.4)], 'Shade')
    for z in (31.0, 43.5, 54.0):  # balconies (serefe): corbelled underside, deck, openwork railing
        rs = rad(z)
        b.lathe(mx, my, [(rs, z), (rs + 0.5, z + 0.3), (rs + 1.0, z + 0.6), (rs + 1.3, z + 0.9), (rs + 1.45, z + 1.2)], 'Trim', segs=16)
        b.lathe(mx, my, [(rs + 1.46, z + 0.78), (rs + 1.46, z + 1.2)], 'Blue', segs=16, caps=False)
        rr = rs + 1.4
        for i in range(24):
            if i % 2 == 0:
                a0, a1 = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
                b.face([(mx + rr * math.cos(a0), my + rr * math.sin(a0), z + 1.2), (mx + rr * math.cos(a1), my + rr * math.sin(a1), z + 1.2),
                        (mx + rr * math.cos(a1), my + rr * math.sin(a1), z + 2.3), (mx + rr * math.cos(a0), my + rr * math.sin(a0), z + 2.3)], 'Trim')
        b.prism(mx, my, z + 2.3, z + 2.5, rr + 0.05, 24, 'Trim', top=False)
    b.prism(mx, my, 59.5, 60.3, 1.6, 16, 'Trim')
    b.lathe(mx, my, [(1.5, 60.3), (1.25, 60.9), (1.0, 62.3), (0.6, 64.8), (0.0, 69.2)], 'Dome', segs=16, caps=False)
    alem(b, mx, my, 69.2, 3.6)


def ablution(b, u, v):
    x, y = L(u, v)
    b.prism(x, y, 0, 0.5, 4.6, 8, 'Marble')
    b.prism(x, y, 0.5, 3.6, 3.9, 8, 'Marble', top=False)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        t = (-math.sin(a), math.cos(a))
        c = (x + 3.65 * math.cos(a), y + 3.65 * math.sin(a))
        b.face([(c[0] - t[0] * 0.9, c[1] - t[1] * 0.9, 0.9), (c[0] + t[0] * 0.9, c[1] + t[1] * 0.9, 0.9),
                (c[0] + t[0] * 0.9, c[1] + t[1] * 0.9, 2.9), (c[0] - t[0] * 0.9, c[1] - t[1] * 0.9, 2.9)], 'Shade')
    b.prism(x, y, 3.6, 4.0, 4.3, 8, 'Trim')
    dome(b, x, y, 4.0, 4.0, 3.2, 'Turq', segs=16, steps=6)
    b.prism(x, y, 7.2, 8.4, 0.06, 6, 'Gold')


def main():
    scene_setup('Jalil Khayat')
    b = Builder(COLOURS, JITTER, 2007, ROUGH)
    outer = ccw(ring(FRAME['footprint'], FRAME))
    b.cap([outer], 0.03, 'Paving')

    corners = [(HU - H, HV - H), (HU + H, HV - H), (HU + H, HV + H), (HU - H, HV + H)]
    for i, (a, c) in enumerate(zip(corners, corners[1:] + corners[:1])):
        hall_facade(b, Edge(b, L(*a), L(*c)), front=(i == 2), mihrab=(i == 0))
    lbox(b, HU - 3.5, HU + 3.5, HV - H - 2.2, HV - H, BASE, 12.0, 'Stone')
    b.cap([[L(*q) for q in corners]], ROOF, 'Roof')
    portico(b)

    # corner piers and turrets
    for su in (-1, 1):
        for sv in (-1, 1):
            cu, cv = HU + su * H, HV + sv * H
            lbox(b, cu - 1.8, cu + 1.8, cv - 1.8, cv + 1.8, BASE, 17.0, 'Stone')
            lbox(b, cu - 1.5, cu + 1.5, cv - 1.5, cv + 1.5, 17.0, 17.5, 'Trim')
            tx, ty = L(HU + su * (H - 2.3), HV + sv * (H - 2.3))
            b.prism(tx, ty, ROOF, 20.5, 2.7, 12, 'Stone', top=False)
            drum_windows(b, tx, ty, 2.7, 6, 17.6, 19.0, 0.9, 3)
            b.prism(tx, ty, 20.5, 20.8, 2.9, 12, 'Trim')
            dome(b, tx, ty, 20.8, 3.0, 3.6, 'Dome', segs=16, steps=6)
            alem(b, tx, ty, 24.4, 1.8)

    # main dome on a windowed drum, flanked by four semi-domes
    cx, cy = L(HU, HV)
    b.prism(cx, cy, ROOF, 24.0, 12.4, 32, 'Stone', top=False)
    drum_windows(b, cx, cy, 12.4, 16, 17.8, 20.2, 2.0, 3)
    for z in (16.0, 23.6):
        b.prism(cx, cy, z, z + 0.4, 12.7, 32, 'Trim', top=False)
    b.prism(cx, cy, 24.0, 24.5, 12.5, 32, 'Trim')
    dome(b, cx, cy, 24.5, 12.0, 14.0, 'Dome', segs=40, steps=10, ribs=16)
    alem(b, cx, cy, 38.3, 5.0)
    for du, dv in ((12, 0), (-12, 0), (0, 12), (0, -12)):
        sx, sy = L(HU + du, HV + dv)
        b.prism(sx, sy, ROOF, 17.2, 7.0, 24, 'Stone', top=False)
        dome(b, sx, sy, 17.2, 7.0, 6.5, 'Dome', segs=24, steps=7)
        b.prism(sx, sy, 23.5, 24.4, 0.06, 6, 'Gold')

    # minarets at the two front corners
    mpos = [L(HU + s * (H + 4.5), HV + H + 1.0) for s in (-1, 1)]
    for mx, my in mpos:
        minaret(b, mx, my)

    ablution(b, -32.0, 20.0)

    ob = b.finish('Jalil Khayat', bpy.data.collections['Export'])
    lit = bpy.data.materials['Lit']
    p = next(n for n in lit.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value = (1.0, 0.62, 0.22, 1)
    p.inputs['Emission Strength'].default_value = 2.0

    hall = [L(*q) for q in corners]
    rings = [hall]
    for mx, my in mpos:
        rings.append([(mx + 2.0 * math.cos(2 * math.pi * k / 8), my + 2.0 * math.sin(2 * math.pi * k / 8)) for k in range(8)])
    collider(rings, BASE, 17.0)
    print('jalil khayat', sum(len(f.vertices) - 2 for f in ob.data.polygons), 'triangles')


main()
