"""Lane Rumble: 6 extra creature models (snapper, yeti, rocket, drake, bard, mimic). Blender 4.2, background mode.

Run:   blender -b -P build_creatures_extra.py -- [ids ...] [--no-render] [--samples N] [--blend]
       (no ids = build all six)
Writes: game/assets/creatures/<id>.glb  and  game/assets/cards/<id>.png  (384x288 portrait)

All helpers, material style, assembly, glTF export settings and the portrait recipe are taken verbatim from
build_creatures.py: its source is executed here (minus its trailing main() call), so the two scripts can never
drift apart. Only BUILDERS / CAM / POST are replaced. Same conventions: 1 unit = 1 m, Z up, model faces -Y in
Blender (= +Z forward in glTF), origin at the feet.
"""
import os, math, random

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.path.join(_HERE, "build_creatures.py")
_src = open(_BASE).read().rstrip()
assert _src.endswith("main()"), "build_creatures.py layout changed"
exec(compile(_src[: -len("main()")], _BASE, "exec"), globals())

Q = Quaternion


def zrot_to(dx, dy):
    """Euler Z angle (deg) that turns local +Y towards (dx, dy)."""
    return math.degrees(math.atan2(-dx, dy))


# ====================================================================== GOURD: Vine Snapper
def build_snapper():
    mats({"orange": GOURD["orange"], "green": GOURD["green"], "leaf": ("#5fa83a", 0.0, 0.55),
          "mouth": ("#b8283a", 0.0, 0.6), "cream": ("#fff1cf", 0.0, 0.4), "glow": GOURD["glow"]})
    bc = V((0, 0.04, 0.3))
    pumpkin(bc, 0.24, 0.19, "orange", ribs=8, spr=4, rings=12)
    # leafy legs: stalk + big leaf foot pointing outwards
    for sx, sy in ((1, -1), (-1, -1), (1, 1), (-1, 1)):
        hip = bc + V((0.15 * sx, 0.1 * sy, -0.08))
        foot = V((0.28 * sx, 0.04 + 0.24 * sy, 0.03))
        cyl(hip, foot + V((0, 0, 0.02)), 0.042, "green", r2=0.032, verts=7, shade="smooth")
        ang = zrot_to(sx * 0.6, sy)
        ell(foot + V((0.03 * sx, 0.05 * sy, 0)), (0.075, 0.13, 0.025), "leaf", rot=(0, 0, ang), segs=10, rings=6)
        ell(hip + V((0.03 * sx, 0.02 * sy, 0.03)), (0.06, 0.1, 0.02), "leaf", rot=(25 * sy, -30 * sx, ang), segs=8, rings=5)
    # leaf collar on top of the pumpkin
    top = bc + V((0, 0, 0.17))
    for k in range(6):
        a = math.radians(k * 60 + 15)
        d = V((math.cos(a), math.sin(a), 0))
        ell(top + d * 0.1, (0.05, 0.11, 0.016), "leaf", rot=(-25, 0, zrot_to(d.x, d.y)), segs=8, rings=5)
    # vine neck with a curl
    H = V((0, 0.08, 0.62))
    tube([top - V((0, 0, 0.03)), V((0, 0.06, 0.52)), V((0, 0.1, 0.58)), H + V((0, 0.02, 0.0))], 0.05, "green", sides=7,
         taper=lambda t: 1.0 - 0.25 * t)
    curl = [V((0.04 + 0.05 * math.cos(t * 5) * (1 - t * 0.6), 0.1 + 0.05 * math.sin(t * 5) * (1 - t * 0.6), 0.52 - 0.05 * t))
            for t in [k / 12 for k in range(13)]]
    tube([V((0.0, 0.08, 0.53))] + curl, 0.012, "green", sides=5)

    # snapping trap head: two clam-like jaws hinged at the back, teeth on the rims
    def jaw(ang, up):
        q = Q(V((1, 0, 0)), math.radians(ang))
        L = lambda p: H + q @ V(p)
        ell(L((0, -0.17, -0.035 * up)), (0.17, 0.2, 0.07), "green", rot=q, segs=16, rings=10)
        ell(L((0, -0.17, 0.008 * up)), (0.15, 0.178, 0.04), "mouth", rot=q, segs=14, rings=8)
        for k in range(9):
            th = math.radians(192 + k * 19.5)
            x, y = 0.158 * math.cos(th), -0.17 + 0.188 * math.sin(th)
            cone(L((x, y, 0.025 * up)), L((x * 1.04, y - 0.012, 0.105 * up)), 0.02, "cream", verts=4, shade="flat")
        for k in range(7):  # little green bristles on the outer rim
            th = math.radians(200 + k * 23)
            x, y = 0.17 * math.cos(th), -0.17 + 0.2 * math.sin(th)
            cone(L((x, y, -0.01 * up)), L((x * 1.35, y * 1.12 - 0.03, 0.02 * up)), 0.012, "green", verts=4, shade="flat")
        return q
    jaw(14, 1)
    qu = jaw(-46, -1)
    # glowing lure + nectar drips in the mouth
    ell(H + V((0, -0.14, 0.03)), (0.045, 0.045, 0.04), "glow", segs=10, rings=6)
    for k, (x, y) in enumerate(((-0.07, -0.3), (0.05, -0.33), (0.1, -0.24))):
        ell(H + V((x, y, -0.09 - 0.02 * k)), (0.016, 0.016, 0.026), "glow", segs=6, rings=4)
    # eyes on stalks beside the trap
    def eye(s):
        base = H + V((0.05 * s, 0.06, -0.02))
        ec = H + V((0.22 * s, -0.02, 0.1))
        tube([base, base + V((0.08 * s, -0.02, 0.06)), ec - V((0.03 * s, -0.01, 0.03))], 0.018, "green", sides=5)
        ell(ec, 0.055, "cream", segs=12, rings=8)
        ell(ec + V((0.006 * s, -0.04, 0.0)), (0.028, 0.02, 0.032), "glow", segs=8, rings=6)
        ell(ec + V((0.0, -0.01, 0.05)), (0.06, 0.03, 0.016), "leaf", rot=(-15, 30 * s, 0), segs=8, rings=4)
    mirror(eye)
    # tiny carved glow vents on the pumpkin belly (keeps the Gourd glow language)
    R = (0.235, 0.235, 0.186)
    mirror(lambda s: carved([(-0.02, -0.015), (0.02, -0.015), (0.0, 0.02)], "glow", "green", bc, R, az=24 * s, el=-5, k=1.35))


