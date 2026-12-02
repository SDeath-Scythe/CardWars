# ---- Rig + animations (inserted into build_reaper.py after the ROOT block) ---------------------
# Game rig: ~20 deform bones, glTF-friendly. Hard parts (armour, bone, scythe) follow one bone rigidly
# (joined per bone to keep draw calls low); robe + cloak are skinned with procedural weights.
# Animations: Idle (loop), Attack, Hit, Death. 30 fps.
scene.render.fps = 30
ROOT.rotation_euler = (0, 0, 0)          # rig in model space; the hero angle is re-applied afterwards
bpy.context.view_layer.update()
RINV = ROOT.matrix_world.inverted()

arm_d = bpy.data.armatures.new("RIG_GraveReaper")
ARM = bpy.data.objects.new("RIG_GraveReaper", arm_d); CHAR.objects.link(ARM); ARM.parent = ROOT
bpy.context.view_layer.objects.active = ARM
for o in bpy.context.selected_objects:
    o.select_set(False)
ARM.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
EB = arm_d.edit_bones


def bone(name, head, tail, parent=None, roll=0.0):
    b = EB.new(name); b.head = head; b.tail = tail; b.roll = roll
    if parent:
        b.parent = EB[parent]; b.use_connect = False
    return b


hand_dir_R = (R_WR - R_EL).normalized(); hand_dir_L = (L_WR - L_EL).normalized()
bone("root", (0, 0, 0), (0, 0.25, 0))
bone("hips", (0, 0, 0.95), (0, 0, 1.1), "root")
bone("spine", (0, 0, 1.1), (0, 0, 1.3), "hips")
bone("chest", (0, 0, 1.3), (0, 0.005, 1.5), "spine")
bone("neck", (0, 0.012, 1.5), (0, 0.012, 1.6), "chest")
bone("head", (0, 0.012, 1.6), (0, -0.01, 1.82), "neck")
bone("jaw", HEAD + Vector((0, -0.002, -0.055)), HEAD + Vector((0, -0.075, -0.1)), "head")
for side, sh, el, wr, hd in (("R", R_SH, R_EL, R_WR, hand_dir_R), ("L", L_SH, L_EL, L_WR, hand_dir_L)):
    bone(f"shoulder.{side}", (0.06 * (1 if side == "L" else -1), 0, 1.44), sh, "chest")
    bone(f"upperarm.{side}", sh, el, f"shoulder.{side}")
    bone(f"forearm.{side}", el, wr, f"upperarm.{side}")
    bone(f"hand.{side}", wr, wr + hd * 0.09, f"forearm.{side}")
for side, sx in (("R", -1), ("L", 1)):
    hip, knee, ankle = Vector((0.09 * sx, 0, 0.95)), Vector((0.105 * sx, -0.04, 0.5)), Vector((0.115 * sx, 0.0, 0.1))
    bone(f"thigh.{side}", hip, knee, "hips")
    bone(f"shin.{side}", knee, ankle, f"thigh.{side}")
    bone(f"foot.{side}", ankle, ankle + Vector((0, -0.14, -0.06)), f"shin.{side}")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()
BONES = list(arm_d.bones)

# ---------- collect character parts, bake modifiers to plain meshes
parts = [o for o in CHAR.all_objects if o.type in ("MESH", "CURVE") and o is not ARM]
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.convert(target="MESH")
parts = [o for o in CHAR.all_objects if o.type == "MESH"]

CLOTH = ("SM_Reaper_Robe", "SM_Reaper_Cloak")
SCYTHE_NAMES = ("SM_Scythe",)


def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def pick_bone(o, p):
    n = o.name
    par = o.parent.name if o.parent else ""
    if n.startswith(SCYTHE_NAMES) or par == "EMPTY_ScytheHead":
        return "hand.R"
    if par == "EMPTY_JawHinge" or n.startswith("SM_Reaper_Jaw"):
        return "jaw"
    if n.startswith(("SM_Reaper_Skull", "SM_Reaper_Eye", "SM_Reaper_Socket", "SM_Reaper_Cheek", "SM_Reaper_Tooth")):
        return "head"
    if n.startswith(("SM_Reaper_Vertebra", "SM_Reaper_SpinalCord")):
        return "neck"
    if n.startswith(("SM_Reaper_Pauldron", "SM_Reaper_Spike")):
        return "shoulder.L" if p.x > 0 else "shoulder.R"
    if n.startswith(("SM_Reaper_Belt", "SM_Reaper_Buckle", "SM_Reaper_Chain")):
        return "hips"
    if n.startswith("FX_Ember"):
        return "chest"
    best, bd = "chest", 9e9
    for b in BONES:
        if b.name == "root":
            continue
        d = seg_dist(p, b.head_local, b.tail_local)
        if d < bd:
            best, bd = b.name, d
    return best


