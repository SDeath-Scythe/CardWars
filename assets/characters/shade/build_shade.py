"""Fizzwater Shade (warm-up opponent, 1 star): lanky bubbly swamp spirit of murky teal soda-water, fizzing bubbles
rising off its shoulders, a cork crown, a bent reed staff. Glow #2fd6c0.
Run:  blender -b -P build_shade.py -- [--preview] [--shots hero,Attack@14|none] [--no-export] [--save-blend]
Outputs: renders/shade_*.png, ../../../game/shade.glb. Facing -Y, Z up, origin on the ground, ~2.15 m to the cork top.
Helpers: ../hero_lib.py (distilled from ember_wraith/build_wraith.py).
"""
import bpy, math, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hero_lib import *  # noqa

init("Shade")
GLOW = "#2fd6c0"
M = {
    "water": mat("MAT_Shade_Water", "#1c6a63", 0.0, 0.12, coat=0.7, noise_amt=0.35, noise_scale=5, bump=0.1),
    "water_dk": mat("MAT_Shade_WaterDeep", "#12463f", 0.0, 0.15, coat=0.6, noise_amt=0.3, noise_scale=7, bump=0.1),
    "bubble": mat("MAT_Shade_Bubble", "#a8efe2", 0.0, 0.05, coat=1.0),
    "glow": mat("MAT_Shade_Fizz", GLOW, 0, 0.3, emit=GLOW, strength=3.0),
    "eye": mat("MAT_Shade_Eye", "#c8fff6", 0, 0.3, emit=GLOW, strength=7.0),
    "mouth": mat("MAT_Shade_Mouth", "#041210", 0, 0.9),
    "cork": mat("MAT_Shade_Cork", "#b8864d", 0, 0.85, noise_amt=0.45, noise_scale=40, bump=0.4),
    "cork_dk": mat("MAT_Shade_CorkTop", "#8a6034", 0, 0.9, noise_amt=0.4, noise_scale=30, bump=0.3),
    "wire": mat("MAT_Shade_Wire", "#9aa2a6", 1.0, 0.35),
    "reed": mat("MAT_Shade_Reed", "#62703a", 0, 0.6, noise_amt=0.3, noise_scale=20, bump=0.15),
    "node": mat("MAT_Shade_ReedNode", "#3d4822", 0, 0.7),
    "cattail": mat("MAT_Shade_Cattail", "#4d301a", 0, 0.95, noise_amt=0.4, noise_scale=60, bump=0.4),
    "leaf": mat("MAT_Shade_Leaf", "#7a9440", 0, 0.6),
}
rng = random.Random(3)

# ================================================================ LAYOUT
HEAD_C = V((0, -0.06, 1.79))
HR = V((0.235, 0.205, 0.21))                      # head ellipsoid radii
SH = {"L": V((0.19, 0.0, 1.47)), "R": V((-0.19, 0.0, 1.47))}
EL = {"L": V((0.31, 0.03, 1.13)), "R": V((-0.30, 0.0, 1.14))}
WR = {"L": V((0.37, -0.05, 0.80)), "R": V((-0.36, -0.25, 1.02))}
HIP = {"L": V((0.1, 0, 0.92)), "R": V((-0.1, 0, 0.92))}
KN = {"L": V((0.13, -0.035, 0.5)), "R": V((-0.13, -0.035, 0.5))}
AN = {"L": V((0.15, 0.0, 0.085)), "R": V((-0.15, 0.0, 0.085))}
TOE = {"L": V((0.18, -0.19, 0.04)), "R": V((-0.18, -0.19, 0.04))}

# ================================================================ BODY: soda-water droplet torso (skinned)
torso = union("Torso", [
    ("ell", (0, -0.01, 1.12), (0.235, 0.2, 0.22)),           # bubbly gut
    ("ell", (0, 0.0, 1.34), (0.19, 0.15, 0.16)),        # chest
    ("ell", (0.15, 0.0, 1.45), (0.08, 0.075, 0.065)), ("ell", (-0.15, 0.0, 1.45), (0.08, 0.075, 0.065)),   # sloped shoulders
    ("ell", (0, 0.0, 0.97), (0.155, 0.13, 0.1)),         # hips
    ("cap", (0, 0.0, 1.42), (0, -0.03, 1.62), 0.075, 0.06),   # neck
], M["water"], voxel=0.012, skin="Body", dec=0.5)


