"""Stage 1: refine JOKO-CHAN face proportions and extend the long hairstyle.

The proportions follow the approved character sheet: oversized expressive eyes,
compact chibi body, long violet hair falling past the shoulders toward the waist.
This remains a blockout refinement; compare generated views before approval.
"""
import bpy

# Slightly emphasize the oversized chibi eyes without moving their centers.
for prefix, factor in (("Eye_White", 1.08), ("Eye_Iris", 1.10), ("Eye_Pupil", 1.06)):
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith(prefix):
            obj.scale *= factor
            obj["proportion_refinement"] = "REFERENCE-LED EYE EMPHASIS"

scene = bpy.context.scene
scene["joko_proportion_stage"] = "CHIBI_HEAD_DOMINANT_COMPACT_TORSO_LONG_HAIR"
scene["joko_reference_notes"] = (
    "Large violet eyes; compact chibi torso; long dark-purple hair to waist; "
    "cat-ear headphones; black/purple cropped cyber outfit with cyan-violet accents."
)

hair = bpy.data.materials.get("JOKO Hair Violet Highlight")
shine = bpy.data.materials.get("JOKO Hair Lavender Shine")
if hair is None or shine is None:
    raise RuntimeError("JOKO hair materials are missing")

def make_long_lock(side, layer, material, y_offset):
    rows = [
        (2.78, 0.075, side * 0.56),
        (2.52, 0.125, side * 0.66),
        (2.22, 0.145, side * 0.70),
        (1.92, 0.165, side * 0.68),
        (1.62, 0.175, side * 0.64),
        (1.34, 0.155, side * 0.59),
        (1.12, 0.105, side * 0.56),
        (1.04, 0.018, side * 0.54),
    ]
    verts, faces = [], []
    for row, (z, half_width, center_x) in enumerate(rows):
        y = -0.43 + (row / (len(rows)-1)) * 0.48 + y_offset
        sweep = side * 0.035 * (row / (len(rows)-1))
        center_x += sweep
        for across in (-1.0, -0.5, 0.0, 0.5, 1.0):
            x = center_x + across * half_width
            zz = z + 0.018 * across * across
            verts.append((x, y + 0.018 * abs(across), zz))
    for row in range(len(rows)-1):
        for col in range(4):
            a = row*5 + col
            b = a + 5
            faces.append((a, a+1, b+1, b))
    mesh = bpy.data.meshes.new("Long_Hair_Lock_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(
        "Long_Hair_Lock_%s_%s" % ("L" if side < 0 else "R", layer), mesh
    )
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    solid = obj.modifiers.new("Long_Lock_Thin_Shell", "SOLIDIFY")
    solid.thickness = 0.025
    solid.offset = 0.0
    bevel = obj.modifiers.new("Long_Lock_Edge_Soften", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 3
    sub = obj.modifiers.new("Long_Lock_Surface_Soften", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    obj["visual_role"] = "LONG SIDE HAIR TO WAIST - BLOCKOUT"
    return obj

for side in (-1, 1):
    make_long_lock(side, "outer", hair, 0.0)
    make_long_lock(side, "highlight", shine, 0.055)

print("Stage 1 proportion pass: eye emphasis and four long waist-length hair ribbons.")
