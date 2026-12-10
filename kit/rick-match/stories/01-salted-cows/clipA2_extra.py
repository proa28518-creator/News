"""Clip A r6 render extras (2026-12-02), run by shot_render.py --extra on the clipA2 bake (one continuous shot, 323 frames).
 - the salt grains are rebuilt every frame from the bake's saved sim (dbg/clipA2_grains.npz): the bake had left one frame's
   grains frozen in the scene, so a speckled heap sat by the barrow before the dump (user: "why are all the particles there already")
 - the giant mounds from f172 (camera facing away), licked down in real time through the time-lapse (clipA_common.mk)
 - herd cows standing in a mound, or on the dozer / c4 spot, leave at f172 (camera facing away; no interpenetration)
 - the time-lapse IN THE SAME SHOT (no dissolve): the sun sets, the sky goes navy, a moon key rises, moonlit clouds race in"""
import bpy, math, os
import numpy as np
from mathutils import Vector
import clipA_common as CA, sets as S
F_ON = 172
sc = bpy.context.scene; NFX = META["nf"]; FPSX = 24.0
def t_of(f): return (f - 1) / FPSX
gz = S.corral_gz
FR = list(range(1, NFX + 1))
STORY = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
def keyhide(o, hide_from):
    o.hide_render = False; o.keyframe_insert("hide_render", frame=hide_from - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=hide_from)
def keyshow(o, show_from):
    o.hide_render = True; o.keyframe_insert("hide_render", frame=show_from - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=show_from)

# ---------------------------------------------------------------- 1. salt grains, rebuilt per frame
for o in [o for o in bpy.data.objects if o.name.startswith("salt_air")]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
GR = dict(np.load(os.path.join(STORY, "dbg", "clipA2_grains.npz")))
PCg = GR["PC"]; RPg = float(GR["RP"]); HPg = float(GR["HP"]); PSg = GR["PS"]; G_ = 9.81
def pile_s(f):
    f = max(0.0, min(float(len(PSg) - 1), float(f))); f0 = int(math.floor(f)); f1 = min(len(PSg) - 1, f0 + 1)
    return PSg[f0] + (PSg[f1] - PSg[f0]) * (f - f0)
def pile_h_np(x, y, f):
    s_ = pile_s(f)
    if s_ < 1e-3: return np.zeros_like(x)
    d = np.hypot(x - PCg[0], y - PCg[1]) / (RPg * s_)
    return HPg * s_ * np.clip(1 - d, 0, None) ** 1.15
def grain_cloud(f):
    g = GR; started = f >= g["te"]
    bnc = started & g["bo"] & (g["tl"] <= f) & (f < g["tl"] + g["dur"])
    air = started & ~bnc & (f < g["tl"])
    rest = started & ~bnc & ~air & g["keep"]
    oc, orr = [], []
    if air.any():
        t = ((f - g["te"][air]) / FPSX)[:, None]; p = g["p0"][air] + g["v0"][air] * t; p[:, 2] -= 0.5 * G_ * t[:, 0] ** 2
        p[:, 2] = np.maximum(p[:, 2], PCg[2] + g["r"][air]); oc.append(p); orr.append(g["r"][air])
    if bnc.any():
        t = ((f - g["tl"][bnc]) / FPSX)[:, None]; q = g["q"][bnc]; p = q + g["vb"][bnc] * t
        p[:, 2] = q[:, 2] + pile_h_np(q[:, 0], q[:, 1], f) + g["vb"][bnc][:, 2] * t[:, 0] - 0.5 * G_ * t[:, 0] ** 2
        p[:, 2] = np.maximum(p[:, 2], PCg[2] + g["r"][bnc]); oc.append(p); orr.append(g["r"][bnc])
    if rest.any():
        q = g["q"][rest].copy(); k = np.clip((f - g["tl"][rest]) / 6.0, 0, 1); k = k * k * (3 - 2 * k)
        d = q[:, :2] - PCg[:2]; n = np.linalg.norm(d, axis=1, keepdims=True); d = np.where(n > 1e-4, d / np.maximum(n, 1e-4), np.array([1.0, 0.0]))
        q[:, :2] += d * (0.18 * k)[:, None]; q[:, 2] = PCg[2] + pile_h_np(q[:, 0], q[:, 1], f) + g["r"][rest] * 0.6
        oc.append(q); orr.append(g["r"][rest])
    if not oc: return np.zeros((0, 3)), np.zeros(0)
    return np.concatenate(oc), np.concatenate(orr)
_GOBJ = [None]; _SALTM = S.salt_mat()
def grains_at(f):
    if _GOBJ[0] is not None:
        me_ = _GOBJ[0].data; bpy.data.objects.remove(_GOBJ[0], do_unlink=True); bpy.data.meshes.remove(me_); _GOBJ[0] = None
    cs, rs = grain_cloud(f)
    if len(cs):
        rr = np.random.default_rng(f); me_ = S.chunk_mesh("salt_air", cs, rs, rr.uniform(0.7, 1.3, len(rs))); me_.materials.append(_SALTM)
        o_ = bpy.data.objects.new("salt_air", me_); sc.collection.objects.link(o_); _GOBJ[0] = o_
