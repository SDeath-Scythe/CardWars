"""Lane Rumble creature + building models -- realms "Cinder Wastes" and "Gloomwood".
Procedural build for Blender 4.2 (background mode). Same conventions/helpers/render recipe as build_creatures.py
(helpers are copied verbatim from there so that script stays untouched and this one is self-contained).

Run:   blender -b -P build_creatures_cinder_gloom.py -- [ids ...] [--no-render] [--samples N] [--blend]
       (no ids = build all 12)
Writes: game/assets/creatures/<id>.glb   (game model, one mesh, flat Principled materials, one emissive `glow`)
        game/assets/cards/<id>.png       (384x288 card portrait, Cycles)
Then:  python3 make_sheet_cinder_gloom.py  -> assets/creatures/contact_sheet_cinder_gloom.png
Convention: 1 unit = 1 m, Z up in Blender (+Y up in the GLB), model faces -Y in Blender
            (= +Z forward in glTF / three.js), origin at the feet (bottom centre, z = 0).
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Quaternion, Euler

V = Vector
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_GLB = os.path.join(ROOT, "game", "assets", "creatures")
OUT_PNG = os.path.join(ROOT, "game", "assets", "cards")
os.makedirs(OUT_GLB, exist_ok=True); os.makedirs(OUT_PNG, exist_ok=True)
NO_RENDER = "--no-render" in ARGS
SAVE_BLEND = "--blend" in ARGS
SAMPLES = 24
for i, a in enumerate(ARGS):
    if a == "--samples":
        SAMPLES = int(ARGS[i + 1])
IDS = [a for i, a in enumerate(ARGS) if not a.startswith("--") and (i == 0 or ARGS[i - 1] != "--samples")]


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


REALM = {  # card background tint, rim light colour
    "cinder": ("#e0502a", "#ff8a4a"),
    "gloom": ("#4f9a3a", "#b8f07a"),
}

# ====================================================================== build state
GLOW_SCALE = 0.45  # glTF emissive strength stays ~1.5-4: coloured glow, not clipped white
MATS = {}
PARTS = []
RNG = random.Random(1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); PARTS.clear()
    RNG.seed(1)


def mat(key, hexc, metal=0.0, rough=0.6, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexc), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*srgb(emit), 1)
        b.inputs["Emission Strength"].default_value = strength * GLOW_SCALE
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            if hasattr(m, attr):
                try:
                    setattr(m, attr, val)
                except Exception:
                    pass
    MATS[key] = m
    return m


def mats(spec):
    for k, v in spec.items():
        mat(k, *v) if isinstance(v, tuple) else mat(k, v)


def rotq(rot):
    if rot is None:
        return Quaternion()
    if isinstance(rot, Quaternion):
        return rot
    return Euler([math.radians(a) for a in rot], "XYZ").to_quaternion()


def fin(bm, m, loc=(0, 0, 0), rot=None, scale=(1, 1, 1), shade="smooth", angle=40, name="part"):
    if not isinstance(scale, (tuple, list, Vector)):
        scale = (scale, scale, scale)
    mtx = Matrix.Translation(V(loc)) @ rotq(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    bm.transform(mtx) if hasattr(bm, "transform") else bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    if shade == "smooth":
        me.shade_smooth()
    elif shade == "auto":
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
    else:
        me.shade_flat()
    PARTS.append(o)
    return o


def _bm_xform(bm, mtx):
    bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)


# ---------------------------------------------------------------------- primitives
def ell(loc, r, m, segs=16, rings=10, rot=None, shade="smooth"):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1)
    if not isinstance(r, (tuple, list)):
        r = (r, r, r)
    return fin(bm, m, loc, rot, r, shade)


def look_q(direction, up=V((0, 0, 1))):
    """quaternion rotating +Z onto direction"""
    return V((0, 0, 1)).rotation_difference(V(direction).normalized())


def cyl(p1, p2, r1, m, r2=None, verts=12, shade="auto", caps=True):
    p1, p2 = V(p1), V(p2)
    v = p2 - p1
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=verts, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=v.length)
    return fin(bm, m, (p1 + p2) / 2, look_q(v), 1, shade)


def box(loc, size, m, rot=None, bevel=0.0, segs=1, shade="auto", angle=35):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    _bm_xform(bm, Matrix.Diagonal((*size, 1)))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=segs, affect="EDGES", profile=0.5)
    return fin(bm, m, loc, rot, 1, shade, angle)


def lathe(profile, m, segs=12, loc=(0, 0, 0), rot=None, axis=None, scale=(1, 1, 1), shade="auto", angle=40,
          caps=True, rjitter=None, zfunc=None):
    """surface of revolution around local Z. profile = [(r, z), ...] bottom->top. r==0 -> pole."""
    bm = bmesh.new(); rings = []
    for k, (r, z) in enumerate(profile):
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            ring = []
            for i in range(segs):
                a = 2 * math.pi * i / segs
                rr = r * (rjitter(k, i) if rjitter else 1.0)
                zz = z + (zfunc(k, i) if zfunc else 0.0)
                ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), zz)))
            rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps:
        if len(rings[0]) > 1:
            bm.faces.new(list(reversed(rings[0])))
        if len(rings[-1]) > 1:
            bm.faces.new(rings[-1])
    q = look_q(axis) if axis is not None else rotq(rot)
    return fin(bm, m, loc, q, scale, shade, angle)


def torus(loc, R, r, m, rot=None, seg=16, rseg=6, shade="smooth", scale=(1, 1, 1)):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        a, b2 = rings[i], rings[(i + 1) % seg]
        for j in range(rseg):
            k = (j + 1) % rseg
            bm.faces.new((a[j], b2[j], b2[k], a[k]))
    return fin(bm, m, loc, rotq(rot), scale, shade)


def rock(loc, size, m, seed=0, sub=1, jitter=0.18, rot=None):
    rr = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        v.co *= 1 + rr.uniform(-jitter, jitter)
    if rot is None:
        rot = (rr.uniform(-12, 12), rr.uniform(-12, 12), rr.uniform(0, 360))
    return fin(bm, m, loc, rot, size, "flat")


def pumpkin(loc, r, h, m, ribs=8, spr=4, rings=12, groove=0.16, rot=None, dimple=0.35):
    segs = ribs * spr
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        phi = math.atan2(y, x)
        lobe = abs(math.sin(ribs * phi / 2)) ** 0.6
        k = (1 - groove) + groove * lobe
        rho = math.hypot(x, y)
        zz = z - dimple * (1 - rho) ** 3 * (1 if z > 0 else -0.6)  # dimple top and bottom
        v.co = V((x * k, y * k, zz))
    return fin(bm, m, loc, rot, (r, r, h), "smooth")


def tube(points, r, m, sides=6, caps=True, taper=None, shade="smooth"):
    pts = [V(p) for p in points]
    bm = bmesh.new(); rings = []
    n = len(pts)
    prev_side = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev_side is None:
            ref = V((0, 0, 1)) if abs(t.z) < 0.9 else V((1, 0, 0))
            side = t.cross(ref).normalized()
        else:
            side = (prev_side - t * prev_side.dot(t)).normalized()
        prev_side = side
        up = t.cross(side).normalized()
        rr = r * (taper(i / max(n - 1, 1)) if taper else 1.0)
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * j / sides) + up * math.sin(2 * math.pi * j / sides)) * rr)
                      for j in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for j in range(sides):
            k = (j + 1) % sides
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if caps:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return fin(bm, m, shade=shade)


def crystal(base, direction, length, r, m, sides=6, shade="flat"):
    return lathe([(r * 0.7, 0), (r, length * 0.12), (r, length * 0.68), (0, length)], m, segs=sides,
                 loc=base, axis=direction, shade=shade)


def cone(p1, p2, r, m, verts=8, shade="smooth"):
    return cyl(p1, p2, r, m, r2=0.0, verts=verts, shade=shade, caps=True)


def cap(loc, r, h, m, axis=(0, 0, 1), crimps=10, shade="auto"):
    """bottle cap: crimped skirt + flat top, axis = direction the top faces"""
    segs = crimps * 2
    return lathe([(r * 1.0, 0), (r * 1.0, h * 0.75), (r * 0.9, h), (0, h)], m, segs=segs,
                 loc=loc, axis=axis, shade=shade, angle=50,
                 rjitter=lambda k, i: (1.14 if (i % 2 and k in (0, 1)) else 1.0))


def flat_prism(outline, depth, m, loc=(0, 0, 0), rot=None, shade="flat"):
    """2D outline in local XZ, extruded along local Y (centred)."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in outline]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in outline]
    bm.faces.new(front); bm.faces.new(list(reversed(back)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    return fin(bm, m, loc, rot, 1, shade)


def surf_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def decal(outline, m, c, radii, az=0, el=0, scale=1.0, out=0.006, inn=0.05, roll=0, surf="ell", cuts=None):
    """2D outline (u right, v up) wrapped onto an ellipsoid ('ell') / vertical cylinder ('cyl') around c."""
    c = V(c)
    if not isinstance(radii, (tuple, list)):
        radii = (radii, radii, radii)
    rx, ry, rz = radii

    def to_surf(p):
        q = p - c
        if surf == "cyl":
            h = V((q.x, q.y, 0)); hl = h.length or 1e-6
            d = h / hl
            return c + d * rx + V((0, 0, q.z)), d
        d = q.normalized()
        t = 1 / math.sqrt((d.x / rx) ** 2 + (d.y / ry) ** 2 + (d.z / rz) ** 2)
        return c + d * t, d

    d0 = surf_dir(az, el)
    if surf == "cyl":
        d0 = V((d0.x, d0.y, 0)).normalized()
        S = c + d0 * rx + V((0, 0, math.sin(math.radians(el)) * rz))
        N = d0
    else:
        S, _ = to_surf(c + d0)
        N = V((d0.x / rx ** 2, d0.y / ry ** 2, d0.z / rz ** 2)).normalized()
    T = V((0, 0, 1)).cross(N)
    T = T.normalized() if T.length > 1e-4 else V((1, 0, 0))
    B = N.cross(T).normalized()
    if roll:
        qr = Quaternion(N, math.radians(roll)); T = qr @ T; B = qr @ B
    bm = bmesh.new()
    vs = [bm.verts.new(S + T * (x * scale) + B * (z * scale)) for x, z in outline]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    size = max(max(abs(x) for x, z in outline), max(abs(z) for x, z in outline)) * 2 * scale
    if cuts is None:
        cuts = min(3, int(size / 0.06))
    if cuts > 0:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    front = list(bm.verts)
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:] + bm.edges[:] + bm.verts[:])
    newv = [e for e in ret["geom"] if isinstance(e, bmesh.types.BMVert)]
    for v in newv:  # extruded copy = outer face
        sp, d = to_surf(v.co); v.co = sp + d * out
    for v in front:
        sp, d = to_surf(v.co); v.co = sp - d * inn
    return fin(bm, m, shade="flat")


