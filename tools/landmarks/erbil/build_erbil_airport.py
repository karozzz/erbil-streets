"""Erbil International Airport, passenger terminal — built in live Blender from refs/erbil-airport (22 photos + aerials).

Absolute world heights (groundY 0) in the frame of sites/erbil_airport.json (Blender X east, Y north).
The central hall (184 x 93 m) under seven white scalloped vaults that run east-west and oversail the kerb on
tree columns; glazed gables to the kerb and to the apron; the elevated departures deck over the baked kerb road;
two piers (49 x 133 m) with link blocks under curved roofs; six jet bridges on the apron side.
Two baked service roads run north-south under the hall: they keep their way through two drive-through tunnels.
No lettering (the sign band over the doors is left out).
"""
import json
from math import sin, cos, pi, radians, degrees, atan2, hypot

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'erbil_airport'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/erbil_airport.json'))
_TR = SITE['terrain']
Z0 = _TR['inside']['max'] + 0.05          # floor: on top of the highest ground under the terminal
BASE = _TR['inside']['min'] - 1.5
HX0, HX1, HY0, HY1 = -89.0, 94.5, -51.0, 42.5       # central hall
NV = 7
VW = (HY1 - HY0) / NV
VALLEY, CROWN = 17.5, 21.0
DECK = 6.5
TUNNELS = (-38.0, 28.0)                   # baked service roads under the hall
G = (6.0, 3.0)

