"""Final face cleanup after all detail passes have run."""
import bpy

removed = []
for obj in list(bpy.data.objects):
    if obj.name == "Smile_Line" or obj.name.startswith("Smile_Line."):
        removed.append(obj.name)
        bpy.data.objects.remove(obj, do_unlink=True)

# Keep only the rebuilt ribbon as the mouth control.
mouth = bpy.data.objects.get("Mouth_Control")
if mouth is None or mouth.get("mouth_design") != "THIN_CURVED_ANIME_RIBBON":
    raise RuntimeError("Rebuilt Mouth_Control ribbon is missing")
print("Final face cleanup removed:", removed)
print("Final mouth control verified:", mouth.name)