groups = {}
cloth_objs = []
for o in parts:
    if o.name.startswith(CLOTH):
        cloth_objs.append(o); continue
    p = RINV @ o.matrix_world.translation
    if o.type == "MESH" and len(o.data.vertices):
        p = RINV @ (o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)))
    groups.setdefault(pick_bone(o, p), []).append(o)

for bname, objs in groups.items():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = f"SM_Reaper_{bname.replace('.', '_')}"
    mw = j.matrix_world.copy()
    j.parent = ARM; j.parent_type = "BONE"; j.parent_bone = bname
    bpy.context.view_layer.update()
    j.matrix_world = mw

# eye lights follow the head
for lo in [o for o in CHAR.all_objects if o.type == "LIGHT"]:
    mw = lo.matrix_world.copy(); lo.parent = ARM; lo.parent_type = "BONE"; lo.parent_bone = "head"
    bpy.context.view_layer.update(); lo.matrix_world = mw

# ---------- cloth: one skinned mesh, procedural weights (hips/thighs for the robe, chest->spine->hips for the cloak)
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in cloth_objs:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.select_set(True)
bpy.context.view_layer.objects.active = cloth_objs[0]
bpy.ops.object.join()
cloth = bpy.context.view_layer.objects.active; cloth.name = "SM_Reaper_Cloth"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
VG = {n: cloth.vertex_groups.new(name=n) for n in ("hips", "spine", "chest", "thigh.L", "thigh.R", "shin.L", "shin.R")}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


for v in cloth.data.vertices:
    p = RINV @ (cloth.matrix_world @ v.co)
    w = {}
    if p.z > 1.3:
        w["chest"] = 1.0
    elif p.z > 1.1:
        t = (p.z - 1.1) / 0.2; w["chest"] = t; w["spine"] = 1 - t
    else:
        s = clamp(0.5 + p.x / 0.22)                 # 1 = left side, 0 = right side
        front = clamp(-p.y / 0.25 + 0.4)             # legs drive the front of the robe more than the back cloak
        leg = clamp((1.0 - p.z) / 0.55, 0, 0.75) * front
        shin = clamp((0.45 - p.z) / 0.4, 0, 0.5) * front
        w["hips"] = max(0.0, 1 - leg)
        w["thigh.L"] = (leg - shin) * s; w["thigh.R"] = (leg - shin) * (1 - s)
        w["shin.L"] = shin * s; w["shin.R"] = shin * (1 - s)
        if p.z > 0.95:
            w["spine"] = (p.z - 0.95) / 0.15; w["hips"] *= 1 - w["spine"]
    tot = sum(w.values()) or 1
    for n, x in w.items():
        if x > 1e-4:
            VG[n].add([v.index], x / tot, "REPLACE")
cloth.parent = ARM
amod = cloth.modifiers.new("Armature", "ARMATURE"); amod.object = ARM

# remove the now-empty helper empties
for n in ("EMPTY_ScytheHead", "EMPTY_JawHinge"):
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)

# ---------- animation helpers: pose by aiming limbs / rotating about model-space axes
PB = ARM.pose.bones
for pb in PB:
    pb.rotation_mode = "QUATERNION"
ORDER = [b.name for b in BONES]  # bones are created parent-first
REST = {b.name: b.matrix_local.to_3x3() for b in BONES}


