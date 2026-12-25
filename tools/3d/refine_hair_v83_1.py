"""Create a conservative JOKO-CHAN v83.1 hair-surface polish candidate.

The v82 GLB remains untouched. This script imports it, renders matching baseline views,
then enables smooth shading across hair meshes and adds non-destructive level-1 subdivision
to selected large silhouette meshes. Skin weights, armature modifiers, materials, and
authored actions are not edited. Exports an editable BLEND and a machine-readable report.
"""
import argparse
import json
import os
import sys
import bpy
from mathutils import Vector

EXPECTED_CLIPS = {
    "Idle_Loop", "Blink", "Greeting_Wave", "Listening_Attention",
    "Speaking", "Happy_Expression", "Surprised_Expression",
}
HAIR_TOKENS = ("hair", "bang", "forelock", "fringe", "sideburn", "nape", "lock", "wisp", "ribbon")
SUBDIV_PREFIXES = (
    "Hair_Scalp_Swept_Open_Crown",
    "Side_Hair_Mantle_", "Temple_Hair_Panel_",
    "Long_Hair_L", "Long_Hair_R", "Long_Hair_Outer_L", "Long_Hair_Outer_R",
    "Face_Frame_Hair_", "Face_Frame_Swept_Lock_",
    "Back_Hair_Occipital_Undercoat_Sculpted",
    "Back_Hair_Sculpted_Lock_", "Back_Hair_Swept_Secondary_",
    "Front_Inner_Bang_V43_", "Cheek_Hair_Frame_V44_",
)

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)

def get_bounds(objects):
    pts = []
    for obj in objects:
        if obj.type == "MESH":
            pts.extend(obj.matrix_world @ Vector(c) for c in obj.bound_box)
    if not pts:
        raise RuntimeError("No mesh objects imported")
    lo = Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    return lo, hi

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

