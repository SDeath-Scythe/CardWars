# ---- Skull aura (inserted after the rig): dark smoky fire with blue flame edges, rising off the skull ----
# Render-only volumetric (not exported to glTF; the game draws its own animated aura).
def aura_material():
    m = bpy.data.materials.new("MAT_Reaper_SkullAura"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.55)   # stretch noise upward = rising tongues
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 9
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.6
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"     # 1 at the centre -> 0 at the shell
    L.new(tc.outputs["Object"], gr.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    # thinner veil over the face (front = -Y) and at the bottom, thicker behind and above
    front = N.new("ShaderNodeMapRange"); front.inputs["From Min"].default_value = -0.9; front.inputs["From Max"].default_value = 0.3
    front.inputs["To Min"].default_value = 0.8; front.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Y"], front.inputs["Value"])
    up = N.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = -1.4; up.inputs["From Max"].default_value = 0.2
    up.inputs["To Min"].default_value = 0.25; up.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Z"], up.inputs["Value"])
    # density = smoothstep(noise - falloff) * front * up
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    L.new(nz.outputs["Fac"], sub.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(gr.outputs["Fac"], inv.inputs[1])          # 0 at centre .. 1 at shell
    fall = N.new("ShaderNodeMath"); fall.operation = "MULTIPLY"; fall.inputs[1].default_value = 0.55
    L.new(inv.outputs[0], fall.inputs[0]); L.new(fall.outputs[0], sub.inputs[1])
    ss = N.new("ShaderNodeMapRange"); ss.interpolation_type = "SMOOTHSTEP"
    ss.inputs["From Min"].default_value = 0.18; ss.inputs["From Max"].default_value = 0.42
    L.new(sub.outputs[0], ss.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(ss.outputs["Result"], m1.inputs[0]); L.new(front.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L.new(m1.outputs[0], m2.inputs[0]); L.new(up.outputs["Result"], m2.inputs[1])
    dens = N.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; dens.inputs[1].default_value = 900.0
    L.new(m2.outputs[0], dens.inputs[0])
    # glowing flame edges: a thin band where the smoke starts
    band = N.new("ShaderNodeMapRange"); band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = 0.12; band.inputs["From Max"].default_value = 0.2
    L.new(sub.outputs[0], band.inputs["Value"])
    bandInv = N.new("ShaderNodeMath"); bandInv.operation = "SUBTRACT"
    L.new(band.outputs["Result"], bandInv.inputs[0]); L.new(ss.outputs["Result"], bandInv.inputs[1])
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 5.0
    L.new(bandInv.outputs[0], em.inputs[0])
    em2 = N.new("ShaderNodeMath"); em2.operation = "MULTIPLY"; L.new(em.outputs[0], em2.inputs[0]); L.new(up.outputs["Result"], em2.inputs[1])
    vol = N.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*srgb("#0c0e14"), 1)
    vol.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1)
    vol.inputs["Emission Color"].default_value = (*srgb("#1440c8"), 1)
    L.new(dens.outputs[0], vol.inputs["Density"])
    L.new(em2.outputs[0], vol.inputs["Emission Strength"])
    L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])
    return m


bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, 0))
aura = active(); aura.name = "FX_SkullAura"
aura.data.materials.append(aura_material())
link(aura, ENV)                       # ENV = never exported
aura.scale = (0.17, 0.18, 0.25)
bpy.context.view_layer.update()
aura_mw = ROOT.matrix_world @ Matrix.Translation(HEAD + Vector((0, 0.0, 0.03))) @ Matrix.Diagonal((0.17, 0.18, 0.25, 1))
aura.parent = ARM; aura.parent_type = "BONE"; aura.parent_bone = "head"
bpy.context.view_layer.update()
aura.matrix_world = aura_mw
aura.visible_shadow = False
scene.cycles.volume_step_rate = 1.5