def studs(o, n, rmin, rmax, seed, zr=(0, 9), mats=("bubble",), sink=0.45, skin=None, bone=None, side=None):
    r = random.Random(seed)
    vs = [v for v in o.data.vertices if zr[0] < v.co.z < zr[1] and (side is None or v.co.x * side > 0)]
    for k in range(n):
        v = r.choice(vs)
        rad = r.uniform(rmin, rmax)
        c = o.matrix_world @ v.co - v.normal * rad * sink
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rad, location=c)
        finish(active(), M[r.choice(mats)], name="Bubble", skin=skin, bone=bone)


studs(torso, 26, 0.012, 0.034, 1, (0.9, 1.5), ("bubble", "bubble", "glow"), skin="Body")
# little drips running off the belly
for k, (x, y) in enumerate(((0.12, -0.1), (-0.14, -0.06), (0.05, -0.15), (-0.03, 0.15))):
    horn("Drip", (x, y, 1.0), (x * 1.05, y * 1.05, 0.88 - 0.03 * k), 0.022, M["water"], n_seg=5, n_around=8, power=0.7, skin="Body")

# ================================================================ HEAD: big droplet head, glowing eyes, wide grin
head = union("Head", [
    ("ell", HEAD_C, tuple(HR)),
    ("ell", HEAD_C + V((0, 0.02, -0.11)), (0.2, 0.17, 0.13)),        # jowls
    ("ell", HEAD_C + V((0, -0.07, 0.08)), (0.19, 0.12, 0.08)),        # brow ridge
], M["water"], voxel=0.011, bone="head", dec=0.5)
studs(head, 8, 0.01, 0.022, 7, (1.62, 1.9), ("bubble",), bone="head")


def head_surf(x, z, push=0.0):
    """y on the head front for (x, z) (ray from the front)."""
    best = None
    for v in head.data.vertices:
        p = head.matrix_world @ v.co
        if abs(p.x - x) < 0.018 and abs(p.z - z) < 0.018 and p.y < HEAD_C.y:
            best = p.y if best is None else min(best, p.y)
    if best is None:
        best = HEAD_C.y - HR.y
    return best - push


for sx in (-1, 1):
    ex, ez = 0.09 * sx, HEAD_C.z + 0.03
    ey = head_surf(ex, ez)
    torus((ex, ey + 0.004, ez), 0.06, 0.015, M["water_dk"], "EyeRim", zdir=(0.18 * sx, -1, 0.12), scale=(1, 1.15, 1), bone="head")
    sphere((ex, ey + 0.012, ez), 0.055, (1, 0.62, 1.15), M["mouth"], "EyeSocket", bone="head")
    sphere((ex, ey - 0.002, ez + 0.004), 0.041, (1, 0.55, 1.15), M["eye"], "Eye", bone="head")
    sphere((ex + 0.012 * sx, ey - 0.018, ez + 0.02), 0.009, (1, 0.6, 1), M["bubble"], "EyeGlint", bone="head")
# grin: a dark crescent sweep following the face
pts, radii = [], []
for i in range(13):
    t = i / 12
    x = -0.125 + 0.25 * t
    z = HEAD_C.z - 0.115 + 0.04 * ((x / 0.125) ** 2)
    pts.append(V((x, head_surf(x, z, -0.004), z))); radii.append(0.02 * math.sin(math.pi * (0.06 + 0.88 * t)) + 0.003)
sweep("Grin", pts, radii, M["mouth"], n_around=8, flat=0.45, bone="head", flat_axis=(0, 1, 0))
for x in (-0.065, 0.065):   # two stubby teeth
    zt = HEAD_C.z - 0.11 + 0.04 * (x / 0.125) ** 2
    horn("Tooth", (x, head_surf(x, zt) - 0.004, zt), (x * 0.95, head_surf(x, zt - 0.03) - 0.006, zt - 0.035), 0.014, M["bubble"], n_seg=3,
         n_around=6, bone="head")
horn("ChinDrip", HEAD_C + V((0, -0.11, -0.2)), HEAD_C + V((0, -0.12, -0.3)), 0.028, M["water"], n_seg=5, power=0.8, bone="head")

