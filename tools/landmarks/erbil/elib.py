"""Geometry helpers for building Erbil landmarks in live Blender (run through the Blender MCP).

Everything is accumulated in a `B` builder as plain vertex/face lists (fast, no bpy.ops),
then emitted as one mesh with one slot per material. Conventions (game contract, see
pipeline-contract.md):
  * metres, X east, Y north, Z up, world-aligned (game heading 180), origin = footprint
    frame centre at groundY.
  * a facade's local frame is x = along the wall (left -> right seen from outside), z = up,
    outside normal = -Y. Place facades with `with b.at(T(...), RZ(...))`.
  * every primitive is wound so normals point outward; mirrored transforms flip winding.
  * the exporter reads per material: Base Color socket value, Roughness, Emission Strength,
    a name starting with `Glass`; and per face the FLOAT_COLOR attribute `Tint` (multiplies
    the base colour). Tint = explicit tint x per-cell jitter x low-frequency noise x baked AO.
  * meshes go in the `Export` collection, collision shells in `Collider`.
"""
import bpy
import bmesh
import math
import random
from math import sin, cos, pi, radians, degrees, sqrt, atan2, hypot, floor, ceil
from mathutils import Matrix, Vector
from mathutils import noise as _noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

# ----------------------------------------------------------------------------- transforms

def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def RZ(deg):
    return Matrix.Rotation(radians(deg), 4, 'Z')


def RX(deg):
    return Matrix.Rotation(radians(deg), 4, 'X')


def RY(deg):
    return Matrix.Rotation(radians(deg), 4, 'Y')