_APPLY0 = SL.apply_at
def _apply2(state, ff, *a_, **k_):
    r_ = _APPLY0(state, ff, *a_, **k_); grains_at(int(round(ff))); return r_
SL.apply_at = _apply2
if "--eevee" in a:   # fast preview for the user's approval; finals stay on Cycles
    R4.use_eevee(24); print("CLIPA2 extra: EEVEE preview", flush=True)
print("CLIPA2 extra: grains rebuilt per frame (%d grains in the sim)" % len(GR["te"]), flush=True)

# ---------------------------------------------------------------- 2. mounds + clearing
M = CA.build_mounds(gz, t_of, FR, S=S)
for o in M: keyshow(o, F_ON)
HXd = Vector((-6.0, 1.95, 0))
def _arm_of(o):
    while o is not None and o.type != "ARMATURE": o = o.parent
    return o
c4 = _arm_of(bpy.data.objects.get("cow403_tongue")) or next((o for o in bpy.data.objects if o.type == "ARMATURE" and "403" in o.name), None)
print("CLIPA2 extra: c4 armature", c4.name if c4 else None, flush=True)
def in_mound(p, pad=0.6): return any(math.hypot(p.x - x, p.y - y) < r + pad for (x, y, r, h, s) in CA.MOUNDS)
def near_dozer(p):
    if math.hypot(p.x - HXd.x, p.y - HXd.y) < 3.2: return True
    return False
c4_pts = []
if c4:
    for f in (1, 250, 270, 290, 310):
        sc.frame_set(f); c4_pts.append(c4.matrix_world.translation.copy())
def near_c4(p): return any(math.hypot(p.x - q.x, p.y - q.y) < 2.6 for q in c4_pts)
hid = []
for arm in [o for o in bpy.data.objects if o.type == "ARMATURE" and "Head" in o.pose.bones and o is not c4]:
    bad = False
    for f in range(F_ON, NFX + 1, 6):
        sc.frame_set(f); m = arm.matrix_world
        if in_mound(m.translation) or in_mound(m @ arm.pose.bones["Head"].head) or near_dozer(m.translation) or near_c4(m.translation): bad = True; break
    if bad:
        top = arm
        while top.parent: top = top.parent
        for o in [top] + list(top.children_recursive): keyhide(o, F_ON)
        hid.append(arm.name)
for o in [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and (in_mound(o.location) or near_dozer(o.location) or near_c4(o.location))]:
    keyhide(o, F_ON); hid.append(o.name)
CLEAR = ("spare_barrow", "salt_pile_anim_x", "salt_pile_far", "hay_heap.002")
for o in [o for o in bpy.data.objects if o.name.startswith(CLEAR)]: keyhide(o, F_ON); hid.append(o.name)
print("CLIPA2 extra: %d mound parts; hid %d at f%d: %s" % (len(M), len(hid), F_ON, hid[:10]), flush=True)

# ---------------------------------------------------------------- 3. the night falls in the same shot
def night(t): return CA.smooth((t - CA.T_LAPSE[0]) / (CA.T_LAPSE[1] - CA.T_LAPSE[0]))
def moonup(t): return CA.smooth((t - (CA.T_LAPSE[0] + 0.6)) / 1.3)
def dvec(az, el):
    return Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
