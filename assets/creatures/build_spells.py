"""Lane Rumble: spell card illustrations (384x288 PNG) rendered as small Blender vignettes.

Run:   blender -b -P build_spells.py -- [ids ...] [--samples N]
Writes: game/assets/cards/<id>.png

Uses exactly the same helpers, flat-colour/emissive material style, backdrop gradient, floor, lights, camera
auto-framing and Cycles settings as the creature portraits (build_creatures.py is executed minus its main()),
so spell and creature cards sit together in a hand. Nothing is exported to glTF.
"""
import os, math, random

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, "build_creatures.py")
_src = open(_BASE).read().rstrip()
assert _src.endswith("main()"), "build_creatures.py layout changed"
exec(compile(_src[: -len("main()")], _BASE, "exec"), globals())

Q = Quaternion
REALM.update({"cinder": ("#ff5a2a", "#ffa070"), "gloom": ("#8fd14f", "#c8ff90")})
LIGHTS = []


def plight(loc, hexc, watts, r=0.1):
    """extra coloured point light so emissive FX actually light their surroundings"""
    LIGHTS.append((V(loc), hexc, watts, r))


def place_lights(shift):
    for loc, hexc, watts, r in LIGHTS:
        ld = bpy.data.lights.new("fx", "POINT"); ld.energy = watts; ld.color = srgb(hexc); ld.shadow_soft_size = r
        lo = bpy.data.objects.new("fx", ld); bpy.context.scene.collection.objects.link(lo)
        lo.location = loc + V((0, 0, shift))


def zigzag(p, d, n, step, m, r=0.012, amp=0.7, seed=0):
    rr = random.Random(seed)
    pts = [V(p)]
    d = V(d).normalized()
    for k in range(n):
        side = d.cross(V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))).normalized()
        pts.append(pts[-1] + d * step + side * step * amp * (1 if k % 2 else -1) * rr.uniform(0.6, 1.2))
    tube(pts, r, m, sides=4, shade="flat", taper=lambda t: 1.0 - 0.7 * t)


def flame(base, h, r, m, lean=(0, 0, 1), segs=7):
    """teardrop flame along `lean`"""
    return lathe([(0, 0), (r * 0.8, h * 0.12), (r, h * 0.3), (r * 0.7, h * 0.6), (r * 0.25, h * 0.85), (0, h)], m,
                 segs=segs, loc=base, axis=lean, shade="smooth")


def z_letter(loc, s, m, rot=(0, 0, 0)):
    t = 0.22
    pts = [(-0.5, 0.5), (0.5, 0.5), (0.5, 0.5 - t), (-0.5 + 0.55, -0.5 + t), (0.5, -0.5 + t), (0.5, -0.5), (-0.5, -0.5),
           (-0.5, -0.5 + t), (0.5 - 0.55, 0.5 - t), (-0.5, 0.5 - t)]
    flat_prism([(x * s, z * s) for x, z in pts], s * 0.25, m, loc=loc, rot=rot)


