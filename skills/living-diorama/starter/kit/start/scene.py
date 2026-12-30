import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kit"))

import look
import plants
from geo import Geo, fbm, grid_mesh
from studio import Studio

rng = np.random.default_rng(7)
studio = Studio(HERE)

HOUR, SUN_SIDE = "HOUR_HERE", "left"
CAMERA = {"at": (-5.0, -21.0, 5.2), "to": (0.6, 1.0, 1.7), "hfov": 38.0, "movement": 0.9, "shape": 1.5}

M = {
    "ground": look.surface("ground", (0.2, 0.22, 0.1), 0.95, 0.45, 1.4, dark=(0.12, 0.1, 0.055), bump=0.5),
    "hill": look.surface("hill", (0.16, 0.2, 0.15), 1.0, 0.3, 0.5),
    "wall": look.surface("wall", (0.62, 0.5, 0.38), 0.8, 0.25, 7, bump=0.25),
    "roof": look.surface("roof", (0.32, 0.12, 0.08), 0.75, 0.4, 9, bump=0.35),
    "grass": look.foliage("grass", [(0.13, 0.2, 0.05), (0.26, 0.28, 0.09), (0.34, 0.3, 0.13)], translucency=0.4),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def height(x, y):
    gentle = (fbm(x, y, 3, 0.16, 4) - 0.5) * 1.6
    calm = smooth(2.5, 6.0, np.hypot(x, y - 1.0))
    return gentle * calm


def ground_at(x, y):
    return float(height(np.array([float(x)]), np.array([float(y)]))[0])


def build_ground():
    xs, ys = np.meshgrid(np.linspace(-60, 60, 600), np.linspace(-26, 60, 430))
    grid_mesh("ground", xs, ys, height(xs, ys), M["ground"])


def build_main_thing():
    g = Geo()
    g.box((0, 1.0, 1.0), (2.6, 2.0, 2.0), 0)
    g.box((0, 1.0, 2.1), (3.0, 2.4, 0.2), 1)
    g.obj("main", [M["wall"], M["roof"]], bevel=0.03)


def build_near():
    kinds = [plants.tuft(rng, 30, tall).mesh(f"grass{i}", [M["grass"]]) for i, tall in enumerate((0.7, 1.0, 1.3))]
    spots = []
    for i in range(420):
        x, y = rng.uniform(-10, 8), rng.uniform(-10.5, -6.5)
        spots.append((plants.standing((x, y, ground_at(x, y) - 0.03), rng, rng.uniform(0.6, 1.1)), i))
    plants.scatter("grass", kinds, spots)


def build_far():
    xs, ys = np.meshgrid(np.linspace(-90, 90, 300), np.linspace(50, 72, 30))
    ridge = fbm(xs, ys * 0.2, 21, 0.06, 4)
    grid_mesh("hill", xs, ys, 11 * ridge * np.sin(np.clip((ys - 50) / 22, 0, 1) * math.pi) ** 0.6 - 1.0, M["hill"])


for step in (build_ground, build_main_thing, build_near, build_far):
    step()
    print("built", step.__name__, flush=True)

studio.light(HOUR, SUN_SIDE)
studio.camera(**CAMERA)
studio.finish()
