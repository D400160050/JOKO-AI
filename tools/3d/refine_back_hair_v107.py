"""Create a v107 scalp-attached flowing-hair candidate from untouched v82.

Key fix: every new cascade root is projected onto the actual Hair_Scalp_Swept_Open_Crown
surface in Blender world space. Root rows are also surface-conformed, so the hair starts
at the head instead of floating beside it. Broad legacy plates are hidden only in this
review candidate; original meshes, weights, rig, animations, and source GLB remain intact.
"""
import argparse
import hashlib
import json
import math
import os
import bpy
import bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

SCALP_NAME = "Hair_Scalp_Swept_Open_Crown"
UNDERCOAT_NAME = "Back_Hair_Occipital_Undercoat_Sculpted"
HIDE_PREFIXES = (
    "Back_Hair_Sculpted_Lock_",
    "Back_Hair_Swept_Secondary_",
    "Side_Hair_Mantle_",
    "Temple_Hair_Panel_",
)
HIDE_NAMES = {
    "Long_Hair_L", "Long_Hair_R",
    "Long_Hair_Outer_L", "Long_Hair_Outer_R",
}

def parse_args():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default="assets/source/joko-chan-v82.glb")
    p.add_argument("--out-dir", default="out")
    return p.parse_args(argv)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

def weights_at(t):
    base = 1.0 - smoothstep(0.10, 0.42, t)
    tip = smoothstep(0.60, 0.97, t)
    mid = max(0.0, 1.0 - base - tip)
    total = max(base + mid + tip, 1e-8)
    return base / total, mid / total, tip / total

def hair_bones(armature, side=None):
    names = {b.name for b in armature.data.bones}
    if side:
        side_names = ("Hair_%s_Base" % side, "Hair_%s_Mid" % side, "Hair_%s_Tip" % side)
        if all(n in names for n in side_names):
            return side_names
    back_names = ("Back_Hair_Base", "Back_Hair_Mid", "Back_Hair_Tip")
    if all(n in names for n in back_names):
        return back_names
    raise RuntimeError("Existing hair deformation bones were not found")

def make_scalp_attachment_data(scalp, armature, head_surface_objects):
    # Build a BVH from the scalp, face shell and evaluated rear undercoat.
    # Evaluating the undercoat applies its existing skin deformation for a
    # better attachment guide while the source mesh remains untouched.
    bm = bmesh.new()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for surface in head_surface_objects:
        evaluated = surface.evaluated_get(depsgraph)
        evaluated_mesh = evaluated.to_mesh()
        try:
            start_index = len(bm.verts)
            bm.from_mesh(evaluated_mesh)
            new_verts = list(bm.verts)[start_index:]
            for vertex in new_verts:
                vertex.co = evaluated.matrix_world @ vertex.co
        finally:
            evaluated.to_mesh_clear()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()

    bone_names = {b.name for b in armature.data.bones}
    group_index_to_name = {
        group.index: group.name
        for group in scalp.vertex_groups
        if group.name in bone_names
    }
    scalp_group_names = sorted(set(group_index_to_name.values()))
    head_parent = scalp.parent
    if not scalp_group_names and head_parent is None:
        raise RuntimeError("Scalp has neither skin weights nor a head parent")

    vertex_weights = []
    for vertex in scalp.data.vertices:
        weights = {}
        for membership in vertex.groups:
            name = group_index_to_name.get(membership.group)
            if name:
                weights[name] = float(membership.weight)
        total = sum(weights.values())
        if total > 1e-8:
            weights = {name: value / total for name, value in weights.items()}
        vertex_weights.append(weights)

    kd = KDTree(max(1, len(scalp.data.vertices)))
    for vertex in scalp.data.vertices:
        kd.insert(scalp.matrix_world @ vertex.co, vertex.index)
    kd.balance()
    return tree, kd, vertex_weights, scalp_group_names, head_parent


