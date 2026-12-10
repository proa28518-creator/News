"""S2 corral continuation, exec'd inside anim_r4_ranch.py (via anim_r4_s2c.py) right after s1b_c_stage.py.
Ranch frame f = NF_B + s (s = S2 frame). Everything here only ADDS keys after 1b's last frame (f107) or wraps 1b functions
for f > 107, so 1b's own frames are untouched (except the spline tangents into f107 of the channels that get new keys)."""
import s2lib as L2
def RF(s): return NF_B + s
S2LOG = []
def slog(*x): log("[s2c]", *x); S2LOG.append(" ".join(str(v) for v in x))
CHK["s2c"] = {}

# ---------------------------------------------------------------- the hat: 1b's own launch (HAT0, HAT_VZ, drift) carried on to the landing
DZ_LAND = float(arg("--s2dz", "0.12"))   # 1b f96 head (squash 1.12 + hop 0.12) -> the seated head at the land
T_LAND = (HAT_VZ + math.sqrt(HAT_VZ * HAT_VZ + 4 * 4.9 * DZ_LAND)) / 9.8
F_LAND_RAW = 96 + 24.0 * T_LAND
FL = int(round(F_LAND_RAW)); S_LAND = FL - NF_B
if not 18 <= S_LAND <= 26: CHK["notes"].append("S2 hat land at S2 f%d outside f18-26 (vz %.2f)" % (S_LAND, HAT_VZ))
SCOOT = -X96 * 0.4 * (FL - 96) / 24.0          # where the drift has carried the hat by the land: H scoots under it
SCOOT.z = 0.0
slog("hat vz %.2f m/s, lands ranch f%.1f = S2 f%d, scoot %.2f m (%s)" % (HAT_VZ, F_LAND_RAW, S_LAND, SCOOT.length, tuple(round(v, 2) for v in SCOOT)))
CHK["s2c"]["hat"] = dict(vz=HAT_VZ, land_s2=S_LAND, scoot_m=round(SCOOT.length, 3))

# ---------------------------------------------------------------- H: look up, squint, scoot (2 grips), arms up, the land, brim push + grin
def _sm(x): x = max(0.0, min(1.0, x)); return x * x * x * (x * (6 * x - 15) + 10)
S_A, S_B, S_C = 12.0, 14.5, 17.0          # scoot move 1 s12-14.5 (55 %), move 2 s14.5-17 (45 %)
def scoot_w(f):
    s = f - NF_B; return 0.55 * _sm((s - S_A) / (S_B - S_A)) + 0.45 * _sm((s - S_B) / (S_C - S_B))
def step_w(f, s0, s1, a, b):   # a foot / hand: from weight a to b over s0..s1 (a quick lifted step)
    s = f - NF_B; return a + (b - a) * _sm((s - s0) / (s1 - s0))
_R0 = H.root_fn
H.root_fn = lambda f, _R0=_R0: Vector(_R0(f)) + SCOOT * scoot_w(f)
_PL, _PR, _GL, _GR = H.plant["L"], H.plant["R"], H.grab["L"], H.grab["R"]
def _foot(fn, s_steps):
    def g(f):
        w = 0.0; arc = 0.0
        for (s0, s1, a_, b_) in s_steps:
            if f - NF_B >= s0: w = step_w(f, s0, s1, a_, b_)
            if s0 <= f - NF_B <= s1: arc = 0.045 * math.sin(math.pi * (f - NF_B - s0) / (s1 - s0))
        return Vector(fn(f)) + SCOOT * w + Vector((0, 0, arc))
    return g
H.plant["L"] = _foot(_PL, [(12.5, 14.0, 0.0, 0.55), (15.0, 16.5, 0.55, 1.0)])
H.plant["R"] = _foot(_PR, [(13.5, 15.0, 0.0, 0.55), (16.0, 17.5, 0.55, 1.0)])
# hands: grip 1 at s12 (stay put while the body slides), re-grip ahead at s14.5, the body catches up; arms up s17
def _hand(fn, s_steps):
    def g(f):
        w = 0.0
        for (s0, s1, a_, b_) in s_steps:
            if f - NF_B >= s0: w = step_w(f, s0, s1, a_, b_)
        return Vector(fn(f)) + SCOOT * w
    return g
