import math

import numpy as np

from geo import Geo

COLORS = {"hull": (0.2, 0.06, 0.035), "wood": (0.34, 0.2, 0.1), "rim": (0.5, 0.42, 0.3), "iron": (0.05, 0.05, 0.055), "basket": (0.4, 0.27, 0.12), "paper": (1.0, 0.56, 0.2), "red": (0.4, 0.05, 0.03)}
GLOW = {"paper": 0.85}
GLOSS = {"hull": 0.45, "iron": 0.6}
HALF = 1.35


def section(x):
    u = x / HALF
    wide = 0.44 * max(1 - abs(u) ** 2.6, 0.0) ** 0.7 + 0.015
    rise = 0.2 * abs(u) ** 2.4
    return wide, -0.1 + rise * 0.8, 0.27 + rise


def shell(g, inset, paint, inside):
    xs = np.linspace(-HALF + inset, HALF - inset, 31)
    rows = []
    for x in xs:
        wide, low, high = section(x)
        for a in np.linspace(-1, 1, 11):
            curve = abs(a) ** 2.2
            rows.append((x, a * max(wide - inset, 0.004) * (0.72 + 0.28 * curve), low + inset + (high - low - inset) * curve))
    faces = [(i * 11 + j, i * 11 + j + 1, i * 11 + j + 12, i * 11 + j + 11) for i in range(30) for j in range(10)]
    g.add(rows, [f[::-1] for f in faces] if inside else faces, paint)


def boat(c):
    g = Geo()
    shell(g, 0.0, c["hull"], False)
    shell(g, 0.03, c["wood"], True)
    xs = np.linspace(-HALF, HALF, 31)
    for s in (-1, 1):
        g.tube([(x, s * section(x)[0], section(x)[2]) for x in xs], 0.024, 6, c["rim"])
    for x in (-0.95, -0.3, 0.4, 0.95):
        g.box((x, 0, 0.2), (0.17, section(x)[0] * 1.5, 0.03), c["wood"])
    for x in np.linspace(-1.0, 1.0, 9):
        wide, low, high = section(x)
        a = np.linspace(-1, 1, 11)
        g.tube(np.stack([a * 0 + x, a * (wide - 0.07) * (0.72 + 0.28 * np.abs(a) ** 2.2), low + 0.05 + (high - low - 0.08) * np.abs(a) ** 2.2], 1), 0.012, 4, c["rim"])
    g.tube([(1.02, 0, 0.2), (1.05, 0, 1.12), (1.14, 0, 1.24), (1.3, 0, 1.24)], 0.02, 6, c["iron"])
    g.tube([(1.3, 0, 1.24), (1.3, 0, 1.12)], 0.006, 4, c["iron"])
    g.ball((1.3, 0, 0.98), 0.13, c["paper"], 14, (1, 1, 1.15))
    for z in (0.84, 1.12):
        g.tube([(1.3, 0, z - 0.015), (1.3, 0, z + 0.015)], 0.06, 12, c["iron"])
    g.tube([(-0.62, -0.05, 0.1), (-0.62, -0.05, 0.34)], [0.15, 0.19], 16, c["basket"])
    g.box((0.05, 0.08, 0.17), (0.34, 0.26, 0.22), c["red"], 0.2)
    g.tube([(-1.2, 0.16, 0.36), (0.75, 0.24, 0.42)], 0.018, 6, c["rim"])
    g.box((0.92, 0.25, 0.43), (0.42, 0.13, 0.02), c["rim"], 0.04)
    t = np.linspace(0, math.tau * 3, 40)
    g.tube(np.stack([-1.02 + np.cos(t) * 0.09, np.sin(t) * 0.09, 0.23 + t * 0.003], 1), 0.013, 5, c["basket"])
    return g


PARTS = {"boat": boat}
GROUND = {"boat": 0.0}
BEVEL = {"boat": 0.0}
