"""Procedural first-pass JOKO-CHAN blockout. Run with Blender 4.2+ in background."""
import bpy, math, os, json
from mathutils import Vector

OUT=os.environ.get("OUT_DIR","out")
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, metallic=0.0, rough=0.45, emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic; p.inputs["Roughness"].default_value=rough
    if emission:
        p.inputs["Emission Color"].default_value=(*color,1); p.inputs["Emission Strength"].default_value=emission
    return m
SKIN=mat("Skin",(0.95,0.72,0.67)); HAIR=mat("Deep Violet Hair",(0.075,0.025,0.16),.15)
DARK=mat("Tech Outfit",(0.025,0.02,0.055),.35); PURPLE=mat("Violet Panels",(.19,.055,.38),.25)
CYAN=mat("Cyan Emissive",(.03,.65,.9),.15, .25, 1.4); EYE=mat("Violet Eyes",(.22,.08,.85),.15,.2)
WHITE=mat("Eye Highlights",(1,1,1)); METAL=mat("Robot Metal",(.15,.19,.27),.65)

def uv(name, loc, scale, material, bone, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=16, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    o["bone"]=bone; return o

def cube(name,loc,scale,material,bone,bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object;o.name=name;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material)
    mod=o.modifiers.new("Soft edges","BEVEL");mod.width=bevel;mod.segments=3
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    o["bone"]=bone;return o

def cone(name,loc,radius,depth,material,bone,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=radius,radius2=0,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object;o.name=name;o.data.materials.append(material);o["bone"]=bone
    for p in o.data.polygons:p.use_smooth=True
    return o

parts=[]
# proportions: head-heavy chibi, facing -Y, Z up
parts += [uv("Head",(0,0,1.48),(.43,.36,.43),SKIN,"head",32)]
# eyes and highlights on front
for s,x in (("L",-.16),("R",.16)):
    parts += [uv("EyeWhite_"+s,(x,-.329,1.52),(.105,.045,.14),WHITE,"head"),
              uv("Iris_"+s,(x,-.369,1.52),(.072,.025,.105),EYE,"head"),
              uv("Pupil_"+s,(x,-.39,1.52),(.034,.015,.07),DARK,"head"),
              uv("EyeShine_"+s,(x-.025,-.405,1.57),(.022,.012,.03),WHITE,"head")]
parts += [uv("Mouth",(0,-.365,1.30),(.055,.018,.025),PURPLE,"head")]
# Hair cap and long rear locks
parts += [uv("HairCap",(0,.035,1.68),(.47,.39,.34),HAIR,"head",32)]
for s,x in (("L",-.34),("R",.34)):
    parts += [uv("LongHair_"+s,(x,.055,1.23),(.14,.19,.53),HAIR,"hair."+s),
              cone("HairTip_"+s,(x,.04,.82),.14,.34,HAIR,"hair_tip."+s)]
# fringe across forehead
for i,x in enumerate((-.28,-.14,0,.14,.28)):
    parts.append(cone("Fringe_%d"%i,(x,-.285,1.76-(abs(x)*.15)),.105,.28,HAIR,"head",(math.radians(90),0,0)))
# cat-ear hood/headphones
for s,x in (("L",-.32),("R",.32)):
    parts += [cone("CatEar_"+s,(x,.0,2.02),.13,.34,DARK,"head"),
              uv("EarGlow_"+s,(x,-.07,1.93),(.045,.025,.10),CYAN,"head")]
# body outfit
parts += [uv("Neck",(0,0,1.04),(.13,.13,.15),SKIN,"neck"),
          uv("Torso",(0,0,.78),(.29,.19,.34),DARK,"spine"),
          uv("ChestPanel",(0,-.18,.83),(.18,.035,.19),PURPLE,"spine"),
          cube("ChestLight",(0,-.219,.91),(.11,.018,.025),CYAN,"spine",.01),
          uv("Pelvis",(0,0,.43),(.25,.17,.18),DARK,"pelvis")]
for s,x in (("L",-.14),("R",.14)):
    parts += [uv("UpperLeg_"+s,(x,0,.25),(.12,.14,.24),PURPLE,"thigh."+s),
              uv("Boot_"+s,(x,-.055,.08),(.13,.22,.12),DARK,"foot."+s),
              uv("BootGlow_"+s,(x,-.20,.10),(.075,.018,.025),CYAN,"foot."+s)]
# arms posed slightly down from T
for s,x in (("L",-.43),("R",.43)):
    parts += [uv("Shoulder_"+s,(x*.55,0,.94),(.15,.16,.16),PURPLE,"upper_arm."+s),
              uv("UpperArm_"+s,(x*.82,0,.84),(.12,.13,.23),DARK,"upper_arm."+s),
              uv("Forearm_"+s,(x*1.13,-.005,.66),(.105,.11,.22),PURPLE,"forearm."+s),
              uv("Hand_"+s,(x*1.28,-.015,.48),(.10,.09,.10),SKIN,"hand."+s)]
# small floating robot cat, offset to character's left
parts += [uv("RobotCatBody",(-.68,-.02,1.04),(.16,.13,.13),METAL,"robot_root"),
          cone("RobotEarL",(-.78,-.02,1.19),.07,.18,METAL,"robot_root"),
          cone("RobotEarR",(-.58,-.02,1.19),.07,.18,METAL,"robot_root"),
          uv("RobotEyeL",(-.735,-.14,1.06),(.025,.018,.035),CYAN,"robot_root"),
          uv("RobotEyeR",(-.625,-.14,1.06),(.025,.018,.035),CYAN,"robot_root")]

# Armature
arm=bpy.data.armatures.new("JOKO_Rig"); rig=bpy.data.objects.new("JOKO_Rig",arm);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode="EDIT")
bones={
"root":((0,0,0),(0,0,.12),None),
"pelvis":((0,0,.38),(0,0,.52),"root"),"spine":((0,0,.52),(0,0,.98),"pelvis"),
"neck":((0,0,.98),(0,0,1.13),"spine"),"head":((0,0,1.13),(0,0,1.9),"neck"),
"hair.L":((-.30,.04,1.55),(-.34,.05,1.05),"head"),"hair_tip.L":((-.34,.05,1.05),(-.34,.04,.72),"hair.L"),
"hair.R":((.30,.04,1.55),(.34,.05,1.05),"head"),"hair_tip.R":((.34,.05,1.05),(.34,.04,.72),"hair.R"),
"robot_root":((-.68,0,1.0),(-.68,0,1.2),"root")}
for s,x in (("L",-1),("R",1)):
    bones.update({"upper_arm."+s:((0,0,.96),(.24*x,0,.78),"spine"),
                  "forearm."+s:((.24*x,0,.78),(.48*x,0,.62),"upper_arm."+s),
                  "hand."+s:((.48*x,0,.62),(.56*x,0,.50),"forearm."+s),
                  "thigh."+s:((.14*x,0,.42),(.14*x,0,.20),"pelvis"),
                  "foot."+s:((.14*x,0,.16),(.14*x,-.16,.08),"thigh."+s)})
for n,(h,t,parent) in bones.items():
    b=arm.edit_bones.new(n);b.head=h;b.tail=t
    if parent:b.parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT");rig.select_set(False)
for o in parts:
    bone=o.get("bone","root"); vg=o.vertex_groups.new(name=bone);vg.add(list(range(len(o.data.vertices))),1.0,"REPLACE")
    mod=o.modifiers.new("JOKO Skin","ARMATURE");mod.object=rig
    o.parent=rig
# Simple idle and greeting action: keyed armature rotation, exported as animation
def key_bone(name, frame, angle):
    pb=rig.pose.bones[name];pb.rotation_mode="XYZ";pb.rotation_euler[1]=math.radians(angle);pb.keyframe_insert(data_path="rotation_euler",frame=frame,group=name)
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=48
for f,a in ((1,0),(24,2),(48,0)):key_bone("head",f,a)
for f,a in ((1,0),(12,0),(24,0),(36,0),(48,0)):key_bone("upper_arm.L",f,a)
for f,a in ((1,0),(24,3),(48,0)):key_bone("hair.L",f,a);key_bone("hair.R",f,-a)
scene.frame_set(1)
# Camera and lights for preview
def aim(obj,pt):obj.rotation_euler=(Vector(pt)-obj.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(3.2,-5.5,2.1));cam=bpy.context.object;aim(cam,(0,0,1.05));cam.data.lens=55;scene.camera=cam
for loc,power,size in [((2,-4,4),500,4),((-3,-2,2),350,3),((0,3,3),600,3)]:
    bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=size;aim(l,(0,0,1))
scene.render.engine="BLENDER_EEVEE_NEXT";scene.render.resolution_x=900;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.filepath=os.path.join(OUT,"joko-chan-preview.png")
bpy.ops.render.render(write_still=True)
# export only character + rig, not camera/lights
bpy.ops.object.select_all(action="DESELECT")
for o in parts+[rig]:o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"joko-chan-blockout.glb"),export_format="GLB",export_animations=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"joko-chan-blockout.blend"))

