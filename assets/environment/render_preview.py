"""Preview the exported graveyard.glb from the game's overview camera, with a placeholder table,
lane tiles (field textures if present) and the reaper hero model as stand-ins.

    blender -b -P assets/environment/render_preview.py -- [--out PATH] [--res 1280x720] [--samples 32]
        [--cam overview|hero|lane|player|wide] [--portrait]

Lighting here mirrors the three.js settings recommended in the env README/report:
fog colour #0b1a20 linear 9..34 (applied as a mist-pass composite), cool moon key from behind-left,
dim frontal fill, warm point lights on every FLAME_* object, cyan light at LIGHT_door, small blue
lights on SPIRIT_* objects.
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envlib import hexlin, reset, mat_flat, srgb_to_lin  # noqa

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
GLB = arg('--glb', os.path.join(ROOT, 'game', 'assets', 'env', 'graveyard.glb'))
OUT = arg('--out', os.path.join(HERE, 'preview_game_camera.png'))
RES = [int(v) for v in arg('--res', '1280x720').split('x')]
SAMPLES = int(arg('--samples', '32'))
CAM = arg('--cam', 'overview')
FOG_COL = arg('--fog', '#132a33')
FOG_NEAR, FOG_FAR = float(arg('--fognear', '9')), float(arg('--fogfar', '34'))

reset()
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
env_objs = list(bpy.context.selected_objects)


def t2b(x, y, z):
    """three.js -> Blender coordinates"""
    return Vector((x, -z, y))


# ---------------------------------------------------------------- placeholder table + lanes
wood = mat_flat('pv_wood', hexlin('#3a2618'), rough=0.8)
def box(name, c, s, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.name = name
    o.scale = s
    o.data.materials.append(mat)
    return o

box('Table', t2b(0, -0.17, 0), (8.4, 6.4, 0.3), wood)
for x, z in [(-3.8, -2.8), (3.8, -2.8), (-3.8, 2.8), (3.8, 2.8)]:
    box('Leg', t2b(x, -0.62, z), (0.3, 0.3, 0.9), wood)
box('MatMe', t2b(0, 0, 1.45), (6.6, 2.5, 0.04), mat_flat('pv_matme', hexlin('#14303a'), rough=0.9))
box('MatCpu', t2b(0, 0, -1.45), (6.6, 2.5, 0.04), mat_flat('pv_matcpu', hexlin('#3a1a14'), rough=0.9))

ENVDIR = os.path.dirname(GLB)
def tile_mat(realm):
    p = os.path.join(ENVDIR, 'land_%s.png' % realm)
    m = bpy.data.materials.new('tile_' + realm)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.85
    if os.path.exists(p):
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(p)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (0.05, 0.08, 0.1, 1)
    return m

LANE_X = [-2.4, -0.8, 0.8, 2.4]
layout = {'me': ['gourd', 'snow', 'fizz', 'grumble'], 'cpu': ['empty', 'grumble', 'empty', 'snow']}
for side, zz in (('me', 1.45), ('cpu', -1.45)):
    for i, x in enumerate(LANE_X):
        bpy.ops.mesh.primitive_plane_add(size=1, location=t2b(x, 0.081, zz))
        o = bpy.context.object
        o.scale = (1.42, 2.1, 1)
        if side == 'cpu':
            o.rotation_euler = (0, 0, math.pi)
        o.data.materials.append(tile_mat(layout[side][i]))
        box('TileBase', t2b(x, 0.05, zz), (1.42, 2.1, 0.06), mat_flat('pv_tileside', hexlin('#0d1a1f')))

# ---------------------------------------------------------------- heroes (reaper stand-ins)
REAPER = os.path.join(ROOT, 'game', 'reaper.glb')
def place_hero(pos, yaw, height):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=REAPER)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
    root = bpy.data.objects.new('hero_root', None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    if not pts:
        return
    zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
    s = height / (zmax - zmin)
    root.scale = (s, s, s)
    root.rotation_euler = (0, 0, yaw)
    root.location = (pos.x, pos.y, pos.z - zmin * s)

if os.path.exists(REAPER) and '--noheroes' not in argv:
    place_hero(t2b(0, -0.95, -4.0), 0.0, 3.5)
    place_hero(t2b(-5.0, -0.95, 1.2), math.radians(200), 3.5)

# ---------------------------------------------------------------- lights
def point(name, loc, col, watts, radius=0.05):
    L = bpy.data.lights.new(name, 'POINT')
    L.color = hexlin(col)
    L.energy = watts
    L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L)
    o.location = loc
    sc.collection.objects.link(o)
    return o

def sun(name, direction_from, col, strength, angle=3.0):
    L = bpy.data.lights.new(name, 'SUN')
    L.color = hexlin(col)
    L.energy = strength
    L.angle = math.radians(angle)
    o = bpy.data.objects.new(name, L)
    o.rotation_euler = (-Vector(direction_from)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o

# moon key (from behind-left, high) and soft frontal fill (where the game's sun is)
sun('Moon', t2b(-6, 10, -9), '#8fb4e6', 2.8, 2.0)
sun('Fill', t2b(-4, 9, 6), '#c8dbe6', 0.45, 10.0)
nflame = 0
for o in list(bpy.data.objects):
    if o.name.startswith('FLAME_lantern'):
        point('L_' + o.name, o.matrix_world.translation, '#ff9a48', 40, 0.06); nflame += 1
    elif o.name.startswith('FLAME_candles'):
        point('L_' + o.name, o.matrix_world.translation + Vector((0, -0.15, 0.08)), '#ffa050', 6, 0.05); nflame += 1
    elif o.name.startswith('SPIRIT_'):
        point('L_' + o.name, o.matrix_world.translation, '#62d2ff', 6, 0.05)
    elif o.name.startswith('LIGHT_door'):
        point('L_door', o.matrix_world.translation, '#5cc8ff', 160, 0.4)
print('flame lights', nflame)

# ---------------------------------------------------------------- world, camera, render
w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (*hexlin(FOG_COL), 1)
bg.inputs['Strength'].default_value = 1.0
w.mist_settings.start = FOG_NEAR
w.mist_settings.depth = FOG_FAR - FOG_NEAR
w.mist_settings.falloff = 'LINEAR'

cams = {
    'overview': (t2b(0, 6.6, 7.4), t2b(0, 0, -0.4), 42),
    'hero': (t2b(0.8 * .6 + 1.8, 2.6, 3.0), t2b(0, 1.4, -3.2), 42),   # your hero attacks the enemy hero
    'player': (t2b(2.4 * .6 + 2.4, 2.6, -1.0), t2b(-4.0, 1.0, 1.4), 42),
    'lane': (t2b(-0.8 + 3.6, 2.7, 2.4), t2b(-0.8, 0.55, 0), 42),
    'wide': (t2b(9, 9, 13), t2b(0, 0, -2), 50),
}
pos, look, fov = cams[CAM]
if '--portrait' in argv:
    fov = 62
cd = bpy.data.cameras.new('Cam')
cd.sensor_fit = 'VERTICAL'
cd.angle = math.radians(fov)
cd.clip_end = 200
cam = bpy.data.objects.new('Cam', cd)
cam.location = pos
cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(cam)
sc.camera = cam

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.threads_mode = 'FIXED'
sc.render.threads = 3
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.view_settings.exposure = 0.3
sc.view_layers[0].use_pass_mist = True
sc.view_layers[0].use_pass_object_index = True
# far silhouettes (hills, ruin, moon) are excluded from fog, as recommended for three.js (material.fog = false)
for o in bpy.data.objects:
    if o.name.startswith(('DistantHills', 'Ruin', 'MOON', 'HillTree')):
        o.pass_index = 1

sc.use_nodes = True
nt = sc.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
rl = nt.nodes.new('CompositorNodeRLayers')
mix = nt.nodes.new('CompositorNodeMixRGB')
mix.inputs[2].default_value = (*hexlin(FOG_COL), 1)
comp = nt.nodes.new('CompositorNodeComposite')
idm = nt.nodes.new('CompositorNodeIDMask'); idm.index = 1
inv = nt.nodes.new('CompositorNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'
nt.links.new(rl.outputs['IndexOB'], idm.inputs[0])
nt.links.new(idm.outputs[0], inv.inputs[1])
nt.links.new(inv.outputs[0], mul.inputs[0])
nt.links.new(rl.outputs['Mist'], mul.inputs[1])
nt.links.new(mul.outputs[0], mix.inputs[0])
nt.links.new(rl.outputs['Image'], mix.inputs[1])
nt.links.new(mix.outputs[0], comp.inputs['Image'])
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
