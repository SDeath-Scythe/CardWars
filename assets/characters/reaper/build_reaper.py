"""Grave Reaper: procedural character build for Blender 4.2.
Run:  blender -b -P build_reaper.py -- [--preview] [--shots hero,front,side,back]
Outputs (next to this file): reaper.blend, reaper.glb (character only), renders/*.png
Facing: -Y (front), Z up, 1 unit = 1 m, ~1.95 m tall. Origin at the feet.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Quaternion

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
SHOTS = "hero"
for i, a in enumerate(ARGS):
    if a == "--shots" and i + 1 < len(ARGS):
        SHOTS = ARGS[i + 1]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "renders")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
CHAR = bpy.data.collections.new("CHAR_GraveReaper"); scene.collection.children.link(CHAR)
ENV = bpy.data.collections.new("ENV_Graveyard"); scene.collection.children.link(ENV)


def link(obj, coll):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


# ---------------------------------------------------------------- materials
def mat(name, color, metal=0.0, rough=0.6, emit=None, strength=0.0, noise=0.0, noise_scale=8.0, sheen=0.0, bump=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if noise:  # break up flat surfaces: noise drives colour variation + bump
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * (1 - noise) for c in color], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + noise)) for c in color], 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


M = {
    "cloth": mat("MAT_Reaper_Cloth", srgb("#2c2e30"), 0, 0.9, noise=0.35, noise_scale=14, sheen=0.25, bump=0.15),
    "cloth_dark": mat("MAT_Reaper_ClothDark", srgb("#1f2123"), 0, 0.92, noise=0.3, noise_scale=10, sheen=0.2, bump=0.15),
    "steel": mat("MAT_Reaper_Steel", srgb("#3a4045"), 1.0, 0.45, noise=0.35, noise_scale=12, bump=0.04),
    "steel_edge": mat("MAT_Reaper_SteelEdge", srgb("#8b939a"), 1.0, 0.3),
    "blade": mat("MAT_Reaper_Blade", srgb("#2c3034"), 1.0, 0.3, noise=0.3, noise_scale=10, bump=0.03),
    "leather": mat("MAT_Reaper_Leather", srgb("#3d2b1f"), 0, 0.6, noise=0.3, noise_scale=20),
    "wood": mat("MAT_Reaper_Shaft", srgb("#241c17"), 0, 0.7, noise=0.3, noise_scale=25),
    "bone": mat("MAT_Reaper_Bone", srgb("#9a917f"), 0, 0.6, noise=0.35, noise_scale=18, bump=0.2),
    "socket": mat("MAT_Reaper_Socket", (0.005, 0.005, 0.006), 0, 0.9),
    "glow": mat("MAT_Reaper_GlowEye", srgb("#1f6fff"), 0, 0.4, emit=srgb("#1a5cff"), strength=2.5),
    "enamel": mat("MAT_Reaper_Teeth", srgb("#c2b493"), 0, 0.35, noise=0.2, noise_scale=60, bump=0.05),
    "rune": mat("MAT_Reaper_Rune", srgb("#3fb0ff"), 0, 0.4, emit=srgb("#2f8fff"), strength=6),
    "ember": mat("MAT_Reaper_Ember", srgb("#3fb0ff"), 0, 0.4, emit=srgb("#3a9bff"), strength=6),
    "wisp": mat("MAT_Reaper_Wisp", srgb("#3fb0ff"), 0, 0.4, emit=srgb("#1468ff"), strength=1.4),
}
# spirit wisps: emission + transparency so they read as flame, not tubes
w = M["wisp"]; w.blend_method = "BLEND" if hasattr(w, "blend_method") else None
b = w.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = 0.3


# ---------------------------------------------------------------- helpers
def active():
    return bpy.context.active_object


def finish(obj, m, coll=CHAR, smooth=True, sub=0, bevel=0.0, name=None):
    if name:
        obj.name = name
    obj.data.materials.clear(); obj.data.materials.append(m)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel:
        md = obj.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    if sub:
        md = obj.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    return link(obj, coll)


def cyl_between(p1, p2, r1, m, r2=None, verts=16, name="part", sub=0, bevel=0.0):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r1 if r2 is None else r2,
                                    depth=v.length, location=(p1 + p2) / 2)
    o = active()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized())
    return finish(o, m, name=name, sub=sub, bevel=bevel)


def sphere(loc, r, scale, m, name, sub=1, segs=24, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    o = active(); o.scale = scale
    return finish(o, m, name=name, sub=sub)


def box(loc, size, m, name, rot=(0, 0, 0), bevel=0.0, coll=CHAR):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = active(); o.scale = size
    return finish(o, m, name=name, bevel=bevel, coll=coll, smooth=False)


def apply_scale(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def mesh_from_bm(bm, name, m, coll=CHAR, thick=0.0, sub=0, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.data.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if thick:
        md = o.modifiers.new("Solidify", "SOLIDIFY"); md.thickness = thick; md.offset = 0
    if sub:
        md = o.modifiers.new("Subsurf", "SUBSURF"); md.levels = sub; md.render_levels = sub
    return o


# ---------------------------------------------------------------- cloth: tattered tube
def tattered(name, z_top, z_bot, r_top, r_bot, a0, a1, n_around, n_rings, tatter_from, m,
             depth_y=0.75, wind=0.0, folds=0.035, thick=0.012, seed=1, closed=False, hunch=0.0):
    """Cloth sheet wrapped around Z between angles a0..a1 (radians, 0 = +X, -pi/2 = front).
    Bottom part is shredded into strips; wind pushes the hem toward +X."""
    r = random.Random(seed)
    bm = bmesh.new()
    cols = n_around if closed else n_around + 1
    grid = []
    for i in range(n_rings + 1):
        t = i / n_rings
        z = z_top + (z_bot - z_top) * t
        rad = r_top + (r_bot - r_top) * (t ** 0.8)
        row = []
        for j in range(cols):
            a = a0 + (a1 - a0) * j / n_around
            fr = rad * (1 + folds * math.sin(9 * a + 3.1 * t) * t + folds * 0.6 * math.sin(17 * a) * t)
            x = math.cos(a) * fr + wind * t ** 2 * (0.4 + 0.6 * max(0, math.sin(a)))
            y = math.sin(a) * fr * depth_y + hunch * (1 - t)
            zz = z + r.uniform(-0.01, 0.01) * t
            row.append(bm.verts.new((x, y, zz)))
        grid.append(row)
    # each column of faces gets its own hem length (strips)
    hem = []
    for j in range(n_around):
        if r.random() < 0.18:
            hem.append(1.0)  # some full-length strips
        else:
            hem.append(tatter_from + r.random() * (1 - tatter_from))
    for i in range(n_rings):
        for j in range(n_around):
            if (i + 1) / n_rings > hem[j]:
                continue
            j2 = (j + 1) % cols
            bm.faces.new((grid[i][j], grid[i][j2], grid[i + 1][j2], grid[i + 1][j]))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    # pointed strip ends: pull the lowest verts of each strip together a little
    o = mesh_from_bm(bm, name, m, thick=thick, sub=1)
    d = o.modifiers.new("Folds", "DISPLACE")
    tex = bpy.data.textures.new(name + "_tex", "CLOUDS"); tex.noise_scale = 0.25
    d.texture = tex; d.strength = 0.03; d.mid_level = 0.5
    o.modifiers.move(len(o.modifiers) - 1, 0)
    return o


# ================================================================ BODY
# ---- Polished skull (inserted into build_reaper.py) --------------------------------------------
# Anatomical blockout with metaballs (cranium, brow ridge, cheekbones, arches, maxilla) -> mesh,
# sockets / nasal cavity / temples / a crack carved with booleans, separate open mandible,
# individually shaped teeth, glowing eyes deep in the sockets, vertebrae neck, aged bone shader.
HEAD = Vector((0, -0.02, 1.70))


def carve(target, cutter, solver="EXACT"):
    md = target.modifiers.new("Carve", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter; md.solver = solver
    bpy.ops.object.select_all(action="DESELECT"); target.select_set(True); bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier="Carve")
    bpy.data.objects.remove(cutter, do_unlink=True)


def skull_bone_material():
    m = bpy.data.materials.new("MAT_Reaper_SkullBone"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.06
    b.inputs["Subsurface Radius"].default_value = (0.02, 0.012, 0.008)
    geo = N.new("ShaderNodeNewGeometry")
    cav = N.new("ShaderNodeValToRGB")  # pointiness: crevices dark, ridges pale
    cav.color_ramp.elements[0].position = 0.44; cav.color_ramp.elements[0].color = (*srgb("#4a3c2c"), 1)
    cav.color_ramp.elements[1].position = 0.52; cav.color_ramp.elements[1].color = (*srgb("#d4cab2"), 1)
    L.new(geo.outputs["Pointiness"], cav.inputs["Fac"])
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.03
    stain = N.new("ShaderNodeTexNoise"); stain.inputs["Scale"].default_value = 3.5; stain.inputs["Detail"].default_value = 4
    sr = N.new("ShaderNodeValToRGB")
    sr.color_ramp.elements[0].color = (*srgb("#cbbd9f"), 1); sr.color_ramp.elements[1].color = (1, 1, 1, 1)
    sr.color_ramp.elements[0].position = 0.42; sr.color_ramp.elements[1].position = 0.72
    L.new(stain.outputs["Fac"], sr.inputs["Fac"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"; vor.inputs["Scale"].default_value = 6
    cr = N.new("ShaderNodeValToRGB")  # thin dark hairline cracks / sutures
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (*srgb("#2a2018"), 1)
    cr.color_ramp.elements[1].position = 0.012; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(vor.outputs["Distance"], cr.inputs["Fac"])
    m1 = N.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs["Factor"].default_value = 1
    L.new(cav.outputs["Color"], m1.inputs[6]); L.new(sr.outputs["Color"], m1.inputs[7])
    m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs["Factor"].default_value = 0.15
    L.new(m1.outputs[2], m2.inputs[6]); L.new(cr.outputs["Color"], m2.inputs[7])
    L.new(m2.outputs[2], ao.inputs["Color"])
    L.new(ao.outputs["Color"], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.5; rr.inputs["To Max"].default_value = 0.8
    L.new(stain.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 260; fine.inputs["Detail"].default_value = 6
    hsum = N.new("ShaderNodeMath"); hsum.operation = "MULTIPLY"; hsum.inputs[1].default_value = 0.4
    L.new(fine.outputs["Fac"], hsum.inputs[0])
    hcrack = N.new("ShaderNodeMath"); hcrack.operation = "ADD"
    L.new(hsum.outputs[0], hcrack.inputs[0]); L.new(cr.outputs["Color"], hcrack.inputs[1])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.002
    L.new(hcrack.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


M["skull"] = skull_bone_material()


def halo_material():
    m = bpy.data.materials.new("MAT_Reaper_EyeHalo"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*srgb("#1250ff"), 1); em.inputs["Strength"].default_value = 2.0
    tr = N.new("ShaderNodeBsdfTransparent")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1)
    L.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    mix = N.new("ShaderNodeMixShader")
    L.new(ramp.outputs["Color"], mix.inputs["Fac"]); L.new(em.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


M["halo"] = halo_material()


def union_mesh(name, prims, voxel=0.0018, smooth=8):
    """prims: ('ell', center, radii) or ('cyl', p1, p2, r). Fused into one watertight mesh by voxel remesh, then smoothed."""
    objs = []
    for pr in prims:
        if pr[0] == "ell":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=HEAD + pr[1])
            o = active(); o.scale = pr[2]
        elif pr[0] == "flat":
            p1, p2 = HEAD + pr[1], HEAD + pr[2]
            zv = (p2 - p1); L = zv.length; zv.normalize()
            xv = zv.cross(Vector((0, 0, 1)))
            xv = xv.normalized() if xv.length > 0.2 else Vector((1, 0, 0))
            yv = zv.cross(xv).normalized()
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1, location=(p1 + p2) / 2)
            o = active(); o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Matrix((xv, yv, zv)).transposed().to_quaternion()
            o.scale = (pr[3], pr[4], L * 0.62)
        else:
            p1, p2 = HEAD + pr[1], HEAD + pr[2]
            v = p2 - p1
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=pr[3], depth=v.length, location=(p1 + p2) / 2)
            o = active(); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized())
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=pr[3], location=p2); objs.append(active())
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=pr[3], location=p1); objs.append(active())
        objs.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    u = bpy.context.view_layer.objects.active; u.name = name
    u.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    sm = u.modifiers.new("Blend", "SMOOTH"); sm.factor = 0.6; sm.iterations = smooth
    bpy.ops.object.modifier_apply(modifier="Blend")
    return u


V = Vector
cranium = [
    ("ell", V((0, 0.015, 0.02)), (0.064, 0.085, 0.074)),       # braincase
    ("ell", V((0, -0.02, 0.016)), (0.06, 0.066, 0.06)),    # forehead
    ("ell", V((0, -0.072, 0.006)), (0.053, 0.015, 0.011)),   # brow ridge
    ("ell", V((0, -0.068, -0.02)), (0.046, 0.022, 0.034)),   # face plate (sockets are cut into it)
    ("ell", V((0.044, -0.06, -0.026)), (0.016, 0.015, 0.012)), ("ell", V((-0.044, -0.06, -0.026)), (0.016, 0.015, 0.012)),  # cheekbones
    ("ell", V((0.058, -0.032, -0.026)), (0.008, 0.03, 0.009)), ("ell", V((-0.058, -0.032, -0.026)), (0.008, 0.03, 0.009)),  # arches
    ("ell", V((0, -0.062, -0.05)), (0.036, 0.03, 0.03)),     # maxilla
    ("ell", V((0, 0.02, -0.035)), (0.055, 0.07, 0.05)),      # skull base
]
skull = union_mesh("SM_Reaper_Skull", cranium, smooth=16)
link(skull, CHAR)
# carve: eye sockets (deep), nasal cavity (inverted heart), temples, one crack
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.021, location=HEAD + V((0.029 * sx, -0.087, -0.004)))
    c = active(); c.scale = (1.15, 1.35, 0.95); carve(skull, c)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.0075, location=HEAD + V((0.005 * sx, -0.09, -0.033)))
    c = active(); c.scale = (1, 1.5, 1.4); carve(skull, c)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.028, location=HEAD + V((0.097 * sx, -0.03, -0.004)))
    carve(skull, active())
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.011, depth=0.03, location=HEAD + V((0, -0.092, -0.047)))
c = active(); c.scale = (0.8, 1.4, 1); carve(skull, c)
bpy.ops.mesh.primitive_cube_add(size=1, location=HEAD + V((-0.03, -0.035, 0.105)), rotation=(0.2, 0.5, 0.35))
c = active(); c.scale = (0.0018, 0.07, 0.03); carve(skull, c)
for p in skull.data.polygons:
    p.use_smooth = True
skull.data.materials.clear(); skull.data.materials.append(M["skull"])

# socket backs (so you never see through), glowing pinpoint eyes, and a faint blue socket light
for sx in (-1, 1):
    sphere(HEAD + V((0.029 * sx, -0.058, -0.004)), 0.016, (1, 1, 1), M["socket"], "SM_Reaper_SocketBack", sub=0, segs=12, rings=8)
    sphere(HEAD + V((0.029 * sx, -0.07, -0.004)), 0.005, (1, 1, 1), M["glow"], "SM_Reaper_Eye", sub=1, segs=12, rings=8)
    sphere(HEAD + V((0.029 * sx, -0.071, -0.004)), 0.0085, (1, 1, 1), M["halo"], "SM_Reaper_EyeHalo", sub=1, segs=16, rings=10)
    ld = bpy.data.lights.new("LGT_EyeGlow", "POINT"); ld.energy = 0.12; ld.color = srgb("#3fb0ff"); ld.shadow_soft_size = 0.004
    lo = bpy.data.objects.new("LGT_EyeGlow", ld); CHAR.objects.link(lo); lo.location = HEAD + V((0.029 * sx, -0.072, -0.004))

# mandible: chin + body + ramus up to the hinge, slightly open
jaw_prims = [("ell", V((0, -0.074, -0.1)), (0.019, 0.01, 0.014)), ("ell", V((0, -0.078, -0.108)), (0.014, 0.008, 0.007))]
for sx in (-1, 1):
    path = [V((0.0, -0.072, -0.1)), V((0.022 * sx, -0.064, -0.103)), V((0.04 * sx, -0.042, -0.104)),
            V((0.047 * sx, -0.016, -0.1)), V((0.049 * sx, 0.002, -0.082)), V((0.048 * sx, 0.006, -0.06))]
    for i in range(len(path) - 1):
        jaw_prims.append(("flat", path[i], path[i + 1], 0.0042, 0.0105 if i < 3 else 0.012))
    jaw_prims.append(("ell", path[-1] + V((0, 0.002, 0.004)), (0.006, 0.008, 0.005)))  # condyle at the hinge
    jaw_prims.append(("flat", V((0.048 * sx, -0.004, -0.08)), V((0.044 * sx, -0.016, -0.062)), 0.0035, 0.006))  # coronoid process
jaw = union_mesh("SM_Reaper_Jaw", jaw_prims, voxel=0.0016, smooth=6)
link(jaw, CHAR)
for p in jaw.data.polygons:
    p.use_smooth = True
jaw.data.materials.clear(); jaw.data.materials.append(M["skull"])
JAWPIV = bpy.data.objects.new("EMPTY_JawHinge", None); CHAR.objects.link(JAWPIV); JAWPIV.location = HEAD + V((0, -0.002, -0.055))


def tooth(loc, ang, kind, parent=None, chip=False):
    if kind == "canine":
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.0036, radius2=0.0011, depth=0.0135, location=loc)
    else:
        w, d, h = {"incisor": (0.0062, 0.0035, 0.0105), "premolar": (0.0058, 0.0065, 0.0085), "molar": (0.0075, 0.0078, 0.0075)}[kind]
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = active(); o.scale = (w, d, h * (0.7 if chip else 1))
    o = active(); o.rotation_euler = (0, 0, ang)
    bv = o.modifiers.new("Round", "BEVEL"); bv.width = 0.0016; bv.segments = 3
    if kind != "canine":
        tp = o.modifiers.new("Taper", "SIMPLE_DEFORM"); tp.deform_method = "TAPER"; tp.factor = 0.35; tp.deform_axis = "Z"
    finish(o, M["enamel"], name=f"SM_Reaper_Tooth_{kind}", smooth=True)
    if parent:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def tooth_kind(deg):
    a = abs(deg)
    return "incisor" if a < 24 else "canine" if a < 36 else "premolar" if a < 56 else "molar"


trng = random.Random(42)


def arch(t, half_w, front_y, depth):
    """parabolic dental arch, t in [-1, 1]: returns position (x, y) and tangent angle"""
    x = half_w * t; y = front_y + depth * t * t
    ang = math.atan2(2 * depth * t, half_w)  # slope of the curve
    return x, y, ang


def kind_for(t):
    a = abs(t)
    return "incisor" if a < 0.3 else "canine" if a < 0.42 else "premolar" if a < 0.66 else "molar"


upper_t = [-0.95, -0.81, -0.66, -0.53, -0.41, -0.28, -0.1, 0.1, 0.28, 0.41, 0.53, 0.66, 0.81, 0.95]
for i, t in enumerate(upper_t):  # upper teeth hanging from the maxilla
    if i == 8:
        continue  # a missing tooth
    x, y, ang = arch(t, 0.032, -0.087, 0.029)
    k = kind_for(t)
    loc = HEAD + V((x, y, -0.081 + trng.uniform(-0.0012, 0.0012) - (0.002 if k == "canine" else 0)))
    o = tooth(loc, ang, k, chip=(i == 4))
    o.rotation_euler.x += trng.uniform(-0.12, 0.12); o.rotation_euler.y += trng.uniform(-0.1, 0.1)
lower_t = [-0.9, -0.76, -0.62, -0.49, -0.37, -0.24, -0.08, 0.08, 0.24, 0.37, 0.49, 0.62, 0.76, 0.9]
for i, t in enumerate(lower_t):  # lower teeth on the jaw, open with it
    x, y, ang = arch(t, 0.029, -0.083, 0.027)
    k = kind_for(t)
    t_o = tooth(HEAD + V((x, y, -0.0915 + trng.uniform(-0.001, 0.001))), ang, k)
    t_o.rotation_euler.x += trng.uniform(-0.1, 0.1)
    t_o.parent = JAWPIV; t_o.matrix_parent_inverse = JAWPIV.matrix_world.inverted()
jaw.parent = JAWPIV; jaw.matrix_parent_inverse = JAWPIV.matrix_world.inverted()
JAWPIV.rotation_euler = (math.radians(-9), 0, 0)  # menacing, slightly open

# vertebrae neck (replaces the plain cylinder)
for k in range(5):
    z = HEAD.z - 0.1 - k * 0.022
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.017, depth=0.014, location=(0, 0.012, z))
    finish(active(), M["skull"], name="SM_Reaper_Vertebra", bevel=0.003)
    box((0, 0.033, z - 0.002), (0.008, 0.022, 0.008), M["skull"], "SM_Reaper_VertebraSpine", rot=(0.35, 0, 0), bevel=0.002)
    box((0, 0.012, z), (0.05, 0.008, 0.006), M["skull"], "SM_Reaper_VertebraWing", bevel=0.002)

# Neck / spine
cyl_between(HEAD + Vector((0, 0.012, -0.1)), (0, 0.012, 1.48), 0.008, M["skull"], name="SM_Reaper_SpinalCord")

# Torso core + lamellar chest bands (tier-2 panel breaks)
torso = cyl_between((0, 0, 1.02), (0, 0.01, 1.50), 0.135, M["cloth_dark"], r2=0.165, verts=24, name="SM_Reaper_Torso", sub=1)
torso.scale = (1.0, 0.68, 1)
for k in range(6):
    z = 1.13 + k * 0.058
    rr = 0.168 + 0.012 * math.sin(k * 0.9) - 0.012 * (k < 2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rr, depth=0.05, location=(0, 0.0, z))
    band = active(); band.scale = (1.05, 0.72, 1)
    finish(band, M["steel"] if k % 2 == 0 else M["steel_edge"] if k == 5 else M["steel"], bevel=0.008, name=f"SM_Reaper_ChestBand{k}")
# chest plate with engraved rim
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.165, location=(0, -0.055, 1.37))
cp = active(); cp.scale = (1.0, 0.55, 0.85); finish(cp, M["steel"], sub=1, name="SM_Reaper_ChestPlate")
box((0, -0.143, 1.38), (0.018, 0.018, 0.17), M["steel_edge"], "SM_Reaper_ChestRidge", bevel=0.006)
for k in range(3):  # rune strip on the chest
    box((-0.035 + k * 0.035, -0.138, 1.37), (0.008, 0.004, 0.05), M["rune"], f"SM_Reaper_ChestRune{k}")

# Belt + buckle + hanging chain
bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.026, location=(0, 0, 1.05))
belt = active(); belt.scale = (1.02, 0.74, 0.9); finish(belt, M["leather"], name="SM_Reaper_Belt")
bpy.ops.mesh.primitive_torus_add(major_radius=0.18, minor_radius=0.016, location=(0, 0, 0.98))
belt2 = active(); belt2.scale = (1.02, 0.76, 0.9); finish(belt2, M["leather"], name="SM_Reaper_Belt2")
box((0, -0.148, 1.05), (0.07, 0.022, 0.06), M["steel_edge"], "SM_Reaper_Buckle", bevel=0.006)
for k in range(9):
    a = k * 0.5
    bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.003, location=(0.1 + 0.01 * math.sin(k), -0.135, 1.02 - k * 0.022),
                                     rotation=(0, (k % 2) * math.pi / 2, 0))
    finish(active(), M["steel_edge"], name=f"SM_Reaper_Chain{k}")

# Pauldrons: stacked plates + spikes (big silhouette read)
for sx in (-1, 1):
    base = Vector((0.225 * sx, 0.0, 1.47))
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.11 - k * 0.01,
                                             location=base + Vector((0.025 * sx * k, 0, -0.045 * k)))
        p = active(); p.scale = (1.15, 1.0, 0.55)
        finish(p, M["steel"], sub=1, name=f"SM_Reaper_Pauldron{k}")
        bpy.ops.mesh.primitive_torus_add(major_radius=0.11 - k * 0.01, minor_radius=0.006,
                                         location=base + Vector((0.025 * sx * k, 0, -0.045 * k - 0.005)))
        e = active(); e.scale = (1.15, 1.0, 1); finish(e, M["steel_edge"], name=f"SM_Reaper_PauldronEdge{k}")
    for k in range(4):  # spikes
        a = -0.6 + k * 0.45
        tip = base + Vector((math.cos(a) * 0.08 * sx + 0.05 * sx, math.sin(a) * 0.08, 0.06))
        cyl_between(tip, tip + Vector((0.07 * sx, 0.01 * k - 0.02, 0.11)), 0.02, M["steel"], r2=0.0, verts=8,
                    name="SM_Reaper_Spike")

# Arms (right arm holds the scythe in front, left arm low at the side)
R_SH, R_EL, R_WR = Vector((-0.25, 0.0, 1.42)), Vector((-0.34, -0.12, 1.17)), Vector((-0.3, -0.3, 1.06))
L_SH, L_EL, L_WR = Vector((0.25, 0.0, 1.42)), Vector((0.31, 0.03, 1.13)), Vector((0.3, -0.04, 0.88))
for sh, el, wr, side in ((R_SH, R_EL, R_WR, "R"), (L_SH, L_EL, L_WR, "L")):
    cyl_between(sh, el, 0.048, M["cloth_dark"], r2=0.04, name=f"SM_Reaper_UpperArm_{side}", sub=1)
    cyl_between(el, wr, 0.045, M["cloth_dark"], r2=0.035, name=f"SM_Reaper_Forearm_{side}", sub=1)
    sphere(el, 0.05, (1, 1, 1), M["steel"], f"SM_Reaper_Elbow_{side}", sub=1)
    # bracer with glowing runes
    mid = el.lerp(wr, 0.55)
    br = cyl_between(el.lerp(wr, 0.25), el.lerp(wr, 0.92), 0.048, M["steel"], r2=0.042, verts=16, name=f"SM_Reaper_Bracer_{side}", bevel=0.006)
    d = (wr - el).normalized()
    side_v = d.cross(Vector((0, 0, 1))).normalized()
    for k in range(3):
        p = el.lerp(wr, 0.4 + k * 0.15) - side_v * 0.048 * (1 if side == "R" else -1) + Vector((0, -0.01, 0))
        box(p, (0.012, 0.012, 0.025), M["rune"], f"SM_Reaper_BracerRune_{side}{k}")
    # bony hand: palm + 4 curled two-segment fingers + thumb
    hand_dir = d
    palm = wr + hand_dir * 0.05
    sphere(palm, 0.035, (1, 0.7, 1.15), M["bone"], f"SM_Reaper_Palm_{side}", sub=1, segs=12, rings=8)
    for f in range(4):
        off = side_v * (-0.027 + f * 0.018)
        k1 = palm + hand_dir * 0.035 + off
        k2 = k1 + hand_dir * 0.03 + Vector((0, -0.02, -0.01))
        k3 = k2 + Vector((0, -0.005, -0.03)) + hand_dir * 0.005
        cyl_between(k1, k2, 0.008, M["bone"], verts=8, name="SM_Reaper_Finger")
        cyl_between(k2, k3, 0.007, M["bone"], r2=0.004, verts=8, name="SM_Reaper_Finger")
    cyl_between(palm - side_v * 0.03, palm - side_v * 0.05 + Vector((0, -0.04, -0.01)), 0.009, M["bone"], verts=8, name="SM_Reaper_Thumb")

# Legs + armoured boots (mostly hidden by the robe, visible at the hem)
for sx in (-1, 1):
    hip, knee, ankle = Vector((0.09 * sx, 0, 0.95)), Vector((0.105 * sx, -0.04, 0.5)), Vector((0.115 * sx, 0.0, 0.1))
    cyl_between(hip, knee, 0.062, M["cloth_dark"], r2=0.05, name="SM_Reaper_Thigh", sub=1)
    cyl_between(knee, ankle, 0.05, M["steel"], r2=0.042, name="SM_Reaper_Greave", bevel=0.006)
    sphere(knee + Vector((0, -0.04, 0)), 0.06, (1, 0.8, 1.1), M["steel_edge"], "SM_Reaper_Knee", sub=1)
    b = box(ankle + Vector((0, -0.07, -0.05)), (0.09, 0.22, 0.09), M["steel"], "SM_Reaper_Boot", bevel=0.03)

# Robe skirt (front/sides) + flowing back cloak, both tattered
tattered("SM_Reaper_Robe", 1.06, 0.05, 0.195, 0.34, 0, 2 * math.pi, 56, 22, 0.55, M["cloth"],
         depth_y=0.72, wind=0.18, folds=0.05, seed=3, closed=True)
tattered("SM_Reaper_Cloak", 1.52, 0.02, 0.255, 0.55, math.radians(-15), math.radians(195), 60, 26, 0.45, M["cloth_dark"],
         depth_y=0.85, wind=0.55, folds=0.06, seed=11, hunch=0.03)
# ================================================================ SCYTHE (crescent axe-scythe)
SCY = bpy.data.collections.new("CHAR_GraveReaper_Scythe"); CHAR.children.link(SCY)
shaft_bot = Vector((-0.05, -0.2, 0.86))
shaft_top = Vector((-0.88, -0.44, 1.32))
grip = R_WR + (R_WR - R_EL).normalized() * 0.05
_d = (shaft_top - shaft_bot).normalized()  # slide the shaft so it passes through the grip
_off = grip - (shaft_bot + _d * (grip - shaft_bot).dot(_d))
shaft_bot = shaft_bot + _off; shaft_top = shaft_top + _off
cyl_between(shaft_bot, shaft_top, 0.022, M["wood"], verts=12, name="SM_Scythe_Shaft")
for k in range(9):  # leather wraps
    p = shaft_bot.lerp(shaft_top, 0.12 + k * 0.035)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.006, location=p)
    t = active(); t.rotation_mode = "QUATERNION"
    t.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((shaft_top - shaft_bot).normalized())
    finish(t, M["leather"], name="SM_Scythe_Wrap", coll=SCY)
cyl_between(shaft_top - (shaft_top - shaft_bot).normalized() * 0.08, shaft_top + (shaft_top - shaft_bot).normalized() * 0.04,
            0.034, M["steel"], verts=12, name="SM_Scythe_Collar", bevel=0.005)
for o in [o for o in CHAR.objects if o.name.startswith(("SM_Scythe_Shaft", "SM_Scythe_Collar"))]:
    link(o, SCY)
for k in range(10):  # chain hanging from the head
    bpy.ops.mesh.primitive_torus_add(major_radius=0.014, minor_radius=0.0035,
                                     location=shaft_top + Vector((0.06, 0.0, -0.03 - k * 0.026)), rotation=(0, (k % 2) * math.pi / 2, 0))
    finish(active(), M["steel_edge"], name="SM_Scythe_Chain", coll=SCY)


def blade_shape(spine, w0, w1, inner=0.25, n=28):
    """spine: (p0, ctrl, tip) 2D in the blade plane (x, z). Returns a closed outline."""
    p0, c, p2 = [Vector(p) for p in spine]
    outer, inn = [], []
    for i in range(n + 1):
        t = i / n
        p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2
        dp = 2 * (1 - t) * (c - p0) + 2 * t * (p2 - c)
        nrm = Vector((-dp.y, dp.x)).normalized()
        w = (w0 + (w1 - w0) * t) * (math.sin(min(1, t * 1.6 + 0.15) * math.pi / 1.0) ** 0.35 if t > 0.0 else 1)
        w = w0 * (1 - t) ** 0.7 + 0.002
        outer.append(p + nrm * w)
        inn.append(p - nrm * w * inner)
    return outer + list(reversed(inn))


def extrude_blade(outline, name, thick=0.016):
    bm = bmesh.new()
    vs = [bm.verts.new((p.x, 0.0, p.y)) for p in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    ext = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext, vec=(0, thick, 0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, -thick / 2, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_from_bm(bm, name, M["blade"], coll=SCY, smooth=False)
    bv = o.modifiers.new("Bevel", "BEVEL"); bv.width = 0.004; bv.segments = 2
    return o


# Blade lives in the X/Z plane, then is placed at the shaft head and tilted to face the camera.
lower = blade_shape(((0, 0), (-0.42, -0.08), (-0.18, -0.78)), 0.13, 0.0, inner=0.35)
upper = blade_shape(((0, 0.02), (-0.16, 0.08), (-0.2, 0.26)), 0.07, 0.0, inner=0.4)
bl = extrude_blade(lower, "SM_Scythe_BladeLower")
bu = extrude_blade(upper, "SM_Scythe_BladeUpper")
# runes along the lower blade's spine (glyphs made from tiny bars, slightly proud of both faces)
glyphs = []
for i in range(9):
    t = 0.12 + i * 0.085
    p0, c, p2 = Vector((0, 0)), Vector((-0.42, -0.08)), Vector((-0.18, -0.78))
    p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2
    for face_y in (-0.0095, 0.0095):
        for s in range(rng.randint(2, 3)):
            ang = rng.choice((0, 0.6, -0.6, math.pi / 2))
            l = rng.uniform(0.018, 0.03)
            g = box((p.x + rng.uniform(-0.008, 0.008), face_y, p.y + rng.uniform(-0.01, 0.01)), (0.004, 0.002, l), M["rune"],
                    "SM_Scythe_Rune", rot=(0, ang, 0), coll=SCY)
            glyphs.append(g)
head = bpy.data.objects.new("EMPTY_ScytheHead", None); SCY.objects.link(head)
for o in [bl, bu] + glyphs:
    o.parent = head
head.location = shaft_top
head.scale = (1.45, 1.45, 1.45)
head.rotation_euler = (math.radians(4), math.radians(-18), math.radians(32))

# ================================================================ SPIRIT WISPS (emissive curves)
def wisp(start, length, turns, radius, seed, name, thick=0.012):
    r = random.Random(seed)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS"); n = 8
    sp.points.add(n - 1)
    for i in range(n):
        t = i / (n - 1)
        a = t * turns * 2 * math.pi + seed
        x = start.x + math.cos(a) * radius * (1 - t * 0.5) + r.uniform(-0.006, 0.006)
        y = start.y + math.sin(a) * radius * (1 - t * 0.5) + r.uniform(-0.006, 0.006)
        z = start.z + t * length
        sp.points[i].co = (x, y, z, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.bevel_depth = thick; cu.bevel_resolution = 3
    # taper: thick at the base, sharp at the tip
    tp = bpy.data.curves.new(name + "_taper", "CURVE"); s2 = tp.splines.new("BEZIER"); s2.bezier_points.add(1)
    s2.bezier_points[0].co = (0, 1, 0); s2.bezier_points[1].co = (1, 0, 0)
    for bp in s2.bezier_points:
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    to = bpy.data.objects.new(name + "_taper", tp); ENV.objects.link(to); to.hide_render = True; to.hide_viewport = True
    cu.taper_object = to
    o = bpy.data.objects.new(name, cu); CHAR.objects.link(o)
    o.data.materials.append(M["wisp"])
    return o


wisp_spots = [
    (Vector((-0.25, 0.02, 1.5)), 0.35, 0.8, 0.05), (Vector((0.25, 0.02, 1.5)), 0.4, 0.9, 0.05),
    (Vector((-0.38, -0.1, 1.15)), 0.25, 0.6, 0.04), (Vector((0.38, 0.0, 1.0)), 0.3, 0.7, 0.05),
    (Vector((0.42, 0.05, 0.7)), 0.35, 0.6, 0.06), (Vector((-1.1, -0.5, 0.75)), 0.55, 1.0, 0.07),
    (Vector((-1.2, -0.52, 0.45)), 0.5, 0.9, 0.06),     (Vector((0.15, 0.25, 1.55)), 0.45, 1.1, 0.07),
]
for i, (p, l, tr, rad) in enumerate(wisp_spots):
    for k in range(2):
        wisp(p + Vector((0.02 * k, 0.01 * k, 0)), l * (1 - 0.25 * k), tr, rad * (1 + 0.4 * k), i * 3 + k, f"FX_Wisp_{i}_{k}",
             thick=0.02 - 0.006 * k)
for i in range(25):  # embers
    p = Vector((rng.uniform(-1.1, 0.6), rng.uniform(-0.5, 0.4), rng.uniform(0.5, 1.9)))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.003, 0.008), location=p)
    finish(active(), M["ember"], name="FX_Ember")


# ================================================================ ROOT: turn the character to face screen-left (like the concept)
ROOT = bpy.data.objects.new("ROOT_GraveReaper", None); CHAR.objects.link(ROOT)
for o in list(CHAR.all_objects):
    if o is not ROOT and o.parent is None:
        o.parent = ROOT
ROOT.rotation_euler = (0, 0, math.radians(-55))

# ---- Rig + animations (inserted into build_reaper.py after the ROOT block) ---------------------
# Game rig: ~20 deform bones, glTF-friendly. Hard parts (armour, bone, scythe) follow one bone rigidly
# (joined per bone to keep draw calls low); robe + cloak are skinned with procedural weights.
# Animations: Idle (loop), Attack, Hit, Death. 30 fps.
scene.render.fps = 30
ROOT.rotation_euler = (0, 0, 0)          # rig in model space; the hero angle is re-applied afterwards
bpy.context.view_layer.update()
RINV = ROOT.matrix_world.inverted()

arm_d = bpy.data.armatures.new("RIG_GraveReaper")
ARM = bpy.data.objects.new("RIG_GraveReaper", arm_d); CHAR.objects.link(ARM); ARM.parent = ROOT
bpy.context.view_layer.objects.active = ARM
for o in bpy.context.selected_objects:
    o.select_set(False)
ARM.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
EB = arm_d.edit_bones


def bone(name, head, tail, parent=None, roll=0.0):
    b = EB.new(name); b.head = head; b.tail = tail; b.roll = roll
    if parent:
        b.parent = EB[parent]; b.use_connect = False
    return b


hand_dir_R = (R_WR - R_EL).normalized(); hand_dir_L = (L_WR - L_EL).normalized()
bone("root", (0, 0, 0), (0, 0.25, 0))
bone("hips", (0, 0, 0.95), (0, 0, 1.1), "root")
bone("spine", (0, 0, 1.1), (0, 0, 1.3), "hips")
bone("chest", (0, 0, 1.3), (0, 0.005, 1.5), "spine")
bone("neck", (0, 0.012, 1.5), (0, 0.012, 1.6), "chest")
bone("head", (0, 0.012, 1.6), (0, -0.01, 1.82), "neck")
bone("jaw", HEAD + Vector((0, -0.002, -0.055)), HEAD + Vector((0, -0.075, -0.1)), "head")
for side, sh, el, wr, hd in (("R", R_SH, R_EL, R_WR, hand_dir_R), ("L", L_SH, L_EL, L_WR, hand_dir_L)):
    bone(f"shoulder.{side}", (0.06 * (1 if side == "L" else -1), 0, 1.44), sh, "chest")
    bone(f"upperarm.{side}", sh, el, f"shoulder.{side}")
    bone(f"forearm.{side}", el, wr, f"upperarm.{side}")
    bone(f"hand.{side}", wr, wr + hd * 0.09, f"forearm.{side}")
for side, sx in (("R", -1), ("L", 1)):
    hip, knee, ankle = Vector((0.09 * sx, 0, 0.95)), Vector((0.105 * sx, -0.04, 0.5)), Vector((0.115 * sx, 0.0, 0.1))
    bone(f"thigh.{side}", hip, knee, "hips")
    bone(f"shin.{side}", knee, ankle, f"thigh.{side}")
    bone(f"foot.{side}", ankle, ankle + Vector((0, -0.14, -0.06)), f"shin.{side}")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()
BONES = list(arm_d.bones)

# ---------- collect character parts, bake modifiers to plain meshes
parts = [o for o in CHAR.all_objects if o.type in ("MESH", "CURVE") and o is not ARM]
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.convert(target="MESH")
parts = [o for o in CHAR.all_objects if o.type == "MESH"]

CLOTH = ("SM_Reaper_Robe", "SM_Reaper_Cloak")
SCYTHE_NAMES = ("SM_Scythe",)


def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def pick_bone(o, p):
    n = o.name
    par = o.parent.name if o.parent else ""
    if n.startswith(SCYTHE_NAMES) or par == "EMPTY_ScytheHead":
        return "hand.R"
    if par == "EMPTY_JawHinge" or n.startswith("SM_Reaper_Jaw"):
        return "jaw"
    if n.startswith(("SM_Reaper_Skull", "SM_Reaper_Eye", "SM_Reaper_Socket", "SM_Reaper_Cheek", "SM_Reaper_Tooth")):
        return "head"
    if n.startswith(("SM_Reaper_Vertebra", "SM_Reaper_SpinalCord")):
        return "neck"
    if n.startswith(("SM_Reaper_Pauldron", "SM_Reaper_Spike")):
        return "shoulder.L" if p.x > 0 else "shoulder.R"
    if n.startswith(("SM_Reaper_Belt", "SM_Reaper_Buckle", "SM_Reaper_Chain")):
        return "hips"
    if n.startswith("FX_Ember"):
        return "chest"
    best, bd = "chest", 9e9
    for b in BONES:
        if b.name == "root":
            continue
        d = seg_dist(p, b.head_local, b.tail_local)
        if d < bd:
            best, bd = b.name, d
    return best


groups = {}
cloth_objs = []
for o in parts:
    if o.name.startswith(CLOTH):
        cloth_objs.append(o); continue
    p = RINV @ o.matrix_world.translation
    if o.type == "MESH" and len(o.data.vertices):
        p = RINV @ (o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)))
    groups.setdefault(pick_bone(o, p), []).append(o)

for bname, objs in groups.items():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = f"SM_Reaper_{bname.replace('.', '_')}"
    mw = j.matrix_world.copy()
    j.parent = ARM; j.parent_type = "BONE"; j.parent_bone = bname
    bpy.context.view_layer.update()
    j.matrix_world = mw

# eye lights follow the head
for lo in [o for o in CHAR.all_objects if o.type == "LIGHT"]:
    mw = lo.matrix_world.copy(); lo.parent = ARM; lo.parent_type = "BONE"; lo.parent_bone = "head"
    bpy.context.view_layer.update(); lo.matrix_world = mw

# ---------- cloth: one skinned mesh, procedural weights (hips/thighs for the robe, chest->spine->hips for the cloak)
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in cloth_objs:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.select_set(True)
bpy.context.view_layer.objects.active = cloth_objs[0]
bpy.ops.object.join()
cloth = bpy.context.view_layer.objects.active; cloth.name = "SM_Reaper_Cloth"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
VG = {n: cloth.vertex_groups.new(name=n) for n in ("hips", "spine", "chest", "thigh.L", "thigh.R", "shin.L", "shin.R")}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


for v in cloth.data.vertices:
    p = RINV @ (cloth.matrix_world @ v.co)
    w = {}
    if p.z > 1.3:
        w["chest"] = 1.0
    elif p.z > 1.1:
        t = (p.z - 1.1) / 0.2; w["chest"] = t; w["spine"] = 1 - t
    else:
        s = clamp(0.5 + p.x / 0.22)                 # 1 = left side, 0 = right side
        front = clamp(-p.y / 0.25 + 0.4)             # legs drive the front of the robe more than the back cloak
        leg = clamp((1.0 - p.z) / 0.55, 0, 0.75) * front
        shin = clamp((0.45 - p.z) / 0.4, 0, 0.5) * front
        w["hips"] = max(0.0, 1 - leg)
        w["thigh.L"] = (leg - shin) * s; w["thigh.R"] = (leg - shin) * (1 - s)
        w["shin.L"] = shin * s; w["shin.R"] = shin * (1 - s)
        if p.z > 0.95:
            w["spine"] = (p.z - 0.95) / 0.15; w["hips"] *= 1 - w["spine"]
    tot = sum(w.values()) or 1
    for n, x in w.items():
        if x > 1e-4:
            VG[n].add([v.index], x / tot, "REPLACE")
cloth.parent = ARM
amod = cloth.modifiers.new("Armature", "ARMATURE"); amod.object = ARM

# remove the now-empty helper empties
for n in ("EMPTY_ScytheHead", "EMPTY_JawHinge"):
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)

# ---------- animation helpers: pose by aiming limbs / rotating about model-space axes
PB = ARM.pose.bones
for pb in PB:
    pb.rotation_mode = "QUATERNION"
ORDER = [b.name for b in BONES]  # bones are created parent-first
REST = {b.name: b.matrix_local.to_3x3() for b in BONES}


def solve_pose(spec):
    """spec: {bone: ('aim', dir) | ('rot', axis, deg)} in model space. Returns local quaternions."""
    acc, out = {}, {}
    for n in ORDER:
        b = arm_d.bones[n]
        pd = acc[b.parent.name] if b.parent else Quaternion()
        s = spec.get(n)
        if s is None:
            tot = pd.copy()
        elif s[0] == "rot":
            tot = pd @ Quaternion(Vector(s[1]).normalized(), math.radians(s[2]))
        else:
            rest_dir = (b.tail_local - b.head_local).normalized()
            cur = pd @ rest_dir
            tot = cur.rotation_difference(Vector(s[1]).normalized()) @ pd
        acc[n] = tot
        r = pd.inverted() @ tot
        M3 = REST[n]
        out[n] = (M3.inverted() @ r.to_matrix() @ M3).to_quaternion()
    return out


def key(action, frame, spec, loc=None):
    ARM.animation_data_create(); ARM.animation_data.action = action
    q = solve_pose(spec)
    for n, qq in q.items():
        PB[n].rotation_quaternion = qq
        PB[n].keyframe_insert("rotation_quaternion", frame=frame, group=n)
    for n in ("hips", "root"):
        PB[n].location = (0, 0, 0)
    if loc:
        for n, l in loc.items():
            # pose-bone location is in bone space: convert model-space offset
            PB[n].location = REST[n].inverted() @ Vector(l)
    for n in ("hips", "root"):
        PB[n].keyframe_insert("location", frame=frame, group=n)


def new_action(name):
    a = bpy.data.actions.new(name); a.use_fake_user = True
    return a


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
REST_R_UP = (R_EL - R_SH); REST_R_FO = (R_WR - R_EL)

# Idle: slow breathing, head sway, scythe bob, jaw chatter, spectral float (loop 0..60)
A = {}
A["Idle"] = new_action("Idle")
key(A["Idle"], 0, {"chest": ("rot", X, 2), "head": ("rot", X, -3), "jaw": ("rot", X, 2)}, {"hips": (0, 0, 0.0)})
key(A["Idle"], 30, {"chest": ("rot", X, -1.5), "spine": ("rot", X, 1), "head": ("rot", (0.2, 0, 1), 6),
                    "jaw": ("rot", X, 9), "upperarm.R": ("rot", X, -6), "upperarm.L": ("rot", X, 4)}, {"hips": (0, 0, 0.012)})
key(A["Idle"], 60, {"chest": ("rot", X, 2), "head": ("rot", X, -3), "jaw": ("rot", X, 2)}, {"hips": (0, 0, 0.0)})

# Attack: wind-up overhead, big diagonal slash, follow-through, recover (0..45)
A["Attack"] = new_action("Attack")
key(A["Attack"], 0, {})
key(A["Attack"], 11, {"spine": ("rot", Z, -12), "chest": ("rot", (0.3, 0, -1), 26), "head": ("rot", X, -10),
                      "upperarm.R": ("aim", (-0.35, 0.35, 0.87)), "forearm.R": ("aim", (0.1, 0.5, 0.86)), "hand.R": ("aim", (0.2, 0.85, 0.3)),
                      "upperarm.L": ("aim", (0.5, -0.4, -0.3)), "jaw": ("rot", X, 14)}, {"hips": (0, 0.03, -0.02)})
key(A["Attack"], 15, {"spine": ("rot", Z, -14), "chest": ("rot", (0.3, 0, -1), 30), "head": ("rot", X, -12),
                      "upperarm.R": ("aim", (-0.3, 0.4, 0.87)), "forearm.R": ("aim", (0.15, 0.55, 0.82)), "hand.R": ("aim", (0.25, 0.9, 0.2)),
                      "upperarm.L": ("aim", (0.5, -0.45, -0.3)), "jaw": ("rot", X, 18)}, {"hips": (0, 0.035, -0.025)})
key(A["Attack"], 21, {"spine": ("rot", Z, 16), "chest": ("rot", (1, 0, 0.6), 30), "head": ("rot", X, 12),
                      "upperarm.R": ("aim", (-0.15, -0.95, -0.25)), "forearm.R": ("aim", (0.55, -0.7, -0.45)), "hand.R": ("aim", (0.3, -0.35, -0.9)),
                      "upperarm.L": ("aim", (0.35, 0.2, -0.9)), "thigh.R": ("rot", X, 18), "shin.R": ("rot", X, -22),
                      "jaw": ("rot", X, 4)}, {"hips": (0, -0.08, -0.05)})
key(A["Attack"], 28, {"spine": ("rot", Z, 20), "chest": ("rot", (1, 0, 0.7), 34), "head": ("rot", X, 14),
                      "upperarm.R": ("aim", (0.15, -0.85, -0.5)), "forearm.R": ("aim", (0.75, -0.4, -0.55)), "hand.R": ("aim", (0.4, -0.1, -0.9)),
                      "upperarm.L": ("aim", (0.35, 0.25, -0.9)), "thigh.R": ("rot", X, 20), "shin.R": ("rot", X, -25)},
    {"hips": (0, -0.09, -0.06)})
key(A["Attack"], 45, {})

# Hit: knocked back, head snaps, recovers (0..24)
A["Hit"] = new_action("Hit")
key(A["Hit"], 0, {})
key(A["Hit"], 4, {"spine": ("rot", X, -10), "chest": ("rot", X, -16), "head": ("rot", (1, 0, 0.4), -24),
                   "upperarm.L": ("aim", (0.8, 0.2, -0.3)), "upperarm.R": ("rot", X, -20), "jaw": ("rot", X, 22)},
    {"hips": (0, 0.09, 0.0)})
key(A["Hit"], 10, {"spine": ("rot", X, -4), "chest": ("rot", X, -6), "head": ("rot", X, -8), "jaw": ("rot", X, 10)},
    {"hips": (0, 0.04, 0.0)})
key(A["Hit"], 24, {})

# Death: knees buckle, collapses forward, skull droops, scythe drops (0..50, holds last pose)
A["Death"] = new_action("Death")
key(A["Death"], 0, {})
key(A["Death"], 10, {"chest": ("rot", X, -12), "head": ("rot", X, -25), "jaw": ("rot", X, 28),
                     "upperarm.L": ("aim", (0.6, 0.2, 0.2)), "upperarm.R": ("aim", (-0.6, 0.0, 0.3))}, {"hips": (0, 0.03, 0.0)})
key(A["Death"], 26, {"spine": ("rot", X, 25), "chest": ("rot", X, 30), "head": ("rot", X, 35), "jaw": ("rot", X, 32),
                     "thigh.L": ("rot", X, 70), "thigh.R": ("rot", X, 65), "shin.L": ("rot", X, -110), "shin.R": ("rot", X, -105),
                     "upperarm.L": ("aim", (0.3, -0.3, -0.9)), "upperarm.R": ("aim", (-0.3, -0.4, -0.85)),
                     "forearm.R": ("aim", (-0.2, -0.9, -0.3))}, {"hips": (0, 0.02, -0.45)})
key(A["Death"], 40, {"spine": ("rot", X, 45), "chest": ("rot", X, 40), "head": ("rot", (1, 0, 0.3), 55), "jaw": ("rot", X, 35),
                     "thigh.L": ("rot", X, 80), "thigh.R": ("rot", X, 78), "shin.L": ("rot", X, -125), "shin.R": ("rot", X, -120),
                     "upperarm.L": ("aim", (0.2, -0.5, -0.85)), "upperarm.R": ("aim", (-0.2, -0.6, -0.8)),
                     "forearm.R": ("aim", (-0.1, -0.95, -0.2))}, {"hips": (0, -0.05, -0.62)})
key(A["Death"], 50, {"spine": ("rot", X, 47), "chest": ("rot", X, 42), "head": ("rot", (1, 0, 0.3), 58), "jaw": ("rot", X, 30),
                     "thigh.L": ("rot", X, 80), "thigh.R": ("rot", X, 78), "shin.L": ("rot", X, -125), "shin.R": ("rot", X, -120),
                     "upperarm.L": ("aim", (0.2, -0.5, -0.85)), "upperarm.R": ("aim", (-0.2, -0.6, -0.8)),
                     "forearm.R": ("aim", (-0.1, -0.95, -0.2))}, {"hips": (0, -0.06, -0.64)})

for a in A.values():  # snappier attack/hit curves: bezier with auto-clamped handles (default), loop idle cyclically
    for fc in a.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
idle_track = ARM.animation_data
ARM.animation_data.action = None
for name, a in A.items():  # stash each action on an NLA track so glTF exports them all
    tr = ARM.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, int(a.frame_range[0]), a); tr.mute = True
ARM.animation_data.action = None
for pb in PB:
    pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)

ROOT.rotation_euler = (0, 0, math.radians(-55))  # hero angle for renders
bpy.context.view_layer.update()


# ---- Skull aura (inserted after the rig): dark smoky fire with blue flame edges, rising off the skull ----
# Render-only volumetric (not exported to glTF; the game draws its own animated aura).
def aura_material():
    m = bpy.data.materials.new("MAT_Reaper_SkullAura"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.55)   # stretch noise upward = rising tongues
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 9
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.6
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"     # 1 at the centre -> 0 at the shell
    L.new(tc.outputs["Object"], gr.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    # thinner veil over the face (front = -Y) and at the bottom, thicker behind and above
    front = N.new("ShaderNodeMapRange"); front.inputs["From Min"].default_value = -0.9; front.inputs["From Max"].default_value = 0.3
    front.inputs["To Min"].default_value = 0.8; front.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Y"], front.inputs["Value"])
    up = N.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = -1.4; up.inputs["From Max"].default_value = 0.2
    up.inputs["To Min"].default_value = 0.25; up.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Z"], up.inputs["Value"])
    # density = smoothstep(noise - falloff) * front * up
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    L.new(nz.outputs["Fac"], sub.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(gr.outputs["Fac"], inv.inputs[1])          # 0 at centre .. 1 at shell
    fall = N.new("ShaderNodeMath"); fall.operation = "MULTIPLY"; fall.inputs[1].default_value = 0.55
    L.new(inv.outputs[0], fall.inputs[0]); L.new(fall.outputs[0], sub.inputs[1])
    ss = N.new("ShaderNodeMapRange"); ss.interpolation_type = "SMOOTHSTEP"
    ss.inputs["From Min"].default_value = 0.18; ss.inputs["From Max"].default_value = 0.42
    L.new(sub.outputs[0], ss.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(ss.outputs["Result"], m1.inputs[0]); L.new(front.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L.new(m1.outputs[0], m2.inputs[0]); L.new(up.outputs["Result"], m2.inputs[1])
    dens = N.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; dens.inputs[1].default_value = 900.0
    L.new(m2.outputs[0], dens.inputs[0])
    # glowing flame edges: a thin band where the smoke starts
    band = N.new("ShaderNodeMapRange"); band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = 0.12; band.inputs["From Max"].default_value = 0.2
    L.new(sub.outputs[0], band.inputs["Value"])
    bandInv = N.new("ShaderNodeMath"); bandInv.operation = "SUBTRACT"
    L.new(band.outputs["Result"], bandInv.inputs[0]); L.new(ss.outputs["Result"], bandInv.inputs[1])
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 5.0
    L.new(bandInv.outputs[0], em.inputs[0])
    em2 = N.new("ShaderNodeMath"); em2.operation = "MULTIPLY"; L.new(em.outputs[0], em2.inputs[0]); L.new(up.outputs["Result"], em2.inputs[1])
    vol = N.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*srgb("#0c0e14"), 1)
    vol.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1)
    vol.inputs["Emission Color"].default_value = (*srgb("#1440c8"), 1)
    L.new(dens.outputs[0], vol.inputs["Density"])
    L.new(em2.outputs[0], vol.inputs["Emission Strength"])
    L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])
    return m


bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, 0))
aura = active(); aura.name = "FX_SkullAura"
aura.data.materials.append(aura_material())
link(aura, ENV)                       # ENV = never exported
aura.scale = (0.17, 0.18, 0.25)
bpy.context.view_layer.update()
aura_mw = ROOT.matrix_world @ Matrix.Translation(HEAD + Vector((0, 0.0, 0.03))) @ Matrix.Diagonal((0.17, 0.18, 0.25, 1))
aura.parent = ARM; aura.parent_type = "BONE"; aura.parent_bone = "head"
bpy.context.view_layer.update()
aura.matrix_world = aura_mw
aura.visible_shadow = False
scene.cycles.volume_step_rate = 1.5

# ================================================================ ENVIRONMENT (render only, not exported)
ground_m = mat("MAT_Env_Ground", srgb("#2b2e27"), 0, 0.95, noise=0.5, noise_scale=3)
stone_m = mat("MAT_Env_Stone", srgb("#4a4f4c"), 0, 0.9, noise=0.45, noise_scale=6)
moss_m = mat("MAT_Env_Moss", srgb("#3b4a2a"), 0, 0.95, noise=0.4, noise_scale=10)
bark_m = mat("MAT_Env_Bark", srgb("#1e1c1a"), 0, 0.95, noise=0.4, noise_scale=12)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
g = active(); finish(g, ground_m, coll=ENV, name="SM_Env_Ground", smooth=False)
d = g.modifiers.new("Sub", "SUBSURF"); d.subdivision_type = "SIMPLE"; d.levels = d.render_levels = 6
dd = g.modifiers.new("Disp", "DISPLACE"); t = bpy.data.textures.new("ground", "CLOUDS"); t.noise_scale = 1.2; dd.texture = t; dd.strength = 0.15
for i, (x, y, rz, h) in enumerate([(-2.0, 1.2, 0.2, 0.8), (-1.2, 2.6, -0.1, 0.7), (1.4, 1.0, 0.15, 0.9), (2.3, 2.2, -0.25, 0.75),
                                   (-2.8, 3.5, 0.3, 0.9), (0.6, 3.8, 0.0, 0.6), (3.2, -0.3, 0.4, 1.0), (-3.2, -0.2, -0.3, 1.0),
                                   (1.9, 4.6, 0.1, 0.8), (-0.6, 5.5, -0.2, 0.9)]):
    s = box((x, y, h / 2), (0.45, 0.12, h), stone_m, f"SM_Env_Tomb{i}", rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.15, 0.15), rz),
            bevel=0.03, coll=ENV)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.225, depth=0.12, location=(x, y, h), rotation=(math.pi / 2, 0, rz))
    top = active(); top.rotation_euler = (math.pi / 2 + s.rotation_euler.x, s.rotation_euler.y, rz)
    finish(top, stone_m, coll=ENV, name=f"SM_Env_TombTop{i}", bevel=0.02)
# a mausoleum + dead trees for silhouette depth
box((3.8, 6.5, 1.6), (2.4, 2.0, 3.2), stone_m, "SM_Env_Mausoleum", bevel=0.05, coll=ENV)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.9, depth=1.0, location=(3.8, 6.5, 3.7), rotation=(0, 0, math.pi / 4))
finish(active(), stone_m, coll=ENV, name="SM_Env_MausoleumRoof", smooth=False)


def dead_tree(base, h, seed):
    r = random.Random(seed)
    def branch(p, d, l, rad, depth):
        q = p + d * l
        cyl_between(p, q, rad, bark_m, r2=rad * 0.65, verts=8, name="SM_Env_Branch")
        link(bpy.data.objects[-1] if False else bpy.context.active_object, ENV)
        if depth < 4:
            for _ in range(r.randint(2, 3)):
                nd = (d + Vector((r.uniform(-0.8, 0.8), r.uniform(-0.5, 0.5), r.uniform(-0.1, 0.5)))).normalized()
                branch(q, nd, l * 0.68, rad * 0.62, depth + 1)
    branch(base, Vector((0.05, 0, 1)).normalized(), h * 0.4, h * 0.05, 0)


dead_tree(Vector((-3.6, 4.5, 0)), 4.5, 1)
dead_tree(Vector((4.6, 3.2, 0)), 3.8, 2)
dead_tree(Vector((-1.5, 8.0, 0)), 5.0, 3)

# ================================================================ WORLD, FOG, LIGHTS
world = bpy.data.worlds.new("WORLD_Overcast"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*srgb("#26343a"), 1); bg.inputs["Strength"].default_value = 0.6
# depth fog: a big low-density volume box
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4, 2.5)); fog = active(); fog.scale = (20, 16, 5); fog.name = "FX_Fog"
fm = bpy.data.materials.new("MAT_Env_Fog"); fm.use_nodes = True
nt = fm.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Color"].default_value = (*srgb("#4a636c"), 1)
vol.inputs["Density"].default_value = 0.035 if not PREVIEW else 0.025
nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
fog.data.materials.append(fm); link(fog, ENV)


def light(name, kind, loc, energy, color, size=1.0, rot=None, target=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.size = size
    o = bpy.data.objects.new(name, ld); ENV.objects.link(o); o.location = loc
    if target is not None:
        c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o


tgt = bpy.data.objects.new("EMPTY_CamTarget_Reaper", None); ENV.objects.link(tgt); tgt.location = (-0.15, 0, 1.05)
light("LGT_Key_Overcast", "AREA", (-2.5, -3.0, 4.5), 600, srgb("#b4bec1"), size=4, target=tgt)
light("LGT_Rim_Blue", "AREA", (1.8, 2.5, 2.6), 550, srgb("#5cb8ff"), size=2, target=tgt)
light("LGT_Fill", "AREA", (2.5, -2.5, 1.0), 120, srgb("#8aa3ad"), size=3, target=tgt)
light("LGT_Head_Top", "SPOT", (-0.4, -0.8, 2.6), 60, srgb("#b4c4ca"), target=None)
light("LGT_Glow_Blade", "POINT", (-1.1, -0.6, 0.8), 30, srgb("#3fb0ff"))
light("LGT_Glow_Shoulders", "POINT", (0.3, 0.45, 1.25), 12, srgb("#3fb0ff"))

# ================================================================ RENDER
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24 if PREVIEW else 96
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 1
scene.cycles.max_bounces = 6
scene.render.resolution_x = 960 if PREVIEW else 1600
scene.render.resolution_y = int(scene.render.resolution_x * 768 / 1376)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3

cam_d = bpy.data.cameras.new("CAM_Reaper"); cam_d.lens = 50
cam = bpy.data.objects.new("CAM_Reaper_Hero", cam_d); ENV.objects.link(cam); scene.camera = cam
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"

shots = {
    "hero": ((-2.4, -5.9, 1.15), (-0.25, 0, 0.98), 50),
    "front": ((0, -4.6, 1.1), (0, 0, 1.0), 50),
    "side": ((-4.6, 0, 1.1), (0, 0, 1.0), 50),
    "back": ((1.2, 4.4, 1.3), (0, 0, 1.0), 50),
    "face": ((-0.28, -0.75, 1.72), (0, -0.04, 1.68), 70),
    "skull34": ((-0.55, -0.55, 1.75), (0, -0.03, 1.68), 70),
    "backclose": ((1.0, 1.6, 1.8), (0, 0.1, 1.45), 45),
}

# save the scene before rendering (so the .blend exists even if a render is interrupted)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "reaper.blend"))

for sname in SHOTS.split(","):
    pose_name = None
    if "@" in sname:  # e.g. Attack@21 renders that animation frame from the hero camera
        pose_name, fr = sname.split("@")
        ARM.animation_data.action = A[pose_name]; scene.frame_set(int(fr))
        loc, aim, lens = shots["hero"]
    else:
        ARM.animation_data.action = None
        for pb in PB:
            pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
        scene.frame_set(0)
        loc, aim, lens = shots[sname]
    cam.location = loc; tgt.location = aim; cam_d.lens = lens
    tag = sname.replace("@", "_f")
    scene.render.filepath = os.path.join(OUT, f"reaper_{tag}{'_preview' if PREVIEW else ''}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)

# ================================================================ EXPORT (character only)
if not PREVIEW or "--export" in ARGS:
    ARM.animation_data.action = None
    for pb in PB:
        pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
    scene.frame_set(0)
    ROOT.rotation_euler = (0, 0, 0)  # export facing -Y (glTF +Z forward), standing at the origin
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "reaper.blend"))  # keeps the full procedural shaders
    # glTF can't carry procedural noise/ramp/AO node chains: flatten each Principled input to its plain value
    FLAT = {"MAT_Reaper_SkullBone": srgb("#c9bea4"), "MAT_Reaper_EyeHalo": None}
    for mt in bpy.data.materials:
        if not mt.use_nodes:
            continue
        bsdf = mt.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        for inp_name in ("Base Color", "Normal", "Roughness"):
            inp = bsdf.inputs[inp_name]
            for lk in list(inp.links):
                mt.node_tree.links.remove(lk)
        if mt.name in FLAT and FLAT[mt.name]:
            bsdf.inputs["Base Color"].default_value = (*FLAT[mt.name], 1)
    bpy.ops.object.select_all(action="DESELECT")
    for o in CHAR.all_objects:
        if o.type in ("MESH", "ARMATURE", "EMPTY"):
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "reaper.glb"), use_selection=True, export_apply=True,
                              export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                              export_force_sampling=True, export_frame_step=1, export_lights=False)
    print("EXPORTED glb")
