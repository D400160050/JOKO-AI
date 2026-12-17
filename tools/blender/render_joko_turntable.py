"""Render front, three-quarter and side review angles for JOKO-CHAN.

Uses the existing scene camera and creates temporary cameras around the character.
The saved .blend is not modified; review images are emitted into the workspace.
"""
import bpy
import math
from mathutils import Vector

scene = bpy.context.scene
target = Vector((0.0, 0.0, 1.75))
original_camera = scene.camera
original_filepath = scene.render.filepath
original_percentage = scene.render.resolution_percentage
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

def make_camera(name, location):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    cam.location = location
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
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
        scene.render.filepath = "//joko_qa_" + label + ".png"
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(cam.data)
finally:
    scene.camera = original_camera
    scene.render.filepath = original_filepath
    scene.render.resolution_percentage = original_percentage
print("Rendered front, three-quarter, and side QA views.")
