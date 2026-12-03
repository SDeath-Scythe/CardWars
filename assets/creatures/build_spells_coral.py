"""Lane Rumble: Coralreach card illustrations (384x288 PNG) -- riptide (spell), lighthouse (building).

Run:   blender -b -P build_spells_coral.py -- [ids ...] [--samples N]
Writes: game/assets/cards/<id>.png   (+ game/assets/creatures/lighthouse.glb: the building also gets a board model)

Same recipe as build_spells.py: build_creatures.py is executed minus its main(), so helpers, flat-colour/emissive
material style, backdrop, floor, lights, auto-framing and Cycles settings match the creature portraits.
"""
import os, math, random

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, "build_creatures.py")
_src = open(_BASE).read().rstrip()
assert _src.endswith("main()"), "build_creatures.py layout changed"
exec(compile(_src[: -len("main()")], _BASE, "exec"), globals())

Q = Quaternion
REALM["coral"] = ("#ff7fa0", "#8ff0e8")
LIGHTS = []


def plight(loc, hexc, watts, r=0.1):
    LIGHTS.append((V(loc), hexc, watts, r))


def place_lights(shift):
    for loc, hexc, watts, r in LIGHTS:
        ld = bpy.data.lights.new("fx", "POINT"); ld.energy = watts; ld.color = srgb(hexc); ld.shadow_soft_size = r
        lo = bpy.data.objects.new("fx", ld); bpy.context.scene.collection.objects.link(lo)
        lo.location = loc + V((0, 0, shift))


