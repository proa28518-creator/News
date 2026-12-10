"""01 salted cows r3d: shot 13 (the gate kick) as a RIGGED clip - the user's demo of the new rig.
blender -b --factory-startup -P anim_s13_rig.py -- --out DIR [--samples 24] [--pct 60] [--frames 1-96 | 1,30,50] [--fast]
User (2026-11-29): "when he kicks down the gate you see him kick down the gate"; "his leg is bent the wrong way, he should
still move like a human"; "you don't have to make it blow up" (no splinters); "their limbs are way too thin"; "their clothes
should move when they move, especially the coattails"; "when he is walking his legs should always be in front of his coat tail".
  f  1-18  HE strides up to the gate (two steps), the hands watch from the side
  f 18-28  wind-up: sinks on the standing leg, kicking knee comes up and forward, leans back, arms out for balance
  f 28-32  KICK: the boot shoots out flat into the gate's free end (knee leads, the leg straightens - a human front kick)
  f 32-54  the gate tips over away from him, slow then fast, and SLAMS flat (f54), a little dust puff, small bounce
  f 54-96  HE dusts his hands, turns his grin to us and tips his hat; the hands cheer, clap and point
The camera drifts slowly in and round (never still, never cut), a small jolt at the slam. Flicker lock: fixed seed, no mblur."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
from shots import SHOTS

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "clips", "s13_r3d")))
SPP = int(arg("--samples", "24")); PCT = int(arg("--pct", "60"))
NF = 96; FPS = 24
fr = arg("--frames", "1-%d" % NF)
FRAMES = list(range(int(fr.split("-")[0]), int(fr.split("-")[1]) + 1)) if "-" in fr else [int(t) for t in fr.split(",")]
sh = SHOTS[13]; t0 = time.time()

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a_, b_, t): return a_ + (b_ - a_) * t

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF

cd = sh["cam"]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24.0; cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
cam.rotation_mode = "QUATERNION"; cam.location = Vector(cd["loc"]); cam.rotation_quaternion = (Vector(cd["at"]) - cam.location).to_track_quat("-Z", "Y")
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6; cam.data.dof.aperture_blades = 7
sc.frame_set(1); bpy.context.view_layer.update()

opt = dict(sh["opt"]); opt["cam"] = cam; opt["gate_fall"] = 0.0; opt["kick_at"] = None   # the gate is upright; he kicks it over live
W = S.SETS[sh["set"]](**opt); S.one_shadow_check()
gz = W["gz"]; key = W["key"] or S.empty("fire_key", (0, -20, 20))
print("set built %.1fs" % (time.time() - t0), flush=True)
def gz3(p): return Vector((p.x, p.y, gz(p.x, p.y)))

# ---------------------------------------------------------------- staging (world): the kick lands on the gate's free end
CONTACT = Vector((1.5, -0.07, 0.66))
FWD0 = Vector((-3.0, 2.8, 0)).normalized(); SR = Vector((FWD0.y, -FWD0.x, 0))   # the shot's view direction; screen right (he kicks toward it)
ROOT_K = CONTACT - SR * 0.66; ROOT_K.z = 0                     # where he stands to kick
ROOT_0 = ROOT_K - SR * 1.05 - FWD0 * 0.25                      # where he starts, two strides back
fwd = FWD0
def cam_at(f):
    """r3d: close on HE (he is big in frame), eye level, the gate's free end beside him; a slow drift in and round"""
    u = ease((f - 1) / (NF - 1))
    T = Vector((ROOT_K.x, ROOT_K.y, 0)) + SR * 0.2 + Vector((0, 0, 0.8))
    T = T.lerp(T + SR * 0.2 + FWD0 * 0.5 - Vector((0, 0, 0.08)), ease((f - 34) / 26.0))   # follows the gate down a touch
    a_ = math.radians(lerp(-9.0, 5.0, u)); d_ = Vector((FWD0.x * math.cos(a_) - FWD0.y * math.sin(a_), FWD0.x * math.sin(a_) + FWD0.y * math.cos(a_), 0))
    loc = T - d_ * lerp(3.4, 2.95, u) + Vector((0, 0, 0.42))
    if f >= 54:   # the slam jolts the camera (damped)
        k = math.exp(-(f - 54) / 4.0); loc = loc + Vector((0, 0, 0.03 * k * math.sin((f - 54) * 2.3)))
    return loc, T
