"""Cinder Tyrant (2 stars): hulking armoured brute of cooled black lava rock with glowing orange cracks, a molten-iron
crown, huge fists, carries a basalt hammer. Glow #ff7a1a.
Run:  blender -b -P build_tyrant.py -- [--preview] [--shots hero,Attack@16|none] [--no-export] [--save-blend]
Outputs: renders/tyrant_*.png, ../../../game/tyrant.glb. Facing -Y, Z up, origin on the ground, ~2.15 m to the crown.
Helpers: ../hero_lib.py (distilled from ember_wraith/build_wraith.py).
"""
import bpy, math, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hero_lib import *  # noqa

init("Tyrant")
GLOW = "#ff7a1a"
M = {
    "rock": mat("MAT_Tyrant_LavaRock", "#1b1817", 0.0, 0.75, noise_amt=0.5, noise_scale=9, bump=0.6),
    "rock_lt": mat("MAT_Tyrant_RockPlate", "#2b2624", 0.1, 0.65, noise_amt=0.45, noise_scale=14, bump=0.5),
    "basalt": mat("MAT_Tyrant_Basalt", "#23262a", 0.05, 0.55, noise_amt=0.35, noise_scale=18, bump=0.3),
    "iron": mat("MAT_Tyrant_Iron", "#2f2724", 1.0, 0.45, noise_amt=0.3, noise_scale=20, bump=0.1),
    "crack": mat("MAT_Tyrant_Crack", GLOW, 0, 0.5, emit=GLOW, strength=1.8),
    "hot": mat("MAT_Tyrant_CrackHot", "#ffb04a", 0, 0.4, emit="#ff9a30", strength=2.4),
    "molten": mat("MAT_Tyrant_MoltenIron", "#ff8a2a", 0.6, 0.35, emit=GLOW, strength=2.5),
    "eye": mat("MAT_Tyrant_Eye", "#ffd27a", 0, 0.3, emit="#ffb040", strength=9.0),
    "void": mat("MAT_Tyrant_Void", "#050302", 0, 1.0),
    "leather": mat("MAT_Tyrant_Hide", "#2a1d16", 0, 0.8, noise_amt=0.3, noise_scale=25),
}
rng = random.Random(5)

# ================================================================ LAYOUT
HEAD_C = V((0, -0.24, 1.66))
SH = {"L": V((0.5, 0.0, 1.5)), "R": V((-0.5, 0.0, 1.5))}
EL = {"L": V((0.7, 0.04, 1.06)), "R": V((-0.7, 0.02, 1.06))}
WR = {"L": V((0.74, -0.1, 0.74)), "R": V((-0.73, -0.14, 0.75))}
HIP = {"L": V((0.21, 0.0, 0.8)), "R": V((-0.21, 0.0, 0.8))}
KN = {"L": V((0.25, -0.06, 0.45)), "R": V((-0.25, -0.06, 0.45))}
AN = {"L": V((0.27, 0.0, 0.12)), "R": V((-0.27, 0.0, 0.12))}
TOE = {"L": V((0.3, -0.26, 0.06)), "R": V((-0.3, -0.26, 0.06))}

