"""01 salted cows r5: section WALLST - "Years later, he moved to Wall Street and pulled the exact same trick with company
shares. And that's why puffed-up fake value is still called watered stock."  VO 68.04-77.54 s, 228 frames (f1 = 68.04 s).
The film's one hard CUT lands on f1 (silent). ONE continuous camera:
  f1-30    MS: HE (top hat, frock coat, same face) on a marble pedestal over the trading floor, hugging his stack of
           shares; traders crowd the pedestal waving cash up at him            ("Years later, he moved to")
  f30-58   pull out: the whole floor - the post, the pits, the crowd          ("Wall Street and")
  f58-100  push back in: he HURLS the shares into the crowd, whips out a sack; the traders fling their cash at him and he
           bags it all                                                          ("pulled the exact same trick with company shares")
  f100-140 the COW & CO. board crashes; travel to it                           ("And that's why")
  f140-186 the board's tank fills with water, overflowing                      ("puffed-up fake value is still called")
  f186-228 pan to the EXIT: HE sprints out with the sack, the door swings, the traders arrive too late, papers drift
           ("watered stock." then a ~0.6 s hold, everything still moving)
blender -b -y --factory-startup -P anim_r5_wallst.py -- --out DIR [--samples 8] [--pct 40] [--frames 1-228 | a,b,c] [--simonly] [--nocache]
Flicker lock: fixed seed, no motion blur, no adaptive sampling (sets.render_settings)."""
import bpy, os, sys, json, math, random, time, hashlib
from mathutils import Vector, Quaternion, Matrix
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import r4lib as R4
import toonrig as TR
import s2lib as L2
import r5lib_wallst as WL

FPS = 24; NF = 228; T0 = 68.04
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r5_wallst_test")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "40"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
TAG = os.path.basename(OUT.rstrip("/\\"))
t0 = time.time()
def log(*x): print("[wallst %.0fs]" % (time.time() - t0), *x, flush=True)
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def smooth(x0, x1, f): return ease((f - x0) / max(1e-6, (x1 - x0)))
def bump(fa, fb, fc, f): return smooth(fa, fb, f) * (1 - smooth(fb, fc, f))
def V(*c): return Vector(c)
CHK = dict(notes=[])
TEXW = WL.TEXW; TEX = os.path.join(HERE, "tex")

bpy.ops.wm.read_factory_settings(use_empty=True)
_h = hashlib.md5(open(os.path.join(HERE, "r5lib_wallst.py"), "rb").read().split(b"# ================================================================ animated pieces")[0]).hexdigest()[:8]
CACHE = R4.set_cache_path(HERE, "r5_wallst", "v1", _h)
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.use_persistent_data = True
if "--cpu" in a: sc.cycles.device = "CPU"   # tests while another section holds the GPU lock
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 400; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
cam.location = V(4.8, -6.5, 2.8)
if CACHED:
    key = bpy.data.objects.get(sc.get("r4_key", "")) or bpy.data.objects.get("fire_key")
else:
    Wset = WL.build_set(cam); key = Wset["key"]; R4.save_set_cache(CACHE, key)
CHK["light_ok"] = S.one_shadow_check()
log("set ready")
PED = WL.PED; PH = WL.PED_H

# ================================================================ the board, the tank, the water, the door, drifting paper
BOARD, RV, PV = WL.board(None, None)
TANKD = WL.tank()
WATER = WL.Water(TANKD)
def reveal(f): return 0.62 + 0.40 * smooth(101, 115, f)
def price(f): return smooth(108, 110, f)
for f in range(1, NF + 1):
    RV.outputs[0].default_value = reveal(f); RV.outputs[0].keyframe_insert("default_value", frame=f)
    PV.outputs[0].default_value = price(f); PV.outputs[0].keyframe_insert("default_value", frame=f)
FULL = TANKD["z1"] - TANKD["z0"] + 0.06
def level(f): return FULL * (0.08 * smooth(116, 124, f) + 0.92 * smooth(118, 182, f) ** 0.9 if f > 116 else 0.0)
def slosh(f): return 0.4 + 0.8 * smooth(116, 126, f) * (1 - 0.55 * smooth(190, 228, f))
HINGE = WL.door_leaf()
DRIFT = WL.drift_papers([(V(6.3, -3.8, 3.2), (5.0, 4.0, 3.4), 26), (V(12.5, -2.0, 4.5), (6.0, 6.0, 4.0), 22), (V(14.5, -6.8, 2.4), (4.5, 3.5, 2.6), 22)], NF, seed=5)
log("board, tank, water, door, %d drifting slips" % len(DRIFT))
# the post's LED ticker ring and the headline crawl: steady, then racing after the crash (real scroll, no flashing)
for mn, sp in (("ticker_band", 0.0025), ("headline_crawl", 0.0018)):
    m_ = bpy.data.materials.get(mn)
    if not (m_ and m_.node_tree and m_.node_tree.animation_data): continue
    for fc in m_.node_tree.animation_data.drivers:
        fc.driver.expression = "frame * %.5f + max(0.0, frame - 104.0) ** 2 * %.6f" % (sp, sp * 0.06)

