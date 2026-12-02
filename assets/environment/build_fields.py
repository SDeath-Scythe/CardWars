"""Render the five lane-field textures (512x768, top-down orthographic) from small 3D dioramas.

    blender -b -P assets/environment/build_fields.py -- [--only gourd,snow] [--samples 32] [--outdir DIR]

The long side (image up, Blender +Y) runs toward the enemy. Each diorama is 2.0 x 3.0 units with a
raised realm-coloured frame; props are kept to the edges so the centre stays calm for figures.
These are render-only scenes, so full Cycles procedural shading is used.
"""
import bpy, bmesh, math, random, sys, os
import numpy as np
from mathutils import Vector, Matrix, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envlib import hexlin, lerp3, mul3, smoothstep, fbm, reset, bm_cyl, bm_box, recalc_normals  # noqa

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUTDIR = arg('--outdir', os.path.join(ROOT, 'game', 'assets', 'env'))
SAMPLES = int(arg('--samples', '32'))
ONLY = arg('--only', 'gourd,snow,fizz,grumble,empty').split(',')
W, H = 2.0, 3.0
FW = 0.13          # frame width
IX, IY = W / 2 - FW, H / 2 - FW  # inner half extents


# ----------------------------------------------------------------------------- helpers
def calm(x, y):
    """0 in the centre (where figures stand) -> 1 at the edges."""
    e = math.sqrt((x / 0.62) ** 2 + (y / 1.05) ** 2)
    return smoothstep(0.55, 1.05, e)


def mat(name, base=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, emit=None, es=0.0, vc=False, bump=None, ao=False,
        trans=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    col_out = None
    if vc:
        a = nt.nodes.new('ShaderNodeVertexColor')
        a.layer_name = 'Col'
        col_out = a.outputs['Color']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = (*base, 1)
        col_out = rgb.outputs[0]
    if ao:
        aon = nt.nodes.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.08
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 0.75
        nt.links.new(col_out, mix.inputs[6])
        nt.links.new(aon.outputs['AO'], mix.inputs[7])
        col_out = mix.outputs[2]
    nt.links.new(col_out, b.inputs['Base Color'])
    if bump:
        scale, strength = bump
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 8
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = strength
        bn.inputs['Distance'].default_value = 0.01
        nt.links.new(tex.outputs['Fac'], bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def obj_from_bm(bm, name, material, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    return ob


def terrain(name, hfun, cfun, material, nx=220, ny=330):
    xs = np.linspace(-W / 2, W / 2, nx + 1)
    ys = np.linspace(-H / 2, H / 2, ny + 1)
    verts, cols = [], []
    for y in ys:
        for x in xs:
            z = hfun(x, y)
            if abs(x) > IX - 0.004 or abs(y) > IY - 0.004:
                z = min(z, -0.03)  # keep the terrain under the frame
            verts.append((x, y, z))
            cols.append(cfun(x, y, z))
    faces = []
    n = nx + 1
    for j in range(ny):
        for i in range(nx):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    flat = [c for col in cols for c in (*col, 1.0)]
    ca.data.foreach_set('color', flat)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material)
    return ob


def ring(bm, ox, oy, ix, iy, z0, z1):
    """Rectangular ring (outer half extents ox,oy; inner ix,iy) as a closed solid."""
    def rect(hx, hy, z):
        return [bm.verts.new(v) for v in ((-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z))]
    ob_, ib_, ot_, it_ = rect(ox, oy, z0), rect(ix, iy, z0), rect(ox, oy, z1), rect(ix, iy, z1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ot_[i], ot_[j], it_[j], it_[i]))       # top
        bm.faces.new((ob_[i], ot_[i], ot_[j], ob_[j])[::-1])  # outer side
        bm.faces.new((ib_[i], ib_[j], it_[j], it_[i])[::-1])  # inner side
        bm.faces.new((ob_[i], ob_[j], ib_[j], ib_[i])[::-1])  # bottom


def frame(hexcol, style='plain'):
    col = hexlin(hexcol)
    light = lerp3(col, (1, 1, 1), 0.35)
    dark = mul3(col, 0.45)
    m_frame = mat('frame', col, rough=0.42, metal=0.35, ao=True, bump=(60, 0.15))
    m_bead = mat('bead', light, rough=0.3, metal=0.6, ao=True)
    m_groove = mat('groove', mul3(col, 0.18), rough=0.8)
    bm = bmesh.new()
    ring(bm, W / 2, H / 2, IX, IY, -0.2, 0.06)
    recalc_normals(bm)
    fo = obj_from_bm(bm, 'Frame', m_frame)
    bv = fo.modifiers.new('bev', 'BEVEL')
    bv.width = 0.02
    bv.segments = 3
    bv.limit_method = 'ANGLE'
    # dark groove + raised bead along the inner edge
    bm = bmesh.new()
    ring(bm, IX + 0.06, IY + 0.06, IX + 0.035, IY + 0.035, 0.0, 0.062)
    recalc_normals(bm)
    obj_from_bm(bm, 'Groove', m_groove)
    bm = bmesh.new()
    ring(bm, IX + 0.03, IY + 0.03, IX - 0.005, IY - 0.005, -0.1, 0.085)
    recalc_normals(bm)
    bead = obj_from_bm(bm, 'Bead', m_bead)
    bv = bead.modifiers.new('bev', 'BEVEL')
    bv.width = 0.012
    bv.segments = 3
    # corner ornaments: diamond plate + domed stud; small studs on the side midpoints
    bm = bmesh.new()
    cx, cy = W / 2 - FW / 2, H / 2 - FW / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            v = bm_cyl(bm, sx * cx, sy * cy, 0.04, 0.11, 0.115, 0.09, seg=4)
            r = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.042)
            bmesh.ops.translate(bm, verts=r['verts'], vec=(sx * cx, sy * cy, 0.115))
    for (x, y) in [(0, cy), (0, -cy), (cx, 0), (-cx, 0), (cx, cy / 2), (-cx, cy / 2), (cx, -cy / 2), (-cx, -cy / 2)]:
        v = bm_cyl(bm, x, y, 0.04, 0.085, 0.06, 0.045, seg=4)
        r = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.022)
        bmesh.ops.translate(bm, verts=r['verts'], vec=(x, y, 0.09))
    recalc_normals(bm)
    orn = obj_from_bm(bm, 'Ornaments', m_bead, smooth=True)
    bv = orn.modifiers.new('bev', 'BEVEL')
    bv.width = 0.008
    bv.limit_method = 'ANGLE'


