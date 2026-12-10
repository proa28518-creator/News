"""s1b (DIRECTION_S1B_V1.md): shot C staging, exec'd inside anim_r4_ranch.py's module globals (bpy, S, TC, TR, R4, cam, PATH,
gz, gz3, key, NF, FRAMES, toon, TOONS, HERO, arg, a, sc, OUT, HERE are all there). Builds, in order:
  relight (moon az 72 / el 15, fill opposite, lantern) -> props (1a barrow final pose, licked-down pile, spare barrow, far pile)
  -> fence geometry -> H the sleeper (keyed + solved) -> the cows (heroes placed by a gap-checked search, bellowers, lickers,
  every visible herd cow live) -> scripted tongue strokes -> breath puff, cloud wisps -> DOF plan -> per-frame checks."""
import json
from mathutils import Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from bpy_extras.object_utils import world_to_camera_view

T0S = time.time()
def log(*x): print("[s1b %.0fs]" % (time.time() - T0S), *x, flush=True)
def dvec(az, el):
    return Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
CHK = dict(notes=[])
R4.KZMAX = float(arg("--kzmax", "1.5"))   # v2 note 2: a tongue never stretches past 1.5x

# ================================================================ 1. relight: ONE moon key at az 72 / el 15 (s4)
MOON_AZ, MOON_EL = 72.0, 15.0
MOON_E = float(arg("--moon", "4.2")); FILL_K = float(arg("--fill", "0.8"))   # v2: fill 0.42 -> 0.8 (note 8: lift the ground, no second hard light)
DM = dvec(MOON_AZ, MOON_EL)
moon = bpy.data.objects["moon"]; moon.rotation_mode = "QUATERNION"; moon.rotation_quaternion = (-DM).to_track_quat("-Z", "Y")
moon["dir_from"] = tuple(DM); moon.data.energy = MOON_E; moon.data.angle = math.radians(0.5); moon.data.color = S.lin("#b8ccff")[:3]; moon.data.use_shadow = True
md = bpy.data.objects.get("moon_disc")
if md: md.location = Vector((0, 10, 1.5)) + DM * 650.0; md.rotation_euler = (0, 0, math.radians(MOON_AZ) + math.pi)
fill = bpy.data.objects.get("sky_fill")   # the broad night fill becomes the bounce from the side AWAY from the moon (az 252)
if fill:
    fill.rotation_mode = "QUATERNION"; fill.rotation_quaternion = (-dvec(MOON_AZ + 180.0, 22.0)).to_track_quat("-Z", "Y")
    fill.data.energy = MOON_E * FILL_K; fill.data.color = S.lin("#8a9ad8")[:3]; fill.data.angle = math.radians(60.0)
if key is not None and key.name.startswith("fire_key"): key.location = Vector((0, 0, 1)) + DM * 60.0   # the cards' light direction
sc.view_settings.exposure = sc.view_settings.exposure + float(arg("--expo", "0.15"))   # test 2: f1 mean 74 vs full_v1 C 90
# v2 note 8: the SKY the camera sees becomes a deep navy gradient (no white sunlit cumulus); the HDRI still lights the scene
WN = bpy.context.scene.world.node_tree; SKY_LOG = []
bg_cam = WN.nodes.get("Background.001")
if bg_cam is not None:
    tc_ = WN.nodes.new("ShaderNodeTexCoord"); sp_ = WN.nodes.new("ShaderNodeSeparateXYZ"); WN.links.new(tc_.outputs["Generated"], sp_.inputs[0])
    mr_ = WN.nodes.new("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = -0.05; mr_.inputs["From Max"].default_value = 0.6
    WN.links.new(sp_.outputs["Z"], mr_.inputs["Value"])
    cr_ = WN.nodes.new("ShaderNodeValToRGB"); E_ = cr_.color_ramp.elements
    E_[0].position = 0.0; E_[0].color = tuple(S.lin(arg("--skylo", "#4a64b0"))[:3]) + (1.0,)
    E_[1].position = 1.0; E_[1].color = tuple(S.lin(arg("--skyhi", "#14246a"))[:3]) + (1.0,)
    WN.links.new(mr_.outputs["Result"], cr_.inputs["Fac"])
    for l_ in list(bg_cam.inputs["Color"].links): WN.links.remove(l_)
    WN.links.new(cr_.outputs["Color"], bg_cam.inputs["Color"]); bg_cam.inputs["Strength"].default_value = float(arg("--skyk", "1.0"))
    SKY_LOG.append("navy camera sky")
bg_amb = WN.nodes.get("Background")
if bg_amb is not None:
    bg_amb.inputs["Strength"].default_value = bg_amb.inputs["Strength"].default_value * float(arg("--amb", "1.6")); SKY_LOG.append("ambient x%s" % arg("--amb", "1.6"))
# v2 note 3: the lantern on a VISIBLE post top-left at f79-107: the post grows 0.5 m (scaled about its foot), arm + lantern + lights rise with it
LRAISE = float(arg("--lraise", "0.5")); LMOVED = []
def _near_lamp(o):   # world bounding-box centre within 1.5 m of the lamp post (meshes are built in world space, origins at 0)
    W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box] if o.type == "MESH" else [o.matrix_world.translation]
    m_ = sum(W_, Vector()) / len(W_); return (Vector((m_.x, m_.y)) - Vector(C_OPT["lantern_at"][:2])).length < 1.5
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.parent is not None: continue
    nm = o.name.lower()
    if nm.startswith("lamp_post_post"):
        W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; zb = min(w.z for w in W_); zt = max(w.z for w in W_); k_ = (zt - zb + LRAISE) / max(0.1, zt - zb)
        o.matrix_world = Matrix.Translation((0, 0, zb)) @ Matrix.Diagonal((1, 1, k_, 1)) @ Matrix.Translation((0, 0, -zb)) @ o.matrix_world; LMOVED.append(o.name)
    elif nm.startswith(("lamp_post_arm", "lamp_post_glow")) or (nm.startswith("lantern") and _near_lamp(o)):
        o.location.z += LRAISE; LMOVED.append(o.name)
LANT_GLOW = bpy.data.objects.get("lamp_post_glow"); LANT_IN = bpy.data.objects.get("lantern_light")
LG_E = float(arg("--lglow", "150"))
if LANT_GLOW: LANT_GLOW.data.energy = LG_E; LANT_GLOW.data.shadow_soft_size = 0.2; LANT_GLOW.data.color = S.lin("#ffae5c")[:3]
if LANT_IN: LANT_IN.data.energy = 25.0; LANT_IN.data.use_shadow = False
for o in bpy.data.objects:   # the glass + flame read LIT: emission x3
    if o.type == "MESH" and o.name.lower().startswith("lantern") and _near_lamp(o):
        for m in o.data.materials:
            b_ = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
            if b_ is not None and b_.inputs["Emission Strength"].default_value > 0 and not m.get("s1b_lit"):
                b_.inputs["Emission Strength"].default_value *= 3.0; m["s1b_lit"] = 1
def lantern_at(f):   # <= 3.7 % flicker, all components under 2 Hz (no blink filler)
    t = (f - 1) / FPS
    return LG_E * (1.0 + 0.025 * math.sin(2 * math.pi * 1.3 * t + 0.4) + 0.012 * math.sin(2 * math.pi * 0.55 * t + 1.9))
CHK["light_ok"] = S.one_shadow_check()
log("relit: moon az %.0f el %.0f E %.2f, fill %.2f, lantern %s; sky %s; lamp raised %s" % (MOON_AZ, MOON_EL, MOON_E, MOON_E * FILL_K, bool(LANT_GLOW), SKY_LOG, LMOVED))

# ================================================================ 2. props
# the farmer's 1a barrow, exactly as 1a leaves it (anim_r4_s1a.py: pitch 0, roll 96, wheel turned 5.6 m, load gone)
B_ROOT = bpy.data.objects["barrow"]
bpy.data.objects["barrow_pitch"].rotation_euler.y = 0.0
bpy.data.objects["barrow_pivot"].rotation_euler.x = math.radians(96.0)
bpy.data.objects["barrow_wheel"].rotation_euler.y = 5.6 / (0.24 * B_ROOT.scale.x)
if bpy.data.objects.get("barrow_load"): bpy.data.objects["barrow_load"].hide_render = True
PC = Vector((0.98, 1.95, 0.0)); PC.z = gz(PC.x, PC.y)
# the 1a pile, licked down overnight: R 0.9 / H 0.4, glossy wet crust with tongue grooves
PILE = S.salt_pile((0, 0, -0.05), 0.9, 0.4, seed=4, name="salt_pile_night"); PILE.location = (PC.x, PC.y, PC.z - 0.03)
def glossy_salt(o, nm):
    m = o.data.materials[0].copy(); m.name = nm; b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.55; b.inputs["Coat Roughness"].default_value = 0.08
    o.data.materials[0] = m
def groove(o, n=13, depth=0.014, seed=0):   # tongue grooves: shallow channels running up the slopes, slightly curved
    rr = random.Random(seed)
    ph = [rr.uniform(0, 6.28) for _ in range(3)]
    for v in o.data.vertices:
        x, y, z = v.co
        if z < -0.03: continue
        ang = math.atan2(y, x) + 0.25 * math.sin(math.hypot(x, y) * 3.0 + ph[0])
        g = max(0.0, math.cos(ang * n + ph[1])) ** 10 + 0.5 * max(0.0, math.cos(ang * (n + 4) + ph[2])) ** 14
        v.co.z = z - depth * g * min(1.0, (z + 0.05) / 0.12)
    o.data.update()
groove(PILE, seed=3); glossy_salt(PILE, "salt_licked")
SPARE = S.wheelbarrow(Vector((-1.1, 9.5, gz(-1.1, 9.5))), rot_z=math.radians(90.0), roll=0.0, load=0.55, name="spare_barrow")
if bpy.data.objects.get("spare_barrow_load"): groove(bpy.data.objects["spare_barrow_load"], 9, 0.01, 5); glossy_salt(bpy.data.objects["spare_barrow_load"], "salt_licked2")
FARP = Vector((1.8, 13.9, gz(1.8, 13.9)))
FAR = S.salt_pile((0, 0, -0.05), 0.95, 0.5, seed=21, name="salt_pile_far"); FAR.location = (FARP.x, FARP.y, FARP.z - 0.03); groove(FAR, 11, 0.014, 7); glossy_salt(FAR, "salt_licked3")
hid = []
for o in list(bpy.data.objects):   # 1a cleared round the pile + the dead trunk; the bucket at (3.8, 2.2) must go here too
    nm = o.name.lower()
    if nm.startswith("dead_tree_trunk"):
        for c in [o] + list(o.children_recursive): c.hide_render = True; c.hide_viewport = True
        hid.append(o.name)
    elif o.type == "MESH" and nm.startswith(("tree_stump", "wooden_barrels", "wooden_crate", "wooden_bucket")):
        W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; m_ = sum(W_, Vector()) / 8
        if (Vector((m_.x, m_.y, 0)) - Vector((PC.x, PC.y, 0))).length < 3.6 or nm.startswith("wooden_bucket"):
            o.hide_render = True; o.hide_viewport = True; hid.append(o.name)
log("props: 1a barrow posed, night pile, spare barrow, far pile; hidden", hid)

# ================================================================ 3. fence geometry + camera projection
FPOSTS = bpy.data.objects.get("fence_posts"); FRAILS = bpy.data.objects.get("fence_rails")
bpy.context.view_layer.update()
BV_RAILS = R4.bvh_world([FRAILS]); BV_POSTS = R4.bvh_world([FPOSTS]); BV_FENCE = R4.bvh_world([FPOSTS, FRAILS])
FP = S.corral_pts(); _south = sorted(FP, key=lambda q: q[1])[:6]
def fence_y(x):   # the south fence line at x (between its two nearest posts) - same as anim_r4_s1a.py
    a_, b_ = sorted(sorted(_south, key=lambda q: abs(q[0] - x))[:2], key=lambda q: q[0])
    u = (x - a_[0]) / max(1e-4, b_[0] - a_[0]); return a_[1] + (b_[1] - a_[1]) * u
def rail_top(x):   # the top of the top rail at x (ray down onto the rail mesh), world point
    best = None
    for dy in (-0.14, -0.1, -0.06, -0.02, 0.02, 0.06, 0.1, 0.14):
        h = BV_RAILS.ray_cast(Vector((x, fence_y(x) + dy, 3.0)), Vector((0, 0, -1)), 3.0)
        if h[0] is not None and (best is None or h[0].z > best.z): best = h[0].copy()
    return best if best is not None else Vector((x, fence_y(x), gz(x, fence_y(x)) + 1.42))
