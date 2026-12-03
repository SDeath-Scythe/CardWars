"""Lane Rumble: realm "Coralreach" (sunlit coral reef / tide pool) -- 6 creature models. Blender 4.2, background mode.

Run:   blender -b -P build_creatures_coral.py -- [ids ...] [--no-render] [--samples N] [--blend]
       (no ids = build all six: jelly crab eel octo tortoise kraken)
Writes: game/assets/creatures/<id>.glb  and  game/assets/cards/<id>.png  (384x288 portrait)
Then:  python3 make_sheet_coral.py  -> assets/creatures/contact_sheet_coral.png

Same pattern as build_creatures_extra.py: build_creatures.py is executed (minus its trailing main() call) so
helpers, material style, assembly, glTF export settings and the portrait recipe are identical. Only REALM gets a
"coral" entry and BUILDERS / CAM / POST are replaced. Conventions: 1 unit = 1 m, Z up, model faces -Y in Blender
(= +Z forward in glTF), origin at the feet.
"""
import os, math, random

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, "build_creatures.py")
_src = open(_BASE).read().rstrip()
assert _src.endswith("main()"), "build_creatures.py layout changed"
exec(compile(_src[: -len("main()")], _BASE, "exec"), globals())

Q = Quaternion
REALM["coral"] = ("#ff7fa0", "#8ff0e8")  # coral-pink backdrop, sea-teal rim light

# ====================================================================== CORALREACH palette
CORAL = {
    "coral": ("#ff7fa0", 0.0, 0.5),
    "teal": ("#2fb8b0", 0.0, 0.45),
    "sand": ("#f0dcae", 0.0, 0.8),
    "navy": ("#3a0f1e", 0.0, 0.6),   # deep wine-navy accent (pupils, mouths, ink)
    "glow": ("#ffe28a", 0.0, 0.3, "#ffb0c8", 4.0),
}


def spiral2(c, r0, r1, turns, z0, z1, n, phase=0.0, axis_out=None):
    """points of a flat-ish spiral around c (used for curling arm / tentacle tips)"""
    pts = []
    for k in range(n):
        t = k / (n - 1)
        a = phase + t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        pts.append(V(c) + V((math.cos(a) * r, math.sin(a) * r, z0 + (z1 - z0) * t)))
    return pts


def curl_arm(base, out_dir, length, r, m, lift=0.0, curl_up=True, sides=7, seed=0, cups=None):
    """tentacle: leaves base, runs along out_dir on/near the ground, ends in a curl (vertical plane)"""
    rr = random.Random(seed)
    d = V((out_dir[0], out_dir[1], 0)).normalized()
    base = V(base)
    pts = [base]
    n = 7
    for k in range(1, n):
        t = k / (n - 1)
        p = base + d * length * 0.7 * t
        p.z = base.z * (1 - t) ** 1.6 + 0.03 + lift * math.sin(t * math.pi) + rr.uniform(-0.01, 0.01)
        pts.append(p)
    # curl in the plane spanned by d and Z
    end = pts[-1]
    cr = length * 0.12
    cc = end + V((0, 0, cr)) if curl_up else end
    for k in range(1, 9):
        a = -math.pi / 2 + k * (1.5 * math.pi / 8)
        rad = cr * (1 - 0.45 * k / 8)
        pts.append(cc + d * math.cos(a) * rad + V((0, 0, math.sin(a) * rad)))
    tube(pts, r, m, sides=sides, taper=lambda t: max(0.12, 1.0 - 0.9 * t))
    if cups:
        for k in range(2, n):
            p = pts[k]
            ell(p + V((0, 0, -r * 0.55 * (1 - k / n))), (r * 0.35, r * 0.35, r * 0.15), cups, segs=6, rings=3)
    return pts


