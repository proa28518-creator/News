# S2a tail (exec'd inside anim_r4_s1b3.py's globals by anim_r4_s2a.py, in place of 1b's checks + render):
# the hat carried from the ground to his head, the night wisps racing (time-lapse), the cloud bank, checks, render.
import json
from mathutils import Quaternion as _Q
def s_of(f): return f - NB
# ---------------------------------------------------------------- 1. the hat: lies where 1b left it -> carried -> slapped on
S2HAT["PL"] = PL.copy()
_g9 = NB + 9 - F_HL; TH9 = 2 * math.pi + math.radians(7.0) * math.exp(-_g9 / 3.0) * math.cos(_g9 * 1.4)
def _rig_hat(f):   # the rig's hat placement this frame (valid right after H.pose(f), before hat_fix): location, in-plane angle
    q_, X_, Y_, Z_ = H.frame_axes(int(round(f)))
    d_ = q_.inverted() @ H.o_hat.rotation_quaternion; A_ = 2 * math.atan2(d_.z, d_.w)
    A_ = (A_ + math.pi) % (2 * math.pi) - math.pi
    return H.o_hat.matrix_world.translation.copy(), A_, q_, Z_
def S2_hat_carry(f):
    """s9-13: (location, quaternion) of the carried hat - lifted off the ground in an arc over his head, one spin, slapped down
    onto the rig's hat spot (it arrives exactly there at s13, where the rig takes over)"""
    s = s_of(f); Hr, Ar, q_, Z_ = _rig_hat(f); Xh = Vector(((q_ @ Vector((1, 0, 0))).x, (q_ @ Vector((1, 0, 0))).y, 0)).normalized()
    Ptop = Hr + Vector((0, 0, 0.75)) - Xh * 0.25                         # Bezier control: over his head
    t = min(1.0, max(0.0, (s - 9) / 4.0)); t = t * t * (1.6 - 0.6 * t)  # from rest, accelerating into the slap
    P = PL * (1 - t) ** 2 + Ptop * (2 * t * (1 - t)) + Hr * (t * t)
    w = min(1.0, max(0.0, (s - 9) / 4.0)); w = w * w * w * (w * (w * 6 - 15) + 10)
    A = TH9 + ((Ar - TH9 + math.pi) % (2 * math.pi) - math.pi) * w       # v2: the short way round (the full spin jerked his hand, 1.08 m/f2)
    return P, _Q(Z_, A) @ q_
def _hold(f):   # from the hat's pivot to its brim's right end (where his left hand holds it), with the carried rotation
    P, Qc = S2_hat_carry(f); return Qc @ Vector((hat_local(0.92, S2HAT_CROWN[3]).x * H.u, hat_local(0.92, S2HAT_CROWN[3]).y * H.u, 0.0))
S2HAT["hold"] = _hold
sc.frame_set(NB + 9); bpy.context.view_layer.update()   # the frame axes are the camera's: no pose needed
_q9, _X9, _, _Z9 = H.frame_axes(NB + 9)
S2HAT["handle0"] = PL + (_Q(_Z9, TH9) @ _q9) @ Vector((hat_local(0.92, S2HAT_CROWN[3]).x * H.u, hat_local(0.92, S2HAT_CROWN[3]).y * H.u, 0.0))
_hat_fix_b = hat_fix
def hat_fix(f):
    s = s_of(f)
    if s < 9: _hat_fix_b(f); return
    if s >= 13 or HAT is None: return                                    # on his head: the rig carries it
    P, Qc = S2_hat_carry(f); HAT.location = P; HAT.rotation_mode = "QUATERNION"; HAT.rotation_quaternion = Qc
log("S2 hat: on the ground at %s, picked up s9, slapped on s13" % (tuple(round(v, 2) for v in PL),))

# ---------------------------------------------------------------- 2. night wisps (camera rays only) racing across from s14
WISPS = []
_wr = [("cloudsoft3_A.png", -55.0, 68.0, 15.0, 26.0), ("cloudsoft4_B.png", -78.0, 82.0, 21.0, 32.0), ("cloudsoft2_C.png", -100.0, 74.0, 11.0, 20.0),
       ("cloudsoft3_D.png", -66.0, 95.0, 26.0, 30.0), ("cloudsoft2_A.png", -120.0, 88.0, 17.0, 24.0)]
for i_, (png_, x0_, y_, z_, w_) in enumerate(_wr):
    fp_ = os.path.join(ROOT, "sprites", png_)
    if not os.path.exists(fp_): continue
    im_ = bpy.data.images.load(fp_, check_existing=True); iw_, ih_ = im_.size
    o_ = bpy.data.objects.new("s2_wisp%d" % i_, L2.plane_mesh("s2_wisp%d" % i_, w_, w_ * ih_ / max(1, iw_))); o_.data.materials.append(L2.emit_sprite_mat("s2_wispm%d" % i_, im_))
    sc.collection.objects.link(o_); L2.cam_only(o_); o_.rotation_mode = "QUATERNION"; WISPS.append((o_, HXx + x0_, y_, z_))
