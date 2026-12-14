"""E1 Tower (Erbil One / Zaniary Tower) on the 60 Meter Road, Erbil, with the three Zaniary towers beside it - built in
live Blender from refs/ster-tower (26 photos: 03 overview, 11 crown, 12 street view, 17-18 podium).

Absolute world heights (groundY 0) in the group frame of sites/ster_tower.json (Blender X east, Y north).
  * E1: a 180 m tower. A square white shaft with a full-height framed bay in the middle of every face and recessed
    bronze-glass corner blocks that stop five floors below the top; a set-back glazed head; on it the open lantern of
    white pointed arches (four broad ribs meeting at a ring) and a slender mast.
  * Its podium: an irregular five-sided block, glazed and recessed at street level, wrapped above in a white screen of
    diamond openings.
  * Zaniary towers C, B, A: three identical 24-storey white slabs with full-height dark glass strips.
Each building stands on the highest ground under its own outline; walls run below the lowest ground. No lettering.
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot, asin

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'ster_tower'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/ster_tower.json'))
_TR = SITE['terrain']
_REF = {o['osm']: [tuple(p) for p in o['blender'][:-1]] for o in SITE['refOutlines']}
TOWER, PODIUM = _REF['rel/14225794'], _REF['rel/14225793']
ZANIARY = (_REF['way/1075145323'], _REF['way/1075145324'], _REF['way/1075145325'])

TC = (sum(p[0] for p in TOWER) / 4, sum(p[1] for p in TOWER) / 4)     # centre of the shaft
ROT = degrees(atan2(TOWER[1][1] - TOWER[2][1], TOWER[1][0] - TOWER[2][0]))   # long axis (u) of the shaft, about -6 deg
HU, HV = 19.9, 16.5                # half size of the shaft at its bay faces (39.8 x 33.1 m, OSM)
BU, BV = 11.0, 6.6                 # half width of the bays on the long (N / S) and short (E / W) faces
REC, HEADREC = 2.0, 3.5            # how far the corner blocks and the head stand back from the bay faces
H_POD, H_CORNER, H_SHAFT, H_APEX, H_TIP = 20.0, 128.0, 147.0, 168.0, 180.0
FL = (H_SHAFT - H_POD) / 40.0      # 40 floors above the podium (46 above ground in all)
H_Z, FL_Z = 80.0, 80.0 / 24        # Zaniary towers: 24 levels

PAL = {
    'White': dict(colour='#e6e9ea', jitter=0.02, noise=0.03),
    'WhiteShade': dict(colour='#cfd3d4', jitter=0.02),
    'GlassE1': dict(colour='#3e4a52', jitter=0.07),
    'GlassBronze': dict(colour='#7d6b55', jitter=0.10, metal=0.3, rough=0.35),
    'GlassHead': dict(colour='#3d484f', jitter=0.05),
    'GlassShop': dict(colour='#2b353b', jitter=0.04),
    'Void': dict(colour='#22272a'),
    'Lattice': dict(colour='#e4e6e2', jitter=0.02),
    'Roof': dict(colour='#9a9c9a', jitter=0.03),
    'Plant': dict(colour='#8c9092', rough=0.6, jitter=0.05),
    'Mast': dict(colour='#dfe2e3', rough=0.4),
    'ZWhite': dict(colour='#dcdcd8', jitter=0.025, noise=0.03),
    'GlassStrip': dict(colour='#2f3a44', jitter=0.05),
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


def datum(poly):
    """(floor level on top of the highest ground under an outline, foot of the walls below the lowest)."""
    cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    zs = [terrain(*p) for p in poly] + [terrain(cx, cy)] + [terrain((p[0] + cx) / 2, (p[1] + cy) / 2) for p in poly]
    return max(zs) + 0.05, min(zs) - 1.5


# ------------------------------------------------------------------------------------------------- podium

def podium(b, c, z0, zb, lod=False):
    P = ccw(PODIUM)
    inner = offset_closed(P, -1.5)
    zs, zt = z0 + 5.0, z0 + H_POD
    n = len(P)
    for i in range(n):
        a, e, ia, ie = P[i], P[(i + 1) % n], inner[i], inner[(i + 1) % n]
        L = hypot(e[0] - a[0], e[1] - a[1])
        # recessed glazed ground floor and the soffit of the box above it
        b.add([(ia[0], ia[1], zb), (ie[0], ie[1], zb), (ie[0], ie[1], zs), (ia[0], ia[1], zs)], [(0, 1, 2, 3)], 'GlassShop')
        b.add([(a[0], a[1], zs), (e[0], e[1], zs), (ie[0], ie[1], zs), (ia[0], ia[1], zs)], [(3, 2, 1, 0)], 'WhiteShade')
        with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
            b.rect((0, 0, zs), (L, 0, 0), (0, 0, zt - zs), 'Lattice')
            if lod:
                b.fill(rect_poly(L / 2, zs + 1.0, L - 2.0, zt - zs - 2.0), -0.03, 'Void')
                continue
            # the screen: staggered diamond openings, 2.0 x 1.6 m in 0.4 m white frames
            mx, mz = 2.4, 2.0
            rows = int((zt - zs - 1.2) / (mz / 2))
            for r in range(rows):
                zc = zs + 1.4 + r * mz / 2
                if zc + 0.8 > zt - 0.5:
                    break
                k = 0
                x = 1.6 + (mx / 2 if r % 2 else 0.0)
                while x < L - 1.6:
                    b.add([(x - 1.0, -0.03, zc), (x, -0.03, zc - 0.8), (x + 1.0, -0.03, zc), (x, -0.03, zc + 0.8)], [(0, 1, 2, 3)], 'Void',
                          jitter=False)
                    x += mx
                    k += 1
            # slim white piers between the shopfronts
            for k in range(1, int(L / 8.0)):
                xx = L * k / int(L / 8.0)
                b.box(xx - 0.25, 1.2, zb, xx + 0.25, 1.7, zs, 'White', bottom=False)
    b.cap(P, zt, 'Roof')
    if not lod:
        for i in range(n):
            a, e = P[i], P[(i + 1) % n]
            L = hypot(e[0] - a[0], e[1] - a[1])
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
                b.box(0, 0, zt, L, 0.3, zt + 1.0, 'Lattice', bottom=False)
    if c is not None:
        c.prism(inner, zb, zs, None)
        c.prism(P, zs, zt, None, bottom=True)


# -------------------------------------------------------------------------------------------------- E1 shaft

def bay_face(b, hw, cols, za, zt, lod, glass='GlassE1'):
    """A framed bay in its face frame (x along the face, the face looks towards -y): white edge piers and mullions,
    a white slab edge at every floor, glass between (the loggia grid of the long faces; bronze glass on the short ones)."""
    b.rect((-hw, 0, za), (2 * hw, 0, 0), (0, 0, zt - za), 'White')
    edge, pier = 1.0, 0.55
    w = (2 * hw - 2 * edge - pier * (cols - 1)) / cols
    nf = int(round((zt - za) / FL))
    slab = 0.55 if glass == 'GlassE1' else 0.3
    for k in range(cols):
        xa = -hw + edge + k * (w + pier)
        if lod:
            b.add([(xa, -0.03, za + 0.6), (xa + w, -0.03, za + 0.6), (xa + w, -0.03, zt - 0.6), (xa, -0.03, zt - 0.6)], [(0, 1, 2, 3)], glass)
            continue
        for f in range(nf):
            z = za + f * FL
            b.add([(xa, -0.03, z + slab), (xa + w, -0.03, z + slab), (xa + w, -0.03, z + FL), (xa, -0.03, z + FL)], [(0, 1, 2, 3)], glass)


def shaft(b, c, z0, lod=False):
    za, zc, zt = z0 + H_POD, z0 + H_CORNER, z0 + H_SHAFT
    # long faces (S to the road, N): the white loggia grid; short faces (E, W): a bay of bronze glass between white piers
    faces = ((T(0, -HV, 0), BU, HU - REC, 8, 'GlassE1'), (T(0, HV, 0) @ RZ(180), BU, HU - REC, 7, 'GlassE1'),
             (T(HU, 0, 0) @ RZ(90), BV, HV - REC, 3, 'GlassBronze'), (T(-HU, 0, 0) @ RZ(-90), BV, HV - REC, 3, 'GlassBronze'))
    for M, hw, xc, cols, glass in faces:
        xh = xc + REC - HEADREC                                  # half length of the head on this face
        with b.at(M):
            bay_face(b, hw, cols, za, zt, lod, glass)
            for s in (1, -1):
                # the bay's side: 2 m deep beside the corner block, 3.5 m deep above it
                v = [(s * hw, 0, za), (s * hw, REC, za), (s * hw, REC, zc), (s * hw, HEADREC, zc), (s * hw, HEADREC, zt), (s * hw, 0, zt)]
                b.add(v if s > 0 else v[::-1], [(0, 1, 2, 3, 4, 5)], 'White', tint=0.93)
                # corner block: bronze glass, a floor to each cell, white pier on its outer corner
                x0, x1 = sorted((s * hw, s * xc))
                b.rect((x0, REC, za), (x1 - x0, 0, 0), (0, 0, zc - za), 'GlassBronze', None if lod else (None, FL))
                b.box(s * xc - 0.45, REC - 0.25, za, s * xc + 0.45, REC + 0.65, zc + 1.2, 'White', bottom=False)
                # head: darker glass between white corner piers, standing back above the corner blocks
                x0, x1 = sorted((s * hw, s * xh))
                b.rect((x0, HEADREC, zc), (x1 - x0, 0, 0), (0, 0, zt - zc), 'GlassHead', None if lod else (None, FL))
                b.box(s * xh - 0.5, HEADREC - 0.2, zc, s * xh + 0.5, HEADREC + 0.8, zt, 'White', bottom=False)
    # roofs of the four corner blocks, the top roof, the cornice
    for su in (1, -1):
        for sv in (1, -1):
            x0, x1 = sorted((su * BU, su * (HU - REC)))
            y0, y1 = sorted((sv * BV, sv * (HV - REC)))
            b.rect((x0, y0, zc), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'Roof')
    hu, hv = HU - HEADREC, HV - HEADREC
    for x0, y0, x1, y1 in ((-hu, -hv, hu, hv), (-BU, -HV, BU, HV), (-HU, -BV, HU, BV)):       # the roof keeps the stepped plan
        b.rect((x0, y0, zt), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'Roof')
    for x0, y0, x1, y1 in ((-hu - 0.5, -hv - 0.5, hu + 0.5, hv + 0.5), (-BU - 0.3, -HV - 0.3, BU + 0.3, HV + 0.3), (-HU - 0.3, -BV - 0.3, HU + 0.3, BV + 0.3)):
        b.box(x0, y0, zt - 0.7, x1, y1, zt + 1.3, 'White', bottom=False)
    if c is not None:
        c.box(-HU, -HV, za, HU, HV, zt, None, bottom=False)
    return hu, hv


def crown(b, z0, hu, hv, lod=False):
    """Open lantern: four broad white ribs rising from the corners of the head to a ring - a pointed arch over every
    face - and the mast."""
    zt, Hc, rt = z0 + H_SHAFT + 1.3, H_APEX - H_SHAFT - 1.3, 0.9
    seg = 4 if lod else 9
    starts = [(hu, hv), (-hu, hv), (-hu, -hv), (hu, -hv), (hu, 0.0), (-hu, 0.0), (0.0, hv), (0.0, -hv)]
    for sx, sy in starts:
        R = hypot(sx, sy)
        ux, uy = sx / R, sy / R
        rings = []
        for k in range(seg + 1):
            t = k / seg
            # a pointed arch seen from every side: the rib climbs almost straight, then leans in to the ring
            r, z = rt + (R - rt) * (1 - t ** 2.6), zt + Hc * t
            w = 3.6 - 1.7 * t                                      # across the rib (its broad face looks outwards)
            d = 1.7 - 0.7 * t                                      # radial depth: broad enough to read from across the city
            px, py = -uy, ux
            rings.append([(ux * (r + d / 2) + px * w / 2, uy * (r + d / 2) + py * w / 2, z), (ux * (r + d / 2) - px * w / 2, uy * (r + d / 2) - py * w / 2, z),
                          (ux * (r - d / 2) - px * w / 2, uy * (r - d / 2) - py * w / 2, z), (ux * (r - d / 2) + px * w / 2, uy * (r - d / 2) + py * w / 2, z)])
        b.loft([rg[::-1] for rg in rings], 'White', cap0=False, cap1=True)
    za = z0 + H_APEX
    b.cyl(0, 0, za - 1.2, 1.5, 1.6, 'White', seg=8)
    b.cyl(0, 0, za + 0.4, 0.5, 6.0, 'Mast', seg=6, r1=0.38, caps=False)
    b.cyl(0, 0, za + 6.4, 0.2, z0 + H_TIP - za - 6.4, 'Mast', seg=5, r1=0.07)
    if not lod:
        b.cyl(0, 0, za + 6.2, 0.6, 0.4, 'Mast', seg=6)
        b.cbox(-4.0, 3.0, z0 + H_SHAFT, 5.0, 4.0, 2.6, 'Plant')      # plant and the cleaning cradle under the arches
        b.cbox(5.0, -2.0, z0 + H_SHAFT, 3.0, 3.0, 2.0, 'Plant')


# ---------------------------------------------------------------------------------------------- Zaniary towers

def zaniary(b, c, ring, lod=False):
    P = ccw(ring)
    z0, zb = datum(P)
    zt = z0 + H_Z
    n = len(P)
    for i in range(n):
        a, e = P[i], P[(i + 1) % n]
        L = hypot(e[0] - a[0], e[1] - a[1])
        long_face = L > 30.0
        with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
            b.rect((0, 0, zb), (L, 0, 0), (0, 0, zt - zb), 'ZWhite', None if lod else (None, FL_Z * 4))
            # full-height dark strips: a wide one in the middle, narrow ones by the corners of the long faces
            strips = [(L / 2, 8.0 if long_face else 5.0)] + ([(2.6, 2.0), (L - 2.6, 2.0)] if long_face else [])
            for xc, w in strips:
                b.fill(rect_poly(xc, z0 + 7.0, w, zt - z0 - 8.2), -0.03, 'GlassStrip')
            b.fill(rect_poly(L / 2, z0 + 0.1, L - 2.0, 6.0), -0.03, 'GlassShop')
            if lod:
                continue
            # punched windows in the white fields between the strips
            fields = ((4.6, L / 2 - 5.0), (L / 2 + 5.0, L - 4.6)) if long_face else ((1.5, L / 2 - 3.2), (L / 2 + 3.2, L - 1.5))
            for xa, xb in fields:
                nw = max(1, int((xb - xa) / 3.2))
                for k in range(nw):
                    xm = xa + (xb - xa) * (k + 0.5) / nw
                    for f in range(2, 24):
                        b.fill(rect_poly(xm, z0 + f * FL_Z + 0.9, 1.5, 1.5), -0.03, 'GlassStrip')
    b.cap(P, zt, 'Roof')
    cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
    if not lod:
        for i in range(n):
            a, e = P[i], P[(i + 1) % n]
            L = hypot(e[0] - a[0], e[1] - a[1])
            with b.at(T(a[0], a[1], 0), RZ(degrees(atan2(e[1] - a[1], e[0] - a[0])))):
                b.box(0, 0, zt, L, 0.3, zt + 1.1, 'ZWhite', bottom=False)
        b.cbox(cx, cy, zt, 9.0, 6.0, 3.2, 'ZWhite')
        b.cbox(cx + 3.0, cy - 5.0, zt, 3.0, 2.2, 1.6, 'Plant')
    if c is not None:
        c.prism(P, zb, zt, None)
    return round(z0, 2)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    levels = {}
    for lod in (False, True):
        b = B(seed=9)
        cc = None if lod else c
        z0, zb = datum(PODIUM)
        podium(b, cc, z0, zb, lod)
        with b.at(T(TC[0], TC[1], 0), RZ(ROT)):
            if cc is not None:
                with cc.at(T(TC[0], TC[1], 0), RZ(ROT)):
                    hu, hv = shaft(b, cc, z0, lod)
            else:
                hu, hv = shaft(b, None, z0, lod)
            crown(b, z0, hu, hv, lod)
        levels = dict(e1=round(z0, 2), zaniary=[zaniary(b, cc, ring, lod) for ring in ZANIARY])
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
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(), floors=levels,
                origin='frame centre of the group sheet sites/ster_tower.json (world x -183.61, z 1665.94), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['The E1 Tower (180 m to the tip of the mast; shaft 147 m; podium 20 m) and the three 24-storey Zaniary towers in one '
                       'model. Hide the six baked roofs inside the group outline: the tower (1317 m2, drawn 180 m tall as a box), its podium '
                       '(3415 m2) and the three 887 m2 towers; clear the roof tanks and the trees inside the outlines. The 470 m2 two-storey '
                       'shop block between the Zaniary towers stays baked.',
                       'Every building stands on top of the highest ground under its own outline (floor levels in `floors`); walls run 1.5 m '
                       'below the lowest. The podium street floor is recessed 1.5 m behind the screen box (its glass is in the collider).',
                       'Very tall: give it the longest LOD range of all landmarks - it should be seen from the Citadel (1.9 km).',
                       'The sheet reports a 4 m service road 7.7 m inside the group outline: check nothing of the model stands on it. The '
                       'covered footbridge over the 60 Meter Road in front of the podium is not modelled (its stairs would stand on the '
                       'baked sidewalks).',
                       'No lettering: the LED media facade, the shop signs and the tower name are left out. Neutral in-game name needed.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