def setup_scene(sun_col='#fff2e0', sun_str=3.2, world_col='#5a6a78', world_str=0.55, exposure=0.0,
                sun_dir=(-0.55, 0.75, 1.15), sun_angle=6.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.render.resolution_x, sc.render.resolution_y = 512, 768
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = exposure
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*hexlin(world_col), 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = world_str
    L = bpy.data.lights.new('Sun', 'SUN')
    L.energy = sun_str
    L.color = hexlin(sun_col)
    L.angle = math.radians(sun_angle)
    so = bpy.data.objects.new('Sun', L)
    so.rotation_euler = (-Vector(sun_dir)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(so)
    cd = bpy.data.cameras.new('Cam')
    cd.type = 'ORTHO'
    cd.ortho_scale = H
    cam = bpy.data.objects.new('Cam', cd)
    cam.location = (0, 0, 10)
    sc.collection.objects.link(cam)
    sc.camera = cam


def point_light(loc, col, watts, r=0.05):
    L = bpy.data.lights.new('P', 'POINT')
    L.energy = watts
    L.color = hexlin(col)
    L.shadow_soft_size = r
    o = bpy.data.objects.new('P', L)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)


def scatter(n, rng, min_calm=0.3, margin=0.04, minsep=0.0, existing=None, bias=1.0):
    pts = existing if existing is not None else []
    out = []
    tries = 0
    while len(out) < n and tries < n * 400:
        tries += 1
        x = rng.uniform(-IX + margin, IX - margin)
        y = rng.uniform(-IY + margin, IY - margin)
        c = calm(x, y)
        if c < min_calm or rng.random() > c ** bias:
            continue
        if minsep and any((x - px) ** 2 + (y - py) ** 2 < minsep ** 2 for px, py in pts + out):
            continue
        out.append((x, y))
    if existing is not None:
        existing.extend(out)
    return out


def render(name):
    sc = bpy.context.scene
    path = os.path.join(OUTDIR, 'land_%s.png' % name)
    sc.render.filepath = path
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    bpy.ops.render.render(write_still=True)
    if '--save-blend' in argv:
        os.makedirs(os.path.join(HERE, 'blend'), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'blend', 'field_%s.blend' % name))
    print('WROTE', path)


def icosphere_rock(bm, x, y, z, s, rng, sq=0.6, sub=2):
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((rng.random() * 10, rng.random() * 10, rng.random() * 10))
    for v in r['verts']:
        v.co = v.co * (1 + noise.noise(v.co * 1.5 + off) * 0.3)
        v.co.z *= sq
    bmesh.ops.transform(bm, verts=r['verts'], matrix=Matrix.Translation((x, y, z)) @
                        Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4))