# cork crown: a tilted cork with a zig-zag crown rim, wire cage and a glowing fizz gem
CROWN_C = HEAD_C + V((0.02, 0.02, HR.z - 0.02))
import bmesh
bm = bmesh.new()
n, r0, r1, h = 20, 0.105, 0.125, 0.15
bot = [bm.verts.new((math.cos(2 * math.pi * j / n) * r0, math.sin(2 * math.pi * j / n) * r0, 0)) for j in range(n)]
top = [bm.verts.new((math.cos(2 * math.pi * j / n) * r1, math.sin(2 * math.pi * j / n) * r1, h + (0.055 if j % 2 == 0 else 0.0)))
       for j in range(n)]
for j in range(n):
    bm.faces.new((bot[j], bot[(j + 1) % n], top[(j + 1) % n], top[j]))
bm.faces.new(list(reversed(bot)))
inner = [bm.verts.new((math.cos(2 * math.pi * j / n) * r1 * 0.8, math.sin(2 * math.pi * j / n) * r1 * 0.8, h - 0.01)) for j in range(n)]
for j in range(n):
    bm.faces.new((top[j], top[(j + 1) % n], inner[(j + 1) % n], inner[j]))
bm.faces.new(inner)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
cork = mesh_from_bm(bm, "Cork", [M["cork"]], bone="crown", smooth=False)
cork.rotation_euler = (math.radians(-8), math.radians(10), 0); cork.location = CROWN_C - V((0, 0, 0.03))
bv = cork.modifiers.new("Bevel", "BEVEL"); bv.width = 0.006; bv.segments = 2
for k in range(4):   # wire cage loops over the cork
    a = k * math.pi / 4
    torus(CROWN_C + V((0, 0, 0.06)), 0.118, 0.004, M["wire"], "Wire", zdir=(math.cos(a), math.sin(a), 0), scale=(1, 1, 1), bone="crown",
          maj=20, mnr=4)
torus(CROWN_C + V((0, 0, 0.0)), 0.112, 0.006, M["wire"], "WireBand", bone="crown", maj=24, mnr=4)
sphere(CROWN_C + V((0, -0.118, 0.07)), 0.03, (1, 0.6, 1.1), M["glow"], "CrownGem", bone="crown")
for k in range(4):   # fizz popping out of the cork
    a = rng.uniform(0, 2 * math.pi)
    ico(CROWN_C + V((math.cos(a) * 0.05, math.sin(a) * 0.05, 0.17 + 0.035 * k)), 0.012 + 0.006 * (k % 2), M["glow"], "CorkFizz", sub=2,
        bone="crown")

# ================================================================ SHOULDER FIZZ: bubble columns rising off the shoulders
for sd, sx in (("L", 1), ("R", -1)):
    r = random.Random(10 + sx)
    for k in range(9):
        t = k / 8
        c = V((sx * (0.17 + 0.09 * t + r.uniform(-0.02, 0.02)), 0.02 + 0.04 * math.sin(t * 5 + sx) + r.uniform(-0.02, 0.02),
               1.52 + 0.46 * t ** 0.9))
        rad = 0.065 * (1 - t) + 0.02
        ico(c, rad, M["glow"] if k % 3 != 1 else M["bubble"], "Fizz", sub=2, bone=f"fizz.{sd}")
        for _ in range(2 if k < 6 else 0):
            ico(c + V((r.uniform(-0.05, 0.05), r.uniform(-0.04, 0.04), r.uniform(-0.03, 0.03))), rad * 0.4, M["bubble"], "Fizz", sub=1,
                bone=f"fizz.{sd}")
    for k in range(3):  # bubbles sitting on the shoulder (anchor the column)
        ico(V((sx * (0.13 + 0.04 * k), r.uniform(-0.05, 0.05), 1.5 - 0.01 * k)), 0.03, M["bubble"], "Fizz", sub=2, bone="chest")