# ================================================================ camera: ONE continuous move (FlowCamL keys)
HEC = PED + V(0, 0, PH)               # HE's feet on the pedestal top
def he_chest(): return HEC + V(0, 0, 1.15)
BC = WL.BOARD_C
DOORP = V(WL.WALL_X, WL.DOOR_Y, 1.2)
KEYS = [(1,   V(3.55, -5.6, 2.72), V(6.45, -3.45, 2.6), 32.0),    # CUT in: HE gloating over the crowd, their cash in the foreground
        (22,  V(3.85, -5.38, 2.76), V(6.45, -3.45, 2.66), 36.0),      # push in, lands (he teases them with the stack)
        (34,  V(3.75, -5.46, 2.82), V(6.5, -3.4, 2.66), 35.0),      # starts to pull out on "Wall Street"
        (54,  V(-0.3, -8.2, 3.55), V(7.5, -2.6, 2.45), 22.0),       # WS: pedestal + crowd, the pit, the desks, the board at right
        (64,  V(0.2, -7.8, 3.45), V(7.3, -2.8, 2.55), 23.0),        # drift
        (82,  V(3.45, -4.95, 2.95), V(6.55, -3.3, 2.85), 31.0),     # push back in on the throw / the cash
        (92,  V(3.6, -4.86, 2.97), V(6.58, -3.28, 2.9), 32.0),     # (lands and holds while he bags it)
        (100, V(3.8, -4.75, 3.02), V(6.62, -3.22, 2.97), 33.0),
        (116, V(5.4, -3.1, 3.6), V(11.5, -0.9, 4.0), 28.0),         # travel over the crowd, past his shoulder, to the board
        (134, V(8.6, -2.8, 4.05), V(16.2, -1.6, 5.05), 24.5),       # the board as it crashes
        (154, V(9.6, -2.6, 4.15), V(16.5, -1.55, 5.0), 25.0),
        (178, V(10.0, -2.5, 3.95), V(16.6, -1.8, 4.7), 25.5),      # slow push while it fills
        (188, V(10.25, -2.5, 3.75), V(16.6, -2.4, 4.3), 25.5),     # "watered stock": the full tank
        (214, V(13.3, -3.2, 2.15), V(17.0, -5.6, 1.45), 26.5),     # follow him to the EXIT
        (228, V(13.42, -3.26, 2.1), V(17.0, -5.75, 1.4), 27.2)]      # the hold: door swinging, traders piling in, paper
PATH = R4.FlowCamL(KEYS)
PATH.key_camera(cam, range(1, NF + 1))
def cam_q(f):
    l_, a_, n_ = PATH.at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
log("camera keyed")

