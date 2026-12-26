"""Create a separate v84 back-hair drape candidate from the untouched v82 GLB.

Design target: a cohesive, rounded rear hair mass that drapes like a soft backpack,
while retaining visible sculpted strand layers. Vertex positions only are adjusted
on selected rear-hair meshes; original vertex groups, weights, armature, actions,
materials, and the source GLB are preserved. Outputs a review BLEND and GLB.
"""
import argparse
import hashlib
import json
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

TARGET_PREFIXES = (
    "Back_Hair_Sculpted_Lock_",
    "Back_Hair_Swept_Secondary_",
    "Long_Hair_L",
    "Long_Hair_R",
    "Long_Hair_Outer_L",
    "Long_Hair_Outer_R",
)
UNDERCOAT_NAME = "Back_Hair_Occipital_Undercoat_Sculpted"
EXPECTED_ACTIONS = None


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True)
    p.add_argument("--out-dir", required=True)
    return p.parse_args(argv)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def glb_json(path):
    with open(path, "rb") as f:
        header = f.read(12)
        if len(header) != 12 or header[:4] != b"glTF":
            raise RuntimeError("Invalid GLB header: " + path)
        version, length = struct.unpack("<II", header[4:])
        if version != 2 or length != os.path.getsize(path):
            raise RuntimeError("Invalid GLB length/version: " + path)
        while f.tell() < length:
            chunk_length, chunk_type = struct.unpack("<II", f.read(8))
            chunk = f.read(chunk_length)
            if chunk_type == 0x4E4F534A:
                return json.loads(chunk.decode("utf-8").rstrip(" \t\r\n\0"))
    raise RuntimeError("GLB JSON chunk missing: " + path)


def weight_signature(meshes):
    rows = []
    for obj in sorted(meshes, key=lambda o: o.name):
        groups = {g.index: g.name for g in obj.vertex_groups}
        per_vertex = []
        for v in obj.data.vertices:
            per_vertex.append(tuple(sorted(
                (groups[g.group], round(g.weight, 7))
                for g in v.groups if g.group in groups
            )))
        rows.append((obj.name, tuple(per_vertex)))
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()


def bone_signature(armatures):
    return {
        obj.name: tuple(sorted((b.name, b.parent.name if b.parent else None)
                               for b in obj.data.bones))
        for obj in armatures
    }


def mesh_counts(meshes):
    return {o.name: (len(o.data.vertices), len(o.data.polygons))
            for o in sorted(meshes, key=lambda x: x.name)}


def smoothstep(a, b, x):
    if b == a:
        return 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def select_targets(meshes):
    chosen = []
    for obj in meshes:
        n = obj.name
        if n == UNDERCOAT_NAME or n.startswith(TARGET_PREFIXES):
            chosen.append(obj)
    if UNDERCOAT_NAME not in {o.name for o in chosen}:
        raise RuntimeError("Rear hair undercoat not found")
    if len([o for o in chosen if o.name.startswith("Back_Hair_Sculpted_Lock_")]) < 8:
        raise RuntimeError("Expected sculpted rear-hair locks were not found")
    return chosen


def deform_back_drape(obj):
    """Add a controlled rearward bulge with a tapered top/bottom profile."""
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    name = obj.name
    if name == UNDERCOAT_NAME:
        strength = 0.135
    elif name.startswith("Back_Hair_Sculpted_Lock_"):
        strength = 0.105
    elif name.startswith("Back_Hair_Swept_Secondary_"):
        strength = 0.065
    elif name.startswith("Long_Hair_Outer_"):
        strength = 0.045
    else:
        strength = 0.040

    inv = obj.matrix_world.inverted()
    changed = 0
    for vertex in obj.data.vertices:
        world = obj.matrix_world @ vertex.co
        z = world.z
        # Keep the scalp attachment stable and taper the lower ends. Peak bulk sits
        # behind the occipital/shoulder area, like a rounded draped hair pack.
        vertical = math.exp(-((z - 1.43) / 0.48) ** 2)
        vertical *= smoothstep(0.72, 1.12, z)
        vertical *= 1.0 - smoothstep(1.86, 2.12, z)

        # Concentrate volume toward the rear-facing center. Edge locks remain visible
        # and form a gently rounded outline rather than a square block.
        x_factor = 1.0 - 0.42 * min(1.0, (abs(world.x) / 0.56) ** 1.55)
        rear_factor = smoothstep(0.12, 0.40, world.y)
        amount = strength * vertical * (0.58 + 0.42 * rear_factor)

        new_world = world.copy()
        new_world.y += amount * x_factor
        # Very slight lateral fullness around the middle of the drape.
        new_world.x *= 1.0 + 0.025 * vertical
        vertex.co = inv @ new_world
        changed += 1
    obj.data.update()
    return changed, strength