H.grab["L"] = _hand(_GL, [(13.8, 14.8, 0.0, 1.0)])
H.grab["R"] = _hand(_GR, [(14.0, 15.0, 0.0, 1.0)])
k = H.key
# s1-7: the wipe carries on, the grimace eases, he freezes mid-wipe and looks UP
k(RF(1), aLx=-1.1, aLy=4.4, tilt=-3, squash=1.0)
k(RF(2), aLx=0.0, aLy=4.7, eo=0.5, ew=0.5)
k(RF(3), aLx=1.1, aLy=4.45)
k(RF(5), aLx=0.35, aLy=3.7, eo=0.85, ew=0.4, mo_smile=-0.35, mo_open=0.35, brow=0.2, tilt=-5, sweat=1)
k(RF(7), aLx=0.3, aLy=4.4, tilt=4, hdy=0.0, look=0.0, eo=0.9, ew=0.5)
k(RF(8), tilt=16, hdy=0.06, brow_lift=0.16, eo=1.0, ew=0.9, mo_open=0.32, mo_smile=-0.05, mo_asym=0.3, sweat=0, aLx=0.3, aLy=4.9)
# s8-12: anticipation - squints up, the L hand shading his eyes
k(RF(10), aLx=0.32, aLy=5.25, fL=1, eo=0.32, ew=0.15, brow=0.28, brow_lift=0.0, tilt=19, mo_open=0.12, mo_asym=0.6, squash=1.02)
k(RF(12), aLx=0.3, aLy=5.3, tilt=21, eo=0.28, squash=1.0, gL=0)
# s12-17: the scoot - both hands on the top rail, two pulls frame-left under the hat
k(RF(13), gL=1, gR=1, eo=0.75, ew=0.6, tilt=15, lean=-5, mo_open=0.4, mo_smile=0.0)
k(RF(15), lean=-2, tilt=17, squash=1.03)
k(RF(16), lean=-6, tilt=15, squash=0.99)
# s17: arms UP to catch - stretch, eyes wide
k(RF(17), gL=0.0, gR=0.0, fL=1, fR=1, eR=1, eL=1, aLx=-1.7, aLy=5.8, aRx=1.7, aRy=5.9, squash=1.06, lean=0, tilt=18, hdy=0.05,
  eo=1.0, ew=0.95, mo_open=0.55, mo_smile=0.15, mo_wide=0.9, brow=0.3)
k(RF(19), aLx=-1.45, aLy=6.0, aRx=1.55, aRy=5.85, squash=1.05, tilt=20)
k(S_LAND + NF_B - 1, aLx=-1.6, aLy=5.7, aRx=1.4, aRy=5.95, squash=1.04, hat_lift=-0.5, hat_tilt=-4)
# THE LAND: jammed down over his eyes, squash 0.92 two frames, back to 1.0 by +4
k(FL, squash=0.92, hop=-0.03, eo=0.0, ew=0.0, mo_open=0.62, mo_smile=-0.15, mo_teeth=0.6, aLx=-1.25, aLy=4.7, aRx=1.2, aRy=4.6, tilt=6, hdy=-0.02)
k(FL + 2, squash=0.93, hop=-0.02, hat_lift=-0.5)
k(FL + 4, squash=1.0, hop=0.0, aLx=-0.85, aLy=2.6, gL=0, fL=1, eL=1, aRx=0.4, aRy=4.6, fR=1, mo_open=0.3)
# s22-31: one finger pushes the brim up - the sheepish grin at c4 (frame-left)
k(FL + 6, aRx=0.22, aRy=5.15, hat_lift=-0.45, eo=0.0)
k(FL + 9, aRx=0.18, aRy=5.45, hat_lift=-0.1, hat_tilt=7, eo=0.75, ew=0.25, look=-0.55, mo_open=0.12, mo_smile=0.95, mo_teeth=0.9, mo_wide=1.15, mo_asym=0.55, brow=-0.05, brow_lift=0.1, tilt=-8)
k(FL + 12, aRx=0.7, aRy=4.4, tilt=-10)
k(FL + 15, gR=1, eR=-1, fR=0, aRx=1.4, aRy=4.4, aLx=-0.85, aLy=2.35, tilt=-7, squash=1.02, mo_smile=1.0)
for i, f in enumerate(range(FL + 18, NF + 1, 5)):   # breathing grin, never held > 6 frames
    k(f, squash=1.02 if i % 2 else 0.99, tilt=-7 + (3 if i % 2 else -2), look=-0.5 + (0.1 if i % 2 else 0.0), mo_open=0.15 if i % 2 else 0.1)