# ================================================================ HE: the pedestal, the jump, the sprint to the door
def cr(P_, u):   # Catmull-Rom through points, u in [0, len-1]
    i = max(0, min(len(P_) - 2, int(u))); t = u - i
    p0 = P_[max(0, i - 1)]; p1 = P_[i]; p2 = P_[i + 1]; p3 = P_[min(len(P_) - 1, i + 2)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
RUNP = [V(8.15, -4.0, 0), V(10.6, -4.45, 0), V(13.5, -5.35, 0), V(15.8, -5.85, 0), V(17.3, -5.95, 0), V(18.4, -6.9, 0), V(18.9, -9.5, 0)]
SAMP = [cr(RUNP, u / 200.0 * (len(RUNP) - 1)) for u in range(201)]
CUM = [0.0]
for p0, p1 in zip(SAMP, SAMP[1:]): CUM.append(CUM[-1] + (p1 - p0).length)
def at_dist(d):
    d = max(0.0, min(CUM[-1], d)); i = max(0, min(199, next((j for j in range(200) if CUM[j + 1] >= d), 199)))
    t = (d - CUM[i]) / max(1e-6, CUM[i + 1] - CUM[i]); return SAMP[i].lerp(SAMP[i + 1], t)
JUMP = (158.0, 168.0); RUN0 = 168.0; VRUN = 0.205   # m/frame (4.9 m/s)
def run_d(f):   # accelerates over 5 frames
    t = f - RUN0
    if t <= 0: return 0.0
    return VRUN * (t - 2.5 * (1 - math.exp(-t / 2.5)))
def he_root(f):
    if f <= JUMP[0]: return HEC.copy()
    if f <= JUMP[1]:
        u = (f - JUMP[0]) / (JUMP[1] - JUMP[0]); p = HEC.lerp(RUNP[0], u); p.z = PH * (1 - u) + 0.55 * math.sin(math.pi * u) * 1.2 - 0.0
        return p
    return at_dist(run_d(f))
T_DOOR = next(f for f in range(int(RUN0), 400) if at_dist(run_d(f)).x >= WL.WALL_X - 0.2)
T_OUT = next(f for f in range(int(RUN0), 400) if at_dist(run_d(f)).y <= WL.DOOR_Y - 1.5 and at_dist(run_d(f)).x > WL.WALL_X + 0.5)   # round the corner, behind the wall
CHK["he_reaches_door_f"] = T_DOOR; CHK["he_out_f"] = T_OUT
def door_ang(f):   # swings OUT as he shoulders it, bangs open, swings back and keeps wobbling on its closer (never still)
    fa = T_DOOR - 3.0; fb = T_DOOR + 1.0
    o = math.radians(100) * smooth(fa, fb, f)
    if f > fb:
        t = f - fb; o = math.radians(100) * (0.55 + 0.45 * math.exp(-t / 9.0) * math.cos(t / 2.6)) * math.exp(-t / 40.0)
    return o
for f in range(1, NF + 1):
    HINGE.rotation_euler = (0, 0, door_ang(f)); HINGE.keyframe_insert("rotation_euler", frame=f)
log("HE run: door at f%d, out of sight f%d, path %.1f m" % (T_DOOR, T_OUT, CUM[-1]))
def fwd_of(root_fn, f):
    d = root_fn(f + 0.5) - root_fn(f - 0.5); d.z = 0
    return d.normalized() if d.length > 1e-5 else V(1, 0, 0)
def make_steps(root_fn, f_a, f_b, period=12, swing=7, lead=0.3, side=0.09, phase=0.0, arc=0.16):
    ev = {"L": [], "R": []}
    k = 0
    while True:
        for s_, off in (("L", 0.0), ("R", period / 2)):
            fl = f_a + phase + k * period + off; fd = fl + swing
            r_ = root_fn(fd); F_ = fwd_of(root_fn, fd); Sd = V(F_.y, -F_.x, 0) * (side if s_ == "L" else -side)
            p = r_ + F_ * lead + Sd; p.z = 0.0
            ev[s_].append((fl, fd, p, arc))
        k += 1
        if f_a + phase + k * period > f_b + period: break
    return ev
def plant_fn(ev, start):
    def fn(f):
        cur = start.copy()
        for (fl, fd, tgt, arc) in ev:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
he = TR.Toon("he", "he_suit", 1.9, key, cam, seed=3, root=he_root)
HSTEP = make_steps(he_root, RUN0, T_OUT + 4, period=12, swing=7, lead=0.34, phase=0.0, arc=0.2)
LANDL = RUNP[0] + V(-0.1, 0.1, 0); LANDR = RUNP[0] + V(0.1, -0.1, 0)
he.plant["L"] = plant_fn(HSTEP["L"], LANDL); he.plant["R"] = plant_fn(HSTEP["R"], LANDR)
K = he.key
# f1-30: hugging the stack, gloating down at the crowd (stack held in front: both hands at its sides)
K(1, pL=0, pR=0, dir=1, turn=0.0, lean=-3, tilt=-6, aLx=-0.75, aLy=3.1, aRx=0.95, aRy=3.1, fL=1, fR=1, eL=1, eR=1,
  eo=0.55, ew=0.0, arc=0.25, mo_smile=0.85, mo_asym=0.9, mo_open=0.05, mo_teeth=0.4, brow=-0.12, look=-0.35, hdy=-0.03)
for i_, f in enumerate(range(6, 31, 6)):   # turns the stack side to side, teasing them: "who wants it?"
    K(f, lean=(-7 if i_ % 2 else 3), tilt=(-10 if i_ % 2 else -2), look=(-0.6 if i_ % 2 else 0.4), aLy=3.1 + (0.15 if i_ % 2 else 0), aRy=3.1 + (0 if i_ % 2 else 0.15))
K(12, brow_lift=0.25, eo=0.75); K(16, brow_lift=0.0, eo=0.55)   # an eyebrow waggle
K(30, mo_smile=0.9, mo_open=0.1)
# f34-56: the stack up over his head like an auctioneer, chest out
K(36, aLx=-0.7, aLy=3.3, aRx=0.9, aRy=3.3, squash=0.97, lean=0)
K(42, aLx=-0.55, aLy=6.3, aRx=0.75, aRy=6.3, squash=1.06, lean=0, tilt=-8, look=0.0, eo=0.3, arc=0.6, mo_open=0.55, mo_wide=1.2, mo_teeth=1.0)
for i_, f in enumerate(range(46, 59, 4)): K(f, aLy=6.3 + (0.2 if i_ % 2 else 0), aRy=6.3 + (0.2 if i_ % 2 else 0), tilt=(-11 if i_ % 2 else -6), lean=(2 if i_ % 2 else -2))
# f58-66: the wind-up and the HURL (stack leaves at f63)
K(59, aLx=-0.35, aLy=6.6, aRx=0.45, aRy=6.6, lean=-9, squash=1.08, eo=0.9, arc=0.0, mo_open=0.3, mo_smile=0.7)
K(63, aLx=-1.25, aLy=5.2, aRx=1.35, aRy=5.2, lean=8, squash=0.95, hop=0.06, mo_open=0.85, mo_wide=1.3, eo=1.0, brow=-0.2, mo_teeth=1.0)
K(66, aLx=-1.4, aLy=4.4, aRx=1.5, aRy=4.6, lean=5, squash=1.0, hop=0.0)
# f68-100: whips out the sack (L hand, held up and open), scoops the flying cash with the R hand, cackling
K(69, aLx=-1.55, aLy=3.7, eL=1, aRx=1.3, aRy=4.2, lean=-3, mo_open=0.4, eo=0.0, arc=1.0, mo_smile=1.0, brow=0.05)
for i_, f in enumerate(range(73, 100, 4)):   # scoop scoop scoop: the R hand sweeps bills into the sack mouth
    K(f, aRx=(0.35 if i_ % 2 else 1.4), aRy=(5.9 if i_ % 2 else 4.6), lean=(-6 if i_ % 2 else 1), tilt=(-6 if i_ % 2 else 4),
      mo_open=(0.75 if i_ % 2 else 0.35), aLy=3.7 + (0.12 if i_ % 2 else 0), hop=(0.04 if i_ % 2 else 0.0))
K(100, eo=0.6, arc=0.2, mo_open=0.1, mo_smile=0.9, look=0.0)
K(104, look=0.9, tilt=6, eo=0.8, brow_lift=0.2)                     # glances at the board as it crashes...
K(108, look=-0.2, tilt=-4, eo=0.45, arc=0.3, mo_smile=1.0, mo_asym=1.0, brow=-0.15, brow_lift=0.0)   # ...the sly grin
for i_, f in enumerate(range(112, 152, 6)): K(f, lean=(-4 if i_ % 2 else 2), tilt=(-6 if i_ % 2 else 0), aRx=(1.2 if i_ % 2 else 1.0), aRy=(4.0 if i_ % 2 else 3.6), look=(-0.4 if i_ % 2 else 0.5))
# f140-156: sack over the shoulder, the hop down (legs tuck in the air)
K(152, aLx=-0.5, aLy=6.0, aRx=0.6, aRy=3.6, eo=0.9, mo_open=0.2, dir=1, turn=0.0)
K(157, squash=0.9, hop=-0.05, lean=10, turn=0.6, dir=1, lLx=-0.2, lLy=0.0, lRx=0.45, lRy=0.0)
K(161, squash=1.1, hop=0.0, lean=14, lLx=-0.35, lLy=0.75, lRx=0.55, lRy=0.95, mo_open=0.6, mo_wide=1.2, eo=1.0, ew=0.3)
K(167, lLx=-0.3, lLy=0.45, lRx=0.5, lRy=0.55)
K(168, pL=0, pR=0, squash=0.88, lean=8, lLx=-0.25, lLy=0.0, lRx=0.45, lRy=0.0)
# f158+: the sprint (dir -1 = screen left on the door framing), knees up, sack bouncing on his shoulder
K(170, pL=1, pR=1, squash=1.02, turn=0.95, dir=-1, lean=-16, aLx=-0.15, aLy=6.1, eL=-1, aRx=-0.9, aRy=2.9, eR=1, fR=1, fL=0,
  eo=1.0, ew=0.0, arc=0.0, mo_open=0.15, mo_smile=1.0, mo_asym=0.8, mo_teeth=1.0, brow=-0.2, look=-0.7, tilt=-6)
for i_, f in enumerate(range(172, NF + 4, 3)):   # arm pumping, head bobbing; looks back over his shoulder once (f196)
    K(f, aRx=(-0.5 if i_ % 2 else -1.15), aRy=(3.4 if i_ % 2 else 2.6), hop=(0.12 if i_ % 2 else 0.0), squash=(1.05 if i_ % 2 else 0.96), lean=-16 + (3 if i_ % 2 else 0))
K(198, look=-0.7); K(202, look=0.85, tilt=8, mo_open=0.6, mo_smile=0.4, eo=1.0, ew=0.6); K(206, look=-0.7, tilt=-6, mo_open=0.15, mo_smile=1.0, ew=0.0)
HE_KEYS = dict(stack=(1, 63), sack=(68, NF + 5))

# ================================================================ the traders (rig parts t20..t35, t60..)
# crowd round the pedestal on the lens side; the +x side stays open (his way to the door)
SPOTS = []
for (rr, angs, h) in ((1.55, (148, 178, 200, 252, 272, 296), 1.78), (2.4, (138, 160, 186, 236, 256, 281), 1.74), (1.6, (78, 112), 1.76)):
    for an in angs: SPOTS.append((PED + V(rr * math.cos(math.radians(an)), rr * math.sin(math.radians(an)), 0), h, an))
ROLES = ["t%d" % k for k in (20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33)]
TRADERS = []
FLING = {}   # name -> frame the cash leaves his hand
CHASERS = {"t25": 175.0, "t24": 180.0, "t31": 186.0}
CH_END = {"t24": V(15.3, -4.7, 0), "t25": V(16.15, -5.0, 0), "t31": V(15.9, -6.75, 0)}
for i, ((p, h, an), role) in enumerate(zip(SPOTS, ROLES)):
    rng = random.Random(i * 31 + 7)
    base = p.copy()
    if role in CHASERS:
        f0 = CHASERS[role]; pts = [base, base + (V(1.5, -0.2, 0) if role == "t24" else V(1.4, -0.9, 0)), V(11.6, -4.0 - 0.7 * (i % 3), 0), CH_END[role]]
        sm = [cr(pts, u / 80.0 * (len(pts) - 1)) for u in range(81)]; cm = [0.0]
        for q0, q1 in zip(sm, sm[1:]): cm.append(cm[-1] + (q1 - q0).length)
        vr = 0.17 + 0.01 * (i % 3); stop = cm[-1]
        def rootf(f, sm=sm, cm=cm, f0=f0, vr=vr, stop=stop):
            t = f - f0
            if t <= 0: return sm[0].copy()
            d = min(stop, vr * (t - 3 * (1 - math.exp(-t / 3.0))))
            j = max(0, min(79, next((k for k in range(80) if cm[k + 1] >= d), 79))); u = (d - cm[j]) / max(1e-6, cm[j + 1] - cm[j])
            return sm[j].lerp(sm[j + 1], u)
    else:
        def rootf(f, base=base): return base.copy()
    t_ = TR.Toon(role, role, h + rng.uniform(-0.05, 0.06), key, cam, seed=40 + i, root=rootf)
    t_.base = base; t_.an = an; t_.chase = CHASERS.get(role)
    TRADERS.append(t_)
# acting
for i, t_ in enumerate(TRADERS):
    k = t_.key; rng = random.Random(i * 13 + 1); ph = rng.uniform(0, 4)
    side = 1 if math.cos(math.radians(t_.an)) < 0 else -1           # which side of the pedestal: lean in toward him
    two = rng.random() < 0.45
    k(1, dir=-side, turn=0.0, lean=-5 * side, tilt=rng.uniform(-8, 8), aRx=0.9, aRy=6.1, fR=1, eR=1, aLx=-0.8, aLy=(6.0 if two else 2.4), fL=1 if two else 0,
      eo=1.0, ew=0.25, arc=0.0, mo_open=0.6, mo_smile=0.55, mo_wide=1.2, mo_teeth=1.0, brow=0.1, brow_lift=0.15, look=-0.5 * side, hdy=0.04)
    # f1-72: waving cash high, shouting (mouth snaps open/shut on their own rhythm), bouncing on their toes
    per = rng.choice((6, 7, 8)); off = rng.randint(0, 5)
    for j, f in enumerate(range(2 + off, 74, per)):
        up = j % 2
        k(f, aRx=0.9 + (0.45 if up else -0.2), aRy=6.1 + (0.35 if up else 0.0), hop=(0.1 if up else 0.0), squash=(1.05 if up else 0.97),
          mo_open=(0.9 if up else 0.3), tilt=(rng.uniform(-10, -4) if up else rng.uniform(2, 8)))
        if two: k(f, aLx=-0.8 - (0.4 if not up else -0.1), aLy=6.0 + (0.0 if up else 0.3))
    # the certificates rain on them (f66-86): grab at the air, faces greedy
    k(66, eo=1.0, ew=0.5, mo_open=0.95, mo_smile=0.7, brow=0.2, look=0.0)
    FLING[t_.name] = 74.0 + (i * 1.7) % 20
    fl = FLING[t_.name]
    k(fl - 3, aRx=0.6, aRy=4.6, lean=6 * side, squash=0.95)                               # wind-up
    k(fl, aRx=1.1, aRy=6.6, lean=-8 * side, squash=1.08, hop=0.08, mo_open=0.95)            # FLING the cash up at him
    k(fl + 4, aRx=0.95, aRy=5.6, lean=-3 * side, squash=1.0, hop=0.0, mo_open=0.5)
    # cheering after the throw: both fists up, then the CRASH (f106+): shock, they look round at the board
    for j, f in enumerate(range(int(fl) + 7, 104, 5)):
        k(f, aRy=5.8 + (0.4 if j % 2 else 0), aLx=-0.8, aLy=(5.6 if j % 2 else 5.2), fL=1, hop=(0.06 if j % 2 else 0), mo_open=(0.85 if j % 2 else 0.4), mo_smile=0.8)
    fs = 106 + (i % 4)
    k(fs, eo=1.0, ew=1.0, mo_open=0.85, mo_smile=-0.4, mo_wide=0.8, brow=0.25, brow_lift=0.25, look=1.0, tilt=-6, squash=1.1, hop=0.1,
      aRx=1.2, aRy=4.6, aLx=-1.1, aLy=4.6, fL=1)
    k(fs + 4, squash=0.98, hop=0.0, aRx=0.6, aRy=5.4, aLx=-0.55, aLy=5.4)                  # hands to their heads
    k(fs + 10, sweat=1.0, mo_open=0.5)
    # f136+: rage - red faces, fists shaking (alternate shakes)
    for j, f in enumerate(range(136 + (i % 3), NF + 4, 4)):
        k(f, aRx=1.0 + (0.25 if j % 2 else -0.15), aRy=5.9 + (0.25 if j % 2 else 0.0), aLx=-0.9 - (0.2 if j % 2 else -0.1), aLy=5.2 + (0 if j % 2 else 0.3),
          mo_open=(0.9 if j % 2 else 0.45), tilt=(-8 if j % 2 else 4), hop=(0.05 if j % 2 else 0.0))
    k(136 + (i % 3), red=0.4, vein=1.0, brow=-0.25, brow_lift=0.0, ew=0.3, mo_smile=-0.5, look=-0.3 * side)
    if t_.chase:   # the chasers: they bolt after him toward the door, fists up
        c0 = t_.chase
        k(c0 - 2, squash=0.92, lean=0); k(c0, dir=1, turn=0.9, lean=-14, squash=1.04, pL=1, pR=1, look=0.6)
        for j, f in enumerate(range(int(c0) + 2, NF + 4, 3)): k(f, hop=(0.1 if j % 2 else 0.0), aRy=(6.2 if j % 2 else 5.6), lean=-14 + (3 if j % 2 else 0))
        k(212, lean=6, squash=0.94); k(216, lean=-2, squash=1.04, dir=1, turn=0.5)    # skid to a stop at the swinging door
        stp = make_steps(t_.root_fn, c0, NF + 6, period=13, swing=7, lead=0.3, phase=1.0 + i % 3, arc=0.17)
        p0_ = t_.base
        t_.plant["L"] = plant_fn(stp["L"], p0_ + V(-0.08, 0, 0)); t_.plant["R"] = plant_fn(stp["R"], p0_ + V(0.08, 0, 0))
# ---- the rest of the floor: traders yelling at the post and the pit, two clerks at the desks under the tank
BG = []
for i, (role, xy, kind) in enumerate((("t60", (-1.8, 0.9), "pit"), ("t61", (1.4, 0.6), "pit"), ("t62", (3.6, 1.7), "pit"), ("t63", (6.9, 3.5), "pit"),
                                      ("t64", (9.0, 2.4), "pit"), ("t65", (11.7, 2.7), "pit"), ("t66", (-3.6, -1.6), "pit"), ("t67", (2.2, -1.2), "pit"),
                                      ("t40", (13.45, -1.75), "clerk"), ("t41", (13.45, 0.55), "clerk"))):
    p_ = V(xy[0], xy[1], 0.0); rng = random.Random(500 + i)
    t_ = TR.Toon(role, role, 1.74 + rng.uniform(-0.05, 0.06), key, cam, seed=80 + i, root=(lambda f, p_=p_: p_.copy()))
    t_.base = p_; t_.an = 0; t_.chase = None; k = t_.key; ph = rng.randint(0, 6); sd = rng.choice((-1, 1))
    k(1, dir=sd, turn=0.0, lean=rng.uniform(-6, 6), aRx=0.9, aRy=(5.9 if kind == "pit" else 2.6), fR=1, aLx=-0.7, aLy=(2.5 if kind == "pit" else 2.6),
      eo=1.0, ew=0.2, mo_open=0.5, mo_smile=0.2, brow=-0.1, look=sd * 0.5)
    if kind == "pit":
        per = rng.choice((7, 8, 9))
        for j, f in enumerate(range(2 + ph, 104, per)):   # open-outcry: hand flashing signals, yelling
            k(f, aRx=0.9 + (0.4 if j % 2 else -0.15), aRy=5.9 + (0.3 if j % 2 else -0.1), aLy=(2.5 if j % 3 else 4.2), mo_open=(0.95 if j % 2 else 0.25),
              hop=(0.07 if j % 2 else 0.0), tilt=(-7 if j % 2 else 5))
        fs = 107 + i % 5
        k(fs, look=1.0, eo=1.0, ew=1.0, mo_open=0.85, mo_smile=-0.4, brow=0.25, brow_lift=0.25, squash=1.1, hop=0.1, aRx=0.6, aRy=5.4, aLx=-0.55, aLy=5.4, fL=1)
        for j, f in enumerate(range(fs + 4, NF + 4, 5)):   # hands clutching their heads, rocking
            k(f, squash=(1.0 if j % 2 else 0.95), hop=0.0, lean=(6 if j % 2 else -6), mo_open=(0.9 if j % 2 else 0.6), tilt=(8 if j % 2 else -8))
        k(fs + 12, sweat=1.0)
    else:   # clerks on the phones, then the tank above them bursts its seams
        for j, f in enumerate(range(2 + ph, 146, 9)):
            k(f, aRx=0.45, aRy=(4.6 if j % 2 else 4.4), mo_open=(0.6 if j % 2 else 0.1), tilt=(5 if j % 2 else -3), look=(0.6 if j % 2 else -0.4))
        k(108, look=0.2, eo=1.0, ew=0.5); k(124, tilt=-14, hdy=0.06, look=0.0, ew=1.0, mo_open=0.7, brow=0.25, brow_lift=0.2)   # looks up at the board
        fsp = 152 + 9 * (i - 8)
        k(fsp, squash=0.9, hop=-0.05, aRx=0.7, aRy=6.0, aLx=-0.7, aLy=6.0, fL=1, eo=0.0, arc=-0.8, mo_open=0.9, mo_smile=-0.5)   # SPLASH: arms over his head
        for j, f in enumerate(range(fsp + 4, NF + 4, 4)):
            k(f, squash=(0.92 if j % 2 else 0.98), lean=(8 if j % 2 else -6), aRx=(0.8 if j % 2 else 0.6), aLx=(-0.8 if j % 2 else -0.6), mo_open=(0.95 if j % 2 else 0.6))
        k(fsp + 6, sweat=1.0, eo=1.0, ew=1.0, arc=0.0)
    BG.append(t_)
TOONS = [he] + TRADERS + BG
for t_ in TOONS: t_.solve(list(range(1, NF + 1)))
log("people keyed + solved: %d" % len(TOONS))

# ================================================================ props: the share stack, flying certificates, the sack, the cash
STACK = L2.PropCard("w_stack", os.path.join(TEXW, "cert_stack.png"), 0.5, key, pivot=(0.5, 0.5))
SACK = L2.PropCard("w_sack", os.path.join(TEXW, "sack.png"), 0.75, key, pivot=(0.5, 0.22))
CERTS = []
rng = random.Random(21)
for i in range(22):
    c = L2.PropCard("w_cert%d" % i, os.path.join(TEX, "cert_%d.png" % (i % 4)), 0.3, key)
    tgt = TRADERS[i % len(TRADERS)]
    CERTS.append(dict(c=c, f0=63.0 + rng.uniform(0, 3), dur=rng.uniform(10, 16), tgt=tgt, spin=rng.uniform(-40, 40), up=rng.uniform(0.9, 1.6),
                      flip=rng.uniform(0.25, 0.5), off=V(rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0.15, 0.6)), rethrow=rng.uniform(150, 170)))