# ================================================================ LIMBS: long droopy arms, thin legs, puddle feet
for sd, sx in (("L", 1), ("R", -1)):
    union(f"UpperArm{sd}", [("cap", SH[sd], EL[sd], 0.07, 0.052)], M["water"], voxel=0.01, bone=f"upperarm.{sd}")
    union(f"Forearm{sd}", [("cap", EL[sd], WR[sd], 0.055, 0.045), ("ell", EL[sd].lerp(WR[sd], 0.35), (0.064, 0.064, 0.08))], M["water"],
          voxel=0.01, bone=f"forearm.{sd}")
    horn("ElbowDrip", EL[sd] + V((0, 0.02, -0.02)), EL[sd] + V((sx * 0.01, 0.04, -0.12)), 0.022, M["water"], n_seg=5, power=0.8,
         bone=f"forearm.{sd}")
    union(f"Thigh{sd}", [("cap", HIP[sd], KN[sd], 0.088, 0.062)], M["water_dk"], voxel=0.011, bone=f"thigh.{sd}")
    union(f"Shin{sd}", [("cap", KN[sd], AN[sd], 0.062, 0.048), ("ell", KN[sd], (0.07, 0.07, 0.07))], M["water_dk"], voxel=0.011,
          bone=f"shin.{sd}")
    fwd = (TOE[sd] - AN[sd]); fwd.z = 0; fwd.normalize()
    prims = [("ell", AN[sd] + V((0, -0.05, -0.04)), (0.09, 0.14, 0.05))]
    for k, a in enumerate((-0.45, 0.0, 0.45)):
        d = (fwd + V((math.sin(a) * sx * 0.9, 0, 0))).normalized()
        prims.append(("ell", AN[sd] + V((0, -0.05, -0.05)) + d * 0.15, (0.04, 0.04, 0.03)))
    union(f"Foot{sd}", prims, M["water"], voxel=0.01, bone=f"foot.{sd}")
    for k in range(3):
        ico(KN[sd] + V((sx * 0.03 * (k - 1), -0.05, 0.05 * k - 0.04)), 0.014, M["bubble"], "LegBubble", sub=1, bone=f"shin.{sd}")

# left hand: open, three long dripping fingers
hl = (WR["L"] - EL["L"]).normalized()
sphere(WR["L"] + hl * 0.03, 0.055, (1, 0.7, 1.15), M["water"], "PalmL", bone="hand.L", rot=orient_z(hl))
sideL = hl.cross(V((0, 1, 0))).normalized()
for k, off in enumerate((-0.028, 0.0, 0.028)):
    b0 = WR["L"] + hl * 0.06 + sideL * off
    horn("FingerL", b0, b0 + hl * 0.12 + sideL * off * 1.5 + V((0, -0.04, 0)), 0.016, M["water"], bend=(0, 0.02, 0), n_seg=6, power=0.6,
         bone="hand.L")
horn("ThumbL", WR["L"] + hl * 0.02 + V((0, -0.03, 0)), WR["L"] + hl * 0.08 + V((-0.03, -0.08, 0)), 0.015, M["water"], n_seg=5,
     bone="hand.L")

# right hand: wraps the reed staff
hR = (WR["R"] - EL["R"]).normalized()
STAFF = V((0, 0, 1))
GRIP = WR["R"] + hR * 0.06
Q = STAFF.cross(hR).normalized()
sphere(WR["R"] + hR * 0.02, 0.055, (1, 1, 1), M["water"], "PalmR", bone="hand.R")
for k, off in enumerate((-0.04, -0.012, 0.016)):
    pts, radii = [], []
    for i in range(9):
        t = i / 8
        ang = math.radians(160 - 280 * t)
        rad = 0.036 + 0.01 * (1 - t)
        pts.append(GRIP + STAFF * off + (hR * math.cos(ang) + Q * math.sin(ang)) * rad - hR * 0.01 * (1 - t))
        radii.append(0.016 * (1 - t * 0.6))
    sweep("FingerR", pts, radii, M["water"], n_around=8, bone="hand.R")
horn("ThumbR", WR["R"] + hR * 0.02 - Q * 0.035, GRIP - Q * 0.04 + STAFF * 0.04, 0.016, M["water"], n_seg=5, bone="hand.R")

