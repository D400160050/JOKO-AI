"""Material polish pass for JOKO-CHAN's anime 3D blockout.

Creates a softer satin skin finish, layered hair sheen, and controlled metallic
outfit response. Values are conservative preview defaults and remain editable.
"""
import bpy

def set_input(bs, names, value):
    for name in names:
        sock = bs.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return True
    return False

profiles = {
    "skin": ("JOKO Warm Porcelain", 0.48, 0.0, 0.12, 0.18),
    "hair": ("JOKO Lavender Violet Hair", 0.27, 0.12, 0.28, 0.22),
    "hair_hi": ("JOKO Hair Violet Highlight", 0.24, 0.12, 0.32, 0.24),
    "hair_shine": ("JOKO Hair Lavender Shine", 0.22, 0.08, 0.38, 0.28),
    "outfit": ("JOKO Graphite Outfit", 0.31, 0.52, 0.16, 0.16),
    "tech": ("JOKO Tech Silver", 0.26, 0.78, 0.12, 0.18),
}

for key, (name, roughness, metallic, coat, coat_roughness) in profiles.items():
    mat = bpy.data.materials.get(name)
    if mat is None:
        # A missing optional detail material should not break the full pipeline.
        print("Material polish skipped missing:", name)
        continue
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    if bs is None:
        print("Material polish skipped node-less:", name)
        continue
    set_input(bs, ("Roughness",), roughness)
    set_input(bs, ("Metallic",), metallic)
    set_input(bs, ("Coat Weight", "Clearcoat"), coat)
    set_input(bs, ("Coat Roughness", "Clearcoat Roughness"), coat_roughness)
    mat["joko_material_finish"] = key.upper() + "_ANIME_PREVIEW"
    print("Polished material:", name)

scene = bpy.context.scene
scene["joko_material_finish_stage"] = "ANIME_SOFT_SATIN_PREVIEW_V1"
print("JOKO material polish pass complete.")
