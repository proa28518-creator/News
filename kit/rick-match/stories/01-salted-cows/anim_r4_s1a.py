"""01 salted cows r4 (Rick mix, 2026-11-30): shot 1 + THE STAMPEDE. User: "the acting [of] the first clip is good, but the cows should all start running at him".
From f84 the herd behind the pile gallops at the salt (root motion, r4lib.cow_run), the camera pulls OUT and rises to reveal
them, he hears it, eyes pop, leaps aside; the cows bury their faces in the pile, licking. Was: r3c: shot 1 with the RIGGED characters (rig/toonrig.py) - see anim_s01.py for the barrow/salt/camera notes.
blender -b --factory-startup -P anim_s01_rig.py -- --out DIR [--samples 32] [--pct 50] [--frames 1-120 | 1,40,80] [--fast]
OLD DOC: shot 1 as a moving clip (the user: "he needs to walk in with the huge wheelbarrow and tip it over,
and all of the salt spills into a pile ... it goes out of the wheelbarrow at the same time it's going onto the ground").
blender -b --factory-startup -P anim_s01.py -- --out DIR [--samples 32] [--pct 50] [--frames 1-132 | --frames 1,40,80]
r3f (user: "he should walk in from the side, tip the wheelbarrow over and all of the salt should fall out to the side,
not bury the wheelbarrow, not more salt than was in the wheelbarrow, smooth, logical, entertaining"):
  f  1-40   HE trots in from the side of frame behind a comically over-heaped barrow (the heap wobbles), side-on camera
  f 40-46   sets it down; f 50-56 winds up; f 55-72 heaves it over onto its side - SLAM at f72, bounces
  f 57-104  the salt slides out sideways in one stream; the load shrinks exactly as the pile grows (same volume)
  f 94-120  he turns to us, hands on hips, grinning; the hands in the back crack up
The camera glides from side-on round behind his shoulder (never still, never cut). Herd cows are live rigs.
Flicker lock: fixed seed, no motion blur, no adaptive sampling."""
import bpy, os, sys, json, math, random, time, re
from mathutils import Vector, Quaternion, Matrix
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
from shots import SHOTS
import flatshade
import r4lib as R4

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "clips", "r4", "s1a")))
SPP = int(arg("--samples", "32")); PCT = int(arg("--pct", "50"))
NE = int(arg("--ne", "216"))   # r4 t7 (user 2026-11-30): the shot carries on to 9.0 s - the cowhands laugh from the fence, same set
fr = arg("--frames", "1-%d" % NE)
FRAMES = list(range(int(fr.split("-")[0]), int(fr.split("-")[1]) + 1)) if "-" in fr else [int(t) for t in fr.split(",")]
FPS = 24; NF = 120
def vf(t): return int(round(t * FPS)) + 1
N = 101; sh = SHOTS[N]; t0 = time.time()

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a_, b_, t): return a_ + (b_ - a_) * t