k(NF, squash=1.0)
slog("H keyed (scoot, grips, arms up s17, land s%d, brim push s%d-%d)" % (S_LAND, S_LAND + 6, S_LAND + 9))

# ---------------------------------------------------------------- c4: walks alongside (keeps its head clear of H's), the hat hop + silent moo
T4f = C4["top"]
def _t4_at(f): sc.frame_set(f); return T4f.location.copy()
L4_END = _t4_at(NF_B)
for s in range(1, NF - NF_B + 1):
    f = RF(s); P_ = L4_END + SCOOT * scoot_w(f - 1); P_.z = gz(P_.x, P_.y)
    if S_LAND - 2 <= s <= S_LAND + 4:   # the happy hop: crouch -2 cm, up 6 cm, land
        P_.z += {-2: -0.012, -1: -0.02, 0: 0.03, 1: 0.06, 2: 0.045, 3: 0.012, 4: 0.0}[s - S_LAND]
    T4f.location = P_; T4f.keyframe_insert("location", frame=f)
wk = R4.cow_act("Walk")
if wk:
    ad4 = C4["arm"].animation_data; tr = ad4.nla_tracks.new(); st = tr.strips.new("s2walk", RF(10), wk); st.repeat = 3.0; st.use_animated_influence = True
    for s, w in ((10, 0.0), (12, 0.0), (13, 0.45), (16.5, 0.45), (18, 0.0), (30, 0.0)): st.influence = w; st.keyframe_insert("influence", frame=RF(s))
p0_, n0_ = C4["p0"], C4["n0"]
for s, dp, dn, yw, rl in ((2, 0.06, 0.02, 0.0, 0.02), (6, 0.04, 0.0, 0.0, -0.02), (10, 0.12, 0.06, 0.03, 0.0), (14, 0.16, 0.08, 0.05, 0.03),   # eyes up after the hat
                          (18, 0.05, -0.02, 0.04, -0.02), (S_LAND, 0.14, 0.05, 0.0, 0.05), (S_LAND + 3, 0.08, 0.02, -0.04, -0.03),
                          (S_LAND + 7, 0.02, -0.03, -0.08, 0.04), (S_LAND + 11, 0.03, -0.02, -0.06, -0.03), (S_LAND + 15, 0.01, -0.04, -0.07, 0.03), (NF - NF_B, 0.03, -0.02, -0.05, -0.02)):
    kc(C4, RF(s), p=p0_ + dp, n=n0_ + dn, yaw=yw, roll=rl)
mouth_open(C4, FL, FL + 7, 1.35, 0.08)
slog("c4 walks alongside, hop s%d, silent moo s%d-%d" % (S_LAND, S_LAND, S_LAND + 7))

# ---------------------------------------------------------------- the herd carries on its 1b acts (strokes need fa >= previous fb + 3)
added = []
for c, fas, path_fn, bv in ((C1, (114, 128, 140), lambda fa: [CAPn + T1 * 0.02, CAPc, CAPs - T1 * 0.02], BV_POSTS),
                            (C2, (110, 124, 137), lambda fa: reach_path(C2, fa, BV_BARROW), BV_BARROW),
                            (C5, (112, 125, 138), lambda fa: reach_path(C5, fa, BV_PILE), BV_PILE)):
    for fa in fas:
        if fa + 6 > NF: continue
        try: stroke(c, fa, fa + 6, path_fn(fa), bv, snap=0.06); added.append((c["name"], fa))
        except Exception as e: CHK["notes"].append("s2c stroke %s f%d failed: %s" % (c["name"], fa, e)); break