ROOT_K = gz3(ROOT_K); ROOT_0 = gz3(ROOT_0)
H2_AT = gz3(Vector((-0.35, -0.55, 0))); H1_AT = gz3(Vector((-1.75, -0.3, 0)))   # the hands further back, by the gate's hinge end, in frame

# ---------------------------------------------------------------- the gate: tips over away from him, slams flat, bounces
leaf = bpy.data.objects["gate_leaf"]
def fall_at(f):
    if f < 31: return 0.0
    if f < 34: return math.radians(5.0) * ease((f - 31) / 3.0)            # the boot shoves it off plumb
    if f < 54: t = (f - 34) / 20.0; return math.radians(5.0 + 82.0 * t * t)  # gravity takes it
    b = [(54, 87.0), (57, 80.0), (60, 86.5), (63, 84.0), (66, 86.0), (NF + 1, 86.0)]
    for (f0, a0), (f1, a1) in zip(b, b[1:]):
        if f < f1: return math.radians(lerp(a0, a1, ease((f - f0) / (f1 - f0))))
    return math.radians(86.0)
OPEN0 = leaf.rotation_euler.z
def pose_gate(f): leaf.rotation_euler = (-fall_at(f), 0.0, OPEN0)
# where the boot meets the boards as they tip (follows the board for a few frames, then he pulls back)
def board_pt(f):
    a_ = fall_at(f); r = CONTACT.z - gz(CONTACT.x, 0.0); return Vector((CONTACT.x, CONTACT.y + r * math.sin(a_), gz(CONTACT.x, 0.0) + r * math.cos(a_)))
# the landing dust: one low puff along the fallen boards, swelling and thinning out
S.smoke((0.2, 1.7, gz(0.2, 1.7)), height=0.7, width=1.4, density=0.0, color="#e2c89c", lean=(0.3, 0.4), name="slam_dust")
dust = bpy.data.objects["slam_dust"]; dmat = dust.active_material
dens_node = [n for n in dmat.node_tree.nodes if n.type == "MATH" and n.operation == "MULTIPLY" and not n.inputs[1].is_linked and abs(n.inputs[1].default_value) < 1e-9]
D0 = dust.scale.copy(); DL = dust.location.copy()
def pose_dust(f):
    t = (f - 53) / 30.0
    k = 0.0 if t <= 0 else (min(1.0, t * 5.0) * max(0.0, 1 - t) ** 1.4)
    for n in dens_node: n.inputs[1].default_value = 3.0 * k
    s_ = 0.7 + 0.5 * ease(t); dust.scale = (D0.x * s_, D0.y * s_, D0.z * (0.6 + 0.6 * ease(t))); dust.location = DL + Vector((0, 0.1 * ease(t), 0.15 * ease(t)))
    dust.hide_render = k <= 0.0

# ---------------------------------------------------------------- herd: live rigs, waiting behind (no frozen cows)
TC_KEEP = {"Walk": "Idle_2", "Gallop": "Idle"}
herd = [] if "--fast" in a else [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
hr = random.Random(11); live = 0
PEOPLE_AT = [Vector((p_.x, p_.y, 0)) for p_ in (ROOT_K, H1_AT, H2_AT)]
for e in herd:
    x, y, z = e.location; yaw = e.rotation_euler.z; s_ = e.scale.x
    parts = e.instance_collection.name.split("_"); seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    bpy.data.objects.remove(e, do_unlink=True)
    pv = Vector((x, y, 0))
    if any((pv - Vector((cam_at(f)[0].x, cam_at(f)[0].y, 0))).length < 3.0 for f in (1, 48, 96)): continue
    if any((pv - q).length < 1.4 for q in PEOPLE_AT): continue
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=TC_KEEP.get(act, act), frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        off = hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0])); st.repeat = 12; st.frame_start = 1 - off
    live += 1
for col in [c for c in bpy.data.collections if c.name.startswith("cowv_")]:
    for o in list(col.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in sh.get("cows", []):   # the two hero cows by the camera, looking on
    x, y = c["at"][:2]
    arm = TC.make_cow(seed=c["seed"], at=(x, y, gz(x, y)), yaw=math.radians(c.get("yaw", 0)), action=c.get("action", "Idle"), frame=c.get("frame", 1), skinny=1.0)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac); st.repeat = 12; st.frame_start = 1 - c.get("frame", 1)
print("herd live %d %.1fs" % (live, time.time() - t0), flush=True)