def sweep(profile, xs, scale_fn, m, shade="smooth", swap=False):
    """loft a closed 2D profile [(y, z)] along X; scale_fn(t) -> (sy, sz, dy, dz) per slice"""
    bm = bmesh.new(); rings = []
    n = len(xs)
    for k, x in enumerate(xs):
        t = k / (n - 1)
        sy, sz, dy, dz = scale_fn(t)
        rings.append([bm.verts.new((y * sy + dy, x, z * sz + dz) if swap else (x, y * sy + dy, z * sz + dz))
                      for y, z in profile])
    P = len(profile)
    for a, b in zip(rings, rings[1:]):
        for j in range(P):
            i2 = (j + 1) % P
            bm.faces.new((a[j], a[i2], b[i2], b[j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    if swap:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return fin(bm, m, shade=shade)


def curl_profile(R=0.45, turns=1.2, thick=0.08, n=28):
    """cross-section (y, z) of a breaking wave: a spiral strip rising up the back (+Y), curling over toward -Y"""
    outer, inner = [], []
    for k in range(n):
        t = k / (n - 1)
        a = -math.pi / 2 + t * turns * 2 * math.pi
        r = R * (1 - 0.6 * t)
        w = thick * (1 - 0.7 * t) + 0.012
        outer.append((math.cos(a) * r, R + math.sin(a) * r))
        inner.append((math.cos(a) * (r - w), R + math.sin(a) * (r - w)))
    return [(0.45, 0.0)] + outer[1:] + list(reversed(inner[1:])) + [(-0.02, 0.0)]


# ====================================================================== riptide: Riptide (spell)
def build_riptide():
    mats({"wave": ("#2fc8c0", 0.0, 0.12, "#18a8b0", 0.5), "deep": ("#1a6a8a", 0.0, 0.2), "foam": ("#f4fffc", 0.0, 0.45),
          "sand": ("#f0dcae", 0.0, 0.8), "coral": ("#ff7fa0", 0.0, 0.5), "navy": ("#3a0f1e", 0.0, 0.6),
          "crab": ("#ff7f6a", 0.0, 0.45), "cream": ("#fff1d8", 0.0, 0.5),
          "glow": ("#d8fff8", 0.0, 0.2, "#40fff0", 5.0)})
    rr = random.Random(3)
    # sandy beach slab
    ell((0, 0, 0.0), (0.75, 0.5, 0.05), "sand", segs=24, rings=8)
    for k in range(5):
        torus((0, 0.1 + k * 0.02, 0.035), 0.3 + k * 0.08, 0.008, "sand", seg=24, rseg=4, scale=(1.4, 0.55, 1))
    # the curling wave: spiral cross-section in XZ (lip curls over toward -X), lofted along Y so the camera
    # looks straight into the barrel
    R = 0.45
    prof = curl_profile(R=R, turns=0.95)
    ys = [-0.42 + 0.84 * k / 14 for k in range(15)]
    hfun = lambda t: 0.85 + 0.25 * math.sin(t * math.pi)
    sweep(prof, ys, lambda t: (hfun(t), hfun(t), 0.04 * math.sin(t * 5), 0.0), "wave", swap=True)
    # foam crest riding the top of the curl + spray off the lip
    for k, y in enumerate(ys):
        h = hfun(k / 14)
        top = V((0.0 + 0.04 * math.sin(k / 14 * 5), y, (2 * R - 0.02) * h))
        ell(top, (0.06, 0.05, 0.04) if k % 2 else (0.05, 0.045, 0.035), "foam", segs=8, rings=5)
        lip = V((-R * 0.62 * h, y, R * 0.7 * h))
        ell(lip + V((-0.04, 0, 0)), 0.03, "foam", segs=6, rings=4)
    # foam swirl at the base of the wave
    for k in range(16):
        x = rr.uniform(-0.6, 0.5)
        ell((x, rr.uniform(-0.45, 0.4), 0.05), (rr.uniform(0.04, 0.07),) * 2 + (0.025,), "foam", segs=8, rings=4)
    # tumbling little crab swept up inside the curl
    c = V((0.0, -0.3, 0.46))
    q = rotq((30, 140, 20))
    ell(c, (0.11, 0.09, 0.06), "crab", rot=q, segs=12, rings=8)
    for s in (-1, 1):
        for k in range(3):
            p0 = c + q @ V((0.08 * s, -0.03 + 0.03 * k, 0))
            cone(p0, p0 + q @ V((0.1 * s, -0.02 + 0.03 * k, -0.06)), 0.012, "crab", verts=5)
        cl = c + q @ V((0.12 * s, -0.09, 0.02))
        ell(cl, (0.04, 0.05, 0.03), "crab", rot=q, segs=8, rings=5)
        e = c + q @ V((0.03 * s, -0.08, 0.06))
        ell(e, 0.018, "cream", segs=6, rings=4)
        ell(e + q @ V((0, -0.012, 0)), 0.009, "navy", segs=4, rings=3)
    # spinning glow motion lines (spiral current) around the crab
    for j in range(3):
        pts = spiral_pts(c, 0.16 + j * 0.05, 0.1 + j * 0.04, 0.8, j * 2.1)
        tube(pts, 0.008, "glow", sides=4, taper=lambda t: 1 - 0.8 * t)
    # spray droplets flying off the lip
    for k in range(18):
        p = V((rr.uniform(-0.65, 0.2), rr.uniform(-0.5, 0.4), rr.uniform(0.75, 1.15)))
        ell(p, rr.uniform(0.01, 0.025), "foam" if k % 3 else "glow", segs=6, rings=4)
    # a pink coral sprig and shell on the beach
    for k, (x, y) in enumerate(((-0.62, -0.35), (0.6, -0.3))):
        cyl((x, y, 0.02), (x + 0.02, y, 0.14), 0.02, "coral", verts=6)
        cyl((x + 0.01, y, 0.08), (x + 0.07, y, 0.16), 0.015, "coral", verts=6)
        cyl((x + 0.01, y, 0.06), (x - 0.05, y - 0.01, 0.12), 0.015, "coral", verts=6)
    plight(c + V((0, -0.3, 0.1)), "#40fff0", 18, 0.15)


def spiral_pts(c, r0, r1, turns, phase, n=14):
    pts = []
    for k in range(n):
        t = k / (n - 1)
        a = phase + t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        pts.append(V(c) + V((math.cos(a) * r, -0.05 + 0.02 * math.sin(a), math.sin(a) * r)))
    return pts


# ====================================================================== lighthouse: Reef Lighthouse (building)
def build_lighthouse():
    mats({"rock": ("#c87a8a", 0.0, 0.8), "rock2": ("#8a5a6a", 0.0, 0.85), "white": ("#fff4ea", 0.0, 0.5),
          "stripe": ("#ff7fa0", 0.0, 0.45), "navy": ("#3a0f1e", 0.0, 0.55), "teal": ("#2fb8b0", 0.0, 0.4),
          "coral2": ("#ffb070", 0.0, 0.5), "water": ("#2fc8c0", 0.0, 0.15, "#20a8a0", 0.4, 0.85),
          "foam": ("#f4fffc", 0.0, 0.5), "glow": ("#fff2b0", 0.0, 0.2, "#ffd060", 6.0)})
    rr = random.Random(8)
    # shallow water ring + coral rock base
    lathe([(0.0, 0.0), (0.42, 0.0), (0.44, 0.02), (0, 0.02)], "water", segs=24, shade="smooth")
    for k in range(18):
        a = 2 * math.pi * k / 18
        ell((math.cos(a) * 0.38, math.sin(a) * 0.38, 0.025), (0.035, 0.035, 0.015), "foam", segs=6, rings=3)
    rock((0, 0, 0.08), (0.3, 0.28, 0.13), "rock", seed=2, sub=2, jitter=0.12)
    for k, (x, y, s_) in enumerate(((0.22, -0.12, 0.09), (-0.2, 0.15, 0.1), (-0.18, -0.16, 0.07), (0.18, 0.18, 0.08))):
        rock((x, y, 0.05), (s_, s_, s_ * 0.8), "rock2" if k % 2 else "rock", seed=10 + k, sub=1)
    # coral tufts on the rock
    for k, (x, y) in enumerate(((0.2, -0.18), (-0.24, -0.06), (0.05, 0.24))):
        b = V((x, y, 0.1))
        for j in range(4):
            a = math.radians(j * 90 + 20)
            cyl(b, b + V((math.cos(a) * 0.04, math.sin(a) * 0.04, 0.08)), 0.012, "coral2" if k % 2 else "stripe", verts=5)
    for k, (x, y) in enumerate(((-0.12, -0.22), (0.24, 0.02))):
        b = V((x, y, 0.12))
        ell(b, 0.025, "glow", segs=6, rings=4)
        for j in range(6):
            a = math.radians(j * 60)
            cyl(b, b + V((math.cos(a) * 0.04, math.sin(a) * 0.04, 0.05)), 0.008, "teal", verts=4)
    # tapered striped tower
    z0, z1 = 0.17, 0.74
    r0, r1 = 0.13, 0.085
    bands = 5
    for k in range(bands):
        za = z0 + (z1 - z0) * k / bands
        zb = z0 + (z1 - z0) * (k + 1) / bands
        ra = r0 + (r1 - r0) * k / bands
        rb = r0 + (r1 - r0) * (k + 1) / bands
        lathe([(ra, za), (rb, zb)], "stripe" if k % 2 else "white", segs=18, caps=False, shade="smooth")
    lathe([(r0, z0), (0, z0)], "white", segs=18)
    lathe([(0.15, z0 - 0.04), (0.15, z0), (0, z0)], "navy", segs=18, shade="auto")
    # door + windows
    door = [(0.03, -0.04)] + [(0.03 * math.cos(math.radians(a)), 0.01 + 0.03 * math.sin(math.radians(a))) for a in range(0, 181, 30)] + [(-0.03, -0.04)]
    decal(door, "navy", (0, 0, 0.22), (0.128, 0.128, 0.2), az=0, el=0, surf="cyl", out=0.008, inn=0.03, cuts=0)
    decal(circle2d(0.018, 8), "glow", (0, 0, 0.45), (0.11, 0.11, 0.2), az=30, el=0, surf="cyl", out=0.01, inn=0.03, cuts=0)
    decal(circle2d(0.016, 8), "glow", (0, 0, 0.62), (0.097, 0.097, 0.2), az=-20, el=0, surf="cyl", out=0.01, inn=0.03, cuts=0)
    # gallery + railing
    lathe([(0.13, 0), (0.13, 0.025), (0, 0.025)], "navy", segs=16, loc=(0, 0, z1), shade="auto")
    for k in range(10):
        a = 2 * math.pi * k / 10
        cyl((math.cos(a) * 0.12, math.sin(a) * 0.12, z1 + 0.02), (math.cos(a) * 0.12, math.sin(a) * 0.12, z1 + 0.07), 0.006, "navy", verts=4)
    torus((0, 0, z1 + 0.07), 0.12, 0.008, "navy", seg=16, rseg=4)
    # lantern room: glowing lamp inside slim posts
    ell((0, 0, z1 + 0.1), (0.06, 0.06, 0.07), "glow", segs=12, rings=8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        cyl((math.cos(a) * 0.075, math.sin(a) * 0.075, z1 + 0.025), (math.cos(a) * 0.075, math.sin(a) * 0.075, z1 + 0.17), 0.008, "white", verts=4)
    lathe([(0.1, 0), (0.095, 0.02), (0.0, 0.11)], "stripe", segs=12, loc=(0, 0, z1 + 0.17), shade="flat")
    ell((0, 0, z1 + 0.29), 0.018, "navy", segs=6, rings=4)
    # seagull-ish sparkle motes + a starfish
    for k in range(6):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * 0.3, math.sin(a) * 0.25, rr.uniform(0.5, 1.0)), 0.012, "glow", segs=4, rings=2, shade="flat")
    star = []
    for k in range(10):
        a = math.radians(90 + k * 36)
        rad = 0.05 if k % 2 == 0 else 0.022
        star.append((math.cos(a) * rad, math.sin(a) * rad))
    flat_prism(star, 0.012, "coral2", loc=(0.27, -0.22, 0.03), rot=(90, 0, 15))
    plight(V((0, -0.25, z1 + 0.1)), "#ffd060", 10, 0.1)


SPELLS = {"riptide": ("coral", build_riptide), "lighthouse": ("coral", build_lighthouse)}
EXPORT = {"lighthouse"}  # buildings also get a board model
CAM = {"riptide": {"az": 22}, "lighthouse": {"az": 25}}
POST = {}


def run():
    ids = IDS or list(SPELLS)
    for cid in ids:
        realm, fn = SPELLS[cid]
        reset(); LIGHTS.clear()
        fn()
        minz = min((o.matrix_world @ v.co).z for o in PARTS for v in o.data.vertices)
        o = assemble(cid)
        place_lights(-minz)
        tris, xr, yr, H, nm = stats(o)
        extra = ""
        if cid in EXPORT:
            path = export(o, cid)
            extra = f" glb={os.path.getsize(path) / 1024:.0f}KB"
        print(f"SPELL {cid:10s} tris={tris:5d} mats={nm} h={H:.2f}{extra}")
        render(o, cid, realm)


run()
