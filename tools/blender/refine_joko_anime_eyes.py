"""Improve JOKO-CHAN's anime eyes by bringing layered eye geometry in front of the face.

The previous eye spheres intersected the head surface and rendered as thin slits.
This pass preserves existing meshes and Blink shape keys while adjusting depth,
scale, and framing. It is still a procedural blockout requiring visual review.
"""
import bpy

# Move the existing layered eye meshes forward and enlarge them in the face plane.
# Object transforms preserve their mesh topology and existing Blink shape keys.
eye_settings = {
    "Eye_White": (1.28, 1.32, -0.125),
    "Eye_Iris": (1.18, 1.24, -0.135),
    "Eye_Pupil": (1.12, 1.18, -0.145),
    "Eye_Glint": (1.12, 1.15, -0.150),
    "Eye_Sparkle": (1.10, 1.12, -0.145),
    "Eye_Secondary_Glint": (1.08, 1.10, -0.135),
}
updated = []
for base_name, (sx, sz, dy) in eye_settings.items():
    for name in (base_name, base_name + ".001"):
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            if base_name in ("Eye_White", "Eye_Iris", "Eye_Pupil", "Eye_Glint"):
                raise RuntimeError("Missing required anime eye layer: " + name)
            continue
        obj.scale.x *= sx
        obj.scale.z *= sz
        obj.location.y += dy
        obj["eye_refinement"] = "FORWARD_LAYERED_ANIME_EYE_BLOCKOUT"
        updated.append(name)

# Bring lashes and facial accents forward so they sit on top of the enlarged eyes.
for name in ("Upper_Lash", "Eye_Secondary_Glint"):
    for obj in bpy.data.objects:
        if obj.name == name or obj.name.startswith(name + "."):
            if obj.type == "CURVE":
                obj.location.y -= 0.105
            elif obj.type == "MESH" and name == "Eye_Secondary_Glint":
                pass

for obj in bpy.data.objects:
    if obj.name == "Brow_Soft" or obj.name.startswith("Brow_Soft."):
        if obj.type == "CURVE":
            obj.location.y -= 0.055
    if obj.name == "Nose_Soft":
        obj.location.y -= 0.045
    if obj.name == "Cheek_Glow" or obj.name.startswith("Cheek_Glow."):
        obj.location.y -= 0.075

# Add subtle lower-lid arcs to make the eye silhouette read as a complete anime eye.
lid_mat = bpy.data.materials.get("JOKO Face Detail")
if lid_mat is None:
    lid_mat = bpy.data.materials.new("JOKO Face Detail")
    lid_mat.diffuse_color = (0.20, 0.045, 0.12, 1.0)

def make_lid(name, points):
    curve = bpy.data.curves.new(name + "_Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = 0.009
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for bp, point in zip(spline.bezier_points, points):
        bp.co = point
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(lid_mat)
    obj["face_detail"] = "LOWER_EYELID_GUIDE"
    return obj

for side, suffix in ((-1, "L"), (1, "R")):
    cx = side * 0.29
    make_lid("Lower_Lid_" + suffix, [
        (cx - 0.155, -0.715, 2.48),
        (cx,         -0.755, 2.405),
        (cx + 0.155, -0.715, 2.48),
    ])

bpy.context.scene["face_refinement_stage"] = "FORWARD_LAYERED_ANIME_EYES_BLOCKOUT"
print("Anime eye refinement complete:", ", ".join(updated))
