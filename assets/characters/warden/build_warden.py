"""Gloom Warden (2 stars): tall antlered forest guardian, moss-cloaked and hooded with a dark face and two green glowing
eyes, a lantern hanging from a gnarled staff. Glow #8fd14f.
Run:  blender -b -P build_warden.py -- [--preview] [--shots hero,Attack@14|none] [--no-export] [--save-blend]
Outputs: renders/warden_*.png, ../../../game/warden.glb. Facing -Y, Z up, origin on the ground; hood ~2.0 m, antlers ~2.3 m.
Helpers: ../hero_lib.py (distilled from ember_wraith/build_wraith.py).
"""
import bpy, math, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hero_lib import *  # noqa

init("Warden")
GLOW = "#8fd14f"
M = {
    "moss": mat("MAT_Warden_MossCloak", "#26401f", 0.0, 0.95, noise_amt=0.28, noise_scale=6, bump=0.4, sheen=0.4),
    "moss_lt": mat("MAT_Warden_Moss", "#46642a", 0.0, 0.95, noise_amt=0.3, noise_scale=12, bump=0.5, sheen=0.3),
    "hood": mat("MAT_Warden_Hood", "#1f301a", 0.0, 0.95, noise_amt=0.25, noise_scale=6, bump=0.3, sheen=0.4),
    "bark": mat("MAT_Warden_Bark", "#3a2a1e", 0.0, 0.9, noise_amt=0.5, noise_scale=22, bump=0.6),
    "antler": mat("MAT_Warden_Antler", "#b1a181", 0.0, 0.7, noise_amt=0.3, noise_scale=16, bump=0.3),
    "iron": mat("MAT_Warden_Iron", "#2b2b28", 0.9, 0.5, noise_amt=0.3, noise_scale=20, bump=0.1),
    "glow": mat("MAT_Warden_LanternGlow", "#c8f59a", 0, 0.3, emit=GLOW, strength=4.0),
    "glow_soft": mat("MAT_Warden_Glow", GLOW, 0, 0.5, emit=GLOW, strength=1.8),
    "eye": mat("MAT_Warden_Eye", "#e0ffc0", 0, 0.3, emit=GLOW, strength=9.0),
    "void": mat("MAT_Warden_FaceVoid", "#020302", 0, 1.0),
    "rope": mat("MAT_Warden_Vine", "#3c4a22", 0, 0.8),
}
rng = random.Random(9)

# ================================================================ LAYOUT
H = V((0, -0.05, 1.8))
SH = {"L": V((0.22, 0.0, 1.5)), "R": V((-0.22, 0.0, 1.5))}
EL = {"L": V((0.33, 0.04, 1.2)), "R": V((-0.33, 0.03, 1.2))}
WR = {"L": V((0.36, -0.14, 0.98)), "R": V((-0.37, -0.22, 1.08))}

# ================================================================ BODY: core + long moss cloak to the ground (skinned)
union("Core", [("ell", (0, 0.0, 1.38), (0.21, 0.16, 0.2)), ("ell", (0, 0.0, 1.12), (0.17, 0.13, 0.18)),
               ("cap", (0, 0, 1.45), (0, -0.03, 1.66), 0.08, 0.07)], M["hood"], voxel=0.016, skin="Cloak", dec=0.4)
tattered("Cloak", 1.52, 0.08, 0.21, 0.44, 0, 2 * math.pi, 32, 14, 0.82, M["moss"], depth_y=0.82, folds=0.07, seed=4, closed=True,
         hem_mat=M["moss_lt"], flare=0.04, tongue=(0.04, 0.09), thick=0.018, skin="Cloak")
