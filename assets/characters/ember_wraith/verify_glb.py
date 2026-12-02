"""Parse game/ember_wraith.glb and print meshes, skins, animations, materials. Run: python3 verify_glb.py [path]"""
import json, struct, sys, os

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "game", "ember_wraith.glb")
data = open(path, "rb").read()
magic, ver, length = struct.unpack_from("<III", data, 0)
assert magic == 0x46546C67, "not a GLB"
clen, ctype = struct.unpack_from("<II", data, 12)
g = json.loads(data[20:20 + clen])
print("file", os.path.normpath(path), "%.2f MB" % (len(data) / 1e6), "glTF", g["asset"].get("version"), g["asset"].get("generator"))
print("extensions used:", g.get("extensionsUsed"))
tris = 0
for m in g["meshes"]:
    t = 0
    for p in m["primitives"]:
        if "indices" in p:
            t += g["accessors"][p["indices"]]["count"] // 3
    tris += t
    print(f"  mesh {m['name']:<28} prims {len(m['primitives']):>2}  tris {t}")
print("meshes", len(g["meshes"]), "total tris", tris)
for s in g.get("skins", []):
    print("skin", s.get("name"), "joints", len(s["joints"]), [g["nodes"][j]["name"] for j in s["joints"]])
for a in g.get("animations", []):
    ins = set()
    mx = 0
    for smp in a["samplers"]:
        acc = g["accessors"][smp["input"]]
        mx = max(mx, acc["max"][0])
    print(f"animation {a['name']:<8} channels {len(a['channels']):>3} duration {mx:.3f}s")
print("materials:")
for m in g["materials"]:
    pbr = m.get("pbrMetallicRoughness", {})
    print("  ", m["name"], "base", [round(x, 3) for x in pbr.get("baseColorFactor", [1, 1, 1, 1])], "emissive", m.get("emissiveFactor"),
          m.get("extensions", {}).get("KHR_materials_emissive_strength"), m.get("alphaMode", "OPAQUE"))
names = [n.get("name") for n in g["nodes"]]
print("has 'head' node:", "head" in names, "| has 'hand.R' node:", "hand.R" in names)
