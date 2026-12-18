"""Audit JOKO mesh weights and armature links; not a skinning quality approval."""
import bpy
from collections import Counter

rig = bpy.data.objects.get("JOKO_Rig")
if not rig or rig.type != "ARMATURE":
    raise SystemExit("WEIGHT QA FAILED: JOKO_Rig missing")

errors, warnings = [], []
counts = Counter()
mesh_count = 0
weighted_vertices = 0
unweighted_vertices = 0
multi_group_vertices = 0

for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    mods = [m for m in obj.modifiers if m.type == "ARMATURE" and m.object == rig]
    if not mods:
        continue
    mesh_count += 1
    if len(mods) != 1:
        errors.append(f"{obj.name}: expected one JOKO armature modifier, got {len(mods)}")
    if not obj.vertex_groups:
        errors.append(f"{obj.name}: no vertex groups")
        continue
    for vertex in obj.data.vertices:
        groups = [g.group for g in vertex.groups if g.weight > 1e-6]
        if not groups:
            unweighted_vertices += 1
            errors.append(f"{obj.name}: vertex {vertex.index} has no weight")
            continue
        weighted_vertices += 1
        if len(groups) > 1:
            multi_group_vertices += 1
        total = sum(vertex.groups[i].weight for i in range(len(vertex.groups)))
        if total <= 0:
            errors.append(f"{obj.name}: vertex {vertex.index} has invalid total weight")
    for group in obj.vertex_groups:
        counts[group.name] += 1

if mesh_count == 0:
    errors.append("No character meshes linked to JOKO_Rig")

print("JOKO WEIGHT AUDIT")
print("Rig-bound mesh objects:", mesh_count)
print("Weighted vertices:", weighted_vertices)
print("Unweighted vertices:", unweighted_vertices)
print("Vertices with multiple influences:", multi_group_vertices)
print("Vertex-group object counts:", dict(counts))
if multi_group_vertices == 0:
    warnings.append("All vertices have at most one influence: rigid blockout weighting, not smooth skinning.")
if warnings:
    print("WARNINGS:")
    for item in warnings:
        print("-", item)
print("RESULT:", "PASS" if not errors else "FAIL")
for item in errors:
    print("ERROR:", item)
if errors:
    raise SystemExit(1)
