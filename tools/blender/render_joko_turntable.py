"""Render front, three-quarter and side QA images for JOKO-CHAN."""
import bpy
import os
from mathutils import Vector

scene = bpy.context.scene
target = Vector((0.0, 0.0, 1.75))
original_camera = scene.camera
original_filepath = scene.render.filepath
original_percentage = scene.render.resolution_percentage
output_dir = os.environ.get("GITHUB_WORKSPACE", os.getcwd())
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

def make_camera(name, location):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    data.lens = 58
    return cam

angles = [
    ("front", (0.0, -7.2, 2.35)),
    ("threequarter", (5.5, -5.8, 2.4)),
    ("side", (7.2, 0.0, 2.35)),
]
try:
    for label, loc in angles:
        cam = make_camera("JOKO_QA_" + label, loc)
        scene.camera = cam
        scene.render.filepath = os.path.join(output_dir, "joko_qa_" + label)
        bpy.ops.render.render(write_still=True)
        expected = scene.render.filepath + ".png"
        if not os.path.isfile(expected):
            raise RuntimeError("Expected QA render was not created: " + expected)
        print("QA_RENDER_OK:", expected)
        camera_data = cam.data
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(camera_data)
finally:
    scene.camera = original_camera
    scene.render.filepath = original_filepath
    scene.render.resolution_percentage = original_percentage
print("Rendered all three JOKO-CHAN QA views.")