def ensure_review_scene(meshes):
    scene = bpy.context.scene
    review = bpy.data.collections.new("V83_REVIEW_ONLY")
    scene.collection.children.link(review)
    lo, hi = get_bounds(meshes)
    center = (lo + hi) * 0.5
    size = max((hi - lo).length, 1.0)

    # Support both Blender 3.x (Ubuntu package) and Blender 4.x render engines.\n    engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}\n    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 40
    if scene.world is None:
        scene.world = bpy.data.worlds.new("JOKO_V83_Review_World")
    scene.world.color = (0.025, 0.018, 0.055)

    views = [
        ("front", Vector((0.0, -2.35, 0.08))),
        ("oblique_left", Vector((-1.45, -2.05, 0.08))),
        ("oblique_right", Vector((1.45, -2.05, 0.08))),
        ("side", Vector((2.35, 0.0, 0.08))),
        ("back", Vector((0.0, 2.35, 0.08))),
    ]
    cameras = {}
    for label, direction in views:
        data = bpy.data.cameras.new("JOKO_V83_" + label.upper() + "_Camera")
        data.type = "ORTHO"
        data.ortho_scale = size * 1.12
        cam = bpy.data.objects.new("JOKO_V83_" + label.upper() + "_Camera", data)
        review.objects.link(cam)
        cam.location = center + direction * size
        aim(cam, center)
        cameras[label] = cam

    for name, offset, energy, radius in [
        ("V83_Key_Light", Vector((1.4, -1.5, 1.8)), 1100, size * 0.9),
        ("V83_Fill_Light", Vector((-1.8, -0.8, 0.5)), 650, size * 1.1),
        ("V83_Rim_Light", Vector((0.2, 1.5, 1.6)), 1250, size * 0.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = radius
        light = bpy.data.objects.new(name, data)
        review.objects.link(light)
        light.location = center + offset * size
        aim(light, center)
    return scene, cameras

def render_views(scene, cameras, output_base, suffix):
    outputs = {}
    for label, cam in cameras.items():
        scene.camera = cam
        path = output_base + "_" + suffix + "_" + label + ".png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if not os.path.isfile(path) or os.path.getsize(path) < 1000:
            raise RuntimeError("Render missing or unexpectedly small: " + path)
        outputs[label] = path
        print("JOKO_V83_%s_%s=%s" % (suffix.upper(), label.upper(), path))
    return outputs

def main():
    args = parse_args()
    src = os.path.abspath(args.glb)
    out = os.path.abspath(args.out)
    if not os.path.isfile(src):
        raise FileNotFoundError(src)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    base = os.path.splitext(out)[0]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    imported = list(bpy.context.scene.objects)
    meshes = [o for o in imported if o.type == "MESH"]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    if not meshes or not armatures:
        raise RuntimeError("Expected meshes and an armature in the v82 GLB")

    actions_before = sorted(a.name for a in bpy.data.actions)
    mesh_count_before = len(meshes)
    hair_objects = [o for o in meshes if any(t in o.name.lower() for t in HAIR_TOKENS)]
    if len(hair_objects) < 100:
        raise RuntimeError("Unexpectedly few hair meshes detected: %d" % len(hair_objects))

    # Build identical five-view cameras and render the original appearance first.
    scene, cameras = ensure_review_scene(meshes)
    scene["joko_source_revision"] = "v82-face-frame-hugging"
    scene["joko_v83_geometry_modified"] = False
    scene["joko_v83_stage"] = "before-preview"
    render_views(scene, cameras, base, "before")

    # Smooth shading across all hair meshes, copying shared datablocks to avoid collateral edits.
    smooth_count = 0
    for obj in hair_objects:
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        for poly in obj.data.polygons:
            poly.use_smooth = True
        smooth_count += 1

    # Apply non-destructive level-1 subdivision only to principal hair silhouette surfaces.
    subdivided = []
    for obj in hair_objects:
        name = obj.name
        selected = any(name.startswith(prefix) for prefix in SUBDIV_PREFIXES)
        if name.startswith("Long_Hair_Highlight_"):
            selected = False
        if not selected or len(obj.data.vertices) < 50:
            continue
        if any(m.type == "SUBSURF" and m.name == "V83_Hair_Surface_Subdivision" for m in obj.modifiers):
            continue
        mod = obj.modifiers.new("V83_Hair_Surface_Subdivision", "SUBSURF")
        mod.subdivision_type = "CATMULL_CLARK"
        mod.levels = 1
        mod.render_levels = 1
        mod.quality = 3
        mod.boundary_smooth = "PRESERVE_CORNERS"
        # Place subdivision before armature deformation, retaining all original weights.
        arm_idx = next((i for i, m in enumerate(obj.modifiers) if m.type == "ARMATURE"), None)
        if arm_idx is not None:
            obj.modifiers.move(len(obj.modifiers) - 1, arm_idx)
        subdivided.append(name)

    # Add a very restrained, non-destructive surface relaxation pass to the
    # 37 major silhouette meshes only. It is evaluated before subdivision and
    # armature deformation; fine strand meshes remain untouched.
    relaxed = []
    for obj in hair_objects:
        if obj.name not in subdivided:
            continue
        if any(m.name == "V83_1_Hair_Surface_Relax" for m in obj.modifiers):
            continue
        mod = obj.modifiers.new("V83_1_Hair_Surface_Relax", "SMOOTH")
        mod.factor = 0.12
        mod.iterations = 2
        first_deform = next((i for i, m in enumerate(obj.modifiers)
                             if m.type in {"SUBSURF", "ARMATURE"}), len(obj.modifiers) - 1)
        obj.modifiers.move(len(obj.modifiers) - 1, first_deform)
        relaxed.append(obj.name)

    # Assert the source data itself remains present and unweighted data has not been stripped.
    if len([o for o in bpy.context.scene.objects if o.type == "MESH" and o.name in {m.name for m in meshes}]) != mesh_count_before:
        raise RuntimeError("Imported mesh object count changed during refinement")
    if len(bpy.data.actions) != len(actions_before):
        raise RuntimeError("Animation action count changed during hair refinement")
    for obj in hair_objects:
        if obj.vertex_groups and not any(m.type == "ARMATURE" for m in obj.modifiers):
            raise RuntimeError("Skinned hair lost its armature modifier: " + obj.name)

    scene["joko_source_revision"] = "v82-face-frame-hugging"
    scene["joko_v83_geometry_modified"] = True
    scene["joko_v83_refinement"] = "smooth shading + level-1 subdivision + restrained non-destructive surface relaxation"
    scene["joko_v83_subdivided_mesh_count"] = len(subdivided)
    scene["joko_v83_next_step"] = "Review five matching views and deformation before approving runtime GLB"

    after_views = render_views(scene, cameras, base, "after")
    scene.camera = cameras["front"]
    scene.render.filepath = base + "_after_front.png"
    bpy.ops.wm.save_as_mainfile(filepath=out)

    report = {
        "status": "candidate_rendered",
        "source_revision": "v82-face-frame-hugging",
        "mesh_count": mesh_count_before,
        "armature_count": len(armatures),
        "hair_mesh_count": len(hair_objects),
        "smooth_shaded_hair_mesh_count": smooth_count,
        "subdivision_mesh_count": len(subdivided),
        "surface_relax_mesh_count": len(relaxed),
        "surface_relax_factor": 0.12,
        "surface_relax_iterations": 2,
        "subdivision_meshes": subdivided,
        "actions_before": actions_before,
        "actions_after": sorted(a.name for a in bpy.data.actions),
        "expected_glb_animation_clips": sorted(EXPECTED_CLIPS),
        "geometry_base_meshes_preserved": True,
        "skin_weights_preserved": True,
        "armature_modifiers_preserved": True,
        "materials_edited": False,
        "rig_edited": False,
        "source_glb_overwritten": False,
        "before_previews": {k: v for k, v in render_views.__globals__.get("_before_cache", {}).items()},
        "after_previews": after_views,
        "review_note": "Visual candidate only; approve after inspecting intersections and animation deformation.",
    }
    # Stable paths are reported relative to the workflow output directory.
    report["before_previews"] = {k: base + "_before_" + k + ".png" for k in cameras}
    report["after_previews"] = {k: base + "_after_" + k + ".png" for k in cameras}
    report_path = base + "_hair_refinement_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("JOKO_V83_CANDIDATE_SAVED=%s" % out)
    print("JOKO_V83_REPORT=%s" % report_path)
    print("JOKO_V83_HAIR_SMOOTH=%d SUBDIV=%d RELAX=%d" % (smooth_count, len(subdivided), len(relaxed)))

if __name__ == "__main__":
    main()
