import math

import numpy as np

from geo import Geo
from parts import lathe

COLORS = {"body": (0.78, 0.7, 0.52), "stripe": (0.18, 0.4, 0.42), "awning": (0.85, 0.8, 0.68), "red": (0.68, 0.17, 0.1), "dark": (0.03, 0.03, 0.035), "glass": (0.1, 0.16, 0.19), "steel": (0.55, 0.56, 0.57), "wood": (0.4, 0.26, 0.14), "ice": (0.86, 0.6, 0.62), "lamp": (1.0, 0.86, 0.6)}
GLOW = {"lamp": 0.25}
GLOSS = {"body": 0.55, "glass": 0.95, "steel": 0.8, "red": 0.4, "stripe": 0.5}
RADIUS = 0.19


def cab(g, c):
    side = np.array([(0.42, 0.2), (0.98, 0.2), (1.06, 0.36), (1.04, 0.62), (0.9, 1.08), (0.82, 1.14), (0.42, 1.16)])
    rings = []
    for y, shrink in ((-0.42, 0.9), (-0.38, 1.0), (0.38, 1.0), (0.42, 0.9)):
        middle = side.mean(0)
        rings.append([(x, y, z) for x, z in middle + (side - middle) * shrink])
    n = len(side)
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(3) for j in range(n)]
    g.add(np.concatenate(rings), faces + [tuple(range(n)), tuple(3 * n + j for j in range(n))[::-1]], c["body"])
    g.box((1.045, 0, 0.45), (0.03, 0.78, 0.06), c["stripe"])
    for y in (-0.427, 0.427):
        g.box((0.68, y, 0.86), (0.34, 0.012, 0.32), c["glass"])
        g.box((0.68, y, 0.45), (0.5, 0.012, 0.05), c["stripe"])
        g.box((0.53, y * 1.02, 0.63), (0.09, 0.015, 0.025), c["steel"])
    g.box((0.985, 0, 0.86), (0.02, 0.62, 0.34), c["glass"], tilt=-0.31)
    for y in (-0.24, 0.24):
        g.tube([(1.04, y, 0.54), (1.1, y, 0.54)], 0.065, 14, c["lamp"])
        g.tube([(1.03, y, 0.54), (1.085, y, 0.54)], 0.08, 14, c["steel"])


def counter(g, c):
    g.box((-0.38, 0, 0.45), (1.5, 0.92, 0.46), c["body"])
    for k in range(9):
        g.box((-1.03 + k * 0.163, -0.467, 0.45), (0.08, 0.012, 0.46), c["stripe"])
        g.box((-1.03 + k * 0.163, 0.467, 0.45), (0.08, 0.012, 0.46), c["stripe"])
    g.box((-0.38, 0, 0.7), (1.58, 1.02, 0.04), c["wood"])
    for x in (-1.07, 0.31):
        for y in (-0.44, 0.44):
            g.tube([(x, y, 0.7), (x, y, 1.45)], 0.016, 6, c["steel"])
    for k in range(10):
        x = -1.15 + k * 0.171
        paint = c["awning"] if k % 2 else c["red"]
        g.add([(x, -0.64, 1.4), (x + 0.171, -0.64, 1.4), (x + 0.171, 0, 1.66), (x, 0, 1.66), (x, 0.64, 1.4), (x + 0.171, 0.64, 1.4)], [(0, 1, 2, 3), (3, 2, 5, 4)], paint)
        g.add([(x, -0.62, 1.37), (x + 0.171, -0.62, 1.37), (x + 0.171, 0, 1.63), (x, 0, 1.63), (x, 0.62, 1.37), (x + 0.171, 0.62, 1.37)], [(3, 2, 1, 0), (4, 5, 2, 3)], paint)
        for y in (-0.64, 0.64):
            g.add([(x, y, 1.4), (x + 0.171, y, 1.4), (x + 0.15, y, 1.28), (x + 0.085, y, 1.255), (x + 0.02, y, 1.28)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], paint)


def goods(g, c):
    for k, x in enumerate((-0.92, -0.66, -0.4)):
        lathe(g, (x, -0.24, 0.72), [(0.09, 0), (0.1, 0.2), (0.105, 0.21)], c["steel"], 14)
        g.ball((x, -0.24, 0.94), 0.085, c[("ice", "awning", "red")[k]], 12, (1, 1, 0.7))
    g.box((0.02, 0.05, 0.82), (0.36, 0.5, 0.2), c["wood"])
    for k in range(6):
        g.ball((-0.08 + 0.1 * (k % 3), -0.08 + 0.2 * (k // 3), 0.95), 0.05, c["red"], 8)
    lathe(g, (0.2, -0.36, 1.66), [(0.012, 0), (0.05, 0.16), (0.052, 0.17)], c["wood"], 12)
    g.ball((0.2, -0.36, 1.87), 0.062, c["ice"], 12)


def van(c):
    g = Geo()
    g.box((-0.1, 0, 0.21), (1.95, 0.66, 0.06), c["dark"])
    cab(g, c)
    counter(g, c)
    goods(g, c)
    for y in (-0.46, 0.46):
        a = np.linspace(0.15, math.pi - 0.15, 9)
        g.tube(np.stack([-0.62 + np.cos(a) * 0.25, a * 0 + y, 0.2 + np.sin(a) * 0.25], 1), 0.03, 6, c["steel"])
    return g


def wheel(c):
    g = Geo()
    a = np.linspace(0, math.tau, 29)
    g.tube(np.stack([np.cos(a) * 0.145, a * 0, np.sin(a) * 0.145], 1), 0.045, 9, c["dark"], cap=False)
    g.tube([(0, -0.03, 0), (0, 0.03, 0)], 0.1, 16, c["awning"])
    g.tube([(0, -0.045, 0), (0, 0.045, 0)], 0.035, 10, c["steel"])
    for k in range(5):
        b = k * math.tau / 5
        g.tube([(math.cos(b) * 0.07, -0.036, math.sin(b) * 0.07), (math.cos(b) * 0.07, 0.036, math.sin(b) * 0.07)], 0.013, 6, c["dark"])
    return g


def spinner(c):
    g = Geo()
    g.tube([(0, 0.05, 0), (0, -0.05, 0)], 0.035, 10, c["steel"])
    for k in range(8):
        a = k * math.tau / 8
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        petal = [d * 0.04, d * 0.3 + s * 0.02 - (0, 0.05, 0), d * 0.4 + s * 0.11 - (0, 0.03, 0), d * 0.26 + s * 0.15]
        g.add(petal, [(0, 1, 2, 3), (3, 2, 1, 0)], c[("red", "awning", "stripe", "ice")[k % 4]])
    return g


PARTS = {"van": van, "wheel": wheel, "spinner": spinner}
GROUND = {"van": 0.0}
BEVEL = {"van": 0.0, "wheel": 0.0, "spinner": 0.0}
