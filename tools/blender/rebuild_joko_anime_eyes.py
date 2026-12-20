"""Rebuild JOKO-CHAN's eyes as correctly layered, forward-facing anime eye meshes.

This replaces the intersecting starter eye primitives. Each eye layer is a
separate smooth ellipsoid with a coordinated Blink shape key.
"""
import bpy

# Remove old eye geometry and the previous experimental eyelid guides.
old_prefixes = (
    "Eye_White", "Eye_Iris", "Eye_Pupil", "Eye_Glint",
    "Eye_Sparkle", "Eye_Secondary_Glint", "Lower_Lid_",
)
for obj in list(bpy.data.objects):
    if obj.name.startswith(old_prefixes):
        bpy.data.objects.remove(obj, do_unlink=True)

white = bpy.data.materials.get("Eye White") or bpy.data.materials.new("Eye White")
white.diffuse_color = (0.95, 0.90, 1.0, 1.0)
iris = bpy.data.materials.get("Violet Blue Iris") or bpy.data.materials.new("Violet Blue Iris")
iris.diffuse_color = (0.16, 0.28, 0.88, 1.0)
dark = bpy.data.materials.get("JOKO Graphite Outfit") or bpy.data.materials.new("JOKO Graphite Outfit")
dark.diffuse_color = (0.018, 0.022, 0.04, 1.0)
cyan = bpy.data.materials.get("JOKO Cyan Glow") or bpy.data.materials.new("JOKO Cyan Glow")
cyan.diffuse_color = (0.02, 0.72, 0.95, 1.0)

def eye_layer(name, location, scale, material, blink=True):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=40, ring_count=28, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if blink:
        obj.shape_key_add(name="Basis", from_mix=False)
        closed = obj.shape_key_add(name="Blink", from_mix=False)
        for i, vertex in enumerate(obj.data.vertices):
            closed.data[i].co.z = vertex.co.z * 0.045
        obj.data.shape_keys.name = name + "_FaceShapes"
    obj["eye_design"] = "LAYERED_FORWARD_FACING_ANIME_EYE"
    return obj

for side, suffix in ((-1, "L"), (1, "R")):
    x = side * 0.285
    # Head surface at eye height is around Y=-0.56; these layers sit just forward.
    eye_layer("Eye_White" + (".001" if suffix == "R" else ""),
              (x, -0.590, 2.585), (0.178, 0.078, 0.205), white)
    eye_layer("Eye_Iris" + (".001" if suffix == "R" else ""),
              (x, -0.657, 2.575), (0.105, 0.046, 0.145), iris)
    eye_layer("Eye_Pupil" + (".001" if suffix == "R" else ""),
              (x, -0.696, 2.572), (0.050, 0.025, 0.092), dark)
    eye_layer("Eye_Glint" + (".001" if suffix == "R" else ""),
              (x - 0.030, -0.719, 2.625), (0.025, 0.014, 0.033), white, True)
    eye_layer("Eye_Sparkle" + (".001" if suffix == "R" else ""),
              (x + 0.040, -0.720, 2.535), (0.014, 0.010, 0.020), cyan, False)
    eye_layer("Eye_Secondary_Glint" + (".001" if suffix == "R" else ""),
              (x + 0.058, -0.718, 2.605), (0.010, 0.008, 0.014), white, False)

# Recreate clean upper lashes and brows with a little clearance from the eyes.
lashmat = bpy.data.materials.get("JOKO Face Detail") or dark
def make_curve(name, points, material, bevel):
    data = bpy.data.curves.new(name + "_Curve", "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = bevel
    data.bevel_resolution = 4
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, point in zip(spline.bezier_points, points):
        bp.co = point
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    return obj

for side, suffix in ((-1, "L"), (1, "R")):
    x = side * 0.285
    make_curve("Upper_Lash_" + suffix, [
        (x - 0.175, -0.645, 2.625),
        (x,         -0.675, 2.790),
        (x + 0.175, -0.645, 2.625),
    ], lashmat, 0.012)
    make_curve("Lower_Lid_" + suffix, [
        (x - 0.145, -0.638, 2.505),
        (x,         -0.665, 2.435),
        (x + 0.145, -0.638, 2.505),
    ], lashmat, 0.006)

bpy.context.scene["face_refinement_stage"] = "REBUILT_LAYERED_ANIME_EYES"
print("Rebuilt both anime eyes with white, iris, pupil, glint, sparkle and Blink shapes.")