# ====================================================================== SNOW: Yeti Bruiser
def build_yeti():
    mats({"fur": ("#eef6ff", 0.0, 0.85), "fur2": ("#b4d8f4", 0.0, 0.8), "skin": ("#4f86c6", 0.0, 0.55),
          "ice": ("#a8e6ff", 0.0, 0.1, "#5cc8ff", 1.3), "dark": ("#16284a", 0.0, 0.6), "glow": SNOW["glow"]})
    rr = random.Random(7)
    blob([((0, 0.02, 0.82), (0.42, 0.34, 0.36)), ((0, 0.0, 0.52), (0.33, 0.29, 0.26)), ((0.36, 0.06, 1.04), 0.22),
          ((-0.36, 0.06, 1.04), 0.22), ((0, 0.12, 1.1), (0.34, 0.28, 0.24))], "fur", voxel=0.035, target=1300)
    # shaggy fur spikes over the body
    for k in range(34):
        a = rr.uniform(-math.pi * 0.95, math.pi * 0.95) + math.pi / 2
        z = rr.uniform(0.45, 1.2)
        d = V((math.cos(a), math.sin(a), rr.uniform(-0.3, 0.4))).normalized()
        c = V((0, 0.04, z)) + V((d.x * 0.36, d.y * 0.3, 0))
        tuft(c, d + V((0, 0, -0.5)), "fur" if k % 3 else "fur2", n=3, length=0.12, r=0.035, spread=30, seed=k)
    # head sunk into the shoulders
    hc = V((0, -0.24, 1.17))
    ell(hc, (0.2, 0.17, 0.19), "fur", segs=14, rings=10)
    fc = hc + V((0, -0.09, -0.03))
    FR = (0.14, 0.09, 0.13)
    ell(fc, FR, "skin", segs=14, rings=8)
    ell(hc + V((0, -0.13, 0.085)), (0.17, 0.07, 0.04), "fur2", rot=(-10, 0, 0), segs=12, rings=6)  # heavy brow
    mirror(lambda s: decal(angry_eye(0.075, 0.05, s), "glow", fc, FR, az=30 * s, el=10, out=0.016))
    decal(jagged_mouth(0.075, 0.05, teeth=3, tooth=0.016, smile=-0.01), "dark", fc, FR, az=0, el=-28, out=0.006)
    mirror(lambda s: cone(fc + V((0.06 * s, -0.08, -0.07)), fc + V((0.08 * s, -0.1, 0.02)), 0.022, "ice", verts=5, shade="flat"))
    ell(fc + V((0, -0.09, 0.0)), (0.03, 0.02, 0.022), "dark", segs=8, rings=5)
    tuft(hc + V((0, 0.02, 0.17)), (0, -0.2, 1), "fur", n=5, length=0.12, r=0.03, spread=40, seed=50)
    mirror(lambda s: crystal(hc + V((0.15 * s, 0.03, 0.08)), (0.9 * s, 0.2, 0.8), 0.2, 0.04, "ice", sides=5))
    # long arms + huge icy fists
    def arm(s):
        sh, el_, wr = V((0.44 * s, 0.04, 1.04)), V((0.62 * s, -0.04, 0.74)), V((0.66 * s, -0.12, 0.42))
        cyl(sh, el_, 0.14, "fur", r2=0.12, verts=10, shade="smooth")
        ell(el_, 0.12, "fur", segs=10, rings=6)
        cyl(el_, wr, 0.12, "fur", r2=0.13, verts=10, shade="smooth")
        torus(wr + V((0, 0, 0.0)), 0.12, 0.04, "fur2", seg=12, rot=(70, 0, 0))
        for k in range(4):
            tuft(el_ + V((0.06 * s, 0.03, -0.06 * k)), (s, 0.3, -0.6), "fur", n=2, length=0.1, r=0.03, seed=60 + k + s)
        fc_ = V((0.68 * s, -0.16, 0.24))
        rock(fc_, (0.2, 0.2, 0.18), "ice", seed=20 + s, sub=2, jitter=0.12)
        ell(fc_ + V((0, 0.02, 0.02)), (0.14, 0.14, 0.13), "skin", segs=10, rings=6)
        for k, (x, z) in enumerate(((-0.08, 0.08), (0.0, 0.1), (0.08, 0.08), (0.02, -0.02))):
            crystal(fc_ + V((x, -0.12, z)), (x * 3, -1, 0.4 + z * 3), 0.14, 0.035, "ice", sides=5)
        crystal(fc_ + V((0.1 * s, 0.0, 0.12)), (s, 0.1, 1), 0.16, 0.04, "ice", sides=5)
    mirror(arm)
    # short legs, big blue feet
    mirror(lambda s: cyl((0.17 * s, 0.04, 0.4), (0.19 * s, 0.02, 0.1), 0.13, "fur", r2=0.12, verts=10, shade="smooth"))
    mirror(lambda s: ell((0.2 * s, -0.04, 0.06), (0.14, 0.19, 0.07), "skin", segs=12, rings=6))
    mirror(lambda s: tuft((0.19 * s, 0.0, 0.14), (s * 0.4, -0.4, -0.3), "fur", n=4, length=0.09, r=0.035, seed=80 + s))
    # ice shards growing out of the shoulders / back
    for k, (x, y, z, d, h) in enumerate(((0.3, 0.12, 1.22, (0.5, 0.4, 1), 0.22), (-0.32, 0.14, 1.2, (-0.5, 0.5, 1), 0.2),
                                        (0.12, 0.26, 1.26, (0.2, 0.7, 1), 0.18), (-0.1, 0.3, 1.18, (-0.2, 0.9, 1), 0.16),
                                        (0.0, 0.34, 1.0, (0, 1, 0.6), 0.15))):
        crystal((x, y, z), d, h, 0.045, "ice", sides=6)
    decal(circle2d(0.05, 10), "glow", (0, 0.02, 0.82), (0.41, 0.33, 0.35), az=0, el=0, out=0.01)  # frost core


