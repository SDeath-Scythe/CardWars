"""Shared helpers for the Lane Rumble opponent heroes (shade, tyrant, warden, siren). Blender 4.2.
Distilled from ember_wraith/build_wraith.py: voxel-remesh unions, sweep/horn tubes, iso-line magma veins,
bone-parented rigid parts joined per bone, procedural skinning, solve_pose/key helpers (+ 2-bone leg IK),
NLA-stashed actions (Idle/Attack/Hit/Death), studio preview renders and glTF export with flattened shaders.
Usage from a hero script:  sys.path.insert(0, <assets/characters>); from hero_lib import *; init("Shade")
Every modelling call takes bone=... (rigid part parented to that bone) or skin=... (joined + procedurally weighted).
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Quaternion, noise

V = Vector
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
NO_EXPORT = "--no-export" in ARGS


def arg_value(name, default):
    for i, a in enumerate(ARGS):
        if a == name and i + 1 < len(ARGS):
            return ARGS[i + 1]
    return default


S = {}            # shared state: CHAR, ENV, ARM, arm_d, ORDER, REST, REF, A


def init(tag):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    S["CHAR"] = bpy.data.collections.new("CHAR_" + tag); sc.collection.children.link(S["CHAR"])
    S["ENV"] = bpy.data.collections.new("ENV_Studio"); sc.collection.children.link(S["ENV"])
    S["tag"] = tag
    sc.render.fps = 30
    return sc


def link(obj, coll):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def active():
    return bpy.context.active_object


def select_only(objs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def assign(o, bone=None, skin=None):
    if skin:
        o["skin"] = skin
    elif bone:
        o["bone"] = bone
    return o


# ---------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color, metal=0.0, rough=0.6, emit=None, strength=0.0, noise_amt=0.0, noise_scale=8.0, bump=0.2, alpha=1.0,
        coat=0.0, sheen=0.0):
    if isinstance(color, str):
        color = srgb(color)
    if isinstance(emit, str):
        emit = srgb(emit)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    if noise_amt:  # procedural break-up (render only; flattened to the plain value for glTF)
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * (1 - noise_amt) for c in color], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + noise_amt)) for c in color], 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump
            nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
            nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- modelling helpers
def finish(obj, m, smooth=True, sub=0, name=None, bone=None, skin=None):
    if name:
        obj.name = name
    obj.data.materials.clear(); obj.data.materials.append(m)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    if sub:
        md = obj.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    assign(obj, bone, skin)
    return link(obj, S["CHAR"])


def orient_z(d):
    return V((0, 0, 1)).rotation_difference(V(d).normalized())


def cyl_between(p1, p2, r1, m, r2=None, verts=12, name="part", bone=None, skin=None, smooth=True):
    p1, p2 = V(p1), V(p2)
    v = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r1 if r2 is None else r2, depth=v.length, location=(p1 + p2) / 2)
    o = active(); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(v)
    return finish(o, m, name=name, bone=bone, skin=skin, smooth=smooth)


def sphere(loc, r, scale, m, name, segs=16, rings=10, bone=None, skin=None, rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    o = active(); o.scale = scale
    if rot is not None:
        if isinstance(rot, Quaternion):
            o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rot
        else:
            o.rotation_euler = rot
    return finish(o, m, name=name, bone=bone, skin=skin)


def ico(loc, r, m, name, sub=1, scale=(1, 1, 1), bone=None, rot=(0, 0, 0), skin=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc, rotation=rot)
    o = active(); o.scale = scale
    return finish(o, m, name=name, bone=bone, skin=skin, smooth=False)


def torus(loc, R, r, m, name, zdir=(0, 0, 1), scale=(1, 1, 1), bone=None, maj=24, mnr=8, skin=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, major_segments=maj, minor_segments=mnr)
    o = active(); o.scale = scale; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(zdir)
    return finish(o, m, name=name, bone=bone, skin=skin)


def mesh_from_bm(bm, name, mats, thick=0.0, sub=0, smooth=True, bone=None, skin=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); S["CHAR"].objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    if thick:
        md = o.modifiers.new("Solidify", "SOLIDIFY"); md.thickness = thick; md.offset = 0
    if sub:
        md = o.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    return assign(o, bone, skin)


def decimate(o, ratio):
    if ratio >= 1:
        return o
    select_only([o])
    md = o.modifiers.new("Dec", "DECIMATE"); md.ratio = ratio
    bpy.ops.object.modifier_apply(modifier="Dec")
    return o


def union(name, prims, m, voxel=0.014, smooth=4, bone=None, skin=None, dec=0.45):
    """prims: ('ell', c, radii[, euler]) | ('elld', c, radii, zdir) | ('cap', p1, p2, r1, r2). Voxel-remeshed into one
    watertight mesh, smoothed, then decimated (keeps the GLBs lean)."""
    objs = []
    for pr in prims:
        if pr[0] in ("ell", "elld"):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1, location=pr[1])
            o = active(); o.scale = pr[2]
            if pr[0] == "ell" and len(pr) > 3:
                o.rotation_euler = pr[3]
            elif pr[0] == "elld":
                o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(pr[3])
            objs.append(o)
        else:
            p1, p2, r1, r2 = V(pr[1]), V(pr[2]), pr[3], pr[4]
            v = p2 - p1
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=r2, depth=v.length, location=(p1 + p2) / 2)
            o = active(); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(v); objs.append(o)
            for p, r in ((p1, r1), (p2, r2)):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=p); objs.append(active())
    select_only(objs)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    u = bpy.context.view_layer.objects.active; u.name = name
    u.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    if smooth:
        sm = u.modifiers.new("Blend", "SMOOTH"); sm.factor = 0.6; sm.iterations = smooth
        bpy.ops.object.modifier_apply(modifier="Blend")
    decimate(u, dec)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    u.data.materials.clear(); u.data.materials.append(m)
    for p in u.data.polygons:
        p.use_smooth = True
    assign(u, bone, skin)
    return link(u, S["CHAR"])


def carve(target, cutter, solver="EXACT"):
    md = target.modifiers.new("Carve", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter; md.solver = solver
    select_only([target])
    bpy.ops.object.modifier_apply(modifier="Carve")
    bpy.data.objects.remove(cutter, do_unlink=True)


def veins(o, m_em, m_hot, scale=6.0, w_hot=0.03, w=0.075, inset=0.0035, warp=0.35, seed=0.0, zmask=None, cover=-0.15):
    """Glowing cracks along the edges of a warped 3D Voronoi pattern, cut into the mesh along iso-lines (from the wraith)."""
    me = o.data
    names = [mm.name for mm in me.materials]
    for mm in (m_em, m_hot):
        if mm.name not in names:
            me.materials.append(mm)
    names = [mm.name for mm in me.materials]
    i_em, i_hot = names.index(m_em.name), names.index(m_hot.name)
    off = V((seed * 3.17, seed * 1.31, seed * 2.03))

    def field(c):
        if zmask and not (zmask[0] <= c.z <= zmask[1]):
            return 9.0
        q = c * scale + off
        q = q + noise.noise_vector(q * 0.45) * warp * 2.0
        d, _ = noise.voronoi(q)
        e = d[1] - d[0]
        mk = noise.noise(c * 2.2 + off * 0.7)
        return e + max(0.0, cover - mk) * 0.6

    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=o.matrix_world, verts=bm.verts)
    fv = {v: field(v.co) for v in bm.verts}
    for thr in (w, w_hot):
        cut = [e for e in bm.edges if (fv[e.verts[0]] - thr) * (fv[e.verts[1]] - thr) < 0]
        new = []
        for e in cut:
            a0, a1 = e.verts
            t = (thr - fv[a0]) / (fv[a1] - fv[a0])
            ne, nv = bmesh.utils.edge_split(e, a0, min(0.98, max(0.02, t)))
            fv[nv] = thr; new.append(nv)
        if new:
            bmesh.ops.connect_verts(bm, verts=new, check_degenerate=False)
    for f in bm.faces:
        e = sum(fv[v] for v in f.verts) / len(f.verts)
        if e < w_hot + 1e-6 and all(fv[v] <= w_hot + 1e-6 for v in f.verts):
            f.material_index = i_hot
        elif all(fv[v] <= w + 1e-6 for v in f.verts):
            f.material_index = i_em
    bm.normal_update()
    for v in bm.verts:
        x = fv[v]
        if x < w:
            v.co -= v.normal * inset * (1 - x / w) ** 0.7
    bmesh.ops.transform(bm, matrix=o.matrix_world.inverted(), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    return o


def sweep(name, pts, radii, m, n_around=10, flat=1.0, twist=0.0, lobes=0, lobe_amp=0.0, tip_mat=None, tip_from=1.1,
          smooth=True, cap=True, bone=None, skin=None, flat_axis=None):
    """Tube along a polyline with a parallel-transported frame. radius 0 -> pointed end.
    flat_axis: optional world direction that the flattened (b) axis should avoid (ribbons face it)."""
    bm = bmesh.new(); rings = []
    pts = [V(p) for p in pts]
    N = len(pts)
    tans = [(pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(N)]
    if flat_axis is not None:
        ref = V(flat_axis)
    else:
        ref = V((0, 0, 1)) if abs(tans[0].z) < 0.9 else V((1, 0, 0))
    a = tans[0].cross(ref).normalized()
    if a.length < 0.5:
        a = tans[0].orthogonal().normalized()
    for i, p in enumerate(pts):
        t = i / (N - 1)
        tan = tans[i]
        a = (a - tan * a.dot(tan)).normalized()
        b = tan.cross(a).normalized()
        r = radii[i]
        if r < 1e-5:
            rings.append([bm.verts.new(p)]); continue
        ring = []
        for j in range(n_around):
            ang = 2 * math.pi * j / n_around + twist * t
            rr = r * (1 + lobe_amp * math.sin(lobes * ang)) if lobes else r
            ring.append(bm.verts.new(p + a * math.cos(ang) * rr + b * math.sin(ang) * rr * flat))
        rings.append(ring)
    for i in range(N - 1):
        r0, r1 = rings[i], rings[i + 1]
        mi = 1 if (tip_mat is not None and (i + 0.5) / (N - 1) > tip_from) else 0
        fs = []
        if len(r1) == 1 and len(r0) > 1:
            for j in range(len(r0)):
                fs.append(bm.faces.new((r0[j], r0[(j + 1) % len(r0)], r1[0])))
        elif len(r0) == 1 and len(r1) > 1:
            for j in range(len(r1)):
                fs.append(bm.faces.new((r0[0], r1[(j + 1) % len(r1)], r1[j])))
        elif len(r0) > 1:
            n = len(r0)
            for j in range(n):
                fs.append(bm.faces.new((r0[j], r0[(j + 1) % n], r1[(j + 1) % n], r1[j])))
        for f in fs:
            f.material_index = mi
    if cap:
        for ring in (rings[0], rings[-1]):
            if len(ring) > 2:
                try:
                    bm.faces.new(ring)
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [m] + ([tip_mat] if tip_mat is not None else [])
    return mesh_from_bm(bm, name, mats, smooth=smooth, bone=bone, skin=skin)


def bez(p0, c, p2, t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2


def horn(name, base, tip, r0, m, bend=(0, 0, 0), n_seg=8, n_around=8, power=1.0, flat=1.0, wave=0.0, wave_freq=1.0,
         tip_mat=None, tip_from=1.1, twist=0.0, phase=0.0, r_end=0.0, bone=None, skin=None):
    """Curved, tapering spike / claw / tongue / branch."""
    base, tip = V(base), V(tip)
    ctrl = (base + tip) / 2 + V(bend)
    side = (tip - base).cross(V((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else V((1, 0, 0))
    pts, radii = [], []
    for i in range(n_seg + 1):
        t = i / n_seg
        p = bez(base, ctrl, tip, t)
        if wave:
            p = p + side * wave * r0 * math.sin(t * math.pi * 2 * wave_freq + phase) * t
        pts.append(p); radii.append(r_end + (r0 - r_end) * (1 - t) ** power)
    return sweep(name, pts, radii, m, n_around=n_around, flat=flat, twist=twist, tip_mat=tip_mat, tip_from=tip_from,
                 bone=bone, skin=skin)


def tattered(name, z_top, z_bot, r_top, r_bot, a0, a1, n_around, n_rings, tatter_from, m, depth_y=0.8, folds=0.04,
             thick=0.014, seed=1, closed=False, hem_mat=None, yoff=0.0, flare=0.0, tongue=(0.05, 0.12), y0=0.0, skin=None,
             bone=None, sub=1):
    """Cloth sheet (from the wraith) tapering toward the hem; strips shredded below tatter_from, pointed tongues."""
    r = random.Random(seed)
    bm = bmesh.new()
    cols = n_around if closed else n_around + 1
    grid = []
    for i in range(n_rings + 1):
        t = i / n_rings
        z = z_top + (z_bot - z_top) * t
        rad = r_top + (r_bot - r_top) * (t ** 0.9) + flare * math.sin(t * math.pi)
        row = []
        for j in range(cols):
            a = a0 + (a1 - a0) * j / n_around
            fr = rad * (1 + folds * math.sin(9 * a + 3.1 * t) * (0.3 + t) + folds * 0.6 * math.sin(17 * a) * t)
            row.append(bm.verts.new((math.cos(a) * fr, y0 + math.sin(a) * fr * depth_y + yoff * t, z + r.uniform(-0.01, 0.01) * t)))
        grid.append(row)
    hem = [1.0 if r.random() < 0.2 else tatter_from + r.random() * (1 - tatter_from) for _ in range(n_around)]
    for i in range(n_rings):
        for j in range(n_around):
            if (i + 1) / n_rings > hem[j] + 1e-6:
                continue
            j2 = (j + 1) % cols
            bm.faces.new((grid[i][j], grid[i][j2], grid[i + 1][j2], grid[i + 1][j]))
    for j in range(n_around):
        i_end = min(n_rings, int(round(hem[j] * n_rings)))
        j2 = (j + 1) % cols
        va, vb = grid[i_end][j], grid[i_end][j2]
        mid = (va.co + vb.co) / 2
        L = r.uniform(*tongue)
        mid2 = mid.copy(); mid2.z -= L * 0.5
        vm1 = bm.verts.new(va.co.lerp(mid2, 0.45) + V((0, 0, -L * 0.45)))
        vm2 = bm.verts.new(vb.co.lerp(mid2, 0.45) + V((0, 0, -L * 0.45)))
        tipv = bm.verts.new(mid + V((0, 0, -L)))
        bm.faces.new((va, vb, vm2, vm1))
        ft = bm.faces.new((vm1, vm2, tipv))
        if hem_mat is not None:
            ft.material_index = 1
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    return mesh_from_bm(bm, name, [m] + ([hem_mat] if hem_mat else []), thick=thick, sub=sub, skin=skin, bone=bone)


# ================================================================ RIG
def build_rig(bones, root_name="ROOT"):
    """bones: list of (name, head, tail, parent|None)."""
    CHAR = S["CHAR"]
    ROOT = bpy.data.objects.new("ROOT_" + S["tag"], None); CHAR.objects.link(ROOT)
    arm_d = bpy.data.armatures.new("RIG_" + S["tag"])
    ARM = bpy.data.objects.new("RIG_" + S["tag"], arm_d); CHAR.objects.link(ARM); ARM.parent = ROOT
    select_only([ARM])
    bpy.ops.object.mode_set(mode="EDIT")
    for n, h, t, p in bones:
        b = arm_d.edit_bones.new(n); b.head = V(h); b.tail = V(t)
        if p:
            b.parent = arm_d.edit_bones[p]; b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    S.update(ARM=ARM, arm_d=arm_d, ROOT=ROOT, ORDER=[b.name for b in arm_d.bones],
             REST={b.name: b.matrix_local.to_3x3() for b in arm_d.bones}, REF={}, A={})
    for pb in ARM.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ARM


def bone_head(n):
    return S["arm_d"].bones[n].head_local.copy()


def bone_tail(n):
    return S["arm_d"].bones[n].tail_local.copy()


def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def nearest_bone(p, exclude=("root",)):
    best, bd = None, 9e9
    for b in S["arm_d"].bones:
        if b.name in exclude:
            continue
        d = seg_dist(p, b.head_local, b.tail_local)
        if d < bd:
            best, bd = b.name, d
    return best


def bind(skins):
    """skins: {skin_key: (weight_fn(p)->{bone: w}, [bones])}. Bakes modifiers, joins rigid parts per bone and parents them
    to that bone, joins + weights each skin group with an Armature modifier."""
    CHAR, ARM = S["CHAR"], S["ARM"]
    parts = [o for o in CHAR.all_objects if o.type in ("MESH", "CURVE")]
    select_only(parts)
    bpy.ops.object.convert(target="MESH")
    parts = [o for o in CHAR.all_objects if o.type == "MESH"]
    groups, sk = {}, {}
    for o in parts:
        if "skin" in o.keys():
            sk.setdefault(o["skin"], []).append(o); continue
        bn = o.get("bone")
        if bn is None:
            p = o.matrix_world @ (sum((v.co for v in o.data.vertices), V()) / max(1, len(o.data.vertices)))
            bn = nearest_bone(p)
            print("WARN unassigned part", o.name, "->", bn)
        groups.setdefault(bn, []).append(o)
    tag = S["tag"]
    for bname, objs in groups.items():
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        select_only(objs)
        if len(objs) > 1:
            bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        j.name = f"SM_{tag}_{bname.replace('.', '_')}"; j.data.name = j.name
        mw = j.matrix_world.copy()
        j.parent = ARM; j.parent_type = "BONE"; j.parent_bone = bname
        bpy.context.view_layer.update()
        j.matrix_world = mw
    for key_, objs in sk.items():
        fn, bones = skins[key_]
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        select_only(objs)
        if len(objs) > 1:
            bpy.ops.object.join()
        s = bpy.context.view_layer.objects.active; s.name = f"SM_{tag}_{key_}Skin"; s.data.name = s.name
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        VG = {n: s.vertex_groups.new(name=n) for n in bones}
        for v in s.data.vertices:
            w = fn(s.matrix_world @ v.co)
            tot = sum(w.values()) or 1
            for n, x in w.items():
                if x > 1e-4:
                    VG[n].add([v.index], x / tot, "REPLACE")
        s.parent = ARM
        am = s.modifiers.new("Armature", "ARMATURE"); am.object = ARM


def chain_w(chain):
    """chain: [(z, bone), ...] descending z -> weight fn blending linearly between consecutive bones by height."""
    def fn(p):
        z = p.z
        if z >= chain[0][0]:
            return {chain[0][1]: 1.0}
        if z <= chain[-1][0]:
            return {chain[-1][1]: 1.0}
        for (z0, b0), (z1, b1) in zip(chain, chain[1:]):
            if z1 <= z <= z0:
                t = (z0 - z) / (z0 - z1)
                return {b0: 1 - t, b1: t} if b0 != b1 else {b0: 1.0}
        return {chain[-1][1]: 1.0}
    return fn


# ---------------------------------------------------------------- posing
def frame_m(a, b):
    a = V(a).normalized(); b = V(b); b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def solve_pose(spec, want_acc=False):
    """spec: {bone: ('aim', dir) | ('rot', axis, deg) | ('frame', bone_dir, ref_dir)} in model space -> local quaternions.
    'frame' orients the bone AND whatever it holds: bone axis -> bone_dir, S['REF'][bone] -> ref_dir."""
    arm_d, REST = S["arm_d"], S["REST"]
    acc, out = {}, {}
    for n in S["ORDER"]:
        b = arm_d.bones[n]
        pd = acc[b.parent.name] if b.parent else Quaternion()
        s = spec.get(n)
        rest_dir = (b.tail_local - b.head_local).normalized()
        if s is None:
            tot = pd.copy()
        elif s[0] == "rot":
            tot = pd @ Quaternion(V(s[1]).normalized(), math.radians(s[2]))
        elif s[0] == "frame":
            tot = (frame_m(s[1], s[2]) @ frame_m(rest_dir, S["REF"][n]).transposed()).to_quaternion()
        else:
            cur = pd @ rest_dir
            tot = cur.rotation_difference(V(s[1]).normalized()) @ pd
        acc[n] = tot
        r = pd.inverted() @ tot
        M3 = REST[n]
        out[n] = (M3.inverted() @ r.to_matrix() @ M3).to_quaternion()
    return (out, acc) if want_acc else out


def leg_ik(spec, loc, feet=None, sides=("L", "R"), pole=(0, -1, 0), hips="hips"):
    """2-bone IK: adds thigh/shin/foot aims to spec so feet stay planted (or reach feet[side]) while the hips move."""
    feet = feet or {}
    spec = dict(spec)
    _, acc = solve_pose(spec, want_acc=True)
    qh = acc[hips]
    hh = bone_head(hips)
    hl = V(loc.get(hips, (0, 0, 0))) if loc else V()
    for sd in sides:
        th, sh, ft = f"thigh.{sd}", f"shin.{sd}", f"foot.{sd}"
        p_hip = hh + hl + qh @ (bone_head(th) - hh)
        a = (bone_tail(th) - bone_head(th)).length
        b = (bone_tail(sh) - bone_head(sh)).length
        tgt = V(feet[sd]) if sd in feet else bone_head(ft)
        d = tgt - p_hip
        L = min(d.length, (a + b) * 0.9995)
        dn = d.normalized()
        ca = max(-1, min(1, (a * a + L * L - b * b) / (2 * a * L)))
        pl = V(pole); pl = (pl - dn * pl.dot(dn)).normalized()
        tdir = dn * ca + pl * math.sqrt(max(0, 1 - ca * ca))
        knee = p_hip + tdir * a
        spec[th] = ("aim", tdir)
        spec[sh] = ("aim", (p_hip + dn * L - knee).normalized())
        if ft not in spec:
            spec[ft] = ("aim", (bone_tail(ft) - bone_head(ft)).normalized())
    return spec


def key(action, frame, spec, loc=None, scl=None):
    ARM, REST = S["ARM"], S["REST"]
    ARM.animation_data_create(); ARM.animation_data.action = action
    q = solve_pose(spec)
    for n, qq in q.items():
        pb = ARM.pose.bones[n]
        pb.rotation_quaternion = qq
        pb.location = REST[n].inverted() @ V(loc[n]) if loc and n in loc else V((0, 0, 0))
        s = scl.get(n, 1.0) if scl else 1.0
        pb.scale = (s, s, s) if isinstance(s, (int, float)) else s
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=n)
        pb.keyframe_insert("location", frame=frame, group=n)
        pb.keyframe_insert("scale", frame=frame, group=n)


def new_action(name):
    a = bpy.data.actions.new(name); a.use_fake_user = True
    S["A"][name] = a
    return a


def stash_actions():
    ARM, A = S["ARM"], S["A"]
    for a in A.values():
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    ARM.animation_data_create()
    ARM.animation_data.action = None
    for name, a in A.items():
        tr = ARM.animation_data.nla_tracks.new(); tr.name = name
        tr.strips.new(name, int(a.frame_range[0]), a); tr.mute = True
    ARM.animation_data.action = None


def rest_pose():
    ARM = S["ARM"]
    if ARM.animation_data:
        ARM.animation_data.action = None
    for pb in ARM.pose.bones:
        pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


# ================================================================ STUDIO + RENDER (ENV collection: never exported)
def studio(glow_hex, bg="#1d2226", ground="#2a2d2c"):
    ENV = S["ENV"]
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=6, fill_type="NGON", location=(0, 0, 0))
    g = active(); g.name = "SM_Env_Ground"; g.data.materials.append(mat("MAT_Env_Ground", ground, 0, 0.9, noise_amt=0.3, noise_scale=4))
    link(g, ENV)
    world = bpy.data.worlds.new("WORLD_Studio"); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes["Background"]
    bgn.inputs["Color"].default_value = (*srgb(bg), 1); bgn.inputs["Strength"].default_value = 0.6
    tgt = bpy.data.objects.new("EMPTY_CamTarget", None); ENV.objects.link(tgt); tgt.location = (0, 0, 1.1)

    def light(name, loc, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = srgb(color); ld.size = size
        o = bpy.data.objects.new(name, ld); ENV.objects.link(o); o.location = loc
        c = o.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
        return o
    light("LGT_Key", (-3.0, -3.6, 4.4), 900, "#fff1e0", 3.5)
    light("LGT_Fill", (3.2, -3.0, 1.6), 220, "#c8d8e8", 3)
    light("LGT_Rim", (1.8, 3.4, 3.2), 450, glow_hex, 2.5)
    light("LGT_Rim2", (-2.6, 2.8, 2.0), 300, "#d8e4f0", 2.0)
    cam_d = bpy.data.cameras.new("CAM"); cam_d.lens = 70
    cam = bpy.data.objects.new("CAM_Hero", cam_d); ENV.objects.link(cam); sc.camera = cam
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.2
    S.update(cam=cam, cam_d=cam_d, tgt=tgt)


SHOTS = {
    "hero": ((-3.4, -6.4, 2.0), (0, 0, 1.12), 84),
    "front": ((0, -7.2, 1.4), (0, 0, 1.08), 62),
    "side": ((-7.2, 0, 1.4), (0, 0, 1.08), 62),
    "pose": ((-4.6, -7.4, 2.2), (0, -0.2, 1.0), 66),
    "top": ((0, -6.5, 6.5), (0, 0, 0.9), 55),
    "head": ((-1.2, -2.6, 2.1), (0, 0, 1.75), 60),
}


def render_shots(prefix, out_dir, shots, res=(900, 1000), samples=None):
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    A = S["A"]
    for sname in [s for s in shots.split(",") if s]:
        rest_pose()
        if "@" in sname:
            act, fr = sname.split("@")
            S["ARM"].animation_data.action = A[act]; sc.frame_set(int(fr))
            loc, aim, lens = SHOTS["pose"]
        else:
            sc.frame_set(0)
            loc, aim, lens = SHOTS[sname]
        S["cam"].location = loc; S["tgt"].location = aim; S["cam_d"].lens = lens
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.cycles.samples = samples or (16 if PREVIEW else 40)
        tag = sname.replace("@", "_f")
        sc.render.filepath = os.path.join(out_dir, f"{prefix}_{tag}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath)
    rest_pose(); sc.frame_set(0)


# ================================================================ MEASURE + EXPORT
def measure():
    dg = bpy.context.evaluated_depsgraph_get()
    mn, mx, tris = V((9, 9, 9)), V((-9, -9, -9)), 0
    for o in S["CHAR"].all_objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        me.calc_loop_triangles(); tris += len(me.loop_triangles)
        for v in me.vertices:
            p = ev.matrix_world @ v.co
            mn = V(map(min, mn, p)); mx = V(map(max, mx, p))
        ev.to_mesh_clear()
    print("MEASURE bbox min", tuple(round(x, 3) for x in mn), "max", tuple(round(x, 3) for x in mx), "tris", tris)
    print("MEASURE head bone", tuple(round(x, 3) for x in bone_head("head")))
    return mn, mx, tris


def export(glb):
    rest_pose(); bpy.context.scene.frame_set(0)
    for mt in bpy.data.materials:   # glTF can't carry procedural chains: flatten to the plain value
        if not mt.use_nodes:
            continue
        bsdf = mt.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        for inp_name in ("Base Color", "Normal", "Roughness"):
            for lk in list(bsdf.inputs[inp_name].links):
                mt.node_tree.links.remove(lk)
    select_only([o for o in S["CHAR"].all_objects if o.type in ("MESH", "ARMATURE", "EMPTY")])
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_apply=True, export_format="GLB",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_frame_step=1, export_lights=False, export_yup=True, export_texcoords=False,
                              export_optimize_animation_size=True)
    print("EXPORTED", glb, os.path.getsize(glb))


def run_outputs(here, prefix, glb_name, default_shots="hero,Attack@14"):
    """common tail of every hero script: save .blend, renders, export."""
    out = os.path.join(here, "renders")
    glb = os.path.normpath(os.path.join(here, "..", "..", "..", "game", glb_name))
    measure()
    if "--save-blend" in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, prefix + ".blend"))
    shots = arg_value("--shots", default_shots)
    if shots != "none":
        render_shots(prefix, out, shots)
    if not NO_EXPORT:
        export(glb)
