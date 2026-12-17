"""Create a separate robot-cat armature and preview actions.

Run after build_joko_blockout.py:
  blender --background joko_chan_blockout.blend --python tools/blender/build_robot_cat_rig.py

This is a rigid blockout rig, not production deformation or final animation.
"""
import bpy
import math

ROBOT_PREFIXES = ("RobotCat_",)
robot_parts = [
    obj for obj in bpy.context.scene.objects
    if obj.type == "MESH" and obj.name.startswith(ROBOT_PREFIXES)
]
if not robot_parts:
    raise SystemExit("ROBOT RIG BLOCKED: no RobotCat_ mesh parts found")

existing = bpy.data.objects.get("RobotCat_Rig")
if existing:
    bpy.data.objects.remove(existing, do_unlink=True)

data = bpy.data.armatures.new("RobotCat_Armature")
rig = bpy.data.objects.new("RobotCat_Rig", data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

root = data.edit_bones.new("root")
root.head = (-1.25, 0.02, 1.25)
root.tail = (-1.25, 0.02, 1.65)
body = data.edit_bones.new("body")
body.head = (-1.25, 0.02, 1.65)
body.tail = (-1.25, 0.02, 1.95)
body.parent = root
head = data.edit_bones.new("face")
head.head = (-1.25, -0.12, 1.72)
head.tail = (-1.25, -0.12, 1.95)
head.parent = body
for side, x in (("L", -1.47), ("R", -1.03)):
    ear = data.edit_bones.new("ear." + side)
    ear.head = (x, 0.02, 1.95)
    ear.tail = (x, 0.02, 2.18)
    ear.parent = head
bpy.ops.object.mode_set(mode="OBJECT")
rig.select_set(False)

for obj in robot_parts:
    if obj.name == "RobotCat_Core" or obj.name == "RobotCat_Face":
        bone = "body" if obj.name.endswith("Core") else "face"
    elif obj.name.startswith("RobotCat_Ear"):
        bone = "ear.L" if obj.location.x < -1.25 else "ear.R"
    else:
        bone = "face"
    group = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
    group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    modifier = obj.modifiers.new("RobotCat_Rig", "ARMATURE")
    modifier.object = rig
    obj.parent = rig
    obj.matrix_parent_inverse = rig.matrix_world.inverted()

def action(name, poses, loop):
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions.new(name)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    for frame, values in poses:
        for bone_name, rotation in values.items():
            pb = rig.pose.bones.get(bone_name)
            if pb:
                pb.rotation_euler = rotation
                pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)
    result = rig.animation_data.action
    result["loop_hint"] = bool(loop)
    bpy.ops.object.mode_set(mode="OBJECT")
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, int(result.frame_range[0]), result)

action("robot_idle", [
    (1, {"root": (0, 0, 0)}),
    (16, {"root": (0, 0, math.radians(2))}),
    (32, {"root": (0, 0, 0)}),
], True)
action("robot_happy", [
    (1, {"root": (0, 0, 0), "ear.L": (0, 0, 0), "ear.R": (0, 0, 0)}),
    (6, {"root": (math.radians(-7), 0, 0), "ear.L": (0, 0, math.radians(-8)), "ear.R": (0, 0, math.radians(8))}),
    (12, {"root": (0, 0, 0), "ear.L": (0, 0, 0), "ear.R": (0, 0, 0)}),
], False)
action("robot_sleep", [
    (1, {"root": (0, 0, 0)}),
    (20, {"root": (math.radians(5), 0, 0)}),
    (40, {"root": (0, 0, 0)}),
], True)

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
for pb in rig.pose.bones:
    pb.rotation_euler = (0, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")
rig.animation_data.action = None
print("Robot-cat rigid rig and three preview actions created; visual QA still required.")
