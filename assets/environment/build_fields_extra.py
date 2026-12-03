"""Two extra lane-field textures (512x768 top-down), same diorama recipe as build_fields.py.

    blender -b -P assets/environment/build_fields_extra.py -- [--only cinder,gloom] [--samples 32] [--outdir DIR]

Writes game/assets/env/land_cinder.png and land_gloom.png. build_fields.py is left untouched: its helper part
(everything before its BUILDERS table / render loop) is executed here, so frame, terrain, camera, lighting
and render settings are identical to the existing five fields.
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, 'build_fields.py')
_src = open(_BASE).read()
_cut = _src.index('\nBUILDERS = {')
exec(compile(_src[:_cut], _BASE, 'exec'), globals())

ONLY = arg('--only', 'cinder,gloom').split(',')


def calm_attr(ob):
    """store calm(x, y) as a point colour attribute 'Calm' (shader uses it to quiet the centre)"""
    me = ob.data
    ca = me.color_attributes.new('Calm', 'FLOAT_COLOR', 'POINT')
    flat = []
    for v in me.vertices:
        c = calm(v.co.x, v.co.y)
        flat += [c, c, c, 1.0]
    ca.data.foreach_set('color', flat)


# ----------------------------------------------------------------------------- CINDER: cracked basalt + lava veins
def build_cinder():
    rng = random.Random(91)

    def h(x, y):
        z = 0.02 + fbm((x * 2.2, y * 2.2, 4), 3) * 0.025 + noise.noise(Vector((x * 14, y * 14, 2))) * 0.004
        return z * (0.4 + 0.6 * calm(x, y))

    def c(x, y, z):
        base = lerp3(hexlin('#151112'), hexlin('#2c2427'), 0.5 + fbm((x * 5, y * 5, 7), 3) * 0.9)
        ash = smoothstep(0.1, 0.45, fbm((x * 2.6, y * 2.6, 13), 3) + 0.25 * calm(x, y) - 0.1)
        return lerp3(base, hexlin('#5e5656'), ash * 0.55)

    m = bpy.data.materials.new('basalt')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.8
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    cal = nt.nodes.new('ShaderNodeVertexColor'); cal.layer_name = 'Calm'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    warp = nt.nodes.new('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = 3.0; warp.inputs['Detail'].default_value = 3
    wmix = nt.nodes.new('ShaderNodeMix'); wmix.data_type = 'VECTOR'; wmix.inputs['Factor'].default_value = 0.08
    nt.links.new(tc.outputs['Object'], wmix.inputs[4]); nt.links.new(warp.outputs['Color'], wmix.inputs[5])
    nt.links.new(tc.outputs['Object'], warp.inputs['Vector'])
    v1 = nt.nodes.new('ShaderNodeTexVoronoi'); v1.feature = 'DISTANCE_TO_EDGE'; v1.inputs['Scale'].default_value = 3.4
    v2 = nt.nodes.new('ShaderNodeTexVoronoi'); v2.feature = 'DISTANCE_TO_EDGE'; v2.inputs['Scale'].default_value = 9.0
    nt.links.new(wmix.outputs[1], v1.inputs['Vector']); nt.links.new(wmix.outputs[1], v2.inputs['Vector'])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 2.6
    nt.links.new(v2.outputs['Distance'], m2.inputs[0])
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'
    nt.links.new(v1.outputs['Distance'], mn.inputs[0]); nt.links.new(m2.outputs[0], mn.inputs[1])
    crack = nt.nodes.new('ShaderNodeMapRange')  # 1 in the crack, 0 on the plate
    crack.inputs['From Min'].default_value = 0.0; crack.inputs['From Max'].default_value = 0.018
    crack.inputs['To Min'].default_value = 1.0; crack.inputs['To Max'].default_value = 0.0
    crack.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(mn.outputs[0], crack.inputs['Value'])
    big = nt.nodes.new('ShaderNodeMapRange')  # only the large plate seams glow
    big.inputs['From Min'].default_value = 0.0; big.inputs['From Max'].default_value = 0.022
    big.inputs['To Min'].default_value = 1.0; big.inputs['To Max'].default_value = 0.0
    big.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(v1.outputs['Distance'], big.inputs['Value'])
    # base colour: dark plates, deep red in the cracks; AO darkening
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    nt.links.new(crack.outputs['Result'], mixc.inputs['Factor'])
    nt.links.new(vc.outputs['Color'], mixc.inputs[6]); mixc.inputs[7].default_value = (*hexlin('#3a0c06'), 1)
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.08
    mixa = nt.nodes.new('ShaderNodeMix'); mixa.data_type = 'RGBA'; mixa.blend_type = 'MULTIPLY'; mixa.inputs['Factor'].default_value = 0.6
    nt.links.new(mixc.outputs[2], mixa.inputs[6]); nt.links.new(ao.outputs['AO'], mixa.inputs[7])
    nt.links.new(mixa.outputs[2], b.inputs['Base Color'])
    # emission: lava veins, brighter toward the edges (calm centre)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*hexlin('#c02008'), 1)
    ramp.color_ramp.elements[1].color = (*hexlin('#ffb040'), 1)
    nt.links.new(big.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    cm = nt.nodes.new('ShaderNodeMapRange')
    cm.inputs['To Min'].default_value = 0.25; cm.inputs['To Max'].default_value = 2.2
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(cal.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs[0], cm.inputs['Value'])
    es = nt.nodes.new('ShaderNodeMath'); es.operation = 'MULTIPLY'
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
    nt.links.new(big.outputs['Result'], pw.inputs[0])
    nt.links.new(pw.outputs[0], es.inputs[0]); nt.links.new(cm.outputs['Result'], es.inputs[1])
    nt.links.new(es.outputs[0], b.inputs['Emission Strength'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.6; bn.inputs['Distance'].default_value = 0.01
    bn.invert = True
    nt.links.new(crack.outputs['Result'], bn.inputs['Height'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 8
    bn2 = nt.nodes.new('ShaderNodeBump'); bn2.inputs['Strength'].default_value = 0.25; bn2.inputs['Distance'].default_value = 0.004
    nt.links.new(nz.outputs['Fac'], bn2.inputs['Height']); nt.links.new(bn2.outputs['Normal'], bn.inputs['Normal'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    ground = terrain('Basalt', h, c, m)
    calm_attr(ground)
    # basalt hex-column outcrops at the edges
    m_col = mat('column', hexlin('#3a3034'), rough=0.7, ao=True, bump=(80, 0.3))
    m_top = mat('coltop', hexlin('#6a5c5c'), rough=0.6, ao=True, bump=(120, 0.2))
    bmc, bmt = bmesh.new(), bmesh.new()
    for (cx, cy, n) in [(-0.62, 1.1, 7), (0.6, -1.12, 8), (0.66, 0.55, 4), (-0.66, -0.5, 4), (-0.15, 1.3, 3), (0.2, -1.32, 3)]:
        pts = []
        for k in range(n * 8):
            px, py = cx + rng.uniform(-0.18, 0.18), cy + rng.uniform(-0.16, 0.16)
            if abs(px) > IX - 0.05 or abs(py) > IY - 0.05:
                continue
            if all((px - a) ** 2 + (py - b_) ** 2 > 0.085 ** 2 for a, b_ in pts):
                pts.append((px, py))
            if len(pts) >= n:
                break
        for (px, py) in pts:
            top = h(px, py) + rng.uniform(0.04, 0.14) * (0.5 + 0.5 * calm(px, py))
            r = rng.uniform(0.04, 0.05)
            bm_cyl(bmc, px, py, h(px, py) - 0.03, top, r, r, seg=6)
            bm_cyl(bmt, px, py, top, top + 0.006, r * 0.97, r * 0.8, seg=6)
    recalc_normals(bmc); recalc_normals(bmt)
    obj_from_bm(bmc, 'Columns', m_col)
    obj_from_bm(bmt, 'ColTops', m_top)
    # small lava pools near the edges
    m_lava = mat('lava', hexlin('#ff6a18'), rough=0.3, emit=hexlin('#ff4a08'), es=1.4)
    bml = bmesh.new()
    for (cx, cy, r) in [(0.62, 1.15, 0.11), (-0.6, -1.12, 0.12), (-0.68, 0.25, 0.07)]:
        vs = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            rr = r * (1 + fbm((math.cos(a) * 2 + cx * 5, math.sin(a) * 2, 3), 2) * 0.35)
            vs.append(bml.verts.new((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 1.2, h(cx, cy) + 0.004)))
        bml.faces.new(vs)
        point_light((cx, cy, 0.18), '#ff6a20', 1.0, 0.06)
    obj_from_bm(bml, 'LavaPools', m_lava)
    # obsidian shards
    m_obs = mat('obsidian', hexlin('#14101a'), rough=0.12, coat=1.0)
    bmo = bmesh.new()
    for (x, y) in scatter(16, rng, 0.55, minsep=0.1):
        L = rng.uniform(0.04, 0.09)
        v = bm_cyl(bmo, 0, 0, 0, L, rng.uniform(0.012, 0.02), 0.0, seg=4)
        ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
        bmesh.ops.transform(bmo, verts=v, matrix=Matrix.Translation((x, y, h(x, y) - 0.005)) @ Matrix.Rotation(rng.uniform(0.2, 0.8), 4, ax))
    recalc_normals(bmo)
    obj_from_bm(bmo, 'Obsidian', m_obs)
    # ash pebbles + embers
    bmp = bmesh.new()
    for (x, y) in scatter(60, rng, 0.35, bias=1.4):
        icosphere_rock(bmp, x, y, h(x, y), rng.uniform(0.007, 0.022), rng, sq=0.5, sub=1)
    obj_from_bm(bmp, 'Ash', mat('ash', hexlin('#5a5252'), rough=0.95, ao=True), smooth=True)
    bme = bmesh.new()
    for (x, y) in scatter(26, rng, 0.35):
        r = bmesh.ops.create_icosphere(bme, subdivisions=1, radius=rng.uniform(0.004, 0.008))
        bmesh.ops.translate(bme, verts=r['verts'], vec=(x, y, h(x, y) + rng.uniform(0.02, 0.15)))
    obj_from_bm(bme, 'Embers', mat('ember', hexlin('#ffb060'), emit=hexlin('#ff7020'), es=14))
    frame('#ff5a2a')
    setup_scene(sun_col='#ffd8c4', sun_str=2.6, world_col='#5a3a34', world_str=0.5, exposure=0.1)


# ----------------------------------------------------------------------------- GLOOM: mossy forest floor
def build_gloom():
    rng = random.Random(77)

    def h(x, y):
        z = 0.025 + fbm((x * 3, y * 3, 2), 3) * 0.03 + noise.noise(Vector((x * 18, y * 18, 5))) * 0.005
        return z * (0.45 + 0.55 * calm(x, y))

    moss_d, moss_l, soil = hexlin('#16301a'), hexlin('#355e26'), hexlin('#2a2016')

    def c(x, y, z):
        mo = lerp3(moss_d, moss_l, smoothstep(0.0, 0.05, z) * 0.6 + fbm((x * 7, y * 7, 1), 2) * 0.5)
        dirt = smoothstep(0.05, 0.35, fbm((x * 2.3, y * 2.3, 9), 3) - 0.25 * calm(x, y) + 0.1)
        return lerp3(mo, soil, dirt * 0.7)
    terrain('Floor', h, c, mat('floor', vc=True, rough=0.9, bump=(110, 0.35), ao=True))
    # roots snaking in from the frame
    m_root = mat('root', hexlin('#6e5642'), rough=0.75, ao=True, bump=(60, 0.4))
    curves = bpy.data.curves.new('roots', 'CURVE')
    curves.dimensions = '3D'
    curves.bevel_depth = 0.03
    curves.bevel_resolution = 3
    starts = [(-IX, 0.9, 1, -0.3), (-IX, -0.7, 1, 0.25), (IX, 0.3, -1, 0.2), (IX, -1.0, -1, -0.15), (0.3, IY, -0.2, -1),
              (-0.4, -IY, 0.3, 1), (IX, 1.15, -1, -0.5)]
    for (sx, sy, dx, dy) in starts:
        for br in range(2):
            pts = []
            x, y = sx, sy
            d = Vector((dx, dy)).normalized()
            d.rotate(Matrix.Rotation(rng.uniform(-0.4, 0.4) + br * 0.6 * rng.choice((-1, 1)), 2))
            L = rng.uniform(0.35, 0.65) * (1.0 if br == 0 else 0.6)
            n = 14
            for k in range(n):
                t = k / (n - 1)
                d.rotate(Matrix.Rotation(rng.uniform(-0.35, 0.35), 2))
                x += d.x * L / n; y += d.y * L / n
                if calm(x, y) < 0.3:
                    break
                dip = 0.012 * math.sin(k * 1.3 + br) - 0.006 * t
                pts.append((x, y, h(x, y) + dip, 1.0 - 0.8 * t))
            if len(pts) < 3:
                continue
            sp = curves.splines.new('NURBS')
            sp.points.add(len(pts) - 1)
            for p, q in zip(sp.points, pts):
                p.co = (q[0], q[1], q[2], 1); p.radius = q[3] * (1.0 if br == 0 else 0.65)
            sp.use_endpoint_u = True
            sp.order_u = 3
    ro = bpy.data.objects.new('Roots', curves)
    bpy.context.scene.collection.objects.link(ro)
    curves.materials.append(m_root)
    # fallen log in one corner with a moss cap
    bml, bmm = bmesh.new(), bmesh.new()
    rot = Matrix.Rotation(math.pi / 2, 3, 'Y') @ Matrix.Rotation(0.0, 3, 'Z')
    v = bm_cyl(bml, 0, 0, -0.32, 0.32, 0.07, 0.065, seg=12, mat=None)
    bmesh.ops.transform(bml, verts=v, matrix=Matrix.Translation((-0.42, -1.2, 0.05)) @ Matrix.Rotation(0.25, 4, 'Z') @
                        Matrix.Rotation(math.pi / 2, 4, 'Y'))
    r = bmesh.ops.create_uvsphere(bmm, u_segments=16, v_segments=8, radius=1.0)
    bmesh.ops.transform(bmm, verts=r['verts'], matrix=Matrix.Translation((-0.42, -1.2, 0.105)) @ Matrix.Rotation(0.25, 4, 'Z') @
                        Matrix.Diagonal((0.24, 0.05, 0.025, 1)))
    recalc_normals(bml)
    obj_from_bm(bml, 'Log', mat('log', hexlin('#3c2e22'), rough=0.8, ao=True, bump=(40, 0.6)), smooth=True)
    m_moss = mat('moss', hexlin('#4f8a2a'), rough=0.9, ao=True, bump=(300, 0.6))
    obj_from_bm(bmm, 'LogMoss', m_moss, smooth=True)
    # moss clumps
    bmc = bmesh.new()
    for (x, y) in scatter(30, rng, 0.55, bias=1.6):
        icosphere_rock(bmc, x, y, h(x, y), rng.uniform(0.02, 0.045), rng, sq=0.45, sub=2)
    obj_from_bm(bmc, 'Moss', m_moss, smooth=True)
    # mushroom clusters (some glowing)
    m_stem = mat('stem', hexlin('#e6dcc4'), rough=0.6, ao=True)
    m_cap1 = mat('cap_red', hexlin('#a8402a'), rough=0.45, ao=True)
    m_cap2 = mat('cap_violet', hexlin('#8a6ab0'), rough=0.45, ao=True)
    m_capg = mat('cap_glow', hexlin('#8fd14f'), rough=0.4, emit=hexlin('#7ac040'), es=0.7)
    bst, bc1, bc2, bcg = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    clusters = [(-0.66, 0.6, 'g'), (0.64, -0.5, 'g'), (0.6, 1.2, 'r'), (-0.62, -0.95, 'v'), (0.66, 0.05, 'r'),
                (-0.2, 1.28, 'g'), (0.25, -1.28, 'v'), (-0.68, 1.25, 'r')]
    for (cx, cy, kind) in clusters:
        for k in range(rng.randint(3, 5)):
            x = max(-IX + 0.04, min(IX - 0.04, cx + rng.uniform(-0.08, 0.08)))
            y = max(-IY + 0.04, min(IY - 0.04, cy + rng.uniform(-0.08, 0.08)))
            s = rng.uniform(0.018, 0.04) * (1.4 if k == 0 else 1.0)
            z = h(x, y)
            bm_cyl(bst, x, y, z - 0.01, z + s * 1.6, s * 0.35, s * 0.3, seg=8)
            tgt = {'g': bcg, 'r': bc1, 'v': bc2}[kind]
            r = bmesh.ops.create_uvsphere(tgt, u_segments=14, v_segments=7, radius=1.0)
            bmesh.ops.transform(tgt, verts=[q for q in r['verts']], matrix=Matrix.Translation((x, y, z + s * 1.55)) @
                                Matrix.Diagonal((s * 1.1, s * 1.1, s * 0.55, 1)))
        if kind == 'g':
            point_light((cx, cy, 0.15), '#9aff50', 0.6, 0.05)
    for b_ in (bc1, bc2, bcg):
        recalc_normals(b_)
    obj_from_bm(bst, 'Stems', m_stem, smooth=True)
    obj_from_bm(bc1, 'CapsRed', m_cap1, smooth=True)
    obj_from_bm(bc2, 'CapsViolet', m_cap2, smooth=True)
    obj_from_bm(bcg, 'CapsGlow', m_capg, smooth=True)
    # fallen leaves (denser at the edges, a few sprinkled in the middle)
    leaf_mats = [mat('leaf_%d' % i, hexlin(c_), rough=0.6, ao=True) for i, c_ in
                 enumerate(('#b0702a', '#8a3a1e', '#6a5a24', '#c8902e'))]
    bms = [bmesh.new() for _ in leaf_mats]
    pts = scatter(110, rng, 0.2, bias=1.2)
    for (x, y) in pts:
        tgt = bms[rng.randrange(len(bms))]
        L = rng.uniform(0.035, 0.06)
        ang = rng.uniform(0, 6.28)
        ca_, sa = math.cos(ang), math.sin(ang)
        z = h(x, y) + 0.006
        tilt = rng.uniform(-0.3, 0.3)
        outline = []
        for i in range(12):
            t = i / 12 * 2 * math.pi
            lx = math.cos(t) * L
            ly = math.sin(t) * L * 0.42 * (1 - 0.5 * max(0, math.cos(t)))
            outline.append((lx, ly))
        vs = [tgt.verts.new((x + lx * ca_ - ly * sa, y + lx * sa + ly * ca_, z + lx * tilt * 0.3 + abs(ly) * 0.4)) for lx, ly in outline]
        tgt.faces.new(vs)
    for i, b_ in enumerate(bms):
        obj_from_bm(b_, 'Leaves%d' % i, leaf_mats[i], smooth=True)
    # faint green glow motes
    bmg = bmesh.new()
    for (x, y) in scatter(24, rng, 0.3):
        r = bmesh.ops.create_icosphere(bmg, subdivisions=1, radius=rng.uniform(0.005, 0.009))
        bmesh.ops.translate(bmg, verts=r['verts'], vec=(x, y, h(x, y) + rng.uniform(0.06, 0.2)))
    obj_from_bm(bmg, 'Motes', mat('mote', hexlin('#d8ffa0'), emit=hexlin('#9aff50'), es=12))
    frame('#8fd14f')
    setup_scene(sun_col='#e8ffe8', sun_str=2.4, world_col='#3a5040', world_str=0.55, exposure=0.15)


BUILDERS_EXTRA = {'cinder': build_cinder, 'gloom': build_gloom}
os.makedirs(OUTDIR, exist_ok=True)
for name in ONLY:
    reset()
    BUILDERS_EXTRA[name]()
    render(name)
