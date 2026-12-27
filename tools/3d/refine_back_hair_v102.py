"""Build v102 root-locked natural hair from untouched JOKO-CHAN v82.

This version does not hide or replace the original hair meshes and creates no detached
ribbons. It gently moves only existing hair vertices that are already near the face or
rear undercoat back toward those real surfaces, preserving each existing root connection.
"""
import argparse
import hashlib
import json
import math
import os
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def parse_args():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default="assets/source/joko-chan-v82.glb")
    p.add_argument("--out-dir", default="out")
    return p.parse_args()

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def bvh_for_object(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree

def nearest_surface(tree, point):
    hit = tree.find_nearest(Vector(point))
    if hit is None or hit[0] is None:
        return None
    co, normal, face_index, distance = hit
    return co.copy(), normal.normalized(), float(distance)

def hair_surface_for(name, face_tree, undercoat_tree):
    n = name.lower()
    if ("back_hair_sculpted_lock_" in n or
        "back_hair_swept_secondary_" in n or
        "hair_strand_back_" in n or
        "fine_hair_strand_back_" in n or
        "nape" in n or "occipital" in n):
        return undercoat_tree
    return face_tree

def weight_signature(meshes):
    rows = []
    for obj in sorted(meshes, key=lambda o: o.name):
        groups = {g.index: g.name for g in obj.vertex_groups}
        rows.append((obj.name, tuple(tuple(sorted(
            (groups[g.group], round(g.weight, 7))
            for g in v.groups if g.group in groups
        )) for v in obj.data.vertices)))
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()

def mesh_counts(meshes):
    return {o.name: (len(o.data.vertices), len(o.data.polygons))
            for o in sorted(meshes, key=lambda o: o.name)}

def bone_signature(armatures):
    return {
        o.name: tuple(sorted((b.name, b.parent.name if b.parent else None)
                             for b in o.data.bones))
        for o in armatures
    }

def hair_mesh_name(name):
    n = name.lower()
    tokens = (
        "hair", "bang", "forelock", "fringe", "nape", "lock", "wisp",
        "ribbon", "cheek_hair", "sideburn", "temple"
    )
    return any(t in n for t in tokens)

def anchor_existing_mesh(obj, tree, max_distance=0.17, target_gap=0.014):
    """Close only existing near-root vertices to the actual scalp surface."""
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    moved = 0
    max_shift = 0.0
    dist_before = []
    dist_after = []
    inv = obj.matrix_world.inverted()

    for vertex in obj.data.vertices:
        p = obj.matrix_world @ vertex.co
        nearest = nearest_surface(tree, p)
        if nearest is None:
            continue
        hit, normal, distance = nearest
        if distance > max_distance:
            continue

        # Prefer the direction from the scalp toward the existing hair vertex.
        direction = p - hit
        if direction.length > 1e-6:
            direction.normalize()
            if direction.dot(normal) < 0.0:
                direction = normal
        else:
            direction = normal

        target = hit + direction * target_gap
        correction = target - p
        length = correction.length
        if length < 1e-5:
            dist_before.append(distance)
            dist_after.append((p - hit).length)
            continue

        # Stronger correction close to the root; fade gently near the edge of
        # the anchor zone. Cap displacement so existing hair silhouette remains.
        if distance <= 0.065:
            strength = 0.88
        else:
            strength = 0.88 - 0.48 * min(1.0, (distance - 0.065) / (max_distance - 0.065))
        shift = correction * strength
        if shift.length > 0.065:
            shift.normalize()
            shift *= 0.065

        q = p + shift
        vertex.co = inv @ q
        moved += 1
        max_shift = max(max_shift, shift.length)
        dist_before.append(distance)
        dist_after.append((q - hit).length)

    obj.data.update()
    for poly in obj.data.polygons:
        poly.use_smooth = True

    return {
        "moved_vertices": moved,
        "max_shift": max_shift,
        "anchor_candidates": len(dist_before),
        "median_distance_before": sorted(dist_before)[len(dist_before)//2] if dist_before else None,
        "median_distance_after": sorted(dist_after)[len(dist_after)//2] if dist_after else None,
        "max_distance_before": max(dist_before) if dist_before else None,
    }

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

def setup_review():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {
        x.identifier for x in scene.render.bl_rna.properties["engine"].enum_items
    } else "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("JOKO_V102_RootLock_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48

    review = bpy.data.collections.new("V102_ROOT_LOCK_REVIEW_ONLY")
    scene.collection.children.link(review)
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
        data = bpy.data.cameras.new("V102_ROOT_LOCK_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V102_ROOT_LOCK_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        aim(cam, target)
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V102_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V102_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V102_Rim", (0.0, 1.8, 2.6), 760, 1.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        review.objects.link(light)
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
    return outputs

def main():
    a = parse_args()
    src = os.path.abspath(a.glb)
    out_dir = os.path.abspath(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    source_hash = sha256(src)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    scene = bpy.context.scene
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    meshes = [o for o in scene.objects if o.type == "MESH"]
    if len(armatures) != 1 or len(meshes) != 408:
        raise RuntimeError("Expected untouched v82 with 408 meshes and one armature")

    face = bpy.data.objects.get("Face")
    undercoat = bpy.data.objects.get("Back_Hair_Occipital_Undercoat_Sculpted")
    if face is None or undercoat is None:
        raise RuntimeError("Expected Face and rear undercoat attachment surfaces")

    armature = armatures[0]
    face_tree = bvh_for_object(face)
    undercoat_tree = bvh_for_object(undercoat)

    counts_before = mesh_counts(meshes)
    weights_before = weight_signature(meshes)
    bones_before = bone_signature(armatures)
    actions_before = sorted(x.name for x in bpy.data.actions)
    materials_before = sorted(m.name for m in bpy.data.materials)

    scene, cameras = setup_review()
    base = os.path.join(out_dir, "joko-chan-v102-root-locked-hair")
    before = render_views(scene, cameras, base, "before")

    reports = {}
    total_moved = 0
    max_shift = 0.0
    for obj in meshes:
        if not hair_mesh_name(obj.name):
            continue
        if obj.name == "Back_Hair_Occipital_Undercoat_Sculpted":
            # Keep the continuous rear undercoat as the attachment reference.
            # Moving the reference mesh itself would invert the correction.
            reports[obj.name] = {
                "moved_vertices": 0, "max_shift": 0.0,
                "anchor_candidates": 0, "skipped_as_reference_surface": True,
            }
            continue
        tree = hair_surface_for(obj.name, face_tree, undercoat_tree)
        data = anchor_existing_mesh(obj, tree)
        reports[obj.name] = data
        total_moved += data["moved_vertices"]
        max_shift = max(max_shift, data["max_shift"])

    # Keep every original mesh visible. No detached ribbon objects are created.
    for obj in meshes:
        obj.hide_render = False
        obj.hide_set(False)

    assert mesh_counts(meshes) == counts_before
    assert weight_signature(meshes) == weights_before
    assert bone_signature(armatures) == bones_before
    actions_after = sorted(x.name for x in bpy.data.actions)
    assert actions_before == actions_after
    assert materials_before == sorted(m.name for m in bpy.data.materials)

    after = render_views(scene, cameras, base, "after")
    blend_path = os.path.join(out_dir, "joko-chan-v102-root-locked-hair-candidate.blend")
    scene.camera = cameras["side"]
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    report = {
        "status": "root_locked_hair_candidate_rendered",
        "source_sha256_before": source_hash,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "original_mesh_count": len(meshes),
        "created_mesh_count": 0,
        "hidden_original_mesh_count": 0,
        "all_original_meshes_visible": True,
        "modified_hair_mesh_count": len(reports),
        "moved_vertex_count": total_moved,
        "max_vertex_shift": max_shift,
        "mesh_anchor_details": reports,
        "original_mesh_topology_preserved": True,
        "original_skin_weights_preserved": True,
        "armature_bones_preserved": True,
        "materials_preserved": True,
        "actions_before": actions_before,
        "actions_after": actions_after,
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "root_method": "per-vertex closest-point correction to the existing Face and Back_Hair_Occipital_Undercoat surfaces; no new detached ribbon geometry",
        "candidate_blend": blend_path,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "glb_export_status": "deferred_to_preserve_animation_actions",
        "glb_export_error": None,
        "review_status": "original hair meshes remain visible; check side and oblique views for contact before runtime approval",
    }
    report_path = os.path.join(out_dir, "joko-chan-v102-root-locked-hair-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V102_BLEND=" + blend_path)
    print("V102_REPORT=" + report_path)

if __name__ == "__main__":
    main()
