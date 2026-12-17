"""Add coordinated eye blink and mouth morph controls to the JOKO blockout."""
import bpy

def require_mesh(name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        raise SystemExit("FACE CONTROLS BLOCKED: missing mesh " + name)
    return obj

def add_blink(obj):
    if obj.data.shape_keys:
        basis = obj.data.shape_keys.key_blocks.get("Basis")
        if basis is None:
            raise SystemExit("FACE CONTROLS BLOCKED: missing Basis on " + obj.name)
        if obj.data.shape_keys.key_blocks.get("Blink"):
            obj.shape_key_remove(obj.data.shape_keys.key_blocks["Blink"])
    else:
        obj.shape_key_add(name="Basis", from_mix=False)
    closed = obj.shape_key_add(name="Blink", from_mix=False)
    # Compress each spherical eye layer together so iris, pupil and highlights
    # disappear with the sclera rather than remaining visible during a blink.
    for i, vertex in enumerate(obj.data.vertices):
        co = vertex.co
        closed.data[i].co.z = co.z * 0.055
        closed.data[i].co.y = co.y
    obj.data.shape_keys.name = obj.name + "_FaceShapes"
    obj["face_control"] = "blink"

eye_meshes = (
    "Eye_White", "Eye_White.001",
    "Eye_Iris", "Eye_Iris.001",
    "Eye_Pupil", "Eye_Pupil.001",
    "Eye_Glint", "Eye_Glint.001",
    "Eye_Sparkle", "Eye_Sparkle.001",
)
for name in eye_meshes:
    add_blink(require_mesh(name))

mouth = bpy.data.objects.get("Mouth_Control")
if mouth is None:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24, ring_count=16, location=(0, -0.585, 2.27)
    )
    mouth = bpy.context.object
    mouth.name = "Mouth_Control"
    mouth.scale = (0.075, 0.025, 0.022)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    material = bpy.data.materials.new("Mouth dark violet")
    material.diffuse_color = (0.055, 0.012, 0.075, 1.0)
    mouth.data.materials.append(material)

if mouth.data.shape_keys is None:
    mouth.shape_key_add(name="Basis", from_mix=False)
for key_name in ("Mouth_Open", "Smile"):
    if mouth.data.shape_keys.key_blocks.get(key_name):
        mouth.shape_key_remove(mouth.data.shape_keys.key_blocks[key_name])
open_key = mouth.shape_key_add(name="Mouth_Open", from_mix=False)
smile_key = mouth.shape_key_add(name="Smile", from_mix=False)
for i, vertex in enumerate(mouth.data.vertices):
    co = vertex.co
    open_key.data[i].co.z = co.z * 2.8
    smile_key.data[i].co.z = co.z * (0.65 + 0.6 * abs(co.x) / 0.075)
mouth.data.shape_keys.name = "JOKO_Mouth_FaceShapes"
mouth["face_controls"] = "mouth_open,smile"

bpy.context.scene["facial_controls_status"] = (
    "COORDINATED EYE BLINK + BASIC MOUTH MORPHS - VISUAL QA REQUIRED"
)
print("Added coordinated Blink morphs to all eye layers and mouth controls.")
