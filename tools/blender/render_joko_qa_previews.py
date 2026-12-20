"""Render compact front, three-quarter, and side JPG previews from the latest JOKO-CHAN scene."""
import bpy
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parents[2]
blend_path = root / "joko_chan_blockout.blend"
out_dir = root / "qa-previews"
out_dir.mkdir(exist_ok=True)

if not blend_path.is_file():
    raise RuntimeError(f"Missing Blender scene: {blend_path}")

bpy.ops.wm.open_mainfile(filepath=str(blend_path))
scene = bpy.context.scene
camera = scene.camera
if camera is None:
    raise RuntimeError("The saved scene has no active camera")

target = Vector((0.0, 0.0, 1.75))
views = {
    "front": Vector((0.0, -8.5, 2.2)),
    "three-quarter": Vector((5.5, -7.0, 2.7)),
    "side": Vector((8.5, 0.0, 2.2)),
}

scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.quality = 82
scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.film_transparent = False

for name, position in views.items():
    camera.location = position
    camera.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out_dir / f"{name}.jpg")
    bpy.ops.render.render(write_still=True)
    output = Path(scene.render.filepath)
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"Preview render missing or empty: {output}")
    print(f"PREVIEW_OK {output.name} {output.stat().st_size} bytes")

print("JOKO preview renders completed.")