bpy.ops.wm.read_factory_settings(use_empty=True)
import r4lib as _R4c
CACHE = _R4c.set_cache_path(HERE, "s1a_set", N, sh["opt"], sh["cam"])
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED:   # speedup: the built set comes off disk (~10 s instead of minutes)
    bpy.ops.wm.open_mainfile(filepath=CACHE); print("set cache hit", os.path.basename(CACHE), flush=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NE

# ---------------------------------------------------------------- camera: a slow push in for the whole clip
cd, ce = sh["cam"], sh["cam_end"]
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = cd["lens"]; cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
cam.rotation_mode = "QUATERNION"
# provisional camera (the set keeps grass off it); the real tracking move is keyed after the barrow + salt sim
cam.location = Vector(cd["loc"]); cam.rotation_quaternion = (Vector(cd["at"]) - cam.location).to_track_quat("-Z", "Y")
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = cd["f"]; cam.data.dof.aperture_blades = 7
sc.frame_set(1); bpy.context.view_layer.update()

opt = dict(sh["opt"]); opt["cam"] = cam
if CACHED:
    W = dict(gz=S.corral_gz, key=bpy.data.objects.get(sc.get("r4_key", "")))
else:
    W = S.SETS[sh["set"]](**opt); S.one_shadow_check(); _R4c.save_set_cache(CACHE, W["key"])
gz = W["gz"]; key = W["key"]
if "--eevee" in a: _R4c.use_eevee()
print("set built %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- the barrow: path, pitch, wheel spin, tip, bounce
root = bpy.data.objects["barrow"]; pitch = bpy.data.objects["barrow_pitch"]; pivot = bpy.data.objects["barrow_pivot"]
wheel = bpy.data.objects["barrow_wheel"]; tray = bpy.data.objects["barrow_tray"]; load = bpy.data.objects.get("barrow_load")
SC_ = root.scale.x; R_W = 0.24 * SC_
END = Vector(root.location); rz = root.rotation_euler.z; FWD = Vector((math.cos(rz), math.sin(rz), 0)); SIDE = Vector((-math.sin(rz), math.cos(rz), 0))
WALK = 5.6; START = END - FWD * WALK
def walk_s(f):   # distance along the path: a brisk comic trot, easing into the stop at f40
    T0, T1 = 1, 40
    if f >= T1: return WALK
    u = (f - T0) / (T1 - T0)
    return WALK * (u * 1.25 - 0.25 * u ** 4) if u < 1 else WALK   # derivative -> 0 at u=1 (eases in to the stop)
def pitch_at(f):  # handles lifted ~9 deg while pushing (bumping over the ruts), set down f44-50
    return math.radians(3.5 + 1.0 * math.sin(f * 0.9)) * (1 - ease((f - 40) / 6.0))
def roll_at(f):   # heave over: a hard lift, then gravity takes it; SLAMS at f72, bounces
    if f < 55: return 0.0
    if f < 60: return math.radians(25.0) * ease((f - 55) / 5.0)
    if f < 72: t = (f - 60) / 12.0; return math.radians(25.0 + 73.0 * t * t)
    b = [(72, 98.0), (75, 86.0), (78, 97.0), (81, 92.0), (84, 96.0), (NF + 1, 96.0)]
    for (f0, a0), (f1, a1) in zip(b, b[1:]):
        if f < f1: return math.radians(lerp(a0, a1, ease((f - f0) / (f1 - f0))))
    return math.radians(96.0)
for f in range(1, NF + 1):
    s_ = walk_s(f); p = START + FWD * s_; p.z = gz(p.x, p.y); root.location = p; root.keyframe_insert("location", frame=f)
    pitch.rotation_euler.y = pitch_at(f); pitch.keyframe_insert("rotation_euler", index=1, frame=f)
    wheel.rotation_euler.y = s_ / R_W; wheel.keyframe_insert("rotation_euler", index=1, frame=f)
    pivot.rotation_euler.x = roll_at(f); pivot.keyframe_insert("rotation_euler", index=0, frame=f)
print("barrow %.1fs" % (time.time() - t0), flush=True)

# per-frame matrices of the tray (for the pour) and the grips (for HE's hands)
X0, X1, W_ = -0.6, 0.5, 0.62
TRAY = {}; GRIP = {}
for f in range(1, NF + 2):
    sc.frame_set(min(f, NF)); bpy.context.view_layer.update()
    TRAY[f] = tray.matrix_world.copy()
    body = bpy.data.objects["barrow_body"]
    GRIP[f] = body.matrix_world @ Vector((-1.62, 0, 0.7))

# ---------------------------------------------------------------- the salt: one continuous stream, tray -> pile
# grains leave the low rim of the tray as it rolls past ~35 deg, fall ballistically and join the pile; the pile and the
# load are keyframed from the same running mass, so what leaves the barrow is what arrives on the ground.
rng = random.Random(7)
def rate(f):   # emission weight per frame. r3i: the loose heaped top avalanches off first as it tips, then it runs out
    if f < 57 or f > 84: return 0.0   # r4 v4 (director): the stream is done by f84 - only a thin residue stays in the barrow
    if f < 62: return 1.9 * ((f - 57) / 5.0) ** 1.2
    if f < 74: return 1.9
    return 1.9 * (1 - (f - 74) / 10.0) ** 1.3
wts = [rate(f) for f in range(1, NF + 1)]; tot = sum(wts); NG = 110000   # r3c: finer, denser - a pouring curtain, not popcorn
EMC = [0.0]
for w_ in wts: EMC.append(EMC[-1] + w_ / tot)
def tray_at(tf):   # interpolated tray matrix at a fractional frame
    f0 = int(math.floor(tf)); u = tf - f0; m0, m1 = TRAY[max(1, f0)], TRAY[max(1, min(NF + 1, f0 + 1))]
    l0, r0, _ = m0.decompose(); l1, r1, _ = m1.decompose()
    return Matrix.Translation(l0.lerp(l1, u)) @ r0.slerp(r1, u).to_matrix().to_4x4() @ Matrix.Diagonal((SC_, SC_, SC_, 1))
grains = []   # (t_emit, p0, v0, radius, keep_on_pile)
for i, w in enumerate(wts):
    n = int(NG * w / tot) if tot else 0
    for _ in range(n):
        te = i + 1 + rng.random()
        M = tray_at(te); Mn = tray_at(te + 0.25)
        # r3c (user: "dumped over the side... it needs to go down from the top"): the heap's TOP goes first - grains leave
        # from high on the heap at the lip, and the release point sinks to the rim as the load empties
        e_ = EMC[i]; lx = rng.uniform(X0 + 0.06, X1 + 0.02) if rng.random() < 0.8 else rng.uniform(X0 + 0.15, X1 - 0.1)
        up_ = rng.random() ** 1.5; lp = Vector((lx, -(W_ / 2 + 0.1) + 0.26 * up_ + rng.uniform(-0.03, 0.02), 0.3 + 0.34 * (1 - e_) ** 1.3 * (0.35 + 0.65 * up_) + rng.uniform(-0.03, 0.03)))   # spread over the slope, not born on one line
        p0 = M @ lp; pv = (Mn @ lp - p0) * (FPS / 0.25)    # the rim's own velocity as it rolls
        out = (M.to_3x3().normalized() @ Vector((0, -1, -0.35))).normalized()
        v0 = pv * 0.6 + out * rng.uniform(0.45, 0.85) + Vector((rng.gauss(0, 0.045), rng.gauss(0, 0.045), 0))   # one cohesive sheet
        big = rng.random() < 0.004   # the odd clump tumbling out with the rest
        grains.append((te, p0, v0, rng.uniform(0.016, 0.034) if big else rng.uniform(0.0035, 0.009), rng.random() < 0.14))
# land each grain on the ground (the pile is added below; landing height uses the pile's size at that time)
G = 9.81
land = []
for (te, p0, v0, r_, keep) in grains:
    zg = gz(p0.x, p0.y) + 0.02; dz = p0.z - zg   # closed form: p0.z + v0.z t - G t^2 / 2 = ground
    t = (v0.z + math.sqrt(max(0.0, v0.z * v0.z + 2 * G * dz))) / G; p = p0 + v0 * t
    land.append((te + t * FPS, Vector((p.x, p.y, gz(p.x, p.y)))))
BOUNCE = []   # a third of the grains bounce once, skittering outward
for (te, p0, v0, r_, keep), (tl_, q) in zip(grains, land):
    if rng.random() < 0.18:   # a few skitter off the impact (small hops, not fountains)
        a_ = rng.uniform(0, 6.28); vb = Vector((math.cos(a_), math.sin(a_), 0)) * rng.uniform(0.25, 0.9) + Vector((v0.x, v0.y, 0)) * 0.3
        vb.z = rng.uniform(0.3, 0.9); BOUNCE.append((vb, 2 * vb.z / G * FPS))
    else: BOUNCE.append(None)
L = np.array([[q.x, q.y] for (_, q) in land]); PC = Vector((float(np.median(L[:, 0])), float(np.median(L[:, 1])), 0)); PC.z = gz(PC.x, PC.y)
print("salt sim %d grains, pile at %.2f %.2f  %.1fs" % (len(grains), PC.x, PC.y, time.time() - t0), flush=True)
# the pile: built at full size, scaled with the landed mass (cube root); centred where the stream actually lands
# r3f (user: "not more salt than was in the wheelbarrow"): the pile is sized so its volume equals the heaped load's
def _sheet_volume(o, z0=0.0):   # volume under a heightfield sheet mesh (uniform grid), in the object's own units
    zs = np.array([v.co.z for v in o.data.vertices]) - z0; xs = np.array([v.co.x for v in o.data.vertices]); ys = np.array([v.co.y for v in o.data.vertices])
    return float(np.mean(np.clip(zs, 0, None))) * (xs.max() - xs.min()) * (ys.max() - ys.min())
V_LOAD = _sheet_volume(load, 0.03) * SC_ ** 3 if load else 0.4
PILE_HR = 1.15   # r4 v4 (director: "the poured pile is a low mound... must read as the mountain"): steep cartoon cone, SAME volume as the load (user r3f)
_u = S.salt_pile((0, 0, 0), 1.0, PILE_HR, seed=4, name="salt_unit"); K_PILE = _sheet_volume(_u, 0.0); bpy.data.objects.remove(_u, do_unlink=True)
RP = (V_LOAD / K_PILE) ** (1 / 3.0); HP = PILE_HR * RP
print("load volume %.3f m3 -> pile R %.2f H %.2f" % (V_LOAD, RP, HP), flush=True)
pile = S.salt_pile((0, 0, -0.05), RP, HP, seed=4, name="salt_pile_anim"); pile.location = PC; pile.location.z -= 0.03   # skirt edge under the dirt
tl = sorted(t for (t, _) in land)
def landed_frac(f): return float(np.searchsorted(tl, f)) / max(1, len(tl))
def emitted_frac(f): return sum(wts[:max(0, int(f))]) / tot
# r4 v5 (director v4 note 1: "a perfect small cone appears from nothing... the pile jumps ~3x in 2 frames"): the pile's
# linear size follows the landed mass, but it starts at the first grain and may grow at most PS_STEP of its final size
# per frame - it builds every frame from the first landing, never pops. Grains resting on it use the same curve.
PS_STEP = 0.085
PS = [0.0] * (NF + 3)
for f in range(1, NF + 3):
    PS[f] = min(landed_frac(f) ** (1 / 3.0), PS[f - 1] + PS_STEP)
def pile_s(f):
    f = max(0.0, min(float(NF + 2), float(f))); f0 = int(math.floor(f)); f1 = min(NF + 2, f0 + 1)
    return PS[f0] + (PS[f1] - PS[f0]) * (f - f0)
LP = Vector(((X0 + X1) / 2, -W_ * 0.5, 0.05))   # the pouring lip (tray-local): the load slides out over it
for f in range(1, NF + 1):
    s_ = max(1e-3, pile_s(f)); pile.scale = (s_, s_, s_)
    pile.hide_render = s_ < 0.02; pile.keyframe_insert("scale", frame=f); pile.keyframe_insert("hide_render", frame=f)
    if load:
        e = emitted_frac(f); wob = (1 - ease((f - 40) / 12.0)) * math.sin(f * 0.85)   # the overloaded heap jiggles as he trots
        # r4 v5 (director note 1: "no solid block after f63... slides as one mass, its front edge breaking into the stream"):
        # the whole heap shrinks TOWARD THE LIP (its back edge recedes to the rim, it sinks), so it reads as sliding out
        # and feeding the stream; a thin residue stays along the rim, never a hide pop
        sx = max(0.55, (1 - e) ** 0.35) * (1 + 0.02 * wob); sy = max(0.1, (1 - e) ** 1.1); sz = max(0.12, (1 - e) ** 0.8) * (1 + 0.05 * wob)
        load.scale = (sx, sy, sz)
        load.location = Vector((LP.x * (1 - sx), LP.y * (1 - sy) + 0.02 * wob, LP.z * (1 - sz)))
        load.hide_render = False; load.keyframe_insert("scale", frame=f); load.keyframe_insert("location", frame=f); load.keyframe_insert("hide_render", frame=f)
for o in (pile, load):
    if o and o.animation_data:
        for fc in o.animation_data.action.fcurves if hasattr(o.animation_data.action, "fcurves") else []:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"

def pile_h(x, y, f):
    s_ = pile_s(f)
    if s_ < 1e-3: return 0.0
    d = math.hypot(x - PC.x, y - PC.y) / (RP * s_)
    return HP * s_ * max(0.0, 1 - d) ** 1.15 if d < 1 else 0.0

GA = dict(te=np.array([g[0] for g in grains]), p0=np.array([g[1][:] for g in grains]), v0=np.array([g[2][:] for g in grains]),
          r=np.array([g[3] for g in grains]), keep=np.array([g[4] for g in grains]), tl=np.array([l[0] for l in land]), q=np.array([l[1][:] for l in land]),
          bo=np.array([b is not None for b in BOUNCE]), vb=np.array([b[0][:] if b else (0, 0, 0) for b in BOUNCE]), dur=np.array([b[1] if b else 0.0 for b in BOUNCE]))
GZ0 = PC.z
def pile_h_np(x, y, f):
    s_ = pile_s(f)
    if s_ < 1e-3: return np.zeros_like(x)
    d = np.hypot(x - PC.x, y - PC.y) / (RP * s_)
    return HP * s_ * np.clip(1 - d, 0, None) ** 1.15
def grain_cloud(f):
    """vectorised: centres + radii of the grains visible at frame f (in the air, mid-bounce, or resting on the pile skin)"""
    g = GA; started = f >= g["te"]
    bnc = started & g["bo"] & (g["tl"] <= f) & (f < g["tl"] + g["dur"])
    air = started & ~bnc & (f < g["tl"])
    rest = started & ~bnc & ~air & g["keep"]
    out_c, out_r = [], []
    if air.any():
        t = ((f - g["te"][air]) / FPS)[:, None]; p = g["p0"][air] + g["v0"][air] * t; p[:, 2] -= 0.5 * G * t[:, 0] ** 2
        p[:, 2] = np.maximum(p[:, 2], GZ0 + g["r"][air]); out_c.append(p); out_r.append(g["r"][air])
    if bnc.any():
        t = ((f - g["tl"][bnc]) / FPS)[:, None]; q = g["q"][bnc]; p = q + g["vb"][bnc] * t
        p[:, 2] = q[:, 2] + pile_h_np(q[:, 0], q[:, 1], f) + g["vb"][bnc][:, 2] * t[:, 0] - 0.5 * G * t[:, 0] ** 2
        p[:, 2] = np.maximum(p[:, 2], GZ0 + g["r"][bnc]); out_c.append(p); out_r.append(g["r"][bnc])
    if rest.any():
        q = g["q"][rest].copy(); k = np.clip((f - g["tl"][rest]) / 6.0, 0, 1); k = k * k * (3 - 2 * k)
        d = q[:, :2] - np.array([PC.x, PC.y]); n = np.linalg.norm(d, axis=1, keepdims=True); d = np.where(n > 1e-4, d / np.maximum(n, 1e-4), np.array([1.0, 0.0]))
        q[:, :2] += d * (0.18 * k)[:, None]; q[:, 2] = GZ0 + pile_h_np(q[:, 0], q[:, 1], f) + g["r"][rest] * 0.6
        out_c.append(q); out_r.append(g["r"][rest])
    if not out_c: return [], []
    return np.concatenate(out_c), np.concatenate(out_r)
def grain_cloud_py(f):
    """centres + radii of every grain visible at frame f: in the air, plus the ones that stay on the pile's skin"""
    cs, rs = [], []
    for (te, p0, v0, r_, keep), (tl_, q), bo in zip(grains, land, BOUNCE):
        if f < te: continue
        if bo and tl_ <= f < tl_ + bo[1]:   # mid-bounce
            vb, dur = bo; t = (f - tl_) / FPS; p = q + vb * t; p.z = q.z + pile_h(q.x, q.y, f) + vb.z * t - 0.5 * G * t * t
            cs.append((p.x, p.y, max(p.z, gz(p.x, p.y) + r_))); rs.append(r_); continue
        if f < tl_:
            t = (f - te) / FPS; p = p0 + v0 * t; p.z -= 0.5 * G * t * t
            cs.append((p.x, p.y, max(p.z, gz(p.x, p.y) + r_))); rs.append(r_)
        elif keep:   # rolls a little way down the pile's flank, then rests on its surface
            k = min(1.0, (f - tl_) / 6.0); d = (Vector((q.x, q.y, 0)) - Vector((PC.x, PC.y, 0)))
            d = d.normalized() if d.length > 1e-4 else Vector((1, 0, 0))
            p = Vector((q.x, q.y, 0)) + d * 0.18 * ease(k)
            cs.append((p.x, p.y, gz(p.x, p.y) + pile_h(p.x, p.y, f) + r_ * 0.6)); rs.append(r_)
    return cs, rs

# ---------------------------------------------------------------- camera: tracks HE, 3/4 in front of the barrow, eye level
HE_BACK = 0.7    # HE stands this far behind the grips (barrow-forward axis)   # r3d v4: was 0.3 - leaning in put his shoulder past the grips and the arm folded back across his coat
HEP = {f: (lambda g: Vector((g.x, g.y, 0)) - FWD * HE_BACK)(GRIP[min(f, 50)]) for f in range(1, NE + 2)}
# r3c: one continuous orbit - front-left of the barrow while he pushes it in, swinging round behind his left shoulder
# for the dump so HE stays in front and the salt mountain erupts beside him (never hidden behind the pile)
# r3f: side-on while he trots in (he crosses the frame), then round behind his left shoulder for the dump:
# HE on one side, the barrow in the middle, the salt spilling out to the other side
DV_W = (FWD * 0.45 - SIDE * 0.89).normalized(); DV_P = (-FWD * 0.55 - SIDE * 0.83).normalized()
A_W, A_P = math.atan2(DV_W.y, DV_W.x), math.atan2(DV_P.y, DV_P.x)
if A_P - A_W > math.pi: A_P -= 2 * math.pi
if A_W - A_P > math.pi: A_P += 2 * math.pi
def cam_at(f):
    hp = HEP[f]; rp_ = START + FWD * walk_s(f)
    mid = hp * 0.62 + (Vector((rp_.x, rp_.y, 0)) + FWD * 0.9) * 0.38   # r3c: weighted to HE so he is big in frame, not at the edge
    stop = HEP[NF] * 0.62 + (Vector((END.x, END.y, 0)) + FWD * 0.9) * 0.38
    walk_t = stop.lerp(mid, 0.55) + Vector((0, 0, 1.85))   # r3g: camera at his face height, less empty dirt                     # the frame waits ahead of him: he trots IN from the side
    pour_t = HEP[NF] * 0.49 + Vector((END.x, END.y, 0)) * 0.2 + Vector((PC.x, PC.y, 0)) * 0.31 + Vector((0, 0, 1.6))   # r3d v5: weighted to HE - he had drifted half out at the left edge
    tgt = walk_t.lerp(pour_t, ease((f - 34) / 40.0))
    a_ = lerp(A_W, A_P, ease((f - 38) / 44.0)); DV = Vector((math.cos(a_), math.sin(a_), 0))
    dist = lerp(4.4, 6.4, ease((f - 34) / 50.0)) + 1.5 * ease((f - 80) / 32.0)   # r4: PULL OUT to reveal the stampede (he stays in frame)   # r3c: closer - the farmer was small at the left edge   # r3h: pulls back so HE + barrow + whole pile fit, then a gentle push   # r3g: tighter on HE; a slow push in on the payoff
    tgt = tgt + Vector((0, 0, 0.25 * ease((f - 84) / 30.0)))   # r4 t4: tilt up off the empty dirt
    tgt = tgt.lerp(HEP[min(f, NF)] + Vector((0, 0, 1.3)), 0.4 * ease((f - 98) / 16.0))   # r4 t3: he stays in frame through the leap
    loc = tgt + DV * dist + Vector((0, 0, 0.35 + 0.35 * ease((f - 84) / 30.0))); at = tgt.copy()
    if f >= 72:   # the slam shakes the camera (damped)
        k = math.exp(-(f - 72) / 4.0); loc += Vector((0, 0, 0.05 * k * math.sin((f - 72) * 2.4))) + SIDE * (0.03 * k * math.sin((f - 72) * 1.9))
    return loc, at
HERD_C = Vector((PC.x, PC.y, 0)) + (Vector((PC.x, PC.y, 0)) - Vector((HEP[NF].x, HEP[NF].y, 0))).normalized() * 4.0 + Vector((0, 0, 1.0))
CAM_LOCS = [cam_at(f)[0] for f in range(1, NF + 1, 6)]
# ---- r4 t7: the fence the cowhands lean on (south rail, outside the pen) and the camera on from f120
for _o in [o for o in bpy.data.objects if o.name.startswith("dead_tree_trunk")]:   # r4 v3: the whole asset (root empty + its meshes) - the big dark log behind the fence hands
    for _c in [_o] + list(_o.children_recursive): _c.hide_render = True; _c.hide_viewport = True
_fp = S.corral_pts(); _south = sorted(_fp, key=lambda q: q[1])[:6]
def fence_y(x):   # the south fence line at x (between its two nearest posts)
    a_, b_ = sorted(sorted(_south, key=lambda q: abs(q[0] - x))[:2], key=lambda q: q[0])
    u = (x - a_[0]) / max(1e-4, b_[0] - a_[0]); return a_[1] + (b_[1] - a_[1]) * u
HX = {"hand1": -2.3, "hand2": -1.35, "hand3": -0.4}   # r4 v4 director: back to v2 spacing, three whole faces   # r4 v3 director: tighter, all three in the B frame
HAND_AT = {n: Vector((x, fence_y(x) - 0.28, 0)) for n, x in HX.items()}       # just outside the rails
RUNG = 0.45                                                                    # standing on the bottom rail
HC = HAND_AT["hand2"]; hz_ = gz(HC.x, HC.y) + RUNG
H2F = Vector((HC.x, HC.y, hz_ + 1.55)); HEF = Vector((HEP[NF].x, HEP[NF].y, 1.75))
# r4 v3 - DIRECTOR (DIRECTION_S1A_V3.md): spline A = the approved trot-in (cam_at f1-33) then the tip / "six hundred cows" dolly-back /
# truck right with the salt to the hero cow; ONE hard cut on the action at f89|90 (tongue hits the salt + "His cowhands laughed");
# spline B = the cowhands, the jab, then one unbroken race back to HIM for "And he did". Velocity is continuous inside each spline.
CSW = 33   # r4 v3b (user 2026-12-01: "there should be no hard cut, I want it to pan over like it did"): ONE continuous camera, f1-216
def _V(*v): return Vector(v)
_vA = ((cam_at(CSW + 1)[0] - cam_at(CSW - 1)[0]) / 2.0, (cam_at(CSW + 1)[1] - cam_at(CSW - 1)[1]) / 2.0)
CAMA = R4.FlowCam([   # r4 v5b: director's v4 notes 4/6/7/8 + own v5 check (hand1's leaning head, pile hidden behind him at the end); keys in dbg/camkeys_v5b.py
    (CSW, cam_at(CSW)[0], cam_at(CSW)[1], 28.0),
    (45, _V(0.6800, -0.3300, 2.1600), _V(-0.1500, 4.0000, 1.5000), 27.0),
    (60, _V(0.8800, -1.3000, 2.1600), _V(-0.1000, 3.9500, 1.4500), 25.0),
    (72, _V(0.9500, -1.7200, 2.1000), _V(0.4500, 3.3000, 1.2000), 24.5),
    (81, _V(0.7000, -1.9500, 2.0400), _V(2.0000, 2.1000, 0.9500), 23.8),
    (87, _V(0.2000, -1.9000, 2.0200), _V(2.3940, 1.6810, 0.8500), 23.0),
    (96, _V(-2.2000, -1.5000, 2.0000), _V(1.6000, 0.9000, 1.0000), 21.5),
    (104, _V(-4.9000, -1.2000, 1.9000), _V(-0.1000, -1.7000, 1.4000), 21.5),
    (110, _V(-6.0000, -1.1500, 1.8600), _V(-0.6000, -2.7000, 1.5500), 23.0),
    (118, _V(-5.8000, -1.0500, 1.8700), _V(-1.0500, -3.1500, 1.7000), 25.0),
    (126, _V(-5.0000, -0.9000, 1.9000), _V(-1.2500, -3.3500, 1.8000), 27.0),
    (136, _V(-4.0000, -0.7000, 1.9500), _V(-1.5000, -3.4300, 1.8500), 25.5),
    (150, _V(-3.6000, -0.7200, 1.9600), _V(-1.6500, -3.4000, 1.9000), 25.5),
    (164, _V(-3.3500, -0.7400, 1.9700), _V(-1.7200, -3.4000, 1.9000), 25.5),
    (171, _V(-3.3700, -0.6000, 1.9800), _V(-1.7200, -3.3800, 1.9000), 25.3),
    (181, _V(-3.5000, 0.6000, 2.0200), _V(-1.6000, -2.5500, 1.7500), 25.0),
    (191, _V(-3.4500, 2.9000, 2.0700), _V(-1.3500, -0.9500, 1.6000), 25.0),
    (200, _V(-2.9500, 5.2000, 2.1000), _V(-0.9500, 0.9000, 1.5000), 25.0),
    (208, _V(-2.1000, 6.9000, 2.1200), _V(-0.5000, 2.6000, 1.4600), 25.8),
    (216, _V(-1.5000, 7.6000, 2.1200), _V(-0.3500, 3.2000, 1.4600), 26.5)], v0=_vA)   # slow push on the grin, no stop
c120, a120 = cam_at(CSW)
def cam_full(f):
    if f <= CSW: l_, a_ = cam_at(f); return l_, a_, 28.0
    if True:
        l_, a_, n_ = CAMA.at(f)
        if f >= 72:   # the slam still shakes the camera (damped)
            k = math.exp(-(f - 72) / 4.0); l_ = l_ + Vector((0, 0, 0.05 * k * math.sin((f - 72) * 2.4))) + SIDE * (0.03 * k * math.sin((f - 72) * 1.9))
        return l_, a_, n_
cam.data.lens = 28.0; cam.data.dof.aperture_fstop = 2.8
for f in range(1, NE + 1):
    loc, at, ln = cam_full(f); cam.location = loc; cam.rotation_quaternion = (at - loc).to_track_quat("-Z", "Y"); cam.data.lens = ln
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)

# ---------------------------------------------------------------- herd: live rigs playing their actions (no frozen cows)
TC_KEEP = {"Walk": "Idle_2", "Gallop": "Idle"}   # walk cycles in place would moonwalk: they graze and look up instead
herd = [] if "--fast" in a else [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
def near_path(x, y, pile=True):
    p = Vector((x, y, 0)); a_, b_ = Vector((START.x, START.y, 0)), Vector((END.x, END.y, 0)); ab = b_ - a_
    t = max(0.0, min(1.0, (p - a_).dot(ab) / ab.length_squared))
    if any((Vector((cl.x, cl.y, 0)) - p).length < 4.5 for cl in CAM_LOCS): return True
    return (a_ + ab * t - p).length < 2.4 or (pile and any((p - c).length < r + 5.6 for c, r in PILES))   # r4 v2: the rim stays clear for the lickers
# ---- r4 v2 (user 2026-11-30: "have a couple cows lick the one pile and then ... other piles where cows are licking salt,
# put like a wheel barrow full of salt in the background"): more salt piles out in the pen, placed where the camera sees them
import r4crowd as RC
from bpy_extras.object_utils import world_to_camera_view as _w2c
PC2 = Vector((PC.x, PC.y, 0))
_pd0 = RC.prop_discs(PC2, 22.0)
def _seen(p, z=0.6, frames=range(CSW, NE + 1, 6)):
    n = 0
    for f in frames:
        sc.frame_set(f); v = _w2c(sc, cam, Vector((p.x, p.y, gz(p.x, p.y) + z)))
        if v.z > 3.0 and 0.12 < v.x < 0.88 and 0.08 < v.y < 0.75: n += 1
    return n
_PEN0 = [Vector((x_, y_, 0)) for x_, y_ in S.corral_pts()]
def _in_pen0(c, m):   # r4 v4 (director: a lone salt cone stood outside the south fence): inside the corral ring, m from every rail
    ins = False; n_ = len(_PEN0)
    for i in range(n_):
        a_, b_ = _PEN0[i], _PEN0[(i + 1) % n_]
        if (a_.y > c.y) != (b_.y > c.y) and c.x < (b_.x - a_.x) * (c.y - a_.y) / (b_.y - a_.y) + a_.x: ins = not ins
        ab = b_ - a_; t_ = max(0.0, min(1.0, (c - a_).dot(ab) / max(1e-9, ab.length_squared)))
        if (a_ + ab * t_ - c).length < m: return False
    return ins
def _clear(p, r):
    if any((Vector((q[0], q[1], 0)) - p).length < r + rq for q, rq, *_ in _pd0): return False
    if any((Vector((c.x, c.y, 0)) - p).length < r + 1.0 for c in [cam_full(f)[0] for f in range(1, NE + 1, 3)]): return False
    if (p - Vector((HEP[NF].x, HEP[NF].y, 0))).length < r + 1.5 or any((p - h).length < r + 1.0 for h in HAND_AT.values()): return False
    return _in_pen0(p, r * 0.5 + 0.6)      # inside the pen
XR, XH = 0.95, 0.58
PILES = [(PC2, RP)]
_cands = []
for i in range(-18, 19):
    for j in range(-18, 19):
        q = PC2 + Vector((i * 0.8, j * 0.8, 0)); d = (q - PC2).length
        if d < 6.0 or d > 15.0 or not _clear(q, XR + 2.9): continue
        n = _seen(q)
        if n >= 6: _cands.append((n, -d, q))
_cands.sort(key=lambda t: (-t[0], -t[1]))
for n, _, q in _cands:
    if len(PILES) >= 1 + int(arg("--xpiles", "3")): break
    if all((q - c).length > 6.0 for c, _ in PILES): PILES.append((q, XR))
for k_, (c, r) in enumerate(PILES[1:]):
    xp = S.salt_pile((0, 0, -0.05), r, XH * (r / XR), seed=20 + k_, name="salt_pile_anim_x%d" % k_); xp.location = (c.x, c.y, gz(c.x, c.y))
    if pile.data.materials and not xp.data.materials: xp.data.materials.append(pile.data.materials[0])
print("salt piles", [(round(c.x, 1), round(c.y, 1), r) for c, r in PILES], "cands", len(_cands), flush=True)
# r4 v3 director: the spare barrow heaped with salt at (-1.1, 9.5), handles toward the A camera (pays off in the night section);
# the empty salt wagon parked outside the fence behind the cowhands ("a whole wagon"), where the giant log was
SPARE = S.wheelbarrow(Vector((-1.1, 9.5, gz(-1.1, 9.5))), rot_z=math.radians(90.0), roll=0.0, load=1.0, name="spare_barrow")
_wx = -1.2; _wy = fence_y(_wx) - 4.2
WAGON_E = S.wagon(Vector((_wx, _wy, gz(_wx, _wy))), rot_z=math.radians(8.0), tip=0.0, load=0.0, name="salt_wagon_empty")
print("spare barrow + empty wagon placed", flush=True)
hr = random.Random(11); live = 0
CAMF = (cam_at(100)[1] - cam_at(100)[0]); CAMF.z = 0; CAMF.normalize()
HANDS = list(HAND_AT.values())   # r4 t7: the cowhands are outside the fence now
PC2 = Vector((PC.x, PC.y, 0)); runners = []
RUN = set(); PILE_OF = {}; POOL = []   # r4 v3: lickers are placed per pile (below); the herd keeps its spots
import r4crowd as RC
def heading(arm):   # the cow's real facing from its bones (head minus rump)
    bpy.context.view_layer.update(); hd = arm.matrix_world @ arm.pose.bones["Head"].tail; tl = arm.matrix_world @ arm.pose.bones["Tail1"].head
    return math.atan2(hd.y - tl.y, hd.x - tl.x)
RUNS, STAND = [], []
for e in herd:
    x, y, z = e.location; yaw = e.rotation_euler.z; s_ = e.scale.x
    parts = e.instance_collection.name.split("_"); seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    run = id(e) in RUN
    bpy.data.objects.remove(e, do_unlink=True)
    if near_path(x, y) and not run:
        if any((Vector((x, y, 0)) - c).length < r + 5.6 for c, r in PILES): POOL.append((seed, s_))
        continue
    act = TC_KEEP.get(act, act)
    if run:
        arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action="Idle", frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_, tongue=1.0, lick=True)
        RUNS.append((arm, Vector((x, y, 0)), seed)); PILE_OF[arm.name] = PILE_OF[id(e)]; live += 1
        continue
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=act, frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        off = hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0])); st.repeat = 12; st.frame_start = 1 - off
    STAND.append(arm); live += 1
