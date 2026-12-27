"""Create a v101 connected attached-hair candidate from the untouched v82 GLB.

A shallow continuous rear hair curtain provides the connected mass. Layered side
cascades and fine rear ribbons sit over it, with smooth tapered waves inspired by
the user's reference. Original bulky plates are hidden only in this review candidate;
they remain in the editable BLEND and the source GLB is never modified.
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

UNDERCOAT = "Back_Hair_Occipital_Undercoat_Sculpted"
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
    p.add_argument("--glb", required=True)
    p.add_argument("--out-dir", required=True)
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


def build_head_surface_bvh():
    """Build a world-space BVH from the actual face and scalp surfaces."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    vertices = []
    polygons = []
    used = []
    for object_name in ("Face", "Hair_Scalp_Swept_Open_Crown"):
        obj = bpy.data.objects.get(object_name)
        if obj is None or obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        offset = len(vertices)
        matrix = evaluated.matrix_world
        vertices.extend([matrix @ v.co for v in mesh.vertices])
        polygons.extend([tuple(offset + i for i in poly.vertices)
                         for poly in mesh.polygons if len(poly.vertices) >= 3])
        used.append(object_name)
        evaluated.to_mesh_clear()
    if not vertices or not polygons:
        raise RuntimeError("Could not build head/scalp attachment surface")
    tree = BVHTree.FromPolygons(vertices, polygons, all_triangles=False)
    if tree is None:
        raise RuntimeError("Head/scalp attachment BVH creation failed")
    return tree, used


def snap_to_head_surface(tree, query, outward_offset=0.006):
    """Return a point just outside the nearest actual face/scalp surface."""
    hit = tree.find_nearest(query)
    if hit is None or hit[0] is None or hit[1] is None:
        raise RuntimeError("Hair root could not find the head surface")
    location, normal, _face_index, distance = hit
    normal = normal.normalized()
    radial = location - Vector((0.0, 0.0, 1.62))
    if normal.dot(radial) < 0.0:
        normal.negate()
    return location + normal * outward_offset, float(distance)


def attach_root_to_head(tree, query, path_point, t, spread=0.018):
    """Anchor the first part of each lock to scalp, blending into its flowing path."""
    root_query = query.copy()
    root_query.x += spread * 0.0
    root, distance = snap_to_head_surface(tree, root_query)
    blend = smoothstep(0.0, 0.20, t)
    return root.lerp(path_point, blend), distance


def weights_at(t):
    base = 1.0 - smoothstep(0.10, 0.40, t)
    tip = smoothstep(0.60, 0.96, t)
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
    raise RuntimeError("Expected existing hair deformation bones are missing")

def make_surface(name, scene, armature, rows, cols, point_fn, material, groups, thickness):
    verts, faces, wts = [], [], []
    arm_inv = armature.matrix_world.inverted()
    for i in range(rows + 1):
        t = i / rows
        row_weights = weights_at(t)
        for j in range(cols + 1):
            u = -1.0 + (2.0 * j / cols)
            verts.append(tuple(arm_inv @ point_fn(t, u)))
            wts.append(row_weights)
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
    obj.matrix_world = armature.matrix_world.copy()
    if material:
        mesh.materials.append(material)

    vgroups = [obj.vertex_groups.new(name=n) for n in groups]
    for vi, (wb, wm, wt) in enumerate(wts):
        if wb > 1e-6: vgroups[0].add([vi], wb, "REPLACE")
        if wm > 1e-6: vgroups[1].add([vi], wm, "REPLACE")
        if wt > 1e-6: vgroups[2].add([vi], wt, "REPLACE")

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
    return obj

def make_rear_curtain(scene, armature, material, head_bvh, root_distances):
    def point(t, u):
        half_width = 0.355 + 0.035 * math.sin(math.pi * t) - 0.055 * smoothstep(0.72, 1.0, t)
        x_center = 0.018 * math.sin(2.0 * math.pi * t)
        x = x_center + u * half_width
        z = 1.965 - 1.245 * t + 0.014 * math.sin(2.0 * math.pi * t + 0.25 * u)
        y = 0.405 + 0.020 * math.sin(math.pi * t) + 0.012 * (1.0 - u * u)
        y += 0.0035 * math.cos(6.0 * math.pi * u + 0.28 * math.sin(2.0 * math.pi * t))
        path = Vector((x, y, z))
        # Each point along the root edge is projected onto the real scalp surface.
        query = Vector((u * 0.31, 0.26, 1.93))
        anchor, distance = snap_to_head_surface(head_bvh, query, 0.004)
        root_distances.append(distance)
        return anchor.lerp(path, smoothstep(0.0, 0.24, t))
    return make_surface("V101_Continuous_Rear_Hair_Curtain", scene, armature,
                        60, 28, point, material, hair_bones(armature), 0.018)


