"""Apply a conservative normalized weight gradient to the unified hair crown.

The crown remains primarily head-driven; side controls receive a smooth,
bounded influence near the left/right silhouette. This is an intermediate
blockout skinning pass, not approval of full production skinning.
"""
import bpy

rig = bpy.data.objects.get("JOKO_Rig")
obj = bpy.data.objects.get("Hair_Crown_Unifying_Shell")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("CROWN SKINNING BLOCKED: JOKO_Rig missing")
if not obj or obj.type != "MESH":
    raise SystemExit("CROWN SKINNING BLOCKED: unified crown mesh missing")
for name in ("head", "hair.L", "hair.R"):
    if rig.data.bones.get(name) is None:
        raise SystemExit("CROWN SKINNING BLOCKED: missing bone " + name)

# Replace only this mesh's previous rigid head assignment.
for group in list(obj.vertex_groups):
    obj.vertex_groups.remove(group)
head = obj.vertex_groups.new(name="head")
left = obj.vertex_groups.new(name="hair.L")
right = obj.vertex_groups.new(name="hair.R")

for vertex in obj.data.vertices:
    # The crown's mesh coordinates are centered around its object origin.
    x = vertex.co.x
    side_t = max(0.0, min(1.0, (abs(x) - 0.22) / 0.48))
    # Smoothstep avoids abrupt weight boundaries along the crown.
    side_weight = 0.24 * side_t * side_t * (3.0 - 2.0 * side_t)
    center_weight = 1.0 - side_weight
    head.add([vertex.index], center_weight, "REPLACE")
    if x < 0:
        left.add([vertex.index], side_weight, "REPLACE")
    else:
        right.add([vertex.index], side_weight, "REPLACE")

obj["skinning_stage"] = "INTERMEDIATE_NORMALIZED_CROWN_GRADIENT"
obj["skinning_note"] = "Head dominant; side hair controls blended near silhouette; visual deformation QA required."
print("Applied normalized head/hair.L/hair.R gradient to crown vertices:", len(obj.data.vertices))
