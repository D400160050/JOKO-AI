"""Clean up the JOKO-CHAN mouth so only one subtle facial control remains.

The earlier visual pass created a Smile_Line curve while the facial-control
pass created a dark oval Mouth_Control mesh at almost the same position.
This pass removes the duplicate curve and slims the mesh while preserving its
existing Mouth_Open and Smile shape keys.
"""
import bpy

# Remove the duplicate decorative smile curve; Mouth_Control owns expression.
duplicate = bpy.data.objects.get("Smile_Line")
if duplicate is not None:
    bpy.data.objects.remove(duplicate, do_unlink=True)

mouth = bpy.data.objects.get("Mouth_Control")
if mouth is None or mouth.type != "MESH":
    raise RuntimeError("Expected facial Mouth_Control mesh")

keys = mouth.data.shape_keys
if keys is None or keys.key_blocks.get("Basis") is None:
    raise RuntimeError("Mouth_Control shape keys are missing")

# Slim the dark oval into a delicate closed-mouth mark. Apply the same
# proportional edit to every key so all shape-key vertex indices stay aligned.
for key in keys.key_blocks:
    for point in key.data:
        point.co.x *= 0.60
        point.co.z *= 0.36

# Keep the open-mouth expression readable after the base mesh is narrowed.
open_key = keys.key_blocks.get("Mouth_Open")
basis = keys.key_blocks.get("Basis")
if open_key is not None and basis is not None:
    for index, base_point in enumerate(basis.data):
        delta = open_key.data[index].co.z - base_point.co.z
        open_key.data[index].co.z = base_point.co.z + delta * 1.30

mouth["mouth_design"] = "SINGLE_SUBTLE_ANIME_MOUTH"
mouth["mouth_visual_qa"] = "REQUIRES_RENDER_REVIEW"
print("Removed duplicate Smile_Line and refined Mouth_Control proportions.")