torus((0, -0.01, 1.08), 0.205, 0.022, M["rope"], "VineBelt", scale=(1, 0.8, 1), skin="Cloak", maj=24, mnr=6)
for k in range(3):   # glowing seed-pod charms on the vine belt
    a = math.radians(-120 + 30 * k)
    p = V((math.cos(a) * 0.21, math.sin(a) * 0.17, 1.06))
    cyl_between(p, p - V((0, 0, 0.08 + 0.03 * k)), 0.005, M["rope"], verts=5, name="CharmCord", skin="Cloak")
    sphere(p - V((0, 0, 0.11 + 0.03 * k)), 0.026, (1, 1, 1.4), M["glow_soft"], "Charm", skin="Cloak", segs=10, rings=6)
# shoulder capelet of moss + tufts + glowing mushrooms
tattered("Capelet", 1.64, 1.2, 0.13, 0.36, 0, 2 * math.pi, 28, 7, 0.45, M["moss_lt"], depth_y=0.85, folds=0.06, seed=7, closed=True,
         flare=0.06, tongue=(0.04, 0.1), thick=0.02, bone="chest")
for k in range(26):
    a = rng.uniform(0, 2 * math.pi)
    rr = rng.uniform(0.17, 0.3)
    p = V((math.cos(a) * rr, math.sin(a) * rr * 0.85, 1.62 - (rr - 0.13) * 0.85 + 0.02))
    ico(p, rng.uniform(0.025, 0.045), M["moss_lt"] if k % 3 else M["moss"], "MossTuft", sub=1, bone="chest", scale=(1, 1, 0.6))
for k, (x, y, s_) in enumerate(((0.27, -0.06, 1.0), (0.31, 0.02, 0.7), (0.22, 0.06, 0.55), (-0.28, 0.06, 0.7))):
    base = V((x, y, 1.62 - (abs(x) - 0.13) * 0.85))
    cyl_between(base, base + V((0, 0, 0.07 * s_)), 0.012 * s_, M["antler"], verts=6, name="ShroomStem", bone="chest")
    sphere(base + V((0, 0, 0.07 * s_)), 0.04 * s_, (1, 1, 0.5), M["glow_soft"], "ShroomCap", bone="chest", segs=12, rings=6)

# ================================================================ HEAD: deep hood, black face, two green eyes, antlers
hood = union("Hood", [
    ("ell", H + V((0, 0.03, 0.02)), (0.17, 0.19, 0.2)),
    ("cap", H + V((0, 0.06, 0.1)), H + V((0, 0.17, 0.25)), 0.11, 0.02),      # drooping hood peak
    ("ell", H + V((0, 0.04, -0.15)), (0.21, 0.19, 0.11)),                    # drape over the neck
    ("ell", H + V((0, -0.12, 0.09)), (0.14, 0.07, 0.07)),                    # brim
], M["hood"], voxel=0.011, bone="head", dec=0.5)
VOID_C, VOID_R = H + V((0, -0.05, -0.02)), V((0.12, 0.1, 0.14))
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1, location=H + V((0, -0.18, -0.03)))
cut = active(); cut.scale = (0.115, 0.13, 0.145); carve(hood, cut)
sphere(VOID_C, 1.0, tuple(VOID_R), M["void"], "FaceVoid", bone="head", segs=20, rings=12)
for sx in (-1, 1):
    ex, ez = 0.048 * sx, VOID_C.z + 0.03
    vy = VOID_C.y - VOID_R.y * math.sqrt(max(0, 1 - (ex / VOID_R.x) ** 2 - ((ez - VOID_C.z) / VOID_R.z) ** 2))
    sphere((ex, vy - 0.004, ez), 0.026, (1.3, 0.5, 0.75), M["eye"], "Eye", bone="head", rot=(0, math.radians(-15 * sx), 0))