def strokes(segs, w):
    """list of 2D line segments -> list of thin rectangle outlines"""
    outs = []
    for (x0, z0), (x1, z1) in segs:
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1e-6
        nx, nz = -dz / L * w / 2, dx / L * w / 2
        ex, ez = dx / L * w / 2, dz / L * w / 2
        outs.append([(x0 - ex + nx, z0 - ez + nz), (x0 - ex - nx, z0 - ez - nz), (x1 + ex - nx, z1 + ez - nz), (x1 + ex + nx, z1 + ez + nz)])
    return outs


def circle2d(r, n=12, sx=1.0, sz=1.0):
    return [(r * sx * math.cos(2 * math.pi * i / n), r * sz * math.sin(2 * math.pi * i / n)) for i in range(n)]


def jagged_mouth(w, h, teeth=5, tooth=0.03, smile=0.02):
    top = []
    n = teeth * 2
    for i in range(n + 1):
        x = -w + 2 * w * i / n
        z = smile * (x / w) ** 2 + (-tooth if i % 2 else 0.0)
        top.append((x, z))
    bot = []
    for i in range(1, 10):
        x = w - 2 * w * i / 10
        bot.append((x, smile - h * (1 - (x / w) ** 2)))
    return top + bot


def angry_eye(w, h, side):
    s = side  # +1 = eye on +x
    pts = [(-0.5 * w, 0.05 * h), (0.5 * w, 0.55 * h), (0.42 * w, -0.45 * h), (-0.3 * w, -0.4 * h)]
    return [(x * s, z) for x, z in pts] if s > 0 else [(x * s, z) for x, z in reversed(pts)]


