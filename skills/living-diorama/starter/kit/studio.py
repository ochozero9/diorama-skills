import json
import math
import os
import re
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

import geo
import hours
import look
import peel

PIVOT = 0.93
MOST_GROUPS = 12
TAKEN = ("paint", "depth", "still")
CARDS = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")


def plain(name):
    clean = re.sub(r"[^a-z0-9]", "", name.lower()) or "light"
    return f"{clean}s" if clean in TAKEN else f"g{clean}" if clean[0].isdigit() else clean


def sent(lamp):
    data, spot = lamp.data, lamp.matrix_world.translation
    if data.type == "SUN":
        ahead = lamp.matrix_world.to_quaternion() @ Vector((0, 0, 1))
        return [*ahead, 0], [c * data.energy / math.pi for c in data.color]
    return [*spot, 1], [c * data.energy / math.pi**2 for c in data.color]


def aim(ob, at, to):
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def glow_socket(mat):
    if not mat.use_nodes or not mat.node_tree:
        return None
    for node in mat.node_tree.nodes:
        if node.type == "EMISSION":
            return node.inputs["Strength"]
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value > 0:
            return node.inputs["Emission Strength"]
    return None


def turn_on(prefs, kind):
    try:
        prefs.compute_device_type = kind
    except TypeError:
        return False
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == kind
    return any(device.use for device in prefs.devices)


def graphics_card():
    wanted = os.environ.get("DIORAMA_DEVICE")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    kinds = [wanted] if wanted else CARDS
    return next((k for k in kinds if turn_on(prefs, k)), None)


def given(args, name):
    start = f"--{name}="
    return next((a[len(start) :] for a in args if a.startswith(start)), None)