def make_side_cascades(scene, armature, material, highlight, head_bvh, root_distances):
    made = []
    specs = [
        ("Inner", -0.040, -0.06, 0.090, False),
        ("Main", 0.000, 0.00, 0.108, False),
        ("Outer", 0.050, 0.09, 0.070, False),
        ("Fine", 0.092, 0.15, 0.018, True),
    ]
    for side in ("L", "R"):
        sign = -1.0 if side == "L" else 1.0
        groups = hair_bones(armature, side)
        for label, xoff, phase, width, fine in specs:
            def point(t, u, sign=sign, xoff=xoff, phase=phase, width=width, label=label):
                x = sign * (0.315 + xoff + 0.205 * math.sin(math.pi * 0.88 * t)
                            - 0.060 * t + 0.022 * math.sin(2.0 * math.pi * t + phase))
                y = 0.195 + 0.155 * math.sin(math.pi * 0.92 * t) + 0.045 * t
                y += 0.028 * math.sin(2.0 * math.pi * t + phase)
                z = 1.935 - 1.225 * t + 0.026 * math.sin(2.0 * math.pi * t + phase)
                taper = (0.58 + 0.42 * smoothstep(0.0, 0.15, t))
                taper *= (1.0 - 0.92 * smoothstep(0.82, 1.0, t))
                w = width * taper
                path = Vector((x + u * w, y + 0.014 * (1.0 - u * u),
                               z + 0.006 * math.sin(math.pi * u) * math.sin(math.pi * t)))
                # Roots begin at the head's actual outer scalp/temple surface.
                query = Vector((sign * (0.295 + xoff * 0.25 + u * 0.018),
                                0.045 + phase * 0.035, 1.895 - abs(u) * 0.006))
                anchor, distance = snap_to_head_surface(head_bvh, query, 0.006)
                root_distances.append(distance)
                return anchor.lerp(path, smoothstep(0.0, 0.22, t))
            made.append(make_surface("V101_SideCascade_%s_%s" % (side, label), scene, armature,
                                     60, 6, point, highlight if fine else material,
                                     groups, 0.008 if fine else 0.018))
    return made