# ================================================================ BENT REED STAFF (rigid in hand.R)
gx, gy = GRIP.x, GRIP.y
pts = [V((gx, gy, 0.03 + (1.82 - 0.03) * i / 10)) for i in range(11)]
CC = V((gx - 0.13, gy, 1.82))
for i in range(1, 13):
    a = math.radians(170 * i / 12)
    pts.append(CC + V((math.cos(a) * 0.13, 0, math.sin(a) * 0.13)))
radii = [0.024 - 0.006 * i / len(pts) for i in range(len(pts))]
sweep("Reed", pts, radii, M["reed"], n_around=10, bone="hand.R")
for z in (0.35, 0.7, 1.3, 1.6):
    torus((gx, gy, z), 0.024, 0.007, M["node"], "ReedNode", bone="hand.R", maj=12, mnr=4)
for k in range(5):  # twine grip wrap
    torus((gx, gy, GRIP.z - 0.06 - 0.025 * k), 0.025, 0.006, M["cork_dk"], "Twine", bone="hand.R", maj=12, mnr=4)
END = pts[-1]
cyl_between(END, END - V((0, 0, 0.05)), 0.012, M["reed"], name="CattailStem", bone="hand.R", verts=8)
union("Cattail", [("cap", END - V((0, 0, 0.06)), END - V((0, 0, 0.24)), 0.034, 0.03)], M["cattail"], voxel=0.008, bone="hand.R")
horn("CattailTip", END - V((0, 0, 0.26)), END - V((0, 0, 0.33)), 0.008, M["reed"], n_seg=3, n_around=6, bone="hand.R")
for k, (u, side) in enumerate(((0.55, 1), (1.15, -1))):   # two reed leaves
    b0 = V((gx, gy, u))
    pts_l, rad_l = [], []
    for i in range(9):
        t = i / 8
        pts_l.append(b0 + V((side * (0.03 + 0.2 * t), -0.04 * t, 0.36 * t - 0.12 * t * t)))
        rad_l.append(0.03 * math.sin(math.pi * min(1, 0.15 + t)) + 0.002)
    sweep("Leaf", pts_l, rad_l, M["leaf"], n_around=6, flat=0.15, bone="hand.R", flat_axis=(0, 1, 0))
for k in range(4):   # glowing fizz around the crook
    a = math.radians(30 + 40 * k)
    ico(CC + V((math.cos(a) * 0.07, -0.02 + 0.03 * (k % 2), math.sin(a) * 0.07)), 0.022 - 0.003 * k, M["glow"], "CrookFizz", sub=2,
        bone="hand.R")

# ================================================================ RIG
B = [("root", (0, 0, 0), (0, 0.2, 0), None),
     ("hips", (0, 0, 0.92), (0, 0, 1.08), "root"),
     ("spine", (0, 0, 1.08), (0, 0, 1.28), "hips"),
     ("chest", (0, 0, 1.28), (0, 0, 1.5), "spine"),
     ("neck", (0, -0.01, 1.5), (0, -0.03, 1.62), "chest"),
     ("head", (0, -0.03, 1.62), (0, -0.04, 1.95), "neck"),
     ("crown", CROWN_C, CROWN_C + V((0, 0, 0.2)), "head"),
     ("fizz.L", (0.18, 0.02, 1.5), (0.26, 0.05, 2.0), "chest"),
     ("fizz.R", (-0.18, 0.02, 1.5), (-0.26, 0.05, 2.0), "chest")]
for sd, sx in (("L", 1), ("R", -1)):
    B += [(f"shoulder.{sd}", (0.05 * sx, 0, 1.46), SH[sd], "chest"),
          (f"upperarm.{sd}", SH[sd], EL[sd], f"shoulder.{sd}"),
          (f"forearm.{sd}", EL[sd], WR[sd], f"upperarm.{sd}"),
          (f"hand.{sd}", WR[sd], WR[sd] + (WR[sd] - EL[sd]).normalized() * 0.1, f"forearm.{sd}"),
          (f"thigh.{sd}", HIP[sd], KN[sd], "hips"),
          (f"shin.{sd}", KN[sd], AN[sd], f"thigh.{sd}"),
          (f"foot.{sd}", AN[sd], TOE[sd], f"shin.{sd}")]
build_rig(B)
bind({"Body": (chain_w([(1.46, "chest"), (1.3, "chest"), (1.2, "spine"), (1.08, "spine"), (0.98, "hips")]), ["chest", "spine", "hips"])})
S["REF"]["hand.R"] = STAFF