# ---------------------------------------------------------------- the people (rig/toonrig.py)
sys.path.insert(0, os.path.join(HERE, "rig"))
import toonrig as TR
FR = list(range(1, NF + 1))
for f in FR:   # the camera must be keyed before the rig solves (it reads the camera per frame)
    l_, t_ = cam_at(f); cam.location = l_; cam.rotation_quaternion = (t_ - l_).to_track_quat("-Z", "Y")
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)

HEh = 1.9
def he_root(f):
    u = ease((f - 2) / 16.0); p = ROOT_0.lerp(ROOT_K, u)
    p = p - SR * (0.06 * ease((f - 20) / 8.0) * (1 - ease((f - 30) / 4.0)))   # rocks back onto the standing leg for the wind-up
    return gz3(p)
he = TR.Toon("he", "he", HEh, key, cam, seed=3, root=he_root)

# ---- feet: world plants. L = standing leg, R = kicking leg. (frame list -> smooth moves with a lift arc)
def track(events, start):
    def fn(f):
        cur = start
        for (fl, fd, tgt, arc) in events:
            if f < fl: return cur
            tg = tgt(f) if callable(tgt) else tgt
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tg, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tg
        return cur
    return fn
sideL = -fwd * 0.07; sideR = fwd * 0.07   # feet a little apart in depth
FL0 = gz3(ROOT_0 + sideL - SR * 0.08); FR0 = gz3(ROOT_0 + sideR + SR * 0.08)
L_EV = [(5, 11, gz3(ROOT_0.lerp(ROOT_K, 0.55) + sideL + SR * 0.12), 0.12),       # stride 1
        (13, 18, gz3(ROOT_K + sideL - SR * 0.12), 0.1)]                          # plants the standing foot
CHAMBER = lambda f: Vector(he_root(f)) + SR * 0.26 + Vector((0, 0, 0.5))         # knee up in front, boot under the knee         # knee up, boot tucked under him
R_EV = [(1, 7, gz3(ROOT_0.lerp(ROOT_K, 0.3) + sideR + SR * 0.1), 0.1),            # first step
        (9, 15, gz3(ROOT_K + sideR + SR * 0.12), 0.1),                            # second step
        (19, 27, CHAMBER, 0.0),                                                   # chamber
        (27, 31, CONTACT, 0.0),                                                   # KICK
        (31, 37, board_pt, 0.0),                                                  # drives through as the gate gives
        (37, 46, gz3(ROOT_K + sideR + SR * 0.26), 0.12),                          # stamps back down, a step forward
        (70, 75, gz3(ROOT_K + sideR + SR * 0.2), 0.06),                           # shifts his weight, pleased
        ]
he.plant["L"] = track([(fl, fd, t, a_) for (fl, fd, t, a_) in L_EV] + [(70, 75, gz3(ROOT_K + sideL - SR * 0.02), 0.06)], FL0)
he.plant["R"] = track(R_EV, FR0)
K = he.key
K(1, pL=1, pR=1, dir=1, turn=0.75, fR=1, fL=0, eL=1, eR=1, kL=1, kR=1)
# STRIDE IN (f1-18): purposeful, chin up, toothpick grin; arms swinging opposite the legs
K(1, lean=6, tilt=-3, eo=0.75, ew=0.0, mo_open=0.05, mo_smile=0.55, mo_wide=1.1, mo_teeth=0.6, mo_asym=0.4, brow=-0.1)
for f, (ax, bx) in zip((1, 6, 11, 16), ((0.9, -0.7), (-0.5, 0.95), (0.95, -0.6), (0.2, -0.2))):
    K(f, aRx=0.55 + ax * 0.7, aRy=2.5 + 0.25 * abs(ax), aLx=-0.25 + bx * 0.7, aLy=2.5 + 0.25 * abs(bx))
for f in (3, 8, 13): K(f, hop=0.06, squash=1.03)
for f in (5, 10, 15): K(f, hop=0.0, squash=0.98)
# WIND-UP (f18-28): sinks on the standing leg, leans back, arms out for balance, squints, goes red
K(18, lean=4, squash=1.0, hop=0.0, tilt=0)
K(26, lean=-13, squash=0.93, hop=-0.04, tilt=-8, aRx=1.5, aRy=3.6, aLx=-1.6, aLy=3.9,
  eo=0.25, arc=0.2, ew=0.0, mo_open=0.08, mo_smile=0.5, mo_wide=1.3, mo_teeth=1.0, mo_asym=0.0, brow=-0.22, red=0.35, vein=1)