for c, base in ((C1, C1["p0"]), (C2, C2["p0"])):
    try: alive(c, NF_B + 1, NF, base, 0.02, 12, 1)
    except Exception: pass
slog("herd strokes after f107:", added)

# ---------------------------------------------------------------- the night wisps: the time-lapse rush from S2 f14 (x1 -> x30 by f26, held)
for o in CLOUDS:
    fc = o.animation_data.action if o.animation_data else None
    sc.frame_set(NF_B); p_prev = o.location.copy(); sc.frame_set(NF_B + 1); d1 = o.location - p_prev
    P_ = p_prev.copy()
    for f in range(NF_B + 1, NF + 1):
        s = f - NF_B; r = 1.0 + 29.0 * _sm((s - 14) / 12.0)
        P_ = P_ + d1 * r; o.location = P_; o.keyframe_insert("location", frame=f)
slog("wisps re-keyed with the time-lapse rush (x30 by S2 f26)")

# ---------------------------------------------------------------- DOF: the look-at, f/4 -> f/8 as the crane rises; off inside the cloud bank
_dof_b = dof_at
def dof_at(f):
    if f <= NF_B: return _dof_b(f)
    s = f - NF_B; l_, a_, n_ = PATH.at(f); fb, sb = _dof_b(NF_B); u = _sm(s / 22.0)
    return fb.lerp(a_, _sm(s / 10.0)), sb + (8.0 - sb) * u
def dof_on(f): return not (33 <= f - NF_B <= 38 + 4)

# ---------------------------------------------------------------- the hat override for the continuation
_hat_b = hat_override
HAT_SPIN = dict(a_pose=None)
S_DEC = 10.0                     # the spin (30 deg/frame since f96) slows from S2 f10 into the land
def _spin_angle(ff):
    fd = NF_B + S_DEC
    if ff <= fd: return HAT_A0 + 30.0 * (ff - 96)
    L_ = FL - fd; u = min(1.0, (ff - fd) / L_)
    base = HAT_A0 + 30.0 * (fd - 96) + 30.0 * L_ * (u - 0.5 * u * u)
    return base + HAT_SPIN.get("delta", 0.0) * _sm(u)
def hat_override(f, sub=0.0):
    ff = f + sub
    if HAT is None or ff < 96: return
    if ff <= NF_B: return _hat_b(f, sub)
    if ff >= FL: return                       # on his head: the toon pose owns it (jammed hat_lift, the brim push)
    posed_loc = HAT.location.copy(); posed_q = HAT.rotation_quaternion.copy() if HAT.rotation_mode == "QUATERNION" else None
    t = (ff - 96) / 24.0; P_ = hat_pos(t, HAT_VZ)
    w = _sm((ff - (FL - 3)) / 3.0)
    HAT.location = P_.lerp(posed_loc, w)
    HAT.rotation_mode = "QUATERNION"
    qs = cam.matrix_world.to_quaternion() @ Quaternion((0, 0, 1), math.radians(-_spin_angle(ff)))
    HAT.rotation_quaternion = qs.slerp(posed_q, w) if posed_q is not None else qs
    fl_ = 1.0 + 0.14 * math.sin((ff - 96) * 1.9) * (1.0 - _sm((ff - NF_B - S_DEC) / (FL - NF_B - S_DEC)))
    HAT.scale = Vector((H.u * fl_, H.u, 1)).lerp(HAT.scale, w) if w > 0 else Vector((H.u * fl_, H.u, 1))
def hat_calibrate():
    """after the toons are solved: the posed hat angle at the land, so the slowing spin ends exactly on it (always forward)"""
    sc.frame_set(FL); h_pose(FL); bpy.context.view_layer.update()
    q = HAT.rotation_quaternion if HAT.rotation_mode == "QUATERNION" else HAT.rotation_euler.to_quaternion()
    a_pose = -math.degrees((cam.matrix_world.to_quaternion().inverted() @ q).to_euler().z)
    HAT_SPIN["delta"] = (a_pose - _spin_angle(FL)) % 360.0; HAT_SPIN["a_pose"] = a_pose
    slog("hat spin lands on the posed angle %.1f (extra %.1f deg over the slow-down)" % (a_pose, HAT_SPIN["delta"]))
log("s2c inject done")