# ====================================================================== jelly: Drift Jelly (1-cost)
def build_jelly():
    mats({"bell": ("#ff8fb0", 0.0, 0.25, "#ff6f9a", 0.6, 0.78), "inner": ("#ffd0dc", 0.0, 0.35),
          "frill": ("#ff7fa0", 0.0, 0.4), "navy": CORAL["navy"], "glow": ("#fff0b0", 0.0, 0.3, "#ff9ac0", 5.0),
          "teal": CORAL["teal"]})
    bc = V((0, 0, 0.5))
    # rippled dome bell
    lathe([(0.0, 0.0), (0.24, 0.0), (0.28, 0.04), (0.28, 0.12), (0.24, 0.22), (0.15, 0.3), (0, 0.33)], "bell", segs=24,
          loc=bc, shade="smooth", zfunc=lambda k, i: (0.025 * math.sin(i * math.pi / 2) if k <= 1 else 0.0))
    # glowing heart pattern inside (four lobes) + soft core
    ell(bc + V((0, 0, 0.12)), (0.14, 0.14, 0.1), "inner", segs=14, rings=8)
    for k in range(4):
        a = math.radians(45 + k * 90)
        ell(bc + V((math.cos(a) * 0.08, math.sin(a) * 0.08, 0.17)), (0.05, 0.05, 0.035), "glow", segs=8, rings=5)
    # scalloped hem
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        ell(bc + V((0.27 * math.cos(a), 0.27 * math.sin(a), 0.01)), (0.045, 0.045, 0.025), "frill", segs=8, rings=4)
    # cute face on the bell front
    R = (0.295, 0.295, 0.34)
    fcen = bc + V((0, 0, 0.0))
    mirror(lambda s: decal(circle2d(0.042, 10, sz=1.25), "navy", fcen, R, az=26 * s, el=16, out=0.008, inn=0.04))
    mirror(lambda s: decal(circle2d(0.014, 6), "glow", fcen + V((0, 0, 0.012)), R, az=22 * s, el=22, out=0.014, inn=0.04, cuts=0))
    mirror(lambda s: decal(circle2d(0.02, 8, sz=0.6), "frill", fcen, R, az=40 * s, el=10, out=0.006, inn=0.03, cuts=0))
    mpts = [(math.cos(math.radians(a)) * 0.03, -0.01 + 0.018 * math.sin(math.radians(a))) for a in range(200, 341, 28)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.011):
        decal(o, "navy", fcen + V((0, 0, 0.06)), R, az=0, el=6, out=0.008, cuts=0)
    # frilly oral arms (thick, wavy) + long thin trailing tentacles to the ground
    for k in range(4):
        a = math.radians(k * 90 + 20)
        d = V((math.cos(a), math.sin(a), 0))
        pts = [bc + d * 0.05 + V((0, 0, 0.0))]
        for j in range(1, 6):
            t = j / 5
            pts.append(bc + d * (0.06 + 0.04 * math.sin(t * 7 + k)) + V((0.03 * math.sin(t * 9 + k), 0.03 * math.cos(t * 8 + k), -0.34 * t)))
        tube(pts, 0.035, "frill", sides=6, taper=lambda t: 1.0 - 0.6 * t)
        for j in (1, 3):
            ell(pts[j], (0.045, 0.045, 0.02), "inner", segs=8, rings=4)
    for k in range(10):
        a = 2 * math.pi * (k + 0.25) / 10
        d = V((math.cos(a), math.sin(a), 0))
        start = bc + d * 0.22
        pts = []
        for j in range(8):
            t = j / 7
            sway = 0.05 * math.sin(t * 5 + k * 1.3)
            pts.append(start + d * (0.04 * t + sway) + V((-d.y * sway * 0.6, d.x * sway * 0.6, -0.48 * t)))
        tube(pts, 0.012, "bell" if k % 2 else "frill", sides=5, taper=lambda t: 1.0 - 0.7 * t)
    # little rising bubbles
    rr = random.Random(4)
    for k in range(7):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * rr.uniform(0.3, 0.38), math.sin(a) * rr.uniform(0.2, 0.3), rr.uniform(0.25, 0.85)),
            rr.uniform(0.014, 0.028), "glow" if k % 3 == 0 else "teal", segs=8, rings=5)


