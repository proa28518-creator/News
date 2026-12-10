"""01 salted cows r3: shot 1 as a moving clip (the user: "he needs to walk in with the huge wheelbarrow and tip it over,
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
W = S.SETS[sh["set"]](**opt)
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
wts = [rate(f) for f in range(1, NF + 1)]; tot = sum(wts); NG = 70000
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
        lx = rng.uniform(X0 + 0.04, X1 + 0.06); lp = Vector((lx, -(W_ / 2 + 0.1) + rng.uniform(-0.05, 0.03), 0.3 + rng.uniform(-0.06, 0.06)))
        p0 = M @ lp; pv = (Mn @ lp - p0) * (FPS / 0.25)    # the rim's own velocity as it rolls
        out = (M.to_3x3().normalized() @ Vector((0, -1, -0.35))).normalized()
        v0 = pv * 0.6 + out * rng.uniform(0.35, 1.3) + Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), 0))
        big = rng.random() < 0.006   # the odd fist-sized lump tumbling out with the rest
        grains.append((te, p0, v0, rng.uniform(0.02, 0.05) if big else rng.uniform(0.005, 0.016), rng.random() < 0.2))
# land each grain on the ground (the pile is added below; landing height uses the pile's size at that time)
G = 9.81
land = []
for (te, p0, v0, r_, keep) in grains:
    zg = gz(p0.x, p0.y) + 0.02; dz = p0.z - zg   # closed form: p0.z + v0.z t - G t^2 / 2 = ground
    t = (v0.z + math.sqrt(max(0.0, v0.z * v0.z + 2 * G * dz))) / G; p = p0 + v0 * t
    land.append((te + t * FPS, Vector((p.x, p.y, gz(p.x, p.y)))))
BOUNCE = []   # a third of the grains bounce once, skittering outward
for (te, p0, v0, r_, keep), (tl_, q) in zip(grains, land):
    if rng.random() < 0.33:
        a_ = rng.uniform(0, 6.28); vb = Vector((math.cos(a_), math.sin(a_), 0)) * rng.uniform(0.4, 1.8) + Vector((v0.x, v0.y, 0)) * 0.3
        vb.z = rng.uniform(0.5, 1.7); BOUNCE.append((vb, 2 * vb.z / G * FPS))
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
        load.scale = (1.0 + 0.02 * wob, 1.0 - 0.25 * e, max(0.02, (1.0 - e) ** 1.6 * (1 + 0.05 * wob)))   # r3i: the heap slumps flat first; load.location.y = -0.3 * e + 0.03 * wob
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
HE_BACK = 0.3    # HE stands this far behind the grips (barrow-forward axis)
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
    mid = (hp + Vector((rp_.x, rp_.y, 0)) + FWD * 0.9) * 0.5            # between HE and the barrow's middle
    stop = (HEP[NF] + Vector((END.x, END.y, 0)) + FWD * 0.9) * 0.5
    walk_t = stop.lerp(mid, 0.55) + Vector((0, 0, 1.85))   # r3g: camera at his face height, less empty dirt                     # the frame waits ahead of him: he trots IN from the side
    pour_t = HEP[NF] * 0.31 + Vector((END.x, END.y, 0)) * 0.24 + Vector((PC.x, PC.y, 0)) * 0.45 + Vector((0, 0, 1.6))
    tgt = walk_t.lerp(pour_t, ease((f - 34) / 40.0))
    a_ = lerp(A_W, A_P, ease((f - 38) / 44.0)); DV = Vector((math.cos(a_), math.sin(a_), 0))
    dist = lerp(5.6, 7.3, ease((f - 34) / 50.0)) - 0.35 * ease((f - 88) / 32.0)   # r3h: pulls back so HE + barrow + whole pile fit, then a gentle push   # r3g: tighter on HE; a slow push in on the payoff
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

# ---------------------------------------------------------------- people cards
cards = []
for k, c in enumerate(sh["cards"]):
    png = os.path.join(HERE, "cards", "s%02d_%d.png" % (N, k)); meta = json.load(open(png[:-4] + ".json"))
    u = c["h"] / 6.02; mpp = u / meta["R"]; w, h = meta["w"] * mpp, meta["h"] * mpp
    fx, fy = meta["cx"] * mpp, (meta["h"] - meta["feet"]) * mpp
    me = bpy.data.meshes.new("card%d" % k)
    me.from_pydata([(-fx, -fy, 0), (w - fx, -fy, 0), (w - fx, h - fy, 0), (-fx, h - fy, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, cc in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = cc
    me.materials.append(flatshade.card_material("card%d" % k, png, png[:-4] + "_n.png", key, emit=1.05, lo=0.42, hi=1.25, lit=0.5, sat=1.3, val=1.04))
    o = bpy.data.objects.new("card%d" % k, me); sc.collection.objects.link(o); o.rotation_mode = "QUATERNION"; o.visible_glossy = True
    if c.get("flip"): o.scale.x = -1
    cards.append((o, c))
for f in range(1, NF + 1):
    loc, at = cam_at(f); q = (at - loc).to_track_quat("-Z", "Y")
    hp = HEP[f]
    if f < 40: k_ = [0, 1, 2, 1][(f // 2) % 4]     # a quick bouncy stride
    elif f < 50: k_ = 1
    elif f < 94: k_ = 3
    else: k_ = 6                                     # r3f: turns to us, hands on hips, grinning at the pile
    for k, (o, c) in enumerate(cards):
        if k == 6:
            o.hide_render = (k != k_); chuck = 0.035 * abs(math.sin(f * 0.55))   # chuckling to himself
            o.location = (hp.x, hp.y, gz(hp.x, hp.y) - 0.02 + chuck); lean = 3.0 * math.sin(f * 0.3)
        elif k <= 3:
            bob = 0.07 * abs(math.sin(f * math.pi / 4)) if f < 40 else 0.0
            squat = -0.09 * math.sin(math.pi * min(1.0, max(0.0, (f - 50) / 6.0))) if 50 <= f < 56 else 0.0   # wind-up before the heave
            hop = 0.12 * math.sin(math.pi * min(1.0, max(0.0, (f - 56) / 8.0))) if 56 <= f < 64 else 0.0       # heaves up onto his toes
            o.hide_render = (k != k_); o.location = (hp.x, hp.y, gz(hp.x, hp.y) - 0.02 + bob + squat + hop)
            lean = 7.0 * math.sin(f * math.pi / 4) if f < 40 else (-12.0 * ease((f - 56) / 6.0) * (1 - 0.6 * ease((f - 72) / 10.0)) if f >= 56 else 0.0)
        else:   # the hands crack up: shoulder-shaking bob and rock, each at its own rhythm
            x, y = c["at"]; ph = 1.7 * k; o.location = (x, y, gz(x, y) - 0.02 + 0.05 * abs(math.sin(f * 0.6 + ph)))
            lean = 6.0 * math.sin(f * 0.35 + ph); o.hide_render = False
        o.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(lean))
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f); o.keyframe_insert("hide_render", frame=f)
print("cards %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- render frame by frame (the grains are rebuilt per frame)
os.makedirs(OUT, exist_ok=True)
gobj = None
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
    sc.render.filepath = os.path.join(OUT, "f%04d.png" % f)
    bpy.ops.render.render(write_still=True)
    print("frame %d grains %d  %.1fs" % (f, len(cs), time.time() - t0), flush=True)
print("DONE", flush=True)
