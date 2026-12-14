"""Shared Blender helpers for scripted landmarks (build_*.py), exported by export_landmark.py (ADR-037).

Axes: Blender X east, Y north, Z up, origin on the ground at the footprint centre (the game's `orientedFrame`),
so assets are placed with heading 180. Colours are linear base colours; the per-face `Tint` attribute jitters
them so stone and brick read as blocks and courses through the game's vertex colours.
"""
import json
import math
import os
import random

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


def load_frame():
    """Footprint, holes and the oriented-frame centre printed by the frame helper for this landmark."""
    return json.loads(os.environ.get('LANDMARK_FRAME_JSON') or open(os.environ['LANDMARK_FRAME']).read())


def ring(points, frame):
    """Blender XY for a footprint ring (game x east, z south) around the frame centre."""
    cx, cz = frame['frame']['cx'], frame['frame']['cz']
    return [(x - cx, -(z - cz)) for x, z in points]


def signed_area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, list(pts[1:]) + [pts[0]])) / 2


def ccw(pts):
    return list(pts) if signed_area(pts) > 0 else list(pts)[::-1]


def scene_setup(name):
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    for cname in ('Export', 'Collider'):
        col = bpy.data.collections.get(cname)
        if col:
            for ob in list(col.objects):
                bpy.data.objects.remove(ob, do_unlink=True)
        else:
            col = bpy.data.collections.new(cname)
        if col.name not in scene.collection.children:
            scene.collection.children.link(col)
    return scene


class Builder:
    """Collects faces with a material and a per-face tint."""

    def __init__(self, colours, jitter, seed, rough=None):
        self.bm = bmesh.new()
        self.colours = colours
        self.names = list(colours)
        self.jitter = jitter
        self.rough = rough or {}
        self.rng = random.Random(seed)
        self.tint = self.bm.faces.layers.float_color.new('Tint')

    def face(self, pts, mat, tint=None):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.material_index = self.names.index(mat)
        j = self.jitter.get(mat, 0) if tint is None else tint
        k = 1 + self.rng.uniform(-j, j)
        f[self.tint] = (k, k, k, 1)
        return f

    def cap(self, rings, z, mat, up=True):
        """Horizontal polygon (first ring outer, the rest holes) at height z."""
        vs = [[Vector((x, y, 0)) for x, y in r] for r in rings]
        flat = [v for r in vs for v in r]
        for tri in tessellate_polygon(vs):
            pts = [(flat[i].x, flat[i].y, z) for i in tri]
            if (signed_area([p[:2] for p in pts]) > 0) != up:
                pts = pts[::-1]
            self.face(pts, mat)

    def lathe(self, cx, cy, profile, mat, segs=24, z0=0.0, rot=0.0, caps=True):
        """Surface of revolution: profile [(radius, z), ...] from bottom to top around (cx, cy)."""
        ang = [rot + 2 * math.pi * i / segs for i in range(segs)]
        rings = [[(cx + r * math.cos(a), cy + r * math.sin(a), z0 + z) for a in ang] for r, z in profile]
        for lo, hi in zip(rings, rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                quad = [lo[i], lo[j], hi[j], hi[i]]
                if lo[i] == lo[j]:
                    self.face([lo[i], hi[j], hi[i]], mat)
                elif hi[i] == hi[j]:
                    self.face([lo[i], lo[j], hi[i]], mat)
                else:
                    self.face(quad, mat)
        if caps and profile[-1][0] > 1e-4:
            self.face(rings[-1], mat)
        if caps and profile[0][0] > 1e-4:
            self.face(rings[0][::-1], mat)

    def prism(self, cx, cy, z0, z1, r, sides, mat, rot=0.0, top=True):
        self.lathe(cx, cy, [(r, z0), (r, z1)], mat, segs=sides, rot=rot, caps=top)

    def finish(self, name, collection, rough_default=0.85):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.001)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for n in self.names:
            mat = bpy.data.materials.get(n) or bpy.data.materials.new(n)
            mat.use_nodes = True
            p = next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
            p.inputs['Base Color'].default_value = (*self.colours[n], 1)
            p.inputs['Roughness'].default_value = self.rough.get(n, 0.2 if n.startswith('Glass') else rough_default)
            me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        return ob