def grip(deg, x=0.0):
    """staff angle in the YZ plane (90 = up, 0 = +Y back, 180 = forward); the hand axis stays 90 deg further round."""
    a = math.radians(deg); b = math.radians(deg + 90)
    return ("frame", (x, math.cos(b), math.sin(b)), (x * 0.5, math.cos(a), math.sin(a)))


# ================================================================ ANIMATION (30 fps)
a = new_action("Idle")       # 0..60 loop: woozy sway, breathing gut, fizz columns wobble, staff bob
for f in range(0, 61, 10):
    ph = 2 * math.pi * f / 60; s, c = math.sin(ph), math.cos(ph)
    spec = {"hips": ("rot", Y, 2.0 * s), "spine": ("rot", (0.3, 1, 0), -2.5 * s), "chest": ("rot", X, 2 + 2 * c),
            "neck": ("rot", Y, 3 * s), "head": ("rot", (1, 0, 0.6 * s), 4 * c), "crown": ("rot", (c, s, 0), 4),
            "fizz.L": ("rot", (c, s, 0), 6), "fizz.R": ("rot", (-s, c, 0), 6),
            "upperarm.L": ("rot", (1, 0, 0.2), -5 * s), "forearm.L": ("rot", X, 5 * c), "hand.L": ("rot", Z, 10 * s),
            "upperarm.R": ("rot", X, 2 * s)}
    loc = {"hips": (0.01 * s, 0, -0.012 + 0.012 * c)}
    key(a, f, leg_ik(spec, loc), loc, {"fizz.L": (1, 1, 1 + 0.12 * s), "fizz.R": (1, 1, 1 - 0.12 * s)})

a = new_action("Attack")     # 0..30: wind the reed back over the shoulder, whip it down into the lane
key(a, 0, leg_ik({}, {}), {})
WIND = {"spine": ("rot", (1, 0, 0.6), -10), "chest": ("rot", (0.4, 0, 1), -18), "head": ("rot", X, -6),
        "upperarm.R": ("aim", (-0.45, 0.25, 0.85)), "forearm.R": ("aim", (-0.1, 0.45, 0.88)), "hand.R": grip(60, -0.2),
        "upperarm.L": ("aim", (0.7, -0.4, -0.3)), "forearm.L": ("aim", (0.5, -0.8, 0.1)), "fizz.L": ("rot", X, -12), "fizz.R": ("rot", X, -12)}
L1 = {"hips": (0, 0.05, -0.03)}
key(a, 9, leg_ik(WIND, L1), L1, {"fizz.L": 1.15, "fizz.R": 1.15})
MID = {"spine": ("rot", X, 6), "chest": ("rot", X, 8), "head": ("rot", X, 5),
       "upperarm.R": ("aim", (-0.3, -0.5, 0.8)), "forearm.R": ("aim", (-0.1, -0.85, 0.5)), "hand.R": grip(140, -0.1),
       "upperarm.L": ("aim", (0.6, 0.2, -0.6)), "forearm.L": ("aim", (0.3, 0.4, -0.8))}
L2 = {"hips": (0, -0.04, -0.05)}
key(a, 12, leg_ik(MID, L2), L2)
SLAM = {"spine": ("rot", X, 16), "chest": ("rot", (1, 0, 0.3), 18), "head": ("rot", X, 10), "neck": ("rot", X, 6),
        "upperarm.R": ("aim", (-0.25, -0.9, 0.05)), "forearm.R": ("aim", (-0.1, -0.85, -0.5)), "hand.R": grip(215, -0.05),
        "upperarm.L": ("aim", (0.55, 0.45, -0.6)), "forearm.L": ("aim", (0.35, 0.6, -0.7)),
        "fizz.L": ("rot", X, 20), "fizz.R": ("rot", X, 20)}
L3 = {"hips": (0, -0.13, -0.1)}
key(a, 14, leg_ik(SLAM, L3), L3, {"fizz.L": 0.8, "fizz.R": 0.8})
S2 = dict(SLAM); S2["hand.R"] = grip(220, -0.05)
key(a, 19, leg_ik(S2, L3), L3, {"fizz.L": 1.25, "fizz.R": 1.25})
key(a, 30, leg_ik({}, {}), {})

