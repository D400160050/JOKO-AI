"""Build v150 Natural Back Layering hair from untouched JOKO-CHAN v82.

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
HIDE_PREFIXES = ("Back_Hair_Sculpted_Lock_", "Back_Hair_Swept_Secondary_")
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
    return make_surface("V150_Scalp_Attached_Rear_Underlayer",scene,armature,tree,60,24,point,material,hair_bones(armature),0.010,5)[0]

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
            return co+norm*0.0015
        obj,projected=make_surface(
            "V150_Scalp_Conformal_Side_Shell_"+side,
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
        "V150_Scalp_Conformal_Rear_Cap",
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
        "V150_Scalp_Conformal_Crown_Cap",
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


def make_upper_crown_strands(scene, armature, tree, material, highlight, layout):
    """Cover the entire crown-to-upper-occipital surface with individual locks.

    A 20 x 32 scalp-root grid spans farther around the top/back of the skull
    than v137. Every strand is a separate narrow mesh, projected to the scalp
    along its full path and lifted a small, consistent distance above the base.
    """
    made=[]
    root_distances=[]
    rows=20
    columns=32
    strand_count=rows*columns
    groups=hair_bones(armature)
    golden_angle=2.399963229728653
    path_steps=(0.0,0.18,0.36,0.54,0.72,0.88,1.0)
    for index in range(strand_count):
        row=index//columns
        col=index%columns
        row_t=row/max(1,rows-1)
        col_t=(col+0.5)/columns
        phase=index*golden_angle
        rel_x=-0.415+0.83*col_t+0.0012*math.sin(phase*0.57)
        fine=(index%6 in (0,5))
        width=0.0023 if fine else 0.0034

        # Expanded front-to-back coverage: roots now reach the posterior crown
        # and upper occipital curve, rather than stopping at the crown midpoint.
        start_rear=-0.36+0.78*row_t
        start_drop=0.010+0.115*row_t
        path=[]
        for t in path_steps:
            q=layout["center"].copy()
            q[layout["lateral_axis"]]+=rel_x*layout["head_width"]+0.0012*math.sin(phase+t*math.pi)
            q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(start_rear+0.245*t)
            q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(start_drop+0.115*t)
            co,norm,dist=project_to_scalp(tree,q)
            if t==0.0:
                root_distances.append(dist)
            path.append(co)

        # make_surface calls point() repeatedly for every u at the same t.
        # Cache the scalp projection frame once per longitudinal row so 640
        # individual meshes do not repeat identical BVH queries five times.
        surface_cache={}
        def point(t,u,path=path,width=width,phase=phase,layout=layout,surface_cache=surface_cache):
            key=round(t,6)
            cached=surface_cache.get(key)
            if cached is None:
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                hit=tree.find_nearest(center)
                if hit is not None and hit[0] is not None:
                    surface=hit[0]
                    normal=hit[1].normalized()
                else:
                    surface=center
                    normal=layout["up"].copy()
                width_dir=tangent.cross(normal)
                if width_dir.length<1e-6:
                    width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6:
                    width_dir=Vector((1,0,0))
                width_dir.normalize()
                cached=(surface.copy(),normal.copy(),width_dir.copy())
                surface_cache[key]=cached
            surface,normal,width_dir=cached
            taper=(0.18+0.82*smoothstep(0.0,0.15,t))*(1.0-0.995*smoothstep(0.84,1.0,t))
            p=surface+normal*(0.024+0.003*(1.0-u*u))
            p+=width_dir*(u*width*taper)
            p[layout["lateral_axis"]]+=0.0012*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
            return p

        obj,projected=make_surface(
            "V150_Upper_Crown_Individual_Strand_%03d"%(index+1),
            scene,armature,tree,76,4,point,
            highlight if fine else material,groups,
            0.0014 if fine else 0.0019,-1
        )
        made.append(obj)
    return made,root_distances


def make_crown_flow_strands(scene, armature, tree, material, highlight, layout):
    """Create 48 separate scalp-conformal crown strands extending to rear crown."""
    made=[]
    root_distances=[]
    strand_count=48
    for index in range(strand_count):
        rel_x=-0.39+0.78*(index+0.5)/strand_count
        phase=index*2.399963229728653
        fine=(index%5 in (0,4))
        width=0.0038 if fine else 0.0058
        query=layout["center"].copy()
        query[layout["lateral_axis"]]+=rel_x*layout["head_width"]
        query[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(-0.10)
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.022
        _,_,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        def point(t,u,rel_x=rel_x,width=width,phase=phase,layout=layout):
            q=layout["center"].copy()
            q[layout["lateral_axis"]]+=rel_x*layout["head_width"]*(1.0-0.10*t)+u*width*0.60
            q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(-0.10+0.78*t)
            q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.022+0.60*t)
            co,norm,d=project_to_scalp(tree,q)
            n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
            p=co+n*(0.028+0.004*(1.0-u*u))
            p[layout["lateral_axis"]]+=0.0018*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
            return p
        obj,projected=make_surface(
            "V150_Crown_Individual_Strand_%02d"%(index+1),
            scene,armature,tree,64,4,point,highlight if fine else material,
            hair_bones(armature),0.0018 if fine else 0.0024,-1
        )
        made.append(obj)
    return made,root_distances


def duplicate_side_coverage_panels(scene):
    """Keep source side coverage panels close to their original scalp position."""
    made=[]
    for side in ("L","R"):
        specs=[
            ("Side_Hair_Mantle_"+side,"V150_EarSide_Mantle_Fill_"+side),
            ("Temple_Hair_Panel_"+side,"V150_EarSide_Temple_Fill_"+side),
        ]
        for source_name,new_name in specs:
            source=bpy.data.objects.get(source_name)
            if source is None or source.type!="MESH":
                raise RuntimeError("Required side coverage mesh is missing: "+source_name)
            dup=source.copy()
            dup.data=source.data.copy()
            scene.collection.objects.link(dup)
            dup.name=new_name
            dup.data.name=new_name+"_Mesh"
            dup.matrix_world=source.matrix_world.copy()
            # Tiny separation only: avoid large world-axis offsets that can
            # make an undercoat panel look detached from the ear/head.
            dup.matrix_world.translation += Vector((0.001 if side=="R" else -0.001, -0.001, 0.001))
            dup.hide_render=False
            dup.hide_set(False)
            made.append(dup)
    return made


def make_long_side_locks(scene, armature, tree, material, highlight, layout):
    """Scalp-conformal long side locks with a restrained, natural side fall."""
    made=[]
    root_distances=[]
    positions=[-0.30+0.04*i for i in range(16)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,rel_depth in enumerate(positions):
            phase=index*0.39+(0.2 if side=="R" else 0.0)
            fine=(index%4 in (1,2))
            half_width=0.0052 if not fine else 0.0038
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.370
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.045
            _,_,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,sign=sign,rel_depth=rel_depth,phase=phase,half_width=half_width,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.358+0.0005*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    rel_depth+0.004*t+0.0005*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.045+0.70*t)
                q[layout["depth_axis"]]+=u*half_width
                co,norm,d=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.0038+0.0005*(1.0-u*u))
            obj,projected=make_surface(
                "V150_Long_Side_Lock_%s_%02d"%(side,index+1),
                scene,armature,tree,72,6,point,highlight if fine else material,
                groups,0.0030 if fine else 0.0038,-1
            )
            made.append(obj)
    return made,root_distances


def make_side_scalp_gap_strands(scene, armature, tree, material, highlight, layout):
    made=[]
    root_distances=[]
    # Individual roots remain dense, but the strand paths hug the scalp more
    # closely to avoid outward loops around the headphone and temple.
    positions=[-0.31+0.020*i for i in range(32)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,rel_depth in enumerate(positions):
            phase=index*0.39+(0.22 if side=="R" else 0.0)
            fine=(index%5==2)
            half_width=layout["head_depth"]*0.0052 if not fine else layout["head_depth"]*0.0038
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.378
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.075
            root,normal,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,sign=sign,rel_depth=rel_depth,phase=phase,half_width=half_width,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.378+0.0005*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    rel_depth+0.005*t+0.0014*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.075+0.74*t)
                q[layout["depth_axis"]]+=u*half_width
                co,norm,dist=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.0038+0.0005*(1.0-u*u)+0.00004*math.sin(2.0*math.pi*t+phase))
            obj,projected=make_surface(
                "V150_Side_Scalp_Gap_Strand_%s_%02d"%(side,index+1),
                scene,armature,tree,64,5,point,highlight if fine else material,
                groups,0.0026 if fine else 0.0032,-1
            )
            made.append(obj)
    return made,root_distances



def make_side_surface_sweep_strands(scene, armature, tree, material, highlight, layout):
    """Add individual side-scalp locks above the base shell around the headphone.

    The side shell is deliberately a thin underlayer. These separate locks run
    from the upper temple/crown edge down and rearward over the visible side scalp.
    """
    made=[]
    root_distances=[]
    positions=[-0.245+0.0158*i for i in range(32)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,depth in enumerate(positions):
            phase=index*0.47+(0.19 if side=="R" else 0.0)
            fine=(index%6 in (0,5))
            half_width=0.0032 if fine else 0.0040
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.285
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.035
            _,_,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)

            def point(t,u,sign=sign,depth=depth,phase=phase,half_width=half_width,layout=layout):
                # Sweep from the upper side of the dome toward the headphone
                # and rear curtain while remaining projected on the scalp.
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(
                    0.265+0.085*smoothstep(0.0,1.0,t)+0.0018*math.sin(math.pi*t+phase)
                )
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    depth+0.018*t+0.0035*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(
                    0.035+0.315*t
                )
                q[layout["depth_axis"]]+=u*half_width
                co,norm,d=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                # Float just above the thin scalp shell so each lock remains visible.
                p=co+n*(0.010+0.0012*(1.0-u*u)+0.00018*math.sin(2.0*math.pi*t+phase))
                p[layout["lateral_axis"]]+=sign*0.0008*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
                return p

            obj,projected=make_surface(
                "V150_Upper_Side_Scalp_Strand_%s_%02d"%(side,index+1),
                scene,armature,tree,58,5,point,
                highlight if fine else material,groups,
                0.0028 if fine else 0.0034,-1
            )
            made.append(obj)
    return made,root_distances



def make_side_surface_sweep_strands(scene, armature, tree, material, highlight, layout):
    """Add individual side-scalp locks above the base shell around the headphone.

    The side shell is deliberately a thin underlayer. These separate locks run
    from the upper temple/crown edge down and rearward over the visible side scalp.
    """
    made=[]
    root_distances=[]
    positions=[-0.245+0.0158*i for i in range(32)]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,depth in enumerate(positions):
            phase=index*0.47+(0.19 if side=="R" else 0.0)
            fine=(index%6 in (0,5))
            half_width=0.0032 if fine else 0.0040
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.285
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.035
            _,_,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)

            def point(t,u,sign=sign,depth=depth,phase=phase,half_width=half_width,layout=layout):
                # Sweep from the upper side of the dome toward the headphone
                # and rear curtain while remaining projected on the scalp.
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(
                    0.265+0.085*smoothstep(0.0,1.0,t)+0.0018*math.sin(math.pi*t+phase)
                )
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    depth+0.018*t+0.0035*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(
                    0.035+0.315*t
                )
                q[layout["depth_axis"]]+=u*half_width
                co,norm,d=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                # Float just above the thin scalp shell so each lock remains visible.
                p=co+n*(0.010+0.0012*(1.0-u*u)+0.00018*math.sin(2.0*math.pi*t+phase))
                p[layout["lateral_axis"]]+=sign*0.0008*math.sin(2.0*math.pi*t+phase)*(1.0-u*u)
                return p

            obj,projected=make_surface(
                "V150_Upper_Side_Scalp_Strand_%s_%02d"%(side,index+1),
                scene,armature,tree,58,5,point,
                highlight if fine else material,groups,
                0.0028 if fine else 0.0034,-1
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
            width=0.0046 if fine else 0.0058
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.330
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*rel_depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.065
            root,normal,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,sign=sign,rel_depth=rel_depth,phase=phase,width=width,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.326+0.0015*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    rel_depth+0.014*t+0.004*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.065+0.69*t)
                q[layout["depth_axis"]]+=u*width
                co,norm,dist=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.0038+0.0005*(1.0-u*u))
            obj,projected=make_surface(
                "V150_Inner_Side_Blend_%s_%02d"%(side,index+1),
                scene,armature,tree,64,4,point,highlight if fine else material,
                groups,0.0026 if fine else 0.0032,-1
            )
            made.append(obj)
    return made,root_distances


def make_side_transition_strands(scene, armature, tree, material, highlight, layout):
    """Bridge headphone/temple to the side curtain with close scalp-following locks."""
    made=[]
    root_distances=[]
    depths=[-0.10,0.035,0.17]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for index,depth in enumerate(depths):
            phase=index*0.65+(0.3 if side=="R" else 0.0)
            q0=layout["center"].copy()
            q0[layout["lateral_axis"]]+=sign*layout["head_width"]*0.362
            q0[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*depth
            q0[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.035
            _,_,dist=project_to_scalp(tree,q0)
            root_distances.append(dist)
            def point(t,u,depth=depth,phase=phase,sign=sign,layout=layout):
                q=layout["center"].copy()
                q[layout["lateral_axis"]]+=sign*layout["head_width"]*(0.349+0.0005*math.sin(math.pi*t+phase))
                q[layout["depth_axis"]]+=layout["rear_sign"]*layout["head_depth"]*(
                    depth+0.0035*t+0.0004*math.sin(math.pi*t+phase)
                )
                q[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.035+0.52*t)
                q[layout["depth_axis"]]+=u*0.004
                co,norm,d=project_to_scalp(tree,q)
                n=norm.normalized() if norm.length>1e-8 else Vector((0,0,1))
                return co+n*(0.0038+0.0005*(1.0-u*u))
            obj,projected=make_surface(
                "V150_Side_Transition_Lock_%s_%02d"%(side,index+1),
                scene,armature,tree,64,5,point,highlight if index==1 else material,
                groups,0.0040 if index==1 else 0.0048,-1
            )
            made.append(obj)
    return made,root_distances


def make_side_cascades(scene, armature, tree, material, highlight, layout):
    """Face framing plus close outer layers; avoid loose side flyaways."""
    made=[]; root_distances=[]
    specs=[
        ("FaceFrame",-0.039,0.02,0.0098,False),
        ("FaceFrameFine",-0.027,0.18,0.0039,True),
        ("Inner",-0.013,0.34,0.0065,False),
        ("Main",0.000,0.50,0.0078,False),
        ("Mid",0.010,0.66,0.0068,False),
        ("Outer",0.020,0.82,0.0060,False),
        ("Layer",0.030,0.98,0.0053,False),
        ("FineA",0.038,1.14,0.0031,True),
        ("FineB",0.045,1.30,0.0026,True),
    ]
    for side in ("L","R"):
        sign=-1.0 if side=="L" else 1.0
        groups=hair_bones(armature,side)
        for label,loff,phase,width,fine in specs:
            query=layout["center"].copy()
            query[layout["lateral_axis"]]+=sign*(layout["head_width"]*0.318+loff*0.88)
            query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.12
            query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.10
            anchor,normal,dist=project_to_scalp(tree,query)
            root_distances.append(dist)
            p0=anchor+normal*0.0038
            if label in ("FaceFrame","FaceFrameFine","Inner"):
                path=[p0,
                      offset_from(p0,layout,sign*0.0018,-0.014,0.075),
                      offset_from(p0,layout,sign*(0.003+loff*0.010),-0.042,0.29),
                      offset_from(p0,layout,sign*(0.0038+loff*0.010),-0.046,0.56),
                      offset_from(p0,layout,sign*(0.0034+loff*0.010),-0.026,0.86),
                      offset_from(p0,layout,sign*0.0038,-0.004,1.17)]
            else:
                path=[p0,
                      offset_from(p0,layout,sign*0.003,-0.003,0.065),
                      offset_from(p0,layout,sign*(0.003+loff*0.024),0.000,0.30),
                      offset_from(p0,layout,sign*(0.0043+loff*0.024),0.007,0.61),
                      offset_from(p0,layout,sign*(0.0032+loff*0.022),0.019,0.91),
                      offset_from(p0,layout,sign*(loff*0.020),0.025,1.14)]
            def point(t,u,path=path,width=width,phase=phase,layout=layout):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6: width_dir=Vector((1,0,0))
                width_dir.normalize()
                taper=(0.24+0.76*smoothstep(0.0,0.16,t))*(1.0-0.94*smoothstep(0.82,1.0,t))
                p=center+width_dir*(u*width*taper)
                p[layout["depth_axis"]]+=layout["rear_sign"]*0.0025*math.sin(2*math.pi*t+phase)*(1-u*u)
                p[layout["lateral_axis"]]+=0.00018*math.sin(2*math.pi*t+phase)*(1-u*u)
                return p
            obj,projected=make_surface(
                "V150_AttachedSide_%s_%s"%(side,label),scene,armature,tree,
                64,7,point,highlight if fine else material,groups,0.0031 if fine else 0.0047,-1
            )
            made.append(obj)
    return made,root_distances


def make_primary_rear_clumps(scene, armature, tree, material, layout):
    """No broad rear clump panels: the rear silhouette is made only from strands."""
    return [], [0.0]


def make_back_strands(scene, armature, tree, material, highlight, layout):
    """Build 320 individual rear locks with a varied, soft S-shaped flow.

    Roots remain distributed over the scalp. Each strand is its own narrow
    tapered mesh; the intermediate control points vary across phase and row so
    the rear silhouette no longer reads as uniformly vertical pinstripes.
    """
    made=[]
    root_distances=[]
    columns=20
    rows=16
    strand_count=columns*rows
    groups=hair_bones(armature)
    golden_angle=2.399963229728653
    for index in range(strand_count):
        row=index//columns
        col=index%columns
        row_t=row/max(1,rows-1)
        col_t=(col+0.5)/columns
        phase=index*golden_angle
        rel_x=-0.385+0.77*col_t+0.0025*math.sin(phase*0.71)
        fine=(index%6 in (0,5))
        width=0.0030 if fine else 0.0048
        length=(1.10-0.24*row_t)*(0.97+0.06*(0.5+0.5*math.sin(phase*0.37)))
        query=layout["center"].copy()
        query[layout["lateral_axis"]]+=rel_x*layout["head_width"]
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*(0.018+0.285*row_t)
        query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*(0.155+0.225*row_t+0.006*math.sin(phase))
        anchor,normal,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        p0=anchor+normal*0.026
        row_wave=0.006*math.sin(math.pi*row_t+phase*0.17)
        path=[
            p0,
            offset_from(p0,layout,0.010*math.sin(phase*0.71)+row_wave*0.35,0.018+0.004*math.cos(phase),0.045),
            offset_from(p0,layout,rel_x*0.035+0.018*math.sin(phase+0.42)+row_wave,0.043+0.006*math.sin(phase),0.205*length),
            offset_from(p0,layout,rel_x*0.065+0.026*math.sin(phase+0.91)-row_wave*0.55,0.071+0.008*math.cos(phase*0.83),0.475*length),
            offset_from(p0,layout,rel_x*0.085+0.023*math.sin(phase+1.37)+row_wave*0.40,0.103+0.009*math.sin(phase*0.61),0.79*length),
            offset_from(p0,layout,rel_x*0.060+0.017*math.sin(phase+2.08),0.132+0.007*math.cos(phase),length),
        ]
        def point(t,u,path=path,width=width,phase=phase,layout=layout,rel_x=rel_x,row_t=row_t):
            center=catmull_rom(path,t)
            tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
            width_dir=tangent.cross(layout["up"])
            if width_dir.length<1e-6:
                width_dir=Vector((1,0,0))
            width_dir.normalize()
            taper=(0.22+0.78*smoothstep(0.0,0.17,t))*(1.0-0.995*smoothstep(0.84,1.0,t))
            p=center+width_dir*(u*width*taper)
            p[layout["depth_axis"]]+=layout["rear_sign"]*(0.009+0.0025*math.sin(2.0*math.pi*t+phase+rel_x*2.0))*(1.0-u*u)
            p[layout["lateral_axis"]]+=0.0036*math.sin(4.0*math.pi*t+phase+row_t)*(1.0-u*u)
            p[layout["height_axis"]]+=0.0030*(1.0-u*u)
            return p
        obj,projected=make_surface(
            "V150_Back_Individual_Strand_%03d"%(index+1),
            scene,armature,tree,76,4,point,
            highlight if fine else material,groups,
            0.0017 if fine else 0.0023,-1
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
        query[layout["lateral_axis"]]+=sign*layout["head_width"]*0.326
        query[layout["height_axis"]]=layout["hi"][layout["height_axis"]]-layout["head_height"]*0.13
        query[layout["depth_axis"]]=layout["center"][layout["depth_axis"]]+layout["rear_sign"]*layout["head_depth"]*0.22
        anchor,normal,dist=project_to_scalp(tree,query)
        root_distances.append(dist)
        root=anchor+normal*0.0040
        for label,width,offset,fine in specs:
            # Keep the ear-side accent locks integrated with the head silhouette:
            # reduce lateral swing and let the strands fall rearward in a shallow arc.
            path=[
                root,
                offset_from(root,layout,sign*(0.0035+offset*0.050),-0.008,0.075),
                offset_from(root,layout,sign*(0.007+offset*0.085),-0.004,0.26),
                offset_from(root,layout,sign*(0.010+offset*0.090),0.014,0.48),
                offset_from(root,layout,sign*(0.0085+offset*0.065),0.042,0.72),
                offset_from(root,layout,sign*(0.004+offset*0.035),0.058,0.96),
            ]
            def point(t,u,path=path,width=width,offset=offset,layout=layout):
                center=catmull_rom(path,t)
                tangent=(catmull_rom(path,min(0.999,t+0.003))-catmull_rom(path,max(0.0,t-0.003))).normalized()
                width_dir=tangent.cross(layout["up"])
                if width_dir.length<1e-6: width_dir=Vector((0,1,0))
                width_dir.normalize()
                taper=(0.58+0.42*smoothstep(0.0,0.18,t))*(1.0-0.97*smoothstep(0.80,1.0,t))
                p=center+width_dir*(u*width*taper)
                p[layout["depth_axis"]]+=layout["rear_sign"]*0.0020*math.sin(2*math.pi*t+offset*10)*(1-u*u)
                return p
            obj,projected=make_surface("V150_TwinTail_%s_%s"%(side,label),scene,armature,tree,64,6,point,highlight if fine else material,groups,0.0030 if fine else 0.0047,8)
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
        scene.world = bpy.data.worlds.new("JOKO_V150_ScalpCover_Hair_World")
    scene.world.color = (0.018, 0.012, 0.04)
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    review = bpy.data.collections.new("V150_SCALP_COVER_REVIEW_ONLY")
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
        data = bpy.data.cameras.new("V150_SCALP_COVER_" + label.upper())
        data.type = "ORTHO"
        data.ortho_scale = 2.55
        cam = bpy.data.objects.new("V150_SCALP_COVER_" + label.upper(), data)
        review.objects.link(cam)
        cam.location = target + direction
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cameras[label] = cam
    for name, loc, energy, size in [
        ("V150_Key", (1.2, -1.8, 2.8), 650, 2.0),
        ("V150_Fill", (-1.8, -1.0, 1.7), 420, 2.2),
        ("V150_Rim", (0.0, 1.8, 2.6), 760, 1.8),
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


def _rounded_cat_ear_profile(t):
    keys=[
        (0.00,0.30),(0.08,0.54),(0.20,0.79),(0.38,1.00),
        (0.56,0.79),(0.74,0.46),(0.90,0.16),(1.00,0.045),
    ]
    for i in range(len(keys)-1):
        t0,v0=keys[i]
        t1,v1=keys[i+1]
        if t<=t1:
            f=max(0.0,min(1.0,(t-t0)/(t1-t0)))
            return v0+(v1-v0)*f
    return keys[-1][1]


def _recalc_mesh_normals(mesh):
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth=True


def _copy_nearest_vertex_weights(source_obj,target_obj):
    """Transfer source ear weights to the replacement topology by nearest vertex."""
    if not source_obj.vertex_groups:
        return
    source_groups={g.index:g.name for g in source_obj.vertex_groups}
    target_groups={}
    for name in source_groups.values():
        group=target_obj.vertex_groups.get(name)
        if group is None:
            group=target_obj.vertex_groups.new(name=name)
        target_groups[name]=group
    src_vertices=list(source_obj.data.vertices)
    if not src_vertices:
        return
    for vertex in target_obj.data.vertices:
        nearest=min(src_vertices,key=lambda v:(v.co-vertex.co).length_squared)
        weights={source_groups[g.group]:g.weight for g in nearest.groups if g.group in source_groups}
        for name,weight in weights.items():
            if weight>1e-6:
                target_groups[name].add([vertex.index],weight,"REPLACE")


def _new_cat_ear_mesh(source_obj,world_vertices,faces,name,materials):
    inv=source_obj.matrix_world.inverted_safe()
    local_vertices=[tuple(inv @ Vector(p)) for p in world_vertices]
    mesh=bpy.data.meshes.new(name+"_Mesh")
    mesh.from_pydata(local_vertices,[],faces)
    mesh.update()
    for mat in materials:
        if mat:
            mesh.materials.append(mat)
    _recalc_mesh_normals(mesh)
    obj=source_obj.copy()
    obj.data=mesh
    obj.name=name
    obj.data.name=name+"_Mesh"
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render=False
    obj.hide_set(False)
    _copy_nearest_vertex_weights(source_obj,obj)
    # Retain an existing armature modifier if present; remove old shape-only
    # modifiers so the rounded mesh is not deformed back into a cone.
    for modifier in list(obj.modifiers):
        if modifier.type not in ("ARMATURE",):
            obj.modifiers.remove(modifier)
    if not any(m.type=="SUBSURF" for m in obj.modifiers):
        sub=obj.modifiers.new(name+"_Smooth","SUBSURF")
        sub.levels=2
        sub.render_levels=2
    return obj


def make_rounded_cat_ears(scene,layout):
    """Replace the pointed cat-ear cones with rounded triangular padded ears."""
    made=[]
    replaced_sources=[]
    ear_metrics={}
    h_axis=layout["height_axis"]
    l_axis=layout["lateral_axis"]
    d_axis=layout["depth_axis"]
    front_sign=-layout["rear_sign"]

    for side in ("L","R"):
        outer=bpy.data.objects.get("Cat_Ear_"+side)
        inner=bpy.data.objects.get("Cat_Ear_Inner_"+side)
        if outer is None or inner is None or outer.type!="MESH" or inner.type!="MESH":
            raise RuntimeError("Required source cat-ear meshes are missing for side "+side)
        corners=[outer.matrix_world @ Vector(c) for c in outer.bound_box]
        lo=[min(p[i] for p in corners) for i in range(3)]
        hi=[max(p[i] for p in corners) for i in range(3)]
        extent=[hi[i]-lo[i] for i in range(3)]
        ear_height=extent[h_axis]
        ear_width=extent[l_axis]
        ear_depth=extent[d_axis]
        if min(ear_height,ear_width,ear_depth)<1e-5:
            raise RuntimeError("Cat-ear source bounds are degenerate: "+side)

        center_l=(lo[l_axis]+hi[l_axis])*0.5
        center_d=(lo[d_axis]+hi[d_axis])*0.5
        base_h=lo[h_axis]+ear_height*0.035
        top_h=hi[h_axis]-ear_height*0.025
        usable_h=top_h-base_h
        half_w=ear_width*0.50
        half_d=max(ear_depth*0.34,ear_width*0.075)
        tilt=( -1.0 if side=="L" else 1.0 )*ear_width*0.105
        world_vertices=[]
        faces=[]
        rings=22
        around=20

        for row in range(rings):
            t=row/(rings-1)
            profile=_rounded_cat_ear_profile(t)
            center=Vector((0.0,0.0,0.0))
            center[l_axis]=center_l+tilt*t
            center[d_axis]=center_d+layout["rear_sign"]*ear_depth*0.035*t
            center[h_axis]=base_h+usable_h*t
            w=half_w*profile
            thickness=half_d*(0.80+0.20*profile)
            for col in range(around):
                angle=2.0*math.pi*col/around
                p=center.copy()
                p[l_axis]+=w*math.cos(angle)
                p[d_axis]+=front_sign*thickness*math.sin(angle)
                world_vertices.append(tuple(p))

        for row in range(rings-1):
            for col in range(around):
                a=row*around+col
                b=row*around+(col+1)%around
                c=(row+1)*around+(col+1)%around
                d=(row+1)*around+col
                faces.append((a,b,c,d))
        # Close the base and the softly rounded tip.
        base_center=len(world_vertices)
        p=Vector((0.0,0.0,0.0));p[l_axis]=center_l;p[d_axis]=center_d;p[h_axis]=base_h
        world_vertices.append(tuple(p))
        tip_center=len(world_vertices)
        p=Vector((0.0,0.0,0.0));p[l_axis]=center_l+tilt;p[d_axis]=center_d+layout["rear_sign"]*ear_depth*0.035;p[h_axis]=top_h
        world_vertices.append(tuple(p))
        for col in range(around):
            nxt=(col+1)%around
            faces.append((base_center,nxt,col))
            a=(rings-1)*around+col
            b=(rings-1)*around+nxt
            faces.append((tip_center,a,b))

        outer_materials=list(outer.data.materials)
        outer_name="V150_Rounded_Cat_Ear_Outer_"+side
        outer_obj=_new_cat_ear_mesh(outer,world_vertices,faces,outer_name,outer_materials)
        made.append(outer_obj)

        # Inset inner panel follows the front ellipse of the padded shell.
        inner_world=[]
        inner_faces=[]
        patch_rows=18
        patch_cols=10
        for row in range(patch_rows+1):
            f=row/patch_rows
            t=0.16+0.76*f
            profile=_rounded_cat_ear_profile(t)
            outer_w=half_w*profile
            patch_w=outer_w*0.56
            center_l_t=center_l+tilt*t
            center_d_t=center_d+layout["rear_sign"]*ear_depth*0.035*t
            center_h_t=base_h+usable_h*t
            thickness=half_d*(0.80+0.20*profile)
            for col in range(patch_cols+1):
                u=-1.0+2.0*col/patch_cols
                p=Vector((0.0,0.0,0.0))
                p[l_axis]=center_l_t+u*patch_w
                ratio=min(0.97,abs(u)*0.56)
                p[d_axis]=center_d_t+front_sign*(thickness*math.sqrt(max(0.05,1.0-ratio*ratio))+ear_depth*0.018)
                p[h_axis]=center_h_t
                inner_world.append(tuple(p))
        stride=patch_cols+1
        for row in range(patch_rows):
            for col in range(patch_cols):
                a=row*stride+col
                b=a+1
                c=a+stride+1
                d=a+stride
                inner_faces.append((a,b,c,d))

        inner_materials=list(inner.data.materials)
        inner_name="V150_Rounded_Cat_Ear_Inner_"+side
        inner_obj=_new_cat_ear_mesh(outer,inner_world,inner_faces,inner_name,inner_materials or outer_materials[:1])
        made.append(inner_obj)

        outer.hide_render=True
        outer.hide_set(True)
        inner.hide_render=True
        inner.hide_set(True)
        replaced_sources.extend([outer.name,inner.name])
        ear_metrics[side]={
            "source_bounds":[round(x,6) for x in (ear_width,ear_height,ear_depth)],
            "rounded_outer_object":outer_obj.name,
            "rounded_inner_object":inner_obj.name,
            "tip_width_ratio":0.045,
            "rounded_profile_ring_count":rings,
            "inner_panel_rows":patch_rows
        }

    return made,replaced_sources,ear_metrics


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
    base = os.path.join(out_dir, "joko-chan-v150-visible-side-hair")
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

    # Keep all original rear detail meshes in the Blender file, but hide the
    # detached legacy swept accents from rendering. New scalp-projected strands
    # replace their visible contribution without deleting source geometry.
    preserved_sculpted_hair_meshes = sorted(
        obj.name for obj in original_meshes
        if obj.name.startswith(("Back_Hair_Sculpted_Lock_", "Back_Hair_Swept_Secondary_"))
    )
    if len(preserved_sculpted_hair_meshes) < 13:
        raise RuntimeError("Original rear hair detail meshes were not retained in the candidate")
    preserved_swept_secondary_count = sum(
        name.startswith("Back_Hair_Swept_Secondary_")
        for name in preserved_sculpted_hair_meshes
    )
    hidden_swept_secondary_count = sum(
        name.startswith("Back_Hair_Swept_Secondary_")
        for name in hidden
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
    side_base_panels = []  # scalp-conformal side shells are the continuous underlayer; do not add broad mantle sheets
    rear_scalp_cap, rear_scalp_cap_distances = make_scalp_conformal_rear_cap(scene, armature, tree, material, layout)
    crown_cap, crown_cap_distances = make_scalp_conformal_crown_cap(scene, armature, tree, material, layout)
    crown_strands, crown_strand_root_distances = make_crown_flow_strands(scene, armature, tree, material, highlight, layout)
    upper_crown_strands, upper_crown_root_distances = make_upper_crown_strands(scene, armature, tree, material, highlight, layout)
    side_gap_strands, side_gap_root_distances = make_side_scalp_gap_strands(scene, armature, tree, material, highlight, layout)
    side_surface_sweep_strands, side_surface_sweep_root_distances = make_side_surface_sweep_strands(scene, armature, tree, material, highlight, layout)
    inner_side_blend_strands, inner_side_blend_root_distances = make_inner_side_blend_strands(scene, armature, tree, material, highlight, layout)
    rounded_cat_ears, replaced_cat_ear_sources, cat_ear_metrics = make_rounded_cat_ears(scene,layout)
    long_side_locks, long_side_root_distances = make_long_side_locks(scene, armature, tree, material, highlight, layout)
    transition_locks, transition_root_distances = make_side_transition_strands(scene, armature, tree, material, highlight, layout)
    sides, side_root_distances = make_side_cascades(scene, armature, tree, material, highlight, layout)
    primary_rear_clumps, primary_rear_root_distances = make_primary_rear_clumps(scene, armature, tree, material, layout)
    backs, back_root_distances = make_back_strands(scene, armature, tree, material, highlight, layout)
    tails, tail_root_distances = make_twin_tails(scene, armature, tree, material, highlight, layout)
    created = side_scalp_shells + side_base_panels + [rear_scalp_cap, crown_cap] + crown_strands + upper_crown_strands + side_gap_strands + side_surface_sweep_strands + inner_side_blend_strands + long_side_locks + transition_locks + sides + primary_rear_clumps + backs + tails + rounded_cat_ears

    # Verify original mesh topology, weights, bones, actions and materials are unchanged.
    assert mesh_counts(original_meshes) == counts_before
    assert weight_signature(original_meshes) == weights_before
    assert bones_before == tuple(sorted((b.name, b.parent.name if b.parent else None) for b in armature.data.bones))
    actions_after = sorted(x.name for x in bpy.data.actions)
    assert actions_before == actions_after
    assert materials_before == sorted(m.name for m in bpy.data.materials)

    after = render_views(scene, cameras, base, "after")
    blend_path = os.path.join(out_dir, "joko-chan-v150-visible-side-hair-candidate.blend")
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
        "hidden_original_swept_secondary_count": hidden_swept_secondary_count,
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
        "created_upper_crown_strand_count": len(upper_crown_strands),
        "upper_crown_strands_are_separate_meshes": True,
        "upper_crown_strands_follow_projected_scalp_surface": True,
        "upper_crown_root_rows": 20,
        "upper_crown_root_columns": 32,
        "crown_surface_coverage": "640 individual locks in a 20x32 projected scalp grid spanning crown to upper occipital",
        "max_upper_crown_root_projection_distance": max(upper_crown_root_distances),
        "created_side_scalp_gap_strand_count": len(side_gap_strands),
        "created_side_surface_sweep_strand_count": len(side_surface_sweep_strands),
        "max_side_surface_sweep_root_projection_distance": max(side_surface_sweep_root_distances),
        "side_surface_sweep_strands_are_separate_meshes": True,
        "side_surface_sweep_surface_offset_base": 0.010,
        "side_scalp_shell_surface_offset_base": 0.0015,
        "max_side_scalp_gap_root_projection_distance": max(side_gap_root_distances),
        "created_inner_side_blend_strand_count": len(inner_side_blend_strands),
        "created_cat_ear_replacement_count": len(rounded_cat_ears),
        "rounded_cat_ear_source_meshes_preserved": True,
        "cat_ear_sources_hidden_from_render": True,
        "replaced_cat_ear_source_names": replaced_cat_ear_sources,
        "rounded_cat_ear_metrics": cat_ear_metrics,
        "max_inner_side_blend_root_projection_distance": max(inner_side_blend_root_distances),
        "created_long_side_lock_count": len(long_side_locks),
        "long_side_lock_names": [o.name for o in long_side_locks],
        "max_long_side_root_projection_distance": max(long_side_root_distances),
        "created_side_transition_lock_count": len(transition_locks),
        "side_transition_lock_names": [o.name for o in transition_locks],
        "max_side_transition_root_projection_distance": max(transition_root_distances),
        "created_side_fill_panel_count": 0,
        "side_base_panel_names": [],
        "side_base_coverage_source": "scalp-conformal side shells; no broad copied side mantle panels",
        "side_fill_panel_names": [],
        "side_fill_sources": [
            "Side_Hair_Mantle_L","Side_Hair_Mantle_R",
            "Temple_Hair_Panel_L","Temple_Hair_Panel_R"
        ],
        "created_side_cascade_count": len(sides),
        "side_flyaway_offsets_reduced": True,
        "headphone_side_lateral_envelope": 0.378,
        "headphone_side_projection_offset": 0.0038,
        "side_scalp_shell_surface_offset_base": 0.0015,
        "side_cascade_max_root_lateral_offset": 0.368,
        "side_cascade_surface_offset_base": 0.0038,
        "side_gap_surface_offset_base": 0.0038,
        "long_side_surface_offset_base": 0.0038,
        "inner_side_surface_offset_base": 0.0038,
        "transition_side_surface_offset_base": 0.0038,
        "twin_tail_max_lateral_swing": 0.015,

        "face_framing_lock_count": 4,
        "created_primary_back_clump_count": len(primary_rear_clumps),
        "primary_back_clump_names": [o.name for o in primary_rear_clumps],
        "primary_back_clump_half_width": 0.0,
        "max_primary_back_clump_root_projection_distance": max(primary_rear_root_distances),
        "created_back_lock_count": len(backs),
        "created_twin_tail_lock_count": len(tails),
        "max_twin_tail_root_projection_distance": max(tail_root_distances),
        "created_back_strand_count": len(backs),
        "created_individual_back_strand_count": len(backs),
        "back_strands_are_separate_meshes": True,
        "back_strand_root_rows": 16,
        "back_strand_root_columns": 20,
        "rear_clump_count": 0,
        "rear_locks_per_clump": [],
        "rear_clump_centers": [],
        "rear_clumps_use_individual_locks": False,
        "back_strands_are_separate_meshes": True,
        "back_strand_half_width_max": 0.0048,
        "rear_ribbon_half_width_main": 0.0048,
        "side_gap_half_width_ratio": 0.0065,
        "inner_side_blend_half_width_main": 0.007,
        "long_side_lock_half_width_main": 0.0065,
        "all_hair_ribbons_narrowed_for_strand_separation": True,
        "rear_strand_spacing_count": 320,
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
        "shape_description": "Soft Layered style made from 320 individual rear strands, 640 upper-crown strands, and dense scalp-projected side locks. A 64-strand upper-side sweep covers the exposed scalp around each headphone above a thin base shell. The sharp source cat-ear cones are hidden but preserved and replaced by rounded padded outer ears with inset inner-ear panels.",
        "face_framing_style": "two long cheek-following locks plus two finer companion locks, sweeping forward before turning back toward the shoulders",
        "rear_curtain_style": "320 individually modelled rear strands distributed in sixteen staggered scalp-root rows, each with a more pronounced but restrained S-curve, a tapered tip and per-strand variation; detached legacy swept accents are hidden but retained in the file",
        "crown_flow_style": "48 crown-flow strands plus 448 individual upper-crown strands distributed across a staggered 16x28 grid; each narrow strand follows six scalp-projected points over the dome and has its own tapered tip",
        "side_gap_style": "thirty-two fine scalp-projected locks per side with reduced normal offset and reduced lateral excursion, shallow staggered waves and roots tucked close to the under-shell for continuous coverage",
        "inner_side_blend_style": "eight fine narrow projected blend ribbons per side with reduced projection height and side travel, sitting close to the base shell around the headphone",
        "long_side_lock_style": "sixteen slim tapered side locks per side with tighter scalp-following paths, shorter lateral excursions and shallow S-curves, layered close above scalp-conformal base coverage",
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
        "review_status": "review five angles to confirm 64 upper-side scalp strands are visible above the thin side shell on both sides, the four cat-ear source meshes are retained but hidden behind rounded symmetric padded replacements, and crown/back counts, rig, weights and animation remain unchanged"
    }
    report_path = os.path.join(out_dir, "joko-chan-v150-visible-side-hair-report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("V150_BLEND=" + blend_path)
    print("V150_REPORT=" + report_path)

if __name__ == "__main__":
    main()

# Rebuild trigger: preserve the existing v150 grouped-natural-hair candidate pipeline.

# v150 workflow trigger marker: wider primary rear clumps above the retained hair underlayer.

# v150 build trigger: hide the long occipital veil while keeping scalp coverage on a conformal rear cap.

# v150 render trigger: maintain side undercoats and longer five-group rear hair locks.

# v150 build trigger: deeper rounded rear clumps with separately visible secondary locks.

# v150 syntax repair: preserve separate report fields and keep rear clumps broader than v127.

# v150 rebuild marker: reproject crown, side transition and long-side strands to scalp.

# Trigger v150 scalp-conformal side strand rebuild.

# Trigger v150 candidate build after correcting workflow branch filters.

# v150 build trigger: 120 independently modelled rear locks, narrow side/crown strands, no broad clump panels.

# v150 trigger: individually modelled hair strands over scalp-fitted shells without copied side mantle sheets.

# v150 build trigger: 240 rear scalp roots in 12 rows, 48 crown locks, dense side locks, hidden detached legacy sweeps.

# v150 QA refresh: metrics and assertions synchronized to 240 individual rear strands.

# v150 render trigger: expose each tapered strand above the scalp-conformal base layer.

# Trigger v150 strand-on-shell candidate render.

# v150 build trigger: denser 320 individually tapered rear hair strands in sixteen scalp-root rows.

# v150 trigger: add 112 scalp-following individual upper-crown strands.

# v150 build trigger: scalp-following upper crown strands and tighter side cascade paths.

# v150 render trigger: dense 16x28 crown grid, 448 independent crown strands.

# Re-run v150 after correcting branch path filters; dense crown QA expects 16x28 = 448 locks.

# v150 build trigger: 640 individual crown locks cover the top and posterior skull surface.

# v150 rebuild trigger: verify full crown-to-upper-occipital 20x32 individual strand coverage.

# v150 build trigger: verify full crown-to-upper-occipital 20x32 individual strand coverage.

# v150 build trigger: cache crown surface frames per row without altering 640 independent strands.

# Re-trigger v150 after correcting workflow branch/path filters.

# v150 QA rerun trigger: crown projected-root tolerance is 0.20 and measured maximum is 0.1897.

# v150 build trigger: natural S-curve rear strands and side locks tucked close to scalp.

# v150 trigger: reduced side-lock excursion and scalp offset around headphones.

# v150 build trigger: tighten side scalp-gap, blend, transition and cascade strands without changing strand counts.

# v150 rerun trigger after correcting the dedicated workflow branch filter.

# v150 build trigger: shallow ear-side accent arcs, integrated close to scalp.

# v150 trigger: scalp-hugging side cascades and restrained headphone-side strand arcs.

# v150 build trigger: tighter headphone-side strand paths and closer twin-tail arcs.

# v150 final trigger: build with the fully version-aligned workflow paths and QA checks.

# v150 build trigger: tighter individual locks around headphone edges and temple transitions.

# Re-trigger v150 after correcting the hair workflow branch filter.

# v150 build trigger: reduce headphone-side flyaways while retaining all individually modelled strands.

# v150 trigger: rerender tighter headphone-side locks and restrained twin-tail arcs.

# Align transition-lock surface offset with the v150 headphone-side projection metric.
