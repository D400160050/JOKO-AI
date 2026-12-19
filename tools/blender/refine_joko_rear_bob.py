"""Reshape the rear hair mass into a tapered chibi bob and add integrated layer seams.

This is a visual blockout refinement, not final sculpting or production skinning.
"""
import bpy
import math
from mathutils import Vector

back = bpy.data.objects.get("Hair_Back")
if back is None or back.type != "MESH":
    raise RuntimeError("Hair_Back mesh not found")

# The starter sphere becomes a slightly flatter, tapered bob silhouette.
# Work in the mesh's local coordinates so its object transform stays intact.
for vert in back.data.vertices:
    x, y, z = vert.co
    zn = max(-1.0, min(1.0, z / 0.92))
    lower = max(0.0, -zn)
    # Narrow the lower bob gently and reduce the spherical balloon profile.
    x *= 1.0 - 0.17 * lower
    y *= 0.90 + 0.04 * max(0.0, zn)
    # Flatten the bottom edge into a soft bob line instead of a round tip.
    if zn < -0.68:
        t = min(1.0, (zn + 1.0) / 0.32)
        z = -0.92 + 0.32 * (t * t * (3.0 - 2.0 * t))
    vert.co = (x, y, z)
back.data.update()
for poly in back.data.polygons:
    poly.use_smooth = True
back["shape_refinement"] = "TAPERED REAR BOB BLOCKOUT"

# Three broad, shallow curved seams follow the rear surface. They are kept
# close to the mesh to read as layered hair rather than floating rods.
def make_layer(name, x0, material):
    points = []
    for z, x in ((2.78, x0 * 0.72), (2.48, x0 * 0.92),
                 (2.12, x0), (1.82, x0 * 0.90), (1.62, x0 * 0.72)):
        zn = (z - 2.35) / 0.92
        xn = x / 0.68
        radial = max(0.08, 1.0 - xn*xn - zn*zn)
        y = 0.34 + 0.34 * math.sqrt(radial) + 0.012
        points.append((x, y, z))
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = 0.018
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for bp, co in zip(spline.bezier_points, points):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj

hair = bpy.data.materials.get("JOKO Hair Violet Highlight")
shine = bpy.data.materials.get("JOKO Hair Lavender Shine")
if hair is None or shine is None:
    raise RuntimeError("JOKO hair materials not found")
for idx, x in enumerate((-0.34, 0.0, 0.34)):
    make_layer("Hair_Back_Layer_Mesh_%02d" % idx, x, shine if idx == 1 else hair)

print("Rear bob silhouette reshaped and integrated layer seams added.")
