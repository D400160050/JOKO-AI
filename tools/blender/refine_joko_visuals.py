"""Add a visual-detail pass to the JOKO-CHAN blockout.

Adds layered hair ribbons, outfit panels, trims, face details, and robot-cat
features. This remains an editable stylized blockout; inspect the render before
calling it a production-ready character.
"""
import bpy
import math
from mathutils import Vector

def material(name, color, metallic=0.0, emission=0.0, roughness=0.32):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*color, 1.0)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = roughness
        if emission:
            sock = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
            if sock: sock.default_value = (*color, 1.0)
            strength = bs.inputs.get("Emission Strength")
            if strength: strength.default_value = emission
    return m

def uv(name, loc, scale, mat, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat: o.data.materials.append(mat)
    for poly in o.data.polygons: poly.use_smooth=True
    return o

def curve(name, points, mat, bevel=0.025, cyclic=False):
    c=bpy.data.curves.new(name, "CURVE"); c.dimensions="3D"; c.bevel_depth=bevel
    c.bevel_resolution=4; c.resolution_u=16
    s=c.splines.new("BEZIER"); s.bezier_points.add(len(points)-1)
    for bp, co in zip(s.bezier_points, points):
        bp.co=co; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    s.use_cyclic_u=cyclic
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o

hair=material("JOKO Hair Violet Highlight",(0.30,0.12,0.48),0.22)
hair_light=material("JOKO Hair Lavender Shine",(0.52,0.30,0.72),0.18)
cyan=material("JOKO Cyan Glow",(0.02,0.72,0.95),0.2,2.0)
violet=material("JOKO Violet Glow",(0.38,0.08,0.95),0.2,1.2)
black=material("JOKO Graphite Outfit",(0.018,0.022,0.04),0.55)
purple=material("JOKO Deep Violet",(0.12,0.035,0.24),0.3)
skin=material("JOKO Warm Porcelain",(0.92,0.68,0.62))
mouthmat=material("JOKO Face Detail",(0.20,0.045,0.12))
silver=material("JOKO Tech Silver",(0.22,0.28,0.38),0.8)

# Face details: subtle nose, cheek glow, and curved smile.
uv("Nose_Soft",(0,-0.574,2.405),(0.035,0.022,0.026),skin,20,12)
curve("Smile_Line",[(-0.065,-0.588,2.285),(0,-0.602,2.265),(0.065,-0.588,2.285)],mouthmat,0.012)
for s in (-1,1):
    # Soft upper lashes and subtle brows frame the oversized chibi eyes.
    curve("Upper_Lash",[(s*0.12,-0.622,2.79),(s*0.29,-0.650,2.84),(s*0.46,-0.615,2.77)],mouthmat,0.018)
    curve("Brow_Soft",[(s*0.15,-0.565,2.91),(s*0.29,-0.585,2.94),(s*0.42,-0.56,2.90)],hair,0.018)
    uv("Cheek_Glow",(s*0.48,-0.515,2.37),(0.095,0.018,0.035),violet,24,12)
    # Eye sparkle layers make the large violet eyes read clearly in the render.
    uv("Eye_Sparkle",(s*0.255,-0.666,2.655),(0.035,0.014,0.05),cyan,16,10)
    uv("Eye_Secondary_Glint",(s*0.325,-0.660,2.585),(0.018,0.012,0.022),silver,12,8)

# Layered shoulder-length side locks, matching the approved bob silhouette.
for s in (-1,1):
    for j in range(3):
        x=s*(0.60+j*0.045)
        z=2.45-j*0.10
        strand=uv("Layered_Hair_Lock",(x,0.16+j*0.025,z),(0.105,0.16,0.38-j*0.025),hair if j%2==0 else hair_light)
        strand.rotation_euler[1]=s*math.radians(8+j*5)
    curve("Hair_Streak",[(s*0.70,-0.06,2.96),(s*0.76,-0.01,2.63),(s*0.70,0.00,2.28)],hair_light,0.018)

# Curved bob strands add a softer, swept silhouette around the cheeks.
# Kept as separate editable curves in this blockout; final hair cards/sculpt
# and deformation weights are still required for production.
for side in (-1, 1):
    curve("Bob_Face_Frame", [
        (side*0.53,-0.48,2.78),
        (side*0.67,-0.43,2.52),
        (side*0.69,-0.34,2.20),
        (side*0.57,-0.30,1.98),
    ], hair_light, 0.035)
    curve("Bob_Outer_Strand", [
        (side*0.70,-0.12,2.72),
        (side*0.78,-0.06,2.42),
        (side*0.76,0.02,2.13),
    ], hair, 0.045)

# Headphone bridge and glowing center jewel.
curve("Headphone_Arch",[(-0.68,0.06,2.72),(-0.52,0.04,3.12),(0,0.025,3.23),(0.52,0.04,3.12),(0.68,0.06,2.72)],black,0.075)
uv("Headphone_Center_Jewel",(0,-0.035,3.20),(0.09,0.06,0.09),cyan)

# Layered futuristic jacket, collar, waist belt, skirt panels, and trim.
uv("Jacket_Core",(0,-0.015,1.58),(0.47,0.295,0.40),purple)
for s in (-1,1):
    curve("Jacket_Cyan_Seam",[(s*0.36,-0.275,1.83),(s*0.43,-0.265,1.58),(s*0.31,-0.25,1.35)],cyan,0.018)
    uv("Shoulder_Pad",(s*0.45,-0.02,1.89),(0.22,0.25,0.15),black)
    uv("Shoulder_Light",(s*0.48,-0.235,1.91),(0.075,0.025,0.045),violet)
    uv("Glove_Cuff",(s*0.55,-0.01,1.28),(0.17,0.17,0.09),silver)
uv("Collar_Left",(-0.16,-0.285,1.94),(0.13,0.055,0.16),black)
uv("Collar_Right",(0.16,-0.285,1.94),(0.13,0.055,0.16),black)
uv("Waist_Belt",(0,0,1.20),(0.43,0.27,0.09),black)
uv("Belt_Buckle",(0,-0.275,1.20),(0.09,0.025,0.065),cyan)
for s in (-1,1):
    panel=uv("Skirt_Panel",(s*0.27,-0.015,1.06),(0.22,0.26,0.22),purple)
    panel.rotation_euler[1]=s*math.radians(-12)
    curve("Skirt_Edge",[(s*0.12,-0.22,1.19),(s*0.30,-0.235,1.02),(s*0.43,-0.16,0.91)],cyan,0.014)

# Small tech details on boots and sleeves.
for s in (-1,1):
    uv("Boot_Ankle_Ring",(s*0.20,-0.05,0.60),(0.19,0.205,0.045),silver)
    uv("Sleeve_Emblem",(s*0.49,-0.205,1.56),(0.055,0.025,0.055),cyan)

# Robot cat: ears, paws, whiskers, tail, and a forehead status light.
uv("RobotCat_Forehead_Light",(-1.25,-0.275,1.99),(0.055,0.025,0.035),violet)
for s in (-1,1):
    uv("RobotCat_Paw",(-1.25+s*0.23,-0.01,1.43),(0.13,0.17,0.10),silver)
    curve("RobotCat_Whisker",[(-1.25+s*0.16,-0.285,1.70),(-1.25+s*0.29,-0.29,1.72),(-1.25+s*0.38,-0.25,1.74)],cyan,0.009)
curve("RobotCat_Tail",[(-1.52,0.16,1.72),(-1.72,0.20,1.82),(-1.76,0.16,2.02)],silver,0.045)
uv("RobotCat_TailTip",(-1.76,0.16,2.02),(0.07,0.07,0.07),cyan)

# Remove the decorative floating particles from earlier blockout passes.
# They read as disconnected geometry in the front render and are not part of
# the approved character silhouette.
for obj in list(bpy.data.objects):
    if obj.name.startswith("Holo_Particle_"):
        bpy.data.objects.remove(obj, do_unlink=True)

bpy.context.scene["visual_detail_pass"] = "LAYERED BLOCKOUT DETAIL - VISUAL QA REQUIRED"
print("JOKO visual detail pass added.")


# Rear bob layers: slim curved strands add separation to the back mass.
# They follow the rear surface and are attached to the matching hair controls.
for idx, x in enumerate((-0.42,-0.14,0.14,0.42)):
    side = -1 if x < 0 else 1
    curve("Bob_Back_Layer_%02d" % idx, [
        (x*0.72,0.49,2.83),
        (x*0.94,0.64,2.55),
        (x,0.675,2.18),
        (x*0.90,0.58,1.88),
    ], hair_light if idx in (1,2) else hair, 0.022)

# Fine swept fringe strands soften the segmented bang silhouette.
for i, spec in enumerate([
    ([(-0.47,-0.565,2.98),(-0.40,-0.595,2.80),(-0.30,-0.605,2.70)], 0.024),
    ([(-0.24,-0.605,3.04),(-0.18,-0.625,2.86),(-0.08,-0.625,2.74)], 0.020),
    ([(0.02,-0.615,3.06),(0.10,-0.635,2.88),(0.18,-0.615,2.73)], 0.022),
    ([(0.29,-0.585,3.00),(0.36,-0.600,2.83),(0.43,-0.570,2.70)], 0.023),
]):
    curve("Fringe_Fine_Strand_%02d" % i, spec[0], hair_light, spec[1])

# Small illuminated hair clips make the silhouette read as a designed accessory.
for side in (-1, 1):
    clip = uv("Hair_Clip", (side*0.52,-0.575,2.78), (0.055,0.025,0.095), cyan, 20, 12)
    clip.rotation_euler[1] = side * 0.28

# Add a clearer central jacket zipper and small shoulder insignia.
curve("Jacket_Zipper", [(0,-0.315,1.82),(0,-0.322,1.58),(0,-0.305,1.36)], silver, 0.012)
for side in (-1, 1):
    uv("Shoulder_Insignia", (side*0.49,-0.255,1.86), (0.045,0.018,0.045), cyan, 16, 10)


# Remove primitive bangs from the initial scaffold before building the
# replacement fringe; keeping both layers creates a row of bulb-like bumps.
for old_bang in [o for o in bpy.data.objects if o.name.startswith("Front_Bang")]:
    bpy.data.objects.remove(old_bang, do_unlink=True)

# Remove the rough starter cap so it does not intersect the refined crown.
# The back-hair mass and side locks remain as the bob silhouette.
for old_cap in [o for o in bpy.data.objects if o.name == "Hair_Cap"]:
    bpy.data.objects.remove(old_cap, do_unlink=True)

# Unified crown shell: visually connects the separate blockout locks into one
# continuous bob silhouette while keeping the face clear. Production hair cards
# and smooth deformation weights are still a later step.
crown = uv("Hair_Crown_Unifying_Shell", (0, 0.06, 2.83), (0.755, 0.575, 0.535), hair, 64, 40)
crown_sub = crown.modifiers.new("Crown_Soften", "SUBSURF")
crown_sub.levels = 1
crown_sub.render_levels = 2

# Five swept, flattened fringe meshes replace the old oval lumps.
# Each strand follows a curved centerline and tapers to a soft tip above the eyes.
def swept_fringe(name, points, widths, depths, mat):
    centers = [Vector(p) for p in points]
    verts, faces = [], []
    sides = 16
    for idx, center in enumerate(centers):
        tangent = (centers[min(idx+1, len(centers)-1)] -
                   centers[max(idx-1, 0)]).normalized()
        across = Vector((1, 0, 0))
        across = (across - tangent * across.dot(tangent)).normalized()
        depth_axis = tangent.cross(across).normalized()
        for j in range(sides):
            a = 2.0 * math.pi * j / sides
            v = center + across * (math.cos(a) * widths[idx]) + depth_axis * (math.sin(a) * depths[idx])
            verts.append(tuple(v))
    for r in range(len(centers)-1):
        for j in range(sides):
            a = r*sides+j
            b = r*sides+(j+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.append(tuple(range(sides-1,-1,-1)))
    faces.append(tuple((len(centers)-1)*sides+j for j in range(sides)))
    mesh = bpy.data.meshes.new(name+"_Mesh")
    mesh.from_pydata(verts, [], faces); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for poly in mesh.polygons: poly.use_smooth = True
    bevel = obj.modifiers.new("Fringe_Edge_Soften", "BEVEL")
    bevel.width = 0.012; bevel.segments = 4
    sub = obj.modifiers.new("Fringe_Surface_Soften", "SUBSURF")
    sub.levels = 2; sub.render_levels = 2
    return obj

fringes = [
    ([(-0.49,-0.48,3.02),(-0.47,-0.57,2.91),(-0.39,-0.60,2.79),(-0.28,-0.59,2.72)],
     [0.014,0.054,0.048,0.005],[0.010,0.020,0.018,0.003]),
    ([(-0.29,-0.51,3.08),(-0.27,-0.60,2.94),(-0.20,-0.62,2.81),(-0.08,-0.60,2.73)],
     [0.012,0.054,0.048,0.005],[0.009,0.019,0.017,0.003]),
    ([(-0.08,-0.52,3.10),(0.00,-0.62,2.96),(0.07,-0.63,2.82),(0.18,-0.60,2.74)],
     [0.010,0.055,0.049,0.005],[0.008,0.019,0.017,0.003]),
    ([(0.16,-0.51,3.08),(0.23,-0.60,2.94),(0.31,-0.62,2.81),(0.42,-0.57,2.74)],
     [0.012,0.052,0.046,0.005],[0.009,0.019,0.016,0.003]),
    ([(0.37,-0.48,3.02),(0.43,-0.56,2.91),(0.49,-0.57,2.80),(0.54,-0.52,2.74)],
     [0.013,0.050,0.045,0.005],[0.009,0.018,0.016,0.003]),
]
for i, (path, widths, depths) in enumerate(fringes):
    swept_fringe("Hair_Bang_Lock_%02d" % i, path, widths, depths,
                 hair if i == 2 else hair_light)