# antlers: main beam sweeping out and up, three tines each
for sx in (-1, 1):
    b0 = H + V((0.1 * sx, 0.04, 0.14))
    tip = H + V((0.44 * sx, 0.14, 0.5))
    ctrl = (b0 + tip) / 2 + V((0.08 * sx, -0.02, -0.08))
    horn("AntlerBeam", b0, tip, 0.04, M["antler"], bend=ctrl - (b0 + tip) / 2, n_seg=10, n_around=8, power=0.8, r_end=0.008,
         tip_mat=M["glow_soft"], tip_from=0.92, bone="head")
    for k, (t, d, L) in enumerate(((0.3, (0.05 * sx, -0.08, 1), 0.2), (0.55, (0.25 * sx, -0.05, 1), 0.18), (0.78, (-0.1 * sx, 0.0, 1), 0.14))):
        p = bez(b0, ctrl, tip, t)
        horn("AntlerTine", p, p + V(d).normalized() * L, 0.026 - 0.004 * k, M["antler"], bend=(0.02 * sx, 0, 0), n_seg=6, n_around=6,
             power=0.9, r_end=0.005, tip_mat=M["glow_soft"], tip_from=0.85, bone="head")
    horn("AntlerBrow", b0 + V((0.02 * sx, -0.03, 0.02)), b0 + V((0.14 * sx, -0.16, 0.06)), 0.022, M["antler"], n_seg=5, n_around=6,
         bend=(0, -0.02, 0.03), bone="head")
    for k in range(3):   # moss hanging off the antlers
        p = bez(b0, ctrl, tip, 0.25 + 0.2 * k)
        horn("AntlerMoss", p, p + V((0.01 * sx, 0, -0.08 - 0.03 * k)), 0.016, M["moss_lt"], n_seg=3, n_around=5, bone="head")

# ================================================================ ARMS: long bell sleeves, twig claws
for sd, sx in (("L", 1), ("R", -1)):
    union(f"Sleeve{sd}", [("cap", SH[sd], EL[sd], 0.085, 0.075)], M["moss"], voxel=0.012, bone=f"upperarm.{sd}")
    d = (WR[sd] - EL[sd]).normalized()
    union(f"Cuff{sd}", [("cap", EL[sd], WR[sd] - d * 0.02, 0.075, 0.1)], M["moss"], voxel=0.012, bone=f"forearm.{sd}")
    for k in range(6):   # ragged moss tongues hanging off the cuff
        a = 2 * math.pi * k / 6
        perp = d.orthogonal().normalized()
        q = Quaternion(d, a) @ perp
        p = WR[sd] - d * 0.03 + q * 0.09
        horn("CuffTongue", p, p + V((0, 0, -0.1)) + q * 0.02, 0.025, M["moss_lt"], flat=0.4, n_seg=3, n_around=5, bone=f"forearm.{sd}")
    sphere(WR[sd] + d * 0.02, 0.04, (1, 1, 1), M["bark"], f"Wrist{sd}", bone=f"hand.{sd}")

hl = (WR["L"] - EL["L"]).normalized()
sL = hl.cross(V((0, 1, 0))).normalized()
for k, off in enumerate((-0.04, -0.013, 0.013, 0.04)):   # left: splayed twig claws
    b0 = WR["L"] + hl * 0.04 + sL * off
    horn("TwigL", b0, b0 + hl * 0.17 + sL * off * 1.4 + V((0, -0.06, 0)), 0.014, M["bark"], bend=(0, 0.03, 0.02), n_seg=6, n_around=6,
         power=0.8, bone="hand.L")
horn("TwigThumbL", WR["L"] + V((0, -0.03, 0)), WR["L"] + hl * 0.06 + V((-0.04, -0.1, 0.02)), 0.014, M["bark"], n_seg=5, n_around=6, bone="hand.L")
hR = (WR["R"] - EL["R"]).normalized()
STAFF = V((0, 0, 1))
GRIP = WR["R"] + hR * 0.07
Q = STAFF.cross(hR).normalized()
for k, off in enumerate((-0.045, -0.015, 0.015, 0.045)):  # right twigs wrap the staff
    pts, radii = [], []
    for i in range(8):
        t = i / 7
        ang = math.radians(160 - 280 * t)
        pts.append(GRIP + STAFF * off + (hR * math.cos(ang) + Q * math.sin(ang)) * 0.045)
        radii.append(0.013 * (1 - 0.6 * t))
    sweep("TwigR", pts, radii, M["bark"], n_around=6, bone="hand.R")