BILLS = {}
for t_ in TRADERS:
    BILLS[t_.name] = [L2.PropCard("w_bill_%s_%d" % (t_.name, j), os.path.join(TEX, "bill.png"), 0.26, key) for j in range(2)]
FLOAT = [L2.PropCard("w_float%d" % i, os.path.join(TEX, "bill.png" if i % 2 else "slip_%d.png" % (i % 5)), 0.24, key) for i in range(9)]
log("props")

# ---- pre-pass: pose everyone every frame once, record hands (bills fly from where a hand really was)
HP = {}
def pose_people(f, faces=None, sub=0.0):
    for t_ in TOONS: t_.pose(f, faces[(t_.name, f)] if faces else None, sub)
for f in range(1, NF + 1):
    sc.frame_set(f); pose_people(f); bpy.context.view_layer.update()
    for t_ in TOONS:
        for s_ in ("L", "R"): HP[(t_.name, s_, f)] = t_.hands[s_].matrix_world.translation.copy()
log("hand pre-pass")
def hp(nm, s_, f): return HP[(nm, s_, max(1, min(NF, int(round(f)))))]
def sack_mouth(f): return hp("he", "L", f) + V(0, 0, 0.05)
def arc_pos(p0, p1, u, up):
    p = p0.lerp(p1, ease(u) * 0.3 + u * 0.7); p.z += up * math.sin(math.pi * u); return p

