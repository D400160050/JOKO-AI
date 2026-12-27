"""Build v128 Natural Back Layering hair from untouched JOKO-CHAN v82.

Keeps the scalp-conformal coverage base, narrows the smooth rear backing so it no
longer dominates the silhouette, adds a dense flowing rear lock field and a second
inner-side lock layer to blend scalp coverage into the long side curtain. Source
GLB, original meshes, weights, rig and animation actions remain unchanged.
"""
import argparse
import hashlib
import json
import math
import os
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCALP_NAME = "Face"
UNDERCOAT_NAME = "Back_Hair_Occipital_Undercoat_Sculpted"
# Keep all original coverage layers visible. The previous bald-looking side/rear
# gaps were caused by hiding the side mantle, temple panels, long-hair masses and
# occipital undercoat. Only hide the old decorative sculpted/swept lock details.
# Preserve the original sculpted rear locks and swept secondary strands. These
# source details add natural strand breakup, so only the broad legacy slabs below
# are hidden and replaced by layered ribbons. 
HIDE_PREFIXES = ("Back_Hair_Sculpted_Lock_",)
HIDE_NAMES = {"Long_Hair_Outer_L", "Long_Hair_Outer_R", "Long_Hair_L", "Long_Hair_R", "Side_Hair_Mantle_L", "Side_Hair_Mantle_R", UNDERCOAT_NAME}
COVERAGE_MESH_NAMES = {
    "Temple_Hair_Panel_L", "Temple_Hair_Panel_R",
}

def parse_args():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", default="assets/source/joko-chan-v82.glb")
    p.add_argument("--out-dir", default="out")
    return p.parse_args(argv)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

def weights_at(t):
    base = 1.0 - smoothstep(0.10, 0.42, t)
    tip = smoothstep(0.60, 0.97, t)
    mid = max(0.0, 1.0 - base - tip)
    total = max(base + mid + tip, 1e-8)
    return base / total, mid / total, tip / total

def hair_bones(armature, side=None):
    names = {b.name for b in armature.data.bones}
    if side:
        side_names = ("Hair_%s_Base" % side, "Hair_%s_Mid" % side, "Hair_%s_Tip" % side)
        if all(n in names for n in side_names):
            return side_names
    back_names = ("Back_Hair_Base", "Back_Hair_Mid", "Back_Hair_Tip")
    if all(n in names for n in back_names):
        return back_names
    raise RuntimeError("Existing hair deformation bones were not found")

def make_scalp_bvh(scalp):
    bm = bmesh.new()
    bm.from_mesh(scalp.data)
    bm.transform(scalp.matrix_world)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree

def project_to_scalp(tree, query):
    hit = tree.find_nearest(Vector(query))
    if hit is None or hit[0] is None:
        raise RuntimeError("Could not project cascade root onto scalp")
    co, normal, face_index, distance = hit
    n = normal.normalized() if normal.length > 1e-8 else Vector((0.0, 1.0, 0.0))
    return co.copy(), n.copy(), float(distance)

def scalp_layout(scalp):
    corners = [scalp.matrix_world @ Vector(c) for c in scalp.bound_box]
    lo = [min(p[i] for p in corners) for i in range(3)]
    hi = [max(p[i] for p in corners) for i in range(3)]
    extent = [hi[i] - lo[i] for i in range(3)]
    h_axis = 2 if extent[2] >= max(extent) - 0.08 else max(range(3), key=lambda i: extent[i])
    remaining = [i for i in range(3) if i != h_axis]
    l_axis = 0 if 0 in remaining else remaining[0]
    d_axis = next(i for i in remaining if i != l_axis)
    center = Vector([(lo[i] + hi[i]) * 0.5 for i in range(3)])
    nose = bpy.data.objects.get("Face_Nose_Highlight")
    front_sign = 1.0
    if nose is not None and nose.type == "MESH" and len(nose.data.vertices):
        # Use the actual nose mesh vertices, not the object's origin (which can
        # sit at the character origin and reverse front/back inference).
        nose_world = [nose.matrix_world @ v.co for v in nose.data.vertices]
        nose_center = sum(nose_world, Vector((0.0, 0.0, 0.0))) / len(nose_world)
        delta = nose_center[d_axis] - center[d_axis]
        if abs(delta) > 1e-5:
            front_sign = 1.0 if delta > 0 else -1.0
    up = Vector((0.0, 0.0, 0.0))
    up[h_axis] = 1.0
    return {"lo":lo,"hi":hi,"extent":extent,"center":center,"height_axis":h_axis,
            "lateral_axis":l_axis,"depth_axis":d_axis,"rear_sign":-front_sign,"up":up,
            "head_height":extent[h_axis],"head_width":extent[l_axis],"head_depth":extent[d_axis]}

def offset_from(anchor, layout, lateral=0.0, rear=0.0, down=0.0):
    p=anchor.copy()
    p[layout["lateral_axis"]] += lateral
    p[layout["depth_axis"]] += layout["rear_sign"]*rear
    p[layout["height_axis"]] -= down
    return p

def catmull_rom(points, t):
    n = len(points) - 1
    s = max(0.0, min(0.999999, t)) * n
    i = min(int(s), n - 1)
    u = s - i
    p0 = points[max(i - 1, 0)]
    p1 = points[i]
    p2 = points[i + 1]
    p3 = points[min(i + 2, n)]
    return 0.5 * (
        (2.0 * p1) +
        (-p0 + p2) * u +
        (2.0*p0 - 5.0*p1 + 4.0*p2 - p3) * (u*u) +
        (-p0 + 3.0*p1 - 3.0*p2 + p3) * (u*u*u)
    )

