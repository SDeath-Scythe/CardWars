"""Shared helpers for the Lane Rumble environment build scripts (Blender 4.2, bpy).

Conventions: Blender Z up == three.js Y up. Blender (x, y, z) == three.js (x, z_b, -y_b),
i.e. the enemy side (three.js -Z) is Blender +Y. Ground level is Blender z = -0.95.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

GROUND = -0.95


# ----------------------------------------------------------------------------- colour
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h, mul=1.0):
    h = h.lstrip('#')
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255.0) * mul for i in (0, 2, 4))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def mul3(a, k):
    return tuple(x * k for x in a)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def fbm(p, octaves=3, lac=2.1, gain=0.5):
    v, a, f = 0.0, 1.0, 1.0
    for _ in range(octaves):
        v += a * noise.noise(Vector(p) * f)
        f *= lac
        a *= gain
    return v


# ----------------------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat=None, coll=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    link(ob, coll)
    if mat:
        me.materials.append(mat)
    set_smooth(ob, smooth)
    return ob


def bm_to_obj(bm, name, mat=None, coll=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, coll)
    if mat:
        me.materials.append(mat)
    set_smooth(ob, smooth)
    return ob


def set_smooth(ob, smooth):
    n = len(ob.data.polygons)
    ob.data.polygons.foreach_set('use_smooth', [bool(smooth)] * n)


def apply_xform(ob):
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)


def join(objs, name):
    """Join a list of mesh objects (transforms baked) into one object."""
    objs = [o for o in objs if o]
    if not objs:
        return None
    bm = bmesh.new()
    mats, matmap = [], {}
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        # remap material indices
        local = []
        for m in o.data.materials:
            if m.name not in matmap:
                matmap[m.name] = len(mats)
                mats.append(m)
            local.append(matmap[m.name])
        for p in me.polygons:
            p.material_index = local[p.material_index] if local else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    coll = objs[0].users_collection[0]
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    ob = bm_to_obj(bm, name, None, coll)
    for m in mats:
        ob.data.materials.append(m)
    return ob


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def tri_count(objs=None):
    objs = objs or [o for o in bpy.data.objects if o.type == 'MESH']
    t = 0
    for o in objs:
        for p in o.data.polygons:
            t += len(p.vertices) - 2
    return t


# ----------------------------------------------------------------------------- materials
def mat_vc(name, rough=0.9, metal=0.0, double=False):
    """glTF-safe: Color Attribute -> Base Color, constant roughness / metallic."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.use_backface_culling = not double
    return m


def mat_flat(name, col, rough=0.8, metal=0.0, emit=None, strength=0.0, double=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    m.use_backface_culling = not double
    m.diffuse_color = (*col, 1)
    return m


# ----------------------------------------------------------------------------- vertex colour painting
def paint(ob, fn):
    """fn(world_pos: Vector, world_normal: Vector, poly) -> linear rgb. Per-corner colours."""
    me = ob.data
    ca = me.color_attributes.get('Col') or me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = ca
    mw = ob.matrix_world
    nm = mw.to_3x3().inverted().transposed()
    verts = me.vertices
    loops = me.loops
    data = ca.data
    for p in me.polygons:
        n = (nm @ p.normal).normalized()
        for li in p.loop_indices:
            c = fn(mw @ verts[loops[li].vertex_index].co, n, p)
            data[li].color = (c[0], c[1], c[2], 1.0)


def paint_const(ob, col):
    paint(ob, lambda p, n, f: col)


# ----------------------------------------------------------------------------- geometry primitives (bmesh)
def bm_box(bm, cx, cy, cz, sx, sy, sz, rot=None):
    """Axis box centred on (cx,cy,cz) with full sizes; optional rotation Matrix (3x3) about centre."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r['verts']
    m = Matrix.Diagonal((sx, sy, sz, 1.0))
    if rot is not None:
        m = rot.to_4x4() @ m
    m = Matrix.Translation((cx, cy, cz)) @ m
    bmesh.ops.transform(bm, matrix=m, verts=vs)
    return vs


def bm_cyl(bm, cx, cy, z0, z1, r0, r1=None, seg=8, cap=True, mat=None):
    r1 = r0 if r1 is None else r1
    res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                                radius1=r0, radius2=r1, depth=z1 - z0)
    vs = res['verts']
    M = Matrix.Translation((cx, cy, (z0 + z1) / 2))
    if mat is not None:
        M = Matrix.Translation((cx, cy, z0)) @ mat.to_4x4() @ Matrix.Translation((0, 0, (z1 - z0) / 2))
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    return vs


def bm_prism_profile(bm, pts, thick):
    """Extrude a closed 2D profile (x, z) along Y, centred on y=0. Returns new verts."""
    front = [bm.verts.new((x, -thick / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, thick / 2, z)) for x, z in pts]
    n = len(pts)
    faces = [bm.faces.new(front[::-1] if _ccw(pts) else front),
             bm.faces.new(back if _ccw(pts) else back[::-1])]
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = front[i], front[j], back[j], back[i]
        faces.append(bm.faces.new((a, b, c, d) if _ccw(pts) else (d, c, b, a)))
    return front + back, faces


def _ccw(pts):
    s = 0
    for i in range(len(pts)):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % len(pts)]
        s += (x2 - x1) * (z2 + z1)
    return s < 0


def recalc_normals(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def flame_mesh(bm, cx, cy, cz, h=0.16, r=0.05, seg=6):
    """Teardrop flame centred around (cx,cy,cz) (centre = 40% up)."""
    rings = [(0.0, 0.0), (0.12, 0.75), (0.35, 1.0), (0.62, 0.7), (0.85, 0.3)]
    base = cz - h * 0.4
    bottom = bm.verts.new((cx, cy, base))
    top = bm.verts.new((cx, cy, base + h))
    prev = None
    ringsv = []
    for t, k in rings[1:]:
        ring = [bm.verts.new((cx + math.cos(a) * r * k, cy + math.sin(a) * r * k, base + h * t))
                for a in [i * 2 * math.pi / seg for i in range(seg)]]
        ringsv.append(ring)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((bottom, ringsv[0][j], ringsv[0][i]))
        for k in range(len(ringsv) - 1):
            bm.faces.new((ringsv[k][i], ringsv[k][j], ringsv[k + 1][j], ringsv[k + 1][i]))
        bm.faces.new((ringsv[-1][i], ringsv[-1][j], top))