# ---- r4 t6: the stampede as a crowd - nothing passes through anything (user 2026-11-30)
HE2 = Vector((HEP[NF].x, HEP[NF].y, 0))
# (r4 v3 director: the stump/barrels cluster stays where it was - only the hero cow uses the main pile, at its south-east toe)
sc.frame_set(NF); bpy.context.view_layer.update()
# r4 v4 (director: the mountain needs lickers on the faces the camera sees): the set dressing hugging the pile - stump
# cluster, barrels, crate, bucket - boxed in every face but the tray's; it goes, so cows can reach the salt all round
_cleared = []
for _o in bpy.data.objects:
    if _o.type == "MESH" and _o.name.lower().startswith(("tree_stump", "wooden_barrels", "wooden_crate", "wooden_bucket")):
        _W = [_o.matrix_world @ Vector(b_) for b_ in _o.bound_box]; _m = sum(_W, Vector()) / 8
        if (Vector((_m.x, _m.y, 0)) - PC2).length < 3.6: _o.hide_render = True; _o.hide_viewport = True; _cleared.append(_o.name)
print("cleared round the pile:", _cleared, flush=True)
_pd = RC.prop_discs(PC2, 18.0)
_close = set(d[-1] for d in _pd if (Vector((d[0][0], d[0][1], 0)) - PC2).length < 4.5 or d[-1].startswith("barrow"))
statics = [d for d in _pd if d[-1] not in _close] + [(PC2, RP * 0.85, "salt_pile")]
for _nm in sorted(_close):   # r4 v2: props round the pile use their real vertex shape, not their bbox (the barrow's bbox ate the rim)
    statics += [(q, r, _nm) for q, r in RC.mesh_discs([bpy.data.objects[_nm]], gz=gz)]
print("close props on vertex discs:", sorted(_close), flush=True)
for arm in STAND:
    hy = heading(arm); tp_ = R4.top_of(arm).location
    statics += [(q, r, arm.name) for q, r in RC.wdiscs(Vector((tp_.x, tp_.y, 0)), hy, RC.cow_footprint(arm, hy))]
import collections as _co
_st = _co.Counter(n.split(".")[0].rstrip("0123456789_") for *_, n in statics)
print("crowd statics %d discs: %s" % (len(statics), _st.most_common(40)), flush=True)
CAMXY = {f: cam_full(f)[0] for f in range(1, NE + 1)}
def movers(f):
    c_ = CAMXY[min(NE, max(1, int(round(f))))]; camd = [(Vector((c_.x, c_.y, 0)), 0.9)] if c_.z < 3.2 else []   # cows keep clear of the lens
    return camd + [(Vector((HEP[min(max(1, int(round(f))), NF)].x, HEP[min(max(1, int(round(f))), NF)].y, 0)), 0.28)]   # r4 v5: was 0.55 - the mob cow may touch his coat (his card is ~0.3 m half-wide) + [(h, 0.45) for h in HANDS]