# ----------------------------------------------------------------------------- GOURD: pumpkin patch
def build_gourd():
    rng = random.Random(11)
    rows = [-0.6, -0.2, 0.2, 0.6]

    def h(x, y):
        fur = 0.5 + 0.5 * math.cos((x + 0.0) / 0.4 * 2 * math.pi)  # ridge on every row centre
        z = 0.035 * fur + fbm((x * 4, y * 4, 1.0), 3) * 0.018 + noise.noise(Vector((x * 22, y * 22, 3))) * 0.004
        # calm, smoothed earth in the centre
        k = 0.35 + 0.65 * calm(x, y)
        return z * k

    soil_d, soil_l = hexlin('#24150c'), hexlin('#4a2e18')

    def c(x, y, z):
        t = smoothstep(0.0, 0.04, z) * 0.8 + fbm((x * 6, y * 6, 2.0), 2) * 0.3
        col = lerp3(soil_d, soil_l, t)
        return col
    m_soil = mat('soil', vc=True, rough=0.95, bump=(90, 0.35), ao=True)
    terrain('Soil', h, c, m_soil)
    # vines along the rows (edges denser), with curls and leaves
    m_vine = mat('vine', hexlin('#3f6e1f'), rough=0.6, ao=True)
    m_leaf = mat('leaf', hexlin('#3d7a22'), rough=0.55, ao=True, bump=(40, 0.2))
    m_leaf2 = mat('leaf2', hexlin('#5b8f2a'), rough=0.55, ao=True)
    m_pump = mat('pumpkin', hexlin('#e0781c'), rough=0.42, ao=True, bump=(30, 0.1), coat=0.3)
    m_pglow = mat('pumpkin_glow', hexlin('#e8701a'), rough=0.4, emit=hexlin('#ff6a10'), es=0.55)
    m_stem = mat('stem', hexlin('#5a4a22'), rough=0.7)
    curves = bpy.data.curves.new('vines', 'CURVE')
    curves.dimensions = '3D'
    curves.bevel_depth = 0.0085
    curves.bevel_resolution = 2
    leaves = bmesh.new()
    leaves2 = bmesh.new()
    pump_spots = []

    def add_spline(pts, depth):
        sp = curves.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q[0], q[1], q[2], 1)
            p.radius = depth

    def leaf(bmx, x, y, z, s, ang):
        n = 18
        cen = bmx.verts.new((x, y, z + 0.004))
        ring_ = []
        for i in range(n):
            a = 2 * math.pi * i / n
            r = s * (1 + 0.28 * math.cos(5 * a)) * (0.75 if abs(math.sin(a / 2)) < 0.12 else 1.0)
            lx, ly = math.cos(a) * r, math.sin(a) * r * 0.9
            rx = lx * math.cos(ang) - ly * math.sin(ang)
            ry = lx * math.sin(ang) + ly * math.cos(ang)
            ring_.append(bmx.verts.new((x + rx, y + ry, z + 0.012 + 0.25 * r)))
        for i in range(n):
            bmx.faces.new((cen, ring_[i], ring_[(i + 1) % n]))

    for row in rows:
        side = abs(row) > 0.4
        y = -IY + 0.05
        pts = []
        while y < IY - 0.05:
            x = row + 0.05 * math.sin(y * 7 + row * 3) + 0.02 * math.sin(y * 19)
            pts.append((x, y, h(x, y) + 0.008))
            # tendril curls
            if rng.random() < (0.12 if side else 0.05) and calm(x, y) > 0.2:
                cx = x + rng.choice([-1, 1]) * 0.035
                tp = []
                for k in range(18):
                    a = k * 0.55
                    r = 0.035 * (1 - k / 22)
                    tp.append((cx + math.cos(a) * r, y + math.sin(a) * r, h(cx, y) + 0.01 + k * 0.0006))
                add_spline(tp, 0.45)
            if calm(x, y) > (0.15 if side else 0.55) and rng.random() < 0.4:
                lx = x + rng.uniform(-0.07, 0.07)
                leaf(leaves if rng.random() < 0.65 else leaves2, lx, y, h(lx, y), rng.uniform(0.045, 0.075),
                     rng.uniform(0, 6.28))
            if calm(x, y) > 0.35 and rng.random() < (0.09 if side else 0.03):
                pump_spots.append((x + rng.choice([-1, 1]) * rng.uniform(0.05, 0.1), y))
            y += 0.04
        add_spline(pts, 1.0)
    vo = bpy.data.objects.new('Vines', curves)
    bpy.context.scene.collection.objects.link(vo)
    curves.materials.append(m_vine)
    obj_from_bm(leaves, 'Leaves', m_leaf, smooth=True)
    obj_from_bm(leaves2, 'Leaves2', m_leaf2, smooth=True)
    # pumpkins (ribbed), a few glowing
    bmp, bmg, bms = bmesh.new(), bmesh.new(), bmesh.new()
    spots = []
    for (x, y) in pump_spots:
        if any((x - a) ** 2 + (y - b) ** 2 < 0.15 ** 2 for a, b in spots):
            continue
        spots.append((x, y))
    glow_i = set(rng.sample(range(len(spots)), min(3, len(spots))))
    for i, (x, y) in enumerate(spots):
        s = rng.uniform(0.06, 0.11) * (1.2 if calm(x, y) > 0.8 else 1.0)
        target = bmg if i in glow_i else bmp
        r = bmesh.ops.create_uvsphere(target, u_segments=32, v_segments=16, radius=1.0)
        for v in r['verts']:
            phi = math.atan2(v.co.y, v.co.x)
            rib = 1 - 0.09 * abs(math.sin(4 * phi)) ** 0.6
            v.co.x *= rib
            v.co.y *= rib
            v.co.z *= 0.74
            rxy = math.hypot(v.co.x, v.co.y)
            if v.co.z > 0:
                v.co.z -= 0.12 * (1 - min(1, rxy)) ** 2
        z0 = h(x, y)
        bmesh.ops.transform(target, verts=r['verts'], matrix=Matrix.Translation((x, y, z0 + s * 0.6)) @
                            Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4))
        v = bm_cyl(bms, 0, 0, 0, s * 0.45, s * 0.12, s * 0.08, seg=6)
        bmesh.ops.transform(bms, verts=v, matrix=Matrix.Translation((x, y, z0 + s * 1.15)) @
                            Matrix.Rotation(rng.uniform(-0.6, 0.6), 4, 'X'))
        if i in glow_i:
            point_light((x, y, z0 + s * 2.2), '#ff8a2a', 1.6, 0.04)
    obj_from_bm(bmp, 'Pumpkins', m_pump, smooth=True)
    obj_from_bm(bmg, 'PumpkinsGlow', m_pglow, smooth=True)
    obj_from_bm(bms, 'Stems', m_stem, smooth=True)
    # tiny warm fireflies
    bmf = bmesh.new()
    for (x, y) in scatter(14, rng, 0.4):
        r = bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=0.008)
        bmesh.ops.translate(bmf, verts=r['verts'], vec=(x, y, 0.12))
    obj_from_bm(bmf, 'Fireflies', mat('firefly', hexlin('#ffd070'), emit=hexlin('#ffb040'), es=12))
    frame('#e08a2a')
    setup_scene(sun_col='#ffe6c8', sun_str=3.4, world_col='#6a5a50', world_str=0.5, exposure=0.15)
    point_light((0, 0, 0.8), '#ff9a40', 6.0, 0.3)


