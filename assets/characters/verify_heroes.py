"""Verify the opponent hero GLBs. Run:  blender -b -P verify_heroes.py -- [ids...]   (default: shade tyrant warden siren)
Parses each game/<id>.glb (size, triangles, skins, clip names + lengths, emissive materials) and re-imports it in
Blender (actions, 'head' node, skinned meshes, bounding box)."""
import bpy, json, struct, sys, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.normpath(os.path.join(HERE, "..", "..", "game"))
ids = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or ["shade", "tyrant", "warden", "siren"]
ok_all = True
for hid in ids:
    path = os.path.join(GAME, hid + ".glb")
    data = open(path, "rb").read()
    clen, _ = struct.unpack_from("<II", data, 12)
    g = json.loads(data[20:20 + clen])
    tris = sum(g["accessors"][p["indices"]]["count"] // 3 for m in g["meshes"] for p in m["primitives"] if "indices" in p)
    clips = {}
    for a in g.get("animations", []):
        clips[a["name"]] = max(g["accessors"][s["input"]]["max"][0] for s in a["samplers"])
    emis = [m["name"] for m in g["materials"] if any(m.get("emissiveFactor", [0, 0, 0]))]
    joints = len(g["skins"][0]["joints"]) if g.get("skins") else 0
    # re-import
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    acts = sorted(a.name for a in bpy.data.actions)
    head = bpy.data.objects.get("head") is not None or any(o.type == "ARMATURE" and "head" in o.data.bones for o in bpy.data.objects)
    skinned = [o.name for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    dg = bpy.context.evaluated_depsgraph_get()
    mn, mx = Vector((9, 9, 9)), Vector((-9, -9, -9))
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or not o.data.materials:   # skip the importer's bone-shape icosphere
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
    need = {"Idle", "Attack", "Hit", "Death"}
    ok = need <= set(clips) and head and skinned and os.path.getsize(path) < 2.5e6
    ok_all &= bool(ok)
    print(f"VERIFY {hid}: {os.path.getsize(path) / 1e6:.2f} MB, {tris} tris, {joints} joints, clips " +
          ", ".join(f"{k} {v:.2f}s" for k, v in clips.items()) + f" | blender actions {acts} | head {head} | skinned {skinned}"
          f" | bbox z {mn.z:.2f}..{mx.z:.2f} x {mn.x:.2f}..{mx.x:.2f} y {mn.y:.2f}..{mx.y:.2f} | emissive {emis} | {'OK' if ok else 'FAIL'}")
print("VERIFY ALL", "OK" if ok_all else "FAIL")