a = new_action("Hit")        # 0..18: splashes backwards, wobbles back
key(a, 0, leg_ik({}, {}), {})
HIT = {"spine": ("rot", X, -14), "chest": ("rot", (1, 0, -0.3), -12), "head": ("rot", (1, 0, 0.4), -22), "neck": ("rot", X, -8),
       "upperarm.L": ("aim", (0.9, 0.1, 0.2)), "forearm.L": ("aim", (0.6, -0.3, 0.7)), "upperarm.R": ("rot", X, -15),
       "fizz.L": ("rot", (1, 0, 0.5), 25), "fizz.R": ("rot", (1, 0, -0.5), 25)}
LH = {"hips": (0, 0.09, -0.04)}
key(a, 4, leg_ik(HIT, LH), LH, {"fizz.L": 0.7, "fizz.R": 0.7})
REC = {"spine": ("rot", X, 4), "chest": ("rot", X, 3), "head": ("rot", X, 6)}
L4 = {"hips": (0, -0.01, -0.01)}
key(a, 10, leg_ik(REC, L4), L4, {"fizz.L": 1.15, "fizz.R": 1.15})
key(a, 18, leg_ik({}, {}), {})

a = new_action("Death")      # 0..45, hold: fizz goes flat, knees buckle, slumps over backwards into a heap
key(a, 0, leg_ik({}, {}), {})
D1 = {"spine": ("rot", X, -8), "chest": ("rot", X, -10), "head": ("rot", X, -25), "upperarm.L": ("aim", (0.8, -0.2, 0.5)),
      "upperarm.R": ("aim", (-0.8, -0.3, 0.5)), "forearm.R": ("aim", (-0.5, -0.6, 0.6)), "fizz.L": ("rot", X, -20), "fizz.R": ("rot", X, -20)}
LD1 = {"hips": (0, 0.0, 0.03)}
key(a, 7, leg_ik(D1, LD1), LD1, {"fizz.L": 1.3, "fizz.R": 1.3, "crown": 1.1})
D2 = {"spine": ("rot", X, 14), "chest": ("rot", (1, 0, 0.3), 16), "head": ("rot", (1, 0.3, 0), 30),
      "upperarm.L": ("aim", (0.4, -0.2, -0.9)), "upperarm.R": ("aim", (-0.4, -0.3, -0.85)), "forearm.R": ("aim", (-0.2, -0.7, -0.7))}
LD2 = {"hips": (0, -0.02, -0.38)}
key(a, 18, leg_ik(D2, LD2), LD2, {"fizz.L": 0.6, "fizz.R": 0.6})
FALL = {"hips": ("rot", X, -30), "spine": ("rot", X, -32), "chest": ("rot", (1, 0, 0.2), -20), "neck": ("rot", (1, 0.4, 0), -10),
        "head": ("rot", (1, 0.0, 0.8), -25), "crown": ("rot", (1, 0, 0.5), -40),
        "upperarm.L": ("aim", (0.9, 0.3, -0.2)), "forearm.L": ("aim", (0.7, -0.6, -0.1)),
        "upperarm.R": ("aim", (-0.9, 0.1, -0.3)), "forearm.R": ("aim", (-0.6, -0.7, -0.15)), "hand.R": ("frame", (-0.4, -0.9, 0.0), (-0.9, 0.4, 0.05)),
        "fizz.L": ("rot", X, -60), "fizz.R": ("rot", X, -60)}
LF = {"hips": (0, 0.18, -0.74), "crown": (0.12, 0.05, -0.12)}
FEET = {"L": (0.2, -0.42, 0.085), "R": (-0.22, -0.36, 0.085)}
key(a, 32, leg_ik(FALL, LF, FEET), LF, {"fizz.L": 0.15, "fizz.R": 0.15})
LF2 = {"hips": (0, 0.2, -0.77), "crown": (0.16, 0.08, -0.18)}
key(a, 45, leg_ik(FALL, LF2, FEET), LF2, {"fizz.L": 0.01, "fizz.R": 0.01})
stash_actions()
rest_pose()

studio(GLOW)
run_outputs(HERE, "shade", "shade.glb")
