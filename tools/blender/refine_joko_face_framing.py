"""Add tapered face-framing locks to soften JOKO-CHAN's hair silhouette.

This is a visual blockout pass: ribbons are editable meshes and are rigidly
attached to the matching side hair controls by bind_joko_detail_pass.py.
"""
import bpy

hair = bpy.data.materials.get("JOKO Hair Violet Highlight")
shine = bpy.data.materials.get("JOKO Hair Lavender Shine")
if hair is None or shine is None:
    raise RuntimeError("Face-framing hair materials are missing")

def make_ribbon(name, side, rows, material):
    # Each row: center x, y, z, half-width. Cross-section is gently crowned.
    verts, faces = [], []
    for x, y, z, width in rows:
        verts.extend([
            (x - width, y + 0.014, z + 0.012),
            (x, y - 0.018, z + 0.026),
            (x + width, y + 0.014, z + 0.012),
        ])
    for row in range(len(rows) - 1):
        a, b = row * 3, (row + 1) * 3
        faces.extend([(a, a+1, b+1, b), (a+1, a+2, b+2, b+1)])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    solid = obj.modifiers.new("Face_Lock_Thin_Shell", "SOLIDIFY")
    solid.thickness = 0.018
    solid.offset = 0.0
    bevel = obj.modifiers.new("Face_Lock_Soft_Edges", "BEVEL")
    bevel.width = 0.009
    bevel.segments = 3
    sub = obj.modifiers.new("Face_Lock_Surface", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    obj["visual_role"] = "TAPERED FACE-FRAMING HAIR - BLOCKOUT"
    obj["hair_side"] = "L" if side < 0 else "R"
    return obj

# Two overlapping, tapered layers per side create a softer silhouette without
# the old bulky ellipsoid side locks. Coordinates follow the cheek to shoulder.
for side in (-1, 1):
    make_ribbon(
        "Face_Frame_Lock_%s_Inner" % ("L" if side < 0 else "R"),
        side,
        [
            (side*0.49, -0.535, 2.78, 0.015),
            (side*0.57, -0.505, 2.60, 0.105),
            (side*0.62, -0.445, 2.38, 0.115),
            (side*0.64, -0.355, 2.12, 0.095),
            (side*0.57, -0.275, 1.87, 0.070),
            (side*0.48, -0.205, 1.66, 0.012),
        ],
        shine,
    )
    make_ribbon(
        "Face_Frame_Lock_%s_Outer" % ("L" if side < 0 else "R"),
        side,
        [
            (side*0.64, -0.365, 2.62, 0.008),
            (side*0.72, -0.285, 2.42, 0.065),
            (side*0.75, -0.195, 2.19, 0.072),
            (side*0.70, -0.105, 1.97, 0.055),
            (side*0.62, -0.035, 1.78, 0.008),
        ],
        hair,
    )

bpy.context.scene["face_framing_hair_stage"] = (
    "TAPERED INNER AND OUTER SIDE LOCKS - VISUAL QA REQUIRED"
)
print("Added four tapered face-framing hair ribbons.")