def lin(h): return S.lin(h)[:3]
w = sc.world; nt = w.node_tree; N = nt.nodes; L = nt.links
rot = next((n for n in N if n.type == "MAPPING" and not n.inputs["Rotation"].is_linked), None); r0 = rot.inputs["Rotation"].default_value[2] if rot else 0.0
# the lighting world: tinted moon-blue and dimmed
bg = N.get("Background"); vm = next((n for n in N if n.type == "VECT_MATH"), None)
tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"
tint.inputs["B"].default_value = tuple(lin("#5a6cc0")) + (1.0,)
L.new(vm.outputs[0], tint.inputs["A"]); L.new(tint.outputs["Result"], bg.inputs["Color"])
bg0 = bg.inputs["Strength"].default_value
# the sky the camera sees: blends into a deep navy gradient
bgc = N.get("Background.001"); src = bgc.inputs["Color"].links[0].from_socket
tc_ = next(n for n in N if n.type == "TEX_COORD"); sp_ = N.new("ShaderNodeSeparateXYZ"); L.new(tc_.outputs["Generated"], sp_.inputs[0])
mr_ = N.new("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = -0.05; mr_.inputs["From Max"].default_value = 0.6; L.new(sp_.outputs["Z"], mr_.inputs["Value"])
cr_ = N.new("ShaderNodeValToRGB"); E_ = cr_.color_ramp.elements
E_[0].position = 0.0; E_[0].color = tuple(lin("#4a64b0")) + (1.0,); E_[1].position = 1.0; E_[1].color = tuple(lin("#14246a")) + (1.0,)
L.new(mr_.outputs["Result"], cr_.inputs["Fac"])
skym = N.new("ShaderNodeMix"); skym.data_type = "RGBA"; skym.blend_type = "MIX"
L.new(src, skym.inputs["A"]); L.new(cr_.outputs["Color"], skym.inputs["B"]); L.new(skym.outputs["Result"], bgc.inputs["Color"])
bgc0 = bgc.inputs["Strength"].default_value
suns = {o.name: o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"}
sun = suns.get("sun"); fill = suns.get("bounce_fill")
e_sun0 = sun.data.energy if sun else 0; c_sun0 = tuple(sun.data.color) if sun else (1, 1, 1)
e_fill0 = fill.data.energy if fill else 0; c_fill0 = tuple(fill.data.color) if fill else (1, 1, 1)
MOON_AZ, MOON_EL = 72.0, 15.0; DM = dvec(MOON_AZ, MOON_EL)
mk_ = bpy.data.lights.new("moon_key", "SUN"); mk_.energy = 0.0; mk_.angle = math.radians(0.5); mk_.color = lin("#b8ccff"); mk_.use_shadow = True
moon = bpy.data.objects.new("moon_key", mk_); sc.collection.objects.link(moon); moon.rotation_mode = "QUATERNION"; moon.rotation_quaternion = (-DM).to_track_quat("-Z", "Y")
expo0 = sc.view_settings.exposure
def mixc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
for f in FR:
    t = t_of(f); n = night(t); m = moonup(t)
    if rot and f >= F_ON:
        rot.inputs["Rotation"].default_value[2] = r0 + math.radians(1.4) * CA.lapse_clock(t, t_of(F_ON)); rot.inputs["Rotation"].keyframe_insert("default_value", index=2, frame=f)
    tint.inputs["Factor"].default_value = n; tint.inputs["Factor"].keyframe_insert("default_value", frame=f)
    bg.inputs["Strength"].default_value = bg0 * (1.0 - 0.45 * n); bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
    skym.inputs["Factor"].default_value = n; skym.inputs["Factor"].keyframe_insert("default_value", frame=f)
    bgc.inputs["Strength"].default_value = bgc0 * (1.0 + 0.15 * n); bgc.inputs["Strength"].keyframe_insert("default_value", frame=f)
    if sun:   # the sun sinks: dims and reddens, gone by the moon's rise
        ks = 1.0 - CA.smooth((t - CA.T_LAPSE[0]) / 1.1); sun.data.energy = e_sun0 * ks; sun.data.keyframe_insert("energy", frame=f)
        sun.data.color = mixc(c_sun0, (1.0, 0.22, 0.06), 1 - ks); sun.data.keyframe_insert("color", frame=f)
    if fill:
        fill.data.energy = e_fill0 * (1 - n) + 4.2 * 0.8 * n; fill.data.keyframe_insert("energy", frame=f)
        fill.data.color = mixc(c_fill0, lin("#8a9ad8"), n); fill.data.keyframe_insert("color", frame=f)
    mk_.energy = 4.2 * m; mk_.keyframe_insert("energy", frame=f)
    sc.view_settings.exposure = expo0 + 0.15 * n; sc.view_settings.keyframe_insert("exposure", frame=f)
# the moon disc rises in the aerial, moonlit clouds race in as the sunset sky goes
bpy.ops.mesh.primitive_uv_sphere_add(radius=13.0, segments=32, ring_count=16)
md = bpy.context.active_object; md.name = "moon_disc_r6"
mm = bpy.data.materials.new("moon_disc_r6"); mm.use_nodes = True; nn = mm.node_tree.nodes; nn.clear()
em = nn.new("ShaderNodeEmission"); em.inputs["Color"].default_value = tuple(lin("#f2f0e2")) + (1,); em.inputs["Strength"].default_value = 6.0
oo = nn.new("ShaderNodeOutputMaterial"); mm.node_tree.links.new(em.outputs[0], oo.inputs[0]); md.data.materials.append(mm)
md.visible_shadow = False; md.visible_diffuse = False; md.visible_glossy = False
CA.moon_rise(md, t_of, FR); keyshow(md, int(CA.T_LAPSE[0] * FPSX))
CL = CA.clouds(sc, os.path.join(STORY, "..", ".."), t_of, FR)
for o in CL:
    mt = o.data.materials[0]; ntc = mt.node_tree; mx = next(n for n in ntc.nodes if n.type == "MIX_SHADER"); ti = next(n for n in ntc.nodes if n.type == "TEX_IMAGE")
    mul = ntc.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    for l_ in list(mx.inputs["Fac"].links): ntc.links.remove(l_)
    ntc.links.new(ti.outputs["Alpha"], mul.inputs[0]); ntc.links.new(mul.outputs[0], mx.inputs["Fac"])
    for f in FR: mul.inputs[1].default_value = night(t_of(f)); mul.inputs[1].keyframe_insert("default_value", frame=f)
print("CLIPA2 extra: night falls f%d-%d in the shot (moon key, navy sky, %d clouds, moon disc)" % (int(CA.T_LAPSE[0] * 24) + 1, int(CA.T_LAPSE[1] * 24) + 1, len(CL)), flush=True)
