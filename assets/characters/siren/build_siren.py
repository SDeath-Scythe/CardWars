"""Tide Siren (2 stars): graceful sea-witch with a coral crown, flowing kelp hair, a shell-and-scale robe ending in a
swirling water tail (she floats), holding a coral trident. Glow #ff7fa0.
Run:  blender -b -P build_siren.py -- [--preview] [--shots hero,Attack@14|none] [--no-export] [--save-blend]
Outputs: renders/siren_*.png, ../../../game/siren.glb. Facing -Y, Z up, origin on the ground (tail tip ~0.12 m up);
~2.15 m to the crown, trident prongs ~2.3 m.
Helpers: ../hero_lib.py (distilled from ember_wraith/build_wraith.py).
"""
import bpy, bmesh, math, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hero_lib import *  # noqa

init("Siren")
GLOW = "#ff7fa0"
M = {
    "skin": mat("MAT_Siren_Skin", "#8fc4bd", 0.0, 0.45, noise_amt=0.15, noise_scale=10, bump=0.05, sheen=0.2),
    "robe": mat("MAT_Siren_Robe", "#1b3d5e", 0.1, 0.4, noise_amt=0.3, noise_scale=12, bump=0.2, sheen=0.3),
    "scale": mat("MAT_Siren_Scale", "#2f8088", 0.6, 0.25, noise_amt=0.2, noise_scale=30, bump=0.1),
    "shell": mat("MAT_Siren_Shell", "#ead1bd", 0.0, 0.35, noise_amt=0.25, noise_scale=25, bump=0.2, coat=0.5),
    "water": mat("MAT_Siren_Water", "#2ea3c8", 0.0, 0.06, coat=1.0, noise_amt=0.3, noise_scale=4, bump=0.15),
    "foam": mat("MAT_Siren_Foam", "#e2f7f7", 0.0, 0.2, coat=0.6),
    "kelp": mat("MAT_Siren_Kelp", "#3c5a26", 0.0, 0.5, noise_amt=0.3, noise_scale=8, bump=0.2, sheen=0.3),
    "kelp_dk": mat("MAT_Siren_KelpDark", "#2b401c", 0.0, 0.55, noise_amt=0.3, noise_scale=8, bump=0.2),
    "coral": mat("MAT_Siren_Coral", "#e8566e", 0.0, 0.55, noise_amt=0.3, noise_scale=40, bump=0.4),
    "glow": mat("MAT_Siren_CoralGlow", "#ffc0d0", 0, 0.3, emit=GLOW, strength=3.2),
    "eye": mat("MAT_Siren_Eye", "#ffe0ea", 0, 0.3, emit=GLOW, strength=8.0),
    "brow": mat("MAT_Siren_Brow", "#173033", 0, 0.7),
    "wood": mat("MAT_Siren_Driftwood", "#7d7266", 0.0, 0.8, noise_amt=0.3, noise_scale=30, bump=0.3),
    "lip": mat("MAT_Siren_Lip", "#2c5a63", 0, 0.5),
}
rng = random.Random(21)

# ================================================================ LAYOUT
H = V((0, -0.03, 1.76))
SH = {"L": V((0.18, 0.0, 1.49)), "R": V((-0.18, 0.0, 1.49))}
EL = {"L": V((0.31, -0.06, 1.25)), "R": V((-0.3, 0.02, 1.22))}
WR = {"L": V((0.35, -0.25, 1.24)), "R": V((-0.34, -0.17, 1.1))}
TAIL = [V((0, 0.0, 1.0)), V((0.12, -0.08, 0.66)), V((-0.13, 0.08, 0.36)), V((0.08, 0.18, 0.12))]


def tail_point(t):
    p0, p1, p2, p3 = TAIL
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