# ====================================================================== FIZZ: Pop Rocket
def build_rocket():
    mats({"glass": ("#3fd0b8", 0.1, 0.08, "#2bbfa6", 0.5, 0.8), "cap": FIZZ["cap"], "fin": ("#9a5cf0", 0.0, 0.4),
          "foam": ("#f2fffc", 0.0, 0.5), "dark": FIZZ["dark"], "glow": ("#fff08a", 0.0, 0.3, "#ffe040", 5.0)})
    rr = random.Random(9)
    # tiny legs
    mirror(lambda s: cyl((0.08 * s, 0.0, 0.16), (0.09 * s, -0.01, 0.05), 0.03, "dark", verts=6, shade="smooth"))
    mirror(lambda s: ell((0.09 * s, -0.04, 0.035), (0.055, 0.075, 0.035), "dark", segs=10, rings=6))
    # soda bottle body
    lathe([(0.0, 0.12), (0.16, 0.12), (0.19, 0.16), (0.195, 0.47), (0.155, 0.57), (0.085, 0.67), (0.068, 0.75),
           (0.082, 0.77), (0.072, 0.79), (0, 0.79)], "glass", segs=18, shade="auto", angle=50)
    lathe([(0.198, 0.25), (0.2, 0.25), (0.2, 0.42), (0.198, 0.42)], "foam", segs=20, caps=False, shade="smooth")
    # purple fins (diagonals, keeping the face clear)
    for a in (45, 135, 225, 315):
        flat_prism([(0.15, 0.36), (0.18, 0.13), (0.33, 0.06), (0.34, 0.15), (0.24, 0.26)], 0.03, "fin",
                   rot=(0, 0, a + 90))
    # face on the label
    C, Rf = V((0, 0, 0.335)), (0.2, 0.2, 0.2)
    mirror(lambda s: decal(circle2d(0.034, 10, sz=1.2), "dark", C, Rf, az=20 * s, el=0, surf="cyl", out=0.008, inn=0.02))
    mirror(lambda s: decal(circle2d(0.013, 6), "glow", C + V((0, 0, 0.012)), Rf, az=17 * s, el=0, surf="cyl", out=0.014,
                           inn=0.02, cuts=0))
    for o in strokes([((-0.1, 0.06), (-0.035, 0.045)), ((0.1, 0.06), (0.035, 0.045))], 0.014):
        decal(o, "dark", C, Rf, az=0, el=0, surf="cyl", out=0.008, inn=0.02, cuts=0)
    mpts = [(math.cos(math.radians(a)) * 0.05, -0.045 + 0.03 * math.sin(math.radians(a))) for a in range(190, 351, 20)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.014):
        decal(o, "dark", C, Rf, az=0, el=0, surf="cyl", out=0.008, inn=0.02, cuts=0)
    # cap popping off + fizzing foam crown
    cap((0.03, 0.0, 0.9), 0.085, 0.05, "cap", axis=(0.35, 0.1, 1), crimps=10)
    for k, (x, y, z, r) in enumerate(((0, 0, 0.8, 0.07), (0.05, -0.03, 0.83, 0.05), (-0.05, 0.02, 0.84, 0.05),
                                      (0.0, -0.04, 0.86, 0.045), (0.02, 0.03, 0.86, 0.04), (-0.08, -0.02, 0.8, 0.04),
                                      (0.08, 0.02, 0.79, 0.04))):
        ell((x, y, z), r, "foam", segs=10, rings=6)
    for k in range(12):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(0.06, 0.2)
        ell((math.cos(a) * rad, math.sin(a) * rad * 0.7, rr.uniform(0.88, 1.06)), rr.uniform(0.012, 0.03),
            "foam" if k % 2 else "glow", segs=6, rings=4)
    # bubbles rising inside
    for k in range(14):
        a = rr.uniform(0, 6.28)
        ell((math.cos(a) * rr.uniform(0, 0.12), math.sin(a) * rr.uniform(0, 0.12), rr.uniform(0.16, 0.62)),
            rr.uniform(0.014, 0.03), "glow", segs=6, rings=4)
    # launch fizz puffs around the feet
    for k in range(9):
        a = math.radians(k * 40 + 20)
        ell((math.cos(a) * 0.24, math.sin(a) * 0.24, 0.03), rr.uniform(0.035, 0.06), "foam", segs=8, rings=5)