# KICK (f28-32): explodes into it - the leg snaps out, the body leans hard back, arms fling, a yell
K(31, lean=-24, squash=1.07, hop=0.04, tilt=-12, aRx=1.7, aRy=4.4, aLx=-2.0, aLy=3.5,
  eo=0.0, arc=0.8, mo_open=0.85, mo_smile=-0.1, mo_wide=1.05, mo_teeth=0.0, brow=-0.25, red=0.5)
K(36, lean=-20, tilt=-6, aRx=1.6, aRy=4.2, aLx=-1.9, aLy=3.4)
# WATCH IT FALL (f37-54): back on both feet, eyes pop as it goes over, mouth an O, leaning toward it
K(40, lean=6, squash=1.0, hop=0.0, tilt=4, aRx=0.9, aRy=3.0, aLx=-0.6, aLy=3.2,
  eo=1.0, ew=0.9, arc=0.0, mo_open=0.45, mo_smile=0.0, mo_wide=0.55, brow=0.15, brow_lift=0.08, red=0.2, vein=0, look=0.8)
K(50, lean=12, tilt=8, eo=1.0, ew=1.0, mo_open=0.55, mo_wide=0.5)
# SLAM (f54): flinches, hat jumps, then a huge pleased grin
K(53, squash=1.0, hop=0.0, hat_lift=0.0)
K(56, squash=1.1, hop=0.16, hat_lift=0.3, hat_tilt=-8, eo=1.0, ew=1.0, mo_open=0.6, brow=0.2, brow_lift=0.12)
K(60, squash=0.95, hop=0.0, hat_lift=0.04, hat_tilt=3)
K(63, hat_lift=0.0, hat_tilt=0.0, eo=0.0, arc=0.9, ew=0.0, mo_open=0.4, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, brow=0.04, brow_lift=0.0, red=0.08, look=0.5)
# DUSTS OFF HIS HANDS (f60-72): quick brisk brushes, smug
for i, f in enumerate(range(60, 73, 3)):
    # r3d v3: brushes happen out in front of him (his facing side), never across his chest
    K(f, aRx=1.25 + (0.2 if i % 2 else -0.1), aRy=3.3 + (0.12 if i % 2 else -0.08), aLx=1.05 + (-0.2 if i % 2 else 0.1), aLy=3.35 + (-0.1 if i % 2 else 0.1))   # far arm stays behind his body
# TURNS TO US (f72-96): faces the lens, chest out, one hand on the hip, tips the hat with the other, sly wink-ish grin
K(72, turn=0.75, look=0.5, lean=6)
K(80, turn=0.15, look=0.0, lean=-6, squash=1.05, tilt=-6, aLx=-0.95, aLy=2.55, fL=0, eL=1, aRx=1.0, aRy=4.6,
  eo=0.5, arc=0.2, mo_open=0.2, mo_smile=0.95, mo_wide=1.15, mo_teeth=1.0, mo_asym=0.5, brow=-0.04, brow_lift=0.06)
K(85, aRx=0.75, aRy=6.15, fR=1, hat_tilt=-10, hat_lift=0.06, tilt=-10, eo=0.35, brow_lift=0.12)    # finger to the brim
K(89, aRx=1.3, aRy=5.4, hat_tilt=0.0, hat_lift=0.0, tilt=-4, brow_lift=0.0)
K(94, aRx=1.15, aRy=2.6, fR=0, eo=0.45, mo_open=0.15)
K(96, tilt=-2)

# ---- the two farm hands, each with its own beat
h1 = TR.Toon("hand1", "hand1", 1.85, key, cam, seed=11, root=lambda f: gz3(H1_AT))
h2 = TR.Toon("hand2", "hand2", 1.85, key, cam, seed=23, root=lambda f: gz3(H2_AT))
k = h1.key   # arms folded, sceptical -> leans in -> jumps, both arms up cheering -> claps
k(1, fL=1, fR=1, aLx=0.65, aLy=3.05, aRx=-0.35, aRy=3.0, eo=0.6, mo_smile=-0.15, mo_asym=-0.4, brow=-0.06, tilt=-6, lean=-3, look=0.7)
k(22, lean=6, tilt=4, eo=0.9, ew=0.3, mo_open=0.12, mo_wide=0.6, mo_smile=0.0, brow=0.06)
k(32, eo=1.0, ew=0.8, mo_open=0.4, brow=0.14, brow_lift=0.06, lean=9)
k(54, hop=0.0, squash=1.0, lLy=0.0, lRy=0.0, aLx=0.65, aLy=3.05, aRx=-0.35, aRy=3.0, fL=1, fR=1)
k(58, hop=0.34, squash=1.12, lLy=0.3, lRy=0.26, aLx=-1.5, aLy=6.6, aRx=1.6, aRy=6.7, fL=0, fR=0,
  eo=0.0, arc=1.0, ew=0.0, mo_open=0.7, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.08, brow_lift=0.0, look=0.0, tilt=-8, lean=-4)
