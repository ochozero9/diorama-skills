import bpy


def _node(tree, kind, **inputs):
    node = tree.nodes.new(kind)
    for key, value in inputs.items():
        node.inputs[key.replace("_", " ")].default_value = value
    return node


def _ramp(tree, stops):
    node = tree.nodes.new("ShaderNodeValToRGB")
    ramp = node.color_ramp
    while len(ramp.elements) < len(stops):
        ramp.elements.new(0.5)
    for el, (pos, col) in zip(ramp.elements, stops):
        el.position = pos
        el.color = (*col, 1)
    return node


def _start(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    return mat, tree, tree.nodes.new("ShaderNodeOutputMaterial")


def _bump(tree, texture, bsdf, strength, distance):
    bump = _node(tree, "ShaderNodeBump", Strength=strength, Distance=distance)
    tree.links.new(texture.outputs[0], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])


def surface(name, color, rough=0.7, noise=0.0, scale=8.0, dark=None, bump=0.0, metal=0.0):
    mat, tree, out = _start(name)
    bsdf = _node(tree, "ShaderNodeBsdfPrincipled", Roughness=rough, Metallic=metal)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    tree.links.new(bsdf.outputs[0], out.inputs[0])
    if not (noise or bump):
        return mat
    coord = tree.nodes.new("ShaderNodeTexCoord")
    tex = _node(tree, "ShaderNodeTexNoise", Scale=scale, Detail=8.0, Roughness=0.65)
    tree.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    if noise:
        ramp = _ramp(tree, [(0.36, dark or tuple(c * (1 - noise) for c in color)), (0.64, color)])
        tree.links.new(tex.outputs[0], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    if bump:
        _bump(tree, tex, bsdf, bump, 0.05)
    return mat


def foliage(name, colors, rough=0.55, translucency=0.25):
    mat, tree, out = _start(name)
    info = tree.nodes.new("ShaderNodeObjectInfo")
    ramp = _ramp(tree, [(i / max(1, len(colors) - 1), c) for i, c in enumerate(colors)])
    tree.links.new(info.outputs["Random"], ramp.inputs[0])
    bsdf = _node(tree, "ShaderNodeBsdfPrincipled", Roughness=rough)
    trans = tree.nodes.new("ShaderNodeBsdfTranslucent")
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = translucency
    tree.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    tree.links.new(ramp.outputs[0], trans.inputs[0])
    tree.links.new(bsdf.outputs[0], mix.inputs[1])
    tree.links.new(trans.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs[0])
    mat["leafy"] = True
    return mat


def covered_rock(name, cover, rock=((0.03, 0.032, 0.036), (0.13, 0.13, 0.135), (0.3, 0.3, 0.3)), scale=2.4):
    mat, tree, out = _start(name)
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Normal"], sep.inputs[0])
    big = _node(tree, "ShaderNodeTexNoise", Scale=scale, Detail=10.0, Roughness=0.72)
    pits = _node(tree, "ShaderNodeTexNoise", Scale=scale * 3.8, Detail=9.0, Roughness=0.78)
    for tex in (big, pits):
        tree.links.new(geo.outputs["Position"], tex.inputs["Vector"])
    stone = _ramp(tree, list(zip((0.33, 0.45, 0.62), rock)))
    tree.links.new(pits.outputs[0], stone.inputs[0])
    add = tree.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.55
    tree.links.new(big.outputs[0], add.inputs[0])
    tree.links.new(sep.outputs["Z"], add.inputs[2])
    mask = _ramp(tree, [(0.7, (0, 0, 0)), (0.98, (1, 1, 1))])
    tree.links.new(add.outputs[0], mask.inputs[0])
    top = _ramp(tree, [(0.35, tuple(c * 0.55 for c in cover)), (0.65, cover)])
    tree.links.new(pits.outputs[0], top.inputs[0])
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    tree.links.new(mask.outputs[0], mix.inputs[0])
    tree.links.new(stone.outputs[0], mix.inputs[6])
    tree.links.new(top.outputs[0], mix.inputs[7])
    bsdf = _node(tree, "ShaderNodeBsdfPrincipled", Roughness=0.85)
    tree.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    _bump(tree, pits, bsdf, 0.75, 0.12)
    tree.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def water(name, color=(0.012, 0.026, 0.045), rough=0.09, ripple=0.35, scale=1.6):
    mat, tree, out = _start(name)
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    stretch = _node(tree, "ShaderNodeMapping", Scale=(0.55, 1.5, 1.0))
    tex = _node(tree, "ShaderNodeTexNoise", Scale=scale, Detail=4.0, Roughness=0.5)
    tree.links.new(geo.outputs["Position"], stretch.inputs["Vector"])
    tree.links.new(stretch.outputs[0], tex.inputs["Vector"])
    bsdf = _node(tree, "ShaderNodeBsdfPrincipled", Roughness=rough, IOR=1.33)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    _bump(tree, tex, bsdf, ripple, 0.08)
    tree.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def lace(name, color, holes=0.5, scale=2.2):
    mat, tree, out = _start(name)
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    tex = _node(tree, "ShaderNodeTexNoise", Scale=scale, Detail=9.0, Roughness=0.7, Distortion=0.8)
    tree.links.new(geo.outputs["Position"], tex.inputs["Vector"])
    mask = _ramp(tree, [(holes - 0.03, (0, 0, 0)), (holes + 0.06, (1, 1, 1))])
    tree.links.new(tex.outputs[0], mask.inputs[0])
    bsdf = _node(tree, "ShaderNodeBsdfPrincipled", Roughness=0.8)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(mask.outputs[0], mix.inputs[0])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    tree.links.new(bsdf.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs[0])
    mat["leafy"] = True
    return mat


def glow(name, group, color, strength, uneven=0.0, scale=1.6):
    mat, tree, out = _start(name)
    em = tree.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = strength
    if uneven:
        geo = tree.nodes.new("ShaderNodeNewGeometry")
        tex = _node(tree, "ShaderNodeTexNoise", Scale=scale, Detail=2.0, Roughness=0.4)
        tree.links.new(geo.outputs["Position"], tex.inputs["Vector"])
        low = tuple(c * (1 - uneven) for c in color)
        ramp = _ramp(tree, [(0.34, low), (0.66, color)])
        tree.links.new(tex.outputs[0], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], em.inputs[0])
    tree.links.new(em.outputs[0], out.inputs[0])
    mat["group"] = group
    mat["strength"] = strength
    return mat