def add_hair_modifiers(obj, solidify=False):
    # Make the undercoat a soft, volumetric shell, then relax/subdivide it.
    arm_index = next((i for i, m in enumerate(obj.modifiers)
                      if m.type == "ARMATURE"), len(obj.modifiers))
    if solidify and not any(m.name == "V84_BackDrape_Volume" for m in obj.modifiers):
        mod = obj.modifiers.new("V84_BackDrape_Volume", "SOLIDIFY")
        mod.thickness = 0.055
        mod.offset = 0.35
        mod.use_rim = True
        obj.modifiers.move(len(obj.modifiers) - 1, arm_index)
        arm_index += 1

    if len(obj.data.vertices) >= 200:
        if not any(m.name == "V84_BackDrape_Smooth" for m in obj.modifiers):
            mod = obj.modifiers.new("V84_BackDrape_Smooth", "SMOOTH")
            mod.factor = 0.12
            mod.iterations = 2
            arm_index = next((i for i, m in enumerate(obj.modifiers)
                              if m.type == "ARMATURE"), len(obj.modifiers))
            obj.modifiers.move(len(obj.modifiers) - 1, arm_index)
            arm_index += 1
        if not any(m.name == "V84_BackDrape_Subdivision" for m in obj.modifiers):
            mod = obj.modifiers.new("V84_BackDrape_Subdivision", "SUBSURF")
            mod.subdivision_type = "CATMULL_CLARK"
            mod.levels = 1
            mod.render_levels = 1
            mod.quality = 3
            mod.boundary_smooth = "PRESERVE_CORNERS"
            arm_index = next((i for i, m in enumerate(obj.modifiers)
                              if m.type == "ARMATURE"), len(obj.modifiers))
            obj.modifiers.move(len(obj.modifiers) - 1, arm_index)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup_review():
    scene = bpy.context.scene
    scene.render.engine = (
        "BLENDER_EEVEE_NEXT"
        if "BLENDER_EEVEE_NEXT" in {
            x.identifier for x in scene.render.bl_rna.properties["engine"].enum_items
        } else "BLENDER_EEVEE"
    )
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("JOKO_V84_BackDrape_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48

    collection = bpy.data.collections.new("V84_BACK_DRAPE_REVIEW_ONLY")
    scene.collection.children.link(collection)
    target = Vector((0.0, 0.0, 1.43))
    views = [
        ("front", Vector((0.0, -3.4, 0.08))),
        ("oblique_left", Vector((-2.4, -2.9, 0.08))),
        ("oblique_right", Vector((2.4, -2.9, 0.08))),
        ("side", Vector((3.4, 0.0, 0.08))),
        ("back", Vector((0.0, 3.4, 0.08))),
    ]
    cameras = {}
    for label, direction in views:
        data = bpy.data.cameras.new("V84_BACK_DRAPE_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V84_BACK_DRAPE_" + label.upper(), data)
        collection.objects.link(cam)
        cam.location = target + direction
        aim(cam, target)
        cameras[label] = cam

    for name, loc, energy, size in [
        ("V84_BackDrape_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V84_BackDrape_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V84_BackDrape_Rim", (0.0, 1.8, 2.6), 760, 1.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        collection.objects.link(light)
        light.location = loc
        aim(light, target)
    return scene, cameras


def render_views(scene, cameras, base, suffix):
    outputs = {}
    for label, cam in cameras.items():
        scene.camera = cam
        path = base + "_" + suffix + "_" + label + ".png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if not os.path.isfile(path) or os.path.getsize(path) < 1000:
            raise RuntimeError("Missing render: " + path)
        outputs[label] = os.path.basename(path)
        print("V84_BACK_DRAPE_%s_%s=%s" % (suffix.upper(), label.upper(), path))
    return outputs


def main():
    args = parse_args()
    src = os.path.abspath(args.glb)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    source_hash_before = sha256(src)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    scene = bpy.context.scene
    imported = list(scene.objects)
    meshes = [o for o in imported if o.type == "MESH"]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    if not meshes or len(armatures) != 1:
        raise RuntimeError("Expected mesh objects and exactly one armature")

    targets = select_targets(meshes)
    actions_before = sorted(a.name for a in bpy.data.actions)
    bones_before = bone_signature(armatures)
    counts_before = mesh_counts(meshes)
    weights_before = weight_signature(meshes)
    materials_before = sorted(m.name for m in bpy.data.materials)
    scene, cameras = setup_review()
    base = os.path.join(out_dir, "joko-chan-v84-back-drape")
    render_views(scene, cameras, base, "before")

    changed_vertices = 0
    strengths = {}
    for obj in targets:
        for poly in obj.data.polygons:
            poly.use_smooth = True
        count, strength = deform_back_drape(obj)
        changed_vertices += count
        strengths[obj.name] = strength
        add_hair_modifiers(obj, solidify=(obj.name == UNDERCOAT_NAME))

    # Verify source structure is still present after the localized shape edit.
    if mesh_counts(meshes) != counts_before:
        raise RuntimeError("Mesh vertex/polygon counts unexpectedly changed")
    if weight_signature(meshes) != weights_before:
        raise RuntimeError("Skin weights changed during the back-hair deformation")
    if bone_signature(armatures) != bones_before:
        raise RuntimeError("Armature/bone structure changed")
    actions_after = sorted(a.name for a in bpy.data.actions)
    if actions_after != actions_before:
        raise RuntimeError("Animation action list changed")
    if sorted(m.name for m in bpy.data.materials) != materials_before:
        raise RuntimeError("Material set changed")

    after_views = render_views(scene, cameras, base, "after")
    scene.camera = cameras["side"]
    scene.render.filepath = base + "_after_side.png"
    blend_path = os.path.join(out_dir, "joko-chan-v84-back-drape-candidate.blend")
    glb_path = os.path.join(out_dir, "joko-chan-v84-back-drape-candidate.glb")

    # Export only the character meshes and rig; review cameras/lights remain in BLEND only.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes + armatures:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = armatures[0]
    # Save the fully editable candidate first. The source GLB's imported animation
    # actions are retained in this BLEND even if Blender's GLB exporter encounters
    # an importer/exporter bone-channel edge case.
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    glb_export_status = "exported"
    glb_export_error = None
    try:
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_animations=True,
        )
        if not os.path.isfile(glb_path) or os.path.getsize(glb_path) < 1000:
            raise RuntimeError("GLB exporter did not produce a valid candidate file")
    except Exception as exc:
        glb_export_status = "blocked_by_animation_export"
        glb_export_error = str(exc)
        if os.path.exists(glb_path):
            os.remove(glb_path)

    report = {
        "status": "back_drape_candidate_rendered",
        "source_revision": "v82-face-frame-hugging",
        "source_sha256_before": source_hash_before,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "mesh_count": len(meshes),
        "armature_count": len(armatures),
        "target_mesh_count": len(targets),
        "target_meshes": [o.name for o in targets],
        "modified_vertex_count": changed_vertices,
        "deformation_strength_by_mesh": strengths,
        "shape_description": "rounded rearward bulge with tapered upper/lower profile, preserving layered locks",
        "undercoat_volume_modifier": {
            "name": "V84_BackDrape_Volume",
            "thickness": 0.055,
            "offset": 0.35,
        },
        "actions_before": actions_before,
        "actions_after": actions_after,
        "armature_bones_preserved": True,
        "mesh_vertex_and_polygon_counts_preserved": True,
        "skin_weights_preserved": True,
        "materials_preserved": True,
        "rig_preserved": True,
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "candidate_glb": glb_path if glb_export_status == "exported" else None,\n        "glb_export_status": glb_export_status,\n        "glb_export_error": glb_export_error,
        "review_status": "visual candidate; not yet approved for runtime",
    }
    report_path = os.path.join(out_dir, "joko-chan-v84-back-drape-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V84_BACK_DRAPE_BLEND=" + blend_path)
    print("V84_BACK_DRAPE_GLB_STATUS=" + glb_export_status)\n    if glb_export_error: print("V84_BACK_DRAPE_GLB_ERROR=" + glb_export_error)
    print("V84_BACK_DRAPE_REPORT=" + report_path)


if __name__ == "__main__":
    main()
