import math

import numpy as np


class Spot:
    def __init__(self, x, y, z=0.0, turn=0.0):
        self.at = np.array([x, y, z], dtype=float)
        self.turn = turn
        self.c, self.s = math.cos(turn), math.sin(turn)

    def __call__(self, x, y, z=0.0):
        return self.at + (x * self.c - y * self.s, x * self.s + y * self.c, z)

    def box(self, g, center, size, mat=0, turn=0.0, tilt=0.0):
        return g.box(self(*center), size, mat, self.turn + turn, tilt)

    def tube(self, g, path, radius, sides=6, mat=0, cap=True):
        return g.tube([self(*p) for p in path], radius, sides, mat, cap)


def stone(g, at, size, rng, mat=0, flat=0.75):
    g.ball((0, 0, 0), 1.0, mat, 24)
    cuts = rng.normal(size=(11, 3))
    cuts /= np.linalg.norm(cuts, axis=1, keepdims=True)
    ball = g.v[-1]
    ball = ball * np.minimum(1, (rng.uniform(0.6, 0.92, 11) / np.maximum(ball @ cuts.T, 1e-3)).min(1))[:, None]
    turn = rng.uniform(0, math.tau)
    c, s = math.cos(turn), math.sin(turn)
    ball = ball * np.array([1.3, 1.0, flat]) * size
    g.v[-1] = np.stack([ball[:, 0] * c - ball[:, 1] * s, ball[:, 0] * s + ball[:, 1] * c, ball[:, 2]], 1) + np.asarray(at)
    return g


def lathe(g, at, profile, mat=0, sides=20):
    rings = []
    a = np.arange(sides) / sides * math.tau
    for radius, z in profile:
        rings.append(np.stack([np.cos(a) * radius, np.sin(a) * radius, a * 0 + z], 1) + np.asarray(at))
    faces = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(profile) - 1) for j in range(sides)]
    last = (len(profile) - 1) * sides
    faces += [tuple(range(sides))[::-1], tuple(last + j for j in range(sides))]
    return g.add(np.concatenate(rings), faces, mat)


def rope(g, start, end, sag, radius=0.012, mat=0, steps=16):
    t = np.linspace(0, 1, steps)[:, None]
    path = np.asarray(start) * (1 - t) + np.asarray(end) * t
    path[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]
    g.tube(path, radius, 5, mat)
    return path


def plank_wall(g, spot, start, end, bottom, top, rng, mat=0, board=0.16, thick=0.05):
    start, end = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    long = np.linalg.norm(end - start)
    count = max(2, round(long / board))
    turn = math.atan2(*(end - start)[::-1])
    for k in range(count):
        x, y = start + (end - start) * (k + 0.5) / count
        high = top(k / (count - 1)) if callable(top) else top
        spot.box(g, (x, y, (bottom + high) / 2 + rng.normal() * 0.006), (long / count * 0.93, thick + rng.uniform(0, 0.014), high - bottom), mat, turn)
    return g


def roof_board(g, spot, half, out, eave, peak, mat):
    flat = ((-half, out, eave), (half, out, eave), (half, 0, peak), (-half, 0, peak))
    pts = [spot(x, y, z + lift) for lift in (-0.03, 0.005) for x, y, z in flat]
    return g.add(pts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)


