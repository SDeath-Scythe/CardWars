"""Coralreach lane-field texture (512x768 top-down), same diorama recipe as build_fields.py.

    blender -b -P assets/environment/build_fields_coral.py -- [--samples 32] [--outdir DIR]

Writes game/assets/env/land_coral.png: a sunlit tide pool -- rippled sand banks with pink coral, sea stars and shells
at the edges, clear shallow turquoise water over the calm centre. build_fields.py is left untouched: its helper part
(everything before its BUILDERS table / render loop) is executed here, so frame, terrain, camera, lighting and
render settings are identical to the other fields.
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, 'build_fields.py')
_src = open(_BASE).read()
_cut = _src.index('\nBUILDERS = {')
exec(compile(_src[:_cut], _BASE, 'exec'), globals())


def build_coral():
    rng = random.Random(53)
    WL = 0.0  # water level

    def bank(x, y):
        dx = (IX - abs(x)) / IX
        dy = (IY - abs(y)) / IY
        edge = min(dx * 1.0, dy * 1.6)
        b = smoothstep(0.34, 0.02, edge + fbm((x * 3.2, y * 3.2, 5), 3) * 0.2)
        for (cx, cy, r) in [(0.5, 0.62, 0.2), (-0.52, -0.7, 0.2), (-0.6, 0.15, 0.12)]:  # sandbars / coral heads
            d = math.hypot(x - cx, y - cy) / r + fbm((x * 6, y * 6, 3), 2) * 0.25
            b = max(b, smoothstep(1.0, 0.55, d) * 0.9)
        return b

    def ripple(x, y):
        w = fbm((x * 2.0, y * 2.0, 8), 2) * 1.8
        return math.sin(y * 34 + x * 9 + w * 3.0)

    def h(x, y):
        b = bank(x, y)
        return -0.05 + b * 0.1 + ripple(x, y) * 0.005 + fbm((x * 9, y * 9, 4), 2) * 0.005

    sand_l, sand_d, wet = hexlin('#f4e2b8'), hexlin('#d8b884'), hexlin('#b89a6e')

    def c(x, y, z):
        s = lerp3(sand_d, sand_l, 0.5 + ripple(x, y) * 0.42 + fbm((x * 6, y * 6, 1), 2) * 0.3)
        under = smoothstep(0.005, -0.03, z)  # submerged sand: cooler, slightly darker, ripples stronger
        s = lerp3(s, lerp3(hexlin('#9ad8c8'), hexlin('#e8f0d0'), 0.5 + ripple(x, y) * 0.45), under * 0.55)
        return lerp3(wet, s, smoothstep(-0.03, 0.01, z) * 0.35 + 0.65)
    terrain('Sand', h, c, mat('sand', vc=True, rough=0.9, bump=(140, 0.25), ao=True))

    # clear shallow water: tinted glass so the rippled sand shows through, with a caustic shimmer
    m_w = bpy.data.materials.new('sea')
    m_w.use_nodes = True
    nt = m_w.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.04
    b.inputs['IOR'].default_value = 1.33
    b.inputs['Alpha'].default_value = 0.42  # alpha (not glass) so sunlight reaches the sand: clear, bright shallows
    b.inputs['Base Color'].default_value = (*hexlin('#2fd8d0'), 1)
    m_w.blend_method = 'BLEND'
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 13.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    warp = nt.nodes.new('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = 4.0
    wmix = nt.nodes.new('ShaderNodeMix'); wmix.data_type = 'VECTOR'; wmix.inputs['Factor'].default_value = 0.12
    nt.links.new(tc.outputs['Object'], wmix.inputs[4]); nt.links.new(warp.outputs['Color'], wmix.inputs[5])
    nt.links.new(tc.outputs['Object'], warp.inputs['Vector'])
    nt.links.new(wmix.outputs[1], vor.inputs['Vector'])
    caus = nt.nodes.new('ShaderNodeMapRange')
    caus.inputs['From Min'].default_value = 0.0; caus.inputs['From Max'].default_value = 0.03
    caus.inputs['To Min'].default_value = 0.16; caus.inputs['To Max'].default_value = 0.0
    caus.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(vor.outputs['Distance'], caus.inputs['Value'])
    nt.links.new(caus.outputs['Result'], b.inputs['Emission Strength'])
    b.inputs['Emission Color'].default_value = (*hexlin('#c8fff6'), 1)
    wav = nt.nodes.new('ShaderNodeTexWave')
    wav.inputs['Scale'].default_value = 4.0
    wav.inputs['Distortion'].default_value = 5.0
    bn = nt.nodes.new('ShaderNodeBump')
    bn.inputs['Strength'].default_value = 0.05
    nt.links.new(wav.outputs['Fac'], bn.inputs['Height'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    bmesh.ops.scale(bm, vec=(IX + 0.01, IY + 0.01, 1), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, WL), verts=bm.verts)
    obj_from_bm(bm, 'Water', m_w)

    # coral: branching pink coral, brain-coral domes, tube sponges (on the banks / sandbars at the edges)
    m_c1 = mat('coral_pink', hexlin('#ff7fa0'), rough=0.55, ao=True, bump=(200, 0.3))
    m_c2 = mat('coral_orange', hexlin('#ffa070'), rough=0.55, ao=True, bump=(200, 0.3))
    m_br = mat('brain', hexlin('#c87ad8'), rough=0.6, ao=True)
    m_sp = mat('sponge', hexlin('#ffd060'), rough=0.6, ao=True)
    m_navy = mat('navyrock', hexlin('#3a0f1e'), rough=0.7, ao=True, bump=(60, 0.4))
    bc1, bc2, bbr, bsp, bnv = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    def branch(bm_, x, y, z, d, L, r, depth):
        e = Vector((x, y, z)) + d * L
        v = bm_cyl(bm_, 0, 0, 0, L, r, r * 0.8, seg=6)
        bmesh.ops.transform(bm_, verts=v, matrix=Matrix.Translation((x, y, z)) @
                            Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
        s = bmesh.ops.create_icosphere(bm_, subdivisions=1, radius=r * 0.95)
        bmesh.ops.translate(bm_, verts=s['verts'], vec=e)
        if depth > 0:
            for _ in range(2):
                nd = (d + Vector((rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), 0.2))).normalized()
                branch(bm_, e.x, e.y, e.z, nd, L * 0.72, r * 0.75, depth - 1)

    pts = []
    for (x, y) in scatter(30, rng, 0.5, minsep=0.11, existing=pts, bias=1.6):
        tgt = bc1 if rng.random() < 0.72 else bc2
        # lean away from the centre so the branches read from above
        out = Vector((x, y, 0)).normalized()
        branch(tgt, x, y, h(x, y) - 0.01, (out * 0.5 + Vector((0, 0, 1))).normalized(), rng.uniform(0.06, 0.09),
               rng.uniform(0.014, 0.02), 3)
    for (x, y) in scatter(12, rng, 0.5, minsep=0.12, existing=pts, bias=1.6):
        r = rng.uniform(0.045, 0.075)
        s = bmesh.ops.create_uvsphere(bbr, u_segments=18, v_segments=9, radius=1.0)
        for v in s['verts']:
            ph = math.atan2(v.co.y, v.co.x)
            k = 1 + 0.06 * math.sin(ph * 9 + v.co.z * 14)  # meandering brain-coral grooves
            v.co = Vector((v.co.x * k, v.co.y * k, v.co.z))
        bmesh.ops.transform(bbr, verts=s['verts'], matrix=Matrix.Translation((x, y, h(x, y))) @ Matrix.Diagonal((r, r, r * 0.6, 1)))
    for (x, y) in scatter(12, rng, 0.5, minsep=0.1, existing=pts, bias=1.6):
        for k in range(rng.randint(2, 4)):
            ox, oy = x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.03, 0.03)
            r = rng.uniform(0.012, 0.02)
            bm_cyl(bsp, ox, oy, h(ox, oy) - 0.01, h(ox, oy) + rng.uniform(0.03, 0.07), r, r * 1.2, seg=8, cap=True)
    for (x, y) in scatter(6, rng, 0.7, minsep=0.12, existing=pts, bias=2.0):  # dark reef rocks
        icosphere_rock(bnv, x, y, h(x, y), rng.uniform(0.04, 0.07), rng, sq=0.5, sub=2)
    for b_ in (bc1, bc2, bbr, bsp, bnv):
        recalc_normals(b_)
    obj_from_bm(bc1, 'CoralPink', m_c1, smooth=True)
    obj_from_bm(bc2, 'CoralOrange', m_c2, smooth=True)
    obj_from_bm(bbr, 'Brain', m_br, smooth=True)
    obj_from_bm(bsp, 'Sponge', m_sp, smooth=True)
    obj_from_bm(bnv, 'ReefRock', m_navy, smooth=True)

    # sea anemones with glowing tips, sea stars, shells (a few sprinkled nearer the middle under water)
    m_an = mat('anemone', hexlin('#40d0c0'), rough=0.5, ao=True)
    m_tip = mat('anemone_tip', hexlin('#ffe0f0'), emit=hexlin('#ff80b0'), es=2.0)
    m_star = mat('star', hexlin('#ff6a5a'), rough=0.6, ao=True, bump=(300, 0.4))
    m_shell = mat('shell', hexlin('#fff0e0'), rough=0.4, ao=True)
    ban, btp, bst, bsh = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for (x, y) in scatter(7, rng, 0.5, minsep=0.12, existing=pts, bias=1.5):
        z = h(x, y)
        for k in range(12):
            a = 2 * math.pi * k / 12
            d = Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, 1)).normalized()
            L = 0.045
            v = bm_cyl(ban, 0, 0, 0, L, 0.006, 0.004, seg=5)
            bmesh.ops.transform(ban, verts=v, matrix=Matrix.Translation((x, y, z)) @
                                Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
            s = bmesh.ops.create_icosphere(btp, subdivisions=1, radius=0.007)
            bmesh.ops.translate(btp, verts=s['verts'], vec=Vector((x, y, z)) + d * L)
    for (x, y) in scatter(9, rng, 0.35, minsep=0.1, existing=pts, bias=1.2):
        z = h(x, y) + 0.004
        R, r = rng.uniform(0.03, 0.045), 0.012
        ang = rng.uniform(0, 6.28)
        cen = bst.verts.new((x, y, z + 0.006))
        ringv = []
        for k in range(10):
            a = ang + k * math.pi / 5
            rad = R if k % 2 == 0 else r
            ringv.append(bst.verts.new((x + math.cos(a) * rad, y + math.sin(a) * rad, z)))
        for k in range(10):
            bst.faces.new((cen, ringv[k], ringv[(k + 1) % 10]))
    for (x, y) in scatter(14, rng, 0.3, minsep=0.06, existing=pts, bias=1.0):
        s = bmesh.ops.create_uvsphere(bsh, u_segments=10, v_segments=5, radius=1.0)
        r = rng.uniform(0.01, 0.018)
        bmesh.ops.transform(bsh, verts=s['verts'], matrix=Matrix.Translation((x, y, h(x, y) + 0.002)) @
                            Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((r * 1.2, r, r * 0.5, 1)))
    for b_ in (ban, btp, bst, bsh):
        recalc_normals(b_)
    obj_from_bm(ban, 'Anemone', m_an, smooth=True)
    obj_from_bm(btp, 'AnemoneTips', m_tip, smooth=True)
    obj_from_bm(bst, 'Stars', m_star, smooth=True)
    obj_from_bm(bsh, 'Shells', m_shell, smooth=True)

    # white surf foam along the waterline
    m_foam = mat('foam', hexlin('#ffffff'), rough=0.35, emit=hexlin('#e0fff8'), es=0.6)
    bmf = bmesh.new()
    for j in range(4000):
        x = rng.uniform(-IX, IX)
        y = rng.uniform(-IY, IY)
        z = h(x, y)
        if abs(z - WL) < 0.005:
            r = rng.uniform(0.005, 0.013)
            s = bmesh.ops.create_uvsphere(bmf, u_segments=8, v_segments=4, radius=r)
            bmesh.ops.transform(bmf, verts=s['verts'], matrix=Matrix.Translation((x, y, WL + 0.002)) @ Matrix.Diagonal((1, 1, 0.4, 1)))
    obj_from_bm(bmf, 'Foam', m_foam, smooth=True)
    frame('#ff7fa0')
    setup_scene(sun_col='#fff6ea', sun_str=3.0, world_col='#7ab8c0', world_str=0.6, exposure=0.1)


os.makedirs(OUTDIR, exist_ok=True)
reset()
build_coral()
render('coral')