k(62, hop=0.0, squash=0.92, lLy=0.0, lRy=0.0); k(65, squash=1.02)
for i, f in enumerate(range(66, 97, 4)):   # clapping, rocking with laughter
    op = i % 2 == 0
    k(f, aLx=-0.55 if op else 0.08, aRx=0.75 if op else 0.2, aLy=4.0, aRy=4.05, fL=1, fR=1, tilt=-6 + (5 if op else -3), mo_open=0.65 if op else 0.45)
k = h2.key   # chewing his stalk, hands on hips -> jaw drops -> fist pumps, whooping
k(1, aLx=-0.85, aLy=2.55, aRx=1.05, aRy=2.55, eo=0.75, mo_smile=0.4, mo_wide=0.8, mo_teeth=0.6, mo_asym=-0.3, tilt=4, lean=2, look=0.6)
for i, f in enumerate(range(1, 34, 4)): k(f, mo_open=0.12 if i % 2 else 0.02, tilt=4 + (2 if i % 2 else -1))
k(36, eo=1.0, ew=1.0, mo_open=0.7, mo_smile=-0.1, mo_wide=0.55, mo_teeth=0.0, brow=0.18, brow_lift=0.1, lean=-4)
k(54, squash=1.0, hop=0.0)
k(57, eo=0.0, arc=1.0, mo_open=0.6, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, brow=0.06, brow_lift=0.0, squash=1.08, hop=0.12, lLy=0.12, look=0.0)
for i, f in enumerate(range(60, 97, 6)):   # fist pumps
    up = i % 2 == 0
    k(f, aRx=1.25, aRy=6.3 if up else 4.7, fR=0, hop=0.08 if up else 0.0, lLy=0.1 if up else 0.0, squash=1.06 if up else 0.97, tilt=-10 if up else -4, mo_open=0.7 if up else 0.45)
for t_ in (h1, h2): t_.key(1, dir=1)
# ---- r3e (user: "on the opposite side of the bank, add something"): folk working the far bank, each with a beat on the slam
FISH_AT = gz3(Vector((-19.0, 26.9, 0))); WASH_AT = gz3(Vector((-28.2, 31.9, 0))); WAG_AT = gz3(Vector((-23.6, 31.4, 0)))
fx = TR.Toon("fisher", "hand3", 2.15, key, cam, seed=31, root=lambda f: FISH_AT)
wx = TR.Toon("washer", "e4", 2.1, key, cam, seed=37, root=lambda f: WASH_AT)
gx = TR.Toon("wagoner", "e9", 2.15, key, cam, seed=43, root=lambda f: WAG_AT)
k = fx.key   # fishing off the bank, rod held out over the water -> the slam makes him jump, hat pops -> laughs, back to his line
k(1, dir=-1, turn=0.75, fL=0, fR=1, aRx=-0.75, aRy=3.2, aLx=-0.55, aLy=3.0, eo=0.5, mo_smile=0.25, mo_wide=0.8, look=-0.4, lean=4)
for i, f in enumerate(range(1, 50, 12)): k(f + 6, aRy=3.3 if i % 2 else 3.1, tilt=2 if i % 2 else -1)
k(53, hop=0.0, squash=1.0, hat_lift=0.0); k(56, hop=0.22, squash=1.1, hat_lift=0.28, eo=1.0, ew=1.0, mo_open=0.6, mo_smile=0.0, look=0.7, brow=0.14)
k(61, hop=0.0, squash=0.95, hat_lift=0.0); k(68, eo=0.0, arc=1.0, ew=0.0, mo_open=0.5, mo_smile=1.0, mo_wide=1.1, mo_teeth=1.0, brow=0.04, tilt=-6)
k(84, eo=0.5, arc=0.0, mo_open=0.05, mo_smile=0.4, look=-0.4, tilt=1)
k = wx.key   # pegging washing on the line -> spins round at the slam -> waves a shirt-free arm, whooping
k(1, dir=1, turn=0.0, fL=1, fR=1, aLx=-0.5, aLy=5.1, aRx=0.55, aRy=5.2, eo=0.7, mo_smile=0.2, look=0.3)
for i, f in enumerate(range(4, 52, 8)): k(f, aRx=0.55 + (0.2 if i % 2 else 0.0), aRy=5.2 + (0.15 if i % 2 else 0.0), tilt=-2 if i % 2 else 2)
k(54, hop=0.0); k(57, hop=0.2, squash=1.1, eo=1.0, ew=1.0, mo_open=0.65, mo_smile=0.0, brow=0.15, look=-0.6, aLx=-0.75, aLy=4.0, aRx=0.8, aRy=4.0)
k(61, hop=0.0, squash=0.96); k(64, eo=0.0, arc=1.0, ew=0.0, mo_open=0.55, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.05)
for i, f in enumerate(range(64, 97, 5)): k(f, aRx=1.05 if i % 2 else 0.7, aRy=6.1 if i % 2 else 5.6, aLx=-0.7, aLy=2.7, fR=0, tilt=-6 if i % 2 else -2)
k = gx.key   # leaning on the wagon wheel, arms folded -> jumps -> claps along
k(1, dir=1, turn=0.0, fL=1, fR=1, aLx=0.6, aLy=3.0, aRx=-0.35, aRy=2.95, eo=0.55, mo_smile=0.1, mo_asym=0.4, lean=8, look=-0.3)
k(54, hop=0.0, lean=8); k(57, hop=0.25, squash=1.1, lean=-2, eo=1.0, ew=1.0, mo_open=0.6, brow=0.15, aLx=-1.0, aLy=5.8, aRx=1.0, aRy=5.9, fL=0, fR=0)
k(62, hop=0.0, squash=0.95); k(65, eo=0.0, arc=1.0, ew=0.0, mo_open=0.55, mo_smile=1.0, mo_wide=1.1, mo_teeth=1.0)
for i, f in enumerate(range(66, 97, 4)):
    op = i % 2 == 0; k(f, aLx=-0.5 if op else 0.05, aRx=0.6 if op else 0.15, aLy=4.0, aRy=4.0, fL=1, fR=1, tilt=-5 + (4 if op else -2))