def shingle_roof(g, spot, wide, deep, eave, peak, rng, mat=0, rows=9, across=22, ridge=None):
    slope = math.atan2(peak - eave, deep / 2)
    tall = math.hypot(peak - eave, deep / 2) / rows
    for side in (-1, 1):
        roof_board(g, spot, wide / 2 - 0.03, side * deep / 2, eave, peak, mat)
        for row in range(rows):
            u = (row + 0.5) / rows
            shift = 0.5 * (row % 2)
            for k in range(across + 1):
                x = min(max((k + shift - 0.5) / across - 0.5, -0.5), 0.5) * wide
                y = side * deep / 2 * (1 - u)
                z = eave + (peak - eave) * u + 0.035 + rng.uniform(0, 0.018)
                w, h, t = wide / across * rng.uniform(0.8, 0.97), tall * rng.uniform(1.2, 1.4), 0.028
                pts = np.array([[a, b, c] for a in (-w / 2, w / 2) for b in (-h / 2, h / 2) for c in (-t / 2, t / 2)])
                lean = side * -(slope - 0.07) + rng.normal() * 0.015
                c, s = math.cos(lean), math.sin(lean)
                pts = np.stack([pts[:, 0], pts[:, 1] * c - pts[:, 2] * s, pts[:, 1] * s + pts[:, 2] * c], 1) + (x, y, z)
                g.add([spot(*p) for p in pts], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
    spot.tube(g, [(-wide / 2 - 0.06, 0, peak + 0.05), (wide / 2 + 0.06, 0, peak + 0.05)], 0.06, 8, mat if ridge is None else ridge)
    return g


def window(g, lit, spot, center, wide, tall, frame=0, glass=0, across=2, down=3, out=-1):
    x, y, z = center
    spot.box(lit, (x, y + out * 0.05, z), (wide, 0.02, tall), glass)
    front = y + out * 0.08
    for k in range(across + 1):
        thick = 0.06 if k in (0, across) else 0.026
        spot.box(g, (x + (k / across - 0.5) * wide, front, z), (thick, 0.05, tall + 0.06), frame)
    for k in range(down + 1):
        thick = 0.06 if k in (0, down) else 0.026
        spot.box(g, (x, front, z + (k / down - 0.5) * tall), (wide + 0.06, 0.05, thick), frame)
    return g


def fence(g, path, height, rng, mat=0, gap=0.5, rails=2):
    path = [np.asarray(p, dtype=float) for p in path]
    for a, b in zip(path, path[1:]):
        count = max(1, round(np.linalg.norm(b - a) / gap))
        turn = math.atan2(*(b - a)[:2][::-1])
        for k in range(count + 1):
            p = a + (b - a) * k / count
            tall = height * rng.uniform(0.92, 1.05)
            g.box(p + (0, 0, tall / 2 - 0.1), (0.07, 0.05, tall + 0.2), mat, turn + rng.normal() * 0.06, rng.normal() * 0.03)
        for r in range(rails):
            z = height * (0.35 + 0.45 * r)
            g.tube([a + (0, 0, z), (a + b) / 2 + (0, 0, z - 0.015), b + (0, 0, z)], 0.022, 5, mat)
    return g


def door(g, spot, at, wide, tall, frame=0, panel=1, metal=2, boards=5):
    x, y, z = at[0], at[1] - 0.05, at[2]
    for k in range(boards):
        spot.box(g, (x + ((k + 0.5) / boards - 0.5) * wide, y, z + tall / 2), (wide / boards * 0.95, 0.05, tall), panel)
    for high in (0.2, 0.8):
        spot.box(g, (x, y - 0.035, z + tall * high), (wide * 0.94, 0.03, 0.12), frame)
    for side in (-1, 1):
        spot.box(g, (x + side * (wide / 2 + 0.05), y - 0.02, z + tall / 2), (0.1, 0.1, tall + 0.04), frame)
    spot.box(g, (x, y - 0.02, z + tall + 0.06), (wide + 0.28, 0.12, 0.12), frame)
    g.ball(spot(x + wide * 0.38, y - 0.07, z + tall * 0.47), 0.035, metal, 10)
    return g


def steps(g, spot, at, wide, high, count, mat=0, tread=0.3):
    x, y, z = at
    for k in range(count):
        level = high * (count - k) / (count + 1)
        front = y - tread * (k + 0.5)
        spot.box(g, (x, front, z + level), (wide, tread + 0.05, 0.05), mat)
        for side in (-1, 1):
            spot.box(g, (x + side * (wide / 2 - 0.08), front, z + level / 2), (0.07, tread * 0.8, level), mat)
    return g


def logs(g, spot, at, wide, rows, rng, bark=0, cut=1, size=0.09, long=0.5):
    x, y, z = at
    for row in range(rows):
        for k in range(int(wide / (size * 2)) - row % 2):
            r = size * rng.uniform(0.82, 1.0)
            left = x - wide / 2 + size * (2 * k + 1 + row % 2)
            high, push = z + size + row * size * 1.72, rng.normal() * 0.025
            spot.tube(g, [(left, y - long / 2 + push, high), (left, y + long / 2 + push, high)], r, 9, bark)
            spot.tube(g, [(left, y - long / 2 + push - 0.006, high), (left, y - long / 2 + push + 0.004, high)], r * 0.88, 9, cut)
    return g


def leaning(g, spot, foot, tall, back, wide, thick=0.03, mat=0, aside=0.0):
    x, y, z = foot
    top = np.array([x + aside, y + back, z + math.sqrt(max(tall**2 - back**2 - aside**2, 0.01))])
    up = (top - (x, y, z)) / tall
    across = np.cross(up, (0, 1, 0))
    across /= np.linalg.norm(across)
    out = np.cross(across, up)
    corners = [np.array([x, y, z]) + up * tall * u + across * wide / 2 * s + out * thick / 2 * t for u in (0, 1) for s in (-1, 1) for t in (-1, 1)]
    return g.add([spot(*p) for p in corners], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