def wisp_dx(s):   # metres travelled: nothing before s14, then a time-lapse rush (speed ramps to ~5.5 m/frame by s32)
    if s <= 14: return 0.0
    v_max = 5.5; t_ = min(s, 32.0) - 14.0; d_ = v_max * t_ ** 3 / (3 * 18.0 ** 2) if t_ < 18 else v_max * 18.0 / 3
    if s > 32: d_ += v_max * (s - 32.0)
    return d_
def wisps_update(f):
    s = s_of(f); k_ = 2.0 ** (-sc.view_settings.exposure); q_ = cam.matrix_world.to_quaternion()
    for o_, x_, y_, z_ in WISPS:
        o_.location = Vector((x_ + wisp_dx(s), y_, z_)); o_.rotation_quaternion = q_
        o_.hide_render = s < 0
        L2.set_sprite(o_.data.materials[0], 0.75, 0.30 * k_, L2.CB_BLUE)
CB = L2.CloudBank(cam, ROOT)
def dof_s(f):
    s = s_of(f); l_, a_, n_ = PATH.at(f); d_ = max(0.3, (a_ - l_).length)
    if s >= 33: return False, 8.0, d_
    if s <= 14: return True, 4.0, d_
    u = min(1.0, (s - 14) / 16.0); return True, 4.0 + 7.0 * u * u * (3 - 2 * u), d_
def pose_s2(f_, sub=0.0):
    if SKYROT: SKYROT(f_ + sub)
    H.pose(f_, FACEPNG.get((H.name, f_)) if "FACEPNG" in globals() else None, sub)
    bpy.context.view_layer.update(); hat_fix(f_ + sub)
    wisps_update(f_ + sub); CB.update(s_of(f_) + sub)

# ---------------------------------------------------------------- 3. checks (S2 frames only; 1b's own were passed in v5)
SF_ALL = list(range(NB, NT + 1))
rows = L2.cam_rows(PATH.at, NB, NT)
pk_ = max(rows, key=lambda r: r["rot_fws"]); still_ = [r["f"] - NB for r in rows if r["trans_ms"] < 0.05 and r["rot_fws"] < 0.02]
v_a = PATH.at(NB)[0] - PATH.at(NB - 1)[0]; v_b = PATH.at(NB + 1)[0] - PATH.at(NB)[0]
log("CHK S2 camera: peak rotation %.2f fw/s at s%d, top of frame max %.1f deg, min z %.2f, near-still frames %s, seam velocity jump %.4f m/f (%.4f -> %.4f)"
    % (pk_["rot_fws"], pk_["f"] - NB, max(r["top_el"] for r in rows), min(r["z"] for r in rows), still_, (v_b - v_a).length, v_a.length, v_b.length))
for s_ in (0, 7, 14, 20, 27, 33, 38):
    l_, a_, n_ = PATH.at(NB + s_); r_ = rows[s_]; log("   cam s%d at %s look %s lens %.1f pitch %.1f" % (s_, tuple(round(v, 2) for v in l_), tuple(round(v, 2) for v in a_), n_, r_["pitch"]))
# c4 vs his drawn parts (legs, feet, hands, body, head, hat), the camera vs everything, the hat above ground
def h_pts():
    P = []
    for nm_ in ("legL_fill", "legR_fill", "armL_fill", "armR_fill"):
        o_ = H.limbs.get(nm_)
        if o_ is None or o_.hide_render: continue
        bp_ = o_.data.splines[0].bezier_points; W_ = [o_.matrix_world @ b.co for b in bp_]
        for i_ in range(len(W_) - 1):
            for t_ in (0.0, 0.25, 0.5, 0.75): P.append((W_[i_].lerp(W_[i_ + 1], t_), 0.06))
        P.append((W_[-1], 0.06))
    for o_ in list(H.feet.values()) + list(H.hands.values()): P.append((o_.matrix_world.translation.copy(), 0.06))
    for o_, r_ in ((H.o_body, 0.25), (H.o_head, 0.18), (H.o_hat, 0.12)): P.append((o_.matrix_world.translation.copy(), r_))
    return P
gap_ch = (9.0, None); cam_min = (9.0, None); hat_low = (9.0, None); tongue_bad = []
TGO = [c4["tg"]]
for f in SF_ALL:
    sc.frame_set(f); pose_s2(f); bpy.context.view_layer.update()
    P4 = R4.cow_points(c4["arm"], c4["seed"], step=10); kd = KDTree(len(P4))
    for i_, p_ in enumerate(P4): kd.insert(p_, i_)
    kd.balance()
    for p_, r_ in h_pts():
        d_ = kd.find(p_)[2] - r_
        if d_ < gap_ch[0]: gap_ch = (d_, (s_of(f), tuple(round(v, 2) for v in p_)))
    cl_ = cam.matrix_world.translation
    for c in COWS.values():
        for p_ in R4.cow_points(c["arm"], c["seed"], step=25):
            d_ = (p_ - cl_).length
            if d_ < cam_min[0]: cam_min = (d_, (c["name"], s_of(f)))
    if PBVH is not None:
        h_ = PBVH.find_nearest(cl_, 3.0)
        if h_[0] is not None and h_[3] < cam_min[0]: cam_min = (h_[3], ("prop", s_of(f)))
    if 9 <= s_of(f) < 13:
        hp_ = HAT.matrix_world.translation; d_ = hp_.z - gz(hp_.x, hp_.y)
        if d_ < hat_low[0]: hat_low = (d_, s_of(f))
    vis_ = not c4["tg"].hide_render
    if vis_ and not (15 <= s_of(f) <= 21) and s_of(f) > 0: tongue_bad.append(s_of(f))