# ====================================================================== crab: Shellback Crab
def build_crab():
    mats({"shell": ("#e85868", 0.0, 0.4), "plate": ("#ff9fae", 0.0, 0.45), "claw": ("#ff7f6a", 0.0, 0.45),
          "cream": ("#fff1d8", 0.0, 0.5), "navy": CORAL["navy"], "sand": CORAL["sand"], "teal": CORAL["teal"],
          "glow": CORAL["glow"]})
    bc = V((0, 0.04, 0.3))
    # underbody
    ell(bc + V((0, -0.02, -0.04)), (0.27, 0.22, 0.12), "cream", segs=16, rings=8)
    # oversized armoured shell: ribbed dome with plate ridges, spikes and barnacles
    SC = bc + V((0, 0.06, 0.08))
    pumpkin(SC, 0.38, 0.27, "shell", ribs=7, spr=4, rings=12, groove=0.2, rot=(-8, 0, 0), dimple=0.15)
    torus(SC + V((0, 0, -0.02)), 0.35, 0.04, "plate", seg=24, rseg=6, scale=(1.0, 1.0, 1.0))
    for k in range(7):
        a = 2 * math.pi * k / 7 + math.pi / 7
        d = V((math.cos(a), math.sin(a), 0))
        cone(SC + d * 0.25 + V((0, 0, 0.17)), SC + d * 0.37 + V((0, 0, 0.32)), 0.045, "plate", verts=6, shade="flat")
    cone(SC + V((0, 0.03, 0.24)), SC + V((0, 0.05, 0.42)), 0.06, "plate", verts=6, shade="flat")
    for k, (az, el) in enumerate(((60, 30), (150, 45), (-120, 35), (-40, 55), (110, 15))):
        p = SC + surf_dir(az, el) * 0.3
        lathe([(0.04, 0), (0.035, 0.03), (0.018, 0.035), (0.0, 0.02)], "sand", segs=7, loc=p, axis=surf_dir(az, el), shade="flat")
    # little sea-anemone tuft on the shell top
    for k in range(6):
        a = math.radians(k * 60)
        tube([SC + V((-0.12, 0.1, 0.25)), SC + V((-0.12 + 0.05 * math.cos(a), 0.1 + 0.05 * math.sin(a), 0.33))], 0.014,
             "teal", sides=5, taper=lambda t: 1 - 0.5 * t)
    ell(SC + V((-0.12, 0.1, 0.26)), 0.03, "glow", segs=8, rings=5)
    # eyes on stalks peeking from under the front rim
    def eye(s):
        b = bc + V((0.07 * s, -0.18, 0.02))
        e = bc + V((0.1 * s, -0.27, 0.2))
        cyl(b, e, 0.022, "claw", verts=6, shade="smooth")
        ell(e, 0.045, "cream", segs=10, rings=8)
        ell(e + V((0, -0.03, 0.005)), (0.025, 0.02, 0.028), "navy", segs=8, rings=6)
        ell(e + V((0.008 * s, -0.045, 0.015)), 0.008, "cream", segs=4, rings=3)
    mirror(eye)
    decal(jagged_mouth(0.05, 0.025, teeth=2, tooth=0.01, smile=0.01), "navy", bc + V((0, -0.02, -0.04)), (0.27, 0.22, 0.12),
          az=0, el=5, out=0.006, cuts=0)
    # 3 walking legs a side
    for s in (-1, 1):
        for k, y in enumerate((-0.06, 0.06, 0.18)):
            hip = bc + V((0.22 * s, y, -0.04))
            knee = V((0.42 * s, y + 0.04 * k, 0.24))
            foot = V((0.5 * s, y + 0.08 * k, 0.0))
            cyl(hip, knee, 0.03, "claw", r2=0.026, verts=7, shade="smooth")
            ell(knee, 0.03, "claw", segs=6, rings=4)
            cone(knee, foot, 0.026, "claw", verts=7, shade="smooth")
    # big claws
    def claw(s, raised):
        sh = bc + V((0.2 * s, -0.16, 0.0))
        el_ = V((0.38 * s + 0.06 * raised * s, -0.3, 0.22 + 0.08 * raised))
        cyl(sh, el_, 0.045, "claw", r2=0.05, verts=8, shade="smooth")
        ell(el_, 0.055, "claw", segs=8, rings=6)
        pc = V((0.38 * s + 0.12 * raised * s, -0.46, 0.28 + 0.14 * raised))
        cyl(el_, pc, 0.05, "claw", r2=0.06, verts=8, shade="smooth")
        ell(pc, (0.11, 0.13, 0.09), "claw", rot=(-30 + 30 * raised, 0, 0), segs=14, rings=8)
        q = rotq((-30 + 30 * raised, 0, 0))
        top = pc + q @ V((0, -0.11, 0.04))
        lathe([(0.065, 0), (0.055, 0.06), (0.03, 0.13), (0, 0.17)], "claw", segs=8, loc=top,
              axis=q @ V((0.1 * s, -1, 0.45)), shade="smooth", scale=(1.0, 0.7, 1.0))
        lathe([(0.05, 0), (0.04, 0.05), (0.02, 0.1), (0, 0.13)], "claw", segs=8, loc=pc + q @ V((0, -0.1, -0.04)),
              axis=q @ V((0.1 * s, -1, -0.35)), shade="smooth", scale=(1.0, 0.7, 1.0))
        for k in range(3):
            cone(top + q @ V((0, -0.03 - 0.035 * k, -0.02)), top + q @ V((0, -0.035 - 0.035 * k, -0.06)), 0.012, "cream",
                 verts=4, shade="flat")
        decal(circle2d(0.03, 8), "plate", pc, (0.11, 0.13, 0.09), az=90 * s, el=20, out=0.01, cuts=0)
    claw(1, 1)
    claw(-1, 0)
    # sand puffs around the feet
    rr = random.Random(2)
    for k in range(6):
        a = math.radians(k * 60 + 30)
        ell((math.cos(a) * 0.48, math.sin(a) * 0.4, 0.015), (rr.uniform(0.04, 0.06),) * 2 + (0.025,), "sand", segs=8, rings=4)


