import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from pictures import layers, paint, save

build, stage, out = Path(sys.argv[-3]), sys.argv[-2], Path(sys.argv[-1])
GAMMA = 2.4
MAP = 120


def keep(path, img, compression):
    save(path, img, compression)
    print("packed", path.name, path.stat().st_size // 1024, "KB")


def halved(img):
    img = img[: img.shape[0] // 2 * 2, : img.shape[1] // 2 * 2]
    return np.rint((img[::2, ::2] + img[1::2, ::2] + img[::2, 1::2] + img[1::2, 1::2]) / 4)


def keep_both(name, img):
    keep(out / f"{name}.webp", img, "webp:90")
    save(out / "small" / f"{name}.webp", halved(img.astype(np.float32)), "webp:88")


def encoded(rgb, top, rng):
    code = np.clip(rgb / top, 0, 1) ** (1 / GAMMA) * 255
    return np.clip(np.floor(code + rng.random(code.shape[:2])[..., None] * 0.8 + 0.1), 0, 255)


def inverse(z):
    return np.where(z > 1e6, 0, 1 / np.maximum(z, 1e-3))


def disparity(z, near):
    code = np.round(np.clip(inverse(z) / near, 0, 1) * 1023).astype(int)
    return np.stack([code >> 2, (code & 3) * 85, code * 0], -1)


def missing(meta):
    names = [f"{stage}{side}-{name}.exr" for name in meta["groups"] for side in ("", "-behind")]
    return [n for n in names if not (build / n).exists() or (build / n).stat().st_mtime < meta["began"]]


def pack_front(meta, rng):
    plates = {}
    for name in meta["groups"]:
        rgb, z = layers(build / f"{stage}-{name}.exr")
        top = float(max(np.percentile(rgb.max(2), 99.93), min(rgb.max(), 2.4), 0.02))
        keep_both(name, encoded(rgb, top, rng))
        plates[name] = round(top, 5)
    keep_both("paint", np.rint(paint(build / f"{stage}-{meta['groups'][0]}.exr") ** 0.5 * 255))
    return plates, z


def pack_behind(meta, plates, rng):
    for name in meta["groups"]:
        rgb, z = layers(build / f"{stage}-behind-{name}.exr")
        keep(out / f"behind-{name}.webp", encoded(rgb, plates[name], rng), "webp:80")
    first = paint(build / f"{stage}-behind-{meta['groups'][0]}.exr")
    keep(out / "behind-paint.webp", np.rint(first**0.5 * 255), "webp:80")
    return z


def focus_map(z, near):
    h, w = z.shape
    step = max(1, max(h, w) // MAP)
    small = inverse(z)[step // 2 :: step, step // 2 :: step] / near
    return {"w": small.shape[1], "h": small.shape[0], "v": [round(float(v), 3) for v in small.ravel()]}


def open_first(site):
    listed = site.parent / "scenes.js"
    names = json.loads(listed.read_text().removeprefix("export default ").strip().rstrip(";"))
    names = [site.name, *(n for n in names if n != site.name)]
    listed.write_text(f"export default {json.dumps(names)};\n")


def sweep(meta):
    wanted = {*meta["groups"], "paint", "still"}
    for old in [*out.glob("*.webp"), *(out / "small").glob("*.webp")]:
        if old.stem.removeprefix("behind-") not in wanted:
            old.unlink()
    (out / "still.webp").unlink(missing_ok=True)


def main():
    meta = json.loads((build / f"scene-{stage}.json").read_text())
    gone = missing(meta)
    if gone:
        raise SystemExit(f"Error: these pictures are missing or older than the scene: {', '.join(gone)}. Render again first.")
    (out / "small").mkdir(parents=True, exist_ok=True)
    sweep(meta)
    rng = np.random.default_rng(1)
    plates, z = pack_front(meta, rng)
    near = float(inverse(z).max()) * 1.02
    front = disparity(z, near)
    keep(out / "depth.png", front, "zip:9")
    save(out / "small" / "depth.png", front[: front.shape[0] // 2 * 2 : 2, : front.shape[1] // 2 * 2 : 2], "zip:9")
    keep(out / "behind-depth.png", disparity(pack_behind(meta, plates, rng), near), "zip:9")
    meta.update(plates=plates, gamma=GAMMA, nearest=near, stamp=int(time.time()), stage=stage, small=True, focusMap=focus_map(z, near))
    (out / "scene.json").write_text(json.dumps(meta, separators=(",", ":")))
    open_first(out)
    print("pack complete")


main()