def solve_pose(spec):
    """spec: {bone: ('aim', dir) | ('rot', axis, deg)} in model space. Returns local quaternions."""
    acc, out = {}, {}
    for n in ORDER:
        b = arm_d.bones[n]
        pd = acc[b.parent.name] if b.parent else Quaternion()
        s = spec.get(n)
        if s is None:
            tot = pd.copy()
        elif s[0] == "rot":
            tot = pd @ Quaternion(Vector(s[1]).normalized(), math.radians(s[2]))
        else:
            rest_dir = (b.tail_local - b.head_local).normalized()
            cur = pd @ rest_dir
            tot = cur.rotation_difference(Vector(s[1]).normalized()) @ pd
        acc[n] = tot
        r = pd.inverted() @ tot
        M3 = REST[n]
        out[n] = (M3.inverted() @ r.to_matrix() @ M3).to_quaternion()
    return out


def key(action, frame, spec, loc=None):
    ARM.animation_data_create(); ARM.animation_data.action = action
    q = solve_pose(spec)
    for n, qq in q.items():
        PB[n].rotation_quaternion = qq
        PB[n].keyframe_insert("rotation_quaternion", frame=frame, group=n)
    for n in ("hips", "root"):
        PB[n].location = (0, 0, 0)
    if loc:
        for n, l in loc.items():
            # pose-bone location is in bone space: convert model-space offset
            PB[n].location = REST[n].inverted() @ Vector(l)
    for n in ("hips", "root"):
        PB[n].keyframe_insert("location", frame=frame, group=n)


def new_action(name):
    a = bpy.data.actions.new(name); a.use_fake_user = True
    return a


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
REST_R_UP = (R_EL - R_SH); REST_R_FO = (R_WR - R_EL)

# Idle: slow breathing, head sway, scythe bob, jaw chatter, spectral float (loop 0..60)
A = {}
A["Idle"] = new_action("Idle")
key(A["Idle"], 0, {"chest": ("rot", X, 2), "head": ("rot", X, -3), "jaw": ("rot", X, 2)}, {"hips": (0, 0, 0.0)})
key(A["Idle"], 30, {"chest": ("rot", X, -1.5), "spine": ("rot", X, 1), "head": ("rot", (0.2, 0, 1), 6),
                    "jaw": ("rot", X, 9), "upperarm.R": ("rot", X, -6), "upperarm.L": ("rot", X, 4)}, {"hips": (0, 0, 0.012)})
key(A["Idle"], 60, {"chest": ("rot", X, 2), "head": ("rot", X, -3), "jaw": ("rot", X, 2)}, {"hips": (0, 0, 0.0)})

# Attack: wind-up overhead, big diagonal slash, follow-through, recover (0..45)
A["Attack"] = new_action("Attack")
key(A["Attack"], 0, {})
key(A["Attack"], 11, {"spine": ("rot", Z, -12), "chest": ("rot", (0.3, 0, -1), 26), "head": ("rot", X, -10),
                      "upperarm.R": ("aim", (-0.35, 0.35, 0.87)), "forearm.R": ("aim", (0.1, 0.5, 0.86)), "hand.R": ("aim", (0.2, 0.85, 0.3)),
                      "upperarm.L": ("aim", (0.5, -0.4, -0.3)), "jaw": ("rot", X, 14)}, {"hips": (0, 0.03, -0.02)})
key(A["Attack"], 15, {"spine": ("rot", Z, -14), "chest": ("rot", (0.3, 0, -1), 30), "head": ("rot", X, -12),
                      "upperarm.R": ("aim", (-0.3, 0.4, 0.87)), "forearm.R": ("aim", (0.15, 0.55, 0.82)), "hand.R": ("aim", (0.25, 0.9, 0.2)),
                      "upperarm.L": ("aim", (0.5, -0.45, -0.3)), "jaw": ("rot", X, 18)}, {"hips": (0, 0.035, -0.025)})
key(A["Attack"], 21, {"spine": ("rot", Z, 16), "chest": ("rot", (1, 0, 0.6), 30), "head": ("rot", X, 12),
                      "upperarm.R": ("aim", (-0.15, -0.95, -0.25)), "forearm.R": ("aim", (0.55, -0.7, -0.45)), "hand.R": ("aim", (0.3, -0.35, -0.9)),
                      "upperarm.L": ("aim", (0.35, 0.2, -0.9)), "thigh.R": ("rot", X, 18), "shin.R": ("rot", X, -22),
                      "jaw": ("rot", X, 4)}, {"hips": (0, -0.08, -0.05)})