def carved(outline, glow, rim, c, radii, az=0, el=0, k=1.35, out=0.012, inn=0.1, cuts=None):
    """carved pumpkin feature: dark rim (bigger) + glowing inside, thick wedge so it bridges rib grooves"""
    cx = sum(x for x, z in outline) / len(outline); cz = sum(z for x, z in outline) / len(outline)
    big = [(cx + (x - cx) * k, cz + (z - cz) * k) for x, z in outline]
    decal(big, rim, c, radii, az=az, el=el, out=out * 0.5, inn=inn, cuts=cuts)
    decal(outline, glow, c, radii, az=az, el=el, out=out, inn=inn, cuts=cuts)


def blob(prims, m, voxel=0.03, smooth=6, target=1500, shade="smooth"):
    """prims: list of (center, radii). Union via voxel remesh, smoothed, decimated to ~target tris."""
    bm = bmesh.new()
    for c, r in prims:
        tmp = bmesh.new(); bmesh.ops.create_uvsphere(tmp, u_segments=16, v_segments=10, radius=1)
        if not isinstance(r, (tuple, list)):
            r = (r, r, r)
        _bm_xform(tmp, Matrix.Translation(V(c)) @ Matrix.Diagonal((*r, 1)))
        me = bpy.data.meshes.new("tmp"); tmp.to_mesh(me); tmp.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    o = fin(bm, m, shade=shade)
    md = o.modifiers.new("R", "REMESH"); md.mode = "VOXEL"; md.voxel_size = voxel
    sm = o.modifiers.new("S", "SMOOTH"); sm.factor = 0.5; sm.iterations = smooth
    bake(o)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > target:
        d = o.modifiers.new("D", "DECIMATE"); d.ratio = target / tris
        bake(o)
    o.data.shade_smooth()
    return o


