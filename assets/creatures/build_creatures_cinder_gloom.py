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


# ====================================================================== shared props
def jag(segs, amt=0.28, seed=0):
    """split each crack segment at a kinked midpoint so glowing cracks read as jagged fissures, not letters"""
    rr = random.Random(seed); out = []
    for k, ((x0, z0), (x1, z1)) in enumerate(segs):
        dx, dz = x1 - x0, z1 - z0
        s = amt * (1 if k % 2 else -1) * rr.uniform(0.6, 1.2)
        m = ((x0 + x1) / 2 - dz * s, (z0 + z1) / 2 + dx * s)
        out += [((x0, z0), m), (m, (x1, z1))]
    return out


def flame(base, h, r, m="glow", lean=(0, 0, 1), segs=7, twist=0.0):
    """teardrop flame tongue rising from base along lean"""
    return lathe([(r * 0.55, 0), (r, h * 0.18), (r * 0.8, h * 0.45), (r * 0.35, h * 0.75), (0, h)], m, segs=segs,
                 loc=base, axis=lean, shade="smooth",
                 rjitter=lambda k, i: 1.0 + (0.12 if (i + k) % 2 else -0.05))


def spark(loc, r, m="glow"):
    """little diamond ember / firefly"""
    return ell(loc, (r * 0.7, r * 0.7, r), m, segs=4, rings=2, rot=(0, 0, 45), shade="flat")


def smoke(base, m, n=4, r=0.05, seed=0, drift=(0.03, 0.02)):
    rr = random.Random(seed)
    p = V(base)
    for k in range(n):
        rk = r * (1 + 0.35 * k)
        ell(p + V((0, 0, rk * 0.6)), (rk, rk, rk * 0.8), m, segs=8, rings=5)
        p = p + V((drift[0] * (1 + rr.uniform(-0.5, 0.5)), drift[1] * rr.uniform(-1, 1), rk * 1.25))


def lantern(top, s, frame, glowm="glow", posts=4):
    """hanging lantern, `top` = hook point; returns bottom point"""
    top = V(top)
    torus(top + V((0, 0, -0.02 * s)), 0.022 * s, 0.006 * s, frame, rot=(90, 0, 0), seg=8, rseg=4)
    roof = top + V((0, 0, -0.1 * s))
    lathe([(0.08 * s, 0), (0.075 * s, 0.015 * s), (0.02 * s, 0.065 * s), (0, 0.075 * s)], frame, segs=6, loc=roof,
          rot=(0, 0, 30), shade="flat")
    bot = roof + V((0, 0, -0.16 * s))
    ell(bot + V((0, 0, 0.085 * s)), (0.05 * s, 0.05 * s, 0.075 * s), glowm, segs=8, rings=6)
    for k in range(posts):
        a = math.radians(30 + k * 360 / posts)
        o = V((math.cos(a) * 0.058 * s, math.sin(a) * 0.058 * s, 0))
        cyl(bot + o, roof + o, 0.008 * s, frame, verts=4)
    lathe([(0.065 * s, 0), (0.065 * s, 0.02 * s), (0, 0.02 * s)], frame, segs=6, loc=bot, rot=(0, 0, 30), shade="flat")
    cone(bot, bot + V((0, 0, -0.04 * s)), 0.02 * s, frame, verts=5, shade="flat")
    return bot


def pine(base, h, r, trunk, leaf, tiers=3, lean=(0, 0, 1)):
    base = V(base); d = V(lean).normalized()
    cyl(base - d * 0.03, base + d * h * 0.3, r * 0.18, trunk, verts=6)
    for k in range(tiers):
        t0 = 0.18 + k * (0.62 / tiers)
        rk = r * (1 - 0.25 * k)
        lathe([(rk, 0), (rk * 0.85, h * 0.06), (0, h * (0.55 - 0.08 * k))], leaf, segs=7, loc=base + d * h * t0, axis=d,
              shade="flat", rjitter=lambda kk, i: (1.12 if (i % 2 and kk == 0) else 1.0))


# ====================================================================== CINDER WASTES
CINDER = {
    "basalt": ("#34302f", 0.0, 0.85),
    "ash": ("#8f8984", 0.0, 0.9),
    "char": ("#161212", 0.0, 0.9),
    "glow": ("#ff8a50", 0.0, 0.35, "#ff5a2a", 5.0),
}


def build_emberling():
    mats(CINDER)
    bc = V((0, 0, 0.38)); R = (0.24, 0.22, 0.23)
    rock(bc, R, "basalt", seed=3, sub=2, jitter=0.05, rot=(0, 0, 0))
    RD = (R[0] * 0.97, R[1] * 0.97, R[2] * 0.97)
    # mischievous face: tilted grin + uneven eyes
    decal(angry_eye(0.1, 0.075, 1), "glow", bc, RD, az=26, el=16, out=0.025, inn=0.08)
    decal(angry_eye(0.09, 0.065, -1), "glow", bc, RD, az=-26, el=13, out=0.025, inn=0.08)
    decal(jagged_mouth(0.12, 0.06, teeth=3, tooth=0.022, smile=0.045), "glow", bc, RD, az=4, el=-16, out=0.022, inn=0.08,
          roll=-8)
    # glowing cracks on sides / back
    for az, el, segs in ((80, 0, [((-0.06, 0.07), (0.0, 0.01)), ((0.0, 0.01), (-0.03, -0.07)), ((0.0, 0.01), (0.06, -0.02))]),
                         (-85, 5, [((0.05, 0.07), (0.0, 0.0)), ((0.0, 0.0), (0.04, -0.07))]),
                         (180, 10, [((0.0, 0.1), (0.02, 0.02)), ((0.02, 0.02), (-0.03, -0.06)), ((0.02, 0.02), (0.07, -0.01))])):
        for o in strokes(jag(segs, seed=510), 0.022):
            decal(o, "glow", bc, RD, az=az, el=el, out=0.02, inn=0.08, cuts=0)
    # flame hair
    flame(bc + V((0, 0.03, 0.17)), 0.27, 0.085, lean=(0, 0.25, 1))
    flame(bc + V((0.08, 0.02, 0.15)), 0.17, 0.055, lean=(0.5, 0.2, 1))
    flame(bc + V((-0.08, 0.04, 0.15)), 0.15, 0.05, lean=(-0.55, 0.3, 1))
    # ash horns
    mirror(lambda s: lathe([(0.03, 0), (0.02, 0.05), (0, 0.09)], "ash", segs=6, loc=bc + V((0.15 * s, -0.04, 0.13)),
                           axis=(0.7 * s, -0.2, 0.8), shade="smooth"))
    # arms: +x waving with an ember, -x on hip
    cyl(bc + V((0.2, 0, 0.0)), bc + V((0.31, -0.05, 0.14)), 0.035, "basalt", verts=6, shade="smooth")
    ell(bc + V((0.32, -0.05, 0.16)), 0.045, "ash", segs=8, rings=6)
    spark(bc + V((0.34, -0.08, 0.25)), 0.04)
    cyl(bc + V((-0.2, 0, 0.0)), bc + V((-0.28, -0.03, -0.1)), 0.035, "basalt", verts=6, shade="smooth")
    ell(bc + V((-0.27, -0.02, -0.12)), 0.045, "ash", segs=8, rings=6)
    # legs mid-hop: one planted, one kicked back
    cyl((-0.09, 0.0, 0.2), (-0.1, -0.02, 0.05), 0.04, "basalt", verts=6, shade="smooth")
    ell((-0.1, -0.05, 0.035), (0.055, 0.08, 0.035), "ash", segs=10, rings=6)
    cyl((0.09, 0.0, 0.2), (0.12, 0.1, 0.11), 0.04, "basalt", verts=6, shade="smooth")
    ell((0.12, 0.13, 0.1), (0.05, 0.075, 0.035), "ash", rot=(-35, 0, 0), segs=10, rings=6)
    # tail with ember tip
    tube([bc + V((0, 0.2, -0.1)), bc + V((0.03, 0.3, -0.06)), bc + V((0.05, 0.36, 0.02)), bc + V((0.04, 0.38, 0.1))], 0.022,
         "basalt", sides=5, taper=lambda t: 1.0 - 0.6 * t)
    flame(bc + V((0.04, 0.38, 0.09)), 0.09, 0.03, lean=(0, 0.2, 1))
    # floating ember sparks
    rr = random.Random(7)
    for k in range(6):
        a = rr.uniform(0, 2 * math.pi)
        spark((math.cos(a) * rr.uniform(0.3, 0.38), math.sin(a) * rr.uniform(0.22, 0.3), rr.uniform(0.35, 0.8)),
              rr.uniform(0.016, 0.026))