# ====================================================================== lash: Bone Lash (prism)
def build_lash():
    mats({"bone": ("#f1e6cc", 0.0, 0.5), "grip": ("#3a2350", 0.0, 0.7), "gold": ("#e8c060", 0.8, 0.3),
          "glow": ("#e0b4ff", 0.0, 0.2, "#a050ff", 6.0)})
    # handle resting on the ground, angled up
    h0, h1 = V((-0.5, 0.1, 0.03)), V((-0.32, 0.0, 0.32))
    cyl(h0, h1, 0.04, "grip", verts=8, shade="smooth")
    for t in (0.2, 0.45, 0.7):
        torus(h0.lerp(h1, t), 0.043, 0.01, "gold", rot=Q(V((0, 0, 1)).rotation_difference(h1 - h0)), seg=10, rseg=4)
    ell(h0, 0.055, "gold", segs=8, rings=6)
    torus(h1, 0.05, 0.016, "gold", rot=Q(V((0, 0, 1)).rotation_difference(h1 - h0)), seg=10, rseg=4)
    # S-curve spine of vertebrae cracking up and to the right
    def curve(t):
        return V((-0.32 + 0.95 * t, -0.03 * math.sin(t * 6), 0.32 + 0.55 * math.sin(t * math.pi * 0.9) + 0.18 * math.sin(t * 9) * t))
    n = 16
    pts = [curve(k / (n - 1)) for k in range(n)]
    for k in range(n):
        t = k / (n - 1)
        p = pts[k]
        d = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        s = 1.0 - 0.6 * t
        cyl(p - d * 0.028 * s, p + d * 0.028 * s, 0.035 * s, "bone", verts=8, shade="smooth")
        side = d.cross(V((0, -1, 0))).normalized()
        up = side.cross(d).normalized()
        cone(p + up * 0.02 * s, p + up * 0.075 * s - d * 0.02 * s, 0.016 * s, "bone", verts=4, shade="flat")
        for sg in (-1, 1):
            cone(p, p + (V((0, sg, 0)) * 0.06 + side * 0.01) * s, 0.012 * s, "bone", verts=4, shade="flat")
    tube(pts, 0.012, "glow", sides=5)
    # crack burst at the tip
    tip = pts[-1]
    for k in range(9):
        a = math.radians(k * 40 + 10)
        d = V((math.cos(a), -0.3, math.sin(a)))
        cone(tip + d * 0.03, tip + d * random.Random(k).uniform(0.12, 0.22), 0.02, "glow", verts=4, shade="flat")
    ell(tip, 0.04, "glow", segs=10, rings=6)
    for k, (p, d) in enumerate(((pts[6], (0.2, -0.3, 1)), (pts[10], (0.6, -0.3, -1)), (pts[12], (-0.2, -0.3, 1)),
                                (pts[3], (0.2, -0.3, -1)), (tip, (1, -0.2, 0.3)))):
        zigzag(p, d, 4, 0.05, "glow", r=0.01, seed=k)
    rr = random.Random(3)
    for k in range(14):
        p = pts[rr.randrange(n)] + V((rr.uniform(-0.15, 0.15), rr.uniform(-0.1, 0.1), rr.uniform(-0.15, 0.15)))
        ell(p, rr.uniform(0.008, 0.018), "glow", segs=6, rings=4)
    # a few bone chips on the ground
    for k, (x, y) in enumerate(((-0.2, -0.1), (0.1, 0.05), (0.3, -0.12))):
        cyl((x, y, 0.015), (x + 0.05, y + 0.02, 0.015), 0.015, "bone", verts=6)
    plight(tip, "#b070ff", 25 * 1.0, 0.1)
    plight(pts[7] + V((0, -0.2, 0)), "#a050ff", 12, 0.1)


