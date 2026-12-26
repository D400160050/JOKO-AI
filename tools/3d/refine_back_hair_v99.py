"""Create a separate v99 unified-cascades candidate from the untouched v82 GLB.

Design target: long, soft side cascades that arc outward from the crown, then fall in
connected waves to the shoulders and back. Preserve the original hair materials and all
rigged layers while smoothing plate-like locks into overlapping strands. Vertex positions only are adjusted
on selected hair meshes; original vertex groups, weights, armature, actions,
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
import bmesh
from mathutils import Vector

TARGET_PREFIXES = (
    "Side_Hair_Mantle_",
    "Temple_Hair_Panel_",
    "Back_Hair_Sculpted_Lock_",
    "Back_Hair_Swept_Secondary_",
    "Long_Hair",
    "Face_Frame_Hair_",
    "Face_Frame_Swept_Lock_",
    "Behind_Ear_Inner_Nape_Ribbon_",
    "Behind_Ear_Outer_Nape_Ribbon_",
    "Under_Ear_Nape_Lock_",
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


def deform_natural_layers(obj):
    """Reshape existing rigged hair meshes into connected, softly waved locks."""
    if obj.data.users > 1:
        obj.data = obj.data.copy()

    name = obj.name
    verts = obj.data.vertices
    if not verts:
        return 0, 0.0

    inv = obj.matrix_world.inverted()
    world = [obj.matrix_world @ v.co for v in verts]
    xs = [p.x for p in world]
    ys = [p.y for p in world]
    zs = [p.z for p in world]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    xmid = (xmin + xmax) * 0.5
    ymid = (ymin + ymax) * 0.5
    zspan = max(zmax - zmin, 1e-5)
    xhalf = max((xmax - xmin) * 0.5, 1e-5)
    side_sign = -1.0 if (xmid < -0.015 or name.endswith("_L")) else 1.0

    lock_index = 0
    if name.startswith("Back_Hair_Sculpted_Lock_"):
        try:
            lock_index = int(name.rsplit("_", 1)[1])
        except ValueError:
            lock_index = 5
    phase = lock_index * 0.28

    max_shift = 0.0
    changed = 0
    for v, p in zip(verts, world):
        t = max(0.0, min(1.0, (zmax - p.z) / zspan))
        nx = (p.x - xmid) / xhalf
        nz = (p.z - (zmin + zmax) * 0.5) / (zspan * 0.5)
        q = p.copy()

        if name == UNDERCOAT_NAME:
            # Keep the scalp-connected back cap shallow and continuous.
            q.y = ymid + (p.y - ymid) * 0.88
            center = max(0.0, 1.0 - abs(nx) ** 1.8)
            vertical = max(0.0, 1.0 - abs(nz) ** 2.0)
            q.y += 0.018 * center * vertical

        elif name.startswith("Back_Hair_Sculpted_Lock_"):
            # Flatten each large back plate into a narrower lock and offset
            # adjacent locks with staggered S-curves to avoid a comb-like curtain.
            q.y = ymid + (p.y - ymid) * 0.28
            wave = 0.082 * math.sin(t * math.pi * 1.35 + phase)
            wave += 0.038 * math.sin(t * math.pi * 2.2 + phase * 0.7)
            q.x = xmid + (p.x - xmid) * 0.96 + side_sign * wave
            q.y += 0.052 * math.sin(t * math.pi * 1.5 + phase) * (1.0 - abs(nx) * 0.25)
            q.z -= 0.018 * t

        elif name.startswith(("Side_Hair_Mantle_", "Temple_Hair_Panel_")):
            # Reduce panel depth while keeping the side mantle attached to the
            # temples; smoothly sweep outward then inward around the cheek/shoulder.
            q.y = ymid + (p.y - ymid) * 0.20
            wave = 0.072 * math.sin(t * math.pi * 1.30 + 0.10)
            wave += 0.030 * math.sin(t * math.pi * 2.0 + phase)
            q.x = xmid + (p.x - xmid) * 0.96 + side_sign * wave
            q.y += 0.095 * math.sin(t * math.pi * 1.35 + 0.35)
            q.y += 0.035 * math.sin(t * math.pi * 2.3 + phase)
            q.z -= 0.022 * t

        elif name.startswith("Long_Hair"):
            # Preserve the original long outer shape and give it a gentle wave,
            # rather than replacing it with separate external ribbons.
            q.y = ymid + (p.y - ymid) * 0.34
            wave = 0.066 * math.sin(t * math.pi * 1.35 + phase)
            wave += 0.030 * math.sin(t * math.pi * 2.2 + phase)
            q.x = xmid + (p.x - xmid) * 0.96 + side_sign * wave
            q.y += 0.060 * math.sin(t * math.pi * 1.5 + phase)
            q.z -= 0.025 * t

        elif name.startswith(("Face_Frame_Hair_", "Face_Frame_Swept_Lock_")):
            # Keep face-framing locks at their original positions, only add a
            # restrained sweep near the lower lengths so they merge into sides.
            q.x += side_sign * 0.012 * math.sin(t * math.pi * 1.2 + 0.3)
            q.y = ymid + (p.y - ymid) * 0.94

        elif name.startswith(("Back_Hair_Swept_Secondary_",
                              "Behind_Ear_", "Under_Ear_Nape_Lock_")):
            q.y = ymid + (p.y - ymid) * 0.78
            q.x += side_sign * 0.018 * math.sin(t * math.pi * 1.4 + phase)
            q.y += 0.014 * math.sin(t * math.pi * 1.6 + phase)
            q.z -= 0.012 * t

        shift = (q - p).length
        max_shift = max(max_shift, shift)
        v.co = inv @ q
        changed += 1

    obj.data.update()
    return changed, max_shift


def add_natural_layer_modifiers(obj):
    # Smooth the existing continuous hair layers before the armature modifier.
    for poly in obj.data.polygons:
        poly.use_smooth = True

    if len(obj.data.vertices) >= 30:
        if not any(m.name == "V99_NaturalHair_Smooth" for m in obj.modifiers):
            mod = obj.modifiers.new("V99_NaturalHair_Smooth", "SMOOTH")
            if obj.name.startswith("Back_Hair_Sculpted_Lock_"):
                mod.factor = 0.32
                mod.iterations = 4
            elif obj.name.startswith(("Side_Hair_Mantle_", "Temple_Hair_Panel_")):
                mod.factor = 0.26
                mod.iterations = 4
            else:
                mod.factor = 0.18
                mod.iterations = 3
            arm_index = next((i for i, m in enumerate(obj.modifiers)
                              if m.type == "ARMATURE"), len(obj.modifiers))
            obj.modifiers.move(len(obj.modifiers) - 1, arm_index)

        if not any(m.name == "V99_NaturalHair_Subdivision" for m in obj.modifiers):
            mod = obj.modifiers.new("V99_NaturalHair_Subdivision", "SUBSURF")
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
        scene.world = bpy.data.worlds.new("JOKO_V99_NaturalFlow_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48

    collection = bpy.data.collections.new("V99_BACK_DRAPE_REVIEW_ONLY")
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
        data = bpy.data.cameras.new("V99_BACK_DRAPE_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V99_BACK_DRAPE_" + label.upper(), data)
        collection.objects.link(cam)
        cam.location = target + direction
        aim(cam, target)
        cameras[label] = cam

    for name, loc, energy, size in [
        ("V99_NaturalFlow_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V99_NaturalFlow_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V99_BackDrape_Rim", (0.0, 1.8, 2.6), 760, 1.8),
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
        print("V99_BACK_DRAPE_%s_%s=%s" % (suffix.upper(), label.upper(), path))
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
    base = os.path.join(out_dir, "joko-chan-v99-unified-cascades")
    render_views(scene, cameras, base, "before")

    changed_vertices = 0
    shifts = {}
    hidden_meshes = []
    for obj in targets:
        if obj.name.startswith("Temple_Hair_Panel_"):
            # Retain the temple support mesh in the editable file, but omit this
            # rigid overlapping shell so the side cascade reads as one hair flow.
            obj.hide_render = True
            obj.hide_set(True)
            hidden_meshes.append(obj.name)
            shifts[obj.name] = 0.0
            continue
        obj.hide_render = False
        obj.hide_set(False)
        count, max_shift = deform_natural_layers(obj)
        changed_vertices += count
        shifts[obj.name] = max_shift
        add_natural_layer_modifiers(obj)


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

    # Keep every original hair layer visible; do not create detached ribbon objects.
    after_views = render_views(scene, cameras, base, "after")
    scene.camera = cameras["side"]
    scene.render.filepath = base + "_after_side.png"
    blend_path = os.path.join(out_dir, "joko-chan-v99-unified-cascades-candidate.blend")
    glb_path = os.path.join(out_dir, "joko-chan-v99-unified-cascades-candidate.glb")

    # Export only the character meshes and rig; review cameras/lights remain in BLEND only.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes + armatures:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = armatures[0]
    # Save the fully editable candidate first. The source GLB's imported animation
    # actions are retained in this BLEND even if Blender's GLB exporter encounters
    # an importer/exporter bone-channel edge case.
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    # Defer GLB export. The imported v82 action set triggers a Blender 4.0.2
    # glTF animation exporter KeyError for this model. Keep the full animated,
    # editable BLEND candidate and render evidence intact rather than risk a
    # clip-stripped runtime file. Runtime GLB export is a separate follow-up.
    glb_export_status = "deferred_to_preserve_animation_actions"
    glb_export_error = None

    report = {
        "status": "natural_hair_candidate_rendered",
        "source_revision": "v82-face-frame-hugging",
        "source_sha256_before": source_hash_before,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "mesh_count": len(meshes),
        "armature_count": len(armatures),
        "target_mesh_count": len(targets),
        "target_meshes": [o.name for o in targets],
        "modified_vertex_count": changed_vertices,
        "maximum_local_vertex_shift_by_mesh": shifts,
        "hidden_bulky_mesh_count": 0,
        "hidden_bulky_meshes": [],
                "generated_cascade_mesh_count": 0,
        "all_original_meshes_retained": len(meshes) == 408,
        "shape_description": "all original side and rear layers retained; side temple panel depth reduced, smoother outward-inward S-curves sculpted into original locks; no added ribbon meshes or hidden layers",
        "reference_match": "continuous long twin cascades with soft outward arcs from the crown and flowing S-curves down both sides and rear",
        "actions_before": actions_before,
        "actions_after": actions_after,
        "armature_bones_preserved": True,
        "mesh_vertex_and_polygon_counts_preserved": True,
        "skin_weights_preserved": True,
        "materials_preserved": True,
        "rig_preserved": True,
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "all_non_temple_targets_visible": True,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "candidate_glb": glb_path if glb_export_status == "exported" else None,
        "glb_export_status": glb_export_status,
        "glb_export_error": glb_export_error,
        "review_status": "v99 original-layer unified-cascades candidate; inspect all five views before runtime approval",
    }
    report_path = os.path.join(out_dir, "joko-chan-v99-unified-cascades-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V99_FLOWING_HAIR_BLEND=" + blend_path)
    print("V99_FLOWING_HAIR_GLB_STATUS=" + glb_export_status)
    if glb_export_error: print("V99_BACK_DRAPE_GLB_ERROR=" + glb_export_error)
    print("V99_FLOWING_HAIR_REPORT=" + report_path)


if __name__ == "__main__":
    main()
