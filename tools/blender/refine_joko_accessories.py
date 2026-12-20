"""Accessory refinement pass for JOKO-CHAN's cat-ear headset and robot-cat.

Adds inset ear panels, concentric ear-cup trims, and restrained chest/robot
status details. All additions remain editable meshes and are bound by the
existing detail-pass binder. This is still a blockout refinement.
"""
import bpy
import math

def get_or_make(name, color, metallic=0.25, emission=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*color, 1.0)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = 0.28
        if emission:
            sock = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
            if sock:
                sock.default_value = (*color, 1.0)
            strength = bs.inputs.get("Emission Strength")
            if strength:
                strength.default_value = emission
    return mat

cyan = get_or_make("JOKO Cyan Glow", (0.02, 0.72, 0.95), 0.2, 2.0)
violet = get_or_make("JOKO Violet Glow", (0.38, 0.08, 0.95), 0.2, 1.2)
silver = get_or_make("JOKO Tech Silver", (0.22, 0.28, 0.38), 0.8)

# Rounded triangular inset panels sit just in front of the existing headset ears.
def ear_inset(name, side, material):
    cx = side * 0.43
    verts = [
        (cx - 0.105, -0.151, 3.245),
        (cx + 0.105, -0.151, 3.245),
        (cx + 0.012, -0.158, 3.465),
        (cx - 0.012, -0.158, 3.465),
    ]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    solid = obj.modifiers.new("Inset_Thickness", "SOLIDIFY")
    solid.thickness = 0.018
    bevel = obj.modifiers.new("Inset_Soft_Edge", "BEVEL")
    bevel.width = 0.018
    bevel.segments = 4
    obj["visual_role"] = "HEADPHONE CAT-EAR INSET - BLOCKOUT"
    return obj

for side, label in ((-1, "L"), (1, "R")):
    ear_inset("Headphone_CatEar_Inset_" + label, side, violet if side < 0 else cyan)

    # Concentric rings on the outward-facing ear cups.
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48, minor_segments=12,
        location=(side * 0.78, -0.158, 2.52),
        major_radius=0.105, minor_radius=0.012,
        rotation=(math.radians(90), 0, 0)
    )
    ring = bpy.context.object
    ring.name = "Headphone_Cup_Ring_" + label
    ring.data.materials.append(silver)
    for p in ring.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_torus_add(
        major_segments=40, minor_segments=10,
        location=(side * 0.78, -0.176, 2.52),
        major_radius=0.064, minor_radius=0.009,
        rotation=(math.radians(90), 0, 0)
    )
    inner = bpy.context.object
    inner.name = "Headphone_Cup_Inner_Ring_" + label
    inner.data.materials.append(violet if side < 0 else cyan)
    for p in inner.data.polygons:
        p.use_smooth = True

# Small layered chest insignia, kept subtle so it does not dominate the outfit.
bpy.ops.mesh.primitive_torus_add(
    major_segments=40, minor_segments=10,
    location=(0, -0.342, 1.72),
    major_radius=0.105, minor_radius=0.012,
    rotation=(math.radians(90), 0, 0)
)
badge = bpy.context.object
badge.name = "Jacket_Chest_Insignia_Ring"
badge.data.materials.append(silver)
for p in badge.data.polygons:
    p.use_smooth = True

# Robot-cat visor gets a fine perimeter and two status lights.
bpy.ops.mesh.primitive_torus_add(
    major_segments=40, minor_segments=8,
    location=(-1.25, -0.294, 1.75),
    major_radius=0.175, minor_radius=0.008,
    rotation=(math.radians(90), 0, 0)
)
visor = bpy.context.object
visor.name = "RobotCat_Visor_Trim"
visor.data.materials.append(silver)
for p in visor.data.polygons:
    p.use_smooth = True

for side in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=10,
        location=(-1.25 + side * 0.20, -0.305, 1.75),
        scale=(0.018, 0.012, 0.018)
    )
    light = bpy.context.object
    light.name = "RobotCat_Status_Light_" + ("L" if side < 0 else "R")
    light.data.materials.append(cyan if side < 0 else violet)
    for p in light.data.polygons:
        p.use_smooth = True

bpy.context.scene["accessory_refinement_stage"] = (
    "CAT-EAR INSETS, HEADSET CUP RINGS, CHEST INSIGNIA, ROBOT VISOR"
)
print("JOKO accessory refinement pass added.")