def pose_props(f, sub=0.0):
    q = cam.matrix_world.to_quaternion(); Y_ = q @ V(0, 1, 0); X_ = q @ V(1, 0, 0)
    # the stack, hugged / held overhead until the hurl
    if f < HE_KEYS["stack"][1]:
        STACK.o.hide_render = False; c_ = (hp("he", "L", f) + hp("he", "R", f)) / 2
        STACK.place(cam, c_ + Y_ * 0.05, -4.0 * math.sin(f * 0.2), toward=0.05)
    else: STACK.o.hide_render = True
    # flying certificates: out of his hands in a fan, tumbling (card flips = x scale), into the traders' hands; at
    # rethrow (rage, f150+) the traders fling them up and they flutter down
    for C in CERTS:
        c = C["c"]; f0 = C["f0"]; t1 = f0 + C["dur"]; tg = C["tgt"]
        if f < f0: c.o.hide_render = True; continue
        c.o.hide_render = False
        start = (hp("he", "L", f0) + hp("he", "R", f0)) / 2
        if f <= t1:
            end = hp(tg.name, "R", t1) + C["off"] * 0.3
            p = arc_pos(start, end, (f - f0) / (t1 - f0), C["up"])
            c.place(cam, p, C["spin"] * (f - f0), sx=max(0.15, abs(math.cos((f - f0) * C["flip"]))), toward=0.05)
        elif f <= C["rethrow"]:
            c.place(cam, hp(tg.name, "R", f) + V(0, 0, 0.08), 15 * math.sin(f * 0.5), toward=0.08)
        else:   # flung up in rage: up, then fluttering down
            u = f - C["rethrow"]; p = hp(tg.name, "R", C["rethrow"]) + V(C["off"].x * u * 0.1, C["off"].y * u * 0.1, 0.11 * u - 0.0042 * u * u)
            p.z = max(0.02, p.z); c.place(cam, p, C["spin"] * 0.4 * u, sx=max(0.2, abs(math.cos(u * 0.3))), toward=0.03)
    # the sack: from f68 in his L hand, swelling as the cash goes in; over his shoulder for the run
    if HE_KEYS["sack"][0] <= f <= T_OUT:
        SACK.o.hide_render = False
        n_in = sum(1 for t_ in TRADERS for j in range(2) if f >= FLING[t_.name] + 9 + j)
        sw = 0.55 + 0.45 * min(1.0, n_in / (2 * len(TRADERS))) + 0.06 * math.sin(f * 0.9) * smooth(74, 80, f) * (1 - smooth(100, 104, f))
        SACK.place(cam, hp("he", "L", f) + Y_ * 0.02, 8.0 * math.sin(f * 0.37) + (-25.0 * smooth(168, 172, f)), sx=sw, sy=sw, toward=0.04)
    else: SACK.o.hide_render = True
    # the cash: waved until the fling, then flies in an arc into the sack mouth (2 bills per trader, a frame apart)
    for t_ in TRADERS:
        flf = FLING[t_.name]
        for j, B in enumerate(BILLS[t_.name]):
            fj = flf + j; tin = fj + 9
            if f >= tin: B.o.hide_render = True; continue
            B.o.hide_render = False
            hand = "R" if j == 0 else "L"
            if f < fj:
                hpos = hp(t_.name, hand, f) + V(0, 0, 0.07)
                B.place(cam, hpos, 20 * math.sin(f * 0.8 + j) + (35 if j else -15), toward=0.06 + 0.01 * j)
            else:
                u = (f - fj) / 9.0; p = arc_pos(hp(t_.name, hand, fj), sack_mouth(tin), u, 0.6)
                B.place(cam, p, 200 * u + j * 40, sx=max(0.2, abs(math.cos(u * 7))), toward=0.06)
    # the water: level, slosh, things floating on it
    lv = level(f); WATER.update(f, lv, slosh(f))
    for i, B in enumerate(FLOAT):
        if lv < 0.25: B.o.hide_render = True; continue
        B.o.hide_render = False; y = WL.BOARD_C.y - 2.2 + 4.4 * (i + 0.5) / len(FLOAT) + 0.15 * math.sin(f * 0.07 + i)
        z = WATER.surface_z(y); B.place(cam, V(WL.WALL_X - WL.TANK_D + 0.1, y, z + 0.02), 25 * math.sin(f * 0.15 + i * 1.7), toward=0.02)