# Machine-readable QA report for the Android integration gate.
required_bones = {"root","pelvis","spine","neck","head","hair.L","hair.R","hair_tip.L","hair_tip.R","robot_root",
                  "upper_arm.L","upper_arm.R","forearm.L","forearm.R","hand.L","hand.R",
                  "thigh.L","thigh.R","foot.L","foot.R"}
actual_bones = set(rig.data.bones.keys())
missing_bones = sorted(required_bones - actual_bones)
if missing_bones:
    raise RuntimeError("Missing required rig bones: " + ", ".join(missing_bones))
if not all(os.path.getsize(os.path.join(OUT,n)) > 0 for n in
           ("joko-chan-blockout.glb","joko-chan-blockout.blend","joko-chan-preview.png")):
    raise RuntimeError("One or more expected model outputs are empty")
triangles = sum(len(p.vertices)-2 for o in parts if o.type == "MESH" for p in o.data.polygons)
report = {
    "status": "blockout_generated",
    "blender_version": bpy.app.version_string,
    "mesh_objects": len(parts),
    "triangle_count_estimate": triangles,
    "armature_bones": sorted(actual_bones),
    "missing_required_bones": missing_bones,
    "animation_frame_range": [scene.frame_start, scene.frame_end],
    "outputs": {n: os.path.getsize(os.path.join(OUT,n)) for n in
                ("joko-chan-blockout.glb","joko-chan-blockout.blend","joko-chan-preview.png")}
}
with open(os.path.join(OUT,"joko-chan-validation.json"),"w",encoding="utf-8") as fp:
    json.dump(report,fp,indent=2)
print("JOKO_BLOCKOUT_EXPORT_COMPLETE")