def build_magmaw():
    mats(CINDER)
    # squat body + broad head
    ell((0, 0.1, 0.42), (0.5, 0.46, 0.36), "basalt", segs=20, rings=12)
    hc = V((0, -0.2, 0.5))
    ell(hc, (0.44, 0.3, 0.3), "basalt", segs=20, rings=12)
    ell((0, -0.18, 0.2), (0.36, 0.28, 0.14), "ash", segs=16, rings=8)  # ashen belly/chin
    # huge lava mouth
    mc = V((0, -0.46, 0.44))
    ell(mc + V((0, 0.02, 0)), (0.36, 0.1, 0.17), "char", segs=18, rings=10)
    ell(mc + V((0, -0.03, -0.04)), (0.3, 0.07, 0.12), "glow", segs=16, rings=8)
    torus(mc + V((0, -0.02, 0)), 0.37, 0.055, "basalt", seg=22, rot=(90, 0, 0), scale=(1, 0.5, 1))
    for k in range(7):  # upper fangs
        x = -0.27 + k * 0.09
        z = 0.15 * math.sqrt(max(0, 1 - (x / 0.37) ** 2))
        cone(mc + V((x, -0.07, z)), mc + V((x, -0.08, z - 0.07 + 0.02 * (k % 2))), 0.024, "ash", verts=4, shade="flat")
    for k in range(4):
        x = -0.17 + k * 0.113
        z = -0.15 * math.sqrt(max(0, 1 - (x / 0.37) ** 2))
        cone(mc + V((x, -0.07, z)), mc + V((x, -0.08, z + 0.05)), 0.02, "ash", verts=4, shade="flat")
    # lava drool + puddle
    for x, L in ((-0.14, 0.13), (0.1, 0.2)):
        tube([mc + V((x, -0.07, -0.16)), mc + V((x, -0.1, -0.16 - L * 0.5)), mc + V((x, -0.11, -0.16 - L))], 0.022, "glow",
             sides=5, taper=lambda t: 1.0 - 0.3 * t)
        ell(mc + V((x, -0.11, -0.16 - L - 0.02)), 0.027, "glow", segs=8, rings=5)
    ell((0.05, -0.62, 0.01), (0.2, 0.12, 0.012), "glow", segs=14, rings=4)
    # bulging eyes on top
    def eye(s):
        ec = hc + V((0.22 * s, -0.04, 0.27))
        ell(ec, (0.11, 0.1, 0.09), "basalt", segs=12, rings=8)
        decal(angry_eye(0.09, 0.05, s), "glow", ec, (0.105, 0.095, 0.085), az=22 * s, el=12, out=0.012, inn=0.04)
    mirror(eye)
    # back vents
    for k, (x, y, h) in enumerate(((0.0, 0.25, 0.14), (0.22, 0.3, 0.1), (-0.2, 0.32, 0.11), (0.08, 0.45, 0.08))):
        b = V((x, y, 0.42 + 0.36 * math.sqrt(max(0, 1 - (x / 0.5) ** 2 - ((y - 0.1) / 0.46) ** 2)) - 0.04))
        cyl(b, b + V((0, 0.02, h)), 0.075, "basalt", r2=0.045, verts=8, shade="flat")
        ell(b + V((0, 0.02, h)), (0.042, 0.042, 0.02), "glow", segs=8, rings=4)
    # glowing cracks
    for az, el, c, rad, segs in ((70, 10, (0, 0.1, 0.42), (0.49, 0.45, 0.35), [((-0.1, 0.08), (0.0, 0.0)), ((0.0, 0.0), (0.1, 0.04)), ((0.0, 0.0), (-0.02, -0.1))]),
                                 (-75, 0, (0, 0.1, 0.42), (0.49, 0.45, 0.35), [((0.1, 0.06), (0.0, 0.0)), ((0.0, 0.0), (0.04, -0.09)), ((0.0, 0.0), (-0.1, 0.02))]),
                                 (160, 25, (0, 0.1, 0.42), (0.49, 0.45, 0.35), [((-0.12, 0.0), (0.0, 0.03)), ((0.0, 0.03), (0.1, -0.02))]),
                                 (35, 30, tuple(hc), (0.43, 0.29, 0.29), [((-0.05, 0.05), (0.0, 0.0)), ((0.0, 0.0), (0.06, 0.02))])):
        for o in strokes(jag(segs, seed=584), 0.026):
            decal(o, "glow", c, rad, az=az, el=el, out=0.015, inn=0.08, cuts=0)
    # legs
    def legs(s):
        cyl((0.3 * s, -0.22, 0.36), (0.42 * s, -0.36, 0.07), 0.085, "basalt", r2=0.07, verts=8, shade="smooth")
        ell((0.44 * s, -0.4, 0.035), (0.1, 0.11, 0.04), "ash", segs=10, rings=6)
        for k in (-1, 0, 1):
            ell((0.44 * s + 0.07 * k, -0.5, 0.03), (0.03, 0.045, 0.03), "ash", segs=8, rings=5)
        ell((0.42 * s, 0.28, 0.22), (0.18, 0.27, 0.2), "basalt", segs=12, rings=8)
        ell((0.5 * s, 0.08, 0.035), (0.1, 0.15, 0.04), "ash", segs=10, rings=6)
    mirror(legs)
    rock((0.15, 0.3, 0.74), (0.1, 0.09, 0.05), "ash", seed=2)
    rock((-0.25, 0.1, 0.72), (0.08, 0.07, 0.04), "ash", seed=3)