# ================================================================ TORSO: massive hunched boulder body (skinned)
torso = union("Torso", [
    ("ell", (0, 0.02, 1.36), (0.43, 0.32, 0.3)),             # chest mass
    ("ell", (0, 0.14, 1.5), (0.36, 0.26, 0.24)),             # hunched back
    ("ell", (0, -0.03, 1.06), (0.33, 0.27, 0.26)),           # gut
    ("ell", (0, 0.0, 0.86), (0.27, 0.22, 0.14)),             # pelvis
    ("ell", (0.16, -0.2, 1.38), (0.17, 0.11, 0.15)), ("ell", (-0.16, -0.2, 1.38), (0.17, 0.11, 0.15)),   # pecs
    ("ell", (0, -0.1, 1.58), (0.2, 0.18, 0.12)),             # neck hump
], M["rock"], voxel=0.022, skin="Body", dec=0.4)
veins(torso, M["crack"], M["hot"], scale=3.2, w_hot=0.025, w=0.07, inset=0.008, seed=2, cover=0.1)
# magma heart showing through a broken sternum
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.1, location=(0, -0.3, 1.36))
c = active(); c.scale = (1.0, 0.9, 1.2); carve(torso, c)
sphere((0, -0.24, 1.36), 0.09, (1, 0.8, 1.2), M["hot"], "Heart", skin="Body")
for k in range(5):   # rock shards rimming the hole
    a = -1.2 + k * 0.6
    horn("HeartShard", (0.11 * math.sin(a), -0.26, 1.36 + 0.12 * math.cos(a)), (0.05 * math.sin(a), -0.33, 1.36 + 0.06 * math.cos(a)),
         0.03, M["rock_lt"], n_seg=4, n_around=6, skin="Body")

# volcanic back spikes with glowing vents (silhouette)
for k, (x, y, z, dx, dy, L) in enumerate(((0.0, 0.32, 1.62, 0.0, 0.25, 0.42), (0.17, 0.3, 1.58, 0.12, 0.25, 0.34),
                                          (-0.17, 0.3, 1.58, -0.12, 0.25, 0.34), (0.3, 0.24, 1.5, 0.22, 0.2, 0.26),
                                          (-0.3, 0.24, 1.5, -0.22, 0.2, 0.26), (0.08, 0.36, 1.36, 0.05, 0.3, 0.24),
                                          (-0.08, 0.36, 1.36, -0.05, 0.3, 0.24))):
    b0 = V((x, y, z))
    horn("BackSpike", b0, b0 + V((dx, dy, L)), 0.09 if k < 3 else 0.07, M["rock_lt"], bend=(0, 0.04, -0.02), n_seg=6, n_around=7,
         tip_mat=M["crack"], tip_from=0.72, power=1.1, bone="chest")

# waist: molten-iron belt + heavy rock fauld slabs
torus((0, -0.01, 0.92), 0.29, 0.045, M["iron"], "Belt", scale=(1, 0.84, 1), bone="hips", maj=28, mnr=8)
sphere((0, -0.26, 0.92), 0.07, (1.2, 0.5, 1.0), M["molten"], "BeltBoss", bone="hips")
for k in range(8):
    a = 2 * math.pi * k / 8 + math.pi / 8
    base = V((math.cos(a) * 0.29, math.sin(a) * 0.245, 0.9))
    out = V((math.cos(a), math.sin(a) * 0.85, 0))
    horn("Fauld", base, base + out * 0.09 + V((0, 0, -0.28 if k % 2 else -0.22)), 0.12, M["rock_lt"], flat=0.35, n_seg=4, n_around=8,
         power=0.6, tip_mat=M["crack"], tip_from=0.8, bone="hips")

# ================================================================ HEAD: low, jutting rock head with a molten-iron crown
head = union("Head", [
    ("ell", HEAD_C, (0.16, 0.16, 0.15)),
    ("ell", HEAD_C + V((0, -0.1, 0.05)), (0.17, 0.07, 0.05)),          # heavy brow
    ("ell", HEAD_C + V((0, -0.08, -0.09)), (0.15, 0.1, 0.07)),         # underbite jaw
    ("ell", HEAD_C + V((0.11, -0.06, -0.03)), (0.06, 0.07, 0.07)), ("ell", HEAD_C + V((-0.11, -0.06, -0.03)), (0.06, 0.07, 0.07)),
], M["rock"], voxel=0.013, bone="head", dec=0.45)
veins(head, M["crack"], M["hot"], scale=5, w_hot=0.02, w=0.06, inset=0.004, seed=6, cover=0.0)
for sx in (-1, 1):
    sphere(HEAD_C + V((0.062 * sx, -0.15, 0.005)), 0.034, (1.2, 0.5, 0.75), M["void"], "EyeSocket", bone="head")
    sphere(HEAD_C + V((0.062 * sx, -0.165, 0.008)), 0.022, (1.4, 0.5, 0.6), M["eye"], "Eye", bone="head",
           rot=(0, math.radians(18 * sx), 0))
    horn("Tusk", HEAD_C + V((0.075 * sx, -0.15, -0.1)), HEAD_C + V((0.1 * sx, -0.2, 0.0)), 0.026, M["rock_lt"], bend=(0.01 * sx, -0.02, 0),
         n_seg=5, n_around=7, tip_mat=M["hot"], tip_from=0.75, bone="head")