def make_back_strands(scene, armature, material, highlight, head_bvh, root_distances):
    made = []
    specs = [
        ("Far_L", -0.285, 0.12, 0.030, False),
        ("Mid_L", -0.190, 0.48, 0.035, False),
        ("Inner_L", -0.095, 0.84, 0.029, False),
        ("Center", 0.000, 1.18, 0.025, False),
        ("Inner_R", 0.095, 1.53, 0.029, False),
        ("Mid_R", 0.190, 1.90, 0.035, False),
        ("Far_R", 0.285, 2.24, 0.018, True),
    ]
    groups = hair_bones(armature)
    for label, xoff, phase, width, fine in specs:
        def point(t, u, xoff=xoff, phase=phase, width=width):
            x = xoff + 0.035 * math.sin(2.0 * math.pi * t + phase)
            x += 0.012 * math.sin(4.0 * math.pi * t + phase * 0.5)
            y = 0.438 + 0.016 * math.sin(math.pi * t + phase)
            y += 0.010 * math.sin(2.0 * math.pi * t + phase)
            z = 1.955 - 1.205 * t + 0.024 * math.sin(2.0 * math.pi * t + phase)
            taper = (0.68 + 0.32 * smoothstep(0.0, 0.16, t))
            taper *= (1.0 - 0.94 * smoothstep(0.82, 1.0, t))
            w = width * taper
            path = Vector((x + u * w, y + 0.006 * (1.0 - u * u), z))
            query = Vector((xoff + u * width, 0.285, 1.925))
            anchor, distance = snap_to_head_surface(head_bvh, query, 0.004)
            root_distances.append(distance)
            return anchor.lerp(path, smoothstep(0.0, 0.24, t))
        made.append(make_surface("V101_BackStrand_" + label, scene, armature,
                                 60, 4, point, highlight if fine else material,
                                 groups, 0.008 if fine else 0.014))
    return made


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
        scene.world = bpy.data.worlds.new("JOKO_V101_HairReview_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    review = bpy.data.collections.new("V101_HAIR_REVIEW_ONLY")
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
        data = bpy.data.cameras.new("V101_HAIR_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V101_HAIR_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        aim(cam, target)
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V101_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V101_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V101_Rim", (0.0, 1.8, 2.6), 760, 1.8),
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
    src_hash = sha256(src)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    scene = bpy.context.scene
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    original_meshes = [o for o in scene.objects if o.type == "MESH"]
    if len(armatures) != 1 or len(original_meshes) != 408:
        raise RuntimeError("Expected untouched v82 with 408 meshes and one armature")
    armature = armatures[0]
    actions_before = sorted(x.name for x in bpy.data.actions)
    bones_before = tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    counts_before = mesh_counts(original_meshes)
    weights_before = weight_signature(original_meshes)
    materials_before = sorted(m.name for m in bpy.data.materials)

    scene, cameras = setup_review()
    base = os.path.join(out_dir, "joko-chan-v101-attached-hair")
    render_views(scene, cameras, base, "before")

    hidden = []
    for obj in original_meshes:
        if obj.name.startswith(HIDE_PREFIXES) or obj.name in HIDE_NAMES:
            obj.hide_render = True
            obj.hide_set(True)
            hidden.append(obj.name)
        elif obj.name == UNDERCOAT:
            obj.hide_render = True
            obj.hide_set(True)

    material = bpy.data.materials.get("Material_10")
    highlight = bpy.data.materials.get("Material_9")
    head_bvh, anchor_surface_objects = build_head_surface_bvh()
    root_distances = []
    curtain = make_rear_curtain(scene, armature, material, head_bvh, root_distances)
    sides = make_side_cascades(scene, armature, material, highlight, head_bvh, root_distances)
    backs = make_back_strands(scene, armature, material, highlight, head_bvh, root_distances)
    created = [curtain] + sides + backs

    assert mesh_counts(original_meshes) == counts_before
    assert weight_signature(original_meshes) == weights_before
    assert bones_before == tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    actions_after = sorted(x.name for x in bpy.data.actions)
    assert actions_before == actions_after
    assert materials_before == sorted(m.name for m in bpy.data.materials)

    after = render_views(scene, cameras, base, "after")
    blend_path = os.path.join(out_dir, "joko-chan-v101-attached-hair-candidate.blend")
    scene.camera = cameras["side"]
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    report = {
        "status": "flowing_hair_candidate_rendered",
        "source_sha256_before": src_hash,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "original_mesh_count": len(original_meshes),
        "created_mesh_count": len(created),
        "created_curtain_count": 1,
        "created_side_cascade_count": len(sides),
                "created_back_strand_count": len(backs),
        "anchor_surface_objects": anchor_surface_objects,
        "root_anchor_sample_count": len(root_distances),
        "root_anchor_max_distance": max(root_distances) if root_distances else None,
        "root_anchor_average_distance": sum(root_distances) / len(root_distances) if root_distances else None,
        "hidden_legacy_panel_count": len(hidden),
        "hidden_legacy_panels": hidden,
        "original_mesh_topology_preserved": True,
        "original_skin_weights_preserved": True,
        "armature_bones_preserved": True,
        "actions_before": actions_before,
        "actions_after": actions_after,
        "materials_preserved": True,
        "shape_description": "roots of rear curtain and side/back cascades projected onto actual Face and Hair_Scalp surfaces, then smoothly blended into flowing strands",
        "reference_match": "long flowing wavy anime hair whose roots physically contact the head and scalp before cascading around shoulders",
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "glb_export_status": "deferred_to_preserve_animation_actions",
        "glb_export_error": None,
        "review_status": "root-attached candidate; inspect side/front/back contact before runtime approval"
    }
    report_path = os.path.join(out_dir, "joko-chan-v101-attached-hair-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V101_BLEND=" + blend_path)
    print("V101_REPORT=" + report_path)

if __name__ == "__main__":
    main()