# ----------------------------------------------------------------------------- SNOW: frozen field
def build_snow():
    rng = random.Random(23)

    def ice_mask(x, y):
        e = math.sqrt((x / 0.5) ** 2 + (y / 0.85) ** 2) + fbm((x * 3, y * 3, 5), 2) * 0.18
        return 1 - smoothstep(0.85, 1.0, e)

    def h(x, y):
        drift = 0.05 * (0.5 + 0.5 * math.sin((x * 0.8 + y) * 5.5 + fbm((x * 2, y * 2, 1), 2) * 2.5))
        z = (drift + fbm((x * 2.5, y * 2.5, 2), 3) * 0.035 + 0.03) * (0.4 + 0.6 * calm(x, y))
        im = ice_mask(x, y)
        return z * (1 - im) + 0.004 * im

    def c(x, y, z):
        return lerp3(hexlin('#b9d4ea'), hexlin('#f2f8fc'), smoothstep(0.0, 0.07, z))
    m_snow = mat('snow', vc=True, rough=0.55, bump=(120, 0.25), ao=True)
    m_snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.15
    terrain('Snow', h, c, m_snow)
    # ice sheet with Voronoi cracks (procedural)
    m_ice = bpy.data.materials.new('ice')
    m_ice.use_nodes = True
    nt = m_ice.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.08
    b.inputs['Coat Weight'].default_value = 0.6
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 5.0
    vor.inputs['Randomness'].default_value = 0.9
    vor2 = nt.nodes.new('ShaderNodeTexVoronoi')
    vor2.feature = 'DISTANCE_TO_EDGE'
    vor2.inputs['Scale'].default_value = 13.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*hexlin('#c4ecff'), 1)
    ramp.color_ramp.elements[1].position = 0.014
    ramp.color_ramp.elements[1].color = (*hexlin('#7cc0e8'), 1)
    e = ramp.color_ramp.elements.new(0.5)
    e.color = (*hexlin('#5ea6d8'), 1)
    mn = nt.nodes.new('ShaderNodeMath')
    mn.operation = 'MINIMUM'
    nt.links.new(vor.outputs['Distance'], mn.inputs[0])
    m2 = nt.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    m2.inputs[1].default_value = 2.2
    nt.links.new(vor2.outputs['Distance'], m2.inputs[0])
    nt.links.new(m2.outputs[0], mn.inputs[1])
    nt.links.new(mn.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    glow = nt.nodes.new('ShaderNodeMath')
    glow.operation = 'LESS_THAN'
    glow.inputs[1].default_value = 0.008
    nt.links.new(mn.outputs[0], glow.inputs[0])
    b.inputs['Emission Color'].default_value = (*hexlin('#9ae4ff'), 1)
    nt.links.new(glow.outputs[0], b.inputs['Emission Strength'])
    bn = nt.nodes.new('ShaderNodeBump')
    bn.inputs['Strength'].default_value = 0.4
    bn.inputs['Distance'].default_value = 0.004
    nt.links.new(mn.outputs[0], bn.inputs['Height'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    bm = bmesh.new()
    n = 64
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1.0 + fbm((math.cos(a) * 2, math.sin(a) * 2, 5), 2) * 0.12
        vs.append(bm.verts.new((math.cos(a) * 0.5 * r * 0.97, math.sin(a) * 0.85 * r * 0.97, 0.012)))
    bm.faces.new(vs)
    obj_from_bm(bm, 'Ice', m_ice)
    # crystal clusters at the edges
    m_cr = mat('crystal', hexlin('#7cc8f2'), rough=0.06, emit=hexlin('#58b6ff'), es=1.3, coat=1.0, ao=True)
    m_cr2 = mat('crystal2', hexlin('#b8ecff'), rough=0.05, emit=hexlin('#8ad8ff'), es=0.8, coat=1.0)
    bmc, bmc2 = bmesh.new(), bmesh.new()
    clusters = [(-0.68, 1.15), (0.66, 1.2), (-0.7, -1.18), (0.7, -1.12), (0.72, 0.1), (-0.72, -0.25), (0.05, 1.28),
                (-0.1, -1.28)]
    for (cx, cy) in clusters:
        for k in range(rng.randint(4, 7)):
            tgt = bmc if rng.random() < 0.65 else bmc2
            L = rng.uniform(0.08, 0.2)
            r = rng.uniform(0.018, 0.035)
            v = bm_cyl(tgt, 0, 0, 0, L, r, r, seg=6)
            v += bm_cyl(tgt, 0, 0, L, L + r * 2.2, r, 0.0, seg=6)
            ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
            M = Matrix.Translation((cx + rng.uniform(-0.05, 0.05), cy + rng.uniform(-0.05, 0.05), h(cx, cy) - 0.01)) @ \
                Matrix.Rotation(rng.uniform(0.3, 0.9), 4, ax) @ Matrix.Rotation(rng.uniform(0, 1), 4, 'Z')
            bmesh.ops.transform(tgt, verts=v, matrix=M)
        point_light((cx, cy, 0.25), '#6cc4ff', 0.6, 0.05)
    recalc_normals(bmc)
    recalc_normals(bmc2)
    obj_from_bm(bmc, 'Crystals', m_cr)
    obj_from_bm(bmc2, 'Crystals2', m_cr2)
    # dark rocks peeking out + frozen grass
    bmr = bmesh.new()
    for (x, y) in scatter(14, rng, 0.5, minsep=0.08):
        icosphere_rock(bmr, x, y, h(x, y) - 0.005, rng.uniform(0.02, 0.05), rng)
    obj_from_bm(bmr, 'Rocks', mat('rock', hexlin('#3a4a58'), rough=0.8, ao=True), smooth=True)
    bmg = bmesh.new()
    for (x, y) in scatter(40, rng, 0.45):
        for k in range(4):
            a = rng.uniform(0, 6.28)
            v = bm_cyl(bmg, 0, 0, 0, rng.uniform(0.04, 0.08), 0.0035, 0.0005, seg=3)
            bmesh.ops.transform(bmg, verts=v, matrix=Matrix.Translation((x, y, h(x, y))) @
                                Matrix.Rotation(0.6, 4, Vector((math.cos(a), math.sin(a), 0))))
    obj_from_bm(bmg, 'FrozenGrass', mat('fgrass', hexlin('#8fa8b8'), rough=0.5))
    # sparkles
    bms = bmesh.new()
    for (x, y) in scatter(30, rng, 0.3):
        r = bmesh.ops.create_icosphere(bms, subdivisions=1, radius=0.0045)
        bmesh.ops.translate(bms, verts=r['verts'], vec=(x, y, h(x, y) + 0.004))
    obj_from_bm(bms, 'Sparkles', mat('sparkle', (1, 1, 1), emit=hexlin('#dff6ff'), es=8))
    frame('#7cc8f2')
    setup_scene(sun_col='#fff4e8', sun_str=2.4, world_col='#7aa6d0', world_str=0.55, exposure=-0.35)


# ----------------------------------------------------------------------------- FIZZ: soda swamp
def build_fizz():
    rng = random.Random(37)
    WL = 0.0  # water level

    def h(x, y):
        # banks hug the frame and bulge into the corners, open teal water in the middle
        dx = (IX - abs(x)) / IX
        dy = (IY - abs(y)) / IY
        edge = min(dx * 1.0, dy * 1.6)
        bank = smoothstep(0.32, 0.0, edge + fbm((x * 3.5, y * 3.5, 9), 3) * 0.18)
        for (cx, cy, r) in [(-0.55, 0.55, 0.22), (0.5, -0.65, 0.2)]:  # little islands
            d = math.hypot(x - cx, y - cy) / r + fbm((x * 6, y * 6, 2), 2) * 0.25
            bank = max(bank, smoothstep(1.0, 0.6, d) * 0.85)
        return -0.04 + bank * 0.1 + fbm((x * 9, y * 9, 4), 2) * 0.006

    def c(x, y, z):
        return lerp3(hexlin('#1e3d33'), hexlin('#3c6e48'), smoothstep(0.0, 0.05, z) + fbm((x * 8, y * 8, 1), 2) * 0.3)
    terrain('Bank', h, c, mat('bank', vc=True, rough=0.85, bump=(80, 0.3), ao=True))
    # soda water
    m_w = bpy.data.materials.new('soda')
    m_w.use_nodes = True
    nt = m_w.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Coat Weight'].default_value = 0.5
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 7
    tex.inputs['Detail'].default_value = 4
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*hexlin('#0f8a80'), 1)
    ramp.color_ramp.elements[1].color = (*hexlin('#46d8c0'), 1)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.7
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.35
    wav = nt.nodes.new('ShaderNodeTexWave')
    wav.wave_type = 'RINGS'
    wav.inputs['Scale'].default_value = 3.0
    wav.inputs['Distortion'].default_value = 6.0
    bn = nt.nodes.new('ShaderNodeBump')
    bn.inputs['Strength'].default_value = 0.08
    nt.links.new(wav.outputs['Fac'], bn.inputs['Height'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    bmesh.ops.scale(bm, vec=(IX + 0.01, IY + 0.01, 1), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, WL), verts=bm.verts)
    obj_from_bm(bm, 'Water', m_w)
    # bubbles (more toward edges), a few popping rings
    m_bub = mat('bubble', hexlin('#c8fff4'), rough=0.03, coat=1.0, emit=hexlin('#7affe6'), es=0.25)
    bmb = bmesh.new()
    pts = []
    for (x, y) in scatter(130, rng, 0.12, bias=0.6):
        if h(x, y) > WL - 0.004:
            continue
        r = rng.uniform(0.006, 0.026) * (0.6 + 0.6 * calm(x, y))
        s = bmesh.ops.create_uvsphere(bmb, u_segments=12, v_segments=6, radius=r)
        bmesh.ops.translate(bmb, verts=s['verts'], vec=(x, y, WL + r * 0.25))
        if rng.random() < 0.35:  # clustered children
            for k in range(rng.randint(2, 4)):
                rr = r * rng.uniform(0.35, 0.7)
                a = rng.uniform(0, 6.28)
                s = bmesh.ops.create_uvsphere(bmb, u_segments=10, v_segments=5, radius=rr)
                bmesh.ops.translate(bmb, verts=s['verts'], vec=(x + math.cos(a) * (r + rr), y + math.sin(a) * (r + rr), WL + rr * 0.2))
    obj_from_bm(bmb, 'Bubbles', m_bub, smooth=True)
    bmr = bmesh.new()
    for (x, y) in scatter(9, rng, 0.25):
        if h(x, y) > WL - 0.01:
            continue
        t = bmesh.ops.create_circle(bmr, cap_ends=False, segments=24, radius=rng.uniform(0.03, 0.06))
        bmesh.ops.translate(bmr, verts=t['verts'], vec=(x, y, WL + 0.001))
    ro = obj_from_bm(bmr, 'Rings', mat('ring', hexlin('#d8fff6'), emit=hexlin('#b0fff0'), es=1.2))
    sk = ro.modifiers.new('w', 'WIREFRAME')
    sk.thickness = 0.004
    # lily pads with a couple of flowers
    m_pad = mat('pad', hexlin('#3f8f3a'), rough=0.4, ao=True, bump=(50, 0.2), coat=0.4)
    m_pad2 = mat('pad2', hexlin('#5fa83e'), rough=0.4, ao=True, coat=0.4)
    m_flower = mat('flower', hexlin('#ff8fc8'), rough=0.5, emit=hexlin('#ff6ab8'), es=0.4)
    bmp, bmp2, bmf = bmesh.new(), bmesh.new(), bmesh.new()
    pads = []
    for (x, y) in scatter(9, rng, 0.35, minsep=0.17):
        if h(x, y) > WL - 0.006:
            continue
        r = rng.uniform(0.06, 0.1)
        tgt = bmp if rng.random() < 0.6 else bmp2
        notch = rng.uniform(0, 6.28)
        cen = tgt.verts.new((x, y, WL + 0.004))
        ringv = []
        for i in range(29):
            a = notch + 0.35 + (2 * math.pi - 0.5) * i / 28
            ringv.append(tgt.verts.new((x + math.cos(a) * r, y + math.sin(a) * r, WL + 0.003)))
        for i in range(28):
            tgt.faces.new((cen, ringv[i], ringv[i + 1]))
        pads.append((x, y, r))
    for (x, y, r) in pads[:2]:
        for k in range(8):
            a = k * math.pi / 4
            v = bm_cyl(bmf, 0, 0, 0, 0.03, 0.012, 0.002, seg=4)
            bmesh.ops.transform(bmf, verts=v, matrix=Matrix.Translation((x, y, WL + 0.01)) @
                                Matrix.Rotation(1.1, 4, Vector((math.cos(a), math.sin(a), 0))))
        point_light((x, y, 0.12), '#ff8fd0', 0.25, 0.02)
    obj_from_bm(bmp, 'Pads', m_pad, smooth=True)
    obj_from_bm(bmp2, 'Pads2', m_pad2, smooth=True)
    obj_from_bm(bmf, 'Flowers', m_flower)
    # reeds and cattails on the banks
    m_reed = mat('reed', hexlin('#5d8a3a'), rough=0.6, ao=True)
    m_cat = mat('cattail', hexlin('#5a3420'), rough=0.8)
    bmr, bmc = bmesh.new(), bmesh.new()
    for (x, y) in scatter(70, rng, 0.6, bias=2.0):
        z = h(x, y)
        if z < WL - 0.01:
            continue
        L = rng.uniform(0.12, 0.28)
        # lean away from the centre so the stalks read top-down
        ax = Vector((-y, x, 0)).normalized()
        tilt = Matrix.Rotation(rng.uniform(0.5, 1.0), 4, ax if rng.random() < 0.8 else -ax)
        v = bm_cyl(bmr, 0, 0, 0, L, 0.006, 0.003, seg=5)
        bmesh.ops.transform(bmr, verts=v, matrix=Matrix.Translation((x, y, z)) @ tilt)
        if rng.random() < 0.4:
            v = bm_cyl(bmc, 0, 0, L * 0.68, L * 0.9, 0.012, 0.012, seg=6)
            bmesh.ops.transform(bmc, verts=v, matrix=Matrix.Translation((x, y, z)) @ tilt)
    obj_from_bm(bmr, 'Reeds', m_reed, smooth=True)
    obj_from_bm(bmc, 'Cattails', m_cat, smooth=True)
    # glowing foam along the shoreline
    m_foam = mat('foam', hexlin('#dafff6'), rough=0.3, emit=hexlin('#7dffe2'), es=2.2)
    bmf = bmesh.new()
    k = 0
    for j in range(3000):
        x = rng.uniform(-IX, IX)
        y = rng.uniform(-IY, IY)
        z = h(x, y)
        if abs(z - WL) < 0.006:
            r = rng.uniform(0.005, 0.014)
            s = bmesh.ops.create_uvsphere(bmf, u_segments=8, v_segments=4, radius=r)
            bmesh.ops.transform(bmf, verts=s['verts'], matrix=Matrix.Translation((x, y, WL + 0.002)) @ Matrix.Diagonal((1, 1, 0.5, 1)))
            k += 1
    obj_from_bm(bmf, 'Foam', m_foam, smooth=True)
    frame('#3fd0b8')
    setup_scene(sun_col='#f2fff8', sun_str=2.8, world_col='#4f8a88', world_str=0.6, exposure=0.1)


# ----------------------------------------------------------------------------- GRUMBLE: sandstone desert
def build_grumble():
    rng = random.Random(53)

    def h(x, y):
        u = x * 0.55 + y * 0.85 + fbm((x * 1.6, y * 1.6, 3), 2) * 0.35
        crest = (0.5 + 0.5 * math.sin(u * 7.0)) ** 2.2
        z = 0.06 * crest + fbm((x * 3, y * 3, 6), 3) * 0.02 + 0.02
        z += 0.0025 * math.sin((x * 0.9 + y * 0.45) * 160 + fbm((x * 6, y * 6, 1), 2) * 4)  # wind ripples
        return z * (0.45 + 0.55 * calm(x, y))

    def c(x, y, z):
        return lerp3(hexlin('#a87c48'), hexlin('#e2c08a'), smoothstep(0.005, 0.06, z) + fbm((x * 5, y * 5, 2), 2) * 0.25)
    terrain('Sand', h, c, mat('sand', vc=True, rough=0.9, bump=(160, 0.15), ao=True), nx=260, ny=390)
    # cracked sandstone slabs in two clusters (edges)
    m_slab = mat('slab', vc=True, rough=0.85, bump=(70, 0.35), ao=True)
    bm = bmesh.new()
    cols = bm.verts.layers.float_color.new('Col') if False else None
    slabs = []
    for (cx, cy, rad, n) in [(-0.5, -0.95, 0.38, 9), (0.52, 0.95, 0.36, 8), (0.62, -0.25, 0.18, 3), (-0.62, 0.35, 0.18, 3)]:
        seeds = []
        for i in range(n * 6):
            a = rng.uniform(0, 6.28)
            r = rad * math.sqrt(rng.random())
            p = (cx + math.cos(a) * r, cy + math.sin(a) * r)
            if abs(p[0]) > IX - 0.06 or abs(p[1]) > IY - 0.06:
                continue
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 0.11 ** 2 for q in seeds):
                seeds.append(p)
            if len(seeds) >= n:
                break
        for (sx, sy) in seeds:
            nv = rng.randint(5, 7)
            sr = rng.uniform(0.07, 0.1)
            a0 = rng.uniform(0, 6.28)
            z0 = h(sx, sy) + rng.uniform(-0.005, 0.015)
            top, bot = [], []
            tilt = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1)).normalized()
            for i in range(nv):
                a = a0 + 2 * math.pi * i / nv + rng.uniform(-0.2, 0.2)
                rr = sr * rng.uniform(0.75, 1.1)
                px, py = math.cos(a) * rr, math.sin(a) * rr
                dz = -(tilt.x * px + tilt.y * py)
                top.append(bm.verts.new((sx + px, sy + py, z0 + 0.03 + dz)))
                bot.append(bm.verts.new((sx + px * 1.05, sy + py * 1.05, z0 - 0.03)))
            bm.faces.new(top)
            for i in range(nv):
                j = (i + 1) % nv
                bm.faces.new((bot[i], bot[j], top[j], top[i]))
    recalc_normals(bm)
    so = obj_from_bm(bm, 'Slabs', m_slab)
    bv = so.modifiers.new('b', 'BEVEL')
    bv.width = 0.008
    bv.segments = 2
    me = so.data
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for v, d in zip(me.vertices, ca.data):
        t = noise.noise(v.co * 9) * 0.5 + 0.5
        d.color = (*lerp3(hexlin('#9a6e40'), hexlin('#d8b07a'), t * 0.8 + smoothstep(-0.01, 0.05, v.co.z) * 0.3), 1)
    # pebbles
    bmp = bmesh.new()
    for (x, y) in scatter(70, rng, 0.35, bias=1.5):
        icosphere_rock(bmp, x, y, h(x, y), rng.uniform(0.008, 0.028), rng, sq=0.55, sub=1)
    po = obj_from_bm(bmp, 'Pebbles', mat('pebble', vc=True, rough=0.7, ao=True), smooth=True)
    me = po.data
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    pal = [hexlin(c) for c in ('#7a5a3a', '#a08060', '#5a4a3e', '#b0703e', '#8a8070')]
    for v, d in zip(me.vertices, ca.data):
        k = int((noise.noise(v.co * 6.0) * 0.5 + 0.5) * 4.99)
        d.color = (*pal[max(0, min(4, k))], 1)
    # a sun-bleached skull & bones half buried in a corner + a little cactus
    bmb = bmesh.new()
    r = bmesh.ops.create_uvsphere(bmb, u_segments=16, v_segments=8, radius=0.05)
    bmesh.ops.transform(bmb, verts=r['verts'], matrix=Matrix.Translation((0.6, -1.15, h(0.6, -1.15) + 0.02)) @ Matrix.Diagonal((1, 1.25, 0.8, 1)))
    for (x, y, a) in [(0.5, -1.05, 0.6), (0.68, -0.98, -0.4)]:
        v = bm_cyl(bmb, 0, 0, -0.06, 0.06, 0.008, 0.008, seg=6, mat=Matrix.Rotation(math.pi / 2, 3, 'X'))
        bmesh.ops.transform(bmb, verts=v, matrix=Matrix.Translation((x, y, h(x, y) + 0.008)) @ Matrix.Rotation(a, 4, 'Z'))
    obj_from_bm(bmb, 'Bones', mat('bone', hexlin('#efe6cf'), rough=0.5, ao=True), smooth=True)
    bmc = bmesh.new()
    cx, cy = -0.65, 1.15
    z = h(cx, cy)
    bm_cyl(bmc, cx, cy, z, z + 0.12, 0.03, 0.026, seg=10)
    r = bmesh.ops.create_uvsphere(bmc, u_segments=10, v_segments=6, radius=0.026)
    bmesh.ops.translate(bmc, verts=r['verts'], vec=(cx, cy, z + 0.12))
    for s in (-1, 1):
        v = bm_cyl(bmc, 0, 0, 0, 0.06, 0.017, 0.015, seg=8)
        bmesh.ops.transform(bmc, verts=v, matrix=Matrix.Translation((cx + s * 0.03, cy, z + 0.05)) @ Matrix.Rotation(s * 1.0, 4, 'Y'))
    obj_from_bm(bmc, 'Cactus', mat('cactus', hexlin('#4f7a3a'), rough=0.6, ao=True, bump=(200, 0.3)), smooth=True)
    frame('#d2b07a')
    setup_scene(sun_col='#ffe8c4', sun_str=3.2, world_col='#8a7a66', world_str=0.5, exposure=-0.1,
                sun_dir=(-0.7, 0.6, 0.9))