key(A["Attack"], 28, {"spine": ("rot", Z, 20), "chest": ("rot", (1, 0, 0.7), 34), "head": ("rot", X, 14),
                      "upperarm.R": ("aim", (0.15, -0.85, -0.5)), "forearm.R": ("aim", (0.75, -0.4, -0.55)), "hand.R": ("aim", (0.4, -0.1, -0.9)),
                      "upperarm.L": ("aim", (0.35, 0.25, -0.9)), "thigh.R": ("rot", X, 20), "shin.R": ("rot", X, -25)},
    {"hips": (0, -0.09, -0.06)})
key(A["Attack"], 45, {})

# Hit: knocked back, head snaps, recovers (0..24)
A["Hit"] = new_action("Hit")
key(A["Hit"], 0, {})
key(A["Hit"], 4, {"spine": ("rot", X, -10), "chest": ("rot", X, -16), "head": ("rot", (1, 0, 0.4), -24),
                   "upperarm.L": ("aim", (0.8, 0.2, -0.3)), "upperarm.R": ("rot", X, -20), "jaw": ("rot", X, 22)},
    {"hips": (0, 0.09, 0.0)})
key(A["Hit"], 10, {"spine": ("rot", X, -4), "chest": ("rot", X, -6), "head": ("rot", X, -8), "jaw": ("rot", X, 10)},
    {"hips": (0, 0.04, 0.0)})
key(A["Hit"], 24, {})

# Death: knees buckle, collapses forward, skull droops, scythe drops (0..50, holds last pose)
A["Death"] = new_action("Death")
key(A["Death"], 0, {})
key(A["Death"], 10, {"chest": ("rot", X, -12), "head": ("rot", X, -25), "jaw": ("rot", X, 28),
                     "upperarm.L": ("aim", (0.6, 0.2, 0.2)), "upperarm.R": ("aim", (-0.6, 0.0, 0.3))}, {"hips": (0, 0.03, 0.0)})
key(A["Death"], 26, {"spine": ("rot", X, 25), "chest": ("rot", X, 30), "head": ("rot", X, 35), "jaw": ("rot", X, 32),
                     "thigh.L": ("rot", X, 70), "thigh.R": ("rot", X, 65), "shin.L": ("rot", X, -110), "shin.R": ("rot", X, -105),
                     "upperarm.L": ("aim", (0.3, -0.3, -0.9)), "upperarm.R": ("aim", (-0.3, -0.4, -0.85)),
                     "forearm.R": ("aim", (-0.2, -0.9, -0.3))}, {"hips": (0, 0.02, -0.45)})
key(A["Death"], 40, {"spine": ("rot", X, 45), "chest": ("rot", X, 40), "head": ("rot", (1, 0, 0.3), 55), "jaw": ("rot", X, 35),
                     "thigh.L": ("rot", X, 80), "thigh.R": ("rot", X, 78), "shin.L": ("rot", X, -125), "shin.R": ("rot", X, -120),
                     "upperarm.L": ("aim", (0.2, -0.5, -0.85)), "upperarm.R": ("aim", (-0.2, -0.6, -0.8)),
                     "forearm.R": ("aim", (-0.1, -0.95, -0.2))}, {"hips": (0, -0.05, -0.62)})
key(A["Death"], 50, {"spine": ("rot", X, 47), "chest": ("rot", X, 42), "head": ("rot", (1, 0, 0.3), 58), "jaw": ("rot", X, 30),
                     "thigh.L": ("rot", X, 80), "thigh.R": ("rot", X, 78), "shin.L": ("rot", X, -125), "shin.R": ("rot", X, -120),
                     "upperarm.L": ("aim", (0.2, -0.5, -0.85)), "upperarm.R": ("aim", (-0.2, -0.6, -0.8)),
                     "forearm.R": ("aim", (-0.1, -0.95, -0.2))}, {"hips": (0, -0.06, -0.64)})

for a in A.values():  # snappier attack/hit curves: bezier with auto-clamped handles (default), loop idle cyclically
    for fc in a.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
idle_track = ARM.animation_data
ARM.animation_data.action = None
for name, a in A.items():  # stash each action on an NLA track so glTF exports them all
    tr = ARM.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, int(a.frame_range[0]), a); tr.mute = True
ARM.animation_data.action = None
for pb in PB:
    pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)

ROOT.rotation_euler = (0, 0, math.radians(-55))  # hero angle for renders
bpy.context.view_layer.update()