def post_c(i): return Vector((FP[i][0], FP[i][1], gz(*FP[i])))
def post_face(i, zr, d):   # a point on post i's surface zr above its foot, on the side facing horizontal direction d
    c = post_c(i); d = Vector((d.x, d.y, 0)).normalized(); o = Vector((c.x, c.y, c.z + zr)) + d * 0.6
    h = BV_POSTS.ray_cast(o, -d, 1.0)
    return (h[0] + h[1] * 0.006) if h[0] is not None else Vector((c.x, c.y, c.z + zr)) + d * 0.09
def post_cap(i):
    c = post_c(i); h = BV_POSTS.ray_cast(Vector((c.x, c.y, c.z + 3.0)), Vector((0, 0, -1)), 3.0)
    return h[0].copy() if h[0] is not None else c + Vector((0, 0, 1.57))
RES = (1080, 1920)
def cam_q(f):
    l_, a_, n_ = PATH.at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
def proj(P, f):   # world point -> (u, v, depth) in the 1080x1920 frame of the FlowCam at (fractional) frame f
    l_, q, n_ = cam_q(f); p = q.inverted() @ (Vector(P) - l_)
    if p.z > -1e-4: return (9.0, 9.0, p.z)
    k = n_ / 36.0 / -p.z   # sensor 36 mm across the long (vertical) side
    return (0.5 + p.x * k * RES[1] / RES[0], 0.5 + p.y * k, -p.z)

# ================================================================ 4. H, the sleeping cowhand (hand3) - v2 (user 2026-12-01): INSIDE the pen at the
# tipped barrow's wheel. He dozes STANDING (hat over his eyes, snoring, hands resting on his belly); c4's big face lick (f85-93) knocks
# him back: a stagger to frame-left, he lands SITTING on the ground (hips down, knees up the human way - a 3/4 body uses the rig's
# human knee pole, never backwards, never crossed) with a squash; the hat is knocked off, tumbles to the ground beside him, bounces once
# and stays; then the take and the wipe, bare-headed. No negative hop anywhere.
HX = float(arg("--hx", "2.35")); HY = float(arg("--hy", "1.3"))
HZ = -float(arg("--hsit", "0.6"))   # root drop when sitting: hips (0.68 m up the rig) on the ground
H = toon("hand3", "hand3", 1.82, (HX, HY), 31, z=0.0)
F_HIT, F_FALL, F_LAND = 91, 95, 98   # the tongue hits -> staggers back -> falls -> lands on his butt
DX_ST, DX_END = -0.22, -0.34         # frame-left (west, away from c4) during the stagger / where he sits
def _ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def h_root(f):
    x_ = HX + DX_ST * _ease((f - F_HIT) / (F_FALL - F_HIT)) + (DX_END - DX_ST) * _ease((f - F_FALL) / (F_LAND - F_FALL))
    u = max(0.0, min(1.0, (f - F_FALL) / (F_LAND - F_FALL))); z_ = HZ * u * u   # falls with gravity onto his butt
    return Vector((x_, HY, gz(x_, HY) + z_))
H.root_fn = h_root
H_ROOT = h_root(NF)   # where he ends: sitting
RT_H = H_ROOT
UNIT = 1.82 / 6.02; GU = (-HZ + 0.03) / UNIT   # the ground (+3 cm, the boot) in rig units above the SITTING root
k = H.key
SLEEP = dict(eo=0.0, ew=0.0, arc=0.0, look=0.0, brow=0.08, brow_lift=0.0, mo_open=0.22, mo_smile=0.12, mo_wide=0.85, mo_asym=0.4, mo_teeth=0.0)
STAND = dict(turn=0.0, pL=0, pR=0, kL=1.0, kR=1.0, lLx=-0.32, lLy=0.0, lRx=0.32, lRy=0.0)        # feet side by side under the hips
SIT = dict(turn=0.45, lLx=-1.75, lLy=GU, lRx=-1.45, lRy=GU + 0.04)                               # legs out to frame-left, knees up
k(1, dir=-1, lean=-2, tilt=-14, hdy=-0.08, hop=0.0, gL=0, gR=0, fL=1, fR=1, eL=1, eR=1,
  aLx=0.3, aLy=3.0, aRx=-0.3, aRy=2.9,   # hands resting on his belly
  hat_lift=-0.36, hat_tilt=8, **dict(SLEEP, **STAND))
for i, f in enumerate(range(1, 84, 20)): k(f, squash=1.025 if i % 2 else 0.985, mo_open=0.3 if i % 2 else 0.18, aLy=3.05 if i % 2 else 2.98, aRy=2.95 if i % 2 else 2.88)   # snore breath
for f in range(8, 80, 30): k(f, hdy=-0.08); k(f + 4, hdy=-0.15, tilt=-18, lean=-4); k(f + 7, hdy=-0.06, tilt=-12, lean=-1); k(f + 11, hdy=-0.08, tilt=-14, lean=-2)   # nods off on his feet
k(77, mo_smile=0.15); k(81, mo_smile=0.8, mo_open=0.12, mo_wide=1.05, tilt=-10)       # the dopey dream smile as c4 sniffs
k(86, mo_smile=0.75, hsq=1.0); k(88, hsq=0.94, mo_smile=0.25, mo_open=0.3, tilt=-6)  # the slurp squashes his face
k(F_HIT - 1, lean=-2, hsq=0.94, **STAND)
# the knock: the head snaps away from the tongue, arms fly up, he staggers (one step) and goes down on his butt
k(F_HIT + 1, lean=-14, tilt=-20, hsq=1.0, eo=0.6, ew=0.6, mo_open=0.5, mo_smile=-0.2, aLx=-1.4, aLy=4.6, aRx=1.0, aRy=4.4, turn=0.35, lLx=-0.6, lLy=0.25, lRx=0.2, lRy=0.0)
k(F_FALL, lean=-18, tilt=-16, aLx=-1.7, aLy=5.0, aRx=1.6, aRy=4.9, lLx=-0.75, lLy=0.0, lRx=-0.2, lRy=0.0, turn=0.4)
k(F_FALL + 2, lean=-10, turn=0.45, lLx=-1.2, lLy=GU * 0.6, lRx=-0.9, lRy=GU * 0.6)
k(F_LAND, squash=0.84, lean=-6, tilt=-8, aLx=-1.5, aLy=3.6, aRx=1.4, aRy=3.5, **SIT)                       # lands: squash
k(F_LAND + 2, squash=1.06)
# the TAKE on the ground: stretch, eyes snap wide, yell, sweat; ~5 frames, then the grimace
k(F_LAND + 3, squash=1.1, lean=2, tilt=6, hdy=0.05, aLx=-1.9, aLy=4.8, aRx=1.9, aRy=4.9,
  eo=1.0, ew=1.0, look=0.0, brow=0.3, mo_open=0.95, mo_smile=-0.3, mo_wide=0.75, mo_teeth=1.0, brow_lift=0.14, sweat=1)
HF = 1.475 / UNIT   # face height in rig units above the root
# the WIPE: one fast L forearm swipe ACROSS his face and off (f102-104), then a disgusted look down at the sleeve (hand at his chest)
k(102, squash=1.0, aLx=-1.2, aLy=HF, aRx=0.9, aRy=GU + 0.7, tilt=4)
k(103, aLx=0.0, aLy=HF + 0.15, eo=0.5, ew=0.5)
k(104, aLx=1.3, aLy=HF - 0.1)
k(105, aLx=0.2, aLy=HF - 1.35, eo=0.9, ew=0.35, mo_open=0.45, mo_smile=-0.55, mo_wide=1.15, mo_teeth=1.0, brow=0.25, sweat=1, tilt=-6, look=-0.5)   # grimace at the sleeve
k(107, aLx=0.16, aLy=HF - 1.3, mo_asym=0.7, tilt=-8, squash=1.01)
FRH = list(range(1, NF + 1)); H.solve(FRH)
for V_ in H.solved.values():   # never a negative hop (it folds the legs)
    V_["hop"] = max(0.0, V_.get("hop", 0.0))
# the brown hair patch on hand3's head texture (seen once the hat is off): swap in the patched copy (dbg/s1b_hand3_head_nopatch.png)
NOPATCH = os.path.join(HERE, "dbg", "s1b_hand3_head_nopatch.png"); H_TEX = []
if H.o_head is not None and os.path.exists(NOPATCH):
    for m in H.o_head.data.materials:
        for n_ in (m.node_tree.nodes if m and m.use_nodes else []):
            if n_.type == "TEX_IMAGE" and n_.image and n_.image.filepath.replace("\\", "/").lower().endswith("head.png"):
                n_.image = bpy.data.images.load(NOPATCH, check_existing=True); H_TEX.append(m.name)
if not H_TEX: CHK["notes"].append("H head texture NOT swapped (patch stays)")
def h_pose(f, sub=0.0):
    H.pose(f, None, sub)
def face_pt(f, s, side=0.12, out=0.03):   # a point on H's face at frame f: s 0 = chin .. 1 = forehead, out = toward the lens
    sc.frame_set(int(f)); h_pose(int(f)); bpy.context.view_layer.update()
    lc = (H.hc - H.neck) + Vector((side, -0.78 + 1.45 * s))
    P = H.o_face.matrix_world @ Vector((lc.x, lc.y, 0.0))
    return P + (cam.matrix_world.translation - P).normalized() * out
log("H placed at", tuple(round(v, 2) for v in H_ROOT), "rail top", round(RT_H.z, 2), "head tex", H_TEX)

# ================================================================ 5. cows: factory, acting keys, gap-checked placement
COWS = []; SEEDN = [40]
def upd(f=None):
    if f is not None: sc.frame_set(int(f))
    bpy.context.view_layer.update()
def to_nla(arm, act=None, off=0.0, rep=40, infl=None):
    ad = arm.animation_data; ac = R4.cow_act(act) if act else ad.action
    ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if ac:
        tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac); st.repeat = rep; st.frame_start = 1 - off
    return ad
def cow(name, xy, heading, act="Idle", lick=True, off=None, scale=None, z=None):
    sd = SEEDN[0]; SEEDN[0] += 1; before = set(bpy.data.objects)
    at = gz3(xy) if z is None else Vector((xy[0], xy[1], z))
    arm = TC.make_cow(seed=sd, at=at, yaw=math.radians(heading), action=act, frame=1, skinny=1.0, tongue=1.0 if lick else 0.0, lick=lick, scale=scale)
    to_nla(arm, None, random.Random(sd).uniform(0, 40) if off is None else off)
    ctl = R4.head_ctl(arm, sd); nod = R4.head_nod(arm, sd); upd()
    piv = R4.tongue_rig2(arm, sd) if lick else None
    if piv is not None:   # v2 note 2: a narrower tongue (the pivot's rest X), dark rose
        s0_ = Vector(piv["s0"]); piv["s0"] = (s0_.x * 0.85, s0_.y, s0_.z); piv.scale = Vector(piv["s0"]); upd()
    tg = bpy.data.objects.get("cow%d_tongue" % sd) if lick else None
    tip = R4.tongue_tip_rest(piv, tg) if piv else None
    top = R4.top_of(arm)
    if tg is not None:
        for m in tg.data.materials:
            b_ = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
            if b_ is not None: b_.inputs["Base Color"].default_value = tuple(S.lin(arg("--tonguecol", "#98203a"))[:3]) + (1.0,)
    rmin = rmax = None
    if piv is not None:   # the tip's reach from the pivot at the shortest (kz 0.25) and the longest (kz KZMAX) tongue, world metres
        keep = (piv.rotation_euler.copy(), piv.scale.copy()); piv.rotation_euler = Euler(piv["r0"]); piv.scale = Vector(piv["s0"]); upd()
        M3 = piv.matrix_world.to_3x3(); rmin = (M3 @ Vector((tip.x, tip.y, tip.z * 0.25))).length; rmax = (M3 @ Vector((tip.x, tip.y, tip.z * R4.KZMAX))).length
        piv.rotation_euler, piv.scale = keep; upd()
    c = dict(name=name, arm=arm, seed=sd, top=top, ctl=ctl, nod=nod, rmin=rmin, rmax=rmax, piv=piv, tg=tg, tip=tip, mouth=bpy.data.objects.get("cow%d_mouth" % sd),
             heading=heading, heading0=heading, rz0=top.rotation_euler.z, loc0=top.location.copy(), p0=0.0, strokes=[], clamped=0)
    c["objs"] = [o for o in bpy.data.objects if o not in before]
    COWS.append(c); HERO.append((arm, sd)); return c