def bake(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me
    bpy.data.meshes.remove(old)


def tuft(center, direction, m, n=5, length=0.08, r=0.018, spread=35, seed=0):
    rr = random.Random(seed)
    d = V(direction).normalized()
    for i in range(n):
        q = Quaternion(V((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized(), math.radians(rr.uniform(0, spread)))
        dd = q @ d
        cone(V(center), V(center) + dd * length * rr.uniform(0.7, 1.2), r, m, verts=4, shade="flat")


def mirror(fn):
    for s in (-1, 1):
        fn(s)

def pebble(loc, r, m, seed=0, rot=None, segs=12, rings=8):
    rr = random.Random(seed)
    if rot is None:
        rot = (rr.uniform(-10, 10), rr.uniform(-10, 10), rr.uniform(0, 180))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1)
    for v in bm.verts:
        v.co *= 1 + rr.uniform(-0.05, 0.05)
    return fin(bm, m, loc, rot, r, "smooth")


# @@BUILDERS@@

# ====================================================================== assemble / export / render
def assemble(cid):
    objs = [o for o in PARTS if o.name in bpy.data.objects]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    o = objs[0]; o.name = cid; o.data.name = cid
    me = o.data
    if cid in POST:
        f = POST[cid]
        for v in me.vertices:
            v.co = f(v.co)
    minz = min(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation((0, 0, -minz)))
    me.update()
    return o


def stats(o):
    me = o.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return tris, (min(xs), max(xs)), (min(ys), max(ys)), max(zs), len(me.materials)


def export(o, cid):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    path = os.path.join(OUT_GLB, f"{cid}.glb")
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                              export_yup=True, export_texcoords=False, export_animations=False,
                              export_lights=False, export_cameras=False, export_extras=False)
    return path


def bg_group(tint):
    g = bpy.data.node_groups.new("BG", "ShaderNodeTree")
    g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = g.nodes; L = g.links
    out = N.new("NodeGroupOutput")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Window"], sep.inputs[0])
    # vertical gradient
    ramp = N.new("ShaderNodeValToRGB"); L.new(sep.outputs["Y"], ramp.inputs["Fac"])
    t = V(tint)
    ramp.color_ramp.elements[0].color = (0.004, 0.004, 0.006, 1)
    ramp.color_ramp.elements[1].color = (*(t * 0.045 + V((0.002, 0.002, 0.004))), 1)
    # radial glow behind the model
    comb = N.new("ShaderNodeCombineXYZ")
    sx = N.new("ShaderNodeMath"); sx.operation = "MULTIPLY_ADD"; sx.inputs[1].default_value = 1.33; sx.inputs[2].default_value = -0.665
    L.new(sep.outputs["X"], sx.inputs[0]); L.new(sx.outputs[0], comb.inputs["X"])
    sy = N.new("ShaderNodeMath"); sy.operation = "SUBTRACT"; sy.inputs[1].default_value = 0.58
    L.new(sep.outputs["Y"], sy.inputs[0]); L.new(sy.outputs[0], comb.inputs["Y"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(comb.outputs[0], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.62
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    L.new(ln.outputs["Value"], mr.inputs["Value"])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.0
    L.new(mr.outputs["Result"], pw.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "ADD"
    L.new(pw.outputs[0], mix.inputs["Factor"])
    L.new(ramp.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (*(t * 0.1), 1)
    L.new(mix.outputs[2], out.inputs["Color"])
    return g


def render(o, cid, realm):
    scene = bpy.context.scene
    tint = srgb(REALM[realm][0]); rim = srgb(REALM[realm][1])
    tris, (x0, x1), (y0, y1), H, _ = stats(o)
    W = max(x1 - x0, y1 - y0)
    g = bg_group(tint)
    # world: gradient for camera rays, dim ambient for lighting
    wo = bpy.data.worlds.new("W"); scene.world = wo; wo.use_nodes = True
    N = wo.node_tree.nodes; L = wo.node_tree.links
    N.clear()
    wout = N.new("ShaderNodeOutputWorld")
    gn = N.new("ShaderNodeGroup"); gn.node_tree = g
    bgc = N.new("ShaderNodeBackground"); L.new(gn.outputs[0], bgc.inputs["Color"])
    bga = N.new("ShaderNodeBackground"); bga.inputs["Color"].default_value = (*(V(tint) * 0.15 + V((0.02, 0.02, 0.03))), 1)
    bga.inputs["Strength"].default_value = 1.0
    lp = N.new("ShaderNodeLightPath")
    ms = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], ms.inputs[0]); L.new(bga.outputs[0], ms.inputs[1]); L.new(bgc.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], wout.inputs["Surface"])
    # ground: lit floor that fades into the backdrop gradient
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    GN = gm.node_tree.nodes; GL = gm.node_tree.links
    pb = GN["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (*(V(tint) * 0.03 + V((0.008, 0.008, 0.01))), 1)
    pb.inputs["Roughness"].default_value = 0.8
    gg = GN.new("ShaderNodeGroup"); gg.node_tree = g
    em = GN.new("ShaderNodeEmission"); GL.new(gg.outputs[0], em.inputs["Color"])
    tc = GN.new("ShaderNodeTexCoord")
    ln = GN.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; GL.new(tc.outputs["Object"], ln.inputs[0])
    mr = GN.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = W * 0.45 + 0.15
    mr.inputs["From Max"].default_value = W * 1.2 + 0.8
    GL.new(ln.outputs["Value"], mr.inputs["Value"])
    mx = GN.new("ShaderNodeMixShader")
    GL.new(mr.outputs["Result"], mx.inputs[0]); GL.new(pb.outputs[0], mx.inputs[1]); GL.new(em.outputs[0], mx.inputs[2])
    GL.new(mx.outputs[0], GN["Material Output"].inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=30)
    me = bpy.data.meshes.new("ground"); bm.to_mesh(me); bm.free()
    go = bpy.data.objects.new("ground", me); scene.collection.objects.link(go); me.materials.append(gm)
    # lights (scaled to model height)
    s = max(H, 0.8)

    def area(name, loc, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
        lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
        lo.location = V(loc) * s
        lo.rotation_euler = (V((0, 0, 0.5 * s)) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo
    area("key", (-1.6, -2.2, 2.4), 260 * s * s, (1.0, 0.95, 0.88), 1.4 * s)
    area("fill", (2.2, -1.8, 0.8), 50 * s * s, tuple(0.6 + 0.4 * c for c in tint), 2.0 * s)
    area("rim", (1.4, 2.0, 1.8), 380 * s * s, rim, 1.0 * s)
    area("rim2", (-1.8, 1.6, 1.2), 200 * s * s, rim, 1.0 * s)
    # camera: 3/4 front, slightly low, auto-framed
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 50; cam_d.sensor_fit = "HORIZONTAL"
    cam = bpy.data.objects.new("cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
    cfg = CAM.get(cid, {})
    az = math.radians(cfg.get("az", 30))
    target = V(((x0 + x1) / 2, (y0 + y1) / 2, H * 0.5))
    dirv = V((math.sin(az), -math.cos(az), 0.0))
    scene.render.resolution_x, scene.render.resolution_y = 384, 288
    scene.render.resolution_percentage = 100
    from bpy_extras.object_utils import world_to_camera_view
    verts = [v.co.copy() for v in o.data.vertices]
    dist = 3.0 * max(H, W)
    for it in range(6):
        cam.location = target + dirv * dist + V((0, 0, -H * 0.5 + H * 0.32 + 0.0))
        cam.location.z = H * 0.3
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        pts = [world_to_camera_view(scene, cam, p) for p in verts]
        u0, u1 = min(p.x for p in pts), max(p.x for p in pts)
        v0, v1 = min(p.y for p in pts), max(p.y for p in pts)
        fill = max((u1 - u0) / 0.8, (v1 - v0) / 0.82)
        cam_d.shift_x += (u0 + u1) / 2 - 0.5
        cam_d.shift_y += ((v0 + v1) / 2 - 0.47) * 288 / 384
        dist *= fill
    # cycles
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 4; scene.cycles.transparent_max_bounces = 8
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"  # keeps saturated stylised colours + coloured glows
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35
    scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = os.path.join(OUT_PNG, f"{cid}.png")
    bpy.ops.render.render(write_still=True)

