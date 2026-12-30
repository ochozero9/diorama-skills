import bpy
import numpy as np

from pictures import layers

GAP = 0.8


def nearest_around(z):
    small = z[: z.shape[0] // 2 * 2, : z.shape[1] // 2 * 2]
    small = np.minimum(np.minimum(small[::2, ::2], small[1::2, ::2]), np.minimum(small[::2, 1::2], small[1::2, 1::2]))
    pad = np.pad(small, 1, mode="edge")
    h, w = small.shape
    return np.min([pad[y : y + h, x : x + w] for y in range(3) for x in range(3)], axis=0)


def past(first):
    z = nearest_around(np.minimum(layers(first)[1], 900.0)) + GAP
    h, w = z.shape
    image = bpy.data.images.new("past", w, h, float_buffer=True, is_data=True)
    image.pixels.foreach_set(np.repeat(z[::-1, :, None], 4, 2).astype(np.float32).ravel())
    return image


def _math(tree, kind, a, b):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = kind
    for slot, value in zip(node.inputs, (a, b)):
        if isinstance(value, float):
            slot.default_value = value
        else:
            tree.links.new(value, slot)
    return node.outputs[0]


def output_of(mat):
    if not mat.use_nodes or not mat.node_tree:
        return None
    outs = [n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].is_linked]
    return next((n for n in outs if n.is_active_output), outs[0] if outs else None)


def open_material(mat, out, image):
    tree = mat.node_tree
    shown = out.inputs[0].links[0].from_socket
    limit = tree.nodes.new("ShaderNodeTexImage")
    limit.image, limit.interpolation, limit.extension = image, "Closest", "EXTEND"
    tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Window"], limit.inputs[0])
    skip = _math(tree, "LESS_THAN", tree.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"], limit.outputs[0])
    if not mat.get("leafy"):
        skip = _math(tree, "MAXIMUM", skip, tree.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"])
    skip = _math(tree, "MULTIPLY", skip, tree.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"])
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(skip, mix.inputs[0])
    tree.links.new(shown, mix.inputs[1])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs[0])


def open_up(first):
    image = past(first)
    for mat in bpy.data.materials:
        out = output_of(mat)
        if out:
            open_material(mat, out, image)
