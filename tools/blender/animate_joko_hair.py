"""Create a subtle side-lock sway action on the dedicated hair bones."""
import bpy
from math import radians

rig = bpy.data.objects.get("JOKO_Rig")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("HAIR ANIMATION BLOCKED: JOKO_Rig missing")
for name in ("hair.L", "hair.R"):
    if rig.data.bones.get(name) is None:
        raise SystemExit("HAIR ANIMATION BLOCKED: missing " + name)

action = bpy.data.actions.get("JOKO_Hair_Sway")
if action:
    bpy.data.actions.remove(action)
action = bpy.data.actions.new("JOKO_Hair_Sway")
rig.animation_data_create()
for bone_name, sign in (("hair.L", -1.0), ("hair.R", 1.0)):
    rig.pose.bones[bone_name].rotation_mode = "XYZ"
    for frame, angle in ((1, 0.0), (12, radians(4.0)*sign), (24, 0.0), (36, radians(-3.0)*sign), (48, 0.0)):
        rig.pose.bones[bone_name].rotation_euler[1] = angle
        rig.pose.bones[bone_name].keyframe_insert(
            data_path="rotation_euler", frame=frame, group=bone_name
        )
# Move newly created f-curves into the named action if Blender created it as active.
if rig.animation_data.action and rig.animation_data.action != action:
    action = rig.animation_data.action
for track in list(rig.animation_data.nla_tracks):
    if track.name == "JOKO_Hair_Sway":
        rig.animation_data.nla_tracks.remove(track)
track = rig.animation_data.nla_tracks.new()
track.name = "JOKO_Hair_Sway"
strip = track.strips.new("JOKO_Hair_Sway", 1, action)
strip.frame_end = 48
strip.blend_type = "REPLACE"
print("Created hair sway action for hair.L and hair.R")