# ====================================================================== GRUMBLE: Dune Drake
def build_drake():
    mats({"tan": GRUMBLE["tan"], "sand": ("#efd6a6", 0.0, 0.8), "grey": GRUMBLE["grey"], "dark": GRUMBLE["dark"],
          "glow": GRUMBLE["glow"]})
    # body
    ell((0, 0.1, 0.44), (0.3, 0.42, 0.27), "tan", segs=18, rings=10)
    ell((0, -0.02, 0.36), (0.24, 0.34, 0.2), "sand", segs=14, rings=8)
    ell((0, -0.22, 0.54), (0.24, 0.2, 0.23), "tan", segs=14, rings=8)
    cyl((0, -0.24, 0.6), (0, -0.38, 0.84), 0.14, "tan", r2=0.12, verts=12, shade="smooth")
    # throat magma glow
    for o in strokes([((-0.03, 0.1), (0.02, 0.05)), ((0.02, 0.05), (-0.02, 0.0)), ((-0.02, 0.0), (0.025, -0.05)), ((0.025, -0.05), (0.0, -0.1))], 0.024):
        decal(o, "glow", (0, -0.22, 0.54), (0.235, 0.195, 0.225), az=0, el=-5, out=0.008, cuts=0)
    # head
    hc = V((0, -0.45, 0.92))
    ell(hc, (0.16, 0.19, 0.14), "tan", segs=14, rings=10)
    ell(hc + V((0, -0.17, -0.03)), (0.12, 0.14, 0.08), "tan", segs=12, rings=8)
    ell(hc + V((0, -0.13, -0.1)), (0.11, 0.15, 0.05), "sand", segs=12, rings=6)
    mirror(lambda s: ell(hc + V((0.045 * s, -0.3, 0.0)), (0.015, 0.01, 0.012), "dark", segs=6, rings=4))
    mirror(lambda s: cone(hc + V((0.07 * s, -0.24, -0.06)), hc + V((0.07 * s, -0.25, -0.12)), 0.016, "sand", verts=4,
                          shade="flat"))
    R = (0.155, 0.185, 0.135)
    mirror(lambda s: decal(angry_eye(0.065, 0.045, s), "glow", hc, R, az=38 * s, el=12, out=0.01))
    mirror(lambda s: rock(hc + V((0.08 * s, -0.12, 0.1)), (0.07, 0.05, 0.03), "grey", seed=3 + s, rot=(0, -15 * s, 0)))
    mirror(lambda s: lathe([(0.04, 0), (0.03, 0.1), (0.016, 0.2), (0, 0.27)], "grey", segs=7,
                           loc=hc + V((0.09 * s, 0.06, 0.07)), axis=(0.35 * s, 0.8, 0.75), shade="auto"))
    lathe([(0.025, 0), (0.0, 0.07)], "grey", segs=6, loc=hc + V((0, -0.24, 0.04)), axis=(0, -0.3, 1))
    # legs + claws
    for sx, y in ((1, -0.2), (-1, -0.2), (1, 0.3), (-1, 0.3)):
        x = 0.24 * sx
        cyl((x, y, 0.4), (x * 1.08, y - 0.02, 0.1), 0.095, "tan", r2=0.085, verts=10, shade="smooth")
        ell((x * 0.96, y, 0.4), (0.11, 0.13, 0.12), "tan", segs=10, rings=8)
        ell((x * 1.08, y - 0.06, 0.05), (0.1, 0.13, 0.055), "tan", segs=10, rings=6)
        for k in (-1, 0, 1):
            p = V((x * 1.08 + 0.05 * k, y - 0.17, 0.03))
            cone(p + V((0, 0.03, 0.01)), p + V((0.005 * k, -0.03, -0.01)), 0.018, "dark", verts=4, shade="flat")
    # rocky back plates with amber glow between them
    for k in range(7):
        t = k / 6
        y = -0.3 + t * 0.78
        z = 0.72 - 0.25 * (t - 0.3) ** 2 - (0.06 if k == 0 else 0)
        s = 0.11 - 0.035 * abs(t - 0.35)
        rock((0, y, z), (s * 0.9, s, s * 0.8), "grey", seed=10 + k, sub=1)
        if k < 6:
            ell((0, y + 0.065, z - 0.03), (0.05, 0.035, 0.04), "glow", segs=8, rings=5)
        if 1 <= k <= 5:
            mirror(lambda sx: rock((0.18 * sx, y, z - 0.12), (0.07, 0.08, 0.05), "grey", seed=30 + k + sx,
                                   rot=(0, 30 * sx, 0)))
    # tail with plates and a glowing rock club
    pts = [V((0, 0.45, 0.42)), V((0.04, 0.62, 0.3)), V((0.14, 0.78, 0.17)), V((0.28, 0.86, 0.1)), V((0.42, 0.86, 0.08))]
    tube(pts, 0.11, "tan", sides=8, taper=lambda t: 1.0 - 0.75 * t)
    for k, p in enumerate(pts[1:4]):
        rock(p + V((0, 0, 0.08 - 0.02 * k)), 0.06 - 0.01 * k, "grey", seed=40 + k, sub=1)
    rock(pts[-1] + V((0.04, 0, 0.0)), (0.1, 0.09, 0.08), "grey", seed=50, sub=1)
    for o in strokes([((-0.04, 0.03), (0.01, -0.01)), ((0.01, -0.01), (0.04, 0.03))], 0.02):
        decal(o, "glow", pts[-1] + V((0.04, 0, 0)), (0.095, 0.085, 0.075), az=-10, el=10, out=0.02, inn=0.06, cuts=0)
    # stubby stone wings
    def wing(s):
        outline = [(0.0, 0.0), (0.12, 0.2), (0.3, 0.26), (0.26, 0.15), (0.2, 0.14), (0.18, 0.05), (0.1, 0.04)]
        outline = [(x * s, z) for x, z in outline] if s > 0 else [(x * s, z) for x, z in reversed(outline)]
        flat_prism(outline, 0.03, "grey", loc=(0.16 * s, 0.02, 0.62), rot=(0, -10 * s, 25 * s))
    mirror(wing)


