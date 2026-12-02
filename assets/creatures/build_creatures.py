"""Lane Rumble creature + building models, procedural build for Blender 4.2 (background mode).

Run:   blender -b -P build_creatures.py -- [ids ...] [--no-render] [--samples N] [--blend]
       (no ids = build everything)
Writes: game/assets/creatures/<id>.glb   (game model, one mesh, flat Principled materials)
        game/assets/cards/<id>.png       (384x288 card portrait, Cycles)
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
    "gourd": ("#e08a2a", "#ffb35a"),
    "snow": ("#7cc8f2", "#bfe8ff"),
    "fizz": ("#3fd0b8", "#8fffe8"),
    "grumble": ("#d2b07a", "#ffd9a0"),
    "prism": ("#c79bff", "#e2c8ff"),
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


# ====================================================================== GOURD
GOURD = {
    "orange": ("#e08a2a", 0.0, 0.5),
    "green": ("#2f6a24", 0.0, 0.6),
    "wood": ("#5a3b1e", 0.0, 0.75),
    "glow": ("#ffb030", 0.0, 0.4, "#ff9010", 4.5),
}


def build_goon():
    mats({**GOURD, "dark": ("#1c1612", 0.0, 0.7)})
    hc, hr, hh = V((0, 0, 0.64)), 0.31, 0.26
    pumpkin(hc, hr, hh, "orange", ribs=8, spr=4, rings=12, rot=(8, 0, 0))
    R = (hr * 0.97, hr * 0.97, hh * 0.98)
    # angry carved face
    mirror(lambda s: carved(angry_eye(0.12, 0.085, s), "glow", "dark", hc, R, az=27 * s, el=12, k=1.3))
    carved(jagged_mouth(0.17, 0.09, teeth=4, tooth=0.03), "glow", "dark", hc, R, az=0, el=-20, k=1.18)
    carved([(-0.025, -0.022), (0.025, -0.022), (0, 0.022)], "glow", "dark", hc, R, az=0, el=-2)
    # stem, horns, leaf
    cyl(hc + V((0, 0.02, hh - 0.04)), hc + V((0.03, 0.05, hh + 0.12)), 0.045, "wood", r2=0.03, verts=7)
    mirror(lambda s: lathe([(0.045, 0), (0.035, 0.06), (0.015, 0.13), (0, 0.16)], "dark", segs=8,
                           loc=hc + V((0.17 * s, 0.02, hh * 0.72)), axis=(0.55 * s, 0.1, 1)))
    ell(hc + V((-0.1, 0.06, hh + 0.02)), (0.1, 0.05, 0.014), "green", rot=(10, -20, 30), segs=10, rings=6)
    tube([hc + V((0.03, 0.04, hh + 0.08)), hc + V((0.1, 0.05, hh + 0.12)), hc + V((0.14, 0.02, hh + 0.06)),
          hc + V((0.11, -0.02, hh + 0.03))], 0.012, "green", sides=5)
    # body + legs
    ell((0, 0.02, 0.3), (0.16, 0.13, 0.15), "green", segs=14, rings=8)
    mirror(lambda s: cyl((0.075 * s, 0.02, 0.24), (0.1 * s, 0.0, 0.07), 0.055, "green", verts=8))
    mirror(lambda s: ell((0.1 * s, -0.04, 0.045), (0.075, 0.1, 0.05), "dark", segs=10, rings=6))
    # arms: club arm raised on +x, fist on -x
    cyl((0.13, 0.02, 0.38), (0.25, -0.02, 0.48), 0.04, "green", verts=7)
    cyl((0.25, -0.02, 0.48), (0.31, -0.05, 0.62), 0.036, "green", verts=7)
    ell((0.31, -0.05, 0.63), 0.05, "green", segs=10, rings=6)
    lathe([(0, -0.08), (0.028, -0.07), (0.03, 0.08), (0.075, 0.26), (0.085, 0.34), (0.06, 0.41), (0, 0.42)], "wood",
          segs=9, loc=(0.31, -0.05, 0.63), axis=(0.35, 0.15, 1), shade="smooth")
    clubdir = V((0.35, 0.15, 1)).normalized()
    for k, (a, t) in enumerate([(0, 0.3), (120, 0.22), (240, 0.35)]):
        side = clubdir.cross(V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))).normalized()
        base = V((0.31, -0.05, 0.63)) + clubdir * t + side * 0.07
        cone(base, base + side * 0.06, 0.02, "dark", verts=5, shade="flat")
    cyl((-0.13, 0.02, 0.38), (-0.22, -0.06, 0.28), 0.04, "green", verts=7)
    ell((-0.23, -0.07, 0.26), 0.055, "green", segs=10, rings=6)


def build_hay():
    mats({"straw": ("#cfae5e", 0.0, 0.9), "orange": GOURD["orange"], "green": GOURD["green"],
          "leather": ("#5a3b1e", 0.0, 0.7), "glow": GOURD["glow"], "corn": ("#f6cf3a", 0.0, 0.5)})
    # legs + boots
    def leg(s):
        lathe([(0.06, 0.08), (0.075, 0.14), (0.065, 0.38), (0.075, 0.44)], "straw", segs=8, loc=(0.09 * s, 0, 0), shade="smooth")
        lathe([(0.08, 0), (0.085, 0.03), (0.078, 0.14), (0.065, 0.15)], "leather", segs=10, loc=(0.09 * s, 0, 0))
        ell((0.09 * s, -0.05, 0.045), (0.07, 0.1, 0.05), "leather", segs=10, rings=6)
        tuft((0.09 * s, 0, 0.16), (0.4 * s, -0.3, 0.2), "straw", n=4, length=0.06, seed=3 + s)
    mirror(leg)
    # torso
    lathe([(0.13, 0.4), (0.17, 0.47), (0.19, 0.6), (0.19, 0.72), (0.14, 0.79), (0, 0.81)], "straw", segs=12, shade="smooth")
    torus((0, 0, 0.47), 0.165, 0.028, "leather", seg=14)
    box((0, -0.18, 0.46), (0.06, 0.03, 0.05), "orange", bevel=0.01)
    pumpkin((0, -0.07, 0.63), 0.16, 0.13, "orange", ribs=6, spr=3, rings=8, rot=(90, 0, 0), dimple=0.0)
    tuft((0, -0.02, 0.43), (0, -1, -0.6), "straw", n=6, length=0.07, seed=5)
    # pauldrons
    mirror(lambda s: pumpkin((0.2 * s, 0, 0.76), 0.1, 0.075, "orange", ribs=6, spr=3, rings=8))
    # helmet head
    hc = V((0, 0, 0.95))
    pumpkin(hc, 0.18, 0.165, "orange", ribs=8, spr=3, rings=10)
    R = (0.178, 0.178, 0.163)
    decal([(-0.13, 0.03), (0.13, 0.03), (0.12, -0.025), (-0.12, -0.025)], "leather", hc, R, az=0, el=2, out=0.008, inn=0.08)
    mirror(lambda s: decal(circle2d(0.026, 8), "glow", hc, R, az=19 * s, el=3, out=0.016, inn=0.08))
    cyl(hc + V((0, 0, 0.13)), hc + V((0.02, 0.03, 0.24)), 0.03, "leather", r2=0.022, verts=6)
    ell(hc + V((0.07, 0.06, 0.2)), (0.09, 0.04, 0.012), "green", rot=(0, -25, 30), segs=10, rings=6)
    ell(hc + V((-0.06, 0.07, 0.19)), (0.08, 0.035, 0.012), "green", rot=(0, 30, -40), segs=10, rings=6)
    tuft(hc + V((0, 0.08, -0.1)), (0, 1, -0.4), "straw", n=6, length=0.09, seed=8)
    mirror(lambda s: tuft(hc + V((0.15 * s, 0, -0.1)), (s, 0, -0.5), "straw", n=3, length=0.07, seed=9 + s))
    # arms
    cyl((-0.2, 0, 0.72), (-0.25, -0.03, 0.5), 0.045, "straw", verts=8, shade="smooth")
    ell((-0.25, -0.03, 0.48), 0.05, "leather", segs=8, rings=6)
    cyl((0.2, 0, 0.72), (0.27, -0.05, 0.56), 0.045, "straw", verts=8, shade="smooth")
    cyl((0.27, -0.05, 0.56), (0.25, -0.17, 0.52), 0.042, "straw", verts=8, shade="smooth")
    ell((0.25, -0.18, 0.52), 0.05, "leather", segs=8, rings=6)
    # corn-cob lance
    base = V((0.25, 0.12, 0.12)); tip = V((0.25, -0.42, 1.25))
    d = (tip - base).normalized()
    cyl(base, base + d * 0.5, 0.025, "leather", verts=8)
    hand = base + d * 0.44
    # husk leaves
    for a in range(0, 360, 72):
        side = d.cross(V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.3))).normalized()
        p0 = hand + d * 0.06
        cone(p0 + side * 0.03, p0 + d * 0.28 + side * 0.09, 0.03, "green", verts=4, shade="flat")
    prof = [(0.03, 0)]
    for k in range(1, 13):
        z = 0.04 + k * 0.045
        prof.append(((0.062 if k % 2 else 0.054) * (1 - (k / 14) ** 3), z))
    prof.append((0, 0.62))
    lathe(prof, "corn", segs=10, loc=hand + d * 0.08, axis=d, shade="smooth",
          rjitter=lambda k, i: 1.0 + (0.08 if (i + k) % 2 else 0.0))
    glowtip = hand + d * 0.71
    lathe([(0, 0), (0.025, 0.02), (0, 0.12)], "glow", segs=6, loc=glowtip - d * 0.03, axis=d, shade="flat")


def build_colossus():
    mats({**GOURD, "orange2": ("#c4651c", 0.0, 0.55)})
    # legs
    mirror(lambda s: pumpkin((0.22 * s, -0.03, 0.12), 0.2, 0.13, "orange2", ribs=6, spr=3, rings=7))
    mirror(lambda s: pumpkin((0.21 * s, 0, 0.36), 0.15, 0.13, "orange", ribs=6, spr=3, rings=7, rot=(0, 15 * s, 0)))
    pumpkin((0, 0.02, 0.58), 0.27, 0.16, "orange2", ribs=8, spr=3, rings=7)
    # torso
    tc = V((0, 0.02, 0.98))
    pumpkin(tc, 0.46, 0.34, "orange", ribs=8, spr=3, rings=11, rot=(12, 0, 0))
    # chest carved glow: jagged heart crack
    carved([(-0.05, 0.08), (0.0, 0.03), (0.05, 0.09), (0.09, 0.02), (0.02, -0.1), (0.0, -0.06), (-0.03, -0.1), (-0.09, 0.02)],
           "glow", "wood", tc, (0.455, 0.455, 0.335), az=0, el=-14, k=1.25, cuts=1)
    # head with big carved face
    hc = V((0, -0.15, 1.42))
    pumpkin(hc, 0.28, 0.22, "orange", ribs=8, spr=3, rings=10)
    R = (0.272, 0.272, 0.215)
    mirror(lambda s: carved(angry_eye(0.12, 0.085, s), "glow", "wood", hc, R, az=27 * s, el=14, k=1.3))
    carved(jagged_mouth(0.16, 0.095, teeth=4, tooth=0.032), "glow", "wood", hc, R, az=0, el=-19, k=1.18)
    cyl(hc + V((0, 0.02, 0.16)), hc + V((-0.03, 0.06, 0.29)), 0.045, "wood", r2=0.032, verts=7)
    ell(hc + V((0.1, 0.07, 0.21)), (0.11, 0.05, 0.015), "green", rot=(10, -25, 30), segs=10, rings=6)
    # shoulders, arms, fists
    def arm(s):
        pumpkin((0.5 * s, 0.03, 1.2), 0.17, 0.14, "orange2", ribs=6, spr=3, rings=7, rot=(0, -20 * s, 0))
        pumpkin((0.61 * s, -0.02, 0.86), 0.12, 0.2, "orange", ribs=6, spr=3, rings=8, rot=(0, -8 * s, 0))
        pumpkin((0.64 * s, -0.08, 0.44), 0.21, 0.17, "orange2", ribs=6, spr=3, rings=7, rot=(0, 0, 20))
        # vine spiral along arm
        pts = []
        a0, a1 = V((0.48 * s, 0.0, 1.32)), V((0.64 * s, -0.08, 0.58))
        for k in range(13):
            t = k / 12
            p = a0.lerp(a1, t)
            ang = t * 4 * math.pi
            pts.append(p + V((math.cos(ang) * 0.13, math.sin(ang) * 0.13, 0)))
        tube(pts, 0.022, "green", sides=4)
        ell((0.5 * s, -0.02, 1.34), (0.12, 0.05, 0.015), "green", rot=(0, 20 * s, 40 * s), segs=10, rings=6)
    mirror(arm)
    # vine belt across torso
    pts = [tc + V((0.42 * math.cos(math.radians(a)), 0.42 * math.sin(math.radians(a)) * 0.9, -0.22 + 0.08 * math.sin(math.radians(a * 3))))
           for a in range(-200, 30, 15)]
    tube(pts, 0.024, "green", sides=5)
    mirror(lambda s: ell(tc + V((0.3 * s, -0.33, -0.2)), (0.1, 0.03, 0.06), "green", rot=(20, 0, 30 * s), segs=10, rings=6))


def build_scare():
    mats({"burlap": ("#c7a26a", 0.0, 0.9), "wood": ("#5a3b1e", 0.0, 0.8), "coat": ("#2f5a22", 0.0, 0.85),
          "metal": ("#9aa3ad", 0.9, 0.3), "glow": GOURD["glow"], "orange": GOURD["orange"]})
    # post + mound
    box((0, 0.06, 0.55), (0.075, 0.075, 1.1), "wood", bevel=0.01)
    box((0, 0.06, 0.82), (0.9, 0.065, 0.065), "wood", bevel=0.01)
    lathe([(0.24, 0), (0.2, 0.05), (0.08, 0.09), (0, 0.1)], "wood", segs=12, shade="smooth", scale=(1.1, 1.0, 1))
    pumpkin((-0.22, -0.18, 0.08), 0.11, 0.08, "orange", ribs=6, spr=3, rings=8)
    cyl((-0.22, -0.18, 0.14), (-0.21, -0.17, 0.19), 0.015, "wood", verts=5)
    # tattered coat
    lathe([(0.2, 0.34), (0.2, 0.36), (0.18, 0.55), (0.15, 0.72), (0.17, 0.84), (0, 0.88)], "coat", segs=12,
          shade="smooth", scale=(1.0, 0.8, 1),
          zfunc=lambda k, i: ((0.05 if i % 2 else -0.02) if k == 0 else 0))
    torus((0, 0, 0.5), 0.17, 0.02, "wood", seg=12, scale=(1, 0.82, 1))
    tuft((0, -0.02, 0.36), (0, 0, -1), "burlap", n=7, length=0.1, spread=40, seed=2)
    # patches
    decal([(-0.04, -0.035), (0.04, -0.04), (0.035, 0.04), (-0.04, 0.035)], "orange", (0, 0, 0.6), (0.17, 0.14, 0.3),
          az=-25, el=0, roll=8)
    # sleeves along crossbar
    def sleeve(s):
        cyl((0.1 * s, 0.03, 0.8), (0.4 * s, 0.05, 0.81), 0.075, "coat", r2=0.062, verts=8, shade="smooth")
        tuft((0.41 * s, 0.05, 0.81), (s, -0.2, -0.3), "burlap", n=5, length=0.09, spread=45, seed=4 + s)
    mirror(sleeve)
    # sickle in +x hand
    hx = V((0.44, -0.02, 0.8))
    cyl(hx + V((0, 0, -0.12)), hx + V((0, 0, 0.16)), 0.018, "wood", verts=6)
    arc = []
    for k in range(10):
        a = math.radians(-10 + k * 21)
        arc.append((0.13 * math.cos(a) - 0.0, 0.13 * math.sin(a)))
    inner = []
    for k in range(9, -1, -1):
        a = math.radians(-10 + k * 21)
        rr = 0.13 - 0.045 * math.sin(math.radians(k * 20)) - 0.005
        inner.append((rr * math.cos(a) + 0.0 + 0.012 * (1 - k / 9), rr * math.sin(a) + 0.012 * (1 - k / 9)))
    flat_prism(arc + inner, 0.012, "metal", loc=hx + V((-0.13 * 0.98, 0, 0.14)), rot=(0, 0, 25))
    # sack head
    hc = V((0, 0.03, 1.04))
    ell(hc, (0.16, 0.15, 0.17), "burlap", segs=14, rings=10)
    lathe([(0.07, 0.86), (0.1, 0.9), (0.06, 0.92), (0.0, 0.93)], "burlap", segs=8, loc=(0, 0.03, 0))
    torus(hc + V((0, 0, -0.14)), 0.075, 0.018, "wood", seg=10)
    R = (0.155, 0.145, 0.165)
    mirror(lambda s: decal(circle2d(0.032, 10), "glow", hc, R, az=24 * s, el=14, out=0.008))
    mirror(lambda s: decal(circle2d(0.045, 10), "wood", hc, R, az=24 * s, el=14, out=0.003, inn=0.02))
    mpts = [(math.cos(math.radians(a)) * 0.1, -0.06 + 0.05 * (1 - math.sin(math.radians(a)))) for a in range(200, 341, 20)]
    mouth = [((x0, z0), (x1, z1)) for (x0, z0), (x1, z1) in zip(mpts, mpts[1:])]
    for o in strokes(mouth, 0.016):
        decal(o, "glow", hc, R, az=0, el=-10, out=0.007, cuts=0)
    for x0, z0 in mpts[1:-1]:
        for o in strokes([((x0 - 0.0, z0 - 0.025), (x0 + 0.0, z0 + 0.025))], 0.01):
            decal(o, "wood", hc, R, az=0, el=-10, out=0.01, cuts=0)
    # hat
    lathe([(0.3, 0), (0.29, 0.02), (0.15, 0.04), (0.13, 0.07), (0.1, 0.17), (0.05, 0.25), (0.0, 0.27)], "wood",
          segs=14, loc=hc + V((0, 0.0, 0.1)), rot=(-8, 6, 0), shade="smooth",
          zfunc=lambda k, i: (0.012 * math.sin(i * 1.7) if k == 0 else 0))
    torus(hc + V((0, -0.005, 0.175)), 0.13, 0.022, "orange", seg=14, rot=(-8, 6, 0))


# ====================================================================== SNOW
SNOW = {
    "ice": ("#7cc8f2", 0.0, 0.35),
    "white": ("#eef7ff", 0.0, 0.6),
    "navy": ("#22406e", 0.0, 0.5),
    "glow": ("#8af0ff", 0.0, 0.3, "#30d8ff", 4.5),
    "crystal": ("#c4f0ff", 0.0, 0.1, "#7cd8ff", 1.2),
}


def build_pup():
    mats(SNOW)
    ell((0, 0.1, 0.36), (0.21, 0.29, 0.2), "ice", segs=16, rings=10)
    ell((0, -0.1, 0.36), (0.18, 0.13, 0.18), "white", segs=14, rings=8)
    hc = V((0, -0.2, 0.62))
    ell(hc, (0.21, 0.18, 0.18), "ice", segs=16, rings=10)
    mirror(lambda s: ell(hc + V((0.11 * s, -0.08, -0.06)), (0.09, 0.08, 0.08), "white", segs=10, rings=8))
    ell(hc + V((0, -0.15, -0.06)), (0.095, 0.08, 0.065), "white", segs=12, rings=8)
    ell(hc + V((0, -0.23, -0.035)), (0.042, 0.03, 0.03), "navy", segs=10, rings=6)
    decal([(-0.04, 0.0), (0.04, 0.0), (0.03, -0.02), (0, -0.03), (-0.03, -0.02)], "navy", hc + V((0, -0.15, -0.06)),
          (0.095, 0.08, 0.065), az=0, el=-30, out=0.004)
    R = (0.2, 0.17, 0.17)
    mirror(lambda s: decal(circle2d(0.05, 12, sx=0.85), "navy", hc, R, az=30 * s, el=18, out=0.008))
    mirror(lambda s: decal(circle2d(0.03, 10, sx=0.85), "glow", hc, R, az=30 * s, el=17, out=0.014, cuts=0))
    mirror(lambda s: decal(circle2d(0.011, 6), "white", hc, R, az=33 * s, el=22, out=0.02, cuts=0))
    # crystal ears
    mirror(lambda s: crystal(hc + V((0.12 * s, 0.02, 0.1)), (0.5 * s, 0.1, 1), 0.2, 0.05, "crystal", sides=4))
    # legs + paws
    for x, y in ((0.12, -0.1), (-0.12, -0.1), (0.12, 0.25), (-0.12, 0.25)):
        cyl((x, y, 0.3), (x * 1.05, y, 0.06), 0.065, "ice", verts=8, shade="smooth")
        ell((x * 1.05, y - 0.025, 0.045), (0.075, 0.09, 0.05), "white", segs=10, rings=6)
    # back crystals
    for k, (y, h, tilt) in enumerate([(-0.05, 0.2, -0.1), (0.07, 0.24, 0.1), (0.2, 0.2, 0.3), (0.3, 0.14, 0.5)]):
        crystal((0, y, 0.52 - 0.04 * k), (0, tilt + 0.3, 1), h, 0.045, "crystal", sides=6)
        mirror(lambda s: crystal((0.09 * s, y, 0.48 - 0.04 * k), (0.6 * s, tilt + 0.2, 1), h * 0.6, 0.035, "crystal", sides=5))
    # frosty neck ruff
    for a in range(0, 360, 36):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)) * 0.6, -0.2))
        base = V((0, -0.06, 0.5)) + V((d.x * 0.14, d.y * 0.14, 0))
        cone(base, base + d * 0.11, 0.035, "white", verts=4, shade="flat")
    crystal((0, 0.36, 0.42), (0, 1, 0.9), 0.2, 0.045, "crystal", sides=5)


def build_scholar():
    mats({"robe": ("#4e9be0", 0.0, 0.7), "white": SNOW["white"], "navy": SNOW["navy"], "glow": SNOW["glow"],
          "crystal": SNOW["crystal"]})
    lathe([(0.27, 0), (0.28, 0.02), (0.23, 0.3), (0.18, 0.58), (0.16, 0.7), (0.1, 0.8), (0, 0.82)], "robe", segs=14,
          shade="smooth", zfunc=lambda k, i: (0.02 * math.sin(i * 2.1) if k == 0 else 0))
    torus((0, 0, 0.03), 0.275, 0.028, "white", seg=16)
    decal([(-0.03, 0.3), (0.03, 0.3), (0.05, -0.3), (-0.05, -0.3)], "white", (0, 0, 0.32), (0.24, 0.24, 0.6), az=0, el=0,
          out=0.006, cuts=1)
    lathe([(0.25, 0.6), (0.24, 0.62), (0.19, 0.72), (0.1, 0.8), (0, 0.83)], "white", segs=14, shade="smooth", caps=False)
    # hood
    hc = V((0, 0.02, 0.92))
    ell(hc, (0.17, 0.17, 0.19), "robe", segs=14, rings=10)
    cone(hc + V((0, 0.08, 0.1)), hc + V((0, 0.24, 0.24)), 0.09, "robe", verts=8)
    ell(hc + V((0, -0.1, -0.02)), (0.12, 0.09, 0.13), "navy", segs=12, rings=8)
    torus(hc + V((0, -0.105, -0.02)), 0.12, 0.022, "white", seg=14, rot=(90, 0, 0), scale=(1, 1.1, 1))
    mirror(lambda s: ell(hc + V((0.045 * s, -0.185, 0.0)), (0.026, 0.015, 0.02), "glow", segs=8, rings=6))
    for k, x in enumerate((-0.06, -0.03, 0.0, 0.03, 0.06)):
        cone(hc + V((x, -0.16, -0.08)), hc + V((x * 1.2, -0.18, -0.2 + 0.03 * abs(k - 2))), 0.018, "crystal", verts=4, shade="flat")
    # arms holding tome
    mirror(lambda s: lathe([(0.05, 0), (0.07, 0.15), (0.09, 0.28), (0.085, 0.3)], "robe", segs=8,
                           loc=(0.2 * s, -0.02, 0.72), axis=(-0.3 * s, -1.2, -0.65), shade="smooth"))
    mirror(lambda s: torus((0.13 * s, -0.26, 0.58), 0.085, 0.018, "white", seg=10, rot=(62, 0, 14 * s)))
    # open tome
    tc = V((0, -0.33, 0.56))
    for s in (-1, 1):
        box(tc + V((0.085 * s, 0, 0.0)), (0.16, 0.2, 0.018), "navy", rot=(-30, 12 * s, 0), bevel=0.004)
        box(tc + V((0.08 * s, -0.005, 0.016)), (0.145, 0.18, 0.02), "glow", rot=(-30, 12 * s, 0))
    # floating snowflake crystal
    fc = tc + V((0, 0.02, 0.2))
    crystal(fc - V((0, 0, 0.07)), (0, 0, 1), 0.14, 0.03, "crystal", sides=6)
    crystal(fc + V((0, 0, 0.07)), (0, 0, -1), 0.14, 0.03, "crystal", sides=6)
    for a in range(0, 360, 60):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        cone(fc + d * 0.02, fc + d * 0.11, 0.014, "glow", verts=4, shade="flat")


def build_sentry():
    mats({"ice": ("#86cff4", 0.0, 0.2), "armor": ("#dfe9f5", 0.7, 0.3), "navy": SNOW["navy"], "glow": SNOW["glow"],
          "crystal": SNOW["crystal"]})
    # legs
    mirror(lambda s: rock((0.15 * s, -0.02, 0.1), (0.12, 0.15, 0.1), "armor", seed=1 + s))
    mirror(lambda s: rock((0.14 * s, 0, 0.3), (0.11, 0.11, 0.14), "ice", seed=3 + s))
    rock((0, 0, 0.46), (0.22, 0.17, 0.11), "navy", seed=5)
    # torso
    rock((0, 0.02, 0.74), (0.3, 0.22, 0.26), "ice", seed=6)
    box((0, -0.15, 0.76), (0.34, 0.1, 0.3), "armor", bevel=0.04, segs=1, rot=(-6, 0, 0))
    decal([(-0.05, 0.06), (0.05, 0.06), (0.06, -0.01), (0, -0.08), (-0.06, -0.01)], "glow", (0, -0.15, 0.76),
          (0.17, 0.06, 0.15), az=0, el=0, out=0.008, cuts=0)
    # head / helmet
    hc = V((0, -0.04, 1.06))
    lathe([(0.12, -0.1), (0.13, 0.0), (0.12, 0.06), (0.08, 0.12), (0, 0.14)], "armor", segs=10, loc=hc, shade="auto")
    box(hc + V((0, -0.11, -0.01)), (0.18, 0.04, 0.035), "glow", bevel=0.006)
    box(hc + V((0, -0.11, -0.06)), (0.2, 0.05, 0.06), "navy", bevel=0.01)
    for k, (x, h) in enumerate(((-0.06, 0.12), (0, 0.18), (0.06, 0.12))):
        crystal(hc + V((x, 0.0, 0.1)), (x * 2, 0.1, 1), h, 0.03, "crystal", sides=5)
    # pauldrons
    mirror(lambda s: lathe([(0.13, 0), (0.12, 0.05), (0.07, 0.1), (0, 0.11)], "armor", segs=10,
                           loc=(0.3 * s, 0.02, 0.88), rot=(0, 25 * s, 0), shade="auto"))
    mirror(lambda s: crystal((0.33 * s, 0.02, 0.96), (0.7 * s, 0, 1), 0.16, 0.035, "crystal", sides=5))
    # arms
    mirror(lambda s: rock((0.34 * s, -0.02, 0.66), (0.09, 0.09, 0.13), "ice", seed=8 + s))
    mirror(lambda s: rock((0.36 * s, -0.08, 0.46), (0.1, 0.1, 0.1), "armor", seed=10 + s))
    # icicle spear (+x)
    sp0 = V((0.38, 0.1, 0.05)); sp1 = V((0.36, -0.22, 1.35))
    d = (sp1 - sp0).normalized()
    cyl(sp0, sp0 + d * 1.0, 0.022, "navy", verts=6)
    crystal(sp0 + d * 0.98, d, 0.34, 0.045, "crystal", sides=6)
    # tower shield (-x), facing front
    sc = V((-0.32, -0.24, 0.58))
    w, h = 0.21, 0.36
    outline = [(-w, h * 0.7), (-w * 0.7, h), (w * 0.7, h), (w, h * 0.7), (w, -h * 0.55), (0, -h), (-w, -h * 0.55)]
    flat_prism(outline, 0.06, "armor", loc=sc, rot=(0, 0, 18))
    inner = [(x * 0.82, z * 0.86) for x, z in outline]
    flat_prism(inner, 0.07, "navy", loc=sc + V((0, -0.006, 0)), rot=(0, 0, 18))
    flake = []
    for a in range(0, 180, 60):
        dx, dz = math.cos(math.radians(a)), math.sin(math.radians(a))
        flake.append(((-dx * 0.13, -dz * 0.13), (dx * 0.13, dz * 0.13)))
        for sgn in (-1, 1):
            px, pz = dx * 0.08 * sgn, dz * 0.08 * sgn
            for b in (40, -40):
                q = math.radians(a + (180 if sgn < 0 else 0) + 180 + b)
                flake.append(((px, pz), (px + math.cos(q) * 0.04, pz + math.sin(q) * 0.04)))
    q = rotq((0, 0, 18))
    nrm = q @ V((0, -1, 0))
    for o in strokes(flake, 0.022):
        bm_pts = o
        flat_prism(bm_pts, 0.012, "glow", loc=sc + nrm * 0.04, rot=(0, 0, 18))


# ====================================================================== PRISM
def build_muncher():
    mats({"violet": ("#b07cf0", 0.0, 0.45), "mouth": ("#2a0f3d", 0.0, 0.7), "pink": ("#ff86cf", 0.0, 0.45, "#ff4fb8", 0.6),
          "white": ("#fff6e6", 0.0, 0.35), "glow": ("#fff070", 0.0, 0.3, "#ffd820", 4.5)})
    bc = V((0, 0.02, 0.4))
    ell(bc, (0.37, 0.35, 0.33), "violet", segs=20, rings=12)
    # huge mouth
    mc = V((0, -0.2, 0.33))
    ell(mc, (0.28, 0.17, 0.17), "mouth", segs=16, rings=10)
    torus(mc + V((0, -0.04, 0)), 0.27, 0.035, "violet", seg=20, rot=(90, 0, 0), scale=(1, 0.62, 1))
    ell(mc + V((0, -0.11, -0.09)), (0.13, 0.1, 0.04), "pink", rot=(15, 0, 0), segs=12, rings=6)
    for k in range(7):
        x = -0.2 + k * (0.4 / 6)
        z = 0.105 * math.sqrt(max(0, 1 - (x / 0.27) ** 2))
        cone(mc + V((x, -0.11 - 0.02 * (1 - abs(x) / 0.27), z)), mc + V((x, -0.12, z - 0.06)), 0.025, "white", verts=4, shade="flat")
    for k in range(5):
        x = -0.15 + k * 0.075
        z = -0.1 * math.sqrt(max(0, 1 - (x / 0.27) ** 2))
        cone(mc + V((x, -0.12, z)), mc + V((x, -0.13, z + 0.05)), 0.022, "white", verts=4, shade="flat")
    # snout
    sc = V((0, -0.33, 0.58))
    cyl(sc + V((0, 0.06, 0)), sc, 0.07, "pink", r2=0.075, verts=12)
    mirror(lambda s: ell(sc + V((0.03 * s, -0.004, 0)), (0.016, 0.01, 0.024), "mouth", segs=8, rings=5))
    # eyes on top
    def eye(s):
        ec = V((0.15 * s, -0.2, 0.67))
        ell(ec, 0.085, "white", segs=12, rings=8)
        decal(circle2d(0.04, 10), "glow", ec, 0.085, az=12 * s, el=6, out=0.008)
        ell(ec + V((0, -0.005, 0.07)), (0.1, 0.07, 0.03), "violet", rot=(-20, -18 * s, 0), segs=10, rings=6)
    mirror(eye)
    # ears
    mirror(lambda s: lathe([(0.07, 0), (0.05, 0.06), (0, 0.15)], "violet", segs=6, loc=(0.22 * s, 0.05, 0.66),
                           axis=(0.8 * s, 0.2, 1), scale=(1, 0.5, 1), shade="smooth"))
    # legs
    for x, y in ((0.2, -0.12), (-0.2, -0.12), (0.2, 0.18), (-0.2, 0.18)):
        cyl((x, y, 0.16), (x, y, 0.05), 0.07, "violet", verts=8, shade="smooth")
        cyl((x, y - 0.01, 0.05), (x, y - 0.01, 0.0), 0.075, "mouth", verts=8)
    # curly tail
    pts = [V((0.05 * math.cos(t * 6), 0.37 + 0.03 * t * 4, 0.42 + 0.05 * math.sin(t * 6))) for t in [k / 10 for k in range(11)]]
    tube(pts, 0.022, "pink", sides=5)
    # prism crystals on back
    for k, (x, y, h, c) in enumerate(((0, 0.2, 0.18, "pink"), (0.12, 0.25, 0.13, "glow"), (-0.13, 0.22, 0.14, "pink"),
                                      (0.02, 0.33, 0.11, "glow"))):
        crystal((x, y, 0.62 - 0.08 * (y - 0.2) * 5), (x * 2, 0.6, 1), h, 0.04, c, sides=5)


# ====================================================================== FIZZ
FIZZ = {
    "teal": ("#3fd0b8", 0.0, 0.15, "#3fd0b8", 0.5, 0.82),
    "bubble": ("#e8fffb", 0.0, 0.1, "#c8fff4", 0.4),
    "dark": ("#12333a", 0.0, 0.6),
    "glow": ("#fff08a", 0.0, 0.3, "#ffe040", 5.0),
    "cap": ("#d8453a", 0.8, 0.3),
}


def build_imp():
    mats(FIZZ)
    hc = V((0, 0, 0.66))
    ell(hc, (0.24, 0.21, 0.21), "teal", segs=18, rings=12)
    lathe([(0, 0.02), (0.03, 0.06), (0.07, 0.16), (0.12, 0.3), (0.15, 0.4), (0.13, 0.48), (0, 0.52)], "teal", segs=14,
          shade="smooth", rjitter=None)
    R = (0.235, 0.205, 0.205)
    mirror(lambda s: decal(angry_eye(0.1, 0.07, s), "glow", hc, R, az=26 * s, el=12, out=0.008))
    decal(jagged_mouth(0.11, 0.06, teeth=3, tooth=0.022, smile=0.035), "dark", hc, R, az=0, el=-18, out=0.006)
    # horns + ears
    mirror(lambda s: lathe([(0.035, 0), (0.025, 0.06), (0, 0.13)], "dark", segs=6, loc=hc + V((0.11 * s, 0.02, 0.16)),
                           axis=(0.5 * s, 0.2, 1), shade="smooth"))
    mirror(lambda s: lathe([(0.05, 0), (0, 0.13)], "teal", segs=6, loc=hc + V((0.22 * s, 0.02, 0.02)),
                           axis=(1 * s, 0.1, 0.4), scale=(1, 0.5, 1)))
    # bottle cap crown
    cap(hc + V((0.06, 0.02, 0.18)), 0.07, 0.04, "cap", axis=(0.35, 0.05, 1), crimps=9)
    # arms
    cyl((0.13, 0, 0.42), (0.28, -0.05, 0.56), 0.03, "teal", verts=6, shade="smooth")
    ell((0.29, -0.05, 0.58), 0.045, "teal", segs=8, rings=6)
    cyl((-0.13, 0, 0.42), (-0.26, -0.05, 0.32), 0.03, "teal", verts=6, shade="smooth")
    ell((-0.27, -0.05, 0.3), 0.045, "teal", segs=8, rings=6)
    # sparks (zigzag)
    rr = random.Random(4)
    def zig(p, d, n=5, step=0.05):
        pts = [V(p)]
        d = V(d).normalized()
        for k in range(n):
            side = d.cross(V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))).normalized()
            pts.append(pts[-1] + d * step + side * step * (0.7 if k % 2 else -0.7))
        tube(pts, 0.012, "glow", sides=4, shade="flat")
    zig((0.3, -0.05, 0.62), (0.4, -0.2, 1))
    zig((0.31, -0.06, 0.58), (1, -0.3, 0.2), n=4)
    zig((-0.28, -0.06, 0.28), (-1, -0.3, -0.2), n=4)
    zig((-0.18, 0.0, 0.82), (-0.6, -0.2, 1), n=4, step=0.04)
    # bubbles inside + around
    for k in range(22):
        if k < 9:
            p = V((rr.uniform(-0.1, 0.1), rr.uniform(-0.05, 0.08), rr.uniform(0.1, 0.75)))
            r = rr.uniform(0.015, 0.035)
        else:
            a = rr.uniform(0, 2 * math.pi)
            p = V((math.cos(a) * rr.uniform(0.25, 0.38), math.sin(a) * rr.uniform(0.2, 0.3), rr.uniform(0.02, 0.95)))
            r = rr.uniform(0.012, 0.03)
        ell(p, r, "bubble", segs=8, rings=5)
    for k in range(5):
        ell((rr.uniform(-0.08, 0.08), rr.uniform(-0.08, 0.08), 0.025), rr.uniform(0.02, 0.035), "bubble", segs=8, rings=5)


def build_witch():
    mats({"skin": ("#5cb88a", 0.0, 0.45), "robe": ("#24525e", 0.0, 0.85), "iron": ("#3a404c", 0.75, 0.35),
          "glow": ("#6affd8", 0.0, 0.3, "#20f0c0", 4.0), "white": ("#f0fff4", 0.0, 0.35)})
    lathe([(0.31, 0), (0.31, 0.02), (0.25, 0.25), (0.2, 0.44), (0.18, 0.55), (0, 0.6)], "robe", segs=14, shade="smooth",
          zfunc=lambda k, i: ((0.04 if i % 2 else 0.0) if k == 0 else 0))
    lathe([(0.24, 0.42), (0.26, 0.45), (0.2, 0.56), (0, 0.6)], "robe", segs=10, shade="flat",
          zfunc=lambda k, i: ((-0.04 if i % 2 else 0.0) if k == 0 else 0))
    mirror(lambda s: ell((0.12 * s, -0.27, 0.025), (0.08, 0.1, 0.028), "skin", segs=10, rings=6))
    # frog head
    hc = V((0, -0.03, 0.66))
    ell(hc, (0.26, 0.22, 0.16), "skin", segs=18, rings=10)
    ell(hc + V((0, -0.06, -0.06)), (0.2, 0.15, 0.08), "white", segs=14, rings=8)
    mpts = [(math.cos(math.radians(a)) * 0.2, 0.025 * math.sin(math.radians(a * 2)) - 0.01) for a in range(180, 361, 18)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.014):
        decal(o, "iron", hc, (0.255, 0.215, 0.155), az=0, el=-16, out=0.005, cuts=0)
    mirror(lambda s: ell(hc + V((0.14 * s, -0.17, -0.02)), (0.022, 0.014, 0.016), "glow", segs=6, rings=4))
    def eye(s):
        ec = hc + V((0.13 * s, -0.08, 0.12))
        ell(ec, 0.075, "skin", segs=12, rings=8)
        ell(ec + V((0, -0.025, 0.01)), 0.06, "white", segs=12, rings=8)
        decal(circle2d(0.035, 10, sx=1.0, sz=0.45), "iron", ec + V((0, -0.025, 0.01)), 0.06, az=8 * s, el=8, out=0.006)
    mirror(eye)
    # cauldron hat
    cc = V((0.03, 0.02, 0.83))
    cr = (16, 8, 0)
    lathe([(0.0, 0.0), (0.1, 0.0), (0.17, 0.04), (0.2, 0.11), (0.19, 0.18), (0.16, 0.22), (0.185, 0.24), (0.18, 0.26),
           (0.155, 0.255), (0.15, 0.2), (0, 0.2)], "iron", segs=16, loc=cc, rot=cr, shade="auto", angle=45)
    q = rotq(cr)
    lathe([(0.155, 0.0), (0.15, 0.035), (0.1, 0.06), (0.0, 0.07)], "glow", segs=16, loc=cc + q @ V((0, 0, 0.205)), rot=cr, shade="smooth")
    mirror(lambda s: torus(cc + q @ V((0.2 * s, 0, 0.17)), 0.03, 0.009, "iron", rot=(cr[0], cr[1] + 90, 0), seg=8, rseg=4))
    for k, (x, y, z, r) in enumerate(((0.02, 0.0, 0.25, 0.05), (-0.06, 0.03, 0.27, 0.035), (0.07, -0.04, 0.29, 0.04),
                                      (0.0, -0.02, 0.36, 0.03), (-0.05, 0.0, 0.42, 0.022), (0.04, 0.01, 0.47, 0.016))):
        ell(cc + q @ V((x, y, z)), r, "glow", segs=10, rings=6)
    for a in range(0, 360, 60):
        p = cc + q @ V((0.165 * math.cos(math.radians(a)), 0.165 * math.sin(math.radians(a)), 0.26))
        ell(p + V((0, 0, -0.03)), (0.022, 0.022, 0.05), "glow", segs=6, rings=4)
    # arms + ladle staff
    cyl((-0.18, 0.0, 0.48), (-0.28, -0.08, 0.38), 0.04, "robe", r2=0.05, verts=8, shade="smooth")
    ell((-0.29, -0.1, 0.36), 0.045, "skin", segs=8, rings=6)
    cyl((0.18, 0.0, 0.48), (0.28, -0.1, 0.5), 0.04, "robe", r2=0.05, verts=8, shade="smooth")
    ell((0.3, -0.11, 0.5), 0.045, "skin", segs=8, rings=6)
    cyl((0.31, -0.11, 0.02), (0.31, -0.11, 1.02), 0.018, "iron", verts=6)
    lathe([(0, -0.05), (0.06, -0.04), (0.07, 0.0), (0, -0.01)], "iron", segs=10, loc=(0.31, -0.11, 1.05), rot=(0, 0, 0))
    ell((0.31, -0.11, 1.05), (0.055, 0.055, 0.02), "glow", segs=10, rings=5)


def build_brute():
    mats({"foam": ("#e4fff8", 0.0, 0.8), "teal": ("#3fd0b8", 0.0, 0.4), "cap": FIZZ["cap"], "dark": FIZZ["dark"],
          "glow": ("#9ffff0", 0.0, 0.3, "#40ffe0", 4.5)})
    rr = random.Random(11)
    blob([((0, 0.0, 0.92), (0.4, 0.33, 0.34)), ((0, 0.02, 0.62), (0.3, 0.26, 0.24)), ((0.36, 0.04, 1.08), 0.2),
          ((-0.36, 0.04, 1.08), 0.2), ((0, 0.14, 1.12), (0.3, 0.24, 0.22))], "teal", voxel=0.035, target=1000)
    # foam clumps on shoulders / back / head
    for k in range(15):
        side = rr.choice((-1, 1))
        p = V((side * rr.uniform(0.15, 0.48), rr.uniform(-0.05, 0.25), rr.uniform(1.12, 1.3)))
        if k > 10:
            p = V((rr.uniform(-0.25, 0.25), rr.uniform(0.0, 0.25), rr.uniform(1.18, 1.36)))
        ell(p, rr.uniform(0.07, 0.12), "foam", segs=8, rings=6)
    # head
    hc = V((0, -0.27, 1.13))
    ell(hc, (0.16, 0.13, 0.13), "teal", segs=14, rings=8)
    box(hc + V((0, -0.1, 0.045)), (0.24, 0.07, 0.05), "dark", rot=(-15, 0, 0), bevel=0.015)
    mirror(lambda s: decal(angry_eye(0.07, 0.04, s), "glow", hc, (0.155, 0.125, 0.125), az=24 * s, el=0, out=0.01))
    decal([(-0.06, 0.0), (0.06, 0.0), (0.05, -0.03), (-0.05, -0.03)], "dark", hc, (0.155, 0.125, 0.125), az=0, el=-32, out=0.006)
    for x in (-0.09, 0, 0.09):
        ell(hc + V((x, 0.02, 0.13)), 0.07, "foam", segs=10, rings=6)
    # arms + giant fists
    def arm(s):
        cyl((0.44 * s, 0.02, 1.05), (0.6 * s, -0.08, 0.72), 0.11, "teal", r2=0.1, verts=10, shade="smooth")
        ell((0.6 * s, -0.08, 0.72), 0.1, "teal", segs=10, rings=6)
        cyl((0.6 * s, -0.08, 0.72), (0.64 * s, -0.18, 0.42), 0.1, "teal", r2=0.13, verts=10, shade="smooth")
        fc = V((0.65 * s, -0.2, 0.3))
        ell(fc, (0.22, 0.2, 0.2), "teal", segs=12, rings=8)
        for k, (x, z) in enumerate(((-0.08, 0.06), (0.08, 0.06), (-0.08, -0.07), (0.08, -0.07))):
            cap(fc + V((x, -0.17, z)), 0.06, 0.04, "cap", axis=(x * 2, -1, z * 2), crimps=7)
        for k in range(4):
            ell(fc + V((rr.uniform(-0.12, 0.12), rr.uniform(0.0, 0.1), 0.18)), rr.uniform(0.04, 0.07), "foam", segs=6, rings=4)
        torus((0.62 * s, -0.12, 0.55), 0.12, 0.028, "dark", seg=12, rot=(75, 0, 0))
        ell((0.62 * s, -0.25, 0.56), 0.025, "glow", segs=6, rings=4)
    mirror(arm)
    # legs
    mirror(lambda s: cyl((0.17 * s, 0.03, 0.5), (0.19 * s, 0.0, 0.1), 0.11, "teal", r2=0.12, verts=10, shade="smooth"))
    mirror(lambda s: ell((0.19 * s, -0.05, 0.07), (0.14, 0.18, 0.08), "dark", segs=12, rings=6))
    # bottle-cap belt
    torus((0, 0.02, 0.5), 0.28, 0.04, "dark", seg=16, scale=(1, 0.9, 1))
    for a in range(-150, -20, 26):
        p = V((0.3 * math.cos(math.radians(a)), 0.02 + 0.27 * math.sin(math.radians(a)), 0.5))
        cap(p, 0.05, 0.03, "cap", axis=(p.x, p.y - 0.02, 0), crimps=6)
    # glowing fizz core on chest
    decal(circle2d(0.06, 10), "glow", (0, 0.0, 0.88), (0.39, 0.32, 0.33), az=0, el=-5, out=0.008)
    for k in range(6):
        decal(circle2d(rr.uniform(0.015, 0.03), 6), "foam", (0, 0.0, 0.88), (0.39, 0.32, 0.33),
              az=rr.uniform(-35, 35), el=rr.uniform(-25, 20), out=0.01, cuts=0)


# ====================================================================== GRUMBLE
GRUMBLE = {
    "tan": ("#d2b07a", 0.0, 0.8),
    "grey": ("#8a857c", 0.0, 0.85),
    "dark": ("#3a3531", 0.0, 0.9),
    "glow": ("#ffa040", 0.0, 0.3, "#ff8010", 5.0),
    "moss": ("#5f8f32", 0.0, 0.9),
}


def pebble(loc, r, m, seed=0, rot=None, segs=12, rings=8):
    rr = random.Random(seed)
    if rot is None:
        rot = (rr.uniform(-10, 10), rr.uniform(-10, 10), rr.uniform(0, 180))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1)
    for v in bm.verts:
        v.co *= 1 + rr.uniform(-0.05, 0.05)
    return fin(bm, m, loc, rot, r, "smooth")


def build_golem():
    mats(GRUMBLE)
    mirror(lambda s: pebble((0.15 * s, -0.03, 0.07), (0.13, 0.15, 0.075), "grey", seed=1 + s))
    mirror(lambda s: pebble((0.14 * s, 0, 0.2), (0.1, 0.1, 0.075), "tan", seed=3 + s))
    pebble((0, 0, 0.42), (0.32, 0.27, 0.19), "tan", seed=5, rot=(0, 0, 10))
    pebble((0, -0.02, 0.66), (0.29, 0.24, 0.12), "grey", seed=6, rot=(0, 0, -8))
    hc = V((0, -0.05, 0.84))
    pebble(hc, (0.17, 0.15, 0.115), "tan", seed=7, rot=(0, 0, 0))
    pebble(hc + V((0, -0.06, 0.06)), (0.15, 0.08, 0.04), "dark", seed=8, rot=(-10, 0, 0))
    R = (0.16, 0.14, 0.11)
    mirror(lambda s: decal(circle2d(0.03, 8, sx=1.2, sz=0.75), "glow", hc, R, az=24 * s, el=0, out=0.01))
    decal([(-0.05, 0), (0.05, 0), (0.04, -0.012), (-0.04, -0.012)], "dark", hc, R, az=0, el=-35, out=0.005, cuts=0)
    def arm(s):
        pebble((0.34 * s, 0, 0.66), 0.12, "grey", seed=10 + s)
        pebble((0.4 * s, -0.03, 0.5), 0.095, "tan", seed=12 + s)
        pebble((0.42 * s, -0.06, 0.33), (0.13, 0.13, 0.12), "grey", seed=14 + s)
    mirror(arm)
    # moss
    pebble(hc + V((0.02, 0.02, 0.1)), (0.13, 0.11, 0.035), "moss", seed=20)
    mirror(lambda s: pebble((0.34 * s, 0.01, 0.76), (0.09, 0.08, 0.03), "moss", seed=21 + s))
    pebble((0.12, 0.05, 0.6), (0.14, 0.12, 0.03), "moss", seed=24)
    pebble((-0.2, 0.1, 0.54), (0.1, 0.09, 0.03), "moss", seed=25)
    tuft(hc + V((0.04, 0.03, 0.13)), (0, 0, 1), "moss", n=4, length=0.06, r=0.012, seed=3)
    # tiny glowing sprout flower
    cyl(hc + V((-0.06, 0.04, 0.12)), hc + V((-0.08, 0.04, 0.22)), 0.008, "moss", verts=4)
    ell(hc + V((-0.08, 0.04, 0.23)), 0.022, "glow", segs=6, rings=4)
    # chest rune crack
    for o in strokes([((-0.05, 0.03), (0, -0.01)), ((0, -0.01), (0.04, 0.035)), ((0, -0.01), (0.01, -0.05))], 0.018):
        decal(o, "glow", (0, 0, 0.42), (0.31, 0.26, 0.18), az=0, el=0, out=0.006, cuts=0)


def build_shield():
    mats({"sand": ("#e3c68c", 0.0, 0.85), "stone": ("#8b857a", 0.0, 0.8), "dark": ("#2b2622", 0.0, 0.7),
          "white": ("#fff8ea", 0.0, 0.35), "glow": GRUMBLE["glow"]})
    # creature behind the shield (peeks out on the +x side)
    bx = 0.14
    ell((bx, 0.14, 0.08), (0.3, 0.27, 0.09), "sand", segs=14, rings=6)
    ell((bx, 0.12, 0.42), (0.23, 0.2, 0.4), "sand", segs=16, rings=10)
    ell((bx, 0.1, 0.8), (0.1, 0.09, 0.06), "sand", segs=10, rings=6)
    for k, (x, y) in enumerate(((0.38, 0.05), (-0.05, 0.3), (0.36, 0.28), (0.3, -0.1))):
        ell((x, y, 0.03), (0.07, 0.07, 0.035), "sand", segs=8, rings=5)
    # big worried eyes peeking over/around the rim, glancing sideways
    def eye(s):
        ec = V((bx + 0.09 * s, -0.06, 0.66))
        ell(ec, (0.07, 0.05, 0.085), "white", segs=12, rings=8)
        ell(ec + V((-0.025, -0.042, -0.012)), (0.03, 0.02, 0.038), "dark", segs=8, rings=6)
        ell(ec + V((0.0, -0.01, 0.095)), (0.055, 0.02, 0.013), "sand", rot=(0, 28 * s, 0), segs=8, rings=4)
    mirror(eye)
    decal([(-0.03, 0.0), (-0.01, 0.012), (0.01, 0.0), (0.03, 0.012), (0.03, -0.004), (0.01, -0.016), (-0.01, -0.004), (-0.03, -0.016)],
          "dark", (bx, 0.12, 0.42), (0.23, 0.2, 0.4), az=0, el=12, out=0.006, cuts=0)
    # trembling hands on the rim
    ell((0.27, -0.2, 0.42), (0.05, 0.05, 0.045), "sand", segs=8, rings=6)
    ell((0.05, -0.23, 0.64), (0.05, 0.045, 0.045), "sand", segs=8, rings=6)
    # giant round stone shield
    sc = V((-0.1, -0.2, 0.34)); R = 0.32; t = 0.045
    rot = (-8, 0, 14)
    q = rotq(rot)
    ax = q @ V((0, -1, 0))
    lathe([(0, -t), (R - 0.02, -t), (R, -t * 0.5), (R + 0.005, t * 0.4), (R - 0.03, t), (0.1, t * 1.2), (0.0, t * 1.8)],
          "stone", segs=20, loc=sc, axis=ax, shade="auto", angle=35,
          rjitter=lambda k, i: 1.0 + 0.035 * math.sin(i * 2.3 + k))
    torus(sc + ax * (t * 1.05), R * 0.72, 0.022, "dark", seg=20, rot=Quaternion(V((0, 0, 1)).rotation_difference(ax)))
    torus(sc + ax * (t * 1.25), R * 0.36, 0.018, "dark", seg=16, rot=Quaternion(V((0, 0, 1)).rotation_difference(ax)))
    # glowing rune ring between grooves + centre glyph
    glyph = []
    for k in range(6):
        a = math.radians(k * 60 + 15)
        glyph.append(((math.cos(a) * 0.17, math.sin(a) * 0.17), (math.cos(a) * 0.23, math.sin(a) * 0.23)))
    glyph += [((-0.05, -0.05), (0, 0.06)), ((0, 0.06), (0.05, -0.05)), ((-0.04, -0.01), (0.04, -0.01))]
    for o in strokes(glyph, 0.022):
        flat_prism(o, 0.02, "glow", loc=sc + ax * (t * 1.25), rot=Quaternion(V((0, -1, 0)).rotation_difference(ax)) @ Quaternion())
    # chipped notches (rocks on rim)
    for k, a in enumerate((40, 140, 230, 310)):
        rd = Quaternion(ax, math.radians(a)) @ (q @ V((1, 0, 0)))
        rock(sc + rd * (R - 0.01), (0.05, 0.05, 0.04), "stone", seed=40 + k, sub=1)


def build_titan():
    mats({"tan": ("#c9a46e", 0.0, 0.85), "grey": ("#6f6b66", 0.0, 0.9), "dark": ("#2f2b28", 0.0, 0.9),
          "glow": ("#ff9a3a", 0.0, 0.3, "#ff7010", 5.0), "moss": GRUMBLE["moss"]})
    # glowing magma core (shows through cracks)
    ell((0, 0.02, 1.0), (0.3, 0.22, 0.3), "glow", segs=12, rings=8)
    ell((0, 0.02, 0.62), (0.18, 0.14, 0.12), "glow", segs=10, rings=6)
    # legs
    mirror(lambda s: rock((0.26 * s, -0.04, 0.15), (0.21, 0.26, 0.16), "tan", seed=1 + s, sub=2))
    mirror(lambda s: rock((0.24 * s, 0, 0.42), (0.17, 0.17, 0.2), "grey", seed=3 + s))
    rock((0, 0, 0.62), (0.3, 0.22, 0.14), "dark", seed=5)
    # torso rocks
    rock((-0.19, -0.05, 1.1), (0.27, 0.27, 0.27), "tan", seed=6, sub=2)
    rock((0.2, -0.05, 1.12), (0.27, 0.27, 0.26), "tan", seed=7, sub=2)
    rock((0, -0.04, 0.84), (0.33, 0.26, 0.19), "grey", seed=8, sub=2)
    rock((0, -0.12, 1.3), (0.2, 0.14, 0.1), "dark", seed=31, sub=1)
    rock((0, 0.15, 1.15), (0.36, 0.22, 0.3), "grey", seed=9, sub=2)
    # head
    hc = V((0, -0.2, 1.44))
    rock(hc, (0.18, 0.16, 0.15), "tan", seed=10, sub=2, jitter=0.08, rot=(0, 0, 8))
    mirror(lambda s: box(hc + V((0.07 * s, -0.14, 0.0)), (0.075, 0.05, 0.035), "glow", rot=(0, 18 * s, 0)))
    box(hc + V((0, -0.14, 0.055)), (0.26, 0.07, 0.05), "dark", rot=(-10, 0, 0), bevel=0.012)
    box(hc + V((0, -0.14, -0.08)), (0.12, 0.05, 0.025), "glow", rot=(0, 0, 0))
    # shoulders + arms + fists
    def arm(s):
        rock((0.55 * s, 0.02, 1.27), (0.26, 0.25, 0.23), "grey", seed=12 + s, sub=2)
        pebbl = rock((0.6 * s, 0.05, 1.45), (0.12, 0.1, 0.05), "moss", seed=14 + s)
        ell((0.62 * s, -0.02, 1.08), 0.08, "glow", segs=8, rings=5)
        rock((0.65 * s, -0.03, 0.92), (0.16, 0.16, 0.2), "tan", seed=16 + s)
        ell((0.67 * s, -0.06, 0.74), 0.07, "glow", segs=8, rings=5)
        rock((0.69 * s, -0.07, 0.6), (0.17, 0.17, 0.18), "grey", seed=18 + s)
        rock((0.72 * s, -0.12, 0.27), (0.27, 0.27, 0.24), "tan", seed=20 + s, sub=2)
        ell((0.71 * s, -0.1, 0.44), 0.08, "glow", segs=8, rings=5)
    mirror(arm)
    # glowing crack lines on the chest
    def crack(c, radii, segs, az, el):
        for o in strokes(segs, 0.025):
            decal(o, "glow", c, radii, az=az, el=el, out=0.03, inn=0.1, cuts=0)
    crack(V((-0.2, -0.04, 1.1)), (0.25, 0.25, 0.25), [((-0.08, 0.1), (-0.02, 0.03)), ((-0.02, 0.03), (-0.06, -0.04)), ((-0.06, -0.04), (0.02, -0.1))], 10, 0)
    crack(V((0.21, -0.04, 1.12)), (0.25, 0.25, 0.24), [((0.06, 0.12), (0.0, 0.04)), ((0.0, 0.04), (0.05, -0.02)), ((0.05, -0.02), (0.0, -0.1)), ((0.0, 0.04), (-0.07, 0.06))], -10, 0)
    crack(V((0.72, -0.12, 0.27)), (0.25, 0.25, 0.22), [((-0.06, 0.06), (0.0, 0.0)), ((0.0, 0.0), (0.06, 0.03))], -20, 10)
    crack(V((-0.72, -0.12, 0.27)), (0.25, 0.25, 0.22), [((-0.06, 0.03), (0.0, 0.0)), ((0.0, 0.0), (0.05, 0.06))], 20, 10)
    rock((0.12, 0.18, 1.42), (0.12, 0.1, 0.05), "moss", seed=30)


# ====================================================================== BUILDINGS
def build_dome():
    mats({**GOURD, "dark": ("#2a1a0e", 0.0, 0.8)})
    c = V((0, 0, 0.29)); R, H = 0.38, 0.3
    pumpkin(c, R, H, "orange", ribs=10, spr=3, rings=9)
    RR = (R * 0.99, R * 0.99, H * 0.99)
    door = [(-0.075, -0.13)] + [(0.075 * math.cos(math.radians(a)), 0.02 + 0.075 * math.sin(math.radians(a))) for a in range(0, 181, 20)]
    door = [(0.075, -0.13)] + door[1:] + [(-0.075, -0.13)]
    decal([(x * 1.35, z * 1.15 - 0.01) for x, z in door], "wood", c, RR, az=0, el=-14, out=0.008, inn=0.1, cuts=1)
    decal(door, "glow", c, RR, az=0, el=-14, out=0.016, inn=0.1, cuts=1)
    def window(s):
        decal(circle2d(0.06, 10), "wood", c, RR, az=55 * s, el=12, out=0.008, inn=0.1, cuts=0)
        decal(circle2d(0.045, 10), "glow", c, RR, az=55 * s, el=12, out=0.016, inn=0.1, cuts=0)
        for o in strokes([((-0.045, 0), (0.045, 0)), ((0, -0.045), (0, 0.045))], 0.012):
            decal(o, "wood", c, RR, az=55 * s, el=12, out=0.022, inn=0.1, cuts=0)
    mirror(window)
    decal(circle2d(0.04, 8), "glow", c, RR, az=180, el=20, out=0.016, inn=0.1, cuts=0)
    # stem chimney + smoke-ish curls + leaves
    tube([c + V((0, 0, H - 0.06)), c + V((0.01, 0, H + 0.06)), c + V((0.05, 0.0, H + 0.14)), c + V((0.1, 0.0, H + 0.17))],
         0.045, "wood", sides=7, taper=lambda t: 1.0 - 0.3 * t)
    ell(c + V((-0.12, 0.05, H - 0.01)), (0.13, 0.06, 0.015), "green", rot=(5, -12, 20), segs=10, rings=6)
    ell(c + V((0.1, 0.12, H - 0.03)), (0.11, 0.05, 0.015), "green", rot=(-8, 10, -40), segs=10, rings=6)
    tube([c + V((0.0, 0.03, H - 0.02)), c + V((-0.15, 0.1, H - 0.04)), c + V((-0.28, 0.08, H - 0.12)),
          c + V((-0.35, -0.05, H - 0.25)), c + V((-0.33, -0.15, H - 0.36))], 0.014, "green", sides=5)
    # doorstep + lantern post
    box((0, -0.38, 0.02), (0.2, 0.1, 0.04), "wood", bevel=0.008)
    cyl((0.2, -0.36, 0.0), (0.2, -0.36, 0.22), 0.012, "wood", verts=5)
    cyl((0.2, -0.36, 0.22), (0.15, -0.36, 0.24), 0.01, "wood", verts=4)
    ell((0.15, -0.36, 0.2), (0.03, 0.03, 0.035), "glow", segs=8, rings=5)


def build_pile():
    mats({"stone": ("#8e86a6", 0.0, 0.8), "stone2": ("#5d5578", 0.0, 0.85), "glow": ("#c9a0ff", 0.0, 0.3, "#a060ff", 6.0),
          "crystal": ("#ff9ce6", 0.0, 0.1, "#ff6ad5", 2.0)})
    stones = [((0, 0, 0.08), (0.32, 0.27, 0.1), "stone2", 0), ((0.02, 0.0, 0.25), (0.25, 0.21, 0.09), "stone", 0),
              ((-0.02, 0.01, 0.39), (0.19, 0.16, 0.075), "stone2", 0), ((0.01, 0, 0.51), (0.13, 0.11, 0.06), "stone", 0)]
    for k, (c, r, m, rz) in enumerate(stones):
        pebble(c, r, m, seed=k, rot=(0, 0, rz), segs=12, rings=7)
    for k, (x, y, r) in enumerate(((0.33, -0.12, 0.07), (-0.3, -0.15, 0.06), (0.25, 0.22, 0.06), (-0.12, -0.3, 0.05))):
        pebble((x, y, r * 0.6), (r, r * 0.9, r * 0.6), "stone", seed=10 + k, segs=8, rings=5)
    crystal((0.01, 0, 0.53), (0.05, 0, 1), 0.2, 0.045, "crystal", sides=6)
    mirror(lambda s: crystal((0.05 * s, 0.02, 0.54), (0.7 * s, 0.1, 1), 0.11, 0.028, "crystal", sides=5))
    # violet runes
    G = [
        [((0, -0.05), (0, 0.05)), ((0, 0.05), (0.035, 0.022)), ((0, 0.012), (0.035, -0.016))],          # branch rune
        [((0, 0.05), (0.035, 0)), ((0.035, 0), (0, -0.05)), ((0, -0.05), (-0.035, 0)), ((-0.035, 0), (0, 0.05))],  # diamond
        [((0, -0.05), (0, 0.05)), ((0, 0.05), (-0.032, 0.018)), ((0, 0.05), (0.032, 0.018))],          # arrow
        [((0, -0.05), (0, 0.05)), ((0, 0.0), (-0.032, 0.04)), ((0, 0.0), (0.032, 0.04))],              # fork
    ]
    placements = [(0, 1, -30, -5), (0, 3, 40, 0), (1, 0, -12, 0), (1, 2, 60, 0), (2, 3, 12, 0), (0, 2, 105, 0)]
    for si, gi, az, el in placements:
        c, r, m, rz = stones[si]
        for o in strokes(G[gi], 0.026):
            decal(o, "glow", c, (r[0] * 0.98, r[1] * 0.98, r[2] * 0.98), az=az, el=el, scale=r[2] / 0.1 * 1.05,
                  out=0.012, inn=0.04, cuts=1)


def build_tower():
    mats({"glass": ("#3fd0b8", 0.1, 0.08, "#2bbfa6", 0.5, 0.78), "cap": FIZZ["cap"], "wood": ("#6b4a2b", 0.0, 0.8),
          "glow": ("#a8fff0", 0.0, 0.3, "#50ffe0", 4.5), "foam": ("#f2fffc", 0.0, 0.6)})
    rr = random.Random(5)
    # wooden base
    lathe([(0.2, 0), (0.2, 0.05), (0.17, 0.06), (0, 0.06)], "wood", segs=8, shade="flat", rot=(0, 0, 22.5))
    # bottle body
    lathe([(0.0, 0.05), (0.15, 0.05), (0.165, 0.08), (0.165, 0.36), (0.13, 0.43), (0.075, 0.5), (0.065, 0.56),
           (0.075, 0.57), (0.07, 0.58), (0, 0.58)], "glass", segs=14, shade="auto", angle=50)
    # foam label band
    lathe([(0.17, 0.18), (0.172, 0.18), (0.172, 0.28), (0.17, 0.28)], "foam", segs=16, caps=False, shade="smooth")
    # door + windows
    door = [(-0.04, -0.06)] + [(0.04 * math.cos(math.radians(a)), 0.02 + 0.04 * math.sin(math.radians(a))) for a in range(0, 181, 30)][::-1][::-1]
    door = [(0.04, -0.06)] + [(0.04 * math.cos(math.radians(a)), 0.02 + 0.04 * math.sin(math.radians(a))) for a in range(0, 181, 30)] + [(-0.04, -0.06)]
    decal(door, "glow", (0, 0, 0.13), (0.165, 0.165, 0.2), az=0, el=0, surf="cyl", out=0.012, inn=0.03, cuts=0)
    decal(circle2d(0.032, 10), "glow", (0, 0, 0.33), (0.165, 0.165, 0.2), az=40, el=0, surf="cyl", out=0.012, inn=0.03)
    decal(circle2d(0.028, 10), "glow", (0, 0, 0.23), (0.172, 0.172, 0.2), az=-60, el=0, surf="cyl", out=0.012, inn=0.03)
    # lookout platform around the neck
    lathe([(0.17, 0.0), (0.17, 0.025), (0, 0.025)], "wood", segs=10, loc=(0, 0, 0.47), shade="flat")
    for a in range(0, 360, 45):
        p = V((0.155 * math.cos(math.radians(a)), 0.155 * math.sin(math.radians(a)), 0.495))
        box(p + V((0, 0, 0.035)), (0.018, 0.018, 0.07), "wood")
    torus((0, 0, 0.565), 0.155, 0.012, "wood", seg=12, rseg=4)
    # bottle cap roof
    cap((0, 0, 0.575), 0.085, 0.05, "cap", crimps=10)
    lathe([(0.11, 0), (0.1, 0.02), (0.0, 0.12)], "cap", segs=10, loc=(0, 0, 0.62), shade="flat")
    ell((0, 0, 0.745), 0.022, "glow", segs=8, rings=5)
    # bubbles inside + rising
    for k in range(10):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * rr.uniform(0, 0.1), math.sin(a) * rr.uniform(0, 0.1), rr.uniform(0.1, 0.42)),
            rr.uniform(0.015, 0.03), "glow", segs=6, rings=4)
    for k in range(9):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * rr.uniform(0.2, 0.28), math.sin(a) * rr.uniform(0.2, 0.28), rr.uniform(0.15, 0.75)),
            rr.uniform(0.015, 0.035), "foam", segs=6, rings=4)


BUILDERS = {
    "goon": ("gourd", build_goon), "hay": ("gourd", build_hay), "colossus": ("gourd", build_colossus),
    "scare": ("gourd", build_scare), "pup": ("snow", build_pup), "scholar": ("snow", build_scholar),
    "sentry": ("snow", build_sentry), "muncher": ("prism", build_muncher), "imp": ("fizz", build_imp),
    "witch": ("fizz", build_witch), "brute": ("fizz", build_brute), "golem": ("grumble", build_golem),
    "shield": ("grumble", build_shield), "titan": ("grumble", build_titan),
    "dome": ("gourd", build_dome), "pile": ("prism", build_pile), "tower": ("fizz", build_tower),
}
POST = {"tower": lambda co: V((co.x + 0.35 * co.z ** 2, co.y + 0.12 * co.z ** 2, co.z))}  # crooked tower lean
CAM = {"shield": {"az": 22}, "scare": {"az": 22}, "sentry": {"az": 34}, "hay": {"az": -30}}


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


def main():
    ids = IDS or list(BUILDERS)
    report = []
    for cid in ids:
        realm, fn = BUILDERS[cid]
        reset()
        fn()
        o = assemble(cid)
        tris, xr, yr, H, nm = stats(o)
        path = export(o, cid)
        kb = os.path.getsize(path) / 1024
        line = f"{cid:9s} tris={tris:5d} mats={nm} h={H:.2f} x=[{xr[0]:.2f},{xr[1]:.2f}] y=[{yr[0]:.2f},{yr[1]:.2f}] glb={kb:.0f}KB"
        print("MODEL", line); report.append(line)
        if SAVE_BLEND:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f"{cid}.blend"))
        if not NO_RENDER:
            render(o, cid, realm)
    print("\n".join("MODEL " + l for l in report))


main()