# ================================================================ BODY (skinned with the robe and the tail)
union("Body", [("ell", (0, 0.0, 1.38), (0.145, 0.105, 0.13)), ("ell", (0, 0.0, 1.2), (0.105, 0.085, 0.13)),
               ("ell", (0, 0.0, 1.05), (0.15, 0.12, 0.1)), ("cap", (0, -0.0, 1.45), (0, -0.02, 1.66), 0.05, 0.042),
               ("ell", (0.13, 0, 1.47), (0.06, 0.06, 0.05)), ("ell", (-0.13, 0, 1.47), (0.06, 0.06, 0.05))],
      M["skin"], voxel=0.01, skin="Body", dec=0.5)
union("Bodice", [("ell", (0, -0.005, 1.35), (0.155, 0.115, 0.115)), ("ell", (0, 0.0, 1.2), (0.115, 0.095, 0.13)),
                 ("ell", (0, 0.0, 1.06), (0.16, 0.13, 0.1))], M["robe"], voxel=0.011, skin="Body", dec=0.5)
for row in range(6):          # rows of overlapping scales down the front of the bodice
    z = 1.42 - row * 0.06
    w = 0.11 - abs(1.25 - z) * 0.1
    n = 5 if row % 2 == 0 else 4
    for k in range(n):
        x = (k - (n - 1) / 2) * (2 * w / max(1, n - 1)) * 0.85
        rz = 0.13 if z > 1.28 else 0.1
        y = -0.115 * math.sqrt(max(0.05, 1 - (x / 0.155) ** 2)) - 0.004 if z > 1.28 else -0.095 * math.sqrt(max(0.05, 1 - (x / 0.115) ** 2)) - 0.004
        sphere((x, y, z), 0.028, (1, 0.3, 1.0), M["scale"], "Scale", segs=10, rings=6, skin="Body", rot=(math.radians(-15), 0, 0))
sphere((0, -0.13, 1.47), 0.03, (1, 0.7, 1), M["glow"], "Pearl", skin="Body")
torus((0, 0, 1.47), 0.07, 0.012, M["shell"], "Necklace", scale=(1.25, 1.35, 1), skin="Body", zdir=(0, 0.25, 1), maj=20, mnr=5)

# shell skirt: tattered robe flaring over the top of the water tail
tattered("Robe", 1.1, 0.8, 0.155, 0.25, 0, 2 * math.pi, 28, 6, 0.6, M["robe"], depth_y=0.85, folds=0.08, seed=6, closed=True,
         hem_mat=M["scale"], flare=0.05, tongue=(0.06, 0.13), thick=0.015, skin="Body")
for k in range(7):   # scallop shells around the hips: flat fans facing out, with ridges
    a = math.radians(-90 + (k - 3) * 40)
    out = V((math.cos(a), math.sin(a) * 0.85, 0)).normalized()
    c = V((0, 0, 1.03)) + V((math.cos(a) * 0.17, math.sin(a) * 0.14, 0)) + out * 0.01
    rot = V((0, -1, 0)).rotation_difference(out)
    sphere(c, 1.0, (0.075, 0.022, 0.062), M["shell"], "Shell", segs=14, rings=8, skin="Body", rot=rot)
    tang = V((-out.y, out.x, 0))
    for j in range(5):
        ang = math.radians(-60 + 30 * j)
        d = V((0, 0, 1)) * math.cos(ang) * 0.055 + tang * math.sin(ang) * 0.065
        cyl_between(c - V((0, 0, 0.05)) + out * 0.012, c + d + out * 0.01, 0.006, M["shell"], verts=5, name="ShellRidge", skin="Body")

# swirling water tail: lobed, twisting sweep + spiralling foam ribbons
pts, radii = [], []
for i in range(41):
    t = i / 40
    pts.append(tail_point(t)); radii.append(0.21 * (1 - t) ** 0.75 + 0.004)