CR = RC.Crowd(statics, movers)
GV, _cyc = R4.cow_speed(STAND[0], "Gallop"); GV = max(0.02, GV)
def blocked(q):   # r4 t5: nothing may stop in the camera->HIM / camera->pile corridors
    for subj in (HE2, PC2):
        for ff in (104, 112, 120, 204, 210, NE):
            c_ = cam_full(ff)[0]; c2 = Vector((c_.x, c_.y, 0)); sv = subj - c2; t_ = (q - c2).dot(sv) / sv.length_squared
            if 0.0 < t_ < 1.08 and (c2 + sv * min(t_, 1.0) - q).length < (1.7 if subj is HE2 else 0.9): return True
    for ff in range(CSW, NE + 1, 4):   # never where the camera will be
        c_ = cam_full(ff)[0]
        if (Vector((c_.x, c_.y, 0)) - q).length < 2.0: return True
    return False
taken = []
# r4 v2 (user 2026-11-30: "I wanted them all to just come lick the salt not just run around randomly"): every runner goes
# straight to its own spot on the rim of the salt pile, nose in, and licks. Nobody charges him, nobody parks in the open.
# Spots: angular slots round the pile, each cow takes the free slot nearest its own bearing (no crossing paths).
# A cow that can't get a rim slot doesn't run at all - it stays where it is (a static the others go round).
RIMK = 0.72                          # each muzzle stops on its pile's lower slope (0.72 R from the centre)
RIM = RP * RIMK
CR.S[:] = [(q, (RIM - 0.05) if r == RP * 0.85 else r) for q, r in CR.S]   # the main salt disc shrinks to the rim: noses reach the salt
for c, r in PILES[1:]: CR.S.append((c, r * RIMK - 0.05))                   # the extra piles likewise
SALT_S = [(q, r) for q, r in CR.S]
def slot_free(q, face, disc):
    for c, r in RC.wdiscs(q, face, disc):
        for o, ro in SALT_S:
            if (c - o).length < r + ro + 0.12: return False
        for tp, ty, td in taken:
            for o, ro in RC.wdiscs(tp, ty, td):
                if (c - o).length < r + ro + 0.12: return False
    return True
home = []; WHY = _co.Counter(); PER = _co.Counter()
# r4 v3 (user 2026-11-30: "a couple cows lick the one pile ... other piles where cows are licking salt"): each pile's lickers
# stand just outside its cleared ring, facing in; on the slam they trot straight in and lick. No crossing, no wandering.
hr2 = random.Random(5); POOL = POOL or [(s_, 1.0) for s_ in range(40)]
WANT = [4] + [int(arg("--pile_lickers", "4"))] * (len(PILES) - 1)   # r4 v4: hero + 3 that come in from the west during the laugh
CAMALL = [Vector((cam_full(f)[0].x, cam_full(f)[0].y, 0)) for f in range(40, NE + 1, 2) if cam_full(f)[0].z < 3.2]
def _cam_ok(q, face, disc, m=1.3): return all((c - cp).length > r + m for c, r in RC.wdiscs(q, face, disc) for cp in CAMALL)
CAMF_ = {f: cam_full(f)[0] for f in range(1, NE + 1)}
_PEN = [Vector((x_, y_, 0)) for x_, y_ in S.corral_pts()]
def _in_pen(c, m):   # inside the corral fence ring, at least m from every rail
    ins = False; n_ = len(_PEN)
    for i in range(n_):
        a_, b_ = _PEN[i], _PEN[(i + 1) % n_]
        if (a_.y > c.y) != (b_.y > c.y) and c.x < (b_.x - a_.x) * (c.y - a_.y) / (b_.y - a_.y) + a_.x: ins = not ins
        ab = b_ - a_; t_ = max(0.0, min(1.0, (c - a_).dot(ab) / max(1e-9, ab.length_squared)))
        if (a_ + ab * t_ - c).length < m: return False
    return ins
def _key_pos(p0, tg, f0, f):
    dur = max(14.0, (tg - p0).length / (GV * 0.75)); u = min(1.0, max(0.0, (f - f0) / dur)); u = u * u * (3 - 2 * u); return p0.lerp(tg, u)
def _path_ok(p0, tg, face, disc, f0, m=1.05, wait_m=2.6):   # r4 v3: the cow vs the camera WHERE THE CAMERA IS at each frame (+ him), + props along the way
    for f in range(1, NE + 1):
        c3 = CAMF_[f]; q = _key_pos(p0, tg, f0, f); W_ = RC.wdiscs(q, face, disc)
        if c3.z <= 3.2 and any((c - Vector((c3.x, c3.y, 0))).length < r + m for c, r in W_): return False
        h_ = HEP[min(f, NF)]; hm_ = wait_m if f < f0 else 0.75     # a cow standing waiting must not be glued to him (director note)
        if any((c - Vector((h_.x, h_.y, 0))).length < r + hm_ for c, r in W_): return False
        if f in (1, int(f0), NE) and not all(_in_pen(c, r + 0.35) for c, r in W_): return False
        if any(c.y - fence_y(c.x) < r + 0.35 for c, r in W_): return False                       # stays inside the pen, off the south rails
        if any((c - h).length < r + 0.7 for c, r in W_ for h in HANDS): return False
    L = (tg - p0).length; n = max(1, int(L / 0.4))
    for i in range(n + 1):
        q = p0.lerp(tg, i / n)
        for c, r in RC.wdiscs(q, face, disc):
            for o, ro in SALT_S:
                if (c - o).length < r + ro + 0.1: return False
    return True
ACC = []   # accepted lickers: (pos_fn(f) -> (pos, yaw), discs) - every new one is checked against them frame by frame
def _kfn(p0, tg, face, f0): return (lambda f, p0=p0, tg=tg, face=face, f0=f0: (_key_pos(p0, tg, f0, f), face))
def _tracks_ok(p0, tg, face, disc, f0, m=0.1):
    me_ = _kfn(p0, tg, face, f0)
    for f in range(1, NE + 1, 2):
        q, fy = me_(f); mine = RC.wdiscs(q, fy, disc)
        for fn_, bd in ACC:
            qb, by = fn_(f)
            if (qb - q).length > 6.0: continue
            for c, r in mine:
                for o, ro in RC.wdiscs(qb, by, bd):
                    if (c - o).length < r + ro + m: return False
    return True
def _start_ok(q, face, disc, m=1.3, cam=True, corridor=True):
    if cam and not _cam_ok(q, face, disc, m): return False
    for c, r in RC.wdiscs(q, face, disc):
        for o, ro in SALT_S:
            if (c - o).length < r + ro + 0.15: return False
        for tp, ty, td in taken + starts:
            for o, ro in RC.wdiscs(tp, ty, td):
                if (c - o).length < r + ro + 0.15: return False
    return not (corridor and blocked(q))
starts = []; pi_ = 0
_USED = set()
def _useed(s0):
    while s0 in _USED or bpy.data.objects.get("cow%d_tongue" % s0): s0 += 7919
    _USED.add(s0); return s0
