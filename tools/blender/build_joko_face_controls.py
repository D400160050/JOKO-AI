"""Add basic facial morph controls to the JOKO-CHAN blockout.

Run after build_joko_blockout.py:
  blender --background joko_chan_blockout.blend --python tools/blender/build_joko_face_controls.py

This creates simple shape keys for preview only. They are not a finished
facial topology/rig and need visual review in Blender before GLB export.
"""
import bpy

def require_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        raise SystemExit("FACE CONTROLS BLOCKED: missing mesh " + name)
    return obj

def add_eye_blink(obj):
    obj.shape_key_add(name="Basis", from_mix=False)
    closed = obj.shape_key_add(name="Blink", from_mix=False)
    # Compress the eye vertically around its local center while retaining width.
    for i, vertex in enumerate(obj.data.vertices):
        co = vertex.co
        closed.data[i].co.z = co.z * 0.055
        closed.data[i].co.y = co.y
    obj.data.shape_keys.name = obj.name + "_FaceShapes"
    return closed

eyes = [
    require_object("Eye_White"),
]
# Blender object names are auto-suffixed for the second eye.
eyes.append(require_object("Eye_White.001"))

for eye in eyes:
    add_eye_blink(eye)

# Mouth is a separate small mesh so its open/closed shape can be animated.
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=24, ring_count=16, location=(0, -0.585, 2.27)
)
mouth = bpy.context.object
mouth.name = "Mouth_Control"
mouth.scale = (0.075, 0.025, 0.022)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mouth_mat = bpy.data.materials.new("Mouth dark violet")
mouth_mat.diffuse_color = (0.055, 0.012, 0.075, 1.0)
mouth.data.materials.append(mouth_mat)
mouth.shape_key_add(name="Basis", from_mix=False)
open_key = mouth.shape_key_add(name="Mouth_Open", from_mix=False)
smile_key = mouth.shape_key_add(name="Smile", from_mix=False)
for i, vertex in enumerate(mouth.data.vertices):
    co = vertex.co
    open_key.data[i].co.z = co.z * 2.8
    smile_key.data[i].co.z = co.z * (0.65 + 0.6 * abs(co.x) / 0.075)
mouth.data.shape_keys.name = "JOKO_Mouth_FaceShapes"

# Store named controls for later Android/runtime mapping.
for obj in eyes:
    obj["face_control"] = "blink"
mouth["face_controls"] = "mouth_open,smile"
bpy.context.scene["facial_controls_status"] = "BASIC MORPH BLOCKOUT - VISUAL QA REQUIRED"

print("Added Blink morphs to both eye meshes and Mouth_Open/Smile morphs.")
