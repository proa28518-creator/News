"""01 salted cows r4 (Rick mix, 2026-11-30): the ranch shots after the dump, each its own clip; hard cuts between clips
land on an action (rick-match/study_camera: he cuts ~14x/min on actions, the camera already moving; never a smear).
blender -b --factory-startup -P anim_r4_ranch.py -- --shot B|C --out DIR [--samples 14] [--pct 40] [--frames a-b,c] [--mblur 0]

B  campfire, voice 5.00-9.00 s (96 f). Opens on an insert of the bubbling pot, PULLS BACK through the steam to the hands
   howling round the fire, travels to hand2 who leaps up yelling "Salt? You'll drive 'em crazy!" (5.40-7.55), then on
   "And he did" (8.25) races across the fire to HIM - toothpick, one eyebrow up, the slow sly grin.
C  night pen, voice 9.00-13.45 s (107 f). "All night they bellowed and licked everything... even the cowhands."
   Opens tight on a tongue dragging up a fence post, pulls back and trucks along the fence past a cow bellowing at the moon,
   pushes in on a cow licking the tipped barrow, travels on to a cowhand dozing against a post - a cow licks his whole face,
   he jolts awake, hat flying (12.95)."""
import bpy, os, sys, math, random, time
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import toonrig as TR
import r4lib as R4

FPS = 24
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
SHOT = arg("--shot", "B")
CFG = {"B": dict(t0=5.00, t1=9.00, time="campfire", herd_mode="bellow", tlapse=True),
       "C": dict(t0=9.00, t1=13.45, time="night", herd_mode="bellow", tlapse=False)}[SHOT]
