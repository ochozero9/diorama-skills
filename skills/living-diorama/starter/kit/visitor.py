import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

name = sys.argv[-1]
source = KIT.parent / "scenes" / name / "visitor.py"
spec = importlib.util.spec_from_file_location("parts", source)
parts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parts)

bpy.ops.wm.read_factory_settings(use_empty=True)
OUT = KIT.parent / "site" / name
NAMES = list(parts.COLORS)
PAINT = {n: i for i, n in enumerate(NAMES)}
LIFT = 0.012
FOLD = math.cos(0.85)
DIRS = [(math.sqrt(1 - z * z) * math.cos(i * 2.4), math.sqrt(1 - z * z) * math.sin(i * 2.4), z) for i, z in enumerate(np.linspace(-0.96, 0.96, 22))]


def solid(geo, bevel):
    ob = geo.obj("part", [bpy.data.materials.new(n) for n in NAMES], smooth=True, bevel=bevel, segments=1)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    around = [[] for _ in me.vertices]
    for p in me.polygons:
        for v in p.vertices:
            around[v].append(p.index)
    return {
        "co": np.array([v.co[:] for v in me.vertices]),
        "tri": [(t.vertices[:], t.polygon_index) for t in me.loop_triangles],
        "normal": np.array([p.normal[:] for p in me.polygons]),
        "area": np.array([p.area for p in me.polygons]),
        "paint": [p.material_index for p in me.polygons],
        "around": around,
    }


def openness(tree, p, n, ground):
    clear, total = 0.0, 0.0
    start = Vector(p + n * LIFT)
    for d in DIRS:
        w = float(np.dot(d, n))
        if w <= 0.05:
            continue
        total += w
        blocked = tree.ray_cast(start, Vector(d), 1.2)[0] is not None
        floor = ground is not None and d[2] < 0 and (p[2] - ground) / -d[2] < 1.4
        clear += 0 if blocked else (0.35 * w if floor else w)
    return clear / max(total, 1e-6)


def corners(m, ground):
    tree = BVHTree.FromPolygons(m["co"].tolist(), [t for t, _ in m["tri"]])
    rows, seen = [], {}
    for tri, face in m["tri"]:
        for v in tri:
            near = [q for q in m["around"][v] if m["normal"][q] @ m["normal"][face] > FOLD]
            n = (m["normal"][near] * m["area"][near, None]).sum(0)
            n = n / (np.linalg.norm(n) + 1e-9)
            key = (v, tuple(np.round(n, 1)))
            if key not in seen:
                seen[key] = openness(tree, m["co"][v], n, ground)
            rows.append((m["co"][v], n, NAMES[m["paint"][face]], seen[key]))
    return rows


def packed(rows, scale):
    data = np.zeros(len(rows), dtype=[("p", "<i2", 4), ("n", "i1", 4), ("c", "u1", 4)])
    data["p"][:, :3] = np.round(np.array([r[0] for r in rows]) / scale * 32767)
    data["n"][:, :3] = np.round(np.array([r[1] for r in rows]) * 31) * 4
    data["p"][:, 3] = [round(r[3] * 24) * 1365 for r in rows]
    data["n"][:, 3] = [round(127 * parts.GLOSS.get(r[2], 0.1)) for r in rows]
    data["c"][:, :3] = [[round(255 * c**0.5) for c in parts.COLORS[r[2]]] for r in rows]
    data["c"][:, 3] = [round(255 * parts.GLOW.get(r[2], 0)) for r in rows]
    unique, back = np.unique(data, return_inverse=True)
    if len(unique) > 65535:
        raise SystemExit(f"Error: one part has {len(unique)} corners. The most is 65535. Split it in two parts.")
    return unique, back.ravel()


def main():
    built = {part: make(PAINT) for part, make in parts.PARTS.items()}
    scale = max(float(np.abs(np.concatenate(g.v)).max()) for g in built.values()) * 1.02
    blob, order, index, vertices, indices = [], [], {}, 0, 0
    for part, geo in built.items():
        unique, back = packed(corners(solid(geo, parts.BEVEL.get(part, 0.008)), parts.GROUND.get(part)), scale)
        print("part", part, len(back) // 3, "triangles")
        index[part] = [indices, len(back), vertices]
        order.append(back.astype("<u2").tobytes())
        blob.append(unique.tobytes())
        vertices += len(unique)
        indices += len(back)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "visitor.bin").write_bytes(b"".join(blob) + b"".join(order))
    (OUT / "visitor.json").write_text(json.dumps({"scale": scale, "vertices": vertices, "indices": indices, "parts": index}))
    print("visitor ready", (OUT / "visitor.bin").stat().st_size // 1024, "KB")


main()