# ====================================================================== eel: Volt Eel
def build_eel():
    mats({"skin": ("#1f3a5c", 0.0, 0.35), "belly": ("#4fd0c4", 0.0, 0.4), "fin": ("#2fb8b0", 0.0, 0.4),
          "navy": CORAL["navy"], "glow": ("#fff28a", 0.0, 0.25, "#ffe030", 5.0),
          "cyan": ("#a8fff8", 0.0, 0.25, "#30fff0", 5.0), "cream": ("#fff6e0", 0.0, 0.4)})
    # coiled body: tail tip outside, spiralling up & inwards, then the neck rears up to face -Y
    pts = []
    N = 30
    for k in range(N):
        t = k / (N - 1)
        a = math.radians(-60) + t * 1.75 * 2 * math.pi
        r = 0.36 - 0.18 * t
        pts.append(V((math.cos(a) * r, math.sin(a) * r + 0.04, 0.07 + 0.22 * t ** 1.5)))
    last = pts[-1]
    neck = [last + V((0.0, -0.04, 0.16)), V((0.0, -0.1, 0.62)), V((0.0, -0.18, 0.8)), V((0.0, -0.24, 0.86))]
    body = pts + neck
    nb = len(body)
    tap = lambda t: 0.25 + 0.75 * min(1.0, t * 2.2)
    tube(body, 0.075, "skin", sides=10, taper=tap)
    # electric stripes: rings around the body, alternating yellow / cyan
    for k in range(3, nb - 2, 2):
        p = body[k]
        d = (body[k + 1] - body[k - 1]).normalized()
        t = k / (nb - 1)
        torus(p, 0.075 * tap(t) * 0.97, 0.016, "glow" if (k // 2) % 2 else "cyan", rot=look_q(d), seg=12, rseg=4)
    # dorsal fin ridge along the upper body
    for k in range(6, nb - 1, 2):
        p = body[k]
        d = (body[k + 1] - body[k - 1]).normalized()
        up = V((0, 0, 1)) - d * d.z
        up = up.normalized() if up.length > 1e-3 else V((0, 1, 0))
        t = k / (nb - 1)
        cone(p + up * 0.06 * tap(t), p + up * (0.06 * tap(t) + 0.06) - d * 0.04, 0.022, "fin", verts=4, shade="flat")
    # head
    hc = V((0.0, -0.3, 0.88))
    HR = (0.11, 0.17, 0.1)
    ell(hc, HR, "skin", rot=(-8, 0, 0), segs=16, rings=10)
    ell(hc + V((0, -0.03, -0.05)), (0.09, 0.14, 0.05), "belly", rot=(-8, 0, 0), segs=12, rings=6)
    # open jaw with little fangs
    ell(hc + V((0, -0.08, -0.08)), (0.08, 0.1, 0.03), "skin", rot=(14, 0, 0), segs=12, rings=6)
    ell(hc + V((0, -0.1, -0.055)), (0.065, 0.08, 0.02), "navy", rot=(6, 0, 0), segs=10, rings=5)
    mirror(lambda s: cone(hc + V((0.045 * s, -0.15, -0.04)), hc + V((0.045 * s, -0.155, -0.08)), 0.012, "cream", verts=4, shade="flat"))
    mirror(lambda s: decal(angry_eye(0.06, 0.045, s), "cyan", hc, HR, az=35 * s, el=18, out=0.012, inn=0.04))
    # side fins + glowing whisker barbels
    mirror(lambda s: ell(hc + V((0.12 * s, 0.08, -0.03)), (0.07, 0.04, 0.012), "fin", rot=(0, 25 * s, 30 * s), segs=8, rings=4))
    mirror(lambda s: tube([hc + V((0.06 * s, -0.12, -0.02)), hc + V((0.14 * s, -0.18, -0.05)), hc + V((0.2 * s, -0.16, 0.02))],
                          0.008, "glow", sides=4))
    # crackling arcs around the head
    rr = random.Random(11)
    for k in range(5):
        a = math.radians(k * 72 + 15)
        p = hc + V((math.cos(a) * 0.2, math.sin(a) * 0.15 - 0.02, rr.uniform(-0.05, 0.12)))
        q = [p]
        d = V((math.cos(a), math.sin(a), 0.4)).normalized()
        for j in range(3):
            side = d.cross(V((0, 0, 1))).normalized()
            q.append(q[-1] + d * 0.05 + side * 0.03 * (1 if j % 2 else -1))
        tube(q, 0.01, "glow" if k % 2 else "cyan", sides=4, shade="flat", taper=lambda t: 1 - 0.7 * t)
    for k in range(6):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * 0.45, math.sin(a) * 0.38, rr.uniform(0.1, 0.6)), 0.018, "cyan" if k % 2 else "glow",
            segs=4, rings=2, shade="flat")