# ================================================================ GNARLED STAFF + HANGING LANTERN
gx, gy = GRIP.x, GRIP.y
pts, radii = [], []
for i in range(17):
    t = i / 16
    z = 0.02 + 2.0 * t
    pts.append(V((gx + 0.025 * math.sin(t * 9.0), gy + 0.02 * math.sin(t * 7 + 1), z))); radii.append(0.036 - 0.012 * t)
CC = V((gx - 0.12, gy - 0.04, 2.02))
for i in range(1, 9):
    a = math.radians(180 * i / 8)
    pts.append(CC + V((math.cos(a) * 0.12, -0.04 * math.sin(a), math.sin(a) * 0.11 - 0.02 * i / 8)))
    radii.append(0.024 - 0.012 * i / 8)
sweep("Staff", pts, radii, M["bark"], n_around=8, twist=6, lobes=3, lobe_amp=0.15, bone="hand.R")
for k in range(6):   # knots + twig stubs
    t = rng.uniform(0.15, 0.9)
    i = int(t * 16)
    ico(pts[i] + V((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0)), 0.03, M["bark"], "Knot", sub=1, bone="hand.R")
horn("StaffTwig", pts[13], pts[13] + V((0.12, -0.03, 0.1)), 0.012, M["bark"], n_seg=4, n_around=5, bone="hand.R")
horn("StaffTwig", pts[10], pts[10] + V((-0.1, 0.05, 0.08)), 0.012, M["bark"], n_seg=4, n_around=5, bone="hand.R")
for k in range(10):
    ico(pts[14] + V((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05))), 0.022, M["moss_lt"], "StaffMoss",
        sub=1, bone="hand.R")
HOOK = pts[-1]
LAN_TOP = HOOK - V((0, 0, 0.16))
LAN_C = LAN_TOP - V((0, 0, 0.1))
for k in range(5):   # chain
    torus(HOOK - V((0, 0, 0.012 + 0.028 * k)), 0.012, 0.004, M["iron"], "Chain", zdir=(1, 0, 0) if k % 2 else (0, 1, 0), bone="lantern",
          maj=8, mnr=4)
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.085, radius2=0.02, depth=0.06, location=LAN_TOP + V((0, 0, 0.0)))
finish(active(), M["iron"], name="LanternCap", bone="lantern", smooth=False)
torus(LAN_TOP - V((0, 0, 0.03)), 0.07, 0.01, M["iron"], "LanternRim", bone="lantern", maj=6, mnr=4)
torus(LAN_C - V((0, 0, 0.08)), 0.065, 0.012, M["iron"], "LanternBase", bone="lantern", maj=6, mnr=4)
for k in range(6):
    a = math.pi / 6 + k * math.pi / 3
    cyl_between(LAN_TOP + V((math.cos(a) * 0.068, math.sin(a) * 0.068, -0.03)), LAN_C + V((math.cos(a) * 0.062, math.sin(a) * 0.062, -0.08)),
                0.007, M["iron"], verts=4, name="LanternBar", bone="lantern", smooth=False)
sphere(LAN_C, 0.055, (1, 1, 1.25), M["glow"], "LanternFlame", bone="lantern", segs=14, rings=8)
horn("LanternWick", LAN_C - V((0, 0, 0.08)), LAN_C - V((0, 0, 0.16)), 0.02, M["iron"], n_seg=3, n_around=6, bone="lantern")

