"""Audit JOKO mesh weights and armature links; not a skinning quality approval."""
import bpy
from collections import Counter

rig = bpy.data.objects.get("JOKO_Rig")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("WEIGHT QA FAILED: JOKO_Rig missing")

errors, warnings = [], []
counts = Counter()
mesh_count = 0
weighted_vertices = 0
unweighted_vertices = 0
multi_group_vertices = 0
normalization_failures = 0
invalid_weights = 0

for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    mods = [m for m in obj.modifiers if m.type == "ARMATURE" and m.object == rig]
    if not mods:
        continue
    mesh_count += 1
    if len(mods) != 1:
        errors.append(f"{obj.name}: expected one JOKO armature modifier, got {len(mods)}")
    if not obj.vertex_groups:
        errors.append(f"{obj.name}: no vertex groups")
        continue
    for vertex in obj.data.vertices:
        # Validate every stored assignment before filtering active influences.
        # Otherwise NaN/negative values can be silently excluded by the
        # positive-weight filter and escape the audit.
        bad_assignment = False
        for assignment in vertex.groups:
            weight = assignment.weight
            if (
                not __import__("math").isfinite(weight)
                or weight < 0.0
                or weight > 1.0 + 1e-4
                or assignment.group < 0
                or assignment.group >= len(obj.vertex_groups)
            ):
                bad_assignment = True
                errors.append(
                    f"{obj.name}: vertex {vertex.index} has invalid stored weight/group assignment"
                )
        if bad_assignment:
            invalid_weights += 1

        active = [
            g for g in vertex.groups
            if __import__("math").isfinite(g.weight) and g.weight > 1e-6
        ]
        groups = [g.group for g in active]
        if not groups:
            unweighted_vertices += 1
            errors.append(f"{obj.name}: vertex {vertex.index} has no valid positive weight")
            continue
        weighted_vertices += 1
        if len(groups) > 1:
            multi_group_vertices += 1
        if len(groups) > 4:
            errors.append(f"{obj.name}: vertex {vertex.index} has {len(groups)} influences (max 4)")
        total = sum(g.weight for g in active)
        if abs(total - 1.0) > 1e-4:
            normalization_failures += 1
            errors.append(f"{obj.name}: vertex {vertex.index} weights sum to {total:.6f}, expected 1.0")
    for group in obj.vertex_groups:
        counts[group.name] += 1
        if group.name not in rig.data.bones:
            warnings.append(f"{obj.name}: vertex group '{group.name}' does not match a JOKO rig bone.")

    # Original side-lock meshes must follow their matching hair controls.
    if obj.name.startswith("Hair_Side_Lock"):
        expected_bone = "hair.L" if obj.location.x < 0 else "hair.R"
        expected_group = obj.vertex_groups.get(expected_bone)
        if expected_group is None:
            errors.append(f"{obj.name}: missing expected side-hair group {expected_bone}")
        else:
            wrong_hair_vertices = [
                vertex.index for vertex in obj.data.vertices
                if not any(
                    assignment.group == expected_group.index and assignment.weight > 1e-6
                    for assignment in vertex.groups
                )
            ]
            if wrong_hair_vertices:
                errors.append(
                    f"{obj.name}: {len(wrong_hair_vertices)} vertices are not weighted to {expected_bone}"
                )

    # Long hair ribbons are named with an explicit side. Their mesh origins
    # are at zero, so checking obj.location.x would misclassify both sides.
    if obj.name.startswith("Long_Hair_Lock"):
        if "_L_" in obj.name:
            expected_bone = "hair.L"
        elif "_R_" in obj.name:
            expected_bone = "hair.R"
        else:
            errors.append(f"{obj.name}: missing explicit L/R side marker")
            expected_bone = None
        if expected_bone:
            expected_group = obj.vertex_groups.get(expected_bone)
            if expected_group is None:
                errors.append(f"{obj.name}: missing expected hair group {expected_bone}")
            else:
                missing_side_weights = [
                    vertex.index for vertex in obj.data.vertices
                    if not any(
                        assignment.group == expected_group.index and assignment.weight > 1e-6
                        for assignment in vertex.groups
                    )
                ]
                if missing_side_weights:
                    errors.append(
                        f"{obj.name}: {len(missing_side_weights)} vertices are not weighted to {expected_bone}"
                    )
            opposite_bone = "hair.R" if expected_bone == "hair.L" else "hair.L"
            opposite_group = obj.vertex_groups.get(opposite_bone)
            if opposite_group is not None and any(
                assignment.group == opposite_group.index and assignment.weight > 1e-6
                for vertex in obj.data.vertices for assignment in vertex.groups
            ):
                errors.append(f"{obj.name}: contains weights from opposite hair control {opposite_bone}")

    # New face-framing ribbons must remain on their own side hair control.
    if obj.name.startswith("Face_Frame_Lock_"):
        if "_L_" in obj.name:
            expected_bone = "hair.L"
        elif "_R_" in obj.name:
            expected_bone = "hair.R"
        else:
            errors.append(f"{obj.name}: missing explicit L/R side marker")
            expected_bone = None
        if expected_bone:
            expected_group = obj.vertex_groups.get(expected_bone)
            if expected_group is None:
                errors.append(f"{obj.name}: missing expected side group {expected_bone}")
            else:
                missing_vertices = [
                    vertex.index for vertex in obj.data.vertices
                    if not any(
                        assignment.group == expected_group.index and assignment.weight > 1e-6
                        for assignment in vertex.groups
                    )
                ]
                if missing_vertices:
                    errors.append(
                        f"{obj.name}: {len(missing_vertices)} vertices are not weighted to {expected_bone}"
                    )
            opposite_bone = "hair.R" if expected_bone == "hair.L" else "hair.L"
            opposite_group = obj.vertex_groups.get(opposite_bone)
            if opposite_group is not None and any(
                assignment.group == opposite_group.index and assignment.weight > 1e-6
                for vertex in obj.data.vertices for assignment in vertex.groups
            ):
                errors.append(f"{obj.name}: contains opposite-side weights from {opposite_bone}")

    # Hand meshes must follow their corresponding arm, not the torso.
    if obj.name.startswith("Hand"):
        expected_bone = "upper_arm.L" if obj.location.x < 0 else "upper_arm.R"
        expected_group = obj.vertex_groups.get(expected_bone)
        stale_spine_group = obj.vertex_groups.get("spine")
        if expected_group is None:
            errors.append(f"{obj.name}: missing expected hand group {expected_bone}")
        else:
            wrong_hand_vertices = [
                vertex.index for vertex in obj.data.vertices
                if not any(
                    assignment.group == expected_group.index and assignment.weight > 1e-6
                    for assignment in vertex.groups
                )
            ]
            if wrong_hand_vertices:
                errors.append(
                    f"{obj.name}: {len(wrong_hand_vertices)} vertices are not weighted to {expected_bone}"
                )
        if stale_spine_group is not None and any(
            assignment.group == stale_spine_group.index and assignment.weight > 1e-6
            for vertex in obj.data.vertices for assignment in vertex.groups
        ):
            errors.append(f"{obj.name}: hand still has torso spine weights")