# ====================================================================== octo: Ink Octopus
def build_octo():
    mats({"skin": ("#c25a9a", 0.0, 0.4), "light": ("#f2a0c8", 0.0, 0.45), "spot": ("#8a3a7a", 0.0, 0.5),
          "cream": ("#fff0f4", 0.0, 0.4), "navy": CORAL["navy"], "ink": ("#3a1a3e", 0.0, 0.55),
          "glow": ("#ffe8a0", 0.0, 0.3, "#ff9ad0", 4.0)})
    hc = V((0, 0.06, 0.62))
    MR = (0.26, 0.25, 0.3)
    # bulbous mantle tilted back
    ell(hc + V((0, 0.08, 0.06)), MR, "skin", rot=(-18, 0, 0), segs=20, rings=12)
    for k, (az, el, r) in enumerate(((150, 30, 0.04), (-140, 40, 0.035), (100, 50, 0.03), (-90, 20, 0.04), (180, 60, 0.03),
                                     (60, 55, 0.025), (-50, 60, 0.03))):
        decal(circle2d(r, 10), "spot", hc + V((0, 0.08, 0.06)), MR, az=az, el=el, out=0.01, inn=0.04, cuts=0)
    # face / head
    fc = hc + V((0, -0.08, -0.12))
    FR = (0.22, 0.18, 0.17)
    ell(fc, FR, "skin", segs=16, rings=10)
    # big eyes with lids
    def eye(s):
        e = fc + V((0.1 * s, -0.165, 0.05))
        ell(e, (0.065, 0.05, 0.07), "cream", segs=12, rings=8)
        ell(e + V((0.0, -0.04, -0.005)), (0.035, 0.02, 0.045), "navy", segs=10, rings=6)
        ell(e + V((0.012 * s, -0.056, 0.02)), 0.01, "cream", segs=4, rings=3)
        ell(e + V((0, 0.0, 0.045)), (0.075, 0.055, 0.03), "light", rot=(-15, 10 * s, 0), segs=10, rings=5)
    mirror(eye)
    # little funnel mouth puffing ink
    cyl(fc + V((-0.12, -0.08, -0.08)), fc + V((-0.2, -0.12, -0.06)), 0.03, "light", r2=0.035, verts=8, shade="smooth")
    torus(fc + V((-0.2, -0.12, -0.06)), 0.035, 0.01, "skin", rot=(90, 0, 60), seg=10, rseg=4)
    smoke_pts = [(-0.3, -0.12, 0.56, 0.06), (-0.4, -0.12, 0.66, 0.08), (-0.5, -0.06, 0.8, 0.1), (-0.42, 0.0, 0.88, 0.07),
                 (-0.58, -0.1, 0.92, 0.07), (-0.34, -0.06, 0.5, 0.04)]
    for x, y, z, r in smoke_pts:
        ell((x, y, z), (r, r * 0.9, r * 0.85), "ink", segs=10, rings=6)
    for x, y, z, r in ((-0.5, -0.14, 1.02, 0.025), (-0.62, -0.02, 0.76, 0.02)):
        ell((x, y, z), r, "ink", segs=6, rings=4)
    # 8 curling arms; front pair raised, others sprawling and curling
    for k in range(8):
        a = math.radians(k * 45 + 22.5 - 90)  # starts at -Y
        d = (math.cos(a), math.sin(a))
        base = hc + V((d[0] * 0.13, d[1] * 0.13, -0.28))
        lift = 0.15 if k in (0, 7) else 0.04
        curl_arm(base, d, 0.62 if k in (0, 7) else 0.55, 0.06, "skin", lift=lift, curl_up=True, seed=k, cups="light")
    ell(hc + V((0, 0, -0.3)), (0.2, 0.2, 0.08), "skin", segs=16, rings=8)
    # a couple of glowing spots on the brow
    mirror(lambda s: decal(circle2d(0.018, 8), "glow", fc, FR, az=45 * s, el=45, out=0.01, cuts=0))


