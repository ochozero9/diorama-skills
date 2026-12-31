import sys
from pathlib import Path

import bpy

folder, target, rate = Path(sys.argv[-3]), sys.argv[-2], int(sys.argv[-1])
frames = sorted(folder.glob("film-[0-9]*.jpg"))
scene = bpy.context.scene
strips = scene.sequence_editor_create().strips
first = strips.new_image("film", str(frames[0]), 1, 1)
for frame in frames[1:]:
    first.elements.append(frame.name)
first.frame_final_duration = len(frames)
if (folder / "film-sound.wav").exists():
    strips.new_sound("sound", str(folder / "film-sound.wav"), 2, 1)
size = bpy.data.images.load(str(frames[0])).size
scene.frame_start, scene.frame_end = 1, len(frames)
scene.view_settings.view_transform = "Standard"
scene.sequencer_colorspace_settings.name = "sRGB"
out = scene.render
out.resolution_x, out.resolution_y, out.resolution_percentage = size[0], size[1], 100
out.fps, out.fps_base, out.use_sequencer, out.filepath = rate, 1.0, True, target
out.image_settings.media_type = "VIDEO"
out.image_settings.file_format = "FFMPEG"
video = out.ffmpeg
video.format, video.codec, video.constant_rate_factor, video.ffmpeg_preset = "MPEG4", "H264", "HIGH", "GOOD"
video.audio_codec, video.audio_bitrate, video.audio_mixrate = "AAC", 192, 48000
bpy.ops.render.render(animation=True)
print("reel ready", flush=True)
