"""Clip A night layer (2026-12-02): injected into anim_r4_s1b3.py by shot_bake.py --inject.
1b's acting is unchanged; the camera now starts on the locked aerial (storyboard v5), holds through the time-lapse and
pushes down on "Even the cowhands" to land on 1b's own f86 framing (hand3 being licked), then 1b's keys carry on.
The giant mounds shrink, the herd stands heads-in round them, the moon rises, clouds race, the sky clock runs x14."""
INJECT = [
    ('PATH = R4.FlowCamL(CAMK)\n', '''import shotlib as _SLc, clipA_common as CA
def _t(f): return 9.0 + (f - 1) / FPS
def _fr(t): return 1 + (t - 9.0) * FPS
PATH = _SLc.EaseCam([(1, CA.A_LOC, CA.A_AT, CA.A_LENS), (_fr(CA.T_PUSH[0]), CA.A_LOC, CA.A_AT, CA.A_LENS)]
                    + [(k[0], k[1], k[2], k[3]) for k in CAMK if k[0] >= 86])
''', "replace"),
    ('def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0s + math.radians(1.4) * (f - 1) / FPS\n', '''        _SKR0 = SKYROT
        def SKYROT(f, _s=_SKR0): _s(1 + FPS * CA.lapse_clock(_t(f), 9.0))   # clip A: the sky clock runs x14 in the time-lapse
''', "after"),
    ('# ---- the herd: live rigs near the camera, nothing near the action\n', '''# ---- clip A: giant mounds, the herd round them, the moon, the clouds
_FR = list(range(1, NF + 1))
_MOUNDS = CA.build_mounds(gz, _t, _FR, S=S)
for _o in list(bpy.data.objects):
    if _o.name.startswith(("spare_barrow", "salt_pile_far")): _o.hide_render = True; _o.hide_viewport = True
_inst = sorted([o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")], key=lambda o: o.name)
_slots = CA.ring_slots(keep_out=[(Vector((PC.x, PC.y, 0)), 2.6), (Vector((HX0.x, HX0.y, 0)), 2.6), (Vector((START4.x, START4.y, 0)), 2.4), (Vector((END4.x, END4.y, 0)), 2.4)])
for _o, (_x, _y, _yaw) in zip(_inst, _slots): _o.location = (_x, _y, gz(_x, _y)); _o.rotation_euler = (0, 0, _yaw)
for _o in _inst[len(_slots):]: bpy.data.objects.remove(_o, do_unlink=True)
_md = bpy.data.objects.get("moon_disc")
if _md: CA.moon_rise(_md, _t, _FR)
CA.clouds(sc, ROOT, _t, _FR)
log("clipA: mounds %d parts, %d herd cows on ring slots (%d slots), moon %s" % (len(_MOUNDS), min(len(_inst), len(_slots)), len(_slots), bool(_md)))
''', "before"),
]
