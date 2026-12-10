"""Clip A r6 v5 (2026-12-03): lick targets around his FINAL face position (measured from the clipA3 bake: dozer_face at (-6.02, 2.17, 1.16)), because at inject time the face card still sits where the old camera put it.
Clip A r6 v4 (2026-12-03): as clipA3 but the lick targets are world-space points on his face (clipA3 aimed through the face card axes, which turn with the camera -> licks 4-8 aimed off his face).
Clip A r6 v3 (2026-12-02, 350 frames: the cow keeps licking the dozer up to the hard cut to town at 14.58 s; the corral scoot/hat beat is cut).
Based on clipA2_bake.py. Clip A r6 (2026-12-02, user review of full_r5_v3): ONE continuous 1a shot, 0-13.46 s (323 frames). No dissolve to a night layer.
User: "instead of fading into the next shot ... have the cows actually in real time shrink the salt piles ... you just see the sky,
the sun go down, moon come up, and just have a cowhand in that spot already ... then just have the cow keep licking the cowhand.
Don't have him crawl back and put his hat on."
 - the r5 fence acting (acting_1a.py) as approved
 - camera: the clip A crane to the locked aerial (f234), HOLD through the time-lapse (render-time extra: mounds shrink, sun sets,
   moon rises, clouds race), then push down on "Even the cowhands" (f281-302) to the dozing cowhand, slow drift to f323
 - the dozing cowhand (hand3's look, the night shot's man) stands in the open pen at (-6.0, 1.95) from frame 1 - he is in the
   aerial the whole time-lapse, nothing pops in. Cow c4 walks over during the lapse and licks his face again and again; he
   sleeps on with a dopey smile (one groggy eye half-opens), never knocked over.
 - the salt grains are saved for the render (the bake left one frame's grains frozen in the scene: "particles there already")"""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
INJECT = []
_g = {}; exec(open(os.path.join(_D, "acting_1a.py"), encoding="utf-8").read(), _g); INJECT += _g["INJECT"]