# ====================================================================== PRISM: Wandering Bard
def build_bard():
    mats({"cap": ("#c79bff", 0.0, 0.45), "cloak": ("#3b2d72", 0.0, 0.8), "cream": ("#f6e6c8", 0.0, 0.5),
          "wood": ("#8a5a2e", 0.0, 0.6), "trim": ("#ffd860", 0.0, 0.4, "#ffc020", 1.4),
          "glow": ("#9ff6ff", 0.0, 0.3, "#40e8ff", 4.5)})
    # cloak with ragged hem and two-tone rainbow-ish trim
    lathe([(0.25, 0.0), (0.26, 0.02), (0.21, 0.2), (0.16, 0.38), (0.12, 0.5), (0, 0.54)], "cloak", segs=16,
          shade="smooth", zfunc=lambda k, i: ((0.035 if i % 2 else 0.0) if k == 0 else 0))
    for i in range(16):
        a = 2 * math.pi * (i + 0.5) / 16
        ell((0.25 * math.cos(a), 0.25 * math.sin(a), 0.045), (0.035, 0.035, 0.022), "trim" if i % 2 else "glow",
            segs=8, rings=4)
    mirror(lambda s: ell((0.09 * s, -0.2, 0.03), (0.06, 0.09, 0.035), "wood", segs=10, rings=6))
    torus((0, 0, 0.5), 0.13, 0.03, "cap", seg=14)
    for i in range(8):
        a = 2 * math.pi * i / 8
        ell((0.14 * math.cos(a), 0.14 * math.sin(a), 0.5), 0.025, "trim" if i % 2 else "glow", segs=6, rings=4)
    # cloak hanging behind
    lathe([(0.12, 0.5), (0.2, 0.3), (0.26, 0.05), (0.27, 0.02)], "cloak", segs=12, loc=(0, 0.05, 0), scale=(1.05, 0.9, 1),
          caps=False, shade="smooth")
    # round little face
    hc = V((0, -0.07, 0.63))
    ell(hc, (0.15, 0.135, 0.13), "cream", segs=14, rings=10)
    R = (0.148, 0.133, 0.128)
    mirror(lambda s: decal(circle2d(0.03, 10, sz=1.3), "cloak", hc, R, az=26 * s, el=0, out=0.008))
    mirror(lambda s: decal(circle2d(0.01, 6), "cream", hc + V((0, 0, 0.012)), R, az=24 * s, el=6, out=0.014, cuts=0))
    mirror(lambda s: decal(circle2d(0.022, 8, sz=0.6), "glow", hc, R, az=42 * s, el=-14, out=0.006, cuts=0))
    mpts = [(math.cos(math.radians(a)) * 0.03, -0.055 + 0.02 * math.sin(math.radians(a))) for a in range(200, 341, 28)]
    for o in strokes(list(zip(mpts, mpts[1:])), 0.01):
        decal(o, "cloak", hc, R, az=0, el=0, out=0.008, cuts=0)
    # big mushroom cap with gills and spots
    cc = hc + V((0, 0.08, 0.14))
    CR = (0.3, 0.29, 0.17)
    capq = rotq((-24, 8, 0))
    ell(cc, CR, "cap", rot=capq, segs=20, rings=12)
    ell(cc + capq @ V((0, 0, -0.02)), (0.29, 0.28, 0.04), "cream", rot=capq, segs=18, rings=6)
    for k, (az, el, r) in enumerate(((0, 40, 0.05), (40, 25, 0.04), (-45, 30, 0.045), (95, 30, 0.04), (-100, 25, 0.04),
                                     (160, 35, 0.05), (-150, 40, 0.04), (20, 70, 0.035), (-40, 65, 0.03), (130, 60, 0.035))):
        decal(circle2d(r, 10), "trim" if k % 3 == 0 else "cream", cc, (CR[0] * 0.98, CR[1] * 0.98, CR[2] * 0.98),
              az=az, el=el + 5, out=0.012, inn=0.03, cuts=1)
    tube([cc + V((0.02, 0.0, 0.18)), cc + V((0.06, 0.03, 0.26)), cc + V((0.12, 0.05, 0.3))], 0.012, "wood", sides=5)
    ell(cc + V((0.15, 0.05, 0.31)), (0.05, 0.022, 0.01), "glow", rot=(0, -20, 10), segs=8, rings=4)
    # arms
    cyl((-0.13, -0.02, 0.45), (-0.08, -0.2, 0.38), 0.045, "cloak", r2=0.055, verts=8, shade="smooth")
    ell((-0.07, -0.23, 0.38), 0.04, "cream", segs=8, rings=6)
    cyl((0.13, -0.02, 0.45), (0.18, -0.19, 0.5), 0.045, "cloak", r2=0.055, verts=8, shade="smooth")
    ell((0.17, -0.22, 0.52), 0.04, "cream", segs=8, rings=6)
    # glowing lute held across the body
    B = V((-0.02, -0.25, 0.33))
    d = V((0.6, -0.05, 0.8)).normalized()
    ell(B, (0.13, 0.05, 0.15), "wood", rot=(0, 37, 0), segs=14, rings=8)
    ell(B + V((0.01, -0.045, 0.01)), (0.045, 0.01, 0.045), "glow", segs=10, rings=5)
    cyl(B + d * 0.12, B + d * 0.42, 0.022, "wood", verts=6)
    box(B + d * 0.45 + V((0, 0.01, 0)), (0.05, 0.03, 0.09), "wood", rot=(0, 37, 0), bevel=0.008)
    for k in (-1, 0, 1):
        off = V((0.012 * k * d.z, -0.03, -0.012 * k * d.x))
        cyl(B + off + d * -0.06, B + off + d * 0.43, 0.004, "glow", verts=4)
    mirror(lambda s: cyl(B + d * 0.45 + V((0.03 * s, 0, 0.02)), B + d * 0.45 + V((0.055 * s, 0, 0.03)), 0.008, "trim", verts=4))
    # floating notes
    def note(loc, scale, m, rot):
        head = circle2d(0.03, 8, sx=1.2)
        flat_prism([(x * scale, z * scale) for x, z in head], 0.012, m, loc=loc, rot=rot)
        flat_prism([(0.026 * scale, 0), (0.038 * scale, 0), (0.038 * scale, 0.12 * scale), (0.026 * scale, 0.12 * scale)],
                   0.012, m, loc=loc, rot=rot)
        flat_prism([(0.026 * scale, 0.1 * scale), (0.038 * scale, 0.12 * scale), (0.08 * scale, 0.08 * scale),
                    (0.075 * scale, 0.065 * scale)], 0.012, m, loc=loc, rot=rot)
    note(V((0.3, -0.18, 0.78)), 1.0, "glow", (0, -15, 20))
    note(V((0.42, -0.08, 0.98)), 0.75, "trim", (0, 10, 15))
    note(V((-0.32, -0.12, 0.88)), 0.8, "cap", (0, 15, -20))