# ================================================================ RIG
B = [("root", (0, 0, 0), (0, 0.2, 0), None),
     ("hips", (0, 0, 0.95), (0, 0, 1.1), "root"),
     ("spine", (0, 0, 1.1), (0, 0, 1.3), "hips"),
     ("chest", (0, 0, 1.3), (0, 0, 1.55), "spine"),
     ("neck", (0, 0, 1.55), (0, -0.03, 1.66), "chest"),
     ("head", (0, -0.03, 1.66), (0, -0.05, 1.98), "neck"),
     ("skirt.01", (0, 0, 0.95), (0, 0, 0.5), "hips"),
     ("skirt.02", (0, 0, 0.5), (0, 0, 0.05), "skirt.01")]
for sd, sx in (("L", 1), ("R", -1)):
    B += [(f"shoulder.{sd}", (0.06 * sx, 0, 1.5), SH[sd], "chest"),
          (f"upperarm.{sd}", SH[sd], EL[sd], f"shoulder.{sd}"),
          (f"forearm.{sd}", EL[sd], WR[sd], f"upperarm.{sd}"),
          (f"hand.{sd}", WR[sd], WR[sd] + (WR[sd] - EL[sd]).normalized() * 0.1, f"forearm.{sd}")]
B.append(("lantern", HOOK, LAN_C, "hand.R"))
build_rig(B)
bind({"Cloak": (chain_w([(1.5, "chest"), (1.32, "chest"), (1.18, "spine"), (1.02, "hips"), (0.9, "hips"), (0.55, "skirt.01"),
                         (0.16, "skirt.02")]), ["chest", "spine", "hips", "skirt.01", "skirt.02"])})
S["REF"]["hand.R"] = STAFF


def grip(deg, x=0.0):
    a = math.radians(deg); b = math.radians(deg + 90)
    return ("frame", (x, math.cos(b), math.sin(b)), (x * 0.5, math.cos(a), math.sin(a)))


# ================================================================ ANIMATION (30 fps)
a = new_action("Idle")       # 0..60 loop: slow breath, hood tilts, lantern swings, cloak sways
for f in range(0, 61, 10):
    ph = 2 * math.pi * f / 60; s, c = math.sin(ph), math.cos(ph)
    spec = {"spine": ("rot", Y, 1.5 * s), "chest": ("rot", X, 1.5 + 1.5 * c), "neck": ("rot", (0.3, 0, 1), 5 * s),
            "head": ("rot", (1, 0, 0.5 * s), 3 * c), "upperarm.L": ("rot", X, -4 * s), "hand.L": ("rot", Z, 8 * c),
            "upperarm.R": ("rot", X, 1.5 * s), "lantern": ("rot", (1, 0.3, 0), 9 * s),
            "skirt.01": ("rot", Y, -1.5 * s), "skirt.02": ("rot", (1, 0.5, 0), 2 * c)}
    key(a, f, spec, {"hips": (0, 0, 0.01 * c)}, {"lantern": 1 + 0.05 * c})

a = new_action("Attack")     # 0..30: raise the lantern staff, thrust it at the lane, claw hand casts
key(a, 0, {}, {})
WIND = {"spine": ("rot", X, -8), "chest": ("rot", (1, 0, 0.5), -10), "head": ("rot", X, -8),
        "upperarm.R": ("aim", (-0.5, 0.2, 0.85)), "forearm.R": ("aim", (-0.2, 0.0, 1.0)), "hand.R": grip(80, -0.1),
        "upperarm.L": ("aim", (0.8, 0.2, 0.3)), "forearm.L": ("aim", (0.6, -0.3, 0.75)), "lantern": ("rot", X, -25),
        "skirt.01": ("rot", X, 4)}
key(a, 9, WIND, {"hips": (0, 0.05, 0.02)}, {"lantern": 1.15})
THRUST = {"spine": ("rot", X, 12), "chest": ("rot", (1, 0, -0.3), 14), "head": ("rot", X, 4),
          "upperarm.R": ("aim", (-0.3, -0.9, 0.3)), "forearm.R": ("aim", (-0.1, -0.95, 0.2)), "hand.R": grip(125, -0.05),
          "upperarm.L": ("aim", (0.35, -0.9, 0.2)), "forearm.L": ("aim", (0.1, -0.98, 0.15)), "hand.L": ("rot", X, 30),
          "lantern": ("rot", X, 40), "skirt.01": ("rot", X, -6), "skirt.02": ("rot", X, -6)}
