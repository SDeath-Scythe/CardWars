"""Build the night-graveyard diorama around the Lane Rumble card table and export it to GLB.

    blender -b -P assets/environment/build_graveyard.py -- [--out PATH] [--blend PATH] [--seed N]

Coordinates: Blender Z up (three.js Y up). Blender (x, y, z) -> three.js (x, z, -y).
The enemy side of the table (three.js -Z) is Blender +Y. Ground plane at z = -0.95.
Clear zone (no props): x in [-4.6, 4.6], y in [-3.4, 3.4]; enemy hero at Blender (0, 4.0);
player hero at Blender (-5.0, -1.2).

Only glTF-safe materials are used: Base Color (from the 'Col' colour attribute or a constant),
Roughness, Metallic, Emission. Lantern / candle flames are separate objects named FLAME_*,
spirit wisps SPIRIT_*, and empties LIGHT_* mark where the game can hang extra point lights.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise, kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envlib import *  # noqa

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = arg('--out', os.path.join(ROOT, 'game', 'assets', 'env', 'graveyard.glb'))
BLEND = arg('--blend', '')
SEED = int(arg('--seed', '7'))
R = random.Random(SEED)

reset()
C_ENV = collection('Graveyard')

# ----------------------------------------------------------------------------- palette (sRGB hex -> linear)
STONES = [hexlin(h) for h in ('#5b6b72', '#4e5f68', '#62706e', '#55635f', '#6a7678', '#4a5961', '#5f6a66')]
STONE_DARK = hexlin('#2c363b')
MOSS = hexlin('#3d5a2a')
MOSS2 = hexlin('#4a6131')
LICHEN = hexlin('#8e9c78')
GRASS_A = hexlin('#1b2a24')
GRASS_B = hexlin('#2a3c2b')
GRASS_DRY = hexlin('#4a4a30')
DIRT = hexlin('#2b241d')
DIRT_DARK = hexlin('#1a1714')
GRAVEL = hexlin('#3e4442')
BARK = hexlin('#2b2a2b')
BARK_LIGHT = hexlin('#4a4846')
IRON = hexlin('#1d1f22')
RUST = hexlin('#4d2e1c')
HILL = hexlin('#070e12')
HILL_TOP = hexlin('#0b161c')
WAX = hexlin('#d9cdae')

M_STONE = mat_vc('M_stone', rough=0.92)
M_GROUND = mat_vc('M_ground', rough=1.0)
M_GRASS = mat_vc('M_grass', rough=0.95, double=True)
M_BARK = mat_vc('M_bark', rough=0.95)
M_IRON = mat_vc('M_iron', rough=0.55, metal=0.6)
M_HILL = mat_vc('M_hill', rough=1.0)
M_WAX = mat_vc('M_wax', rough=0.6)
M_CROW = mat_flat('M_crow', hexlin('#0e1014'), rough=0.45, metal=0.1)
M_FLAME = mat_flat('M_flame', hexlin('#ffb15a'), rough=1.0, emit=hexlin('#ff9a3a'), strength=8.0)
M_DOOR = mat_flat('M_doorglow', hexlin('#5fc8f0'), rough=1.0, emit=hexlin('#3ab4f0'), strength=1.7)
M_SPIRIT = mat_flat('M_spirit', hexlin('#a8ecff'), rough=1.0, emit=hexlin('#62d2ff'), strength=7.0)
M_WINDOW = mat_flat('M_window', hexlin('#ffb060'), rough=1.0, emit=hexlin('#ff9040'), strength=2.5)
M_MOON = mat_flat('M_moon', hexlin('#e6eef2'), rough=1.0, emit=hexlin('#dfeaf2'), strength=2.0)
M_PIT = mat_flat('M_pit', hexlin('#070808'), rough=1.0)

# ----------------------------------------------------------------------------- layout
ENEMY_HERO = (0.0, 4.0)
PLAYER_HERO = (-5.0, -1.2)
MAUS_C = Vector((0.0, 8.4))
MAUS_RECT = (-3.2, 3.2, 5.4, 10.8)


def in_rect(x, y, r, m=0.0):
    return r[0] - m <= x <= r[1] + m and r[2] - m <= y <= r[3] + m


def dist_clear(x, y):
    dx = max(abs(x) - 4.9, 0.0)
    dy = max(abs(y) - 3.7, 0.0)
    d = math.hypot(dx, dy)
    d = min(d, math.hypot(x - ENEMY_HERO[0], y - ENEMY_HERO[1]) - 1.7)
    d = min(d, math.hypot(x - PLAYER_HERO[0], y - PLAYER_HERO[1]) - 1.5)
    mx = max(MAUS_RECT[0] - x, x - MAUS_RECT[1], 0.0)
    my = max(MAUS_RECT[2] - y, y - MAUS_RECT[3], 0.0)
    d = min(d, math.hypot(mx, my) + 0.2)
    return d


def is_clear(x, y, m=0.0):
    return dist_clear(x, y) < m


# paths (polylines in XY)
def rounded_rect(hx, hy, cy, rad, n=6):
    pts = []
    corners = [(hx - rad, hy - rad + cy, 0), (-hx + rad, hy - rad + cy, 90),
               (-hx + rad, -hy + rad + cy, 180), (hx - rad, -hy + rad + cy, 270)]
    for cx, ccy, a0 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append(Vector((cx + rad * math.cos(a), ccy + rad * math.sin(a))))
    pts.append(pts[0])
    return pts


PATHS = [
    rounded_rect(5.5, 4.4, 0.4, 1.8),
    [Vector(p) for p in [(0, 4.8), (0.05, 5.3), (0, 5.85)]],
    [Vector(p) for p in [(-5.5, 0.9), (-7.2, 1.3), (-9.0, 1.1), (-11.0, 1.4), (-13.5, 1.0), (-16, 1.6)]],
    [Vector(p) for p in [(5.5, 0.6), (7.4, 0.2), (9.4, 0.7), (11.6, 0.3), (14.5, 0.9)]],
    [Vector(p) for p in [(3.9, 4.7), (5.2, 6.4), (5.6, 8.6), (6.6, 10.6), (7.2, 13.0), (8.5, 16.0)]],
]


def resample(poly, step):
    out = []
    for a, b in zip(poly[:-1], poly[1:]):
        L = (b - a).length
        n = max(1, int(L / step))
        for i in range(n):
            out.append((a.lerp(b, i / n), (b - a).normalized()))
    out.append((poly[-1], (poly[-1] - poly[-2]).normalized()))
    return out


PATH_SAMPLES = [s for p in PATHS for s in resample(p, 0.25)]
PATH_KD = kdtree.KDTree(len(PATH_SAMPLES))
for i, (p, d) in enumerate(PATH_SAMPLES):
    PATH_KD.insert((p.x, p.y, 0), i)
PATH_KD.balance()


def dist_path(x, y):
    co, i, d = PATH_KD.find((x, y, 0))
    return d


OCC = []  # (x, y, r) occupied footprints


def free(x, y, r):
    for ox, oy, orr in OCC:
        if (x - ox) ** 2 + (y - oy) ** 2 < (r + orr) ** 2:
            return False
    return True


def occupy(x, y, r):
    OCC.append((x, y, r))


MOUNDS = []  # (cx, cy, dirx, diry, len, width, height)


def ground_z(x, y):
    d = dist_clear(x, y)
    k = smoothstep(0.2, 3.0, d)
    n = fbm((x * 0.12, y * 0.12, 0.5), 3) * 0.55 + fbm((x * 0.55, y * 0.55, 7.0), 2) * 0.07
    r = math.hypot(x, y - 4.0)
    far = smoothstep(13.0, 27.0, r) * 1.6
    z = GROUND + k * (n * 0.85 + far)
    for (cx, cy, dx, dy, L, W, H) in MOUNDS:
        lx = (x - cx) * dx + (y - cy) * dy
        ly = -(x - cx) * dy + (y - cy) * dx
        q = (lx / L) ** 2 + (ly / W) ** 2
        if q < 1.0:
            z += H * (1 - q) ** 1.5
    dp = dist_path(x, y)
    z -= 0.035 * (1 - smoothstep(0.3, 0.8, dp)) * k
    return z


# ----------------------------------------------------------------------------- placement planning
TREES = [(-7.7, 6.4, 7.2, 11), (8.3, 5.6, 7.6, 23), (-9.2, -2.9, 6.6, 31), (9.4, -3.3, 6.2, 47)]
for x, y, h, s in TREES:
    occupy(x, y, 1.3)

LANTERNS = [(-2.35, 5.55), (2.35, 5.55), (-6.2, 3.7), (6.3, 4.0), (-6.6, -3.9), (6.6, -4.1)]
for x, y in LANTERNS:
    occupy(x, y, 0.55)

FENCE_RUNS = [((-11.2, -7.0), (-11.2, 0.5)), ((-11.2, 2.3), (-11.2, 9.8)), ((-11.2, 9.8), (-4.6, 12.9)),
              ((11.4, 3.2), (11.4, 10.6))]
OPEN_GRAVE = (8.6, 9.2, math.radians(12))
occupy(OPEN_GRAVE[0], OPEN_GRAVE[1], 1.6)


def near_fence(x, y, m):
    for (a, b) in FENCE_RUNS:
        a, b = Vector(a), Vector(b)
        p = Vector((x, y))
        t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))
        if (a.lerp(b, t) - p).length < m:
            return True
    return False


# gravestone plan
STONE_PLAN = []
spacing = 1.55
yy = -8.0
row = 0
while yy < 16.5:
    xx = -14.0 + (row % 2) * 0.7
    while xx < 14.0:
        x = xx + R.uniform(-0.35, 0.35)
        y = yy + R.uniform(-0.25, 0.25)
        xx += spacing * R.uniform(0.85, 1.25)
        if is_clear(x, y, 0.55):
            continue
        if dist_path(x, y) < 0.85 or near_fence(x, y, 0.6):
            continue
        rr = math.hypot(x, y - 4)
        if rr > 15.5:
            continue
        if y < -4.5 and x > -5.0 and R.random() < 0.55:
            continue
        if not free(x, y, 0.55):
            continue
        occupy(x, y, 0.55)
        STONE_PLAN.append((x, y))
    yy += spacing * 1.15
    row += 1

for (x, y) in STONE_PLAN:
    yaw = R.gauss(0, 0.18)
    dx, dy = math.sin(yaw), -math.cos(yaw)  # facing roughly -Y (toward the table / camera)
    if R.random() < 0.75:
        MOUNDS.append((x + dx * 0.95, y + dy * 0.95, dx, dy, 0.95, 0.42, R.uniform(0.07, 0.16)))

# ----------------------------------------------------------------------------- ground
def axis(lo, hi, a, b, fine, coarse):
    mid = [a]
    x = a
    while x < b - 1e-6:
        x = min(b, x + fine)
        mid.append(x)
    right, x, s = [], b, fine
    while x < hi - 1e-6:
        s = min(coarse, s * 1.2)
        x = min(hi, x + s)
        right.append(x)
    left, x, s = [], a, fine
    while x > lo + 1e-6:
        s = min(coarse, s * 1.2)
        x = max(lo, x - s)
        left.append(x)
    return left[::-1] + mid + right


def build_ground():
    xs = axis(-36, 36, -13.5, 13.5, 0.5, 3.5)
    ys = axis(-22, 42, -8.0, 16.5, 0.5, 3.5)
    verts, faces = [], []
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            verts.append((x, y, ground_z(x, y)))
    nx = len(xs)
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    ob = mesh_obj('Ground', verts, faces, M_GROUND, C_ENV, smooth=True)

    def col(p, n, f):
        x, y = p.x, p.y
        n1 = fbm((x * 0.35, y * 0.35, 1.3), 3)
        n2 = fbm((x * 0.9, y * 0.9, 4.1), 2)
        c = lerp3(GRASS_A, GRASS_B, 0.5 + n1 * 0.9)
        c = lerp3(c, GRASS_DRY, smoothstep(0.25, 0.6, n2) * 0.35)
        c = lerp3(c, DIRT, smoothstep(0.1, 0.45, -n1) * 0.7)
        dc = dist_clear(x, y)
        c = lerp3(c, DIRT_DARK, (1 - smoothstep(-0.5, 1.5, dc)) * 0.65)  # trampled earth by the table
        dp = dist_path(x, y)
        c = lerp3(c, GRAVEL, (1 - smoothstep(0.35, 0.95, dp)) * 0.85)
        h = p.z - GROUND
        for (cx, cy, dx, dy, L, W, H) in MOUNDS:
            if (x - cx) ** 2 + (y - cy) ** 2 < (L + 0.2) ** 2:
                lx = (x - cx) * dx + (y - cy) * dy
                ly = -(x - cx) * dy + (y - cy) * dx
                q = (lx / L) ** 2 + (ly / W) ** 2
                if q < 1.2:
                    c = lerp3(c, DIRT, (1.2 - q) * 0.6)
        return c
    paint(ob, col)
    return ob


# ----------------------------------------------------------------------------- gravestones
def stone_profile(kind, w, h, rng):
    r = w / 2
    B = -0.3
    if kind == 'round':
        pts = [(-r, B), (r, B)]
        for i in range(9):
            a = math.pi * i / 8
            pts.append((r * math.cos(a), h - r + r * math.sin(a)))
        return pts
    if kind == 'gothic':
        hs = h - 0.866 * w
        pts = [(-r, B), (r, B)]
        for i in range(5):
            a = math.radians(60 * i / 4)
            pts.append((-r + w * math.cos(a), hs + w * math.sin(a)))
        for i in range(1, 5):
            a = math.radians(60 - 60 * i / 4)
            pts.append((r - w * math.cos(a), hs + w * math.sin(a)))
        return pts
    if kind == 'flat':
        c = w * 0.18
        return [(-r, B), (r, B), (r, h - c), (r - c, h), (-r + c, h), (-r, h - c)]
    if kind == 'shoulder':
        h1 = h - 0.45 * w
        rr = r * 0.72
        pts = [(-r, B), (r, B), (r, h1), (rr, h1 + 0.05)]
        for i in range(1, 8):
            a = math.pi * i / 8
            pts.append((rr * math.cos(a), h1 + 0.05 + rr * math.sin(a) * 1.1))
        pts += [(-rr, h1 + 0.05), (-r, h1)]
        return pts
    if kind == 'broken':
        pts = [(-r, B), (r, B)]
        n = 5
        for i in range(n + 1):
            x = r - w * i / n
            pts.append((x, h * rng.uniform(0.55, 0.85) + (0.12 if i in (0, n) else 0) * rng.random()))
        return pts
    if kind == 'cross':
        aw = w * 0.3
        ay = h * 0.6
        a2 = aw / 2
        return [(-a2, B), (a2, B), (a2, ay), (r, ay), (r, ay + aw), (a2, ay + aw), (a2, h),
                (-a2, h), (-a2, ay + aw), (-r, ay + aw), (-r, ay), (-a2, ay)]
    raise ValueError(kind)


def biggest_front_face(bm):
    best, ba = None, 0
    for f in bm.faces:
        if f.normal.y < -0.95 and f.calc_area() > ba:
            best, ba = f, f.calc_area()
    return best


def make_stone_bm(kind, w, h, t, rng):
    bm = bmesh.new()
    pts = stone_profile(kind, w, h, rng)
    bm_prism_profile(bm, pts, t)
    recalc_normals(bm)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.016, segments=1, affect='EDGES', clamp_overlap=True)
    recalc_normals(bm)
    if kind in ('round', 'gothic', 'flat', 'shoulder'):
        f = biggest_front_face(bm)
        if f:
            r1 = bmesh.ops.inset_individual(bm, faces=[f], thickness=w * 0.1, depth=0.0)
            r2 = bmesh.ops.inset_individual(bm, faces=[f], thickness=0.02, depth=-0.012)
            f.material_index = 1  # engraved panel (painted darker, reset later)
    if kind == 'cross':
        bm_box(bm, 0, 0, -0.17, w * 0.7, t * 2.4, 0.3)
    return bm


def fill_holes(bm):
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    recalc_normals(bm)


def stone_painter(base, moss_amt, zbase):
    def fn(p, n, f):
        nn = noise.noise(p * 5.0)
        c = lerp3(base, mul3(base, 0.7), 0.5 + 0.5 * nn)
        rel = p.z - zbase
        c = lerp3(c, STONE_DARK, smoothstep(0.35, -0.05, rel) * 0.6)
        m = (smoothstep(0.3, 0.9, n.z) * 0.9 + smoothstep(0.4, 0.0, rel) * 0.8)
        m *= smoothstep(-0.25, 0.35, fbm(p * 2.2, 2) + moss_amt - 0.5)
        c = lerp3(c, lerp3(MOSS, MOSS2, 0.5 + nn), min(1, m * moss_amt * 1.4))
        if noise.noise(p * 11.0 + Vector((3, 1, 2))) > 0.55:
            c = lerp3(c, LICHEN, 0.45)
        if f.material_index == 1:
            c = mul3(c, 0.42)
        return c
    return fn


def build_gravestones():
    pieces = []
    kinds = ['round'] * 5 + ['gothic'] * 3 + ['flat'] * 3 + ['shoulder'] * 3 + ['broken'] * 3 + ['cross'] * 2
    for idx, (x, y) in enumerate(STONE_PLAN):
        rng = random.Random(SEED * 1000 + idx)
        kind = rng.choice(kinds)
        w = rng.uniform(0.5, 0.78)
        h = rng.uniform(0.7, 1.25) * (1.25 if kind == 'cross' else 1.0)
        if y > 9 and rng.random() < 0.3:
            h *= 1.25
        t = rng.uniform(0.13, 0.2)
        bm = make_stone_bm(kind, w, h, t, rng)
        zb = ground_z(x, y)
        yaw = rng.gauss(0, 0.18)
        if rng.random() < 0.12:
            yaw += rng.uniform(-0.8, 0.8)
        tilt_x = rng.gauss(0, 0.09)
        tilt_y = rng.gauss(0, 0.07)
        if rng.random() < 0.22:
            tilt_x += rng.choice([-1, 1]) * rng.uniform(0.15, 0.3)  # strongly leaning
        M = Matrix.Translation((x, y, zb)) @ Matrix.Rotation(yaw, 4, 'Z') @ \
            Matrix.Rotation(tilt_x, 4, 'X') @ Matrix.Rotation(tilt_y, 4, 'Y')
        base = rng.choice(STONES)
        moss = rng.uniform(0.25, 1.0)
        crack = kind in ('round', 'gothic', 'flat', 'shoulder') and rng.random() < 0.3
        objs = []
        if crack:
            co = Vector((rng.uniform(-0.1, 0.1), 0, h * rng.uniform(0.4, 0.65)))
            no = Vector((rng.uniform(-0.6, 0.6), 0, 1)).normalized()
            top = bm.copy()
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no,
                                   clear_outer=True)
            fill_holes(bm)
            bmesh.ops.bisect_plane(top, geom=top.verts[:] + top.edges[:] + top.faces[:], plane_co=co, plane_no=no,
                                   clear_inner=True)
            fill_holes(top)
            if rng.random() < 0.45:
                # the top has fallen onto the grave in front
                piv = co
                Mt = Matrix.Translation((rng.uniform(-0.2, 0.2), -0.55 - h * 0.35, -co.z + t / 2 + 0.02 - 0.3 * 0)) @ \
                    Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-84), 4, 'X') @ \
                    Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'Y') @ Matrix.Translation(-piv)
            else:
                piv = co + Vector((0, 0, 0))
                Mt = Matrix.Translation((rng.uniform(-0.03, 0.03), 0.0, 0.015)) @ Matrix.Translation(piv) @ \
                    Matrix.Rotation(rng.uniform(-0.12, 0.12), 4, 'Y') @ Matrix.Rotation(rng.uniform(-0.06, 0.06), 4, 'X') @ \
                    Matrix.Translation(-piv)
            ob2 = bm_to_obj(top, 'gs_top', M_STONE, C_ENV)
            ob2.matrix_world = M @ Mt if True else M
            objs.append(ob2)
        ob = bm_to_obj(bm, 'gs', M_STONE, C_ENV)
        ob.matrix_world = M
        objs.append(ob)
        for o in objs:
            apply_xform(o)
            paint(o, stone_painter(base, moss, zb))
            for p in o.data.polygons:
                p.material_index = 0
        pieces += objs
    # a few obelisks / pedestals with urns for silhouette variety (back rows)
    for k, (x, y) in enumerate([(-6.0, 10.6), (4.6, 11.8), (-9.6, 7.0), (10.0, 1.8)]):
        if not free(x, y, 0.4):
            pass
        rng = random.Random(900 + k)
        zb = ground_z(x, y)
        bm = bmesh.new()
        bm_box(bm, 0, 0, 0.0, 0.7, 0.7, 0.5)
        bm_box(bm, 0, 0, 0.3, 0.55, 0.55, 0.12)
        hgt = rng.uniform(1.8, 2.6)
        if k % 2 == 0:
            v = bm_cyl(bm, 0, 0, 0.36, 0.36 + hgt, 0.27, 0.17, seg=4)
            bmesh.ops.rotate(bm, verts=v, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
            v = bm_cyl(bm, 0, 0, 0.36 + hgt, 0.36 + hgt + 0.3, 0.17, 0.0, seg=4)
            bmesh.ops.rotate(bm, verts=v, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
        else:
            bm_box(bm, 0, 0, 0.36 + hgt * 0.35, 0.4, 0.4, hgt * 0.7)
            bm_box(bm, 0, 0, 0.36 + hgt * 0.7 + 0.05, 0.5, 0.5, 0.1)
            bm_cyl(bm, 0, 0, 0.36 + hgt * 0.7 + 0.1, 0.36 + hgt * 0.7 + 0.22, 0.1, 0.2, seg=8)
            bm_cyl(bm, 0, 0, 0.36 + hgt * 0.7 + 0.22, 0.36 + hgt * 0.7 + 0.45, 0.2, 0.12, seg=8)
            bm_cyl(bm, 0, 0, 0.36 + hgt * 0.7 + 0.45, 0.36 + hgt * 0.7 + 0.5, 0.14, 0.14, seg=8)
        ob = bm_to_obj(bm, 'obelisk', M_STONE, C_ENV)
        ob.matrix_world = Matrix.Translation((x, y, zb - 0.1)) @ Matrix.Rotation(rng.gauss(0, 0.05), 4, 'X') @ \
            Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, 'Z')
        apply_xform(ob)
        paint(ob, stone_painter(rng.choice(STONES), 0.8, zb))
        occupy(x, y, 0.6)
        pieces.append(ob)
    # ledger tombs (flat slabs on a low plinth) near the table sides
    for k, (x, y, yaw) in enumerate([(6.9, 2.0, 0.1), (-7.4, 4.4, -0.15), (7.6, -1.6, 0.05), (-3.8, 10.2, 0.2)]):
        rng = random.Random(700 + k)
        zb = ground_z(x, y)
        bm = bmesh.new()
        bm_box(bm, 0, 0, 0.05, 0.95, 1.9, 0.45)
        bm_box(bm, 0, 0, 0.32, 1.05, 2.0, 0.1)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=1, affect='EDGES', clamp_overlap=True)
        bm_box(bm, 0, 0.75, 0.62, 0.8, 0.14, 0.55)  # small headstone on the slab
        ob = bm_to_obj(bm, 'ledger', M_STONE, C_ENV)
        ob.matrix_world = Matrix.Translation((x, y, zb)) @ Matrix.Rotation(yaw, 4, 'Z') @ \
            Matrix.Rotation(rng.gauss(0, 0.04), 4, 'Y')
        apply_xform(ob)
        paint(ob, stone_painter(rng.choice(STONES), 0.9, zb))
        pieces.append(ob)
    return join(pieces, 'Gravestones')


# ----------------------------------------------------------------------------- mausoleum
def subdiv_box(bm, verts, cuts):
    vs = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)


def build_mausoleum():
    cx, cy = MAUS_C
    g = ground_z(cx, cy - 1.0) - 0.02
    bm = bmesh.new()
    subdiv_box(bm, bm_box(bm, cx, cy - 0.2, g + 0.1, 5.8, 4.8, 0.5), 5)
    subdiv_box(bm, bm_box(bm, cx, cy - 0.1, g + 0.45, 5.1, 4.1, 0.2), 4)
    bm_box(bm, cx, cy - 2.85, g + 0.06, 2.0, 0.55, 0.3)
    bm_box(bm, cx, cy - 3.3, g - 0.02, 2.2, 0.5, 0.2)
    subdiv_box(bm, bm_box(bm, cx, cy + 0.25, g + 0.55 + 1.4, 4.0, 3.0, 2.8), 7)
    # corner pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_box(bm, cx + sx * 1.95, cy + 0.25 + sy * 1.45, g + 1.95, 0.3, 0.3, 2.8)
    # portico columns
    for x in (-1.75, -1.05, 1.05, 1.75):
        bm_box(bm, cx + x, cy - 1.85, g + 0.63, 0.44, 0.44, 0.16)
        bm_cyl(bm, cx + x, cy - 1.85, g + 0.7, g + 3.15, 0.17, 0.15, seg=10)
        bm_box(bm, cx + x, cy - 1.85, g + 3.2, 0.46, 0.46, 0.14)
    subdiv_box(bm, bm_box(bm, cx, cy - 0.05, g + 3.45, 4.7, 4.0, 0.36), 4)
    bm_box(bm, cx, cy - 0.05, g + 3.69, 4.85, 4.15, 0.12)
    # pediment
    v, f = bm_prism_profile(bm, [(-2.35, 0), (2.35, 0), (0, 1.15)], 3.9)
    bmesh.ops.translate(bm, verts=v, vec=(cx, cy - 0.05, g + 3.75))
    # roof slabs
    ang = math.atan2(1.15, 2.35)
    L = math.hypot(2.35, 1.15) + 0.25
    for s in (-1, 1):
        rot = Matrix.Rotation(s * ang, 3, 'Y')
        off = rot @ Vector((0, 0, 0.09))
        bm_box(bm, cx + s * 1.12 + off.x, cy - 0.05, g + 3.75 + 0.575 + off.z, L, 4.25, 0.14, rot)
    # tympanum inner panel (darker inset)
    v, f = bm_prism_profile(bm, [(-1.7, 0.15), (1.7, 0.15), (0, 0.95)], 0.05)
    bmesh.ops.translate(bm, verts=v, vec=(cx, cy - 2.03, g + 3.75))
    for ff in f:
        ff.material_index = 1
    # apex cross + corner urns
    v, f = bm_prism_profile(bm, stone_profile('cross', 0.55, 0.85, R), 0.12)
    bmesh.ops.translate(bm, verts=v, vec=(cx, cy - 1.95, g + 3.75 + 1.15))
    for sx in (-1, 1):
        ux, uy, uz = cx + sx * 2.2, cy - 1.95, g + 3.75
        bm_box(bm, ux, uy, uz + 0.08, 0.32, 0.32, 0.16)
        bm_cyl(bm, ux, uy, uz + 0.16, uz + 0.3, 0.07, 0.18, seg=8)
        bm_cyl(bm, ux, uy, uz + 0.3, uz + 0.52, 0.18, 0.1, seg=8)
        bm_cyl(bm, ux, uy, uz + 0.52, uz + 0.58, 0.13, 0.13, seg=8)
    # door frame: jambs + arch voussoirs
    fy = cy + 0.25 - 1.5
    dz0 = g + 0.55
    for sx in (-1, 1):
        bm_box(bm, cx + sx * 0.78, fy - 0.07, dz0 + 0.9, 0.26, 0.2, 1.8)
    n = 7
    for i in range(n):
        a0 = math.pi * i / n
        a1 = math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        rr = 0.78
        bm_box(bm, cx + rr * math.cos(am), fy - 0.07, dz0 + 1.8 + rr * math.sin(am), 0.3, 0.2, 0.36,
               Matrix.Rotation(-(am - math.pi / 2), 3, 'Y'))
    # keystone + plaque
    bm_box(bm, cx, fy - 0.1, dz0 + 1.8 + 0.85, 0.22, 0.24, 0.3)
    for f in bm.faces:
        pass
    pl = bm_box(bm, cx, fy - 0.03, g + 3.0, 1.5, 0.08, 0.26)
    for f in bm.faces:
        if all(v in set(pl) for v in f.verts):
            f.material_index = 1
    recalc_normals(bm)
    ob = bm_to_obj(bm, 'Mausoleum', M_STONE, C_ENV)
    base = hexlin('#66757a')

    def col(p, n, f):
        nn = fbm(p * 1.3, 3)
        c = lerp3(base, mul3(base, 0.62), 0.5 + 0.6 * nn)
        streak = smoothstep(0.1, 0.5, noise.noise(Vector((p.x * 3.0, p.y * 3.0, p.z * 0.25))))
        c = lerp3(c, STONE_DARK, streak * 0.45 * smoothstep(g + 0.5, g + 3.2, p.z))
        rel = p.z - g
        m = smoothstep(0.45, 0.95, n.z) * 0.85 + smoothstep(0.9, 0.0, rel) * 0.7
        m *= smoothstep(-0.2, 0.3, fbm(p * 1.9 + Vector((5, 5, 5)), 2) + 0.15)
        c = lerp3(c, lerp3(MOSS, MOSS2, 0.5 + nn), min(1, m))
        if f.material_index == 1:
            c = mul3(c, 0.45)
        return c
    paint(ob, col)
    for p in ob.data.polygons:
        p.material_index = 0
    # glowing doorway (separate emissive object)
    bm = bmesh.new()
    pts = [(-0.64, 0.0), (0.64, 0.0)]
    for i in range(11):
        a = math.pi * i / 10
        pts.append((0.64 * math.cos(a), 1.8 + 0.64 * math.sin(a)))
    vs = [bm.verts.new((cx + x, fy - 0.012, dz0 + z)) for x, z in pts]
    bm.faces.new(vs[::-1])
    recalc_normals(bm)
    door = bm_to_obj(bm, 'DoorGlow', M_DOOR, C_ENV)
    for p in door.data.polygons:
        if p.normal.y > 0:
            p.flip()
    # half-open iron door leaf
    bm = bmesh.new()
    bm_box(bm, 0.31, 0, 0.9, 0.6, 0.05, 1.8)
    for k in range(3):
        bm_box(bm, 0.31, -0.03, 0.35 + k * 0.6, 0.62, 0.03, 0.05)
    leaf = bm_to_obj(bm, 'DoorLeaf', M_IRON, C_ENV)
    leaf.matrix_world = Matrix.Translation((cx - 0.64, fy - 0.05, dz0)) @ Matrix.Rotation(math.radians(-62), 4, 'Z')
    apply_xform(leaf)
    paint(leaf, lambda p, n, f: lerp3(IRON, RUST, smoothstep(0.2, 0.6, noise.noise(p * 6))))
    # light marker in front of the door
    e = bpy.data.objects.new('LIGHT_door', None)
    e.location = (cx, fy - 0.9, dz0 + 1.2)
    link(e, C_ENV)
    return ob


# ----------------------------------------------------------------------------- trees
def make_tree(name, x, y, height, seed, target_tris=2600, lean=None, crow_slots=None):
    rng = random.Random(seed)
    verts, edges, radii, info = [], [], [], []

    def add(p, r, parent, depth, d):
        verts.append(p.copy())
        radii.append(r)
        info.append((depth, d.copy()))
        i = len(verts) - 1
        if parent is not None:
            edges.append((parent, i))
        return i

    r0 = 0.11 * height / 6.5 + 0.12
    root = add(Vector((0, 0, -0.5)), r0 * 1.15, None, 0, Vector((0, 0, 1)))
    seg = 0.32
    lean = lean if lean is not None else Vector((0, 0, 0))

    def grow(pi, d, length, r, depth, wob):
        nseg = max(2, int(length / seg))
        p = verts[pi].copy()
        cur = pi
        for s in range(nseg):
            t = (s + 1) / nseg
            d = (d + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.6))) * wob).normalized()
            if depth == 0:
                d = (d + Vector((0, 0, 0.35)) + lean * 0.12).normalized()
            elif depth < 9:
                d.z -= 0.06 * depth
                d.normalize()
            p = p + d * (length / nseg)
            rr = max(0.022, r * (1 - 0.78 * t))
            cur = add(p, rr, cur, depth, d)
            if depth < 3 and depth < 9:
                prob = [0.55, 0.42, 0.3][depth]
                if (depth > 0 or t > 0.32) and rng.random() < prob:
                    ax = d.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
                    nd = (Matrix.Rotation(math.radians(rng.uniform(35, 70)), 3, ax) @ d).normalized()
                    if depth == 0:
                        nd.z = max(nd.z, 0.1)
                        nd.normalize()
                    grow(cur, nd, length * rng.uniform(0.38, 0.6) * (1.0 if depth == 0 else 0.9), rr * 0.75,
                         depth + 1, wob * 1.1)
        return cur

    grow(root, Vector((0, 0, 1)), height, r0, 0, 0.22)
    # surface roots
    for k in range(4):
        a = k * math.pi / 2 + rng.uniform(-0.5, 0.5)
        dv = Vector((math.cos(a), math.sin(a), -0.15)).normalized()
        p0 = Vector((0, 0, 0.12))
        i0 = add(p0, r0 * 0.9, 0, 9, dv)
        grow(i0, dv, rng.uniform(0.7, 1.1), r0 * 0.75, 9, 0.12)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], edges, [])
    ob = bpy.data.objects.new(name, me)
    link(ob, C_ENV)
    mod = ob.modifiers.new('skin', 'SKIN')
    mod.branch_smoothing = 0.6
    for i, sv in enumerate(me.skin_vertices[0].data):
        sv.radius = (radii[i], radii[i])
        sv.use_root = (i == 0)
    ob.modifiers.new('sub', 'SUBSURF').levels = 1
    apply_modifiers(ob)
    tris = tri_count([ob])
    if tris > target_tris:
        d = ob.modifiers.new('dec', 'DECIMATE')
        d.ratio = target_tris / tris
        apply_modifiers(ob)
    zb = ground_z(x, y)
    for v in ob.data.vertices:
        co = v.co
        k = noise.noise(co * 2.5)
        v.co = co + v.normal * k * 0.035 * (1 + max(0, 1.5 - co.z))
    ob.location = (x, y, zb)
    ob.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    apply_xform(ob)
    set_smooth(ob, True)
    ob.data.materials.append(M_BARK)

    def col(p, n, f):
        rel = p.z - zb
        nn = noise.noise(p * 3.0)
        c = lerp3(BARK, BARK_LIGHT, smoothstep(1.0, height * 0.8, rel) * 0.8 + nn * 0.25)
        m = smoothstep(0.2, 0.8, n.z) * smoothstep(height * 0.7, 0.5, rel) + smoothstep(1.2, 0.0, rel) * 0.5
        c = lerp3(c, MOSS, min(0.85, m * smoothstep(-0.3, 0.3, fbm(p * 1.7, 2) + 0.2)))
        return c
    paint(ob, col)
    # crow perch candidates: mid-height, near-horizontal branches
    if crow_slots is not None:
        cand = []
        for i, (depth, d) in enumerate(info):
            if depth in (1, 2) and abs(d.z) < 0.35 and 0.06 < radii[i] < 0.16:
                wp = mw @ verts[i]
                if zb + 2.4 < wp.z < zb + height * 0.95:
                    cand.append((wp + Vector((0, 0, radii[i] * 0.85)), mw.to_3x3() @ d))
        rng.shuffle(cand)
        crow_slots.extend(cand[:3])
    return ob


# ----------------------------------------------------------------------------- crows
def make_crow(pos, facing, scale=1.0, seed=0):
    rng = random.Random(seed)
    bm = bmesh.new()
    r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=1.0)
    bmesh.ops.transform(bm, verts=r['verts'], matrix=Matrix.Translation((0, 0, 0.11)) @ Matrix.Diagonal((0.075, 0.15, 0.085, 1)) @ Matrix.Rotation(-0.35, 4, 'X'))
    r = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=0.055)
    bmesh.ops.translate(bm, verts=r['verts'], vec=(0, 0.13, 0.2))
    v = bm_cyl(bm, 0, 0, 0, 0.09, 0.022, 0.0, seg=4, cap=True,
               mat=Matrix.Rotation(-math.pi / 2, 3, 'X'))
    bmesh.ops.translate(bm, verts=v, vec=(0, 0.17, 0.19))
    # tail
    t0 = bm.verts.new((-0.04, -0.12, 0.08))
    t1 = bm.verts.new((0.04, -0.12, 0.08))
    t2 = bm.verts.new((0.06, -0.3, 0.03))
    t3 = bm.verts.new((-0.06, -0.3, 0.03))
    bm.faces.new((t0, t1, t2, t3))
    # folded wings
    for s in (-1, 1):
        a = bm.verts.new((s * 0.07, 0.08, 0.15))
        b = bm.verts.new((s * 0.085, -0.2, 0.09))
        c = bm.verts.new((s * 0.075, -0.05, 0.05))
        bm.faces.new((a, b, c) if s > 0 else (c, b, a))
    # legs
    for s in (-1, 1):
        bm_box(bm, s * 0.025, 0.0, 0.01, 0.012, 0.012, 0.06)
    ob = bm_to_obj(bm, 'crow', M_CROW, C_ENV)
    yaw = math.atan2(-facing.x, facing.y) if facing.length > 0 else 0
    ob.matrix_world = Matrix.Translation(pos) @ Matrix.Rotation(yaw + rng.uniform(-0.6, 0.6), 4, 'Z') @ \
        Matrix.Scale(scale * rng.uniform(1.15, 1.45), 4)
    apply_xform(ob)
    return ob


# ----------------------------------------------------------------------------- fence
def build_fence():
    bars = bmesh.new()
    stone = []
    for ri, (a, b) in enumerate(FENCE_RUNS):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        d = (b - a).normalized()
        side = Vector((-d.y, d.x))
        npil = max(1, round(L / 3.4))
        pil_pts = [a.lerp(b, i / npil) for i in range(npil + 1)]
        for pi, p in enumerate(pil_pts):
            zb = ground_z(p.x, p.y)
            bm = bmesh.new()
            bm_box(bm, 0, 0, 0.55, 0.42, 0.42, 1.5)
            bm_box(bm, 0, 0, 1.33, 0.52, 0.52, 0.12)
            v = bm_cyl(bm, 0, 0, 1.39, 1.62, 0.3, 0.0, seg=4)
            bmesh.ops.rotate(bm, verts=v, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
            ob = bm_to_obj(bm, 'pillar', M_STONE, C_ENV)
            ob.matrix_world = Matrix.Translation((p.x, p.y, zb - 0.2)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
            apply_xform(ob)
            paint(ob, stone_painter(STONES[(ri + pi) % len(STONES)], 0.9, zb))
            stone.append(ob)
            occupy(p.x, p.y, 0.4)
        for si in range(npil):
            p0, p1 = pil_pts[si] + d * 0.24, pil_pts[si + 1] - d * 0.24
            sl = (p1 - p0).length
            nb = int(sl / 0.17)
            lean = 0.0
            rngs = random.Random(ri * 31 + si)
            if rngs.random() < 0.3:
                lean = rngs.choice([-1, 1]) * rngs.uniform(0.08, 0.2)
            z0 = ground_z(p0.x, p0.y) - 0.1
            z1 = ground_z(p1.x, p1.y) - 0.1
            for bi in range(nb + 1):
                t = bi / nb
                p = p0.lerp(p1, t)
                zb = lerp(z0, z1, t)
                if rngs.random() < 0.06:
                    continue  # missing bar
                h = 1.3 + (0.08 if bi % 2 else 0.0)
                tilt = lean + rngs.gauss(0, 0.025)
                rot = Matrix.Rotation(tilt, 3, Vector((d.x, d.y, 0)))
                top = Vector((p.x, p.y, zb)) + rot @ Vector((0, 0, h))
                v = bm_cyl(bars, 0, 0, 0, h, 0.017, seg=4, cap=False)
                bmesh.ops.transform(bars, verts=v, matrix=Matrix.Translation((p.x, p.y, zb)) @ rot.to_4x4())
                v = bm_cyl(bars, 0, 0, 0, 0.13, 0.04, 0.0, seg=4)
                bmesh.ops.transform(bars, verts=v, matrix=Matrix.Translation(top) @ rot.to_4x4())
            for rz in (0.25, 1.1):
                pa = Vector((p0.x, p0.y, z0)) + Matrix.Rotation(lean, 3, Vector((d.x, d.y, 0))) @ Vector((0, 0, rz))
                pb = Vector((p1.x, p1.y, z1)) + Matrix.Rotation(lean, 3, Vector((d.x, d.y, 0))) @ Vector((0, 0, rz))
                mid = (pa + pb) / 2
                dirv = (pb - pa)
                rot = dirv.to_track_quat('X', 'Z').to_matrix()
                bm_box(bars, mid.x, mid.y, mid.z, dirv.length, 0.035, 0.05, rot)
    recalc_normals(bars)
    ob = bm_to_obj(bars, 'IronFence', M_IRON, C_ENV)
    paint(ob, lambda p, n, f: lerp3(IRON, RUST, smoothstep(0.15, 0.7, noise.noise(p * 3.0) + 0.3 * smoothstep(0.6, 0, p.z - GROUND))))
    return ob, join(stone, 'FencePillars')


# ----------------------------------------------------------------------------- lanterns & candles
FLAMES = []


def build_lanterns():
    parts = []
    for i, (x, y) in enumerate(LANTERNS):
        zb = ground_z(x, y)
        bm = bmesh.new()
        bm_box(bm, 0, 0, 0.0, 0.52, 0.52, 0.3)
        bm_box(bm, 0, 0, 0.2, 0.4, 0.4, 0.12)
        bm_box(bm, 0, 0, 0.62, 0.24, 0.24, 0.75)
        bm_box(bm, 0, 0, 1.03, 0.46, 0.46, 0.08)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bm_box(bm, sx * 0.17, sy * 0.17, 1.24, 0.055, 0.055, 0.34)
        bm_box(bm, 0, 0, 1.43, 0.5, 0.5, 0.07)
        v = bm_cyl(bm, 0, 0, 1.46, 1.72, 0.36, 0.04, seg=4)
        bmesh.ops.rotate(bm, verts=v, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.06)
        bmesh.ops.translate(bm, verts=r['verts'], vec=(0, 0, 1.76))
        recalc_normals(bm)
        ob = bm_to_obj(bm, 'lantern', M_STONE, C_ENV)
        rng = random.Random(400 + i)
        ob.matrix_world = Matrix.Translation((x, y, zb - 0.05)) @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, 'Z') @ \
            Matrix.Rotation(rng.gauss(0, 0.03), 4, 'X')
        mw = ob.matrix_world.copy()
        apply_xform(ob)
        paint(ob, stone_painter(STONES[i % len(STONES)], 0.7, zb))
        parts.append(ob)
        fp = mw @ Vector((0, 0, 1.22))
        bmf = bmesh.new()
        flame_mesh(bmf, 0, 0, 0, h=0.2, r=0.055)
        bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=0.035)
        fo = bm_to_obj(bmf, 'FLAME_lantern_%02d' % (i + 1), M_FLAME, C_ENV)
        fo.location = fp
        FLAMES.append(fo)
    return join(parts, 'Lanterns')


def build_candles(stone_targets):
    wax_parts = []
    for ci, (x, y) in enumerate(stone_targets):
        rng = random.Random(600 + ci)
        zb = ground_z(x, y)
        n = rng.randint(3, 5)
        bmw = bmesh.new()
        bmf = bmesh.new()
        tops = []
        for k in range(n):
            a = rng.uniform(0, 6.28)
            rr = rng.uniform(0.0, 0.22)
            px, py = math.cos(a) * rr, math.sin(a) * rr
            r = rng.uniform(0.03, 0.055)
            h = rng.uniform(0.1, 0.36)
            bm_cyl(bmw, px, py, -0.05, h, r, r * 0.95, seg=7)
            bm_cyl(bmw, px, py, -0.05, 0.012, r * 1.9, r * 1.4, seg=7)  # wax puddle
            fz = h + 0.06
            flame_mesh(bmf, px, py, fz, h=0.1, r=0.026, seg=5)
            tops.append(Vector((px, py, fz)))
        recalc_normals(bmw)
        ob = bm_to_obj(bmw, 'candles', M_WAX, C_ENV)
        ob.location = (x, y, zb)
        bpy.context.view_layer.update()
        apply_xform(ob)
        paint(ob, lambda p, n, f: lerp3(WAX, mul3(WAX, 0.6), smoothstep(0.1, -0.1, p.z - zb - 0.05)))
        wax_parts.append(ob)
        c = sum(tops, Vector()) / len(tops)
        bmesh.ops.translate(bmf, verts=bmf.verts[:], vec=-c)
        fo = bm_to_obj(bmf, 'FLAME_candles_%02d' % (ci + 1), M_FLAME, C_ENV)
        fo.location = Vector((x, y, zb)) + c
        FLAMES.append(fo)
    return join(wax_parts, 'Candles')


# ----------------------------------------------------------------------------- grass, rocks, paths
def build_flagstones():
    parts = bmesh.new()
    rng = random.Random(SEED + 77)
    for poly in PATHS:
        for p, d in resample(poly, 0.62):
            side = Vector((-d.y, d.x))
            for k in range(rng.choice([1, 2, 2, 2])):
                if rng.random() < 0.12:
                    continue
                off = (k - 0.5) * 0.5 if True else 0
                c = p + side * (off + rng.uniform(-0.08, 0.08)) + d * rng.uniform(-0.08, 0.08)
                if abs(c.x) < 4.35 and abs(c.y) < 3.35:
                    continue  # under the table
                rad = rng.uniform(0.15, 0.24)
                nv = rng.randint(5, 7)
                zc = ground_z(c.x, c.y) + 0.015
                top, bot = [], []
                a0 = rng.uniform(0, 6.28)
                for i in range(nv):
                    a = a0 + i * 2 * math.pi / nv + rng.uniform(-0.25, 0.25)
                    rr = rad * rng.uniform(0.75, 1.1)
                    x, y = c.x + math.cos(a) * rr, c.y + math.sin(a) * rr
                    z = zc + rng.uniform(-0.01, 0.015)
                    top.append(parts.verts.new((x, y, z + 0.035)))
                    bot.append(parts.verts.new((x, y, z - 0.05)))
                parts.faces.new(top)
                for i in range(nv):
                    j = (i + 1) % nv
                    parts.faces.new((bot[i], bot[j], top[j], top[i]))
    recalc_normals(parts)
    ob = bm_to_obj(parts, 'Flagstones', M_STONE, C_ENV)
    paint(ob, lambda p, n, f: lerp3(lerp3(hexlin('#353e42'), hexlin('#262e31'), 0.5 + noise.noise(p * 2.7) * 0.8),
                                    MOSS, smoothstep(0.35, 0.8, noise.noise(p * 4.0 + Vector((9, 9, 9)))) * 0.6))
    return ob


def build_grass(n=480):
    bm = bmesh.new()
    rng = random.Random(SEED + 5)
    placed = 0
    tries = 0
    while placed < n and tries < n * 20:
        tries += 1
        x = rng.uniform(-14, 14)
        y = rng.uniform(-8, 16.5)
        dc = dist_clear(x, y)
        if dc < -0.3:
            continue
        if dist_path(x, y) < 0.45:
            continue
        near = any((x - ox) ** 2 + (y - oy) ** 2 < (orr + 0.45) ** 2 for ox, oy, orr in OCC)
        if rng.random() > (0.85 if near else 0.4):
            continue
        if math.hypot(x, y - 4) > 15.5:
            continue
        zb = ground_z(x, y)
        nb = rng.randint(4, 6)
        hmul = rng.uniform(0.7, 1.4)
        for b in range(nb):
            a = rng.uniform(0, 6.28)
            h = rng.uniform(0.16, 0.36) * hmul
            w = rng.uniform(0.035, 0.06)
            lean = rng.uniform(0.2, 0.6)
            ox, oy = math.cos(a) * 0.05, math.sin(a) * 0.05
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy * w / 2, dx * w / 2
            base = Vector((x + ox, y + oy, zb - 0.02))
            v0 = bm.verts.new(base + Vector((-px, -py, 0)))
            v1 = bm.verts.new(base + Vector((px, py, 0)))
            mid = base + Vector((dx * lean * h * 0.35, dy * lean * h * 0.35, h * 0.55))
            v2 = bm.verts.new(mid + Vector((px * 0.6, py * 0.6, 0)))
            v3 = bm.verts.new(mid + Vector((-px * 0.6, -py * 0.6, 0)))
            v4 = bm.verts.new(base + Vector((dx * lean * h, dy * lean * h, h)))
            bm.faces.new((v0, v1, v2, v3))
            bm.faces.new((v3, v2, v4))
        placed += 1
    ob = bm_to_obj(bm, 'GrassTufts', M_GRASS, C_ENV)
    tint = {}

    def col(p, n, f):
        rel = p.z - ground_z(p.x, p.y)
        k = smoothstep(0.0, 0.35, rel)
        nn = noise.noise(Vector((p.x * 0.4, p.y * 0.4, 0)))
        tip = lerp3(hexlin('#4f6a3a'), hexlin('#7a7448'), 0.5 + nn)
        return lerp3(hexlin('#16241c'), tip, k)
    paint(ob, col)
    return ob


def build_rocks(n=34):
    parts = []
    rng = random.Random(SEED + 9)
    k = 0
    while len(parts) < n and k < 2000:
        k += 1
        x, y = rng.uniform(-15, 15), rng.uniform(-9, 17)
        if is_clear(x, y, 0.3) or dist_path(x, y) < 0.5 or not free(x, y, 0.3):
            continue
        if math.hypot(x, y - 4) > 16:
            continue
        bm = bmesh.new()
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        s = rng.uniform(0.12, 0.38)
        for v in bm.verts:
            v.co = v.co * (1 + noise.noise(v.co * 1.7 + Vector((k, k, k))) * 0.35)
        bmesh.ops.transform(bm, verts=bm.verts[:], matrix=Matrix.Diagonal((s * rng.uniform(1, 1.6), s, s * 0.6, 1)))
        ob = bm_to_obj(bm, 'rock', M_STONE, C_ENV)
        zb = ground_z(x, y)
        ob.matrix_world = Matrix.Translation((x, y, zb - s * 0.15)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
        apply_xform(ob)
        paint(ob, stone_painter(rng.choice(STONES), 1.0, zb))
        occupy(x, y, s)
        parts.append(ob)
    return join(parts, 'Rocks')


def build_open_grave():
    x, y, yaw = OPEN_GRAVE
    zb = ground_z(x, y)
    Mw = Matrix.Translation((x, y, zb)) @ Matrix.Rotation(yaw, 4, 'Z')
    # pit
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-0.45, -0.95, 0.012), (0.45, -0.95, 0.012), (0.45, 0.95, 0.012), (-0.45, 0.95, 0.012)]]
    bm.faces.new(vs)
    pit = bm_to_obj(bm, 'GravePit', M_PIT, C_ENV)
    pit.matrix_world = Mw
    apply_xform(pit)
    # dirt mound beside
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1.0)
    for v in bm.verts:
        v.co.z = max(v.co.z, -0.1)
        v.co = v.co * (1 + 0.18 * noise.noise(v.co * 2.0))
    bmesh.ops.transform(bm, verts=bm.verts[:], matrix=Matrix.Translation((0.95, 0.1, 0)) @ Matrix.Diagonal((0.45, 1.05, 0.38, 1)))
    # pit rim lips
    for sx in (-1, 1):
        bm_box(bm, sx * 0.5, 0, 0.0, 0.1, 2.0, 0.08)
    for sy in (-1, 1):
        bm_box(bm, 0, sy * 1.0, 0.0, 1.1, 0.1, 0.08)
    mound = bm_to_obj(bm, 'DirtMound', M_GROUND, C_ENV, smooth=True)
    mound.matrix_world = Mw
    apply_xform(mound)
    paint(mound, lambda p, n, f: lerp3(DIRT, DIRT_DARK, 0.5 + noise.noise(p * 4) * 0.8))
    # shovel stuck in the mound
    bm = bmesh.new()
    bm_cyl(bm, 0, 0, 0.0, 1.0, 0.022, seg=6)
    bm_box(bm, 0, 0, 1.02, 0.16, 0.03, 0.03)
    bm_box(bm, 0, 0, -0.14, 0.2, 0.02, 0.28)
    sh = bm_to_obj(bm, 'Shovel', M_IRON, C_ENV)
    sh.matrix_world = Mw @ Matrix.Translation((0.95, 0.3, 0.2)) @ Matrix.Rotation(0.35, 4, 'Y') @ Matrix.Rotation(-0.2, 4, 'X')
    apply_xform(sh)
    paint(sh, lambda p, n, f: hexlin('#3a2a1e') if p.z > zb + 0.4 else lerp3(IRON, RUST, 0.6))
    # headstone at the far end of the pit
    bm = make_stone_bm('round', 0.62, 1.0, 0.16, random.Random(5))
    hs = bm_to_obj(bm, 'gs_open', M_STONE, C_ENV)
    hs.matrix_world = Mw @ Matrix.Translation((0, 1.15, 0)) @ Matrix.Rotation(0.12, 4, 'X')
    apply_xform(hs)
    paint(hs, stone_painter(STONES[2], 0.6, zb))
    for p in hs.data.polygons:
        p.material_index = 0
    return join([mound, sh, hs], 'OpenGrave'), pit


# ----------------------------------------------------------------------------- distant hills, ruin, moon
def build_hills():
    cx, cy = 0.0, 6.0
    segs = 72
    radii = [27.0, 31.0, 34.0, 41.0]
    verts, faces = [], []
    for ri, r in enumerate(radii):
        for i in range(segs):
            a = 2 * math.pi * i / segs
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            back = 0.5 + 0.5 * math.sin(a)  # taller behind the enemy side (+Y)
            hh = 3.0 + 5.5 * (0.5 + fbm((math.cos(a) * 2.2, math.sin(a) * 2.2, 3.3), 3))
            hh *= 0.55 + 0.6 * back
            z = [GROUND + 0.6, GROUND + hh * 0.8, GROUND + hh, GROUND + hh * 0.5][ri]
            verts.append((x, y, z))
    for ri in range(len(radii) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            a, b = ri * segs + i, ri * segs + j
            faces.append((a, b, b + segs, a + segs))
    ob = mesh_obj('DistantHills', verts, faces, M_HILL, C_ENV, smooth=True)
    paint(ob, lambda p, n, f: lerp3(HILL, HILL_TOP, smoothstep(GROUND + 2, GROUND + 8, p.z)))
    return ob


def build_ruin():
    # ruined chapel on the back ridge
    a = math.radians(64)
    r = 33.0
    x, y = math.cos(a) * r, 6.0 + math.sin(a) * r
    zb = GROUND + 6.0
    bm = bmesh.new()
    # tower
    bm_box(bm, 0, 0, 4.0, 2.2, 2.2, 8.0)
    v = bm_cyl(bm, 0, 0, 8.0, 10.8, 1.75, 0.0, seg=4)
    bmesh.ops.rotate(bm, verts=v, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
    # nave walls (broken, with window gaps)
    for k, (wx, wh) in enumerate([(2.2, 5.0), (3.6, 3.6), (5.0, 4.4), (6.4, 2.2), (7.8, 3.0)]):
        bm_box(bm, wx, 1.6, wh / 2, 0.9, 0.5, wh)
        bm_box(bm, wx, -1.6, (wh * 0.8) / 2, 0.9, 0.5, wh * 0.8)
    bm_box(bm, 9.0, 0, 1.4, 0.5, 3.6, 2.8)
    ob = bm_to_obj(bm, 'Ruin', M_HILL, C_ENV)
    ob.matrix_world = Matrix.Translation((x, y, zb - 1.6)) @ Matrix.Rotation(math.radians(-30), 4, 'Z') @ Matrix.Scale(0.62, 4)
    mw = ob.matrix_world.copy()
    apply_xform(ob)
    paint(ob, lambda p, n, f: lerp3(hexlin('#060c10'), hexlin('#0c171d'), smoothstep(zb, zb + 9, p.z)))
    # faint warm window in the tower
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-0.25, -1.12, 5.4), (0.25, -1.12, 5.4), (0.25, -1.12, 6.4), (0, -1.12, 6.75), (-0.25, -1.12, 6.4)]]
    bm.faces.new(vs[::-1])
    win = bm_to_obj(bm, 'RuinWindow', M_WINDOW, C_ENV)
    win.matrix_world = mw
    apply_xform(win)
    for p in win.data.polygons:
        if p.normal.y > 0:
            p.flip()
    return ob, win


def build_moon():
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=3.2)
    ob = bm_to_obj(bm, 'MOON', M_MOON, C_ENV)
    ob.matrix_world = Matrix.Translation((-24, 64, 11)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    apply_xform(ob)
    for p in ob.data.polygons:
        if p.normal.y > 0:
            p.flip()
    return ob


def build_spirits():
    spots = [(-5.2, 8.3, 1.0), (5.6, 9.6, 1.5), (-8.4, 4.6, 0.8), (9.0, 2.6, 1.2), (-2.6, 12.0, 1.7), (3.2, 12.8, 1.1),
             (-9.8, -4.6, 1.1)]
    out = []
    for i, (x, y, h) in enumerate(spots):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.07)
        for k in range(3):  # trailing motes
            r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.035 - k * 0.008)
            bmesh.ops.translate(bm, verts=r['verts'], vec=(0.06 * (k + 1), 0.02 * k, -0.08 * (k + 1)))
        ob = bm_to_obj(bm, 'SPIRIT_%02d' % (i + 1), M_SPIRIT, C_ENV)
        ob.location = (x, y, ground_z(x, y) + h)
        out.append(ob)
    return out


# ----------------------------------------------------------------------------- ground mist cards
def fog_image(size=256):
    img = bpy.data.images.new('T_groundmist', size, size, alpha=True)
    px = [0.0] * (size * size * 4)
    col = (0.62, 0.78, 0.84)  # pale teal (stored sRGB-ish; tinted by the material emission)
    for j in range(size):
        v = (j + 0.5) / size * 2 - 1
        for i in range(size):
            u = (i + 0.5) / size * 2 - 1
            r = math.sqrt(u * u + v * v)
            fall = smoothstep(1.0, 0.25, r)
            nz = fbm((u * 2.2, v * 2.2, 1.7), 4) * 0.9 + 0.45
            a = max(0.0, min(1.0, fall * nz)) ** 1.4
            k = (j * size + i) * 4
            px[k:k + 4] = (col[0], col[1], col[2], a * 0.85)
    img.pixels = px
    img.file_format = 'PNG'
    img.pack()
    return img


def build_fog_cards():
    img = fog_image()
    m = bpy.data.materials.new('M_groundmist')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Emission Color'].default_value = (*hexlin('#3d6f80'), 1)
    b.inputs['Emission Strength'].default_value = 0.5
    for attr, val in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED')):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    m.use_backface_culling = True
    cards = [(-6.0, 9.0, 7, 5), (5.5, 10.0, 7, 5), (0.5, 13.5, 9, 5), (-10.0, 4.5, 6, 6), (10.0, 5.0, 6, 6),
             (-9.0, -3.5, 6, 5), (9.5, -2.5, 6, 5), (-3.2, 6.6, 4, 3), (3.4, 6.8, 4, 3), (0.0, 5.0, 5, 2.5),
             (-7.0, 0.8, 4, 4), (7.2, 1.0, 4, 4), (-12.5, 10.0, 7, 6), (12.5, 9.0, 7, 6)]
    out = []
    for i, (x, y, sx, sy) in enumerate(cards):
        rng = random.Random(300 + i)
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        vs = [bm.verts.new((px * sx / 2, py * sy / 2, 0)) for px, py in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f = bm.faces.new(vs)
        for l, (a, c) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[uv].uv = (a, c)
        ob = bm_to_obj(bm, 'FOGCARD_%02d' % (i + 1), m, C_ENV)
        z = ground_z(x, y) + rng.uniform(0.12, 0.3)
        if is_clear(x, y, 0.0):
            z = GROUND + 0.12
        ob.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'Z')
        out.append(ob)
    return out


# ----------------------------------------------------------------------------- build all
ground = build_ground()
stones = build_gravestones()
maus = build_mausoleum()
crow_slots = []
trees = []
for k, (x, y, h, s) in enumerate(TREES):
    lean = Vector((x, y - 2, 0)).normalized()
    trees.append(make_tree('DeadTree_%d' % (k + 1), x, y, h, s, 2350, lean, crow_slots))
# two small silhouette trees on the hills
for k, (a, r, h) in enumerate([(118, 30.5, 5.0), (52, 31.5, 4.4), (160, 29.5, 4.0)]):
    ar = math.radians(a)
    x, y = math.cos(ar) * r, 6 + math.sin(ar) * r
    t = make_tree('HillTree_%d' % (k + 1), x, y, h, 100 + k, 700)
    for v in t.data.vertices:
        v.co.z += 5.0 - (ground_z(x, y) - GROUND)  # stand on the ridge
    paint(t, lambda p, n, f: hexlin('#060c10'))
fence, pillars = build_fence()
lanterns = build_lanterns()
# candles in front of stones nearest a few visible spots
targets = []
for tx, ty in [(-3.6, 6.0), (3.7, 6.3), (6.6, 1.2), (-6.8, 2.0), (-6.2, -3.0)]:
    best = min(STONE_PLAN, key=lambda s: (s[0] - tx) ** 2 + (s[1] - ty) ** 2)
    targets.append((best[0] + 0.1, best[1] - 0.45))
candles = build_candles(targets)
flag = build_flagstones()
grass = build_grass(360)
rocks = build_rocks()
grave, pit = build_open_grave()
hills = build_hills()
ruin, win = build_ruin()
moon = build_moon()
spirits = build_spirits()
fogcards = build_fog_cards()
# crows: on branches + mausoleum roof + a fence pillar + a stone
crows = []
for i, (p, d) in enumerate(crow_slots[:6]):
    crows.append(make_crow(p, Vector((-p.x, -p.y - 4, 0)), 1.0, i))
cx, cy = MAUS_C
g = ground_z(cx, cy - 1.0) - 0.02
crows.append(make_crow(Vector((cx + 0.55, cy - 1.0, g + 3.75 + 0.86)), Vector((0.3, -1, 0)), 1.0, 20))
crows.append(make_crow(Vector((cx - 2.2, cy - 1.95, g + 3.75 + 0.58)), Vector((-0.4, -1, 0)), 1.0, 21))
p0 = Vector(FENCE_RUNS[1][0])
crows.append(make_crow(Vector((p0.x, p0.y, ground_z(p0.x, p0.y) - 0.2 + 1.62 - 0.05)), Vector((1, -0.5, 0)), 1.0, 22))
crow_obj = join(crows, 'Crows')

# ----------------------------------------------------------------------------- report + export
mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
total = tri_count(mesh_objs)
print('=== GRAVEYARD BUILD ===')
for o in sorted(mesh_objs, key=lambda o: -tri_count([o])):
    print('  %-22s %6d tris' % (o.name, tri_count([o])))
print('TOTAL TRIS', total)
for f in FLAMES:
    l = f.location
    print('  %s blender(%.2f, %.2f, %.2f) three(%.2f, %.2f, %.2f)' % (f.name, l.x, l.y, l.z, l.x, l.z, -l.y))
for o in bpy.data.objects:
    if o.name.startswith(('SPIRIT_', 'LIGHT_')):
        l = o.location
        print('  %s three(%.2f, %.2f, %.2f)' % (o.name, l.x, l.z, -l.y))

if BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_apply=True,
                          export_yup=True, export_vertex_color='ACTIVE', export_lights=False, export_cameras=False,
                          export_extras=False, export_materials='EXPORT', export_normals=True,
                          export_texcoords=True, export_animations=False)
print('EXPORTED', OUT, os.path.getsize(OUT))
