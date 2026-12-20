"""Bind meshes added by refine_joko_visuals.py to the existing blockout rigs.

Rigid per-object weights keep decorative pieces attached during preview clips.
This is still not smooth character skinning.
"""
import bpy

main = bpy.data.objects.get("JOKO_Rig")
robot = bpy.data.objects.get("RobotCat_Rig")
if not main or main.type != "ARMATURE":
    raise SystemExit("DETAIL BIND BLOCKED: JOKO_Rig missing")
if not robot or robot.type != "ARMATURE":
    raise SystemExit("DETAIL BIND BLOCKED: RobotCat_Rig missing")

def bind(obj, rig, bone_name, modifier_name):
    bone = rig.data.bones.get(bone_name)
    if bone is None:
        raise RuntimeError("Missing bone " + bone_name + " for " + obj.name)
    group = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
    if obj.data.vertices:
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new(modifier_name, "ARMATURE")
    mod.object = rig
    obj.parent = rig
    obj.matrix_parent_inverse = rig.matrix_world.inverted()

# Convert decorative hair curves into mesh geometry so they can be attached
# to the hair controls and exported consistently with the character.
for obj in list(bpy.context.scene.objects):
    if obj.type == "CURVE" and obj.name.startswith((
        "Bob_Face_Frame", "Bob_Outer_Strand", "Bob_Back_Layer", "Hair_Streak", "Fringe_Fine_Strand"
    )):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
        obj.select_set(False)

bound_main = []
bound_robot = []
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        continue
    if any(m.type == "ARMATURE" for m in obj.modifiers):
        continue
    if obj.name.startswith("RobotCat_"):
        if obj.name.startswith(("RobotCat_Paw", "RobotCat_Tail")):
            bone = "body"
        elif obj.name.startswith("RobotCat_Ear"):
            bone = "ear.L" if obj.location.x < -1.25 else "ear.R"
        else:
            bone = "face"
        bind(obj, robot, bone, "RobotCat_Detail_Rig")
        bound_robot.append(obj.name)
    else:
        n = obj.name
        if n.startswith("Hair_Back_Panel_"):
            panel_index = int(n.rsplit("_", 1)[-1])
            bone = "hair.L" if panel_index < 2 else ("head" if panel_index == 2 else "hair.R")
        elif n.startswith("Long_Hair_Lock"):
            # These meshes are authored with world-like vertex coordinates and
            # an origin at (0, 0, 0), so obj.location.x cannot identify the side.
            # Their explicit L/R name is the authoritative side assignment.
            if "_L_" in n:
                bone = "hair.L"
            elif "_R_" in n:
                bone = "hair.R"
            else:
                raise RuntimeError("Long hair lock has no explicit side in its name: " + n)
        elif n.startswith("Face_Frame_Lock_"):
            if "_L_" in n:
                bone = "hair.L"
            elif "_R_" in n:
                bone = "hair.R"
            else:
                raise RuntimeError("Face-framing lock has no explicit side in its name: " + n)
        elif n.startswith(("Layered_Hair_Lock", "Bob_Face_Frame", "Bob_Outer_Strand", "Bob_Back_Layer", "Hair_Streak", "Hair_Bang_Lock")):
            bone = "hair.L" if obj.location.x < 0 else "hair.R"
        elif n.startswith(("Hair_", "Headphone_", "Nose_", "Smile_", "Cheek_", "Eye_Sparkle", "Fringe_")):
            bone = "head"
        elif n.startswith(("Boot_",)):
            bone = "upper_leg.L" if obj.location.x < 0 else "upper_leg.R"
        elif n.startswith(("Sleeve_", "Shoulder_", "Glove_")):
            bone = "upper_arm.L" if obj.location.x < 0 else "upper_arm.R"
        elif n.startswith(("Skirt_", "Waist_", "Jacket_", "Collar_", "Belt_")):
            bone = "spine"
        elif n.startswith("Holo_"):
            # Holographic particles remain in world space, not attached to the rig.
            continue
        else:
            bone = "spine"
        bind(obj, main, bone, "JOKO_Detail_Rig")
        bound_main.append(obj.name)

print("Bound new JOKO detail meshes:", len(bound_main))
print("Bound new robot-cat detail meshes:", len(bound_robot))
if not bound_main or not bound_robot:
    raise SystemExit("DETAIL BIND FAILED: expected detail meshes were not attached")
