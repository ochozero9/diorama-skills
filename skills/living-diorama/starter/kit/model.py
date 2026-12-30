import json

import bmesh
import bpy
import numpy as np

GAIN, GAMMA = 2.5, 2.4
SCATTERED, SINGLE = 60000, 4000


def arrays(me):
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    tri = np.empty(len(me.loop_triangles) * 3, dtype=int)
    me.loop_triangles.foreach_get("vertices", tri)
    mat = np.empty(len(me.loop_triangles), dtype=int)
    me.loop_triangles.foreach_get("material_index", mat)
    return co.reshape(-1, 3), tri.reshape(-1, 3), mat


def outward(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def sparse(co, tri, mat, keep, rng):
    if len(tri) <= keep:
        return co, tri, mat
    pick = rng.choice(len(tri), keep, replace=False)
    corners = co[tri[pick]]
    middle = corners.mean(1, keepdims=True)
    grown = middle + (corners - middle) * min(4.0, np.sqrt(len(tri) / keep))
    return grown.reshape(-1, 3), np.arange(keep * 3).reshape(-1, 3), mat[pick]


def simpler(ob, target):
    count = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if count <= target:
        return arrays(ob.data)
    twin = bpy.data.objects.new("twin", bpy.data.meshes.new_from_object(ob))
    bpy.context.scene.collection.objects.link(twin)
    twin.modifiers.new("fewer", "DECIMATE").ratio = target / count
    found = arrays(twin.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bpy.data.objects.remove(twin)
    return found


def placements():
    placed = {}
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        if inst.object.type == "MESH" and not inst.object.hide_render:
            placed.setdefault(inst.object.original.data.name, (inst.object.original, []))[1].append(np.array(inst.matrix_world))
    for ob, spots in placed.values():
        if len(spots) <= 3 and len(ob.data.polygons) < 24000:
            outward(ob)
    return placed


def copies(ob, spots, wanted, rng):
    source = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()) if ob.modifiers else ob
    many = len(spots) > 3
    keep = wanted or (max(6, SCATTERED // len(spots)) if many else SINGLE)
    whole = arrays(source.data) if many else simpler(source, keep)
    bare = ob.data.materials or [bare_material()]
    for m in spots:
        co, tri, mat = sparse(*whole, keep, rng) if many else whole
        yield co @ m[:3, :3].T + m[:3, 3], tri, [bare[min(i, len(bare) - 1)] or bare_material() for i in mat]


def bare_material():
    found = bpy.data.materials.get("bare") or bpy.data.materials.new("bare")
    found.use_nodes = True
    return found


def gather(budget):
    rng = np.random.default_rng(3)
    pieces = []
    for name, (ob, spots) in placements().items():
        keep = next((n for key, n in budget.items() if name.startswith(key)), 0)
        pieces.extend(copies(ob, spots, keep, rng))
    return pieces


def merge(pieces):
    starts = np.cumsum([0] + [len(p[0]) for p in pieces])
    mats = [m for p in pieces for m in p[2]]
    slot = {m: i for i, m in enumerate(dict.fromkeys(mats))}
    me = bpy.data.meshes.new("model")
    tri = np.concatenate([p[1] + k for p, k in zip(pieces, starts)])
    co = np.concatenate([p[0] for p in pieces])
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(tri.size)
    me.loops.foreach_set("vertex_index", tri.ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set("loop_start", np.arange(0, tri.size, 3))
    for m in slot:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", [slot[m] for m in mats])
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), dtype=bool))
    me.update(calc_edges=True)
    me.color_attributes.active_color = me.color_attributes.new("light", "FLOAT_COLOR", "POINT")
    return me, co, tri


def tinted(color, tint):
    return [a * b for a, b in zip(color, tint)]


def tint_glow(mat, tint):
    em = next((n for n in mat.node_tree.nodes if n.type == "EMISSION"), None)
    if not em:
        return
    source = em.inputs[0].links[0].from_node if em.inputs[0].is_linked else None
    slots = [em.inputs[0]] if not source else source.color_ramp.elements if source.type == "VALTORGB" else []
    for slot in slots:
        kind = "color" if source else "default_value"
        setattr(slot, kind, [*tinted(getattr(slot, kind), tint), 1])


def light_all(studio):
    studio.show(None)
    for name, lamps in studio.lights.items():
        for lamp in lamps:
            lamp.data.color = tinted(lamp.data.color, studio.tint.get(name, (1, 1, 1)))
    for mat in [m for m in bpy.data.materials if "group" in m]:
        tint_glow(mat, studio.tint.get(mat["group"], (1, 1, 1)))


def bake(me):
    for ob in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new("model", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.context.scene.cycles.samples = 48
    bpy.context.scene.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "TRANSMISSION", "EMIT"})
    light = np.empty(len(me.vertices) * 4, dtype=np.float32)
    me.color_attributes["light"].data.foreach_get("color", light)
    return light.reshape(-1, 4)[:, :3]


def export(studio):
    me, co, tri = merge(gather(studio.detail))
    light_all(studio)
    light = bake(me)
    span = float(np.abs(co).max()) * 1.001
    packed = np.zeros((len(co), 12), dtype=np.uint8)
    packed[:, :6] = np.round(co / span * 32767).astype("<i2").view(np.uint8).reshape(-1, 6)
    packed[:, 8:11] = np.round(np.clip(light / GAIN, 0, 1) ** (1 / GAMMA) * 255)
    out = studio.home.parents[1] / "site" / studio.home.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.bin").write_bytes(packed.tobytes() + tri.astype("<u4").tobytes())
    about = {"vertices": len(co), "indices": int(tri.size), "span": span, "gain": GAIN, "gamma": GAMMA, "scene": studio.meta}
    (out / "model.json").write_text(json.dumps(about, separators=(",", ":")))
    print("model ready", len(tri), "triangles", (out / "model.bin").stat().st_size // 1024, "KB", flush=True)