tail = sweep("Tail", pts, radii, M["water"], n_around=24, twist=8.0, lobes=4, lobe_amp=0.2, skin="Body")
sm = tail.modifiers.new("Sub", "SUBSURF"); sm.levels = sm.render_levels = 1
for k in range(3):
    pts, radii = [], []
    for i in range(26):
        t = i / 25
        tt = 0.05 + 0.92 * t
        c0 = tail_point(tt)
        a = k * 2 * math.pi / 3 + t * 9.0
        rr = 0.21 * (1 - tt) ** 0.75 * 1.08 + 0.008
        pts.append(c0 + V((math.cos(a) * rr, math.sin(a) * rr, 0.02)))
        radii.append(0.03 * math.sin(math.pi * min(1, t * 1.05 + 0.03)) + 0.004)
    sweep("Swirl", pts, radii, M["foam"] if k != 1 else M["water"], n_around=6, flat=0.45, skin="Body")
for k in range(8):   # foam droplets flung off the swirl
    t = rng.uniform(0.1, 0.9)
    a = rng.uniform(0, 2 * math.pi)
    rr = 0.2 * (1 - t) ** 0.75 + 0.03
    ico(tail_point(t) + V((math.cos(a) * rr, math.sin(a) * rr, rng.uniform(-0.03, 0.03))), rng.uniform(0.012, 0.026), M["foam"], "Droplet",
        sub=1, skin="Body")

# ================================================================ HEAD: fin ears, glowing eyes, coral crown, kelp hair
head = union("Head", [("ell", H, (0.115, 0.125, 0.14)), ("ell", H + V((0, -0.05, -0.08)), (0.075, 0.075, 0.07)),
                      ("ell", H + V((0, -0.115, -0.01)), (0.012, 0.02, 0.03))], M["skin"], voxel=0.008, bone="head", dec=0.5)


def skull_y(x, z):
    return H.y - 0.125 * math.sqrt(max(0.0, 1 - (x / 0.115) ** 2 - ((z - H.z) / 0.14) ** 2))


for sx in (-1, 1):
    ex, ez = 0.045 * sx, H.z + 0.01
    ey = skull_y(ex, ez)
    sphere((ex, ey + 0.004, ez), 0.026, (1.25, 0.42, 0.72), M["eye"], "Eye", bone="head", rot=(0, math.radians(14 * sx), 0))
    horn("Brow", (0.018 * sx, skull_y(0.018, ez + 0.035) - 0.002, ez + 0.035), (0.075 * sx, skull_y(0.075, ez + 0.045) - 0.0, ez + 0.045), 0.008,
         M["brow"], n_seg=4, n_around=5, bend=(0, -0.006, 0.006), bone="head")
    # fin ears: spined membranes sweeping back
    fb = H + V((0.105 * sx, 0.0, 0.0))
    bm = bmesh.new()
    spine_tips = [fb + V((0.07 * sx, 0.08 + 0.03 * j, 0.1 - 0.06 * j)) for j in range(4)]
    v0 = bm.verts.new(fb); v1 = bm.verts.new(fb + V((0, 0.03, -0.05)))
    vt = [bm.verts.new(p) for p in spine_tips]
    for j in range(3):
        bm.faces.new((v0, vt[j], vt[j + 1]))
    bm.faces.new((v0, vt[3], v1))
    fin = mesh_from_bm(bm, "EarFin", [M["scale"]], thick=0.006, bone="head")
    for p in spine_tips:
        horn("FinSpine", fb, p, 0.008, M["coral"], n_seg=3, n_around=5, tip_mat=M["glow"], tip_from=0.7, bone="head")
pts = [V((x, skull_y(x, H.z - 0.085 + 6 * x * x) - 0.002, H.z - 0.085 + 6 * x * x)) for x in (-0.03, -0.015, 0.0, 0.015, 0.03)]
sweep("Lips", pts, [0.004, 0.007, 0.008, 0.007, 0.004], M["lip"], n_around=5, bone="head")

