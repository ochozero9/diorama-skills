import math

import bpy
import numpy as np


made = {"parts": 0}


class Geo:
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []
        self.n = 0

    def add(self, verts, faces, mat=0):
        verts = np.asarray(verts, dtype=float).reshape(-1, 3)
        self.v.append(verts)
        self.f.extend([tuple(int(i) + self.n for i in face) for face in faces])
        self.m.extend([mat] * len(faces))
        self.n += len(verts)
        return self

    def box(self, center, size, mat=0, rot=0.0, tilt=0.0):
        cx, cy, cz = center
        sx, sy, sz = [s / 2 for s in size]
        pts = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
        ct, st = math.cos(tilt), math.sin(tilt)
        pts = pts @ np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]])
        cr, sr = math.cos(rot), math.sin(rot)
        pts = pts @ np.array([[cr, sr, 0], [-sr, cr, 0], [0, 0, 1]])
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return self.add(pts + [cx, cy, cz], faces, mat)

    def tube(self, path, radius, sides=6, mat=0, cap=True):
        path = np.asarray(path, dtype=float)
        radii = np.broadcast_to(np.asarray(radius, dtype=float), (len(path),))
        tangent = np.gradient(path, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9
        ref = np.array([0.0, 0.0, 1.0]) if abs(tangent[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        rings = []
        for p, t, r in zip(path, tangent, radii):
            side = np.cross(t, ref)
            side /= np.linalg.norm(side) + 1e-9
            up = np.cross(side, t)
            a = np.arange(sides) / sides * math.tau
            rings.append(p + r * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up))
        faces = []
        for i in range(len(path) - 1):
            for j in range(sides):
                k = (j + 1) % sides
                faces.append((i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j))
        if cap:
            last = (len(path) - 1) * sides
            faces.append(tuple(range(sides))[::-1])
            faces.append(tuple(last + j for j in range(sides)))
        return self.add(np.concatenate(rings), faces, mat)

    def ball(self, center, radius, mat=0, seg=10, squash=(1, 1, 1)):
        rows = max(4, seg // 2)
        pts, faces = [], []
        for i in range(rows + 1):
            th = math.pi * i / rows
            for j in range(seg):
                ph = math.tau * j / seg
                pts.append((math.sin(th) * math.cos(ph) * squash[0], math.sin(th) * math.sin(ph) * squash[1], math.cos(th) * squash[2]))
        for i in range(rows):
            for j in range(seg):
                k = (j + 1) % seg
                faces.append((i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k, i * seg + k))
        return self.add(np.array(pts) * radius + np.asarray(center), faces, mat)

    def mesh(self, name, mats, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(self.v).tolist(), [], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [smooth] * len(self.f))
        me.update()
        return me

    def obj(self, name, mats, smooth=False, bevel=0.0, segments=2):
        made["parts"] += len(self.v)
        ob = link(name, self.mesh(name, mats, smooth))
        if bevel:
            mod = ob.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = segments
            mod.limit_method = "ANGLE"
        return ob


def link(name, data):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid_mesh(name, x, y, z, mat, smooth=True):
    h, w = z.shape
    verts = np.stack([x, y, z], -1).reshape(-1, 3)
    i = np.arange((h - 1) * w).reshape(h - 1, w)[:, :-1].ravel()
    quads = np.stack([i, i + 1, i + w + 1, i + w], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4))
    me.polygons.foreach_set("use_smooth", np.full(len(quads), smooth))
    me.update(calc_edges=True)
    me.materials.append(mat)
    return link(name, me)


def value_noise(x, y, seed, freq):
    rng = np.random.default_rng(seed)
    table = rng.random((256, 256))
    fx, fy = x * freq + 91.7, y * freq + 47.3
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = table[ix % 256, iy % 256]
    b = table[(ix + 1) % 256, iy % 256]
    c = table[ix % 256, (iy + 1) % 256]
    d = table[(ix + 1) % 256, (iy + 1) % 256]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def fbm(x, y, seed, freq, octaves=4):
    total, amp, norm = 0, 1.0, 0
    for o in range(octaves):
        total = total + amp * value_noise(x, y, seed + o, freq * 2**o)
        norm += amp
        amp *= 0.5
    return total / norm