# ====================================================================== nap: Nap Cloud (prism)
def build_nap():
    mats({"cloud": ("#f3ecff", 0.0, 0.7, "#c8b0ff", 0.5), "pillow": ("#b8a2ec", 0.0, 0.6), "trim": ("#8fe8c0", 0.0, 0.5),
          "dark": ("#4a3a7a", 0.0, 0.6), "glow": ("#b8ffd8", 0.0, 0.2, "#50ffa0", 5.0),
          "violet": ("#e2c8ff", 0.0, 0.2, "#b070ff", 4.0)})
    # pillow on the ground
    pc = V((0, 0, 0.09))
    ell(pc, (0.3, 0.2, 0.09), "pillow", segs=18, rings=10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cone(pc + V((0.24 * sx, 0.14 * sy, 0)), pc + V((0.33 * sx, 0.22 * sy, 0.0)), 0.04, "pillow", verts=6)
    torus(pc + V((0, 0, 0.0)), 0.25, 0.012, "trim", seg=20, scale=(1.08, 0.72, 1))
    # floating cloud with a sleepy face
    cc = V((0.02, 0.0, 0.62))
    blob([(cc, (0.26, 0.2, 0.17)), (cc + V((-0.24, 0.02, -0.04)), 0.15), (cc + V((0.25, 0.0, -0.03)), 0.16),
          (cc + V((-0.08, 0.04, 0.12)), 0.17), (cc + V((0.12, 0.05, 0.1)), 0.15), (cc + V((0.0, -0.05, -0.08)), (0.3, 0.16, 0.1))],
         "cloud", voxel=0.03, target=1500)
    R = (0.26, 0.2, 0.17)
    for s in (-1, 1):
        epts = [(math.cos(math.radians(a)) * 0.035, 0.012 * math.sin(math.radians(a))) for a in range(180, 361, 30)]
        for o in strokes(list(zip(epts, epts[1:])), 0.012):
            decal([(x + 0.07 * s, z + 0.01) for x, z in o], "dark", cc, R, az=0, el=0, out=0.012, cuts=0)
        decal(circle2d(0.024, 8, sz=0.6), "violet", cc, R, az=30 * s, el=-14, out=0.01, cuts=0)
    mpts = [(math.cos(math.radians(a)) * 0.025, -0.05 + 0.012 * math.sin(math.radians(a))) for a in range(200, 341, 35)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.01):
        decal(o, "dark", cc, R, az=0, el=0, out=0.012, cuts=0)
    # Zzz motes drifting up-right
    z_letter(cc + V((0.38, -0.05, 0.12)), 0.09, "glow", rot=(0, 12, 0))
    z_letter(cc + V((0.5, -0.04, 0.27)), 0.07, "violet", rot=(0, -10, 0))
    z_letter(cc + V((0.58, -0.03, 0.4)), 0.05, "glow", rot=(0, 8, 0))
    # healing sparkle drizzle onto the pillow
    rr = random.Random(5)
    for k in range(22):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(0.0, 0.26)
        ell(V((math.cos(a) * rad, math.sin(a) * rad * 0.6, rr.uniform(0.2, 0.48))), rr.uniform(0.008, 0.02),
            "glow" if k % 2 else "violet", segs=6, rings=4)
    for k in range(5):
        a = math.radians(k * 72 + 20)
        p = cc + V((math.cos(a) * 0.36, math.sin(a) * 0.22, 0.05 * math.sin(a * 2)))
        for d in ((1, 0, 0), (0, 0, 1)):
            cyl(p - V(d) * 0.03, p + V(d) * 0.03, 0.006, "violet", verts=4)
    plight(cc + V((0, -0.3, -0.1)), "#a0ffd0", 10, 0.2)
    plight(cc + V((0.3, -0.2, 0.2)), "#c090ff", 8, 0.2)


# ====================================================================== volcano: Lava Burp Volcano (prism)
def build_volcano():
    mats({"rock": ("#4a3438", 0.0, 0.85), "rock2": ("#2a2024", 0.0, 0.9), "smoke": ("#6c5a70", 0.0, 0.9),
          "lava": ("#ff8a2a", 0.0, 0.3, "#ff5a10", 4.0), "glow": ("#ffe080", 0.0, 0.2, "#ffb020", 6.0),
          "moss": ("#7a9a4a", 0.0, 0.8)})
    rr = random.Random(2)
    lathe([(0.48, 0.0), (0.44, 0.06), (0.32, 0.2), (0.2, 0.36), (0.13, 0.44), (0.14, 0.46), (0.1, 0.45), (0.0, 0.4)], "rock",
          segs=18, shade="auto", angle=35,
          rjitter=lambda k, i: 1.0 + 0.07 * math.sin(i * 2.7 + k * 1.3), zfunc=lambda k, i: (0.02 * math.sin(i * 3.1) if k in (4, 5) else 0))
    ell((0, 0, 0.44), (0.11, 0.11, 0.025), "glow", segs=12, rings=6)
    # lava rivers down the slopes (front-facing)
    for k, az in enumerate((-35, 5, 40, 160)):
        a = math.radians(az - 90)
        pts = []
        for j in range(9):
            t = j / 8
            r = 0.12 + 0.36 * t
            z = 0.45 - 0.44 * t ** 0.9
            aa = a + 0.12 * math.sin(t * 7 + k)
            pts.append(V((math.cos(aa) * (r + 0.01), math.sin(aa) * (r + 0.01), z + 0.012)))
        tube(pts, 0.03, "lava", sides=5, taper=lambda t: 1.0 - 0.3 * t)
    # eruption: lava burp column + flying blobs + smoke puffs
    lathe([(0.07, 0.43), (0.09, 0.55), (0.06, 0.66), (0.09, 0.74), (0.04, 0.82), (0.0, 0.86)], "lava", segs=10, shade="smooth")
    lathe([(0.04, 0.43), (0.05, 0.6), (0.03, 0.72), (0.0, 0.78)], "glow", segs=8, shade="smooth", loc=(0, -0.04, 0))
    for k in range(13):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(0.08, 0.38)
        p = V((math.cos(a) * rad, math.sin(a) * rad * 0.6, 0.6 + rr.uniform(0, 0.4) - rad * 0.4))
        ell(p, rr.uniform(0.02, 0.045), "lava" if k % 3 else "glow", segs=8, rings=5)
        cyl(p, p - V((math.cos(a), math.sin(a), 1.4)).normalized() * 0.08, 0.015, "lava", r2=0.0, verts=5)
    for k, (x, y, z, r) in enumerate(((0.0, 0.08, 0.95, 0.12), (-0.13, 0.12, 1.03, 0.09), (0.12, 0.1, 1.05, 0.1),
                                      (0.02, 0.14, 1.15, 0.08), (-0.06, 0.06, 0.88, 0.07))):
        ell((x, y, z), r, "smoke", segs=10, rings=6)
    # base boulders and a tiny bit of moss
    for k in range(9):
        a = math.radians(k * 40 + rr.uniform(-10, 10))
        rock((math.cos(a) * 0.5, math.sin(a) * 0.45, 0.03), rr.uniform(0.04, 0.08), "rock2", seed=k)
    for k in range(4):
        a = math.radians(-120 + k * 25)
        ell((math.cos(a) * 0.4, math.sin(a) * 0.37, 0.09), (0.05, 0.04, 0.015), "moss", segs=8, rings=4)
    ell((0.6, -0.15, 0.01), (0.07, 0.05, 0.01), "lava", segs=10, rings=4)
    plight((0, -0.15, 0.75), "#ff8020", 40, 0.15)
    plight((0, -0.45, 0.2), "#ff6010", 15, 0.15)


# ====================================================================== geyser: Soda Geyser (fizzmarsh)
def build_geyser():
    mats({"soda": ("#3fd0b8", 0.0, 0.1, "#3fd0b8", 0.8, 0.82), "foam": ("#e8fffb", 0.0, 0.3, "#c8fff4", 0.5),
          "mud": ("#1e3d33", 0.0, 0.85), "purple": ("#a070f0", 0.0, 0.4), "glow": ("#a8fff0", 0.0, 0.2, "#40ffe0", 5.0),
          "pad": ("#4f9a3a", 0.0, 0.5)})
    rr = random.Random(6)
    lathe([(0.55, 0.0), (0.5, 0.02), (0.0, 0.03)], "mud", segs=20, shade="smooth",
          rjitter=lambda k, i: 1.0 + 0.08 * math.sin(i * 2.3))
    lathe([(0.44, 0.02), (0.4, 0.04), (0.0, 0.045)], "soda", segs=20, shade="smooth",
          rjitter=lambda k, i: 1.0 + 0.07 * math.sin(i * 1.7 + 1))
    # wobbly column
    prof = [(0.12, 0.03)]
    for k in range(1, 11):
        z = 0.03 + k * 0.09
        prof.append((0.1 + 0.025 * math.sin(k * 1.9) + 0.012 * k, z))
    prof.append((0.0, 1.02))
    lathe(prof, "soda", segs=12, shade="smooth", zfunc=lambda k, i: 0.015 * math.sin(i * 2.0 + k))
    lathe([(0.05, 0.05), (0.07, 0.5), (0.04, 0.9), (0.0, 0.96)], "glow", segs=8, shade="smooth")
    # foam crown + spray
    for k in range(10):
        a = math.radians(k * 36)
        ell((math.cos(a) * 0.13, math.sin(a) * 0.12, 1.0 + 0.04 * math.sin(k * 2.0)), rr.uniform(0.06, 0.09), "foam", segs=10, rings=6)
    ell((0, 0, 1.08), 0.1, "foam", segs=10, rings=6)
    for k in range(18):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(0.15, 0.45)
        p = V((math.cos(a) * rad, math.sin(a) * rad * 0.7, 1.05 - rad * rad * 1.6 + rr.uniform(-0.05, 0.05)))
        ell(p, rr.uniform(0.015, 0.035), "soda" if k % 3 else "foam", segs=8, rings=5)
    # bubbles in/around the column and the puddle
    for k in range(26):
        a = rr.uniform(0, 6.28)
        if k < 12:
            p = V((math.cos(a) * rr.uniform(0, 0.08), math.sin(a) * rr.uniform(0, 0.08), rr.uniform(0.1, 0.95)))
        else:
            rad = rr.uniform(0.15, 0.42)
            p = V((math.cos(a) * rad, math.sin(a) * rad, rr.uniform(0.05, 0.6) if k < 20 else 0.05))
        ell(p, rr.uniform(0.012, 0.03), "glow" if k % 4 == 0 else "foam", segs=6, rings=4)
    # foam ring at the base + purple pebbles + lily pad
    for k in range(12):
        a = math.radians(k * 30)
        ell((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.06), rr.uniform(0.04, 0.06), "foam", segs=8, rings=5)
    for k in range(6):
        a = math.radians(k * 60 + 15)
        rock((math.cos(a) * 0.5, math.sin(a) * 0.46, 0.03), rr.uniform(0.03, 0.06), "purple", seed=k)
    pad = [(0, 0)] + [(0.09 * math.cos(math.radians(a)), 0.09 * math.sin(math.radians(a))) for a in range(30, 331, 30)]
    flat_prism(pad, 0.01, "pad", loc=(0.3, -0.22, 0.05), rot=(90, 0, 20))
    plight((0, -0.25, 0.6), "#40ffe0", 18, 0.2)


# ====================================================================== firestorm: Firestorm (cinder)
def build_firestorm():
    mats({"basalt": ("#2a2228", 0.0, 0.8), "basalt2": ("#3e3238", 0.0, 0.85), "fire": ("#ff6a20", 0.0, 0.3, "#ff4a10", 4.5),
          "core": ("#ffe070", 0.0, 0.2, "#ffb020", 6.0), "ash": ("#5a4a4a", 0.0, 0.9)})
    rr = random.Random(8)
    # basalt hex columns floor with glowing seams
    for q in range(-3, 4):
        for r in range(-3, 4):
            x = 0.16 * (q + r * 0.5); y = 0.16 * r * 0.866
            if x * x + y * y > 0.5 ** 2:
                continue
            h = 0.05 + rr.uniform(0, 0.05)
            lathe([(0.088, 0), (0.088, h), (0.0, h + 0.005)], "basalt" if (q + r) % 2 else "basalt2", segs=6, loc=(x, y, 0),
                  rot=(0, 0, 30), shade="flat")
    lathe([(0.52, 0.0), (0.0, 0.035)], "core", segs=24, shade="smooth")
    # swirling fire ring / vortex
    n = 26
    for k in range(n):
        t = k / n
        a = t * 2 * math.pi * 1.6
        rad = 0.42 - 0.18 * t
        z = 0.08 + 0.75 * t
        p = V((math.cos(a) * rad, math.sin(a) * rad, z))
        tang = V((-math.sin(a), math.cos(a), 0.35)).normalized()
        flame(p, 0.2 + 0.08 * math.sin(k), 0.06, "fire", lean=tang * 0.6 + V((0, 0, 0.8)))
        if k % 2 == 0:
            flame(p + tang * 0.02, 0.12, 0.035, "core", lean=tang * 0.6 + V((0, 0, 0.8)))
    for k in range(10):
        a = math.radians(k * 36)
        flame(V((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.05)), rr.uniform(0.15, 0.28), 0.07, "fire")
        flame(V((math.cos(a + 0.3) * 0.42, math.sin(a + 0.3) * 0.42, 0.05)), 0.12, 0.04, "core")
    # embers raining down
    for k in range(34):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(0.05, 0.6)
        p = V((math.cos(a) * rad, math.sin(a) * rad * 0.8, rr.uniform(0.1, 1.05)))
        ell(p, rr.uniform(0.008, 0.02), "core" if k % 2 else "fire", segs=6, rings=4)
        if k % 3 == 0:
            cyl(p, p + V((0.02, 0, 0.08)), 0.008, "fire", r2=0.0, verts=4)
    for k in range(6):
        ell((rr.uniform(-0.3, 0.3), rr.uniform(0.0, 0.3), rr.uniform(0.9, 1.1)), rr.uniform(0.06, 0.1), "ash", segs=8, rings=5)
    plight((0, -0.1, 0.4), "#ff6020", 45, 0.2)
    plight((0, 0, 0.9), "#ffa040", 20, 0.2)


# ====================================================================== gravecall: Grave Call (gloomwood)
def build_gravecall():
    mats({"stone": ("#7d8478", 0.0, 0.85), "dirt": ("#3a2a20", 0.0, 0.9), "moss": ("#4f7a32", 0.0, 0.8),
          "dark": ("#1a1f18", 0.0, 0.9), "spirit": ("#b8ff8a", 0.0, 0.2, "#7aff40", 2.5, 0.8),
          "glow": ("#d8ff9a", 0.0, 0.2, "#9aff40", 6.0)})
    rr = random.Random(4)
    # dirt mound
    ell((0.0, 0.05, 0.0), (0.55, 0.45, 0.12), "dirt", segs=18, rings=8)
    # cracked headstone (behind), leaning
    w, h = 0.2, 0.42
    outline = [(-w, 0.0), (w, 0.0), (w, h)] + [(w * math.cos(math.radians(a)), h + w * 0.8 * math.sin(math.radians(a)))
                                              for a in range(20, 161, 20)] + [(-w, h)]
    gs = V((0.05, 0.22, 0.0))
    flat_prism(outline, 0.09, "stone", loc=gs, rot=(-8, 0, 6), shade="auto")
    q = rotq((-8, 0, 6))
    crack = [((0.05, 0.55), (0.0, 0.42)), ((0.0, 0.42), (0.06, 0.3)), ((0.06, 0.3), (-0.02, 0.18)), ((0.0, 0.42), (-0.08, 0.38))]
    for o in strokes(crack, 0.02):
        flat_prism(o, 0.1, "glow", loc=gs, rot=(-8, 0, 6))
    for o in strokes([((-0.1, 0.5), (0.1, 0.5)), ((0, 0.58), (0, 0.4))], 0.025):  # simple carved cross (dark)
        flat_prism([(x - 0.0, z) for x, z in o], 0.1, "dark", loc=gs + q @ V((-0.0, -0.002, 0.0)), rot=(-8, 0, 6))
    # broken chunk on the ground + moss
    rock((-0.3, 0.2, 0.06), (0.08, 0.06, 0.05), "stone", seed=2)
    for k in range(5):
        ell(gs + q @ V((rr.uniform(-0.18, 0.18), -0.02, rr.uniform(0.02, 0.15))), (0.05, 0.03, 0.025), "moss", segs=8, rings=4)
    # spectral hand rising from the dirt, reaching up
    hb = V((-0.05, -0.12, 0.08))
    wrist = hb + V((0.0, -0.02, 0.32))
    cyl(hb, wrist, 0.06, "spirit", r2=0.055, verts=10, shade="smooth")
    palm = wrist + V((0, -0.01, 0.08))
    ell(palm, (0.09, 0.045, 0.1), "spirit", segs=12, rings=8)
    for k, (x, ang, L) in enumerate(((-0.06, -20, 0.13), (-0.02, -6, 0.16), (0.02, 5, 0.17), (0.06, 18, 0.14))):
        b = palm + V((x, 0, 0.08))
        d = V((math.sin(math.radians(ang)), -0.25, 1)).normalized()
        mid = b + d * L * 0.55
        tip = mid + (d + V((0, -0.45, 0))).normalized() * L * 0.45
        cyl(b, mid, 0.02, "spirit", verts=6, shade="smooth"); ell(mid, 0.02, "spirit", segs=6, rings=4)
        cone(mid, tip, 0.019, "spirit", verts=6)
    tube([palm + V((-0.09, 0, -0.02)), palm + V((-0.15, -0.03, 0.04)), palm + V((-0.17, -0.06, 0.1))], 0.02, "spirit", sides=6,
         taper=lambda t: 1 - 0.3 * t)
    ell(palm + V((0, -0.02, 0)), (0.05, 0.03, 0.05), "glow", segs=8, rings=5)
    # wisps spiralling up around the arm + motes
    for j in range(2):
        pts = [hb + V((0.13 * math.cos(t * 9 + j * 3), 0.1 * math.sin(t * 9 + j * 3), t * 0.6)) for t in [k / 16 for k in range(17)]]
        tube(pts, 0.01, "glow", sides=4, taper=lambda t: 1 - 0.8 * t)
    for k in range(16):
        a = rr.uniform(0, 6.28)
        ell(hb + V((math.cos(a) * rr.uniform(0.1, 0.35), math.sin(a) * rr.uniform(0.05, 0.2), rr.uniform(0.0, 0.7))),
            rr.uniform(0.008, 0.02), "glow", segs=6, rings=4)
    # dirt clods around the hole + green mist puffs
    for k in range(7):
        a = math.radians(k * 51)
        rock(hb + V((math.cos(a) * 0.12, math.sin(a) * 0.1, 0.0)), rr.uniform(0.025, 0.04), "dirt", seed=10 + k)
    for k in range(5):
        a = math.radians(k * 72 + 30)
        ell(hb + V((math.cos(a) * 0.2, math.sin(a) * 0.12, 0.04)), (0.1, 0.07, 0.035), "spirit", segs=8, rings=5)
    # grass tufts
    for k in range(8):
        a = rr.uniform(0, 6.28)
        tuft((math.cos(a) * 0.45, math.sin(a) * 0.35, 0.03), (0, 0, 1), "moss", n=4, length=0.07, r=0.012, seed=k)
    plight(palm + V((0, -0.2, 0.05)), "#90ff50", 22, 0.15)
    plight(hb + V((0, -0.1, 0.05)), "#70ff30", 8, 0.15)


# ====================================================================== rally: Rally Horn (prism)
def build_rally():
    mats({"ivory": ("#f4e8cc", 0.0, 0.45), "gold": ("#f0c050", 0.85, 0.3), "strap": ("#6a3a8a", 0.0, 0.7),
          "rock": ("#5d5578", 0.0, 0.85), "glow": ("#ffe890", 0.0, 0.2, "#ffc030", 5.0),
          "ring": ("#e2c8ff", 0.0, 0.2, "#b070ff", 4.0)})
    # horn arc
    def P(t):
        a = math.radians(200 - 150 * t)
        return V((0.35 * math.cos(a) + 0.05, -0.05 * t, 0.42 + 0.3 * math.sin(a) + 0.1 * t))
    n = 14
    pts = [P(k / (n - 1)) for k in range(n)]
    tube(pts, 0.11, "ivory", sides=12, taper=lambda t: 0.18 + 0.82 * t ** 2.2, caps=True)
    for t in (0.25, 0.55, 0.85):
        k = int(t * (n - 1))
        d = (pts[k + 1] - pts[k - 1]).normalized()
        torus(pts[k], 0.11 * (0.18 + 0.82 * (k / (n - 1)) ** 2.2) + 0.008, 0.012, "gold", rot=Q(V((0, 0, 1)).rotation_difference(d)),
              seg=14, rseg=4)
    bell, bd = pts[-1], (pts[-1] - pts[-2]).normalized()
    torus(bell, 0.115, 0.018, "gold", rot=Q(V((0, 0, 1)).rotation_difference(bd)), seg=18, rseg=5)
    lathe([(0.1, 0), (0.0, 0.01)], "glow", segs=16, loc=bell - bd * 0.01, axis=bd)
    lathe([(0.012, 0), (0.025, 0.03)], "gold", segs=8, loc=pts[0], axis=pts[0] - pts[1])
    # strap
    tube([pts[2] + V((0, 0, -0.01)), V((-0.1, 0.0, 0.15)), V((0.15, 0.02, 0.13)), pts[8] + V((0, 0, -0.03))], 0.012, "strap", sides=5)
    # resting rock
    rock((-0.02, 0.05, 0.08), (0.24, 0.2, 0.12), "rock", seed=3, sub=2)
    rock((0.25, 0.1, 0.05), (0.1, 0.09, 0.06), "rock", seed=5)
    # sound rings blasting out of the bell
    for k in range(4):
        c = bell + bd * (0.09 + k * 0.11)
        torus(c, 0.13 + k * 0.05, 0.012 - k * 0.0015, "ring" if k % 2 else "glow", rot=Q(V((0, 0, 1)).rotation_difference(bd)),
              seg=24, rseg=5)
    rr = random.Random(7)
    for k in range(12):
        p = bell + bd * rr.uniform(0.1, 0.45) + V((rr.uniform(-0.2, 0.2), rr.uniform(-0.1, 0.1), rr.uniform(-0.2, 0.2)))
        ell(p, rr.uniform(0.008, 0.018), "glow", segs=6, rings=4)
    plight(bell + bd * 0.2 + V((0, -0.2, 0)), "#ffc040", 20, 0.15)


# ====================================================================== frostsnap: Frost Snap (snowcone)
def build_frostsnap():
    mats({"snow": ("#eef7ff", 0.0, 0.6), "ice": ("#a8e6ff", 0.0, 0.08, "#5cc8ff", 1.4), "ice2": ("#dff6ff", 0.0, 0.05, "#9ae4ff", 0.8),
          "navy": ("#22406e", 0.0, 0.5), "glow": ("#c8f8ff", 0.0, 0.2, "#30d8ff", 6.0)})
    rr = random.Random(12)
    ell((0, 0, 0.0), (0.6, 0.5, 0.08), "snow", segs=20, rings=8)
    # two crescents of jagged crystals snapping shut toward the centre (like a closing jaw)
    for side in (-1, 1):
        for k in range(9):
            a = math.radians(-70 + k * 17.5)
            base = V((side * 0.42 * math.cos(a), 0.3 * math.sin(a), 0.02))
            tgt = V((0, 0, 0.42 + 0.12 * math.cos(a)))
            d = (tgt - base).normalized()
            L = rr.uniform(0.32, 0.5) * (1 - 0.35 * abs(math.sin(a)))
            crystal(base, d, L, rr.uniform(0.04, 0.06), "ice" if k % 2 else "ice2", sides=rr.choice((4, 5, 6)))
            crystal(base + V((side * 0.05, 0, 0)), d + V((side * 0.5, 0, 0.6)), L * 0.5, 0.03, "ice2", sides=4)
    # central burst
    c = V((0, -0.02, 0.42))
    ell(c, 0.06, "glow", segs=10, rings=6)
    for k in range(14):
        d = V((rr.uniform(-1, 1), rr.uniform(-0.6, 0.6), rr.uniform(-0.5, 1))).normalized()
        cone(c + d * 0.04, c + d * rr.uniform(0.12, 0.25), 0.018, "glow" if k % 3 == 0 else "ice2", verts=4, shade="flat")
    # flying shards + frost sparkles
    for k in range(16):
        a = rr.uniform(0, 6.28)
        p = V((math.cos(a) * rr.uniform(0.3, 0.6), math.sin(a) * rr.uniform(0.15, 0.35), rr.uniform(0.15, 0.85)))
        d = (p - c).normalized()
        crystal(p, d, rr.uniform(0.05, 0.1), 0.015, "ice2", sides=4)
    for k in range(18):
        p = V((rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.3), rr.uniform(0.05, 0.9)))
        for d in ((1, 0, 0), (0, 0, 1)):
            cyl(p - V(d) * 0.015, p + V(d) * 0.015, 0.004, "glow", verts=4)
    # ice shell crust at the base
    for k in range(10):
        a = math.radians(k * 36)
        rock((math.cos(a) * 0.5, math.sin(a) * 0.38, 0.04), (0.06, 0.05, 0.03), "navy" if k % 3 == 0 else "ice2", seed=k)
    plight(c + V((0, -0.2, 0)), "#40d8ff", 25, 0.15)


SPELLS = {
    "lash": ("prism", build_lash), "nap": ("prism", build_nap), "volcano": ("prism", build_volcano),
    "geyser": ("fizz", build_geyser), "firestorm": ("cinder", build_firestorm), "gravecall": ("gloom", build_gravecall),
    "rally": ("prism", build_rally), "frostsnap": ("snow", build_frostsnap),
}
CAM = {"lash": {"az": 10}, "rally": {"az": 15}, "nap": {"az": 12}, "gravecall": {"az": 20}, "frostsnap": {"az": 8}}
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
        print(f"SPELL {cid:9s} tris={tris:5d} mats={nm} h={H:.2f}")
        render(o, cid, realm)


run()
