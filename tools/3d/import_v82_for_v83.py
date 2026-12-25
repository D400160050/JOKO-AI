"""Create editable v82 baseline, three review views, and a hair-mesh inventory.

Import-only: no geometry, skin weights, materials, rig, or animation edits.
"""
import argparse
import json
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

def bounds_world(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return {"min": lo, "max": hi}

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

    # Capture the imported hair groups before adding review-only objects.
    hair = []
    for obj in meshes:
        name = obj.name
        if any(token in name.lower() for token in ("hair", "bang", "forelock", "fringe", "sideburn", "nape", "lock")):
            hair.append({
                "name": name,
                "vertices": len(obj.data.vertices),
                "polygons": len(obj.data.polygons),
                "bounds_world": bounds_world(obj),
                "materials": [m.name if m else None for m in obj.data.materials],
                "vertex_groups": [g.name for g in obj.vertex_groups],
                "armature_modifiers": [m.object.name for m in obj.modifiers if m.type == "ARMATURE" and m.object],
            })
    inventory_path = os.path.splitext(out)[0] + "_hair_inventory.json"
    with open(inventory_path, "w", encoding="utf-8") as f:
        json.dump({
            "source": os.path.basename(glb),
            "revision": "v82-face-frame-hugging",
            "mesh_count": len(meshes),
            "armature_count": len(armatures),
            "action_count": len(bpy.data.actions),
            "hair_mesh_count": len(hair),
            "hair_meshes": hair,
        }, f, indent=2)

    lo = [min(bounds_world(o)["min"][i] for o in meshes) for i in range(3)]
    hi = [max(bounds_world(o)["max"][i] for o in meshes) for i in range(3)]
    center = Vector([(lo[i] + hi[i]) * 0.5 for i in range(3)])
    size = max((Vector(hi) - Vector(lo)).length, 1.0)

    review = bpy.data.collections.new("V83_REVIEW_ONLY")
    bpy.context.scene.collection.children.link(review)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("JOKO_V83_Review_World")
    scene.world.color = (0.025, 0.018, 0.055)

    camera_specs = [
        ("FRONT", Vector((0.0, -2.35, 0.08))),
        ("SIDE", Vector((2.35, 0.0, 0.08))),
        ("BACK", Vector((0.0, 2.35, 0.08))),
    ]
    cameras = {}
    for label, direction in camera_specs:
        data = bpy.data.cameras.new("JOKO_V82_" + label + "_Camera")
        data.type = "ORTHO"
        data.ortho_scale = size * 1.12
        cam = bpy.data.objects.new("JOKO_V82_" + label + "_Camera", data)
        review.objects.link(cam)
        cam.location = center + direction * size
        aim(cam, center)
        cameras[label] = cam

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

    scene["joko_source_asset"] = os.path.basename(glb)
    scene["joko_source_revision"] = "v82-face-frame-hugging"
    scene["joko_v83_geometry_modified"] = False
    scene["joko_v83_next_step"] = "Use hair inventory to plan localized strand refinement without altering rigging"

    base = os.path.splitext(out)[0]
    for label, cam in cameras.items():
        scene.camera = cam
        scene.render.filepath = base + "_" + label.lower() + ".png"
        bpy.ops.render.render(write_still=True)
        if not os.path.isfile(scene.render.filepath) or os.path.getsize(scene.render.filepath) == 0:
            raise RuntimeError("Missing review render: " + scene.render.filepath)
        print("JOKO_V82_" + label + "_PREVIEW=" + scene.render.filepath)

    scene.camera = cameras["FRONT"]
    scene.render.filepath = base + "_front.png"
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("JOKO_V82_EDITABLE_BASELINE_SAVED")
    print("meshes=%d armatures=%d actions=%d hair_meshes=%d" % (len(meshes), len(armatures), len(bpy.data.actions), len(hair)))
    print("hair_inventory=%s" % inventory_path)
    print("blend=%s" % out)

if __name__ == "__main__":
    main()