def drop_cow(c):
    for o in c["objs"]:
        try: bpy.data.objects.remove(o, do_unlink=True)
        except Exception: pass
    COWS.remove(c); HERO[:] = [h for h in HERO if h[1] != c["seed"]]
def cow_parts(c):
    if "parts" not in c:
        body = next((o for o in bpy.data.objects if o.type == "MESH" and not o.name.endswith("_ink") and any(m.type == "ARMATURE" and m.object == c["arm"] for m in o.modifiers)), None)
        c["parts"] = [o for o in [body, bpy.data.objects.get("cow%d_horn1" % c["seed"]), bpy.data.objects.get("cow%d_horn-1" % c["seed"])] if o is not None]
    return c["parts"]
def cow_bvh(c): return R4.bvh_world(cow_parts(c))
def mouth_w(c):
    if c["piv"] is not None: return c["piv"].matrix_world.translation.copy()
    return c["arm"].matrix_world @ c["arm"].pose.bones["Head"].tail
def head_w(c): return c["arm"].matrix_world @ c["arm"].pose.bones["Head"].tail
def kc(c, f, p=None, yaw=None, roll=None, pump=None, n=None):   # key the acting control (pitch/yaw/roll in 90-deg units, pump = neck stretch, n = head-only nod, + = muzzle up)
    o = c["ctl"]
    if n is not None: c["nod"].location.x = n; c["nod"].keyframe_insert("location", index=0, frame=f)
    if p is not None: o.location.x = p; o.keyframe_insert("location", index=0, frame=f)
    if roll is not None: o.location.y = roll; o.keyframe_insert("location", index=1, frame=f)
    if yaw is not None: o.location.z = yaw; o.keyframe_insert("location", index=2, frame=f)
    if pump is not None: o.scale.x = pump; o.keyframe_insert("scale", index=0, frame=f)
def gap_to(c, bvh, step=3, maxd=0.5):
    m = 9.0
    if bvh is None: return m
    for p in R4.cow_points(c["arm"], c["seed"], step):
        d = R4.signed_near(bvh, p, maxd)
        if d is not None and d < m: m = d
    return m
def muzzle_el(c):   # degrees: the muzzle (poll -> mouth) above (+) / below (-) the horizontal
    P_ = c["arm"].matrix_world @ c["arm"].pose.bones["Head"].head; d = mouth_w(c) - P_
    return math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def fit(c, cands, bvh, frames, pitches, thr=0.07, mz_max=None):
    """cands: [(heading deg, wanted mouth world point)]. For each heading and head pitch the body slides so the mouth lands
    on the wanted point (xy); the miss (mostly height) is the error. Candidates whose body comes closer than thr to the static
    BVH at any of the frames are rejected (the closest-to-passing one is kept only if none pass).
    v2: a pitch may be (neck pitch, head nod); mz_max: the muzzle must point at least that far DOWN (deg), 2 cm cost a degree over"""
    top = c["top"]; best = None; tried = 0
    for cd_ in cands:
        hd, Mw = cd_[0], cd_[1]; pen = cd_[2] if len(cd_) > 2 else 0.0   # pen: a preference cost for this candidate
        top.rotation_euler.z = c["rz0"] + math.radians(hd - c["heading0"])
        for p in pitches:
            p, n = p if isinstance(p, tuple) else (p, 0.0)
            c["ctl"].location.x = p; c["nod"].location.x = n; top.location = c["loc0"]; upd(frames[0]); m0 = mouth_w(c)
            L = c["loc0"] + Vector((Mw.x - m0.x, Mw.y - m0.y, 0)); L.z = gz(L.x, L.y); top.location = L; upd(frames[0])
            err = (mouth_w(c) - Mw).length; mz = muzzle_el(c)
            if mz_max is not None and mz > mz_max: err += 0.02 * (mz - mz_max)
            if best is not None and best[0] < 10 and err > best[0]: continue
            g = 9.0; near = [o for o in COWS if o is not c and (o["top"].location - L).length < 5.0]
            for f in frames:
                upd(f); g = min(g, gap_to(c, bvh)); tried += 1
                for o in near:
                    if g < thr: break
                    g = min(g, gap_to(c, cow_bvh(o)))
                if g < thr: break
            sc_ = err + pen if g >= thr else 10.0 + (thr - g)
            if best is None or sc_ < best[0]: best = (sc_, hd, p, L.copy(), g, err, n, mz)
    _, hd, p, L, g, err, n, mz = best
    top.rotation_euler.z = c["rz0"] + math.radians(hd - c["heading0"]); top.location = L; c["ctl"].location.x = p; c["nod"].location.x = n
    c.update(heading=hd, p0=p, n0=n, loc=L.copy(), fit_gap=round(g, 3), fit_err=round(err, 3), muzzle=round(mz, 1)); upd()
    log("fit %s: heading %.0f pitch %.2f nod %.2f muzzle %.0f deg at (%.2f, %.2f) gap %.3f miss %.3f (%d evals)%s" % (c["name"], hd, p, n, mz, L.x, L.y, g, err, tried, "" if g >= thr else "  !!! UNDER GAP"))
    if g < thr: CHK["notes"].append("%s placement: best gap %.3f m < %.2f" % (c["name"], g, thr))
    return c
_SBV = {}
def _cbvh(o, f):   # a neighbour's body BVH at frame f, cached (the neighbour does not move while another cow settles)
    k_ = (o["name"], f)
    if k_ not in _SBV: upd(f); _SBV[k_] = cow_bvh(o)
    return _SBV[k_]
def settle(c, bvh, frames, back=(0.0, 0.06, 0.12, 0.2, 0.3), side=(0.0, 0.1, -0.1, 0.2, -0.2, 0.3, -0.3), thr=0.03, cthr=0.03):
    """test 4: fit() checks a few frames only, and the keyed acting later brought c2 / s2 / B2 into a prop or a neighbour.
    Run AFTER the cow's head acting is keyed and BEFORE its tongue strokes: slide the body back and/or sideways by the
    smallest step that keeps it clear of the static props (no overlap, gap >= thr) and of every other cow (no overlap,
    gap >= cthr) on every listed frame. Falls back to the step with the best worst-gap."""
    top = c["top"]; L0 = top.location.copy(); F = fdir(c["heading"]); S_ = Vector((-F.y, F.x, 0))
    near = [o for o in COWS if o is not c and (o["top"].location - L0).length < 5.0]
    _SBV.clear(); best = None; tried = 0
    for b, s in sorted(((b, s) for b in back for s in side), key=lambda bs: bs[0] + 1.3 * abs(bs[1])):
        L = L0 - F * b + S_ * s; L.z = gz(L.x, L.y); top.location = L; worst = 9.0; tried += 1
        for f in frames:
            for o in near: _cbvh(o, f)
            upd(f); bc = cow_bvh(c)
            if bc is None: continue
            if bvh is not None:
                if bc.overlap(bvh): worst = -1.0; break
                worst = min(worst, gap_to(c, bvh, 3, 0.3))
            for o in near:
                ob = _cbvh(o, f)
                if ob is None: continue
                if bc.overlap(ob): worst = -1.0; break
                worst = min(worst, gap_to(c, ob, 3, 0.3) + (thr - cthr))
            if best is not None and worst <= best[0]: break   # v2: scored on EVERY frame; stop only once it cannot beat the best
        if best is None or worst > best[0]: best = (worst, b, s, L.copy())
        if worst >= thr: break
    worst, b, s, L = best; top.location = L; c["loc"] = L.copy(); upd()
    log("settle %s: back %.2f side %.2f worst gap %.3f (%d tries)%s" % (c["name"], b, s, worst, tried, "" if worst >= thr else "  !!! STILL TOUCHING"))
    if worst < thr:
        CHK["notes"].append("%s settle: worst gap %.3f" % (c["name"], worst)); who = []
        for f in frames:   # what it still touches, for the log
            upd(f); bc = cow_bvh(c)
            if bc is None: continue
            if bvh is not None and bc.overlap(bvh): who.append((f, "static"))
            for o in near:
                ob = _cbvh(o, f)
                if ob is not None and bc.overlap(ob): who.append((f, o["name"]))
        log("settle %s still touches" % c["name"], who[:12]); CHK["notes"].append("%s touches %s" % (c["name"], who[:6]))
    CHK.setdefault("settle", {})[c["name"]] = dict(back=b, side=s, worst=round(worst, 3))
    return c
SET_FR = sorted(set(list(range(1, NF + 1, 6)) + [54, 99, NF]))
RMAX = 0.26   # v2: fallback only - each licker carries its own measured reach (rmin at kz 0.25, rmax at kz KZMAX 1.5)
def reach(c): return (c.get("rmin") or 0.15, c.get("rmax") or RMAX)
def reach_path(c, fa, bvh, dirs=((1.0, -1.1, 0.3), (1.0, -0.7, 0.0), (1.0, -1.1, -0.3)), skin=0.012, fan=True):
    """v2: stroke points the tongue CAN reach - rays from the mouth (forward F, up Z, side S weights) onto the target surface,
    kept only when the hit is between the shortest and the longest tongue; a wider fan is tried when fewer than 2 land"""
    upd(fa); m = mouth_w(c); F = fdir(c["heading"]); Sd = Vector((-F.y, F.x, 0)); r0_, r1_ = reach(c); pts = []
    tries = list(dirs) + ([(a_, b_, s_) for b_ in (-1.6, -0.4, -2.4) for a_ in (1.0, 0.5) for s_ in (0.35, -0.35, 0.0)] if fan else [])
    for a_, b_, s_ in tries:
        d = (F * a_ + Vector((0, 0, b_)) + Sd * s_).normalized(); h = bvh.ray_cast(m, d, r1_ - 0.02)
        if h[0] is not None and (h[0] - m).length >= r0_ + 0.005: pts.append(h[0] + h[1] * skin)
        if len(pts) >= len(dirs): break
    if len(pts) < 2:
        CHK["notes"].append("%s f%d: no reachable stroke surface (%d hits)" % (c["name"], fa, len(pts)))
        h = bvh.find_nearest(m, 2.0)
        if h[0] is not None: pts = (pts or [h[0] + h[1] * skin]) + [h[0] + h[1] * skin + F * 0.04]
    return pts
def stroke(c, fa, fb, path, bvh=None, start_full=False, snap=0.1):
    """one scripted lick: the tip rides the polyline `path` (world points, by arc length) from fa to fb; with bvh each point
    snaps onto the nearest surface (skin offset) when that surface is within snap - the tongue licks the surface, never into it"""
    if len(path) < 2:
        CHK["notes"].append("%s stroke f%d-%d skipped: no path" % (c["name"], fa, fb)); return []
    P = [Vector(p) for p in path]; seg = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]; tot = max(1e-6, sum(seg))
    def at(u):
        d = u * tot
        for i, L_ in enumerate(seg):
            if d <= L_ or i == len(seg) - 1: return P[i].lerp(P[i + 1], min(1.0, d / max(1e-6, L_)))
            d -= L_
    def tf(f):
        q = at(min(1.0, max(0.0, (f - fa) / max(1, fb - fa))))
        if bvh is not None:
            h = bvh.find_nearest(q, snap)
            if h[0] is not None: q = h[0] + h[1] * 0.012
        upd(f); m = mouth_w(c); r0_, r1_ = reach(c); d_ = (q - m).length
        if d_ > r1_ - 0.003:   # out of reach: land on the nearest surface the tongue CAN reach (rerouted), else it is a clamp
            ok_ = False
            if bvh is not None:
                h = bvh.find_nearest(m + (q - m).normalized() * (r1_ - 0.03), r1_ * 0.5)
                if h[0] is not None and r0_ <= (h[0] + h[1] * 0.012 - m).length <= r1_ - 0.003: q = h[0] + h[1] * 0.012; ok_ = True; c["rerouted"] = c.get("rerouted", 0) + 1
            if not ok_:
                c["clampd"] = max(c.get("clampd", 0.0), d_)
                if c.get("clampd") == d_: c["clamp_at"] = (f, tuple(round(v_, 3) for v_ in m), tuple(round(v_, 3) for v_ in q))
                q = m + (q - m).normalized() * (r1_ - 0.003); c["clamped"] += 1
        elif d_ < r0_:
            c["short"] = c.get("short", 0) + 1
        c.setdefault("mz", []).append(round(muzzle_el(c), 1))
        return q
    if not c["strokes"] and fa - 1 > 1:   # aim_stroke keys 'shown' at fa-1: before it the curve would hold shown - hide from f1
        for o in [c["tg"]] + ([c["mouth"]] if c["mouth"] else []) + list(c["tg"].children):
            o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    out = R4.aim_stroke(c["piv"], c["tg"], fa, fb, tf, start_full=start_full, tip=c["tip"])
    c["strokes"].append((fa, fb, max(k_ for _, k_ in out))); return out