union("HairCap", [("ell", H + V((0, 0.02, 0.035)), (0.128, 0.13, 0.13)), ("ell", H + V((0, 0.07, -0.06)), (0.125, 0.095, 0.13)),
                  ("ell", H + V((0.1, -0.02, -0.02)), (0.035, 0.07, 0.1)), ("ell", H + V((-0.1, -0.02, -0.02)), (0.035, 0.07, 0.1))],
      M["kelp_dk"], voxel=0.01, bone="head", dec=0.5)

# coral crown: a shell band with branching coral, glowing polyp tips
CR = H + V((0, 0.0, 0.1))
torus(CR, 0.105, 0.016, M["shell"], "CrownBand", scale=(1, 1.1, 1), bone="head", zdir=(0, 0.2, 1), maj=22, mnr=6)
for k in range(7):
    a = math.radians(-90 + (k - 3) * 30)
    out = V((math.cos(a), math.sin(a) * 1.1, 0))
    base = CR + out * 0.1 + V((0, 0.0, 0.01))
    L = 0.3 if k == 3 else (0.22 if k in (2, 4) else 0.16)
    tip = base + (out * 0.45 + V((0, 0.05, 1))).normalized() * L
    horn("Coral", base, tip, 0.022, M["coral"], bend=out * 0.03, n_seg=6, n_around=6, power=0.6, r_end=0.008, tip_mat=M["glow"],
         tip_from=0.86, bone="head")
    for j, t in enumerate((0.45, 0.7)):
        p = base.lerp(tip, t)
        sd = V((-out.y, out.x, 0)) * (1 if (j + k) % 2 else -1)
        horn("CoralBranch", p, p + (sd * 0.6 + out * 0.3 + V((0, 0, 0.8))).normalized() * L * 0.38, 0.013, M["coral"], n_seg=4, n_around=5,
             power=0.6, r_end=0.005, tip_mat=M["glow"], tip_from=0.75, bone="head")

# kelp hair: wavy flat ribbons flowing from the crown down the back (skinned to head + hair chain)
for k in range(11):
    a = math.radians(30 + 120 * k / 10)            # around the back of the head (0 = +X)
    start = H + V((math.cos(a) * 0.1, 0.02 + math.sin(a) * 0.08, 0.07))
    out = V((math.cos(a), math.sin(a), 0))
    L = rng.uniform(0.75, 1.0)
    pts, radii = [], []
    for i in range(14):
        t = i / 13
        sway = math.sin(t * 7 + k) * 0.035 * t
        p = start + out * (0.05 * t ** 0.5 + 0.12 * t) + V((0, 0.13 * t ** 0.7 + 0.05 * t, -L * t)) + V((-out.y, out.x, 0)) * sway
        pts.append(p); radii.append(0.034 * math.sin(math.pi * min(1, 0.2 + t * 0.85)) + 0.006)
    sweep("Kelp", pts, radii, M["kelp"] if k % 2 else M["kelp_dk"], n_around=6, flat=0.22, skin="Hair", flat_axis=out)
for sx in (-1, 1):   # two front locks over the shoulders
    start = H + V((0.1 * sx, -0.02, 0.03))
    pts = [start + V((0.05 * sx * t + 0.02 * sx * math.sin(t * 6), -0.06 * t, -0.45 * t)) for t in [i / 9 for i in range(10)]]
    sweep("KelpFront", pts, [0.03 * math.sin(math.pi * min(1, 0.2 + i / 9 * 0.85)) + 0.006 for i in range(10)], M["kelp"], n_around=6, flat=0.25,
          skin="Hair", flat_axis=(sx, 0, 0))
for k in range(6):   # little air bladders on the kelp (kelp-like read)
    ico(H + V((rng.uniform(-0.12, 0.12), 0.17 + rng.uniform(0, 0.06), -0.25 - rng.uniform(0, 0.4))), 0.018, M["kelp_dk"], "Bladder", sub=1,
        skin="Hair")

