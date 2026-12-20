"""Replace the spherical hair crown with an open-front stylized hair shell.

The lower edge rises over the forehead and drops toward the nape, avoiding a
closed helmet silhouette. This is still a blockout shell; strand sculpting and
production deformation remain separate QA gates.
"""
import bpy
import math

obj = bpy.data.objects.get("Hair_Crown_Unifying_Shell")
if obj is None or obj.type != "MESH":
    raise RuntimeError("Hair_Crown_Unifying_Shell mesh not found")

old_materials = list(obj.data.materials)
rx, ry, rz = 0.755, 0.575, 0.535
cx, cy, cz = 0.0, 0.06, 2.83
segments = 64
rings = 24
verts = [(cx, cy, cz + rz)]
faces = []

# Each meridian has its own lower boundary: high at the forehead, lower at
# the sides, and longest at the rear to form a bob-like back silhouette.
for ring in range(1, rings + 1):
    u = ring / rings
    for j in range(segments):
        phi = 2.0 * math.pi * j / segments
        front_to_back = math.cos(phi)
        lower_z = 2.20 - 0.50 * front_to_back
        theta_max = math.acos(max(-0.98, min(0.98, (lower_z - cz) / rz)))
        theta = max(0.025, theta_max * u)
        x = cx + rx * math.sin(theta) * math.sin(phi)
        y = cy + ry * math.sin(theta) * math.cos(phi)
        z = cz + rz * math.cos(theta)
        verts.append((x, y, z))

# Fan from the crown pole.
for j in range(segments):
    faces.append((0, 1 + j, 1 + (j + 1) % segments))

# Quad strips down the shell.
for ring in range(1, rings):
    a0 = 1 + (ring - 1) * segments
    b0 = 1 + ring * segments
    for j in range(segments):
        jn = (j + 1) % segments
        faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))

mesh = bpy.data.meshes.new("Hair_Crown_Open_Front_Mesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
for mat in old_materials:
    mesh.materials.append(mat)
old_mesh = obj.data
obj.data = mesh
# Replacement vertices use scene coordinates; clear the original sphere transform.
obj.location = (0.0, 0.0, 0.0)
obj.rotation_euler = (0.0, 0.0, 0.0)
obj.scale = (1.0, 1.0, 1.0)
if old_mesh.users == 0:
    bpy.data.meshes.remove(old_mesh)

bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
obj.select_set(False)
for poly in mesh.polygons:
    poly.use_smooth = True

# Keep the existing soft-surface modifier and remove duplicates if rerun.
for mod in list(obj.modifiers):
    if mod.name == "Crown_Soften":
        obj.modifiers.remove(mod)
sub = obj.modifiers.new("Crown_Soften", "SUBSURF")
sub.levels = 1
sub.render_levels = 2

obj["hair_shell_design"] = "SCALP COVER / CONTINUOUS LONGER REAR BOB BLOCKOUT"
print("Rebuilt hair crown as an open-front shell.")