# ----------------------------------------------------------------------------- EMPTY: carved rune slab
def hex_rune_image(res_x=1024, res_y=1536):
    xs = (np.arange(res_x) + 0.5) / res_x * W - W / 2
    ys = (np.arange(res_y) + 0.5) / res_y * H - H / 2
    X, Y = np.meshgrid(xs, ys)
    size = 0.17
    q = (math.sqrt(3) / 3 * X - Y / 3) / size
    r = (2 / 3 * Y) / size
    s = -q - r
    rq, rr, rs = np.round(q), np.round(r), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr - r), np.abs(rs - s)
    m1 = (dq > dr) & (dq > ds)
    m2 = (~m1) & (dr > ds)
    rq = np.where(m1, -rr - rs, rq)
    rr = np.where(m2, -rq - rs, rr)
    cx = size * (math.sqrt(3) * rq + math.sqrt(3) / 2 * rr)
    cy = size * (1.5 * rr)
    px, py = X - cx, Y - cy
    inr = size * math.sqrt(3) / 2
    d = np.maximum.reduce([np.abs(px * math.cos(a) + py * math.sin(a)) for a in (0, math.pi / 3, 2 * math.pi / 3)])
    edge = inr - d  # distance to the hex edge
    groove = np.clip(1 - edge / 0.012, 0, 1)
    # central rune circle
    R = np.sqrt((X / 1.0) ** 2 + (Y / 1.0) ** 2)
    rings = np.clip(1 - np.abs(R - 0.5) / 0.01, 0, 1) + np.clip(1 - np.abs(R - 0.38) / 0.006, 0, 1)
    rune = np.zeros_like(X)
    rng = random.Random(4)

    def seg(ax, ay, bx, by, wdt=0.008):
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
        dd = np.hypot(X - ax - t * vx, Y - ay - t * vy)
        return np.clip(1 - dd / wdt, 0, 1)
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.3
        gx, gy = math.cos(a) * 0.44, math.sin(a) * 0.44
        tang = (-math.sin(a), math.cos(a))
        nrm = (math.cos(a), math.sin(a))
        pts = [(-0.025, -0.03), (0.025, -0.03), (-0.025, 0.03), (0.025, 0.03), (0, 0), (0, -0.035), (0, 0.035)]
        for _ in range(3):
            p0, p1 = rng.sample(pts, 2)
            ax_ = gx + tang[0] * p0[0] + nrm[0] * p0[1]
            ay_ = gy + tang[1] * p0[0] + nrm[1] * p0[1]
            bx_ = gx + tang[0] * p1[0] + nrm[0] * p1[1]
            by_ = gy + tang[1] * p1[0] + nrm[1] * p1[1]
            rune = np.maximum(rune, seg(ax_, ay_, bx_, by_, 0.006))
    rune = np.maximum(rune, np.clip(rings, 0, 1))
    # hexes fade toward the centre (inside the rune circle the slab is smooth)
    fade = np.clip((R - 0.55) / 0.25, 0, 1)
    height = 1 - np.maximum(groove * (0.35 + 0.65 * fade), rune)
    return height.astype(np.float32), rune.astype(np.float32)