INJECT += [
    # ---- camera: crane to the aerial, hold, push to the dozer
    ('cam.data.lens = 28.0; cam.data.dof.aperture_fstop = 2.8\n', '''import camlib as _CLA
_HXd, _HYd = -6.0, 1.95
_gzd = gz(_HXd, _HYd)
_A_LOC, _A_AT = (0.5, -17.0, 14.0), (-0.5, 9.0, 5.5)
_PATHA = _CLA.EaseTurn([(171, (-3.37, -0.60, 1.98), (-1.72, -3.38, 1.90), 25.3), (200, (-1.60, 1.45, 1.62), (-1.15, 4.45, 1.30), 35.0),
                        (204, (-1.58, 1.38, 1.63), (-1.15, 4.45, 1.32), 34.5), (234, _A_LOC, _A_AT, 22.0), (281, _A_LOC, _A_AT, 22.0),
                        (302, (_HXd + 0.40, -1.30, 1.45 + _gzd), (_HXd + 0.38, _HYd, 1.00 + _gzd), 27.0),
                        (323, (_HXd - 0.05, -1.35, 1.43 + _gzd), (_HXd - 0.07, _HYd, 0.80 + _gzd), 27.5),
                        (350, (_HXd - 0.30, -1.38, 1.41 + _gzd), (_HXd - 0.10, _HYd, 0.78 + _gzd), 28.0)])
_CF0 = cam_full
def cam_full(f, _c=_CF0):   # clip A r6: the new camera from f172
    return _PATHA.at(f) if f >= 172 else _c(f)
''', "before"),
    # ---- the grains, saved for the render (rebuilt per frame there)
    ('GZ0 = PC.z\n', '''np.savez(os.path.join(HERE, "dbg", "clipA5_grains.npz"), PC=np.array([PC.x, PC.y, PC.z]), RP=RP, HP=HP, PS=np.array(PS), FPS=FPS,
         **{k: v for k, v in GA.items()})
print("clipA3: grains saved %d" % len(GA["te"]), flush=True)
''', "after"),
    # ---- the dozer and the licking cow
    ('TOONS = [he, h1, h2, h3]\n', '''# ================= clip A r6: the dozing cowhand + c4 =================
from mathutils import Quaternion as _Qd
HX0 = Vector((_HXd, _HYd, 0.0)); HX0.z = gz(HX0.x, HX0.y); HXx, HYy = HX0.x, HX0.y
hd = TR.Toon("dozer", "hand3", 1.82, key, cam, seed=37, root=lambda f: HX0.copy())
hd.plant["L"] = lambda f: Vector((HXx - 0.07, HYy, gz(HXx - 0.07, HYy)))
hd.plant["R"] = lambda f: Vector((HXx + 0.09, HYy, gz(HXx + 0.09, HYy)))
kd = hd.key
SLEEP = dict(eo=0.0, ew=0.0, arc=0.0, look=0.0, brow=0.05, brow_lift=0.0, mo_open=0.25, mo_smile=0.1, mo_wide=0.85, mo_asym=0.3, mo_teeth=0.0)
kd(1, dir=1, turn=1.0, pL=1, pR=1, kL=0.0, kR=0.0, lean=-5, tilt=-12, hdy=-0.05, hat_lift=-0.22, hat_tilt=16,
   aLx=0.55, aLy=2.55, aRx=0.72, aRy=2.7, fL=0, fR=1, eL=1, eR=1, gL=0, gR=0, **SLEEP)
for i_, f_ in enumerate(range(1, 296, 13)): kd(f_, squash=1.03 if i_ % 2 else 0.98, mo_open=0.38 if i_ % 2 else 0.14)   # snore breath
for f_ in range(14, 280, 32): kd(f_, tilt=-12, hdy=-0.05); kd(f_ + 5, tilt=-19, hdy=-0.12); kd(f_ + 9, tilt=-9, hdy=-0.02); kd(f_ + 13, tilt=-12, hdy=-0.05)   # nods off, jerks up
F_L1 = 296   # first lick lands
kd(F_L1 - 2, tilt=-10, mo_smile=0.1)
kd(F_L1 + 3, tilt=-4, lean=-2, mo_smile=0.75, mo_open=0.12, mo_wide=1.05)          # dopey sleep smile as the tongue goes up his cheek
kd(F_L1 + 7, tilt=-7, lean=-6, squash=1.02)
kd(F_L1 + 10, tilt=-2, lean=-1, mo_smile=0.9, mo_open=0.2, mo_wide=1.1, squash=0.99)   # lick 2 - he leans into it, grinning
kd(F_L1 + 14, tilt=-8, lean=-7, squash=1.03)
kd(F_L1 + 16, eo=0.35, ew=0.0, mo_smile=0.7)                                           # one groggy eye half-opens...
kd(F_L1 + 20, eo=0.0, tilt=-3, lean=-2, mo_smile=1.0, mo_open=0.3, mo_wide=1.15)       # ...and shuts again, beaming: lick 3
kd(F_L1 + 24, tilt=-9, lean=-6, squash=1.02)
kd(323, tilt=-4, lean=-3, mo_smile=0.95, mo_open=0.22, squash=0.99)                     # lick 4
kd(327, tilt=-9, lean=-7, squash=1.03)
kd(331, eo=0.0, tilt=-2, lean=-1, mo_smile=1.0, mo_open=0.35, mo_wide=1.2, squash=0.98)   # lick 5: giggles in his sleep
kd(334, tilt=-8, lean=-6, squash=1.03, mo_open=0.15)
kd(337, eo=0.25, tilt=-3, lean=-2, mo_smile=0.85)                                         # eye cracks again...
kd(340, eo=0.0, tilt=-9, lean=-8, squash=1.04, mo_smile=1.0, mo_open=0.3)                 # ...shuts, lick 6 pushes his head over
kd(345, tilt=-3, lean=-2, mo_smile=0.95, mo_open=0.4, mo_wide=1.2, squash=0.98)          # lick 7
kd(350, tilt=-7, lean=-5, squash=1.02, mo_smile=1.0, mo_open=0.25)
hd.solve(FR)
def face_pt(f, s, side=0.12, out=0.04):   # a point ON his face at frame f: s 0 = chin .. 1 = forehead, side + = screen right (toward the cow)
    sc.frame_set(int(f)); hd.pose(int(f)); bpy.context.view_layer.update()
    lc = (hd.hc - hd.neck) + Vector((side, -0.78 + 1.45 * s))
    P = hd.o_face.matrix_world @ Vector((lc.x, lc.y, 0.0))
    return P + (cam.matrix_world.translation - P).normalized() * out
def _mouth_w(c4_, f=None):
    if f is not None: sc.frame_set(int(f))
    bpy.context.view_layer.update(); return c4_["piv"].matrix_world.translation.copy()
H4 = math.radians(233.0); _DIR4 = Vector((math.cos(H4), math.sin(H4), 0.0))   # it faces down its walk (from the north-east)
_arm4 = TC.make_cow(seed=403, at=Vector((HXx + 1.6, HYy, gz(HXx + 1.6, HYy))), yaw=H4, action="Idle", frame=1, skinny=1.0, tongue=1.0, lick=True)
_ad4 = _arm4.animation_data; _ac4 = _ad4.action if _ad4 else None
if _ac4:
    _ad4.action = None
    for _t4 in list(_ad4.nla_tracks): _ad4.nla_tracks.remove(_t4)
    _tr4 = _ad4.nla_tracks.new(); _st4 = _tr4.strips.new("p", 1, _ac4); _st4.repeat = 60; _st4.frame_start = 1 - 7
bpy.context.view_layer.update()
c4 = dict(arm=_arm4, seed=403, piv=R4.tongue_rig2(_arm4, 403), tg=bpy.data.objects.get("cow403_tongue"), top=R4.top_of(_arm4), heading=233.0)
c4["yaw0"] = c4["top"].rotation_euler.z
ctl4 = R4.head_ctl(_arm4, 403)
C4Z = 1.36
_best = None
for p_ in [i * 0.04 for i in range(0, 16)]:
    ctl4.location.x = p_; m_ = _mouth_w(c4, 300); e_ = abs((m_.z - gz(m_.x, m_.y)) - C4Z)
    if _best is None or e_ < _best[0]: _best = (e_, p_)
P_UP = _best[1]; ctl4.location.x = P_UP
_Pf = face_pt(300, 0.35, 0.3, 0.0); _q, _X, _Y, _Z = hd.frame_axes(300); _Xh = Vector((_X.x, _X.y, 0)).normalized()
MT = _Pf + _Xh * 0.16
for _ in range(3):
    m_ = _mouth_w(c4, 300); c4["top"].location += Vector((MT.x - m_.x, MT.y - m_.y, 0)); c4["top"].location.z = gz(c4["top"].location.x, c4["top"].location.y)
END4 = c4["top"].location.copy()
ctl4.location.x = 0.0
# it walks in from the north-east during the time-lapse (one straight walk; out of the 1a frames before the crane)
START4 = END4 - _DIR4 * 2.5; START4.z = gz(START4.x, START4.y)
c4["top"].location = START4.copy()
_vW, _cy = R4.cow_speed(_arm4, "Walk")
F_GO4, F_ARR4 = 246, 288
_W4 = [(START4.x, START4.y), (END4.x, END4.y)]; _D4 = (END4 - START4).length
_f4 = R4.cow_run(_arm4, _W4, F_GO4, gz, H4, act="Walk", end_act="Idle", base_act="Idle", accel=10, decel=12, NF=NE + 4,
                 speed_mul=_D4 / max(1e-4, _vW * (F_ARR4 - F_GO4 - 8)))
print("clipA2: c4 walk %.2f m f%d-%.1f, end %s" % (_D4, F_GO4, _f4, tuple(round(v, 2) for v in END4)), flush=True)
def _mz_err(p_):
    ctl4.location.x = p_; return sum(abs((_mouth_w(c4, f_).z - gz(HXx, HYy)) - C4Z) for f_ in (296, 303, 310, 317, 324, 331, 338, 345)) / 4
_best = min((_mz_err(i * 0.03), i * 0.03) for i in range(-10, 21)); P_UP = _best[1]; ctl4.location.x = 0.0
def kh(f, p, yaw=0.0, roll=0.0):
    ctl4.location = (p, roll, yaw); ctl4.keyframe_insert("location", frame=f)
kh(1, 0.05); kh(60, 0.12, 0.05); kh(120, 0.03, -0.04); kh(200, 0.08, 0.03); kh(F_GO4 - 2, 0.06, 0.0)
kh(F_GO4 + 8, 0.0); kh(286, P_UP * 0.5, 0.0, 0.02); kh(F_L1 - 3, P_UP, 0.0, 0.03)
_LK = [(F_L1 + 7 * k_, F_L1 + 7 * k_ + 5) for k_ in range(8)]   # 8 licks, f296-350
for i_, (a_, b_) in enumerate(_LK):   # every lick rides up his face; the head bobs with it
    kh(a_, P_UP - 0.03, 0.03 * (-1) ** i_, -0.04); kh(b_, P_UP + 0.07, -0.02 * (-1) ** i_, 0.06)
kh(NE, P_UP, 0.0, 0.02)
for fc_ in (ctl4.animation_data.action.fcurves if ctl4.animation_data and ctl4.animation_data.action and hasattr(ctl4.animation_data.action, "fcurves") else []):
    for kp in fc_.keyframe_points: kp.interpolation = "BEZIER"
def face_w(f, s, side):   # world-space point on his face: s 0 chin .. 1 brow, side + = toward the cow (east)
    sc.frame_set(int(f)); hd.pose(int(f)); bpy.context.view_layer.update()
    C = Vector((-6.02, 2.17, 1.16))   # measured final face centre (shot_clipA3_v1, f290-350, +-3 cm)
    return C + Vector((0.05 + 0.20 * side, -0.03, -0.13 + 0.27 * s))   # 3 cm in front of the card (camera looks north)
def _face_t(fa, fb, s0, s1, side0, side1):
    def tf(f):
        u = min(1.0, max(0.0, (f - fa) / max(1, fb - fa))); u = u * u * (3 - 2 * u)
        return face_w(f, s0 + (s1 - s0) * u, side0 + (side1 - side0) * u)
    return tf
_tip4 = R4.tongue_tip_rest(c4["piv"], c4["tg"])
_m4 = bpy.data.objects.get(c4["piv"].name.replace("_tpiv", "_mouth"))
for o_ in [c4["tg"]] + ([_m4] if _m4 else []) + list(c4["tg"].children):
    for f_ in (1, F_L1 - 3): o_.hide_render = True; o_.keyframe_insert("hide_render", frame=f_)
    o_.hide_render = False; o_.keyframe_insert("hide_render", frame=F_L1 - 2)
for i_, (a_, b_) in enumerate(_LK):
    _sl = R4.aim_stroke(c4["piv"], c4["tg"], a_, min(b_, NE), _face_t(a_, min(b_, NE), 0.08 + 0.04 * (i_ % 2), 0.6 + 0.3 * (i_ % 2), 0.3, 0.1), tip=_tip4)
    print("clipA5: lick", i_, _sl, flush=True)
TOONS = [he, h1, h2, h3, hd]
''', "replace"),
]