def build_ashhound():
    mats({**CINDER, "ash": ("#8a847f", 0.0, 0.9)})
    BZ = 0.5  # torso height
    # torso: deep chest, tucked waist, haunch
    cc = V((0, -0.14, BZ + 0.02)); CR = (0.18, 0.25, 0.2)
    ell(cc, CR, "ash", segs=16, rings=10)
    ell((0, 0.2, BZ), (0.14, 0.2, 0.15), "ash", segs=14, rings=8)
    # cinder ruff around the neck
    for k in range(9):
        a = math.radians(-160 + k * 40)
        d = V((math.sin(a), -math.cos(a) * 0.5, 0.35)).normalized()
        b = V((0, -0.3, BZ + 0.12)) + V((d.x * 0.12, d.y * 0.1, 0))
        cone(b, b + (d + V((0, 0.6, 0.2))).normalized() * 0.13, 0.04, "basalt", verts=4, shade="flat")
    # short thick neck + broad head held low and forward
    tube([V((0, -0.28, BZ + 0.08)), V((0, -0.38, BZ + 0.18)), V((0, -0.44, BZ + 0.24))], 0.1, "ash", sides=8,
         taper=lambda t: 1 - 0.15 * t)
    hc = V((0, -0.5, BZ + 0.27))
    ell(hc, (0.12, 0.12, 0.1), "ash", segs=12, rings=8)
    lathe([(0.085, 0), (0.075, 0.07), (0.05, 0.15), (0, 0.17)], "ash", segs=8, loc=hc + V((0, -0.06, -0.025)),
          axis=(0, -1, -0.2), scale=(1, 0.8, 1), shade="smooth")
    ell(hc + V((0, -0.225, -0.05)), (0.035, 0.028, 0.028), "char", segs=8, rings=5)
    # snarling jaw with fangs
    lathe([(0.06, 0), (0.05, 0.09), (0, 0.14)], "basalt", segs=6, loc=hc + V((0, -0.04, -0.075)), axis=(0, -1, -0.45),
          scale=(1, 0.6, 1), shade="smooth")
    mirror(lambda s: cone(hc + V((0.035 * s, -0.16, -0.07)), hc + V((0.035 * s, -0.165, -0.12)), 0.013, "ash", verts=4, shade="flat"))
    mirror(lambda s: decal(angry_eye(0.06, 0.035, s), "glow", hc, (0.118, 0.118, 0.098), az=30 * s, el=14, out=0.012, inn=0.04, cuts=0))
    # pointed ears swept back
    mirror(lambda s: lathe([(0.05, 0), (0.03, 0.07), (0, 0.15)], "basalt", segs=5, loc=hc + V((0.07 * s, 0.03, 0.06)),
                           axis=(0.45 * s, 0.7, 1), scale=(1, 0.45, 1), shade="flat"))
    # spine of cinder shards with glowing cores
    for k in range(8):
        t = k / 7
        y = -0.32 + t * 0.66
        z = BZ + 0.2 - 0.06 * t
        h = 0.14 * (1 - abs(t - 0.25)) + 0.04
        crystal(V((0, y, z)), (0, 0.6, 1), h, 0.03, "basalt", sides=4)
        if k % 2 == 0:
            crystal(V((0, y + 0.035, z - 0.01)), (0, 0.5, 1), h * 0.6, 0.02, "glow", sides=4)
    for o in strokes(jag([((0.0, -0.18), (0.0, 0.14))], seed=3), 0.03):
        decal(o, "glow", cc, CR, az=180, el=72, out=0.01, inn=0.06, cuts=1)
    mirror(lambda s: [decal(o, "glow", cc, (CR[0] * 0.97, CR[1] * 0.97, CR[2] * 0.97), az=90 * s, el=10, out=0.01, inn=0.06, cuts=0)
                      for o in strokes(jag([((-0.08, 0.07), (0.0, 0.0)), ((0.0, 0.0), (0.06, -0.04)), ((0.0, 0.0), (-0.02, -0.08))], seed=4), 0.022)])
    # legs: front straight, rear with hock, soot-black socks
    def leg_f(s):
        cyl((0.11 * s, -0.2, BZ), (0.12 * s, -0.24, 0.24), 0.065, "ash", r2=0.048, verts=8, shade="smooth")
        cyl((0.12 * s, -0.24, 0.24), (0.12 * s, -0.26, 0.05), 0.046, "basalt", r2=0.04, verts=7, shade="smooth")
        ell((0.12 * s, -0.29, 0.035), (0.06, 0.08, 0.035), "basalt", segs=10, rings=6)
        for k in (-1, 0, 1):
            cone((0.12 * s + 0.028 * k, -0.34, 0.025), (0.12 * s + 0.03 * k, -0.385, 0.005), 0.011, "ash", verts=4, shade="flat")
    def leg_r(s):
        ell((0.11 * s, 0.25, BZ - 0.03), (0.08, 0.14, 0.14), "ash", segs=10, rings=8)
        cyl((0.12 * s, 0.27, BZ - 0.08), (0.12 * s, 0.37, 0.22), 0.058, "ash", r2=0.042, verts=7, shade="smooth")
        cyl((0.12 * s, 0.37, 0.22), (0.12 * s, 0.31, 0.05), 0.04, "basalt", verts=7, shade="smooth")
        ell((0.12 * s, 0.28, 0.035), (0.055, 0.075, 0.035), "basalt", segs=10, rings=6)
    mirror(leg_f); mirror(leg_r)
    # ember tail
    tube([V((0, 0.36, BZ + 0.04)), V((0, 0.5, BZ + 0.1)), V((0, 0.6, BZ + 0.2)), V((0, 0.64, BZ + 0.3))], 0.035, "ash", sides=6,
         taper=lambda t: 1 - 0.55 * t)
    flame(V((0, 0.64, BZ + 0.28)), 0.16, 0.05, lean=(0, 0.5, 1))
    rr = random.Random(5)
    for k in range(4):
        spark((rr.uniform(-0.1, 0.1), 0.58 + rr.uniform(0, 0.15), BZ + 0.38 + rr.uniform(0, 0.15)), rr.uniform(0.012, 0.02))


def build_pyre():
    mats(CINDER)
    # legs + feet
    mirror(lambda s: rock((0.26 * s, -0.04, 0.09), (0.2, 0.25, 0.1), "ash", seed=1 + s, sub=2))
    mirror(lambda s: rock((0.25 * s, 0.0, 0.32), (0.17, 0.18, 0.2), "basalt", seed=3 + s, sub=2))
    rock((0, 0.02, 0.52), (0.32, 0.24, 0.15), "basalt", seed=5, sub=2)
    # hulking torso
    blob([((0, 0.04, 0.95), (0.46, 0.36, 0.38)), ((0, 0.02, 0.68), (0.32, 0.26, 0.2)), ((0.38, 0.08, 1.15), 0.24),
          ((-0.38, 0.08, 1.15), 0.24), ((0, 0.2, 1.2), (0.36, 0.26, 0.28))], "basalt", voxel=0.035, target=1300)
    # chest furnace: glowing hearth behind basalt ribs
    fc = V((0, -0.3, 0.95))
    ell(fc, (0.21, 0.07, 0.21), "glow", segs=16, rings=8)
    torus(fc + V((0, -0.03, 0)), 0.23, 0.05, "ash", seg=18, rot=(90, 0, 0))
    for z in (-0.12, 0.0, 0.12):  # furnace grate bars
        xr = math.sqrt(max(0.0, 0.23 ** 2 - z ** 2))
        tube([fc + V((-xr, -0.03, z)), fc + V((0, -0.07, z)), fc + V((xr, -0.03, z))], 0.024, "char", sides=5)
    flame(fc + V((0.0, -0.05, 0.17)), 0.2, 0.065, lean=(0.05, -0.45, 1))
    # bonfire on the back hump
    bf = V((0, 0.24, 1.43))
    for k in range(7):
        a = math.radians(k * 360 / 7)
        rock(bf + V((math.cos(a) * 0.17, math.sin(a) * 0.14, 0)), (0.07, 0.07, 0.06), "ash", seed=20 + k)
    for a in (20, 80, 140):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        cyl(bf - d * 0.14 + V((0, 0, 0.02)), bf + d * 0.14 + V((0, 0, 0.08)), 0.03, "char", verts=6)
    flame(bf + V((0, 0, 0.02)), 0.42, 0.12, lean=(0, 0.15, 1), segs=9)
    flame(bf + V((0.08, 0.03, 0.02)), 0.28, 0.08, lean=(0.4, 0.2, 1))
    flame(bf + V((-0.09, 0.0, 0.02)), 0.3, 0.08, lean=(-0.4, 0.1, 1))
    flame(bf + V((0.0, -0.08, 0.02)), 0.22, 0.07, lean=(0.1, -0.3, 1))
    rr = random.Random(9)
    for k in range(6):
        spark(bf + V((rr.uniform(-0.25, 0.25), rr.uniform(-0.1, 0.2), rr.uniform(0.35, 0.6))), rr.uniform(0.02, 0.03))
    # sunken head
    hc = V((0, -0.28, 1.36))
    ell(hc, (0.15, 0.13, 0.13), "basalt", segs=14, rings=9)
    box(hc + V((0, -0.1, 0.05)), (0.24, 0.07, 0.05), "char", rot=(-12, 0, 0), bevel=0.012)
    mirror(lambda s: decal(angry_eye(0.07, 0.04, s), "glow", hc, (0.145, 0.125, 0.125), az=24 * s, el=0, out=0.012, inn=0.05))
    decal(jagged_mouth(0.06, 0.03, teeth=3, tooth=0.012), "glow", hc, (0.145, 0.125, 0.125), az=0, el=-32, out=0.008, inn=0.05)
    mirror(lambda s: crystal(hc + V((0.08 * s, 0.03, 0.08)), (0.6 * s, 0.3, 1), 0.12, 0.03, "ash", sides=5))
    # arms + fists
    def arm(s):
        rock((0.55 * s, 0.06, 1.22), (0.25, 0.24, 0.22), "ash", seed=12 + s, sub=2)
        cyl((0.58 * s, 0.03, 1.1), (0.68 * s, -0.06, 0.76), 0.13, "basalt", verts=10, shade="smooth")
        ell((0.68 * s, -0.06, 0.76), 0.08, "glow", segs=8, rings=5)
        cyl((0.68 * s, -0.06, 0.76), (0.72 * s, -0.12, 0.42), 0.14, "basalt", r2=0.17, verts=10, shade="smooth")
        rock((0.74 * s, -0.14, 0.27), (0.23, 0.23, 0.2), "basalt", seed=16 + s, sub=2)
        for o in strokes(jag([((-0.06, 0.06), (0.0, 0.0)), ((0.0, 0.0), (0.06, 0.03)), ((0.0, 0.0), (0.0, -0.07))], seed=703), 0.026):
            decal(o, "glow", V((0.74 * s, -0.14, 0.27)), (0.22, 0.22, 0.19), az=-10 * s, el=5, out=0.03, inn=0.1, cuts=0)
    mirror(arm)
    for az, el, segs in ((45, 5, [((-0.08, 0.1), (0.0, 0.02)), ((0.0, 0.02), (0.08, 0.06)), ((0.0, 0.02), (0.02, -0.1))]),
                         (-45, 0, [((0.08, 0.1), (0.0, 0.0)), ((0.0, 0.0), (-0.04, -0.1))]),
                         (0, -45, [((-0.1, 0.0), (0.0, 0.02)), ((0.0, 0.02), (0.1, -0.01))])):
        for o in strokes(jag(segs, seed=709), 0.03):
            decal(o, "glow", (0, 0.04, 0.95), (0.44, 0.34, 0.36), az=az, el=el, out=0.02, inn=0.1, cuts=0)