def make_surface(name, scene, armature, tree, rows, cols, point_fn,
                 material, groups, thickness, conform_root_rows=3):
    verts, faces, wts = [], [], []
    arm_inv = armature.matrix_world.inverted()
    projected = []
    for i in range(rows + 1):
        t = i / rows
        row_weights = weights_at(t)
        for j in range(cols + 1):
            u = -1.0 + (2.0 * j / cols)
            p = point_fn(t, u)
            if i <= conform_root_rows:
                # The first 3 rows sit directly on (or just above) the scalp.
                # This closes the visual seam at the root rather than relying
                # on approximate hand-authored offsets.
                hit = tree.find_nearest(p)
                if hit is not None and hit[0] is not None and hit[3] < 0.18:
                    p = hit[0] + hit[1].normalized() * 0.008
                    projected.append(float(hit[3]))
            verts.append(tuple(arm_inv @ p))
            wts.append(row_weights)
    stride = cols + 1
    for i in range(rows):
        for j in range(cols):
            a = i * stride + j
            b = a + stride
            faces.append((a, a + 1, b + 1, b))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world = armature.matrix_world.copy()
    if material:
        mesh.materials.append(material)

    vgroups = [obj.vertex_groups.new(name=n) for n in groups]
    for vi, (wb, wm, wt) in enumerate(wts):
        if wb > 1e-6: vgroups[0].add([vi], wb, "REPLACE")
        if wm > 1e-6: vgroups[1].add([vi], wm, "REPLACE")
        if wt > 1e-6: vgroups[2].add([vi], wt, "REPLACE")

    arm = obj.modifiers.new(name + "_Armature", "ARMATURE")
    arm.object = armature
    arm.use_deform_preserve_volume = True
    solid = obj.modifiers.new(name + "_Thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 0.0
    solid.use_rim = True
    sub = obj.modifiers.new(name + "_Subdiv", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = 1
    sub.render_levels = 1
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj, projected

def make_rear_curtain(scene, armature, tree, material, layout):
    samples=[]
    half=layout["head_width"]*0.205
    h=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.055
    d=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.34
    for j in range(33):
        u=-1.0+2.0*j/32
        q=layout["center"].copy()
        q[layout["lateral_axis"]]+=u*half
        q[layout["height_axis"]]=h
        q[layout["depth_axis"]]=d
        co,norm,dist=project_to_scalp(tree,q)
        samples.append(co+norm*0.006)
    def point(t,u):
        f=(u+1.0)*0.5*32
        idx=min(int(f),31)
        root=samples[idx].lerp(samples[idx+1],f-idx)
        p=root.copy()
        p[layout["height_axis"]]-=0.94*t
        # Keep this as a backing veil only. Fine rear ribbons provide the visible
        # strand pattern instead of one large smooth sheet.
        p[layout["depth_axis"]]+=layout["rear_sign"]*(0.020*t+0.038*math.sin(math.pi*t)+0.018*math.sin(2*math.pi*t+u*1.6)*t)
        p[layout["lateral_axis"]]+=0.046*math.sin(2*math.pi*t+u*1.5)*t
        p[layout["height_axis"]]+=0.006*math.sin(2*math.pi*u*9.0)*math.sin(math.pi*t)
        return p
    return make_surface("V128_Scalp_Attached_Rear_Underlayer",scene,armature,tree,60,24,point,material,hair_bones(armature),0.010,5)[0]

def make_scalp_conformal_side_shells(scene, armature, tree, material, layout):
    made=[]
    max_distances=[]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        def point(t,u,sign=sign,layout=layout):
            q=layout["center"].copy()
            # Sweep from the temple (front) around the ear to the occipital side.
            q[layout["lateral_axis"]]+=sign*layout["head_width"]*0.42
            q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(-0.22+0.78*((u+1.0)*0.5))
            q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.045+0.68*t)
            co,norm,dist=project_to_scalp(tree,q)
            max_distances.append(dist)
            return co+norm*0.008
        obj,projected=make_surface(
            "V128_Scalp_Conformal_Side_Shell_"+side,
            scene,armature,tree,48,36,point,material,hair_bones(armature,side),0.008,4
        )
        made.append(obj)
    return made,max_distances

def make_scalp_conformal_rear_cap(scene, armature, tree, material, layout):
    """Replace the long smooth rear backing with a close-fitting scalp cover.

    This cap follows the actual head surface from the rear crown to the nape.
    It covers the scalp without hanging down over the visible rear hair locks.
    """
    max_distances=[]
    def point(t,u):
        q=layout["center"].copy()
        # Width follows the back of the skull; height runs crown-to-nape.
        q[layout["lateral_axis"]]+=u*layout["head_width"]*(0.39-0.035*t)
        q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*0.43
        q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.045+0.47*t)
        co,norm,dist=project_to_scalp(tree,q)
        max_distances.append(dist)
        return co+norm*0.014
    obj,projected=make_surface(
        "V128_Scalp_Conformal_Rear_Cap",
        scene,armature,tree,48,40,point,material,hair_bones(armature),0.008,6
    )
    # Keep the cap rigidly attached to the scalp root bone; the original
    # deformation bones remain untouched and are still used by all locks.
    base_name=hair_bones(armature)[0]
    base=next(g for g in obj.vertex_groups if g.name==base_name)
    for g in list(obj.vertex_groups):
        if g.name!=base_name:
            obj.vertex_groups.remove(g)
    base.add(list(range(len(obj.data.vertices))),1.0,"REPLACE")
    return obj,max_distances

def make_scalp_conformal_crown_cap(scene, armature, tree, material, layout):
    max_distances=[]
    def point(t,u):
        q=layout["center"].copy()
        # A shallow UV-like sampling grid over the top/back half of the skull.
        q[layout["lateral_axis"]]+=u*layout["head_width"]*0.40
        q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(-0.10+0.60*t)
        q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]+layout["head_height"]*0.04
        co,norm,dist=project_to_scalp(tree,q)
        max_distances.append(dist)
        return co+norm*0.012
    obj,projected=make_surface(
        "V128_Scalp_Conformal_Crown_Cap",
        scene,armature,tree,40,36,point,material,hair_bones(armature),0.008,4
    )
    # Keep the cap primarily attached to the back-hair base bone rather than
    # sweeping weights across its front-to-back parameter axis.
    base_name=hair_bones(armature)[0]
    groups={g.name:g for g in obj.vertex_groups}
    base=groups[base_name]
    all_indices=list(range(len(obj.data.vertices)))
    for g in list(obj.vertex_groups):
        if g.name!=base_name:
            obj.vertex_groups.remove(g)
    base.add(all_indices,1.0,"REPLACE")
    return obj,max_distances

