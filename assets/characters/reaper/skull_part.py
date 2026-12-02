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