def build_hag():
    mats({"bark": ("#4d3a2e", 0.0, 0.9), "char": CINDER["char"], "ash": ("#a29a92", 0.0, 0.9), "glow": CINDER["glow"],
          "basalt": ("#3c3735", 0.3, 0.6)})
    # flared, ragged bark robe
    lathe([(0.27, 0), (0.28, 0.03), (0.2, 0.22), (0.15, 0.42), (0.13, 0.55), (0, 0.6)], "bark", segs=12, shade="smooth",
          rot=(10, 0, 0), zfunc=lambda k, i: ((0.06 if i % 2 else -0.01) if k == 0 else 0))
    # big hunched back
    hb = V((0, 0.06, 0.6))
    ell(hb, (0.2, 0.2, 0.2), "bark", segs=12, rings=8)
    for o in strokes(jag([((-0.06, 0.08), (0.0, 0.01)), ((0.0, 0.01), (0.07, 0.05)), ((0.0, 0.01), (-0.01, -0.08))], seed=8), 0.024):
        decal(o, "glow", hb, (0.195, 0.195, 0.195), az=180, el=25, out=0.012, inn=0.06, cuts=0)
    rr = random.Random(3)
    for k in range(9):  # smouldering embers in the hem
        a = rr.uniform(0, 2 * math.pi)
        ell((math.cos(a) * 0.25, math.sin(a) * 0.24 - 0.02, rr.uniform(0.05, 0.14)), rr.uniform(0.015, 0.025), "glow", segs=6, rings=4)
    # ragged ash shawl over the hump
    lathe([(0.21, 0.0), (0.22, 0.02), (0.16, 0.1), (0, 0.13)], "ash", segs=10, loc=(0, -0.02, 0.62), rot=(28, 0, 0),
          shade="flat", zfunc=lambda k, i: ((-0.07 if i % 2 else 0.0) if k == 0 else 0))
    # head: low, thrust forward
    hc = V((0, -0.22, 0.8))
    ell(hc, (0.11, 0.11, 0.12), "bark", segs=12, rings=8)
    tube([hc + V((0, -0.09, 0.01)), hc + V((0, -0.18, -0.02)), hc + V((0, -0.21, -0.08))], 0.03, "bark", sides=6,
         taper=lambda t: 1 - 0.75 * t)
    mirror(lambda s: ell(hc + V((0.047 * s, -0.095, 0.035)), (0.026, 0.015, 0.019), "glow", segs=8, rings=5))
    decal(jagged_mouth(0.045, 0.022, teeth=2, tooth=0.01), "char", hc, (0.105, 0.105, 0.115), az=0, el=-32, out=0.006, inn=0.03, cuts=0)
    ell(hc + V((0, -0.07, -0.1)), (0.04, 0.035, 0.03), "bark", segs=8, rings=5)  # chin
    # wild ash-grey hair: a frizzy mass plus straggly locks hanging down
    for k, (x, y, z, r) in enumerate(((0, 0.02, 0.09, 0.09), (0.08, 0.04, 0.05, 0.065), (-0.08, 0.04, 0.05, 0.065),
                                      (0.04, 0.08, 0.1, 0.07), (-0.04, 0.08, 0.1, 0.07), (0, 0.1, 0.02, 0.08))):
        ell(hc + V((x, y, z)), r, "ash", segs=8, rings=6)
    for k, x in enumerate((-0.1, -0.06, 0.06, 0.1)):
        p0 = hc + V((x, 0.0, 0.02))
        tube([p0, p0 + V((x * 0.4, -0.02, -0.1)), p0 + V((x * 0.6, -0.01, -0.2))], 0.018, "ash", sides=4, taper=lambda t: 1 - 0.7 * t)
    # staff arm (+x) + gnarled staff; the hook reaches forward so the lantern hangs clear
    cyl((0.13, -0.08, 0.62), (0.24, -0.24, 0.56), 0.032, "bark", verts=6, shade="smooth")
    ell((0.26, -0.26, 0.56), 0.042, "char", segs=8, rings=6)
    sb = V((0.27, -0.27, 0.0))
    tube([sb, sb + V((0.01, 0.0, 0.35)), sb + V((-0.02, 0.01, 0.7)), sb + V((0.01, 0.0, 0.98)), sb + V((0.04, -0.01, 1.1)),
          sb + V((0.13, -0.02, 1.15)), sb + V((0.22, -0.02, 1.12)), sb + V((0.25, -0.02, 1.06))], 0.022, "bark", sides=6,
         taper=lambda t: 1.0 - 0.3 * t)
    for p, d in ((sb + V((0, 0, 0.82)), (0.6, 0.1, 0.5)), (sb + V((0, 0, 0.4)), (-0.5, 0.2, 0.6))):
        cone(p, p + V(d) * 0.1, 0.012, "bark", verts=4, shade="flat")
    lantern(sb + V((0.25, -0.02, 1.05)), 1.0, "basalt")
    for k, (x, y, z, r) in enumerate(((0.3, 0.0, 1.17, 0.035), (0.34, 0.02, 1.24, 0.045))):  # wisps of smoke
        ell(sb + V((x, y, z)), r, "ash", segs=8, rings=5)
    # claw arm (-x) reaching with an ember
    cyl((-0.13, -0.08, 0.62), (-0.22, -0.26, 0.54), 0.03, "bark", verts=6, shade="smooth")
    for k in range(4):
        a = math.radians(-40 + k * 27)
        p = V((-0.23, -0.27, 0.53))
        cone(p, p + V((math.sin(a) * 0.06, -0.06, 0.03 + 0.02 * k)), 0.01, "char", verts=4, shade="flat")
    spark(V((-0.24, -0.33, 0.61)), 0.032)


