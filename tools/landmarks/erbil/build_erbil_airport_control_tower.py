"""Erbil International Airport, control tower — built in live Blender from refs/erbil-airport (photos 03, 08, 09).

groundY 0, absolute world heights, frame of sites/erbil_airport_control_tower.json (Blender X east, Y north).
An octagonal concrete shaft (42 m to the roof) carrying a flared octagonal cab with dark sloped glazing under a
wider white roof disc and a mast; a small two-storey block attached on the south. The baked service road loops
round the tower 13 m out and stays clear.
"""
import json
from math import sin, cos, pi, radians

import importlib
import elib
importlib.reload(elib)
from elib import *
import eplan
importlib.reload(eplan)

ID = 'erbil_airport_control_tower'
ROOT = '/Users/karoz/Documents/ErbilLandmarks'
SITE = json.load(open(ROOT + '/sites/erbil_airport_control_tower.json'))
_TR = SITE['terrain']
Z0 = _TR['inside']['max'] + 0.05
BASE = _TR['outline']['min'] - 1.5
SOUTH = -10.4                                     # south face of the low block: the loop road's edge is at y = -11.0

PAL = {
    'Concrete': dict(colour='#c9c5b8', jitter=0.03, noise=0.04),
    'ConcreteDark': dict(colour='#a9a59a', jitter=0.03),
    'GlassCab': dict(colour='#26323a', jitter=0.05),
    'GlassWin': dict(colour='#3a4a55'),
    'RoofCab': dict(colour='#c3bca8', jitter=0.02),
    'Steel': dict(colour='#d9dadb', rough=0.4),
    'Lamp': dict(colour='#ff5a4a', emit=1.5),
}


def octa(r, z, rot=22.5):
    return [(r * cos(radians(rot + 45 * k)), r * sin(radians(rot + 45 * k)), z) for k in range(8)]


def build_all(b, c, lod=False):
    # shaft: octagon 6.4 m across, slit windows up one face, flaring under the cab
    rings = [octa(3.3, BASE), octa(3.3, Z0 + 30.0), octa(5.0, Z0 + 33.0)]
    b.loft(rings, 'Concrete', sharp=(0, 1, 2))
    if not lod:
        for k in range(8):
            b.fill(rect_poly(0.0, Z0 + 3.0 + 3.3 * k, 0.6, 1.8), -3.08, 'GlassWin')
    # cab: walkway ring, outward-leaning dark glazing, white roof disc wider than the glass, mast and light
    b.loft([octa(5.6, Z0 + 33.0), octa(5.6, Z0 + 34.2)], 'ConcreteDark', cap0=True, sharp=(0, 1))
    b.loft([octa(5.2, Z0 + 34.2), octa(6.6, Z0 + 37.6)], 'GlassCab', sharp=(0, 1))
    b.loft([octa(7.6, Z0 + 37.6), octa(7.6, Z0 + 38.3), octa(5.5, Z0 + 39.0)], 'RoofCab', cap0=True, cap1=True, sharp=(0, 1, 2))
    if not lod:
        for k in range(8):
            a = radians(22.5 + 45 * k)
            b.bar((5.2 * cos(a), 5.2 * sin(a), Z0 + 34.2), (6.6 * cos(a), 6.6 * sin(a), Z0 + 37.6), 0.14, 'Steel')
        r = octa(5.75, Z0 + 35.2)
        for p, q in zip(r, r[1:] + r[:1]):
            b.bar(p, q, 0.06, 'Steel')
    b.cyl(0, 0, Z0 + 39.0, 0.18, 3.6, 'Steel', seg=6)
    b.cbox(0, 0, Z0 + 42.6, 0.3, 0.3, 0.3, 'Lamp')
    b.cbox(2.4, 1.5, Z0 + 39.0, 1.6, 1.2, 0.9, 'ConcreteDark')
    # small two-storey block on the south side
    b.box(-6.0, SOUTH, BASE, 6.0, -2.9, Z0 + 7.4, 'Concrete', grid=None if lod else (3.0, 3.7))
    if not lod:
        for k in range(4):
            for f in range(2):
                b.fill(rect_poly(-4.5 + 3.0 * k, Z0 + 1.1 + 3.6 * f, 1.8, 1.6), SOUTH - 0.04, 'GlassWin')
        b.fill(rect_poly(0.0, Z0 + 0.05, 1.6, 2.3), SOUTH - 0.05, 'ConcreteDark')
    if c is not None:
        c.cyl(0, 0, BASE, 3.4, Z0 + 33.0 - BASE, None, seg=8)
        c.box(-6.0, SOUTH, BASE, 6.0, -2.9, Z0 + 7.4, None, bottom=False)


def build(ao=True):
    reset()
    palette(PAL)
    out = []
    c = B()
    for lod in (False, True):
        b = B(seed=2)
        build_all(b, None if lod else c, lod)
        o = b.emit(ID + ('_lod' if lod else ''), 'ExportLOD' if lod else 'Export')
        if ao:
            bake_ao(o, dist=5.0, rays=10, strength=0.45)
        out.append((o, b.tris()))
    lc = collection_named('ExportLOD')
    lc.hide_viewport = True
    lc.hide_render = True
    col = c.emit('Collider', 'Collider')
    col.hide_render = True
    col.hide_set(True)
    info = dict(id=ID, groundY=0, tris=out[0][1], lod_tris=out[1][1], collider_tris=c.tris(),
                origin='frame centre of sites/erbil_airport_control_tower.json (world x -4865.07, z -5692.37), heading 180, absolute world heights',
                collections={'model': 'Export', 'lod': 'ExportLOD', 'collider': 'Collider'},
                notes=['Hide the baked 183 m2 roof. Shaft 6.6 m across, cab roof 39 m, mast tip 42.9 m above the floor %.2f (on top of the '
                       'highest ground there).' % Z0,
                       'rev 2: the small block on the south now ends at Blender y = -10.4, 0.6 m clear of the loop road (edge at y = -11.0). '
                       'Long LOD range (it should be seen from the terminal, 820 m south).'])
    eplan.add_site(ID, SITE, info)          # surveyed fences, kerbs, paving, car parks, trees: sites/<id>.plan.json
    print(info)
    return out[0][0], info
