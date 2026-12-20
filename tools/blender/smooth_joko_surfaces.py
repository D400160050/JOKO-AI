"""Apply Blender 4-compatible smooth shading to JOKO blockout meshes.

The old Weighted Normal modifier expects legacy Auto Smooth behavior in this
pipeline. This preview pass deliberately uses smooth polygon shading only.
It does not perform retopology, sculpting, or production skinning.
"""
import bpy

smoothed = 0
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    for poly in obj.data.polygons:
        poly.use_smooth = True
    for mod in list(obj.modifiers):
        if mod.type == "WEIGHTED_NORMAL" and mod.name.startswith("JOKO_"):
            obj.modifiers.remove(mod)
    smoothed += 1

scene = bpy.context.scene
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX" if "AgX" in {
    item.identifier for item in scene.view_settings.bl_rna.properties["view_transform"].enum_items
} else scene.view_settings.view_transform
scene["surface_polish_pass"] = "Blender 4 compatible smooth shading; review only"
print("Smoothed mesh objects:", smoothed)