def build_forge():
    mats({"basalt": CINDER["basalt"], "ash": CINDER["ash"], "char": CINDER["char"], "glow": CINDER["glow"],
          "iron": ("#4b4e56", 0.7, 0.35)})
    # stone plinth
    box((0, 0, 0.03), (0.66, 0.6, 0.06), "ash", bevel=0.015)
    # beehive kiln
    lathe([(0.27, 0.05), (0.28, 0.08), (0.27, 0.25), (0.22, 0.38), (0.13, 0.46), (0, 0.48)], "basalt", segs=24,
          loc=(0, 0.05, 0), shade="smooth")
    for z, r in ((0.15, 0.285), (0.3, 0.255)):
        torus((0, 0.05, z), r, 0.018, "ash", seg=24, rseg=6)
    # arched furnace mouth (frame + glowing inside)
    arch = [(-0.11, 0.0)] + [(0.11 * math.cos(math.radians(a)), 0.12 + 0.11 * math.sin(math.radians(a))) for a in range(0, 181, 20)] + [(-0.11, 0.0)]
    arch = arch[:-1]
    flat_prism([(x * 1.3, z * 1.15) for x, z in arch], 0.1, "ash", loc=(0, -0.19, 0.06))
    flat_prism(arch, 0.11, "glow", loc=(0, -0.195, 0.06))
    for x in (-0.06, 0.0, 0.06):
        box((x, -0.255, 0.13), (0.018, 0.02, 0.16), "iron")
    # chimney + smoke
    cyl((0.14, 0.2, 0.3), (0.16, 0.22, 0.66), 0.07, "ash", r2=0.06, verts=10, shade="flat")
    cyl((0.16, 0.22, 0.64), (0.16, 0.22, 0.69), 0.075, "basalt", verts=8, shade="flat")
    ell((0.16, 0.22, 0.69), (0.05, 0.05, 0.015), "glow", segs=8, rings=4)
    smoke((0.16, 0.22, 0.7), "ash", n=2, r=0.035, seed=2, drift=(0.02, 0.01))
    # glowing seams between stones
    for az, el, segs in ((60, 25, [((-0.04, 0.04), (0.0, 0.0)), ((0.0, 0.0), (0.05, 0.02))]),
                         (-55, 15, [((0.03, 0.05), (0.0, 0.0)), ((0.0, 0.0), (0.03, -0.05))])):
        for o in strokes(jag(segs, seed=792), 0.02):
            decal(o, "glow", (0, 0.05, 0.22), (0.27, 0.27, 0.26), az=az, el=el, out=0.01, inn=0.05, cuts=0)
    # anvil on a stump + hot ingot
    ac = V((-0.24, -0.3, 0.0))
    cyl(ac + V((0, 0, 0.0)), ac + V((0, 0, 0.14)), 0.07, "char", r2=0.065, verts=8, shade="flat")
    box(ac + V((0, 0, 0.16)), (0.06, 0.08, 0.04), "iron")
    box(ac + V((0, 0, 0.2)), (0.1, 0.16, 0.04), "iron", bevel=0.006)
    cone(ac + V((0, -0.08, 0.205)), ac + V((0, -0.15, 0.21)), 0.018, "iron", verts=5, shade="flat")
    box(ac + V((0.0, 0.01, 0.23)), (0.035, 0.07, 0.016), "glow")
    # hammer leaning
    cyl(ac + V((0.1, -0.02, 0.0)), ac + V((0.12, -0.03, 0.2)), 0.009, "char", verts=5)
    box(ac + V((0.12, -0.03, 0.21)), (0.03, 0.06, 0.03), "iron")
    # coal pile + embers
    for k, (x, y) in enumerate(((0.26, -0.28), (0.3, -0.2), (0.22, -0.2))):
        rock((x, y, 0.08), 0.04, "char", seed=30 + k)
    for x, y in ((0.27, -0.25), (0.24, -0.23)):
        spark((x, y, 0.12), 0.015)


# ====================================================================== GLOOMWOOD
GLOOM = {
    "moss": ("#4e7a2e", 0.0, 0.9),
    "deep": ("#24402a", 0.0, 0.85),
    "bark": ("#4a3526", 0.0, 0.85),
    "bone": ("#d8cfae", 0.0, 0.6),
    "glow": ("#b4f070", 0.0, 0.3, "#8fd14f", 5.0),
    "violet": ("#7a54b8", 0.0, 0.45, "#9a6ae0", 0.6),
}


def build_wisp():
    mats({"ghost": ("#dff7cf", 0.0, 0.3, "#8fd14f", 0.35, 0.78), "glow": GLOOM["glow"], "deep": ("#1c2a1e", 0.0, 0.7),
          "violet": GLOOM["violet"], "iron": ("#3a3f3a", 0.6, 0.4)})
    bc = V((0, 0, 0.5))
    # teardrop ghost body
    lathe([(0, -0.22), (0.07, -0.19), (0.15, -0.1), (0.19, 0.02), (0.18, 0.12), (0.13, 0.2), (0, 0.24)], "ghost", segs=24,
          loc=bc, shade="smooth")
    ell(bc + V((0, 0, 0.0)), (0.09, 0.09, 0.1), "glow", segs=16, rings=10)  # glowing core
    R = (0.185, 0.185, 0.2)
    mirror(lambda s: decal(circle2d(0.032, 10, sx=0.8, sz=1.2), "deep", bc + V((0, 0, 0.04)), R, az=22 * s, el=8, out=0.006, inn=0.04))
    decal(circle2d(0.018, 8, sx=1.0, sz=1.3), "deep", bc + V((0, 0, 0.04)), R, az=0, el=-14, out=0.006, inn=0.04, cuts=0)
    # wispy tail curling to the ground
    tube([bc + V((0, 0.02, -0.16)), bc + V((0.04, 0.06, -0.3)), bc + V((0.12, 0.08, -0.4)), bc + V((0.18, 0.04, -0.46)),
          bc + V((0.2, -0.04, -0.49))], 0.1, "ghost", sides=12, taper=lambda t: max(0.08, 1.0 - t * 0.95))
    # little wispy arms
    mirror(lambda s: tube([bc + V((0.16 * s, -0.02, 0.0)), bc + V((0.23 * s, -0.05, -0.04)), bc + V((0.27 * s, -0.06, 0.02))],
                          0.035, "ghost", sides=8, taper=lambda t: 1 - 0.8 * t))
    # lantern cap with ring
    lathe([(0.14, 0), (0.13, 0.02), (0.06, 0.07), (0.035, 0.1), (0, 0.11)], "iron", segs=12, loc=bc + V((0, 0, 0.2)),
          shade="flat", rot=(0, 0, 22.5))
    torus(bc + V((0, 0, 0.2)), 0.135, 0.012, "violet", seg=12, rseg=4)
    torus(bc + V((0, 0, 0.34)), 0.035, 0.009, "iron", rot=(90, 0, 0), seg=10, rseg=4)
    # orbiting will-o-lights
    for k, (a, z, r, m) in enumerate(((40, 0.62, 0.022, "glow"), (160, 0.45, 0.018, "violet"), (260, 0.7, 0.02, "glow"),
                                      (320, 0.3, 0.016, "violet"))):
        ell((math.cos(math.radians(a)) * 0.3, math.sin(math.radians(a)) * 0.25, z), r, m, segs=8, rings=5)