def S(x=1.0, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal((x, y, z, 1.0))


# ------------------------------------------------------------------------------ materials

MATS = {}
JIT = {}    # per-material random tint amplitude (per face / per masonry cell)
NOISE = {}  # per-material low-frequency tint amplitude (weathering patches)


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mat(key, colour, rough=0.85, metal=0.0, emit=0.0, jitter=0.0, noise=0.0, **props):
    """Create/update a Principled material. `colour` is an sRGB hex string. Glass materials
    must be named `Glass...`. The Tint attribute is multiplied in for the viewport only: the
    exporter reads the unlinked Base Color value. Extra kwargs become custom properties
    (e.g. detail='brick') for the game exporter."""
    m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    if m.node_tree is None:
        m.use_nodes = True
    m.use_backface_culling = True          # the game renders front faces only: previews must show the same holes
    nt = m.node_tree
    r, g, b = (srgb_to_lin(c) for c in hex_rgb(colour))
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (r, g, b, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18 if key.startswith('Glass') else rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Emission Color'].default_value = (r, g, b, 1.0)
    bsdf.inputs['Emission Strength'].default_value = emit
    if not any(n.type == 'ATTRIBUTE' for n in nt.nodes):
        att = nt.nodes.new('ShaderNodeAttribute')
        att.attribute_name = 'Tint'
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(att.outputs['Color'], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mix = next(n for n in nt.nodes if n.type == 'MIX')
    mix.inputs[7].default_value = (r, g, b, 1.0)
    m.diffuse_color = (r, g, b, 1.0)
    m.roughness = rough
    m.metallic = metal
    for k, v in props.items():
        m[k] = v
    MATS[key] = m
    JIT[key] = jitter
    NOISE[key] = noise
    return m


def palette(d):
    """d = {key: hex | (hex, rough) | dict(colour=..., rough=..., jitter=..., ...)}"""
    for k, v in d.items():
        if isinstance(v, str):
            mat(k, v)
        elif isinstance(v, dict):
            mat(k, **v)
        else:
            mat(k, *v)


# ------------------------------------------------------------------------- 2D curve tools

def area2(poly):
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return a * 0.5


def ccw(poly):
    return list(poly) if area2(poly) >= 0 else list(poly)[::-1]


def arch_curve(w, rise, n=8, kind='pointed', r1=0.25, alpha=55.0):
    """Points of an arch intrados from the right springing (w/2, 0) over the apex (0, rise)
    to the left springing (-w/2, 0). kinds: round, segmental, pointed (two-centred),
    four (four-centred / Persian: r1 = haunch radius as a fraction of w, alpha = haunch sweep)."""
    hw = w / 2.0
    right = []
    if kind == 'round':
        for i in range(n + 1):
            t = (pi / 2) * i / n
            right.append((hw * cos(t), rise * sin(t)))
    elif kind == 'segmental':
        R = (hw * hw + rise * rise) / (2 * rise)
        d = R - rise
        t0 = atan2(d, hw)
        for i in range(n + 1):
            t = t0 + (pi / 2 - t0) * i / n
            right.append((R * cos(t), R * sin(t) - d))
        right[0] = (hw, 0.0)
    elif kind == 'four':
        rr = r1 * w
        a = hw - rr
        # the haunch sweep must leave room for the upper arcs to reach the apex
        al_deg = min(alpha, 60.0 if rise < 0.8 * hw else 42.0 if rise < 1.05 * hw else 32.0)
        while al_deg > 5 and (a * cos(radians(al_deg)) - rise * sin(radians(al_deg)) + rr) < 0.08 * w:
            al_deg -= 4.0
        al = radians(al_deg)
        k = (a * a + rise * rise - rr * rr) / (2 * (a * cos(al) - rise * sin(al) + rr))
        R2 = k + rr
        c2 = (a - k * cos(al), -k * sin(al))
        n1 = max(2, n // 3)
        n2 = max(2, n - n1)
        for i in range(n1 + 1):
            t = al * i / n1
            right.append((a + rr * cos(t), rr * sin(t)))
        t_end = atan2(rise - c2[1], 0 - c2[0])
        for i in range(1, n2 + 1):
            t = al + (t_end - al) * i / n2
            right.append((c2[0] + R2 * cos(t), c2[1] + R2 * sin(t)))
    else:  # pointed, two-centred
        c = (rise * rise - hw * hw) / w
        R = hw + c
        t_end = atan2(rise, c)
        for i in range(n + 1):
            t = t_end * i / n
            right.append((-c + R * cos(t), R * sin(t)))
    right[-1] = (0.0, rise)
    left = [(-x, z) for x, z in reversed(right[:-1])]
    return right + left


def arch_poly(cx, z0, w, h_spring, rise, n=8, kind='pointed', **kw):
    """Closed CCW (x, z) outline of an arched opening whose sill is at z0."""
    pts = [(cx - w / 2, z0), (cx + w / 2, z0)]
    if kind == 'rect' or rise <= 0:
        return pts + [(cx + w / 2, z0 + h_spring), (cx - w / 2, z0 + h_spring)]
    curve = arch_curve(w, rise, n, kind, **kw)
    if h_spring <= 1e-6:
        curve = curve[1:-1]
    return pts + [(cx + x, z0 + h_spring + z) for x, z in curve]


def rect_poly(cx, z0, w, h):
    return [(cx - w / 2, z0), (cx + w / 2, z0), (cx + w / 2, z0 + h), (cx - w / 2, z0 + h)]


def circle_pts(r, seg, rot=0.0, cx=0.0, cy=0.0):
    return [(cx + r * cos(rot + 2 * pi * i / seg), cy + r * sin(rot + 2 * pi * i / seg)) for i in range(seg)]


def tess2d(outer, holes=()):
    """Triangulate a polygon with holes. Returns (points, ccw triangles)."""
    loops = [list(outer)] + [list(h) for h in holes]
    pts = [p for loop in loops for p in loop]
    tris = tessellate_polygon([[Vector((x, y, 0.0)) for x, y in loop] for loop in loops])
    out = []
    for a, b, c in tris:
        ax, ay = pts[a]
        bx, by = pts[b]
        cx, cy = pts[c]
        ar = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(ar) < 1e-9:
            continue
        out.append((a, b, c) if ar > 0 else (a, c, b))
    return pts, out


def grid_cells(pts, tris, du, dv, u0=0.0, v0=0.0):
    """Cut a triangulated 2D region along a du x dv masonry grid. Returns
    [(polygon points, (i, j) cell)] so every cell can carry one tint."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0.0, z)) for x, z in pts]
    for a, b, c in tris:
        try:
            bm.faces.new((vs[a], vs[b], vs[c]))
        except ValueError:
            pass
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    if du:
        x = u0 + (floor((min(xs) - u0) / du) + 1) * du
        while x < max(xs) - 1e-5:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                   plane_co=(x, 0, 0), plane_no=(1, 0, 0))
            x += du
    if dv:
        z = v0 + (floor((min(zs) - v0) / dv) + 1) * dv
        while z < max(zs) - 1e-5:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                   plane_co=(0, 0, z), plane_no=(0, 0, 1))
            z += dv
    cells = {}
    for f in bm.faces:
        c = f.calc_center_median()
        key = (floor((c.x - u0) / du) if du else 0, floor((c.z - v0) / dv) if dv else 0)
        cells.setdefault(key, []).append(f)
    out = []
    for key, fs in cells.items():
        if len(fs) > 1:
            # only merge a cell that is one simple patch (a cell wrapped round a window stays triangles)
            vs_ = {v for f in fs for v in f.verts}
            es_ = {e for f in fs for e in f.edges}
            if len(vs_) - len(es_) + len(fs) == 1:
                try:
                    fs = bmesh.ops.dissolve_faces(bm, faces=fs, use_verts=False)['region']
                except Exception:
                    pass
        for f in fs:
            if not f.is_valid:
                continue
            poly = [(v.co.x, v.co.z) for v in f.verts]
            if area2(poly) < 0:
                poly.reverse()
            if abs(area2(poly)) > 1e-7:
                out.append((poly, key))
    bm.free()
    return out


def dome_prof(r, h, kind='hemi', n=10):
    """(radius, z) profile from the base (r, 0) to the apex (0, h)."""
    out = []
    if kind == 'pointed' and h > r:
        c = (h * h - r * r) / (2 * r)
        R = r + c
        t_end = atan2(h, c)
        for i in range(n + 1):
            t = t_end * i / n
            out.append((-c + R * cos(t), R * sin(t)))
    elif kind == 'onion':
        # bulges to 1.2 r at a third of the height, then an ogee up to the point
        sm, rm = 0.33, 1.2 * r
        for i in range(n + 1):
            s = i / n
            if s <= sm:
                rad = r + (rm - r) * sin(pi / 2 * s / sm)
            else:
                rad = rm * cos(pi / 2 * (s - sm) / (1 - sm)) ** 1.5
            out.append((rad, h * s))
    else:
        for i in range(n + 1):
            t = (pi / 2) * i / n
            out.append((r * cos(t), h * sin(t)))
    out[-1] = (0.0, h)
    return out


def resample_closed(poly, step):
    """Walk a closed polyline and return (x, y, heading_deg, s) every `step` metres."""
    n = len(poly)
    segs = []
    total = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        L = hypot(x1 - x0, y1 - y0)
        segs.append((x0, y0, x1, y1, L))
        total += L
    count = max(3, round(total / step))
    out = []
    d = total / count
    for k in range(count):
        s = k * d
        acc = 0.0
        for x0, y0, x1, y1, L in segs:
            if acc + L >= s:
                t = (s - acc) / L if L else 0
                out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, degrees(atan2(y1 - y0, x1 - x0)), s))
                break
            acc += L
    return out, total


def smooth_closed(poly, iters=2):
    """Chaikin corner cutting for a closed polygon."""
    p = list(poly)
    for _ in range(iters):
        q = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            q.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            q.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        p = q
    return p


def offset_closed(poly, d):
    """Offset a CCW closed polygon outward by d (negative = inward). Mitred, no self-intersection fix."""
    p = ccw(poly)
    n = len(p)
    out = []
    for i in range(n):
        x0, y0 = p[i - 1]
        x1, y1 = p[i]
        x2, y2 = p[(i + 1) % n]
        ax, ay = x1 - x0, y1 - y0
        bx, by = x2 - x1, y2 - y1
        la = hypot(ax, ay) or 1.0
        lb = hypot(bx, by) or 1.0
        n1 = (ay / la, -ax / la)
        n2 = (by / lb, -bx / lb)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = hypot(mx, my) or 1.0
        mx, my = mx / ml, my / ml
        cosh = max(0.3, mx * n1[0] + my * n1[1])
        out.append((x1 + mx * d / cosh, y1 + my * d / cosh))
    return out


def point_in_poly(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[i - 1]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            c = not c
    return c


# -------------------------------------------------------------------------------- builder

class _Ctx:
    def __init__(self, b, mats):
        self.b = b
        self.mats = mats

    def __enter__(self):
        m = self.b.M
        for x in self.mats:
            m = m @ x
        self.b.stack.append(m)
        return self.b

    def __exit__(self, *a):
        self.b.stack.pop()


def _rgb(t):
    if t is None:
        return (1.0, 1.0, 1.0)
    if isinstance(t, (int, float)):
        return (float(t),) * 3
    return tuple(t)


class B:
    def __init__(self, seed=7):
        self.v = []
        self.f = []   # (indices, material key, smooth, (r, g, b) tint, group id)
        self.gid = 0  # faces sharing a group id get one averaged AO value (triangulated regions)
        self.stack = [Matrix.Identity(4)]
        self.rng = random.Random(seed)

    @property
    def M(self):
        return self.stack[-1]

    def at(self, *mats):
        return _Ctx(self, mats)

    def tris(self):
        return sum(len(f[0]) - 2 for f in self.f)

    def jit(self, mat):
        j = JIT.get(mat, 0.0)
        return 1.0 + self.rng.uniform(-j, j) if j else 1.0

    # ---- raw
    def add(self, verts, faces, mat, smooth=False, tint=None, group=False, jitter=True, gid=None):
        """group=True: one jitter value (and one AO value) for the whole call (use for
        triangulated regions); jitter=False: use `tint` exactly; gid: explicit AO group."""
        if gid is None:
            gid = 0
            if group:
                self.gid += 1
                gid = self.gid
        M = self.M
        base = len(self.v)
        flip = M.determinant() < 0
        W = [M @ Vector(p) for p in verts]
        for q in W:
            self.v.append((q.x, q.y, q.z))
        tr, tg, tb = _rgb(tint)
        gj = (self.jit(mat) if jitter else 1.0) if group or not jitter else None
        for f in faces:
            if len(set(f)) < 3:
                continue
            # skip degenerate faces (Newell area)
            nx = ny = nz = 0.0
            m = len(f)
            for i in range(m):
                a = W[f[i]]
                c = W[f[(i + 1) % m]]
                nx += (a.y - c.y) * (a.z + c.z)
                ny += (a.z - c.z) * (a.x + c.x)
                nz += (a.x - c.x) * (a.y + c.y)
            if nx * nx + ny * ny + nz * nz < 1e-12:
                continue
            idx = [base + i for i in f]
            if flip:
                idx.reverse()
            k = gj if gj is not None else self.jit(mat)
            self.f.append((tuple(idx), mat, smooth, (tr * k, tg * k, tb * k), gid))

    def poly(self, pts, mat, smooth=False, tint=None):
        self.add(pts, [tuple(range(len(pts)))], mat, smooth, tint)

    def face_to(self, pts, mat, toward, tint=None, smooth=False, jitter=True, gid=None):
        """One polygon wound so that it faces the point `toward` (local coordinates)."""
        a, b_, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2])
        n = (b_ - a).cross(c - b_)
        ctr = sum((Vector(p) for p in pts), Vector()) / len(pts)
        if n.dot(Vector(toward) - ctr) < 0:
            pts = list(pts)[::-1]
        self.add(pts, [tuple(range(len(pts)))], mat, smooth, tint, jitter=jitter, gid=gid)

    def tiled_lathe(self, prof, seg, mat_fn, rot=0.0, smooth=True, tint=None):
        """Revolve a (radius, z) profile; mat_fn(ring index, segment index) picks each quad's
        material (glazed-tile patterns on minaret shafts)."""
        angs = [rot + 2 * pi * k / seg for k in range(seg + 1)]
        for i in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            for k in range(seg):
                a0, a1 = angs[k], angs[k + 1]
                q = [(r0 * cos(a0), r0 * sin(a0), z0), (r0 * cos(a1), r0 * sin(a1), z0),
                     (r1 * cos(a1), r1 * sin(a1), z1), (r1 * cos(a0), r1 * sin(a0), z1)]
                self.add(q, [(0, 1, 2, 3)], mat_fn(i, k), smooth, tint)

    def rect(self, p0, eu, ev, mat, grid=None, tint=None):
        """Rectangle p0 + s*eu + t*ev (normal = eu x ev), optionally cut into masonry cells
        grid=(du, dv) so each cell gets its own jitter."""
        p0, eu, ev = Vector(p0), Vector(eu), Vector(ev)
        nu = nv = 1
        if grid:
            nu = max(1, round(eu.length / grid[0])) if grid[0] else 1
            nv = max(1, round(ev.length / grid[1])) if grid[1] else 1
        verts = [tuple(p0 + eu * (i / nu) + ev * (j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
        faces = []
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                faces.append((a, a + 1, a + nu + 2, a + nu + 1))
        self.add(verts, faces, mat, tint=tint)

    # ---- boxes
    def box(self, x0, y0, z0, x1, y1, z1, mat, top=None, grid=None, tint=None, bottom=True):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        self.rect((x0, y0, z0), (dx, 0, 0), (0, 0, dz), mat, grid, tint)
        self.rect((x1, y0, z0), (0, dy, 0), (0, 0, dz), mat, grid, tint)
        self.rect((x1, y1, z0), (-dx, 0, 0), (0, 0, dz), mat, grid, tint)
        self.rect((x0, y1, z0), (0, -dy, 0), (0, 0, dz), mat, grid, tint)
        self.rect((x0, y0, z1), (dx, 0, 0), (0, dy, 0), top or mat, None, tint)
        if bottom:
            self.rect((x0, y1, z0), (dx, 0, 0), (0, -dy, 0), mat, None, tint)

    def cbox(self, cx, cy, z0, sx, sy, h, mat, top=None, grid=None, tint=None, bottom=True):
        self.box(cx - sx / 2, cy - sy / 2, z0, cx + sx / 2, cy + sy / 2, z0 + h, mat, top, grid, tint, bottom)

    # ---- extrusions
    def prism(self, poly, z0, z1, mat, top=None, cap=True, bottom=False, smooth=False, grid=None, tint=None):
        """Extrude a 2D (x, y) polygon from z0 to z1."""
        p = ccw(poly)
        n = len(p)
        if grid:
            for i in range(n):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % n]
                self.rect((x0, y0, z0), (x1 - x0, y1 - y0, 0), (0, 0, z1 - z0), mat, grid, tint)
        else:
            v = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in p]
            self.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, smooth, tint)
        if cap:
            self.cap(p, z1, top or mat, tint=tint)
        if bottom:
            self.cap(p, z0, mat, up=False, tint=tint)

    def cap(self, poly, z, mat, up=True, holes=(), tint=None):
        pts, tris = tess2d(ccw(poly), holes)
        if not up:
            tris = [(a, c, b) for a, b, c in tris]
        self.add([(x, y, z) for x, y in pts], tris, mat, tint=tint, group=True)

    def loft(self, rings, mat, smooth=False, cap0=False, cap1=False, closed=True, sharp=(), tint=None):
        """Skin consecutive rings (lists of 3D points, same length, CCW seen from the
        direction the rings advance). A ring of length 1 is an apex. `sharp` = ring indices
        whose vertices are split so smooth shading breaks there."""
        nr = len(rings)
        verts = []
        rows_lo = []  # vertex row used as the lower edge of band i
        rows_hi = []  # vertex row used as the upper edge of band i-1
        for i, ring in enumerate(rings):
            start = len(verts)
            verts.extend(ring)
            row = list(range(start, start + len(ring)))
            rows_hi.append(row)
            if i in sharp and 0 < i < nr - 1:
                start = len(verts)
                verts.extend(ring)
                row = list(range(start, start + len(ring)))
            rows_lo.append(row)
        faces = []
        for i in range(nr - 1):
            a = rows_lo[i]
            b = rows_hi[i + 1]
            na, nb = len(a), len(b)
            if na == 1 and nb == 1:
                continue
            n = max(na, nb)
            last = n if closed else n - 1
            for k in range(last):
                k1 = (k + 1) % n
                if na == 1:
                    faces.append((a[0], b[k1], b[k]))
                elif nb == 1:
                    faces.append((a[k], a[k1], b[0]))
                else:
                    faces.append((a[k], a[k1], b[k1], b[k]))
        self.add(verts, faces, mat, smooth, tint)
        if cap0 and len(rings[0]) > 2:
            self.add(list(rings[0]), [tuple(range(len(rings[0]) - 1, -1, -1))], mat, tint=tint)
        if cap1 and len(rings[-1]) > 2:
            self.add(list(rings[-1]), [tuple(range(len(rings[-1])))], mat, tint=tint)

    def lathe(self, prof, seg, mat, smooth=True, rot=0.0, cap0=False, cap1=False, sharp_deg=28.0,
              arc=None, sx=1.0, sy=1.0, tint=None):
        """Revolve a (radius, z) profile (listed bottom -> top along the OUTSIDE) around Z.
        seg small + smooth=False gives polygonal shafts. arc=(a0, a1) degrees for partial."""
        if arc:
            a0, a1 = radians(arc[0]), radians(arc[1])
            angs = [a0 + (a1 - a0) * k / seg for k in range(seg + 1)]
        else:
            angs = [rot + 2 * pi * k / seg for k in range(seg)]
        rings = []
        for r, z in prof:
            if abs(r) < 1e-6:
                rings.append([(0.0, 0.0, z)])
            else:
                rings.append([(r * cos(a) * sx, r * sin(a) * sy, z) for a in angs])
        sharp = set()
        if smooth:
            for i in range(1, len(prof) - 1):
                ax, az = prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]
                bx, bz = prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]
                la, lb = hypot(ax, az), hypot(bx, bz)
                if la < 1e-9 or lb < 1e-9:
                    continue
                d = max(-1.0, min(1.0, (ax * bx + az * bz) / (la * lb)))
                if degrees(math.acos(d)) > sharp_deg:
                    sharp.add(i)
        self.loft(rings, mat, smooth, cap0, cap1, closed=arc is None, sharp=sharp, tint=tint)

    def cyl(self, cx, cy, z0, r, h, mat, seg=16, r1=None, smooth=True, caps=True, rot=0.0, tint=None):
        r1 = r if r1 is None else r1
        with self.at(T(cx, cy, 0)):
            self.lathe([(r, z0), (r1, z0 + h)], seg, mat, smooth, rot, tint=tint)
            if caps and r1 > 1e-6:
                self.poly([(r1 * cos(rot + 2 * pi * k / seg), r1 * sin(rot + 2 * pi * k / seg), z0 + h)
                           for k in range(seg)], mat, tint=tint)

    def tube(self, pts, r, mat, seg=6, smooth=True, caps=True, tint=None):
        """Round bar along a 3D polyline (rails, cables, truss members)."""
        P = [Vector(p) for p in pts]
        n = len(P)
        if n < 2:
            return
        rings = []
        prev_u = None
        for i in range(n):
            if i == 0:
                t = P[1] - P[0]
            elif i == n - 1:
                t = P[-1] - P[-2]
            else:
                t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            if t.length < 1e-9:
                t = Vector((0, 0, 1))
            t.normalize()
            if prev_u is None:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u = (prev_u - t * prev_u.dot(t))
                if u.length < 1e-6:
                    u = t.cross(Vector((0, 0, 1)))
                u.normalize()
            w = t.cross(u).normalized()
            prev_u = u
            rings.append([tuple(P[i] + (u * cos(2 * pi * k / seg) + w * sin(2 * pi * k / seg)) * r)
                          for k in range(seg)])
        self.loft(rings, mat, smooth, cap0=caps, cap1=caps, tint=tint)

    def bar(self, p0, p1, w, mat, d=None, tint=None):
        """Square/rect bar between two 3D points (beams, mullions on a slope)."""
        d = w if d is None else d
        a, b = Vector(p0), Vector(p1)
        t = (b - a)
        if t.length < 1e-9:
            return
        t.normalize()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
        u = t.cross(ref).normalized() * (w / 2)
        v = t.cross(u).normalized() * (d / 2)
        r0 = [tuple(a + u * sx + v * sy) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        r1 = [tuple(b + u * sx + v * sy) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        self.loft([r0, r1], mat, False, cap0=True, cap1=True, tint=tint)

    # ---- facades (local XZ plane, front at y = 0 facing -Y, thickness toward +Y)
    def panel(self, outer, t, mat, holes=(), reveal=None, back=False, rim=False, grid=None, tint=None,
              reveal_tint=0.82):
        """Flat wall with holes. outer/holes are (x, z) loops. Holes get reveal faces of
        depth t; `rim` also closes the outer edge (free-standing walls); grid=(du, dv)
        cuts the face into masonry cells that each get their own jitter."""
        outer = ccw(outer)
        holes = [ccw(h) for h in holes]
        pts, tris = tess2d(outer, holes)
        if grid:
            cell_jit = {}
            base = _rgb(tint)
            for poly, key in grid_cells(pts, tris, grid[0], grid[1]):
                if key not in cell_jit:
                    self.gid += 1
                    cell_jit[key] = (self.jit(mat), self.gid)
                k, g = cell_jit[key]
                self.add([(x, 0.0, z) for x, z in poly], [tuple(range(len(poly)))], mat,
                         tint=(base[0] * k, base[1] * k, base[2] * k), jitter=False, gid=g)
        else:
            self.add([(x, 0.0, z) for x, z in pts], tris, mat, tint=tint, group=True)
        if back:
            self.add([(x, t, z) for x, z in pts], [(a, c, b) for a, b, c in tris], mat, tint=tint, group=True)
        rt = tuple(c * reveal_tint for c in _rgb(tint))
        for h in holes:
            n = len(h)
            v = [(x, 0.0, z) for x, z in h] + [(x, t, z) for x, z in h]
            self.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], reveal or mat,
                     tint=rt, group=True)
        if rim:
            n = len(outer)
            v = [(x, 0.0, z) for x, z in outer] + [(x, t, z) for x, z in outer]
            self.add(v, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mat, tint=tint, group=True)

    def wall(self, L, H, t, mat, openings=(), windows=(), reveal=None, back=False, x0=0.0, z0=0.0, n=8,
             ends=False, top=False, grid=None, tint=None, reveal_tint=0.82):
        """Wall from x0..x0+L, z0..z0+H. `openings` reach the floor:
        (cx, w, h_spring, rise, kind); `windows` are holes: (cx, sill_z, w, h_spring, rise, kind)
        (heights relative to z0). Returns the list of hole outlines (x, z) for glazing."""
        ops = sorted(openings, key=lambda o: o[0])
        outer = [(x0, z0)]
        outlines = []
        rt = tuple(c * reveal_tint for c in _rgb(tint))
        for o in ops:
            cx, w, hs, rise = o[0], o[1], o[2], o[3]
            kind = o[4] if len(o) > 4 else 'pointed'
            ap = arch_poly(cx, z0, w, hs, rise, n, kind)
            outlines.append(ap)
            # walk the notch: left jamb up, over the arch, right jamb down
            notch = [ap[0]] + list(reversed(ap[2:])) + [ap[1]]
            outer.extend(notch)
            m = len(notch)
            v = [(x, 0.0, z) for x, z in notch] + [(x, t, z) for x, z in notch]
            self.add(v, [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)], reveal or mat, tint=rt, group=True)
        outer += [(x0 + L, z0), (x0 + L, z0 + H), (x0, z0 + H)]
        clean = []
        for p in outer:
            if not clean or hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-6:
                clean.append(p)
        holes = []
        for wdw in windows:
            cx, sill, w, hs, rise = wdw[0], wdw[1], wdw[2], wdw[3], wdw[4]
            kind = wdw[5] if len(wdw) > 5 else 'rect'
            hp = arch_poly(cx, z0 + sill, w, hs, rise, n, kind)
            holes.append(hp)
            outlines.append(hp)
        self.panel(clean, t, mat, holes, reveal, back, grid=grid, tint=tint, reveal_tint=reveal_tint)
        if ends:
            self.add([(x0, 0, z0), (x0, t, z0), (x0, t, z0 + H), (x0, 0, z0 + H)], [(3, 2, 1, 0)], mat, tint=tint)
            self.add([(x0 + L, 0, z0), (x0 + L, t, z0), (x0 + L, t, z0 + H), (x0 + L, 0, z0 + H)], [(0, 1, 2, 3)],
                     mat, tint=tint)
        if top:
            self.add([(x0, 0, z0 + H), (x0 + L, 0, z0 + H), (x0 + L, t, z0 + H), (x0, t, z0 + H)], [(0, 1, 2, 3)],
                     mat, tint=tint)
        return outlines

    def fill(self, outline, y, mat, flip=False, tint=None):
        """Fill an (x, z) outline with a flat face at depth y (glass panes, doors, niche backs)."""
        pts, tris = tess2d(ccw(outline))
        if flip:
            tris = [(a, c, b) for a, b, c in tris]
        self.add([(x, y, z) for x, z in pts], tris, mat, tint=tint, group=True)

    def frame(self, outline, y, w, d, mat, closed=True, tint=None, flat=False):
        """Raised border of width w, depth d following an (x, z) outline (window frames;
        closed=False for arch archivolts / string courses along an open path listed
        anticlockwise seen from outside, e.g. arch_poly(...)[2:]). Front at depth y,
        grows outward from the outline."""
        if closed:
            o = ccw(outline)
            o2 = offset_closed(o, w)
        else:
            o = list(outline)
            o2 = []
            m = len(o)
            for i in range(m):
                x0, z0 = o[max(i - 1, 0)]
                x1, z1 = o[min(i + 1, m - 1)]
                dx, dz = x1 - x0, z1 - z0
                dl = hypot(dx, dz) or 1.0
                o2.append((o[i][0] + dz / dl * w, o[i][1] - dx / dl * w))
        n = len(o)
        v = ([(x, y, z) for x, z in o] + [(x, y, z) for x, z in o2] +
             [(x, y + d, z) for x, z in o] + [(x, y + d, z) for x, z in o2])
        f = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            f.append((i, n + i, n + j, j))                    # front ring (faces -Y)
            if not flat:
                f.append((n + i, 3 * n + i, 3 * n + j, n + j))    # outer edge
                f.append((i, j, 2 * n + j, 2 * n + i))            # inner edge
        if not closed and not flat:
            f.append((0, 2 * n, 3 * n, n))
            f.append((n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1))
        self.add(v, f, mat, tint=tint, group=True)

    # ---- repetition
    def merlons(self, L, mw, gap, h, t, mat, x0=0.0, z0=0.0, y0=0.0, pointed=False, tint=None):
        """Crenellation along +x starting at x0: blocks mw wide, `gap` apart."""
        n = max(1, int((L + gap) // (mw + gap)))
        pitch = L / n
        mwf = pitch - gap
        for i in range(n):
            xa = x0 + i * pitch + gap / 2
            if pointed:
                v = [(xa, y0, z0), (xa + mwf, y0, z0), (xa + mwf, y0 + t, z0), (xa, y0 + t, z0),
                     (xa, y0, z0 + h * 0.6), (xa + mwf, y0, z0 + h * 0.6), (xa + mwf, y0 + t, z0 + h * 0.6),
                     (xa, y0 + t, z0 + h * 0.6), (xa + mwf / 2, y0, z0 + h), (xa + mwf / 2, y0 + t, z0 + h)]
                self.add(v, [(0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7),
                             (5, 6, 9, 8), (7, 4, 8, 9)], mat, tint=tint, group=True)
            else:
                self.box(xa, y0, z0, xa + mwf, y0 + t, z0 + h, mat, tint=tint, bottom=False)

    def stairs(self, n, w, tread, riser, mat, x0=0.0, y0=0.0, z0=0.0, tint=None):
        """Steps rising toward +y; solid underneath."""
        for i in range(n):
            self.box(x0, y0 + i * tread, z0, x0 + w, y0 + n * tread, z0 + (i + 1) * riser, mat, tint=tint,
                     bottom=False)

    # ---- output
    def emit(self, name, collection='Export', noise_scale=0.09):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], [f[0] for f in self.f])
        slot = {}
        idx = []
        for _, m, _, _, _ in self.f:
            if m is None:
                idx.append(0)
                continue
            if m not in slot:
                slot[m] = len(slot)
                me.materials.append(MATS[m])
            idx.append(slot[m])
        me.polygons.foreach_set('material_index', idx)
        me.polygons.foreach_set('use_smooth', [bool(f[2]) for f in self.f])
        me.update()
        if len(me.polygons) == len(self.f):
            cols = []
            v = self.v
            for ind, m, _, k, _ in self.f:
                amp = NOISE.get(m, 0.0)
                t = 1.0
                if amp:
                    n = len(ind)
                    cx = sum(v[i][0] for i in ind) / n
                    cy = sum(v[i][1] for i in ind) / n
                    cz = sum(v[i][2] for i in ind) / n
                    t += amp * _noise.noise((cx * noise_scale, cy * noise_scale, cz * noise_scale * 1.6))
                cols.extend((k[0] * t, k[1] * t, k[2] * t, 1.0))
            attr = me.attributes.new('Tint', 'FLOAT_COLOR', 'FACE')
            attr.data.foreach_set('color', cols)
            grp = me.attributes.new('Grp', 'INT', 'FACE')
            grp.data.foreach_set('value', [f[4] for f in self.f])
        else:
            print('WARNING: face count changed, Tint skipped', len(me.polygons), len(self.f))
        col = collection_named(collection) if isinstance(collection, str) else collection
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        return ob


# ----------------------------------------------------------------------------- scene tools

def collection_named(name):
    sc = bpy.context.scene
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in sc.collection.children:
        sc.collection.children.link(col)
    return col


def reset():
    """Empty the file without reloading it (the MCP addon dies on file reload)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            coll.remove(d)
    MATS.clear()
    JIT.clear()
    NOISE.clear()
    collection_named('Export')
    collection_named('Collider')


def preview_env(sun_deg=(52, 0, 135), strength=3.2, sky='#9fc3e8', ground=None, ground_col='#8a8172', ground_z=0.0):
    """Sun + sky colour (+ optional ground disc of radius `ground`) in a '_preview' collection
    that the exporter ignores."""
    sc = bpy.context.scene
    col = collection_named('_preview')
    sun = bpy.data.lights.new('_sun', 'SUN')
    sun.energy = strength
    sun.angle = radians(2.5)
    so = bpy.data.objects.new('_sun', sun)
    so.rotation_euler = tuple(radians(a) for a in sun_deg)
    col.objects.link(so)
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        r, g, b = (srgb_to_lin(c) for c in hex_rgb(sky))
        bg.inputs[0].default_value = (r, g, b, 1)
        bg.inputs[1].default_value = 1.0
    if ground:
        mat('_ground', ground_col, 0.95)
        b = B()
        b.cyl(0, 0, ground_z - 0.05, ground, 0.05, '_ground', seg=48, smooth=False)
        b.emit('_ground', col)
    return col


def bake_ao(ob, dist=5.0, rays=20, strength=0.6, ground_z=None, seed=3, floor=0.35):
    """Multiply the per-face Tint by a ray-cast ambient-occlusion term, so recesses, arcades
    and the foot of walls stay dark on every graphics tier."""
    me = ob.data
    verts = [v.co[:] for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    if ground_z is not None:
        base = len(verts)
        R = max(max(abs(v[0]), abs(v[1])) for v in verts) + 50
        verts += [(-R, -R, ground_z), (R, -R, ground_z), (R, R, ground_z), (-R, R, ground_z)]
        polys.append((base, base + 1, base + 2, base + 3))
    bvh = BVHTree.FromPolygons(verts, polys)
    rng = random.Random(seed)
    dirs = []
    for i in range(rays):
        u = (i + rng.random()) / rays
        v = rng.random()
        r = sqrt(u)
        th = 2 * pi * v
        dirs.append((r * cos(th), r * sin(th), sqrt(max(0.0, 1 - u))))
    attr = me.attributes['Tint']
    n = len(me.polygons)
    cols = [0.0] * (n * 4)
    attr.data.foreach_get('color', cols)
    inv = 1.0 / rays
    gids = [0] * n
    if 'Grp' in me.attributes:
        me.attributes['Grp'].data.foreach_get('value', gids)
    aos = [1.0] * n
    acc = {}
    for p in me.polygons:
        nrm = p.normal
        if nrm.length < 0.5:
            continue
        c = p.center + nrm * 0.03
        t = nrm.orthogonal().normalized()
        bt = nrm.cross(t)
        occ = 0.0
        for dx, dy, dz in dirs:
            d = t * dx + bt * dy + nrm * dz
            hit = bvh.ray_cast(c, d, dist)
            if hit[0] is not None:
                occ += 1.0 - hit[3] / dist
        ao = max(floor, 1.0 - strength * occ * inv)
        aos[p.index] = ao
        g = gids[p.index]
        if g > 0:
            a = acc.setdefault(g, [0.0, 0.0])
            a[0] += ao * p.area
            a[1] += p.area
    for i in range(n):
        g = gids[i]
        ao = 1.0 if g < 0 else (acc[g][0] / acc[g][1] if g and g in acc and acc[g][1] > 0 else aos[i])
        cols[i * 4] *= ao
        cols[i * 4 + 1] *= ao
        cols[i * 4 + 2] *= ao
    attr.data.foreach_set('color', cols)


def stats(collection='Export'):
    tris = 0
    for o in collection_named(collection).all_objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    return tris


def save_copy(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, check_existing=False)
    return path


def render_preview(path, eye, target, lens=35.0, res=(1600, 900), samples=32):
    """EEVEE still through a throw-away camera in the '_preview' collection."""
    sc = bpy.context.scene
    col = collection_named('_preview')
    cam = bpy.data.objects.get('_cam')
    if cam is None:
        cam = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam'))
        col.objects.link(cam)
    d = Vector(target) - Vector(eye)
    cam.location = eye
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.5
    cam.data.clip_end = 4000
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def set_view(eye, target, lens=35.0):
    """Aim the 3D viewport (for mcp look in viewport mode)."""
    for a in bpy.context.screen.areas:
        if a.type == 'VIEW_3D':
            sp = a.spaces[0]
            d = Vector(target) - Vector(eye)
            r3d = sp.region_3d
            r3d.view_perspective = 'PERSP'
            r3d.view_location = Vector(target)
            r3d.view_distance = d.length
            r3d.view_rotation = d.to_track_quat('-Z', 'Y')
            sp.lens = lens
            sp.clip_start = 0.3
            sp.clip_end = 4000
            ov = sp.overlay
            ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_cursor = False
            ov.show_object_origins = ov.show_relationship_lines = ov.show_extras = False
            ov.show_face_orientation = False
            return True
    return False


def finish(model_id, info, folder='/Users/karoz/Documents/ErbilLandmarks/models'):
    """Save a copy of the scene and a sidecar JSON for the integration step."""
    import json
    import os
    os.makedirs(folder, exist_ok=True)
    import esolid                       # colliders for small drawn props (esolid.SOLID_MATERIALS)
    info['auto_solids'] = esolid.solidify(model_id, info.get('groundY') or 0.0)
    save_copy(os.path.join(folder, model_id + '.blend'))
    with open(os.path.join(folder, model_id + '.json'), 'w') as fh:
        json.dump(info, fh, indent=1)
    return os.path.join(folder, model_id + '.blend')


# Open shop fronts. A flat dark fill for "a shop" read as a black hole in the wall in the game (no interior behind it,
# nothing lit): shop_bay draws a shallow lit niche with shelves instead. Add SHOP_PAL to the builder's palette.
SHOP_PAL = {
    'ShopBack': dict(colour='#e3c48e', emit=0.9, jitter=0.04),   # back wall of an open shop under its own lamp
    'ShopSide': dict(colour='#a88c62', emit=0.3),                # jambs and soffit of the niche
    'ShopShelf': dict(colour='#8a5a2b', rough=0.7),
    'ShopSlat': dict(colour='#8f9498', rough=0.6),
    'ShopShutter0': dict(colour='#9a9c98', jitter=0.08),         # roller shutters: bare steel, painted green, painted blue
    'ShopShutter1': dict(colour='#5c8a66', jitter=0.08),
    'ShopShutter2': dict(colour='#55779c', jitter=0.08),
    'ShopGoods0': dict(colour='#a8402a', jitter=0.08),           # goods on the shelves: generic, no lettering
    'ShopGoods1': dict(colour='#d39b26', jitter=0.08),
    'ShopGoods2': dict(colour='#6d7a3a', jitter=0.08),
    'ShopGoods3': dict(colour='#cdb98f', jitter=0.06),
    'ShopGoods4': dict(colour='#c07a14', rough=0.3),
    'ShopGoods5': dict(colour='#7a3d6e', jitter=0.35),
}
SHOP_D = 0.36      # depth of the niche: the collider stays the plain wall, so it is too shallow to feel like an unseen wall


def shop_bay(b, L, zb, zt, z0, k, w, hs, rise=0.0, kind='rect', mat='Brick', grid=None, shut=False, flat=False):
    """A wall piece (local x 0..L at y = 0, seen from -y, from zb up to zt) with one shop bay w wide standing on the
    ground z0 (hs to the springing, then `rise`). Open: a niche SHOP_D deep with a lit back wall, shelves and goods
    behind a counter.
    `shut`: the wall whole under a painted, slatted roller shutter. `flat` (short wall pieces, far views): the lit back
    and the shelves drawn on the wall face. k picks the colours."""
    op = arch_poly(L / 2, z0 + 0.05, w, hs, rise, 3, kind)
    if shut:
        b.rect((0, 0, zb), (L, 0, 0), (0, 0, zt - zb), mat, grid)
        b.fill(op, -0.03, 'ShopShutter%d' % (k % 3))
        for s_ in range(int(hs / 0.45)):
            b.rect((L / 2 - w / 2 + 0.12, -0.05, z0 + 0.3 + 0.45 * s_), (w - 0.24, 0, 0), (0, 0, 0.05), 'ShopSlat')
        return
    D = -0.03 if flat else SHOP_D
    if flat:
        b.rect((0, 0, zb), (L, 0, 0), (0, 0, zt - zb), mat, grid)
    else:
        b.wall(L, zt - zb, SHOP_D, mat, z0=zb, n=3, openings=[(L / 2, w, z0 + 0.05 + hs - zb, rise, kind)], reveal='ShopSide', grid=grid)
    b.fill(op, D, 'ShopBack')
    if not flat:
        # a counter across the opening, at the wall face: it is what stops one there (the collider is the plain wall).
        # It runs 0.3 m into the ground: the pavement falls along a bay and the counter hung over the low end
        b.rect((L / 2 - w / 2, -0.02, z0 - 0.3), (w, 0, 0), (0, 0, 1.15), 'ShopShelf')
        b.rect((L / 2 - w / 2, -0.02, z0 + 0.85), (w, 0, 0), (0, SHOP_D + 0.02, 0), 'ShopGoods3')
    xa, xb = L / 2 - w / 2 + 0.12, L / 2 + w / 2 - 0.12
    n_ = max(2, int((xb - xa) / 1.4))      # few, wide goods: a bazaar has hundreds of these bays (triangle budget)
    for s_ in range(3):
        zs = z0 + (0.7 if flat else 1.15) + 0.62 * s_
        if zs + 0.5 > z0 + hs:
            break
        b.rect((xa, D - (0.05 if flat else 0.26), zs - 0.05), (xb - xa, 0, 0), (0, 0, 0.05), 'ShopShelf')
        for g_ in range(n_):
            gx, gw = xa + (xb - xa) * g_ / n_, (xb - xa) / n_
            b.rect((gx + 0.05, D - (0.05 if flat else 0.2), zs), (gw - 0.1, 0, 0), (0, 0, 0.26 + 0.1 * ((k + g_ + s_) % 3)),
                   'ShopGoods%d' % ((k + 2 * g_ + s_) % 6))


def preview_terrain(tr, colour='#a8966f', name='_terrain'):
    """The site sheet's terrain grid as a preview-only mesh (collection '_preview')."""
    ox, oy = tr['origin']
    st, rows = tr['step'], tr['rows']
    nc = len(rows[0])
    V = [(ox + c * st, oy + r * st, rows[r][c]) for r in range(len(rows)) for c in range(nc)]
    F = [(r * nc + c, r * nc + c + 1, (r + 1) * nc + c + 1, (r + 1) * nc + c)
         for r in range(len(rows) - 1) for c in range(nc - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.update()
    mat('_earth', colour, 0.95)
    me.materials.append(MATS['_earth'])
    attr = me.attributes.new('Tint', 'FLOAT_COLOR', 'FACE')
    attr.data.foreach_set('color', [1.0] * (len(F) * 4))
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    ob = bpy.data.objects.new(name, me)
    collection_named('_preview').objects.link(ob)
    return ob


FLAG_PAL = {
    'FlagRed': dict(colour='#e2202a', rough=0.8, emit=0.7),
    'FlagWhite': dict(colour='#f6f6f2', rough=0.8, emit=0.7),
    'FlagGreen': dict(colour='#278e43', rough=0.8, emit=0.7),
    'FlagSun': dict(colour='#fdbd11', rough=0.8, emit=0.7),
    'Pole': dict(colour='#d9dadb', rough=0.35),
}


def kurdistan_flag(b, z0, pole_h=38.0, fw=13.5, fh=9.0, lod=False, base=1.5):
    """Flagpole with the Kurdistan flag (red / white / green, golden 21-ray sun in the centre),
    cloth flying towards +X. Needs FLAG_PAL in the palette. Only the pole belongs in a collider."""
    b.lathe([(0.36, z0 - base), (0.36, z0 + 1.5), (0.3, z0 + pole_h * 0.3), (0.2, z0 + pole_h * 0.74), (0.12, z0 + pole_h)],
            8 if lod else 12, 'Pole')
    with b.at(T(0, 0, z0 + pole_h)):
        b.lathe([(0.0, 0.0), (0.22, 0.12), (0.26, 0.3), (0.18, 0.5), (0.0, 0.58)], 8, 'FlagSun')
    nx, nz = (6, 3) if lod else (18, 6)
    ztop = z0 + pole_h - 0.4

    def cloth(u, v):
        wave = 0.04 * fw * u * sin(u * 7.5 + v * 1.3) + 0.015 * fw * u * sin(u * 15 + 1.0)
        return (0.15 + u * fw * 0.985, wave, ztop - v * fh - 0.026 * fw * u * u)
    stripes = ('FlagRed', 'FlagWhite', 'FlagGreen')
    gap = 0.03                               # the two faces of the cloth never share a plane
    for j in range(nz):
        for i in range(nx):
            q = [cloth(i / nx, (j + 1) / nz), cloth((i + 1) / nx, (j + 1) / nz), cloth((i + 1) / nx, j / nz), cloth(i / nx, j / nz)]
            b.add([(x, y - gap, z) for x, y, z in q], [(0, 1, 2, 3)], stripes[j * 3 // nz], smooth=True, jitter=False, gid=-1)
            b.add([(x, y + gap, z) for x, y, z in q], [(3, 2, 1, 0)], stripes[j * 3 // nz], smooth=True, jitter=False, gid=-1)
    R0, R1 = fh * 0.155, fh * 0.275
    for side in (-1, 1):
        cx_, cy_, cz_ = cloth(0.5, 0.5)
        centre = (cx_, cy_ + 0.075 * side, cz_)
        pts = []
        for k in range(42):
            a = 2 * pi * k / 42 + pi / 2
            rr = R1 if k % 2 == 0 else R0 * 0.98
            x, y, z = cloth(0.5 + rr * cos(a) / fw, 0.5 - rr * sin(a) / fh)
            pts.append((x, y + 0.075 * side, z))
        for k in range(42):
            tri = [centre, pts[k], pts[(k + 1) % 42]]
            b.add(tri if side < 0 else tri[::-1], [(0, 1, 2)], 'FlagSun', jitter=False, gid=-1)   # gid -1: no AO on the flag