class Edge:
    """A footprint edge seen from outside: u along it, v up, w out of the building."""

    def __init__(self, b, a, c):
        self.b, self.a, self.c = b, Vector(a), Vector(c)
        d = self.c - self.a
        self.len = d.length
        self.t = d / self.len
        self.n = Vector((self.t.y, -self.t.x))  # right-hand side: outward for CCW rings, into CW holes

    def p(self, u, v, w):
        q = self.a + self.t * u + self.n * w
        return (q.x, q.y, v)

    def heading(self):
        return math.degrees(math.atan2(self.n.x, self.n.y)) % 360

    def wall(self, u0, u1, v0, v1, w, mat, course=None, facing=1, cols=1, tint=None):
        if u1 - u0 < 1e-3 or v1 - v0 < 1e-3:
            return
        rows = max(1, round((v1 - v0) / course)) if course else 1
        for i in range(rows):
            va, vb = v0 + (v1 - v0) * i / rows, v0 + (v1 - v0) * (i + 1) / rows
            for j in range(cols):
                ua, ub = u0 + (u1 - u0) * j / cols, u0 + (u1 - u0) * (j + 1) / cols
                pts = [self.p(ua, va, w), self.p(ub, va, w), self.p(ub, vb, w), self.p(ua, vb, w)]
                self.b.face(pts if facing > 0 else pts[::-1], mat, tint)

    def side(self, u, v0, v1, w0, w1, mat, facing):
        pts = [self.p(u, v0, w0), self.p(u, v0, w1), self.p(u, v1, w1), self.p(u, v1, w0)]
        self.b.face(pts if facing < 0 else pts[::-1], mat)

    def flat(self, u0, u1, v, w0, w1, mat, up=True):
        pts = [self.p(u0, v, w0), self.p(u1, v, w0), self.p(u1, v, w1), self.p(u0, v, w1)]
        self.b.face(pts[::-1] if up == (w1 > w0) else pts, mat)

    def box(self, u0, u1, v0, v1, w0, w1, mat):
        self.wall(u0, u1, v0, v1, w1, mat)
        self.flat(u0, u1, v1, w0, w1, mat)
        self.flat(u0, u1, v0, w0, w1, mat, up=False)
        self.side(u0, v0, v1, w0, w1, mat, -1)
        self.side(u1, v0, v1, w0, w1, mat, 1)

    @staticmethod
    def arch(a, b, spring, shape, steps=10):
        """Points of an arch from (a, spring) over to (b, spring): 'round' or 'pointed' (two-centred)."""
        r = (b - a) / 2
        uc = (a + b) / 2
        if shape == 'round':
            return [(uc - r * math.cos(math.pi * k / steps), spring + r * math.sin(math.pi * k / steps)) for k in range(steps + 1)]
        # two-centred pointed arch: each half is an arc of radius 1.4·r centred inside the opposite jamb
        R = 1.4 * r
        pts = []
        half = steps // 2
        top = math.acos((R - r) / R)
        for k in range(half + 1):
            t = math.pi - (math.pi - top) * k / half
            pts.append((a + R + R * math.cos(t), spring + R * math.sin(t)))
        for k in range(half - 1, -1, -1):
            u, v = pts[k]
            pts.append((a + b - u, v))
        return pts

    def opening(self, u0, u1, v0, v1, a, b, sill, spring, shape, wall_mat, reveal, reveal_mat, back_mat, back_depth=None):
        """Wall bay [u0,u1]x[v0,v1] with an arched (or square, shape=None) hole [a,b] from sill to spring+arch."""
        self.wall(u0, a, v0, v1, 0, wall_mat)
        self.wall(b, u1, v0, v1, 0, wall_mat)
        self.wall(a, b, v0, sill, 0, wall_mat)
        curve = self.arch(a, b, spring, shape) if shape else [(a, spring), (b, spring)]
        for (ua, va), (ub, vb) in zip(curve, curve[1:]):
            self.b.face([self.p(ua, va, 0), self.p(ub, vb, 0), self.p(ub, v1, 0), self.p(ua, v1, 0)], wall_mat)
            self.b.face([self.p(ua, va, -reveal), self.p(ub, vb, -reveal), self.p(ub, vb, 0), self.p(ua, va, 0)], reveal_mat)
        self.side(a, sill, spring, 0, -reveal, reveal_mat, 1)
        self.side(b, sill, spring, 0, -reveal, reveal_mat, -1)
        self.flat(a, b, sill, 0, -reveal, reveal_mat)
        depth = back_depth if back_depth is not None else reveal
        top = max(v for _, v in curve)
        self.wall(a, b, sill, top, -depth, back_mat)
        if depth > reveal:
            self.flat(u0, u1, v1, -reveal, -depth, back_mat, up=False)
            self.side(a, sill, v1, -reveal, -depth, back_mat, 1)
            self.side(b, sill, v1, -reveal, -depth, back_mat, -1)
        return top


def collider(rings, z0, z1, name='Collider'):
    c = bmesh.new()
    for pts in rings:
        for a, d in zip(pts, list(pts[1:]) + [pts[0]]):
            vs = [c.verts.new(p) for p in ((*a, z0), (*d, z0), (*d, z1), (*a, z1))]
            c.faces.new(vs)
    me = bpy.data.meshes.new(name)
    c.to_mesh(me)
    c.free()
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections['Collider'].objects.link(ob)
    ob.hide_render = True
    ob.hide_set(True)
    return ob