# ====================================================================== tortoise: Reef Tortoise
def build_tortoise():
    mats({"shell": ("#2f8a7a", 0.0, 0.5), "scute": ("#58b8a0", 0.0, 0.45), "rim": ("#e8d0a0", 0.0, 0.6),
          "skin": ("#7fb8a0", 0.0, 0.55), "coral": CORAL["coral"], "coral2": ("#ffb070", 0.0, 0.5),
          "purple": ("#b070d0", 0.0, 0.5), "navy": CORAL["navy"], "cream": ("#fff6e6", 0.0, 0.4),
          "glow": ("#ffe8a0", 0.0, 0.3, "#ff8fb0", 4.0)})
    rr = random.Random(21)
    SC = V((0, 0.05, 0.3))
    SR = (0.5, 0.6, 0.36)
    # domed shell + rim + hexagonal scutes
    ell(SC, SR, "shell", segs=24, rings=14)
    torus(SC + V((0, 0, -0.02)), 0.5, 0.05, "rim", seg=28, rseg=6, scale=(1.0, 1.2, 1.0))
    SD = (SR[0] * 0.99, SR[1] * 0.99, SR[2] * 0.99)
    hexo = circle2d(0.11, 6)
    decal(hexo, "scute", SC, SD, az=0, el=90, out=0.012, inn=0.04)
    for k in range(6):
        decal(hexo, "scute", SC, SD, az=k * 60 + 30, el=48, out=0.012, inn=0.04)
    for k in range(10):
        decal(circle2d(0.08, 6), "scute", SC, SD, az=k * 36, el=14, out=0.012, inn=0.04)
    ell(SC + V((0, 0, -0.16)), (0.48, 0.58, 0.1), "rim", segs=20, rings=6)  # plastron
    # head + neck stretching forward
    cyl(SC + V((0, -0.45, -0.06)), V((0, -0.72, 0.36)), 0.11, "skin", r2=0.09, verts=10, shade="smooth")
    hc = V((0, -0.8, 0.42))
    HR = (0.15, 0.17, 0.13)
    ell(hc, HR, "skin", segs=16, rings=10)
    ell(hc + V((0, -0.14, -0.03)), (0.08, 0.05, 0.05), "rim", segs=10, rings=6)  # beak
    mirror(lambda s: ell(hc + V((0.09 * s, -0.1, 0.04)), (0.04, 0.03, 0.045), "cream", segs=10, rings=6))
    mirror(lambda s: ell(hc + V((0.1 * s, -0.125, 0.045)), (0.022, 0.012, 0.028), "navy", segs=8, rings=5))
    mirror(lambda s: ell(hc + V((0.09 * s, -0.11, 0.085)), (0.05, 0.03, 0.015), "skin", rot=(-10, 15 * s, 0), segs=8, rings=4))
    mpts = [(math.cos(math.radians(a)) * 0.05, -0.04 + 0.02 * math.sin(math.radians(a))) for a in range(200, 341, 28)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.012):
        decal(o, "navy", hc, HR, az=0, el=-10, out=0.008, cuts=0)
    for k in range(5):
        decal(circle2d(0.02, 6), "scute", hc, HR, az=rr.uniform(-60, 60), el=rr.uniform(30, 70), out=0.008, cuts=0)
    # flippers (front big, rear small), planted on the ground
    mirror(lambda s: ell(V((0.5 * s, -0.32, 0.08)), (0.32, 0.13, 0.05), "skin", rot=(0, -10 * s, -30 * s), segs=14, rings=6))
    mirror(lambda s: ell(V((0.4 * s, 0.5, 0.06)), (0.17, 0.1, 0.04), "skin", rot=(0, -10 * s, 35 * s), segs=12, rings=6))
    cone(SC + V((0, 0.6, -0.12)), V((0, 0.86, 0.05)), 0.06, "skin", verts=8)
    # coral garden on the shell
    top = SC + V((0, 0, SR[2]))

    def branch(base, d, L, r, m, depth, seed):
        r_ = random.Random(seed)
        d = V(d).normalized()
        end = V(base) + d * L
        cyl(base, end, r, m, r2=r * 0.8, verts=6, shade="smooth")
        ell(end, r * 0.95, m, segs=6, rings=4)
        if depth > 0:
            for j in range(2):
                nd = d + V((r_.uniform(-0.8, 0.8), r_.uniform(-0.8, 0.8), 0.3))
                branch(end, nd, L * 0.7, r * 0.75, m, depth - 1, seed * 3 + j + 1)
    branch(top + V((0.05, 0.05, -0.04)), (0.1, 0.0, 1), 0.24, 0.05, "coral", 3, 1)
    branch(top + V((-0.22, 0.2, -0.1)), (-0.5, 0.3, 1), 0.2, 0.042, "coral2", 2, 7)
    branch(top + V((0.25, 0.25, -0.12)), (0.5, 0.3, 1), 0.18, 0.04, "coral", 2, 13)
    # brain coral dome
    bp = top + V((-0.22, -0.12, -0.08))
    pumpkin(bp, 0.15, 0.11, "purple", ribs=9, spr=3, rings=8, groove=0.25, dimple=0.1)
    # fan coral (flat lacy disc)
    flat_prism([(math.cos(math.radians(a)) * 0.17, 0.02 + math.sin(math.radians(a)) * 0.17 * (1 + 0.15 * math.sin(a * 0.2)))
                for a in range(0, 181, 15)] + [(0.0, -0.02)], 0.02, "coral2", loc=top + V((0.24, -0.15, -0.12)),
               rot=(0, -20, 30))
    # tube sponges + anemones
    for k, (x, y, h) in enumerate(((-0.32, 0.0, 0.14), (-0.28, 0.06, 0.1), (0.05, 0.35, 0.12))):
        p = top + V((x, y, -0.16 if abs(x) > 0.25 else -0.12))
        lathe([(0.035, 0), (0.04, h), (0.028, h), (0.024, 0.02)], "coral2" if k == 2 else "purple", segs=8, loc=p,
              shade="smooth")
    for k, (x, y) in enumerate(((0.12, -0.3), (-0.08, 0.3))):
        p = top + V((x, y, -0.1))
        ell(p, 0.04, "glow", segs=8, rings=5)
        for j in range(7):
            a = math.radians(j * 51)
            tube([p, p + V((math.cos(a) * 0.06, math.sin(a) * 0.06, 0.07))], 0.012, "coral", sides=4, taper=lambda t: 1 - 0.5 * t)
    for k in range(5):  # little glowing polyps
        a = rr.uniform(0, 6.28)
        ell(SC + surf_dir(math.degrees(a), rr.uniform(25, 60)) * 0.42 + V((0, 0, 0.03)), 0.02, "glow", segs=6, rings=4)