for k, x in enumerate((-0.07, -0.025, 0.025, 0.07)):   # lower teeth
    horn("Tooth", HEAD_C + V((x, -0.17, -0.09)), HEAD_C + V((x, -0.18, -0.055)), 0.014, M["rock_lt"], n_seg=3, n_around=5, bone="head")
CROWN_C = HEAD_C + V((0, 0.01, 0.12))
HS = 1.18
torus(CROWN_C, 0.15, 0.03, M["iron"], "CrownBand", scale=(1, 1.05, 0.9), bone="head", maj=24, mnr=8)
torus(CROWN_C + V((0, 0, -0.02)), 0.155, 0.012, M["molten"], "CrownGlow", scale=(1, 1.05, 1), bone="head", maj=24, mnr=6)
for k in range(9):
    a = math.radians(-90 + (k - 4) * 34)
    out = V((math.cos(a), math.sin(a) * 1.05, 0))
    base = CROWN_C + out * 0.15
    L = 0.24 if k == 4 else (0.17 if k % 2 == 0 else 0.13)
    horn("CrownSpike", base, base + out * 0.06 + V((0, 0, L)), 0.034, M["iron"], n_seg=5, n_around=6, flat=0.6,
         tip_mat=M["molten"], tip_from=0.55, bone="head")
for k in range(5):   # molten drips running off the crown
    a = math.radians(-150 + 30 * k)
    p = CROWN_C + V((math.cos(a) * 0.155, math.sin(a) * 0.16, -0.02))
    horn("CrownDrip", p, p + V((0, 0, -0.05 - 0.02 * (k % 2))), 0.014, M["molten"], n_seg=3, n_around=6, power=0.7, bone="head")

_S = Matrix.Translation(HEAD_C) @ Matrix.Scale(HS, 4) @ Matrix.Translation(-HEAD_C)
for o in [o for o in S["CHAR"].objects if o.get("bone") == "head"]:
    o.matrix_world = _S @ o.matrix_world

# ================================================================ SHOULDERS: boulder pauldrons
for sd, sx in (("L", 1), ("R", -1)):
    p = union(f"Pauldron{sd}", [
        ("ell", (0.5 * sx, 0.02, 1.6), (0.24, 0.24, 0.17), (0, 0.3 * sx, 0)),
        ("ell", (0.62 * sx, 0.02, 1.5), (0.17, 0.2, 0.13), (0, 0.7 * sx, 0)),
        ("ell", (0.44 * sx, 0.06, 1.72), (0.12, 0.13, 0.08)),
    ], M["rock_lt"], voxel=0.02, bone=f"shoulder.{sd}", dec=0.4)
    veins(p, M["crack"], M["hot"], scale=3.6, w_hot=0.025, w=0.07, inset=0.006, seed=9 + sx, cover=0.2)
    for k, (dy, ang, L) in enumerate(((-0.08, 0.4, 0.18), (0.05, 0.2, 0.24), (0.12, 0.55, 0.16))):
        b0 = V((0.52 * sx, dy, 1.74))
        horn("ShoulderSpike", b0, b0 + V((math.sin(ang) * sx * L, dy * 0.4, math.cos(ang) * L)), 0.06, M["rock"], n_seg=5, n_around=6,
             tip_mat=M["crack"], tip_from=0.7, bone=f"shoulder.{sd}")