# ---- v2 (user 2026-12-01: "fix their fucking tongues"): the 1a hero cow's tongue (dbg/r4_s1a_prev_v5b/f0088.png) - small, thick,
# out of the BOTTOM of the mouth and curling down/forward onto what it licks. The tongue only swings on its own hinge (the pivot's
# rest X, like R4.lick) and stretches <= KZ_CAP; it is never aimed freely (that pointed v1's tongues out of the top of the nose).
# The HEAD goes where the hanging tongue lands on the target (fit_tip), and each frame picks the hinge angle + stretch that puts
# the tip ON the surface (contact) or on a scripted point (H's face).
KZ_CAP = float(arg("--kzcap", "1.3"))
TH_G = list(range(-44, 65, 4)); KZ_G = [round(0.4 + 0.1 * i, 2) for i in range(int(round((KZ_CAP - 0.4) / 0.1)) + 1)]
def _piv_base(c):
    piv = c["piv"]; return piv.matrix_world @ piv.matrix_basis.inverted()
def tip_at(c, th, kz, B=None):   # world tip for hinge angle th (deg, + = up/forward like R4.lick) and stretch kz
    piv = c["piv"]; B = B if B is not None else _piv_base(c); r0 = Euler(piv["r0"]); S0 = Vector(piv["s0"])
    e = r0.copy(); e.x = r0.x + math.radians(th)
    return B @ Matrix.LocRotScale(piv.location, e, Vector((S0.x * (1.0 - 0.08 * max(0.0, kz - 1.0)), S0.y, S0.z * kz))) @ c["tip"]
def hinge_best(c, q, B=None, th_prev=None, th_rng=None):   # (miss, th, kz): the hinge pose whose tip is nearest the point q
    B = B if B is not None else _piv_base(c); best = None
    for th in TH_G:
        if th_rng and not (th_rng[0] <= th <= th_rng[1]): continue
        for kz in KZ_G:
            d = (tip_at(c, th, kz, B) - q).length; s_ = d + (0.0006 * abs(th - th_prev) if th_prev is not None else 0.0)
            if best is None or s_ < best[0]: best = (s_, th, kz, d)
    return best[3], best[1], best[2]
def sdf_bvh(bvh):
    def f_(p):
        h = bvh.find_nearest(p, 0.4)
        return 9.0 if h[0] is None else (p - h[0]).dot(h[1])
    return f_
def sdf_ground(p): return p.z - gz(p.x, p.y)
def hinge_contact(c, sdf, th_want, B=None, th_prev=None, skin=0.008):   # (miss, th, kz): tip resting ON the surface near th_want
    B = B if B is not None else _piv_base(c); best = None
    for th in TH_G:
        if abs(th - th_want) > 26: continue
        for kz in KZ_G:
            sd = sdf(tip_at(c, th, kz, B)); m_ = abs(sd - skin)
            s_ = m_ + 0.0012 * abs(th - th_want) + (0.0006 * abs(th - th_prev) if th_prev is not None else 0.0) + (0.05 if sd < -0.004 else 0.0)
            if best is None or s_ < best[0]: best = (s_, th, kz, m_)
    return best[3], best[1], best[2]
def hinge_stroke(c, fa, fb, q_fn=None, sdf=None, th_a=-12.0, th_b=28.0, start_full=False, free=(), touch_all=False):
    """ONE lick in R4.lick's grammar (out over 2 frames, drag, back in over 2, hidden between strokes) with the hinge + stretch
    solved per frame: q_fn(f) -> a point to touch, or sdf (signed distance) -> stay on that surface while the hinge sweeps
    th_a -> th_b. Frames in `free` are allowed off the surface (the flick). Logs the worst miss on full-out frames."""
    piv, tg = c["piv"], c["tg"]; mo = c["mouth"]; show = [tg] + ([mo] if mo else []) + list(tg.children)
    def vis(ff, on):
        for o in show: o.hide_render = not on; o.keyframe_insert("hide_render", frame=ff)
    def put(ff, th, kz):
        S0 = Vector(piv["s0"]); r0 = Euler(piv["r0"]); e = r0.copy(); e.x = r0.x + math.radians(th); piv.rotation_euler = e
        piv.scale = Vector((S0.x * (1.0 - 0.08 * max(0.0, kz - 1.0)), S0.y, S0.z * kz))
        piv.keyframe_insert("rotation_euler", frame=ff); piv.keyframe_insert("scale", frame=ff)
    if not c["strokes"] and fa - 1 > 1:
        for o in show: o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    sol = []; prev = None
    for f in range(fa, fb + 1):
        upd(f); B = _piv_base(c); u = (f - fa) / max(1, fb - fa); thw = th_a + (th_b - th_a) * u
        if q_fn is not None: miss, th, kz = hinge_best(c, q_fn(f), B, prev)
        else: miss, th, kz = hinge_contact(c, sdf, thw, B, prev)
        prev = th; sol.append((f, th, kz, miss)); c.setdefault("mz", []).append(round(muzzle_el(c), 1))
    # v2 (user: tongues out only while touching): keep the longest run of frames that reaches the surface; the stroke is trimmed
    # to it (out over the 2 frames before, back in over the 2 after) or dropped when no 3-frame run touches
    ok = [m_ <= 0.025 or f_ in free for f_, _, _, m_ in sol]; best_r = None; i = 0
    while i < len(sol):
        if ok[i]:
            j = i
            while j + 1 < len(sol) and ok[j + 1]: j += 1
            if best_r is None or j - i > best_r[1] - best_r[0]: best_r = (i, j)
            i = j + 1
        else: i += 1
    if best_r is None or best_r[1] - best_r[0] < 2:
        c.setdefault("dropped", []).append((fa, fb, round(min(s_[3] for s_ in sol), 3))); return sol
    i0 = best_r[0] if (touch_all or (start_full and best_r[0] == 0)) else max(0, best_r[0] - 2); i1 = best_r[1] if touch_all else min(len(sol) - 1, best_r[1] + 2)
    if (i0, i1) != (0, len(sol) - 1):
        c.setdefault("trimmed", []).append((fa, fb, sol[i0][0], sol[i1][0]))
        start_full = start_full and i0 == 0; sol = sol[i0:i1 + 1]; fa, fb = sol[0][0], sol[-1][0]
        if not c["strokes"] and fa - 1 > 1:
            for o in show: o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    if start_full: vis(max(1, fa - 1), True)
    else: vis(fa - 1, True); put(fa - 1, sol[0][1], 0.05)
    for f, th, kz, miss in sol:
        k_ = 1.0
        if not start_full and not touch_all and f - fa < 2: k_ = (0.45, 0.85)[f - fa]
        if fb - f < 2 and not touch_all: k_ = (0.12, 0.55)[fb - f]
        put(f, th, max(0.05, kz * k_))
        if k_ == 1.0 and f not in free:
            c["miss_max"] = max(c.get("miss_max", 0.0), miss)
            if miss > 0.025: c["air"] = c.get("air", 0) + 1; c.setdefault("air_at", []).append((f, round(miss, 3)))
    vis(fb + 1, False); put(fb + 1, sol[-1][1], 0.05)
    c["strokes"].append((fa, fb, max(s_[2] for s_ in sol))); return sol
def fit_tip(c, cands, bvh, frames, poses, thr=0.07, mz_max=-10.0, th0=8.0):
    """v2 placement: for each heading and (neck pitch, head nod) the body slides so the NOMINAL hanging tongue tip (hinge th0, kz 1)
    lands on the target xy; the error is how far the best hinge pose still misses the target (+ 2 cm a degree of muzzle above
    mz_max). Bodies closer than thr to the static BVH / a neighbour on any frame are rejected unless nothing passes."""
    top = c["top"]; best = None; tried = 0
    for hd, T, pen in cands:
        top.rotation_euler.z = c["rz0"] + math.radians(hd - c["heading0"])
        for p, n in poses:
            c["ctl"].location.x = p; c["nod"].location.x = n; top.location = c["loc0"]; upd(frames[0]); t0 = tip_at(c, th0, 1.0)
            L = c["loc0"] + Vector((T.x - t0.x, T.y - t0.y, 0)); L.z = gz(L.x, L.y); top.location = L; upd(frames[0])
            err, _, _ = hinge_best(c, T); mz = muzzle_el(c); err_ = err + pen + (0.02 * (mz - mz_max) if mz > mz_max else 0.0)
            if best is not None and best[0] < 10 and err_ > best[0]: continue
            g = 9.0; near = [o for o in COWS if o is not c and (o["top"].location - L).length < 5.0]
            for f in frames:
                upd(f); g = min(g, gap_to(c, bvh)); tried += 1
                for o in near:
                    if g < thr: break
                    g = min(g, gap_to(c, cow_bvh(o)))
                if g < thr: break
            sc_ = err_ if g >= thr else 10.0 + (thr - g)
            if best is None or sc_ < best[0]: best = (sc_, hd, p, n, L.copy(), g, err, mz)
    _, hd, p, n, L, g, err, mz = best
    top.rotation_euler.z = c["rz0"] + math.radians(hd - c["heading0"]); top.location = L; c["ctl"].location.x = p; c["nod"].location.x = n
    c.update(heading=hd, p0=p, n0=n, loc=L.copy(), fit_gap=round(g, 3), fit_err=round(err, 3), muzzle=round(mz, 1)); upd()
    log("fit_tip %s: heading %.0f pitch %.2f nod %.2f muzzle %.0f at (%.2f, %.2f) gap %.3f tongue miss %.3f (%d evals)%s" % (c["name"], hd, p, n, mz, L.x, L.y, g, err, tried, "" if g >= thr else "  !!! UNDER GAP"))
    if g < thr: CHK["notes"].append("%s placement: best gap %.3f m < %.2f" % (c["name"], g, thr))
    return c

# ================================================================ 6. the static world the cows must not enter + the hero cows
def mesh_objs(prefixes):
    return [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(prefixes) and not o.name.endswith("_ink") and not o.hide_render]
STAT_OBJS = [FPOSTS, FRAILS] + mesh_objs(("barrow_", "spare_barrow_", "lamp_post_", "salt_pile_night", "salt_pile_far", "trough")) +             [o for o in mesh_objs(("lantern",)) if _near_lamp(o)]
BV_STAT = R4.bvh_world(STAT_OBJS); BV_BARROW = R4.bvh_world(mesh_objs(("barrow_",))); BV_PILE = R4.bvh_world([PILE])
BV_SPARE = R4.bvh_world(mesh_objs(("spare_barrow_",))); BV_FAR = R4.bvh_world([FAR])
log("static BVH from %d objects" % len(STAT_OBJS))
# the hat gets shoved up and back 20 deg by c4's tongue tip at f91-93 (note 1), then H is re-solved
k(90, hat_lift=-0.36, hat_tilt=8); k(92, hat_lift=-0.24, hat_tilt=-20); k(95, hat_lift=-0.2, hat_tilt=-18); H.solve(FRH)
def fdir(hd): return Vector((math.cos(math.radians(hd)), math.sin(math.radians(hd)), 0))
def pen_in(x):   # horizontal unit normal of the south fence at x, pointing INTO the pen
    t = Vector((1.0, fence_y(x + 0.5) - fence_y(x - 0.5), 0)).normalized(); n_ = Vector((-t.y, t.x, 0))
    return n_ if n_.y > 0 else -n_
