"""Bind primitive JOKO-CHAN blockout meshes to the scaffold armature.

Run after build_joko_blockout.py in Blender:
  blender --background joko_chan_blockout.blend --python tools/blender/bind_joko_blockout.py

This uses rigid per-part weights for a blockout preview. It is NOT production
skinning: no smooth deformation, corrective weights, facial rig, or QA.
Robot-cat parts are deliberately excluded for a separate companion rig.
"""
import bpy

ARMATURE_NAME = "JOKO_Rig"
EXCLUDED_PREFIXES = ("RobotCat_", "Preview_", "Key_Light", "Rim_Light")
BONE_RULES = (
    (("Head_", "Hair_", "Front_Bang", "Cat_Ear", "Headphone_", "Eye_"), "head"),
    (("Body_", "Neck", "Chest_", "Sleeve_", "Upper_Arm", "Hand"), "spine"),
    (("Leg", "Boot"), "root"),
)

arm = bpy.data.objects.get(ARMATURE_NAME)
if arm is None or arm.type != "ARMATURE":
    raise SystemExit("BIND BLOCKED: JOKO_Rig armature not found")

bone_names = {bone.name for bone in arm.data.bones}
required = {"root", "spine", "head", "upper_arm.L", "upper_arm.R", "upper_leg.L", "upper_leg.R"}
missing = required - bone_names
if missing:
    raise SystemExit("BIND BLOCKED: missing bones: " + ", ".join(sorted(missing)))

bound = []
skipped = []
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH" or obj.name.startswith(EXCLUDED_PREFIXES):
        continue

    # Assign each separate blockout part to a sensible scaffold bone.
    target = "spine"
    for prefixes, bone_name in BONE_RULES:
        if obj.name.startswith(prefixes):
            target = bone_name
            break
    # Side locks must be assigned before the broad Hair_ -> head rule.
    if obj.name.startswith("Hair_Side_Lock"):
        target = "hair.L" if obj.location.x < 0 else "hair.R"
    elif obj.name.startswith("Upper_Arm"):
        target = "upper_arm.L" if obj.location.x < 0 else "upper_arm.R"
    elif obj.name.startswith("Hand"):
        target = "upper_arm.L" if obj.location.x < 0 else "upper_arm.R"
        # Remove the previous body assignment when rebinding an existing scene.
        stale_body_group = obj.vertex_groups.get("spine")
        if stale_body_group is not None:
            obj.vertex_groups.remove(stale_body_group)
    elif obj.name.startswith(("Leg", "Boot")):
        target = "upper_leg.L" if obj.location.x < 0 else "upper_leg.R"

    if target not in bone_names:
        skipped.append(obj.name + " (no matching bone)")
        continue

    group = obj.vertex_groups.get(target) or obj.vertex_groups.new(name=target)
    if len(obj.data.vertices):
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")

    modifier = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if modifier is None:
        modifier = obj.modifiers.new("JOKO_Rig", "ARMATURE")
    modifier.object = arm
    obj.parent = arm
    obj.matrix_parent_inverse = arm.matrix_world.inverted()
    bound.append((obj.name, target))

print("BLOCKOUT BIND complete:", len(bound), "mesh parts")
print("Rigid assignments:", bound)
if skipped:
    print("Skipped:", skipped)
print("WARNING: rigid blockout weights only; refine weights and test deformations before production.")