# ---- bubbles rising in the tank; the overflow spurts at the seams (tube curves)
BUB = []
bm_ = S.flat_mat("bubble_w", "#e8f8ff", 0.05, emit=0.5)
rng = random.Random(8)
for i in range(26):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=rng.uniform(0.025, 0.06)); o = bpy.context.active_object; o.name = "bubble%d" % i
    o.data.materials.append(bm_); o.visible_shadow = False
    y0 = rng.uniform(TANKD["y0"] + 0.2, TANKD["y1"] - 0.2); x0 = rng.uniform(TANKD["x0"] + 0.1, WL.WALL_X - 0.15); vz = rng.uniform(0.04, 0.08); ph = rng.uniform(0, 30)
    for f in range(1, NF + 1):
        lv = level(f); top = TANKD["z0"] + lv - 0.08
        z = TANKD["z0"] + ((f + ph) * vz) % max(0.05, lv) if lv > 0.15 else TANKD["z0"] - 1
        o.location = (x0, y0 + 0.05 * math.sin(f * 0.3 + ph), z); o.hide_render = not (lv > 0.15 and z < top)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("hide_render", frame=f)
    BUB.append(o)
JETS = []
jm = S.flat_mat("jet_water", "#7cc4ff", 0.08, emit=0.6, coat=0.8)
for i, (y, z, dy) in enumerate(((-1.75, TANKD["z0"] - 0.02, 0.1), (0.55, TANKD["z0"] - 0.02, -0.1), (TANKD["y1"] - 0.05, TANKD["z0"] + 1.6, 1))):
    drops = []
    for k in range(28):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1.0); o = bpy.context.active_object; o.name = "jet%d_%d" % (i, k)
        o.data.materials.append(jm); o.visible_shadow = False; drops.append(o)
    JETS.append((drops, V(WL.WALL_X - WL.TANK_D - 0.02, y, z), dy, 150 + 9 * i))
