"""Run deterministic pose/deformation sanity checks on the JOKO blockout.

This checks evaluated mesh validity under representative bone rotations. It is
NOT artistic review, smooth-skinning approval, or release certification.
"""
import bpy
import math

rig = bpy.data.objects.get("JOKO_Rig")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("DEFORMATION QA BLOCKED: JOKO_Rig missing")

# Mute NLA preview clips so the test poses are deterministic.
tracks = list(rig.animation_data.nla_tracks) if rig.animation_data else []
old_mutes = [(track, track.mute) for track in tracks]
for track in tracks:
    track.mute = True

scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
mesh_objects = [
    obj for obj in scene.objects
    if obj.type == "MESH"
    and any(mod.type == "ARMATURE" and mod.object == rig for mod in obj.modifiers)
]
if not mesh_objects:
    raise SystemExit("DEFORMATION QA FAILED: no main-rig meshes found")

tests = {
    "head_turn": {"head": (0.0, math.radians(12), 0.0)},
    "left_arm_raise": {"upper_arm.L": (0.0, 0.0, math.radians(-18))},
    "right_arm_raise": {"upper_arm.R": (0.0, 0.0, math.radians(18))},
    "hair_sway": {"hair.L": (0.0, math.radians(8), 0.0),
                  "hair.R": (0.0, math.radians(-8), 0.0)},
}
errors = []
print("JOKO DEFORMATION SANITY QA")
print("Bound mesh count:", len(mesh_objects))

try:
    for pose_name, rotations in tests.items():
        for pb in rig.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0.0, 0.0, 0.0)
        for bone_name, rotation in rotations.items():
            pb = rig.pose.bones.get(bone_name)
            if pb is None:
                errors.append(pose_name + ": missing bone " + bone_name)
                continue
            pb.rotation_euler = rotation
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        checked = 0
        for obj in mesh_objects:
            evaluated = obj.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            try:
                if not mesh or not mesh.vertices:
                    errors.append(pose_name + ": empty evaluated mesh " + obj.name)
                    continue
                coords = [evaluated.matrix_world @ v.co for v in mesh.vertices]
                if any(not all(math.isfinite(c) for c in co) for co in coords):
                    errors.append(pose_name + ": non-finite coordinates " + obj.name)
                    continue
                mins = [min(co[i] for co in coords) for i in range(3)]
                maxs = [max(co[i] for co in coords) for i in range(3)]
                if max(maxs[i] - mins[i] for i in range(3)) < 0.02:
                    errors.append(pose_name + ": collapsed mesh " + obj.name)
                checked += 1
            finally:
                evaluated.to_mesh_clear()
        print("POSE", pose_name, "checked meshes:", checked)
finally:
    for pb in rig.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
    for track, muted in old_mutes:
        track.mute = muted
    bpy.context.view_layer.update()

print("RESULT:", "PASS" if not errors else "FAIL")
for error in errors:
    print("ERROR:", error)
if errors:
    raise SystemExit(1)
print("NOTE: geometric sanity only; inspect actual deformations in Blender before release.")