# ================================================================ ARMS + HUGE FISTS
for sd, sx in (("L", 1), ("R", -1)):
    union(f"UpperArm{sd}", [("cap", SH[sd], EL[sd], 0.15, 0.12), ("ell", SH[sd].lerp(EL[sd], 0.4) + V((0, -0.04, 0)), (0.15, 0.14, 0.17))],
          M["rock"], voxel=0.02, bone=f"upperarm.{sd}", dec=0.4)
    fa = union(f"Forearm{sd}", [("cap", EL[sd], WR[sd], 0.13, 0.13), ("ell", EL[sd].lerp(WR[sd], 0.55), (0.17, 0.17, 0.17))], M["rock"],
               voxel=0.02, bone=f"forearm.{sd}", dec=0.4)
    veins(fa, M["crack"], M["hot"], scale=4, w_hot=0.022, w=0.065, inset=0.005, seed=12 + sx, cover=0.1)
    torus(EL[sd].lerp(WR[sd], 0.86), 0.135, 0.03, M["iron"], "Bracer", zdir=WR[sd] - EL[sd], bone=f"forearm.{sd}", maj=20, mnr=6)
    d = (WR[sd] - EL[sd]).normalized()
    fc = WR[sd] + d * 0.12
    fist = union(f"Fist{sd}", [("elld", fc, (0.2, 0.17, 0.17), d),
                               ("elld", fc + d * 0.1 + V((0, -0.06, 0)), (0.16, 0.08, 0.07), V((1, 0, 0))),   # knuckle row
                               ("ell", fc + V((-0.1 * sx, -0.08, 0.03)), (0.06, 0.07, 0.06))], M["rock_lt"], voxel=0.018,
                 bone=f"hand.{sd}", dec=0.4)
    veins(fist, M["crack"], M["hot"], scale=5, w_hot=0.02, w=0.06, inset=0.004, seed=20 + sx, cover=0.3)

# ================================================================ LEGS: short tree-trunk legs, blocky feet
for sd, sx in (("L", 1), ("R", -1)):
    th = union(f"Thigh{sd}", [("cap", HIP[sd], KN[sd], 0.16, 0.13)], M["rock"], voxel=0.02, bone=f"thigh.{sd}", dec=0.4)
    veins(th, M["crack"], M["hot"], scale=4, w_hot=0.02, w=0.06, inset=0.005, seed=30 + sx, cover=0.2)
    union(f"Shin{sd}", [("cap", KN[sd], AN[sd], 0.13, 0.12), ("ell", KN[sd] + V((0, -0.06, 0)), (0.12, 0.08, 0.1))], M["rock_lt"],
          voxel=0.02, bone=f"shin.{sd}", dec=0.4)
    union(f"Foot{sd}", [("ell", AN[sd] + V((0, -0.06, -0.05)), (0.15, 0.22, 0.08)),
                        ("ell", AN[sd] + V((0.05 * sx, -0.22, -0.06)), (0.06, 0.06, 0.05)),
                        ("ell", AN[sd] + V((-0.06 * sx, -0.23, -0.06)), (0.06, 0.06, 0.05))], M["rock"], voxel=0.02, bone=f"foot.{sd}", dec=0.4)
    torus(AN[sd] + V((0, 0, 0.03)), 0.125, 0.025, M["iron"], "Anklet", bone=f"shin.{sd}", maj=20, mnr=6)

