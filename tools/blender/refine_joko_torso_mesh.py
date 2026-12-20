"""Give JOKO-CHAN a continuous, tapered chibi torso instead of an oval primitive.

This is an intermediate silhouette pass. It deliberately keeps the existing
Body_Blockout object and material so the downstream binding step can rig it.
"""
import bpy
import math
import bmesh

obj = bpy.data.objects.get("Body_Blockout")
if obj is None or obj.type != "MESH":
    raise RuntimeError("Expected Body_Blockout mesh")

# Local Z is relative to the original torso object's center at world Z=1.45.
# The wider upper chest and hips taper into a defined waist.
profile = [
    (-0.56, 0.19, 0.17),
    (-0.49, 0.25, 0.19),
    (-0.34, 0.30, 0.205),
    (-0.16, 0.275, 0.19),
    ( 0.02, 0.225, 0.165),
    ( 0.20, 0.245, 0.18),
    ( 0.38, 0.335, 0.205),
    ( 0.49, 0.345, 0.20),
    ( 0.56, 0.245, 0.16),
]
segments = 64
verts, faces = [], []
for z, rx, ry in profile:
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        # Slightly forward chest profile; character faces -Y.
        x = rx * math.cos(a)
        y = ry * math.sin(a) - 0.015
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

mesh = bpy.data.meshes.new("JOKO_Tapered_Torso_Topology")
mesh.from_pydata(verts, [], faces)
mesh.update()
for material in obj.data.materials:
    mesh.materials.append(material)
old_mesh = obj.data
obj.data = mesh
if old_mesh.users == 0:
    bpy.data.meshes.remove(old_mesh)

bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh)
bm.free()
for poly in mesh.polygons:
    poly.use_smooth = True

for modifier in list(obj.modifiers):
    if modifier.name == "Torso_Silhouette_Soften":
        obj.modifiers.remove(modifier)
sub = obj.modifiers.new("Torso_Silhouette_Soften", "SUBSURF")
sub.levels = 2
sub.render_levels = 2
obj["model_stage"] = "TAPERED_CHIBI_TORSO_INTERMEDIATE"
obj["production_status"] = "REQUIRES_VISUAL_AND_DEFORMATION_QA"
print("Rebuilt Body_Blockout as a tapered continuous torso mesh.")