def project_to_scalp(tree, query):
    hit = tree.find_nearest(Vector(query))
    if hit is None or hit[0] is None:
        raise RuntimeError("Could not project cascade root onto scalp")
    co, normal, face_index, distance = hit
    n = normal.normalized() if normal.length > 1e-8 else Vector((0.0, 1.0, 0.0))
    return co.copy(), n.copy(), float(distance)

def catmull_rom(points, t):
    n = len(points) - 1
    s = max(0.0, min(0.999999, t)) * n
    i = min(int(s), n - 1)
    u = s - i
    p0 = points[max(i - 1, 0)]
    p1 = points[i]
    p2 = points[i + 1]
    p3 = points[min(i + 2, n)]
    return 0.5 * (
        (2.0 * p1) +
        (-p0 + p2) * u +
        (2.0*p0 - 5.0*p1 + 4.0*p2 - p3) * (u*u) +
        (-p0 + 3.0*p1 - 3.0*p2 + p3) * (u*u*u)
    )

def make_surface(name, scene, armature, tree, scalp_kd, scalp_vertex_weights,
                 scalp_group_names, scalp_parent, rows, cols, point_fn, material,
                 hair_groups, thickness, conform_root_rows=8):
    verts, faces, per_vertex_weights = [], [], []
    arm_inv = armature.matrix_world.inverted()
    all_group_names = list(dict.fromkeys(list(scalp_group_names) + list(hair_groups)))
    projected = []

    for i in range(rows + 1):
        t = i / rows
        hair_weights = weights_at(t)
        for j in range(cols + 1):
            u = -1.0 + (2.0 * j / cols)
            p = point_fn(t, u)
            combined = {}

            if i <= conform_root_rows:
                hit = tree.find_nearest(p)
                if hit is not None and hit[0] is not None and hit[3] < 0.22:
                    p = hit[0] + hit[1].normalized() * 0.005
                    projected.append(float(hit[3]))
                    nearest = scalp_kd.find(p)
                    if nearest is None:
                        raise RuntimeError("Scalp weight lookup failed at a projected root")
                    scalp_vertex_index = nearest[1]
                    root_weights = scalp_vertex_weights[scalp_vertex_index]
                else:
                    root_weights = {}

                # Match the scalp's own skin weights at the root. Gradually blend
                # into the hair chain weights down the first section of the strand.
                blend = smoothstep(0.06, 0.34, t)
                if scalp_group_names:
                    for group_name, value in root_weights.items():
                        combined[group_name] = value * (1.0 - blend)
                    for group_name, value in zip(hair_groups, hair_weights):
                        combined[group_name] = combined.get(group_name, 0.0) + value * blend
                else:
                    # Rigid head-parent attachment at the root, then hair-bone influence
                    # gradually fades in along the strand. Unweighted remainder follows
                    # the same Head_Controller parent as the source scalp mesh.
                    for group_name, value in zip(hair_groups, hair_weights):
                        combined[group_name] = value * blend
            else:
                combined = {name: value for name, value in zip(hair_groups, hair_weights)}

            total = sum(combined.values())
            if total < 1e-8:
                combined = {}
            elif scalp_group_names:
                combined = {group_name: value / total for group_name, value in combined.items() if value > 1e-6}
            else:
                combined = {group_name: value for group_name, value in combined.items() if value > 1e-6}

            verts.append(tuple(arm_inv @ p))
            per_vertex_weights.append(combined)

    stride = cols + 1
    for i in range(rows):
        for j in range(cols):
            a = i * stride + j
            b = a + stride
            faces.append((a, a + 1, b + 1, b))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = scalp_parent
    obj.matrix_world = armature.matrix_world.copy()
    if material:
        mesh.materials.append(material)

    groups = {group_name: obj.vertex_groups.new(name=group_name)
              for group_name in all_group_names}
    for vertex_index, assignments in enumerate(per_vertex_weights):
        for group_name, weight in assignments.items():
            groups[group_name].add([vertex_index], weight, "REPLACE")

    arm = obj.modifiers.new(name + "_Armature", "ARMATURE")
    arm.object = armature
    arm.use_deform_preserve_volume = True
    solid = obj.modifiers.new(name + "_Thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 0.0
    solid.use_rim = True
    sub = obj.modifiers.new(name + "_Subdiv", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = 1
    sub.render_levels = 1
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj, projected

def make_side_strands(scene, armature, tree, scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent, material, highlight):
    """Create narrow layered locks whose roots are conformed directly to the scalp."""
    made, distances = [], []
    specs = [
        ("Inner", -0.040, 0.00, 0.055, False),
        ("Main", 0.000, 0.28, 0.082, False),
        ("Outer", 0.040, 0.55, 0.060, False),
        ("Fine", 0.075, 0.82, 0.020, True),
    ]
    for side in ("L", "R"):
        sign = -1.0 if side == "L" else 1.0
        groups = hair_bones(armature, side)
        for label, xoff, phase, width, fine in specs:
            root_query = Vector((sign * (0.292 + xoff), 0.105, 1.985))
            anchor, normal, dist = project_to_scalp(tree, root_query)
            distances.append(dist)
            p0 = anchor + normal * 0.0025
            p1 = p0 + Vector((sign * 0.018, 0.012, -0.065)) + normal * 0.004
            p2 = p0 + Vector((sign * (0.045 + xoff * 0.35), 0.018, -0.245))
            p3 = p0 + Vector((sign * (0.074 + xoff * 0.45), 0.028, -0.465))
            p4 = p0 + Vector((sign * (0.056 + xoff * 0.35), 0.038, -0.705))
            p5 = p0 + Vector((sign * (0.015 + xoff * 0.15), 0.050, -0.965))
            path_points = [p0, p1, p2, p3, p4, p5]

            def point(t, u, path_points=path_points, width=width, phase=phase):
                center = catmull_rom(path_points, t)
                ahead = catmull_rom(path_points, min(0.999, t + 0.003))
                behind = catmull_rom(path_points, max(0.0, t - 0.003))
                tangent = (ahead - behind).normalized()
                width_dir = tangent.cross(Vector((0.0, 1.0, 0.0)))
                if width_dir.length < 1e-6:
                    width_dir = Vector((1.0, 0.0, 0.0))
                width_dir.normalize()
                taper_in = 0.24 + 0.76 * smoothstep(0.0, 0.18, t)
                taper_out = 1.0 - 0.96 * smoothstep(0.84, 1.0, t)
                local_width = width * taper_in * taper_out
                p = center + width_dir * (u * local_width)
                # Small offsets give each narrow lock its own gentle wave.
                p.x += 0.010 * math.sin(2.0 * math.pi * t + phase) * t * (1.0 if side == "R" else -1.0)
                p.y += 0.004 * (1.0 - u*u) + 0.0025 * math.sin(math.pi * t + phase)
                p.z += 0.003 * math.sin(math.pi * u) * math.sin(math.pi * t)
                return p

            obj, projected = make_surface(
                "V107_ScalpRoot_Side_%s_%s" % (side, label), scene, armature, tree,
                scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent,
                64, 4, point, highlight if fine else material, groups,
                0.010 if fine else 0.026, 38
            )
            made.append(obj)
    return made, distances


def make_back_strands(scene, armature, tree, scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent, material, highlight):
    """Lay many thin back locks from scalp anchors; avoid a single cape-like sheet."""
    made, distances = [], []
    groups = hair_bones(armature)
    for idx in range(11):
        u = idx / 10.0
        xoff = -0.285 + 0.570 * u
        phase = idx * 0.41
        fine = idx in (0, 5, 10)
        width = 0.020 if fine else (0.045 + 0.008 * (0.5 + 0.5 * math.sin(idx * 1.7)))
        anchor, normal, dist = project_to_scalp(
            tree, Vector((xoff, 0.205, 1.805))
        )
        distances.append(dist)
        p0 = anchor + normal * 0.003
        p1 = p0 + Vector((0.004 * math.sin(phase), 0.025, -0.070)) + normal * 0.004
        p2 = p0 + Vector((0.014 * math.sin(phase + 0.7), 0.020, -0.285))
        p3 = p0 + Vector((0.027 * math.sin(phase + 1.1), 0.032, -0.525))
        p4 = p0 + Vector((0.020 * math.sin(phase + 1.8), 0.045, -0.770))
        p5 = p0 + Vector((0.010 * math.sin(phase + 2.4), 0.055, -1.005))
        path_points = [p0, p1, p2, p3, p4, p5]

        def point(t, v, path_points=path_points, width=width, phase=phase):
            center = catmull_rom(path_points, t)
            tangent = (
                catmull_rom(path_points, min(0.999, t + 0.003)) -
                catmull_rom(path_points, max(0.0, t - 0.003))
            ).normalized()
            width_dir = tangent.cross(Vector((0.0, 1.0, 0.0)))
            if width_dir.length < 1e-6:
                width_dir = Vector((1.0, 0.0, 0.0))
            width_dir.normalize()
            taper = (0.55 + 0.45 * smoothstep(0.0, 0.15, t))
            taper *= 1.0 - 0.96 * smoothstep(0.84, 1.0, t)
            p = center + width_dir * (v * width * taper)
            p.x += 0.006 * math.sin(2.0 * math.pi * t + phase) * t
            p.y += 0.0025 * (1.0 - v*v)
            return p

        obj, projected = make_surface(
            "V107_ScalpRoot_Back_%02d" % (idx + 1), scene, armature, tree,
            scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent,
            64, 3, point, highlight if fine else material, groups,
            0.008 if fine else 0.018, 28
        )
        made.append(obj)
    return made, distances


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
        scene.world = bpy.data.worlds.new("JOKO_V107_AttachedHair_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    review = bpy.data.collections.new("V107_ATTACHED_HAIR_REVIEW_ONLY")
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
        data = bpy.data.cameras.new("V107_ATTACHED_HAIR_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V107_ATTACHED_HAIR_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V107_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V107_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V107_Rim", (0.0, 1.8, 2.6), 760, 1.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        review.objects.link(light)
        light.location = loc
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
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

def mesh_counts(meshes):
    return {o.name: (len(o.data.vertices), len(o.data.polygons)) for o in meshes}

def weight_signature(meshes):
    rows = []
    for obj in sorted(meshes, key=lambda o: o.name):
        groups = {g.index: g.name for g in obj.vertex_groups}
        rows.append((obj.name, tuple(tuple(sorted(
            (groups[g.group], round(g.weight, 7))
            for g in v.groups if g.group in groups
        )) for v in obj.data.vertices)))
    return hashlib.sha256(repr(rows).encode()).hexdigest()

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
    original_meshes = [o for o in scene.objects if o.type == "MESH"]
    if len(armatures) != 1 or len(original_meshes) != 408:
        raise RuntimeError("Expected untouched v82 with 408 meshes and one armature")
    armature = armatures[0]
    scalp = bpy.data.objects.get(SCALP_NAME)
    if scalp is None or scalp.type != "MESH":
        raise RuntimeError("Scalp attachment surface not found: " + SCALP_NAME)
    head_surface_objects = [
        scalp,
        bpy.data.objects.get("Face"),
        bpy.data.objects.get(UNDERCOAT_NAME),
    ]
    head_surface_objects = [obj for obj in head_surface_objects if obj is not None and obj.type == "MESH"]
    if len(head_surface_objects) < 3:
        raise RuntimeError("Expected scalp, face and existing rear undercoat for strand conformation")
    tree, scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent = make_scalp_attachment_data(scalp, armature, head_surface_objects)

    actions_before = sorted(x.name for x in bpy.data.actions)
    bones_before = tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    counts_before = mesh_counts(original_meshes)
    weights_before = weight_signature(original_meshes)
    materials_before = sorted(m.name for m in bpy.data.materials)

    scene, cameras = setup_review()
    base = os.path.join(out_dir, "joko-chan-v107-overlap-flow")
    render_views(scene, cameras, base, "before")

    hidden = []
    for obj in original_meshes:
        if obj.name.startswith(HIDE_PREFIXES) or obj.name in HIDE_NAMES:
            obj.hide_render = True
            obj.hide_set(True)
            hidden.append(obj.name)

    material = bpy.data.materials.get("Material_10")
    highlight = bpy.data.materials.get("Material_9")
    sides, side_root_distances = make_side_strands(scene, armature, tree, scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent, material, highlight)
    backs, back_root_distances = make_back_strands(scene, armature, tree, scalp_kd, scalp_vertex_weights, scalp_group_names, scalp_parent, material, highlight)
    created = sides + backs

    # Verify original mesh topology, weights, bones, actions and materials are unchanged.
    assert mesh_counts(original_meshes) == counts_before
    assert weight_signature(original_meshes) == weights_before
    assert bones_before == tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    actions_after = sorted(x.name for x in bpy.data.actions)
    assert actions_before == actions_after
    assert materials_before == sorted(m.name for m in bpy.data.materials)

    after = render_views(scene, cameras, base, "after")
    blend_path = os.path.join(out_dir, "joko-chan-v107-overlap-flow-candidate.blend")
    scene.camera = cameras["side"]
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    report = {
        "status": "scalp_weighted_hair_candidate_rendered",
        "source_sha256_before": source_hash,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "original_mesh_count": len(original_meshes),
        "created_mesh_count": len(created),
        "created_curtain_count": 0,
        "created_side_cascade_count": len(sides),
        "created_back_strand_count": len(backs),
                "hidden_legacy_panel_count": len(hidden),
                "undercoat_visible": not bpy.data.objects.get(UNDERCOAT_NAME).hide_render,
        "undercoat_used_as_attachment_guide": True,
        "rear_strand_count": len(backs),
        "hidden_legacy_panels": hidden,
        "max_side_root_projection_distance": max(side_root_distances),
        "max_back_root_projection_distance": max(back_root_distances),
        "side_root_projection_distances": side_root_distances,
        "back_root_projection_distances": back_root_distances,
        "original_mesh_topology_preserved": True,
        "original_skin_weights_preserved": True,
        "armature_bones_preserved": True,
        "actions_before": actions_before,
        "actions_after": actions_after,
        "materials_preserved": True,
                "all_new_roots_projected_to_scalp": True,
        "scalp_vertex_group_count": len(scalp_group_names),
        "scalp_parent_name": scalp_parent.name if scalp_parent else None,
        "root_attachment_mode": "scalp-skin-weights" if scalp_group_names else "head-parent-with-face-and-scalp-surface-conformation",
        "conformation_surfaces": [obj.name for obj in head_surface_objects],
        "root_skin_weight_source": "nearest scalp vertex weights when available; otherwise rigid head-parent root blend into hair bone groups over first 34 percent",
        "shape_description": "11 overlapping broad rear cascades and 8 layered side locks conform to scalp, face and evaluated undercoat for 38/59 percent of their lengths, then fall in soft tapered waves",
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "glb_export_status": "deferred_to_preserve_animation_actions",
        "glb_export_error": None,
        "review_status": "inspect side/back contact and ribbon overlap; undercoat is hidden but used as an evaluated attachment guide"
    }
    report_path = os.path.join(out_dir, "joko-chan-v107-overlap-flow-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V107_BLEND=" + blend_path)
    print("V107_REPORT=" + report_path)

if __name__ == "__main__":
    main()
