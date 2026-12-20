"""Validate the generated JOKO-CHAN blockout scene inside Blender.

Run:
  blender --background joko_chan_blockout.blend --python tools/blender/validate_joko_scene.py

Returns a non-zero exit code if required scene elements are absent.
This is structural validation only; it cannot replace visual/deformation QA.
"""
import bpy
import sys

errors = []
warnings = []

def check(condition, message):
    if condition:
        print("PASS:", message)
    else:
        errors.append(message)
        print("FAIL:", message)

def get_action_names(rig):
    if not rig or not rig.animation_data:
        return set()
    return {
        strip.action.name
        for track in rig.animation_data.nla_tracks
        for strip in track.strips
        if strip.action
    }

# Open-front crown shell regression checks.
crown = bpy.data.objects.get("Hair_Crown_Unifying_Shell")
check(crown is not None and crown.type == "MESH", "open-front hair crown mesh exists")
if crown and crown.type == "MESH":
    check(len(crown.data.vertices) >= 1000, "hair crown has a dense curved shell")
    check(crown.get("hair_shell_design") == "SCALP COVER / CONTINUOUS LONGER REAR BOB BLOCKOUT",
          "hair crown carries open-forehead design marker")
    check(any(m.type == "ARMATURE" for m in crown.modifiers),
          "hair crown remains attached to the character rig")
    check(len(crown.vertex_groups) > 0, "hair crown retains vertex groups")

main = bpy.data.objects.get("JOKO_Rig")
robot = bpy.data.objects.get("RobotCat_Rig")
check(main is not None and main.type == "ARMATURE", "main JOKO_Rig exists")
check(robot is not None and robot.type == "ARMATURE", "RobotCat_Rig exists")

for name in (
    "Eye_White", "Eye_White.001",
    "Eye_Iris", "Eye_Iris.001",
    "Eye_Pupil", "Eye_Pupil.001",
    "Eye_Glint", "Eye_Glint.001",
):
    eye = bpy.data.objects.get(name)
    check(
        eye is not None and eye.type == "MESH" and eye.data.shape_keys is not None
        and eye.data.shape_keys.key_blocks.get("Blink") is not None,
        name + " has coordinated Blink shape key",
    )

mouth = bpy.data.objects.get("Mouth_Control")
mouth_keys = set(mouth.data.shape_keys.key_blocks.keys()) if mouth and mouth.data.shape_keys else set()
check("Mouth_Open" in mouth_keys, "mouth has Mouth_Open shape key")
check("Smile" in mouth_keys, "mouth has Smile shape key")

for clip in ("idle", "listen", "speak", "wake_reaction"):
    check(clip in get_action_names(main), "main animation " + clip + " exists")
for clip in ("robot_idle", "robot_happy", "robot_sleep"):
    check(clip in get_action_names(robot), "robot animation " + clip + " exists")

main_bound = [
    obj for obj in bpy.context.scene.objects if obj.type == "MESH"
    and any(mod.type == "ARMATURE" and mod.object == main for mod in obj.modifiers)
]
check(len(main_bound) >= 10, "at least 10 character mesh parts bound to main rig")

robot_bound = [
    obj for obj in bpy.context.scene.objects if obj.type == "MESH"
    and any(mod.type == "ARMATURE" and mod.object == robot for mod in obj.modifiers)
]
check(len(robot_bound) >= 4, "robot companion mesh parts bound to robot rig")


# Visual detail pass and companion detail rig checks.
# Approved-reference face framing checks.
for prefix in ("Upper_Lash", "Brow_Soft", "Eye_Secondary_Glint", "Headphone_Center_Jewel"):
    check(any(o.name.startswith(prefix) for o in bpy.context.scene.objects),
          "approved visual detail exists: " + prefix)

# New tapered face-framing ribbons must exist on both sides and remain
# separately editable for visual review.
face_frame_locks = [
    o for o in bpy.context.scene.objects
    if o.type == "MESH" and o.name.startswith("Face_Frame_Lock_")
]
check(len(face_frame_locks) == 4,
      "four tapered face-framing hair ribbons exist")
check(
    sum(1 for o in face_frame_locks if "_L_" in o.name) == 2
    and sum(1 for o in face_frame_locks if "_R_" in o.name) == 2,
    "face-framing ribbons are balanced left/right",
)
for lock in face_frame_locks:
    expected = "hair.L" if "_L_" in lock.name else "hair.R" if "_R_" in lock.name else None
    check(
        expected is not None
        and any(g.name == expected for g in lock.vertex_groups)
        and any(m.type == "ARMATURE" and m.object == main for m in lock.modifiers),
        lock.name + " is bound to its matching side hair control",
    )