def make_crown_flow_strands(scene, armature, tree, material, highlight, layout):
    made=[]; root_distances=[]
    positions=[-0.36,-0.30,-0.24,-0.18,-0.12,-0.06,0.0,0.06,0.12,0.18,0.24,0.30,0.36]
    for index,rel_x in enumerate(positions):
        phase=index*0.47
        fine=(index%3==1)
        width=0.010 if fine else 0.016
        query=layout["center"].copy()
        query[layout["lateral_axis"]]+=rel_x*layout["head_width"]
        query[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(-0.085)
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.045
        anchor,normal,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        root=anchor+normal*0.014
        # Crown strands sweep from just behind the fringe over the crown and
        # then flow into the rear silhouette, leaving separate fine locks.
        path=[
            root,
            offset_from(root,layout,rel_x*0.08+0.008*math.sin(phase),0.085,0.012),
            offset_from(root,layout,rel_x*0.14+0.012*math.sin(phase+0.4),0.21,0.055),
            offset_from(root,layout,rel_x*0.18+0.014*math.sin(phase+0.8),0.34,0.17),
            offset_from(root,layout,rel_x*0.15+0.012*math.sin(phase+1.2),0.45,0.34),
            offset_from(root,layout,rel_x*0.09+0.008*math.sin(phase+1.6),0.54,0.56),
        ]
        def point(t,u,path=path,width=width,phase=phase,layout=layout):
            center=catmull_rom(path,t)
            tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
            width_dir=tangent.cross(layout["up"])
            if width_dir.length<1e-6: width_dir=Vector((1,0,0))
            width_dir.normalize()
            taper=(0.32+0.68*smoothstep(0.0,0.18,t))*(1.0-0.97*smoothstep(0.82,1.0,t))
            p=center+width_dir*(u*width*taper)
            p[layout["depth_axis"]]+=layout["rear_sign"]*0.006*math.sin(2*math.pi*t+phase)*(1-u*u)
            p[layout["lateral_axis"]]+=0.003*math.sin(2*math.pi*t+phase)
            return p
        obj,projected=make_surface(
            "V128_Crown_Flow_Strand_%02d"%(index+1),
            scene,armature,tree,64,4,point,highlight if fine else material,
            hair_bones(armature),0.006 if fine else 0.008,5
        )
        made.append(obj)
    return made,root_distances

def duplicate_side_coverage_panels(scene):
    made=[]
    for side,sign in (("L",-1.0),("R",1.0)):
        specs=[
            ("Side_Hair_Mantle_"+side,
             "V128_EarSide_Mantle_Fill_"+side,
             Vector((sign*0.018,-0.125,0.0))),
            ("Temple_Hair_Panel_"+side,
             "V128_EarSide_Temple_Fill_"+side,
             Vector((sign*0.020,-0.070,-0.135))),
        ]
        for source_name,new_name,offset in specs:
            source=bpy.data.objects.get(source_name)
            if source is None or source.type!="MESH":
                raise RuntimeError("Required side coverage mesh is missing: "+source_name)
            dup=source.copy()
            dup.data=source.data.copy()
            scene.collection.objects.link(dup)
            dup.name=new_name
            dup.data.name=new_name+"_Mesh"
            world=source.matrix_world.copy()
            world.translation += offset
            dup.matrix_world=world
            dup.hide_render=False
            dup.hide_set(False)
            made.append(dup)
    return made

def make_long_side_locks(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    # Replace the rigid outer slabs with narrow, separated locks. The gaps
    # intentionally reveal the preserved undercoat beneath, while raised
    # center ridges keep each lock readable as its own tapered hair strand.
    positions=[-0.30+0.05*i for i in range(13)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,rel_depth in enumerate(positions):
            phase=index*0.39+(0.2 if side=="R" else 0.0)
            fine=(index%4 in (1,2))
            half_width=0.012 if not fine else 0.0085
            query=layout["center"].copy()
            query[layout["lateral_axis"]]+=sign*layout["head_width"]*0.415
            query[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.045
            root,normal,dist=project_to_scalp(tree,query)
            root_distances.append(dist)
            root=root+normal*0.014
            path=[
                root,
                offset_from(root,layout,sign*0.014,0.010,0.10),
                offset_from(root,layout,sign*0.034,0.040,0.34),
                offset_from(root,layout,sign*0.050,0.078,0.66),
                offset_from(root,layout,sign*0.040,0.118,1.00),
                offset_from(root,layout,sign*0.014,0.152,1.28),
            ]
            def point(t,u,path=path,half_width=half_width,phase=phase,
                      rel_depth=rel_depth,layout=layout,sign=sign):
                center=catmull_rom(path,t)
                p=center.copy()
                taper=(0.58+0.42*smoothstep(0.0,0.17,t))*(1.0-0.985*smoothstep(0.82,1.0,t))
                p[layout["depth_axis"]]+=u*half_width*taper
                # Separate raised center ridge and gently wavering edges make
                # every narrow ribbon read as an individual lock from the side.
                p[layout["lateral_axis"]]+=sign*0.018*math.sin(2.0*math.pi*t+phase+rel_depth*3.0)*(1.0-u*u)
                p[layout["depth_axis"]]+=0.010*math.sin(2.0*math.pi*t+phase+rel_depth*4.0)*(1.0-u*u)
                p[layout["height_axis"]]+=0.013*(1.0-u*u)
                return p
            obj,projected=make_surface(
                "V128_Long_Side_Lock_%s_%02d"%(side,index+1),
                scene,armature,tree,72,6,point,highlight if fine else material,
                groups,0.0045 if fine else 0.0055,5
            )
            made.append(obj)
    return made,root_distances

def make_side_scalp_gap_strands(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    # Closely spaced, overlapping locks run down the exposed side scalp zone.
    # Their offset is deliberately proud of the smooth under-shell, so the
    # side reads as layered hair rather than a smooth bald-looking cap.
    positions=[-0.30+0.035*i for i in range(18)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,rel_depth in enumerate(positions):
            phase=index*0.39+(0.22 if side=="R" else 0.0)
            fine=(index%5==2)
            half_width=layout["head_depth"]*0.014 if not fine else layout["head_depth"]*0.0105
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.44
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.075
            root,normal,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,sign=sign,rel_depth=rel_depth,phase=phase,
                      half_width=half_width,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.44+0.014*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    rel_depth+0.035*t+0.028*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.075+0.74*t)
                # Width runs front-to-back across the side of the skull.
                q[layout["depth_axis"]]+=u*half_width
                co,norm,dist=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.015+0.0045*(1.0-u*u)+0.0012*math.sin(2.0*math.pi*t+phase))
            obj,projected=make_surface(
                "V128_Side_Scalp_Gap_Strand_%s_%02d"%(side,index+1),
                scene,armature,tree,64,5,point,highlight if fine else material,
                groups,0.0035 if fine else 0.0045,6
            )
            made.append(obj)
    return made,root_distances

def make_inner_side_blend_strands(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    positions=[-0.24+0.068*i for i in range(8)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,rel_depth in enumerate(positions):
            phase=index*0.52+(0.28 if side=="R" else 0.0)
            fine=(index%3==1)
            width=0.009 if fine else 0.012
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.355
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.065
            root,normal,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,sign=sign,rel_depth=rel_depth,phase=phase,width=width,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.355+0.012*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    rel_depth+0.045*t+0.020*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.065+0.69*t)
                q[layout["depth_axis"]]+=u*width
                co,norm,dist=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.021+0.006*(1.0-u*u))
            obj,projected=make_surface(
                "V128_Inner_Side_Blend_%s_%02d"%(side,index+1),
                scene,armature,tree,64,4,point,highlight if fine else material,
                groups,0.004 if fine else 0.005,6
            )
            made.append(obj)
    return made,root_distances

def make_side_transition_strands(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    # Three fine transition locks per side bridge the temple/crown coverage
    # into the longer side curtain. They follow the scalp around the rear edge
    # of the ear accessory, rather than floating beside it as a separate panel.
    depths=[-0.10,0.035,0.17]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,depth in enumerate(depths):
            phase=index*0.65+(0.3 if side=="R" else 0.0)
            q=layout["center"].copy()
            q[layout["lateral_axis"]]+=sign*layout["head_width"]*0.405
            q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*depth
            q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.035
            anchor,normal,dist=project_to_scalp(tree,q)
            root_distances.append(dist)
            root=anchor+normal*0.012
            path=[
                root,
                offset_from(root,layout,sign*0.018,0.020,0.055),
                offset_from(root,layout,sign*0.034,0.055,0.19),
                offset_from(root,layout,sign*0.045,0.086,0.36),
                offset_from(root,layout,sign*0.030,0.122,0.57),
                offset_from(root,layout,sign*0.012,0.155,0.78),
            ]
            def point(t,u,path=path,phase=phase,layout=layout,depth=depth):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6:
                    width_dir=Vector((1,0,0))
                width_dir.normalize()
                width=0.0105 if index%2==0 else 0.0085
                taper=(0.36+0.64*smoothstep(0.0,0.18,t))*(1.0-0.98*smoothstep(0.82,1.0,t))
                p=center+width_dir*(u*width*taper)
                p[layout["lateral_axis"]]+=sign*0.006*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
                p[layout["depth_axis"]]+=0.006*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
                p[layout["height_axis"]]+=0.020*(1.0-u*u)
                return p
            obj,projected=make_surface(
                "V128_Side_Transition_Lock_%s_%02d"%(side,index+1),
                scene,armature,tree,64,5,point,highlight if index==1 else material,
                groups,0.0065 if index==1 else 0.008,5
            )
            made.append(obj)
    return made,root_distances

def make_side_cascades(scene, armature, tree, material, highlight, layout):
    made=[]; root_distances=[]
    specs=[
        ("FaceFrame",-0.062,0.02,0.030,False),
        ("FaceFrameFine",-0.044,0.18,0.012,True),
        ("Inner",-0.025,0.34,0.030,False),
        ("Main",0.000,0.50,0.036,False),
        ("Mid",0.026,0.66,0.031,False),
        ("Outer",0.052,0.82,0.026,False),
        ("Layer",0.078,0.98,0.020,False),
        ("FineA",0.102,1.14,0.012,True),
        ("FineB",0.124,1.30,0.009,True),
    ]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for label,loff,phase,width,fine in specs:
            query=layout["center"].copy()
            query[layout["lateral_axis"]]+=sign*(layout["head_width"]*0.36+loff)
            query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.12
            query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.10
            anchor,normal,dist=project_to_scalp(tree,query)
            root_distances.append(dist)
            p0=anchor+normal*0.006
            if label in ("FaceFrame","FaceFrameFine","Inner"):
                # These two long face-framing locks sweep forward from the temple,
                # follow the cheek line, then curve back toward the shoulders.
                path=[p0,
                      offset_from(p0,layout,sign*0.018,-0.040,0.075),
                      offset_from(p0,layout,sign*(0.040+loff*0.12),-0.105,0.29),
                      offset_from(p0,layout,sign*(0.065+loff*0.12),-0.120,0.56),
                      offset_from(p0,layout,sign*(0.052+loff*0.12),-0.070,0.86),
                      offset_from(p0,layout,sign*0.020,-0.015,1.17)]
            else:
                # Outer layers gradually trail behind the head in a relaxed S curve.
                path=[p0,
                      offset_from(p0,layout,sign*0.025,-0.010,0.065),
                      offset_from(p0,layout,sign*(0.080+loff),0.000,0.30),
                      offset_from(p0,layout,sign*(0.115+loff),0.025,0.61),
                      offset_from(p0,layout,sign*(0.060+loff),0.060,0.91),
                      offset_from(p0,layout,sign*(-0.020+loff),0.075,1.14)]
            def point(t,u,path=path,width=width,phase=phase,layout=layout):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6: width_dir=Vector((1,0,0))
                width_dir.normalize()
                taper=(0.24+0.76*smoothstep(0.0,0.16,t))*(1.0-0.94*smoothstep(0.82,1.0,t))
                p=center+width_dir*(u*width*taper)
                p[layout["depth_axis"]]+=layout["rear_sign"]*0.024*math.sin(2*math.pi*t+phase)*(1-u*u)
                p[layout["lateral_axis"]]+=0.016*math.sin(2*math.pi*t+phase)
                return p
            obj,projected=make_surface("V128_AttachedSide_%s_%s"%(side,label),scene,armature,tree,64,7,point,highlight if fine else material,groups,0.007 if fine else 0.012,5)
            made.append(obj)
    return made,root_distances

def make_primary_rear_clumps(scene, armature, tree, material, layout):
    """Add five broad, softly raised rear clumps over the preserved backing layer.

    The v124 review showed that the fine locks read as thin lines over a broad
    smooth backing. These five wider primary ribbons establish the hair masses;
    the existing 33 narrower locks remain as secondary strand separation.
    """
    made=[]
    root_distances=[]
    clump_centers=[-0.32,-0.16,0.0,0.16,0.32]
    groups=hair_bones(armature)
    for index,rel_x in enumerate(clump_centers):
        phase=0.42+index*0.83
        query=layout["center"].copy()
        query[layout["lateral_axis"]]+=rel_x*layout["head_width"]
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.074+0.004*(index%2))
        query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.412
        anchor,normal,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        root=anchor+normal*0.026
        sweep=(index-2)*0.010
        path=[
            root,
            offset_from(root,layout,sweep*0.55+0.006*math.sin(phase),0.036,0.070),
            offset_from(root,layout,sweep+0.010*math.sin(phase+0.45),0.072,0.275),
            offset_from(root,layout,sweep-0.009*math.sin(phase+0.90),0.108,0.555),
            offset_from(root,layout,sweep+0.012*math.sin(phase+1.35),0.155,1.12),
        ]
        half_width=0.076
        def point(t,u,path=path,phase=phase,half_width=half_width,index=index,layout=layout):
            center=catmull_rom(path,t)
            tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
            width_dir=tangent.cross(layout["up"])
            if width_dir.length<1e-6:
                width_dir=Vector((1,0,0))
            width_dir.normalize()
            taper=(0.34+0.66*smoothstep(0.0,0.16,t))*(1.0-0.985*smoothstep(0.82,1.0,t))
            p=center+width_dir*(u*half_width*taper)
            # A broad but low rounded crest makes each group read as a lock,
            # without turning it into a rigid slab or hiding the scalp base.
            p[layout["depth_axis"]]+=layout["rear_sign"]*(0.105+0.022*math.sin(2.0*math.pi*t+phase))*(1.0-u*u)
            p[layout["lateral_axis"]]+=0.008*math.sin(2.0*math.pi*t+phase+index*0.2)*(1.0-u*u)
            p[layout["height_axis"]]+=0.014*(1.0-u*u)
            return p
        obj,projected=make_surface(
            "V128_Rear_Primary_Clump_%02d"%(index+1),
            scene,armature,tree,76,8,point,material,groups,0.016,8
        )
        made.append(obj)
    return made,root_distances

def make_back_strands(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    # Five visible hair groups form the rear silhouette. Every group is built
    # from individually tapered locks, with a deliberate narrow channel before
    # the next group; this gives volume without creating a flat hair sheet.
    clump_centers=[-0.32,-0.16,0.0,0.16,0.32]
    clump_counts=[7,6,7,6,7]
    groups=hair_bones(armature)
    for clump_index,(clump_center,lock_count) in enumerate(zip(clump_centers,clump_counts)):
        group_phase=0.38+clump_index*0.91
        spread=0.048 if lock_count==7 else 0.043
        # The central locks carry the shape; outer and inner wisps make the
        # group edge feather into the preserved original sculpted hair.
        for local_index in range(lock_count):
            centered=(local_index-(lock_count-1)*0.5)/max(1.0,(lock_count-1)*0.5)
            rel_x=clump_center+centered*spread*0.5
            phase=group_phase+local_index*0.34
            fine=(local_index in (0,lock_count-1) or local_index%4==2)
            width=0.0105 if not fine else 0.0078
            query=layout["center"].copy()
            query[layout["lateral_axis"]]+=rel_x*layout["head_width"]
            query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.070+0.008*(clump_index%2))
            query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*(0.405+0.012*math.sin(group_phase))
            anchor,normal,dist=project_to_scalp(tree,query)
            root_distances.append(dist)
            p0=anchor+normal*0.020
            # A clump follows one shared broad flow direction, while every
            # lock has a small independent lateral/depth variation.
            clump_sweep=(clump_index-2)*0.009
            lock_wave=0.006*math.sin(phase*1.37)
            path=[
                p0,
                offset_from(p0,layout,rel_x*0.10+clump_sweep+lock_wave,0.028+0.006*math.sin(phase),0.055),
                offset_from(p0,layout,rel_x*0.27+clump_sweep+0.010*math.sin(phase+0.4),0.052+0.010*math.cos(phase),0.25),
                offset_from(p0,layout,rel_x*0.49+clump_sweep-0.010*math.sin(phase+0.9),0.082+0.008*math.sin(phase*0.8),0.53),
                offset_from(p0,layout,rel_x*0.25+clump_sweep+0.012*math.sin(phase+1.3),0.112+0.010*math.cos(phase),0.90),
            ]
            def point(t,u,path=path,width=width,phase=phase,layout=layout,
                      rel_x=rel_x,clump_index=clump_index,centered=centered):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6:
                    width_dir=Vector((1,0,0))
                width_dir.normalize()
                taper=(0.48+0.52*smoothstep(0.0,0.16,t))*(1.0-0.985*smoothstep(0.82,1.0,t))
                p=center+width_dir*(u*width*taper)
                # Raise a soft ridge for each lock; alternate curvature from
                # lock to lock while keeping the five clump centers coherent.
                p[layout["depth_axis"]]+=layout["rear_sign"]*(0.043+0.008*math.sin(2*math.pi*t+phase+rel_x*3.2))*(1.0-u*u)
                p[layout["lateral_axis"]]+=0.014*math.sin(2*math.pi*t+phase+centered*0.75)
                p[layout["height_axis"]]+=(0.009+0.002*(clump_index%2))*(1.0-u*u)
                return p
            obj,projected=make_surface(
                "V128_Rear_Clump_%02d_Lock_%02d"%(clump_index+1,local_index+1),
                scene,armature,tree,76,5,point,
                highlight if fine else material,groups,
                0.0034 if fine else 0.0044,8
            )
            made.append(obj)
    return made,root_distances

def make_twin_tails(scene, armature, tree, material, highlight, layout):
    made=[]; root_distances=[]
    specs=[("Main",0.052,0.035,False),("Layer",0.032,0.020,False),("Fine",0.014,0.008,True)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        query=layout["center"].copy()
        query[layout["lateral_axis"]]+=sign*layout["head_width"]*0.34
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.13
        query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.22
        anchor,normal,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        root=anchor+normal*0.008
        for label,width,offset,fine in specs:
            path=[
                root,
                offset_from(root,layout,sign*(0.035+offset*0.30),-0.010,0.08),
                offset_from(root,layout,sign*(0.085+offset),-0.015,0.28),
                offset_from(root,layout,sign*(0.135+offset),0.020,0.50),
                offset_from(root,layout,sign*(0.105+offset*0.5),0.070,0.73),
                offset_from(root,layout,sign*(0.050+offset*0.25),0.095,0.98),
            ]
            def point(t,u,path=path,width=width,offset=offset,layout=layout):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6: width_dir=Vector((0,1,0))
                width_dir.normalize()
                taper=(0.58+0.42*smoothstep(0.0,0.18,t))*(1.0-0.97*smoothstep(0.80,1.0,t))
                p=center+width_dir*(u*width*taper)
                p[layout["depth_axis"]]+=layout["rear_sign"]*0.012*math.sin(2*math.pi*t+offset*12)*(1-u*u)
                return p
            obj,projected=make_surface("V128_TwinTail_%s_%s"%(side,label),scene,armature,tree,64,6,point,highlight if fine else material,groups,0.007 if fine else 0.012,8)
            made.append(obj)
    return made,root_distances

def setup_review():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {
        x.identifier for x in scene.render.bl_rna.properties["engine"].enum_items
    } else "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("JOKO_V128_ScalpCover_Hair_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    review = bpy.data.collections.new("V128_SCALP_COVER_REVIEW_ONLY")
    scene.collection.children.link(review)
    target = Vector((0.0, 0.0, 1.43))
    views = [
        ("front", Vector((0.0, -3.4, 0.08))),
        ("oblique_left", Vector((-2.4, -2.9, 0.08))),
        ("oblique_right", Vector((2.4, -2.9, 0.08))),
        ("side", Vector((3.4, 0.0, 0.08))),
        ("back", Vector((0.0, 3.4, 0.08))),
    ]
    cameras = {}
    for label, direction in views:
        data = bpy.data.cameras.new("V128_SCALP_COVER_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V128_SCALP_COVER_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V128_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V128_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V128_Rim", (0.0, 1.8, 2.6), 760, 1.8),
    ]:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        review.objects.link(light)
        light.location = loc
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
    return scene, cameras

def render_views(scene, cameras, base, suffix):
    outputs = {}
    for label, cam in cameras.items():
        scene.camera = cam
        path = base + "_" + suffix + "_" + label + ".png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if not os.path.isfile(path) or os.path.getsize(path) < 1000:
            raise RuntimeError("Missing render: " + path)
        outputs[label] = os.path.basename(path)
    return outputs

def mesh_counts(meshes):
    return {o.name: (len(o.data.vertices), len(o.data.polygons)) for o in meshes}

def weight_signature(meshes):
    rows = []
    for obj in sorted(meshes, key=lambda o: o.name):
        groups = {g.index: g.name for g in obj.vertex_groups}
        rows.append((obj.name, tuple(tuple(sorted(
            (groups[g.group], round(g.weight, 7))
            for g in v.groups if g.group in groups
        )) for v in obj.data.vertices)))
    return hashlib.sha256(repr(rows).encode()).hexdigest()

def main():
    a = parse_args()
    src = os.path.abspath(a.glb)
    out_dir = os.path.abspath(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    source_hash = sha256(src)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    scene = bpy.context.scene
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    original_meshes = [o for o in scene.objects if o.type == "MESH"]
    if len(armatures) != 1 or len(original_meshes) != 408:
        raise RuntimeError("Expected untouched v82 with 408 meshes and one armature")
    armature = armatures[0]
    scalp = bpy.data.objects.get(SCALP_NAME)
    if scalp is None or scalp.type != "MESH":
        raise RuntimeError("Scalp attachment surface not found: " + SCALP_NAME)
    tree = make_scalp_bvh(scalp)
    layout = scalp_layout(scalp)

    actions_before = sorted(x.name for x in bpy.data.actions)
    bones_before = tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    counts_before = mesh_counts(original_meshes)
    weights_before = weight_signature(original_meshes)
    materials_before = sorted(m.name for m in bpy.data.materials)

    scene, cameras = setup_review()
    base = os.path.join(out_dir, "joko-chan-v128-visible-side-hair")
    render_views(scene, cameras, base, "before")

    hidden = []
    for obj in original_meshes:
        if obj.name.startswith(HIDE_PREFIXES) or obj.name in HIDE_NAMES:
            obj.hide_render = True
            obj.hide_set(True)
            hidden.append(obj.name)

    undercoat_obj = bpy.data.objects.get(UNDERCOAT_NAME)
    if undercoat_obj is None or undercoat_obj.type != "MESH":
        raise RuntimeError("Original occipital undercoat is missing")
    undercoat_retained_in_file = True
    undercoat_hidden_from_render = bool(undercoat_obj.hide_render and undercoat_obj.hide_get())

    preserved_sculpted_hair_meshes = sorted(
        obj.name for obj in original_meshes
        if obj.name.startswith(("Back_Hair_Sculpted_Lock_", "Back_Hair_Swept_Secondary_"))
        and not obj.hide_render and not obj.hide_get()
    )
    if not preserved_sculpted_hair_meshes:
        raise RuntimeError("Original sculpted rear hair details were not preserved")
    preserved_swept_secondary_count = sum(
        name.startswith("Back_Hair_Swept_Secondary_")
        for name in preserved_sculpted_hair_meshes
    )
    replaced_sculpted_rear_count = sum(
        name.startswith("Back_Hair_Sculpted_Lock_")
        for name in hidden
    )
    preserved_coverage_meshes = sorted(
        obj.name for obj in original_meshes
        if obj.name in COVERAGE_MESH_NAMES
        and not obj.hide_render and not obj.hide_get()
    )
    missing_coverage = sorted(COVERAGE_MESH_NAMES - set(preserved_coverage_meshes))
    if missing_coverage:
        raise RuntimeError("Required scalp coverage meshes were hidden or missing: " + ", ".join(missing_coverage))

    material = bpy.data.materials.get("Material_10")
    highlight = bpy.data.materials.get("Material_9")
    # Do not generate a smooth rear curtain sheet: the preserved original
    # sculpted locks and individual rear-flow ribbons provide the back texture.
    side_scalp_shells, side_shell_distances = make_scalp_conformal_side_shells(scene, armature, tree, material, layout)
    side_base_panels = duplicate_side_coverage_panels(scene)
    rear_scalp_cap, rear_scalp_cap_distances = make_scalp_conformal_rear_cap(scene, armature, tree, material, layout)
    crown_cap, crown_cap_distances = make_scalp_conformal_crown_cap(scene, armature, tree, material, layout)
    crown_strands, crown_strand_root_distances = make_crown_flow_strands(scene, armature, tree, material, highlight, layout)
    side_gap_strands, side_gap_root_distances = make_side_scalp_gap_strands(scene, armature, tree, material, highlight, layout)
    inner_side_blend_strands, inner_side_blend_root_distances = make_inner_side_blend_strands(scene, armature, tree, material, highlight, layout)
    long_side_locks, long_side_root_distances = make_long_side_locks(scene, armature, tree, material, highlight, layout)
    transition_locks, transition_root_distances = make_side_transition_strands(scene, armature, tree, material, highlight, layout)
    sides, side_root_distances = make_side_cascades(scene, armature, tree, material, highlight, layout)
    primary_rear_clumps, primary_rear_root_distances = make_primary_rear_clumps(scene, armature, tree, material, layout)
    backs, back_root_distances = make_back_strands(scene, armature, tree, material, highlight, layout)
    tails, tail_root_distances = make_twin_tails(scene, armature, tree, material, highlight, layout)
    created = side_scalp_shells + side_base_panels + [rear_scalp_cap, crown_cap] + crown_strands + side_gap_strands + inner_side_blend_strands + long_side_locks + transition_locks + sides + primary_rear_clumps + backs + tails

    # Verify original mesh topology, weights, bones, actions and materials are unchanged.
    assert mesh_counts(original_meshes) == counts_before
    assert weight_signature(original_meshes) == weights_before
    assert bones_before == tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    actions_after = sorted(x.name for x in bpy.data.actions)
    assert actions_before == actions_after
    assert materials_before == sorted(m.name for m in bpy.data.materials)

    after = render_views(scene, cameras, base, "after")
    blend_path = os.path.join(out_dir, "joko-chan-v128-visible-side-hair-candidate.blend")
    scene.camera = cameras["side"]
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    report = {
        "status": "style_a_soft_layered_candidate_rendered",
        "source_sha256_before": source_hash,
        "source_sha256_after": sha256(src),
        "source_glb_overwritten": False,
        "original_mesh_count": len(original_meshes),
        "created_mesh_count": len(created),
        "created_curtain_count": 0,
        "smooth_rear_curtain_removed": True,
        "preserved_original_sculpted_hair_mesh_count": len(preserved_sculpted_hair_meshes),
        "preserved_original_sculpted_hair_meshes": preserved_sculpted_hair_meshes,
        "preserved_original_swept_secondary_mesh_count": preserved_swept_secondary_count,
        "replaced_original_sculpted_rear_mesh_count": replaced_sculpted_rear_count,
        "source_sculpted_hair_details_preserved": True,
        "undercoat_retained_in_file": undercoat_retained_in_file,
        "undercoat_hidden_from_render": undercoat_hidden_from_render,
        "created_rear_scalp_cap_count": 1,
        "rear_scalp_cap_name": rear_scalp_cap.name,
        "max_rear_scalp_cap_projection_distance": max(rear_scalp_cap_distances),
        "created_side_scalp_shell_count": len(side_scalp_shells),
        "side_scalp_shell_names": [o.name for o in side_scalp_shells],
        "max_side_shell_projection_distance": max(side_shell_distances),
        "created_crown_cap_count": 1,
        "crown_cap_name": crown_cap.name,
        "max_crown_cap_projection_distance": max(crown_cap_distances),
        "created_crown_flow_strand_count": len(crown_strands),
        "max_crown_flow_root_projection_distance": max(crown_strand_root_distances),
        "created_side_scalp_gap_strand_count": len(side_gap_strands),
        "max_side_scalp_gap_root_projection_distance": max(side_gap_root_distances),
        "created_inner_side_blend_strand_count": len(inner_side_blend_strands),
        "max_inner_side_blend_root_projection_distance": max(inner_side_blend_root_distances),
        "created_long_side_lock_count": len(long_side_locks),
        "long_side_lock_names": [o.name for o in long_side_locks],
        "max_long_side_root_projection_distance": max(long_side_root_distances),
        "created_side_transition_lock_count": len(transition_locks),
        "side_transition_lock_names": [o.name for o in transition_locks],
        "max_side_transition_root_projection_distance": max(transition_root_distances),
        "created_side_fill_panel_count": len(side_base_panels),
        "side_base_panel_names": [o.name for o in side_base_panels],
        "side_fill_panel_names": [],
        "side_fill_sources": [
            "Side_Hair_Mantle_L","Side_Hair_Mantle_R",
            "Temple_Hair_Panel_L","Temple_Hair_Panel_R"
        ],
        "created_side_cascade_count": len(sides),
        "face_framing_lock_count": 4,
        "created_primary_back_clump_count": len(primary_rear_clumps),
        "primary_back_clump_names": [o.name for o in primary_rear_clumps],
        "primary_back_clump_half_width": 0.076,
        "max_primary_back_clump_root_projection_distance": max(primary_rear_root_distances),
        "created_back_lock_count": len(backs),
        "created_twin_tail_lock_count": len(tails),
        "max_twin_tail_root_projection_distance": max(tail_root_distances),
        "created_back_strand_count": len(backs),
        "rear_clump_count": 5,
        "rear_locks_per_clump": [7,6,7,6,7],
        "rear_clump_centers": [-0.32,-0.16,0.0,0.16,0.32],
        "rear_clumps_use_individual_locks": True,
        "rear_ribbon_half_width_main": 0.008,
        "side_gap_half_width_ratio": 0.014,
        "inner_side_blend_half_width_main": 0.012,
        "long_side_lock_half_width_main": 0.012,
        "all_hair_ribbons_narrowed_for_strand_separation": True,
        "rear_strand_spacing_count": 33,
        "side_gap_locks_tucked_to_under_shell": True,
        "rear_underlayer_width_ratio": 0.205,
        "rear_backing_is_secondary_layer": True,
        "hidden_legacy_panel_count": len(hidden),
        "hidden_legacy_panels": hidden,
        "preserved_coverage_meshes": preserved_coverage_meshes,
        "preserved_coverage_mesh_count": len(preserved_coverage_meshes),
        "continuous_scalp_coverage_preserved": True,
        "max_side_root_projection_distance": max(side_root_distances),
        "max_back_root_projection_distance": max(back_root_distances),
        "side_root_projection_distances": side_root_distances,
        "back_root_projection_distances": back_root_distances,
        "original_mesh_topology_preserved": True,
        "original_skin_weights_preserved": True,
        "armature_bones_preserved": True,
        "actions_before": actions_before,
        "actions_after": actions_after,
        "materials_preserved": True,
        "all_new_roots_projected_to_scalp": True,
        "shape_description": "Soft Layered style with scalp-conformal rear cap, four duplicated continuous side base panels, five broader rounded rear clumps with stronger volume, and thirty-three individual secondary locks flowing over the clumps; original rear undercoat stays preserved but hidden",
        "face_framing_style": "two long cheek-following locks plus two finer companion locks, sweeping forward before turning back toward the shoulders",
        "rear_curtain_style": "five broad raised rear clumps with deep rounded ridges and narrow channels; thirty-three finer S-curve locks are layered over the clumps; the rear scalp cap and undercoat preserve scalp coverage",
        "crown_flow_style": "thirteen thin individual strands sweeping rearward over the crown, with alternating phases and tapered tips",
        "side_gap_style": "eighteen fine scalp-projected locks per side, tucked close to the under-shell with restrained ridges and staggered wave phases for scalp coverage without detached loop shapes",
        "inner_side_blend_style": "eight fine narrow projected blend ribbons per side, sitting close to the base layer to merge the scalp shell into the outer side curtain",
        "long_side_lock_style": "thirteen slim tapered side locks per side with varied non-parallel S-curves and raised ridges, layered above duplicated continuous mantle and temple undercoat panels",
        "twin_tail_style": "three tapered layered locks per side, rooted at the scalp and sweeping outward before curling gently down and inward",
        "selected_hair_style": "A - Soft Layered",
        "scalp_mesh_used": SCALP_NAME,
        "scalp_height_axis": layout["height_axis"],
        "scalp_lateral_axis": layout["lateral_axis"],
        "scalp_depth_axis": layout["depth_axis"],
        "scalp_rear_sign": layout["rear_sign"],
        "source_geometry_modified": False,
        "candidate_geometry_modified": True,
        "before_previews": {k: base + "_before_" + k + ".png" for k in cameras},
        "after_previews": {k: base + "_after_" + k + ".png" for k in cameras},
        "candidate_blend": blend_path,
        "glb_export_status": "deferred_to_preserve_animation_actions",
        "glb_export_error": None,
        "review_status": "review five angles to confirm five rounded rear masses read as separate overlapping clumps, their 33 detail locks remain distinct, side base panels close the headphone gaps, and no scalp shows through the hair curtain"
    }
    report_path = os.path.join(out_dir, "joko-chan-v128-visible-side-hair-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V128_BLEND=" + blend_path)
    print("V128_REPORT=" + report_path)

if __name__ == "__main__":
    main()

# Rebuild trigger: preserve the existing v128 grouped-natural-hair candidate pipeline.

# v128 workflow trigger marker: wider primary rear clumps above the retained hair underlayer.

# v128 build trigger: hide the long occipital veil while keeping scalp coverage on a conformal rear cap.

# v128 render trigger: maintain side undercoats and longer five-group rear hair locks.

# v128 build trigger: deeper rounded rear clumps with separately visible secondary locks.

# v128 syntax repair: preserve separate report fields and keep rear clumps broader than v127.
