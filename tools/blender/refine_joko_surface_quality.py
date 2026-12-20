"""Premium surface pass for JOKO-CHAN's editable blockout.

Adds non-destructive subdivision to primary silhouette meshes and a restrained
bevel pass to hard-surface accessories. This improves preview smoothness but
does not replace sculpting, retopology, or deformation review.
"""
import bpy

# Subdivision targets are deliberately limited to organic silhouette pieces.
organic_prefixes = (
    "Head_Base", "Body_Blockout", "Neck", "Hair_Cap", "Hair_Back",
    "Hair_Side_Lock", "Front_Bang", "Long_Hair_Lock",
    "Face_Frame_Lock", "Hair_Back_Panel", "Layered_Hair_Lock",
    "Bob_Face_Frame", "Bob_Outer_Strand", "Bob_Back_Layer",
)
hard_surface_prefixes = (
    "Headphone_Cup", "Headphone_CatEar", "RobotCat_Core",
    "RobotCat_Ear", "RobotCat_Visor", "Jacket_Chest_Insignia",
)

organic_count = 0
hard_count = 0
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    name = obj.name
    if name.startswith(organic_prefixes):
        # Preserve facial shape keys and keep modifier order predictable.
        if obj.data.shape_keys:
            continue
        if not any(m.type == "SUBSURF" and m.name == "JOKO_Premium_Surface" for m in obj.modifiers):
            sub = obj.modifiers.new("JOKO_Premium_Surface", "SUBSURF")
            sub.subdivision_type = "CATMULL_CLARK"
            sub.levels = 1
            sub.render_levels = 2
        for poly in obj.data.polygons:
            poly.use_smooth = True
        obj["surface_finish"] = "NONDESTRUCTIVE_SUBDIVISION_PREVIEW"
        organic_count += 1
    elif name.startswith(hard_surface_prefixes):
        if not any(m.type == "BEVEL" and m.name == "JOKO_Micro_Bevel" for m in obj.modifiers):
            bevel = obj.modifiers.new("JOKO_Micro_Bevel", "BEVEL")
            bevel.width = 0.008
            bevel.segments = 3
            bevel.limit_method = "ANGLE"
        for poly in obj.data.polygons:
            poly.use_smooth = True
        obj["surface_finish"] = "SOFTENED_HARD_SURFACE_PREVIEW"
        hard_count += 1

scene = bpy.context.scene
scene["joko_surface_quality_pass"] = "PREMIUM_BLOCKOUT_SURFACE_V1"
scene["joko_surface_quality_note"] = (
    "Non-destructive preview smoothing only; final sculpt, retopology, "
    "material polish, and deformation QA remain required."
)
scene["joko_surface_organic_mesh_count"] = organic_count
scene["joko_surface_hard_mesh_count"] = hard_count

if organic_count < 5:
    raise RuntimeError("Surface pass found too few organic meshes: " + str(organic_count))

print("Premium surface pass organic meshes:", organic_count)
print("Premium surface pass hard-surface meshes:", hard_count)
