import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from hours import PRINTS
from pictures import layers, save

build, stage, out = Path(sys.argv[-3]), sys.argv[-2], Path(sys.argv[-1])
meta = json.loads((build / f"scene-{stage}.json").read_text())
FEW = 700
look = PRINTS[meta["hour"]]["print"]


def gather():
    total = 0
    for name in meta["groups"]:
        rgb, z = layers(build / f"{stage}-{name}.exr")
        rgb = rgb * np.array(meta["tint"].get(name, (1, 1, 1)))
        middle, bright, peak = np.percentile(rgb.max(2), (50, 95, 99.9))
        weak = "  (this light hardly shows)" if bright < 0.002 and peak < 0.02 else ""
        print(f"light {name}: middle {middle:.3f}, bright {bright:.3f}, peak {peak:.2f}{weak}")
        total = total + rgb
    return total, z


def basis():
    at, to = np.array(meta["camera"]["at"]), np.array(meta["camera"]["to"])
    back = (at - to) / np.linalg.norm(at - to)
    right = np.cross([0, 0, 1], back)
    right /= np.linalg.norm(right)
    return at, np.stack([right, np.cross(back, right), back])


def add_bulbs(img, z):
    h, w, _ = img.shape
    at, turn = basis()
    wide = math.tan(math.radians(meta["camera"]["hfov"]) / 2)
    ys, xs = np.mgrid[0:h, 0:w]
    for bulb in meta["bulbs"]:
        x, y, back = turn @ (np.array(bulb["p"]) - at)
        px, py = w / 2 * (1 + x / (-back * wide)), h / 2 - w / 2 * y / (-back * wide)
        if back > -0.1 or not (0 <= px < w and 0 <= py < h) or z[int(py), int(px)] < -back - 0.3:
            continue
        size = max(1.2, w * 0.03 * bulb["s"] / -back)
        near = np.s_[max(0, int(py - 5 * size)) : int(py + 5 * size) + 1, max(0, int(px - 5 * size)) : int(px + 5 * size) + 1]
        far = ((xs[near] - px) ** 2 + (ys[near] - py) ** 2) / size**2
        img[near] += np.exp(-far)[..., None] * np.array(bulb["c"]) * 2.5


def printed(light, z):
    near = np.where(z > 1e6, 0, 1 / np.maximum(z, 1e-3))
    share = np.clip((near / near.max() - 0.1) / 0.7, 0, 1)
    fog = (look["haze"] * (1 - share * share * (3 - 2 * share)))[..., None]
    c = 1 - np.exp(-(light * (1 - fog) + np.array(look["mist"]) * fog) * look["exposure"])
    y = (c @ np.array([0.25, 0.62, 0.13]))[..., None]
    c = np.maximum(y + (c - y) * look["color"], 0)
    deep = np.array(look["deep"])
    c = deep + c * (np.array(look["warmth"]) - deep)
    c = c + (c * c * (3 - 2 * c) - c) * look["contrast"]
    return np.clip(c, 0, 1) ** (1 / 2.2)


def warnings(img, z):
    top, low = img.max(2), img.min(2)
    dark, white = (top < 0.055).mean(), (low > 0.97).mean()
    spread = np.subtract(*np.percentile(img.mean(2), (95, 5)))
    near, far = np.percentile(np.minimum(z, 400), (2, 90))
    under = (z[-z.shape[0] // 5 :] > 1e6).mean()
    if dark > 0.35:
        yield f"{dark:.0%} of the picture is almost black. Add light, or make things lighter."
    if white > 0.02:
        yield f"{white:.0%} of the picture is pure white. Make the strongest light weaker."
    if spread < 0.17:
        yield "The picture is flat and gray. It needs a clear light side and a dark side."
    if under > 0.02:
        yield "At the bottom you look past the edge of the ground. Make the ground larger, or tilt the camera up."
    if far / near < 1.7:
        yield "Everything is about equally far away, so the moving focus has little to do. Put something close to the camera and something far behind."
    if near < 2.5:
        yield f"Something is only {near:.1f} units from the camera and may cover the view."


def content(z):
    main_thing = math.dist(meta["camera"]["at"], meta["camera"]["to"])
    if (z < main_thing * 0.76).mean() < 0.03:
        yield "Nothing stands close to the camera. Put plants, a post, a wall or a branch between the camera and the main thing, cut by the edge of the picture."
    if meta["parts"] is not None and meta["parts"] < FEW:
        yield f"The place is built from only {meta['parts']} parts, plants not counted. It will look like toy blocks. Split walls into boards, roofs into rows, and add the small things people leave around."


def main():
    light, z = gather()
    add_bulbs(light, z)
    h, w = z.shape
    side, edge = round(w * (1 - 1 / meta["overscan"]) / 2), round(h * (1 - 1 / meta["overscan"]) / 2)
    shown = np.s_[edge : h - edge, side : w - side]
    img, z = printed(light, z)[shown], z[shown]
    print("distance: near %.1f, middle %.1f, far %.1f" % tuple(np.percentile(np.minimum(z, 999), (1, 50, 99))))
    save(out, np.round(img * 255))
    found = [*warnings(img, z), *content(z)] if stage != "fast" or out.stem == "draft" else []
    for text in found:
        print("warning:", text)
    print("picture", out)


main()