def paint_sky(tree, background, low, top, clouds):
    coord = tree.nodes.new("ShaderNodeTexCoord")
    parts = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(coord.outputs["Generated"], parts.inputs[0])
    middle = tuple((a + b) / 2 for a, b in zip(low, top))
    ramp = _ramp(tree, [(0.0, low), (0.13, middle), (0.38, top)])
    tree.links.new(parts.outputs["Z"], ramp.inputs[0])
    shown = ramp.outputs[0]
    if clouds:
        flat = _node(tree, "ShaderNodeMapping", Scale=(1.6, 1.6, 7.0))
        tex = _node(tree, "ShaderNodeTexNoise", Scale=2.3, Detail=7.0, Roughness=0.55)
        tree.links.new(coord.outputs["Generated"], flat.inputs["Vector"])
        tree.links.new(flat.outputs[0], tex.inputs["Vector"])
        mask = _ramp(tree, [(0.62 - 0.2 * clouds, (0, 0, 0)), (0.85 - 0.2 * clouds, (1, 1, 1))])
        tree.links.new(tex.outputs[0], mask.inputs[0])
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        soft = tree.nodes.new("ShaderNodeMath")
        soft.operation = "MULTIPLY"
        soft.inputs[1].default_value = 0.75
        tree.links.new(mask.outputs[0], soft.inputs[0])
        tree.links.new(soft.outputs[0], mix.inputs[0])
        tree.links.new(shown, mix.inputs[6])
        bright = max(low)
        mix.inputs[7].default_value = (*(0.35 * c + 0.7 * bright for c in low), 1)
        shown = mix.outputs[2]
    tree.links.new(shown, background.inputs[0])