if mesh_count == 0:
    errors.append("No character meshes linked to JOKO_Rig")

print("JOKO WEIGHT AUDIT")
print("Rig-bound mesh objects:", mesh_count)
print("Weighted vertices:", weighted_vertices)
print("Unweighted vertices:", unweighted_vertices)
print("Vertices with multiple influences:", multi_group_vertices)
print("Weight normalization failures:", normalization_failures)
print("Invalid weight values:", invalid_weights)
print("Vertex-group object counts:", dict(counts))
if multi_group_vertices == 0:
    warnings.append("All vertices have at most one influence: rigid blockout weighting, not smooth skinning.")
if warnings:
    print("WARNINGS:")
    for item in warnings:
        print("-", item)
print("RESULT:", "PASS" if not errors else "FAIL")
for item in errors:
    print("ERROR:", item)
if errors:
    raise SystemExit(1)


# Deformation smoke test: confirm weighted vertices respond to a temporary pose.
# This is technical validation only, not approval of smooth production skinning.
from math import radians

def evaluated_coords(obj):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    result = [v.co.copy() for v in mesh.vertices]
    evaluated.to_mesh_clear()
    return result

deformation_targets = ("head", "spine", "upper_arm.L", "upper_arm.R", "hair.L", "hair.R")
deformation_failures = []
print("JOKO DEFORMATION SMOKE TEST")
for bone_name in deformation_targets:
    bone = rig.pose.bones.get(bone_name)
    if bone is None:
        deformation_failures.append(bone_name + ": missing bone")
        print(bone_name, "FAIL: missing bone")
        continue
    affected = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not any(
            m.type == "ARMATURE" and m.object == rig for m in obj.modifiers
        ):
            continue
        group = obj.vertex_groups.get(bone_name)
        if group is None:
            continue
        indices = [v.index for v in obj.data.vertices if any(
            a.group == group.index and a.weight > 1e-5 for a in v.groups
        )]
        if indices:
            affected.append((obj, indices))
    if not affected:
        deformation_failures.append(bone_name + ": no weighted mesh")
        print(bone_name, "FAIL: no weighted mesh")
        continue
    baseline = {obj.name: evaluated_coords(obj) for obj, _ in affected}
    old_mode = bone.rotation_mode
    old_rotation = bone.rotation_euler.copy()
    bone.rotation_mode = "XYZ"
    bone.rotation_euler[1] = old_rotation[1] + radians(12)
    bpy.context.view_layer.update()
    moved = 0
    for obj, indices in affected:
        posed = evaluated_coords(obj)
        for index in indices:
            if (posed[index] - baseline[obj.name][index]).length > 1e-5:
                moved += 1
    bone.rotation_euler = old_rotation
    bone.rotation_mode = old_mode
    bpy.context.view_layer.update()
    if moved:
        print(bone_name, "PASS; moved weighted vertices:", moved)
    else:
        deformation_failures.append(bone_name + ": no vertex movement")
        print(bone_name, "FAIL: no vertex movement")

