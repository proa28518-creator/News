"""Clip A night layer v3 (2026-12-03, user notes on r5): r5's night layer (clipA_night.py) with ONLY these changes -
 1. day -> night happens IN the locked aerial (no dissolve): a warm low sun fades out as the moon key fades in, the sky goes
    from a dusk gradient to navy, over the time-lapse. The cut from 1a is at 9.0 s (1a mid crane -> this aerial).
 2. the ring cows keep their noses IN the salt as the mounds are licked down (they shuffle in with the shrinking mound)
    and bob as they lick.
 3. the shot runs to 14.58 s (134 f): after the knockdown he stays on his butt, hat on the ground, and c4 keeps licking his
    face; he flinches at each lick. No crawl, no hat, camera holds where r5 landed (f107). Frames <= 107 keep r5's acting."""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
_g0 = {}; exec(open(os.path.join(_D, "clipA_night.py"), encoding="utf-8").read(), _g0); _N = _g0["INJECT"]
RING = '''
# ---- night3: the ring cows keep their noses in the salt as the mounds shrink, and bob as they lick
_ring = []
for _o, (_x, _y, _yaw) in zip(_inst, _slots):
    _m = min(CA.MOUNDS, key=lambda M: math.hypot(_x - M[0], _y - M[1])); _ring.append((_o, _x, _y, _yaw, _m))
def _rpos(e_, f, lam):
    _o, _x, _y, _yaw, (mx, my, mr, mh, ms) = e_
    d0 = max(1e-3, math.hypot(_x - mx, _y - my)); dr = mr * (1 - CA.mk(_t(f)) ** 0.5) * lam
    return _x + (mx - _x) / d0 * dr, _y + (my - _y) / d0 * dr
def _segs(f, lam):
    out = []
    for e_ in _ring:
        px, py = _rpos(e_, f, lam); yw = e_[3]; fw = Vector((math.cos(yw), math.sin(yw), 0)); o_ = Vector((px, py, 0))
        out.append([o_ + fw * (-1.0 + 2.9 * i / 6) for i in range(7)])
    return out
def _mind(f, lam):
    S_ = _segs(f, lam); best_ = 9.0
    for i in range(len(S_)):
        for j in range(i + 1, len(S_)):
            if (S_[i][3] - S_[j][3]).length > 4.0: continue
            best_ = min(best_, min((p - q).length for p in S_[i] for q in S_[j]))
    return best_
LAM = 0.0
for _lam in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1):
    if min(_mind(f, _lam) for f in range(1, NF + 1, 6)) >= 0.75: LAM = _lam; break
_rr = random.Random(77); _ph = [_rr.uniform(0, 6.28) for _ in _ring]; _per = [_rr.uniform(0.45, 0.7) for _ in _ring]
for f in range(1, NF + 1):
    sp_ = min(CA.lapse_speed(_t(f)), 2.5)
    for i, e_ in enumerate(_ring):
        _o = e_[0]; yw = e_[3]
        _ph[i] += 2 * math.pi / _per[i] * sp_ / FPS
        b_ = 0.5 + 0.5 * math.sin(_ph[i])
        px, py = _rpos(e_, f, LAM); px += math.cos(yw) * 0.05 * b_; py += math.sin(yw) * 0.05 * b_
        _o.location = (px, py, gz(px, py)); _o.rotation_euler = (0, 0.035 * b_, yw)
        _o.keyframe_insert("location", frame=f); _o.keyframe_insert("rotation_euler", frame=f)
log("night3: %d ring cows follow the shrinking mounds, lambda %.1f (min gap >= 0.75 m), bobbing" % (len(_ring), LAM))
'''
LIGHT = '''# ---- night3: dusk -> night inside the locked aerial (one key at a time: the sun fades out as the moon fades in)
import clipA_common as CA3
def _w3(f): return CA3.smooth((9.0 + (f - 1) / FPS - CA3.T_LAPSE[0]) / (CA3.T_LAPSE[1] - CA3.T_LAPSE[0]))
_sd = bpy.data.lights.new("dusk_sun", "SUN"); _so = bpy.data.objects.new("dusk_sun", _sd); sc.collection.objects.link(_so)
_so.rotation_mode = "QUATERNION"; _so.rotation_quaternion = (-dvec(MOON_AZ, 9.0)).to_track_quat("-Z", "Y")
_sd.color = S.lin("#ffb27a")[:3]; _sd.angle = math.radians(1.0); _sd.use_shadow = True
_amb0 = bg_amb.inputs["Strength"].default_value if bg_amb is not None else None
_mix = None
if bg_cam is not None:
    _cr2 = WN.nodes.new("ShaderNodeValToRGB"); _E2 = _cr2.color_ramp.elements
    _E2[0].position = 0.0; _E2[0].color = tuple(S.lin("#ff9040")[:3]) + (1.0,); _E2[1].position = 1.0; _E2[1].color = tuple(S.lin("#9a6aa0")[:3]) + (1.0,)
    WN.links.new(mr_.outputs["Result"], _cr2.inputs["Fac"])
    _mix = WN.nodes.new("ShaderNodeMix"); _mix.data_type = "RGBA"
    WN.links.new(_cr2.outputs["Color"], _mix.inputs[6]); WN.links.new(cr_.outputs["Color"], _mix.inputs[7])
    WN.links.new(_mix.outputs[2], bg_cam.inputs["Color"])
for f in range(1, NF + 1):
    w_ = _w3(f)
    _sd.energy = float(arg("--dusk", "7.0")) * (1 - w_); _sd.keyframe_insert("energy", frame=f)
    moon.data.energy = MOON_E * w_; moon.data.keyframe_insert("energy", frame=f)
    if fill: fill.data.energy = MOON_E * FILL_K * (0.35 + 0.65 * w_); fill.data.keyframe_insert("energy", frame=f)
    if _mix is not None: _mix.inputs[0].default_value = w_; _mix.inputs[0].keyframe_insert("default_value", frame=f)
    if bg_amb is not None: bg_amb.inputs["Strength"].default_value = _amb0 * (1.8 - 0.8 * w_); bg_amb.inputs["Strength"].keyframe_insert("default_value", frame=f)
log("night3: dusk sun -> moon over the time-lapse, sky dusk -> navy")
'''
HAND = '''# ---- night3: he stays down; c4 keeps licking him - a squeezed flinch on each lick, a dazed grimace between
LK3 = [(108, 113), (116, 121), (124, 129), (130, 134)]
_CH3 = ("eo", "ew", "arc", "brow", "brow_lift", "mo_open", "mo_smile", "mo_wide", "mo_asym", "mo_teeth", "look", "tilt", "hdy", "lean", "squash", "sweat")
k(107, **{c_: H.val(c_, 107) for c_ in _CH3})
for a_, b_ in LK3:
    k(a_ + 2, eo=0.0, arc=-0.6, brow=0.35, mo_open=0.6, mo_wide=1.25, mo_teeth=1.0, mo_smile=-0.45, tilt=-12, lean=-31, squash=0.93, hdy=-0.04, sweat=1)
    if b_ + 1 <= NF: k(b_ + 1, eo=0.65, ew=0.2, arc=0.0, look=0.6, brow=-0.3, brow_lift=0.0, mo_open=0.15, mo_smile=-0.55, mo_wide=0.9, mo_teeth=0.6, tilt=-3, lean=-24, squash=1.0, hdy=0.0)
'''
COW = '''
# ---- night3: c4 keeps licking his face where he sits (one step in, then strokes chin -> brow)
FS3 = 118
P3 = face_pt(FS3, 0.5, 0.3, 0.0); q3_, X3_, Y3_, Z3_ = H.frame_axes(FS3); X3h = Vector((X3_.x, X3_.y, 0)).normalized()
MT3 = P3 + X3h * 0.16
def kpump(f, v): ctl4.scale.x = v; ctl4.keyframe_insert("scale", index=0, frame=f)
kpump(107, 1.0)
best = None
for d_ in (0.05, 0.15, 0.25, 0.35, 0.45):
    kt(FS3, d_)
    for pu_ in (1.0, 1.1, 1.2, 1.3, 1.4):
        kpump(FS3, pu_)
        for p_ in [i * 0.05 for i in range(-24, 17)]:
            kh(FS3, p_, 0.0, 0.0); m_ = mouth_w(c4, FS3); s_ = (m_ - MT3).length + 0.25 * (d_ - 0.05) + 0.1 * (pu_ - 1.0)
            if best is None or s_ < best[0]: best = (s_, d_, p_, (m_ - MT3).length, pu_)
_, D3, PL3, MISS3, PU3 = best
log("night3 c4 solve: step %.2f m, pitch %.2f, neck %.2f, mouth miss %.3f m, face %s" % (D3, PL3, PU3, MISS3, tuple(round(v, 2) for v in P3)))
kt(FS3, D3 + 0.01); kh(FS3, PL3 + 0.03, 0.0, 0.02); kpump(FS3, PU3)   # overwrite the search keys
kpump(112, PU3); kpump(NF + 4, PU3)
kt(113, D3); kt(NF + 4, D3 + 0.03)
kh(110, PL3 - 0.04, 0.03, -0.03)
for i_, (a_, b_) in enumerate(LK3):
    kh(a_, PL3 - 0.05, 0.03 * (-1) ** i_, -0.03); kh(a_ + 3, PL3 + 0.07, -0.03 * (-1) ** i_, 0.05); kh(b_ + 2, PL3 - 0.02, 0.0, 0.0)
for fc_ in (ctl4.animation_data.action.fcurves if ctl4.animation_data and ctl4.animation_data.action and hasattr(ctl4.animation_data.action, "fcurves") else []):
    for kp in fc_.keyframe_points: kp.interpolation = "BEZIER"
S3L = [R4.aim_stroke(c4["piv"], c4["tg"], a_, b_, face_t(a_, b_, 0.1, 0.9, 0.3, 0.05), tip=tip4) for a_, b_ in LK3]
log("night3 c4 face strokes", S3L)
'''
INJECT = [
    ('t1=13.45, time="night"', 't1=14.583, time="night"', "replace"),
    ('        ck(NF, (HXx - 0.05, -1.35, 1.43), (HXx - 0.07, HYy, 0.75), 27.5)]', '        ck(107, (HXx - 0.05, -1.35, 1.43), (HXx - 0.07, HYy, 0.75), 27.5)]', "replace"),
    ('kh(NF, P_UP * 0.3, 0.06, -0.04)', 'kh(107, P_UP * 0.3, 0.06, -0.04)', "replace"),
    ('kt(F_HIT + 12, 0.08); kt(NF, 0.05)', 'kt(F_HIT + 12, 0.08); kt(107, 0.05)', "replace"),
    ('# ---- the sky drifts (camera-only env copy, as in the ranch shots)\n', LIGHT, "before"),
    ('FR = list(range(1, NF + 1)); H.solve(FR)', HAND, "before"),
    ('log("c4 face strokes", S1, S2)\n', COW, "after"),
    _N[0], _N[1], (_N[2][0], _N[2][1] + RING, _N[2][2]),
]