def pose_jets(f):
    """each seam spurts a stream of drops along a falling arc; the drops travel (real flow), the stream wobbles"""
    for (drops, P0, dy, fs) in JETS:
        on = smooth(fs, fs + 5, f) * (1 if level(f) > max(0.3, P0.z - TANKD["z0"]) else 0)
        for k, o in enumerate(drops):
            u = ((f * 0.11 + k / len(drops)) % 1.0)       # position along the stream (0 seam .. 1 end), flowing
            if on < 0.05 or u > on: o.hide_render = True; continue
            o.hide_render = False; t = u * 1.7
            p = P0 + V(-1.2 * t, dy * 0.25 * t + 0.04 * math.sin(f * 0.9 + k), -1.15 * t * t) + V(0, 0, 0.03 * math.sin(f * 1.3 + k * 0.7))
            r = 0.062 * (1.0 - 0.4 * u) * (0.8 + 0.4 * ((k * 37) % 7) / 7.0)
            o.location = p; o.scale = (r, r, r * 2.1)
log("bubbles + jets")

# ================================================================ DOF focus plan
def dof_at(f):
    hef = he_root(f) + V(0, 0, 1.5); bc = WL.BOARD_C.copy()
    if f <= 100: return hef, 4.0
    if f <= 186: return hef.lerp(bc, smooth(100, 118, f)), 5.6
    return bc.lerp(he_root(min(f, T_DOOR)) + V(0, 0, 1.2), smooth(186, 200, f)), 5.6

