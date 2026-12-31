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

rng = np.random.default_rng(5)
studio = Studio(HERE)

HOUR, SUN_SIDE = "day", "left"
CAMERA = {"at": (6.6, -20.0, 4.4), "to": (-0.4, 1.0, 1.75), "hfov": 36.0, "movement": 0.9, "shape": 1.6}
SEA = -0.62
TOWER = (-41.0, 84.0)
HUTS = ((-6.2, 1.2, 0.08, "blue"), (-3.3, 0.9, -0.03, "butter"), (-0.35, 1.05, 0.05, "coral"), (2.7, 0.8, -0.07, "mint"))

studio.detail = {"sand": 30000, "sea": 4000, "marram": 40, "foam": 4000, "headland": 4000, "pebble": 60}

M = {
    "sand": look.surface("sand", (0.66, 0.52, 0.36), 0.95, 0.2, 2.2, bump=0.25),
    "sea": look.water("sea", (0.02, 0.13, 0.15), 0.12, 0.5, 0.9),
    "foam": look.lace("foam", (0.86, 0.88, 0.86), 0.47, 1.5),
    "spray": look.lace("spray", (0.9, 0.91, 0.9), 0.36, 2.4),
    "white": look.surface("white", (0.8, 0.77, 0.7), 0.7, 0.14, 9, bump=0.2),
    "blue": look.surface("blue", (0.13, 0.32, 0.45), 0.7, 0.28, 7, bump=0.25),
    "butter": look.surface("butter", (0.82, 0.54, 0.16), 0.7, 0.2, 7, bump=0.25),
    "coral": look.surface("coral", (0.72, 0.2, 0.12), 0.7, 0.25, 7, bump=0.25),
    "mint": look.surface("mint", (0.27, 0.5, 0.36), 0.7, 0.25, 7, bump=0.25),
    "roof": look.surface("roof", (0.33, 0.35, 0.37), 0.8, 0.35, 6, bump=0.4),
    "wood": look.surface("wood", (0.46, 0.35, 0.24), 0.85, 0.45, 9, bump=0.45),
    "post": look.surface("post", (0.2, 0.17, 0.13), 0.9, 0.5, 8, bump=0.6),
    "rope": look.surface("rope", (0.6, 0.48, 0.32), 0.95),
    "cloth": look.surface("cloth", (0.75, 0.24, 0.14), 0.95, 0.12, 12),
    "cream": look.surface("cream", (0.84, 0.76, 0.6), 0.95, 0.1, 12),
    "navy": look.surface("navy", (0.05, 0.1, 0.19), 0.9),
    "steel": look.surface("steel", (0.5, 0.52, 0.53), 0.35, metal=0.8),
    "land": look.surface("land", (0.17, 0.24, 0.13), 1.0, 0.4, 0.35),
    "stone": look.surface("stone", (0.36, 0.34, 0.31), 0.85, 0.4, 6, bump=0.4),
    "marram": look.foliage("marram", [(0.24, 0.3, 0.12), (0.42, 0.42, 0.2), (0.6, 0.52, 0.29)], translucency=0.4),
    "stem": look.foliage("stem", [(0.16, 0.26, 0.09), (0.22, 0.3, 0.1)]),
    "petal": look.foliage("petal", [(0.85, 0.5, 0.55), (0.88, 0.72, 0.76)], translucency=0.4),
    "yolk": look.surface("yolk", (0.8, 0.55, 0.1), 0.7),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sand_height(x, y):
    dune = (0.55 + 1.35 * fbm(x, y, 4, 0.16, 3)) * smooth(-5.4, -8.6, y) * (0.45 + 0.55 * smooth(5.5, -3.0, x))
    hollow = (fbm(x, y, 8, 0.45, 4) - 0.5) * 0.34 * (0.25 + smooth(-3.0, -6.0, y) + smooth(2.6, 6.0, y))
    ripple = np.sin(y * 7.5 + fbm(x, y, 12, 0.35, 3) * 13) * 0.016 * smooth(3.0, 6.0, y)
    return dune + hollow + ripple - 1.3 * smooth(4.0, 17.0, y) - 2.2 * smooth(17, 26, y)


def ground(x, y):
    return float(sand_height(np.array([float(x)]), np.array([float(y)]))[0])


def build_shore():
    xs, ys = np.meshgrid(np.linspace(-34, 34, 760), np.linspace(-16, 28, 620))
    grid_mesh("sand", xs, ys, sand_height(xs, ys), M["sand"])
    xs, ys = np.meshgrid(np.linspace(-150, 150, 420), np.linspace(9, 170, 300))
    swell = np.sin(ys * 0.9 + fbm(xs, ys, 31, 0.05, 3) * 9) * 0.05 + (fbm(xs, ys, 33, 0.4, 3) - 0.5) * 0.09
    grid_mesh("sea", xs, ys, SEA + swell, M["sea"])
    for k, (y, wide) in enumerate(((12.2, 1.5), (15.2, 1.1), (19.0, 0.9), (25.0, 0.8), (33.0, 0.7))):
        xs, u = np.meshgrid(np.linspace(-60, 42, 1000), np.linspace(-1, 1, 13))
        line = y + (fbm(xs, xs * 0, 40 + k, 0.08, 4) - 0.5) * 6
        torn = smooth(0.4, 0.62, fbm(xs, xs * 0 + 3, 50 + k, 0.22, 4))
        for name, share, lift in (("foam", 1.0, 0.03), ("spray", 0.3, 0.05)):
            ys = line + (u * share + (0.55 if name == "foam" else 0)) * wide * (0.1 + torn) * (1 + 0.6 * (fbm(xs, u * 2, 60 + k, 1.1, 3) - 0.5))
            swell = np.sin(ys * 0.9 + fbm(xs, ys, 31, 0.05, 3) * 9) * 0.05 + (fbm(xs, ys, 33, 0.4, 3) - 0.5) * 0.09
            z = np.maximum(SEA + swell + lift - 0.12 * (torn < 0.05), sand_height(xs, ys) + 0.012)
            grid_mesh(f"{name}{k}", xs, ys, z, M[name])


def bare_hill(xs, ys):
    rise = smooth(-26, -52, xs) * np.sin(np.clip((ys - 74) / 30, 0, 1) * math.pi) ** 0.5
    return SEA - 0.5 + rise * (2.4 + 9 * fbm(xs, ys * 0.3, 71, 0.06, 4))


def hill_height(xs, ys):
    x, y = TOWER
    level = bare_hill(np.array([x]), np.array([y]))[0]
    flat = smooth(8.5, 2.6, np.hypot(xs - x, ys - y))
    return bare_hill(xs, ys) * (1 - flat) + level * flat


def build_far():
    xs, ys = np.meshgrid(np.linspace(-95, -24, 260), np.linspace(74, 104, 90))
    grid_mesh("headland", xs, ys, hill_height(xs, ys), M["land"])
    tower = Geo()
    x, y = TOWER
    z = hill_height(np.array([x]), np.array([y]))[0] + 0.25
    parts.lathe(tower, (x, y, z), [(2.0, -1.8), (1.75, -0.1), (1.6, 0.02)], 3)
    for k in range(4):
        a, b = 1.15 - k * 0.13, 1.15 - (k + 1) * 0.13
        parts.lathe(tower, (x, y, z + k * 1.5), [(a, 0), (b, 1.5)], k % 2)
    parts.lathe(tower, (x, y, z + 6.0), [(0.95, 0), (0.95, 0.15), (0.5, 0.16), (0.5, 0.95), (0.7, 1.0), (0.05, 1.6)], 2)
    tower.obj("tower", [M["white"], M["coral"], M["navy"], M["stone"]])
    sail = Geo()
    for x, y, size in ((-9.5, 58, 0.8), (-20, 120, 1.1)):
        sail.add([(x, y, SEA + 0.7), (x, y, SEA + 5.2 * size), (x + 2.4 * size, y, SEA + 0.8)], [(0, 1, 2)], 0)
        sail.add([(x - 0.15, y, SEA + 0.7), (x - 0.15, y, SEA + 4.4 * size), (x - 1.5 * size, y, SEA + 0.8)], [(0, 2, 1)], 0)
        sail.add([(x - 1.6, y - 0.4, SEA + 0.6), (x + 2.6, y - 0.4, SEA + 0.6), (x + 2.0, y, SEA - 0.1), (x - 1.0, y, SEA - 0.1)], [(0, 1, 2, 3)], 1)
    sail.obj("sails", [M["cream"], M["navy"]])


def build_boardwalk():
    g = Geo()
    for x in np.arange(-30, 30, 0.27):
        g.box((x, -2.9 + rng.normal() * 0.02, 0.17 + rng.normal() * 0.006), (0.245, 1.75 + rng.normal() * 0.05, 0.055), 0, rng.normal() * 0.012, rng.normal() * 0.012)
    for y in (-3.5, -2.3):
        g.box((0, y, 0.09), (60, 0.1, 0.12), 1)
    for k in range(4):
        x, y = 3.4 + k * 0.1, -4.05 - k * 0.42
        g.box((x, y, ground(x, y) + 0.06), (1.35, 0.3, 0.05), 0, rng.normal() * 0.09)
    g.obj("boardwalk", [M["wood"], M["post"]], bevel=0.008)


def hut(x, y, turn, color, index):
    wide, deep, tall = 1.9, 2.2, 1.9
    spot = parts.Spot(x, y, 0.42, turn)
    g = Geo()
    peak = tall + 0.72
    front = -deep / 2
    gable = lambda u: tall + 0.68 * (1 - abs(2 * u - 1))
    count = 15
    for k in range(count):
        u = (k + 0.5) / count
        px = (u - 0.5) * wide
        paint = 0 if k % 2 or index % 2 else 1
        for side in (front, deep / 2):
            spot.box(g, (px, side, gable(u) / 2), (wide / count * 0.94, 0.05 + rng.uniform(0, 0.012), gable(u)), paint)
    for side in (-1, 1):
        for k in range(9):
            z = (k + 0.5) / 9 * tall
            spot.box(g, (side * wide / 2, 0, z), (0.045, deep, tall / 9 * 1.12), 0, 0, side * -0.09)
        spot.box(g, (side * wide / 2, front - 0.01, tall / 2), (0.1, 0.1, tall), 1)
        slope = math.atan2(peak - tall + 0.06, wide / 2 + 0.2)
        long = math.hypot(wide / 2 + 0.2, peak - tall + 0.06)
        for row in range(6):
            m = (row + 0.5) / 6
            spot.box(g, (side * (wide / 2 + 0.2) * (1 - m), 0, tall - 0.04 + (peak - tall + 0.1) * m + 0.05), (long / 6 * 1.25, deep + 0.5, 0.035), 2, 0, side * (slope - 0.06))
        spot.box(g, (side * (wide / 4 + 0.1), front - 0.23, (tall + peak) / 2 + 0.0), (long, 0.04, 0.13), 1, 0, side * slope)
    door(g, spot, front, index)
    porch(g, spot, front, wide)
    g.obj(f"hut{index}", [M[color], M["white"], M["roof"], M["wood"], M["navy"], M["steel"]], bevel=0.008)


def door(g, spot, front, index):
    wide, tall = 0.92, 1.58
    swing = [0.0, 1.95, 0.0, 0.0][index]
    spot.box(g, (0, front - 0.03, tall / 2), (wide, 0.05, tall), 4)
    for x in (-wide / 2, wide / 2):
        spot.box(g, (x, front - 0.05, tall / 2), (0.08, 0.07, tall + 0.05), 1)
    spot.box(g, (0, front - 0.05, tall + 0.03), (wide + 0.16, 0.07, 0.09), 1)
    c, s = math.cos(swing), math.sin(swing)
    for k in range(6):
        along = (k + 0.5) / 6 * (wide - 0.06)
        spot.box(g, (-wide / 2 + 0.05 + along * c, front - 0.08 - along * s, tall / 2), (wide / 6 * 0.92, 0.04, tall - 0.06), 1 if index % 2 else 0, -swing)
    for z in (0.35, 1.2):
        spot.box(g, (-wide / 2 + 0.05 + wide / 2 * c, front - 0.115 - wide / 2 * s, z), (wide - 0.1, 0.03, 0.09), 1 - index % 2, -swing)
    knob = spot(-wide / 2 + 0.05 + 0.8 * c, front - 0.13 - 0.8 * s, 0.8)
    g.ball(knob, 0.035, 5, 10)


def porch(g, spot, front, wide):
    for k in range(5):
        spot.box(g, (0, front - 0.12 - k * 0.17, -0.03), (wide + 0.16, 0.155, 0.05), 3)
    for x in (-wide / 2, wide / 2):
        spot.tube(g, [(x, front - 0.8, -0.6), (x, front - 0.8, 0.72)], 0.045, 8, 1)
        spot.tube(g, [(x, front - 0.8, 0.68), (x, front, 0.68)], 0.028, 6, 1)
        spot.tube(g, [(x, front - 0.8, 0.36), (x, front, 0.36)], 0.02, 6, 1)
        for y in (-0.2, 0.9):
            spot.tube(g, [(x * 0.94, y, -0.7), (x * 0.94, y, 0)], 0.07, 8, 3)
    spot.box(g, (0, front - 0.98, -0.2), (0.9, 0.22, 0.05), 3)


def build_huts():
    for i, (x, y, turn, color) in enumerate(HUTS):
        hut(x, y, turn, color, i)
    g, flags = Geo(), Geo()
    tops = [(-9.4, -0.6, 3.1), *[tuple(parts.Spot(x, y, 0.42, t)(0, -1.36, 2.6)) for x, y, t, _ in HUTS], (5.6, -0.9, 3.0)]
    for x, y, z in (tops[0], tops[-1]):
        g.tube([(x, y, -0.4), (x, y, z + 0.1)], 0.045, 8, 1)
    for a, b in zip(tops, tops[1:]):
        path = parts.rope(g, a, b, 0.34, 0.01, 0, 15)
        for k in range(1, 14):
            p, lean = path[k], rng.normal() * 0.05
            flags.add([p + (-0.085, 0, 0), p + (0.085, 0, 0), p + (rng.normal() * 0.02, -0.03 + lean, -0.23)], [(0, 1, 2), (2, 1, 0)], k % 3)
    g.obj("lines", [M["rope"], M["white"]])
    flags.obj("flags", [M["cloth"], M["cream"], M["blue"]])


def deck_chair(x, y, turn, stripe):
    z = ground(x, y)
    spot = parts.Spot(x, y, z, turn)
    g = Geo()
    for s in (-0.3, 0.3):
        spot.tube(g, [(s, -0.5, 0.06), (s, 0.55, 0.92)], 0.022, 6, 0)
        spot.tube(g, [(s * 0.9, 0.5, 0.03), (s * 0.9, -0.42, 0.42)], 0.022, 6, 0)
    t = np.linspace(0, 1, 14)
    sag = 0.2 * np.sin(math.pi * np.clip(t * 1.15, 0, 1))
    for k in range(6):
        a, b = -0.27 + k * 0.09, -0.27 + (k + 1) * 0.09
        rows = [spot(px, -0.4 + 0.93 * u, 0.36 + 0.55 * u - d) for px in (a, b) for u, d in zip(t, sag)]
        g.add(rows, [(i, i + 14, i + 15, i + 1) for i in range(13)], 1 + k % 2)
    g.obj("chair", [M["wood"], M[stripe], M["cream"]])


def surf_board():
    g = Geo()
    board = parts.Spot(-4.78, -0.2, 0.0, 0.1)
    t = np.linspace(-1, 1, 25)
    half = 0.27 * (1 - np.abs(t) ** 2.6) ** 0.62 + 0.003
    rim = [board(s * h, 0.16 * (k + 1) + (0.03 if f else 0), 1.12 + 1.05 * k) for f in (0, 1) for s in (-1, 1) for k, h in zip(t, half)]
    faces = [(i, i + 1, i + 26, i + 25) for i in range(24)] + [(i + 50, i + 75, i + 76, i + 51) for i in range(24)]
    g.add(rim, faces + [(i, i + 50, i + 51, i + 1) for i in range(24)] + [(i + 25, i + 26, i + 76, i + 75) for i in range(24)], 0)
    g.obj("board", [M["butter"]])


def buckets():
    pots = Geo()
    for x, y, size, mat in ((3.6, -1.25, 0.17, 0), (6.9, -0.7, 0.15, 1), (2.2, -5.2, 0.16, 0)):
        parts.lathe(pots, (x, y, ground(x, y) if y < -4 else 0.02), [(size * 0.72, 0), (size, size * 1.7), (size * 1.06, size * 1.74), (size * 0.9, size * 1.7), (size * 0.66, 0.1)], mat)
    pots.obj("buckets", [M["coral"], M["steel"]], smooth=True)


def sand_castle():
    castle = Geo()
    x, y = 2.85, -5.35
    z = ground(x, y)
    for dx, dy, size in ((0, 0, 0.2), (0.3, 0.1, 0.14), (-0.27, 0.13, 0.13), (0.08, 0.34, 0.12)):
        parts.lathe(castle, (x + dx, y + dy, z - 0.05), [(size, 0), (size * 0.78, size * 1.8), (size * 0.84, size * 1.82), (size * 0.84, size * 2.1), (size * 0.5, size * 2.1)], 0, 14)
    castle.tube([(x, y, z + 0.3), (x, y, z + 0.62)], 0.008, 5, 1)
    castle.add([(x, y, z + 0.62), (x, y, z + 0.5), (x + 0.15, y, z + 0.56)], [(0, 1, 2), (2, 1, 0)], 2)
    castle.obj("castle", [M["sand"], M["post"], M["cloth"]])


def build_beach_things():
    deck_chair(5.0, -0.5, 0.35, "cloth")
    deck_chair(6.1, -0.2, 0.05, "blue")
    surf_board()
    buckets()
    sand_castle()


def build_groyne():
    g = Geo()
    for k in range(26):
        x, y = -9.6 - k * 0.16, 4.4 + k * 0.82
        top = 0.75 - k * 0.022 + rng.normal() * 0.06
        g.tube([(x, y, -2.4), (x + rng.normal() * 0.03, y, top)], 0.1, 9, 0)
        if k:
            for z in (0.3, 0.02):
                g.box((x + 0.08, y - 0.41, z - k * 0.022), (0.06, 0.84, 0.2), 1, 0.19)
    g.obj("groyne", [M["post"], M["wood"]], bevel=0.01)
    s = Geo()
    for _ in range(46):
        x, y = rng.uniform(-9, 8), rng.uniform(3.8, 10.5)
        parts.stone(s, (x, y, ground(x, y)), rng.uniform(0.05, 0.15), rng, flat=0.5)
    s.obj("pebbles", [M["stone"]])


def build_marram():
    kinds = [plants.tuft(rng, 40, tall, 0.13, 0.011).mesh(f"marram{i}", [M["marram"]]) for i, tall in enumerate((0.75, 1.0, 1.3, 0.55))]
    spots = []
    while len(spots) < 900:
        x, y = rng.uniform(-14, 10), rng.uniform(-13.5, -5.6)
        lush = fbm(np.array([x]), np.array([y]), 15, 0.5, 2)[0]
        if lush > 0.47 + 0.05 * (x > 1.5) - 0.02 * (y + 6):
            spots.append((plants.standing((x, y, ground(x, y) - 0.05), rng, rng.uniform(0.6, 1.05)), len(spots)))
    for _ in range(70):
        x, y = rng.uniform(-9, 5), rng.uniform(1.6, 3.4)
        spots.append((plants.standing((x, y, ground(x, y) - 0.04), rng, rng.uniform(0.4, 0.75)), len(spots)))
    plants.scatter("marram", kinds, spots)
    blooms = [plants.flower(rng, tall, 7, 0.085).mesh(f"bloom{i}", [M["stem"], M["petal"], M["yolk"]]) for i, tall in enumerate((0.42, 0.55, 0.34))]
    spots = []
    for cx, cy, count in ((0.4, -8.6, 16), (4.2, -8.2, 12), (-4.6, -7.4, 14)):
        for _ in range(count):
            x, y = cx + rng.normal() * 0.7, cy + rng.normal() * 0.45
            spots.append((plants.standing((x, y, ground(x, y) - 0.03), rng, rng.uniform(0.8, 1.2), 0.12), len(spots)))
    plants.scatter("bloom", blooms, spots)


def build_whirligig():
    g = Geo()
    g.tube([(5.6, -0.9, 3.1), (5.6, -0.9, 3.3)], 0.02, 6)
    g.obj("whirligig-post", [M["steel"]])


for step in (build_shore, build_far, build_boardwalk, build_huts, build_beach_things, build_groyne, build_marram, build_whirligig):
    step()
    print("built", step.__name__, flush=True)

studio.light(HOUR, SUN_SIDE)
studio.camera(**CAMERA)
studio.finish()
