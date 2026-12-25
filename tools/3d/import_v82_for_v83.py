"""Create an editable Blender baseline from the validated JOKO-CHAN v82 GLB.

Run with Blender 4.2+:
  blender --background --python tools/3d/import_v82_for_v83.py -- --glb /path/to/v82.glb --out /path/to/joko_chan_v82_source.blend

This intentionally does NOT alter mesh geometry, skin weights, materials, rigs, or animation clips.
It creates a review scene and saves an editable .blend so v83 hair refinement can start from v82,
not from the older December 19 blockout.
"""
import argparse
import os
import sys
import bpy
from mathutils import Vector

def args_after_dashes():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--glb", required=True)
    parser.add_argument("--out", required=True)
    return parser.parse_args(argv)

def bounds_world(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    if not points:
        raise RuntimeError("Imported GLB has no mesh geometry")
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

def main():
    args = args_after_dashes()
    glb = os.path.abspath(args.glb)
    out = os.path.abspath(args.out)
    if not os.path.isfile(glb):
        raise FileNotFoundError(glb)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    imported = list(bpy.context.scene.objects)
    meshes = [o for o in imported if o.type == "MESH"]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    if not meshes:
        raise RuntimeError("GLB import completed but no mesh objects were found")

    lo, hi = bounds_world(meshes)
    center = (lo + hi) * 0.5
    size = max((hi - lo).length, 1.0)

    # Keep imported asset untouched; place only review camera and lights in a separate collection.
    review = bpy.data.collections.new("V83_REVIEW_ONLY")
    bpy.context.scene.collection.children.link(review)

    cam_data = bpy.data.cameras.new("JOKO_V83_Review_Camera")
    cam = bpy.data.objects.new("JOKO_V83_Review_Camera", cam_data)
    review.objects.link(cam)
    cam.location = center + Vector((size * 0.12, -size * 2.2, size * 0.10))
    aim(cam, center)
    cam.data.lens = 55
    bpy.context.scene.camera = cam

    for name, offset, energy, radius in [
        ("Key_Light", Vector((1.4, -1.5, 1.8)), 1100, size * 0.9),
        ("Fill_Light", Vector((-1.8, -0.8, 0.5)), 650, size * 1.1),
        ("Rim_Light", Vector((0.2, 1.5, 1.6)), 1250, size * 0.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = radius
        obj = bpy.data.objects.new(name, data)
        review.objects.link(obj)
        obj.location = center + offset * size
        aim(obj, center)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.splitext(out)[0] + "_review.png"
    scene.render.film_transparent = False
    scene.world.color = (0.025, 0.018, 0.055)

    # Keep animation range from imported actions where possible.
    action_frames = []
    for action in bpy.data.actions:
        if action.frame_range:
            action_frames.extend([int(action.frame_range[0]), int(action.frame_range[1])])
    if action_frames:
        scene.frame_start = min(action_frames)
        scene.frame_end = max(action_frames)
        scene.frame_set(scene.frame_start)

    # Save provenance and QA metadata on the scene, without changing the GLB asset.
    scene["joko_source_asset"] = os.path.basename(glb)
    scene["joko_source_revision"] = "v82-face-frame-hugging"
    scene["joko_v83_geometry_modified"] = False
    scene["joko_v83_next_step"] = "Review hair silhouette and refine fringe/side/back flow while preserving skinning and clips"

    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("JOKO_V82_EDITABLE_BASELINE_SAVED")
    print("meshes=%d armatures=%d actions=%d" % (len(meshes), len(armatures), len(bpy.data.actions)))
    print("blend=%s" % out)
    print("review_render=%s" % scene.render.filepath)

if __name__ == "__main__":
    main()