# ================================================================ checks
CARDS = []
for t_ in TOONS: CARDS += [t_.o_body, t_.o_head, t_.o_face] + ([t_.o_hat] if t_.o_hat else []) + ([t_.o_tails] if t_.o_tails else [])
from bpy_extras.object_utils import world_to_camera_view as w2c
card_worst = 0.0; pp = (9.0, None); ped_gap = (9.0, None); cam_min = (9.0, None)
for f in range(1, NF + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    pts = {t_.name: t_.root_fn(f) for t_ in TOONS}
    ks = list(pts)
    for i, n1 in enumerate(ks):
        for n2 in ks[i + 1:]:
            if abs(pts[n1].z - pts[n2].z) > 0.8: continue
            g = (V(pts[n1].x, pts[n1].y, 0) - V(pts[n2].x, pts[n2].y, 0)).length - 0.5
            if g < pp[0]: pp = (round(g, 3), (n1, n2, f))
    for n_, p_ in pts.items():
        if p_.z < 0.5:
            g = (V(p_.x, p_.y, 0) - PED).length - WL.PED_R - 0.3 - 0.25
            if g < ped_gap[0]: ped_gap = (round(g, 3), (n_, f))
        l_, _, _ = cam_q(f); g = (l_ - (p_ + V(0, 0, 1.0))).length
        if g < cam_min[0]: cam_min = (round(g, 2), (n_, f))
CHK["person_gap_min"] = pp; CHK["pedestal_gap_min"] = ped_gap; CHK["cam_to_person_min"] = cam_min
rows = []
for f in range(1, NF + 1):
    l_, q, n_ = cam_q(f); hfov = 2 * math.atan(10.125 / n_)
    l2, q2, _ = cam_q(min(NF, f + 1)); l0, q0, _ = cam_q(max(1, f - 1)); span = (min(NF, f + 1) - max(1, f - 1))
    fw2 = q2 @ V(0, 0, -1); fw0 = q0 @ V(0, 0, -1)
    rows.append(dict(f=f, rot=round(math.acos(max(-1, min(1, fw0.dot(fw2)))) / hfov * FPS / span, 3), mps=round((l2 - l0).length * FPS / span, 3)))
CHK["cam_rows"] = [(r["f"], r["rot"], r["mps"]) for r in rows if r["rot"] > 0.5 or r["mps"] > 3]
CHK["camera"] = dict(peak_rot_fws=max(r["rot"] for r in rows), peak_rot_f=max(rows, key=lambda r: r["rot"])["f"], max_mps=max(r["mps"] for r in rows),
                     stopped=[r["f"] for r in rows if r["rot"] < 0.004 and r["mps"] < 0.03])
CHK["toon_screen"] = {}
for f in (1, 22, 54, 80, 98, 122, 182, 204, 216, 228):
    sc.frame_set(f); pose_people(f); bpy.context.view_layer.update()
    for t_ in [he] + [t for t in TRADERS if t.chase]:
        v = w2c(sc, cam, t_.o_head.matrix_world.translation); CHK["toon_screen"]["%s_f%d" % (t_.name, f)] = (round(v.x, 2), round(v.y, 2), round(v.z, 2))
print("CHK fast", CHK["cam_rows"], flush=True)
for k_ in ("person_gap_min", "pedestal_gap_min", "cam_to_person_min", "camera", "light_ok", "he_reaches_door_f", "he_out_f"):
    print("CHK", k_, CHK[k_], flush=True)
print("CHK toon_screen", CHK["toon_screen"], flush=True)
os.makedirs(os.path.join(HERE, "dbg"), exist_ok=True)
json.dump(CHK, open(os.path.join(HERE, "dbg", "wallst_checks_%s.json" % TAG), "w"), indent=1, default=str)
if "--simonly" in a:
    log("SIMONLY done"); sys.exit(0)

# ================================================================ render
FACEPNG = TR.paint_faces(TOONS, list(range(1, NF + 1)))
log("faces painted")
if "--facesonly" in a:
    log("FACESONLY done"); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in FRAMES:
    sc.frame_set(f)
    foc, fst = dof_at(f); l_, q_, n_ = cam_q(f)
    cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.2, (foc - l_).dot(q_ @ V(0, 0, -1)))
    def pose_all(f_, sub):
        pose_people(f_, FACEPNG, sub)
        HE_hide = f_ > T_OUT
        for o in [he.o_body, he.o_head, he.o_face, he.o_hat, he.o_tails] + list(he.limbs.values()) + list(he.hands.values()) + list(he.feet.values()) + [sh_ for _, sh_ in (he._shadow or [])]:
            if o: o.hide_render = HE_hide
        SACK.o.hide_render = HE_hide
        bpy.context.view_layer.update()
        pose_props(f_, sub); pose_jets(f_)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
    log("frame %d" % f)
log("DONE")
