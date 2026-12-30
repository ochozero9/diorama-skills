import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kit"))

import look
import parts
import plants
from geo import Geo, fbm, grid_mesh
from studio import Studio

rng = np.random.default_rng(11)
studio = Studio(HERE)

CAMERA = {"at": (-6.9, -20.6, 4.5), "to": (0.75, 0.9, 2.12), "hfov": 39.5, "movement": 0.9, "shape": 1.5}
AMBER, HONEY, CREAM = (1.0, 0.42, 0.1), (1.0, 0.62, 0.22), (1.0, 0.84, 0.6)
FIREFLY = (0.74, 1.0, 0.34)
HOUSE = parts.Spot(0.3, 1.9, 1.15, -0.16)
WIDE, DEEP, TALL = 3.5, 2.3, 1.75

studio.tint = {"house": (1.0, 0.6, 0.27)}
studio.detail = {"water": 3000, "island": 26000, "hill": 5000, "maple-leaf": 5, "pine": 5, "reed": 300, "pads": 6000, "tufts": 60}

M = {
    "water": look.water("water", (0.006, 0.016, 0.022), 0.05, 0.22, 1.3),
    "moss": look.covered_rock("moss", (0.09, 0.14, 0.045)),
    "hill": look.surface("hill", (0.03, 0.045, 0.045), 1.0),
    "wood": look.surface("wood", (0.2, 0.115, 0.062), 0.75, 0.5, 9, bump=0.4),
    "pale": look.surface("pale", (0.42, 0.31, 0.2), 0.75, 0.35, 11, bump=0.25),
    "shingle": look.surface("shingle", (0.15, 0.13, 0.12), 0.7, 0.5, 5, bump=0.5),
    "bark": look.surface("bark", (0.15, 0.11, 0.085), 0.9, 0.5, 10, bump=0.5),
    "stone": look.covered_rock("stone", (0.12, 0.15, 0.08), scale=4.0),
    "paper": look.surface("paper", (0.78, 0.74, 0.66), 0.7),
    "fur": look.surface("fur", (0.045, 0.04, 0.04), 0.9),
    "frog": look.surface("frog", (0.14, 0.26, 0.05), 0.3),
    "cloth": look.surface("cloth", (0.38, 0.07, 0.05), 0.95, 0.3, 14),
    "clay": look.surface("clay", (0.32, 0.14, 0.08), 0.7, 0.3, 9),
    "leaf": look.foliage("leaf", [(0.22, 0.03, 0.012), (0.42, 0.08, 0.02), (0.5, 0.2, 0.05)], translucency=0.45),
    "needle": look.foliage("needle", [(0.018, 0.05, 0.026), (0.04, 0.09, 0.04), (0.07, 0.12, 0.05)]),
    "reed": look.foliage("reed", [(0.12, 0.16, 0.05), (0.26, 0.24, 0.09), (0.18, 0.2, 0.07)], translucency=0.35),
    "head": look.surface("head", (0.13, 0.07, 0.035), 0.95),
    "pad": look.foliage("pad", [(0.05, 0.13, 0.045), (0.09, 0.19, 0.06), (0.14, 0.2, 0.07)], rough=0.3, translucency=0.15),
    "petal": look.foliage("petal", [(0.8, 0.62, 0.6), (0.85, 0.74, 0.7)], translucency=0.4),
    "yolk": look.surface("yolk", (0.75, 0.5, 0.12), 0.6),
    "window": look.glow("window", "house", (1, 1, 1), 1.35, uneven=0.72, scale=1.5),
    "shade": look.glow("shade", "lantern", (1.0, 0.45, 0.13), 1.9, uneven=0.5, scale=7),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def island_height(x, y):
    d = np.hypot((x - 2.7) / 6.4, (y - 4.3) / 4.1) + (fbm(x, y, 5, 0.35, 3) - 0.5) * 0.5
    crag = 1 - np.abs(fbm(x, y, 9, 0.7, 4) - 0.5) * 3.6
    knoll = np.hypot((x - 5.3) / 3.6, (y - 4.7) / 3.2)
    level = 1.05 * smooth(1.0, 0.74, d) + 1.35 * smooth(0.95, 0.2, knoll)
    flat = smooth(2.9, 1.8, np.hypot(x - 0.3, (y - 1.9) * 1.2))
    return level + (crag - 0.5) * 0.6 * smooth(1.02, 0.8, d) * (1 - flat) - 1.4 * smooth(0.92, 1.12, d)


def ground(x, y):
    return float(island_height(np.array([float(x)]), np.array([float(y)]))[0])


def build_ground():
    xs, ys = np.meshgrid(np.linspace(-70, 70, 60), np.linspace(-30, 80, 50))
    grid_mesh("water", xs, ys, xs * 0, M["water"])
    xs, ys = np.meshgrid(np.linspace(-7, 13, 640), np.linspace(-2.5, 12, 460))
    grid_mesh("island", xs, ys, island_height(xs, ys), M["moss"])
    for k, (y, tall, seed) in enumerate(((30, 4.4, 21), (48, 10.5, 24))):
        xs, ys = np.meshgrid(np.linspace(-70, 70, 260), np.linspace(y - 6, y + 14, 30))
        ridge = fbm(xs, ys * 0.2, seed, 0.07, 4)
        grid_mesh(f"hill{k}", xs, ys, tall * ridge * np.sin(np.clip((ys - y + 6) / 20, 0, 1) * math.pi) ** 0.6 - 0.3, M["hill"])


def build_stones():
    g = Geo()
    shore = [(-3.6, 0.9, 0.42), (-2.9, 0.2, 0.3), (3.1, 0.35, 0.5), (3.9, -0.1, 0.34), (4.6, 0.3, 0.55), (6.6, 0.5, 0.42), (7.5, 0.0, 0.6), (8.4, 0.7, 0.4)]
    near = [(-4.7, -8.3, 0.5), (-4.05, -8.65, 0.3), (2.7, -7.6, 0.44), (3.35, -7.9, 0.26), (-6.6, -4.4, 0.36)]
    for x, y, size in shore + near:
        parts.stone(g, (x, y, size * 0.1), size, rng)
    for k in range(5):
        parts.stone(g, (2.1 + k * 0.42, 0.75 + k * 0.5, ground(2.1 + k * 0.42, 0.75 + k * 0.5) + 0.04), 0.24, rng, flat=0.3)
    g.obj("stones", [M["stone"]])


def gable(x, wide):
    return TALL + 0.95 * (1 - abs(2 * x - 1)) * wide


def build_walls(g):
    front, back = -DEEP / 2, DEEP / 2
    parts.plank_wall(g, HOUSE, (-WIDE / 2, back), (WIDE / 2, back), 0.0, TALL, rng)
    for x in (-WIDE / 2, WIDE / 2):
        parts.plank_wall(g, HOUSE, (x, front), (x, back), 0.0, lambda u: gable(u, 0.9), rng)
    parts.plank_wall(g, HOUSE, (-WIDE / 2, front), (WIDE / 2, front), 0.0, 0.42, rng)
    parts.plank_wall(g, HOUSE, (-WIDE / 2, front), (WIDE / 2, front), 1.52, TALL + 0.02, rng)
    for x in (-WIDE / 2, -0.6, 0.56, WIDE / 2):
        HOUSE.box(g, (x, front, TALL / 2), (0.13, 0.13, TALL), 0)


def build_porch(g):
    front = -DEEP / 2
    for k in range(9):
        HOUSE.box(g, (0, front - 0.06 - k * 0.145, -0.02 + rng.normal() * 0.006), (WIDE + 0.7 + rng.normal() * 0.03, 0.13, 0.06), 1)
    for x in (-WIDE / 2 - 0.2, -0.6, 0.56, WIDE / 2 + 0.2):
        HOUSE.tube(g, [(x, front - 1.2, -1.6), (x, front - 1.2, TALL - 0.1)], 0.055, 8, 0)
        HOUSE.tube(g, [(x, front - 0.2, -1.6), (x, front - 0.2, 0)], 0.06, 8, 0)
    HOUSE.box(g, (0, front - 1.2, TALL - 0.12), (WIDE + 0.7, 0.1, 0.12), 0)
    for low, high in ((-WIDE / 2 - 0.2, -1.05), (0.56, WIDE / 2 + 0.2)):
        HOUSE.box(g, ((low + high) / 2, front - 1.2, 0.55), (high - low, 0.05, 0.05), 0)
        for x in np.arange(low + 0.12, high, 0.17):
            HOUSE.box(g, (x, front - 1.2, 0.28), (0.03, 0.03, 0.52), 0)


def build_inside(shadow):
    y = -DEEP / 2 + 0.004
    HOUSE.box(shadow, (-1.15, y, 0.72), (0.62, 0.02, 0.05), 0)
    HOUSE.box(shadow, (-1.3, y, 0.86), (0.12, 0.02, 0.24), 0)
    HOUSE.box(shadow, (-1.02, y, 0.8), (0.18, 0.02, 0.1), 0)
    HOUSE.box(shadow, (1.35, y, 1.3), (0.5, 0.02, 0.03), 0)
    parts.lathe(shadow, HOUSE(0.12, y, 0.42), [(0.03, 0), (0.17, 0.02), (0.15, 0.3), (0.09, 0.42), (0.05, 0.5), (0.11, 0.55), (0.11, 0.7), (0.04, 0.78)], 0, 16)
    shadow.v[-1][:, 1] = HOUSE(0.12, y, 0)[1] + (shadow.v[-1][:, 1] - HOUSE(0.12, y, 0)[1]) * 0.04
    for k in range(4):
        HOUSE.box(shadow, (1.17 + k * 0.12, y, 1.38 + 0.02 * (k % 2)), (0.07, 0.02, 0.13 + 0.04 * (k % 3)), 0)


def build_house():
    g, lit = Geo(), Geo()
    front = -DEEP / 2
    build_walls(g)
    build_porch(g)
    parts.shingle_roof(g, HOUSE, WIDE + 0.9, DEEP + 2.7, TALL - 0.12, TALL + 1.45, rng, mat=2, rows=12, across=25, ridge=0)
    parts.window(g, lit, HOUSE, (-1.17, front + 0.07, 0.97), 1.0, 1.06, 1, 0, 3, 3)
    parts.window(g, lit, HOUSE, (1.15, front + 0.07, 0.97), 1.0, 1.06, 1, 0, 3, 3)
    parts.window(g, lit, HOUSE, (-0.02, front + 0.07, 0.8), 0.98, 1.42, 1, 0, 2, 4)
    g.obj("house", [M["wood"], M["pale"], M["shingle"]], bevel=0.007)
    lit.obj("window", [M["window"]])
    shadow = Geo()
    build_inside(shadow)
    shadow.obj("inside", [M["wood"]])
    for x in (-1.1, 0.0, 1.1):
        studio.point("house", HOUSE(x, front - 0.55, 0.75), (1, 1, 1), 13, 0.35)
    chimney = Geo()
    HOUSE.box(chimney, (1.05, 0.55, TALL + 1.15), (0.36, 0.36, 1.3), 0)
    HOUSE.box(chimney, (1.05, 0.55, TALL + 1.82), (0.46, 0.46, 0.08), 0)
    chimney.obj("chimney", [M["stone"]], bevel=0.02)
    porch_things()


def porch_things():
    g, cloth = Geo(), Geo()
    front = -DEEP / 2
    parts.lathe(g, HOUSE(-1.72, front - 0.95, 0.0), [(0.1, 0), (0.17, 0.12), (0.18, 0.24), (0.13, 0.32), (0.15, 0.35)])
    parts.lathe(g, HOUSE(-1.4, front - 1.02, 0.0), [(0.08, 0), (0.12, 0.1), (0.12, 0.18), (0.14, 0.2)])
    g.obj("pots", [M["clay"]], smooth=True)
    for spot, size in ((HOUSE(-1.72, front - 0.95, 0.33), 0.5), (HOUSE(-1.4, front - 1.02, 0.18), 0.32)):
        plants.tuft(rng, 26, size, 0.05, 0.02).obj("pot-plant", [M["reed"]])
    HOUSE.box(cloth, (1.35, front - 1.24, 0.42), (0.55, 0.035, 0.36), 0)
    HOUSE.box(cloth, (1.35, front - 1.2, 0.6), (0.55, 0.1, 0.025), 0)
    cloth.obj("blanket", [M["cloth"]], bevel=0.012)
    for x, color in ((-1.2, HONEY), (1.15, AMBER)):
        lantern(HOUSE(x, front - 1.2, TALL - 0.62), 0.12, color, 2.2)


def lantern(at, size, color, light):
    g, shade = Geo(), Geo()
    at = np.asarray(at)
    parts.lathe(shade, at, [(size * 0.55, -size * 1.1), (size * 0.92, -size * 0.6), (size, 0), (size * 0.92, size * 0.6), (size * 0.55, size * 1.1)], 0, 18)
    for z in (-1.14, 1.14):
        parts.lathe(g, at + (0, 0, size * z - 0.012), [(size * 0.6, 0), (size * 0.6, 0.026)])
    g.tube([at + (0, 0, size), at + (0, 0, size + 0.24)], 0.007, 4)
    shade.obj("shade", [M["shade"]], smooth=True)
    g.obj("lantern", [M["bark"]])
    studio.point("lantern", tuple(at + (0, -0.02, -size * 1.4)), color, light * 6, 0.09)


def build_jetty():
    g, line = Geo(), Geo()
    a, b = np.array([-1.2, -0.75]), np.array([-3.7, -5.4])
    along = (b - a) / np.linalg.norm(b - a)
    side = np.array([-along[1], along[0]])
    angle = math.atan2(along[1], along[0])
    for u in np.linspace(0, 1, 36):
        x, y = a + (b - a) * u
        g.box((x, y, 0.56 + rng.normal() * 0.01), (0.132, 1.02 + rng.normal() * 0.05, 0.05), 0, angle + rng.normal() * 0.025, rng.normal() * 0.02)
    for s in (-1, 1):
        g.tube([(*(a + side * s * 0.4), 0.49), (*(b + side * s * 0.4), 0.49)], 0.045, 6, 1)
    tops = {-1: [], 1: []}
    for i, u in enumerate(np.linspace(0.08, 0.98, 5)):
        for s in (-1, 1):
            x, y = a + (b - a) * u + side * s * 0.5
            top = 1.35 if s > 0 else 0.86
            g.tube([(x, y, -0.8), (x + rng.normal() * 0.03, y, top)], 0.052, 9, 1)
            tops[s].append((x, y, top - 0.08))
    for p, q in zip(tops[1], tops[1][1:]):
        parts.rope(line, p, q, 0.13, 0.016)
    line.obj("rope", [M["pale"]], smooth=True)
    g.obj("jetty", [M["pale"], M["wood"]], bevel=0.01)
    end = np.array(tops[1][-1])
    lantern(end + (0, 0, 0.32), 0.12, HONEY, 1.9)
    hook = Geo()
    hook.tube([end, end + (0, 0, 0.62), end + (0.02, -0.02, 0.66)], 0.016, 5)
    hook.obj("hook", [M["bark"]])
    cat(*(a + (b - a) * 0.86 - side * 0.12), 0.59)


def cat(x, y, z):
    g = Geo()
    parts.lathe(g, (x, y, z), [(0.12, 0), (0.15, 0.06), (0.135, 0.18), (0.095, 0.28), (0.07, 0.34)], 0, 16)
    g.ball((x - 0.02, y - 0.05, z + 0.4), 0.088, 0, 16, (1, 0.95, 0.9))
    for k in (-1, 1):
        g.tube([(x - 0.02 + k * 0.05, y - 0.05, z + 0.45), (x - 0.02 + k * 0.062, y - 0.05, z + 0.535)], [0.034, 0.003], 5)
        g.tube([(x + k * 0.05, y - 0.1, z + 0.2), (x + k * 0.05, y - 0.13, z + 0.01)], 0.026, 7)
    t = np.linspace(0, 1, 9)
    g.tube(np.stack([x + 0.12 + 0.3 * t, y + 0.06 - 0.16 * t**2, z + 0.03 + 0.1 * t**3], 1), 0.026, 7)
    g.obj("cat", [M["fur"]], smooth=True)


def build_trees():
    at = (4.75, 4.2)
    tips = plants.tree("maple", rng, (*at, ground(*at) - 0.25), 5.0, M["leaf"], M["bark"], leaves=34, spread=0.75, lean=(-0.16, -0.05))
    low = sorted(tips, key=lambda p: p[2] + p[1] * 0.5)
    for i, p in enumerate(low[:12:3]):
        lantern(p - (0, 0, 0.36), 0.1, (HONEY, AMBER)[i % 2], 1.3)
    for i, (x, y, tall, wide) in enumerate(((7.6, 6.0, 4.6, 1.15), (9.0, 4.7, 3.1, 0.9), (-2.3, 5.9, 3.9, 1.0), (-3.6, 4.6, 2.5, 0.8), (2.0, 7.4, 5.0, 1.2))):
        plants.conifer(f"pine{i}", rng, (x, y, max(ground(x, y), 0) - 0.1), tall, wide, M["needle"], M["bark"])


def build_reeds():
    clumps = [plants.reed_clump(rng, 24, h, 0.28, 0.22).mesh(f"reed{i}", [M["reed"], M["head"]]) for i, h in enumerate((1.7, 2.2, 1.3))]
    groups = [(-7.6, -8.6, 0.9, 13), (4.9, -7.2, 0.8, 10), (-6.7, -0.4, 1.1, 10), (9.2, -0.6, 1.2, 12), (-10.5, 6.5, 2.2, 14), (13, 7, 2.0, 10)]
    spots = []
    for cx, cy, spread, count in groups:
        for i in range(count):
            at = (cx + rng.normal() * spread, cy + rng.normal() * spread * 0.45, -0.1)
            spots.append((plants.standing(at, rng, rng.uniform(0.6, 1.0)), i))
    plants.scatter("reed", clumps, spots)
    tufts = [plants.tuft(rng, 34, h, 0.12, 0.016).mesh(f"tuft{i}", [M["reed"]]) for i, h in enumerate((0.3, 0.45, 0.6))]
    spots = []
    while len(spots) < 520:
        x, y = rng.uniform(-3, 9.5), rng.uniform(0.2, 7)
        z = ground(x, y)
        if z > 0.35 and not (abs(x - 0.3) < 2.4 and abs(y - 1.6) < 1.9):
            spots.append((plants.standing((x, y, z - 0.04), rng, rng.uniform(0.5, 1.1)), len(spots)))
    plants.scatter("tufts", tufts, spots)


def pad(g, x, y, size):
    gap, turn = 0.24, rng.uniform(0, math.tau)
    a = np.linspace(gap, math.tau - gap, 22) + turn
    wave = 1 + 0.03 * np.sin(a * 5 + turn)
    rim = np.stack([x + np.cos(a) * size * wave, y + np.sin(a) * size * wave, 0.022 + 0.012 * np.sin(a * 3 + turn)], 1)
    g.add(np.concatenate([[(x, y, 0.016)], rim]), [(0, i, i + 1) for i in range(1, 22)], 0)


def lily(g, x, y, size):
    for ring, (count, rise) in enumerate(((9, 0.35), (7, 0.8), (5, 1.6))):
        for k in range(count):
            a = (k + ring * 0.5) / count * math.tau
            out = np.array([math.cos(a), math.sin(a), rise])
            out /= np.linalg.norm(out)
            side = np.array([-math.sin(a), math.cos(a), 0]) * size * 0.2
            base = np.array([x, y, 0.05])
            g.add([base, base + out * size * 0.6 + side, base + out * size, base + out * size * 0.6 - side], [(0, 1, 2, 3)], 1)
    g.ball((x, y, 0.09), size * 0.2, 2, 8)


def build_pads():
    g = Geo()
    for cx, cy, spread, count in ((1.2, -7.9, 1.1, 18), (5.2, -3.3, 0.9, 15), (-7.3, -4.7, 0.7, 11), (7.4, -1.6, 0.7, 10)):
        kept = []
        for _ in range(count * 6):
            x, y, size = cx + rng.normal() * spread, cy + rng.normal() * spread * 0.42, rng.uniform(0.16, 0.36)
            if len(kept) < count and all(math.hypot(x - a, y - b) > (size + c) * 0.92 for a, b, c in kept):
                kept.append((x, y, size))
                pad(g, x, y, size)
    for x, y, size in ((0.6, -7.75, 0.24), (1.9, -8.1, 0.2), (4.9, -3.2, 0.22), (-7.0, -4.6, 0.2)):
        lily(g, x, y, size)
    g.obj("pads", [M["pad"], M["petal"], M["yolk"]])


def build_small_things():
    g = Geo()
    x, y, z = -4.7, -8.3, 0.42
    g.ball((x, y - 0.06, z + 0.09), 0.12, 0, 16, (1.2, 1.1, 0.78))
    g.ball((x - 0.09, y - 0.12, z + 0.15), 0.08, 0, 14, (1.15, 1, 0.8))
    for k in (-1, 1):
        g.ball((x - 0.11, y - 0.12 + k * 0.048, z + 0.21), 0.028, 0, 8)
        g.ball((x + 0.08, y - 0.06 + k * 0.11, z + 0.045), 0.065, 0, 10, (1.5, 0.7, 0.7))
    g.obj("frog", [M["frog"]], smooth=True)
    b = Geo()
    boat = parts.Spot(-1.1, -4.6, 0.0, 0.5)
    points = [(-0.4, 0, 0.26), (0.4, 0, 0.26), (0, -0.15, 0.13), (0, 0.15, 0.13), (-0.2, 0, -0.03), (0.2, 0, -0.03), (-0.19, -0.03, 0.08), (0.19, -0.03, 0.08), (0.19, 0.03, 0.08), (-0.19, 0.03, 0.08), (0, 0, 0.4)]
    b.add([boat(*p) for p in points], [(0, 4, 5, 1, 2), (0, 3, 1, 5, 4), (6, 7, 10), (7, 8, 10), (8, 9, 10), (9, 6, 10)])
    b.obj("paperboat", [M["paper"]])
    studio.bulb(boat(0, -0.05, 0.17), CREAM, "lantern", light=0.35, size=0.6)


def build_fireflies():
    homes = ((-7.2, -8.2, 1.2, 1.2, 9), (4.9, -7.0, 1.2, 1.1, 8), (5.6, 2.2, 2.0, 2.0, 12), (-6.4, 0.2, 1.6, 1.0, 7), (9.0, 0.4, 1.4, 1.2, 7))
    for x, y, spread, high, count in homes:
        for _ in range(count):
            at = (x + rng.normal() * spread, y + rng.normal() * spread * 0.4, max(ground(x, y), 0) + rng.uniform(0.35, 0.5 + high))
            studio.bulb(at, FIREFLY, "fireflies", light=0.22, size=rng.uniform(0.4, 0.75))


def build_far_shore():
    for i in range(13):
        x = -30 + i * 4.6 + rng.normal() * 1.6
        studio.bulb((x, 25.5 + rng.normal(), 0.45 + rng.random() * 0.9), (CREAM, HONEY, AMBER)[i % 3], "far", light=1.8, size=1.0)
    clumps = [plants.reed_clump(rng, 40, h, 0.7, 0).mesh(f"reed-far{i}", [M["needle"], M["head"]]) for i, h in enumerate((1.6, 2.6))]
    spots = [(plants.standing((rng.uniform(-40, 42), 26.5 + rng.normal() * 0.5, -0.1), rng, rng.uniform(0.6, 1.3)), i) for i in range(150)]
    plants.scatter("reed-far", clumps, spots)


def set_lights():
    studio.hour = "night"
    studio.sun("moon", (-0.62, 0.72, 0.62), (0.46, 0.7, 1.0), 3.4, 3.0)
    studio.area("front", (-9.0, -13.0, 13.0), (1.0, 1.5, 1.0), 5.0, (1.0, 0.8, 0.6), 420)
    studio.sky("sky", (0.085, 0.17, 0.25), 0.7, top=(0.008, 0.02, 0.06))


for step in (build_ground, build_stones, build_house, build_jetty, build_trees, build_reeds, build_pads, build_small_things, build_fireflies, build_far_shore, set_lights):
    step()
    print("built", step.__name__, flush=True)

studio.camera(**CAMERA)
studio.finish()
