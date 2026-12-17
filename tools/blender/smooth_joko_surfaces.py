"""Improve preview surface shading for the current stylized JOKO blockout.

This is a non-destructive visual polish pass: smooth-shades curved mesh surfaces
and adds weighted-normal modifiers where supported. It does not replace retopo,
sculpting, UVs, or production materials.
"""
import bpy

smoothed = 0
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    # Curved character and companion forms should not show flat UV-sphere facets.
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if not any(mod.type == "WEIGHTED_NORMAL" for mod in obj.modifiers):
        try:
            mod = obj.modifiers.new("JOKO_Weighted_Normals", "WEIGHTED_NORMAL")
            mod.keep_sharp = True
            mod.weight = 40
        except Exception:
            pass
    smoothed += 1

# Improve antialiasing and color management for the neutral review render.
scene = bpy.context.scene
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX" if "AgX" in {
    item.identifier for item in scene.view_settings.bl_rna.properties["view_transform"].enum_items
} else scene.view_settings.view_transform
scene["surface_polish_pass"] = "smooth shading + weighted normals; review only"
print("Smoothed mesh objects:", smoothed)