# ====================================================================== kraken: Abyss Kraken (boss)
def build_kraken():
    mats({"skin": ("#1c2550", 0.0, 0.4), "under": ("#3a0f1e", 0.0, 0.5), "spot": ("#ff7fa0", 0.0, 0.4, "#ff5f88", 1.6),
          "cups": ("#ff9fb8", 0.0, 0.45), "water": ("#2fc8c0", 0.0, 0.15, "#20a8a0", 0.4, 0.85),
          "foam": ("#f0fffc", 0.0, 0.5), "cream": ("#ffeef2", 0.0, 0.35),
          "glow": ("#ffc0d0", 0.0, 0.25, "#ff5f88", 6.0)})
    rr = random.Random(5)
    # churning water pool at the base
    lathe([(0.0, 0.0), (0.8, 0.0), (0.82, 0.03), (0.6, 0.06), (0, 0.06)], "water", segs=28, shade="smooth",
          zfunc=lambda k, i: (0.02 * math.sin(i * 1.3) if k in (2, 3) else 0.0))
    for k in range(26):
        a = 2 * math.pi * k / 26 + rr.uniform(-0.05, 0.05)
        r = rr.uniform(0.6, 0.78)
        ell((math.cos(a) * r, math.sin(a) * r, 0.06), (rr.uniform(0.04, 0.07),) * 2 + (0.03,), "foam", segs=8, rings=4)
    # tall squid mantle rising out of the water, leaning slightly back
    MC = V((0, 0.12, 0.2))
    mantle = lathe([(0.34, 0.0), (0.4, 0.25), (0.4, 0.55), (0.34, 0.85), (0.24, 1.1), (0.12, 1.3), (0, 1.38)], "skin",
                   segs=22, loc=MC, axis=(0, 0.18, 1), shade="smooth")
    ax = V((0, 0.18, 1)).normalized()
    # fins at the top of the mantle
    def fin(s):
        o = [(0.0, 0.0), (0.34, 0.26), (0.0, 0.56)]
        o = [(x * s, z) for x, z in o] if s > 0 else [(x * s, z) for x, z in reversed(o)]
        flat_prism(o, 0.035, "skin", loc=MC + ax * 0.82 + V((0.1 * s, 0.05, 0)), rot=(12, 0, 0), shade="auto")
        ell(MC + ax * 1.08 + V((0.4 * s, 0.07, 0)), 0.03, "spot", segs=8, rings=5)
    mirror(fin)
    # glowing coral spots down the mantle
    for k in range(14):
        h = rr.uniform(0.35, 1.2)
        az = rr.uniform(-170, 170)
        if abs(az) < 50 and h < 0.7:
            continue
        rad = 0.4 - 0.25 * max(0, h - 0.55) / 0.75
        c = MC + ax * h
        d = V((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
        ell(c + d * (rad * 0.97), (0.035, 0.035, 0.035), "spot", segs=8, rings=5)
    # huge glowing eyes with heavy brows
    E = MC + ax * 0.42
    def eye(s):
        e = E + V((0.2 * s, -0.33, 0.02))
        ell(e, (0.15, 0.09, 0.14), "under", segs=14, rings=8)
        ell(e + V((0.0, -0.055, 0.0)), (0.12, 0.055, 0.11), "glow", segs=14, rings=8)
        ell(e + V((0.0, -0.1, 0.0)), (0.03, 0.015, 0.085), "under", segs=8, rings=6)
        ell(e + V((-0.02 * s, -0.05, 0.12)), (0.17, 0.07, 0.045), "skin", rot=(0, 22 * s, 0), segs=10, rings=5)
    mirror(eye)
    # tentacles: two big ones rising and curling, others arching out of the water
    def tentacle(a_deg, reach, height, r, curl_dir, seed):
        a = math.radians(a_deg)
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0)) * curl_dir
        base = V((d.x * 0.32, d.y * 0.32 + 0.12, 0.08))
        pts = [base]
        for j in range(1, 8):
            t = j / 7
            pts.append(base + d * reach * t + V((0, 0, height * math.sin(t * math.pi * 0.85))) + side * 0.06 * math.sin(t * 3))
        end = pts[-1]
        cr = 0.14 * r / 0.09
        cc = end + V((0, 0, cr))
        for j in range(1, 9):
            ang = -math.pi / 2 + j * (1.6 * math.pi / 8)
            rad = cr * (1 - 0.5 * j / 8)
            pts.append(cc + d * math.cos(ang) * rad + V((0, 0, math.sin(ang) * rad)))
        tube(pts, r, "skin", sides=9, taper=lambda t: max(0.1, 1.0 - 0.9 * t))
        for j in range(1, 7):
            t = j / 15
            p = pts[j]
            ell(p + V((0, 0, -r * (1 - t) * 0.7)) - d * 0.0, (r * 0.38, r * 0.38, r * 0.2), "cups", segs=6, rings=3)
        # water splash where it breaks the surface
        ell(base + d * 0.06 + V((0, 0, 0.0)), (0.11, 0.11, 0.04), "foam", segs=10, rings=4)
    tentacle(-60, 0.55, 0.85, 0.1, 1, 1)     # front right, rearing high
    tentacle(-125, 0.55, 0.65, 0.095, -1, 2)  # front left
    tentacle(10, 0.6, 0.35, 0.085, 1, 3)
    tentacle(170, 0.6, 0.4, 0.085, -1, 4)
    tentacle(-95, 0.62, 0.15, 0.075, 1, 5)
    tentacle(60, 0.5, 0.3, 0.07, -1, 6)
    tentacle(125, 0.5, 0.25, 0.07, 1, 7)
    # spray droplets
    for k in range(12):
        a = rr.uniform(0, 6.28)
        r = rr.uniform(0.45, 0.85)
        ell((math.cos(a) * r, math.sin(a) * r * 0.8, rr.uniform(0.12, 0.5)), rr.uniform(0.015, 0.03),
            "foam" if k % 3 else "water", segs=6, rings=4)


BUILDERS = {
    "jelly": ("coral", build_jelly), "crab": ("coral", build_crab), "eel": ("coral", build_eel),
    "octo": ("coral", build_octo), "tortoise": ("coral", build_tortoise), "kraken": ("coral", build_kraken),
}
POST = {}
CAM = {"eel": {"az": 24}, "tortoise": {"az": 38}, "kraken": {"az": 22}}

main()
