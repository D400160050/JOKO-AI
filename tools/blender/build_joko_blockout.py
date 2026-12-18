"""Create a rough, editable JOKO-CHAN blockout scene in Blender 4.x.

This is a modeling scaffold only. It is not a finished character, rig, or animation.
Run: blender --background --python tools/blender/build_joko_blockout.py
"""
import bpy
import math
from mathutils import Vector

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = 0.38
    if emission:
        emission_socket = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
        if emission_socket is not None:
            emission_socket.default_value = (*color, 1.0)
        strength_socket = bs.inputs.get("Emission Strength")
        if strength_socket is not None:
            strength_socket.default_value = emission
    return m

purple = mat("JOKO Deep Violet", (0.10, 0.025, 0.20), 0.25)
hair = mat("JOKO Lavender Violet Hair", (0.30, 0.16, 0.52), 0.15)
skin = mat("JOKO Warm Porcelain", (0.92, 0.68, 0.62))
black = mat("JOKO Graphite Outfit", (0.018, 0.022, 0.04), 0.45)
cyan = mat("JOKO Cyan Glow", (0.02, 0.72, 0.95), 0.2, 2.0)
violet = mat("JOKO Violet Glow", (0.38, 0.08, 0.95), 0.2, 1.2)
white = mat("Eye White", (0.95, 0.9, 1.0))
iris = mat("Violet Blue Iris", (0.20, 0.22, 0.78), 0.15, 0.18)
robot = mat("Robot Cat Shell", (0.025, 0.035, 0.07), 0.7)