# Test the floating robot-cat on its own armature.
robot_rig = bpy.data.objects.get("RobotCat_Rig")
print("ROBOT-CAT DEFORMATION SMOKE TEST")
if not robot_rig or robot_rig.type != "ARMATURE":
    deformation_failures.append("RobotCat_Rig missing")
else:
    for name in ("body", "face", "ear.L", "ear.R"):
        bone = robot_rig.pose.bones.get(name)
        if bone is None:
            deformation_failures.append("RobotCat_" + name + " missing bone")
            continue
        affected = []
        for obj in bpy.context.scene.objects:
            if obj.type != "MESH" or not any(m.type == "ARMATURE" and m.object == robot_rig for m in obj.modifiers):
                continue
            group = obj.vertex_groups.get(name)
            if group is None:
                continue
            ids = [v.index for v in obj.data.vertices if any(a.group == group.index and a.weight > 1e-5 for a in v.groups)]
            if ids:
                affected.append((obj, ids))
        if not affected:
            deformation_failures.append("RobotCat_" + name + " has no weighted mesh")
            continue
        before = {obj.name: evaluated_coords(obj) for obj, _ in affected}
        mode, rotation = bone.rotation_mode, bone.rotation_euler.copy()
        bone.rotation_mode = "XYZ"
        bone.rotation_euler[1] = rotation[1] + radians(12)
        bpy.context.view_layer.update()
        # Evaluate each object once per pose. Calling evaluated_coords inside
        # the vertex loop repeatedly rebuilds the same evaluated mesh and can
        # make this QA prohibitively slow on detailed companion geometry.
        posed = {obj.name: evaluated_coords(obj) for obj, _ in affected}
        moved = sum(
            1
            for obj, ids in affected
            for i in ids
            if (posed[obj.name][i] - before[obj.name][i]).length > 1e-5
        )
        bone.rotation_euler = rotation
        bone.rotation_mode = mode
        bpy.context.view_layer.update()
        print(name, "PASS" if moved else "FAIL", "moved vertices:", moved)
        if not moved:
            deformation_failures.append("RobotCat_" + name + " did not deform")

if deformation_failures:
    print("DEFORMATION QA FAILURES:", deformation_failures)
    raise SystemExit(1)
print("DEFORMATION SMOKE TEST: PASS")
