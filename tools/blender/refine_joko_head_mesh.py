"""Replace the spherical starter head with a smooth chibi face silhouette.

Creates a continuous ring-based head mesh with fuller cheeks and a tapered chin.
Coordinates preserve the existing eye, nose, mouth, and hair-guide layout.
This is a procedural modeling stage, not a sculpted production head.
"""
import bpy
import bmesh
import math

old = bpy.data.objects.get("Head_Base")
if old is None or old.type != "MESH":
    raise RuntimeError("Expected starter Head_Base mesh")

skin = old.data.materials[0] if old.data.materials else None
# (height, half-width, half-depth): fuller cranium, cheek volume, tapered jaw.
profile = [
    (3.265, 0.045, 0.045),
    (3.225, 0.245, 0.205),
    (3.135, 0.405, 0.335),
    (3.005, 0.535, 0.440),
    (2.835, 0.635, 0.510),
    (2.650, 0.690, 0.555),
    (2.475, 0.665, 0.555),
    (2.315, 0.585, 0.505),
    (2.180, 0.455, 0.405),
    (2.075, 0.305, 0.290),
    (2.005, 0.145, 0.150),
    (1.985, 0.035, 0.040),
]
segments = 64
verts, faces = [], []
for z, rx, ry in profile:
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        # Slight forward facial fullness; front is negative Y.
        x = rx * math.cos(a)
        y = -0.02 + ry * math.sin(a)
        verts.append((x, y, z))
for ring in range(len(profile) - 1):
    for i in range(segments):
        a = ring * segments + i
        b = ring * segments + (i + 1) % segments
        c = (ring + 1) * segments + (i + 1) % segments
        d = (ring + 1) * segments + i
        faces.append((a, b, c, d))
faces.append(tuple(range(segments - 1, -1, -1)))
last = (len(profile) - 1) * segments
faces.append(tuple(last + i for i in range(segments)))

mesh = bpy.data.meshes.new("Head_Base_ChibiTopology")
mesh.from_pydata(verts, [], faces)
mesh.update()
new = bpy.data.objects.new("Head_Base", mesh)
bpy.context.collection.objects.link(new)
if skin:
    new.data.materials.append(skin)
for poly in mesh.polygons:
    poly.use_smooth = True
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh)
bm.free()
sub = new.modifiers.new("Chibi_Head_Surface", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
new["model_stage"] = "PROCEDURAL_CHIBI_HEAD_WITH_CHEEKS_AND_TAPERED_CHIN"
new["production_status"] = "BLOCKOUT_REFINEMENT_REQUIRES_VISUAL_AND_DEFORMATION_QA"
bpy.data.objects.remove(old, do_unlink=True)
print("Replaced spherical Head_Base with smooth chibi ring topology.")