def build_leech():
    mats({"slime": ("#33492a", 0.0, 0.4), "belly": ("#93a35e", 0.0, 0.35), "deep": ("#141a12", 0.0, 0.7),
          "glow": GLOOM["glow"], "bone": GLOOM["bone"], "violet": GLOOM["violet"]})
    N = 18
    L = 1.05
    def radius(t):  # 0 tail -> 1 head
        if t < 0.45:
            r = 0.035 + 0.165 * math.sin(t / 0.45 * math.pi / 2) ** 1.1
        else:
            r = 0.2 - 0.08 * ((t - 0.45) / 0.55) ** 1.2
        return r * (1.0 + 0.08 * math.cos(t * 2 * math.pi * 6))
    pts, rad = [], []
    p = V((0.205, 0.41, 0))
    step = L / (N - 1)
    for k in range(N):  # C-curl: tail lies along +x, body swings round, head rears up facing -y
        t = k / (N - 1)
        r = radius(t)
        if k == 0:
            p = V((0.205, 0.41, r))
        else:
            h = math.radians(180 + 95 * min(1.0, t / 0.75))
            pitch = math.radians(45) * max(0.0, (t - 0.55) / 0.45) ** 1.0
            p = p + V((math.cos(h) * math.cos(pitch) * step, math.sin(h) * math.cos(pitch) * step, math.sin(pitch) * step))
            if t < 0.55:
                p.z = r  # belly rests on the ground
        pts.append(p.copy()); rad.append(r)
    tube(pts, 1.0, "slime", sides=14, taper=lambda t: rad[min(N - 1, round(t * (N - 1)))])
    # pale belly sole under the resting part
    for k in range(1, 10):
        ell(pts[k] - V((0, 0, rad[k] * 0.8)), (rad[k] * 0.85, rad[k] * 0.85, 0.03), "belly", segs=10, rings=5)
    # ring mouth at the head end
    head, prev = pts[-1], pts[-2]
    d = (head - prev).normalized()
    q = look_q(d)
    mc = head - d * 0.02
    # flared sucker cup: pale lip, dark hollow, glowing throat, ring of inward teeth
    lathe([(rad[-1] * 0.95, 0), (0.15, 0.05), (0.17, 0.085), (0.15, 0.1), (0.11, 0.075), (0.05, 0.03), (0, 0.02)], "belly",
          segs=16, loc=mc, axis=d, shade="smooth", caps=False)
    ell(mc + d * 0.04, (0.11, 0.11, 0.02), "deep", rot=q, segs=14, rings=5)
    ell(mc + d * 0.05, (0.035, 0.035, 0.012), "glow", rot=q, segs=8, rings=4)
    for k in range(10):
        a = 2 * math.pi * k / 10
        side = (q @ V((math.cos(a), math.sin(a), 0)))
        cone(mc + side * 0.13 + d * 0.085, mc + side * 0.07 + d * 0.06, 0.017, "bone", verts=4, shade="flat")
    upv0 = (V((0, 0, 1)) - d * d.z).normalized()
    for k in range(-2, 3):  # glowing eye dots above the mouth
        side = d.cross(upv0).normalized()
        ell(mc - d * 0.03 + upv0 * (rad[-1] + 0.005) + side * 0.04 * k, 0.017, "glow", segs=6, rings=4)
    # glowing spots + violet nubs along the back
    for k in range(2, N - 2):
        p, r = pts[k], rad[k]
        tang = (pts[k + 1] - pts[k - 1]).normalized()
        upv = (V((0, 0, 1)) - tang * tang.z).normalized()
        sidev = tang.cross(upv).normalized()
        if k % 2 == 0:
            mirror(lambda s: ell(p + (upv * 0.75 + sidev * 0.62 * s).normalized() * r * 0.95, r * 0.17, "glow", segs=8, rings=5))
        else:
            ell(p + upv * r * 0.97, (r * 0.13, r * 0.13, r * 0.1), "violet", segs=8, rings=5)
    # slime puddle trail
    ell((0.3, 0.41, 0.004), (0.12, 0.1, 0.006), "belly", segs=12, rings=4)


def build_stag():
    mats(GLOOM)
    # gaunt legs
    def leg(x, y, front):
        top = V((x, y, 0.62))
        knee = V((x, y + (0.02 if front else 0.08), 0.34))
        cyl(top, knee, 0.04, "deep", r2=0.03, verts=7, shade="smooth")
        cyl(knee, V((x, y - 0.02, 0.06)), 0.028, "bark", r2=0.024, verts=6, shade="smooth")
        lathe([(0.035, 0), (0.03, 0.06), (0.02, 0.07)], "deep", segs=6, loc=(x, y - 0.025, 0.0), shade="flat")
    for s in (-1, 1):
        leg(0.1 * s, -0.29, True); leg(0.1 * s, 0.3, False)
    # shoulders + haunch (mossy hide)
    ell((0, -0.3, 0.7), (0.14, 0.11, 0.13), "moss", segs=12, rings=8)
    ell((0, 0.32, 0.68), (0.13, 0.1, 0.12), "moss", segs=12, rings=8)
    # spine + hollow ribcage around a glowing heart
    tube([V((0, -0.34, 0.8)), V((0, -0.1, 0.84)), V((0, 0.1, 0.83)), V((0, 0.36, 0.77))], 0.035, "bone", sides=6)
    for k, y in enumerate((-0.17, -0.06, 0.05, 0.16)):
        rz = 0.17 - 0.014 * k; rx = 0.15 - 0.012 * abs(k - 1)
        zc = 0.82 - rz
        for s in (-1, 1):
            arc = [V((s * rx * math.cos(math.radians(a)), y + 0.02 * math.cos(math.radians(a)), zc + rz * math.sin(math.radians(a))))
                   for a in range(90, -91, -30)]
            tube(arc, 0.02, "bone", sides=5)
    tube([V((0, -0.19, 0.82 - 0.34)), V((0, 0.0, 0.82 - 0.32)), V((0, 0.18, 0.82 - 0.29))], 0.022, "bone", sides=5)
    ell((0, -0.01, 0.66), (0.085, 0.12, 0.1), "glow", segs=12, rings=8)
    rr = random.Random(2)
    for k in range(4):
        spark((rr.uniform(-0.05, 0.05), rr.uniform(-0.1, 0.1), rr.uniform(0.58, 0.78)), 0.015)
    # moss cloak draped on shoulders and rump
    ell((0, -0.3, 0.81), (0.15, 0.09, 0.05), "moss", rot=(-10, 0, 0), segs=12, rings=6)
    ell((0, 0.33, 0.78), (0.14, 0.08, 0.05), "moss", rot=(12, 0, 0), segs=12, rings=6)
    tuft((0, 0.4, 0.76), (0, 1, 0.3), "moss", n=4, length=0.08, r=0.02, seed=4)
    for x, y in ((0.13, -0.3), (-0.13, -0.3), (0.12, 0.33), (-0.12, 0.33)):
        tube([V((x, y, 0.8)), V((x * 1.15, y, 0.7)), V((x * 1.1, y + 0.01, 0.58))], 0.012, "moss", sides=4,
             taper=lambda t: 1 - 0.6 * t)
    # neck + skull head
    tube([V((0, -0.36, 0.78)), V((0, -0.43, 0.92)), V((0, -0.47, 1.02))], 0.06, "moss", sides=8, taper=lambda t: 1 - 0.25 * t)
    hc = V((0, -0.5, 1.05))
    ell(hc, (0.08, 0.09, 0.08), "bone", segs=12, rings=8)
    lathe([(0.06, 0), (0.05, 0.08), (0.03, 0.15), (0, 0.16)], "bone", segs=8, loc=hc + V((0, -0.04, -0.01)),
          axis=(0, -1, -0.55), scale=(1, 0.8, 1), shade="smooth")
    ell(hc + V((0, -0.17, -0.1)), (0.022, 0.02, 0.018), "deep", segs=6, rings=4)
    mirror(lambda s: ell(hc + V((0.048 * s, -0.055, 0.02)), (0.028, 0.02, 0.022), "deep", segs=8, rings=5))
    mirror(lambda s: ell(hc + V((0.052 * s, -0.064, 0.02)), (0.016, 0.012, 0.014), "glow", segs=6, rings=4))
    mirror(lambda s: lathe([(0.03, 0), (0.02, 0.05), (0, 0.09)], "moss", segs=5, loc=hc + V((0.07 * s, 0.02, 0.02)),
                           axis=(1 * s, 0.3, 0.3), scale=(1, 0.4, 1), shade="flat"))
    # branch antlers
    def antler(s):
        b = hc + V((0.04 * s, 0.01, 0.06))
        main = [b, b + V((0.06 * s, 0.02, 0.1)), b + V((0.13 * s, 0.04, 0.18)), b + V((0.17 * s, 0.07, 0.28)),
                b + V((0.16 * s, 0.1, 0.36))]
        tube(main, 0.02, "bark", sides=5, taper=lambda t: 1 - 0.6 * t)
        for i, (dv, L) in enumerate((((0.02, -0.08, 0.1), 1.0), ((0.09, -0.02, 0.06), 0.9), ((-0.04, -0.03, 0.1), 0.8))):
            p = main[i + 1]
            e = p + V((dv[0] * s, dv[1], dv[2])) * L
            tube([p, (p + e) / 2 + V((0, 0, 0.02)), e], 0.012, "bark", sides=4, taper=lambda t: 1 - 0.6 * t)
            ell(e, (0.03, 0.02, 0.012), "moss", rot=(0, 30 * s, 0), segs=6, rings=4)
        ell(main[-1] + V((0, 0, 0.01)), 0.02, "glow", segs=6, rings=4)
    mirror(antler)
    # wilted moss tail
    cone(V((0, 0.42, 0.76)), V((0, 0.48, 0.68)), 0.03, "moss", verts=5)