NF = int(round((CFG["t1"] - CFG["t0"]) * FPS))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "clips", "r4", "s1" + SHOT.lower())))
SPP = int(arg("--samples", "14")); PCT = int(arg("--pct", "40"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
def vf(t): return int(round((t - CFG["t0"]) * FPS)) + 1     # voice second -> clip frame
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
t0 = time.time()

bpy.ops.wm.read_factory_settings(use_empty=True)
# s1b (DIRECTION_S1B_V1 s5): the 1a barrow (cart (1.6, 3.6), rot -20), no salt=0.45 pile, lamp post by the sleeper, 24 cows
C_OPT = dict(time="night", campfire_on=False, barrow="anim", wagon_load=0.0, cart=(1.6, 3.6), cart_rot=-20.0, herd_n=24,
             herd_mode="bellow", lantern_at=(0.0, -3.72, 95.0))   # v2: post visible top-left at f79-107, arm north, lantern over the pen
CACHE = R4.set_cache_path(HERE, "ranch_%s_set" % SHOT, SHOT, CFG, *((("s1b_v2", sorted(C_OPT.items())),) if SHOT == "C" else ()))
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); print("set cache hit", os.path.basename(CACHE), flush=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.use_persistent_data = True; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7

# ---------------------------------------------------------------- camera path first (the set keeps clutter off it)
CX, CY = S.CAMP
if SHOT == "B":
    PATH = R4.CamPath([
        (1,  (CX + 0.55, CY - 0.75, 0.95), (CX + 0.05, CY + 0.05, 0.62), 40),          # insert: the pot bubbling over the flames
        (16, (CX - 0.6, CY - 3.4, 1.55), (CX - 0.3, CY + 1.6, 1.25), 30),              # PULL BACK through the steam: the hands howling
        (24, (CX - 1.0, CY - 2.6, 1.6), (CX - 0.3, CY + 2.0, 1.35), 32),
        (32, (CX - 1.35, CY - 1.0, 1.7), (CX - 0.1, CY + 2.3, 1.55), 40),             # r4 t2: from the LEFT - HE no longer blocks hand2
        (62, (CX - 1.15, CY - 0.45, 1.72), (CX - 0.1, CY + 2.3, 1.62), 45),           # slow push while he yells
        (72, (CX - 0.2, CY - 1.9, 1.7), (CX + 0.1, CY + 1.9, 1.5), 34),               # pulls out a touch: everyone cracking up
        (82, (CX + 2.75, CY - 0.4, 1.6), (CX + 0.26, CY + 1.3, 1.45), 42),             # "And he did": races across the fire to HIM
        (96, (CX + 2.2, CY - 0.05, 1.58), (CX + 0.26, CY + 1.3, 1.5), 50)])            # push in on the sly grin
else:   # s1b v2 (user 2026-12-01: H sits on the ground INSIDE the pen): ONE continuous move - eye level on c1 at the cap, eased pull-out to the
        # f36 wide, 'licked' push-in (<12 deg pan), then forward OVER the fence (z 2.0 at the rail, 0.6 m clear) and down into the pen to
        # H dozing on his feet at the barrow wheel (31 mm, full body), follows him down onto his butt (f91-98) and settles on him sitting with the hat beside him. Planner seg.py anchors f1/36/54/67/81/96/107: peak 0.48 fw/s, top <= 22.7 deg
    PATH = R4.FlowCamL([
        (1, (2.020,-4.400,1.660), (2.620,-2.860,1.520), 35.00),
        (3, (2.009,-4.429,1.671), (2.619,-2.849,1.524), 34.86),
        (5, (1.989,-4.482,1.690), (2.616,-2.827,1.530), 34.61),
        (7, (1.961,-4.556,1.717), (2.613,-2.790,1.538), 34.26),
        (9, (1.926,-4.649,1.750), (2.610,-2.734,1.545), 33.82),
        (11, (1.885,-4.757,1.790), (2.608,-2.652,1.548), 33.31),
        (13, (1.839,-4.878,1.834), (2.607,-2.540,1.547), 32.73),
        (15, (1.789,-5.010,1.881), (2.607,-2.389,1.538), 32.11),
        (17, (1.737,-5.148,1.932), (2.609,-2.194,1.517), 31.46),
        (19, (1.682,-5.291,1.984), (2.611,-1.948,1.484), 30.78),
        (21, (1.627,-5.436,2.036), (2.612,-1.650,1.434), 30.09),
        (23, (1.573,-5.580,2.088), (2.613,-1.297,1.368), 29.41),
        (25, (1.520,-5.720,2.139), (2.612,-0.892,1.283), 28.75),
        (27, (1.469,-5.853,2.188), (2.608,-0.443,1.181), 28.12),
        (29, (1.422,-5.978,2.233), (2.599,0.036,1.066), 27.53),
        (31, (1.380,-6.090,2.274), (2.588,0.525,0.941), 26.99),
        (33, (1.343,-6.188,2.309), (2.573,0.997,0.816), 26.53),
        (35, (1.312,-6.267,2.338), (2.557,1.419,0.701), 26.15),
        (36, (1.300,-6.300,2.350), (2.550,1.600,0.650), 26.00),
        (37, (1.313,-6.263,2.348), (2.511,1.620,0.646), 26.27),
        (39, (1.347,-6.171,2.342), (2.415,1.670,0.637), 26.94),
        (41, (1.387,-6.060,2.335), (2.300,1.728,0.627), 27.75),
        (43, (1.433,-5.934,2.327), (2.174,1.791,0.615), 28.66),
        (45, (1.482,-5.798,2.318), (2.041,1.855,0.602), 29.65),
        (47, (1.534,-5.658,2.309), (1.907,1.918,0.589), 30.67),
        (49, (1.585,-5.517,2.300), (1.778,1.978,0.577), 31.69),
        (51, (1.634,-5.382,2.292), (1.657,2.032,0.565), 32.68),
        (53, (1.679,-5.257,2.284), (1.548,2.079,0.555), 33.58),
        (54, (1.700,-5.200,2.280), (1.500,2.100,0.550), 34.00),
        (55, (1.716,-5.038,2.260), (1.557,2.020,0.554), 34.04),
        (57, (1.750,-4.684,2.216), (1.672,1.871,0.565), 34.11),
        (59, (1.787,-4.306,2.169), (1.783,1.750,0.576), 34.20),
        (61, (1.825,-3.924,2.121), (1.884,1.665,0.589), 34.28),
        (63, (1.861,-3.558,2.076), (1.972,1.616,0.601), 34.36),
        (65, (1.893,-3.226,2.034), (2.044,1.598,0.611), 34.44),
        (67, (1.920,-2.950,2.000), (2.100,1.600,0.620), 34.50),
        (69, (1.978,-2.710,1.928), (2.164,1.477,0.742), 33.96),
        (71, (2.050,-2.408,1.837), (2.241,1.361,0.863), 33.28),
        (73, (2.131,-2.072,1.737), (2.323,1.279,0.962), 32.52),
        (75, (2.213,-1.730,1.634), (2.403,1.240,1.029), 31.76),
        (77, (2.289,-1.411,1.538), (2.477,1.242,1.065), 31.04),
        (79, (2.354,-1.141,1.457), (2.538,1.268,1.079), 30.43),
        (81, (2.400,-0.950,1.400), (2.580,1.300,1.080), 30.00),
        (83, (2.389,-0.950,1.385), (2.558,1.300,1.062), 29.83),
        (85, (2.375,-0.950,1.365), (2.529,1.301,1.037), 29.61),
        (87, (2.357,-0.950,1.341), (2.495,1.301,1.008), 29.34),
        (89, (2.338,-0.950,1.314), (2.456,1.301,0.975), 29.05),
        (91, (2.318,-0.950,1.287), (2.416,1.301,0.941), 28.74),
        (93, (2.298,-0.950,1.259), (2.376,1.301,0.908), 28.43),
        (95, (2.279,-0.950,1.232), (2.338,1.300,0.875), 28.14),
        (96, (2.270,-0.950,1.220), (2.320,1.300,0.860), 28.00),
        (97, (2.255,-0.936,1.207), (2.298,1.300,0.841), 28.00),
        (99, (2.224,-0.909,1.182), (2.254,1.300,0.804), 28.00),
        (101, (2.193,-0.882,1.156), (2.210,1.299,0.768), 28.00),
        (103, (2.162,-0.855,1.131), (2.166,1.299,0.732), 28.00),
        (105, (2.131,-0.827,1.105), (2.123,1.300,0.696), 28.00),
        (107, (2.100,-0.800,1.080), (2.080,1.300,0.660), 28.00),
    ])

# ---------------------------------------------------------------- the set
opt = dict(time=CFG["time"], campfire_on=(SHOT == "B"), salt=(1.0 if SHOT == "B" else 0.45), herd_n=50 if SHOT == "B" else 45, herd_mode=CFG["herd_mode"], cam=cam)
if SHOT == "C": opt = dict(C_OPT, cam=cam)
l_, at_, n_ = (PATH.at(1) if PATH else ((-1.0, -2.5, 1.45), (-4.2, -0.8, 1.0), 32))
cam.location = Vector(l_); cam.rotation_quaternion = (Vector(at_) - Vector(l_)).to_track_quat("-Z", "Y"); cam.data.lens = n_
if CACHED: W = dict(gz=S.corral_gz, key=bpy.data.objects.get(sc.get("r4_key", "")))
else: W = S.SETS["corral"](**opt); S.one_shadow_check(); R4.save_set_cache(CACHE, W["key"])
if "--eevee" in a: R4.use_eevee()
gz = W["gz"]; key = W["key"] or S.empty("fire_key", (CX, CY - 20, 20))
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
print("set built %.1fs" % (time.time() - t0), flush=True)

HERO = []   # (arm, seed) of the hero cows (their heads feed the blur tracker); shot C fills it in s1b_c_stage.py

PATH.key_camera(cam, range(1, NF + 1))

# ---------------------------------------------------------------- the camera-only sky: drift (+ a time-lapse rush for B)
SKYROT = None; w = sc.world
if w and w.use_nodes:
    N = w.node_tree.nodes; L = w.node_tree.links
    env = next((n for n in N if n.type == "TEX_ENVIRONMENT"), None)
    if env:
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc = next(n for n in N if n.type == "TEX_COORD"); L.new(tc.outputs["Generated"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: L.new(env2.outputs["Color"], lk.to_socket)
        R0 = mp2.inputs["Rotation"].default_value[2]
        def SKYROT(f):
            t = (f - 1) / FPS; r = math.radians(1.4) * t
            if CFG["tlapse"]: r += math.radians(34.0) * (1 - (1 - ease(t / 1.6))) - math.radians(34.0)
            mp2.inputs["Rotation"].default_value[2] = R0 + r

# ---------------------------------------------------------------- the herd: live rigs near the camera, the rest as built
herd = [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")] if SHOT == "B" else []   # C: s1b_c_stage.py
cam_pts = [PATH.at(f)[0] for f in range(1, NF + 1, 6)]; hr = random.Random(11); live = 0
herd.sort(key=lambda e: min((Vector((e.location.x, e.location.y, 0)) - Vector((p.x, p.y, 0))).length for p in cam_pts))
hero_pts = [R4.top_of(arm).location.copy() for arm, _ in HERO]
for e in herd:
    x, y, z = e.location; pv = Vector((x, y, 0))
    parts = e.instance_collection.name.split("_")
    try: seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    except Exception: continue
    near_cam = min((pv - Vector((p.x, p.y, 0))).length for p in cam_pts)
    if near_cam < 2.4 or any((pv - Vector((h.x, h.y, 0))).length < 1.8 for h in hero_pts):
        bpy.data.objects.remove(e, do_unlink=True); continue
    if live >= int(arg("--maxcows", "16")): continue
    yaw = e.rotation_euler.z; s_ = e.scale.x; bpy.data.objects.remove(e, do_unlink=True)
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=act, frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        st.repeat = 40; st.frame_start = 1 - hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0]))
    live += 1
print("herd live %d %.1fs" % (live, time.time() - t0), flush=True)

# ---------------------------------------------------------------- the people: hand-keyed, never still
TOONS = []
def toon(name, role, h, at_xy, seed, z=0.0):
    P_ = gz3(at_xy) + Vector((0, 0, z)); t_ = TR.Toon(name, role, h, key, cam, seed=seed, root=(lambda f, P_=P_: P_)); TOONS.append(t_); return t_
LAUGH = dict(eo=0.0, arc=1.0, ew=0.0, mo_open=0.6, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.05)
def howl(t_, f0, f1, per, lean0, side=1, knee=False):
    """rolling, wheezing laughter: shoulders heave, head thrown back and forward, never in step with anyone else"""
    i = 0
    for f in range(f0, f1 + per, per):
        up = i % 2 == 0; i += 1
        kk = dict(lean=lean0 + (10 if up else -4), tilt=side * (12 if up else -5), hop=0.06 if up else 0.0, squash=1.06 if up else 0.95,
                  mo_open=0.78 if up else 0.42)
        if knee: kk.update(lRy=0.9 if up else 0.0, lRx=1.0 if up else 0.42, aRx=1.15, aRy=2.0 if up else 3.2)
        t_.key(min(f, f1), **kk)
def talk(t_, fa, fb, base_open=0.15):
    for j, f in enumerate(range(fa, fb, 3)): t_.key(f, mo_open=0.8 if j % 2 == 0 else 0.3, mo_wide=0.9 if j % 2 == 0 else 1.1)
    t_.key(fb + 2, mo_open=base_open)

if SHOT == "B":
    h1 = toon("hand1", "hand1", 1.85, (CX - 1.7, CY + 1.5), 11)
    h2 = toon("hand2", "hand2", 1.9, (CX - 0.1, CY + 2.3), 23)
    h3 = toon("hand3", "hand3", 1.82, (CX + 1.5, CY + 1.3), 31)
    he = toon("he", "he", 1.9, (CX + 0.26, CY + 1.3), 3)
    # hand1: doubled over, then falls back laughing, pounding his thigh
    k = h1.key; k(1, dir=1, fL=1, fR=1, aLx=-0.55, aLy=1.4, aRx=0.9, aRy=1.4, lean=24, **LAUGH)
    howl(h1, 3, NF, 5, 20, side=1, knee=True)
    # hand2: laughing + pointing off at the pile, LEAPS up yelling (5.40-7.55), arms flung wide, then cracks up again
    k = h2.key; k(1, dir=-1, fL=0, fR=1, aLx=-1.7, aLy=4.4, aRx=0.5, aRy=3.0, lean=8, **LAUGH)
    howl(h2, 2, vf(5.3), 4, 6, side=-1)
    fa, fb = vf(5.40), vf(7.55)
    k(fa - 2, squash=0.9, hop=-0.08)
    k(fa + 2, squash=1.14, hop=0.28, lean=-6, eo=1.0, ew=0.7, arc=0.0, mo_smile=-0.05, mo_wide=1.0, mo_teeth=0.0, brow=-0.15, red=0.3,
      aLx=-1.9, aLy=5.6, aRx=1.9, aRy=5.8, fL=0, fR=0)
    k(fa + 6, squash=1.0, hop=0.0, lean=14, tilt=-8)
    k(fa + 18, aLx=-2.1, aLy=4.6, aRx=1.0, aRy=4.0, lean=18, tilt=6)            # "you'll drive 'em" - jabbing a finger
    k(fa + 26, aLx=-1.6, aLy=4.9, tilt=-4)
    k(fa + 34, aLx=-2.2, aLy=6.2, aRx=2.2, aRy=6.3, hop=0.16, squash=1.1, lean=-10, tilt=10)   # "CRAZY!" arms up
    k(fa + 40, hop=0.0, squash=0.96)
    talk(h2, fa, fb, 0.5)
    k(fb + 4, eo=0.0, arc=1.0, ew=0.0, mo_open=0.7, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.05, red=0.1, lean=26, aLx=-0.5, aLy=1.5, aRx=0.6, aRy=1.5, fL=1, fR=1)
    howl(h2, fb + 6, NF, 4, 22, side=-1)
    # hand3: slaps his knee, rocks back, wipes a tear, slaps again
    k = h3.key; k(1, dir=-1, **LAUGH); howl(h3, 1, NF, 6, -8, side=-1, knee=True)
    k(vf(7.0), aLx=-0.55, aLy=4.95, fL=1); k(vf(7.4), aLx=-0.9, aLy=3.2)
    # HE: quiet in the middle of it - toothpick, whittling; "And he did" (8.25): looks up at us, one brow, the sly grin
    k = he.key; k(1, dir=1, fL=1, fR=1, aLx=-0.6, aLy=3.1, aRx=0.75, aRy=3.0, eo=0.55, mo_open=0.03, mo_smile=0.35, mo_wide=1.05, mo_teeth=0.4, mo_asym=0.5, brow=-0.05, look=-0.6, lean=6)
    for i, f in enumerate(range(1, vf(8.1), 5)): k(f, aRx=0.75 + (0.12 if i % 2 else -0.05), aRy=3.0 + (0.15 if i % 2 else 0.0), tilt=3 if i % 2 else 1)   # whittling strokes
    fd = vf(8.25)
    k(fd - 3, look=-0.6, eo=0.55, tilt=1)
    k(fd + 3, look=0.0, eo=0.6, brow=-0.12, brow_lift=0.14, tilt=-6, lean=0, mo_smile=0.55, mo_asym=0.6)
    k(fd + 9, mo_smile=0.85, mo_open=0.06, mo_teeth=0.9, mo_wide=1.2, eo=0.45, aRx=0.55, aRy=4.6, fR=1, tilt=-8)   # plucks the toothpick out
    k(NF, mo_smile=0.95, eo=0.4, tilt=-10, brow_lift=0.18)
else:   # s1b: the night pen - props, relight, every cow live and acting, the sleeper, the checks
    exec(compile(open(os.path.join(HERE, "s1b_c_stage.py"), encoding="utf-8").read(), "s1b_c_stage.py", "exec"))
FR = list(range(1, NF + 1))
for t_ in TOONS: t_.solve(FR)
FACEPNG = TR.paint_faces(TOONS, FR)
print("toons %d + faces %.1fs" % (len(TOONS), time.time() - t0), flush=True)

# ---------------------------------------------------------------- render: real shutter only on real speed, never a smear
MB_SUBS = (-0.25, 0.0, 0.25) if arg("--mblur", "0") != "0" else (0.0,)
tt = TR.toon_track(TOONS)
def trk():
    pts = tt() + [arm.matrix_world @ arm.pose.bones["Head"].head for arm, _ in HERO]
    l_, a_, _ = PATH.at(sc.frame_current); return pts + [a_ + Vector(o) for o in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 0.5))]
os.makedirs(OUT, exist_ok=True)
if SHOT == "C": exec(compile(open(os.path.join(HERE, "s1b_c_render.py"), encoding="utf-8").read(), "s1b_c_render.py", "exec"))
for f in (FRAMES if SHOT == "B" else []):
    sc.frame_set(f)
    l_, a_, n_ = PATH.at(f); cam.data.lens = n_
    foc = a_; cam.data.dof.aperture_fstop = 2.8 if n_ >= 36 else 4.0
    cam.data.dof.focus_distance = max(0.3, (foc - l_).length)
    def pose_all(f_, sub):
        if SKYROT: SKYROT(f_ + sub)
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, MB_SUBS, SPP, trk, step=0.01, n_max=3)
    print("frame %d  %.1fs" % (f, time.time() - t0), flush=True)
print("DONE", flush=True)
