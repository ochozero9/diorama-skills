import numpy as np
import OpenImageIO as oiio


def channels(path):
    found = {}
    for i in range(oiio.ImageBuf(str(path)).nsubimages):
        buf = oiio.ImageBuf(str(path), i, 0)
        px = buf.get_pixels(oiio.FLOAT)
        for k, name in enumerate(buf.spec().channelnames):
            found[name] = px[:, :, k]
    return found


def pick(found, end):
    return next((v for n, v in found.items() if n.endswith(end)), None)


def layers(path):
    found = channels(path)
    return np.stack([pick(found, f"Combined.{c}") for c in "RGB"], -1), pick(found, "Depth.Z")


def paint(path):
    found = channels(path)
    parts = [pick(found, f"Diffuse Color.{c}") for c in "RGB"]
    if parts[0] is None:
        raise SystemExit(f"Error: {path.name} holds no paint colors. Render all pictures again.")
    return np.clip(np.stack(parts, -1), 0, 1)


def save(path, img, compression=None):
    h, w, c = img.shape
    spec = oiio.ImageSpec(w, h, c, oiio.UINT8)
    if compression:
        spec["Compression"] = compression
    buf = oiio.ImageBuf(spec)
    buf.set_pixels(oiio.ROI(), img.astype(np.uint8))
    if not buf.write(str(path)):
        raise SystemExit(f"Error: {path.name} could not be written. {buf.geterror()}")