key(a, 14, THRUST, {"hips": (0, -0.14, -0.04)}, {"lantern": 1.35})
T2 = dict(THRUST); T2["lantern"] = ("rot", X, 10)
key(a, 19, T2, {"hips": (0, -0.15, -0.05)}, {"lantern": 1.2})
key(a, 30, {}, {})

a = new_action("Hit")        # 0..18: reels back, antlers toss, lantern jolts
key(a, 0, {}, {})
HIT = {"spine": ("rot", X, -12), "chest": ("rot", (1, 0, 0.4), -10), "head": ("rot", (1, 0, -0.5), -20),
       "upperarm.L": ("aim", (0.9, 0.2, 0.1)), "forearm.L": ("aim", (0.6, -0.2, 0.75)), "upperarm.R": ("rot", X, -14),
       "lantern": ("rot", X, -35), "skirt.01": ("rot", X, 8), "skirt.02": ("rot", X, 6)}
key(a, 4, HIT, {"hips": (0, 0.1, 0.0)})
key(a, 10, {"spine": ("rot", X, 4), "head": ("rot", X, 6), "lantern": ("rot", X, 18), "skirt.01": ("rot", X, -3)}, {"hips": (0, -0.01, 0)})
key(a, 18, {}, {})

a = new_action("Death")      # 0..45, hold: lantern gutters, the cloak sinks into a heap and the body folds onto it
key(a, 0, {}, {})
D1 = {"spine": ("rot", X, -8), "chest": ("rot", X, -10), "head": ("rot", X, -28), "upperarm.L": ("aim", (0.8, -0.2, 0.5)),
      "forearm.L": ("aim", (0.5, -0.4, 0.75)), "lantern": ("rot", X, -20)}
key(a, 8, D1, {"hips": (0, 0.02, 0.03)})
D2 = {"spine": ("rot", X, 18), "chest": ("rot", (1, 0, 0.3), 16), "head": ("rot", X, 25), "upperarm.L": ("aim", (0.4, -0.3, -0.85)),
      "upperarm.R": ("aim", (-0.6, -0.3, -0.6)), "lantern": ("rot", X, 30)}
key(a, 20, D2, {"hips": (0, 0, -0.42)}, {"skirt.01": (1.15, 1.15, 0.55), "lantern": 0.8})
FALL = {"hips": ("rot", X, 20), "spine": ("rot", X, 30), "chest": ("rot", (1, 0, 0.3), 25), "neck": ("rot", X, 10), "head": ("rot", (1, 0.4, 0.6), 25),
        "upperarm.L": ("aim", (0.8, -0.5, -0.3)), "forearm.L": ("aim", (0.4, -0.9, -0.1)),
        "upperarm.R": ("aim", (-0.8, -0.4, -0.3)), "forearm.R": ("aim", (-0.6, -0.8, -0.1)), "hand.R": ("frame", (-0.3, -0.95, 0.0), (-0.95, 0.3, 0.0)),
        "lantern": ("rot", Y, -60), "skirt.01": ("rot", X, -20), "skirt.02": ("rot", X, -10)}
key(a, 34, FALL, {"hips": (0, 0.04, -0.72)}, {"skirt.01": (1.45, 1.45, 0.22), "lantern": 0.6})
key(a, 45, FALL, {"hips": (0, 0.05, -0.75)}, {"skirt.01": (1.5, 1.5, 0.2), "lantern": 0.45})
stash_actions()
rest_pose()

studio(GLOW)
run_outputs(HERE, "warden", "warden.glb", "hero,Attack@14")
