"""Tulip Towers, Gulan Street, Erbil - built in live Blender from refs/tulip-towers (photos 03, 04, 11-19; the towers
are in no map data, so their bases were traced on the 2025 orthophoto).

Absolute world heights (groundY 0) in the group frame of sites/tulip_towers.json (Blender X east, Y north).
Four identical 44-storey towers (145 m) in a row: rounded-rectangle shafts wrapped at every floor in a cream balcony
slab whose edge ripples in and out, a full-height strip of blue-grey glass on each face, a dark glass lid of two floors
on top. Towers 1-2 and 3-4 are joined at the top by a curved bridge that sags like a hammock. They rise through a
two-storey shop podium that fills the plot, with two wavy canopy slabs on round columns along the Gulan Street front.
Each tower stands on the highest ground under it; the podium walls run below the lowest ground. No lettering.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'tulip_towers'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/tulip_towers.json'))
_TR = SITE['terrain']
_REF = [o for o in SITE['refOutlines']]
PLOT = [tuple(p) for o in _REF if o['osm'] != 'traced' for p in o['blender'][:-1]]
CENTRES = [(sum(p[0] for p in o['blender'][:-1]) / (len(o['blender']) - 1), sum(p[1] for p in o['blender'][:-1]) / (len(o['blender']) - 1))
           for o in _REF if o['osm'] == 'traced']                     # T1 (north-east) ... T4 (south-west)
ROT = 15.0                         # long side of every tower at bearing 75 deg
LU, LV, RAD = 39.0, 34.0, 9.0      # the envelope of the balcony slabs
H_POD, FL, NF, H_LID = 10.5, 3.15, 40, 7.0
H_ROOF = H_POD + FL * NF + H_LID   # 143.5 m; the plant box brings it to about 147

PAL = {
    'Slab': dict(colour='#e6ded2', jitter=0.03, noise=0.03),
    'Soffit': dict(colour='#c3b9aa', jitter=0.02),
    'Recess': dict(colour='#41342e', jitter=0.06),
    'GlassTulip': dict(colour='#374457', jitter=0.05),
    'GlassLid': dict(colour='#4c5a68', jitter=0.05),
    'GlassShop': dict(colour='#2b353b', jitter=0.04),
    'PodWhite': dict(colour='#e6e2da', jitter=0.02, noise=0.03),
    'Roof': dict(colour='#c9c3b5', jitter=0.03),
    'Plant': dict(colour='#a9a59a', jitter=0.04),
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


def envelope(n_corner=4):
    """Rounded rectangle LU x LV in the tower's own frame, CCW: (x, y, outward normal x, y, arc length)."""
    hx, hy = LU / 2 - RAD, LV / 2 - RAD
    pts = []
    for cx, cy, a0 in ((hx, hy, 0.0), (-hx, hy, 90.0), (-hx, -hy, 180.0), (hx, -hy, 270.0)):
        for k in range(n_corner + 1):
            a = radians(a0 + 90.0 * k / n_corner)
            pts.append((cx + RAD * cos(a), cy + RAD * sin(a), cos(a), sin(a)))
    out, s = [], 0.0
    for i, p in enumerate(pts):
        if i:
            s += hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1])
        out.append(p + (s,))
    per = s + hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    return out, per


