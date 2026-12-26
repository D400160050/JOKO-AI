"""Inspect v82 hair topology and spatial layout before localized v84 silhouette edits.

Read-only diagnostic: does not alter or export the source GLB.
"""
import argparse, json, os, sys
import bpy
from mathutils import Vector

TOKENS = ("hair", "bang", "forelock", "fringe", "sideburn", "nape", "lock", "wisp", "ribbon")

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)

def world_bounds(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return {"min": [min(p[i] for p in pts) for i in range(3)],
            "max": [max(p[i] for p in pts) for i in range(3)]}

def main():
    a = parse_args()
    src, out = os.path.abspath(a.glb), os.path.abspath(a.out)
    if not os.path.isfile(src): raise FileNotFoundError(src)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    hair = []
    for o in meshes:
        if not any(t in o.name.lower() for t in TOKENS): continue
        coords = [o.matrix_world @ v.co for v in o.data.vertices]
        local = [v.co for v in o.data.vertices]
        hair.append({
            "name": o.name, "vertices": len(o.data.vertices), "polygons": len(o.data.polygons),
            "bounds_world": world_bounds(o),
            "vertex_extent_world": {
                "min": [min(v[i] for v in coords) for i in range(3)] if coords else [],
                "max": [max(v[i] for v in coords) for i in range(3)] if coords else []},
            "vertex_extent_local": {
                "min": [min(v[i] for v in local) for i in range(3)] if local else [],
                "max": [max(v[i] for v in local) for i in range(3)] if local else []},
            "materials": [m.name if m else None for m in o.data.materials],
            "vertex_groups": [g.name for g in o.vertex_groups],
            "modifiers": [{"name": m.name, "type": m.type,
                           "object": m.object.name if m.type == "ARMATURE" and m.object else None}
                          for m in o.modifiers],
        })
    hair.sort(key=lambda x: x["name"])
    actions = sorted(a.name for a in bpy.data.actions)
    result = {
        "status": "diagnostic_complete",
        "source": os.path.basename(src),
        "source_revision": "v82-face-frame-hugging",
        "mesh_count": len(meshes),
        "armature_count": len([o for o in bpy.context.scene.objects if o.type == "ARMATURE"]),
        "action_names": actions,
        "hair_mesh_count": len(hair),
        "hair_meshes": hair,
        "spatial_anomalies": [
            {
                "name": x["name"],
                "bounds_world": x["vertex_extent_world"],
                "vertices": x["vertices"],
                "vertex_groups": x["vertex_groups"],
                "modifiers": x["modifiers"],
                "reason": "hair mesh center is below world Z=0; inspect for detached or stale geometry"
            }
            for x in hair
            if (x["vertex_extent_world"]["min"] and
                (x["vertex_extent_world"]["min"][2] + x["vertex_extent_world"]["max"][2]) / 2 < 0)
        ],
        "candidate_groups": {
            "front_bangs": [x["name"] for x in hair if any(t in x["name"].lower() for t in ("bang", "forelock", "fringe"))],
            "face_frame": [x["name"] for x in hair if any(t in x["name"].lower() for t in ("face_frame", "cheek", "temple", "sideburn"))],
            "back_layers": [x["name"] for x in hair if any(t in x["name"].lower() for t in ("back_hair", "nape", "occipital"))],
            "long_silhouette": [x["name"] for x in hair if "long_hair" in x["name"].lower()],
        },
        "safety": {"source_modified": False, "geometry_modified": False,
                   "skin_weights_modified": False, "materials_modified": False,
                   "rig_modified": False, "animations_modified": False},
    }

    # Render head-only inspection views so silhouette decisions are based on visible geometry.
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {x.identifier for x in scene.render.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("JOKO_V84_HeadReview_World")
    scene.world.color = (0.018, 0.012, 0.04)
    review = bpy.data.collections.new("V84_HEAD_REVIEW_ONLY")
    scene.collection.children.link(review)
    target = Vector((0.0, 0.0, 1.48))
    views = [
        ("front", Vector((0.0, -2.8, 0.08))),
        ("oblique_left", Vector((-1.9, -2.3, 0.08))),
        ("oblique_right", Vector((1.9, -2.3, 0.08))),
        ("side", Vector((2.8, 0.0, 0.08))),
        ("back", Vector((0.0, 2.8, 0.08))),
    ]
    cameras = {}
    for label, direction in views:
        data = bpy.data.cameras.new("V84_HEAD_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.5
        cam = bpy.data.objects.new("V84_HEAD_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V84_Head_Key", (1.2, -1.8, 2.8), 700, 2.0),
        ("V84_Head_Fill", (-1.8, -1.0, 1.7), 450, 2.2),
        ("V84_Head_Rim", (0.0, 1.8, 2.6), 850, 1.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        review.objects.link(light)
        light.location = loc
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
    renders = {}
    for label, cam in cameras.items():
        scene.camera = cam
        path = os.path.splitext(out)[0] + "_head_" + label + ".png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if not os.path.isfile(path) or os.path.getsize(path) < 1000:
            raise RuntimeError("Missing head inspection render: " + path)
        renders[label] = os.path.basename(path)
        print("V84_HEAD_RENDER_" + label.upper() + "=" + path)
    result["head_inspection_renders"] = renders
    with open(out, "w", encoding="utf-8") as f: json.dump(result, f, indent=2)
    print("V84_DIAGNOSTIC=%s" % out)
    print("meshes=%d hair_meshes=%d actions=%d" % (len(meshes), len(hair), len(actions)))
    for group, names in result["candidate_groups"].items():
        print("%s=%d" % (group, len(names)))

if __name__ == "__main__": main()
