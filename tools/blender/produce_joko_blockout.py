"""Run the current JOKO-CHAN blockout production steps in one Blender session.

From repository root:
  blender --background --python tools/blender/produce_joko_blockout.py

Outputs:
  joko_chan_blockout.blend
  joko_blockout_qa.txt

This creates a reviewable BLOCKOUT only. It does not produce the approved final
character, smooth production skinning, final facial topology, or a release GLB.
"""
import bpy
import runpy
from pathlib import Path
import traceback

ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = ROOT / "tools" / "blender"
STEPS = [
    "build_joko_blockout.py",
    "refine_joko_head_mesh.py",
    "refine_joko_torso_mesh.py",
    "add_joko_hair_bones.py",
    "bind_joko_blockout.py",
    "build_robot_cat_rig.py",
    # Create Eye_Sparkle meshes before the face-control script requires them.
    "refine_joko_visuals.py",
    "refine_joko_accessories.py",
    "refine_joko_crown_shell.py",
    "refine_joko_rear_bob.py",
    "refine_joko_proportions.py",
    "refine_joko_face_framing.py",
    "build_joko_face_controls.py",
    "refine_joko_mouth.py",
    "bind_joko_detail_pass.py",
    "skin_joko_hair_crown.py",
    "animate_joko_hair.py",
    "smooth_joko_surfaces.py",
    "refine_joko_surface_quality.py",
    "polish_joko_materials.py",
    "finalize_joko_face_cleanup.py",
    "rebuild_joko_anime_eyes.py",
]

def run_step(filename):
    path = BLENDER_DIR / filename
    if not path.is_file():
        raise RuntimeError("Missing pipeline step: " + str(path))
    print("\\n=== JOKO PIPELINE:", filename, "===")
    runpy.run_path(str(path), run_name="__main__")

for step in STEPS:
    try:
        run_step(step)
    except Exception:
        traceback.print_exc()
        raise

# Lightweight structural QA. This is not a substitute for opening and viewing
# the scene in Blender, checking deformations, or testing animation playback.
scene = bpy.context.scene
arm = bpy.data.objects.get("JOKO_Rig")
robot_rig = bpy.data.objects.get("RobotCat_Rig")
report = []
report.append("JOKO-CHAN BLOCKOUT QA")
report.append("Status: BLOCKOUT ONLY - NOT RELEASE READY")
report.append("Main armature: " + ("PASS" if arm and arm.type == "ARMATURE" else "FAIL"))
report.append("Robot armature: " + ("PASS" if robot_rig and robot_rig.type == "ARMATURE" else "FAIL"))

for name in ("Eye_White", "Eye_White.001"):
    obj = bpy.data.objects.get(name)
    has_blink = bool(
        obj and obj.data.shape_keys and
        obj.data.shape_keys.key_blocks.get("Blink")
    )
    report.append(name + " Blink shape: " + ("PASS" if has_blink else "FAIL"))

mouth = bpy.data.objects.get("Mouth_Control")
mouth_keys = set(mouth.data.shape_keys.key_blocks.keys()) if mouth and mouth.data.shape_keys else set()
for key in ("Mouth_Open", "Smile"):
    report.append("Mouth " + key + ": " + ("PASS" if key in mouth_keys else "FAIL"))

main_clips = set()
if arm and arm.animation_data:
    for track in arm.animation_data.nla_tracks:
        for strip in track.strips:
            if strip.action:
                main_clips.add(strip.action.name)
for clip in ("idle", "listen", "speak", "wake_reaction"):
    report.append("Main clip " + clip + ": " + ("PASS" if clip in main_clips else "FAIL"))

robot_clips = set()
if robot_rig and robot_rig.animation_data:
    for track in robot_rig.animation_data.nla_tracks:
        for strip in track.strips:
            if strip.action:
                robot_clips.add(strip.action.name)
for clip in ("robot_idle", "robot_happy", "robot_sleep"):
    report.append("Robot clip " + clip + ": " + ("PASS" if clip in robot_clips else "FAIL"))

bound = [
    obj for obj in scene.objects if obj.type == "MESH" and
    any(mod.type == "ARMATURE" and mod.object == arm for mod in obj.modifiers)
]
report.append("Main-rig bound mesh parts: " + str(len(bound)))
report.append("Visual QA required: YES")
report.append("Smooth deformation QA: NOT DONE")
report.append("GLB release export: BLOCKED until production skinning and review")

report_path = ROOT / "joko_blockout_qa.txt"
report_path.write_text("\\n".join(report) + "\\n", encoding="utf-8")
blend_path = ROOT / "joko_chan_blockout.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
print("\\n".join(report))
print("Saved scene:", blend_path)
print("Saved QA report:", report_path)
