import math

import numpy as np

from geo import Geo, link
from mathutils import Euler, Matrix, Vector


def _blade(g, base, direction, length, width, rng, mat=0):
    d = direction / (np.linalg.norm(direction) + 1e-9)
    side = np.cross(d, rng.normal(size=3))
    side /= np.linalg.norm(side) + 1e-9
    mid = base + d * length * 0.5
    g.add([base, mid + side * width, base + d * length, mid - side * width], [(0, 1, 2, 3)], mat)


def sprig(rng, length=0.7, leaves=46, leaf=0.16, width=0.018, droop=0.2):
    g = Geo()
    t = np.linspace(0, 1, 6)
    path = np.stack([t * 0, t * length, -droop * length * t**2], 1)
    g.tube(path, np.linspace(0.012, 0.004, 6), 4, 1)
    for i in range(leaves):
        u = 0.08 + 0.92 * i / leaves
        base = np.array([0, u * length, -droop * length * u**2])
        a = rng.uniform(0, math.tau)
        out = np.array([math.cos(a), 0.75 + rng.normal() * 0.2, math.sin(a) * 0.8])
        _blade(g, base, out, leaf * (1.1 - 0.5 * u) * rng.uniform(0.8, 1.2), width, rng)
    return g


def tuft(rng, blades=26, height=0.8, spread=0.16, width=0.022):
    g = Geo()
    t = np.linspace(0, 1, 6)
    for _ in range(blades):
        x, y = rng.normal(size=2) * spread
        tall, turn = height * rng.uniform(0.45, 1.05), rng.uniform(0, math.tau)
        lean = rng.uniform(0.15, 0.75) * tall
        path = np.stack([x + math.cos(turn) * lean * t**2, y + math.sin(turn) * lean * t**2, tall * (t - 0.22 * t**3)], 1)
        side = np.array([-math.sin(turn), math.cos(turn), 0]) * width
        wide = np.clip(1.1 - t, 0.02, 1)[:, None] * side
        g.add(np.concatenate([path - wide, path + wide]), [(i, i + 1, i + 7, i + 6) for i in range(5)], 0)
    return g


def reed_clump(rng, stalks=16, height=3.0, spread=0.35, heads=0.3):
    g = tuft(rng, stalks, height, spread, 0.04)
    t = np.linspace(0, 1, 8)
    for _ in range(round(stalks * heads)):
        x, y = rng.normal(size=2) * spread
        tall, turn = height * rng.uniform(0.75, 1.1), rng.uniform(0, math.tau)
        lean = rng.uniform(0.03, 0.14) * tall
        path = np.stack([x + math.cos(turn) * lean * t**2, y + math.sin(turn) * lean * t**2, tall * t], 1)
        g.tube(path, np.linspace(0.016, 0.008, 8), 5, 0)
        low, high = path[-1] - (path[-1] - path[-2]) * 1.1, path[-1] - (path[-1] - path[-2]) * 0.25
        g.tube([low + (high - low) * u for u in (0, 0.12, 0.5, 0.88, 1)], [0.012, 0.045, 0.05, 0.045, 0.012], 8, 1)
    return g


def flower(rng, height=0.5, petals=8, size=0.09):
    g = Geo()
    lean = rng.normal(size=2) * 0.12 * height
    g.tube([(0, 0, 0), (lean[0] * 0.4, lean[1] * 0.4, height * 0.6), (lean[0], lean[1], height)], 0.008, 4, 0)
    top = np.array([lean[0], lean[1], height])
    for k in range(petals):
        a = k / petals * math.tau
        out, side = np.array([math.cos(a), math.sin(a), 0.22]), np.array([-math.sin(a), math.cos(a), 0]) * size * 0.32
        g.add([top, top + out * size * 0.6 + side, top + out * size, top + out * size * 0.6 - side], [(0, 1, 2, 3)], 1)
    g.ball(top, size * 0.24, 2, 8, (1, 1, 0.6))
    return g


