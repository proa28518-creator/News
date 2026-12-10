"""01 salted cows r6 v4 - section XRAY: VO 46.79-60.54 s, 330 frames (frame 1 = 46.79 s). (v3: dbg/anim_r6p_xray_v3_src.py)
"and chased his new cows down the road to the city. You see, salt makes a cow thirsty, and water is heavy. Every cow was
carrying about eighty pounds of river. He hadn't sold cows. He'd sold water, at beef prices."
v4 (user, via the coordinator):
  f1-44     the BUYER chases his new herd down the road (unchanged chase).
  f42-104   ONE smooth glide (no cut) round onto C1's west flank until it is exactly side-on, tracking it at a run.
  f100-112  the X-ray screen slides on from screen-left over the still-RUNNING cow; as it lands (f112) the cow, the herd,
            the buyer and the dust all FREEZE. The camera coasts to a stop and keeps a slow drift.
  f108-206  inside the X-ray (frozen): salt grains fall into the mouth and down the throat, glowing; the tongue lolls out,
            drool drips, the eyes go big; a stream of water pours down the throat; the stomach and the belly swell HUGE
            and dangle, sloshing; the WATER gauge pops (f146) and lands on 80 LBS at f196 ("eighty pounds").
  f208-220  the screen slides off to the right; at f220 everything thaws and runs on (C1 heavy and slow, belly swinging).
  f234-330  hard cut: HE holds up a plain glass of water, proud. A price tag on a string drops off it and flips into view
            (a steak picture); the price spins $1 -> $9,999 (f283-304) and the tag gets HUGE (f296-311); grin, brows waggle.
blender -b -y --factory-startup -P anim_r5_xray.py -- --out DIR [--eevee] [--samples 8] [--pct 50] [--frames 1-330 | a,b,c]
  [--simonly | --camonly] [--nolock | --haslock]   (the render loop takes the machine-wide mkdir GPU lock: dbg/gpu_lock)
Flicker lock: fixed seed, no motion blur, no adaptive sampling (sets.render_settings)."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import r4lib as R4
import toonrig as TR
import s3lib as L3
import s2lib as L2
import r5lib_xray as X
from s3lib import rx, drx

FPS = 24; NF = 330; T0 = 46.79
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r6p_xray_test")))
SPP = int(arg("--samples", "4")); PCT = int(arg("--pct", "50")); EEVEE = "--eevee" in a
CAMONLY = "--camonly" in a
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
TAG = os.path.basename(OUT.rstrip("/\\"))
LOCK = os.path.join(HERE, "dbg", "gpu_lock")
t0 = time.time()
def log(*x): print("[xray %.0fs]" % (time.time() - t0), *x, flush=True)
def sm(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def smooth(x0, x1, f): return sm((f - x0) / max(1e-6, x1 - x0))
def bump(fa, fb, fc, f): return smooth(fa, fb, f) * (1 - smooth(fb, fc, f))
CHK = dict(notes=[])
TEX5 = X.TEXD; TEX2 = os.path.join(HERE, "tex", "s2")

# ================================================================ 1. the set: the day road (cached)
bpy.ops.wm.read_factory_settings(use_empty=True)
BUILD_CAM = (2.0, 48.0, 1.9)
CACHE = R4.set_cache_path(HERE, "r5_xray_road", "v1", BUILD_CAM)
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
    W = S.build_road(time="noon", herd_n=0, herd_mode="gallop", cam=cam, skinny=0.0)
    for o in [o for o in bpy.data.objects if o.name.startswith("road_dust")]: bpy.data.objects.remove(o, do_unlink=True)
    key = W["key"]; R4.save_set_cache(CACHE, key)
gz = L3.ground_bvh()
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
SUN = bpy.data.objects.get("sun"); BFILL = bpy.data.objects.get("bounce_fill")
SUN_AZ = math.degrees(math.atan2(SUN["dir_from"][1], SUN["dir_from"][0])) if SUN else -50.0
CHK["light_ok"] = S.one_shadow_check()
if EEVEE:
    R4.use_eevee()
    nvol = 0
    for o in bpy.data.objects:   # Eevee renders volume haze as dots: drop the haze boxes
        if o.type != "MESH": continue
        for sl in o.material_slots:
            m_ = sl.material
            if m_ and m_.use_nodes:
                outn = next((n for n in m_.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
                if outn and outn.inputs["Volume"].is_linked and not outn.inputs["Surface"].is_linked: o.hide_render = True; nvol += 1; break
    w_ = sc.world
    if w_ and w_.use_nodes:
        for n in w_.node_tree.nodes:
            if n.type == "OUTPUT_WORLD" and n.inputs["Volume"].is_linked:
                for lk in list(n.inputs["Volume"].links): w_.node_tree.links.remove(lk)
    log("eevee: %d volume boxes hidden" % nvol)
log("set ready; sun az %.1f" % SUN_AZ)

# ================================================================ 2. timing: the run, the FREEZE
V = 0.175                      # run speed, m per (action) frame (4.2 m/s)
YB0 = 38.0                     # the buyer's y at t1
F_FZ, F_UNF = 112, 220         # v4: the world freezes only once the X-ray screen has landed on C1; it runs again after
G0, G1 = 42, 104               # v4: the camera's glide round onto C1's flank (one continuous move, no cut)
XS0, XS1 = 92, 112             # v4: the screen slides on from screen-left (head first) over the still-running cow
XO0, XO1 = 208, 219            # v4: ... and off to the right before the thaw
def tm(f):                     # action time
    f = int(round(f))
    return f if f < F_FZ else (F_FZ if f < F_UNF else f - (F_UNF - F_FZ))
def yb(t): return YB0 + V * (t - 1)
def buyer_root(t):
    y = yb(t); x = rx(y) + 0.12 + 0.06 * math.sin(t * 0.52); return gz3((x, y))

# ================================================================ 3. the herd (outer lanes: the buyer reads in the middle)
HERD = [("C1", 4, -0.95, 3.0), ("C2", 1, 1.5, 2.3), ("C3", 6, 1.75, 6.1), ("C4", 3, -1.9, 11.0), ("C5", 8, 2.2, -1.0), ("C6", 5, -2.1, 0.6)]
HD = {nm: dict(seed=sd, dx=dx, dy=dy) for nm, sd, dx, dy in HERD}
LANE4 = {"C1": 1.55, "C2": 3.0, "C3": 2.85, "C5": 3.3, "C6": -1.2}   # v4: C1 moves east (room for the side-on camera inside the
#   west fence, 4.5 m off the road centre); the east cows make room; C6 moves in so it stays out of the side-on frame
def lane_dx(nm, t):
    d0 = HD[nm]["dx"]; return d0 + (LANE4.get(nm, d0) - d0) * smooth(30, 76, t)
def c1_lag(t):   # v4: after the thaw C1 runs heavy: it slows to 60 % of the herd's pace (belly full of water)
    dt = t - F_FZ
    if dt <= 0: return 0.0
    return 0.4 * V * sum(smooth(0, 6, k + 0.5) for k in range(int(dt))) + 0.4 * V * (dt - int(dt)) * smooth(0, 6, dt)
def herd_y(nm, t):
    c = HD[nm]; y = yb(t) + c["dy"] + 0.3 * math.sin(t * 0.07 + c["seed"])
    if nm == "C6": y -= 3.2 * smooth(30, 90, t)   # v4: C6 drops back, out of the side-on frame
    return y - c1_lag(t) if nm == "C1" else y
def herd_p(nm, t, old=False):
    y = herd_y(nm, t); return Vector((rx(y) + (HD[nm]["dx"] if old else lane_dx(nm, t)), y))
P1 = herd_p("C1", 68, old=True)                  # v3's C1 freeze spot: it still pins C7's lane
YAW1 = math.atan2(1.0, drx(P1.y))
VA = Vector((0.5, -0.866, 0)).normalized(); DA = 5.6     # shot A looks SE at the frozen cow: a 3/4 front view (the whole cow fits the tall frame)
CA = Vector((P1.x, P1.y, 0)) - VA * DA; CA.z = gz(CA.x, CA.y) + 1.30
# the two wipe cows: C7 crosses shot A's lens as time restarts, C8 crosses shot B's lens as it opens
F_WIPE = 234
Y_B = 58.0; XT = rx(Y_B) - 7.0                   # HE's table on the west verge, outside the fence
TBL = Vector((XT, Y_B, gz(XT, Y_B)))
CB = Vector((XT - 2.55, Y_B - 0.35, 0.0)); CB.z = gz(CB.x, CB.y) + 1.42
X7 = CA.x + VA.x * 1.2; Y7P = CA.y + VA.y * 1.2        # the wipe point: 1.2 m in front of shot A's lens
def c7_y0(t): return yb(t) - 1.6
Y7_0 = c7_y0(F_FZ)
DRIFT = Vector((0.0058, 0.0038, 0.0012))   # v3: orbits away from the west fence (the other way ran the lens into a rail at f224)            # the freeze's never-still orbit (perpendicular to VA), per frame from f112
X7b = CA.x + DRIFT.x * (F_WIPE - 112) + VA.x * 1.08; Y7Pb = CA.y + DRIFT.y * (F_WIPE - 112) + VA.y * 1.08   # after the thaw it cuts a little nearer the lens (clear of C6)
V7 = (Y7Pb - Y7_0) / (F_WIPE - F_UNF)            # it reaches the lens exactly on the wipe frame
def c7_p(f):
    if True: y = c7_y0(tm(f)); return Vector((X7 - rx(Y7P) + rx(y), y))   # v3 (user: a cow walking across the lens looks bad): no wipe, it just runs on
    elif f < F_WIPE + 3: y = Y7_0 + V7 * (f - F_UNF)
    else: y = Y7_0 + V7 * (F_WIPE + 3 - F_UNF) + V * (f - F_WIPE - 3)
    xb = X7 - rx(Y7P) + rx(y); xa = X7b - rx(Y7Pb) + rx(y)
    return Vector((xb + (xa - xb) * smooth(F_UNF, F_UNF + 8, f), y))
X8 = CB.x + 1.15
def c8_p(f): return Vector((X8, CB.y + 0.30 * (214 - F_WIPE)))   # v3: no wipe cow in shot B (it stays where it waited, out of shot B)   # waits in the field south of shot B, then crosses its lens
CHK["v7"] = round(V7, 3)
COWS = {}
CW = [nm for nm, *_ in HERD] + ["C7", "C8"]
SEEDS = dict({nm: sd for nm, sd, _, _ in HERD}, C7=2, C8=7)
for nm in ([] if CAMONLY else CW):
    xk = dict(tongue=1.0, lick=True) if nm == "C1" else {}   # v4: C1's tongue lolls out in the X-ray
    arm = TC.make_cow(seed=SEEDS[nm], at=(60 + len(COWS) * 5, -40, 0), yaw=math.pi / 2, action="Gallop", frame=1, bloat=1.0, scale=TC.COW_SCALE, **xk)
    piv, tilt = X.rig_pivots(arm, R4, 0.9)
    COWS[nm] = dict(arm=arm, seed=SEEDS[nm], piv=piv, tilt=tilt, body=L3.cow_body(arm))
log("cows built")
# ---- v4: C1's face parts (big eyes, the lolling tongue) get their origins on their own centres so they can scale in place
EYES, LIDS, TONGUE, MOUTH = [], [], [], None
def _centroid(o): return sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices))
def _reorigin(objs, cw):
    done = set()
    for o in objs:
        if o.data in done: continue
        cl = o.matrix_world.inverted() @ cw; users = [u for u in objs if u.data == o.data]
        mws = [u.matrix_world.copy() for u in users]
        o.data.transform(Matrix.Translation(-cl)); done.add(o.data)
        for u, m_ in zip(users, mws): u.matrix_world = m_ @ Matrix.Translation(cl)
    bpy.context.view_layer.update()
def SAG_KEY(c, down=0.42, out=0.20):
    """v4: a 'sag' shape key on C1: the belly swells out and drops (a dangling water belly). Only the barrel moves (torso
    vertex groups, not the legs: the rig's own bloat key leaks into the leg tops past 1.0, so bloat stays at 1.0)"""
    body = c["body"]; kbs = body.data.shape_keys.key_blocks; basis = kbs[0]
    bpy.context.view_layer.update()
    M = c["tilt"].matrix_world.inverted() @ body.matrix_world; M3i = M.to_3x3().inverted()
    P = [M @ v.co for v in basis.data]
    gn = {g.index: g.name for g in body.vertex_groups}
    TOR = {"Body", "Back", "Torso", "Torso2", "Torso3"}
    WT = []
    for v in body.data.vertices:
        wt = sum(g.weight for g in v.groups if gn.get(g.group) in TOR)
        wl = sum(g.weight for g in v.groups if any(k_ in gn.get(g.group, "") for k_ in ("Leg", "Shoulder", "Neck", "Head", "Tail")))
        WT.append(max(0.0, min(1.0, wt - wl)))
    big = [p for p, w_ in zip(P, WT) if w_ > 0.9]
    ex = [max(p[i] for p in big) - min(p[i] for p in big) for i in range(2)]; fa = 0 if ex[0] >= ex[1] else 1; la = 1 - fa
    fc = (max(p[fa] for p in big) + min(p[fa] for p in big)) / 2; fw = ex[fa] * 0.28
    band = [p for p in P if abs(p[fa] - fc) < 0.15 * ex[fa]]          # between the legs: the lowest point there is the belly
    zlo = min(p.z for p in band); zhi = max(p.z for p in band); zm = zlo + 0.55 * (zhi - zlo)
    lc = (max(p[la] for p in big) + min(p[la] for p in big)) / 2
    vec = []
    for p, w_ in zip(P, WT):
        if w_ < 1e-3: vec.append(Vector()); continue
        if p.z < zlo - 0.02: vec.append(Vector()); continue            # below the belly line: legs
        low = max(0.0, min(1.0, (zm - p.z) / max(1e-6, zm - zlo)))
        w = w_ * w_ * low ** 0.8 * math.exp(-((p[fa] - fc) / fw) ** 4)
        dl = [0.0, 0.0, -down * w]; dl[la] = (1.0 if p[la] > lc else -1.0) * out * w * (0.4 + 0.6 * (1 - low))
        vec.append(Vector(dl))
    me_ = body.data
    for _ in range(5):
        acc = [Vector() for _ in vec]; cnt = [0] * len(vec)
        for e in me_.edges:
            a_, b_ = e.vertices; acc[a_] += vec[b_]; acc[b_] += vec[a_]; cnt[a_] += 1; cnt[b_] += 1
        vec = [(vec[i] * 0.5 + acc[i] / cnt[i] * 0.5) if cnt[i] else vec[i] for i in range(len(vec))]
    vec = [v_ * (min(1.0, w_ / 0.6) ** 2) * (1.0 if p_.z >= zlo - 0.02 else 0.0) for v_, w_, p_ in zip(vec, WT, P)]   # never into the legs
    k = body.shape_key_add(name="sag", from_mix=False); k.slider_min = -0.3; k.slider_max = 1.6
    for i, dv in enumerate(vec): k.data[i].co = basis.data[i].co + M3i @ dv
    return k
if COWS:
    bpy.context.view_layer.update(); _sd = SEEDS["C1"]
    def _ob(n): return bpy.data.objects.get("cow%d_%s" % (_sd, n))
    for s_ in ("1", "-1"):
        e_ = _ob("eye" + s_)
        if e_ is None: continue
        grp = [o for o in [_ob(n + s_) for n in ("eye", "iris", "glint")] + [_ob(n + s_ + "_ink") for n in ("eye", "iris", "glint")] if o]
        _reorigin(grp, _centroid(e_)); EYES += grp
    LIDS = [o for o in (_ob("lid1"), _ob("lid-1"), _ob("lid1_ink"), _ob("lid-1_ink")) if o]
    MOUTH = _ob("mouth"); TONGUE = [o for o in (_ob("tongue"), _ob("tongue_ink")) if o]
    if MOUTH and TONGUE: _reorigin(TONGUE, _centroid(MOUTH))
    for o in TONGUE + ([MOUTH] if MOUTH else []): o.hide_render = True
    for o in EYES + TONGUE: o["s0"] = tuple(o.scale)   # bone-parented: the basis scale cancels the rig's 34.8x scale
    SAG = SAG_KEY(COWS["C1"])
    log("C1 face: %d eye parts, %d lids, tongue %d, mouth %s; sag key added" % (len(EYES), len(LIDS), len(TONGUE), bool(MOUTH)))
def belly_g(f): return smooth(130, 196, f)          # v4: the belly swells with the water
SAG_AMT = 1.0                                       # v5: how far the own-belly sag key goes at full water
gv, _ = L3.walk_gait_v(COWS["C1"]["arm"], "Gallop") if COWS else (0.112, None); gv = max(0.02, gv)
if COWS: ag = R4.cow_act("Gallop"); LC = ag.frame_range[1] - ag.frame_range[0]
else: LC = 14
PH0 = {"C1": 0.0, "C2": 4.0, "C3": 8.5, "C4": 2.5, "C5": 6.0, "C6": 10.0, "C7": 3.0, "C8": 7.0}
def cow_state(nm, f):
    """(xy, yaw, gait phase) at scene frame f (the herd and buyer live in action time tm(f))"""
    if nm == "C7":
        p = c7_p(f); t = tm(f)
        ph = PH0[nm] + (V / gv) * (t - 1)
        return p, math.pi / 2, ph
    if nm == "C8":
        return c8_p(f), math.pi / 2, PH0[nm] + (0.30 / gv) * max(f, 214)
    t = tm(f); p = herd_p(nm, t); lag = c1_lag(t) if nm == "C1" else 0.0
    return p, math.atan2(1.0, drx(p.y)), PH0[nm] + (V * (t - 1) - lag) / gv
def SAG_F(f):   # v5: C1's own belly (sag key): swells with the water, sloshes a little in the freeze, swings with every stride after
    g = belly_g(f); st_ = cow_state("C1", f)[2] / LC; th = smooth(F_UNF, F_UNF + 3, f)
    sl = g * (0.08 * math.sin(f * 0.45) * (1 - th) + 0.24 * math.sin(2 * math.pi * st_ - 1.2) * th)
    return max(0.0, SAG_AMT * (g + sl))
TRACKS = {}
for nm, c in COWS.items():
    tr = []
    for f in range(1, NF + 1):
        p, yw, _ = cow_state(nm, f); tr.append((f, p, yw, gz(p.x, p.y), 0.0, 0.0))
    TRACKS[nm] = tr
    X.bake_phase(c["arm"], c["piv"], c["tilt"], tr, lambda f, nm=nm: cow_state(nm, f)[2], "Gallop", "Idle", NF + 2, R4, yaw0=math.pi / 2)
    for f in range(1, NF + 1):   # a little body bounce with the stride (frozen with time)
        t = tm(f) if nm not in ("C7", "C8") else f
        amp = 0.025 + (0.03 * smooth(F_UNF, F_UNF + 4, f) if nm == "C1" else 0.0)    # v4: C1 bounces heavier after the thaw
        c["piv"].scale = (1.0, 1.0, 1.0 + amp * math.sin(2 * math.pi * cow_state(nm, f)[2] / LC + c["seed"])); c["piv"].keyframe_insert("scale", frame=f)
    c["ctl"] = R4.head_ctl(c["arm"], c["seed"])
    kb = c["body"].data.shape_keys.key_blocks if c["body"].data.shape_keys else None
    if kb and "bloat" in kb:
        kb["bloat"].slider_max = 1.4
        for f in range(1, NF + 1):
            t = tm(f) if nm not in ("C7", "C8") else f
            kb["bloat"].value = 1.0 + 0.06 * math.sin(2 * math.pi * t / 11.0 + c["seed"]); kb["bloat"].keyframe_insert("value", frame=f)
        if nm == "C1" and "sag" in kb:   # v4: the belly swells HUGE and dangles, sloshing (in the freeze: the water inside; after the thaw: every stride)
            kb["bloat"].slider_max = 1.5
            for f in range(1, NF + 1):
                g = belly_g(f)
                kb["bloat"].value = 1.0 + 0.06 * math.sin(2 * math.pi * tm(f) / 11.0 + c["seed"]) * (1 - g); kb["bloat"].keyframe_insert("value", frame=f)
                kb["sag"].value = SAG_F(f); kb["sag"].keyframe_insert("value", frame=f)   # v5: the cow's OWN belly swells (no bag)
    ctl = c["ctl"]; ctl.rotation_mode = "XYZ"; ph = c["seed"] * 1.3
    for f in range(1, NF + 1):
        t = tm(f) if nm not in ("C7", "C8") else f
        pitch = 0.05 * math.sin(2 * math.pi * t / 11.0 + ph); roll = 0.03 * math.sin(t * 0.13 + ph); yaw = 0.06 * math.sin(t * 0.05 + ph); ear = 0.2 * math.sin(t * 0.6 + ph)
        if nm == "C2": yaw += 0.35 * bump(30, 36, 50, t)          # glances back at the whooping buyer
        if nm == "C1": pitch += -0.10 * smooth(F_UNF, F_UNF + 6, f); ear += 0.5 * bump(104, 109, 116, t)   # v4: ears up as the screen lands; head low and heavy after
        ctl.location = (pitch, roll, yaw); ctl.keyframe_insert("location", frame=f)
        ctl.rotation_euler = (ear, 0, 0); ctl.keyframe_insert("rotation_euler", frame=f)
log("herd baked (gait v %.3f, cycle %d)" % (gv, LC))

# ================================================================ 4. camera: chase -> ONE glide round onto C1's flank -> freeze drift -> cut -> HE
def c1_center(f, old=False): p = herd_p("C1", tm(f), old); return Vector((p.x, p.y, gz(p.x, p.y) + 0.95))
def rig_chase(f):
    t = min(f, F_FZ); B = buyer_root(t); yc = B.y + 7.2; xc = rx(yc) + 0.12
    loc = Vector((xc, yc, gz(xc, yc) + 1.72 + 0.03 * math.sin(t * 0.52)))
    return loc, B + Vector((0, 0, 1.2)), 34.0
def road_HW(y): H = Vector((drx(y), 1.0, 0)).normalized(); return H, Vector((-H.y, H.x, 0))   # heading, west
def ease(x0, x1, f): t = max(0.0, min(1.0, (f - x0) / max(1e-6, x1 - x0))); return t * t * (3 - 2 * t)
# v4: the side-on distance: the whole cow (nose to tail) inside the viewer frame, the frame inside the tall picture's width
LENS_S = 22.0; TANH = 10.125 / LENS_S
def _c1_len(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get()
    b_ = COWS["C1"]["body"]; ev_ = b_.evaluated_get(dg_); mw_ = b_.matrix_world; c_ = c1_center(f); H_, _ = road_HW(c_.y)
    s_ = [(mw_ @ v.co - c_).dot(H_) for v in list(ev_.data.vertices)[::5]]
    return max(s_) - min(s_)
L_C1 = _c1_len(F_FZ) if COWS else 3.7
RIMW = L_C1 * 1.06 / (X.RIM_IN[2] - X.RIM_IN[0])
R_SIDE = RIMW / (2 * TANH * 0.94)
Z_SIDE = 1.30
def _polar_start():
    l_, _, _ = rig_chase(G0); c_ = c1_center(G0, old=True); H_, W_ = road_HW(c_.y); rel = l_ - c_
    return math.atan2(rel.dot(H_), rel.dot(W_)), math.hypot(rel.dot(H_), rel.dot(W_)), l_.z - gz(l_.x, l_.y)
PH_S, R_S, Z_S = _polar_start()
CHK["side"] = dict(c1_len=round(L_C1, 2), r_side=round(R_SIDE, 2), phi0=round(math.degrees(PH_S), 1), r0=round(R_S, 2))
log("side-on rig", CHK["side"])
def coast(f):   # after the freeze the dolly (which was running with the cow) coasts to a stop
    if f <= F_FZ: return 0.0
    return sum(1.0 - smooth(F_FZ, F_FZ + CO_N, k + 0.5) for k in range(F_FZ, int(f)))
CO_N = 14   # v5: a 14 f ease-out (ANIMATION_PRINCIPLES 3.3: landing ease >= 12 f)
def rig_side(f):
    """v4: one continuous move: the chase camera glides round the front of C1 onto its west flank (exactly side-on by
    G1), tracking it at a run; at the freeze it coasts to a stop around the cow, then a slow drift (a little push in,
    a little rise, a little arc); after the thaw it picks the run up again a beat late"""
    w = ease(G0, G1, f)
    c = c1_center(f, old=True).lerp(c1_center(f), smooth(G0, G0 + 30, f))
    if f > F_UNF: c = c1_center(F_UNF) + (c1_center(f) - c1_center(F_UNF)) * 0.8 * smooth(F_UNF, F_UNF + 12, f)
    H, W = road_HW(c.y)
    d = 0.0   # v5: the camera is STILL while the diagram plays (diagram rule); the diagram itself never stops moving
    phi = PH_S * (1 - w) + (V / R_SIDE) * coast(f) + math.radians(4.0) * d
    r = R_S + (R_SIDE - R_S) * w - 0.18 * d
    hz = Z_S + (Z_SIDE - Z_S) * w + 0.08 * d
    loc = c + (W * math.cos(phi) + H * math.sin(phi)) * r; loc.z = gz(loc.x, loc.y) + hz
    _, a_ch, n_ch = rig_chase(f)
    aim = a_ch.lerp(c + Vector((0, 0, -0.12)), ease(G0, G1 - 6, f))
    return loc, aim, n_ch + (LENS_S - n_ch) * ease(G0 + 6, G1, f)
HE_ROOT = gz3(TBL + Vector((0.62, 0.46, 0)))   # HE stands on the west verge (the road and the running herd behind him)
B_LOOK = Vector((1.0, 0.06, 0)).normalized(); B_XS = Vector((B_LOOK.y, -B_LOOK.x, 0))   # shot B: looking east; screen right
B_AIM = HE_ROOT + B_XS * 0.30 + Vector((0, 0, 1.30))
B_CAM = B_AIM - B_LOOK * 2.95; B_CAM.z = gz(B_CAM.x, B_CAM.y) + 1.42
def rig_B(f):
    k_ = max(0, f - F_WIPE)
    return B_CAM + (B_LOOK * 0.0030 + B_XS * 0.0028) * k_, B_AIM + B_XS * 0.0010 * k_, 38.0   # a slow creep in + a little arc
def cam_at(f):
    if f >= F_WIPE: return rig_B(f)
    if f <= G0: return rig_chase(f)
    return rig_side(f)
def cam_q(f):
    l_, a_, n_ = cam_at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
def cam_rows():
    rows = []
    for f in range(1, NF + 1):
        l_, q, n_ = cam_q(f); hfov = 2 * math.atan(10.125 / n_)
        l0, q0, _ = cam_q(max(1, f - 1)); l2, q2, _ = cam_q(min(NF, f + 1)); span = min(NF, f + 1) - max(1, f - 1)
        rot = math.acos(max(-1, min(1, (q0 @ Vector((0, 0, -1))).dot(q2 @ Vector((0, 0, -1)))))) / hfov * FPS / max(1, span)
        fw = q @ Vector((0, 0, -1))
        rows.append(dict(f=f, rot=round(rot, 3), mps=round((l2 - l0).length * FPS / max(1, span), 2), z=round(l_.z, 2), pitch=round(math.degrees(math.asin(fw.z)), 1)))
    return rows
if CAMONLY:
    rows = cam_rows()
    for r_ in rows:
        if r_["f"] % 4 == 0 or r_["rot"] > 1.0: print("CAM", r_)
    rr = sorted(r_["rot"] for r_ in rows if abs(r_["f"] - F_WIPE) > 1)
    print("CAM median rot %.3f fw/s; peak" % rr[len(rr) // 2], max((r_ for r_ in rows if abs(r_["f"] - F_WIPE) > 1), key=lambda r_: r_["rot"]))
    sys.exit(0)
for f in range(1, NF + 1):
    l_, q_, n_ = cam_q(f); cam.location = l_; cam.rotation_quaternion = q_; cam.data.lens = n_
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
log("camera keyed")

# ================================================================ 5. light: one noon sun; the sky creeps (never a dead frame)
SUN_EL = 50.0
def sun_dir():
    el = SUN_EL; az = SUN_AZ
    return Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
def set_light(subject):
    d = sun_dir()
    if SUN: SUN.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    if BFILL:
        db = Vector((-d.x, -d.y, math.tan(math.radians(22)) * math.hypot(d.x, d.y))).normalized(); BFILL.rotation_quaternion = (-db).to_track_quat("-Z", "Y")
    if key: key.location = subject + d * 60.0
SKYROT = None; w_ = sc.world
if w_ and w_.use_nodes:
    N_ = w_.node_tree.nodes; Lk = w_.node_tree.links
    env = next((n for n in N_ if n.type == "TEX_ENVIRONMENT"), None)
    if env:
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N_.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N_.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc_ = next(n for n in N_ if n.type == "TEX_COORD"); Lk.new(tc_.outputs["Generated"], mp2.inputs["Vector"]); Lk.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N_ if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: Lk.new(env2.outputs["Color"], lk.to_socket)
        R0s = mp2.inputs["Rotation"].default_value[2]
        def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0s + math.radians(0.035 * f)
log("light + sky")

# ---- hanging dust: puffs kicked up behind the hooves; they live in action time, so they hang in the air in the freeze
DUST = []
dimg = None
for nm_ in ("cloudsoft3_A.png", "cloudsoft2_A.png", "cloudsoft4_B.png"):
    fp_ = os.path.join(ROOT, "sprites", nm_)
    if os.path.exists(fp_): dimg = bpy.data.images.load(fp_, check_existing=True); break
DPER = 16; DN = 6
for nm in [n for n, *_ in HERD]:
    for j in range(DN):
        m_, va = L3.soft_mat("xdust_%s_%d" % (nm, j), "#e2cfa8", 1.0, img=dimg, tint="#d9c19a")
        o = L3.card("xdust_%s_%d" % (nm, j), 1.0, 0.7, m_); L3.cam_only(o); o.rotation_mode = "QUATERNION"
        DUST.append((o, va, nm, j))
def place_dust(f):
    t = tm(f); q = cam.matrix_world.to_quaternion()
    for o, va, nm, j in DUST:
        off = j * DPER / DN; tb = math.floor((t - off) / DPER) * DPER + off; age = t - tb
        p = herd_p(nm, tb); fwd = Vector((drx(p.y), 1.0, 0)).normalized(); side = Vector((fwd.y, -fwd.x, 0))
        r = random.Random(int(tb) * 31 + ord(nm[1]))
        c = Vector((p.x, p.y, gz(p.x, p.y))) - fwd * (0.9 + 0.02 * age) + side * r.uniform(-0.35, 0.35)
        c.z += 0.18 + 0.022 * age
        s = 0.35 + 0.05 * age
        o.location = c; o.rotation_quaternion = q; o.scale = (s, s, 1)
        va.outputs[0].default_value = 0.5 * (1 - age / DPER) * min(1.0, age / 2.0)
        o.hide_render = f >= F_WIPE
log("dust: %d puffs" % len(DUST))

# ================================================================ 6. the X-ray viewer on C1 (slides on while it runs; the world freezes as it lands)
R = X.Rect()
if CAMONLY: sys.exit(0)
C1 = COWS["C1"]
c1_objs = [o for o in [C1["piv"]] + list(C1["piv"].children_recursive) if o.type in ("MESH", "CURVE")]
oth_objs = [o for nm_, cw_ in COWS.items() if nm_ != "C1" for o in [cw_["piv"]] + list(cw_["piv"].children_recursive) if o.type in ("MESH", "CURVE")]
FACEK = ("_eye", "_iris", "_glint", "_lid", "_tongue", "_mouth")
for o in c1_objs + oth_objs:   # the real cow goes see-through inside the window (and no other cow shows inside the screen)
    if o in c1_objs and any(k_ in o.name for k_ in FACEK): continue   # v4: C1's big eyes and lolling tongue stay solid in the X-ray
    for i, slot in enumerate(o.material_slots):
        if slot.material is None: continue
        m2 = X.hole_material(slot.material, R); slot.link = "OBJECT"; slot.material = m2
# the frozen body's box (tilt-local): head to tail, belly to back
sc.frame_set(F_FZ + 2); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
TI = C1["tilt"].matrix_world.inverted()
bev = C1["body"].evaluated_get(dg); mw = C1["body"].matrix_world
VL = [TI @ (mw @ v.co) for v in bev.data.vertices]
mn = Vector((min(v.x for v in VL), min(v.y for v in VL), min(v.z for v in VL))); mx = Vector((max(v.x for v in VL), max(v.y for v in VL), max(v.z for v in VL)))
ext = mx - mn
FA = 0 if ext.x >= ext.y else 1; LA = 1 - FA                                   # forward / lateral axes (tilt-local)
hw = TI @ (C1["arm"].matrix_world @ C1["arm"].pose.bones["Head"].head) if "Head" in C1["arm"].pose.bones else mx
fsign = 1.0 if (hw[FA] - (mn[FA] + mx[FA]) / 2) > 0 else -1.0
def LP(fwd01, lat, z):   # tilt-local point: fwd01 0 = tail end .. 1 = nose tip; lat in m; z in m (tilt-local)
    v = [0.0, 0.0, z]; fv = mn[FA] + (mx[FA] - mn[FA]) * (fwd01 if fsign > 0 else 1 - fwd01); v[FA] = fv; v[LA] = (mn[LA] + mx[LA]) / 2 + lat
    return Vector(v)
mid = [v for v in VL if 0.38 < ((v[FA] - mn[FA]) / max(1e-6, ext[FA]) if fsign > 0 else 1 - (v[FA] - mn[FA]) / max(1e-6, ext[FA])) < 0.55]
ZT = max(v.z for v in mid) if mid else mx.z; ZB = ZT - 0.92                # the barrel: back line down to the belly
WT = min(0.85, (max(v[LA] for v in mid) - min(v[LA] for v in mid)) if mid else ext[LA])
HT = ZT - ZB; LEN = ext[FA]
CHK["c1_box"] = dict(len=round(LEN, 2), torso_z=(round(ZB, 2), round(ZT, 2)), width=round(WT, 2), fwd_axis=FA, sign=fsign)
log("C1 box", CHK["c1_box"])
def to_world(lp): return C1["tilt"].matrix_world @ lp
XB = C1["body"].copy(); sc.collection.objects.link(XB); XB.name = "c1_xray"
XM = X.rim_material("xray_body", R, "#8fd0ff", S.lin, strength=1.2, alpha=0.55, power=5.0, base=0.0)   # v3: the cow is a faint rim only
for slot in XB.material_slots: slot.link = "OBJECT"; slot.material = XM
for md in [md for md in XB.modifiers if md.type == "SOLIDIFY"]: XB.modifiers.remove(md)
bpy.context.view_layer.update(); _ws = max(1e-6, sum(abs(v) for v in XB.matrix_world.to_scale()) / 3.0)
_dm = XB.modifiers.new("xr_shrink", "DISPLACE"); _dm.mid_level = 0.0; _dm.strength = -0.03 / _ws
def noshade(o):
    for at_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(o, at_, False)
noshade(XB)
ORG = []
def organ_sphere(name, lp, rad, mat, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1.0); o = bpy.context.active_object; o.name = name
    o.data.materials.append(mat); o.parent = C1["tilt"]; o.location = lp
    sx = [1.0, 1.0, 1.0]; sx[FA] = rad[0]; sx[LA] = rad[1]; sx[2] = rad[2]; o.scale = sx
    for pg in o.data.polygons: pg.use_smooth = True
    noshade(o); ORG.append(o); return o
# the stomach (the rumen, the barrel): the only place there is water
XS = X.xray_material("xray_stomach", R, S.lin, water="#0a6cff", shell="#6fb8ff", water_a=0.78, shell_a=0.08, edge_a=0.55, foam_w=0.028, strength=1.05, foam_col="#ffffff")
ST_C = LP(0.34, 0.0, ZB + 0.44 * HT); ST_R = (0.175 * LEN, 0.46 * WT, 0.42 * HT)      # v3: big, centred in the barrel
STOM = organ_sphere("x_stomach", ST_C, ST_R, XS, 32)
HEARTM = X.masked_emit("xray_heart", R, "#ff1e32", S.lin, 1.3, 1.0)
LUNGM = X.masked_emit("xray_lung", R, "#ff7fb4", S.lin, 1.1, 0.8)
GUTM = X.masked_emit("xray_gut", R, "#c8641e", S.lin, 1.2, 0.95)
HEART_B = (0.12 * LEN, 0.15, 0.20 * HT)                                       # v3: 2x
HEART = organ_sphere("x_heart", LP(0.64, 0.02, ZB + 0.32 * HT), HEART_B, HEARTM)
LUNG = organ_sphere("x_lungs", LP(0.63, 0.0, ZB + 0.70 * HT), (0.10 * LEN, 0.30 * WT, 0.24 * HT), LUNGM)
# the guts: a coiled tube behind the stomach
gp = []
for i in range(60):
    tt = i / 59.0; ang = tt * 6.5 * math.pi
    gp.append((0.20 - 0.10 * tt + 0.06 * math.cos(ang), 0.06 * math.sin(ang * 0.5), ZB + 0.30 * HT + 0.12 * HT * math.sin(ang) + 0.10 * HT * (tt - 0.5)))
pts = [to_world(LP(g0, g1, g2)) for g0, g1, g2 in gp]
me = TC.tube_mesh("x_guts", pts, 0.07, 0.07, ring=10); GUT = bpy.data.objects.new("x_guts", me); sc.collection.objects.link(GUT)
GUT.data.materials.append(GUTM); GUT.parent = C1["tilt"]; GUT.matrix_parent_inverse = C1["tilt"].matrix_world.inverted(); noshade(GUT); ORG.append(GUT)
# bubbles: only in the stomach, rising to the waterline
BUBM = X.masked_emit("xray_bubble", R, "#e8f8ff", S.lin, 2.0, 0.9)
BUBS = []; rng = random.Random(7)
for i in range(16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1.0); b = bpy.context.active_object; b.name = "xbub%d" % i
    rr_ = rng.uniform(0.024, 0.05); b.scale = (rr_, rr_, rr_)
    b.data.materials.append(BUBM); b.parent = C1["tilt"]; noshade(b)
    BUBS.append((b, (rng.uniform(-0.75, 0.75), rng.uniform(-0.5, 0.5), rng.uniform(0, 1), rng.uniform(0.010, 0.02))))
# the glowing skeleton (bone-parented, masked)
BONEM = X.masked_emit("xray_bone", R, "#ffffff", S.lin, 3.2, 1.0)
SKEL = []
arm1 = C1["arm"]; pbn = arm1.pose.bones
def keep_bone(b):
    low = b.name.lower()
    return (any(k in low for k in ("torso", "neck", "tail", "leg", "head", "hip", "spine")) or b.name in ("FF.L", "FF.R", "BF.L", "BF.R")) and not low.startswith("ik")
for b in [b for b in arm1.data.bones if keep_bone(b)]:
    par = b.parent
    while par is not None and not keep_bone(par): par = par.parent
    if par is None: continue
    h0 = arm1.matrix_world @ pbn[par.name].head; h1 = arm1.matrix_world @ pbn[b.name].head
    if (h1 - h0).length < 0.05: continue
    rr = 0.065 if "torso" in par.name.lower() or "spine" in par.name.lower() else 0.045
    me = TC.tube_mesh("xbone_" + b.name, [h0, h1], rr, rr * 0.85, ring=8); o = bpy.data.objects.new("xbone_" + b.name, me); sc.collection.objects.link(o)
    o.data.materials.append(BONEM); TC.parent_bone(o, arm1, par.name); noshade(o); SKEL.append(o)
if "Head" in pbn:
    h0 = arm1.matrix_world @ pbn["Head"].head; h1 = arm1.matrix_world @ pbn["Head"].tail
    me = TC.tube_mesh("xbone_skull", [h0, h1], 0.13, 0.075, ring=12); o = bpy.data.objects.new("xbone_skull", me); sc.collection.objects.link(o)
    o.data.materials.append(BONEM); TC.parent_bone(o, arm1, "Head"); noshade(o); SKEL.append(o)
# ribs: arcs over the chest (tilt-local, from the spine line down the flank)
_cl = TI @ cam_q(F_FZ + 10)[0]; CAMSIDE = 1.0 if (_cl[LA] - (mn[LA] + mx[LA]) / 2) > 0 else -1.0     # which flank faces shot A
for i in range(8):   # v3: ribs curve from the spine down the near flank, slanting back
    fw = 0.45 + 0.032 * i; pts = []
    for k in range(9):
        s_ = k / 8.0
        pts.append(to_world(LP(fw - 0.05 * s_, CAMSIDE * 0.5 * WT * math.sin(math.pi * (0.12 + 0.8 * s_)), ZT - 0.05 * HT - 0.72 * HT * s_)))
    me = TC.tube_mesh("xrib%d" % i, pts, 0.024, 0.016, ring=6); o = bpy.data.objects.new("xrib%d" % i, me); sc.collection.objects.link(o)
    o.data.materials.append(BONEM); o.parent = C1["tilt"]; o.matrix_parent_inverse = C1["tilt"].matrix_world.inverted(); noshade(o); SKEL.append(o)
log("x-ray: %d hole objects, %d organs, %d bubbles, %d bones" % (len(c1_objs), len(ORG), len(BUBS), len(SKEL)))
RIM = L2.PropCard("x_rim", os.path.join(TEX5, "rim.png"), 1.0, key, pivot=(0.5, 0.5), kw=dict(emit=1.15))
BACKM = bpy.data.materials.new("x_back"); BACKM.use_nodes = True
_n = BACKM.node_tree.nodes; [_n.remove(x) for x in list(_n)]
_t = _n.new("ShaderNodeTexImage"); _t.image = bpy.data.images.load(os.path.join(TEX5, "back.png")); _e = _n.new("ShaderNodeEmission"); _e.inputs["Strength"].default_value = 0.32   # v3: a near-black deep-blue screen
_o = _n.new("ShaderNodeOutputMaterial"); BACKM.node_tree.links.new(_t.outputs["Color"], _e.inputs["Color"]); BACKM.node_tree.links.new(_e.outputs[0], _o.inputs["Surface"])
BACK = L3.card("x_back", 1.0, 1.0, BACKM); BACK.rotation_mode = "QUATERNION"
GAUGE = L2.PropCard("x_gauge", os.path.join(TEX5, "gauge_face.png"), 1.0, key, pivot=(0.5, 0.5), kw=dict(emit=1.15))
NEEDLE = L2.PropCard("x_needle", os.path.join(TEX5, "needle.png"), 1.0, key, pivot=(0.5, 0.5), kw=dict(emit=1.15))
READ = L2.PropCard("x_read", os.path.join(TEX5, "read_00.png"), 1.0, key, pivot=(0.5, 0.5), alts=tuple(("%02d" % v, os.path.join(TEX5, "read_%02d.png" % v)) for v in range(5, 81, 5)), kw=dict(emit=1.2))
for pc in (RIM, GAUGE, NEEDLE, READ): L3.cam_only(pc.o)
OPEN = X.RIM_IN; ASPECT = 1.48
XR_ON = (XS0, XO1 + 1)
VLS = VL[::max(1, len(VL) // 600)]
def box_rect():
    """the whole frozen cow (its real silhouette: nose, tail, hooves) in camera tangent space, padded to the viewer's aspect"""
    M = cam.matrix_world.inverted() @ C1["tilt"].matrix_world; us, vs = [], []
    for v in VLS:
        p = M @ v; zz = max(1e-3, -p.z); us.append(p.x / zz); vs.append(p.y / zz)
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs); cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    w = (u1 - u0) * 1.04; h = (v1 - v0) * 1.04
    if w / h < ASPECT: w = h * ASPECT
    else: h = w / ASPECT
    return cu, cv, w, h
def xr_slide(f):   # v4: on from screen LEFT (the head end) over the running cow f96-108 (a little overshoot); off to the right f208-219
    # v5 (motion_check: the v4 slide hard-stopped at 20 fw/s^2): from just off-frame (1.25 widths, not 2.2), 18 f, no overshoot
    if f < XS0: return -1.6
    if f < XS1: return -1.6 * (1 - (f - XS0) / float(XS1 - XS0)) ** 3     # v5b: cubic ease-out (fast while still off-frame, a long soft landing)
    if f < XO0: return 0.0
    return 1.25 * sm((f - XO0) / float(XO1 - XO0))
F_G = 146   # the gauge pops on "heavy" (52.7 s = f143)
def needle_v(f):   # v4: it climbs with the water f150-196 and lands on 80 at f196 ("eighty pounds", 54.9 s)
    if f < 150: return 2.0 * math.sin(f * 0.7) * smooth(F_G, F_G + 6, f) + 3.0 * smooth(F_G + 2, F_G + 8, f)
    if f < 196: return 5.0 + 83.0 * sm((f - 150) / 46.0) + 2.5 * math.sin(f * 0.8) * bump(150, 160, 190, f)
    return 80.0 + 8.0 * math.exp(-(f - 196) / 3.0) * math.cos((f - 196) * 1.1) + 0.8 * math.sin(f * 0.9)
def place_xray(f):
    on = XR_ON[0] <= f <= XR_ON[1]
    for o in [RIM.o, BACK, GAUGE.o, NEEDLE.o, READ.o]: o.hide_render = not on
    if not on: R.set(9.0, 9.5, 9.0, 9.5); return
    cu, cv, w, h = box_rect(); cu += xr_slide(f) * w
    R.set(cu - w / 2, cu + w / 2, cv - h / 2, cv + h / 2)
    q = cam.matrix_world.to_quaternion(); C = cam.matrix_world.translation; Fw = q @ Vector((0, 0, -1)); Xv = q @ Vector((1, 0, 0)); Yv = q @ Vector((0, 1, 0))
    dc = (to_world(LP(0.5, 0.0, (ZB + ZT) / 2)) - C).dot(Fw)
    def at_depth(u, v, d): return C + (Fw + Xv * u + Yv * v) * d
    db = dc + 1.6; BACK.location = at_depth(cu, cv, db); BACK.rotation_quaternion = q; BACK.scale = (w * db * 1.08, h * db * 1.08, 1)
    dr = dc - 2.0; wo, ho = w * dr, h * dr
    Wc = wo / (OPEN[2] - OPEN[0]); Hc = ho / (OPEN[3] - OPEN[1])
    cy_off = (0.5 - (OPEN[1] + OPEN[3]) / 2) * Hc
    RIM.place(cam, at_depth(cu, cv, dr) + Yv * cy_off, 0.0, sx=Wc, sy=Hc / RIM.h)
    gs = sm((f - F_G) / 6.0) * (1 + 0.18 * bump(F_G + 4, F_G + 7, F_G + 12, f))
    gd = dr - 0.04; gw = 0.36 * wo
    gp = at_depth(cu + w * 0.5, cv + h * 0.5, gd) + Yv * (cy_off * gd / dr) - Xv * gw * 0.12 - Yv * gw * 0.08
    GAUGE.place(cam, gp, 0.0, sx=max(1e-3, gw * gs), sy=max(1e-3, gw * gs))
    GAUGE.o.hide_render = GAUGE.o.hide_render or gs < 1e-3
    v = needle_v(f); ang = (210.0 - 240.0 * max(0.0, min(105.0, v)) / 100.0) - 90.0
    NEEDLE.place(cam, gp, ang, sx=max(1e-3, gw * 0.58 * gs), sy=max(1e-3, gw * 0.58 * gs), toward=0.012)
    NEEDLE.o.hide_render = GAUGE.o.hide_render
    rv = int(max(0, min(80, v)) // 5 * 5) if f < 196 else 80
    READ.look("" if rv == 0 else "%02d" % rv)
    rw = gw * 0.31 * gs
    READ.place(cam, gp - Yv * (gw * 0.205 * gs), 0.0, sx=max(1e-3, rw), sy=max(1e-3, rw), toward=0.008)
    READ.o.hide_render = GAUGE.o.hide_render
FWD_W = (to_world(LP(1.0, 0, ZB)) - to_world(LP(0.0, 0, ZB))); FWD_W.z = 0; FWD_W.normalize()
# v3: only the set pieces that actually show inside the window (ground, verge, fence...) go see-through there, so the
# screen is clean deep blue behind the skeleton (testing every set material took 17 min: the window test keeps it to a few)
def _window_objs():
    _skip = set(c1_objs) | set(oth_objs) | {d_[0] for d_ in DUST} | set(ORG) | set(SKEL) | {XB} | {b_[0] for b_ in BUBS}
    hit = set()
    cands = [o for o in sc.objects if o.type == "MESH" and o not in _skip and not o.name.startswith(("buyer", "he_", "x_", "xb", "xr", "xd"))
             and not o.hide_render]
    for fq in (101, 105, 109, 114, 150, 200, 214, 219):
        l_, q_, n_ = cam_q(fq); cam.location = l_; cam.rotation_quaternion = q_; cam.data.lens = n_; bpy.context.view_layer.update()
        cu, cv, w, h = box_rect(); u0, u1, v0, v1 = cu - w / 2 * 1.1, cu + w / 2 * 1.1, cv - h / 2 * 1.1, cv + h / 2 * 1.1
        Mi = cam.matrix_world.inverted(); Fw = q_ @ Vector((0, 0, -1))
        db = (to_world(LP(0.5, 0.0, (ZB + ZT) / 2)) - l_).dot(Fw) + 1.6
        for o in cands:
            if o in hit: continue
            if max(o.dimensions) > 30.0: hit.add(o); continue
            us, vs, ds, behind = [], [], [], False
            for c in o.bound_box:
                pp = Mi @ (o.matrix_world @ Vector(c)); d = -pp.z
                if d <= 0.05: behind = True; continue
                us.append(pp.x / d); vs.append(pp.y / d); ds.append(d)
            if behind and not ds: continue
            if ds and min(ds) > db: continue
            if behind or (us and max(us) > u0 and min(us) < u1 and max(vs) > v0 and min(vs) < v1): hit.add(o)
    return hit
_hm = {}; _wo = _window_objs()
for o in _wo:
    for slot in o.material_slots:
        m_ = slot.material
        if m_ is None or not m_.use_nodes: continue
        if m_.name not in _hm: _hm[m_.name] = X.hole_material(m_, R)
        slot.material = _hm[m_.name]
log("v3: %d set objects / %d materials hole inside the X-ray window" % (len(_wo), len(_hm)))
# ---- v4: the story inside the X-ray: salt in, thirst (tongue, drool, big eyes), water down the throat, the belly swells
def stom_at(f):   # the stomach (tilt-local centre, radii) grows and drops with the dangling belly
    g = belly_g(f); c_ = Vector(ST_C); c_.z -= 0.32 * g
    return c_, (ST_R[0] * (1 + 0.15 * g), ST_R[1] * (1 + 0.35 * g), ST_R[2] * (1 + 0.45 * g))
def _ax(fwd, lat, z): v_ = [0.0, 0.0, z]; v_[FA] = fwd; v_[LA] = lat; return Vector(v_)
FWD_L = _ax(fsign, 0.0, 0.0); ZUP = Vector((0, 0, 1))
bpy.context.view_layer.update()
_pb = C1["arm"].pose.bones; _amw = C1["arm"].matrix_world
def bone_l(n, end="head"): return TI @ (_amw @ getattr(_pb[n], end))
MC_L = TI @ _centroid(MOUTH) if MOUTH else LP(0.97, 0.0, ZB + 0.55 * HT)
if TONGUE:
    _tw = TONGUE[0]; _mcw = to_world(MC_L)
    TIP_L = TI @ max((_tw.matrix_world @ v.co for v in _tw.data.vertices), key=lambda p: (p - _mcw).length)
else: TIP_L = MC_L - ZUP * 0.2
def catmull(P_, n_per=10):
    out = []; Q = [P_[0]] + P_ + [P_[-1]]
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k_ in range(n_per):
            t = k_ / float(n_per); t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P_[-1]); return out
_nk = [n for n in ("Neck3", "Neck2", "Neck1") if n in _pb]
CTRL = [MC_L + ZUP * 0.85 + FWD_L * 0.05, MC_L] + [bone_l(n) - ZUP * 0.10 for n in _nk] + \
       [LP(0.66, 0.0, ZB + 0.66 * HT), Vector(ST_C) + ZUP * ST_R[2] * 0.70]
PATH = catmull(CTRL)
_cum = [0.0]
for i in range(1, len(PATH)): _cum.append(_cum[-1] + (PATH[i] - PATH[i - 1]).length)
U_M = _cum[10] / _cum[-1]                     # the mouth along the path
def path_at(u):
    d_ = max(0.0, min(1.0, u)) * _cum[-1]
    for i in range(1, len(PATH)):
        if _cum[i] >= d_:
            t = (d_ - _cum[i - 1]) / max(1e-9, _cum[i] - _cum[i - 1]); return PATH[i - 1].lerp(PATH[i], t)
    return PATH[-1].copy()
CHK["throat"] = dict(len=round(_cum[-1], 2), u_mouth=round(U_M, 2), mouth=tuple(round(x, 2) for x in MC_L), tip=tuple(round(x, 2) for x in TIP_L))
def _sphere(name, r_, mat, parent=None, seg=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(4, seg // 2), radius=1.0); o = bpy.context.active_object; o.name = name
    o.data.materials.append(mat); o.scale = (r_, r_, r_)
    for pg in o.data.polygons: pg.use_smooth = True
    if parent: o.parent = parent
    noshade(o); return o
XTRA = []
SALTM = X.masked_emit("xray_salt", R, "#ffffff", S.lin, 4.0, 1.0)
SALT = []; _rs = random.Random(11)
for i in range(34):   # salt: launched f104-121, falls into the mouth, down the throat, settles in the stomach
    rr_ = _rs.uniform(0.018, 0.03); o = _sphere("xd_salt%d" % i, rr_, SALTM, C1["tilt"], 8)
    SALT.append((o, 108 + i * 0.5 + _rs.uniform(0, 0.4), (_rs.uniform(-0.6, 0.6), _rs.uniform(-0.5, 0.5), _rs.uniform(-0.85, -0.5)), _rs.uniform(-0.05, 0.05), rr_))
    XTRA.append(o)
DROOLM = S.flat_mat("xd_drool_m", "#d4f0ff", rough=0.05, emit=0.6)
DROOL = []
for i in range(7):
    o = _sphere("xd_drool%d" % i, 0.024, DROOLM, C1["tilt"], 10); o.visible_shadow = False; DROOL.append(o); XTRA.append(o)
WATM4 = X.masked_emit("xray_water", R, "#2f8cff", S.lin, 2.4, 1.0)
PULM = X.masked_emit("xray_pulse", R, "#dff4ff", S.lin, 3.0, 1.0)
WT_O = bpy.data.objects.new("xd_water", bpy.data.meshes.new("xd_water0")); sc.collection.objects.link(WT_O); noshade(WT_O); XTRA.append(WT_O)
PULSES = [_sphere("xd_pulse%d" % i, 0.042, PULM, None, 10) for i in range(8)]; XTRA += PULSES
# ---- v4c: THE BELLY: a coat-coloured sac hung under C1's barrel swells and drops (the rig's own bloat key tears the legs
#      past 1.0, so the dangling belly is its own object); in the window it is a rim ghost like the body
_coat = next((sl.material for sl in C1["body"].material_slots if sl.material), None)
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0); BAG = bpy.context.active_object; BAG.name = "c1_bag"
for pg in BAG.data.polygons: pg.use_smooth = True
BAG.data.materials.append(_coat); BAG.parent = C1["tilt"]
BAG_INK = TC.add_ink(BAG, 0.012)
for sl in BAG_INK.material_slots: sl.material = X.hole_material(sl.material, R)
BAGX = BAG.copy(); sc.collection.objects.link(BAGX); BAGX.name = "c1_bag_xray"
BAGM_X = X.rim_material("xray_bag", R, "#9fdcff", S.lin, strength=2.4, alpha=1.0, power=1.5, base=0.12)   # the swollen belly reads clearly
for sl in BAGX.material_slots: sl.link = "OBJECT"; sl.material = BAGM_X
noshade(BAGX)
def set_bag(f):
    g = belly_g(f)
    for o in (BAG, BAG_INK, BAGX): o.hide_render = g < 0.01
    st_ = cow_state("C1", f)[2] / LC
    th = smooth(F_UNF, F_UNF + 3, f)
    sl = 0.025 * math.sin(f * 0.45) * (1 - th) + 0.07 * math.sin(2 * math.pi * st_ - 1.2) * th
    c_ = LP(0.42, 0.0, ZB + 0.30 * HT - 0.45 * g + sl * g)
    sx_ = [1.0, 1.0, 1.0]
    sx_[FA] = 0.16 * LEN * (1 + 0.5 * g) * (1 - 0.3 * sl); sx_[LA] = 0.40 * WT * (1 + 0.55 * g); sx_[2] = 0.28 * HT * (1 + 0.7 * g) * (1 + 0.6 * sl)
    for o in (BAG, BAG_INK, BAGX): o.location = c_; o.scale = sx_
    BAGX.scale = [v * 0.97 for v in sx_]   # v4d: not coincident with the coat sac (coincident transparent layers rendered black)
    BAG_INK.modifiers["push"].strength = 0.012 / max(1e-3, sum(sx_) / 3.0)
    BAGX.hide_render = BAGX.hide_render or not (XR_ON[0] <= f <= XR_ON[1])
def tongue_s(f): return 0.2 + 1.3 * smooth(113, 122, f) + 0.12 * bump(117, 121, 127, f) + 0.05 * math.sin(f * 0.45) * smooth(118, 126, f)
def eyes_s(f): return 1.0 + 0.55 * smooth(112, 119, f) + 0.12 * bump(115, 118, 123, f) + 0.025 * math.sin(f * 0.8) * smooth(117, 124, f)
def set_water(f):   # (name kept) everything inside the X-ray that moves while the world is frozen
    on = XR_ON[0] <= f <= XR_ON[1]
    set_bag(f)
    sc_, sr_ = stom_at(f)
    STOM.location = sc_; sx_ = [1.0, 1.0, 1.0]; sx_[FA] = sr_[0]; sx_[LA] = sr_[1]; sx_[2] = sr_[2]; STOM.scale = sx_
    stw = to_world(sc_)
    fill = 0.14 + 0.72 * smooth(130, 192, f)
    H = stw.z - sr_[2] + 2 * sr_[2] * fill
    A = 0.035 + 0.05 * bump(128, 136, 190, f) + 0.02 * bump(186, 196, 214, f)
    T = 0.10 * math.sin(2 * math.pi * f / 30.0) + 0.20 * math.sin((f - 126) * 0.42) * bump(126, 134, 192, f)
    s0 = stw.x * FWD_W.x + stw.y * FWD_W.y
    X.set_vals(XS, H=H - T * s0, A=A, ph=f * 0.33, T=T, dx=FWD_W.x, dy=FWD_W.y)
    for b, (lf, ll, z0, sp) in BUBS:
        zz = ((z0 + f * sp) % 1.0)
        vv = [0.0, 0.0, 0.0]; vv[FA] = lf * sr_[0] * 0.7; vv[LA] = ll * sr_[1] * 0.6; vv[2] = -sr_[2] * 0.85 + zz * sr_[2] * (0.1 + 1.7 * fill) * 0.95
        b.location = sc_ + Vector(vv) + Vector((0.015 * math.sin(f * 0.4 + z0 * 9), 0, 0)); b.hide_render = not on
    hb = 1.0 + 0.12 * max(0.0, math.sin(f * 0.55)) ** 6
    base = [1.0, 1.0, 1.0]; base[FA] = HEART_B[0]; base[LA] = HEART_B[1]; base[2] = HEART_B[2]
    HEART.scale = [x * hb for x in base]
    for o in SKEL + ORG: o.hide_render = not on
    XB.hide_render = not on
    # salt grains
    dis = 1.0 - 0.6 * smooth(150, 186, f)
    for o, t0, rest, jit, rr_ in SALT:
        a_ = f - t0
        if not on or a_ < 0: o.hide_render = True; continue
        if a_ < 4: u = U_M * (a_ / 4.0) ** 1.6; p = path_at(u) + FWD_L * jit * (1 - u / max(1e-6, U_M)) + _ax(0, jit * 0.8, 0)
        elif a_ < 16: p = path_at(U_M + (1 - U_M) * (a_ - 4) / 12.0)
        else:
            rp = sc_ + _ax(rest[0] * sr_[0], rest[1] * sr_[1], rest[2] * sr_[2] * (1.0 - 0.3 * fill))
            p = path_at(1.0).lerp(rp, sm((a_ - 16) / 6.0))
        o.location = p; o.scale = (rr_ * dis,) * 3; o.hide_render = False
    # thirst: the mouth opens, the tongue lolls out, the eyes go big (and stay big)
    if MOUTH: MOUTH.hide_render = f < 107
    ts = tongue_s(f)
    for o in TONGUE: o.hide_render = f < 113; o.scale = [x * ts for x in o["s0"]]
    for o in LIDS: o.hide_render = f >= 112
    es = eyes_s(f)
    for o in EYES: o.scale = [x * es for x in o["s0"]]
    tip = MC_L + (TIP_L - MC_L) * ts
    for i, o in enumerate(DROOL):   # drool: a drop swells on the tongue tip, stretches, lets go and falls
        per = 15.0; a0 = f - 118 - i * per / len(DROOL)
        if a0 < 0: o.hide_render = True; continue
        a_ = a0 % per
        if a_ < 6: k_ = 0.35 + 0.65 * a_ / 6.0; o.location = tip - ZUP * 0.012 * a_; o.scale = (0.022 * k_, 0.022 * k_, 0.022 * k_ * (1 + 0.6 * a_ / 6.0))
        else: tt = a_ - 6; o.location = tip - ZUP * (0.08 + 0.012 * tt * tt); o.scale = (0.018, 0.018, 0.034)
        o.hide_render = o.location.z < -0.86
    # the water: a stream pours in from the top of the screen, into the mouth, down the throat into the stomach
    uf = smooth(126, 140, f); ut = smooth(178, 190, f)
    if not on or uf - ut < 0.01:
        WT_O.hide_render = True
        for o in PULSES: o.hide_render = True
    else:
        rr_ = 0.036 * (1 + 0.10 * math.sin(f * 1.3))
        pts = [to_world(path_at(ut + (uf - ut) * k_ / 40.0)) for k_ in range(41)]
        me_ = TC.tube_mesh("xd_water", pts, rr_, rr_ * 0.9, ring=10); me_.materials.append(WATM4)
        old = WT_O.data; WT_O.data = me_
        if old.users == 0: bpy.data.meshes.remove(old)
        WT_O.hide_render = False
        for k_, o in enumerate(PULSES):
            u = ut + (uf - ut) * ((k_ / len(PULSES) + f * 0.055) % 1.0); o.location = to_world(path_at(u)); o.hide_render = False

# ---- v5: THE DIAGRAM. The user (v4 review): "can't tell what's going on... just put the water in the X-ray of where the
#      stomach is". All the 3D insides (rim ghost, bones, ribs, heart, lungs, guts, bubbles, 3D salt/water/drool) and the
#      belly bag go; one flat card in C1's mid plane (side-on to the camera) carries a painted diagram: C1's own silhouette
#      (its 'sag' key swells it) as a thick bright outline, and only the mouth, the throat tube and the stomach. Painted per
#      frame by r5_xray_diag.py (system python), masked to the X-ray window. C1's real big eyes and lolling tongue stay 3D.
import subprocess, shutil
V4_HIDE = [XB, BAG, BAG_INK, BAGX, WT_O] + SKEL + ORG + [b for b, _ in BUBS] + [o for o, *_ in SALT] + DROOL + PULSES
for o in V4_HIDE: o.hide_render = True
LATC = (mn[LA] + mx[LA]) / 2
def _lp_raw(u, z): v_ = [0.0, 0.0, z]; v_[FA] = u; v_[LA] = LATC; return Vector(v_)
sc.frame_set(F_FZ + 10); bpy.context.view_layer.update()
_ci = cam.matrix_world.inverted()
def _cxy(lp): p_ = _ci @ to_world(lp); return p_.x / max(1e-3, -p_.z)
DSGN = 1.0 if _cxy(_lp_raw(mx[FA], ZB)) > _cxy(_lp_raw(mn[FA], ZB)) else -1.0     # diagram +x = screen right
_SKIP = ("_ink", "x_", "xbone", "xrib", "xd_", "xbub", "c1_bag", "c1_xray")
SIL_OBJS = [o for o in c1_objs if o.type == "MESH" and not o.hide_render and not any(k_ in o.name for k_ in FACEK) and not any(k_ in o.name for k_ in _SKIP)]
_skb = C1["body"].data.shape_keys.key_blocks
def _sil(f, sag=None):
    sc.frame_set(f)
    if sag is not None: _skb["sag"].value = sag
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); TIf = C1["tilt"].matrix_world.inverted()
    V_, T_ = [], []
    for o in SIL_OBJS:
        ev = o.evaluated_get(dg_); me_ = ev.to_mesh(); M_ = TIf @ o.matrix_world; b0 = len(V_)
        for v in me_.vertices: p_ = M_ @ v.co; V_.append((round(DSGN * p_[FA], 4), round(p_.z, 4)))
        me_.calc_loop_triangles()
        for t_ in me_.loop_triangles: T_.append((b0 + t_.vertices[0], b0 + t_.vertices[1], b0 + t_.vertices[2]))
        ev.to_mesh_clear()
    return V_, T_
def _2d(lp): return (round(DSGN * lp[FA], 4), round(lp.z, 4))
def stom5(f):   # v5: the stomach drawn where it sits in the barrel; it swells and drops with the cow's own sag
    s_ = SAG_F(f)
    c_ = Vector(ST_C); c_.z -= 0.16 * s_
    return c_, (ST_R[0] * (1 + 0.12 * s_), ST_R[2] * (1 + 0.40 * s_))
DIAG_DIR = os.path.join(TEX5, "diag_v6"); DF = list(range(XR_ON[0], XR_ON[1] + 1))
_V0, _T = _sil(F_FZ + 2, 0.0); _V1, _ = _sil(F_FZ + 2, 1.0)
DD = dict(ppm=300, T=_T, V0=_V0, V1=_V1, f_fz=F_FZ, f_unf=F_UNF, frames={})
for f in DF:
    c_, r_ = stom5(f); fd = dict(st=list(_2d(c_)) + [round(r_[0], 4), round(r_[1], 4)])
    ts_ = tongue_s(f); fd["tip"] = _2d(MC_L + (TIP_L - MC_L) * ts_)
    if F_FZ <= f < F_UNF: fd["s"] = round(SAG_F(f), 4)
    else: fd["V"] = _sil(f)[0]
    DD["frames"][str(f)] = fd
sc.frame_set(F_FZ + 2); bpy.context.view_layer.update()
_CT5 = [CTRL[0], CTRL[1]] + [bone_l(n) - ZUP * 0.20 for n in _nk] + [LP(0.62, 0.0, ZB + 0.42 * HT)]   # v5: the throat runs down the neck and chest, not along the back
DD["ctrl"] = [_2d(p_) for p_ in _CT5]; DD["mouth"] = _2d(MC_L); DD["tip"] = _2d(TIP_L); DD["stom0"] = _2d(Vector(ST_C))
_allx = [v[0] for v in _V0 + _V1] + [p_[0] for p_ in DD["ctrl"]]; _ally = [v[1] for v in _V0 + _V1] + [p_[1] for p_ in DD["ctrl"]]
DD["box"] = [min(_allx) - 0.5, max(_allx) + 0.5, min(_ally) - 0.6, max(_ally) + 0.4]
_dj = os.path.join(HERE, "dbg", "diag_v6.json"); json.dump(DD, open(_dj, "w"))
_py = shutil.which("python") or "python"
_r = subprocess.run([_py, "-I", os.path.join(HERE, "r5_xray_diag.py"), _dj, DIAG_DIR], capture_output=True, text=True)
log("v5 diagram:", _r.stdout.strip()[-200:], _r.stderr.strip()[-600:], "sign", DSGN, "objs", len(SIL_OBJS), "tris", len(_T))
if _r.returncode != 0: raise RuntimeError("diagram painter failed")
x0_, x1_, y0_, y1_ = DD["box"]
_dme = bpy.data.meshes.new("x_diag")
_dme.from_pydata([_lp_raw(DSGN * x0_, y0_), _lp_raw(DSGN * x1_, y0_), _lp_raw(DSGN * x1_, y1_), _lp_raw(DSGN * x0_, y1_)], [], [(0, 1, 2, 3)])
_uv = _dme.uv_layers.new(name="UVMap")
for li, (uu, vv) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): _uv.data[li].uv = (uu, vv)
DIAG = bpy.data.objects.new("x_diag", _dme); sc.collection.objects.link(DIAG); DIAG.parent = C1["tilt"]; noshade(DIAG)
DIMG = bpy.data.images.load(os.path.join(DIAG_DIR, "d_%04d.png" % DF[0])); DIMG.alpha_mode = "STRAIGHT"
DM = bpy.data.materials.new("x_diag_m"); DM.use_nodes = True; _nt = DM.node_tree; _N = _nt.nodes; [_N.remove(x) for x in list(_N)]
_tx = _N.new("ShaderNodeTexImage"); _tx.image = DIMG; _tx.extension = "CLIP"; _tx.interpolation = "Cubic"
_em = _N.new("ShaderNodeEmission"); _em.inputs["Strength"].default_value = 1.35; _nt.links.new(_tx.outputs["Color"], _em.inputs["Color"])
_mk = X.mask_socket(_nt, R); _mu = _N.new("ShaderNodeMath"); _mu.operation = "MULTIPLY"; _nt.links.new(_tx.outputs["Alpha"], _mu.inputs[0]); _nt.links.new(_mk, _mu.inputs[1])
_trn = _N.new("ShaderNodeBsdfTransparent"); _mx = _N.new("ShaderNodeMixShader"); _nt.links.new(_mu.outputs[0], _mx.inputs[0])
_nt.links.new(_trn.outputs[0], _mx.inputs[1]); _nt.links.new(_em.outputs[0], _mx.inputs[2])
_out = _N.new("ShaderNodeOutputMaterial"); _nt.links.new(_mx.outputs[0], _out.inputs["Surface"]); DIAG.data.materials.append(DM)
PLATE = L2.PropCard("x_plate", os.path.join(DIAG_DIR, "plate_salt.png"), 1.0, key, pivot=(0.5, 0.5),
                    alts=(("water", os.path.join(DIAG_DIR, "plate_water.png")), ("80", os.path.join(DIAG_DIR, "plate_80.png"))), kw=dict(emit=1.15))
L3.cam_only(PLATE.o)
def _pop(a, b, f):   # 0 -> 115 % in 5 f, settle to 100 % in 5 f (entrance); a 5 f shrink to 0 (exit at b)
    if f < a or f >= b + 5: return 0.0
    if f >= b: return 1.0 - sm((f - b) / 5.0)
    k_ = f - a
    return 1.15 * sm(k_ / 5.0) if k_ < 5 else 1.15 - 0.15 * sm((k_ - 5) / 5.0)
def plate_state(f):   # SALT rides on with the screen; WATER; then 80 LBS as the needle lands (rides off with the screen)
    if f < 128: return "", (1.0 if f >= XS0 else 0.0) * (1.0 - sm((f - 123) / 5.0) if f >= 123 else 1.0)
    if f < 186: return "water", _pop(129, 181, f)
    return "80", _pop(188, 999, f)
def place_plate(f):
    on = XR_ON[0] <= f <= XR_ON[1]; tag, k_ = plate_state(f)
    PLATE.o.hide_render = (not on) or k_ < 1e-3
    if PLATE.o.hide_render: return
    cu, cv, w, h = box_rect(); cu += xr_slide(f) * w
    q = cam.matrix_world.to_quaternion(); C = cam.matrix_world.translation; Fw = q @ Vector((0, 0, -1)); Xv = q @ Vector((1, 0, 0)); Yv = q @ Vector((0, 1, 0))
    dc = (to_world(LP(0.5, 0.0, (ZB + ZT) / 2)) - C).dot(Fw); dr = dc - 2.0
    Hc = h * dr / (OPEN[3] - OPEN[1]); cy_off = (0.5 - (OPEN[1] + OPEN[3]) / 2) * Hc
    dp = 1.2   # v5: close to the lens (at the rim's depth the plate sank under the ground); same place on screen
    frame_h = 2.0 * (10.125 / cam.data.lens) * (16.0 / 9.0) * dp
    ph = 0.12 * frame_h; pw = ph * PLATE.w / PLATE.h
    bot = C + (Fw + Xv * cu + Yv * cv) * dp + Yv * (cy_off - Hc / 2) * (dp / dr)
    PLATE.look(tag); PLATE.place(cam, bot - Yv * (ph * 0.42), 0.0, sx=max(1e-3, pw * k_), sy=max(1e-3, pw * k_))
    if f in (120, 150, 200):
        from bpy_extras.object_utils import world_to_camera_view as _w2c
        log("CHK plate", f, tag, round(k_, 2), tuple(round(x, 3) for x in _w2c(sc, cam, PLATE.o.location)), round(pw, 3), round(dr, 2), PLATE.o.hide_render)
_set_water_v4 = set_water
def set_water(f):
    _set_water_v4(f)
    for o in V4_HIDE: o.hide_render = True
    on = XR_ON[0] <= f <= XR_ON[1]; DIAG.hide_render = not on
    place_plate(f)
    if on:
        p_ = os.path.join(DIAG_DIR, "d_%04d.png" % f)
        if os.path.normpath(bpy.path.abspath(DIMG.filepath)) != os.path.normpath(p_): DIMG.filepath = p_; DIMG.reload()

# ================================================================ 7. the people
def run_steps(root_fn, period=12, swing=7, lead=0.42, side=0.11, phase=0.0, f_end=NF):
    ev = {"L": [], "R": []}
    for k in range(-3, int(f_end / period) + 3):
        for s_, off in (("L", 0.0), ("R", period / 2)):
            fl = phase + k * period + off; fd = fl + swing
            r_ = root_fn(fd); Sd = Vector((1, 0, 0)) * (side if s_ == "L" else -side)
            ev[s_].append((fl, fd, None, gz3(r_ + Vector((0, lead, 0)) + Sd), 0.2))
    for s_ in ev: ev[s_].sort(key=lambda e: e[0])
    return ev
def plant_fn(ev):
    def fn(f):
        cur = ev[0][3]
        for (fl, fd, _, tgt, arc) in ev:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
# ---- THE BUYER: chasing, top hat waving overhead, whooping (posed in action time: he freezes with the world)
BUY = TR.Toon("buyer", "buyer", 1.95, key, cam, seed=7, root=buyer_root)
BST = run_steps(buyer_root, 12, 7, 0.42, 0.11, 1.0, 236)
BUY.plant["L"] = plant_fn(BST["L"]); BUY.plant["R"] = plant_fn(BST["R"])
K = BUY.key
JOY = dict(eo=0.35, ew=0.0, arc=0.85, mo_open=0.75, mo_smile=1.0, mo_wide=1.3, mo_teeth=1.0, mo_asym=0.2, brow=-0.05, brow_lift=0.3)
K(-4, dir=1, turn=0.0, pL=1, pR=1, fL=1, fR=1, eL=1, eR=-1, lean=0, squash=1.0, tilt=-4, look=0.0, hat_lift=0.0, **JOY)
for f in range(-4, 236, 6):
    K(f, hop=0.0, squash=0.93, lean=-4 if (f // 6) % 2 else 4); K(f + 3, hop=0.2, squash=1.08)
for i, f in enumerate(range(-4, 236, 3)):
    K(f, aRx=1.35 if i % 2 else 0.55, aRy=5.75 if i % 2 else 6.1, aLx=-0.95 if i % 2 else -0.55, aLy=2.4 if i % 2 else 3.4)
for i, f in enumerate(range(2, 236, 5)):
    K(f, mo_open=0.95 if i % 2 == 0 else 0.45, mo_wide=0.9 if i % 2 == 0 else 1.35, tilt=-9 if i % 2 == 0 else 3, look=0.15 if i % 3 == 0 else -0.1,
      eo=0.3 if i % 2 == 0 else 0.5, arc=0.9 if i % 2 == 0 else 0.6)
K(20, brow_lift=0.4); K(40, brow_lift=0.25, mo_asym=0.6); K(48, brow_lift=0.4, mo_asym=0.2)
# ---- HE on the verge (v4): holds up a plain glass of water, proud; the price tag drops off it; the price spins up HUGE
he = TR.Toon("he", "he", 1.9, key, cam, seed=3, root=lambda f: HE_ROOT)
k = he.key
SLY = dict(eo=0.55, ew=0.0, arc=0.45, mo_open=0.05, mo_smile=0.95, mo_wide=1.2, mo_teeth=0.6, mo_asym=0.75, brow=-0.15, brow_lift=0.15)
k(200, dir=1, turn=0.0, pL=1, pR=1, fL=1, fR=1, eL=1, eR=-1, lean=0, tilt=-4, look=0.0, hop=0.0,
  aLx=-0.85, aLy=3.35, aRx=1.05, aRy=2.9, gR=0.0, **SLY)
for i, f in enumerate(range(200, 336, 5)):   # never still: weight shifts, little bobs
    k(f, lean=-2 if i % 2 else 2, squash=0.98 if i % 2 else 1.02)
# "He hadn't sold cows" f234-258: up goes the glass, chin up, proud; the free fist on his hip
k(234, gR=0.0, aRx=1.05, aRy=3.1, look=0.0, tilt=-2, eo=0.6, brow_lift=0.3)
k(240, aLx=-1.1, aLy=2.8)
k(245, gR=1.0, tilt=6, look=0.25, mo_smile=1.0, mo_wide=1.3, mo_teeth=0.8, brow_lift=0.4, eo=0.65)
k(252, look=0.3, tilt=9, eo=0.75, brow_lift=0.5, mo_open=0.2)            # the tag drops: he watches it swing
k(262, look=0.0, tilt=-3, eo=0.5, brow_lift=0.4, brow=-0.3, mo_asym=0.95, mo_open=0.05)   # a sly look into the lens
k(272, brow_lift=0.1, brow=0.0)
# "He'd sold water" f282: the price starts spinning - his eyes on it, mouth falling open with glee
k(283, look=0.3, eo=0.8, mo_open=0.35, tilt=6)
k(296, eo=0.9, mo_open=0.5, brow_lift=0.55)
# "at beef prices" f302+: the biggest grin into the lens, brows waggling
k(302, look=0.0, tilt=4, eo=0.6, arc=0.3, mo_smile=1.0, mo_wide=1.4, mo_teeth=1.0, mo_open=0.12)
for i, f in enumerate(range(304, 334, 4)): k(f, brow_lift=0.45 if i % 2 else 0.0, brow=-0.3 if i % 2 else 0.05, hdy=0.03 if i % 2 else -0.01)
k(312, lean=-6); k(320, lean=4); k(328, lean=-5)
def GLASS_AT(f):   # the raised glass: beside his head, a little toward us; a proud little bob, a jolt as the tag drops
    return HE_ROOT + B_XS * 0.60 - B_LOOK * 0.12 + Vector((0, 0, 1.92 + 0.015 * math.sin(f * 0.35) - 0.03 * bump(250, 253, 259, f)))
he.grab["R"] = GLASS_AT
TOONS = [BUY, he]
BUY.solve(list(range(-4, NF + 1))); he.solve(list(range(-4, NF + 1)))
log("people keyed + solved; HE root %s" % (tuple(round(v, 2) for v in HE_ROOT),))

# ---- props: the hat in the buyer's hand; HE's glass, the string, the price tag, the price
def hat_in_hand(t_, f, hand="R"):
    if not t_.o_hat: return
    q = cam.matrix_world.to_quaternion(); hp = t_.hands[hand].matrix_world.translation; Yv = q @ Vector((0, 1, 0))
    t_.o_hat.location = hp + Yv * (0.10 * t_.u) + (cam.matrix_world.translation - hp).normalized() * 0.04
    t_.o_hat.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(-25.0 * math.sin(f * 1.05)))
GLASS = L2.PropCard("x_glass", os.path.join(TEX5, "glass_full.png"), 0.24, key, pivot=(0.5, 0.35))
PTAG = L2.PropCard("x_tag", os.path.join(TEX5, "tag.png"), 0.30, key, pivot=(0.5, 0.911))     # pivot = the string hole
PRICES = X.PRICES_V4
PRICE = L2.PropCard("x_price", os.path.join(TEX5, "price_00.png"), 0.27, key, pivot=(0.5, 0.5),
                    alts=tuple(("p%02d" % i, os.path.join(TEX5, "price_%02d.png" % i)) for i in range(1, len(PRICES))))
STRM = S.flat_mat("x_string_m", "#3a2a1c", rough=0.8)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.0, depth=1.0); STRG = bpy.context.active_object; STRG.name = "x_string"
STRG.data.materials.append(STRM); STRG.rotation_mode = "QUATERNION"
PT = [248, 283, 286, 289, 291, 293, 295, 297, 299, 301, 304]   # the price spins up: $1 ... $9,999 lands on "beef" (59.4 s)
L_STR = 0.13
def tag_state(f):   # (string length, swing angle deg, flip 0..1) - it drops off the glass f248-256 flipping open, then swings
    if f < 248: return None
    a_ = f - 248.0
    if a_ < 8: e = sm(a_ / 8.0); return L_STR * (a_ / 8.0) ** 2, 10.0 * math.sin(a_ * 0.9) * (a_ / 8.0), abs(math.sin(e * math.pi / 2))
    aa = a_ - 8
    th = 26.0 * math.exp(-aa / 16.0) * math.sin(aa * 0.36) + 2.5 * math.sin(f * 0.13) * smooth(256, 270, f)
    return L_STR + 0.035 * math.exp(-aa / 4.0) * math.cos(aa * 0.9), th, 1.0
def tag_scale(f): return 1.0 + 1.6 * smooth(296, 311, f) + 0.15 * bump(308, 312, 319, f) + 0.02 * math.sin(f * 0.3) * smooth(311, 318, f)
def place_props(f):
    t = tm(f); hat_in_hand(BUY, t)
    q = cam.matrix_world.to_quaternion(); Yv = q @ Vector((0, 1, 0)); Xv = q @ Vector((1, 0, 0)); C = cam.matrix_world.translation
    vis = f >= F_WIPE - 2
    hR = he.hands["R"].location.copy()
    GLASS.place(cam, hR + Yv * 0.02, 4.0 * math.sin(f * 0.21), toward=0.05); GLASS.o.hide_render = not vis
    A = hR + Yv * (0.02 - 0.35 * GLASS.h + 0.01)
    ts = tag_state(f)
    if not vis or ts is None or ts[2] < 0.03:
        for o in (PTAG.o, PRICE.o, STRG): o.hide_render = True
        return
    Ls, th, flip = ts; S_ = tag_scale(f); thr = math.radians(th)
    P = A - Yv * Ls
    d = Xv * math.sin(thr) - Yv * math.cos(thr)
    PTAG.place(cam, P, th, sx=S_ * flip, sy=S_, toward=0.08); PTAG.o.hide_render = False
    idx = max(i for i, t0 in enumerate(PT) if f >= t0)
    ps = S_ * (1 + 0.18 * math.exp(-(f - PT[idx]) / 1.5)) * (1 + 0.30 * smooth(304, 311, f))
    PRICE.look("" if idx == 0 else "p%02d" % idx)
    PRICE.place(cam, P + d * ((0.911 - 0.175) * PTAG.h * S_), th, sx=ps * flip, sy=ps, toward=0.10); PRICE.o.hide_render = False
    a_w = A + (C - A).normalized() * 0.07; p_w = P + (C - P).normalized() * 0.08
    dv = p_w - a_w
    if dv.length < 0.01: STRG.hide_render = True; return
    STRG.location = (a_w + p_w) / 2; STRG.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    STRG.scale = (0.005, 0.005, dv.length); STRG.hide_render = False

# ================================================================ 8. checks
mins = dict(cow_cow=(9, None, 0), buyer_cow=(9, None, 0), cam_cow=(9, None, 0))
def discs(nm, f):
    _, p, yw, z, _, _ = TRACKS[nm][f - 1]; F_ = Vector((math.cos(yw), math.sin(yw), 0)); c = Vector((p.x, p.y, 0))
    return [(c + F_ * o, 0.62, z) for o in (-0.7, 0.0, 0.7)] + [(c + F_ * 1.25, 0.32, z)]
CWb = list(COWS)
for f in range(1, NF + 1):
    D = {nm: discs(nm, f) for nm in CWb}
    for i, n1 in enumerate(CWb):
        for n2 in CWb[i + 1:]:
            g = min((c - q).length - r - rq for c, r, _ in D[n1] for q, rq, _ in D[n2])
            if g < mins["cow_cow"][0]: mins["cow_cow"] = (round(g, 3), (n1, n2), f)
    b = buyer_root(tm(f)); bp = Vector((b.x, b.y, 0))
    for nm in CWb:
        g = min((bp - q).length - 0.3 - rq for q, rq, _ in D[nm])
        if g < mins["buyer_cow"][0]: mins["buyer_cow"] = (round(g, 3), nm, f)
    l_, _, _ = cam_q(f)
    for nm in CWb:
        for q, rq, z in D[nm]:
            g = math.hypot(l_.x - q.x, l_.y - q.y) - rq
            if g < mins["cam_cow"][0]: mins["cam_cow"] = (round(g, 3), nm, f)
CHK["gaps"] = mins
_fc = []
for f in range(1, F_WIPE):
    l_, _, _ = cam_q(f); _fc.append((round(l_.x - (rx(l_.y) - 4.5), 2), f))
CHK["cam_west_fence"] = min(_fc)
rows = cam_rows(); rr = sorted(r_["rot"] for r_ in rows if abs(r_["f"] - F_WIPE) > 1)
CHK["camera"] = dict(median_rot=rr[len(rr) // 2], peak=max((r_ for r_ in rows if abs(r_["f"] - F_WIPE) > 1), key=lambda r_: r_["rot"]))
for k_ in ("gaps", "camera", "light_ok", "notes", "v7", "side", "throat", "cam_west_fence"): print("CHK", k_, CHK.get(k_), flush=True)

# ================================================================ 9. DOF, posing, render
def dof_at(f):
    if f >= F_WIPE: return HE_ROOT + Vector((0, 0, 1.5)), 4.0
    bf = buyer_root(tm(f)) + Vector((0, 0, 1.3))
    if f <= G0: return bf, 5.6
    w = ease(G0, G1 - 10, f); return bf.lerp(c1_center(f), w), 5.6 + 2.4 * w
def subject(f):
    if f >= F_WIPE: return HE_ROOT
    return c1_center(f)
def pose_all(f, sub=0.0):
    if SKYROT: SKYROT(f)
    set_light(subject(f))
    t = tm(f)
    BUY.pose(t, FACEPNG.get(("buyer", t)) if FACEPNG else None, sub)
    he.pose(f, FACEPNG.get(("he", f)) if FACEPNG else None, sub)
    bpy.context.view_layer.update()
    place_props(f); place_dust(f)
    bpy.context.view_layer.update()
    place_xray(f); set_water(f)
FACEPNG = None
if "--simonly" in a:
    from bpy_extras.object_utils import world_to_camera_view as w2c
    _c7 = []
    for f in range(214, 234, 2):
        _, p_, _, z_, _, _ = TRACKS["C7"][f - 1]; l_, q_, n_ = cam_q(f); r_ = q_.inverted() @ (Vector((p_.x, p_.y, z_ + 0.9)) - l_)
        _c7.append((f, round(r_.x / max(1e-3, -r_.z), 2), round(-r_.z, 1)))
    print("CHK c7", _c7)
    for f in (70, 98, 108, 150, 214, 226, 233):
        sc.frame_set(f); place_xray(f); bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get()
        q_ = cam.matrix_world.to_quaternion(); l_ = cam.matrix_world.translation; hits = []
        for u_, v_ in ((0, 0), (-0.2, 0.3), (0.2, -0.3), (0, -0.5)):
            d_ = (q_ @ Vector((u_, v_, -1))).normalized(); ok_, loc_, nrm_, idx_, ob_, mw_ = sc.ray_cast(dg_, l_, d_)
            hits.append((ob_.name if ok_ else None, round((loc_ - l_).length, 2) if ok_ else None))
        print("CHK ray", f, tuple(round(x, 2) for x in l_), hits)
    SCR = {}
    for f in (1, 30, 44, 60, 80, 98, 104, 108, 120, 150, 200, 214, 226, 236, 256, 290, 311, 330):
        sc.frame_set(f); pose_all(f); bpy.context.view_layer.update()
        SCR[f] = dict(buyer=tuple(round(x, 2) for x in w2c(sc, cam, BUY.o_head.matrix_world.translation)),
                      he=tuple(round(x, 2) for x in w2c(sc, cam, he.o_head.matrix_world.translation)),
                      c1=tuple(round(x, 2) for x in w2c(sc, cam, c1_center(f))), rect=tuple(round(x, 3) for x in R.v),
                      glass=tuple(round(x, 2) for x in w2c(sc, cam, GLASS.o.location)), tag=tuple(round(x, 2) for x in w2c(sc, cam, PTAG.o.location)),
                      price=tuple(round(x, 2) for x in w2c(sc, cam, PRICE.o.location)))
    print("CHK screen", SCR, flush=True)
    log("SIMONLY done"); sys.exit(0)
json.dump(CHK, open(os.path.join(HERE, "dbg", "r6_xray_checks_%s.json" % TAG), "w"), indent=1, default=str)
FACEPNG = TR.paint_faces(TOONS, sorted(set([tm(f) for f in FRAMES] + list(FRAMES))) or [1])
log("faces painted")
os.makedirs(OUT, exist_ok=True)
locked = False
try:
    if "--haslock" in a and os.path.isdir(LOCK): locked = True; log("continuing with the GPU lock already held by this job")
    elif "--nolock" not in a: X.gpu_lock(LOCK, log); locked = True
    n_done = 0
    for f in FRAMES:
        fp = os.path.join(OUT, "f%04d.png" % f)
        if os.path.exists(fp): continue   # never overwrite
        sc.frame_set(f)
        foc, fst = dof_at(f); l_, q_, n_ = cam_q(f)
        cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.2, (foc - l_).dot(q_ @ Vector((0, 0, -1))))
        TR.render_mblur(sc, fp, f, pose_all, (0.0,), SPP, None)
        n_done += 1; log("frame %d" % f)
finally:
    if locked: X.gpu_unlock(LOCK, log)
log("DONE")