PAL = {
    'Panel': dict(colour='#e3e4df', jitter=0.03),
    'PanelGrey': dict(colour='#b1b8ac', jitter=0.03),
    'Vault': dict(colour='#cfd2c6', jitter=0.02),
    'VaultUnder': dict(colour='#a9a59c'),
    'GlassAir': dict(colour='#7f97aa', jitter=0.07),
    'GlassDark': dict(colour='#2a2c30', jitter=0.04),
    'GlassSky': dict(colour='#8fb3c4'),
    'Steel': dict(colour='#ededea', rough=0.4),
    'Concrete': dict(colour='#b3ad9e', jitter=0.03, noise=0.04),
    'Shade': dict(colour='#3a3936', rough=0.9),
    'Rubber': dict(colour='#2b2b2b', rough=0.8),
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


def vault_z(y):
    """Roof height above the floor at north-south position y (seven shallow arcs)."""
    t = ((y - HY0) / VW) % 1.0
    return VALLEY + (CROWN - VALLEY) * (1 - (2 * t - 1) ** 2)


def hall(b, c, lod=False):
    zv = Z0 + VALLEY
    XE = HX1 + 16.0                                   # the vaults oversail the kerb
    n = 3 if lod else 8
    # roofs: top and soffit of every vault, fascias at both ends
    for k in range(NV):
        ys = [HY0 + VW * (k + j / n) for j in range(n + 1)]
        for ya, yb in zip(ys, ys[1:]):
            za, zb = Z0 + vault_z(ya + 1e-6), Z0 + vault_z(yb - 1e-6)
            b.add([(HX0 - 1.5, ya, za), (XE, ya, za), (XE, yb, zb), (HX0 - 1.5, yb, zb)], [(0, 1, 2, 3)], 'Vault')
            b.add([(HX0 - 1.5, ya, za - 0.5), (HX0 - 1.5, yb, zb - 0.5), (XE, yb, zb - 0.5), (XE, ya, za - 0.5)], [(0, 1, 2, 3)], 'VaultUnder')
            b.add([(XE, ya, za - 0.5), (XE, yb, zb - 0.5), (XE, yb, zb), (XE, ya, za)], [(0, 1, 2, 3)], 'Steel')
            b.add([(HX0 - 1.5, yb, zb - 0.5), (HX0 - 1.5, ya, za - 0.5), (HX0 - 1.5, ya, za), (HX0 - 1.5, yb, zb)], [(0, 1, 2, 3)], 'Steel')
        if not lod:
            b.box(HX0 + 6.0, HY0 + VW * (k + 0.5) - 0.7, Z0 + CROWN - 0.05, HX1 - 4.0, HY0 + VW * (k + 0.5) + 0.7, Z0 + CROWN + 0.25, 'GlassSky')
    for y, s in ((HY0, -1), (HY1, 1)):
        b.add([(HX0 - 1.5, y, zv - 0.5), (XE, y, zv - 0.5), (XE, y, zv), (HX0 - 1.5, y, zv)] if s < 0 else
              [(XE, y, zv - 0.5), (HX0 - 1.5, y, zv - 0.5), (HX0 - 1.5, y, zv), (XE, y, zv)], [(0, 1, 2, 3)], 'Steel')
    # long north and south walls: white panels over a glazed band, with the two drive-through portals
    for y, ang, x_org in ((HY0, 0, HX0), (HY1, 180, HX1)):
        with b.at(T(x_org, y, 0), RZ(ang)):
            L = HX1 - HX0
            ops = []
            for tx in TUNNELS:
                u = (tx - HX0) if ang == 0 else (HX1 - tx)
                ops.append((u, 7.5, 5.5 + Z0 - BASE, 0.0, 'rect'))
            if lod:
                b.rect((0, 0, BASE), (L, 0, 0), (0, 0, zv - BASE), 'Panel')
            else:
                b.wall(L, zv - BASE, 0.4, 'Panel', z0=BASE, grid=G, openings=ops)
                b.fill(rect_poly(L / 2, Z0 + 8.0, L - 24.0, 3.2), -0.04, 'GlassAir')
                for k in range(1, 4):
                    b.box(6.0, -0.12, Z0 + 11.5 + 1.6 * k, L - 6.0, 0.0, Z0 + 11.9 + 1.6 * k, 'PanelGrey')
    # gables: curtain wall with a scalloped head under every vault; east one stands above the departures deck
    for x, east in ((HX1, True), (HX0, False)):
        zb = Z0 + DECK if east else BASE
        cols = 2 if lod else 5
        for k in range(NV):
            for j in range(cols):
                ya, yb = HY0 + VW * (k + j / cols), HY0 + VW * (k + (j + 1) / cols)
                za, zb2 = Z0 + vault_z(ya + 1e-6) - 0.5, Z0 + vault_z(yb - 1e-6) - 0.5
                rows = [zb] + ([] if lod else [Z0 + DECK + 3.6 * i for i in range(1, 3)]) + [None]
                lo = zb
                for r in rows[1:]:
                    if r is None:
                        v = [(x, ya, lo), (x, yb, lo), (x, yb, zb2), (x, ya, za)]
                    else:
                        v = [(x, ya, lo), (x, yb, lo), (x, yb, r), (x, ya, r)]
                        lo = r
                    b.add(v if east else v[::-1], [(0, 1, 2, 3)], 'GlassAir')
            if not lod:
                yy = HY0 + VW * k
                b.box(x - 0.15, yy - 0.15, zb, x + 0.15, yy + 0.15, Z0 + VALLEY - 0.5, 'Steel', bottom=False)
    # arrivals level under the deck: dark glazing behind concrete columns
    b.add([(HX1, HY0, BASE), (HX1, HY1, BASE), (HX1, HY1, Z0 + DECK), (HX1, HY0, Z0 + DECK)], [(0, 1, 2, 3)], 'GlassDark')
    # tunnels for the baked service roads: side walls and ceiling
    for tx in TUNNELS:
        for s in (-1, 1):
            v = [(tx + s * 3.75, HY0, BASE), (tx + s * 3.75, HY1, BASE), (tx + s * 3.75, HY1, Z0 + 5.5), (tx + s * 3.75, HY0, Z0 + 5.5)]
            b.add(v if s < 0 else v[::-1], [(0, 1, 2, 3)], 'Concrete', tint=0.9, gid=-1)
        # the ceiling is lit concrete, kept out of the AO bake: baked, a 93 m tunnel goes black
        b.add([(tx - 3.75, HY0, Z0 + 5.5), (tx - 3.75, HY1, Z0 + 5.5), (tx + 3.75, HY1, Z0 + 5.5), (tx + 3.75, HY0, Z0 + 5.5)], [(0, 1, 2, 3)], 'Concrete',
              tint=0.72, gid=-1)
    if c is not None:
        xs = [HX0, TUNNELS[0] - 3.75, TUNNELS[0] + 3.75, TUNNELS[1] - 3.75, TUNNELS[1] + 3.75, HX1]
        for xa, xb in ((xs[0], xs[1]), (xs[2], xs[3]), (xs[4], xs[5])):
            c.box(xa, HY0, BASE, xb, HY1, zv, None, bottom=False)
        for tx in TUNNELS:
            c.box(tx - 3.75, HY0, Z0 + 5.5, tx + 3.75, HY1, zv, None)


def kerb(b, c, lod=False):
    """Elevated departures deck over the baked kerb road, railing, and the tree columns that carry the vault ends."""
    x0, x1 = HX1, HX1 + 21.5
    zd = Z0 + DECK
    b.box(x0, HY0 - 4.0, zd - 0.9, x1, HY1 + 4.0, zd, 'Concrete')
    ny = 4 if lod else 9
    for k in range(ny + 1):
        y = HY0 - 3.0 + (HY1 - HY0 + 6.0) * k / ny
        for x in (x0 + 1.0, x1 - 1.0):                          # clear of the carriageway and its sidewalks
            b.box(x - 0.45, y - 0.45, terrain(x, y) - 0.4, x + 0.45, y + 0.45, zd - 0.9, 'Concrete', bottom=False)
            if c is not None:
                c.box(x - 0.45, y - 0.45, BASE, x + 0.45, y + 0.45, zd - 0.9, None, bottom=False)
    if not lod:
        for (xa, ya, xb, yb) in ((x1, HY0 - 4.0, x1, HY1 + 4.0), (x0, HY0 - 4.0, x1, HY0 - 4.0), (x0, HY1 + 4.0, x1, HY1 + 4.0)):
            b.bar((xa, ya, zd + 1.05), (xb, yb, zd + 1.05), 0.08, 'Steel')
            b.bar((xa, ya, zd + 0.55), (xb, yb, zd + 0.55), 0.05, 'Steel')
            b.add([(xa, ya, zd), (xb, yb, zd), (xb, yb, zd + 0.4), (xa, ya, zd + 0.4)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'Concrete')
    # tree columns: a tapered trunk on the deck splitting into four raking struts to the vault valleys
    for k in (0, 1, 3, 5, 7):
        y = HY0 + VW * k
        x = HX1 + 9.5
        b.cyl(x, y, zd, 0.55, 4.6, 'Steel', seg=6 if lod else 10, r1=0.38, caps=False)
        for dx in (-7.0, 6.0):
            for dy in (-VW * 0.5, VW * 0.5):
                yy = min(max(y + dy, HY0 + 0.2), HY1 - 0.2)
                b.bar((x, y, zd + 4.4), (x + dx, yy, Z0 + vault_z(yy) - 0.6), 0.32 if not lod else 0.4, 'Steel')
        if c is not None:
            c.cbox(x, y, zd, 1.2, 1.2, 4.6, None)
    if c is not None:
        c.box(x0, HY0 - 4.0, zd - 0.9, x1, HY1 + 4.0, zd, None)


PIER_X0, PIER_X1 = -85.0, -35.5      # west (apron) and east face of both piers, from the 2025 orthophoto (they were -87 / -38)


def pier(b, c, y0, y1, lod=False):
    """Pier: metal panels and glass bands, gate lounge glazing to the apron, flat roof with a ridge rooflight."""
    x0, x1, h = PIER_X0, PIER_X1, 15.0
    zt = Z0 + h
    g = None if lod else G
    b.rect((x0, y1, BASE), (0, y0 - y1, 0), (0, 0, zt - BASE), 'Panel', g)             # west (apron)
    b.rect((x1, y0, BASE), (0, y1 - y0, 0), (0, 0, zt - BASE), 'Panel', g)             # east
    b.rect((x0, y0, BASE), (x1 - x0, 0, 0), (0, 0, zt - BASE), 'PanelGrey', g)         # south
    b.rect((x1, y1, BASE), (x0 - x1, 0, 0), (0, 0, zt - BASE), 'PanelGrey', g)         # north
    b.rect((x0, y0, zt), (x1 - x0, 0, 0), (0, y1 - y0, 0), 'PanelGrey')
    with b.at(T(x0, y1, 0), RZ(-90)):
        L = y1 - y0
        b.fill(rect_poly(L / 2, Z0 + 6.0, L - 6.0, 5.2), -0.04, 'GlassAir')
        b.fill(rect_poly(L / 2, Z0 + 0.3, L - 10.0, 3.4), -0.04, 'GlassDark')
        if not lod:
            for k in range(1, int(L / 6.0)):
                b.box(3.0 + (L - 6.0) * k / int(L / 6.0) - 0.06, -0.1, Z0 + 6.0, 3.0 + (L - 6.0) * k / int(L / 6.0) + 0.06, -0.04, Z0 + 11.2, 'Steel', bottom=False)
    with b.at(T(x1, y0, 0), RZ(90)):
        L = y1 - y0
        for zz in (Z0 + 3.0, Z0 + 8.4):
            b.fill(rect_poly(L / 2, zz, L - 8.0, 1.8), -0.04, 'GlassAir')
    if not lod:
        b.box((x0 + x1) / 2 - 1.2, y0 + 5.0, zt, (x0 + x1) / 2 + 1.2, y1 - 5.0, zt + 0.5, 'GlassSky')
    if c is not None:
        c.box(x0, y0, BASE, x1, y1, zt, None, bottom=False)


def link(b, c, y0, y1, lod=False):
    """Link block between the hall and a pier, under a segmental curved roof that bulges towards the apron."""
    x0, x1, h = -94.0, -45.0, 10.5
    n = 3 if lod else 8
    ys = [y0 + (y1 - y0) * k / n for k in range(n + 1)]
    zs = [Z0 + h + 2.2 * (1 - (2 * k / n - 1) ** 2) for k in range(n + 1)]
    for (ya, za), (yb, zb) in zip(zip(ys, zs), zip(ys[1:], zs[1:])):
        b.add([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], [(0, 1, 2, 3)], 'Vault')
        b.add([(x0, yb, BASE), (x0, ya, BASE), (x0, ya, za), (x0, yb, zb)], [(0, 1, 2, 3)], 'GlassAir' if not lod else 'Panel')
        b.add([(x1, ya, BASE), (x1, yb, BASE), (x1, yb, zb), (x1, ya, za)], [(0, 1, 2, 3)], 'Panel')
    # a baked service road ends at the east wall of the south link (y = -71): it gets a roller door to end at
    if y0 < -71.2 < y1:
        with b.at(T(x1, -71.2 - 3.6, 0), RZ(90)):
            b.fill(rect_poly(3.6, terrain(x1 + 1.0, -71.2) + 0.02, 7.2, 4.8), -0.05, 'GlassDark')
    if c is not None:
        c.box(x0, y0, BASE, x1, y1, Z0 + h, None, bottom=False)


_OBS = eplan.site_obstacles(SITE)


def jet_bridge(b, c, y, s, lod=False):
    """Fixed glazed link from the pier to a rotunda, then the telescopic tunnel straight out west to the stand."""
    zf = Z0 + 5.2
    b.box(-97.0, y - 1.5, zf, PIER_X0, y + 1.5, zf + 3.0, 'GlassAir')
    rx = -99.0
    b.cyl(rx, y, zf - 0.2, 2.7, 3.4, 'Panel', seg=8 if lod else 14)
    # the game bakes each jet bridge as a footway on the ground along its axis: the rotunda stands on a pair of columns
    # either side of it, and the wheeled leg further out straddles it too
    for sy in (-1.9, 1.9):
        b.cyl(rx, y + sy, terrain(rx, y + sy) - 0.3, 0.36, zf - 0.2 - terrain(rx, y + sy) + 0.3, 'Concrete', seg=6, caps=False)
    ex, ey = -128.0, y                                   # the real tunnels all run square to the pier
    L = hypot(ex - rx, ey - y)
    with b.at(T(rx, y, 0), RZ(degrees(atan2(ey - y, ex - rx)))):
        b.add([(2.4, -1.4, zf), (L, -1.4, zf - 1.0), (L, 1.4, zf - 1.0), (2.4, 1.4, zf)], [(3, 2, 1, 0)], 'Panel')
        b.add([(2.4, -1.4, zf + 2.8), (L, -1.4, zf + 1.8), (L, 1.4, zf + 1.8), (2.4, 1.4, zf + 2.8)], [(0, 1, 2, 3)], 'Panel')
        for sy in (-1.4, 1.4):
            v = [(2.4, sy, zf), (L, sy, zf - 1.0), (L, sy, zf + 1.8), (2.4, sy, zf + 2.8)]
            b.add(v if sy < 0 else v[::-1], [(0, 1, 2, 3)], 'Panel')
            if not lod:
                w = [(4.0, sy * 1.02, zf + 1.0), (L - 3.0, sy * 1.02, zf + 0.1), (L - 3.0, sy * 1.02, zf + 1.2), (4.0, sy * 1.02, zf + 2.1)]
                b.add(w if sy < 0 else w[::-1], [(0, 1, 2, 3)], 'GlassDark')
        b.box(L - 0.2, -1.7, zf - 1.3, L + 2.2, 1.7, zf + 2.1, 'Rubber')
        gz = terrain(ex, ey)
        b.box(L * 0.86 - 0.25, -1.9, gz - 0.2, L * 0.86 + 0.25, -1.5, zf - 0.6, 'Steel', bottom=False)
        b.box(L * 0.86 - 0.25, 1.5, gz - 0.2, L * 0.86 + 0.25, 1.9, zf - 0.6, 'Steel', bottom=False)
        for sy in (-1.7, 1.7):
            b.box(L * 0.86 - 1.0, sy - 0.4, gz - 0.2, L * 0.86 + 1.0, sy + 0.4, gz + 0.9, 'Rubber')
    if c is not None:
        for sy in (-1.9, 1.9):
            c.cyl(rx, y + sy, BASE, 0.5, zf + 3.2 - BASE, None, seg=6)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=6)
        cc = None if lod else c
        hall(b, cc, lod)
        kerb(b, cc, lod)
        pier(b, cc, 76.0, 209.5, lod)
        pier(b, cc, -209.0, -76.5, lod)
        link(b, cc, 43.5, 76.0, lod)
        link(b, cc, -76.5, -51.5, lod)
        # positions along the piers measured on the 2025 orthophoto (N3, N2, N1, S1, S2, S3)
        for y, s in ((199.0, 1), (137.5, 1), (80.5, -1), (-84.5, 1), (-144.5, -1), (-204.5, -1)):
            jet_bridge(b, cc, y, s, lod)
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
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/erbil_airport.json (world x -4826.36, z -4872.93), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['rev 2 (orthophoto check): piers at x %.1f..%.1f; the six jet bridges stand at y 199 / 137.5 / 80.5 / -84.5 / -144.5 / '
                       '-204.5 and run straight west, each on a wheeled leg near its cab; tunnel walls and ceilings are lit concrete.' % (PIER_X0, PIER_X1),
                       'Hide the baked terminal roof (32181 m2) and clear its props. Floor %.2f = on top of the highest ground under the terminal; '
                       'all walls run down to %.1f.' % (Z0, BASE),
                       'Two baked service roads run north-south under the hall at Blender x = -38 and x = 28: they pass through 7.5 x 5.5 m '
                       'drive-through tunnels (portals in the north and south walls) - drive both.',
                       'The elevated departures deck (Blender x 94.5..116, y -55..46.5, top %.1f) spans the baked kerb road at x = 105; its '
                       'columns stand at x = 95.5 and 115 - check they are off the carriageway and sidewalks. The deck has no ramps (scenery).'
                       % (Z0 + DECK),
                       'Six jet bridges reach west to Blender x = -130; a baked airside service road at x = -105 passes under their tunnels '
                       '(4 m clear) - the rotunda columns stand at x = -99.',
                       'No lettering (the sign band over the doors is left out). The control tower is a separate model, erbil_airport_control_tower.'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
