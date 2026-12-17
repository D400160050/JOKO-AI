"""Create a subtle cyclic sway action for JOKO side locks."""
import bpy
from math import radians

rig = bpy.data.objects.get("JOKO_Rig")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("HAIR SWAY BLOCKED: JOKO_Rig missing")
for name in ("hair.L", "hair.R"):
    if rig.data.bones.get(name) is None:
        raise SystemExit("HAIR SWAY BLOCKED: missing " + name)

rig.animation_data_create()
previous_action = rig.animation_data.action
old = bpy.data.actions.get("JOKO_Hair_Sway")
if old:
    bpy.data.actions.remove(old)
action = bpy.data.actions.new("JOKO_Hair_Sway")
rig.animation_data.action = action

for bone_name, side in (("hair.L", -1.0), ("hair.R", 1.0)):
    pb = rig.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    for frame, degrees in ((1, 0.0), (12, 3.5), (24, 0.0), (36, -3.0), (48, 0.0)):
        pb.rotation_euler[1] = radians(degrees) * side
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)

# Restore the original active clip and store hair motion as a dedicated NLA strip.
rig.animation_data.action = previous_action
for track in list(rig.animation_data.nla_tracks):
    if track.name == "JOKO_Hair_Sway":
        rig.animation_data.nla_tracks.remove(track)
track = rig.animation_data.nla_tracks.new()
track.name = "JOKO_Hair_Sway"
strip = track.strips.new("JOKO_Hair_Sway", 1, action)
strip.frame_end = 48
strip.blend_type = "ADD"
strip.extrapolation = "NOTHING"
print("Created JOKO_Hair_Sway NLA strip for hair.L and hair.R")