def build_mourner():
    mats(GLOOM)
    # rooted trunk-robe
    lathe([(0.25, 0), (0.26, 0.03), (0.21, 0.25), (0.17, 0.5), (0.16, 0.68), (0.11, 0.8), (0, 0.83)], "bark", segs=12,
          shade="smooth", rot=(6, 0, 0), zfunc=lambda k, i: ((0.03 if i % 2 else 0.0) if k == 0 else 0))
    for k in range(6):  # roots
        a = math.radians(15 + k * 60)
        d = V((math.cos(a), math.sin(a), 0))
        tube([d * 0.18 + V((0, 0, 0.12)), d * 0.28 + V((0, 0, 0.05)), d * 0.36 + V((0, 0, 0.015))], 0.04, "bark", sides=5,
             taper=lambda t: 1 - 0.7 * t)
    # moss mantle + hood
    lathe([(0.24, 0.0), (0.25, 0.02), (0.2, 0.12), (0.1, 0.2), (0, 0.22)], "moss", segs=12, loc=(0, -0.02, 0.6),
          rot=(10, 0, 0), shade="smooth", zfunc=lambda k, i: ((-0.07 if i % 3 == 0 else 0.0) if k == 0 else 0))
    hc = V((0, -0.08, 0.96))
    ell(hc, (0.17, 0.17, 0.19), "moss", segs=14, rings=10)
    cone(hc + V((0, 0.08, 0.12)), hc + V((0, 0.2, 0.3)), 0.09, "moss", verts=8)
    ell(hc + V((0, -0.1, -0.03)), (0.12, 0.09, 0.13), "deep", segs=12, rings=8)  # dark face hollow
    torus(hc + V((0, -0.105, -0.03)), 0.12, 0.028, "moss", seg=14, rot=(80, 0, 0), scale=(1, 1.15, 1))
    mirror(lambda s: ell(hc + V((0.045 * s, -0.185, 0.0)), (0.024, 0.014, 0.03), "glow", rot=(0, -15 * s, 0), segs=8, rings=6))
    # glowing tear streaks
    mirror(lambda s: tube([hc + V((0.048 * s, -0.19, -0.03)), hc + V((0.05 * s, -0.195, -0.08))], 0.007, "glow", sides=4))
    # twig crown poking through the hood
    for k, (x, dx) in enumerate(((-0.08, -0.5), (0.0, 0.0), (0.08, 0.5))):
        b = hc + V((x, 0.02, 0.15))
        tube([b, b + V((dx * 0.08, 0.02, 0.1)), b + V((dx * 0.14, 0.05, 0.16))], 0.014, "bark", sides=4, taper=lambda t: 1 - 0.6 * t)
    # weeping vines from the hood rim + mantle
    rr = random.Random(6)
    for k in range(9):
        a = math.radians(-170 + k * 42.5)
        p = V((math.sin(a) * 0.2, -0.02 - math.cos(a) * 0.17, 0.66 + rr.uniform(-0.02, 0.04)))
        if abs(math.sin(a)) < 0.35 and math.cos(a) > 0:
            continue
        L = rr.uniform(0.22, 0.4)
        out = V((math.sin(a), -math.cos(a), 0)) * 0.04
        vine = [p, p + out + V((0, 0, -L * 0.4)), p + out * 1.3 + V((0, 0, -L))]
        tube(vine, 0.01, "moss", sides=4)
        ell(vine[-1], (0.025, 0.012, 0.035), "moss", segs=6, rings=4)
        if k % 3 == 0:
            ell(vine[1], 0.016, "violet", segs=6, rings=4)
    # lantern arm (+x)
    cyl((0.16, -0.04, 0.7), (0.26, -0.18, 0.62), 0.045, "bark", r2=0.035, verts=7, shade="smooth")
    for k in range(3):
        a = math.radians(-30 + k * 30)
        cone(V((0.27, -0.2, 0.62)), V((0.27 + 0.04 * math.sin(a), -0.24, 0.6 - 0.02 * k)), 0.012, "bark", verts=4, shade="flat")
    lantern(V((0.28, -0.24, 0.61)), 1.25, "bark")
    # other arm folded in mourning
    cyl((-0.16, -0.04, 0.7), (-0.12, -0.2, 0.56), 0.045, "bark", r2=0.035, verts=7, shade="smooth")
    ell((-0.08, -0.22, 0.56), (0.05, 0.04, 0.04), "bark", segs=8, rings=6)
    ell((-0.1, -0.21, 0.5), (0.04, 0.03, 0.035), "violet", segs=8, rings=5)  # violet funeral bloom
    # moss patches + mushrooms at the base
    ell((0.12, -0.15, 0.22), (0.08, 0.04, 0.06), "moss", rot=(0, 0, 30), segs=8, rings=5)
    for x, y, h in ((-0.22, -0.2, 0.08), (-0.27, -0.12, 0.05)):
        cyl((x, y, 0), (x, y, h), 0.012, "bone", verts=5)
        ell((x, y, h), (0.035, 0.035, 0.018), "glow", segs=8, rings=4)