def tower(b, c, k, z0, zb, lod=False):
    """One tower in its own frame (origin = centre of its base, x along the long side)."""
    env, per = envelope(2 if lod else 4)
    n = len(env)
    core = [(x - nx * 3.0, y - ny * 3.0) for x, y, nx, ny, _ in env]
    zt = z0 + H_POD + FL * NF
    # the dark wall behind the balconies, from the ground up, and the glass lid on top
    b.prism(core, zb, zt, 'Recess', cap=False)
    lid = [(x - nx * 1.5, y - ny * 1.5) for x, y, nx, ny, _ in env]
    b.prism(lid, zt, zt + H_LID, 'GlassLid', cap=False, grid=None)
    b.prism([(x - nx * 1.2, y - ny * 1.2) for x, y, nx, ny, _ in env], zt + H_LID, zt + H_LID + 0.5, 'Slab', top='Roof')
    b.cbox(0, 0, zt + H_LID + 0.5, 25.0, 22.0, 3.6, 'Plant')
    # a full-height strip of glass on each face, off-centre
    for ang, off, half in ((90.0, 4.0, LV / 2), (270.0, -4.0, LV / 2), (0.0, -3.0, LU / 2), (180.0, 3.0, LU / 2)):
        with b.at(RZ(ang - 90.0)):
            b.box(off - 1.6, half - 3.2, zb, off + 1.6, half - 0.25, zt, 'GlassTulip', bottom=False)
    if lod:
        # far away the rippling slabs read as light bands: every fourth floor one band
        for f in range(0, NF, 4):
            z = z0 + H_POD + FL * f
            ring = [(x - nx * 1.2, y - ny * 1.2) for x, y, nx, ny, _ in env]
            b.prism(ring, z, z + FL * 2.6, 'Slab', cap=False)
    else:
        for f in range(NF + 1):
            z = z0 + H_POD + FL * f
            ph = 1.1 * (f // 4) + 0.16 * f + 0.9 * k                # the ripple shifts every few floors
            ring = []
            for x, y, nx, ny, s in env:
                d = -1.6 + 1.3 * sin(2 * pi * 4 * s / per + ph)
                ring.append((x + nx * d, y + ny * d))
            for i in range(n):
                j = (i + 1) % n
                (xa, ya), (xb, yb) = ring[i], ring[j]
                # slab edge and the solid white balcony front above it: the light bands that make the facade
                b.add([(xa, ya, z - 0.5), (xb, yb, z - 0.5), (xb, yb, z + 1.0), (xa, ya, z + 1.0)], [(0, 1, 2, 3)], 'Slab')
                b.add([(core[i][0], core[i][1], z - 0.5), (core[j][0], core[j][1], z - 0.5), (xb, yb, z - 0.5), (xa, ya, z - 0.5)], [(0, 1, 2, 3)], 'Soffit')
            if f == NF:
                b.cap(ring, z, 'Roof')
    if c is not None:
        c.prism([(x - nx * 1.6, y - ny * 1.6) for x, y, nx, ny, _ in envelope(2)[0]], zb, zt + H_LID, None)


def bridge(b, pa, pb, za, zb_, lod=False):
    """Curved bridge between the tops of two towers: its top line sweeps down from each crown, its underside sags."""
    L = hypot(pb[0] - pa[0], pb[1] - pa[1])
    ang = degrees(atan2(pb[1] - pa[1], pb[0] - pa[0]))
    n = 4 if lod else 10
    x0, x1 = 12.0, L - 12.0                                         # from inside one shaft to inside the other
    with b.at(T(pa[0], pa[1], 0), RZ(ang)):
        prev = None
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            top = (za + (zb_ - za) * t) - 11.0 * sin(pi * t)
            sec = [(x, -6.5, top - 9.5), (x, 6.5, top - 9.5), (x, 6.5, top), (x, -6.5, top)]
            if prev:
                # four sides of this piece, each turned outwards: underside, +y side, top, -y side
                for j, mat_, out in ((0, 'Soffit', (0, 0, -1)), (1, 'Slab', (0, 1, 0)), (2, 'Roof', (0, 0, 1)), (3, 'Slab', (0, -1, 0))):
                    q = [prev[j], sec[j], sec[(j + 1) % 4], prev[(j + 1) % 4]]
                    cen = [sum(v[i_] for v in q) / 4 for i_ in range(3)]
                    b.face_to(q, mat_, (cen[0] + out[0] * 50, cen[1] + out[1] * 50, cen[2] + out[2] * 50))
                    if mat_ == 'Slab' and not lod:                  # a band of glass along each side
                        y = q[0][1] * 1.006
                        lo, hi = sorted((q[0], q[3]), key=lambda v: v[2])[0][2], None
                        za_, zc_ = min(prev[0][2], prev[3][2]), min(sec[0][2], sec[3][2])
                        g = [(prev[0][0], y, za_ + 2.6), (sec[0][0], y, zc_ + 2.6), (sec[0][0], y, zc_ + 6.8), (prev[0][0], y, za_ + 6.8)]
                        b.face_to(g, 'GlassTulip', (cen[0], cen[1] + out[1] * 50, cen[2]))
            prev = sec


def podium(b, c, lod=False):
    """Two-storey shop podium over the whole plot: glazed fronts, and two wavy canopy slabs on columns to the street."""
    P = ccw(PLOT)
    zs = [terrain(*p) for p in P] + [terrain(*q) for q in CENTRES]
    z0, zb = max(zs) + 0.05, min(zs) - 1.5
    body = offset_closed(P, -4.5)
    n = len(P)
    for i in range(n):
        a, e = body[i], body[(i + 1) % n]
        L = hypot(e[0] - a[0], e[1] - a[1])
        with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
            b.rect((0, 0, zb), (L, 0, 0), (0, 0, z0 + H_POD - zb), 'PodWhite')
            if L > 12.0:
                nb = max(1, int(L / 9.0))
                for k in range(nb):
                    xm = L * (k + 0.5) / nb
                    for zz in (0.2, 5.4):
                        b.fill(rect_poly(xm, z0 + zz, L / nb - 1.6, 4.2), -0.03, 'GlassShop')
    b.cap(body, z0 + H_POD, 'Roof')
    # the two canopy slabs: their edges sweep in and out along the Gulan Street (north-west) front
    front = max(range(n), key=lambda i: hypot(P[(i + 1) % n][0] - P[i][0], P[(i + 1) % n][1] - P[i][1]) * (1 if (P[i][0] + P[(i + 1) % n][0]) < 0 else 0))
    # ... and wrap round the south-west end of the podium, as photos 12 / 13 show
    mid = lambda i: ((P[i][0] + P[(i + 1) % n][0]) / 2, (P[i][1] + P[(i + 1) % n][1]) / 2)
    south = min(mid(i)[1] for i in range(n))
    ends = [i for i in range(n) if i != front and mid(i)[1] < south + 40.0 and hypot(P[(i + 1) % n][0] - P[i][0], P[(i + 1) % n][1] - P[i][1]) > 10.0]
    for ei in [front] + ends:
      a, e = P[ei], P[(ei + 1) % n]
      L = hypot(e[0] - a[0], e[1] - a[1])
      with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
        m = max(4, int((12 if lod else 48) * L / 120.0)) if ei != front else (12 if lod else 48)
        for lev, ph in ((5.0, 0.0), (H_POD, 1.9)):
            edge = [(L * i / m, 1.8 + 1.5 * sin(2 * pi * (L * i / m) / 34.0 + ph)) for i in range(m + 1)]
            for (xa, ya), (xb, yb) in zip(edge, edge[1:]):
                z = z0 + lev
                b.add([(xa, ya, z - 0.45), (xb, yb, z - 0.45), (xb, yb, z), (xa, ya, z)], [(0, 1, 2, 3)], 'PodWhite')
                b.add([(xa, ya, z), (xb, yb, z), (xb, 4.6, z), (xa, 4.6, z)], [(0, 1, 2, 3)], 'PodWhite')
                b.add([(xa, 4.6, z - 0.45), (xb, 4.6, z - 0.45), (xb, yb, z - 0.45), (xa, ya, z - 0.45)], [(0, 1, 2, 3)], 'Soffit')
        if not lod:
            for i in range(1, int(L / 8.0)):
                x = L * i / int(L / 8.0)
                q = b.M @ Vector((x, 3.6, 0.0))
                b.cyl(x, 3.6, terrain(q.x, q.y) - 0.3, 0.35, z0 + 5.0 - 0.45 - terrain(q.x, q.y) + 0.3, 'PodWhite', seg=8, caps=False)
                if c is not None:               # the canopy columns: the player walked through them
                    c.cyl(q.x, q.y, terrain(q.x, q.y) - 0.3, 0.35, z0 + 5.0 - 0.45 - terrain(q.x, q.y) + 0.3, None, seg=8)
    if c is not None:
        c.prism(body, zb, z0 + H_POD, None)
    return round(z0, 2)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    levels = {}
    for lod in (False, True):
        b = B(seed=12)
        cc = None if lod else c
        zp = podium(b, cc, lod)
        tops = []
        for k, (cx, cy) in enumerate(CENTRES):
            zs = [terrain(cx + dx, cy + dy) for dx in (-17, 0, 17) for dy in (-15, 0, 15)]
            z0, zb = max(max(zs) + 0.05, zp), min(zs) - 1.5
            tops.append(z0 + H_ROOF)
            with b.at(T(cx, cy, 0), RZ(ROT)):
                if cc is not None:
                    with cc.at(T(cx, cy, 0), RZ(ROT)):
                        tower(b, cc, k, z0, zb, lod)
                else:
                    tower(b, None, k, z0, zb, lod)
        for i, j in ((0, 1), (2, 3)):                               # none between towers 2 and 3
            bridge(b, CENTRES[i], CENTRES[j], tops[i], tops[j], lod)
        levels = dict(podium=zp, roofs=[round(t, 1) for t in tops])
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=8.0, rays=8, strength=0.4)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), levels=levels,
                towers=[(round(x, 1), round(y, 1)) for x, y in CENTRES],
                origin='frame centre of the group sheet sites/tulip_towers.json (world x -2462.74, z -1235.71), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Four 44-storey towers (roofs %s world, about 145 m above the street) and their two-storey podium over the whole plot '
                       '(OSM way 795368611, the group outline). NEW on the map: the game has empty ground and a few small baked buildings '
                       'here - hide the six baked roofs inside the plot and clear the 13 roof tanks.' % (levels['roofs'],),
                       'Tower centres Blender %s, every tower turned 15 deg (long side at bearing 75). Sky bridges join towers 1-2 and '
                       '3-4 at the top; there is none between 2 and 3.' % ([(round(x, 1), round(y, 1)) for x, y in CENTRES],),
                       'The podium front on Gulan Street (north-west) is open to the pavement under two wavy canopy slabs on round columns; '
                       'its body stands 4.5 m inside the plot line on every side. Check columns and canopies against the baked sidewalk of '
                       'the primary road (the plot line is about 6 m from it).',
                       'Skyline landmark: give it a long LOD range. No lettering (the crown sign and shop signs are left out); the real '
                       'building was still being finished in 2026, the model shows it complete. Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