# v2 note 2: every licker pitches its head DOWN onto its target - (neck pitch, head nod) pairs, muzzle at least 15 deg below level
NOSE_DOWN = [(p_, n_) for p_ in (0.7, 0.8, 0.9) for n_ in (-0.3, -0.45, -0.6)]
HERO_S = TC.COW_SCALE * float(arg("--heros", "1.1"))   # c1 / c4: a touch bigger - the top of a 1.5 m post / a standing man's face in reach
# c1, the post licker: INSIDE the pen, head DOWN over post 1's cap so the hanging tongue lands on it, body to the north-east
CAP1 = post_cap(1); N1 = pen_in(FP[1][0]); T1 = Vector((N1.y, -N1.x, 0))
C1 = cow("c1", (3.9, -2.0), -150.0, "Idle", off=7, scale=HERO_S)
sc.frame_set(1); bpy.context.view_layer.update(); TOC1 = cam.matrix_world.translation - CAP1; TOC1.z = 0; TOC1 = TOC1.normalized() * float(arg("--c1front", "0.04"))
# v3 (coordinator: "the tongue comes down from the lower lip onto the top of the cap... the head tilts down over the post, mouth
# just above the cap; move c1 rather than stretch"): the tongue pivot is placed C1UP above the cap's centre (a touch toward the
# lens), the muzzle pointing well down; the small dark tongue then reaches the cap at kz <= 1 on every frame it shows
C1UP = float(arg("--c1up", "0.085"))
if C1["piv"] is not None:   # c1 is 1.8 m from the lens: a narrower, darker tongue of its own (c4's read)
    _pv = C1["piv"]; s0_ = Vector(_pv["s0"]); _pv["s0"] = (s0_.x * 0.8, s0_.y * 0.85, s0_.z); _pv.scale = Vector(_pv["s0"])
    for o_ in [C1["tg"]] + list(C1["tg"].children):
        if o_.type != "MESH": continue
        for i_, m_ in enumerate(o_.data.materials):
            if m_ is None or not m_.use_nodes: continue
            m2 = m_.copy(); m2.name = "c1_" + m_.name; b_ = m2.node_tree.nodes.get("Principled BSDF")
            if b_ is not None:
                b_.inputs["Base Color"].default_value = tuple(S.lin(arg("--c1tongue", "#6e1630"))[:3]) + (1.0,)
                if "Roughness" in b_.inputs: b_.inputs["Roughness"].default_value = 0.62
            o_.data.materials[i_] = m2
    upd()
MW1 = CAP1 + TOC1 * 0.5 + Vector((0, 0, C1UP))
fit(C1, [(hd, MW1, 0.01 * abs(hd + 135) / 15) for hd in (-135.0, -150.0, -120.0, -165.0, -105.0)], BV_STAT, [1, 10, 19, 30],
    [(p_, n_) for p_ in (0.3, 0.45, 0.6, 0.75, 0.9) for n_ in (-0.5, -0.7, -0.9)], thr=0.015, mz_max=-35.0)
# B1 / B2, the bellowers (note 4): profile (heading 180, facing frame-left), pulled in toward the barrow line so the f36 wide holds
# them 8-18 deg right of the barrow with the moon just above B2; placed BEFORE c2 so c2's fit keeps clear of them
def put_head(c, xy):
    upd(1); h = head_w(c); L = c["top"].location + Vector((xy[0] - h.x, xy[1] - h.y, 0)); L.z = gz(L.x, L.y); c["top"].location = L; c["loc"] = L.copy(); upd()
B1 = cow("B1", (3.9, 3.4), 180.0, "Idle", off=2); put_head(B1, (float(arg("--b1x", "2.3")), float(arg("--b1y", "3.4"))))
B2 = cow("B2", (5.9, 2.4), 180.0, "Idle", off=13); put_head(B2, (float(arg("--b2x", "4.7")), float(arg("--b2y", "2.9"))))
def low_pitch(c, f=8, zwant=0.2):   # neck down + nose down until the mouth is within zwant of the ground (a ground lick, short tongue)
    for p, n in ((-0.35, -0.2), (-0.45, -0.2), (-0.55, -0.2), (-0.65, -0.25), (-0.75, -0.3), (-0.85, -0.3)):
        c["ctl"].location.x = p; c["nod"].location.x = n; upd(f); m = mouth_w(c)
        if m.z - gz(m.x, m.y) <= zwant: break
    c["ctl"].location.x = 0.0; c["nod"].location.x = 0.0; return p, n
for c in (B1, B2): c["pbase"], c["nbase"] = low_pitch(c); log("%s licking pitch %.2f nod %.2f" % (c["name"], c["pbase"], c["nbase"]))
# c2, the barrow licker: BEHIND the tipped barrow (north), facing the lens, head down over the tray's top edge
TRW = bpy.data.objects.get("barrow_trayw"); upd()
TV = [TRW.matrix_world @ v.co for v in TRW.data.vertices]; TCEN = sum(TV, Vector()) / len(TV)
cands = []
for i, x in enumerate((0.75, 0.4, 1.1)):
    T = BV_BARROW.find_nearest(Vector((x, 3.3, 1.3)), 3.0)[0]
    for hd in (-90.0, -75.0, -105.0): cands.append((hd, T.copy(), 0.02 * i + 0.01 * abs(hd + 90) / 15))
C2 = cow("c2", (0.75, 4.8), -90.0, "Idle_Headlow", off=3)
fit_tip(C2, cands, BV_STAT, [30, 45, 60, 80], [(p_, n_) for p_ in (0.2, 0.35, 0.5, 0.65, 0.8) for n_ in (-0.3, -0.5)], mz_max=-10.0)
C2["T"] = BV_BARROW.find_nearest(mouth_w(C2), 4.0)[0].copy()
# c5, licking the pile (west / south-west face), profile toward frame-right
def pile_spot(hd, zr=0.18):
    q = PC - fdir(hd) * 0.75; q.z = PC.z + zr; h = BV_PILE.find_nearest(q, 2.0); return h[0].copy()
C5 = cow("c5", (-0.2, 1.8), -15.0, "Idle_Headlow", off=11)
cands = [(hd, pile_spot(hd, zr), 0.03 * i) for i, hd in enumerate((15.0, 30.0, 45.0, 0.0, -15.0)) for zr in (0.18, 0.28)]
fit_tip(C5, cands, BV_STAT, [1, 40, 60, 90], [(p_, n_) for p_ in (-0.7, -0.55, -0.4, -0.25, -0.1) for n_ in (0.3, 0.15, 0.0, -0.2)], mz_max=-10.0)
# c4, the face licker (user 2026-12-01): inside the pen, it grazes east of the sleeping H, walks up (f58-82) and licks his face (f85-93).
# For the lick its muzzle is just in front of and beside his east cheek, head down, so the hanging tongue lands ON his card (1 cm proud)
sc.frame_set(88); bpy.context.view_layer.update()
CFW = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); CFW.z = 0; CFW.normalize()
FCH = face_pt(88, 0.4, float(arg("--c4side", "0.35")), 0.01)
BV_C4 = BV_STAT   # test 10: a flat card gives a NEGATIVE signed gap to everything behind it - H is checked by card_hits instead
C4 = cow("c4", (3.8, 1.0), 200.0, "Idle", off=19, scale=HERO_S)
fit_tip(C4, [(hd, FCH, 0.01 * abs(hd - 205) / 10) for hd in (205.0, 195.0, 215.0, 225.0, 185.0)], BV_C4, [86, 90],
        [(p_, n_) for p_ in (0.3, 0.45, 0.6, 0.75, 0.9) for n_ in (-0.3, -0.5, -0.7)], thr=0.07, mz_max=-10.0)   # H STANDS: face ~1.45 m
upd(88); log("c4 lick spot: cheek %s mouth %s (depth vs cheek along the lens %.3f, + = behind)" % (tuple(round(v_, 2) for v_ in FCH),
    tuple(round(v_, 2) for v_ in mouth_w(C4)), (mouth_w(C4) - FCH).dot(CFW)))
# the spare barrow (half-licked) - one cow at each end; the far pile - two cows (no upward pitch: note 2)
SPARE_LICK, FAR_LICK = [], []
for nm, xy, hd in (("s1", (-1.1, 12.2), -90.0), ("s2", (-1.1, 6.8), 90.0)):
    c = cow(nm, xy, hd, "Idle_Headlow")
    q = Vector((-1.1, 9.5, 0)) - fdir(hd) * 1.0; q.z = gz(q.x, q.y) + 0.45; T = BV_SPARE.find_nearest(q, 3.0)[0]
    fit(c, [(hd + dy, T - fdir(hd + dy) * 0.2 + Vector((0, 0, dz))) for dy in (0, -12, 12, -25, 25) for dz in (0.1, 0.2)], BV_STAT, [1, 50, 100], [-0.3, -0.1, (0.0, -0.2), (0.1, -0.25), (0.2, -0.3), (0.3, -0.4)])
    SPARE_LICK.append(c)
for nm, hd in (("f1", 100.0), ("f2", 200.0)):   # test 2: f1 at 10 deg crossed the spare-barrow licker s1
    c = cow(nm, (FARP.x - fdir(hd).x * 2.0, FARP.y - fdir(hd).y * 2.0), hd, "Idle_Headlow")
    T = BV_FAR.find_nearest(FARP - fdir(hd) * 0.8 + Vector((0, 0, 0.2)), 2.0)[0]
    fit(c, [(hd + dy, T - fdir(hd + dy) * 0.2 + Vector((0, 0, 0.1))) for dy in (0, -15, 15)], BV_STAT, [1, 50, 100], [-0.6, -0.4, -0.2])
    FAR_LICK.append(c)
log("hero cows placed: %d" % len(COWS))

