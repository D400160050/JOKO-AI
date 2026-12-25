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
    with open(out, "w", encoding="utf-8") as f: json.dump(result, f, indent=2)
    print("V84_DIAGNOSTIC=%s" % out)
    print("meshes=%d hair_meshes=%d actions=%d" % (len(meshes), len(hair), len(actions)))
    for group, names in result["candidate_groups"].items():
        print("%s=%d" % (group, len(names)))

if __name__ == "__main__": main()