# ================================================================ BASALT HAMMER (rigid in hand.R)
dR = (WR["R"] - EL["R"]).normalized()
GRIP = WR["R"] + dR * 0.12
HAX = V((0.0, -0.5, -0.866)).normalized()                      # handle axis: from the grip toward the head
handle_top, handle_bot = GRIP - HAX * 0.22, GRIP + HAX * 0.42
cyl_between(handle_top, handle_bot, 0.04, M["basalt"], verts=8, name="HammerHandle", bone="hand.R", smooth=False)
for k in range(4):
    torus(GRIP + HAX * (0.12 + 0.1 * k), 0.046, 0.012, M["leather"] if k < 3 else M["iron"], "HandleWrap", zdir=HAX, bone="hand.R",
          maj=12, mnr=4)
ico(handle_top - HAX * 0.04, 0.07, M["basalt"], "Pommel", sub=1, bone="hand.R")
HEAD_P = handle_bot + HAX * 0.1
hx = V((1, 0, 0))                                             # basalt column axis (perpendicular to the handle)
import bmesh
for part, (L, R, off) in enumerate(((0.52, 0.16, 0.0), (0.05, 0.175, 0.2), (0.05, 0.175, -0.2))):
    bm = bmesh.new()
    rings = []
    for e in (-L / 2, L / 2):
        rings.append([bm.verts.new(HEAD_P + hx * (e + off) + (HAX * math.cos(a) + hx.cross(HAX) * math.sin(a)) * R)
                      for a in [math.pi / 6 + k * math.pi / 3 for k in range(6)]])
    for k in range(6):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % 6], rings[1][(k + 1) % 6], rings[1][k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_from_bm(bm, "HammerHead", [M["basalt"] if part == 0 else M["iron"]], smooth=False, bone="hand.R")
    bv = o.modifiers.new("Bevel", "BEVEL"); bv.width = 0.012; bv.segments = 1
# glowing striking faces + rune cracks
for e in (-1, 1):
    sphere(HEAD_P + hx * e * 0.262, 0.11, (0.15, 1, 1), M["crack"], "HammerFace", segs=6, rings=4, bone="hand.R",
           rot=V((1, 0, 0)).rotation_difference(hx).to_euler())
for k in range(3):
    a = math.pi / 6 + k * 2 * math.pi / 3 + 0.5
    n_ = HAX * math.cos(a) + hx.cross(HAX) * math.sin(a)
    pts = [HEAD_P + hx * (-0.18 + 0.36 * i / 6) + n_ * (0.142 + 0.004 * math.sin(i * 2.1)) + HAX.cross(n_) * 0.03 * math.sin(i * 1.7 + k)
           for i in range(7)]
    sweep("HammerRune", pts, [0.012] * 7, M["hot"], n_around=5, bone="hand.R")

# ================================================================ RIG
B = [("root", (0, 0, 0), (0, 0.2, 0), None),
     ("hips", (0, 0, 0.8), (0, 0, 1.0), "root"),
     ("spine", (0, 0, 1.0), (0, 0.02, 1.25), "hips"),
     ("chest", (0, 0.02, 1.25), (0, 0.0, 1.55), "spine"),
     ("neck", (0, -0.05, 1.55), (0, -0.18, 1.62), "chest"),
     ("head", (0, -0.18, 1.6), (0, -0.24, 1.88), "neck")]
for sd, sx in (("L", 1), ("R", -1)):
    B += [(f"shoulder.{sd}", (0.12 * sx, 0, 1.5), SH[sd], "chest"),
          (f"upperarm.{sd}", SH[sd], EL[sd], f"shoulder.{sd}"),
          (f"forearm.{sd}", EL[sd], WR[sd], f"upperarm.{sd}"),
          (f"hand.{sd}", WR[sd], WR[sd] + (WR[sd] - EL[sd]).normalized() * 0.2, f"forearm.{sd}"),
          (f"thigh.{sd}", HIP[sd], KN[sd], "hips"),
          (f"shin.{sd}", KN[sd], AN[sd], f"thigh.{sd}"),
          (f"foot.{sd}", AN[sd], TOE[sd], f"shin.{sd}")]
build_rig(B)
bind({"Body": (chain_w([(1.42, "chest"), (1.25, "chest"), (1.12, "spine"), (0.98, "spine"), (0.88, "hips")]), ["chest", "spine", "hips"])})
S["REF"]["hand.R"] = HAX


def hammer(handle_dir, hand_up=(0, 0, 1)):
    """hand.R frame: hammer handle (grip -> head) along handle_dir; the hand axis is solved to stay perpendicular."""
    hd = V(handle_dir).normalized()
    rest_b = (bone_tail("hand.R") - bone_head("hand.R")).normalized()
    # keep the rest angle between the hand bone and the handle
    ang = rest_b.angle(HAX)
    side = hd.cross(V(hand_up)).normalized()
    perp = side.cross(hd).normalized()
    bdir = hd * math.cos(ang) + perp * math.sin(ang)
    return ("frame", bdir, hd)


# ================================================================ ANIMATION (30 fps)
a = new_action("Idle")       # 0..60 loop: heavy breathing, shoulders roll, head scans, fists flex
for f in range(0, 61, 10):
    ph = 2 * math.pi * f / 60; s, c = math.sin(ph), math.cos(ph)
    spec = {"spine": ("rot", X, 1.5 * c), "chest": ("rot", (1, 0, 0.3 * s), -2.5 * c), "neck": ("rot", Z, 6 * s),
            "head": ("rot", (1, 0, 0), 3 * c), "shoulder.L": ("rot", Y, 3 * c), "shoulder.R": ("rot", Y, -3 * c),
            "upperarm.L": ("rot", X, -3 * s), "upperarm.R": ("rot", X, 2 * s), "hand.L": ("rot", (0, 1, 0), 8 * c)}
    loc = {"hips": (0, 0, -0.012 + 0.012 * c)}
    key(a, f, leg_ik(spec, loc), loc)

a = new_action("Attack")     # 0..33: heave the hammer up over the head, slam it into the lane
key(a, 0, leg_ik({}, {}), {})
UP = {"spine": ("rot", X, -10), "chest": ("rot", (1, 0, 0.3), -14), "head": ("rot", X, -10), "neck": ("rot", X, -6),
      "upperarm.R": ("aim", (-0.35, 0.15, 0.92)), "forearm.R": ("aim", (-0.05, 0.35, 0.94)), "hand.R": hammer((0.0, 0.85, 0.5), (0, -1, 0.2)),
      "upperarm.L": ("aim", (0.8, -0.4, 0.2)), "forearm.L": ("aim", (0.4, -0.85, 0.2)), "shoulder.R": ("rot", Y, 10)}
L1 = {"hips": (0, 0.06, 0.02)}
key(a, 12, leg_ik(UP, L1), L1)
U2 = dict(UP); U2["hand.R"] = hammer((0.0, 0.95, 0.15), (0, -1, 0.2)); U2["chest"] = ("rot", (1, 0, 0.3), -18)
key(a, 15, leg_ik(U2, L1), L1)
MID = {"spine": ("rot", X, 8), "chest": ("rot", X, 10), "head": ("rot", X, 4),
       "upperarm.R": ("aim", (-0.25, -0.55, 0.8)), "forearm.R": ("aim", (-0.05, -0.8, 0.6)), "hand.R": hammer((0, -0.3, 0.95), (0, 1, 0.2)),
       "upperarm.L": ("aim", (0.7, -0.1, -0.6))}
L2 = {"hips": (0, -0.05, -0.04)}
key(a, 18, leg_ik(MID, L2), L2)
SLAM = {"spine": ("rot", X, 22), "chest": ("rot", (1, 0, -0.2), 20), "head": ("rot", X, -6), "neck": ("rot", X, -8),
        "upperarm.R": ("aim", (-0.2, -0.95, -0.1)), "forearm.R": ("aim", (-0.05, -0.75, -0.65)), "hand.R": hammer((0.05, -0.55, -0.85), (0, 1, 0)),
        "upperarm.L": ("aim", (0.55, -0.6, -0.5)), "forearm.L": ("aim", (0.2, -0.8, -0.55)), "shoulder.R": ("rot", Y, -6)}
L3 = {"hips": (0, -0.16, -0.14)}
key(a, 21, leg_ik(SLAM, L3), L3)
key(a, 26, leg_ik(SLAM, L3), L3)
key(a, 33, leg_ik({}, {}), {})

a = new_action("Hit")        # 0..18: staggers back a step, head snaps
key(a, 0, leg_ik({}, {}), {})
HIT = {"spine": ("rot", X, -10), "chest": ("rot", (1, 0, 0.4), -12), "head": ("rot", (1, 0, -0.5), -22),
       "upperarm.L": ("aim", (0.85, 0.2, -0.3)), "upperarm.R": ("aim", (-0.85, 0.25, -0.35)), "shoulder.L": ("rot", Y, -8), "shoulder.R": ("rot", Y, 8)}
LH = {"hips": (0, 0.1, -0.03)}
key(a, 4, leg_ik(HIT, LH), LH)
REC = {"spine": ("rot", X, 5), "chest": ("rot", X, 5), "head": ("rot", X, 8)}
L4 = {"hips": (0, -0.02, -0.02)}
key(a, 10, leg_ik(REC, L4), L4)
key(a, 18, leg_ik({}, {}), {})

a = new_action("Death")      # 0..45, hold: roars, drops to its knees, topples face-first, hammer thuds down
key(a, 0, leg_ik({}, {}), {})
D1 = {"spine": ("rot", X, -12), "chest": ("rot", X, -14), "head": ("rot", X, -30), "neck": ("rot", X, -10),
      "upperarm.L": ("aim", (0.85, -0.2, 0.45)), "upperarm.R": ("aim", (-0.85, -0.2, 0.45)), "forearm.L": ("aim", (0.5, -0.5, 0.7)),
      "forearm.R": ("aim", (-0.5, -0.5, 0.7))}
LD1 = {"hips": (0, 0.04, 0.02)}
key(a, 8, leg_ik(D1, LD1), LD1)
KNEEL = {"spine": ("rot", X, 12), "chest": ("rot", X, 10), "head": ("rot", X, 20),
         "upperarm.L": ("aim", (0.5, -0.3, -0.8)), "upperarm.R": ("aim", (-0.5, -0.4, -0.8)), "forearm.R": ("aim", (-0.2, -0.6, -0.75))}
LK = {"hips": (0, 0.05, -0.36)}
FK = {"L": (0.27, 0.42, 0.12), "R": (-0.27, 0.42, 0.12)}
key(a, 20, leg_ik(KNEEL, LK, FK), LK)
FALL = {"hips": ("rot", X, 30), "spine": ("rot", X, 28), "chest": ("rot", (1, 0, 0.2), 22), "neck": ("rot", X, -20), "head": ("rot", (1, 0, 0.7), -10),
        "upperarm.L": ("aim", (0.7, -0.6, -0.1)), "forearm.L": ("aim", (0.3, -0.9, 0.0)),
        "upperarm.R": ("aim", (-0.7, -0.55, -0.2)), "forearm.R": ("aim", (-0.4, -0.9, -0.1)), "hand.R": hammer((-0.9, -0.2, -0.05), (0, 0, 1))}
LF = {"hips": (0, -0.05, -0.5)}
FF = {"L": (0.3, 0.5, 0.12), "R": (-0.3, 0.48, 0.12)}
key(a, 34, leg_ik(FALL, LF, FF), LF)
LF2 = {"hips": (0, -0.08, -0.53)}
key(a, 45, leg_ik(FALL, LF2, FF), LF2)
stash_actions()
rest_pose()

studio(GLOW)
run_outputs(HERE, "tyrant", "tyrant.glb", "hero,Attack@21")
