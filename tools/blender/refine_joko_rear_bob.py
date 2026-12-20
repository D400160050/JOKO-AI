"""Replace thin rear-hair guide curves with shallow, volumetric hair panels.

Visual blockout refinement only. Panels are rigidly attached by the detail-bind
pass; smooth hair deformation and final sculpting remain future work.
"""
import bpy
import math

# Remove oversized starter side-lock ellipsoids; face-framing ribbons provide the side silhouette.
for side_lock in [o for o in bpy.data.objects if o.name.startswith("Hair_Side_Lock")]:
    bpy.data.objects.remove(side_lock, do_unlink=True)

back = bpy.data.objects.get("Hair_Back")
if back is None or back.type != "MESH":
    raise RuntimeError("Hair_Back mesh not found")

# Taper the starter rear mass toward its lower edge.
for vert in back.data.vertices:
    x, y, z = vert.co
    zn = max(-1.0, min(1.0, z / 0.92))
    lower = max(0.0, -zn)
    x *= 1.0 - 0.17 * lower
    y *= 0.78 + 0.04 * max(0.0, zn)
    if zn < -0.68:
        t = min(1.0, (zn + 1.0) / 0.32)
        z = -0.92 + 0.28 * (1.0 - (t * t * (3.0 - 2.0 * t)))
    vert.co = (x, y, z)
back.data.update()
for poly in back.data.polygons:
    poly.use_smooth = True
back["shape_refinement"] = "TAPERED REAR BOB BLOCKOUT"

# Remove previous guide curves; they looked like thin rods rather than hair.
for obj in list(bpy.data.objects):
    if obj.name.startswith("Bob_Back_Layer_"):
        bpy.data.objects.remove(obj, do_unlink=True)

hair = bpy.data.materials.get("JOKO Hair Violet Highlight")
shine = bpy.data.materials.get("JOKO Hair Lavender Shine")
if hair is None or shine is None:
    raise RuntimeError("JOKO hair materials not found")

# Build each panel as a curved strip draped over the ellipsoid back mass.
# The strips overlap slightly and have real surface area plus a thin solid shell.
def surface_y(x, z):
    xn = x / 0.68
    zn = (z - 2.35) / 0.92
    inside = max(0.035, 1.0 - xn*xn - zn*zn)
    return 0.34 + 0.306 * math.sqrt(inside) + 0.018

def make_panel(index, center_x, material):
    rows = [
        (2.96, 0.025),
        (2.78, 0.105),
        (2.52, 0.145),
        (2.24, 0.155),
        (1.98, 0.135),
        (1.94, 0.090),
        (1.82, 0.018),
    ]
    verts, faces = [], []
    for row, (z, half_width) in enumerate(rows):
        # Slightly swept centerline gives each panel a natural lock direction.
        sweep = 0.035 * math.sin((row / (len(rows)-1)) * math.pi)
        cx = center_x + (sweep if center_x >= 0 else -sweep)
        for across in (-1.0, -0.5, 0.0, 0.5, 1.0):
            x = cx + across * half_width
            zz = z + 0.025 * across * across
            verts.append((x, surface_y(x, zz), zz))
    for row in range(len(rows)-1):
        for col in range(4):
            a = row*5 + col
            b = a + 5
            faces.append((a, a+1, b+1, b))
    mesh = bpy.data.meshes.new("Hair_Back_Panel_%02d_Mesh" % index)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Hair_Back_Panel_%02d" % index, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    solid = obj.modifiers.new("Panel_Thin_Shell", "SOLIDIFY")
    solid.thickness = 0.018
    solid.offset = 0.0
    bevel = obj.modifiers.new("Panel_Edge_Soften", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 3
    sub = obj.modifiers.new("Panel_Surface_Soften", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    obj["visual_role"] = "VOLUMETRIC REAR HAIR LAYER BLOCKOUT"
    return obj

for idx, x in enumerate((-0.48, -0.25, 0.0, 0.25, 0.48)):
    make_panel(idx, x, shine if idx in (1, 3) else hair)

print("Rear bob shortened and slimmed; five overlapping rear hair panels created; oversized side-lock ellipsoids removed.")