log("CHK c4 vs hand3's drawn parts: min gap %.3f m at %s" % (gap_ch[0], gap_ch[1]))
log("CHK camera min distance to cows/props %.2f m %s" % (cam_min[0], cam_min[1]))
log("CHK hat height above ground while carried %.2f m at s%s" % (hat_low[0], hat_low[1]))
log("CHK c4 tongue visible outside the hat lick: %s" % (tongue_bad or "none"))
cl4 = cow_clear(c4, range(NB, NT + 1, 2), step=6); log("CHK c4 prop clearance (S2) %.2f m at %s" % (cl4[0], cl4[1]))
TRS = {k_: [] for k_ in ("c4_root", "c4_head", "H_body", "H_face", "H_handL", "H_handR", "hat")}; YAW_ = []
for f in range(NB - 2, NT + 1):
    sc.frame_set(f); pose_s2(f); bpy.context.view_layer.update()
    TRS["c4_root"].append(TOP4.matrix_world.translation.copy()); YAW_.append(math.degrees(TOP4.matrix_world.to_euler().z))
    TRS["c4_head"].append(c4["arm"].matrix_world @ c4["arm"].pose.bones["Head"].tail)
    TRS["H_body"].append(H.o_body.matrix_world.translation.copy()); TRS["H_face"].append(H.o_face.matrix_world.translation.copy())
    TRS["H_handL"].append(H.hands["L"].matrix_world.translation.copy()); TRS["H_handR"].append(H.hands["R"].matrix_world.translation.copy())
    TRS["hat"].append(HAT.matrix_world.translation.copy())
IMP = {s_ for s_ in range(11, 15)} | {s_ for s_ in range(16, 19)}   # the slap and the flinch are meant to be sharp
for nm_, P_ in TRS.items():
    acc = [((P_[i + 1] - 2 * P_[i] + P_[i - 1]).length, i - 2) for i in range(1, len(P_) - 1)]   # (accel, s)
    calm = sorted(x for x, s_ in acc if s_ not in IMP); med = calm[len(calm) // 2] if calm else 0
    worst = sorted([(x, s_) for x, s_ in acc if s_ not in IMP], reverse=True)[:3]
    seam = [round(x, 4) for x, s_ in acc if s_ in (0, 1)]
    log("SMOOTH %-8s median %.4f m/f2, worst %s, at the seam s0/s1 %s" % (nm_, med, [(round(x, 4), s_) for x, s_ in worst], seam))
dy_ = [abs((YAW_[i] - YAW_[i - 1] + 180) % 360 - 180) for i in range(1, len(YAW_))]
log("SMOOTH c4 heading (S2): max turn %.2f deg/frame" % max(dy_))
if S2DRY:
    print("DRY DONE", flush=True); sys.exit(0)

# ---------------------------------------------------------------- 4. render (S2 numbering: f0000 = 1b f107, the seam check)
RF = [NB + s for s in S2FRAMES]
FACEPNG = TR.paint_faces([H], sorted(set(RF) | {NB}))
log("faces painted")
os.makedirs(S2OUT, exist_ok=True)
HERO = [(c["arm"], c["seed"]) for c in COWS.values()]
tt = TR.toon_track([H])
def trk():
    pts = tt() + [arm.matrix_world @ arm.pose.bones["Head"].head for arm, _ in HERO]
    l_, a_, _ = PATH.at(sc.frame_current); return pts + [a_ + Vector(o) for o in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 0.5))]
card_max = (0.0, None)
for f in RF:
    sc.frame_set(f)
    l_, a_, n_ = PATH.at(f); cam.data.lens = n_
    on_, fs_, fd_ = dof_s(f); cam.data.dof.use_dof = on_; cam.data.dof.aperture_fstop = fs_; cam.data.dof.focus_distance = fd_
    if LANT_GLOW: LANT_GLOW.data.energy = lantern_at(f)
    pose_s2(f); bpy.context.view_layer.update()
    for o_ in (H.o_body, H.o_head, H.o_face, H.o_hat):
        an_ = L2.card_angle_deg(o_, cam)
        if an_ > card_max[0]: card_max = (an_, (s_of(f), o_.name))
    TR.render_mblur(sc, os.path.join(S2OUT, "f%04d.png" % s_of(f)), f, pose_s2, (0.0,), SPP, trk, step=0.01, n_max=3)
    print("frame s%d (ranch %d)  %.1fs" % (s_of(f), f, time.time() - t0), flush=True)
log("CHK card-parallel max %.4f deg %s" % card_max)
print("DONE", flush=True)
