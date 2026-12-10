"""Clip A, 1a layer extras (2026-12-02), run by shot_render.py --extra on the baked 1a shot (sunset):
 - the giant mounds (same spots and shrink as the night layer), present from f172, when the camera is facing away;
 - any herd cow whose footprint would be inside a mound is hidden from f172 (no interpenetration);
 - the time-lapse: the sunset sky turns on the world clock (x14) and the sun dims toward dusk before the dissolve to night."""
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
