import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pictures import channels, pick, save
from studio import graphics_card

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
card = graphics_card()
scene.cycles.device = "GPU" if card else "CPU"
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = 320, 200
scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
bpy.ops.mesh.primitive_uv_sphere_add()
bpy.ops.object.light_add(type="SUN", rotation=(0.8, 0.2, 0))
bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
scene.camera = bpy.context.object
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "one.exr"
    scene.render.filepath = str(path)
    began = time.time()
    bpy.ops.render.render(write_still=True)
    seconds = time.time() - began
    bright = float(np.max(pick(channels(path), "Combined.R")))
    small = Path(folder) / "one.webp"
    save(small, np.full((8, 8, 3), 90), "webp:88")
    print(f"checkup card={card or 'none'} seconds={seconds:.1f} bright={bright:.2f} webp={small.stat().st_size > 0}")