def uv(name, loc, scale, material, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    return o

def cone(name, loc, radius1, radius2, depth, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=radius1, radius2=radius2,
                                   depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name
    if material: o.data.materials.append(material)
    return o

# Body and head, front faces toward -Y
uv("Body_Blockout", (0,0,1.45), (0.43,0.28,0.55), black)
uv("Neck", (0,-0.005,1.98), (0.18,0.17,0.18), skin)
uv("Head_Base", (0,-0.02,2.55), (0.72,0.56,0.72), skin)
# Hair cap and rear hair mass
uv("Hair_Cap", (0,0.06,2.83), (0.76,0.59,0.56), hair)
uv("Hair_Back", (0,0.34,2.35), (0.68,0.34,0.92), hair)
# Side locks
for s in (-1,1):
    uv("Hair_Side_Lock", (s*0.61,0.0,2.22), (0.19,0.27,0.72), hair)
    # eyes, visible from front
    uv("Eye_White", (s*0.29,-0.535,2.58), (0.19,0.075,0.25), white)
    uv("Eye_Iris", (s*0.29,-0.602,2.57), (0.105,0.045,0.16), iris)
    uv("Eye_Pupil", (s*0.29,-0.638,2.57), (0.052,0.025,0.105), black)
    uv("Eye_Glint", (s*0.32,-0.659,2.64), (0.035,0.018,0.045), white)
    # headphone cups and cat ears
    uv("Headphone_Cup", (s*0.72,0.02,2.52), (0.16,0.20,0.27), black)
    uv("Headphone_Cup_Glow", (s*0.78,-0.12,2.52), (0.045,0.035,0.12), cyan)
    cone("Cat_Ear", (s*0.43,0.04,3.35), 0.22, 0.025, 0.48, purple,
         rot=(0, s*math.radians(-12), 0))
    cone("Cat_Ear_Inner", (s*0.43,-0.115,3.34), 0.11, 0.01, 0.30, cyan,
         rot=(0, s*math.radians(-12), 0))
# Bangs as overlapping tapered locks
for x,z,ang in [(-0.38,2.93,-0.18),(-0.12,3.02,-0.05),(0.16,3.00,0.08),(0.40,2.91,0.2)]:
    lock=uv("Front_Bang", (x,-0.43,z), (0.18,0.15,0.38), hair)
    lock.rotation_euler[1]=ang
# Outfit chest accent
uv("Chest_Emblem", (0,-0.29,1.72), (0.14,0.045,0.12), cyan)
# Arms and legs
for s in (-1,1):
    arm=uv("Upper_Arm", (s*0.48,0,1.63), (0.16,0.18,0.43), purple)
    arm.rotation_euler[1]=s*math.radians(-18)
    uv("Hand", (s*0.57,-0.02,1.20), (0.15,0.14,0.16), skin)
    uv("Leg", (s*0.20,0,0.83), (0.17,0.19,0.43), black)
    uv("Boot", (s*0.20,-0.09,0.42), (0.22,0.32,0.18), purple)
    uv("Boot_Glow", (s*0.20,-0.35,0.43), (0.12,0.025,0.035), cyan)

# Separate floating robot-cat companion to character's left
uv("RobotCat_Core", (-1.25,0.02,1.72), (0.34,0.28,0.32), robot)
for s in (-1,1):
    cone("RobotCat_Ear", (-1.25+s*0.22,0.02,2.02), 0.13, 0.015, 0.28, robot,
         rot=(0,s*math.radians(-10),0))
uv("RobotCat_Face", (-1.25,-0.245,1.75), (0.23,0.045,0.16), cyan)
for s in (-1,1):
    uv("RobotCat_Eye", (-1.25+s*0.085,-0.29,1.77), (0.025,0.018,0.055), black)

# Simple armature scaffold (not yet weighted)
arm_data=bpy.data.armatures.new("JOKO_Rig")
arm_obj=bpy.data.objects.new("JOKO_Rig",arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active=arm_obj
arm_obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
root=arm_data.edit_bones.new("root"); root.head=(0,0,0); root.tail=(0,0,0.35)
spine=arm_data.edit_bones.new("spine"); spine.head=(0,0,0.35); spine.tail=(0,0,1.8); spine.parent=root
head=arm_data.edit_bones.new("head"); head.head=(0,0,1.8); head.tail=(0,0,2.65); head.parent=spine
for s,side in [(-1,"L"),(1,"R")]:
    b=arm_data.edit_bones.new("upper_arm."+side); b.head=(0,0,1.72); b.tail=(s*0.52,0,1.45); b.parent=spine
    b=arm_data.edit_bones.new("upper_leg."+side); b.head=(0,0,0.95); b.tail=(s*0.2,0,0.48); b.parent=root
bpy.ops.object.mode_set(mode='OBJECT')
arm_obj.select_set(False)

# Scene camera and lighting for a useful preview render
bpy.ops.object.camera_add(location=(4,-8,3.0), rotation=(Vector((0,-0.05,1.7))-Vector((4,-8,3.0))).to_track_quat('-Z','Y').to_euler())
cam=bpy.context.object; cam.name="Preview_Camera"; bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='AREA', location=(0,-4,5))
key=bpy.context.object; key.name="Key_Light"; key.data.energy=650; key.data.shape='DISK'; key.data.size=4
bpy.ops.object.light_add(type='AREA', location=(-3,1,3))
fill=bpy.context.object; fill.name="Rim_Light"; fill.data.energy=400; fill.data.color=(0.25,0.35,1.0); fill.data.size=3
scene=bpy.context.scene
# Blender 4.0 uses BLENDER_EEVEE; newer releases use BLENDER_EEVEE_NEXT.
available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
scene.render.resolution_x=900; scene.render.resolution_y=900; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//joko_blockout_preview.png'
scene.world.color=(0.025,0.025,0.04)
# Keep a clean default selection
bpy.ops.object.select_all(action='DESELECT')
print("JOKO-CHAN blockout scene created. This is a primitive scaffold, not a final rigged model.")


# ---------------------------------------------------------------------------
# Preview animation actions for the armature scaffold.
# These animate only the scaffold bones; meshes are intentionally NOT weighted.
# Facial blink/mouth animation waits for a proper facial rig.
# ---------------------------------------------------------------------------
created_actions = []

def make_pose_action(name, frames, loop=False):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    # Each clip must own a distinct action; otherwise keyframes overwrite/merge.
    arm_obj.animation_data.action = bpy.data.actions.new(name)
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
    for frame, pose_values in frames:
        for bone_name, rotation in pose_values.items():
            pb = arm_obj.pose.bones.get(bone_name)
            if pb is None:
                continue
            pb.rotation_euler = rotation
            pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)
    action = arm_obj.animation_data.action
    # Looping is selected by the Android animation controller at runtime.
    action["loop_hint"] = bool(loop)
    created_actions.append(action)
    bpy.ops.object.mode_set(mode='OBJECT')
    return action

arm_obj.animation_data_create()
make_pose_action("idle", [
    (1, {"spine": (0, 0, 0), "head": (0, 0, 0)}),
    (16, {"spine": (math.radians(1.5), 0, 0), "head": (0, math.radians(-1.5), 0)}),
    (32, {"spine": (0, 0, 0), "head": (0, 0, 0)}),
], loop=True)
make_pose_action("listen", [
    (1, {"head": (0, 0, 0)}),
    (12, {"head": (math.radians(-5), 0, math.radians(4))}),
    (24, {"head": (0, 0, 0)}),
], loop=True)
make_pose_action("speak", [
    (1, {"spine": (0, 0, 0), "head": (0, 0, 0)}),
    (8, {"spine": (math.radians(1.5), 0, 0), "head": (math.radians(1), 0, 0)}),
    (16, {"spine": (0, 0, 0), "head": (0, 0, 0)}),
], loop=True)
make_pose_action("wake_reaction", [
    (1, {"root": (0, 0, 0)}),
    (5, {"root": (math.radians(-3), 0, 0), "head": (math.radians(4), 0, 0)}),
    (10, {"root": (0, 0, 0), "head": (0, 0, 0)}),
], loop=False)
# Put each clip on its own NLA track so glTF export can include all actions.
# The clips are still scaffold-only until mesh skinning and facial controls exist.
arm_obj.animation_data.action = None
for clip in created_actions:
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = clip.name
    strip = track.strips.new(clip.name, int(clip.frame_range[0]), clip)
    strip.name = clip.name

# Return to object mode and neutral pose in the saved startup scene.
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode='POSE')
for pb in arm_obj.pose.bones:
    pb.rotation_euler = (0, 0, 0)
bpy.ops.object.mode_set(mode='OBJECT')
arm_obj.animation_data.action = None