# ================================================================ ARMS
for sd, sx in (("L", 1), ("R", -1)):
    union(f"UpperArm{sd}", [("cap", SH[sd], EL[sd], 0.045, 0.036)], M["skin"], voxel=0.008, bone=f"upperarm.{sd}")
    union(f"Forearm{sd}", [("cap", EL[sd], WR[sd], 0.036, 0.03)], M["skin"], voxel=0.008, bone=f"forearm.{sd}")
    d = (WR[sd] - EL[sd]).normalized()
    union(f"Bracer{sd}", [("cap", EL[sd].lerp(WR[sd], 0.45), EL[sd].lerp(WR[sd], 0.92), 0.045, 0.04)], M["scale"], voxel=0.008,
          bone=f"forearm.{sd}")
    horn("ElbowFin", EL[sd].lerp(WR[sd], 0.4) + V((0, 0.03, 0)), EL[sd] + V((0.04 * sx, 0.1, 0.05)), 0.02, M["coral"], flat=0.35,
         n_seg=4, n_around=6, tip_mat=M["glow"], tip_from=0.75, bone=f"forearm.{sd}")
    # scallop pauldron
    c = SH[sd] + V((0.0, 0, 0.035))
    for j in range(6):
        ang = math.radians(-60 + 24 * j)
        dd = V((0.25 * sx, math.sin(ang), -0.15)).normalized()
        horn("PauldronRidge", c, c + (dd + V((0.6 * sx, 0, -0.5))).normalized() * 0.1, 0.03, M["shell"], n_seg=3, n_around=6, flat=0.4,
             power=0.3, r_end=0.016, bone=f"shoulder.{sd}")
    sphere(c, 0.04, (1, 1, 0.7), M["shell"], "PauldronHinge", bone=f"shoulder.{sd}", segs=10, rings=6)

# left hand: open palm up, a glowing tide-pearl hovering above it
hl = (WR["L"] - EL["L"]).normalized()
sphere(WR["L"] + hl * 0.035, 0.035, (1, 1.15, 0.6), M["skin"], "PalmL", bone="hand.L", segs=12, rings=8)
sL = hl.cross(V((0, 0, 1))).normalized()
for k, off in enumerate((-0.025, -0.008, 0.009, 0.026)):
    b0 = WR["L"] + hl * 0.06 + sL * off
    horn("FingerL", b0, b0 + hl * 0.075 + V((0, 0, 0.03)) + sL * off * 0.5, 0.01, M["skin"], bend=(0, 0, 0.01), n_seg=4, n_around=6,
         power=0.5, r_end=0.005, bone="hand.L")
horn("ThumbL", WR["L"] + hl * 0.02 - sL * 0.03, WR["L"] + hl * 0.06 - sL * 0.07 + V((0, 0, 0.03)), 0.011, M["skin"], n_seg=4, n_around=6,
     bone="hand.L")
ORB = WR["L"] + hl * 0.05 + V((0, 0, 0.13))
sphere(ORB, 0.055, (1, 1, 1), M["glow"], "TidePearl", bone="hand.L", segs=16, rings=10)
for k in range(3):
    a = k * 2 * math.pi / 3
    torus(ORB, 0.085, 0.006, M["water"], "PearlRing", zdir=(math.cos(a), math.sin(a), 1.2), bone="hand.L", maj=20, mnr=4)

# right hand: grips the trident
hR = (WR["R"] - EL["R"]).normalized()
TRI = V((0, 0, 1))
GRIP = WR["R"] + hR * 0.055
Q = TRI.cross(hR).normalized()
sphere(WR["R"] + hR * 0.02, 0.034, (1, 1, 1), M["skin"], "PalmR", bone="hand.R", segs=12, rings=8)
for k, off in enumerate((-0.03, -0.01, 0.01, 0.03)):
    pts, radii = [], []
    for i in range(8):
        t = i / 7
        ang = math.radians(160 - 280 * t)
        pts.append(GRIP + TRI * off + (hR * math.cos(ang) + Q * math.sin(ang)) * 0.03)
        radii.append(0.0105 * (1 - 0.4 * t))
    sweep("FingerR", pts, radii, M["skin"], n_around=6, bone="hand.R")

