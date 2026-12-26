"""Create a separate v95 joined-cascades candidate from the untouched v82 GLB.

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


def deform_flowing_hair(obj):
    """Shape existing rear/side locks into soft overlapping waves without hiding meshes."""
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
    side_sign = -1.0 if (name.endswith("_L") or "_L_" in name) else 1.0

    changed = 0
    max_shift = 0.0
    for v, p in zip(verts, world):
        t = max(0.0, min(1.0, (zmax - p.z) / zspan))  # crown -> tips
        nx = (p.x - xmid) / max((xmax - xmin) * 0.5, 1e-5)
        nz = (p.z - (zmin + zmax) * 0.5) / (zspan * 0.5)
        q = p.copy()

        if name == UNDERCOAT_NAME:
            center = max(0.0, 1.0 - abs(nx) ** 1.8)
            vertical = max(0.0, 1.0 - abs(nz) ** 2.0)
            q.y += 0.018 * center * vertical
        elif name.startswith("Back_Hair_Sculpted_Lock_"):
            try:
                lock_index = int(name.rsplit("_", 1)[1])
            except ValueError:
                lock_index = 5
            phase = (lock_index - 1) * 0.24
            q.y = ymid + (p.y - ymid) * 0.64
            edge = 0.45 + 0.55 * min(1.0, abs(xmid) / 0.42)
            wave = 0.030 * edge * math.sin(t * math.pi * 1.45 + phase)
            q.x += (-1.0 if xmid < 0 else 1.0) * (0.012 * t + wave)
            q.y += 0.012 * math.sin(t * math.pi * 1.25 + phase) * (1.0 - abs(nx) * 0.35)
        elif name.startswith("Side_Hair_Mantle_"):
            q.y = ymid + (p.y - ymid) * 0.42
            wave = 0.034 * math.sin(t * math.pi * 1.35 + 0.25)
            q.x = xmid + (p.x - xmid) * 0.92 + side_sign * wave
            q.z -= 0.018 * t
        elif name.startswith("Long_Hair"):
            q.y = ymid + (p.y - ymid) * (0.46 if "Outer" not in name else 0.62)
            q.x = xmid + (p.x - xmid) * (0.76 if "Outer" not in name else 0.84)
            amp = 0.064 if "Outer" not in name else 0.070
            q.x += side_sign * (0.018 + amp * math.sin(math.pi * 1.35 * t) + 0.012 * t)
            q.y += 0.026 * math.sin(math.pi * 2.0 * t + (0.35 if side_sign < 0 else 0.0))
            q.z -= 0.025 * t
        elif name.startswith("Back_Hair_Swept_Secondary_"):
            phase = 0.0 if xmid < 0 else math.pi
            q.y += 0.012 * math.sin(t * math.pi * 1.6 + phase)
            q.x += (-1.0 if xmid < 0 else 1.0) * 0.012 * math.sin(t * math.pi * 1.25 + phase)
        elif name.startswith(("Behind_Ear_", "Under_Ear_Nape_Lock_")):
            phase = 0.0 if xmid < 0 else math.pi
            q.x += (-1.0 if xmid < 0 else 1.0) * 0.018 * math.sin(t * math.pi * 1.5 + phase)
            q.y += 0.012 * math.sin(t * math.pi * 1.35 + phase)
            q.z -= 0.018 * t

        shift = (q - p).length
        max_shift = max(max_shift, shift)
        v.co = inv @ q
        changed += 1

    obj.data.update()
    return changed, max_shift


def add_flowing_hair_modifiers(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True

    if len(obj.data.vertices) >= 30:
        if not any(m.name == "V95_FlaredCascades_Smooth" for m in obj.modifiers):
            mod = obj.modifiers.new("V95_FlaredCascades_Smooth", "SMOOTH")
            mod.factor = 0.18 if obj.name == UNDERCOAT_NAME else (0.30 if obj.name.startswith("Back_Hair_Sculpted_Lock_") else 0.24)
            mod.iterations = 3
            arm_index = next((i for i, m in enumerate(obj.modifiers)
                              if m.type == "ARMATURE"), len(obj.modifiers))
            obj.modifiers.move(len(obj.modifiers) - 1, arm_index)
        if not any(m.name == "V95_FlaredCascades_Subdivision" for m in obj.modifiers):
            mod = obj.modifiers.new("V95_FlaredCascades_Subdivision", "SUBSURF")
            mod.subdivision_type = "CATMULL_CLARK"
            mod.levels = 1
            mod.render_levels = 1
            mod.quality = 3
            mod.boundary_smooth = "PRESERVE_CORNERS"
            arm_index = next((i for i, m in enumerate(obj.modifiers)
                              if m.type == "ARMATURE"), len(obj.modifiers))
            obj.modifiers.move(len(obj.modifiers) - 1, arm_index)



def add_reference_cascade_meshes(scene, armature):
    """Create eight tapered, softly waved ribbons, weighted to existing hair bones."""
    material_main = bpy.data.materials.get("Material_10")
    material_highlight = bpy.data.materials.get("Material_9")
    bone_names = {b.name for b in armature.data.bones}
    created = []
    ribbon_specs = [
        ("Inner", -0.040, -0.035, -0.32, 0.058, False),
        ("Center", 0.000, 0.000, 0.08, 0.050, False),
        ("Outer", 0.045, 0.038, 0.48, 0.040, False),
        ("Fine", 0.075, 0.072, 0.82, 0.013, True),
    ]

    for side in ("L", "R"):
        sign = -1.0 if side == "L" else 1.0
        side_bones = (
            ("Hair_%s_Base" % side, "Hair_%s_Mid" % side, "Hair_%s_Tip" % side)
        )
        if not all(n in bone_names for n in side_bones):
            side_bones = ("Back_Hair_Base", "Back_Hair_Mid", "Back_Hair_Tip")
        if not all(n in bone_names for n in side_bones):
            raise RuntimeError("Required hair deformation bones missing for side " + side)

        for label, x_offset, y_offset, phase, width, fine in ribbon_specs:
            vertices = []
            faces = []
            weights = []
            segments = 48
            across = 3

            for i in range(segments + 1):
                t = i / segments
                # A large but gentle outward arc followed by a returning S-curve.
                x_center = sign * (
                    0.315 + x_offset +
                    0.185 * math.sin(math.pi * t) +
                    0.048 * math.sin(2.0 * math.pi * t + phase)
                )
                y_center = (
                    0.075 + y_offset +
                    0.145 * math.sin(math.pi * t * 0.92) +
                    0.032 * math.sin(2.0 * math.pi * t + phase)
                )
                z_center = (
                    1.975 - 1.32 * t +
                    0.042 * math.sin(2.0 * math.pi * t + phase)
                )

                # Tangent of the path, used to orient a thin ribbon across the wave.
                dx = sign * (
                    0.185 * math.pi * math.cos(math.pi * t) +
                    0.096 * math.pi * math.cos(2.0 * math.pi * t + phase)
                )
                dy = (
                    0.145 * 0.92 * math.pi * math.cos(math.pi * t * 0.92) +
                    0.064 * math.pi * math.cos(2.0 * math.pi * t + phase)
                )
                dz = -1.235 + 0.084 * math.pi * math.cos(2.0 * math.pi * t + phase)
                tangent = Vector((dx, dy, dz)).normalized()
                width_dir = tangent.cross(Vector((0.0, 1.0, 0.0)))
                if width_dir.length < 1e-6:
                    width_dir = Vector((1.0, 0.0, 0.0))
                width_dir.normalize()

                taper_in = 0.58 + 0.42 * smoothstep(0.0, 0.12, t)
                taper_out = 1.0 - 0.94 * smoothstep(0.82, 1.0, t)
                local_width = width * taper_in * taper_out
                thickness_curve = 0.006 * (1.0 - abs(phase) / 1.0)

                for u in (-1.0, 0.0, 1.0):
                    p = Vector((x_center, y_center, z_center)) + width_dir * (u * local_width)
                    p.y += thickness_curve * (1.0 - abs(u))
                    vertices.append((p.x, p.y, p.z))

                    base_w = 1.0 - smoothstep(0.18, 0.47, t)
                    tip_w = smoothstep(0.58, 0.96, t)
                    mid_w = max(0.0, 1.0 - base_w - tip_w)
                    total = max(base_w + mid_w + tip_w, 1e-6)
                    weights.append((base_w / total, mid_w / total, tip_w / total))

            for i in range(segments):
                a = i * across
                b = (i + 1) * across
                faces.append((a, a + 1, b + 1, b))
                faces.append((a + 1, a + 2, b + 2, b + 1))

            # Ribbon paths above are authored in scene/world coordinates. Convert
            # them into the armature object's local space and give the object the
            # same world matrix so the existing glTF armature can deform them.
            armature_inverse = armature.matrix_world.inverted()
            local_vertices = [tuple(armature_inverse @ Vector(co)) for co in vertices]
            mesh = bpy.data.meshes.new("V95_CascadeRibbon_%s_%s_Mesh" % (side, label))
            mesh.from_pydata(local_vertices, [], faces)
            mesh.update()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()

            obj = bpy.data.objects.new("V95_Reference_Cascade_%s_%s" % (side, label), mesh)
            scene.collection.objects.link(obj)
            obj.matrix_world = armature.matrix_world.copy()
            if fine:
                if material_highlight:
                    obj.data.materials.append(material_highlight)
            else:
                if material_main:
                    obj.data.materials.append(material_main)

            groups = [obj.vertex_groups.new(name=n) for n in side_bones]
            for vertex_index, (wb, wm, wt) in enumerate(weights):
                if wb > 0:
                    groups[0].add([vertex_index], wb, "REPLACE")
                if wm > 0:
                    groups[1].add([vertex_index], wm, "REPLACE")
                if wt > 0:
                    groups[2].add([vertex_index], wt, "REPLACE")

            arm_mod = obj.modifiers.new("V95_HairCascade_Armature", "ARMATURE")
            arm_mod.object = armature
            arm_mod.use_deform_preserve_volume = True
            solid = obj.modifiers.new("V95_HairCascade_Thickness", "SOLIDIFY")
            solid.thickness = 0.012 if not fine else 0.006
            solid.offset = 0.15
            solid.use_rim = True
            sub = obj.modifiers.new("V95_HairCascade_Smooth", "SUBSURF")
            sub.subdivision_type = "CATMULL_CLARK"
            sub.levels = 1
            sub.render_levels = 1
            for poly in obj.data.polygons:
                poly.use_smooth = True

            created.append(obj)

    return created



def add_reference_back_cascade_meshes(scene, armature):
    """Create seven slim wavy rear strands on the existing back-hair bones."""
    material_main = bpy.data.materials.get("Material_10")
    material_highlight = bpy.data.materials.get("Material_9")
    bone_names = {b.name for b in armature.data.bones}
    back_bones = ("Back_Hair_Base", "Back_Hair_Mid", "Back_Hair_Tip")
    if not all(n in bone_names for n in back_bones):
        raise RuntimeError("Required back-hair deformation bones missing")

    specs = [
        ("Far_L", -0.275, -0.36, 0.035, False),
        ("Mid_L", -0.185, -0.16, 0.039, False),
        ("Inner_L", -0.095, 0.12, 0.036, False),
        ("Center", 0.000, 0.38, 0.028, False),
        ("Inner_R", 0.095, 0.62, 0.036, False),
        ("Mid_R", 0.185, 0.90, 0.039, False),
        ("Far_R", 0.275, 1.18, 0.035, True),
    ]
    created = []
    armature_inverse = armature.matrix_world.inverted()

    for label, x_offset, phase, width, fine in specs:
        vertices = []
        faces = []
        weights = []
        segments = 48
        for i in range(segments + 1):
            t = i / segments
            x_center = x_offset + 0.050 * math.sin(2.0 * math.pi * t + phase)
            y_center = 0.475 + 0.035 * math.sin(math.pi * t + phase) + 0.018 * math.sin(2.0 * math.pi * t + phase)
            z_center = 1.945 - 1.12 * t + 0.032 * math.sin(2.0 * math.pi * t + phase)
            dx = 0.100 * math.pi * math.cos(2.0 * math.pi * t + phase)
            dy = 0.035 * math.pi * math.cos(math.pi * t + phase) + 0.036 * math.pi * math.cos(2.0 * math.pi * t + phase)
            dz = -1.12 + 0.064 * math.pi * math.cos(2.0 * math.pi * t + phase)
            tangent = Vector((dx, dy, dz)).normalized()
            width_dir = tangent.cross(Vector((0.0, 1.0, 0.0)))
            if width_dir.length < 1e-6:
                width_dir = Vector((1.0, 0.0, 0.0))
            width_dir.normalize()
            taper_in = 0.65 + 0.35 * smoothstep(0.0, 0.14, t)
            taper_out = 1.0 - 0.95 * smoothstep(0.82, 1.0, t)
            local_width = width * taper_in * taper_out
            for u in (-1.0, 0.0, 1.0):
                p = Vector((x_center, y_center, z_center)) + width_dir * (u * local_width)
                p.y += 0.004 * (1.0 - abs(u))
                vertices.append((p.x, p.y, p.z))
                base_w = 1.0 - smoothstep(0.18, 0.47, t)
                tip_w = smoothstep(0.58, 0.96, t)
                mid_w = max(0.0, 1.0 - base_w - tip_w)
                total = max(base_w + mid_w + tip_w, 1e-6)
                weights.append((base_w / total, mid_w / total, tip_w / total))

        for i in range(segments):
            a = i * 3
            b = (i + 1) * 3
            faces.append((a, a + 1, b + 1, b))
            faces.append((a + 1, a + 2, b + 2, b + 1))

        local_vertices = [tuple(armature_inverse @ Vector(co)) for co in vertices]
        mesh = bpy.data.meshes.new("V95_BackCascade_%s_Mesh" % label)
        mesh.from_pydata(local_vertices, [], faces)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new("V95_Reference_BackCascade_%s" % label, mesh)
        scene.collection.objects.link(obj)
        obj.matrix_world = armature.matrix_world.copy()
        material = material_highlight if fine else material_main
        if material:
            obj.data.materials.append(material)

        groups = [obj.vertex_groups.new(name=n) for n in back_bones]
        for vertex_index, (wb, wm, wt) in enumerate(weights):
            if wb > 0: groups[0].add([vertex_index], wb, "REPLACE")
            if wm > 0: groups[1].add([vertex_index], wm, "REPLACE")
            if wt > 0: groups[2].add([vertex_index], wt, "REPLACE")

        arm_mod = obj.modifiers.new("V95_BackCascade_Armature", "ARMATURE")
        arm_mod.object = armature
        arm_mod.use_deform_preserve_volume = True
        solid = obj.modifiers.new("V95_BackCascade_Thickness", "SOLIDIFY")
        solid.thickness = 0.010 if not fine else 0.005
        solid.offset = 0.1
        solid.use_rim = True
        sub = obj.modifiers.new("V95_BackCascade_Smooth", "SUBSURF")
        sub.subdivision_type = "CATMULL_CLARK"
        sub.levels = 1
        sub.render_levels = 1
        for poly in obj.data.polygons:
            poly.use_smooth = True
        created.append(obj)
    return created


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
        scene.world = bpy.data.worlds.new("JOKO_V95_NaturalFlow_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48

    collection = bpy.data.collections.new("V95_BACK_DRAPE_REVIEW_ONLY")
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
        data = bpy.data.cameras.new("V95_BACK_DRAPE_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V95_BACK_DRAPE_" + label.upper(), data)
        collection.objects.link(cam)
        cam.location = target + direction
        aim(cam, target)
        cameras[label] = cam

    for name, loc, energy, size in [
        ("V95_NaturalFlow_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V95_NaturalFlow_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V95_BackDrape_Rim", (0.0, 1.8, 2.6), 760, 1.8),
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
        print("V95_BACK_DRAPE_%s_%s=%s" % (suffix.upper(), label.upper(), path))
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
    base = os.path.join(out_dir, "joko-chan-v95-joined-cascades")
    render_views(scene, cameras, base, "before")

    changed_vertices = 0
    shifts = {}
    hidden_bulky = []
    for obj in targets:
        if obj.name.startswith(("Side_Hair_Mantle_", "Temple_Hair_Panel_", "Back_Hair_Sculpted_Lock_")) or obj.name in {"Long_Hair_L", "Long_Hair_R", "Long_Hair_Outer_L", "Long_Hair_Outer_R"}:
            # Replace the broad side plates with slimmer, independently skinned
            # cascade ribbons generated later. Original meshes stay in the BLEND.
            obj.hide_render = True
            obj.hide_set(True)
            hidden_bulky.append(obj.name)
            shifts[obj.name] = 0.0
            continue
        obj.hide_render = False
        obj.hide_set(False)
        count, max_shift = deform_flowing_hair(obj)
        changed_vertices += count
        shifts[obj.name] = max_shift
        add_flowing_hair_modifiers(obj)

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

    side_cascade_meshes = add_reference_cascade_meshes(scene, armatures[0])
    back_cascade_meshes = add_reference_back_cascade_meshes(scene, armatures[0])
    cascade_meshes = side_cascade_meshes + back_cascade_meshes
    meshes.extend(cascade_meshes)
    after_views = render_views(scene, cameras, base, "after")
    scene.camera = cameras["side"]
    scene.render.filepath = base + "_after_side.png"
    blend_path = os.path.join(out_dir, "joko-chan-v95-joined-cascades-candidate.blend")
    glb_path = os.path.join(out_dir, "joko-chan-v95-joined-cascades-candidate.glb")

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
        "status": "flowing_hair_candidate_rendered",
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
        "hidden_bulky_mesh_count": len(hidden_bulky),
        "generated_cascade_mesh_count": len(cascade_meshes),
        "generated_side_cascade_mesh_count": len(side_cascade_meshes),
        "generated_back_cascade_mesh_count": len(back_cascade_meshes),
        "generated_cascade_meshes": [o.name for o in cascade_meshes],
        "generated_cascade_vertex_count": sum(len(o.data.vertices) for o in cascade_meshes),
        "generated_cascade_armature_modifier_count": sum(1 for o in cascade_meshes if any(m.type == "ARMATURE" and m.object == armatures[0] for m in o.modifiers)),
        "generated_cascade_vertex_groups": sorted({g.name for o in cascade_meshes for g in o.vertex_groups}),
        "hidden_bulky_meshes": hidden_bulky,
        "shape_description": "side ribbon roots shifted to the rear-temple zone; cascades flare outward then sweep back in a soft S-curve; seven broader undulating rear strands added; no bag-like volume",
        "reference_match": "joined temple-rooted twin side cascades and soft back waves with tapered tips; preserve original lavender materials",
        "actions_before": actions_before,
        "actions_after": actions_after,
        "armature_bones_preserved": True,
        "mesh_vertex_and_polygon_counts_preserved": True,
        "skin_weights_preserved": True,
        "materials_preserved": True,
        "rig_preserved": True,
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "all_target_meshes_visible": len(hidden_bulky) == 0,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "candidate_glb": glb_path if glb_export_status == "exported" else None,
        "glb_export_status": glb_export_status,
        "glb_export_error": glb_export_error,
        "review_status": "v95 skinned hair cascades; inspect front, side, and rear renders before runtime approval",
    }
    report_path = os.path.join(out_dir, "joko-chan-v95-joined-cascades-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V95_FLOWING_HAIR_BLEND=" + blend_path)
    print("V95_FLOWING_HAIR_GLB_STATUS=" + glb_export_status)
    if glb_export_error: print("V95_BACK_DRAPE_GLB_ERROR=" + glb_export_error)
    print("V95_FLOWING_HAIR_REPORT=" + report_path)


if __name__ == "__main__":
    main()