# Approved bob haircut silhouette checks.
for prefix in ("Bob_Face_Frame", "Bob_Outer_Strand", "Hair_Bang_Lock"):
    check(sum(1 for o in bpy.context.scene.objects if o.name.startswith(prefix)) >= 2,
          "bob hairstyle detail exists: " + prefix)

# Ensure face-framing strands retain real volume after curve-to-mesh conversion.
# Curve bevel geometry is baked into the mesh during conversion, so checking for
# live SOLIDIFY/BEVEL modifiers on converted meshes would incorrectly fail.
for prefix in ("Bob_Face_Frame", "Bob_Outer_Strand"):
    strands = [o for o in bpy.context.scene.objects if o.name.startswith(prefix)]
    check(len(strands) == 2 and all(o.type in ("CURVE", "MESH") for o in strands),
          prefix + " has paired curve geometry")
    def has_visible_thickness(obj):
        if obj.type == "CURVE":
            return obj.data.bevel_depth > 0 and len(obj.data.splines) > 0
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            return False
        # Converted bevelled curves are closed tube meshes. Confirm non-flat
        # bounds on all axes instead of requiring modifiers whose geometry
        # has already been applied by Blender's conversion operator.
        dims = obj.dimensions
        return min(dims.x, dims.y, dims.z) > 0.01 and len(obj.data.vertices) >= 12
    check(all(has_visible_thickness(o) for o in strands),
          prefix + " has visible strand thickness");

detail_names = ("Hair_Back_Panel_", "Jacket_Core", "Mouth_Control", "RobotCat_Tail")
for prefix in detail_names:
    check(any(o.name.startswith(prefix) for o in bpy.context.scene.objects),
          "visual detail exists: " + prefix)
check(not any(o.name == "Smile_Line" for o in bpy.context.scene.objects),
      "duplicate decorative Smile_Line removed")
check(mouth is not None and mouth.get("mouth_design") == "THIN_CURVED_ANIME_RIBBON",
      "mouth uses thin curved anime ribbon geometry")

detail_main = [
    o for o in bpy.context.scene.objects if o.type == "MESH"
    and o.name.startswith(("Layered_Hair", "Jacket_", "Collar_", "Skirt_", "Boot_Ankle"))
    and any(m.type == "ARMATURE" and m.object == main for m in o.modifiers)
]
check(len(detail_main) >= 5, "decorative character details attached to main rig")
detail_robot = [
    o for o in bpy.context.scene.objects if o.type == "MESH"
    and o.name.startswith(("RobotCat_Paw", "RobotCat_Tail"))
    and any(m.type == "ARMATURE" and m.object == robot for m in o.modifiers)
]
check(len(detail_robot) >= 1, "robot-cat decorative details attached to companion rig")

hair_bones = main.data.bones if main and main.type == "ARMATURE" else {}
check("hair.L" in hair_bones and "hair.R" in hair_bones,
      "independent left/right hair bones exist")
hair_locks = [
    o for o in bpy.context.scene.objects if o.type == "MESH"
    and o.name.startswith(("Hair_Back_Panel_", "Long_Hair_Lock"))
    and any(m.type == "ARMATURE" and m.object == main for m in o.modifiers)
    and any(g.name in ("hair.L", "hair.R") for g in o.vertex_groups)
]
check(len(hair_locks) >= 2, "side hair locks are weighted to independent hair bones")
long_locks = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("Long_Hair_Lock") and any(m.type == "ARMATURE" and m.object == main for m in o.modifiers) and any(g.name in ("hair.L", "hair.R") for g in o.vertex_groups)]
check(len(long_locks) >= 4, "four waist-length hair panels are bound to hair controls")

check("JOKO_Hair_Sway" in get_action_names(main), "hair sway animation exists")
warnings.append("Rigid per-part weights are blockout-only, not smooth production skinning.")
warnings.append("Facial shape keys are primitive placeholders; inspect blink and mouth in viewport.")
warnings.append("Animation actions must be played and visually checked before GLB export.")
warnings.append("Approved reference turnaround comparison has not been performed.")

print("\\nWARNINGS:")
for item in warnings:
    print("-", item)
print("\\nRESULT:", "PASS" if not errors else "FAIL")
if errors:
    print("Errors:", len(errors))
    raise SystemExit(1)
