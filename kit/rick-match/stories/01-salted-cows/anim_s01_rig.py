"""01 salted cows r3c: shot 1 with the RIGGED characters (rig/toonrig.py) - see anim_s01.py for the barrow/salt/camera notes.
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
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
from shots import SHOTS
import flatshade

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "clips", "s01_r3")))
SPP = int(arg("--samples", "32")); PCT = int(arg("--pct", "50"))
fr = arg("--frames", "1-120")
FRAMES = list(range(int(fr.split("-")[0]), int(fr.split("-")[1]) + 1)) if "-" in fr else [int(t) for t in fr.split(",")]
FPS = 24; NF = 120
N = 101; sh = SHOTS[N]; t0 = time.time()

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a_, b_, t): return a_ + (b_ - a_) * t

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF

# ---------------------------------------------------------------- camera: a slow push in for the whole clip
cd, ce = sh["cam"], sh["cam_end"]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = cd["lens"]; cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
cam.rotation_mode = "QUATERNION"
# provisional camera (the set keeps grass off it); the real tracking move is keyed after the barrow + salt sim
cam.location = Vector(cd["loc"]); cam.rotation_quaternion = (Vector(cd["at"]) - cam.location).to_track_quat("-Z", "Y")
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = cd["f"]; cam.data.dof.aperture_blades = 7
sc.frame_set(1); bpy.context.view_layer.update()

opt = dict(sh["opt"]); opt["cam"] = cam
W = S.SETS[sh["set"]](**opt); S.one_shadow_check()
gz = W["gz"]; key = W["key"]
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
    if f < 57 or f > 104: return 0.0
    if f < 62: return 1.9 * ((f - 57) / 5.0) ** 1.2
    if f < 74: return 1.9
    if f < 88: return lerp(1.9, 0.8, (f - 74) / 14.0)
    return 0.8 * (1 - (f - 88) / 16.0) ** 1.5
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
_u = S.salt_pile((0, 0, 0), 1.0, 0.62, seed=4, name="salt_unit"); K_PILE = _sheet_volume(_u, 0.0); bpy.data.objects.remove(_u, do_unlink=True)
RP = (V_LOAD / K_PILE) ** (1 / 3.0); HP = 0.62 * RP   # ~32 deg repose
print("load volume %.3f m3 -> pile R %.2f H %.2f" % (V_LOAD, RP, HP), flush=True)
pile = S.salt_pile((0, 0, -0.05), RP, HP, seed=4, name="salt_pile_anim"); pile.location = PC
tl = sorted(t for (t, _) in land)
def landed_frac(f): return float(np.searchsorted(tl, f)) / max(1, len(tl))
def emitted_frac(f): return sum(wts[:max(0, int(f))]) / tot
for f in range(1, NF + 1):
    m = landed_frac(f); s_ = max(1e-3, m ** (1 / 3.0)); pile.scale = (s_, s_, s_)
    pile.hide_render = m < 0.002; pile.keyframe_insert("scale", frame=f); pile.keyframe_insert("hide_render", frame=f)
    if load:
        e = emitted_frac(f); wob = (1 - ease((f - 40) / 12.0)) * math.sin(f * 0.85)   # the overloaded heap jiggles as he trots
        load.scale = (1.0 + 0.02 * wob, 1.0 - 0.35 * e, max(0.02, (1.0 - e) ** 2.2 * (1 + 0.05 * wob)))   # r3c: the top slumps away first
        load.location.y = -0.1 * ease(e * 1.6) + 0.02 * wob   # r3c: the heap slides toward the lip it pours over
        load.hide_render = e > 0.985; load.keyframe_insert("scale", frame=f); load.keyframe_insert("location", index=1, frame=f); load.keyframe_insert("hide_render", frame=f)
for o in (pile, load):
    if o and o.animation_data:
        for fc in o.animation_data.action.fcurves if hasattr(o.animation_data.action, "fcurves") else []:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"

def pile_h(x, y, f):
    m = landed_frac(f); s_ = m ** (1 / 3.0)
    if s_ < 1e-3: return 0.0
    d = math.hypot(x - PC.x, y - PC.y) / (RP * s_)
    return HP * s_ * max(0.0, 1 - d) ** 1.15 if d < 1 else 0.0

GA = dict(te=np.array([g[0] for g in grains]), p0=np.array([g[1][:] for g in grains]), v0=np.array([g[2][:] for g in grains]),
          r=np.array([g[3] for g in grains]), keep=np.array([g[4] for g in grains]), tl=np.array([l[0] for l in land]), q=np.array([l[1][:] for l in land]),
          bo=np.array([b is not None for b in BOUNCE]), vb=np.array([b[0][:] if b else (0, 0, 0) for b in BOUNCE]), dur=np.array([b[1] if b else 0.0 for b in BOUNCE]))
GZ0 = PC.z
def pile_h_np(x, y, f):
    m = landed_frac(f); s_ = m ** (1 / 3.0)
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
HEP = {f: (lambda g: Vector((g.x, g.y, 0)) - FWD * HE_BACK)(GRIP[min(f, 50)]) for f in range(1, NF + 2)}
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
    dist = lerp(4.4, 6.4, ease((f - 34) / 50.0)) - 0.5 * ease((f - 88) / 32.0)   # r3c: closer - the farmer was small at the left edge   # r3h: pulls back so HE + barrow + whole pile fit, then a gentle push   # r3g: tighter on HE; a slow push in on the payoff
    loc = tgt + DV * dist + Vector((0, 0, 0.35)); at = tgt.copy()
    if f >= 72:   # the slam shakes the camera (damped)
        k = math.exp(-(f - 72) / 4.0); loc += Vector((0, 0, 0.05 * k * math.sin((f - 72) * 2.4))) + SIDE * (0.03 * k * math.sin((f - 72) * 1.9))
    return loc, at
CAM_LOCS = [cam_at(f)[0] for f in range(1, NF + 1, 6)]
cam.data.lens = 28.0; cam.data.dof.aperture_fstop = 2.8
for f in range(1, NF + 1):
    loc, at = cam_at(f); cam.location = loc; cam.rotation_quaternion = (at - loc).to_track_quat("-Z", "Y")
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)

# ---------------------------------------------------------------- herd: live rigs playing their actions (no frozen cows)
TC_KEEP = {"Walk": "Idle_2", "Gallop": "Idle"}   # walk cycles in place would moonwalk: they graze and look up instead
herd = [] if "--fast" in a else [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
def near_path(x, y):
    p = Vector((x, y, 0)); a_, b_ = Vector((START.x, START.y, 0)), Vector((END.x, END.y, 0)); ab = b_ - a_
    t = max(0.0, min(1.0, (p - a_).dot(ab) / ab.length_squared))
    if any((Vector((cl.x, cl.y, 0)) - p).length < 4.5 for cl in CAM_LOCS): return True
    return (a_ + ab * t - p).length < 2.4 or (p - Vector((PC.x, PC.y, 0))).length < RP + 1.0
hr = random.Random(11); live = 0
for e in herd:
    x, y, z = e.location; yaw = e.rotation_euler.z; s_ = e.scale.x
    parts = e.instance_collection.name.split("_"); seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    bpy.data.objects.remove(e, do_unlink=True)
    if near_path(x, y): continue
    act = TC_KEEP.get(act, act)
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=act, frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        off = hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0])); st.repeat = 12; st.frame_start = 1 - off
    live += 1
for col in [c for c in bpy.data.collections if c.name.startswith("cowv_")]:
    for o in list(col.objects): bpy.data.objects.remove(o, do_unlink=True)
print("herd live %d %.1fs" % (live, time.time() - t0), flush=True)

# ---------------------------------------------------------------- the people: rigged (rig/toonrig.py), every move hand-keyed
# r3c (user 2026-11-29: "he's just like a doll that you're moving around... his hands need to actually grab the wheelbarrow,
# he needs to actually be walking... nothing should be jumping... everything needs a unique animation"). One rig per person,
# outfit hung on its bones, hands IK-locked to the real grips, feet planted on the real ground, faces melting between keys.
sys.path.insert(0, os.path.join(HERE, "rig"))
import toonrig as TR
FR = list(range(1, NF + 1))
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
def he_root(f): return gz3(HEP[min(int(f), NF)])
he = TR.Toon("he", "he", HEh, key, cam, seed=3, root=he_root)
# footwork: (side, lift, land, world target, arc m). A quick comic scurry while pushing (a step every 5 frames), then the stance
STEPS = {"L": [], "R": []}
def foot_at(f, side_sign): return gz3(HEP[min(int(f), NF)] + FWD * 0.22 + SD * (0.1 * side_sign))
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
K(26, lean=18, eo=0.85, ew=0.35, mo_open=0.12, mo_smile=0.6, mo_wide=1.25, mo_teeth=1.0, brow=-0.14, brow_lift=0.0, hat_lift=0.0, dx=0.0, sweat=1)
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
K(52, sweat=1, squash=1.02, lean=10, eo=0.6, arc=0.0, ew=0.0, mo_open=0.06, mo_smile=0.2, mo_teeth=0.6, brow=-0.1, red=0.15, tilt=-4)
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
for i, f in enumerate(range(103, 121, 4)):   # the chuckle: little hops, the head rocking
    K(f, hop=0.07 if i % 2 == 0 else 0.0, tilt=-9 if i % 2 == 0 else -3, squash=1.08 if i % 2 == 0 else 1.03)
K(112, eo=0.0, arc=0.9, mo_open=0.5); K(116, eo=0.35, arc=0.0, mo_open=0.25, mo_asym=0.6, mo_smile=0.9, look=0.0)   # ends on a sly look at us
K(120, eo=0.45, mo_open=0.2)

# ---- the two farm hands watching from the back: each its own reaction, never the same beat
FH = []
hd = sh["cards"]
h1c = [c for c in hd if c["role"] == "hand1"][0]; h2c = [c for c in hd if c["role"] == "hand2"][0]
h1 = TR.Toon("hand1", "hand1", h1c["h"], key, cam, seed=11, root=(lambda p: (lambda f: gz3(Vector((p[0], p[1], 0)))))(h1c["at"]))
h2 = TR.Toon("hand2", "hand2", h2c["h"], key, cam, seed=23, root=(lambda p: (lambda f: gz3(Vector((p[0], p[1], 0)))))(h2c["at"]))
# hand1: arms folded, unimpressed -> leans in -> points and DOUBLES over laughing, hands on knees, shaking
k = h1.key
k(1, fL=1, fR=1, aLx=0.65, aLy=3.05, aRx=-0.35, aRy=3.0, eo=0.6, ew=0.0, mo_open=0.0, mo_smile=-0.2, mo_asym=-0.4, brow=-0.05, tilt=-6, lean=-3)
k(30, tilt=6, eo=0.7, look=0.6); k(45, tilt=-2, look=0.9, mo_asym=0.5, mo_smile=0.2)
k(56, lean=8, eo=0.9, ew=0.4, mo_open=0.18, mo_wide=0.6, mo_smile=0.0, brow=0.08, aLx=0.65, aLy=3.05, aRx=-0.35, aRy=3.0)
k(63, aRx=2.4, aRy=4.6, fR=0, eR=1, lean=-4, eo=0.0, arc=0.9, mo_open=0.55, mo_smile=0.95, mo_wide=1.1, mo_teeth=1.0, mo_asym=0.0)   # points at him, cracking up
k(73, hop=0.3, squash=1.1, aRx=2.6, aRy=5.4, aLx=-1.4, aLy=5.2, fL=0, eo=1.0, ew=1.0, mo_open=0.6, mo_wide=0.6, mo_smile=0.0, mo_teeth=0.0, lLy=0.0, lRy=0.0)
k(76, hop=0.38, lLy=0.32, lRy=0.28); k(79, hop=0.0, squash=0.9, lLy=0.0, lRy=0.0)
k(84, lean=24, squash=0.92, aLx=-0.55, aLy=1.35, aRx=0.9, aRy=1.35, eo=0.0, arc=1.0, mo_open=0.62, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, tilt=10)
for i, f in enumerate(range(86, 112, 3)):   # wheezing, shoulders heaving
    k(f, hop=0.06 if i % 2 else -0.02, lean=22 + (4 if i % 2 else 0), tilt=8 + (5 if i % 2 else -2))
k(114, lean=4, squash=1.04, hop=0.0, tilt=-4, aRx=0.55, aRy=4.95, fR=1, eo=0.2, arc=0.7, mo_open=0.4)    # wipes a tear
k(120, lean=0, aRx=0.75, aRy=4.75, eo=0.0, arc=0.9, mo_open=0.45)
# hand2: chewing a stalk, hands on hips -> jaw drops at the slam -> slapping his knee, howling, head thrown back
k = h2.key
k(1, aLx=-0.85, aLy=2.55, aRx=1.05, aRy=2.55, eo=0.75, mo_smile=0.4, mo_wide=0.8, mo_teeth=0.6, mo_asym=-0.3, tilt=4, lean=2)
for i, f in enumerate(range(1, 60, 4)): k(f, mo_open=0.12 if i % 2 else 0.02, tilt=4 + (2 if i % 2 else -1))   # chewing
k(60, eo=0.9, ew=0.3, look=-0.6, mo_open=0.05)
k(73, eo=1.0, ew=1.0, mo_open=0.72, mo_smile=-0.1, mo_wide=0.6, mo_teeth=0.0, brow=0.18, brow_lift=0.1, hop=0.15, aLx=-1.5, aLy=4.4, aRx=1.7, aRy=4.4, squash=1.1)
k(77, hop=0.0, squash=0.95, brow_lift=0.0)
k(80, eo=0.0, arc=1.0, mo_open=0.5, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.06, tilt=-14, lean=-10, aLx=-0.85, aLy=2.55)
for i, f in enumerate(range(82, 121, 6)):   # knee comes up, hand slaps it, head thrown back howling
    up = i % 2 == 0
    k(f, lRy=0.95 if up else 0.0, lRx=1.0 if up else 0.42, aRx=1.15, aRy=2.05 if up else 3.2, tilt=-16 if up else -8, lean=-12 if up else -6,
      squash=0.97 if up else 1.04, mo_open=0.62 if up else 0.4)
for t_ in (h1, h2): t_.key(1, dir=1)
TOONS = [he, h1, h2]
for t_ in TOONS: t_.solve(FR)
FACEPNG = TR.paint_faces(TOONS, FR)
print("rig + faces %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- render frame by frame (the grains are rebuilt per frame)
os.makedirs(OUT, exist_ok=True)
gobj = None
# r3e (user: "make sure you're adding realistic motion blur... don't be crazy with it"): 3 instants in a 0.4-frame shutter,
# averaged in linear light (--mblur 0 = off). The flicker lock still holds: fixed seed, same samples every frame.
MB_SUBS = (-0.2, 0.0, 0.2) if arg("--mblur", "1") != "0" else (0.0,)
MB_SPP = max(8, int(round(SPP * 0.45))) if len(MB_SUBS) > 1 else None
MB_TRACK = TR.toon_track(TOONS)   # r3e v7: more instants on fast moves so blur smears instead of ghosting
for f in FRAMES:
    sc.frame_set(f)
    loc, at = cam_at(f); hp = HEP[f]; cam.data.dof.focus_distance = (Vector((hp.x, hp.y, 1.2)) - loc).dot((at - loc).normalized())   # focus on HE
    if gobj: me_old = gobj.data; bpy.data.objects.remove(gobj, do_unlink=True); bpy.data.meshes.remove(me_old)
    tg = time.time(); cs, rs = grain_cloud(f)
    gobj = None
    if len(cs):
        rr = np.random.default_rng(f); me = S.chunk_mesh("salt_air", cs, rs, rr.uniform(0.7, 1.3, len(rs))); me.materials.append(S.salt_mat())
        gobj = bpy.data.objects.new("salt_air", me); sc.collection.objects.link(gobj)
    print("  grains built %.1fs" % (time.time() - tg), flush=True)
    def pose_all(f_, sub):
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, MB_SUBS, MB_SPP, MB_TRACK)   # r3e: real shutter motion blur
    print("frame %d grains %d  %.1fs" % (f, len(cs), time.time() - t0), flush=True)
print("DONE", flush=True)
