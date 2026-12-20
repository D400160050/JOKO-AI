"""Rebuild the mouth as a clean curved anime mouth ribbon, not a squashed sphere."""
import bpy

old = bpy.data.objects.get("Mouth_Control")
if old is None:
    raise RuntimeError("Mouth_Control is missing")
mat = old.data.materials[0] if old.type == "MESH" and old.data.materials else None
old_data = old.data if old.type == "MESH" else None
bpy.data.objects.remove(old, do_unlink=True)
if old_data and old_data.users == 0:
    bpy.data.meshes.remove(old_data)

segments = 16
width = 0.070
verts, faces = [], []
for i in range(segments + 1):
    t = -1.0 + 2.0 * i / segments
    x = width * t
    z_center = 0.002 + 0.010 * (t * t)
    half_thickness = 0.0035 * (1.0 - 0.35 * abs(t))
    verts.append((x, 0.0, z_center + half_thickness))
    verts.append((x, 0.0, z_center - half_thickness))
for i in range(segments):
    a = i * 2
    faces.append((a, a + 1, a + 3, a + 2))

mesh = bpy.data.meshes.new("Mouth_Control_Curved_Ribbon")
mesh.from_pydata(verts, [], faces)
mesh.update()
mouth = bpy.data.objects.new("Mouth_Control", mesh)
bpy.context.collection.objects.link(mouth)
mouth.location = (0.0, -0.610, 2.270)
if mat:
    mesh.materials.append(mat)
else:
    mat = bpy.data.materials.get("JOKO Face Detail") or bpy.data.materials.new("JOKO Face Detail")
    mat.diffuse_color = (0.20, 0.045, 0.12, 1.0)
    mesh.materials.append(mat)
for poly in mesh.polygons:
    poly.use_smooth = True

mouth.shape_key_add(name="Basis", from_mix=False)
smile = mouth.shape_key_add(name="Smile", from_mix=False)
opened = mouth.shape_key_add(name="Mouth_Open", from_mix=False)
for i in range(segments + 1):
    t = -1.0 + 2.0 * i / segments
    top, bottom = i * 2, i * 2 + 1
    corner_lift = 0.005 * abs(t) ** 2
    smile.data[top].co.z += corner_lift
    smile.data[bottom].co.z += corner_lift
    opening = 0.020 * max(0.0, 1.0 - t * t) ** 0.7
    opened.data[top].co.z += opening
    opened.data[bottom].co.z -= opening

solid = mouth.modifiers.new("Mouth_Soft_Depth", "SOLIDIFY")
solid.thickness = 0.004
bevel = mouth.modifiers.new("Mouth_Edge_Soften", "BEVEL")
bevel.width = 0.002
bevel.segments = 2
mouth["mouth_design"] = "THIN_CURVED_ANIME_RIBBON"
mouth["mouth_visual_qa"] = "RENDER_REVIEW_REQUIRED"
mouth.data.shape_keys.name = "JOKO_Mouth_FaceShapes"
print("Rebuilt Mouth_Control as a thin curved ribbon with Smile and Mouth_Open keys.")
