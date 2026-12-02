"""Ember Wraith: procedural enemy hero for Blender 4.2 (Lane Rumble, character 2).
Run:  blender -b -P build_wraith.py -- [--preview] [--shots hero,front,side,head34,Attack@14] [--export]
Outputs: ember_wraith.blend (next to this file), renders/*.png, ../../../game/ember_wraith.glb (with --export or a non-preview run).
Facing: -Y (front), Z up, 1 unit = 1 m. Origin on the ground under the character; it floats (tail tip ~0.25 m up).
Height ~2.1 m to the crown tips (the glaive's spear point reaches ~2.25 m).
Techniques reused from ../reaper/build_reaper.py: voxel-remesh unions, bone-parented rigid parts joined per bone,
procedural-weight skinning, solve_pose/key helpers, NLA-stashed actions, glTF flattening of procedural shaders.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Quaternion, noise

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
SHOTS = "hero"
for i, a in enumerate(ARGS):
    if a == "--shots" and i + 1 < len(ARGS):
        SHOTS = ARGS[i + 1]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "renders")
GLB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "game", "ember_wraith.glb"))
os.makedirs(OUT, exist_ok=True)
rng = random.Random(11)
V = Vector

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
CHAR = bpy.data.collections.new("CHAR_EmberWraith"); scene.collection.children.link(CHAR)
ENV = bpy.data.collections.new("ENV_Graveyard"); scene.collection.children.link(ENV)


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


# ---------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color, metal=0.0, rough=0.6, emit=None, strength=0.0, noise_amt=0.0, noise_scale=8.0, sheen=0.0, bump=0.25,
        alpha=1.0, coat=0.0):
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
        tex.inputs["Detail"].default_value = 8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * (1 - noise_amt) for c in color], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + noise_amt)) for c in color], 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


EMBER = srgb("#ff5a1f"); EMBER_HOT = srgb("#ffb347")
M = {
    "obsidian": mat("MAT_Wraith_Obsidian", srgb("#18151a"), 0.25, 0.3, noise_amt=0.45, noise_scale=7, bump=0.35, coat=0.4),
    "obsidian_trim": mat("MAT_Wraith_ObsidianTrim", srgb("#2e2a2c"), 0.6, 0.38, noise_amt=0.3, noise_scale=14, bump=0.15),
    "charcoal": mat("MAT_Wraith_Charcoal", srgb("#1f1b1a"), 0.0, 0.85, noise_amt=0.5, noise_scale=22, bump=0.4),
    "ash": mat("MAT_Wraith_AshCloth", srgb("#57524d"), 0.0, 0.95, noise_amt=0.45, noise_scale=12, sheen=0.3, bump=0.2),
    "ash_dark": mat("MAT_Wraith_AshClothDark", srgb("#38332f"), 0.0, 0.95, noise_amt=0.4, noise_scale=9, sheen=0.25, bump=0.2),
    "smoke": mat("MAT_Wraith_SmokeTail", srgb("#2a2523"), 0.0, 1.0, noise_amt=0.5, noise_scale=6, bump=0.3),
    "iron": mat("MAT_Wraith_Iron", srgb("#2c2826"), 1.0, 0.5, noise_amt=0.35, noise_scale=16, bump=0.08),
    "blade": mat("MAT_Wraith_Blade", srgb("#1e1b1c"), 0.85, 0.32, noise_amt=0.3, noise_scale=10, bump=0.05),
    "leather": mat("MAT_Wraith_Leather", srgb("#2e2019"), 0.0, 0.65, noise_amt=0.3, noise_scale=24),
    "ember": mat("MAT_Wraith_EmberVein", EMBER, 0, 0.5, emit=EMBER, strength=2.6),
    "ember_hot": mat("MAT_Wraith_EmberHot", EMBER_HOT, 0, 0.4, emit=EMBER_HOT, strength=3.2),
    "eye": mat("MAT_Wraith_EmberEye", EMBER_HOT, 0, 0.4, emit=srgb("#ffc061"), strength=20),
    "flame": mat("MAT_Wraith_Flame", srgb("#b03a08"), 0, 0.5, emit=srgb("#ff8c1a"), strength=1.6, alpha=0.75),
    "wisp": mat("MAT_Wraith_SmokeWisp", srgb("#2a2422"), 0, 1.0, emit=srgb("#ff4a12"), strength=0.4, alpha=0.45),
    "void": mat("MAT_Wraith_FaceVoid", (0.002, 0.001, 0.001), 0, 1.0),
}


def halo_material():
    m = bpy.data.materials.new("MAT_Wraith_EyeHalo"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*srgb("#ff6a1f"), 1); em.inputs["Strength"].default_value = 1.6
    tr = N.new("ShaderNodeBsdfTransparent")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1); ramp.color_ramp.elements[1].color = (0.6, 0.6, 0.6, 1)
    L.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    mix = N.new("ShaderNodeMixShader")
    L.new(ramp.outputs["Color"], mix.inputs["Fac"]); L.new(em.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


M["halo"] = halo_material()


# ---------------------------------------------------------------- modelling helpers
def finish(obj, m, coll=CHAR, smooth=True, sub=0, bevel=0.0, name=None):
    if name:
        obj.name = name
    obj.data.materials.clear(); obj.data.materials.append(m)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    if bevel:
        md = obj.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    if sub:
        md = obj.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    return link(obj, coll)


def cyl_between(p1, p2, r1, m, r2=None, verts=16, name="part", sub=0, bevel=0.0, coll=CHAR):
    p1, p2 = V(p1), V(p2)
    v = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r1 if r2 is None else r2, depth=v.length, location=(p1 + p2) / 2)
    o = active(); o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = V((0, 0, 1)).rotation_difference(v.normalized())
    return finish(o, m, name=name, sub=sub, bevel=bevel, coll=coll)


def sphere(loc, r, scale, m, name, sub=1, segs=24, rings=14, coll=CHAR):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    o = active(); o.scale = scale
    return finish(o, m, name=name, sub=sub, coll=coll)


def mesh_from_bm(bm, name, mats, coll=CHAR, thick=0.0, sub=0, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    if thick:
        md = o.modifiers.new("Solidify", "SOLIDIFY"); md.thickness = thick; md.offset = 0
    if sub:
        md = o.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    return o


def orient_z(d):
    """quaternion turning local +Z onto direction d"""
    return V((0, 0, 1)).rotation_difference(V(d).normalized())


def union(name, prims, m, voxel=0.006, smooth=6, coll=CHAR):
    """prims: ('ell', c, radii[, euler]) | ('elld', c, radii, zdir) | ('cap', p1, p2, r1, r2). Voxel-remeshed into one watertight mesh."""
    objs = []
    for pr in prims:
        if pr[0] in ("ell", "elld"):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=1, location=pr[1])
            o = active(); o.scale = pr[2]
            if pr[0] == "ell" and len(pr) > 3:
                o.rotation_euler = pr[3]
            elif pr[0] == "elld":
                o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(pr[3])
            objs.append(o)
        else:
            p1, p2, r1, r2 = V(pr[1]), V(pr[2]), pr[3], pr[4]
            v = p2 - p1
            bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2, depth=v.length, location=(p1 + p2) / 2)
            o = active(); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = orient_z(v); objs.append(o)
            for p, r in ((p1, r1), (p2, r2)):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r, location=p); objs.append(active())
    select_only(objs)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    u = bpy.context.view_layer.objects.active; u.name = name
    u.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    if smooth:
        sm = u.modifiers.new("Blend", "SMOOTH"); sm.factor = 0.6; sm.iterations = smooth
        bpy.ops.object.modifier_apply(modifier="Blend")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    u.data.materials.clear(); u.data.materials.append(m)
    for p in u.data.polygons:
        p.use_smooth = True
    return link(u, coll)


def carve(target, cutter, solver="EXACT"):
    md = target.modifiers.new("Carve", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter; md.solver = solver
    select_only([target])
    bpy.ops.object.modifier_apply(modifier="Carve")
    bpy.data.objects.remove(cutter, do_unlink=True)


def veins(o, scale=6.0, w_hot=0.03, w=0.075, inset=0.0035, warp=0.35, seed=0.0, zmask=None, cover=-0.15):
    """Magma cracks along the edges of a warped 3D Voronoi pattern (clustered by a low-frequency noise mask).
    The mesh is cut along the iso-lines of the crack field (marching-triangles style), so crack borders are smooth,
    then crack faces get the ember materials and sink into a V-groove. Real geometry + material slots: survives glTF."""
    me = o.data
    names = [m.name for m in me.materials]
    for k in ("ember", "ember_hot"):
        if M[k].name not in names:
            me.materials.append(M[k])
    names = [m.name for m in me.materials]
    i_em, i_hot = names.index(M["ember"].name), names.index(M["ember_hot"].name)
    off = V((seed * 3.17, seed * 1.31, seed * 2.03))

    def field(c):  # ~distance to the nearest crack (noise units); large where masked out
        if zmask and not (zmask[0] <= c.z <= zmask[1]):
            return 9.0
        q = c * scale + off
        q = q + noise.noise_vector(q * 0.45) * warp * 2.0
        d, _ = noise.voronoi(q)
        e = d[1] - d[0]
        mk = noise.noise(c * 2.2 + off * 0.7)            # -1..1: cluster the cracks, leave clean obsidian areas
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


def sweep(name, pts, radii, m, n_around=12, flat=1.0, twist=0.0, lobes=0, lobe_amp=0.0, tip_mat=None, tip_from=1.1,
          coll=CHAR, smooth=True, cap=True):
    """Tube along a polyline with a parallel-transported frame. radius 0 -> pointed end."""
    bm = bmesh.new(); rings = []
    N = len(pts)
    tans = [(pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(N)]
    ref = V((0, 0, 1)) if abs(tans[0].z) < 0.9 else V((1, 0, 0))
    a = tans[0].cross(ref).normalized()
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
    return mesh_from_bm(bm, name, mats, coll=coll, smooth=smooth)


def bez(p0, c, p2, t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2


def horn(name, base, tip, r0, m, bend=(0, 0, 0), n_seg=10, n_around=10, power=1.0, flat=1.0, wave=0.0, wave_freq=1.0,
         tip_mat=None, tip_from=1.1, twist=0.0, phase=0.0, coll=CHAR):
    """Curved, tapering spike / claw / flame tongue."""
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
        pts.append(p); radii.append(r0 * (1 - t) ** power)
    return sweep(name, pts, radii, m, n_around=n_around, flat=flat, twist=twist, tip_mat=tip_mat, tip_from=tip_from, coll=coll)


def tattered(name, z_top, z_bot, r_top, r_bot, a0, a1, n_around, n_rings, tatter_from, m, depth_y=0.75, folds=0.035,
             thick=0.012, seed=1, closed=False, hem_mat=None, yoff=0.0, flare=0.0, tongue=(0.06, 0.14)):
    """Cloth sheet (from build_reaper.tattered) tapering toward the hem; strips shredded below tatter_from,
    the last face of every strip smoulders (hem_mat)."""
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
            x = math.cos(a) * fr
            y = math.sin(a) * fr * depth_y + yoff * t
            row.append(bm.verts.new((x, y, z + r.uniform(-0.01, 0.01) * t)))
        grid.append(row)
    hem = []
    for j in range(n_around):
        hem.append(1.0 if r.random() < 0.15 else tatter_from + r.random() * (1 - tatter_from))
    for i in range(n_rings):
        for j in range(n_around):
            if (i + 1) / n_rings > hem[j] + 1e-6:
                continue
            j2 = (j + 1) % cols
            bm.faces.new((grid[i][j], grid[i][j2], grid[i + 1][j2], grid[i + 1][j]))
    for j in range(n_around):  # pointed flame-tongue tip on every strip, smouldering at the very end
        i_end = min(n_rings, int(round(hem[j] * n_rings)))
        j2 = (j + 1) % cols
        va, vb = grid[i_end][j], grid[i_end][j2]
        mid = (va.co + vb.co) / 2
        L = r.uniform(*tongue)
        mid2 = mid.copy(); mid2.z -= L * 0.5
        vm1 = bm.verts.new(va.co.lerp(mid2, 0.45) + Vector((0, 0, -L * 0.45)))
        vm2 = bm.verts.new(vb.co.lerp(mid2, 0.45) + Vector((0, 0, -L * 0.45)))
        tipv = bm.verts.new(mid + Vector((0, 0, -L)))
        bm.faces.new((va, vb, vm2, vm1))
        ft = bm.faces.new((vm1, vm2, tipv))
        if hem_mat is not None:
            ft.material_index = 1
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    o = mesh_from_bm(bm, name, [m] + ([hem_mat] if hem_mat else []), thick=thick, sub=1)
    d = o.modifiers.new("Folds", "DISPLACE")
    tex = bpy.data.textures.new(name + "_tex", "CLOUDS"); tex.noise_scale = 0.25
    d.texture = tex; d.strength = 0.03; d.mid_level = 0.5
    o.modifiers.move(len(o.modifiers) - 1, 0)
    return o


# ================================================================ LAYOUT (model space, metres)
H = V((0, -0.10, 1.83))                 # head centre (hunched forward)
CROWN_C = H + V((0, 0.015, 0.085))
R_SH, R_EL, R_WR = V((-0.36, 0.0, 1.53)), V((-0.48, 0.04, 1.19)), V((-0.53, -0.26, 1.12))
L_SH, L_EL, L_WR = V((0.36, 0.0, 1.53)), V((0.50, 0.05, 1.20)), V((0.55, -0.06, 0.90))
TAIL_P = [V((0, 0.02, 1.02)), V((0.04, -0.05, 0.72)), V((-0.05, 0.07, 0.46)), V((0.05, 0.2, 0.25))]  # cubic bezier


def tail_point(t):
    p0, p1, p2, p3 = TAIL_P
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


# ================================================================ TORSO: cracked obsidian shell
torso = union("SM_Wraith_Torso", [
    ("ell", (0, -0.01, 1.46), (0.22, 0.15, 0.17)),            # chest barrel
    ("ell", (0.11, -0.07, 1.47), (0.11, 0.08, 0.11)), ("ell", (-0.11, -0.07, 1.47), (0.11, 0.08, 0.11)),  # chest plates
    ("ell", (0, 0.07, 1.53), (0.19, 0.12, 0.14)),             # hunched upper back
    ("ell", (0.25, 0.0, 1.55), (0.1, 0.1, 0.08)), ("ell", (-0.25, 0.0, 1.55), (0.1, 0.1, 0.08)),  # shoulder mass
    ("ell", (0, -0.01, 1.30), (0.16, 0.12, 0.12)),            # ribcage
    ("ell", (0, 0.0, 1.17), (0.125, 0.1, 0.1)),               # waist
    ("ell", (0, 0.1, 1.38), (0.05, 0.05, 0.18)),              # spine ridge
], M["obsidian"], voxel=0.0095, smooth=6)
# burning heart: a jagged hole in the sternum with a molten core inside
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.062, location=(0, -0.165, 1.43))
c = active(); c.scale = (1.0, 0.9, 1.25); carve(torso, c)
veins(torso, scale=5.0, w_hot=0.016, w=0.045, seed=1)
sphere((0, -0.125, 1.43), 0.055, (1, 0.8, 1.2), M["ember_hot"], "SM_Wraith_HeartCore", sub=1)
for k in range(6):  # ribs of the heart cage
    a = -0.9 + k * 0.36
    horn("SM_Wraith_HeartRib", (0.075 * math.sin(a) * 1.4, -0.14, 1.43 + 0.08 * math.cos(a)), (0.02 * math.sin(a), -0.19, 1.43 + 0.02 * math.cos(a)),
         0.012, M["obsidian_trim"], n_seg=5, n_around=6)
# back collar spikes (silhouette behind the head)
for sx in (-1, 1):
    for k, (x, l) in enumerate(((0.08, 0.3), (0.17, 0.24), (0.25, 0.17))):
        b0 = V((x * sx, 0.1, 1.6 - 0.02 * k))
        horn("SM_Wraith_CollarSpike", b0, b0 + V((0.06 * sx, 0.12 + 0.02 * k, l)), 0.03, M["obsidian"], bend=(0.02 * sx, 0.05, 0),
             tip_mat=M["ember"], tip_from=0.75, flat=0.6, n_seg=8)
# waist: belt + fauld of downward obsidian blades (flame-shape skirt)
bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.022, location=(0, 0.0, 1.14))
b = active(); b.scale = (1.0, 0.8, 1.0); finish(b, M["iron"], name="SM_Wraith_Belt")
sphere((0, -0.122, 1.14), 0.026, (1.2, 0.6, 1.0), M["ember_hot"], "SM_Wraith_BeltGem", sub=1)
for k in range(12):
    a = 2 * math.pi * k / 12 + 0.13
    base = V((math.cos(a) * 0.14, math.sin(a) * 0.115, 1.14))
    out = V((math.cos(a), math.sin(a) * 0.82, 0))
    L = 0.3 if k % 2 == 0 else 0.22
    horn("SM_Wraith_Fauld", base, base + out * 0.13 + V((0, 0, -L)), 0.058, M["obsidian"], bend=out * 0.03, flat=0.3,
         n_seg=8, n_around=12, power=0.8, tip_mat=M["ember"], tip_from=0.8)

# neck: sinewy charcoal column
union("SM_Wraith_Neck", [("cap", (0, -0.02, 1.56), (0, -0.08, 1.72), 0.05, 0.04),
                         ("cap", (0.03, -0.03, 1.57), (0.015, -0.07, 1.7), 0.022, 0.018),
                         ("cap", (-0.03, -0.03, 1.57), (-0.015, -0.07, 1.7), 0.022, 0.018)], M["charcoal"], voxel=0.0075, smooth=4)

# ================================================================ HEAD: hollow face plate, ember eyes, flame crown
helm = union("SM_Wraith_Helm", [
    ("ell", H + V((0, 0.015, 0.02)), (0.1, 0.115, 0.115)),        # dome
    ("ell", H + V((0, -0.055, -0.02)), (0.088, 0.065, 0.115)),    # face plate
    ("ell", H + V((0, -0.088, 0.035)), (0.098, 0.03, 0.026)),     # heavy brow
    ("ell", H + V((0.07, -0.05, -0.06)), (0.028, 0.05, 0.075), (0.0, -0.25, 0)),   # cheek blades
    ("ell", H + V((-0.07, -0.05, -0.06)), (0.028, 0.05, 0.075), (0.0, 0.25, 0)),
    ("ell", H + V((0, -0.11, 0.005)), (0.012, 0.02, 0.05)),       # nose ridge
], M["obsidian"], voxel=0.0056, smooth=5)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.068, location=H + V((0, -0.128, -0.035)))
c = active(); c.scale = (1.0, 0.82, 1.3); carve(helm, c)   # the hollow face
veins(helm, scale=8, w_hot=0.012, w=0.034, inset=0.002, seed=4)
sphere(H + V((0, -0.068, -0.03)), 0.06, (1.0, 0.25, 1.25), M["void"], "SM_Wraith_FaceVoid", sub=1)
for sx in (-1, 1):
    e1 = sphere(H + V((0.033 * sx, -0.08, 0.006)), 0.011, (1.7, 0.6, 0.5), M["eye"], "SM_Wraith_Eye", sub=1, segs=16, rings=10)
    e2 = sphere(H + V((0.033 * sx, -0.082, 0.006)), 0.017, (1.6, 0.6, 0.65), M["halo"], "SM_Wraith_EyeHalo", sub=1, segs=16, rings=10)
    for e_ in (e1, e2):
        e_.rotation_euler = (0, math.radians(-22 * sx), 0)   # slanted, angry slits
    ld = bpy.data.lights.new("LGT_EyeGlow", "POINT"); ld.energy = 0.35; ld.color = srgb("#ff8a3a"); ld.shadow_soft_size = 0.005
    lo = bpy.data.objects.new("LGT_EyeGlow", ld); CHAR.objects.link(lo); lo.location = H + V((0.034 * sx, -0.09, 0.0))
    for k in range(2):  # upper fangs hanging from the rim
        x = (0.018 + 0.026 * k) * sx
        horn("SM_Wraith_HelmFang", H + V((x, -0.105, -0.075)), H + V((x * 0.9, -0.11, -0.11 + 0.012 * k)), 0.008, M["obsidian_trim"],
             n_seg=5, n_around=6)
# jaw: jagged lower plate with fangs, hinged under the cheeks
JAW_HINGE = H + V((0, -0.015, -0.075))
jaw = union("SM_Wraith_Jaw", [
    ("ell", H + V((0, -0.075, -0.13)), (0.055, 0.035, 0.026)),
    ("ell", H + V((0, -0.095, -0.145)), (0.02, 0.02, 0.02)),
    ("ell", H + V((0.052, -0.04, -0.11)), (0.018, 0.045, 0.028), (0.3, 0, 0)),
    ("ell", H + V((-0.052, -0.04, -0.11)), (0.018, 0.045, 0.028), (0.3, 0, 0)),
], M["obsidian"], voxel=0.005, smooth=4)
for k, x in enumerate((-0.036, -0.013, 0.013, 0.036)):
    horn("SM_Wraith_JawFang", H + V((x, -0.092 + abs(x) * 0.5, -0.115)), H + V((x * 0.9, -0.098 + abs(x) * 0.5, -0.08 + 0.008 * (k % 2))),
         0.0085, M["obsidian_trim"], n_seg=5, n_around=6)
# crown: obsidian band + ring of flame-shaped spikes with glowing tips
bpy.ops.mesh.primitive_torus_add(major_radius=0.104, minor_radius=0.016, location=CROWN_C)
cb = active(); cb.scale = (1.0, 1.08, 0.9); finish(cb, M["obsidian_trim"], name="SM_Wraith_CrownBand", bevel=0.0)
CROWN = [  # (angle deg around Z, 0 = +X, -90 = front), length, outward lean
    (-90, 0.27, 0.15), (-62, 0.17, 0.35), (-118, 0.17, 0.35), (-38, 0.22, 0.45), (-142, 0.22, 0.45),
    (-12, 0.15, 0.6), (-168, 0.15, 0.6), (20, 0.2, 0.55), (160, 0.2, 0.55), (55, 0.24, 0.5), (125, 0.24, 0.5), (90, 0.3, 0.45)]
for k, (deg, L, lean) in enumerate(CROWN):
    a = math.radians(deg)
    out = V((math.cos(a), math.sin(a) * 1.08, 0))
    base = CROWN_C + out * 0.1 + V((0, 0, -0.005))
    tip = base + (out * lean + V((0, 0.08, 1))).normalized() * L * 0.85
    horn(f"SM_Wraith_CrownSpike{k}", base, tip, 0.024 + 0.025 * L, M["obsidian"], bend=out * 0.025 + V((0, 0.02, 0)),
         wave=0.9, wave_freq=1.0, phase=k, flat=0.55, n_seg=10, n_around=10, power=1.1, tip_mat=M["ember_hot"], tip_from=0.62)
for k in range(6):  # small flame tongues licking up between the spikes
    a = math.radians(-150 + k * 60 + 15)
    out = V((math.cos(a), math.sin(a), 0))
    base = CROWN_C + out * 0.07 + V((0, 0, 0.02))
    horn(f"SM_Wraith_CrownFlame{k}", base, base + V((out.x * 0.04, out.y * 0.04 + 0.03, 0.16 + 0.04 * (k % 2))), 0.022,
         M["flame"], wave=1.6, wave_freq=1.2, phase=k * 1.7, n_seg=10, n_around=8, power=1.2)

# stylised read: the whole head group is scaled up about the head centre
HS = 1.15
_S = Matrix.Translation(H) @ Matrix.Scale(HS, 4) @ Matrix.Translation(-H)
for o in [o for o in CHAR.objects if o.name.startswith(("SM_Wraith_Helm", "SM_Wraith_Eye", "SM_Wraith_FaceVoid", "SM_Wraith_Jaw",
                                                         "SM_Wraith_Crown", "LGT_EyeGlow"))]:
    o.matrix_world = _S @ o.matrix_world
JAW_HINGE = _S @ JAW_HINGE; CROWN_C = _S @ CROWN_C; JAW_TIP = _S @ (H + V((0, -0.095, -0.14)))

# ================================================================ SHOULDERS: wide burning pauldrons
for sx, side in ((1, "L"), (-1, "R")):
    p = union(f"SM_Wraith_Pauldron_{side}", [
        ("ell", (0.37 * sx, 0.0, 1.63), (0.17, 0.155, 0.09), (0, 0.35 * sx, 0)),
        ("ell", (0.44 * sx, 0.0, 1.55), (0.145, 0.145, 0.07), (0, 0.6 * sx, 0)),
        ("ell", (0.48 * sx, 0.0, 1.47), (0.11, 0.125, 0.055), (0, 0.85 * sx, 0)),
        ("ell", (0.35 * sx, 0.0, 1.71), (0.1, 0.035, 0.04), (0, 0.3 * sx, 0)),   # crest
    ], M["obsidian"], voxel=0.0088, smooth=5)
    veins(p, scale=6.0, w_hot=0.016, w=0.045, seed=7 + sx)
    for k, (dy, ang, L) in enumerate(((-0.08, 0.55, 0.24), (0.0, 0.35, 0.36), (0.08, 0.6, 0.26), (0.0, 0.9, 0.18))):
        base = V((0.4 * sx + (0.06 * sx if k == 3 else 0), dy, 1.69 - (0.06 if k == 3 else 0)))
        tip = base + V((math.sin(ang) * sx * L, dy * 0.5 + 0.03, math.cos(ang) * L))
        horn(f"SM_Wraith_ShoulderSpike_{side}{k}", base, tip, 0.04, M["obsidian"], bend=(0.03 * sx, 0.03, -0.02), wave=0.6,
             phase=k + sx, flat=0.6, n_seg=10, n_around=10, tip_mat=M["ember_hot"], tip_from=0.7)
    for k in range(6):  # flames rising off the shoulders
        r = random.Random(30 + k + (sx > 0) * 10)
        base = V((sx * (0.3 + 0.045 * k), r.uniform(-0.07, 0.07), 1.7 - 0.025 * k))
        L = r.uniform(0.22, 0.42)
        horn(f"SM_Wraith_ShoulderFlame_{side}{k}", base, base + V((sx * r.uniform(0.0, 0.08), r.uniform(0.0, 0.08), L)), r.uniform(0.03, 0.05),
             M["flame"], wave=1.5, wave_freq=r.uniform(0.8, 1.4), phase=r.uniform(0, 6), n_seg=12, n_around=8, power=1.3)

# ================================================================ ARMS: long gaunt arms, clawed gauntlets
for side, sh, el, wr in (("R", R_SH, R_EL, R_WR), ("L", L_SH, L_EL, L_WR)):
    sx = -1 if side == "R" else 1
    d_up = (el - sh).normalized(); d_fo = (wr - el).normalized()
    union(f"SM_Wraith_UpperArm_{side}", [("cap", sh, el, 0.05, 0.034),
                                         ("cap", sh.lerp(el, 0.1) + V((0, -0.025, 0)), el.lerp(sh, 0.15) + V((0, -0.02, 0)), 0.03, 0.02)],
          M["charcoal"], voxel=0.0075, smooth=4)
    horn(f"SM_Wraith_ElbowSpike_{side}", el, el + (d_up * 0.6 - d_fo * 0.4 + V((0.3 * sx, 0.5, 0))).normalized() * 0.15, 0.03,
         M["obsidian"], bend=(0, 0.02, -0.02), n_seg=8, tip_mat=M["ember"], tip_from=0.75)
    sphere(el, 0.042, (1, 1, 1), M["obsidian_trim"], f"SM_Wraith_Elbow_{side}", sub=1)
    g = union(f"SM_Wraith_Gauntlet_{side}", [("cap", el.lerp(wr, 0.18), wr, 0.05, 0.043),
                                              ("elld", el.lerp(wr, 0.8), (0.068, 0.064, 0.06), d_fo),
                                              ("elld", el.lerp(wr, 0.45), (0.058, 0.056, 0.09), d_fo)], M["obsidian"], voxel=0.0062, smooth=4)
    veins(g, scale=9, w_hot=0.018, w=0.05, inset=0.0025, seed=13 + sx)
    perp = d_fo.cross(V((0, 0, 1))).normalized() * sx
    for k in range(3):  # cuff spikes sweeping back toward the elbow
        b0 = el.lerp(wr, 0.55 + 0.15 * k) + perp * 0.05
        horn(f"SM_Wraith_CuffSpike_{side}", b0, b0 - d_fo * 0.11 + perp * 0.06 + V((0, 0, 0.02)), 0.02, M["obsidian"], n_seg=6, n_around=8,
             tip_mat=M["ember"], tip_from=0.7)
    # hand: palm + four long claws (+ thumb). Right claws wrap the glaive shaft, left claws splay.
    sphere(wr + d_fo * 0.04, 0.042, (1, 1, 1), M["obsidian_trim"], f"SM_Wraith_Palm_{side}", sub=1, segs=16, rings=10)
    palm = bpy.context.active_object; palm.rotation_mode = "QUATERNION"; palm.rotation_quaternion = orient_z(d_fo); palm.scale = (1.0, 0.65, 1.2)

hR = (R_WR - R_EL).normalized()
_v = V((-0.15, 0.05, 1.0))
S_REST = (_v - hR * _v.dot(hR)).normalized()     # glaive shaft axis, perpendicular to the right hand
GRIP = R_WR + hR * 0.075
Q_R = S_REST.cross(hR).normalized()
for k, off in enumerate((-0.045, -0.015, 0.015, 0.045)):  # right claws curl around the shaft
    pts, radii = [], []
    for i in range(9):
        t = i / 8
        ang = math.radians(150 - 290 * t)
        rad = 0.034 + 0.012 * (1 - t)
        pts.append(GRIP + S_REST * off + (hR * math.cos(ang) + Q_R * math.sin(ang)) * rad - hR * 0.012 * (1 - t))
        radii.append(0.011 * (1 - t) ** 0.8)
    sweep(f"SM_Wraith_Claw_R{k}", pts, radii, M["obsidian_trim"], n_around=8, tip_mat=M["ember_hot"], tip_from=0.8)
horn("SM_Wraith_Thumb_R", R_WR + hR * 0.03 - Q_R * 0.03, GRIP - Q_R * 0.045 + S_REST * 0.03 + hR * 0.02, 0.012, M["obsidian_trim"], n_seg=6, n_around=8)
hL = (L_WR - L_EL).normalized()
sL = hL.cross(V((0, 1, 0))).normalized()
for k, off in enumerate((-0.03, -0.01, 0.01, 0.03)):  # left claws: long, splayed, hooked
    k1 = L_WR + hL * 0.065 + sL * off
    tip = k1 + hL * 0.13 + sL * off * 1.6 + V((0, -0.06, 0))
    horn(f"SM_Wraith_Claw_L{k}", k1, tip, 0.012, M["obsidian_trim"], bend=V((0, 0.03, 0)) - hL * 0.0, n_seg=8, n_around=8,
         tip_mat=M["ember_hot"], tip_from=0.78, power=0.8)
horn("SM_Wraith_Thumb_L", L_WR + hL * 0.03 + V((0, -0.035, 0)), L_WR + hL * 0.1 + V((-0.02, -0.08, 0.0)), 0.012, M["obsidian_trim"], n_seg=6, n_around=8)

# ================================================================ LOWER BODY: tapering robe + smoke tail (no legs)
tattered("SM_Wraith_Robe", 1.16, 0.62, 0.135, 0.075, 0, 2 * math.pi, 40, 16, 0.35, M["ash"], depth_y=0.85, folds=0.07, seed=3,
         closed=True, hem_mat=M["ember"], yoff=0.05, flare=0.075, tongue=(0.08, 0.17))
tattered("SM_Wraith_TabardFront", 1.12, 0.6, 0.15, 0.1, math.radians(-122), math.radians(-58), 9, 14, 0.5, M["ash_dark"],
         depth_y=0.9, folds=0.05, seed=5, hem_mat=M["ember"], flare=0.08, tongue=(0.1, 0.18))
tattered("SM_Wraith_TabardBack", 1.12, 0.52, 0.155, 0.11, math.radians(45), math.radians(135), 11, 16, 0.45, M["ash_dark"],
         depth_y=0.9, folds=0.05, seed=9, hem_mat=M["ember"], yoff=0.1, flare=0.085, tongue=(0.1, 0.2))
pts, radii = [], []
for i in range(41):
    t = i / 40
    pts.append(tail_point(t)); radii.append(0.135 * (1 - t) ** 0.75)
tail = sweep("SM_Wraith_Tail", pts, radii, M["smoke"], n_around=30, twist=7.0, lobes=5, lobe_amp=0.3)
sub_m = tail.modifiers.new("Sub", "SUBSURF"); sub_m.levels = sub_m.render_levels = 1
select_only([tail]); bpy.ops.object.modifier_apply(modifier="Sub")
veins(tail, scale=6, w_hot=0.01, w=0.03, inset=0.002, seed=21, zmask=(0.2, 0.66))
for k in range(4):  # translucent smoke ribbons spiralling down the tail
    pts, radii = [], []
    for i in range(25):
        t = i / 24
        c0 = tail_point(0.25 + 0.72 * t)
        a = k * math.pi / 2 + t * 5.0
        rr = 0.13 * (1 - t) + 0.03
        pts.append(c0 + V((math.cos(a) * rr, math.sin(a) * rr, 0)))
        radii.append(0.018 * math.sin(math.pi * min(1, t * 1.1 + 0.05)) + 0.002)
    sweep(f"SM_Wraith_TailWisp{k}", pts, radii, M["wisp"], n_around=6, flat=0.4)

# ================================================================ WEAPON: jagged ember cleaver-glaive (held in hand.R)
GLV = bpy.data.collections.new("CHAR_EmberWraith_Glaive"); CHAR.children.link(GLV)
shaft_bot = GRIP - S_REST * 0.6
shaft_top = GRIP + S_REST * 1.0
cyl_between(shaft_bot, shaft_top, 0.021, M["iron"], verts=12, name="SM_Glaive_Shaft", coll=GLV)
for k, u in enumerate((-0.12, -0.08, 0.08, 0.12, 0.5, 0.92)):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.007, location=GRIP + S_REST * u)
    t_o = active(); t_o.rotation_mode = "QUATERNION"; t_o.rotation_quaternion = orient_z(S_REST)
    finish(t_o, M["obsidian_trim"] if k < 4 else M["ember"], name="SM_Glaive_Band", coll=GLV)
for k in range(6):  # leather grip wrap
    bpy.ops.mesh.primitive_torus_add(major_radius=0.024, minor_radius=0.006, location=GRIP + S_REST * (-0.05 + k * 0.02))
    t_o = active(); t_o.rotation_mode = "QUATERNION"; t_o.rotation_quaternion = orient_z(S_REST)
    finish(t_o, M["leather"], name="SM_Glaive_Wrap", coll=GLV)
horn("SM_Glaive_Pommel", shaft_bot + S_REST * 0.02, shaft_bot - S_REST * 0.14, 0.03, M["obsidian"], n_seg=6, n_around=8, coll=GLV,
     tip_mat=M["ember"], tip_from=0.6)
O_DIR = V((-1, 0, 0)); O_DIR = (O_DIR - S_REST * O_DIR.dot(S_REST)).normalized()   # blade points away from the body
N_DIR = S_REST.cross(O_DIR).normalized()
B0 = GRIP + S_REST * 0.5


def blade_pt(u, v, w=0.0):
    return B0 + S_REST * u + O_DIR * v + N_DIR * w


OUTLINE = [(0.0, 0.0), (-0.06, 0.1), (-0.13, 0.17), (-0.03, 0.2), (0.05, 0.27), (0.09, 0.25), (0.15, 0.32), (0.19, 0.3),
           (0.26, 0.37), (0.3, 0.34), (0.37, 0.39), (0.42, 0.35), (0.5, 0.37), (0.6, 0.3), (0.69, 0.19), (0.76, 0.05),
           (0.8, -0.03), (0.68, 0.03), (0.58, 0.07), (0.52, 0.03), (0.46, -0.01)]


def extrude_outline(outline, name, m, thick, w0=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new(blade_pt(u, v, w0 - thick / 2)) for u, v in outline]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    ext = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext, vec=N_DIR * thick)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_from_bm(bm, name, [m], coll=GLV, smooth=False)
    bv = o.modifiers.new("Bevel", "BEVEL"); bv.width = min(0.004, thick * 0.3); bv.segments = 2; bv.limit_method = "ANGLE"
    return o


extrude_outline(OUTLINE, "SM_Glaive_Blade", M["blade"], 0.034)
# molten crack down the middle of both faces + glowing teeth tips
crng = random.Random(5)
for w0 in (-0.0172, 0.0172):
    pts, radii = [], []
    for i in range(15):
        t = i / 14
        u = 0.02 + 0.66 * t
        v = 0.13 + 0.09 * math.sin(t * math.pi) - 0.1 * t * t + crng.uniform(-0.02, 0.02)
        pts.append(blade_pt(u, v, w0)); radii.append(0.009 * math.sin(math.pi * (0.08 + 0.84 * t)) + 0.002)
    sweep("SM_Glaive_EmberCrack", pts, radii, M["ember_hot"], n_around=6, flat=0.35, coll=GLV)
    for k in range(5):  # side cracks branching toward the teeth
        t0 = 0.15 + 0.15 * k
        u0, v0 = 0.02 + 0.66 * t0, 0.13 + 0.09 * math.sin(t0 * math.pi) - 0.1 * t0 * t0
        horn("SM_Glaive_EmberCrack", blade_pt(u0, v0, w0), blade_pt(u0 + 0.04, v0 + 0.13 + crng.uniform(-0.02, 0.02), w0), 0.006,
             M["ember"], n_seg=4, n_around=6, flat=0.35, wave=1.0, coll=GLV)
for i in range(4, 13):
    u, v = OUTLINE[i]
    if i % 2 == 0:
        horn("SM_Glaive_ToothGlow", blade_pt(u - 0.012, v - 0.03), blade_pt(u, v - 0.003), 0.007, M["ember_hot"], n_seg=3, n_around=6, coll=GLV)
horn("SM_Glaive_BackHook", B0 + S_REST * 0.36, B0 + S_REST * 0.44 - O_DIR * 0.18, 0.035, M["blade"], bend=S_REST * -0.05,
     n_seg=8, n_around=4, flat=0.35, coll=GLV, tip_mat=M["ember"], tip_from=0.7)
for k in range(5):  # short chain + ember charm hanging from the head
    bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.003,
                                     location=B0 + S_REST * 0.02 - O_DIR * 0.02 + V((0, 0, -0.024 * k)), rotation=(0, (k % 2) * math.pi / 2, 0))
    finish(active(), M["iron"], name="SM_Glaive_Chain", coll=GLV)
sphere(B0 + S_REST * 0.02 - O_DIR * 0.02 + V((0, 0, -0.135)), 0.016, (1, 1, 1.4), M["ember_hot"], "SM_Glaive_Charm", sub=1, coll=GLV)

# ================================================================ ROOT
ROOT = bpy.data.objects.new("ROOT_EmberWraith", None); CHAR.objects.link(ROOT)
for o in list(CHAR.all_objects):
    if o is not ROOT and o.parent is None:
        o.parent = ROOT
scene.render.fps = 30
bpy.context.view_layer.update()

# ================================================================ RIG (21 bones, model space)
arm_d = bpy.data.armatures.new("RIG_EmberWraith")
ARM = bpy.data.objects.new("RIG_EmberWraith", arm_d); CHAR.objects.link(ARM); ARM.parent = ROOT
select_only([ARM])
bpy.ops.object.mode_set(mode="EDIT")
EB = arm_d.edit_bones


def bone(name, head, tail, parent=None):
    b = EB.new(name); b.head = head; b.tail = tail
    if parent:
        b.parent = EB[parent]; b.use_connect = False
    return b


bone("root", (0, 0, 0), (0, 0.25, 0))
bone("hips", (0, 0, 1.04), (0, 0, 1.2), "root")
bone("spine", (0, 0, 1.2), (0, 0.01, 1.38), "hips")
bone("chest", (0, 0.01, 1.38), (0, -0.02, 1.58), "spine")
bone("neck", (0, -0.02, 1.58), (0, -0.07, 1.71), "chest")
bone("head", (0, -0.07, 1.71), (0, -0.11, 1.97), "neck")
bone("jaw", JAW_HINGE, JAW_TIP, "head")
bone("crown", CROWN_C, CROWN_C + V((0, 0.02, 0.18)), "head")
for side, sx, sh, el, wr in (("R", -1, R_SH, R_EL, R_WR), ("L", 1, L_SH, L_EL, L_WR)):
    bone(f"shoulder.{side}", (0.07 * sx, 0.0, 1.52), sh, "chest")
    bone(f"flame.{side}", V((0.38 * sx, 0, 1.68)), V((0.4 * sx, 0.02, 1.95)), f"shoulder.{side}")
    bone(f"upperarm.{side}", sh, el, f"shoulder.{side}")
    bone(f"forearm.{side}", el, wr, f"upperarm.{side}")
    bone(f"hand.{side}", wr, wr + (wr - el).normalized() * 0.1, f"forearm.{side}")
TB = [tail_point(t) for t in (0.0, 0.36, 0.68, 1.0)]
bone("tail.01", TB[0], TB[1], "hips")
bone("tail.02", TB[1], TB[2], "tail.01")
bone("tail.03", TB[2], TB[3], "tail.02")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()
BONES = list(arm_d.bones)
print("BONES", len(BONES), [b.name for b in BONES])

# ---------- bake modifiers to plain meshes
parts = [o for o in CHAR.all_objects if o.type in ("MESH", "CURVE")]
select_only(parts)
bpy.ops.object.convert(target="MESH")
parts = [o for o in CHAR.all_objects if o.type == "MESH"]

SKIN_TORSO = ("SM_Wraith_Torso",)
SKIN_CLOTH = ("SM_Wraith_Robe", "SM_Wraith_Tabard", "SM_Wraith_Tail")


def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def pick_bone(o, p):
    n = o.name
    if n.startswith("SM_Glaive"):
        return "hand.R"
    if n.startswith(("SM_Wraith_Jaw",)):
        return "jaw"
    if n.startswith(("SM_Wraith_Crown",)):
        return "crown"
    if n.startswith(("SM_Wraith_Helm", "SM_Wraith_Eye", "SM_Wraith_FaceVoid")):
        return "head"
    if n.startswith("SM_Wraith_Neck"):
        return "neck"
    if n.startswith("SM_Wraith_ShoulderFlame"):
        return "flame.L" if p.x > 0 else "flame.R"
    if n.startswith(("SM_Wraith_Pauldron", "SM_Wraith_ShoulderSpike")):
        return "shoulder.L" if p.x > 0 else "shoulder.R"
    if n.startswith(("SM_Wraith_Belt", "SM_Wraith_Fauld")):
        return "hips"
    if n.startswith(("SM_Wraith_Heart", "SM_Wraith_CollarSpike")):
        return "chest"
    if n.startswith(("SM_Wraith_Claw", "SM_Wraith_Thumb", "SM_Wraith_Palm")):
        return "hand.L" if p.x > 0 else "hand.R"
    if n.startswith(("SM_Wraith_Gauntlet", "SM_Wraith_CuffSpike", "SM_Wraith_ElbowSpike", "SM_Wraith_Elbow")):
        return "forearm.L" if p.x > 0 else "forearm.R"
    if n.startswith("SM_Wraith_UpperArm"):
        return "upperarm.L" if p.x > 0 else "upperarm.R"
    best, bd = "chest", 9e9
    for b in BONES:
        if b.name == "root":
            continue
        d = seg_dist(p, b.head_local, b.tail_local)
        if d < bd:
            best, bd = b.name, d
    return best


groups, torso_objs, cloth_objs = {}, [], []
for o in parts:
    if o.name.startswith(SKIN_TORSO):
        torso_objs.append(o); continue
    if o.name.startswith(SKIN_CLOTH):
        cloth_objs.append(o); continue
    p = o.matrix_world @ (sum((v.co for v in o.data.vertices), V()) / max(1, len(o.data.vertices)))
    groups.setdefault(pick_bone(o, p), []).append(o)

for bname, objs in groups.items():
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    select_only(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = f"SM_Wraith_{bname.replace('.', '_')}"
    j.data.name = j.name
    mw = j.matrix_world.copy()
    j.parent = ARM; j.parent_type = "BONE"; j.parent_bone = bname
    bpy.context.view_layer.update()
    j.matrix_world = mw

for lo in [o for o in CHAR.all_objects if o.type == "LIGHT"]:
    mw = lo.matrix_world.copy(); lo.parent = ARM; lo.parent_type = "BONE"; lo.parent_bone = "head"
    bpy.context.view_layer.update(); lo.matrix_world = mw


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def skin(objs, name, weight_fn, bones):
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    select_only(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    s = bpy.context.view_layer.objects.active; s.name = name; s.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    VG = {n: s.vertex_groups.new(name=n) for n in bones}
    for v in s.data.vertices:
        w = weight_fn(s.matrix_world @ v.co)
        tot = sum(w.values()) or 1
        for n, x in w.items():
            if x > 1e-4:
                VG[n].add([v.index], x / tot, "REPLACE")
    s.parent = ARM
    am = s.modifiers.new("Armature", "ARMATURE"); am.object = ARM
    return s


def torso_w(p):
    if p.z > 1.42:
        return {"chest": 1.0}
    if p.z > 1.28:
        t = (p.z - 1.28) / 0.14; return {"chest": t, "spine": 1 - t}
    if p.z > 1.2:
        return {"spine": 1.0}
    if p.z > 1.1:
        t = (p.z - 1.1) / 0.1; return {"spine": t, "hips": 1 - t}
    return {"hips": 1.0}


CHAIN = [(1.2, "spine"), (1.08, "hips"), (0.86, "tail.01"), (0.58, "tail.02"), (0.34, "tail.03")]


def cloth_w(p):
    z = p.z
    if z >= CHAIN[0][0]:
        return {CHAIN[0][1]: 1.0}
    if z <= CHAIN[-1][0]:
        return {CHAIN[-1][1]: 1.0}
    for (z0, b0), (z1, b1) in zip(CHAIN, CHAIN[1:]):
        if z1 <= z <= z0:
            t = (z0 - z) / (z0 - z1)
            return {b0: 1 - t, b1: t}
    return {"hips": 1.0}


skin(torso_objs, "SM_Wraith_TorsoSkin", torso_w, ("chest", "spine", "hips"))
skin(cloth_objs, "SM_Wraith_ClothTail", cloth_w, ("spine", "hips", "tail.01", "tail.02", "tail.03"))

# ---------- animation helpers (from build_reaper.py, extended with a full 'frame' spec and per-bone loc/scale keys)
PB = ARM.pose.bones
for pb in PB:
    pb.rotation_mode = "QUATERNION"
ORDER = [b.name for b in BONES]
REST = {b.name: b.matrix_local.to_3x3() for b in BONES}


def frame_m(a, b):
    a = V(a).normalized(); b = V(b); b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def solve_pose(spec):
    """spec: {bone: ('aim', dir) | ('rot', axis, deg) | ('frame', bone_dir, weapon_dir)} in model space -> local quaternions.
    'frame' (hand.R) orients the bone AND the glaive: bone axis -> bone_dir, shaft -> weapon_dir."""
    acc, out = {}, {}
    for n in ORDER:
        b = arm_d.bones[n]
        pd = acc[b.parent.name] if b.parent else Quaternion()
        s = spec.get(n)
        if s is None:
            tot = pd.copy()
        elif s[0] == "rot":
            tot = pd @ Quaternion(V(s[1]).normalized(), math.radians(s[2]))
        elif s[0] == "frame":
            rest_dir = (b.tail_local - b.head_local).normalized()
            tot = (frame_m(s[1], s[2]) @ frame_m(rest_dir, S_REST).transposed()).to_quaternion()
        else:
            rest_dir = (b.tail_local - b.head_local).normalized()
            cur = pd @ rest_dir
            tot = cur.rotation_difference(V(s[1]).normalized()) @ pd
        acc[n] = tot
        r = pd.inverted() @ tot
        M3 = REST[n]
        out[n] = (M3.inverted() @ r.to_matrix() @ M3).to_quaternion()
    return out


def key(action, frame, spec, loc=None, scl=None):
    ARM.animation_data_create(); ARM.animation_data.action = action
    q = solve_pose(spec)
    for n, qq in q.items():
        pb = PB[n]
        pb.rotation_quaternion = qq
        pb.location = REST[n].inverted() @ V(loc[n]) if loc and n in loc else V((0, 0, 0))
        s = scl.get(n, 1.0) if scl else 1.0
        pb.scale = (s, s, s) if isinstance(s, (int, float)) else s
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=n)
        pb.keyframe_insert("location", frame=frame, group=n)
        pb.keyframe_insert("scale", frame=frame, group=n)


def new_action(name):
    a = bpy.data.actions.new(name); a.use_fake_user = True
    return a


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
A = {}

# ---- Idle (0..60, loops): hover bob, smoke-tail sway (each segment lags), crown + shoulder flames flicker, claws flex
A["Idle"] = new_action("Idle")
for f, ph in ((0, 0), (15, 1), (30, 2), (45, 3), (60, 0)):
    s = math.sin(ph * math.pi / 2); c = math.cos(ph * math.pi / 2)
    key(A["Idle"], f, {
        "spine": ("rot", X, 1.5 * c), "chest": ("rot", X, 2 - 2 * c),
        "head": ("rot", (0.3 * s, 0, 1), 5 * s), "jaw": ("rot", X, 4 + 4 * c),
        "crown": ("rot", (s, c, 0.4), 3.5),
        "flame.L": ("rot", (c, s, 0), 6), "flame.R": ("rot", (-s, c, 0), 6),
        "upperarm.L": ("rot", X, -4 * s), "upperarm.R": ("rot", X, 3 * s), "hand.L": ("rot", (0, 0, 1), 6 * c),
        "tail.01": ("rot", Y, 6 * s), "tail.02": ("rot", (0.4, 1, 0), -10 * c), "tail.03": ("rot", (0.3, 1, 0), 16 * -s),
    }, {"hips": (0, 0, 0.045 * (1 - c) / 2 + 0.005 * s)},
        {"crown": (1 + 0.05 * s, 1 + 0.05 * s, 1 + 0.09 * (s if ph % 2 else -c)),
         "flame.L": (1, 1, 1.0 + 0.14 * c), "flame.R": (1, 1, 1.0 - 0.14 * s if ph else 1.0 + 0.14)})

# ---- Attack (0..45): rear back, glaive raised high behind the head, then a huge overhead slam into the lane
A["Attack"] = new_action("Attack")


def grip(deg, x=-0.05):
    """glaive orientation in the YZ plane: shaft angle deg (0 = +Y back, 90 = up, 180 = forward, 270 = down).
    The grip fixes the hand axis 90 deg further round, so ('frame', hand_dir, shaft_dir) stays rigid."""
    a = math.radians(deg); b = math.radians(deg + 90)
    return ("frame", (0.0, math.cos(b), math.sin(b)), (x, math.cos(a), math.sin(a)))


WIND = {"spine": ("rot", X, -10), "chest": ("rot", (1, 0, 0.3), -16), "head": ("rot", X, 4), "jaw": ("rot", X, 16),
        "upperarm.R": ("aim", (-0.4, 0.15, 0.9)), "forearm.R": ("aim", (-0.15, 0.1, 0.98)), "hand.R": grip(84),
        "upperarm.L": ("aim", (0.75, -0.35, 0.3)), "forearm.L": ("aim", (0.6, -0.6, 0.45)),
        "tail.01": ("rot", X, -12), "tail.02": ("rot", X, -14), "tail.03": ("rot", X, -18), "crown": ("rot", X, -6)}
key(A["Attack"], 0, {})
key(A["Attack"], 11, WIND, {"hips": (0, 0.06, 0.12)}, {"crown": 1.12, "flame.L": (1, 1, 1.35), "flame.R": (1, 1, 1.35)})
W2 = dict(WIND); W2["chest"] = ("rot", (1, 0, 0.3), -20); W2["hand.R"] = grip(76); W2["forearm.R"] = ("aim", (-0.05, 0.2, 0.98))
key(A["Attack"], 15, W2, {"hips": (0, 0.07, 0.15)}, {"crown": 1.15, "flame.L": (1, 1, 1.45), "flame.R": (1, 1, 1.45)})
MID = {"spine": ("rot", X, 4), "chest": ("rot", X, 6), "head": ("rot", X, 6), "jaw": ("rot", X, 20),
       "upperarm.R": ("aim", (-0.2, -0.6, 0.75)), "forearm.R": ("aim", (-0.1, -0.9, 0.35)), "hand.R": grip(150),
       "upperarm.L": ("aim", (0.6, 0.1, -0.5)), "forearm.L": ("aim", (0.4, 0.3, -0.85)),
       "tail.01": ("rot", X, 4), "tail.02": ("rot", X, 8), "tail.03": ("rot", X, 10)}
key(A["Attack"], 17, MID, {"hips": (0, -0.05, 0.05)}, {"crown": 1.05})
SLAM = {"spine": ("rot", X, 12), "chest": ("rot", (1, 0, -0.2), 18), "head": ("rot", X, 12), "jaw": ("rot", X, 24),
        "upperarm.R": ("aim", (-0.15, -0.85, -0.1)), "forearm.R": ("aim", (-0.05, -0.8, -0.6)), "hand.R": grip(218),
        "upperarm.L": ("aim", (0.55, 0.3, -0.75)), "forearm.L": ("aim", (0.35, 0.55, -0.75)),
        "tail.01": ("rot", X, 15), "tail.02": ("rot", X, 22), "tail.03": ("rot", X, 26), "crown": ("rot", X, 8)}
key(A["Attack"], 20, SLAM, {"hips": (0, -0.14, -0.1)}, {"crown": 0.95})
S2 = dict(SLAM); S2["spine"] = ("rot", X, 15); S2["hand.R"] = grip(226)
S2["upperarm.R"] = ("aim", (-0.15, -0.75, -0.4)); S2["forearm.R"] = ("aim", (-0.05, -0.6, -0.8))
key(A["Attack"], 27, S2, {"hips": (0, -0.16, -0.13)}, {"crown": 0.97, "flame.L": (1, 1, 0.8), "flame.R": (1, 1, 0.8)})
key(A["Attack"], 45, {})

# ---- Hit (0..24): blown backwards, head snaps back, tail whips forward, recover
A["Hit"] = new_action("Hit")
key(A["Hit"], 0, {})
key(A["Hit"], 4, {"spine": ("rot", X, -12), "chest": ("rot", (1, 0, 0.3), -18), "head": ("rot", (1, 0, -0.4), -26), "jaw": ("rot", X, 26),
                  "upperarm.L": ("aim", (0.85, 0.2, -0.1)), "forearm.L": ("aim", (0.7, -0.4, 0.4)), "upperarm.R": ("rot", X, -22),
                  "tail.01": ("rot", X, 16), "tail.02": ("rot", X, 20), "tail.03": ("rot", X, 24), "crown": ("rot", X, -10)},
    {"hips": (0, 0.16, 0.05)}, {"crown": 0.85, "flame.L": (1, 1, 0.6), "flame.R": (1, 1, 0.6)})
key(A["Hit"], 11, {"spine": ("rot", X, -4), "chest": ("rot", X, -6), "head": ("rot", X, -8), "jaw": ("rot", X, 12),
                   "tail.01": ("rot", X, -5), "tail.02": ("rot", X, -8), "tail.03": ("rot", X, -10)},
    {"hips": (0, 0.06, 0.0)}, {"crown": 1.08, "flame.L": (1, 1, 1.2), "flame.R": (1, 1, 1.2)})
key(A["Hit"], 24, {})

# ---- Death (0..51, hold last pose): rears up, flame gutters, collapses and sinks; head, pauldrons and glaive fall away
A["Death"] = new_action("Death")
key(A["Death"], 0, {})
key(A["Death"], 8, {"spine": ("rot", X, -10), "chest": ("rot", X, -16), "head": ("rot", X, -30), "jaw": ("rot", X, 34),
                    "upperarm.L": ("aim", (0.8, -0.1, 0.55)), "upperarm.R": ("aim", (-0.8, -0.1, 0.55)),
                    "forearm.L": ("aim", (0.6, -0.3, 0.75)), "forearm.R": ("aim", (-0.6, -0.4, 0.7)),
                    "tail.02": ("rot", X, 10), "tail.03": ("rot", X, 14)},
    {"hips": (0, 0.04, 0.1)}, {"crown": 1.25, "flame.L": (1.1, 1.1, 1.5), "flame.R": (1.1, 1.1, 1.5)})
key(A["Death"], 22, {"spine": ("rot", X, 18), "chest": ("rot", X, 22), "head": ("rot", (1, 0, 0.3), 28), "jaw": ("rot", X, 30),
                     "upperarm.L": ("aim", (0.5, -0.2, -0.85)), "upperarm.R": ("aim", (-0.5, -0.3, -0.8)),
                     "forearm.R": ("aim", (-0.3, -0.8, -0.5)), "tail.01": ("rot", X, -20), "tail.02": ("rot", X, -30), "tail.03": ("rot", X, -35)},
    {"hips": (0, 0.0, -0.3)}, {"crown": 0.8, "flame.L": (0.8, 0.8, 0.6), "flame.R": (0.8, 0.8, 0.6), "chest": 0.97})
FALL = {"spine": ("rot", X, 38), "chest": ("rot", (1, 0, 0.15), 40), "head": ("rot", (1, 0.3, 0.5), 70), "jaw": ("rot", X, 40),
        "shoulder.L": ("rot", Y, 35), "shoulder.R": ("rot", Y, -30),
        "upperarm.L": ("aim", (0.45, -0.3, -0.85)), "upperarm.R": ("aim", (-0.4, -0.5, -0.75)),
        "forearm.L": ("aim", (0.2, -0.6, -0.75)), "forearm.R": ("aim", (-0.2, -0.95, -0.2)),
        "hand.R": ("frame", (0.0, -0.9, -0.43), (-0.97, 0.1, 0.2)),
        "tail.01": ("rot", X, -45), "tail.02": ("rot", X, -55), "tail.03": ("rot", X, -60), "crown": ("rot", (1, 0, 0.6), 35)}
key(A["Death"], 36, FALL, {"hips": (0, 0.06, -0.62), "head": (0.05, -0.08, -0.1), "shoulder.L": (0.06, 0, -0.06), "shoulder.R": (-0.06, 0, -0.08)},
    {"crown": 0.45, "flame.L": 0.2, "flame.R": 0.2, "chest": 0.93})
key(A["Death"], 51, FALL, {"hips": (0, 0.08, -0.68), "head": (0.1, -0.16, -0.22), "shoulder.L": (0.12, 0.02, -0.12),
                           "shoulder.R": (-0.12, 0.0, -0.14)}, {"crown": 0.3, "flame.L": 0.01, "flame.R": 0.01, "chest": 0.9})

for a in A.values():
    for fc in a.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
ARM.animation_data.action = None
for name, a in A.items():  # stash each action on an NLA track so glTF exports them all
    tr = ARM.animation_data.nla_tracks.new(); tr.name = name
    tr.strips.new(name, int(a.frame_range[0]), a); tr.mute = True
ARM.animation_data.action = None


def rest_pose():
    ARM.animation_data.action = None
    for pb in PB:
        pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)


rest_pose()
bpy.context.view_layer.update()


# ================================================================ AURAS (render only, ENV collection: never exported)
def aura_material(name, smoke, glow, density=600.0, edge=5.0, stretch=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, stretch)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 9
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.6
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    L.new(tc.outputs["Object"], gr.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    front = N.new("ShaderNodeMapRange"); front.inputs["From Min"].default_value = -0.9; front.inputs["From Max"].default_value = 0.3
    front.inputs["To Min"].default_value = 0.55; front.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Y"], front.inputs["Value"])
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; L.new(nz.outputs["Fac"], sub.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(gr.outputs["Fac"], inv.inputs[1])
    fall = N.new("ShaderNodeMath"); fall.operation = "MULTIPLY"; fall.inputs[1].default_value = 0.55
    L.new(inv.outputs[0], fall.inputs[0]); L.new(fall.outputs[0], sub.inputs[1])
    ss = N.new("ShaderNodeMapRange"); ss.interpolation_type = "SMOOTHSTEP"
    ss.inputs["From Min"].default_value = 0.2; ss.inputs["From Max"].default_value = 0.45
    L.new(sub.outputs[0], ss.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(ss.outputs["Result"], m1.inputs[0]); L.new(front.outputs["Result"], m1.inputs[1])
    dens = N.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; dens.inputs[1].default_value = density
    L.new(m1.outputs[0], dens.inputs[0])
    band = N.new("ShaderNodeMapRange"); band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = 0.12; band.inputs["From Max"].default_value = 0.22
    L.new(sub.outputs[0], band.inputs["Value"])
    bandInv = N.new("ShaderNodeMath"); bandInv.operation = "SUBTRACT"
    L.new(band.outputs["Result"], bandInv.inputs[0]); L.new(ss.outputs["Result"], bandInv.inputs[1])
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = edge
    L.new(bandInv.outputs[0], em.inputs[0])
    vol = N.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*srgb(smoke), 1)
    vol.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1)
    vol.inputs["Emission Color"].default_value = (*srgb(glow), 1)
    L.new(dens.outputs[0], vol.inputs["Density"]); L.new(em.outputs[0], vol.inputs["Emission Strength"])
    L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def aura(name, m, centre, scl, bone_name):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, 0))
    o = active(); o.name = name; o.data.materials.append(m); link(o, ENV)
    mw = Matrix.Translation(centre) @ Matrix.Diagonal((*scl, 1))
    o.parent = ARM; o.parent_type = "BONE"; o.parent_bone = bone_name
    bpy.context.view_layer.update(); o.matrix_world = mw
    o.visible_shadow = False
    return o


aura("FX_HeadAura", aura_material("MAT_Wraith_HeadAura", "#140b08", "#ff4a12", density=500, edge=7), CROWN_C + V((0, 0.03, 0.06)),
     (0.2, 0.2, 0.3), "head")
aura("FX_TailAura", aura_material("MAT_Wraith_TailAura", "#1a1513", "#ff3a0a", density=260, edge=2.5, stretch=0.8),
     tail_point(0.6) + V((0, 0.0, 0.02)), (0.24, 0.24, 0.42), "tail.02")
scene.cycles.volume_step_rate = 1.5

# ================================================================ ENVIRONMENT (render only; graveyard from build_reaper.py)
ground_m = mat("MAT_Env_Ground", srgb("#2b2c27"), 0, 0.95, noise_amt=0.5, noise_scale=3)
stone_m = mat("MAT_Env_Stone", srgb("#4a4c4a"), 0, 0.9, noise_amt=0.45, noise_scale=6)
bark_m = mat("MAT_Env_Bark", srgb("#1e1c1a"), 0, 0.95, noise_amt=0.4, noise_scale=12)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
g = active(); finish(g, ground_m, coll=ENV, name="SM_Env_Ground", smooth=False)
d = g.modifiers.new("Sub", "SUBSURF"); d.subdivision_type = "SIMPLE"; d.levels = d.render_levels = 6
dd = g.modifiers.new("Disp", "DISPLACE"); t = bpy.data.textures.new("ground", "CLOUDS"); t.noise_scale = 1.2; dd.texture = t; dd.strength = 0.12


def box(loc, size, m, name, rot=(0, 0, 0), bevel=0.0, coll=ENV):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = active(); o.scale = size
    return finish(o, m, name=name, bevel=bevel, coll=coll, smooth=False)


for i, (x, y, rz, h) in enumerate([(-2.0, 1.2, 0.2, 0.8), (-1.2, 2.6, -0.1, 0.7), (1.4, 1.0, 0.15, 0.9), (2.3, 2.2, -0.25, 0.75),
                                   (-2.8, 3.5, 0.3, 0.9), (0.6, 3.8, 0.0, 0.6), (3.2, -0.3, 0.4, 1.0), (-3.4, -0.6, -0.3, 1.0),
                                   (1.9, 4.6, 0.1, 0.8), (-0.6, 5.5, -0.2, 0.9)]):
    s = box((x, y, h / 2), (0.45, 0.12, h), stone_m, f"SM_Env_Tomb{i}", rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.15, 0.15), rz), bevel=0.03)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.225, depth=0.12, location=(x, y, h), rotation=(math.pi / 2, 0, rz))
    top = active(); top.rotation_euler = (math.pi / 2 + s.rotation_euler.x, s.rotation_euler.y, rz)
    finish(top, stone_m, coll=ENV, name=f"SM_Env_TombTop{i}", bevel=0.02)
box((3.8, 6.5, 1.6), (2.4, 2.0, 3.2), stone_m, "SM_Env_Mausoleum", bevel=0.05)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.9, depth=1.0, location=(3.8, 6.5, 3.7), rotation=(0, 0, math.pi / 4))
finish(active(), stone_m, coll=ENV, name="SM_Env_MausoleumRoof", smooth=False)


def dead_tree(base, h, seed):
    r = random.Random(seed)

    def branch(p, d, l, rad, depth):
        q = p + d * l
        cyl_between(p, q, rad, bark_m, r2=rad * 0.65, verts=8, name="SM_Env_Branch", coll=ENV)
        if depth < 4:
            for _ in range(r.randint(2, 3)):
                nd = (d + V((r.uniform(-0.8, 0.8), r.uniform(-0.5, 0.5), r.uniform(-0.1, 0.5)))).normalized()
                branch(q, nd, l * 0.68, rad * 0.62, depth + 1)
    branch(base, V((0.05, 0, 1)).normalized(), h * 0.4, h * 0.05, 0)


dead_tree(V((-3.6, 4.5, 0)), 4.5, 1)
dead_tree(V((4.6, 3.2, 0)), 3.8, 2)
dead_tree(V((-1.5, 8.0, 0)), 5.0, 3)
ember_m = M["ember_hot"]
for i in range(40):  # drifting embers (render only)
    p = V((rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.5), rng.uniform(0.3, 2.3)))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.003, 0.008), location=p)
    finish(active(), ember_m, name="FX_Ember", coll=ENV)

world = bpy.data.worlds.new("WORLD_Night"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*srgb("#232c33"), 1); bg.inputs["Strength"].default_value = 0.5
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4, 2.5)); fog = active(); fog.scale = (20, 16, 5); fog.name = "FX_Fog"
fm = bpy.data.materials.new("MAT_Env_Fog"); fm.use_nodes = True
nt = fm.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Color"].default_value = (*srgb("#4a5a62"), 1)
vol.inputs["Density"].default_value = 0.03
nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
fog.data.materials.append(fm); link(fog, ENV)


def light(name, kind, loc, energy, color, size=1.0, target=None, parent_bone=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.size = size
    else:
        ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); ENV.objects.link(o); o.location = loc
    if target is not None:
        c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    if parent_bone:
        o.parent = ARM; o.parent_type = "BONE"; o.parent_bone = parent_bone
        bpy.context.view_layer.update(); o.matrix_world = Matrix.Translation(loc)
    return o


tgt = bpy.data.objects.new("EMPTY_CamTarget", None); ENV.objects.link(tgt); tgt.location = (0, 0, 1.1)
light("LGT_Key_Moon", "AREA", (-2.8, -3.2, 4.6), 750, srgb("#aab8c2"), size=4, target=tgt)
light("LGT_Rim_Teal", "AREA", (2.2, 2.6, 2.8), 420, srgb("#5aa8d8"), size=2, target=tgt)
light("LGT_Rim_Ember", "AREA", (-1.8, 2.4, 2.2), 380, srgb("#ff6a2a"), size=1.5, target=tgt)
light("LGT_Fill", "AREA", (2.6, -2.6, 1.0), 90, srgb("#8a9aa4"), size=3, target=tgt)
light("LGT_Heart", "POINT", V((0, -0.2, 1.43)), 6, srgb("#ff7a2a"), size=0.05, parent_bone="chest")
light("LGT_Shoulders", "POINT", V((0, 0.05, 1.95)), 22, srgb("#ff6a1f"), size=0.2, parent_bone="chest")
light("LGT_Glaive", "POINT", B0 + S_REST * 0.2 + O_DIR * 0.25 - N_DIR * 0.15, 10, srgb("#ff6a1f"), size=0.1, parent_bone="hand.R")
light("LGT_GroundGlow", "POINT", V((0, -0.05, 0.3)), 12, srgb("#ff5a1f"), size=0.2, parent_bone="tail.03")

# ================================================================ RENDER
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 20 if PREVIEW else 64
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 1
scene.cycles.max_bounces = 6
scene.render.resolution_x = 800 if PREVIEW else 1440
scene.render.resolution_y = int(scene.render.resolution_x * 9 / 16)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.3
cam_d = bpy.data.cameras.new("CAM_Wraith"); cam_d.lens = 50
cam = bpy.data.objects.new("CAM_Wraith_Hero", cam_d); ENV.objects.link(cam); scene.camera = cam
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
shots = {
    "hero": ((-2.5, -5.6, 1.35), (-0.2, 0, 1.15), 50),
    "pose": ((-3.4, -7.6, 1.7), (-0.25, 0, 1.55), 50),      # wider: room for the raised glaive
    "front": ((0, -5.6, 1.2), (0, 0, 1.15), 50),
    "side": ((-5.6, 0, 1.2), (0, 0, 1.15), 50),
    "back": ((1.5, 5.2, 1.4), (0, 0, 1.15), 50),
    "head34": (tuple(H + V((-0.95, -1.25, 0.12))), tuple(H + V((0, -0.02, 0.05))), 50),
    "headfront": (tuple(H + V((0, -1.3, 0.05))), tuple(H + V((0, 0, 0.06))), 70),
}

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ember_wraith.blend"))

# measurements for the report
dg = bpy.context.evaluated_depsgraph_get()
zs_body, zs_all = [], []
for o in CHAR.all_objects:
    if o.type != "MESH":
        continue
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    zz = [(ev.matrix_world @ v.co).z for v in me.vertices]
    ev.to_mesh_clear()
    if zz:
        zs_all += [min(zz), max(zz)]
        if "hand_R" not in o.name:
            zs_body += [min(zz), max(zz)]
print("MEASURE body z range %.3f..%.3f, with glaive %.3f..%.3f" % (min(zs_body), max(zs_body), min(zs_all), max(zs_all)))
print("MEASURE head bone head/tail", tuple(round(x, 3) for x in arm_d.bones["head"].head_local), tuple(round(x, 3) for x in arm_d.bones["head"].tail_local))
print("MEASURE hand.R bone head", tuple(round(x, 3) for x in arm_d.bones["hand.R"].head_local))

for sname in [s for s in SHOTS.split(",") if s]:
    rest_pose()
    if "@" in sname:  # e.g. Attack@15 renders that frame from the hero camera
        pose_name, fr = sname.split("@")
        ARM.animation_data.action = A[pose_name]; scene.frame_set(int(fr))
        loc, aim, lens = shots["pose"]
    else:
        scene.frame_set(0)
        loc, aim, lens = shots[sname]
    cam.location = loc; tgt.location = aim; cam_d.lens = lens
    full = (not PREVIEW) and sname in ("hero", "head34")      # beauty shots full quality, the rest light
    scene.render.resolution_x = 1440 if full else (960 if not PREVIEW else 800)
    scene.render.resolution_y = int(scene.render.resolution_x * 9 / 16)
    scene.cycles.samples = 64 if full else (32 if not PREVIEW else 20)
    tag = sname.replace("@", "_f")
    scene.render.filepath = os.path.join(OUT, f"wraith_{tag}{'_preview' if PREVIEW else ''}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)

# ================================================================ EXPORT (character only)
if not PREVIEW or "--export" in ARGS:
    rest_pose(); scene.frame_set(0)
    bpy.context.view_layer.update()
    # glTF can't carry procedural noise/ramp chains: flatten each Principled input to its plain value (veins are geometry)
    for mt in bpy.data.materials:
        if not mt.use_nodes:
            continue
        bsdf = mt.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        for inp_name in ("Base Color", "Normal", "Roughness"):
            for lk in list(bsdf.inputs[inp_name].links):
                mt.node_tree.links.remove(lk)
    select_only([o for o in CHAR.all_objects if o.type in ("MESH", "ARMATURE", "EMPTY")])
    bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_apply=True, export_format="GLB",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_frame_step=1, export_lights=False, export_yup=True)
    print("EXPORTED", GLB, os.path.getsize(GLB))