class Studio:
    def __init__(self, home):
        if bpy.app.version < (5, 0, 0):
            raise SystemExit("Error: this kit needs Blender 5 or newer.")
        args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.home = Path(home)
        self.model = "--model" in args
        self.close = given(args, "close")
        self.stage = "fast" if self.close is not None else "draft" if "--draft" in args or self.model else "full"
        self.hour = "day"
        self.behind = "--behind" in args
        only = given(args, "only")
        self.only = only.split(",") if only else None
        self.since = float(given(args, "since") or 0)
        self.cache = self.home / "build"
        self.cache.mkdir(exist_ok=True)
        self.lights = {}
        self.bulbs = []
        self.tint = {}
        self.detail = {}
        self.meta = {}
        self.world = None
        self.opened = False

    def light(self, hour, side="left"):
        self.hour = hour
        hours.light(self, hour, side)

    def sun(self, group, toward, color, strength, wide=2.0):
        data = bpy.data.lights.new(group, "SUN")
        data.color, data.energy, data.angle = color, strength, math.radians(wide)
        ob = self._place(group, data)
        aim(ob, Vector(toward) * 60, (0, 0, 0))

    def point(self, group, at, color, watts, size):
        data = bpy.data.lights.new(group, "POINT")
        data.color, data.energy, data.shadow_soft_size = color, watts, size
        self._place(group, data).location = at

    def area(self, group, at, to, size, color, watts):
        data = bpy.data.lights.new(group, "AREA")
        data.shape, data.size, data.color, data.energy = "DISK", size, color, watts
        aim(self._place(group, data), at, to)

    def _place(self, group, data):
        ob = bpy.data.objects.new(group, data)
        bpy.context.scene.collection.objects.link(ob)
        self._join(plain(group), ob)
        return ob

    def _join(self, group, ob):
        ob.visible_camera = False
        self.lights.setdefault(group, []).append(ob)

    def bulb(self, at, color, group, light=0.0, size=1.0):
        self.bulbs.append({"p": [round(float(v), 3) for v in at], "c": list(color), "g": plain(group), "s": size})
        if light:
            self.point(group, at, color, light * 6, 0.03)

    def sky(self, group, color, strength=1.0, top=None, clouds=0.0):
        world = bpy.data.worlds.new("sky")
        world.use_nodes = True
        node = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
        node.inputs[0].default_value = (*color, 1)
        if top or clouds:
            look.paint_sky(world.node_tree, node, color, top or color, clouds)
        bpy.context.scene.world = world
        self.world = (plain(group), node, strength)
        above, beside = top or color, color
        self.meta["sky"] = {"g": plain(group), "above": [c * strength for c in above], "beside": [c * strength * 0.6 for c in beside]}

    def open(self, path):
        self.opened = True
        bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()))
        self._lamps_in_file()
        self._glow_in_file()
        self._sky_in_file()

    def _lamps_in_file(self):
        for ob in [o for o in bpy.data.objects if o.type == "LIGHT" and not o.hide_render]:
            group = plain(ob.users_collection[0].name if ob.users_collection else "light")
            self._join(group, ob)
            if group.startswith("bulb"):
                self.bulb(ob.matrix_world.translation, ob.data.color, group)

    def _glow_in_file(self):
        for mat in bpy.data.materials:
            socket = glow_socket(mat)
            if socket and "group" not in mat:
                mat["group"], mat["strength"] = "glow", socket.default_value

    def _sky_in_file(self):
        world = bpy.context.scene.world
        if not (world and world.use_nodes):
            return
        node = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if node:
            self.world = ("sky", node, node.inputs[1].default_value)
            color = [c * node.inputs[1].default_value for c in node.inputs[0].default_value[:3]]
            self.meta["sky"] = {"g": "sky", "above": color, "beside": color}

    def camera_in_file(self, distance, movement=1.0):
        ob = bpy.context.scene.camera
        ahead = ob.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        at = ob.matrix_world.translation
        return {"at": tuple(at), "to": tuple(at + ahead * distance), "hfov": math.degrees(ob.data.angle_x), "movement": movement}

    def camera(self, at, to, hfov, movement=1.0, shape=1.5):
        if not 0.5 <= shape <= 2.4:
            raise SystemExit("Error: the shape is the width divided by the height, from 0.5 to 2.4.")
        half = math.tan(math.radians(hfov) / 2)
        overscan = 1 + 2.25 * movement / (2 * half * math.dist(at, to) * PIVOT)
        hfov = math.degrees(2 * math.atan(half * overscan))
        data = bpy.data.cameras.new("camera")
        data.sensor_fit = "HORIZONTAL"
        data.angle_x = math.radians(hfov)
        data.clip_end = 400
        ob = bpy.data.objects.new("camera", data)
        aim(ob, at, to)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.scene.camera = ob
        self.meta["camera"] = {"at": at, "to": to, "hfov": hfov}
        self.meta["aspect"] = shape
        self.meta["overscan"] = overscan
        self.meta["movement"] = movement
        self.meta["pivot"] = math.dist(at, to) * PIVOT

    def _engine(self):
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        card = graphics_card()
        c = scene.cycles
        c.device = "GPU" if card else "CPU"
        c.samples = 384 if self.stage == "full" else 24
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = bool(card)
        c.max_bounces = 6
        c.transparent_max_bounces = 8
        c.sample_clamp_indirect = 6
        c.blur_glossy = 1.0
        shape = self.meta["aspect"]
        longest = 2640 if self.stage == "full" else 1200
        wide = longest if shape >= 1 else round(longest * shape)
        scene.render.resolution_x, scene.render.resolution_y = wide // 4 * 4, round(wide / shape) // 4 * 4
        scene.render.resolution_percentage = 100
        scene.render.film_transparent = False
        scene.render.use_persistent_data = True
        scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
        scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
        scene.render.image_settings.color_depth = "16"
        scene.view_layers[0].use_pass_z = True
        print("rendering on", card or "the processor, which is slow", flush=True)

    def _open_up(self):
        peel.open_up(self._picture(self.groups()[0], ""))
        bpy.context.scene.render.resolution_percentage = 50
        bpy.context.scene.cycles.transparent_max_bounces = 48
        bpy.context.scene.cycles.samples = max(20, bpy.context.scene.cycles.samples // 2)

    def show(self, group):
        for name, obs in self.lights.items():
            for ob in obs:
                ob.hide_render = group not in (None, name)
        if self.world:
            name, node, strength = self.world
            node.inputs[1].default_value = strength if group in (None, name) else 0
        for mat in bpy.data.materials:
            if "group" in mat:
                glow_socket(mat).default_value = mat["strength"] if group in (None, mat["group"]) else 0

    def groups(self):
        names = list(self.lights)
        if self.world:
            names.append(self.world[0])
        names.extend(plain(mat["group"]) for mat in bpy.data.materials if "group" in mat)
        return list(dict.fromkeys(names))

    def _picture(self, group, side):
        return self.cache / f"{self.stage}{side}-{group}.exr"

    def _due(self, path):
        return not self.since or not path.exists() or path.stat().st_mtime < self.since

    def _describe(self):
        names = self.groups()
        if len(names) > MOST_GROUPS:
            raise SystemExit(f"Error: {len(names)} light groups. A phone can hold {MOST_GROUPS}. Join some of them.")
        if self.hour not in hours.PRINTS:
            raise SystemExit(f"Error: studio.hour is {self.hour!r}. Use one of: {', '.join(hours.PRINTS)}.")
        self.meta.update(groups=names, bulbs=self.bulbs, tint=self.tint, hour=self.hour, lamps=self._lamps(), parts=None if self.opened else geo.made["parts"])

    def _lamps(self):
        bpy.context.view_layer.update()
        big = [(name, *sent(ob)) for name, obs in self.lights.items() for ob in obs if ob.data.type in ("SUN", "AREA")]
        big.sort(key=lambda lamp: -max(lamp[2]) / (400 if lamp[1][3] else 1))
        return [{"g": g, "at": [round(v, 4) for v in at], "c": [round(v, 4) for v in c]} for g, at, c in big[:4]]

    def _remember(self):
        path = self.cache / f"scene-{self.stage}.json"
        began = self.since or time.time()
        if self.only and path.exists():
            began = json.loads(path.read_text())["began"]
        path.write_text(json.dumps({**self.meta, "began": began}))

    def _render(self):
        side = "-behind" if self.behind else ""
        for group in self.only or self.groups():
            path = self._picture(group, side)
            if not self._due(path):
                continue
            self.show(group)
            bpy.context.scene.view_layers[0].use_pass_diffuse_color = group == self.groups()[0]
            bpy.context.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            print("rendered", group, flush=True)

    def _come_closer(self):
        *spot, distance = [float(v) for v in self.close.split(",")]
        view = self.meta["camera"]
        back = (Vector(view["at"]) - Vector(spot)).normalized()
        self.camera(tuple(Vector(spot) + back * distance), tuple(spot), 40, 0.0, self.meta["aspect"])

    def _fast(self):
        import model

        model.light_all(self)
        self.show = lambda group: None
        self.groups = lambda: ["all"]
        self.meta.update(groups=["all"], tint={})
        self._remember()
        self._render()
        print("pictures complete", flush=True)

    def finish(self):
        if "camera" not in self.meta:
            raise SystemExit("Error: there is no camera. Call studio.camera(...) before studio.finish().")
        if self.close:
            self._come_closer()
        self._engine()
        self._describe()
        if self.close is not None:
            self._fast()
            return
        if self.model:
            import model

            model.export(self)
            return
        if self.behind:
            self._open_up()
        else:
            self._remember()
            bpy.ops.wm.save_as_mainfile(filepath=str(self.cache / "scene.blend"), copy=True)
        self._render()
        print("pictures complete", flush=True)