# ================================================================ CORAL TRIDENT (rigid in hand.R)
gx, gy = GRIP.x, GRIP.y
bot, top = V((gx, gy, 0.3)), V((gx, gy, 1.92))
pts = [bot.lerp(top, i / 10) + V((0.008 * math.sin(i * 1.7), 0.008 * math.cos(i * 1.3), 0)) for i in range(11)]
sweep("TridentShaft", pts, [0.022] * 11, M["wood"], n_around=8, lobes=3, lobe_amp=0.12, twist=4, bone="hand.R")
for z in (0.42, 1.85):
    torus((gx, gy, z), 0.026, 0.01, M["shell"], "TridentBand", bone="hand.R", maj=12, mnr=5)
horn("TridentButt", bot + V((0, 0, 0.01)), bot - V((0, 0, 0.14)), 0.03, M["coral"], n_seg=4, n_around=6, tip_mat=M["glow"], tip_from=0.6,
     bone="hand.R")
sphere(top + V((0, 0, 0.03)), 0.05, (1, 1, 0.8), M["coral"], "TridentHub", bone="hand.R", segs=12, rings=8)
for k, (dx, L) in enumerate(((-0.13, 0.3), (0.0, 0.4), (0.13, 0.3))):
    b0 = top + V((dx * 0.25, 0, 0.05))
    tip = top + V((dx, -0.0, 0.05 + L))
    horn("Prong", b0, tip, 0.026, M["coral"], bend=(dx * 0.3, 0, -0.04), n_seg=7, n_around=7, power=0.7, r_end=0.004, tip_mat=M["glow"],
         tip_from=0.78, bone="hand.R")
    for j in range(2):   # knobbly coral side-branches
        p = b0.lerp(tip, 0.4 + 0.25 * j)
        sdv = V((1 if (k + j) % 2 else -1, 0, 0)) if dx == 0 else V((math.copysign(1, dx), 0, 0))
        horn("ProngBranch", p, p + (sdv * 0.5 + V((0, -0.2 * (j - 0.5), 0.8))).normalized() * 0.09, 0.012, M["coral"], n_seg=3, n_around=5,
             r_end=0.004, tip_mat=M["glow"], tip_from=0.6, bone="hand.R")
sphere(top + V((0, -0.045, 0.04)), 0.022, (1, 0.6, 1), M["glow"], "TridentPearl", bone="hand.R")

# ================================================================ RIG
TB = [tail_point(t) for t in (0.0, 0.33, 0.66, 1.0)]
B = [("root", (0, 0, 0), (0, 0.2, 0), None),
     ("hips", (0, 0, 0.98), (0, 0, 1.12), "root"),
     ("spine", (0, 0, 1.12), (0, 0, 1.3), "hips"),
     ("chest", (0, 0, 1.3), (0, 0, 1.5), "spine"),
     ("neck", (0, 0, 1.5), (0, -0.02, 1.64), "chest"),
     ("head", (0, -0.02, 1.64), (0, -0.03, 1.95), "neck"),
     ("hair.01", H + V((0, 0.1, -0.02)), H + V((0, 0.2, -0.32)), "head"),
     ("hair.02", H + V((0, 0.2, -0.32)), H + V((0, 0.25, -0.85)), "hair.01"),
     ("tail.01", TB[0], TB[1], "hips"), ("tail.02", TB[1], TB[2], "tail.01"), ("tail.03", TB[2], TB[3], "tail.02")]