# ================================================================ 7. acting + scripted licks (the tongue only shows while licking)
def alive(c, f0, f1, base, amp=0.03, per=14, ph=0, roll=0.02):   # a slow head nod/turn so a calm cow is never still
    for i, f in enumerate(range(f0, f1 + 1, max(2, per // 2))):
        kc(c, f, p=base + (amp if (i + ph) % 2 else -amp * 0.6), roll=(roll if (i + ph) % 4 < 2 else -roll))
def mouth_open(c, fa, fb, k0=1.5, flutter=0.12):   # the open bellowing mouth (the mouth object, hidden otherwise)
    m = c["mouth"]
    if m is None: return
    s0 = m.scale.copy()
    m.hide_render = True; m.keyframe_insert("hide_render", frame=fa - 1)
    m.hide_render = False; m.keyframe_insert("hide_render", frame=fa)
    m.scale = s0; m.keyframe_insert("scale", frame=fa)
    for i, f in enumerate(range(fa + 2, fb - 1, 2)):
        m.scale = Vector((s0.x * k0, s0.y * k0, s0.z * k0 * (1 + (flutter if i % 2 else -flutter)))); m.keyframe_insert("scale", frame=f)
    m.scale = s0; m.keyframe_insert("scale", frame=fb)
    m.hide_render = True; m.keyframe_insert("hide_render", frame=fb + 1)

# ---- c1: post 1's cap. Head down over it; the tongue drags over the cap toward the lens (the big drag f10-19 on "night")
P1 = post_c(1); upd(1); m1 = mouth_w(C1)
log("c1 mouth f1 %s muzzle %.0f cap %s uv %s" % (tuple(round(v_, 2) for v_ in m1), muzzle_el(C1), tuple(round(v_, 2) for v_ in CAP1), tuple(round(v_, 2) for v_ in proj(m1, 1))))
D1 = -N1   # the post face toward the lens (DOF target)
p0, n0 = C1["p0"], C1["n0"]; kc(C1, 1, p=p0, n=n0, yaw=0.0, roll=0.0, pump=1.0)
for f, dp, dn in ((5, 0.0, 0.0), (8, -0.015, -0.02), (11, -0.01, -0.01), (15, 0.0, 0.0), (17, 0.015, 0.02), (19, 0.01, 0.01), (23, 0.0, 0.0), (27, 0.008, -0.01)):
    kc(C1, f, p=p0 + dp, n=n0 + dn)
alive(C1, 30, NF, p0 + 0.004, 0.01, 12, 1)
SDF_POST = sdf_bvh(BV_POSTS)
TOD1 = TOC1.normalized()
def cap_pt(xy):   # the post-cap top under world xy (ray down), 4 mm proud
    h = BV_POSTS.ray_cast(Vector((xy.x, xy.y, CAP1.z + 0.5)), Vector((0, 0, -1)), 1.0)
    return (h[0] + Vector((0, 0, 0.004))) if h[0] is not None else CAP1 + Vector((0, 0, 0.004))
def cap_drag(fa, fb, a=-0.03, b=0.035, sway=0.012):   # back of the cap -> its lens-side edge, a little sideways sway
    def q(f):
        u = (f - fa) / max(1, fb - fa); u = u * u * (3 - 2 * u)
        return cap_pt(CAP1 + TOD1 * (a + (b - a) * u) + T1 * (sway * math.sin(u * math.pi * 2)))
    return q
hinge_stroke(C1, 1, 6, q_fn=cap_drag(-3, 6, 0.0, 0.035), start_full=True, touch_all=True)   # the cut lands mid-drag
hinge_stroke(C1, 10, 19, q_fn=cap_drag(10, 19, -0.035, 0.04, 0.02), touch_all=True)         # the BIG drag over the cap
for fa in (27, 41, 55, 70, 88): hinge_stroke(C1, fa, fa + 6, q_fn=cap_drag(fa, fa + 6), touch_all=True)

# ---- c4: grazes east of H (ground licks), walks up to him (f58-82, Walk blended in), sniffs, ONE lick up his face f85-93, recoils
L4 = C4["loc"].copy(); F4 = fdir(C4["heading"]); T4 = C4["top"]
S4 = L4 - F4 * float(arg("--c4walk", "1.2")); S4.z = gz(S4.x, S4.y)
T4.location = S4; c4g = low_pitch(C4); T4.location = L4; upd()
for f, P_ in ((1, S4), (58, S4), (82, L4), (96, L4)): T4.location = P_; T4.keyframe_insert("location", frame=f)
for f, back in ((99, 0.12), (107, 0.1)):   # the recoil as H explodes
    T4.location = L4 - F4 * back; T4.location.z = gz(T4.location.x, T4.location.y); T4.keyframe_insert("location", frame=f)
ad4 = C4["arm"].animation_data; wk = R4.cow_act("Walk")
if wk:
    tr = ad4.nla_tracks.new(); st = tr.strips.new("step", 56, wk); st.repeat = max(1.0, 30.0 / max(1.0, wk.frame_range[1] - wk.frame_range[0]))
    st.use_animated_influence = True
    for f, w in ((56, 0.0), (58, 0.0), (61, 0.8), (79, 0.8), (83, 0.0)): st.influence = w; st.keyframe_insert("influence", frame=f)
p0, n0 = C4["p0"], C4["n0"]; pg, ng = c4g
kc(C4, 1, p=pg, n=ng, yaw=0.0, roll=0.0, pump=1.0); alive(C4, 3, 54, pg, 0.02, 10, 0)
kc(C4, 57, p=pg, n=ng); kc(C4, 61, p=p0 - 0.06, n=n0 + 0.05); alive(C4, 63, 79, p0 - 0.04, 0.015, 8, 1)
kc(C4, 82, p=p0 + 0.01, n=n0 + 0.03, roll=0.06); kc(C4, 84, p=p0, n=n0, roll=0.03)
for f, dp, dn, rl in ((85, -0.02, 0.0, 0.02), (87, 0.0, 0.01, 0.0), (89, 0.02, 0.02, 0.0), (91, 0.03, 0.02, 0.0), (94, -0.02, -0.03, 0.02),
                      (99, 0.06, 0.06, -0.04), (103, 0.0, 0.0, 0.03), (107, 0.02, 0.01, 0.0)):
    kc(C4, f, p=p0 + dp, n=n0 + dn, roll=rl)   # the head RISES through the lick (chin -> brim), then the startled toss
for fa in (6, 20, 34, 48): hinge_stroke(C4, fa, fa + 6, sdf=sdf_ground, th_a=-10.0, th_b=24.0)
FACE_PATH = [tuple(float(x_) for x_ in pt.split(":")) for pt in arg("--facepath", "0.12:0.2,0.5:0.32,0.88:0.28").split(",")]   # (s chin 0 .. forehead 1, side, + = east/frame-right)
def face_q(f):   # the tip rides FACE_PATH 1 cm in front of H's card (camera side)
    u = min(1.0, max(0.0, (f - 85) / 4.0)) * (len(FACE_PATH) - 1); i = min(len(FACE_PATH) - 2, int(u)); w = u - i
    s_, sd_ = [FACE_PATH[i][j] + (FACE_PATH[i + 1][j] - FACE_PATH[i][j]) * w for j in (0, 1)]
    return face_pt(f, s_, sd_, 0.01)
# the head DRIVES the lick (test 12: the hinge alone cannot cover chin -> brow): every frame f84-90 the neck pitch is solved so the
# hinge tongue reaches the path point, moving at most 0.06 a frame, muzzle kept down
FQ = {f: face_q(f) for f in range(83, 92)}; p_prev = C4["p0"]; HEADTRK = []
for f in range(84, 91):
    best_ = None
    for dp in [i * 0.015 for i in range(-4, 5)]:
        pp = p_prev + dp; kc(C4, f, p=pp); upd(f)
        if muzzle_el(C4) > -10.0: continue
        m_, th_, kz_ = hinge_best(C4, FQ[f]); sc_ = m_ + 0.02 * abs(kz_ - 1.0)
        if best_ is None or sc_ < best_[0]: best_ = (sc_, pp, m_)
    if best_ is None: best_ = (9.0, p_prev, 9.0)
    kc(C4, f, p=best_[1]); p_prev = best_[1]; HEADTRK.append((f, round(best_[1], 3), round(best_[2], 3)))
log("c4 head tracking (f, pitch, miss)", HEADTRK)
C4["face_lick"] = hinge_stroke(C4, 83, 91, q_fn=lambda f: FQ[f])   # chin -> brim f85-90, the impact pops the hat at F_HIT 91, tongue back in
log("c4 face lick (f, hinge, stretch, miss)", [(f, th, kz, round(m_, 3)) for f, th, kz, m_ in C4["face_lick"]])

# ---- c2: licking the barrow's top edge from behind it, facing the lens; the BIG drag on "licked" f41-49
p0, n0 = C2["p0"], C2["n0"]; F2 = fdir(C2["heading"]); kc(C2, 1, p=p0, n=n0, yaw=0.0, roll=0.0, pump=1.0)
alive(C2, 4, 28, p0, 0.012, 12, 0)
for f, dp in ((30, 0.0), (35, -0.012), (40, 0.0), (43, -0.025), (47, -0.02), (50, 0.015), (52, 0.04), (54, 0.03), (56, 0.04), (58, 0.008)): kc(C2, f, p=p0 + dp)
alive(C2, 60, NF, p0, 0.012, 12, 1)
settle(C2, BV_STAT, SET_FR, back=(0.0, 0.08, 0.15), side=(0.0, 0.1, -0.1, 0.2, -0.2), thr=0.07)   # >= 0.07 m from the barrow on EVERY frame
SDF_BAR = sdf_bvh(BV_BARROW)
for fa, fb in ((4, 10), (16, 22), (28, 32), (35, 38), (57, 63), (69, 75), (81, 87), (93, 99)): hinge_stroke(C2, fa, fb, sdf=SDF_BAR, th_a=-8.0, th_b=20.0)
hinge_stroke(C2, 41, 49, sdf=SDF_BAR, th_a=-20.0, th_b=36.0)   # the BIG drag

# ---- c5: the pile, a stroke every 10-13 frames all the way through
p0, n0 = C5["p0"], C5["n0"]; kc(C5, 1, p=p0, n=n0, yaw=0.0, roll=0.0, pump=1.0); alive(C5, 4, NF, p0, 0.015, 11, 0)
SDF_PILE = sdf_bvh(BV_PILE)
for fa in (3, 15, 28, 40, 52, 64, 77, 89, 100): hinge_stroke(C5, fa, fa + (6 if fa < 100 else 5), sdf=SDF_PILE, th_a=-10.0, th_b=22.0)

# ---- B1 / B2: ground licks, the dip, the HEAD-THROW at the moon (neck up + head thrown BACK), the jaw wide open, throat pump, down + shake
BELLOW = {}
for c, o, pk in ((B1, 0, 0.72), (B2, 5, 0.80)):
    base, nb = c["pbase"], c["nbase"]; kc(c, 1, p=base, n=nb, yaw=0.0, roll=0.0, pump=1.0)
    alive(c, 3, 16 + o, base, 0.02, 8, o)
    kc(c, 17 + o, p=base, n=nb); kc(c, 20 + o, p=base - 0.08, n=nb - 0.05, pump=1.03)        # anticipation: the head dips
    kc(c, 24 + o, p=pk, n=0.3, pump=1.0)                                                      # the THROW: neck up, head thrown back
    for i, f in enumerate(range(26 + o, 38 + o, 2)): kc(c, f, p=pk + (0.02 if i % 2 else -0.015), n=0.3 + (0.03 if i % 2 else -0.02))
    for i, f in enumerate(range(26 + o, 39 + o, 4)): kc(c, f, pump=0.97 if i % 2 else 1.03)   # throat pump
    kc(c, 38 + o, p=pk - 0.03, n=0.25, pump=1.0); kc(c, 42 + o, p=-0.1, n=0.0); kc(c, 46 + o, p=base - 0.06, n=nb); kc(c, 50 + o, p=base + 0.02, roll=0.0)
    for f, rl in ((51, 0.09), (52, -0.09), (54, 0.07), (55, -0.05), (57, 0.0)): kc(c, f + o, roll=rl)   # the head shake
    alive(c, 60 + o, NF, base + 0.02, 0.02, 10, 1)
    mouth_open(c, 23 + o, 38 + o, k0=float(arg("--jaw", "2.2")))
    if c is B2:
        upd(1)
        for o_ in (B1, B2, C4):   # test 12: B2 touched B1 AND c4 on every try - log the real footprints
            ps_ = [ob.matrix_world @ Vector(v_) for ob in cow_parts(o_) for v_ in ob.bound_box]
            log("footprint %s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (o_["name"], min(q.x for q in ps_), max(q.x for q in ps_), min(q.y for q in ps_), max(q.y for q in ps_), min(q.z for q in ps_), max(q.z for q in ps_)))
        settle(c, BV_STAT, SET_FR, back=(0.0, 0.3, 0.6, 0.9, 1.2, 1.5), side=(0.0, -0.3, -0.6, -0.9, 0.3, 0.6))
    for fa in (2, 10): hinge_stroke(c, fa + o // 2, fa + o // 2 + 5, sdf=sdf_ground, th_a=-10.0, th_b=20.0)
    for fa in (62, 76, 90): hinge_stroke(c, fa + o, fa + o + 6, sdf=sdf_ground, th_a=-10.0, th_b=20.0)
    BELLOW[c["name"]] = (24 + o, pk)

# ---- the spare-barrow and far-pile lickers: swept licks (R4.lick), out of phase, heads nodding
for i, c in enumerate(SPARE_LICK + FAR_LICK):
    kc(c, 1, p=c["p0"], yaw=0.0, roll=0.0, pump=1.0); alive(c, 4, NF, c["p0"], 0.03, 12 + i, i)
    settle(c, BV_STAT, SET_FR, thr=0.07)   # note 11: s2 >= 0.07 m from the spare barrow too
    R4.lick(c["piv"], 3 + i * 4, NF, period=11 + i, reach=KZ_CAP, sweep=50, tg=c["tg"], seed=c["seed"])
log("acting keyed; strokes:", {c["name"]: c["strokes"] for c in COWS if c["strokes"]})

for c in COWS:   # every hinge stroke dropped (nothing in reach): the tongue never shows
    if c.get("dropped") and not c["strokes"]:
        for o in [c["tg"]] + ([c["mouth"]] if c["mouth"] else []) + list(c["tg"].children): o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
# ================================================================ 8. the herd: every cow visible in ANY frame is a live, acting rig; the rest go
INST = [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
CAMP_ = [PATH.at(f)[0] for f in range(1, NF + 1)]
KEEP = [(Vector((c["top"].location.x, c["top"].location.y, 0)), 2.7) for c in COWS] + \
       [(Vector((PC.x, PC.y, 0)), 2.3), (Vector((TCEN.x, TCEN.y, 0)), 2.4), (Vector((1.6, 3.6, 0)), 2.6), (Vector((-1.1, 9.5, 0)), 2.8),
        (Vector((FARP.x, FARP.y, 0)), 2.5), (Vector((HX, HY, 0)), 2.2), (Vector((6.5, 12.0, 0)), 2.2)]
def seen(x, y, z, hd):
    F = fdir(hd); pts = [Vector((x, y, z + 0.9)), Vector((x, y, z + 0.9)) + F * 1.1, Vector((x, y, z + 0.7)) - F * 1.1]
    for f in range(1, NF + 1, 2):
        for p in pts:
            u, v, d = proj(p, f)
            if -0.06 < u < 1.06 and -0.06 < v < 1.06 and 0.3 < d < 75: return True
    return False
hr = random.Random(11); HERD = []; culled = dict(unseen=0, crowded=0, cam=0, cap=0)
MAXC = int(arg("--maxcows", "30"))
INST.sort(key=lambda e: min((Vector((e.location.x, e.location.y, 0)) - Vector((p.x, p.y, 0))).length for p in CAMP_))
for e in INST:
    x, y, z = e.location; pv = Vector((x, y, 0)); hd = math.degrees(e.rotation_euler.z); s_ = e.scale.x
    bpy.data.objects.remove(e, do_unlink=True)
    if min((pv - Vector((p.x, p.y, 0))).length for p in CAMP_) < 2.6: culled["cam"] += 1; continue
    if any((pv - q).length < r for q, r in KEEP): culled["crowded"] += 1; continue
    if not seen(x, y, z, hd): culled["unseen"] += 1; continue
    if len(HERD) >= MAXC: culled["cap"] += 1; CHK["notes"].append("herd cap hit: a visible cow at (%.1f, %.1f) was dropped" % (x, y)); continue
    act = hr.choice(["Idle", "Idle_2", "Idle_Headlow", "Eating"])
    c = cow("h%d" % len(HERD), (x, y), hd, act, scale=TC.COW_SCALE * s_, z=z)
    bad = False   # test 2: two packed herd cows overlapped - a new cow that touches a prop or another cow goes
    for f in (1, 54, 96):
        upd(f); b = cow_bvh(c)
        if b is None: break
        if b.overlap(BV_STAT): bad = True; break
        for o in COWS:
            if o is not c and (o["top"].location - c["top"].location).length < 4.6 and b.overlap(cow_bvh(o)): bad = True; break
        if bad: break
    if bad: drop_cow(c); culled["overlap"] = culled.get("overlap", 0) + 1; continue
    HERD.append(c); KEEP.append((pv, 1.9))
log("herd: %d live, culled %s" % (len(HERD), culled))
# the ripple: heads rise left to right across the screen, 2 frames apart (f22-34), three open mouths, back down by f46
def head_u(c, f):
    upd(f); return proj(head_w(c), f)[0]
order = sorted(HERD, key=lambda c: head_u(c, 28))
for i, c in enumerate(order):
    fs = min(34, 22 + 2 * i); hp = 0.3 + 0.05 * (i % 3)
    kc(c, 1, p=0.0, yaw=0.0, roll=0.0, pump=1.0)
    if fs - 4 > 6: alive(c, 3, fs - 4, 0.0, 0.025, 12, i)
    kc(c, fs - 1, p=0.0); kc(c, fs + 3, p=hp); kc(c, fs + 5, p=hp - 0.04); kc(c, 39, p=hp - 0.02); kc(c, 45, p=0.0)
    alive(c, 48, NF, 0.0, 0.025, 12, i)
    if i in (1, 3, 5): mouth_open(c, fs + 3, 37, 1.4)
    st0 = 2 + (i % 5)
    if fs - 4 - st0 > 10: R4.lick(c["piv"], st0, fs - 4, period=11 + i % 3, reach=KZ_CAP, sweep=50, tg=c["tg"], seed=c["seed"])
    R4.lick(c["piv"], 47 + (i % 4), NF, period=11 + i % 3, reach=KZ_CAP, sweep=50, tg=c["tg"], seed=c["seed"] + 1)
log("ripple keyed over %d herd cows" % len(order))

# ================================================================ 9. breath puffs, cloud wisps (camera-only), DOF plan, the hat's flight
def soft_mat(name, col, strength, img=None, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    va = N.new("ShaderNodeValue"); va.name = "A"; va.outputs[0].default_value = 1.0
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    if img is None:   # a soft round puff: spherical gradient over the card's UV square
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2, 2, 2); mp.inputs["Location"].default_value = (-1, -1, 0)
        gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; Lk(tc.outputs["UV"], mp.inputs["Vector"]); Lk(mp.outputs["Vector"], gr.inputs["Vector"])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.6; Lk(gr.outputs["Fac"], pw.inputs[0]); alpha = pw.outputs[0]
        em.inputs["Color"].default_value = tuple(S.lin(col)[:3]) + (1.0,)
    else:
        tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "CLIP"
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        Lk(tx.outputs["Color"], [x for x in mx.inputs if x.identifier == "A_Color"][0]); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = tuple(S.lin(tint or col)[:3]) + (1.0,)
        Lk(mx.outputs[2], em.inputs["Color"]); alpha = tx.outputs["Alpha"]
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk(alpha, mu.inputs[0]); Lk(va.outputs[0], mu.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(mu.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); Lk(ms.outputs[0], out.inputs["Surface"]); return m, va
def cam_only(o):
    for at_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(o, at_, False)
def card(name, w, h, mat):
    me = TR._plane_mesh(name, -w / 2, w / 2, -h / 2, h / 2); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); cam_only(o); return o
# breath puffs: pale, 30 % opacity, out of each bellower's mouth as the bellow starts, drifting up; parallel to the camera
for c, (fpk, _) in (() if "--puffs" not in a else ((B1, BELLOW["B1"]), (B2, BELLOW["B2"]))):   # v2 note 4: CUT (they rendered as black slivers)
    m_, va = soft_mat("puff_" + c["name"], "#dfe8ff", 0.7); o = card("puff_" + c["name"], 1.0, 1.0, m_)
    cr = o.constraints.new("COPY_ROTATION"); cr.target = cam
    F = fdir(c["heading"]); f0 = fpk + 1
    for f in range(f0 - 1, f0 + 26):
        upd(min(f, f0)) if f <= f0 else None
        if f <= f0: m0 = mouth_w(c) + Vector((0, 0, 0.06)) + F * 0.08
        t = max(0, f - f0); o.location = m0 + Vector((0, 0, 0.022 * t)) + F * 0.012 * t; s_ = 0.14 + 0.022 * t; o.scale = (s_, s_ * 0.8, 1)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    for f, al in ((f0 - 1, 0.0), (f0 + 2, 0.3), (f0 + 12, 0.22), (f0 + 25, 0.0)): va.outputs[0].default_value = al; va.outputs[0].keyframe_insert("default_value", frame=f)
# cloud wisps across the lower third of the moon, f1-42, ~0.02 fw/s (normal drift, not a time-lapse)
CLOUDS = []
CC = Vector((2.0, -4.6, 1.5)); RIGHT = DM.cross(Vector((0, 0, 1))).normalized()
for i, (png, daz, delv, dist, wdeg) in enumerate((("cloudsoft3_A.png", 3.0, -1.3, 420.0, 7.0), ("cloudsoft4_B.png", -5.5, -0.5, 380.0, 5.5))):
    fp = os.path.join(ROOT, "sprites", png)
    if not os.path.exists(fp): CHK["notes"].append("cloud sprite missing: " + png); continue
    img = bpy.data.images.load(fp, check_existing=True); iw, ih = img.size
    w = 2 * dist * math.tan(math.radians(wdeg / 2)); h = w * ih / max(1, iw)
    m_, va = soft_mat("wisp_%d" % i, "#ffffff", 0.32, img=img, tint=arg("--cloudtint", "#2c3550")); va.outputs[0].default_value = 0.85   # v2 note 8: dark blue-grey night wisps, no white
    o = card("wisp_%d" % i, w, h, m_)
    P0 = CC + dvec(MOON_AZ + daz, MOON_EL + delv) * dist; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (CC - P0).to_track_quat("Z", "Y")
    step = dist * math.tan(math.radians(0.02 * 42.6 / 24.0))   # metres a frame for ~0.02 frame widths a second at the 26 mm lens
    for f in range(1, NF + 1): o.location = P0 + RIGHT * step * (f - 1); o.keyframe_insert("location", frame=f)   # constant drift, every frame keyed
    CLOUDS.append(o)
log("puffs + %d cloud wisps" % len(CLOUDS))
# DOF: f/2.8 on the tongue (f1-14) -> the bellowers by f24 at f/5.6 -> the barrow -> c4 -> H's face by f76
upd(68); P4 = mouth_w(C4)
PT = CAP1.copy(); PB = (head_w(B1) + head_w(B2)) * 0.5; FZ2 = face_pt(80, 0.5, 0.0, 0.0); FZ3 = face_pt(101, 0.5, 0.0, 0.0)
DOFK = [(1, PT, 2.8), (14, PT, 2.8), (24, PB, 5.6), (40, PB, 5.6), (48, C2["T"], 5.6), (58, C2["T"], 4.2), (68, P4, 4.0), (76, FZ2, 4.0), (90, FZ2, 4.0), (98, FZ3, 4.0), (NF, FZ3, 4.0)]
def dof_at(f):
    for (fa, pa, sa), (fb, pb, sb) in zip(DOFK, DOFK[1:]):
        if fa <= f <= fb:
            u = (f - fa) / max(1, fb - fa); u = u * u * (3 - 2 * u); return pa.lerp(pb, u), sa + (sb - sa) * u
    return DOFK[-1][1], DOFK[-1][2]
# the hat (v2, user: "make his hat fall off"): the lick's impact (F_HIT) pops it off his head - a small hop up, it tumbles one turn
# in the card plane to frame-left and a little toward the lens, lands on the ground past his boots, bounces once and stays put
HAT_F0 = int(arg("--hatf", "89"))
upd(HAT_F0); h_pose(HAT_F0); bpy.context.view_layer.update()
HAT = H.o_hat; HAT0 = HAT.location.copy() if HAT else None; HAT_S = tuple(HAT.scale) if HAT else (1, 1, 1)
QC = cam.matrix_world.to_quaternion()
HAT_A0 = (-math.degrees((QC.inverted() @ HAT.rotation_quaternion).to_euler().z)) if HAT else 0.0
HAT_D0 = 0.1
if HAT:
    HAT_DQ = HAT0.z - min((HAT.matrix_world @ Vector(c_)).z for c_ in HAT.bound_box)   # the card QUAD reaches far below the drawn brim
    HAT_D0 = float(arg("--hatd0", "0.27"))   # test 12 frames: the drawn brim sits ~0.27 m below the card's pivot (quad 0.78)
HAT_LAND = Vector((HX + float(arg("--hatdx", "0.15")), (HAT0.y if HAT else HY) - float(arg("--hatdy", "0.1")), 0.0))
HAT_LAND.z = gz(HAT_LAND.x, HAT_LAND.y) + HAT_D0 + 0.004
HAT_V0 = float(arg("--hatvz", "0.6"))
def _hat_t1():   # first ground contact
    a_, b_, c_ = -4.9, HAT_V0, HAT0.z - HAT_LAND.z; return (-b_ - math.sqrt(b_ * b_ - 4 * a_ * c_)) / (2 * a_)
HAT_T1 = _hat_t1() if HAT else 0.5
HAT_VB = 0.16 * (9.8 * HAT_T1 - HAT_V0); HAT_T2 = 2 * HAT_VB / 9.8   # one small bounce: 28 % of the impact speed
HAT_DIR = (HAT_LAND - HAT0); HAT_DIR.z = 0.0
def hat_state(t):
    """t seconds after F_HIT -> (world centre, card-plane angle in degrees)"""
    if t <= HAT_T1:
        u = t / HAT_T1; P = HAT0 + HAT_DIR * u; P.z = HAT0.z + HAT_V0 * t - 4.9 * t * t
        return P, HAT_A0 + 372.0 * (u * (2 - u)) ** 0.8   # one tumble, slowing into the landing tipped 12 deg
    t2 = t - HAT_T1
    if t2 <= HAT_T2:
        u = t2 / HAT_T2; P = HAT_LAND + HAT_DIR.normalized() * 0.05 * u; P.z = HAT_LAND.z + HAT_VB * t2 - 4.9 * t2 * t2
        return P, HAT_A0 + 372.0 - 18.0 * math.sin(math.pi * u)   # rocks back over the bounce
    t3 = t2 - HAT_T2; P = HAT_LAND + HAT_DIR.normalized() * 0.05
    return P, HAT_A0 + 360.0 + 12.0 * math.exp(-t3 * 7.0) * math.cos(t3 * 22.0)   # rocks to rest, brim down
def hat_override(f, sub=0.0):
    ff = f + sub
    if HAT is None or ff < HAT_F0: return
    P, ang = hat_state((ff - HAT_F0) / 24.0); HAT.location = P
    HAT.rotation_quaternion = cam.matrix_world.to_quaternion() @ Quaternion((0, 0, 1), math.radians(-ang)); HAT.scale = HAT_S
HAT_TRACK = []
if HAT:
    for f in range(HAT_F0, NF + 1):
        P, ang = hat_state((f - HAT_F0) / 24.0); g_ = BV_STAT.find_nearest(P)
        HAT_TRACK.append((f, round(P.z - gz(P.x, P.y) - HAT_D0, 3), round((g_[0] - P).length if g_[0] else 9.0, 3)))
CHK["hat"] = dict(start=[round(v, 2) for v in HAT0] if HAT0 else None, land=[round(v, 2) for v in HAT_LAND], land_f=round(HAT_F0 + HAT_T1 * 24, 1),
                  bounce_end_f=round(HAT_F0 + (HAT_T1 + HAT_T2) * 24, 1), min_above_ground=min(t_[1] for t_ in HAT_TRACK) if HAT_TRACK else None,
                  min_static_dist=min(t_[2] for t_ in HAT_TRACK) if HAT_TRACK else None)
log("hat knock-off", CHK["hat"])

# ================================================================ 10. checks: camera (every frame, from the path), then per-frame gaps + motion
# camera: rotation speed (frame widths a second), travel, top-of-frame elevation, all from the path
cam_rows = []
for f in range(1, NF + 1):
    l_, q, n_ = cam_q(f); fw = q @ Vector((0, 0, -1)); half_v = math.atan(18.0 / n_); hfov = 2 * math.atan(10.125 / n_)
    top = q @ Vector((0, math.tan(half_v), -1)).normalized(); el_top = math.degrees(math.asin(max(-1, min(1, top.z))))
    if f < NF:
        l2, q2, _ = cam_q(f + 1); fw2 = q2 @ Vector((0, 0, -1)); rot = math.acos(max(-1, min(1, fw.dot(fw2)))) / hfov * FPS; tr_ = (l2 - l_).length * FPS
    else: rot, tr_ = cam_rows[-1]["rot_fws"], cam_rows[-1]["trans_ms"]
    cam_rows.append(dict(f=f, rot_fws=round(rot, 3), trans_ms=round(tr_, 3), top_el=round(el_top, 1)))
CHK["camera"] = dict(peak_rot_fws=max(r["rot_fws"] for r in cam_rows), peak_at=max(cam_rows, key=lambda r: r["rot_fws"])["f"],
                     min_rot_f40_79=min(r["rot_fws"] for r in cam_rows if 40 <= r["f"] <= 79), max_top_el=max(r["top_el"] for r in cam_rows),
                     stopped=[r["f"] for r in cam_rows if 2 <= r["f"] <= 106 and r["rot_fws"] < 0.005 and r["trans_ms"] < 0.005])
log("camera:", CHK["camera"])
CF = [] if "--nocheck" in a else (sorted(set(FRAMES)) if len(FRAMES) < NF else list(range(1, NF + 1)))
CF = [f for f in CF if 1 <= f <= NF]
rows = []; prev = {}
pairs = [(i, j) for i in range(len(COWS)) for j in range(i + 1, len(COWS)) if (COWS[i]["top"].location - COWS[j]["top"].location).length < 4.6]
H_CARDS = [o for o in (H.o_body, H.o_head, H.o_face, H.o_hat) if o is not None]
for f in CF:
    upd(f); h_pose(f); hat_override(f); bpy.context.view_layer.update()
    BV = {c["name"]: R4.bvh_world(cow_parts(c)) for c in COWS}
    row = dict(f=f, hit_static=[], hit_cow=[], hit_card=[], still=[])
    for c in COWS:
        b = BV[c["name"]]
        if b is not None and b.overlap(BV_STAT): row["hit_static"].append(c["name"])
        if b is not None and c in (C1, C4, C2, C5):
            row["gap_" + c["name"]] = round(gap_to(c, BV_STAT, 4, 0.4), 3)
        hpt = head_w(c); tl = c["arm"].matrix_world @ c["arm"].pose.bones["Tail1"].head
        if c["name"] in prev and f - 1 in [r["f"] for r in rows[-1:]]:
            ph, pt_ = prev[c["name"]]
            if (hpt - ph).length < 2e-4 and (tl - pt_).length < 2e-4: row["still"].append(c["name"])
        prev[c["name"]] = (hpt.copy(), tl.copy())
    for i, j in pairs:
        a_, b_ = BV[COWS[i]["name"]], BV[COWS[j]["name"]]
        if a_ is not None and b_ is not None and a_.overlap(b_): row["hit_cow"].append(COWS[i]["name"] + "/" + COWS[j]["name"])
    BVH_H = R4.bvh_world(H_CARDS)
    for c in (C4, C1):
        if BV[c["name"]] is not None and BVH_H is not None and BV[c["name"]].overlap(BVH_H): row["hit_card"].append(c["name"])
    L = cam.matrix_world.translation.copy()
    dc = min([BV[c["name"]].find_nearest(L, 5.0)[3] for c in COWS if BV[c["name"]] is not None and BV[c["name"]].find_nearest(L, 5.0)[0] is not None] + [5.0])
    ds = BV_STAT.find_nearest(L, 5.0); dfe = BV_FENCE.find_nearest(L, 5.0)
    row.update(cam_cow=round(dc, 2), cam_static=round(ds[3], 2) if ds[0] is not None else 5.0, cam_fence=round(dfe[3], 2) if dfe[0] is not None else 5.0,
               cam_card=round(min((o.matrix_world.translation - L).length for o in H_CARDS), 2))
    # v2: c4's head stays >= 0.05 m BEHIND H's card plane (depth along the lens axis) whenever it overlaps him on screen
    FW_ = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); PF_ = H.o_face.matrix_world.translation if H.o_face else h_root(f)
    for nm_, P_ in (("poll", C4["arm"].matrix_world @ C4["arm"].pose.bones["Head"].head), ("mouth", mouth_w(C4))):
        u_, v_, _ = proj(P_, f); uf_, vf_, _ = proj(PF_, f)
        if abs(u_ - uf_) < 0.25 and abs(v_ - vf_) < 0.2: row["c4_%s_behind" % nm_] = round((P_ - PF_).dot(FW_), 3)
    if BV_FENCE is not None and BVH_H is not None:
        bh_ = R4.bvh_world([o for o in (H.o_body, H.o_head, H.o_face) if o is not None])
        if bh_ is not None and bh_.overlap(BV_FENCE): row["hit_card"].append("H-fence")
    rows.append(row)
CHK["frames_checked"] = len(rows)
CHK["c4_behind_card_min"] = {k_: min([r[k_] for r in rows if k_ in r] or [9]) for k_ in ("c4_poll_behind", "c4_mouth_behind")}
# v2 note 4: B1 / B2 unoccluded f22-38 - rays from the lens to the poll, eye line and mouth; occluded if anything else is hit first
dg_ = bpy.context.evaluated_depsgraph_get(); OCC = {}
for c in (B1, B2):
    own = set(o.name for o in c["objs"]); n_occ = n_all = 0; hits_ = {}
    for f in range(22, 39, 2):
        upd(f); dg_ = bpy.context.evaluated_depsgraph_get(); L_ = cam.matrix_world.translation.copy()
        hp_ = c["arm"].matrix_world @ c["arm"].pose.bones["Head"].head; mp_ = mouth_w(c)
        for P_ in (hp_, mp_, hp_.lerp(mp_, 0.5), hp_ + Vector((0, 0, -0.25))):
            d_ = P_ - L_; ok_, loc_, nrm_, idx_, ob_, mx_ = sc.ray_cast(dg_, L_, d_.normalized(), distance=d_.length - 0.12)
            n_all += 1
            if ok_ and ob_ is not None and ob_.name not in own and not ob_.name.startswith(("wisp_", "puff_", "moon")):
                n_occ += 1; hits_[ob_.name] = hits_.get(ob_.name, 0) + 1
    OCC[c["name"]] = dict(occluded=round(n_occ / max(1, n_all), 2), by=hits_)
CHK["bellower_occlusion_f22_38"] = OCC
CHK["muzzle_max_while_licking"] = {c["name"]: max(c["mz"]) for c in COWS if c.get("mz") and c["name"] in ("c1", "c4", "c2", "c5", "B1", "B2")}
CHK["tongue_short_frames"] = {c["name"]: c["short"] for c in COWS if c.get("short")}
CHK["tongue_dropped_strokes"] = {c["name"]: c["dropped"] for c in COWS if c.get("dropped")}
CHK["tongue_trimmed_strokes"] = {c["name"]: c["trimmed"] for c in COWS if c.get("trimmed")}
CHK["tongue_air_frames"] = {c["name"]: c["air"] for c in COWS if c.get("air")}   # full-out frames whose tip misses its surface by > 2.5 cm
CHK["tongue_miss_max"] = {c["name"]: round(c["miss_max"], 3) for c in COWS if "miss_max" in c}
# user: "the camera must see him with no rails in the way" - rays from the lens to H's face / chest, f60-107
RAILS_H = []
for f in range(60, NF + 1, 3):
    upd(f); h_pose(f); bpy.context.view_layer.update(); L_ = cam.matrix_world.translation.copy()
    for P_ in (face_pt(f, 0.5, 0.0, 0.0), h_root(f) + Vector((0, 0, 0.55))):
        d_ = P_ - L_; ok_, loc_, nrm_, idx_, ob_, mx_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), L_, d_.normalized(), distance=d_.length - 0.1)
        if ok_ and ob_ is not None and ob_.name.startswith(("fence", "lamp_post")): RAILS_H.append((f, ob_.name))
CHK["rails_in_front_of_H"] = RAILS_H
CHK["tongue_rerouted_frames"] = {c["name"]: c["rerouted"] for c in COWS if c.get("rerouted")}
CHK["static_hits"] = {r["f"]: r["hit_static"] for r in rows if r["hit_static"]}
CHK["cow_hits"] = {r["f"]: r["hit_cow"] for r in rows if r["hit_cow"]}
CHK["card_hits"] = {r["f"]: r["hit_card"] for r in rows if r["hit_card"]}
CHK["still"] = {r["f"]: r["still"] for r in rows if r["still"]}
if rows:
    CHK["min_gap"] = {n: min(r.get("gap_" + n, 9) for r in rows) for n in ("c1", "c4", "c2", "c5")}
    CHK["cam_min"] = dict(cow=min(r["cam_cow"] for r in rows), static=min(r["cam_static"] for r in rows), fence=min(r["cam_fence"] for r in rows), card=min(r["cam_card"] for r in rows))
CHK["tongue_max_stretch"] = {c["name"]: max([s_[2] for s_ in c["strokes"]] + [0]) for c in COWS if c["strokes"]}
CHK["tongue_clamped_frames"] = {c["name"]: c["clamped"] for c in COWS if c["clamped"]}
CHK["tongue_clamp_worst"] = {c["name"]: [round(c["clampd"], 3), c.get("clamp_at")] for c in COWS if c.get("clampd")}
CHK["placement"] = {c["name"]: dict(heading=round(c["heading"], 1), pitch=round(c["p0"], 2), at=[round(v, 2) for v in c["top"].location], nod=round(c.get("n0", 0.0), 2), muzzle=c.get("muzzle"), gap=c.get("fit_gap"), miss=c.get("fit_err")) for c in COWS if "fit_gap" in c}
CHK["herd_live"] = len(HERD); CHK["cows_total"] = len(COWS)
cp = os.path.join(HERE, "dbg", "s1b_checks_%s.json" % os.path.basename(OUT.rstrip("/\\")))
json.dump(dict(CHK, camera_rows=cam_rows, rows=rows), open(cp, "w"), indent=1)
log("CHECKS -> %s" % cp)
for k_ in ("camera", "static_hits", "cow_hits", "card_hits", "still", "min_gap", "cam_min", "tongue_max_stretch", "tongue_clamped_frames", "tongue_clamp_worst",
           "tongue_short_frames", "tongue_dropped_strokes", "tongue_trimmed_strokes", "tongue_air_frames", "tongue_miss_max", "rails_in_front_of_H", "muzzle_max_while_licking", "c4_behind_card_min", "bellower_occlusion_f22_38", "settle", "placement", "notes"): log(k_, CHK.get(k_))