def np_image(name, arr):
    hgt, wid = arr.shape
    img = bpy.data.images.new(name, wid, hgt, float_buffer=True, is_data=True)
    rgba = np.zeros((hgt, wid, 4), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = arr
    rgba[..., 3] = 1
    img.colorspace_settings.name = 'Non-Color'
    img.pixels[:] = rgba.ravel().tolist()
    img.update()
    img.pack()
    return img


def build_empty():
    rng = random.Random(71)
    hm, rm = hex_rune_image()
    img_h = np_image('hexheight', hm)
    img_r = np_image('runemask', rm)

    def h(x, y):
        return fbm((x * 2, y * 2, 3), 3) * 0.012 + 0.01

    def c(x, y, z):
        base = lerp3(hexlin('#22343b'), hexlin('#34505a'), 0.5 + fbm((x * 3.5, y * 3.5, 8), 3) * 0.9)
        return lerp3(base, hexlin('#2c3d2c'), smoothstep(0.3, 0.7, noise.noise(Vector((x * 6, y * 6, 2)))) * 0.35)
    m = bpy.data.materials.new('slate')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.75
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')  # object coords -> 0..1 uv
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    mp.inputs['Scale'].default_value = (1 / W, 1 / H, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    th = nt.nodes.new('ShaderNodeTexImage')
    th.image = img_h
    th.extension = 'EXTEND'
    tr = nt.nodes.new('ShaderNodeTexImage')
    tr.image = img_r
    tr.extension = 'EXTEND'
    nt.links.new(mp.outputs['Vector'], th.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], tr.inputs['Vector'])
    # darken grooves
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    gm = nt.nodes.new('ShaderNodeMapRange')
    gm.inputs['From Min'].default_value = 0.0
    gm.inputs['From Max'].default_value = 1.0
    gm.inputs['To Min'].default_value = 0.35
    gm.inputs['To Max'].default_value = 1.0
    nt.links.new(th.outputs['Color'], gm.inputs['Value'])
    nt.links.new(ca.outputs['Color'], mix.inputs[6])
    nt.links.new(gm.outputs['Result'], mix.inputs[7])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.06
    mix2 = nt.nodes.new('ShaderNodeMix')
    mix2.data_type = 'RGBA'
    mix2.blend_type = 'MULTIPLY'
    mix2.inputs['Factor'].default_value = 0.7
    nt.links.new(mix.outputs[2], mix2.inputs[6])
    nt.links.new(ao.outputs['AO'], mix2.inputs[7])
    nt.links.new(mix2.outputs[2], b.inputs['Base Color'])
    # faint teal glow in the runes
    b.inputs['Emission Color'].default_value = (*hexlin('#5fd8e8'), 1)
    em = nt.nodes.new('ShaderNodeMath')
    em.operation = 'MULTIPLY'
    em.inputs[1].default_value = 0.9
    nt.links.new(tr.outputs['Color'], em.inputs[0])
    nt.links.new(em.outputs[0], b.inputs['Emission Strength'])
    bn = nt.nodes.new('ShaderNodeBump')
    bn.inputs['Strength'].default_value = 0.9
    bn.inputs['Distance'].default_value = 0.012
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 70
    nz.inputs['Detail'].default_value = 8
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = 0.12
    nt.links.new(nz.outputs['Fac'], add.inputs[0])
    nt.links.new(th.outputs['Color'], add.inputs[2])
    nt.links.new(add.outputs[0], bn.inputs['Height'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    terrain('Slab', h, c, m, nx=160, ny=240)
    # a couple of cracks + moss tufts at the edges
    bmm = bmesh.new()
    for (x, y) in scatter(26, rng, 0.75, bias=2.0):
        icosphere_rock(bmm, x, y, h(x, y), rng.uniform(0.012, 0.03), rng, sq=0.35, sub=1)
    obj_from_bm(bmm, 'Moss', mat('moss', hexlin('#3a5a32'), rough=0.9, bump=(300, 0.6)), smooth=True)
    frame('#4a7d8c')
    setup_scene(sun_col='#e8f2ff', sun_str=2.6, world_col='#506a78', world_str=0.5, exposure=-0.05)


BUILDERS = {'gourd': build_gourd, 'snow': build_snow, 'fizz': build_fizz, 'grumble': build_grumble, 'empty': build_empty}
os.makedirs(OUTDIR, exist_ok=True)
for name in ONLY:
    reset()
    BUILDERS[name]()
    render(name)