def build_thornback():
    mats({"bark": GLOOM["bark"], "moss": GLOOM["moss"], "deep": GLOOM["deep"], "bone": GLOOM["bone"],
          "glow": GLOOM["glow"], "stone": ("#5b6052", 0.0, 0.85)})
    # elephantine stump legs
    for x, y in ((0.36, -0.28), (-0.36, -0.28), (0.36, 0.32), (-0.36, 0.32)):
        cyl((x, y, 0.4), (x * 1.05, y, 0.06), 0.13, "bark", r2=0.14, verts=10, shade="smooth")
        lathe([(0.16, 0), (0.16, 0.05), (0.14, 0.08), (0, 0.08)], "stone", segs=10, loc=(x * 1.05, y - 0.02, 0), shade="flat")
    # shell / back mound
    sc = V((0, 0.04, 0.5))
    lathe([(0.62, -0.08), (0.64, 0.0), (0.6, 0.12), (0.5, 0.26), (0.32, 0.38), (0, 0.42)], "stone", segs=16, loc=sc,
          scale=(0.95, 1.0, 1), shade="auto", angle=35, rjitter=lambda k, i: 1.0 + 0.04 * math.sin(i * 2.7 + k))
    lathe([(0.55, 0), (0.5, 0.12), (0.32, 0.25), (0, 0.29)], "moss", segs=16, loc=sc + V((0, 0, 0.16)), scale=(0.95, 1.0, 1),
          shade="smooth", zfunc=lambda k, i: (0.03 * math.sin(i * 1.9) if k == 0 else 0))
    ell((0, 0.04, 0.4), (0.5, 0.55, 0.18), "bark", segs=16, rings=8)  # underbelly
    # boar head with tusks
    hc = V((0, -0.62, 0.52))
    ell(hc, (0.24, 0.22, 0.2), "bark", segs=14, rings=10)
    lathe([(0.15, 0), (0.13, 0.1), (0.1, 0.16)], "bark", segs=10, loc=hc + V((0, -0.12, -0.04)), axis=(0, -1, -0.2), shade="smooth")
    ell(hc + V((0, -0.29, -0.07)), (0.1, 0.03, 0.08), "stone", segs=12, rings=6)
    mirror(lambda s: ell(hc + V((0.035 * s, -0.31, -0.07)), (0.02, 0.01, 0.028), "deep", segs=6, rings=4))
    mirror(lambda s: tube([hc + V((0.09 * s, -0.24, -0.12)), hc + V((0.15 * s, -0.3, -0.06)), hc + V((0.17 * s, -0.31, 0.04)),
                           hc + V((0.14 * s, -0.28, 0.1))], 0.03, "bone", sides=6, taper=lambda t: 1 - 0.8 * t))
    mirror(lambda s: decal(angry_eye(0.07, 0.04, s), "glow", hc, (0.235, 0.215, 0.195), az=30 * s, el=18, out=0.012, inn=0.05))
    ell(hc + V((0, -0.05, 0.16)), (0.2, 0.12, 0.06), "stone", rot=(-15, 0, 0), segs=12, rings=6)  # brow plate
    mirror(lambda s: lathe([(0.05, 0), (0.03, 0.06), (0, 0.11)], "bark", segs=5, loc=hc + V((0.16 * s, 0.05, 0.12)),
                           axis=(1 * s, 0.4, 0.6), scale=(1, 0.5, 1), shade="flat"))
    # thorny forest on the back
    top = lambda x, y: sc.z + 0.16 + 0.29 * max(0.0, 1 - (x / 0.52) ** 2 - ((y - 0.04) / 0.55) ** 2) ** 0.7
    for k, (x, y, h, r) in enumerate(((0.0, 0.1, 0.55, 0.16), (0.24, 0.25, 0.38, 0.12), (-0.25, 0.22, 0.42, 0.13),
                                      (-0.15, -0.18, 0.32, 0.1), (0.2, -0.12, 0.28, 0.09))):
        pine((x, y, top(x, y) - 0.03), h, r, "bark", "deep", tiers=3, lean=(x * 0.5, y * 0.3, 1))
    rr = random.Random(12)
    for k in range(16):  # thorns
        a = rr.uniform(0, 2 * math.pi); rd = rr.uniform(0.3, 0.55)
        x, y = math.cos(a) * rd * 0.9, 0.04 + math.sin(a) * rd
        b = V((x, y, top(x, y) - 0.03))
        d = V((x, y - 0.04, 0.6)).normalized()
        cone(b, b + d * rr.uniform(0.1, 0.16), 0.03, "bone" if k % 3 == 0 else "bark", verts=5, shade="flat")
    for k, (x, y) in enumerate(((0.12, -0.3), (-0.35, 0.0), (0.38, 0.05), (0.05, 0.42))):  # glow mushrooms
        b = V((x, y, top(x, y) - 0.02))
        cyl(b, b + V((0, 0, 0.06)), 0.014, "bone", verts=5)
        ell(b + V((0, 0, 0.06)), (0.04, 0.04, 0.02), "glow", segs=8, rings=4)
    # shell rim scutes
    for k in range(12):
        a = math.radians(k * 30)
        p = sc + V((math.cos(a) * 0.6, math.sin(a) * 0.64, 0.02))
        rock(p, (0.07, 0.07, 0.05), "stone", seed=40 + k)
    # stubby tail
    cone(V((0, 0.62, 0.45)), V((0, 0.78, 0.36)), 0.06, "bark", verts=6)


def build_shrine():
    mats({"stone": ("#6d7266", 0.0, 0.85), "moss": GLOOM["moss"], "bark": GLOOM["bark"], "glow": GLOOM["glow"],
          "deep": GLOOM["deep"], "violet": GLOOM["violet"]})
    # stepped plinth
    box((0, 0.02, 0.035), (0.6, 0.5, 0.07), "stone", bevel=0.015, segs=2, rot=(0, 0, 3))
    box((0, 0.05, 0.1), (0.42, 0.34, 0.07), "stone", bevel=0.015, segs=2, rot=(0, 0, -4))
    # standing stone with glowing spiral rune
    sc = V((-0.07, 0.1, 0.33))
    rock(sc, (0.13, 0.08, 0.22), "stone", seed=5, sub=3, jitter=0.04, rot=(0, 4, 0))
    spiral = []
    for k in range(14):
        a = k * 0.62; r = 0.012 + 0.0055 * k
        spiral.append((r * math.cos(a), r * math.sin(a)))
    for o in strokes(list(zip(spiral, spiral[1:])), 0.016):
        decal(o, "glow", sc, (0.125, 0.075, 0.21), az=0, el=5, out=0.012, inn=0.05, cuts=0)
    ell(sc + V((0.01, 0.0, 0.2)), (0.11, 0.07, 0.035), "moss", segs=10, rings=6)
    # crooked bark post arching over the front with the hanging lantern
    pb = V((0.18, 0.13, 0.12))
    post = [pb, pb + V((0.01, 0.0, 0.22)), pb + V((-0.01, -0.02, 0.45)), pb + V((0.0, -0.1, 0.58)),
            pb + V((0.02, -0.2, 0.61)), pb + V((0.03, -0.28, 0.58))]
    tube(post, 0.03, "bark", sides=6, taper=lambda t: 1.0 - 0.45 * t)
    cone(pb + V((0.0, 0.0, 0.32)), pb + V((0.08, 0.02, 0.38)), 0.012, "bark", verts=4, shade="flat")
    tip = post[-1]
    cyl(tip, tip + V((0, 0, -0.06)), 0.004, "deep", verts=4)
    lantern(tip + V((0, 0, -0.06)), 1.15, "deep")
    ell(pb + V((0.0, -0.12, 0.6)), (0.05, 0.07, 0.025), "moss", rot=(10, 0, 0), segs=8, rings=5)
    tube([pb + V((0.03, -0.12, 0.59)), pb + V((0.05, -0.13, 0.48)), pb + V((0.05, -0.12, 0.38))], 0.008, "moss", sides=4)
    # moss on the steps, offerings, glow mushrooms
    ell((0.18, -0.15, 0.07), (0.1, 0.06, 0.03), "moss", segs=10, rings=5)
    ell((-0.2, 0.15, 0.14), (0.08, 0.07, 0.03), "moss", segs=10, rings=5)
    ell((-0.2, -0.12, 0.08), (0.07, 0.06, 0.025), "moss", segs=8, rings=5)
    for x, y, h, m in ((-0.22, -0.17, 0.07, "glow"), (-0.17, -0.2, 0.05, "glow"), (0.24, 0.16, 0.06, "violet")):
        cyl((x, y, 0.06), (x, y, 0.06 + h), 0.01, "stone", verts=5)
        ell((x, y, 0.06 + h), (0.03, 0.03, 0.016), m, segs=8, rings=4)
    for k, x in enumerate((-0.12, 0.06)):  # little offering stones
        rock((x, -0.12, 0.155), (0.03, 0.03, 0.022), "stone", seed=60 + k)


BUILDERS = {
    "emberling": ("cinder", build_emberling), "magmaw": ("cinder", build_magmaw), "ashhound": ("cinder", build_ashhound),
    "pyre": ("cinder", build_pyre), "hag": ("cinder", build_hag), "forge": ("cinder", build_forge),
    "wisp": ("gloom", build_wisp), "leech": ("gloom", build_leech), "stag": ("gloom", build_stag),
    "mourner": ("gloom", build_mourner), "thornback": ("gloom", build_thornback), "shrine": ("gloom", build_shrine),
}
# uniform scale (applied before grounding) to hit each card's target height
SCALE = {"magmaw": 1.23, "ashhound": 0.97, "pyre": 0.83, "hag": 0.98, "forge": 0.93, "wisp": 0.91, "leech": 1.55,
         "stag": 0.93, "thornback": 1.1}
POST = {cid: (lambda k: (lambda co: co * k))(k) for cid, k in SCALE.items()}
CAM = {"stag": {"az": 48}, "leech": {"az": 30}}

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
