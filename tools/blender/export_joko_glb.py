"""Guarded GLB exporter for a reviewed JOKO-CHAN Blender scene.

Run after opening the .blend scene:
  blender --background joko_chan_blockout.blend --python tools/blender/export_joko_glb.py

The current primitive blockout intentionally fails the skinning gate. Do not
remove that gate to force-export an incomplete character.
"""
import bpy
from pathlib import Path

OUT = Path("//joko_chan.glb")
REQUIRED_CLIPS = {"idle", "listen", "speak", "wake_reaction"}


def fail(message):
    print("GLB EXPORT BLOCKED:", message)
    raise SystemExit(2)


armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
if not armatures:
    fail("no armature found")
arm = next((obj for obj in armatures if obj.name == "JOKO_Rig"), armatures[0])

skinned_meshes = []
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    has_armature = any(
        modifier.type == "ARMATURE" and modifier.object == arm
        for modifier in obj.modifiers
    )
    has_weights = any(vertex.groups for vertex in obj.data.vertices)
    if has_armature and has_weights:
        skinned_meshes.append(obj)

if not skinned_meshes:
    fail("no mesh has both an Armature modifier and vertex weights; finish skinning first")

animation = arm.animation_data
if animation is None:
    fail("armature has no animation data")
clip_names = {
    strip.action.name
    for track in animation.nla_tracks
    for strip in track.strips
    if strip.action is not None
}
missing = REQUIRED_CLIPS - clip_names
if missing:
    fail("missing animation actions: " + ", ".join(sorted(missing)))

bpy.ops.object.select_all(action="DESELECT")
for obj in bpy.context.scene.objects:
    if obj.type in {"MESH", "ARMATURE"}:
        obj.select_set(True)
bpy.context.view_layer.objects.active = arm

bpy.ops.export_scene.gltf(
    filepath=str(OUT),
    export_format="GLB",
    use_selection=True,
    export_animations=True,
    export_nla_strips=True,
    export_skins=True,
    export_morph=True,
)
print("GLB exported to", OUT)
