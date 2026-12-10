"""Clip A 1a extras v2 (2026-12-04) = clipA_1a_extra.py + the salt grains rebuilt every frame from the saved sim
 (dbg/clipA2_grains.npz - the same 109983-grain sim as this bake, pile at 0.99 1.96). The bake left one frame's grains frozen
 in the scene: a speckled outline of the finished pile sat on the ground before he tips the barrow (user 2026-12-04:
 "you never got rid of the salt outline that's just sitting there on the ground"). Same fix as clipA2_extra.py."""
import bpy, math
from mathutils import Vector
import clipA_common as CA, sets as S
F_ON = 172
sc = bpy.context.scene; NFX = META["nf"]
def t_of(f): return (f - 1) / 24.0
gz = S.corral_gz
FR = list(range(1, NFX + 1))
M = CA.build_mounds(gz, t_of, FR, S=S)
for o in M:
    o.hide_render = True; o.keyframe_insert("hide_render", frame=F_ON - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=F_ON)
# herd cows standing where a mound now is
def in_mound(p, pad=0.6): return any(math.hypot(p.x - x, p.y - y) < r + pad for (x, y, r, h, s) in CA.MOUNDS)
hid = []
for arm in [o for o in bpy.data.objects if o.type == "ARMATURE" and "Head" in o.pose.bones]:
    bad = False
    for f in range(F_ON, NFX + 1, 6):
        sc.frame_set(f); m = arm.matrix_world
        if in_mound(m.translation) or in_mound(m @ arm.pose.bones["Head"].head): bad = True; break
    if bad:
        top = arm
        while top.parent: top = top.parent
        for o in [top] + list(top.children_recursive):
            o.hide_render = False; o.keyframe_insert("hide_render", frame=F_ON - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=F_ON)
        hid.append(arm.name)
for o in [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and in_mound(o.location)]:
    o.hide_render = False; o.keyframe_insert("hide_render", frame=F_ON - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=F_ON); hid.append(o.name)
# props the mounds would cut through (found by a footprint check against every mesh): gone with the mounds' arrival
CLEAR = ("spare_barrow", "salt_pile_anim_x", "salt_pile_far", "hay_heap.002")
for o in [o for o in bpy.data.objects if o.name.startswith(CLEAR)]:
    o.hide_render = False; o.keyframe_insert("hide_render", frame=F_ON - 1); o.hide_render = True; o.keyframe_insert("hide_render", frame=F_ON); hid.append(o.name)
# the sky turns on the world clock, the sun dims toward dusk through the time-lapse
w = sc.world; rot = None
if w and w.node_tree:
    for n in w.node_tree.nodes:
        if n.type == "MAPPING" and not n.inputs["Rotation"].is_linked: rot = n; break
r0 = rot.inputs["Rotation"].default_value[2] if rot else 0.0
suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]; e0 = {o.name: o.data.energy for o in suns}
for f in range(F_ON, NFX + 1):
    t = t_of(f)
    if rot:
        rot.inputs["Rotation"].default_value[2] = r0 + math.radians(1.4) * CA.lapse_clock(t, t_of(F_ON)); rot.inputs["Rotation"].keyframe_insert("default_value", index=2, frame=f)
    k = 1.0 - 0.55 * CA.smooth((t - CA.T_LAPSE[0]) / 0.9)
    for o in suns: o.data.energy = e0[o.name] * k; o.data.keyframe_insert("energy", frame=f)
print("CLIPA 1a extra: %d mound parts, hid %d cows in mounds %s, sky rot %s, %d suns" % (len(M), len(hid), hid[:6], bool(rot), len(suns)), flush=True)

import numpy as np, os
STORY = os.path.dirname(os.path.abspath(CA.__file__)); FPSX = 24.0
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
print("CLIPA 1a extra2: grains rebuilt per frame (%d grains in the sim)" % len(GR["te"]), flush=True)