for sd, sx in (("L", 1), ("R", -1)):
    B += [(f"shoulder.{sd}", (0.05 * sx, 0, 1.48), SH[sd], "chest"),
          (f"upperarm.{sd}", SH[sd], EL[sd], f"shoulder.{sd}"),
          (f"forearm.{sd}", EL[sd], WR[sd], f"upperarm.{sd}"),
          (f"hand.{sd}", WR[sd], WR[sd] + (WR[sd] - EL[sd]).normalized() * 0.08, f"forearm.{sd}")]
build_rig(B)
bind({"Body": (chain_w([(1.42, "chest"), (1.3, "chest"), (1.18, "spine"), (1.06, "hips"), (0.92, "hips"), (TB[1].z, "tail.01"),
                        (TB[2].z, "tail.02"), (TB[3].z + 0.08, "tail.03")]), ["chest", "spine", "hips", "tail.01", "tail.02", "tail.03"]),
      "Hair": (chain_w([(H.z + 0.02, "head"), (H.z - 0.12, "head"), (H.z - 0.4, "hair.01"), (H.z - 0.85, "hair.02")]), ["head", "hair.01", "hair.02"])})
S["REF"]["hand.R"] = TRI


def grip(deg, x=0.0):
    a = math.radians(deg); b = math.radians(deg + 90)
    return ("frame", (x, math.cos(b), math.sin(b)), (x * 0.5, math.cos(a), math.sin(a)))


# ================================================================ ANIMATION (30 fps)
a = new_action("Idle")       # 0..60 loop: floating bob, the water tail sways (each segment lags), kelp hair drifts, pearl hovers
for f in range(0, 61, 10):
    ph = 2 * math.pi * f / 60; s, c = math.sin(ph), math.cos(ph)
    s2, c2 = math.sin(ph - 1.0), math.cos(ph - 1.0)
    key(a, f, {"spine": ("rot", Y, 2 * s), "chest": ("rot", (1, 0, 0.3 * s), 2 * c), "neck": ("rot", Z, 4 * s), "head": ("rot", (1, 0, 0.5), 3 * c),
               "hair.01": ("rot", (1, 0.4 * s, 0), 6 + 4 * c2), "hair.02": ("rot", (1, -0.5 * c, 0), 6 * s2),
               "upperarm.L": ("rot", X, 4 * s), "forearm.L": ("rot", (1, 0, 0.3), 5 * c), "upperarm.R": ("rot", X, 2 * c),
               "tail.01": ("rot", Y, 6 * s), "tail.02": ("rot", (0.4, 1, 0), -10 * s2), "tail.03": ("rot", (0.3, 1, 0), 16 * c2)},
        {"hips": (0, 0, 0.04 * s)})

a = new_action("Attack")     # 0..30: coil back, then lunge and drive the trident into the lane
key(a, 0, {}, {})
COIL = {"spine": ("rot", (1, 0, 0.5), -10), "chest": ("rot", (0.3, 0, 1), -20), "head": ("rot", X, -6),
        "upperarm.R": ("aim", (-0.6, 0.45, 0.4)), "forearm.R": ("aim", (-0.2, 0.3, 0.93)), "hand.R": grip(115, -0.1),
        "upperarm.L": ("aim", (0.85, -0.4, 0.2)), "forearm.L": ("aim", (0.4, -0.85, 0.3)),
        "hair.01": ("rot", X, -10), "hair.02": ("rot", X, -6), "tail.01": ("rot", X, -14), "tail.02": ("rot", X, -14), "tail.03": ("rot", X, -18)}
key(a, 9, COIL, {"hips": (0, 0.12, 0.08)})
LUNGE = {"spine": ("rot", X, 14), "chest": ("rot", (1, 0, 0.3), 14), "head": ("rot", X, -4),
         "upperarm.R": ("aim", (-0.25, -0.95, 0.15)), "forearm.R": ("aim", (-0.05, -0.97, 0.1)), "hand.R": grip(195, -0.05),
         "upperarm.L": ("aim", (0.6, 0.6, -0.3)), "forearm.L": ("aim", (0.4, 0.8, -0.2)),
         "hair.01": ("rot", X, -35), "hair.02": ("rot", X, -20), "tail.01": ("rot", X, 18), "tail.02": ("rot", X, 24), "tail.03": ("rot", X, 30)}