# ====================================================================== PRISM: Mimic Chest
def build_mimic():
    mats({"wood": ("#9a5b2c", 0.0, 0.65), "gold": ("#f0c050", 0.85, 0.3), "mouth": ("#3a0d2e", 0.0, 0.7),
          "white": ("#fff6e6", 0.0, 0.35), "tongue": ("#ff6fb0", 0.0, 0.45), "glow": ("#e7b0ff", 0.0, 0.2, "#c070ff", 5.0)})
    Wd, D, Z0, Z1 = 0.6, 0.42, 0.07, 0.4
    # stubby claw feet
    for sx in (-1, 1):
        for sy in (-1, 1):
            ell((0.25 * sx, 0.17 * sy, 0.045), (0.06, 0.07, 0.05), "wood", segs=8, rings=5)
            for k in (-1, 1):
                cone(V((0.25 * sx + 0.025 * k, 0.17 * sy - 0.05, 0.03)), V((0.25 * sx + 0.03 * k, 0.17 * sy - 0.1, 0.0)),
                     0.014, "white", verts=4, shade="flat")
    # chest body + bands
    box((0, 0, (Z0 + Z1) / 2), (Wd, D, Z1 - Z0), "wood", bevel=0.02, segs=2)
    box((0, 0, Z1 - 0.012), (Wd - 0.06, D - 0.06, 0.03), "mouth")
    for x in (-0.2, 0.2):
        box((x, 0, (Z0 + Z1) / 2), (0.05, D + 0.02, Z1 - Z0 + 0.012), "gold", bevel=0.008)
    box((0, 0, Z0 + 0.03), (Wd + 0.02, D + 0.02, 0.04), "gold", bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ell((0.29 * sx, 0.2 * sy, Z1 - 0.01), 0.025, "gold", segs=6, rings=4)
    # lower teeth along the front/side rims
    for k in range(9):
        x = -0.24 + k * 0.06
        cone(V((x, -D / 2 + 0.04, Z1 - 0.005)), V((x, -D / 2 + 0.035, Z1 + 0.05)), 0.02, "white", verts=4, shade="flat")
    mirror(lambda s: [cone(V((s * (Wd / 2 - 0.04), y, Z1 - 0.005)), V((s * (Wd / 2 - 0.04), y, Z1 + 0.04)), 0.018, "white",
                           verts=4, shade="flat") for y in (-0.1, -0.02, 0.06)])
    # lid: half-cylinder hinged at the back, opened ~55 deg (2D outline in the YZ plane)
    th = math.radians(55)
    hy, hz = D / 2, Z1

    def lid_pt(y, z):  # rotate around hinge, front edge goes up
        dy, dz = y - hy, z - hz
        return (hy + dy * math.cos(th) + dz * math.sin(th), hz - dy * math.sin(th) + dz * math.cos(th))
    rL = D / 2
    half = [(rL * math.cos(math.radians(a)), Z1 + 0.6 * rL * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    lid = [lid_pt(y, z) for y, z in half]
    flat_prism(lid, Wd, "wood", rot=(0, 0, 90), shade="auto")
    inner = [lid_pt(y * 0.86, Z1 + (z - Z1) * 0.7 - 0.012) for y, z in half]
    flat_prism(inner, Wd - 0.06, "mouth", rot=(0, 0, 90))
    for x in (-0.2, 0.2):
        band = [lid_pt(y * 1.02, Z1 + (z - Z1) * 1.08) for y, z in half]
        flat_prism(band, 0.05, "gold", loc=(x, 0, 0), rot=(0, 0, 90))
    # upper teeth hanging from the lid's front edge
    fy, fz = lid_pt(-rL + 0.03, Z1)
    down = V((0, math.sin(th) * 0.3, -math.cos(th)))
    for k in range(8):
        x = -0.21 + k * 0.06
        p = V((x, fy, fz))
        cone(p, p + down * 0.07 + V((0, -0.01, 0)), 0.02, "white", verts=4, shade="flat")
    mirror(lambda s: cone(V((s * 0.24, fy + 0.02, fz)), V((s * 0.24, fy + 0.03, fz - 0.11)), 0.03, "white", verts=4, shade="flat"))
    # prismatic gem on the lid front + lock plate
    gy, gz = lid_pt(0.0, Z1 + 0.6 * rL + 0.005)
    ny, nz = lid_pt(0.0, Z1 + 0.6 * rL + 1.0)
    nrm = (V((0, ny, nz)) - V((0, gy, gz))).normalized()
    fy2, fz2 = lid_pt(-rL - 0.005, Z1 + 0.06)
    box((0, fy2, fz2), (0.1, 0.02, 0.1), "gold", rot=(math.degrees(th), 0, 0), bevel=0.01)
    lathe([(0.0, 0.0), (0.05, 0.015), (0.04, 0.04), (0, 0.05)], "glow", segs=6, loc=(0, fy2 - 0.008, fz2), axis=(0, -1, 0.6),
          shade="flat")
    crystal(V((0, gy, gz)) - nrm * 0.01, nrm, 0.09, 0.035, "glow", sides=6)
    mirror(lambda s: crystal(V((0.12 * s, gy, gz)) - nrm * 0.005, nrm + V((0.4 * s, 0, 0)), 0.05, 0.022, "glow", sides=5))
    # glowing eyes in the dark mouth
    mirror(lambda s: ell((0.11 * s, 0.02, Z1 + 0.11), (0.045, 0.02, 0.035), "glow", rot=(-20, 0, 0), segs=10, rings=6))
    # long tongue lolling over the front, hanging down
    pts = [V((0.0, 0.05, Z1 + 0.01)), V((0.01, -0.12, Z1 + 0.03)), V((0.02, -0.24, Z1 + 0.0)), V((0.03, -0.3, Z1 - 0.1)),
           V((0.04, -0.31, Z1 - 0.22)), V((0.06, -0.33, Z1 - 0.28))]
    tube(pts, 0.05, "tongue", sides=8, taper=lambda t: 1.0 - 0.3 * t)
    ell(pts[-1] + V((0, -0.01, -0.01)), (0.042, 0.03, 0.035), "tongue", segs=8, rings=6)
    # a couple of spilled glowing gems
    crystal(V((-0.3, -0.3, 0.0)), (-0.2, -0.1, 1), 0.09, 0.03, "glow", sides=5)
    crystal(V((-0.24, -0.34, 0.0)), (0.3, -0.2, 1), 0.06, 0.022, "glow", sides=5)


BUILDERS = {
    "snapper": ("gourd", build_snapper), "yeti": ("snow", build_yeti), "rocket": ("fizz", build_rocket),
    "drake": ("grumble", build_drake), "bard": ("prism", build_bard), "mimic": ("prism", build_mimic),
}
POST = {}
CAM = {"drake": {"az": 38}, "mimic": {"az": 26}}

main()