def branches(rng, start, direction, length, radius, depth, out):
    steps = 7
    p = np.array(start, dtype=float)
    d = np.array(direction, dtype=float)
    pts = [p.copy()]
    for _ in range(steps):
        d = d + rng.normal(size=3) * 0.16 + np.array([0, 0, 0.05])
        d /= np.linalg.norm(d)
        p = p + d * length / steps
        pts.append(p.copy())
    out.append((np.array(pts), np.linspace(radius, radius * 0.62, steps + 1), depth))
    if depth == 0:
        return
    for _ in range(rng.integers(2, 4)):
        at = pts[rng.integers(3, steps + 1)]
        spread = d + rng.normal(size=3) * np.array([0.62, 0.62, 0.34])
        branches(rng, at, spread / np.linalg.norm(spread), length * rng.uniform(0.62, 0.86), radius * 0.6, depth - 1, out)


def scatter(name, meshes, placements):
    made = []
    for i, (matrix, pick) in enumerate(placements):
        ob = link(f"{name}.{i}", meshes[pick % len(meshes)])
        ob.matrix_world = matrix
        made.append(ob)
    return made


def standing(at, rng, size=1.0, lean=0.0):
    turn = (rng.normal() * lean, rng.normal() * lean, rng.uniform(0, math.tau))
    return Matrix.LocRotScale(Vector(at), Euler(turn), Vector((size, size, size)))


def pointing(at, direction, size, roll):
    turn = Vector(direction).to_track_quat("Y", "Z").to_matrix().to_4x4()
    return Matrix.Translation(Vector(at)) @ turn @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Scale(size, 4)


def tree(name, rng, at, tall, leaf, bark, leaves=26, spread=0.6, lean=(0, 0), leaf_size=0.17):
    limbs = []
    length = tall * 0.34
    base = np.array(at, dtype=float)
    trunk = np.array([base + np.array([lean[0], lean[1], 1]) * tall * 0.3 * u + rng.normal(size=3) * 0.03 for u in np.linspace(0, 1, 6)])
    limbs.append((trunk, np.linspace(tall * 0.04, tall * 0.028, 6), 9))
    for k in range(4):
        a = k * 1.7 + rng.uniform(0, 0.8)
        way = (math.cos(a) * spread + lean[0], math.sin(a) * spread + lean[1], 1.0)
        branches(rng, trunk[-1] - (0, 0, 0.08), way, length, tall * 0.024, 3, limbs)
    g = Geo()
    kinds = [sprig(rng, 0.42, 18, leaf_size, leaf_size * 0.3).mesh(f"{name}-leaf{i}", [leaf, bark]) for i in range(4)]
    spots, tips = [], []
    for pts, radii, depth in limbs:
        g.tube(pts, radii, 8)
        if depth > 1:
            continue
        tips.append(pts[-1])
        for _ in range(leaves if depth == 0 else leaves // 2):
            p = pts[rng.integers(2, len(pts))] + rng.normal(size=3) * 0.14
            spots.append((pointing(p, rng.normal(size=3) + (0, 0, 0.3), rng.uniform(0.6, 1.1), rng.uniform(0, 6)), int(rng.integers(0, 9))))
    g.obj(f"{name}-wood", [bark], smooth=True)
    scatter(f"{name}-leaf", kinds, spots)
    return tips


def conifer(name, rng, at, tall, wide, needle, bark, twigs=620):
    kinds = [sprig(rng, 0.62, 34, 0.16, 0.016).mesh(f"{name}-needle{i}", [needle, bark]) for i in range(3)]
    spots = []
    x, y, z = at
    for i in range(twigs):
        u, a = rng.random() ** 0.8, rng.uniform(0, math.tau)
        r = wide * (1 - u) ** 0.8 * (0.72 + 0.28 * math.cos(u * 34))
        way = (math.cos(a), math.sin(a), 0.15 + u * 0.9)
        p = (x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, z + 0.2 + u * tall)
        spots.append((pointing(p, way, rng.uniform(0.7, 1.05) * (1.15 - 0.6 * u), rng.uniform(0, 6)), i))
    Geo().tube([(x, y, z - 0.4), (x, y, z + tall)], [0.02 * tall, 0.02], 6).obj(f"{name}-wood", [bark])
    scatter(f"{name}-needle", kinds, spots)