key(a, 14, LUNGE, {"hips": (0, -0.32, -0.04)})
L2 = dict(LUNGE); L2["hair.01"] = ("rot", X, -15); L2["hair.02"] = ("rot", X, -25)
key(a, 19, L2, {"hips": (0, -0.3, -0.04)})
key(a, 30, {}, {})

a = new_action("Hit")        # 0..18: knocked back, tail whips forward, hair flies
key(a, 0, {}, {})
key(a, 4, {"spine": ("rot", X, -14), "chest": ("rot", (1, 0, 0.4), -12), "head": ("rot", (1, 0, -0.4), -22),
           "upperarm.L": ("aim", (0.9, 0.1, 0.3)), "upperarm.R": ("rot", X, -12), "hair.01": ("rot", X, -30), "hair.02": ("rot", X, -20),
           "tail.01": ("rot", X, 18), "tail.02": ("rot", X, 22), "tail.03": ("rot", X, 26)}, {"hips": (0, 0.16, 0.05)})
key(a, 10, {"spine": ("rot", X, 4), "head": ("rot", X, 6), "hair.01": ("rot", X, 14), "hair.02": ("rot", X, 10),
            "tail.01": ("rot", X, -6), "tail.02": ("rot", X, -10), "tail.03": ("rot", X, -12)}, {"hips": (0, 0.0, -0.02)})
key(a, 18, {}, {})

a = new_action("Death")      # 0..45, hold: arches up, the water tail gives way, she sinks and sprawls back on the ground
key(a, 0, {}, {})
D1 = {"spine": ("rot", X, -10), "chest": ("rot", X, -12), "head": ("rot", X, -28), "upperarm.L": ("aim", (0.8, -0.1, 0.6)),
      "upperarm.R": ("aim", (-0.8, -0.2, 0.5)), "hair.01": ("rot", X, 10), "tail.02": ("rot", X, 10), "tail.03": ("rot", X, 14)}
key(a, 8, D1, {"hips": (0, 0.02, 0.1)})
D2 = {"spine": ("rot", X, 14), "chest": ("rot", X, 12), "head": ("rot", X, 22), "upperarm.L": ("aim", (0.4, -0.2, -0.9)),
      "upperarm.R": ("aim", (-0.5, -0.3, -0.8)), "tail.01": ("rot", X, -30), "tail.02": ("rot", X, -30), "tail.03": ("rot", X, -25)}
key(a, 20, D2, {"hips": (0, 0.0, -0.45)})
FALL = {"hips": ("rot", X, -45), "spine": ("rot", X, -25), "chest": ("rot", (1, 0, 0.3), -12), "neck": ("rot", (1, 0.3, 0), -10),
        "head": ("rot", (0.3, 0, 1), 35), "hair.01": ("rot", X, -15), "hair.02": ("rot", X, 10),
        "upperarm.L": ("aim", (0.95, 0.2, -0.2)), "forearm.L": ("aim", (0.7, -0.7, -0.1)),
        "upperarm.R": ("aim", (-0.95, 0.1, -0.2)), "forearm.R": ("aim", (-0.6, -0.8, -0.1)), "hand.R": ("frame", (-0.3, -0.95, 0.0), (-0.95, 0.3, 0.0)),
        "tail.01": ("rot", X, -40), "tail.02": ("rot", (1, 0, 0.5), -25), "tail.03": ("rot", (1, 0, -0.6), -20)}
key(a, 34, FALL, {"hips": (0, 0.1, -0.74)})
key(a, 45, FALL, {"hips": (0, 0.12, -0.76)})
stash_actions()
rest_pose()

studio(GLOW)
run_outputs(HERE, "siren", "siren.glb", "hero,Attack@14")