TOONS = [he, h1, h2, fx, wx, gx]
# the fisherman's rod + line (ink-black, like the stick limbs)
def _stick(nm, r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=1.0, location=(0, 0, 0.5)); o = bpy.context.active_object; o.name = nm
    bpy.ops.object.transform_apply(location=True); o.data.materials.append(TR.ink_mat()); return o
ROD = _stick("rod", 0.022); LINE = _stick("rod_line", 0.006); WZ = W["a"]["water_z"]
def pose_rod(f):
    b0 = fx.hands["R"].matrix_world.translation.copy()
    tip = gz3(Vector((-21.4, 24.6, 0))) + Vector((0, 0, 1.9 + 0.06 * math.sin(f * 0.5) + (0.25 * math.exp(-(f - 55) / 5.0) if f >= 55 else 0.0)))
    for o, a_, b_ in ((ROD, b0, tip), (LINE, tip, Vector((tip.x - 0.2, tip.y - 0.4, WZ)))):
        d = b_ - a_; o.location = a_; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.scale = (1, 1, d.length)
for t_ in TOONS: t_.solve(FR)
FACEPNG = TR.paint_faces(TOONS, FR)
print("rig + faces %.1fs" % (time.time() - t0), flush=True)

# r3e (user: "make sure you're adding realistic motion blur... don't be crazy with it"): 3 instants in a 0.4-frame shutter,
# averaged in linear light (--mblur 0 = off). The flicker lock still holds: fixed seed, same samples every frame.
MB_SUBS = (-0.2, 0.0, 0.2) if arg("--mblur", "1") != "0" else (0.0,)
MB_SPP = max(8, int(round(SPP * 0.45))) if len(MB_SUBS) > 1 else None
MB_TRACK = TR.toon_track(TOONS)   # r3e v7: more instants on fast moves so blur smears instead of ghosting
os.makedirs(OUT, exist_ok=True)
for f in FRAMES:
    sc.frame_set(f); pose_gate(f); pose_dust(f)
    loc, at = cam_at(f); hp = he_root(f)
    cam.data.dof.focus_distance = (Vector((hp.x, hp.y, 0.9)) - loc).dot((at - loc).normalized())
    def pose_all(f_, sub):
        pose_gate(f_ + sub); pose_dust(f_ + sub)
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        bpy.context.view_layer.update(); pose_rod(f_ + sub)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, MB_SUBS, MB_SPP, MB_TRACK)   # r3e: real shutter motion blur
    print("frame %d  %.1fs" % (f, time.time() - t0), flush=True)
print("DONE", flush=True)
