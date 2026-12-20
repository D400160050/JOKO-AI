"""Add independent parented side-hair bones to the JOKO blockout rig."""
import bpy

arm = bpy.data.objects.get("JOKO_Rig")
if not arm or arm.type != "ARMATURE":
    raise SystemExit("HAIR RIG BLOCKED: JOKO_Rig missing")
if "head" not in arm.data.bones:
    raise SystemExit("HAIR RIG BLOCKED: head bone missing")

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
head = arm.data.edit_bones["head"]
for side, label in [(-1, "L"), (1, "R")]:
    name = "hair." + label
    if name not in arm.data.edit_bones:
        bone = arm.data.edit_bones.new(name)
        bone.head = (side * 0.42, 0.12, 2.72)
        bone.tail = (side * 0.78, 0.18, 1.92)
        bone.parent = head
        bone.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
print("Added parented hair bones: hair.L and hair.R")
