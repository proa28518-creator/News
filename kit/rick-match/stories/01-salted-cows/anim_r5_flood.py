"""01 salted cows r6 v11 - FLOOD (VO 60.54-68.04 s, 180 frames, section frame 1 = 60.54 s). Noon, the road out of town.
"Halfway down the road, six hundred cows lifted their tails at the same time, and the buyer watched his money splash all
over the street."  The user's beat list, exactly:
  f1-30    HIM behind the herd at the town end, driving the cows out of town (the v7 opening)
  f31      one hard cut to the FRONT of the line
  f31-106  one pull-back down the line; the tails go up ROW BY ROW (domino), front row first; lands on HIM, last in line
  f100-121 he freaks out (the take, held)
  f113-134 they ALL pee: jets from every cow arcing back toward him
  f128-180 the water rears into a HUGE wave (r5 look), crashes on him f139 and washes him away; the camera rides with him
blender -b --factory-startup -P anim_r5_flood.py -- --out DIR [--samples 8] [--pct 40] [--frames 1-180 | a,b,c] [--simonly]
Flicker lock: fixed seed, no motion blur, no adaptive sampling (sets.render_settings)."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import r4lib as R4
import r4crowd as RC
import toonrig as TR
import s2lib as L2
import s3lib as L3
import r5lib_flood as FL
from r5lib_flood import rx, drx, ease, smoother, sm, bump

FPS = 24; NF = 180
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
V14 = arg("--v14", "1") == "1"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r5_flood_test")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "40"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
TAG = os.path.basename(OUT.rstrip("/\\"))
T0 = time.time()
def log(*x): print("[flood %.0fs]" % (time.time() - T0), *x, flush=True)
CHK = dict(notes=[])

# ================================================================ set (cached) + camera object
bpy.ops.wm.read_factory_settings(use_empty=True)
BUILD_CAM = (2.6, -1.0, 1.6)
CACHE = R4.set_cache_path(HERE, "r5_flood_set", "v1", BUILD_CAM, open(os.path.join(HERE, "r5lib_flood.py"), "rb").read().split(b"# ================================================================ camera")[0])
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.use_persistent_data = True
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
cam.location = Vector(BUILD_CAM)
if CACHED:
    key = bpy.data.objects.get(sc.get("r4_key", "")) or bpy.data.objects.get("fire_key")
else:
    W = FL.build_set(cam); key = W["key"]; R4.save_set_cache(CACHE, key)
gz = FL.gz_bvh()
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
CHK["light_ok"] = S.one_shadow_check()
# halfway: the CITY 100 MI post, big (cartoon) on the west verge where the opening frame sees it
mp = next((o for o in bpy.data.objects if o.name.startswith("milepost") and o.parent is None), None)
if mp:
    mp.location = Vector((rx(9.8) - 4.05, 9.8, gz(rx(9.8) - 4.05, 9.8))); mp.scale = (1.45, 1.45, 1.45)
log("set ready")

# ================================================================ the herd: 12 rigged barrel cows (4 rows of 3) + the jam ahead
def tangent_yaw(y): return math.atan2(1.0, drx(y))
WALK_V = 0.022            # m per frame, the waddle
HALT = (40.0, 52.0)       # decelerate to a stop
def travel(f):            # metres walked by frame f (eases to a stop over HALT)
    if f <= HALT[0]: return WALK_V * (f - 1)
    if f >= HALT[1]: return WALK_V * (HALT[0] - 1) + WALK_V * (HALT[1] - HALT[0]) / 2
    u = (f - HALT[0]) / (HALT[1] - HALT[0]); return WALK_V * (HALT[0] - 1) + WALK_V * (HALT[1] - HALT[0]) * (u - u * u / 2)
D_END = travel(NF)
ROWS_Y = [6.0, 9.5, 13.0, 16.5]          # body centre y where each row halts
LANE_X = [-2.25, 0.0, 2.25]
TAIL_SNAP = 69.0      # "tails" 63.40 s = f69.6
import hashlib
_src = open(__file__, 'rb').read().decode('utf-8'); _hb = _src.split('#HERD_' + 'BEGIN')[-1].split('#HERD_' + 'END')[0]
HCACHE = R4.set_cache_path(HERE, 'r5_flood_herd', CACHE, hashlib.md5(_hb.encode()).hexdigest())
COWS = {}; FAR = []
if os.path.exists(HCACHE) and '--nocache' not in a and '--noherdcache' not in a:
    bpy.ops.wm.open_mainfile(filepath=HCACHE); sc = bpy.context.scene; cam = bpy.data.objects['cam']; sc.camera = cam
    S.render_settings(SPP); sc.render.resolution_percentage = PCT; sc.render.use_persistent_data = True
    key = bpy.data.objects.get(sc.get('r4_key', '')) or bpy.data.objects.get('fire_key'); gz = FL.gz_bvh()
    meta = json.loads(sc['r5_herd'])
    for nm, c in meta['cows'].items():
        arm = bpy.data.objects[c.pop('arm')]; c['arm'] = arm; c['ctl'] = bpy.data.objects[c.pop('ctl')]
        c['tailctl'] = [pb.constraints['tail_up'] for pb in arm.pose.bones if pb.name.startswith('Tail') and 'tail_up' in pb.constraints]; COWS[nm] = c
    FAR = meta['far']; DISC = [tuple(d) for d in meta['disc']]
    log('herd cache hit', os.path.basename(HCACHE))
else:
    #HERD_BEGIN
    # v2: toon_cow's tail lift (38/38/9..) left the tail pointing BACK at the lens - invisible from behind. Our cows lift it
    # straight UP, curling a little over the rump (wrapper on make_cow; toon_cow.py itself is untouched)
    _mk = TC.make_cow
    def _make_cow_tailup(*a_, **k_):
        arm_ = _mk(*a_, **k_)
        for pb in arm_.pose.bones:
            if pb.name.startswith("Tail") and "tail_up" in pb.constraints:
                i_ = int(pb.name[4:]); ang = math.radians(62 if i_ == 1 else (52 if i_ == 2 else 12))
                c_ = pb.constraints["tail_up"]; c_.to_min_x_rot = c_.to_max_x_rot = ang
        return arm_
    TC.make_cow = _make_cow_tailup
    COWS = {}
    rng = random.Random(11)
    SEEDS = [3, 1, 6, 2, 8, 5, 4, 7, 9, 10, 12, 13]
    k_ = 0
    for r_, yc in enumerate(ROWS_Y):
        for c_, lx in enumerate(LANE_X):
            nm = "c%d%d" % (r_, c_); sd = SEEDS[k_]; k_ += 1
            jy = rng.uniform(-0.35, 0.35); jx = rng.uniform(-0.18, 0.18)
            arm = TC.make_cow(seed=sd, at=(lx + 40, -40 - k_ * 4, 0), yaw=math.pi / 2, action="Walk", frame=1, bloat=1.0, skinny=0.0, scale=TC.COW_SCALE)
            COWS[nm] = dict(arm=arm, seed=sd, row=r_, lane=c_, yend=yc + jy, dx=lx + jx, ph=rng.uniform(0, 30))
    bpy.context.view_layer.update()
    def cow_pos(nm, f):
        c = COWS[nm]; y = c["yend"] - D_END + travel(f); return Vector((rx(y) + c["dx"], y, 0.0))
    ref = COWS["c00"]["arm"]
    R4.top_of(ref).location = Vector((0, -40, 0)); bpy.context.view_layer.update()
    _hd = lambda arm: math.atan2(*(lambda h, t: (h.y - t.y, h.x - t.x))(arm.matrix_world @ arm.pose.bones["Head"].tail, arm.matrix_world @ arm.pose.bones["Tail1"].head))
    DISC = RC.cow_footprint(ref, _hd(ref))
    log("cow footprint", [(round(o, 2), round(r, 2)) for o, r in DISC])
    TRACK = {}
    for nm, c in COWS.items():
        arm = c["arm"]; top = R4.top_of(arm)
        p1 = cow_pos(nm, 1); hd = _hd(arm)
        top.location = Vector((p1.x, p1.y, gz(p1.x, p1.y))); top.rotation_euler.z += tangent_yaw(p1.y) - hd; bpy.context.view_layer.update()
        gv, _ = L3.walk_gait_v(arm, "Walk"); c["gait_v"] = gv
        tr = [(f, cow_pos(nm, f), tangent_yaw(cow_pos(nm, f).y), gz(cow_pos(nm, f).x, cow_pos(nm, f).y)) for f in range(1, NF + 1)]
        TRACK[nm] = tr
        c["Lc"] = L3.bake_walk(arm, tr, gv, phase0=c["ph"], NF=NF)
        # after the halt the walk strip fades out into the idle underneath (no frozen mid-stride)
        ad = arm.animation_data; st = ad.nla_tracks[-1].strips[0]
        for f in range(int(HALT[1]) - 6, NF + 1):
            st.influence = 1.0 - sm(HALT[1] - 6, HALT[1] + 4, f); st.keyframe_insert("influence", frame=f)
        c["ctl"] = R4.head_ctl(arm, c["seed"])
        c["tailctl"] = [(pb.constraints["tail_up"]) for pb in arm.pose.bones if pb.name.startswith("Tail") and "tail_up" in pb.constraints]
    log("herd baked, gait v %.4f" % COWS["c00"]["gait_v"])
    # ---- the jam ahead: instanced cows (already halted) up the road to the horizon, tails swapped at the snap
    FAR = []
    VAR_DN = [S.cow_variant(sd, "Idle", fr_, bloat=1.0, tail_up=0.0) for sd, fr_ in ((2, 6), (5, 18), (7, 30))]
    VAR_UP = [S.cow_variant(sd, "Idle", fr_, bloat=1.0, tail_up=1.0) for sd, fr_ in ((2, 6), (5, 18), (7, 30))]
    rngf = random.Random(21); yr_ = 20.3
    while yr_ < 118:
        for lx in LANE_X:
            if rngf.random() < 0.12: continue
            y = yr_ + rngf.uniform(-0.4, 0.4); x = rx(y) + lx + rngf.uniform(-0.25, 0.25); yaw = tangent_yaw(y) + rngf.uniform(-0.18, 0.18)
            vi = rngf.randrange(3); s_ = rngf.uniform(0.94, 1.06); pair = []
            for V_, up in ((VAR_DN, 0), (VAR_UP, 1)):
                e = bpy.data.objects.new("far_cow", None); e.instance_type = "COLLECTION"; e.instance_collection = V_[vi]
                e.location = (x, y, gz(x, y)); e.rotation_euler = (0, 0, yaw); e.scale = (s_, s_, s_); sc.collection.objects.link(e)
                snap = TAIL_SNAP + rngf.uniform(-0.6, 0.6) + (y - 20) * 0.004
                for f, h in ((1, up == 1), (int(snap), up == 1), (int(snap) + 1, up == 0)):
                    e.hide_render = h; e.keyframe_insert("hide_render", frame=f); e.hide_viewport = h; e.keyframe_insert("hide_viewport", frame=f)
                pair.append(e)
            FAR.append(dict(x=x, y=y, yaw=yaw, s=s_, seed=rngf.random() * 10))
        yr_ += 3.5
    log("jam: %d instanced cows" % len(FAR))
    #HERD_END
    meta = dict(cows={nm: dict(arm=c['arm'].name, ctl=c['ctl'].name, **{k: v for k, v in c.items() if k not in ('arm', 'ctl', 'tailctl')}) for nm, c in COWS.items()}, far=FAR, disc=[list(d) for d in DISC])
    sc['r5_herd'] = json.dumps(meta); R4.save_set_cache(HCACHE, key); log('herd cache saved')
def cow_pos(nm, f):
    c = COWS[nm]; y = c['yend'] - D_END + travel(f); return Vector((rx(y) + c['dx'], y, 0.0))
TRACK = {nm: [(f, cow_pos(nm, f), tangent_yaw(cow_pos(nm, f).y), gz(cow_pos(nm, f).x, cow_pos(nm, f).y)) for f in range(1, NF + 1)] for nm in COWS}
_hd = lambda arm: math.atan2(*(lambda h, t: (h.y - t.y, h.x - t.x))(arm.matrix_world @ arm.pose.bones['Head'].tail, arm.matrix_world @ arm.pose.bones['Tail1'].head))

# ================================================================ r6 v11: the user's beat list, exactly
# "I liked when the guy was chasing the cows out of town, and then you start from the front of the line and you pull the
# camera all the way down the line, and as you're pulling the camera down the line, every one of their tails goes up in a
# domino effect... then you focus on the guy who's behind all the cows. He's freaking out, and then they all pee and he gets
# washed away in this huge wave."
#  f1-30    HIM at the town end, BEHIND the herd, driving it out of town (the v7 opening: strut, cane, fanning the wad)
#  f31      one clean hard cut to the FRONT of the line (looking at the rumps)
#  f31-106  ONE eased pull-back down the line; the tails pop ROW BY ROW as the camera passes back over them (front row first)
#  f84-106  the pull-back lands on HIM, the last thing in the line, every tail up behind him
#  f100-121 he hears, looks back, the TAKE (f110, held): eyes huge, hat pops, dark O, arms up, sweat
#  f114-134 they ALL pee: thick jets from every cow arcing back toward him; the water runs, the front races down the line
#  f128-139 the front rears up behind him into a HUGE wave (5 m), f139 it crashes on him and carries him off (bills flying)
#  f139-180 the camera retreats ahead of the wave, riding with him to the end
# geometry = v7: HE is at y=0 (the town end), the 12 rigged cows (4 rows) are just ahead of him (y 6-16.5), the jam (instanced)
# continues up the road to the FRONT of the line (y ~34); everything faces +y (away from town); the flood runs -y (sgn=+1)
CUT = 31
Y_END = 35.0          # jam rows past this stay hidden: the front of the line is the row at y ~34.3
HIT = 139             # the wave crashes on him ("splash" 66.27 s = f138.3)
TAKE = 110            # his freak-out ("the buyer" f110.9)
BX, BY = rx(0.0) - 1.3, 0.0
GAP = 1.12            # the lens pulls back down the gap between the centre and east lanes
GUSH = 113.0
def _mc(keys, f): return FL.mono_cubic(keys, f)
def ss(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)

# ---- the flood front (water lies at y > yf, runs -y toward him) and his ride path after the hit
YF_KEYS = [(GUSH + 2, 37.5), (120, 31.0), (125, 21.8), (130, 12.0), (134, 5.2), (137, 2.0), (HIT, 0.3), (HIT + 2, -1.15), (HIT + 5, -2.3),
           (HIT + 9, -3.85), (HIT + 13, -5.4), (HIT + 26, -10.5), (HIT + 41, -16.5), (HIT + 51, -20.5)]
def yf(f): return None if f < GUSH + 2 else _mc(YF_KEYS, f)
def yf_ext(f): return yf(f) if f >= GUSH + 2 else 37.5 + 1.2 * (GUSH + 2 - f)
_TF = [(f_ * 0.25, yf(f_ * 0.25)) for f_ in range(4 * int(GUSH + 2), 4 * (NF + 12))]
def t_front(y):
    """the frame the front reaches y"""
    for f_, y_ in _TF:
        if y_ <= y: return f_
    return float(NF + 12)
YB_KEYS = [(HIT, 0.0), (HIT + 2, -0.35), (HIT + 5, -1.4), (HIT + 9, -2.95), (HIT + 13, -4.5), (HIT + 26, -9.6), (HIT + 41, -15.6), (HIT + 51, -19.6)]
DEPTH_K = [(GUSH, 0.0), (121, 0.4), (132, 0.5), (HIT, 0.6), (150, 0.7), (NF, 0.65)]
CREST_K = [(GUSH + 2, 0.0), (119, 0.9), (126, 1.2), (130, 1.5), (133, 2.4), (136, 3.8), (138, 4.6), (HIT, 4.7), (HIT + 2, 3.8), (HIT + 5, 2.6),
           (HIT + 11, 1.9), (HIT + 26, 1.6), (NF, 1.4)]
LIPX_K = [(128, 0.0), (133, 0.6), (137, 1.8), (HIT, 2.2), (HIT + 2, 1.4), (HIT + 6, 0.6), (NF, 0.3)]
def depth(f): return max(0.0, _mc(DEPTH_K, f))
def crest(f): return max(0.0, _mc(CREST_K, f))
def LIPX(f): return max(0.0, _mc(LIPX_K, f))

# ---- the camera position spline (f31 on): the pull-back down the line -> lands on him -> eases back for the wave
def _rp(y, dx, z): return (rx(y) + dx, y, z)
P_KEYS = [(31, _rp(28.4, GAP, 4.7)), (39, _rp(24.1, GAP, 4.6)), (70, _rp(7.4, GAP, 4.35)), (84, _rp(-0.6, GAP + 0.4, 3.75)), (94, _rp(-3.0, GAP + 1.0, 2.85)),
          (106, _rp(-3.7, 2.3, 2.2)), (122, _rp(-3.4, 2.15, 2.15)), (138, _rp(-5.0, 3.0, 2.7)), (146, _rp(-5.0, 2.9, 2.75)), (162, _rp(-4.3, 2.5, 2.6)),
          (NF + 10, _rp(-3.8, 2.3, 2.5))]
_PCH = [[(k_[0], k_[1][i]) for k_ in P_KEYS] for i in range(3)]
# v14 (user on v13: "the cow line go a bit faster and no adjustment, then once it gets to the buyer it spins around him slowly
# to the left slightly and pulls out a bit ... small subtle movements"): the road part runs on a warped clock G(f) - it reaches
# him ~14 frames sooner - and G rejoins real time at f122 (before the take/jets/wave, which are untouched)
G_KEYS = [(31, 31.0), (70, 80.0), (90, 100.0), (110, 112.0), (122, 122.0)]
def G(f): return f if (f <= 31 or f >= 122 or not V14) else _mc(G_KEYS, f)
def P_spl(f): return Vector([_mc(_PCH[i], G(f)) for i in range(3)])
_CYP = [(f_ * 0.25, P_spl(f_ * 0.25).y) for f_ in range(4 * CUT, 4 * 120)]
ROW_Y = [20.3 + 3.5 * k for k in range(5)] + list(ROWS_Y)       # the rows, nominal (jam rows 20.3..34.3, hero rows 6..16.5)
def row_D(y): return 7.4 + 1.8 * sm(4.0, 20.0, y)                 # pop when the lens is this far behind the row's rumps
def t_pop(y_row):
    y_r = y_row - 1.2 - row_D(y_row)
    for f_, y_ in _CYP:
        if y_ <= y_r: return f_
    return 100.0
ROW_T = {round(y, 1): t_pop(y) for y in ROW_Y}
log("v11 row pops", sorted(((y, round(t, 1)) for y, t in ROW_T.items()), reverse=True))
def jam_row_T(y): return ROW_T[round(min(ROW_Y[:5], key=lambda r: abs(r - y)), 1)]
LANE_JIT = {0: -0.3, 1: 0.0, 2: 0.3}

# ---- tails, bellies, heads (keyed every frame)
SNAP = {nm: ROW_T[round(ROWS_Y[COWS[nm]["row"]], 1)] + LANE_JIT[COWS[nm]["lane"]] for nm in COWS}
def t_fire(y): return GUSH + 4.0 * (1.0 - sm(6.0, 35.0, y))     # everybody lets go f113-117, the front of the line first
FIRE = {nm: t_fire(cow_pos(nm, NF).y) for nm in COWS}
log("v11 snaps", {nm: round(v, 1) for nm, v in sorted(SNAP.items())}, "fires", {nm: round(v, 1) for nm, v in sorted(FIRE.items())})
TAIL_SET = 0.88   # the settled influence; 1.0 is the overshoot (FLAG angles are the overshoot angles)
STRAIN0 = 102
def tail_inf(nm, f):
    """anticipation (a little lift and drop), the POP (to overshoot), then a damped settle (v8)"""
    c = COWS[nm]; ph = c["ph"]; T_ = SNAP[nm]
    sw = 0.05 * math.sin(2 * math.pi * f / 19.0 + ph)
    antic = 0.24 * bump(T_ - 5.0, T_ - 3.2, T_ - 1.2, f)
    if f < T_: return max(0.0, min(1.0, max(abs(sw), antic)))
    t = f - T_
    if t < 1.3: return smoother(t / 1.3)
    d = t - 1.3; return max(0.0, min(1.0, TAIL_SET + (1.0 - TAIL_SET) * math.exp(-d / 2.4) * math.cos(2 * math.pi * d / 4.6) + 0.015 * math.sin(f * 2.3 + ph) * sm(T_ + 8, T_ + 14, f)))
def belly(nm, f):
    c = COWS[nm]; ph = c["ph"]; step_T = 32.0; F_ = FIRE[nm]
    b = 1.28 + 0.06 * math.sin(2 * math.pi * (f + ph) / (step_T / 2)) * (1 - sm(HALT[0], HALT[1], f))
    b += 0.045 * math.sin(f * 2.1 + ph) * sm(SNAP[nm] + 2, SNAP[nm] + 10, f) * (1 - sm(F_, F_ + 4, f))
    b += 0.08 * bump(SNAP[nm] - 1, SNAP[nm] + 2, SNAP[nm] + 6, f)
    b += 0.1 * sm(STRAIN0, STRAIN0 + 8, f) * (1 - sm(F_ - 2, F_ + 3, f))
    defl = smoother((f - F_) / 46.0)
    return b * (1 - defl) + (-0.05) * defl
for nm, c in COWS.items():
    arm = c["arm"]; F_ = FIRE[nm]
    for con in c["tailctl"]:
        for f in range(1, NF + 1): con.influence = tail_inf(nm, f); con.keyframe_insert("influence", frame=f)
    kb = L3.cow_body(arm).data.shape_keys.key_blocks
    kb["bloat"].slider_max = 1.6; kb["bloat"].slider_min = -0.2
    for f in range(1, NF + 1):
        kb["bloat"].value = belly(nm, f); kb["bloat"].keyframe_insert("value", frame=f)
        if "skinny" in kb: kb["skinny"].value = 0.35 * smoother((f - F_ - 30) / 30.0); kb["skinny"].keyframe_insert("value", frame=f)
    ctl = c["ctl"]; ctl.rotation_mode = "XYZ"; ph = c["ph"]
    side = 1.0 if c["lane"] == 0 else (-1.0 if c["lane"] == 2 else (1.0 if c["row"] % 2 else -1.0))
    for f in range(1, NF + 1):
        walk = 1 - sm(HALT[0], HALT[1], f)
        pitch = -0.08 + 0.04 * math.sin(2 * math.pi * (f + ph) / 16.0) * walk
        roll = 0.03 * math.sin(2 * math.pi * (f + ph) / 41.0); yaw = 0.04 * math.sin(2 * math.pi * (f + 2 * ph) / 57.0)
        strain = sm(STRAIN0 + (ph % 3), STRAIN0 + 6 + (ph % 2), f) * (1 - sm(F_ - 1, F_ + 2, f))
        pitch += -0.1 * strain; roll += 0.05 * math.sin(f * 2.9 + ph) * strain
        relief = sm(F_, F_ + 6, f)
        pitch += 0.26 * relief + 0.03 * math.sin(f * 0.4 + ph) * relief; roll += 0.08 * relief * side
        pitch -= 0.1 * bump(SNAP[nm] - 2, SNAP[nm], SNAP[nm] + 4, f)
        ear = 0.45 * bump(SNAP[nm] - 1, SNAP[nm] + 1, SNAP[nm] + 6, f) - 0.5 * strain + 0.3 * relief * (0.5 + 0.5 * math.sin(f * 0.5 + ph))
        ctl.location = (pitch, roll, yaw); ctl.keyframe_insert("location", frame=f)
        ctl.rotation_euler = (ear, 0, 0); ctl.keyframe_insert("rotation_euler", frame=f)
log("cow acting keyed")

# ---- tails THICK and stiff UP (the FLAG angles are the overshoot; they settle at TAIL_SET of it)
FLAG = {1: 134.0, 2: 70.0}
TAIL_THICK = 3.0
def _thick_tail(arm_, flag=None):
    for pb in arm_.pose.bones:
        if pb.name.startswith("Tail"):
            arm_.data.bones[pb.name].inherit_scale = "NONE"; pb.scale = (TAIL_THICK, 1.0, TAIL_THICK)
            if "tail_up" in pb.constraints:
                c_ = pb.constraints["tail_up"]; c_.to_min_x_rot = c_.to_max_x_rot = math.radians((flag or FLAG).get(int(pb.name[4:]), 2.0))
for nm, c in COWS.items(): _thick_tail(c["arm"])
# the jam: instanced, so its tail flip is a sequence of baked states - twitch, half, OVERSHOOT, settled up (v8)
_mk0 = TC.make_cow
_FLAG_NOW = [FLAG]
def _mk_flag(*a_, **k_):
    arm_ = _mk0(*a_, **k_); _thick_tail(arm_, _FLAG_NOW[0]); return arm_
TC.make_cow = _mk_flag
FLAG_SET = {1: 118.0, 2: 62.0}
JAM_STATES = {}
for sd_, fr_ in ((2, 6), (5, 18), (7, 30)):
    _FLAG_NOW[0] = FLAG_SET; tw = S.cow_variant(sd_, "Idle", fr_, bloat=1.0, tail_up=0.24); hf = S.cow_variant(sd_, "Idle", fr_, bloat=1.0, tail_up=0.6)
    up = S.cow_variant(sd_, "Idle", fr_, bloat=1.0, tail_up=1.0)
    _FLAG_NOW[0] = FLAG; ov = S.cow_variant(sd_, "Idle", fr_, bloat=1.0, tail_up=1.0)
    JAM_STATES[sd_] = dict(twitch=tw, half=hf, over=ov, up=up)
TC.make_cow = _mk0
sc.frame_set(1)
_pairs = {}
for e in [o_ for o_ in bpy.data.objects if o_.name.startswith("far_cow")]:
    up_ = e.hide_render; e.animation_data_clear()
    key_ = (round(e.location.x, 3), round(e.location.y, 3)); _pairs.setdefault(key_, {})["up" if up_ else "dn"] = e
JAM = []
for (x0, y0), d_ in _pairs.items():
    es = list(d_.values())
    if y0 > Y_END or "up" not in d_ or "dn" not in d_:
        for e in es: e.hide_render = True; e.keyframe_insert("hide_render", frame=1); e.hide_viewport = True; e.keyframe_insert("hide_viewport", frame=1)
        continue
    try: sd_ = int(d_["up"].instance_collection.name.split("_")[1])
    except Exception: sd_ = -1
    ST = JAM_STATES.get(sd_)
    st = {"dn": d_["dn"], "up": d_["up"]}
    if ST:
        d_["up"].instance_collection = ST["up"]
        for nm_ in ("twitch", "half", "over"):
            e2 = d_["up"].copy(); e2.instance_collection = ST[nm_]; sc.collection.objects.link(e2); st[nm_] = e2
    lane_ = min(range(3), key=lambda i: abs(x0 - rx(y0) - LANE_X[i]))
    T_ = int(round(jam_row_T(y0) + LANE_JIT[lane_]))
    _al = lambda s__: s__ if s__ in st else ("up" if s__ in ("half", "over") else "dn")
    for f, show in [(1, "dn"), (T_ - 4, "twitch"), (T_ - 2, "dn"), (T_, "half"), (T_ + 1, "over"), (T_ + 3, "up")]:
        for k_, e in st.items():
            h = (k_ != _al(show)); e.hide_render = h; e.keyframe_insert("hide_render", frame=f); e.hide_viewport = h; e.keyframe_insert("hide_viewport", frame=f)
    s_ = d_["up"].scale.x
    for e in st.values():
        for f, k3 in ((T_ - 1, (1, 1, 1)), (T_, (1.03, 1.03, 0.95)), (T_ + 2, (0.96, 0.96, 1.08)), (T_ + 4, (1.01, 1.01, 0.98)), (T_ + 6, (1, 1, 1))):
            e.scale = (s_ * k3[0], s_ * k3[1], s_ * k3[2]); e.keyframe_insert("scale", frame=f)
    JAM.append(dict(x=x0, y=y0, T=T_))
FAR = [fc for fc in FAR if fc["y"] <= Y_END]
log("v11: jam %d cows, pops f%.0f-%.0f" % (len(JAM), min(j["T"] for j in JAM), max(j["T"] for j in JAM)))
# ---- straining (f102 until each cow lets go): cheeks puffed (head swells), eyes squeezed shut
for nm, c in COWS.items():
    arm = c["arm"]; sd_ = c["seed"]; pbh = arm.pose.bones["Head"]; S0, S1 = STRAIN0, int(FIRE[nm])
    for f in range(1, NF + 1):
        k_ = bump(S0 - 2, S0 + 1, S1, f); w_ = 1.0 + 0.2 * k_ + 0.02 * k_ * math.sin(f * 2.5 + c["ph"])
        pbh.scale = (w_, 1.0 + 0.05 * k_, w_); pbh.keyframe_insert("scale", frame=f)
    for side in (1, -1):
        eye = bpy.data.objects.get("cow%d_eye%d" % (sd_, side))
        if eye is None: continue
        sh = eye.copy(); sh.data = eye.data.copy(); sh.name = "cow%d_shut%d" % (sd_, side); sc.collection.objects.link(sh)
        vs = sh.data.vertices; cen = sum((v.co for v in vs), Vector()) / len(vs)
        for v in vs: v.co = cen + (v.co - cen) * 1.07
        lm = bpy.data.materials.get("lid_%d" % sd_)
        if lm: sh.data.materials[0] = lm
        parts_ = [eye] + [bpy.data.objects.get("cow%d_%s%d" % (sd_, nm_, side)) for nm_ in ("iris", "glint", "lid")]
        for f, shut in ((1, False), (S0, False), (S0 + 1, True), (S1 - 2, True), (S1 - 1, False)):
            sh.hide_render = not shut; sh.keyframe_insert("hide_render", frame=f)
            for o_ in parts_:
                if o_ is not None: o_.hide_render = shut; o_.keyframe_insert("hide_render", frame=f)
log("v11: thick tails pop row by row with anticipation/overshoot/settle")

# tail base in the cow's own frame (for the jets on the instanced herd)
sc.frame_set(1); bpy.context.view_layer.update()
_arm = COWS["c00"]["arm"]; _top = R4.top_of(_arm)
_yaw0 = tangent_yaw(cow_pos("c00", 1).y)
TB_COW = Matrix.Rotation(-_yaw0, 4, "Z") @ ((_arm.matrix_world @ _arm.pose.bones["Tail1"].head) - Vector((_top.location.x, _top.location.y, _top.location.z)))
log("tail base (cow frame, facing +x)", tuple(round(v, 2) for v in TB_COW))

# ================================================================ the flood: the r5 look (glossy saturated blue, white foam)
FL.WATER_COLS = ("#1f9ad6", "#0a4c9a", "#f4fbff")
FLOOD = FL.Flood(gz, yf, depth, crest, Y1=Y_END + 3.5, sgn=1)
FLOOD.foam_k = 0.8; FLOOD.foam_w = 0.4; FLOOD.lip_k = 0.6
def _blue_glow(m, col="#1f9ad6", base=0.3, spec=0.12):
    """v11: the backlit face read as pale grey - a little emission of the body blue keeps it saturated; less sky sheen"""
    N = m.node_tree.nodes; b = N["Principled BSDF"]
    try: b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Emission Color"].default_value = S.lin(col)
    except Exception: pass
    for n_ in N:
        if n_.type == "MATH" and n_.operation == "MULTIPLY" and abs(n_.inputs[1].default_value - 0.15) < 1e-4:
            n_.operation = "MULTIPLY_ADD"; n_.inputs[2].default_value = base
_blue_glow(FLOOD.mat)
def _lip(f, cr, s, q, h):
    """the curl: the higher up the crest, the further it is thrown forward (top ~ LIPX m), over him"""
    Ht = max(0.8, crest(f) + depth(f)); r_ = max(0.0, min(1.0, h / Ht))
    return LIPX(f) * r_ ** 2.2 * (1 - sm(5.0 * q, 8.0 * q, s))
FLOOD.lip_fn = _lip
FL.JET_V0, FL.JET_UP = 3.3, 0.6          # r5's arcing jets (not v8's droopy pours)
FL.JET_R = (0.045, 0.045)                # and THICK: readable at phone size
JETS = FL.Jets(FL.jet_mat()); _blue_glow(JETS.mat, base=0.35)
def jet_power(f, sd=0.0, t0=None):
    g0 = (GUSH if t0 is None else t0) + (sd % 1.0) * 1.0
    return sm(g0, g0 + 2.5, f) * (1.0 - 0.45 * sm(g0 + 25, g0 + 70, f))

# ================================================================ the buyer (rig/toonrig.py)
def surf_at(x, y, f):
    z = FLOOD.surf(x, y, f); return z if z is not None else gz(x, y)
def b_xy(f):
    if f <= HIT: return Vector((BX, BY))
    y_ = _mc(YB_KEYS, f); x_ = rx(y_) + (BX - rx(0.0)) + 0.5 * sm(HIT + 2, 178, f) + 0.12 * math.sin((f - HIT) * 0.12)
    return Vector((x_, y_))
def b_root(f):
    p = b_xy(f)
    if f <= HIT - 1: return Vector((p.x, p.y, gz(p.x, p.y)))
    zs = surf_at(p.x, p.y, f) - 0.42 + 0.08 * math.sin((f - HIT) * 0.5)
    w = smoother((f - HIT + 1) / 4.0); zg = gz(p.x, p.y)
    return Vector((p.x, p.y, zg + (max(zg, zs) - zg) * w))
BUY = TR.Toon("buyer", "buyer", 1.95, key, cam, seed=7, root=b_root)
FOOT_L = gz3((BX, BY - 0.13)); FOOT_R = gz3((BX, BY + 0.13))
STRUT_T = 16.0   # he struts (marching on the spot, knees up) while he drives the herd - a step every 8 frames
def _lift(f, ph): return 0.13 * max(0.0, math.sin(2 * math.pi * f / STRUT_T + ph)) ** 1.5 * (1 - sm(98, 104, f))
BUY.plant["L"] = lambda f: (FOOT_L + Vector((0, 0, _lift(f, 0.0)))) if f <= HIT else b_root(f) + Vector((0, -0.13, 0))
BUY.plant["R"] = lambda f: (FOOT_R + Vector((0, 0, _lift(f, math.pi)))) if f <= HIT else b_root(f) + Vector((0, 0.13, 0))
K = BUY.key
HAPPY = dict(eo=0.0, ew=0.0, arc=1.0, mo_open=0.3, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, mo_asym=0.3, brow=-0.08, brow_lift=0.15, look=0.6, sweat=0.0)
K(-6, pL=1, pR=1, dir=1, turn=0.55, fL=0, fR=1, eL=1, eR=1, lean=-5, squash=1.03, tilt=-5, **HAPPY)
# f0-98: the strut (v7) - chest out, a bob on every step, fanning himself with the wad, the cane swinging; pleased as punch
for i, f in enumerate(range(0, 99, 4)):
    st = i % 2
    K(f, aRx=0.78 if st else 0.92, aRy=4.35 if st else 4.7, fR=1, eR=1, aLx=-0.55 if (i // 2) % 2 else -0.25, aLy=2.75 if (i // 2) % 2 else 3.15,
      tilt=(-7 if st else -2), hdy=0.03 if st else 0.0, squash=1.05 if st else 0.98, lean=-6 if st else -3, turn=0.2, **HAPPY)
# f100-108: he hears it - stops, his head turns back to the herd (eyes to the tails), the grin sags, drops; anticipation squash
K(101, look=0.0, eo=0.6, ew=0.3, arc=0.3, mo_smile=0.6, mo_open=0.15, tilt=6, hdx=-0.04, turn=0.35, lean=2, squash=1.0)
K(104, look=0.0, eo=0.85, ew=0.6, arc=0.0, mo_smile=0.0, mo_open=0.05, mo_wide=0.7, mo_teeth=0.0, brow=0.2, brow_lift=0.2, tilt=9, lean=4)
K(107, squash=0.86, lean=7, tilt=11, hdy=-0.04, eo=0.7, ew=0.5, mo_smile=-0.3, aLx=-0.4, aLy=2.6, aRx=0.6, aRy=3.6)
# f110: the TAKE - up and stretched, eyes huge, hat up, mouth a dark O, arms up; HELD (alternating A / A' every 2 f) to f121
K(TAKE, hop=0.3, squash=1.18, hat_lift=0.6, hat_tilt=10, lean=-12, turn=0.1, hdx=0.0, hdy=0.0, tilt=6, eo=1.0, ew=1.0, arc=0.0, mo_open=1.0, mo_wide=0.2,
  mo_smile=-0.8, mo_teeth=0.0, brow=0.5, brow_lift=0.45, aLx=-1.0, aLy=5.3, aRx=1.25, aRy=5.6, eL=1, eR=1, fR=0, sweat=1.0)
for i, f in enumerate(range(TAKE + 2, 122, 2)):
    a_ = i % 2 == 0
    K(f, hop=0.06 if a_ else 0.03, squash=1.1 if a_ else 1.06, hat_lift=0.62 if a_ else 0.52, tilt=7 if a_ else 4, lean=-11 if a_ else -9,
      mo_wide=0.22 if a_ else 0.3, aLy=5.35 if a_ else 5.2, aRy=5.65 if a_ else 5.5)
# f123-130: terrified - shrinks, knees together, the wad clutched, mouth wobbling, eyes on the jets and the water coming
for i, f in enumerate(range(124, 131, 3)):
    a_ = i % 2 == 0
    K(f, hop=0.0, squash=0.9 if a_ else 0.93, hat_lift=0.25, lean=6 if a_ else 4, tilt=-4 if a_ else -2, aLx=-0.5, aLy=3.4 if a_ else 3.6, aRx=0.55, aRy=3.9 if a_ else 4.1,
      mo_open=0.35 if a_ else 0.2, mo_wide=0.45, eo=1.0, ew=0.9, brow=0.55, look=0.0)
# f131-138: the wave REARS UP over him - he looks UP, screams (a dark O), arms flung up
K(132, squash=1.04, lean=-8, tilt=14, hdy=0.05, mo_open=0.9, mo_wide=0.3, aLx=-0.8, aLy=5.0, aRx=0.9, aRy=5.2, hat_lift=0.5)
K(135, squash=1.08, lean=-12, tilt=16, mo_open=1.0, mo_wide=0.25, aLx=-0.9, aLy=5.7, aRx=1.0, aRy=5.8, hat_lift=0.62)
K(137, squash=1.05, lean=-10, tilt=13, mo_open=1.0, mo_wide=0.32, aLy=5.55, aRy=5.7, hat_lift=0.55)
# f139-150: HIT and LIFTED BY THE WAVE - arms straight up (the wad up high), legs dangling, one long scream, hat flying
K(HIT, pL=1, pR=1, turn=0.1, hop=0.0, squash=1.0)
K(HIT + 3, pL=0, pR=0, turn=0.1, lLx=-0.25, lLy=0.2, lRx=0.3, lRy=0.25, kL=1, kR=-1, lean=-6, aLx=-0.7, aLy=5.9, aRx=0.8, aRy=6.0, hat_lift=0.9, hat_tilt=24,
  mo_open=1.0, mo_wide=0.3, mo_smile=-0.9, mo_teeth=0.0, eo=1.0, ew=1.0, arc=0.0, brow=0.55, brow_lift=0.5, sweat=1.0, look=0.0, hop=0.0)
K(HIT + 7, lean=-3, aLx=-0.75, aLy=5.95, aRx=0.85, aRy=6.05, lLx=-0.3, lLy=0.28, lRx=0.35, lRy=0.3, hat_lift=1.15, hat_tilt=-28, mo_wide=0.36, tilt=14)
K(HIT + 11, lean=2, aLx=-0.8, aLy=5.8, aRx=0.9, aRy=5.9, lLx=-0.35, lLy=0.3, lRx=0.4, lRy=0.35, hat_lift=1.25, hat_tilt=34, mo_wide=0.3, tilt=-16)
# f153-180: riding the wave - arms and legs flail (a beat every 6 frames), the wad held up, mouth yelling in big slow chops
for i, f in enumerate(range(HIT + 14, NF + 8, 6)):
    s_ = 1 if i % 2 else -1
    K(f, lean=(24 if i % 2 else -20) + 5 * math.sin(i * 1.7), aLx=-1.15 + 0.22 * s_, aLy=5.3 + 0.35 * s_, aRx=1.0 - 0.12 * s_, aRy=5.8 - 0.25 * s_,
      lLx=-0.6 + 0.3 * s_, lLy=0.55 + 0.35 * s_, lRx=0.8 - 0.25 * s_, lRy=0.85 - 0.35 * s_, hat_lift=1.2 + 0.25 * s_, hat_tilt=34 * s_)
for i, f in enumerate(range(HIT + 14, NF + 8, 4)):
    K(f, mo_open=1.0 if i % 2 else 0.78, mo_wide=0.36 if i % 2 else 0.18, tilt=(6 if i % 2 else -5), squash=1.05 if i % 2 else 0.97)
K(HIT + 18, look=-0.8); K(HIT + 25, look=0.7); K(HIT + 33, look=-0.6)
K(HIT + 36, aLx=-1.6, aLy=4.6); K(HIT + 40, aLx=-1.0, aLy=5.6)                       # grabs at a passing bill... misses
BUY.solve(list(range(-6, NF + 7)))

# ---- the FARMER in the west field behind the fence (v7): watches the herd go by, does the take with the buyer, points, runs
FM0 = Vector((rx(0.9) - 6.4, 0.9)); FM_RUN = 132
def fm_xy(f):
    if f <= FM_RUN: return FM0.copy()
    t = f - FM_RUN; return FM0 + Vector((-0.012 * min(t, 12), -(0.0081 * t * t if t < 8 else 0.13 * (t - 4))))
def fm_root(f): p = fm_xy(f); return Vector((p.x, p.y, gz(p.x, p.y)))
FARM = TR.Toon("farmer", "hand2", 1.85, key, cam, seed=23, root=fm_root)
FMSTEP = {"L": [], "R": []}
fl_, side_ = FM_RUN + 1.0, "L"
while fl_ < NF + 8:
    fd_ = fl_ + 5; r_ = fm_root(fd_); FMSTEP[side_].append((fl_, fd_, gz3((r_.x + (0.08 if side_ == "L" else -0.08), r_.y - 0.38)), 0.16))
    side_ = "R" if side_ == "L" else "L"; fl_ += 5
def fm_plant(s_, rest):
    ev = FMSTEP[s_]
    def fn(f):
        cur = rest
        for (fl, fd, tgt, arc) in ev:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
FARM.plant["L"] = fm_plant("L", gz3((FM0.x, FM0.y - 0.12))); FARM.plant["R"] = fm_plant("R", gz3((FM0.x, FM0.y + 0.12)))
k_raw = FARM.key
def k(f, **kw): return k_raw(f + 5 if f >= 99 else f, **kw)   # v11: his take f110 with the buyer, points, runs at f132
k(-6, pL=1, pR=1, dir=1, turn=0.35, aLx=-0.55, aLy=2.6, aRx=0.6, aRy=2.6, eL=-1, eR=-1, fL=0, fR=0, eo=0.6, arc=0.2, mo_smile=0.35, mo_open=0.0, look=0.7, lean=4, tilt=-3)
for i, f in enumerate(range(0, 98, 9)): k(f, tilt=(-5 if i % 2 else 1), hdy=(0.02 if i % 2 else -0.01), mo_open=(0.12 if i % 3 == 0 else 0.0))
k(100, look=1.0, eo=0.85, ew=0.3, mo_smile=0.0, mo_open=0.2)
k(102, hop=0.0, hat_lift=0.0); k(105, hop=0.22, squash=1.12, hat_lift=0.4, eo=1.0, ew=1.0, mo_open=0.95, mo_wide=0.5, brow=0.3, brow_lift=0.35, aLx=-0.8, aLy=4.9, aRx=0.9, aRy=5.1)
k(108, hop=0.0, squash=0.95, hat_lift=0.05)
k(112, aRx=1.7, aRy=4.3, fR=1, eR=1, aLx=-0.6, aLy=2.7, mo_open=0.7, look=1.0, lean=-4)
for i, f in enumerate(range(113, 125, 2)): k(f, aRx=1.7 + (0.12 if i % 2 else 0.0), aRy=4.3 + (0.15 if i % 2 else 0.0), mo_open=0.85 if i % 2 else 0.5)
k(125, look=1.0, eo=1.0, ew=1.0, aRx=1.0, aRy=4.0, mo_open=0.6)
k(127, look=-1.0, dir=-1, turn=0.85, pL=1, pR=1, hop=0.12, squash=1.1, hat_lift=0.3, mo_open=1.0, mo_wide=0.7, mo_teeth=1.0, brow=0.45, brow_lift=0.4, sweat=1.0, lean=-14)
for i, f in enumerate(range(129, NF + 8, 5)):
    s_ = 1 if i % 2 else -1
    k(f, aLx=-0.4 + 0.7 * s_, aLy=3.4 + 0.5 * s_, aRx=0.4 - 0.7 * s_, aRy=3.4 - 0.5 * s_, lean=-16 - 3 * s_, hop=0.05 + 0.05 * s_, hat_lift=0.15 + 0.1 * s_, mo_open=0.9 if i % 2 else 0.7)
FARM.solve(list(range(-6, NF + 7)))
TOONS = [BUY, FARM]
log("buyer + farmer keyed + solved")

# ---- his props: cane (L hand) and the wad (R hand)
TEX2 = os.path.join(HERE, "tex", "s2")
CANE = L2.PropCard("r5_cane", os.path.join(TEX2, "cane.png"), 0.0855, key, pivot=(0.5, 0.963))
WAD = L2.PropCard("r5_wad", os.path.join(TEX2, "wad.png"), 0.17, key, pivot=(0.5, 0.5), alts=(("fan", os.path.join(TEX2, "wad_fan.png")),))
def cam_axes():
    q = cam.matrix_world.to_quaternion(); return q, q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), q @ Vector((0, 0, 1))
import bmesh as _bm
_me = bpy.data.meshes.new("sweat_bead"); _b = _bm.new(); _bm.ops.create_uvsphere(_b, u_segments=16, v_segments=10, radius=1.0)
for _v in _b.verts: _v.co = Vector((_v.co.x, _v.co.y, _v.co.z * 1.35 - 0.25 * max(0.0, _v.co.z)))
_b.to_mesh(_me); _b.free(); BEAD = bpy.data.objects.new("sweat_bead", _me); sc.collection.objects.link(BEAD)
_bm_ = bpy.data.materials.new("sweat_bead_mat"); _bm_.use_nodes = True; _bp = _bm_.node_tree.nodes["Principled BSDF"]
_bp.inputs["Base Color"].default_value = S.lin("#7cc8f2"); _bp.inputs["Roughness"].default_value = 0.08
try: _bp.inputs["Emission Color"].default_value = S.lin("#a8dcf8"); _bp.inputs["Emission Strength"].default_value = 0.45
except Exception: pass
_me.materials.append(_bm_)
BEAD_INK = bpy.data.objects.new("sweat_bead_ink", _me.copy()); sc.collection.objects.link(BEAD_INK); BEAD_INK.data.materials.clear()
_im = bpy.data.materials.new("sweat_bead_ink"); _im.use_nodes = True; _ip = _im.node_tree.nodes["Principled BSDF"]; _ip.inputs["Base Color"].default_value = (0.012, 0.01, 0.02, 1); _ip.inputs["Roughness"].default_value = 1.0
BEAD_INK.data.materials.append(_im)
for _o in (BEAD, BEAD_INK): _o.visible_shadow = False
BEAD_F = (TAKE + 1, TAKE + 14)
def place_bead(f, X, Y, Z):
    """as the grin drops, ONE big sweat bead rolls down his temple"""
    if not (BEAD_F[0] <= f <= BEAD_F[1]): BEAD.hide_render = True; BEAD_INK.hide_render = True; return
    BEAD.hide_render = False; BEAD_INK.hide_render = False; t = (f - BEAD_F[0]) / float(BEAD_F[1] - BEAD_F[0])
    hd = BUY.o_head; c_ = hd.matrix_world @ (sum((Vector(v) for v in hd.bound_box), Vector()) / 8.0)
    w_ = (hd.matrix_world.to_scale().x) * (max(v[0] for v in hd.bound_box) - min(v[0] for v in hd.bound_box))
    r_ = w_ / 4.0
    BEAD.location = c_ + X * (r_ * (0.6 + 0.12 * t)) + Y * (r_ * (0.5 - 0.85 * t * t)) + Z * 0.08
    k_ = 0.11 * r_ * min(1.0, (f - BEAD_F[0] + 1) / 3.0); BEAD.scale = (k_, k_, k_ * (1.0 + 0.25 * t)); BEAD.rotation_mode = 'QUATERNION'; BEAD.rotation_quaternion = Y.to_track_quat('Z', 'X')
    BEAD_INK.location = BEAD.location - Z * 0.015; BEAD_INK.scale = tuple(v * 1.22 for v in BEAD.scale); BEAD_INK.rotation_mode = 'QUATERNION'; BEAD_INK.rotation_quaternion = BEAD.rotation_quaternion
def place_props(f):
    q, X, Y, Z = cam_axes()
    place_bead(f, X, Y, Z)
    hL = BUY.hands["L"].location.copy(); hR = BUY.hands["R"].location.copy()
    WAD.o.hide_render = False; WAD.look("fan")
    ang = 28.0 * math.sin(f * 0.75) if f < TAKE else 18.0 * math.sin(f * 0.6)
    WAD.place(cam, hR + Y * 0.03, ang, toward=0.06)
    if f <= TAKE - 1: CANE.place(cam, hL, 28.0 + 14 * math.sin(2 * math.pi * f / (2 * STRUT_T)) * (1 - sm(98, 104, f)), toward=0.02)
    else:   # the take flings it: it spins off up and away, lands on the road (one bounce); the flood takes it
        ff = f - TAKE + 1; h0 = BUY_HL; fa = min(ff, 13.0); t = fa / 24.0
        p = h0 + X_TAKE * (-0.9 * fa / 13.0) + Vector((0, 0, 1.4 * t - 4.41 * t * t)); zg = gz(p.x, p.y) + 0.05
        ang = 28.0 + 30.0 * fa + 6.0 * max(0.0, ff - 13) * math.exp(-max(0.0, ff - 13) / 6.0)
        p.z = max(zg, p.z) + 0.12 * bump(13, 16, 20, ff)
        tw = t_front(p.y + 0.3)
        if f > tw:   # swept off with the water (-y), spinning
            fl_ = f - tw; p = Vector((p.x + 0.3 * sm(0, 10, fl_), p.y - 0.4 * fl_, 0)); zz = FLOOD.surf(p.x, p.y, f)
            p.z = (zz if zz is not None else gz(p.x, p.y)) + 0.08; ang += 25.0 * fl_
        CANE.place(cam, p, ang, toward=0.02)

# ================================================================ the camera
# f1-30: the v7 opening on him (a slow creep). f31 CUT. f31-: one position spline (P_KEYS); the aim slides from "down the
# line" (the rows ahead) onto him (time-smoothed), lifts for the rearing wave; after the hit the whole rig rides with him
# (his smoothed path added to the spline), so it eases from rest into the ride - no jolt
CAM1 = FL.KeyCam([(1, Vector((BX + 0.55, -3.0, 1.45)), Vector((BX + 0.25, 0.0, 1.5)), 30.0),
                  (28, Vector((BX + 0.62, -2.55, 1.5)), Vector((BX + 0.22, 0.0, 1.55)), 31.0),
                  (40, Vector((BX + 0.66, -2.33, 1.53)), Vector((BX + 0.2, 0.0, 1.57)), 31.5)])
_HS = {}
def HS(f):
    """his position, smoothed (sigma 3.5 f): the aim and the ride follow him without snapping"""
    k_ = round(f, 3)
    if k_ not in _HS:
        ws = [(math.exp(-0.5 * (d_ / 3.5) ** 2), b_root(f + d_)) for d_ in range(-10, 11)]
        _HS[k_] = sum((p_ * w_ for w_, p_ in ws), Vector()) / sum(w_ for w_, _ in ws)
    return _HS[k_]
H_REST = Vector((BX, BY, gz(BX, BY)))
CAM_LENS = [(31, 26.0), (82, 26.0), (104, 33.0), (113, 33.5), (124, 28.5), (136, 27.0), (152, 29.0), (NF, 32.0)]
_CHL = [(f_, math.log(n_)) for f_, n_ in CAM_LENS]
def cam_at(f):
    if f < CUT: return CAM1.at(f)
    g = G(f)
    d_ = HS(f) - H_REST; L = P_spl(f) + Vector((d_.x, d_.y, 0.6 * d_.z))
    ya = L.y + (12.0 if V15 else 8.0 + 4.0 * ss((g - 33) / 18.0)); A_line = Vector((rx(ya) + 0.3, ya, 0.5))   # opens on the front rows
    A_him = HS(f) + Vector((0.0, 1.6, 1.35))
    A = A_line.lerp(A_him, ss((g - 82) / 22.0))
    A = A + Vector((-0.25, -0.5, 0.1)) * ss((f - 110) / 12.0) * (1 - ss((f - 127) / 11.0))   # v11b: keep him whole in frame through the take + jets
    A = A + Vector((0, 1.4, 1.6)) * ss((f - 121) / 14.0) * (1 - ss((f - HIT - 2) / 14.0))   # the rear-up: room for the wave over him
    w12 = 1.0 - ss((g - V12_F0) / max(1.0, V12_F1 - V12_F0))    # v12: the pull-back rides higher and wider
    L = L + Vector((0.0, -V12_BACK * w12, V12_UP * w12))
    if V14:
        # v14: the side view of the line (v13) no longer swings back as a separate move - it unwinds as one slow, continuous
        # drift: mostly while travelling, then the last ~15 deg as a slow orbit to the LEFT around him (f88-136)
        w13 = max(0.0, _mc(W13_K, f))
        wa = w13 * (1.0 - ss((g - 82) / 22.0))   # the aim offset only while looking along the line: on him it is a true orbit
        L = L + Vector((V13_SIDE * w13, 0.0, V13_UP * w13)); A = A + Vector((-0.35 * V13_SIDE * wa, -V13_AIMBACK * wa, 0.0))
        po = V14_PULL * ss((f - 88) / 34.0) * (1.0 - ss((f - 128) / 12.0))   # ...and pulls out a little (handing over to the wave pull-back)
        fw_ = Vector((A.x - L.x, A.y - L.y, 0.0)).normalized(); L = L - fw_ * po + Vector((0, 0, 0.25 * po))
    elif V13_SIDE:
        w13 = (1.0 - ss((f - V13_F0) / max(1.0, V13_F1 - V13_F0))) * (1.0 if f >= CUT else 0.0)
        L = L + Vector((V13_SIDE * w13, V13_FWD * w13, V13_UP * w13)); A = A + Vector((-0.35 * V13_SIDE * w13, -V13_AIMBACK * w13, 0.0))
    if V15:   # v15 (user: "see more of the cows on the right, just move the camera around the buyer slightly"): on him the
        # camera steps ~1 m to its LEFT around him and aims a touch right of him, and stays there (no move back)
        w15 = ss((f - 92) / 38.0)
        L = L + Vector((-V15_ORBIT * w15, 0.0, 0.0)); A = A + Vector((V15_AIMR * w15, 0.0, 0.0))
    return L, A, math.exp(_mc(_CHL, g)) * (1.0 - (1.0 - V12_LENSK) * w12)
V12_UP = float(arg("--v12up", "1.3")); V12_BACK = float(arg("--v12back", "1.0")); V12_LENSK = float(arg("--v12lens", "0.86"))
V12_F0 = float(arg("--v12f0", "80")); V12_F1 = float(arg("--v12f1", "98"))
V13_SIDE = float(arg("--v13side", "3.5")); V13_UP = float(arg("--v13up", "0.5")); V13_FWD = float(arg("--v13fwd", "0")); V13_AIMBACK = float(arg("--v13aimback", "3"))
V13_F0 = float(arg("--v13f0", "80")); V13_F1 = float(arg("--v13f1", "98"))
W13_K = [(31, 1.0), (60, 0.9), (84, 0.42), (110, 0.2), (136, 0.0), (NF + 10, 0.0)]
V14_PULL = float(arg("--v14pull", "0.7"))
V15 = arg("--v15", "1") == "1"; V15_ORBIT = float(arg("--v15orbit", "1.3")); V15_AIMR = float(arg("--v15aimr", "0.5"))
class OneCam:
    def at(self, f): return cam_at(f)
    def set(self, cam, f):
        l, a, n = cam_at(f); cam.location = l; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (a - l).to_track_quat("-Z", "Y"); cam.data.lens = n
CAMK = OneCam()
CUTS = [CUT]
CHK["row_pops"] = sorted(((y, round(t, 1)) for y, t in ROW_T.items()), reverse=True)
CHK["cam_path"] = {f: [round(v, 2) for v in cam_at(f)[0]] + [round(cam_at(f)[2], 1)] for f in range(1, NF + 1, 6)}

# ================================================================ spray + money
def crest_emitters(f):
    y0 = yf(f)
    if y0 is None or crest(f) < 0.25 or f < GUSH + 6: return []
    out = []
    for i in range(7):
        u = -0.85 + 1.7 * i / 6; x = rx(y0) + u * 4.2; z = surf_at(x, y0 + 0.7, f)
        out.append((Vector((x, y0 + 0.55, z)), Vector((0.0, -2.8, 1.6)), 3, 1.1))
    if 130 <= f <= HIT + 2:   # the curling lip throws spray off its top
        Hc = crest(f); s0_ = FLOOD.shape(Hc)[0]; yl_ = y0 + s0_ - LIPX(f) * 0.85; zl_ = gz(rx(yl_), yl_) + depth(f) + Hc * 0.97
        for i in range(6):
            u = -0.8 + 1.6 * i / 5; out.append((Vector((rx(yl_) + u * 4.0, yl_, zl_)), Vector((0.0, -3.2, 1.4)), 4, 1.4))
    if HIT - 1 <= f <= HIT + 7:   # the hit: a burst round him
        p = b_root(f) + Vector((0, 0, 0.9)); out.append((p, Vector((0, -1.4, 3.0)), 16 if f <= HIT + 2 else 8, 2.2))
    if f > HIT + 7:
        p = b_root(f) + Vector((0, 0, 0.6)); out.append((p, Vector((0, -1.5, 1.2)), 5, 1.2))
    return out
SPRAY = FL.Spray(crest_emitters, life=14)
JET_SPLASH_AT = {}
def jet_emitters(f): return JET_SPLASH_AT.get(int(f), [])
SPRAY2 = FL.Spray(jet_emitters, life=10, name="jetspray")

BILLM = S.bill_mat().copy(); BILLM.name = "bill_wet_r6"
for n_ in BILLM.node_tree.nodes:
    if n_.type == "BSDF_PRINCIPLED":
        n_.inputs["Roughness"].default_value = 0.18
        try: n_.inputs["Coat Weight"].default_value = 0.6; n_.inputs["Coat Roughness"].default_value = 0.08
        except Exception: pass
BILL_N, BILL_K = 12, 1.9
BILLS = []
rb = random.Random(5)
for i in range(BILL_N):
    o = FL.bill_mesh("bill%d" % i, BILLM); o.scale = (BILL_K,) * 3
    BILLS.append(dict(o=o, kind=("drop" if i < 3 else ("ride" if i % 2 == 0 else "swirl")), th=6.28 * i / BILL_N + rb.uniform(-0.2, 0.2), om=rb.uniform(0.07, 0.12) * rb.choice((-1, 1)),
                      r=rb.uniform(0.55, 1.5), h=rb.uniform(-0.2, 1.4), rot=Vector((rb.uniform(0, 6.3), rb.uniform(0, 6.3), rb.uniform(0, 6.3))),
                      rv=Vector((rb.uniform(-0.5, 0.5), rb.uniform(-0.5, 0.5), rb.uniform(-0.4, 0.4))), ph=rb.uniform(0, 6.3), t_land=rb.uniform(150, 168),
                      dx=rb.uniform(-0.5, 0.5), dy=rb.uniform(-0.3, 0.3)))
HB = HIT + 1
for b in BILLS: b["t_land"] += HB - 139
def place_bills(f):
    hR = BUY_HR.get(f) or Vector((BX, BY, 1.2)); C = b_root(f) + Vector((0, 0, 1.3))
    for i, b in enumerate(BILLS):
        o = b["o"]
        if b["kind"] == "drop":   # the take: a few bills jump out of the wad and flutter down to the road (then the flood takes them)
            fa = TAKE + 2 * i
            if f < fa: o.hide_render = True; continue
            o.hide_render = False; t = (f - fa) / 24.0; h0 = BUY_HR.get(fa, hR)
            p = h0 + Vector((0.15 * math.sin(t * 9 + i) + 0.25 * (i - 2) * min(1, t * 2), 0.3 * (i - 2) * min(1.0, t), 0.9 * t - 2.2 * t * t))
            zg = gz(p.x, p.y) + 0.012
            if p.z <= zg:
                p.z = zg; rot = Vector((0, 0, b["th"]))
                zz = FLOOD.surf(p.x, p.y, f)
                if zz is not None:
                    fl = f - t_front(p.y); p = p + Vector((0.2 * math.sin(fl * 0.2 + i), -0.4 * max(0, fl), 0)); p.z = (FLOOD.surf(p.x, p.y, f) or zz) + 0.03; rot = Vector((0.2 * math.sin(f * 0.5 + i), 0.15, b["th"] + 0.2 * fl))
            else: rot = b["rot"] + b["rv"] * (f - fa) * 1.2
            o.location = p; o.rotation_euler = rot; FL.bend_bill(o, 0.4 * math.sin(f * 1.1 + i)); continue
        if f < HB: o.hide_render = True; continue
        o.hide_render = False; t = f - HB
        burst = sm(HB, HB + 7, f)
        th = b["th"] + b["om"] * t; r = 0.15 + b["r"] * burst + 0.12 * math.sin(t * 0.3 + b["ph"])
        p_sw = C + Vector((r * math.cos(th), r * math.sin(th) * 0.8, b["h"] * burst + 0.25 * math.sin(t * 0.2 + b["ph"])))
        p = hR.lerp(p_sw, smoother(t / 5.0))
        rot = b["rot"] + b["rv"] * t * 0.9
        if b["kind"] == "ride" and f >= b["t_land"]:   # down onto the water and away with it, spinning
            tl = b["t_land"]; th_l = b["th"] + b["om"] * (tl - HB); Pl = b_root(tl) + Vector((0, 0, 1.3)) + Vector((b["r"] * math.cos(th_l), b["r"] * math.sin(th_l) * 0.8, 0))
            fl = f - tl; q_ = Vector((Pl.x + b["dx"] * fl * 0.05, Pl.y - 0.3 * fl, 0)); zz = surf_at(q_.x, q_.y, f) + 0.03
            p_air = p.copy(); w = smoother(fl / 4.0); q_.z = zz; p = p_air.lerp(q_, w)
            rot = rot.lerp(Vector((0.15 * math.sin(f * 0.6 + i), 0.1, b["th"] + 0.25 * fl)), w)
        o.location = p; o.rotation_euler = rot; FL.bend_bill(o, 0.45 * math.sin(f * 0.7 + b["ph"]))

# ================================================================ pre-pass: every frame's hand positions + jet sources
BUY_HR = {}; BUY_HL = None; X_TAKE = None; JETSRC = {}
def jet_sources(f):
    out = []
    for nm, c in COWS.items():
        arm = c["arm"]; pw = jet_power(f, c["ph"], FIRE[nm])
        if pw <= 0.01: continue
        tb = arm.matrix_world @ arm.pose.bones["Tail1"].head
        yw = TRACK[nm][min(NF, f) - 1][2]; back = Vector((-math.cos(yw), -math.sin(yw), 0))
        out.append((tb + back * 0.06 + Vector((0, 0, -0.16)), back, pw, c["ph"]))
    for fc in FAR:
        pw = jet_power(f, fc["seed"], t_fire(fc["y"]))
        if pw <= 0.01: continue
        yw = fc["yaw"]; R = Matrix.Rotation(yw, 4, "Z"); tb = Vector((fc["x"], fc["y"], gz(fc["x"], fc["y"]))) + (R @ TB_COW) * fc["s"]
        back = Vector((-math.cos(yw), -math.sin(yw), 0)); out.append((tb + back * 0.06 + Vector((0, 0, -0.16)), back, pw, fc["seed"]))
    return out
for f in range(1, NF + 1):
    sc.frame_set(f); CAMK.set(cam, f); bpy.context.view_layer.update()
    for t_ in TOONS: t_.pose(f)
    bpy.context.view_layer.update()
    BUY_HR[f] = BUY.hands["R"].location.copy()
    if f == TAKE - 1: BUY_HL = BUY.hands["L"].location.copy(); X_TAKE = cam_axes()[1]
    if f >= GUSH - 1:
        JETSRC[f] = jet_sources(f)
        land = []
        _cl = cam.location.copy()
        for (P0, back, pw, sd) in sorted(JETSRC[f], key=lambda s_: (s_[0] - _cl).length)[:14]:
            v0 = FL.JET_V0 * (0.55 + 0.45 * pw); up_ = FL.JET_UP; T = (up_ * v0 + math.sqrt((up_ * v0) ** 2 + 2 * 9.8 * max(0.05, P0.z - 0.1))) / 9.8
            land.append((P0 + back * v0 * T + Vector((0, 0, up_ * v0 * T - 4.9 * T * T)), back * 1.2, 3, 0.9))
        JET_SPLASH_AT[f] = land
log("pre-pass done")

# ================================================================ checks
mins = dict(cow_cow=(9, None, 0), buyer_cow=(9, None, 0), cam_cow=(9, None, 0), cam_jam=(9, None, 0), cam_water=(9, 0), cam_front=(99, 0), cam_buyer=(9, 0), jet_buyer=(9, 0))
CW = list(COWS)
for f in range(1, NF + 1):
    D = {nm: RC.wdiscs(Vector((TRACK[nm][f - 1][1].x, TRACK[nm][f - 1][1].y, 0)), TRACK[nm][f - 1][2], DISC) for nm in CW}
    for i, n1 in enumerate(CW):
        for n2 in CW[i + 1:]:
            g = min((c - q).length - r - rq for c, r in D[n1] for q, rq in D[n2])
            if g < mins["cow_cow"][0]: mins["cow_cow"] = (round(g, 3), (n1, n2), f)
    bp = b_root(f); bp2 = Vector((bp.x, bp.y, 0))
    for nm in CW:
        g = min((bp2 - q).length - 0.3 - rq for q, rq in D[nm])
        if g < mins["buyer_cow"][0]: mins["buyer_cow"] = (round(g, 3), nm, f)
    l_, a_, n_ = cam_at(f); c2 = Vector((l_.x, l_.y, 0))
    for nm in CW:   # the lens over a cow must clear its back (~1.6 m) by 0.6 m
        g = min((c2 - q).length - rq for q, rq in D[nm]) if l_.z < 2.2 else 9
        if g < mins["cam_cow"][0]: mins["cam_cow"] = (round(g, 3), nm, f)
    for j in JAM:
        g = (c2 - Vector((j["x"], j["y"], 0))).length - 1.6 if l_.z < 2.2 else 9
        if g < mins["cam_jam"][0]: mins["cam_jam"] = (round(g, 3), (round(j["x"], 1), round(j["y"], 1)), f)
    zw = FLOOD.surf(l_.x, l_.y, f)
    if zw is not None:
        g = l_.z - zw
        if g < mins["cam_water"][0]: mins["cam_water"] = (round(g, 3), f)
    y0 = yf(f)
    if y0 is not None:
        g = (y0 - LIPX(f)) - l_.y   # the lens stays ahead of the front (+ its curled lip)
        if g < mins["cam_front"][0]: mins["cam_front"] = (round(g, 3), f)
    g = (l_ - (bp + Vector((0, 0, 1.0)))).length
    if g < mins["cam_buyer"][0]: mins["cam_buyer"] = (round(g, 3), f)
    if f in JETSRC and f < HIT:   # no jet lands on him before the wave does
        for (P0, back, pw, sd) in JETSRC[f]:
            v0 = FL.JET_V0 * (0.55 + 0.45 * pw); T = (FL.JET_UP * v0 + math.sqrt((FL.JET_UP * v0) ** 2 + 2 * 9.8 * max(0.05, P0.z - 0.1))) / 9.8
            g = (Vector((P0.x, P0.y, 0)) + back * v0 * T - bp2).length
            if g < mins["jet_buyer"][0]: mins["jet_buyer"] = (round(g, 3), f)
CHK["gaps"] = mins
rows = []
for f in [f_ for f_ in range(1, NF + 1) if not any(c_ - 1 <= f_ <= c_ for c_ in CUTS)]:
    l0, a0, n0 = cam_at(max(1, f - 1)); l1, a1, n1 = cam_at(min(NF, f + 1)); hfov = 2 * math.atan(10.125 / n0)
    d0 = (a0 - l0).normalized(); d1 = (a1 - l1).normalized(); span = min(NF, f + 1) - max(1, f - 1)
    rows.append(dict(f=f, rot_fw_s=round(math.acos(max(-1, min(1, d0.dot(d1)))) / hfov * FPS / span, 3), mps=round((l1 - l0).length * FPS / span, 3), lens=round(n0, 1)))
CHK["camera_peak_rot_fw_s"] = max(rows, key=lambda r: r["rot_fw_s"]); CHK["camera_rows"] = rows
log("CHK gaps", CHK["gaps"]); log("CHK cam peak", CHK["camera_peak_rot_fw_s"])
json.dump(CHK, open(os.path.join(HERE, "dbg", "r5_flood_checks_%s.json" % TAG), "w"), indent=1, default=str)
if "--simonly" in a:
    log("SIMONLY done"); sys.exit(0)

# ================================================================ render
FACEPNG = FL.paint_faces_r6(TOONS, list(range(1, NF + 1)))
log("faces painted")
if "--facesonly" in a: log("FACESONLY done"); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
def dof_at(f):   # beat 1 on him; the pull-back focuses on the row about to pop; then on him
    l_, a_, n_ = cam_at(f); fw = (a_ - l_).normalized()
    dist = lambda p: max(0.4, (p - l_).dot(fw))
    him = dist(b_root(f) + Vector((0, 0, 1.3)))
    if f < CUT: return him, 6.0
    yp = l_.y + 9.0; row = dist(Vector((rx(yp), yp, 1.0)))
    w = ss((f - 84) / 16.0)
    return row + (him - row) * w, 12.0 - 3.0 * w - 1.5 * sm(128, 138, f)
if "--reverse" in a: FRAMES = list(reversed(FRAMES))
for f in FRAMES:
    fp_ = os.path.join(OUT, "f%04d.png" % f)
    sc.frame_set(f); CAMK.set(cam, f)
    fd, fst = dof_at(f); cam.data.dof.focus_distance = fd; cam.data.dof.aperture_fstop = fst
    def pose_all(f_, sub):
        CAMK.set(cam, f_); bpy.context.view_layer.update()
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        bpy.context.view_layer.update()
        place_props(f_); place_bills(f_)
        FLOOD.update(f_); JETS.update(f_, JETSRC.get(f_, [])); SPRAY.update(f_); SPRAY2.update(f_)
    TR.render_mblur(sc, fp_, f, pose_all, (0.0,), SPP, None)
    log("frame %d" % f)
log("DONE")