for k_, (pc_, pr_) in enumerate(PILES):
    rim_ = pr_ * RIMK; got = 0
    if k_ == 0:   # r4 v3 DIRECTOR: the hero cow - off-screen right at f33, trots in past the barrow's wheel end, eats the SE toe of the pile
        seed, s_ = POOL[pi_ % len(POOL)]; pi_ += 1
        sd_ = _useed(seed + 1000)
        arm = TC.make_cow(seed=sd_, at=(pc_.x + 40, pc_.y + 40, 0), yaw=0.0, action="Idle", frame=7, skinny=1.0, scale=TC.COW_SCALE * s_, tongue=1.0, lick=True)
        h0 = heading(arm); disc = RC.cow_footprint(arm, h0); nose = max(o + r for o, r in disc)
        HY = math.radians(160.0); HD = Vector((math.cos(HY), math.sin(HY), 0)); MUZ = PC2 + Vector((-0.03, -1.0, 0)).normalized() * (RP * RIMK + 0.15)   # r4 v4: ON the salt's south face (the tipped tray covers the east side)
        root_f = MUZ - HD * nose; dl = root_f - Vector((2.98, 1.0, 0))
        WP = [(33, Vector((6.7, 2.9, 0)) + dl), (52, Vector((5.95, 2.3, 0)) + dl), (63, Vector((4.35, 1.35, 0)) + dl), (74, Vector((3.4, 1.08, 0)) + dl), (80, root_f)]
        HP_ = R4.FlowCam([(f_, p_, p_ + HD, 1.0) for f_, p_ in WP])
        def hero_at(f, HP_=HP_, WP=WP):
            if f <= WP[0][0]: p_ = WP[0][1].copy()
            elif f >= WP[-1][0]: p_ = WP[-1][1].copy()
            else: p_ = HP_.at(f)[0]
            p_.z = 0.0
            if f >= WP[-1][0]: return p_, HY
            a_, b_ = HP_.at(max(WP[0][0], f - 0.5))[0], HP_.at(min(WP[-1][0], f + 0.5))[0]; tv = Vector((b_.x - a_.x, b_.y - a_.y, 0))
            yv = math.atan2(tv.y, tv.x) if tv.length > 1e-4 else HY
            k_b = max(0.0, min(1.0, (f - 72) / 8.0)); k_b = k_b * k_b * (3 - 2 * k_b)    # the last steps swing the head onto the salt
            dy = (HY - yv + math.pi) % (2 * math.pi) - math.pi
            return p_, yv + dy * k_b
        p33, y33 = hero_at(1)
        top = R4.top_of(arm); top.location = Vector((p33.x, p33.y, gz(p33.x, p33.y))); top.rotation_euler.z += y33 - h0; bpy.context.view_layer.update()
        taken.append((root_f, HY, disc)); PER[k_] += 1; got += 1
        RUNS.append((arm, p33, sd_)); PILE_OF[arm.name] = k_; ACC.append((hero_at, disc))
        g_ = CR.add(arm, p33, y33, root_f, HY, 33, GV * 1.2, GV, waypoints=[], discs=disc, retarget=False)
        g_["hero"] = hero_at
        print("HERO cow: root path", [(f_, round(p_.x, 2), round(p_.y, 2)) for f_, p_ in WP], "nose %.2f" % nose, flush=True)
        # r4 v4: no `continue` - the main pile also gets the cows that come in from the west (general loop below)
    base = math.atan2((CAMXY[NE] - pc_).y, (CAMXY[NE] - pc_).x)
    for tries in range(WANT[k_] * 3):
        if got >= WANT[k_]: break
        seed, s_ = POOL[pi_ % len(POOL)]; pi_ += 1
        sd_ = _useed(seed + 1000 * (tries + 1))
        arm = TC.make_cow(seed=sd_, at=(pc_.x + 40, pc_.y + 40, 0), yaw=0.0, action="Idle", frame=int(hr2.uniform(1, 30)), skinny=1.0, scale=TC.COW_SCALE * s_, tongue=1.0, lick=True)
        h0 = heading(arm); disc = RC.cow_footprint(arm, h0); nose = max(o + r for o, r in disc); tgt = None
        for kk in range(0, 72):   # round the pile from the side facing the camera (lickers show in profile, not rumps)
            a_ = base + math.radians(5.0 * ((kk + 1) // 2) * (1 if kk % 2 else -1)) + math.radians(55 if k_ else 0)
            out = Vector((math.cos(a_), math.sin(a_), 0)); q = pc_ + out * (rim_ + nose + 0.1); face = math.atan2(-out.y, -out.x)
            st_ = q + out * (hr2.uniform(1.6, 2.3) if k_ == 0 else hr2.uniform(2.0, 2.8))   # main pile: the tray covers N/E/W - they come in from the SW during the laugh
            if (k_ and blocked(q)) or (q - HE2).length < 1.6: WHY["blocked"] += 1; continue   # r4 v4: the main pile's lickers may stand in the view - they ARE the shot
            fs0 = (98 + int(hr2.uniform(0, 14))) if k_ == 0 else (74 + int(hr2.uniform(0, 10)) + int(hr2.uniform(4, 16)))
            if not slot_free(q, face, disc): WHY["occupied"] += 1; continue
            if not _start_ok(st_, face, disc, cam=False, corridor=bool(k_)): WHY["start%d" % min(k_, 1)] += 1; continue
            if not _path_ok(st_, q, face, disc, fs0, wait_m=(1.4 if k_ == 0 else 2.6)): WHY["path%d" % min(k_, 1)] += 1; continue
            if not _tracks_ok(st_, q, face, disc, fs0): WHY["tracks%d" % min(k_, 1)] += 1; continue
            tgt = q; break
        if tgt is None:
            for o in [arm] + list(arm.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
            continue
        top = R4.top_of(arm); top.location = Vector((st_.x, st_.y, gz(st_.x, st_.y))); top.rotation_euler.z += face - h0
        bpy.context.view_layer.update()
        taken.append((tgt, face, disc)); starts.append((st_, face, disc)); PER[k_] += 1; got += 1
        RUNS.append((arm, st_, sd_)); PILE_OF[arm.name] = k_
        fs = fs0; ACC.append((_kfn(st_, tgt, face, fs0), disc))   # heads snap up on the slam, then they go
        sim_t = pc_ + out * ((tgt - pc_).length - 0.35)   # aims a touch inside: the salt disc stops the nose ON the salt
        CR.add(arm, st_, face, tgt, face, fs, GV * 1.2, GV, waypoints=[], discs=disc, retarget=False, accel=4, decel=6)   # keyed straight in: stops exactly on its slot
# r4 v4 (director note 7; plan row 3.7-9.0 "back to him, mobbed and licked"): two cows trot up to HIM for "And he did" -
# one licking his sleeve, one nosing his coat. Keyed straight in like the lickers, checked against the camera every frame.
def _mob_ok(p0, tg, face, disc, f0):
    for f in range(1, NE + 1):
        c3 = CAMF_[f]; q = _key_pos(p0, tg, f0, f); W_ = RC.wdiscs(q, face, disc)
        if any((c - Vector((c3.x, c3.y, 0))).length < r + 1.05 for c, r in W_): return False
        if any(c.y - fence_y(c.x) < r + 0.35 for c, r in W_) or not all(_in_pen(c, r + 0.3) for c, r in W_): return False
        h_ = HEP[min(f, NF)]
        if any((c - Vector((h_.x, h_.y, 0))).length < r + 0.28 for c, r in W_): return False   # r4 v5: the nose disc meets his coat (card ~0.3 m half-wide), never into him
    for i in range(11):
        for c, r in RC.wdiscs(p0.lerp(tg, i / 10.0), face, disc):
            if any((c - o).length < r + ro + 0.1 for o, ro in SALT_S): return False
    return True
MOBN = 0
for ang_d in [-90.0 + 15.0 * ((i_ + 1) // 2) * (1 if i_ % 2 else -1) for i_ in range(13)]:   # r4 v5b: from BEHIND him (south) - from the east it stood in front of the pile in the end frame
    if MOBN >= 2: break
    seed, s_ = POOL[pi_ % len(POOL)]; pi_ += 1; sd_ = _useed(seed + 9000)
    arm = TC.make_cow(seed=sd_, at=(HE2.x + 40, HE2.y + 40, 0), yaw=0.0, action="Idle", frame=int(hr2.uniform(1, 30)), skinny=1.0, scale=TC.COW_SCALE * s_, tongue=1.0, lick=True)
    h0 = heading(arm); disc = RC.cow_footprint(arm, h0); nose = max(o + r for o, r in disc)
    out = Vector((math.cos(math.radians(ang_d)), math.sin(math.radians(ang_d)), 0)); face = math.atan2(-out.y, -out.x)
    q = HE2 + out * (nose + 0.3); st_ = q + out * hr2.uniform(2.4, 3.4); fs0 = 166 + int(hr2.uniform(0, 8))   # r4 v5 (director note 3): nose tip AT his coat (0.44 m from his middle; his card is ~0.3 m half-wide)
    why_ = "slot" if not slot_free(q, face, disc) else "tracks" if not _tracks_ok(st_, q, face, disc, fs0) else "mob" if not _mob_ok(st_, q, face, disc, fs0) else ""
    WHY["mob_" + (why_ or "ok")] += 1
    if why_:
        for o in [arm] + list(arm.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
        continue
    top = R4.top_of(arm); top.location = Vector((st_.x, st_.y, gz(st_.x, st_.y))); top.rotation_euler.z += face - h0; bpy.context.view_layer.update()
    taken.append((q, face, disc)); starts.append((st_, face, disc)); RUNS.append((arm, st_, sd_)); PILE_OF[arm.name] = -1
    ACC.append((_kfn(st_, q, face, fs0), disc))
    CR.add(arm, st_, face, q, face, fs0, GV * 1.2, GV, waypoints=[], discs=disc, retarget=False, accel=4, decel=6)
    MOBN += 1
print("mob cows at him: %d" % MOBN, dict(WHY), flush=True)
for arm, pv, hy, disc in home:                       # no rim slot: stays put, grazing; the runners go round it
    CR.S += [(q, r) for q, r in RC.wdiscs(pv, hy, disc)]
print("rim reject", dict(WHY), "lickers per pile", dict(PER), flush=True)
print("not arrived", [(PILE_OF[g["arm"].name], round(g["p"].x, 1), round(g["p"].y, 1), round((g["p"] - g["tgt"]).length, 1)) for g in CR.A if not g["arrived"]] if False else "", flush=True)
print("lick ring: %d cows at the salt, %d stay put (no rim room)" % (len(taken), len(home)), flush=True)
# r4 v3: the lickers trot straight in (2-3 m, radial) - keyed, eased, legs from distance; then every frame is gap-checked
for g in CR.A:
    if "hero" in g:
        g["track"] = [(f, g["hero"](f)[0], g["hero"](f)[1]) for f in range(1, NE + 1)]; g["arrived"] = 80; g["p"] = g["tgt"].copy(); continue
    p0 = g["p"].copy(); tg = g["tgt"]; L = (tg - p0).length; dur = max(14.0, L / (GV * 0.75)); f0 = g["fs"]
    g["track"] = []
    for f in range(1, NE + 1):
        u = min(1.0, max(0.0, (f - f0) / dur)); u = u * u * (3 - 2 * u)
        g["track"].append((f, p0.lerp(tg, u), g["face"]))
    g["arrived"] = f0 + dur * 0.9; g["p"] = tg.copy()
worst = (9.0, None, 0)
for f in range(1, NE + 1):
    for g in CR.A: g["p"] = g["track"][f - 1][1].copy(); g["yaw"] = g["track"][f - 1][2]
    gg, who = CR.min_gap(f)
    if gg < worst[0]: worst = (gg, who, f)
    if gg < 0 and who and who[1] == "static/person":
        g_ = CR.A[who[0]]
        for c, r in RC.wdiscs(g_["p"], g_["yaw"], g_["discs"]):
            for q, rq in CR._near(g_, f):
                if (c - q).length - r - rq < 0: print("OVERLAP f%d cow%d pile%d disc r%.2f vs (%.2f,%.2f) r%.2f d%.3f" % (f, who[0], PILE_OF[g_["arm"].name], r, q.x - PC2.x, q.y - PC2.y, rq, (c - q).length - r - rq), flush=True)
print("crowd min gap %.3f m (who %s, frame %d)" % worst, flush=True)
import json as _js
_js.dump(dict(pc=[PC2.x, PC2.y], rp=RP, rim=RIM, he=[HE2.x, HE2.y], hands=[[h.x, h.y] for h in HANDS],
    piles=[[c.x, c.y, r] for c, r in PILES], spare=([SPARE[0].location.x, SPARE[0].location.y] if SPARE else None),
    statics=[[q[0], q[1], r, (n_[0] if n_ else "?")] for q, r, *n_ in statics if (Vector((q[0], q[1], 0)) - PC2).length < 18],
    cam=[[cam_full(f)[0].x, cam_full(f)[0].y] for f in range(1, NE + 1, 4)],
    cam_full=[[f] + list(cam_full(f)[0]) + list(cam_full(f)[1]) + [cam_full(f)[2]] for f in range(1, NE + 1, 2)],
    he_path=[[f, HEP[min(f, NF)].x, HEP[min(f, NF)].y] for f in range(1, NE + 1, 4)], barrow_end=[END.x, END.y],
    fence_south=[[x_, fence_y(x_)] for x_ in range(-14, 15, 2)], hand_face_z=H2F.z, he_face=[HEF.x, HEF.y, HEF.z],
    lickers=[[g["track"][0][1].x, g["track"][0][1].y, g["tgt"].x, g["tgt"].y, g["face"], g["fs"], PILE_OF[g["arm"].name]] for g in CR.A],
    slots=[[t.x, t.y, fy, [list(d) for d in dd]] for t, fy, dd in taken],
    cows=[[pv.x, pv.y, heading(arm), [list(d) for d in RC.cow_footprint(arm, heading(arm))]] for arm, pv, sd in RUNS]),
    open(os.path.join(HERE, "dbg", "rim_map.json"), "w"))
CR.bake(gz, act="Gallop", end_act="Idle_Headlow", base_act="Idle", NF=NE)
for ag_ in CR.A:   # r4 v5 (director note 3): the mob cow keeps its head UP at his coat - no head-low end action
    if PILE_OF.get(ag_["arm"].name) == -1 and ag_["arm"].animation_data:
        for tr_ in ag_["arm"].animation_data.nla_tracks:
            for st_ in [x for x in tr_.strips if x.name == "end"]: tr_.strips.remove(st_)
# r4 v5 (director v4 note 3: "tongues out when not licking - a walker, the hero head-up behind the pile, the mob cow licking
# air beside his hip"): every tongue is hidden unless a stroke is keyed, and a stroke is keyed only while that cow's mouth is
# measured (per frame, after the bake) ON its salt pile's surface or AT the farmer's coat.
_TP = []
for ag_ in CR.A:
    arm = ag_["arm"]; seed = next(sd for am, _, sd in RUNS if am is arm)
    _TP.append((ag_, arm, seed, R4.tongue_rig2(arm, seed)))
_MZ = {id(tp): {} for _, _, _, tp in _TP if tp}
_tl0 = time.time()
for f in range(1, NE + 1):
    sc.frame_set(f)
    for ag_, arm, seed, tp in _TP:
        if tp: _MZ[id(tp)][f] = tp.matrix_world.translation.copy()
print("mouth positions sampled %.1fs" % (time.time() - _tl0), flush=True)
def _contact_fn(ag_, tp):
    k = PILE_OF.get(ag_["arm"].name, None); mz = _MZ[id(tp)]
    def c(f):
        p = mz.get(int(min(max(f, 1), NE)))
        if p is None or k is None: return False
        hz_ = p.z - gz(p.x, p.y)
        if k == -1:   # the mob cow: its mouth at his coat (hip to chest height), not in the air beside him
            h_ = HEP[min(int(f), NF)]; return math.hypot(p.x - h_.x, p.y - h_.y) < 0.6 and 0.55 < hz_ < 1.6
        c_, r_ = PILES[k]; d_ = math.hypot(p.x - c_.x, p.y - c_.y)
        if k == 0: surf = pile_h(p.x, p.y, f); rr_ = RP * max(1e-3, pile_s(f))
        else: rr_ = r_; surf = XH * (r_ / XR) * max(0.0, 1 - d_ / r_) ** 1.15
        return d_ < rr_ * 1.15 and hz_ < surf + 0.55   # calibrated on the director-approved hero lick (f83-91: mouth 0.45 m up at the rim); a raised head (>0.6) never licks
    return c
_nl = {}
for ag_, arm, seed, tp in _TP:
    f_arr = ag_["arrived"] or NF + 10
    if tp and f_arr + 3 < NE:
        cf_ = _contact_fn(ag_, tp); R4.lick(tp, int(f_arr + 3), NE + 6, period=int(hr.uniform(10, 14)), reach=1.6, tg=bpy.data.objects.get("cow%d_tongue" % seed), seed=seed, contact=cf_)
        _nl[seed] = sum(1 for f in range(int(f_arr + 3), NE) if cf_(f))
    runners.append((arm, ag_["tgt"], f_arr))
print("lick contact frames per cow", _nl, flush=True)
for ag_, arm, seed, tp in _TP[:4] + [t for t in _TP if PILE_OF.get(t[0]["arm"].name) == -1]:
    if not tp: continue
    k = PILE_OF.get(ag_["arm"].name); fa = int(ag_["arrived"] or 0)
    for ff in (fa + 5, fa + 15, 200):
        ff = min(NE, max(1, ff)); p = _MZ[id(tp)][ff]; c_ = PILES[k][0] if k is not None and k >= 0 else HEP[NF]
        print("MZDBG cow%d pile%s f%d mouth (%.2f %.2f %.2f) gz %.2f  d %.2f  tgt (%.2f %.2f) root (%.2f %.2f)" % (seed, k, ff, p.x, p.y, p.z, gz(p.x, p.y), math.hypot(p.x - c_.x, p.y - c_.y), c_.x, c_.y, ag_["track"][ff - 1][1].x, ag_["track"][ff - 1][1].y), flush=True)
_hid = 0
for _o in list(bpy.data.objects):   # any tongue (and its ink, open mouth) with no keyed strokes stays in the mouth
    if re.match(r"cow\d+_(tongue|tongue_ink|mouth)$", _o.name):
        ad_ = _o.animation_data
        if not (ad_ and ad_.action and any(fc_.data_path == "hide_render" for fc_ in getattr(ad_.action, "fcurves", []))) and not (_o.parent and _o.parent.name.endswith("_tongue") and _o.parent.animation_data):
            _o.hide_render = True; _hid += 1
print("idle tongues hidden: %d" % _hid, flush=True)
_cmin = min(min((Vector((cam_full(ff)[0].x, cam_full(ff)[0].y, 0)) - q).length - r for g in CR.A for (ff_, p_, y_) in [g["track"][ff - 1]] for q, r in RC.wdiscs(p_, y_, g["discs"])) for ff in range(1, NE + 1, 3))
print("camera clearance to cows %.2f m" % _cmin, flush=True)
_ztop = {}
for _o in bpy.data.objects:
    if _o.type == "MESH": _ztop[_o.name] = max((_o.matrix_world @ Vector(b_)).z for b_ in _o.bound_box)
_sm = (9.0, None, 0)
for ff in range(1, NE + 1, 2):
    c_ = cam_full(ff)[0]
    for q, r, *nm in statics:
        top_ = _ztop.get(nm[0], 1.8) if nm else 1.8          # standing cows (armature names): ~1.8 m tall with head
        if c_.z > top_ + 0.25: continue                     # the lens passes OVER it: no contact
        g_ = (Vector((c_.x, c_.y, 0)) - q).length - r
        if g_ < _sm[0]: _sm = (g_, nm[0] if nm else "?", ff)
print("camera clearance to props/standing cows (3D) %.2f m  (%s, frame %d)" % _sm, flush=True)
print("arrive dist", [round((g["p"] - g["tgt"]).length, 2) for g in CR.A], flush=True)
print("not arrived (pile, x, y, dist, start)", [(PILE_OF[g["arm"].name], round(g["p"].x, 1), round(g["p"].y, 1), round((g["p"] - g["tgt"]).length, 1), round(g["track"][0][1].x, 1), round(g["track"][0][1].y, 1)) for g in CR.A if not g["arrived"]], flush=True)
print("runners %d, arrivals %s" % (len(runners), [round(r[2]) for r in runners]), flush=True)
if "--simonly" in a:
    _c = cam_at(120); print("POS HE", tuple(round(v, 2) for v in HEP[NF]), "END", tuple(round(v, 2) for v in END), "PC", tuple(round(v, 2) for v in PC), "RP", round(RP, 2), flush=True)
    print("POS cam120", tuple(round(v, 2) for v in _c[0]), "at", tuple(round(v, 2) for v in _c[1]), "CAMF", tuple(round(v, 2) for v in CAMF), flush=True)
    print("POS cows", [(round(g["p"].x, 1), round(g["p"].y, 1)) for g in CR.A], flush=True)
    print("POS stand", [(round(R4.top_of(m).location.x, 1), round(R4.top_of(m).location.y, 1)) for m in STAND], flush=True)
    print("POS fence", [(round(x, 2), round(y, 2)) for (x, y) in S.corral_pts()[:3] + S.corral_pts()[-3:]], flush=True)
    print("SIMONLY done", flush=True); sys.exit(0)
for col in [c for c in bpy.data.collections if c.name.startswith("cowv_")]:
    for o in list(col.objects): bpy.data.objects.remove(o, do_unlink=True)
print("herd live %d %.1fs" % (live, time.time() - t0), flush=True)

# ---------------------------------------------------------------- the people: rigged (rig/toonrig.py), every move hand-keyed
# r3c (user 2026-11-29: "he's just like a doll that you're moving around... his hands need to actually grab the wheelbarrow,
# he needs to actually be walking... nothing should be jumping... everything needs a unique animation"). One rig per person,
# outfit hung on its bones, hands IK-locked to the real grips, feet planted on the real ground, faces melting between keys.
sys.path.insert(0, os.path.join(HERE, "rig"))
import toonrig as TR
FR = list(range(1, NE + 1))
SD = SIDE   # world: SIDE = his left (the far grip, +Y); -SIDE = toward the lens early on / the pile side
body_o = bpy.data.objects["barrow_body"]
def grip_w(f, sy, along=0.0):   # a world point on a grip (sy +1 far/+Y, -1 near/-Y); along: + toward the tray
    sc.frame_set(int(f)); bpy.context.view_layer.update()
    return body_o.matrix_world @ Vector((-1.58 + along, sy * 0.37, 0.69))
GRIPS = {f: {s: grip_w(f, s) for s in (-1, 1)} for f in FR}
GRIP2 = {f: grip_w(f, 1, 0.16) for f in FR}   # a second hold on the far handle, nearer the tray (both hands on it to heave)
sc.frame_set(1)
def gz3(p): return Vector((p.x, p.y, gz(p.x, p.y)))

# ---- HE: root follows the barrow (behind the grips), feet stepping on the real ground
HEh = 2.45
def he_root(f): return gz3(HEP[min(int(f), NE)])
he = TR.Toon("he", "he", HEh, key, cam, seed=3, root=he_root)
# footwork: (side, lift, land, world target, arc m). A quick comic scurry while pushing (a step every 5 frames), then the stance
STEPS = {"L": [], "R": []}
def foot_at(f, side_sign): return gz3(HEP[min(int(f), NE)] + FWD * 0.22 + SD * (0.1 * side_sign))
fc = 1; side = "L"
while fc <= 38:
    nxt = fc + 5
    STEPS[side].append((fc - 4, fc + 1, None, foot_at(fc + 1 + 2, 1 if side == "L" else -1), 0.13))
    side = "R" if side == "L" else "L"; fc = nxt
P50 = HEP[50]
STEPS["L"].append((40, 44, None, gz3(P50 + SD * 0.14 - FWD * 0.05), 0.08))            # settles as the barrow goes down
STEPS["R"].append((42, 46, None, gz3(P50 - SD * 0.1 + FWD * 0.12), 0.08))
STEPS["R"].append((50, 54, None, gz3(P50 - SD * 0.02 + FWD * 0.38), 0.14))            # wide power stance for the heave
STEPS["L"].append((64, 69, None, gz3(P50 + SD * 0.2 - FWD * 0.28), 0.16))            # it goes over: he staggers back a step
for s_, dz in (("L", 0.0), ("R", 0.0)):                                                 # SLAM: both feet leave the ground
    last = STEPS[s_][-1][3]; STEPS[s_].append((72, 78, None, last, 0.22))
STEPS["R"].append((95, 100, None, gz3(P50 - SD * 0.12 + FWD * 0.15), 0.1))            # squares up to the lens, proud
STEPS["L"].append((97, 102, None, gz3(P50 + SD * 0.18 - FWD * 0.12), 0.1))
# r4 v5 (director v4 note 2: "still in the stork pose - right foot hooked behind the left knee for 21 frames"): the feet were
# planted for the f95 camera; seen from the end camera one of them sits ~0.3 m deeper, so it projects up to knee height.
# On "And he did" he re-plants both boots side by side ACROSS the end camera's view (same depth as his root), L screen-left.
_ce, _ae, _ = cam_full(204); _fw = Vector((_ae.x - _ce.x, _ae.y - _ce.y, 0)).normalized(); _rt = Vector((_fw.y, -_fw.x, 0))
_HR = Vector((HEP[NF].x, HEP[NF].y, 0))
STEPS["L"].append((194, 199, None, gz3(_HR - _rt * 0.15), 0.07))
STEPS["R"].append((198, 203, None, gz3(_HR + _rt * 0.13), 0.07))
def plant_fn(side):
    ev = STEPS[side]; start = foot_at(1, 1 if side == "L" else -1) - FWD * 0.35
    def fn(f):
        cur = start
        for (fl, fd, _, tgt, arc) in ev:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
he.plant["L"] = plant_fn("L"); he.plant["R"] = plant_fn("R")
he.grab["R"] = lambda f: GRIPS[int(f)][-1] if f < 50 else GRIP2[int(f)]   # near hand: near grip while pushing, then the far handle too
he.grab["L"] = lambda f: GRIPS[int(f)][1]
K = he.key
# whole-clip stance
K(1, pL=1, pR=1, dir=1, turn=0.75, fR=1, fL=0, eL=1, eR=1, gL=1, gR=1)
# PUSH (f1-38): leaning hard into it, gritted-teeth grin, the trot bounces him
for f in FR:
    if f <= 40:
        ph = (f - 1) / 5.0
        K(f, hop=0.1 * (1 - abs(math.cos(math.pi * ph))) * (1 - ease((f - 34) / 6.0)),
          squash=1.0 + 0.045 * math.cos(2 * math.pi * ph) * (1 - ease((f - 34) / 6.0)))
K(1, lean=17, tilt=-4, brow=-0.12, brow_lift=0.0, eo=0.9, ew=0.35, mo_open=0.1, mo_smile=0.55, mo_wide=1.25, mo_teeth=1.0, mo_asym=0.0, red=0.12, hat_lift=0.0)
K(9, lean=20, tilt=3); K(14, lean=16, tilt=-3)
# the rut (f18-26): the barrow lurches, he stumbles - eyes pop, an "oop!", hat jumps
K(17, lean=18, eo=0.9, ew=0.35, mo_open=0.1, mo_smile=0.55, mo_wide=1.25, brow=-0.12, hat_lift=0.0)
K(19, lean=27, eo=1.0, ew=1.0, mo_open=0.42, mo_smile=-0.1, mo_wide=0.55, mo_teeth=0.0, brow=0.14, brow_lift=0.06, hat_lift=0.22, dx=0.12)
K(22, lean=24, eo=1.0, ew=0.9, mo_open=0.35, mo_wide=0.6, brow=0.1, hat_lift=0.05, dx=0.06)
K(26, lean=18, eo=0.85, ew=0.35, mo_open=0.12, mo_smile=0.6, mo_wide=1.25, mo_teeth=1.0, brow=-0.14, brow_lift=0.0, hat_lift=0.0, dx=0.0, sweat=0)
K(33, lean=19, tilt=4, red=0.22)
# SET DOWN (f38-48): rides the handles down, a big relieved PHEW
K(38, lean=18, tilt=0, squash=1.0)
K(44, lean=30, squash=0.9, hop=-0.12, eo=0.0, arc=0.7, mo_open=0.32, mo_smile=0.25, mo_wide=0.8, mo_teeth=0.0, brow=0.08, red=0.1)
K(48, lean=8, squash=1.04, hop=0.0, eo=0.0, arc=0.5, mo_open=0.18, mo_smile=0.4, tilt=-8)
# lets go; wipes his brow with the near hand and flicks the sweat away
K(46, gR=1.0, gL=1.0); K(50, gR=0.0, gL=0.15)
K(47, aRx=1.6, aRy=3.2); K(49, fR=1); K(51, aRx=1.45, aRy=5.3, fR=0); K(53, aRx=1.2, aRy=5.45); K(57, fR=0); K(58, fR=1)   # r3d v3: the wiping arm goes BEHIND his head, only the hand shows at his temple, never across his face; K(56, aRx=2.4, aRy=5.9)
K(48, aLx=-0.6, aLy=1.9)
# WIND-UP (f52-58): both hands to the far handle, sinks low, squints, goes red
K(54, gL=1.0); K(56, gR=0.0, aRx=1.8, aRy=4.0); K(59, gR=1.0)
K(52, sweat=0, squash=1.02, lean=10, eo=0.6, arc=0.0, ew=0.0, mo_open=0.06, mo_smile=0.2, mo_teeth=0.6, brow=-0.1, red=0.15, tilt=-4)
K(58, squash=0.86, hop=-0.22, lean=4, eo=0.25, arc=0.2, mo_open=0.1, mo_smile=0.5, mo_wide=1.3, mo_teeth=1.0, brow=-0.2, red=0.42, vein=1, tilt=-10)
# HEAVE (f58-66): explodes up and back, a full-throated yell, eyes screwed shut
K(62, squash=1.12, hop=0.12, lean=-14, eo=0.0, arc=0.7, mo_open=0.85, mo_smile=-0.15, mo_wide=1.05, mo_teeth=0.0, brow=-0.2, red=0.48, tilt=10, hat_lift=0.0)
K(65, squash=1.08, lean=-18, tilt=14)
# it goes past his reach: hands release, arms fling up, he staggers
K(64, gL=1.0, gR=1.0); K(68, gL=0.0, gR=0.0)
K(66, aLx=-1.6, aLy=6.4, aRx=2.8, aRy=6.5); K(70, aLx=-1.7, aLy=5.3, aRx=2.6, aRy=5.4)
K(68, squash=0.96, lean=-10, eo=1.0, ew=0.8, arc=0.0, mo_open=0.5, mo_smile=0.0, mo_wide=0.6, brow=0.12, brow_lift=0.05, red=0.25, vein=0, tilt=4)
# SLAM (f72): jumps out of his skin - hat pops off his head and lands back, eyes like saucers
K(71, squash=1.0, hop=0.0, hat_lift=0.0, eo=1.0, ew=0.8)
K(74, squash=1.14, hop=0.62, hat_lift=0.55, hat_tilt=-12, eo=1.0, ew=1.0, mo_open=0.7, mo_wide=0.5, mo_smile=-0.1, brow=0.2, brow_lift=0.12, aLx=-2.3, aLy=6.7, aRx=2.9, aRy=6.8, tilt=-6)
K(78, squash=0.88, hop=-0.08, hat_lift=0.12, hat_tilt=6)
K(81, squash=1.0, hop=0.0, hat_lift=0.0, hat_tilt=0.0)
# WATCH (f80-94): leans toward the river of salt, rubs his hands together, a sly grin spreading, brows waggling
K(80, lean=-2, eo=0.9, ew=0.6, mo_open=0.35, mo_wide=0.55, mo_smile=0.0, brow=0.1, brow_lift=0.06, look=0.0, aLx=1.0, aLy=3.4, aRx=1.25, aRy=3.4, fL=0, fR=1)   # r3d v3: hands out in front of him, never across his chest
K(86, lean=12, eo=0.55, ew=0.0, look=0.8, mo_open=0.12, mo_smile=0.7, mo_wide=1.1, mo_teeth=0.8, mo_asym=0.5, brow=-0.06, brow_lift=0.1, tilt=6)
K(88, brow_lift=0.0); K(90, brow_lift=0.1); K(92, brow_lift=0.0, lean=14)
for f in range(80, 95, 3):   # rubbing his hands: they slide past each other, quick and greedy
    k_ = (f - 80) // 3; K(f + 1, aLx=1.0 + (0.2 if k_ % 2 else -0.05), aRx=1.25 + (-0.2 if k_ % 2 else 0.05))
# PROUD (f95-120): squares up to us, hands on hips, chest out, big laughing grin, chuckle bounce
K(95, turn=0.75, lean=10, look=0.8)
K(101, turn=0.0, lean=-6, squash=1.06, look=0.0, aLx=-0.95, aLy=2.55, aRx=1.15, aRy=2.55, eL=1, eR=1, fL=0, fR=0, tilt=-6,
  eo=0.0, arc=0.9, ew=0.0, mo_open=0.45, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, mo_asym=0.0, brow=0.04, brow_lift=0.0, red=0.08, sweat=0)
K(103, hop=0.07, tilt=-9, squash=1.08); K(105, hop=0.0, tilt=-4, squash=1.03)
# r4 v3 DIRECTOR (DIRECTION_S1A_V3.md): no stampede - hands on hips watching his cow eat, rocking on his heels (off screen
# f90-190 but alive); f160-175 a glance over his shoulder at the yelling; then on "And he did": eyes on the cowhands, head
# snaps to the lens (overshoot), one brow pops on "did", the sly one-sided grin, a "yep" nod, weight onto the right leg,
# thumbs in his belt and a slow rock back on his heels. Something moves every frame.
HIPS = dict(aLx=-0.95, aLy=2.55, aRx=1.15, aRy=2.55, eL=1, eR=1, fL=0, fR=0)
K(107, dx=0.0, hop=0.0, squash=1.0, tilt=-4, turn=0.3, look=0.85, eo=0.6, arc=0.2, ew=0.0, mo_open=0.08, mo_smile=0.75, mo_wide=1.1, mo_teeth=0.7, mo_asym=0.5,
  brow=-0.06, brow_lift=0.0, hat_lift=0.0, hat_tilt=0.0, red=0.0, vein=0, **HIPS)
for i_, f in enumerate(range(110, 192, 12)):   # rocking heel-toe, pleased with himself
    K(f, lean=-4 if i_ % 2 == 0 else 3, hop=0.03 if i_ % 2 == 0 else 0.0, squash=1.02 if i_ % 2 == 0 else 0.99, tilt=-6 if i_ % 2 == 0 else -2)
K(160, look=-0.9, tilt=8, turn=0.45, mo_smile=0.55, brow=0.06); K(166, look=-1.0, tilt=10, hdx=-0.05)   # glance over his shoulder at the yelling
K(175, look=0.6, tilt=-3, turn=0.3, hdx=0.0, mo_smile=0.7, brow=-0.04)
K(192, look=0.9, tilt=-2, turn=0.25, eo=0.6, arc=0.0, mo_smile=0.6, mo_asym=0.4)                          # eyes on the cowhands (screen right)
K(197, look=0.7, hdx=0.03)
K(199, look=-0.12, hdx=-0.06, tilt=-9, turn=0.0)                                                        # head to the lens - 1-frame overshoot
K(200, look=0.0, hdx=0.02, tilt=-7, brow=0.18, brow_lift=0.34)                                         # "did": one brow up
K(201, hdx=0.0, eo=0.5, mo_smile=0.8, mo_asym=0.75, mo_open=0.04, mo_teeth=0.9, mo_wide=1.2)
K(204, eo=0.42, arc=0.15, mo_smile=0.95, mo_asym=0.9, brow_lift=0.16)                                  # the sly grin spreads, eyes narrow
K(194, kL=0.3, kR=0.6); K(198, dx=0.0, lean=0, hop=0.0); K(201, dx=0.05, lean=-3, hop=0.03, squash=1.02); K(204, dx=0.06, lean=-2, hop=0.0, kL=0.25, kR=0.25, squash=1.0)   # weight shifts onto the right leg, both feet planted by f204 (r4 v4: no stork pose)
K(205, hdy=0.0); K(208, hdy=-0.12, tilt=-13); K(211, hdy=0.03, tilt=-7); K(213, hdy=0.0, tilt=-9)       # "yep" nod
K(207, **HIPS); K(211, aLx=-0.45, aLy=2.25, aRx=0.6, aRy=2.25, eL=1, eR=1)                              # thumbs hooked in his belt
K(212, lean=-5, hop=0.02, squash=1.02); K(216, lean=-2, hop=0.0, squash=1.0, tilt=-10, mo_smile=1.0)      # slow rock back on his heels
# ---- r4 t7 (user 2026-11-30): three cowhands on the bottom rail of the south fence, OUTSIDE the pen, leaning over the
# top rail laughing at him. Never the same beat; hand2 yells "Salt? You'll drive 'em crazy!" (5.40-7.55 s).
def vf(t): return int(round(t * FPS)) + 1
def hand_root(n): P_ = HAND_AT[n]; return (lambda f, P_=P_: Vector((P_.x, P_.y, gz(P_.x, P_.y) + RUNG)))
h1 = TR.Toon("hand1", "hand1", 1.85, key, cam, seed=11, root=hand_root("hand1"))
# r4 v5 (director v4 note 5: "on 'Salt!' he stands upright... the jab swings sideways"): on a card, a lean AT the lens is the
# body moving toward it - his root slides up to 0.2 m over the rail toward the camera (still 0.08 m outside the rail line),
# ~5% bigger on screen, on "Salt!" and again on the jab; his boots stay planted on the bottom rail.
H2W = [(1, 0.0), (127, 0.0), (132, 1.0), (141, 0.85), (147, 0.25), (152, 0.55), (162, 0.5), (166, 1.0), (172, 1.0), (178, 0.2), (184, 0.0), (NE + 2, 0.0)]
def _h2w(f):
    for (fa, wa), (fb, wb) in zip(H2W, H2W[1:]):
        if f <= fb: u = (f - fa) / max(1e-6, fb - fa); u = u * u * (3 - 2 * u); return wa + (wb - wa) * u
    return 0.0
def _h2_root(f, base=hand_root("hand2")):
    p_ = base(f); c_ = cam_full(max(1, min(NE, int(round(f)))))[0]; d_ = Vector((c_.x - p_.x, c_.y - p_.y, 0)).normalized()
    return p_ + d_ * (0.2 * _h2w(f))
h2 = TR.Toon("hand2", "hand2", 1.85, key, cam, seed=23, root=_h2_root)
h3 = TR.Toon("hand3", "hand3", 1.82, key, cam, seed=31, root=hand_root("hand3"))
RAIL = dict(aLx=0.75, aLy=2.45, aRx=-0.45, aRy=2.4, fL=1, fR=1)                 # forearms crossed on the top rail
for _h, _n in ((h1, "hand1"), (h2, "hand2"), (h3, "hand3")):   # r4 v3 (director): boots really ON the bottom rail (0.45 m), at the rail line
    _x = HAND_AT[_n].x
    _h.plant["L"] = (lambda f, x_=_x - 0.14: Vector((x_, fence_y(x_) - 0.02, gz(x_, fence_y(x_)) + 0.45 + 0.06)))
    _h.plant["R"] = (lambda f, x_=_x + 0.14: Vector((x_, fence_y(x_) - 0.02, gz(x_, fence_y(x_)) + 0.45 + 0.06)))
    _h.key(1, pL=1.0, pR=1.0)
def howl(t_, f0, f1, per, lean0, side=1, slap=False):
    """rolling laughter over the rail: shoulders heave, head back and forward, never in step with anyone else"""
    for i_, f in enumerate(range(f0, f1 + per, per)):
        up = i_ % 2 == 0
        kk = dict(lean=lean0 + (10 if up else -4), tilt=side * (12 if up else -5), hop=0.05 if up else 0.0, squash=1.06 if up else 0.95,
                  mo_open=0.78 if up else 0.42)
        if slap: kk.update(aRx=0.95, aRy=3.0 if up else 2.35, fR=0)          # palm comes up and slaps the rail
        t_.key(min(f, f1), **kk)
LAUGH = dict(eo=0.0, arc=1.0, ew=0.0, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.05)
# r4 v3 DIRECTOR (DIRECTION_S1A_V3.md): boots planted on the bottom rail, nobody's arms on anybody. Shot B opens on the cut (f90)
# at peak laugh. hand1 = frame right, hand3 = frame left, hand2 (plaid) the yeller - only his mouth follows the VO.
def shake(t_, f0, f1, per, amp, **base):   # shoulders shaking with laughter (~5/s), never in step with the others
    for i_, f in enumerate(range(f0, f1 + 1, per)):
        up = i_ % 2 == 0; t_.key(f, hop=(amp if up else 0.0), squash=(1.0 + amp * 0.8 if up else 1.0 - amp * 0.4), mo_open=(0.8 if up else 0.45), **base)
# ---- hand1 (frame right)
k = h1.key
k(1, dir=1, lean=10, eo=0.6, mo_smile=0.3, mo_asym=-0.4, brow=-0.05, tilt=-6, **RAIL)
k(40, tilt=4, look=0.6); k(70, tilt=-3, look=0.9)
k(86, **LAUGH, mo_open=0.7, tilt=12, lean=6)
k(90, tilt=14, lean=8, hop=0.06, **LAUGH, mo_open=0.85)                                        # belly laugh
for fs_ in (96, 104):                                                                         # slaps the top rail (real contact)
    k(fs_ - 4, aRx=0.95, aRy=3.2, fR=0, eR=1); k(fs_, aRx=0.8, aRy=2.42, fR=1); k(fs_ + 2, aRx=0.75, aRy=2.45, fR=1)
k(106, lean=18, hop=-0.18, squash=0.92, tilt=22, eo=0.0, arc=1.0)                             # doubled over the rail
shake(h1, 108, 150, 5, 0.035, lean=18, tilt=22)
k(120, aLx=0.75, aLy=2.45, fL=1); k(123, aLx=0.45, aLy=4.7, fL=1, eL=-1); k(126, aLx=0.4, aLy=4.85); k(129, aLx=0.75, aLy=2.45, eL=1)   # wipes a tear
k(152, lean=12, hop=0.0, squash=1.0, tilt=14, eo=0.0, arc=1.0)
shake(h1, 154, 165, 5, 0.03, lean=12, tilt=14)
shake(h1, 166, 182, 3, 0.06, lean=20, tilt=26)                                               # laughs harder at the jab
shake(h1, 185, NE, 5, 0.035, lean=14, tilt=16)
# ---- hand2 (the yeller, plaid)
k = h2.key
k(1, dir=1, lean=8, eo=0.75, mo_smile=0.4, mo_wide=0.8, mo_teeth=0.6, mo_asym=-0.3, tilt=4, **RAIL)
for i_, f in enumerate(range(1, 80, 4)): k(f, mo_open=0.12 if i_ % 2 else 0.02, tilt=4 + (2 if i_ % 2 else -1))   # chewing a stalk
k(86, **LAUGH, mo_open=0.7, lean=-8, tilt=-16)
shake(h2, 88, 118, 4, 0.04, lean=-8, tilt=-18)                                                # head thrown back laughing, hands on the top rail
k(121, lean=0, tilt=-2, hop=0.0, squash=1.06, eo=0.9, arc=0.0, ew=0.2, mo_open=0.15, mo_smile=0.4, mo_wide=0.9, brow=0.08)   # anticipation: straightens
k(121, aRx=0.75, aRy=2.45, fR=1); k(124, aRx=1.3, aRy=4.55, fR=1, eR=1); k(131, aRx=1.32, aRy=4.6, fR=1)   # r4 v5: BESIDE the mouth (read as a moustache), bigger hand   # cups a hand by his mouth (holds to the yell)
k(134, aRx=0.75, aRy=2.45, fR=1)                                                                # back on the rail for the lean
k(130, squash=1.09, hop=0.05, mo_open=0.3)                                                    # chest rises
k(132, squash=0.94, hop=-0.26, lean=14, eo=1.0, ew=0.9, mo_open=1.0, mo_wide=1.55, mo_smile=-0.3, mo_teeth=1.0, mo_asym=0.0, brow=0.32, brow_lift=0.35, hsq=1.06)   # "SALT!" - r4 v5: a SHOUT (mouth ~40% of the face, teeth, brows up), body over the rail at us
k(141, lean=12, hop=-0.22, hsq=1.03); k(146, lean=6, hop=-0.1, hsq=1.0)
k(140, mo_open=0.85); k(143, mo_open=0.2, hop=-0.1)
k(143, eo=0.6, ew=0.0, mo_smile=0.35, mo_asym=0.85, mo_wide=1.0, brow=-0.15, brow_lift=0.0, aRx=0.75, aRy=2.45)                 # sneer
for i_, f in enumerate(range(144, 152, 2)): k(f, tilt=(8 if i_ % 2 else -8))                 # head shake
k(152, hop=-0.32, squash=0.9, lean=8, tilt=0, aLx=-0.35, aLy=2.55, fL=1, eo=0.9, ew=0.4, brow=0.1)   # "He'll" - the big lean into the pen, weight on his forearm
k(158, aRx=1.2, aRy=5.6, fR=0, eR=-1, brow_lift=0.16, mo_smile=0.2)                          # arm cocks back ABOVE the shoulder (r4 v4 director)
k(164, aRx=1.05, aRy=5.9, hop=-0.3, lean=10)
# r4 v5 (director note 5): the jab comes IN FRONT of his chest at chin height, pointing down the lens - a short,
# foreshortened forearm and a big hand with a finger (render loop), overshoot at f169; the camera holds still until f171
k(166, aRx=1.2, aRy=3.95, fR=1, eR=1, hop=-0.36, squash=0.9, lean=12, brow=0.3, brow_lift=0.3)
k(168, aRx=1.35, aRy=3.85, hop=-0.4); k(169, aRx=1.42, aRy=3.8); k(171, aRx=1.35, aRy=3.86)  # full extension, 1-frame overshoot, settle
for i_, f in enumerate(range(172, 177)): k(f, aRy=3.8 if i_ % 2 else 3.96, aRx=1.35)           # shaking point
lip = [(132, 1.0, 1.55), (136, 0.98, 1.5), (140, 0.7, 1.2), (144, 0.08, 1.0),       # r4 v5: real shout shapes, not murmurs
       (152, 0.75, 1.25), (154, 0.2, 1.0), (156, 0.85, 0.75), (158, 0.25, 1.05), (160, 0.8, 1.4), (162, 0.25, 1.0), (164, 0.65, 0.85),
       (166, 1.0, 0.7), (169, 1.0, 0.7), (171, 0.55, 1.5), (175, 0.5, 1.5), (177, 0.12, 1.0)]  # Salt! / He'll drive him / CRA-ZY
for f, o_, w_ in lip: k(f, mo_open=o_, mo_wide=w_, mo_teeth=1.0, mo_smile=(-0.2 if o_ > 0.5 else 0.1))
k(178, hop=0.0, squash=1.0, lean=-6, tilt=-14, **LAUGH, mo_open=0.75); k(178, **RAIL)
for fs_ in (184, 196, 208):                                                                   # laughs, slaps the rail
    k(fs_ - 3, aRx=0.95, aRy=3.1, fR=0); k(fs_, aRx=0.75, aRy=2.42, fR=1)
shake(h2, 180, NE, 4, 0.04, lean=-6, tilt=-14)
# ---- hand3 (frame left)
k = h3.key
k(1, dir=-1, lean=6, eo=0.7, mo_smile=0.5, mo_wide=0.9, tilt=3, **RAIL)
for i_, f in enumerate(range(1, 80, 7)): k(f, hop=0.02 if i_ % 2 else 0.0, mo_open=0.2 if i_ % 2 else 0.05)
k(86, **LAUGH, mo_open=0.65, tilt=-10, lean=-6)
k(90, aRx=0.15, aRy=2.0, fR=1, eR=1, aLx=0.75, aLy=2.45, fL=1)                               # clutches his belly, the other hand grips the rail
shake(h3, 90, 110, 5, 0.04, lean=-6, tilt=-12)
for fb_ in (112, 118, 124):                                                                   # bangs his fist on the rail
    k(fb_ - 3, aLx=0.85, aLy=3.3, fL=0); k(fb_, aLx=0.75, aLy=2.42, fL=1); k(fb_ + 1, hop=0.03)
k(132, hop=-0.25, tilt=20, lean=12, aLx=0.3, aLy=2.6, fL=1, eo=0.0, arc=1.0, mo_open=0.3)      # wheezing, head on his forearm
for i_, f in enumerate(range(134, 151, 3)): k(f, mo_open=0.35 if i_ % 2 else 0.15, squash=1.03 if i_ % 2 else 0.98)
k(152, hop=0.0, tilt=-8, lean=-4, **LAUGH, mo_open=0.6, aLx=0.75, aLy=2.45, aRx=-0.45, aRy=2.4, fR=1)
shake(h3, 154, 172, 5, 0.035, lean=-4, tilt=-8)
k(174, pR=1.0); k(175, pR=0.0, lRx=0.25, lRy=0.35, hop=-0.55, squash=0.9, eo=1.0, ew=1.0, mo_open=0.7, mo_smile=-0.1,   # boot slips off the rail
  aLx=0.45, aLy=3.1, aRx=-0.35, aRy=3.1, fL=1, fR=1, hat_lift=0.5, hat_tilt=-15, brow=0.2)       # catches the top rail with both hands
k(178, hop=-0.62, hat_lift=0.15, hat_tilt=8); k(182, hop=-0.6, hat_lift=0.0, hat_tilt=0.0)
k(184, hop=-0.45); k(190, hop=-0.15, pR=0.6); k(194, hop=0.0, pR=1.0, squash=1.0, **LAUGH, mo_open=0.55)   # climbs back up
shake(h3, 196, NE, 5, 0.03, lean=-4, tilt=-8)
TOONS = [he, h1, h2, h3]
for t_ in TOONS: t_.solve(FR)
# r4 v6 (user 2026-12-01: "their legs are all fucked up and crossed over. They should not bend backwards. Just put their legs on
# the fence normally, as if they're standing holding onto the fence"): the three cowhands STAND on the bottom rail holding the top
# rail - legs straight down under the hips, side by side. No hop (it dropped the hips and folded the legs), no planted-foot IK,
# no sideways knee poles, no per-leg foot overrides (the boot-slip gag is gone). Laughing stays in lean / squash / tilt / face.
for t_ in (h1, h2, h3):
    for V_ in t_.solved.values():
        V_["hop"] = 0.0; V_["pL"] = V_["pR"] = 0.0; V_["kL"] = V_["kR"] = 0.0
        for k_ in ("lLx", "lLy", "lRx", "lRy"): V_.pop(k_, None)
# ...and "holding onto the fence": both hands rest ON the top rail (world grab targets, ~0.3 m either side of each man), let go
# only for a real gesture - hand1's rail slaps + tear wipe, hand2's cupped hand + jab - and come straight back.
_FR = bpy.data.objects.get("fence_rails"); bpy.context.view_layer.update()
_BVR = R4.bvh_world([_FR]) if _FR else None
def _rail_top(x):
    best = None
    for dy in (-0.14, -0.1, -0.06, -0.02, 0.02, 0.06, 0.1, 0.14):
        h_ = _BVR.ray_cast(Vector((x, fence_y(x) + dy, 3.0)), Vector((0, 0, -1)), 3.0) if _BVR else (None,)
        if h_[0] is not None and (best is None or h_[0].z > best.z): best = h_[0].copy()
    return best if best is not None else Vector((x, fence_y(x), gz(x, fence_y(x)) + 1.42))
def _rel_w(f, wins, ramp=3.0):   # 1 = holding the rail, 0 = hand free (inside a gesture window, with 3-frame ramps)
    w_ = 1.0
    for a_, b_ in wins:
        if a_ - ramp < f < b_ + ramp: u_ = 1.0 if a_ <= f <= b_ else (1 - (a_ - f) / ramp if f < a_ else 1 - (f - b_) / ramp); w_ = min(w_, 1 - u_ * u_ * (3 - 2 * u_))
    return w_
_FREE = {(h1, "L"): [(120, 129)], (h1, "R"): [(91, 98), (99, 106)], (h2, "L"): [], (h2, "R"): [(121, 133), (156, 182)], (h3, "L"): [], (h3, "R"): []}
for (t_, s_), wins in _FREE.items():
    _x = HAND_AT[t_.name].x + (-0.62 if s_ == "L" else 0.62); _P = _rail_top(_x) + Vector((0, 0.07, 0.03))   # ON TOP of the rail, lens side: the hand reads gripping it
    t_.grab[s_] = (lambda f, P_=_P.copy(): P_)
    for f_, V_ in t_.solved.items(): V_["g" + s_] = _rel_w(f_, wins); V_["f" + s_] = 1.0
print("fence hands on the rail, rail z %.2f" % _rail_top(HAND_AT["hand2"].x).z, flush=True)
if "--dry" in sys.argv:
    for t_ in TOONS:
        for f_, V_ in sorted(t_.solved.items()):
            bad = {k: v for k, v in V_.items() if isinstance(v, complex)}
            if bad: print("COMPLEX", t_.name, f_, bad, flush=True); break
    import traceback
    for f_ in range(88, 96):
        sc.frame_set(f_)
        for t_ in TOONS:
            try: t_.pose(f_, None, 0.0)
            except Exception as e_:
                V_ = t_.solved[f_]; print("POSEFAIL", t_.name, f_, repr(e_), flush=True); traceback.print_exc()
                tb_ = e_.__traceback__
                while tb_.tb_next: tb_ = tb_.tb_next
                print("LINE", tb_.tb_lineno, {k: v for k, v in tb_.tb_frame.f_locals.items() if isinstance(v, (int, float, complex))}, flush=True)
                print("KEYS", {k: V_.get(k) for k in ("dx", "hop", "lean", "squash", "turn", "gL", "gR", "pL", "pR", "lLx", "lRx")}, flush=True)
    print("DRY DONE", flush=True); sys.exit(0)
FACEPNG = TR.paint_faces(TOONS, FR)
print("rig + faces %.1fs" % (time.time() - t0), flush=True)

# r4 v5 (director note 5): the yeller's jab hand - 1.6x bigger with an index finger (an ink capsule on the hand card), f165-177
_hR = h2.hands["R"]
_fme = bpy.data.meshes.new("hand2_finger"); _n = 16
_fme.from_pydata([(0.06 + 0.2 * (0.5 + 0.5 * math.cos(2 * math.pi * i / _n)), 0.055 * math.sin(2 * math.pi * i / _n), 0.0) for i in range(_n)], [], [tuple(range(_n))])
_fme.materials.append(_hR.data.materials[0]); FINGER = bpy.data.objects.new("hand2_finger", _fme); sc.collection.objects.link(FINGER)
FINGER.parent = _hR; FINGER.rotation_euler = (0, 0, math.radians(35)); FINGER.hide_render = True
def _jab_hand(f_):
    on = 165 <= f_ <= 177; w_ = 1.0 if 167 <= f_ <= 175 else (0.5 if on else 0.0)
    if 123 <= f_ <= 132: w_ = 0.5 if f_ in (123, 132) else 0.8   # the cupped hand by his mouth
    _hR.scale = _hR.scale * (1.0 + 0.9 * w_); FINGER.hide_render = not on
# ---------------------------------------------------------------- render frame by frame (the grains are rebuilt per frame)
os.makedirs(OUT, exist_ok=True)
gobj = None
# r3e (user: "make sure you're adding realistic motion blur... don't be crazy with it"): 3 instants in a 0.4-frame shutter,
# averaged in linear light (--mblur 0 = off). The flicker lock still holds: fixed seed, same samples every frame.
MB_SUBS = (-0.2, 0.0, 0.2) if arg("--mblur", "0") != "0" else (0.0,)   # speedup: no 3-pass shutter by default (user: blur was overdone)
MB_SPP = max(8, int(round(SPP * 0.45))) if len(MB_SUBS) > 1 else None
_tt = TR.toon_track(TOONS)
def MB_TRACK():   # people + every runner's head (fast gallops get more shutter instants, never a smear)
    return _tt() + [a.matrix_world @ a.pose.bones['Head'].head for a, _, _ in runners]   # r3e v7: more instants on fast moves so blur smears instead of ghosting
for f in FRAMES:
    sc.frame_set(f)
    loc, at, _ln = cam_full(f); hp = HEP[f]
    if f <= CSW: cam.data.dof.focus_distance = (Vector((hp.x, hp.y, 1.2)) - loc).dot((at - loc).normalized())   # focus on HE
    else: cam.data.dof.focus_distance = max(0.5, (at - loc).length)   # r4 t7: on whoever the camera is on
    if gobj: me_old = gobj.data; bpy.data.objects.remove(gobj, do_unlink=True); bpy.data.meshes.remove(me_old)
    tg = time.time(); cs, rs = grain_cloud(f)
    gobj = None
    if len(cs):
        rr = np.random.default_rng(f); me = S.chunk_mesh("salt_air", cs, rs, rr.uniform(0.7, 1.3, len(rs))); me.materials.append(S.salt_mat())
        gobj = bpy.data.objects.new("salt_air", me); sc.collection.objects.link(gobj)
    print("  grains built %.1fs" % (time.time() - tg), flush=True)
    def pose_all(f_, sub):
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        _jab_hand(f_)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, MB_SUBS, MB_SPP, MB_TRACK)   # r3e: real shutter motion blur
    print("frame %d grains %d  %.1fs" % (f, len(cs), time.time() - t0), flush=True)
print("DONE", flush=True)
