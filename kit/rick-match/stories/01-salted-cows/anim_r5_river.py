"""01 salted cows r5: section `river` - VO 26.21-35.92 s, 233 frames (frame 1 = 26.21 s).
"Six hundred thirsty cows hit that water like cannonballs. They drank. And drank. And drank. Their bellies swelled up like barrels."
REBUILD_PLAN_V2 rows 26.2-30.1 and 30.1-35.9 (dawn, right after the gate kick by the river):
  f1-40    ride behind the herd at full speed over the flattened gate to the bank; HE whoops them through, hand2 cheers
  f40-62   crane up over the splash wall: every cow leaps off the bank and vanishes under the still river - cannonball splashes,
           rings spreading; hand1 on the jetty is drenched
  f62-96   descend to the water line: cows resurface swimming, each with a red-and-white paper straw in its mouth
  f96-170  "drank" x3: push in on one straw each time (a gulp runs up it, the throat pumps, the belly swells a step),
           pull out to the river dropping step by step (a waterline mark on the jetty posts and the banks)
  f170-233 "their bellies swelled up like barrels": the river low, the cows floating like barrels; end low on the bellies,
           HE knocks on the nearest one with a pole
blender -b --factory-startup -P anim_r5_river.py -- --out DIR [--samples 8] [--pct 40] [--frames 1-233 | a,b,c] [--simonly] [--nocache]
Flicker lock: fixed seed, no motion blur, no adaptive sampling (sets.render_settings)."""
import bpy, os, sys, json, math, random, time, hashlib
from mathutils import Vector, Quaternion, Matrix, Euler
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import r4lib as R4
import r4crowd as RC
import toonrig as TR
import s3lib as L3
import r5lib_river as RV
from r5lib_river import ease

FPS = 24; NF = 233; T0 = 26.21
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r5_river_test")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "40"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
TAG = os.path.basename(OUT.rstrip("/\\"))
t0 = time.time()
def log(*x): print("[river %.0fs]" % (time.time() - t0), *x, flush=True)
def smooth(x0, x1, f): return ease((f - x0) / max(1e-6, (x1 - x0)))
def bump(fa, fb, fc, f): return smooth(fa, fb, f) * (1 - smooth(fb, fc, f))
CHK = dict(notes=[])
G = 9.8 / (FPS * FPS)          # gravity, m / frame^2

# ================================================================ the plan (pure python, before the set: the water needs the impacts)
VR = 0.30                      # gallop speed on the ground, m / frame (7.2 m/s)
YT = 3.9                       # take-off line (the bank's lip)
# name, seed, gate lane x (None = already through), take-off frame, take-off x, landing (x, y), float spot (x, y), flight extra apex
# name, seed, gate lane x (None = already through / hurdles the fence), take-off frame, take-off x, float spot (x, y), extra apex
# Each dives in facing +y, turns round deep under (hidden), and comes up facing the near bank (-y) at its spot.
PLAN = [("A", 2, None, 6, -7.0, (-7.5, 12.4), 0.6),
        ("E", 1, None, 9, -9.0, (-8.9, 16.8), 0.5),
        ("B", 5, -1.35, 11, -4.6, (-5.5, 12.3), 0.4),
        ("C", 6, None, 16, -11.5, (-13.0, 12.6), 0.7),
        ("D", 3, 1.15, 19, 0.9, (0.0, 13.2), 0.3),
        ("H", 9, -1.35, 26, -3.0, (-3.2, 16.9), 0.8),
        ("J", 7, 0.1, 31, -0.4, (1.8, 16.9), 0.6),
        ("I", 4, None, 33, -7.0, (-10.3, 12.6), 0.9),
        ("G", 8, 1.2, 36, 5.3, (5.7, 12.0), 0.9),
        ("K", 10, None, 37, -5.0, (-6.0, 16.8), 1.0)]
CZ = 0.82                      # body centre above the root (hooves)
HERO = "D"; YAW_HERO = -math.pi / 4   # r6: ONE cow for the drinking beat, floating side-on to the lens
GULPS = (100, 126, 153)               # r6: "drank" x3 (VO 30.3 / 31.4 / 32.5 s): the ring reaches his mouth on these frames
def gate_board(x, y):          # the fallen gate's boards (y 0..1.5, |x| < 1.85) lift the hooves 10 cm
    return 0.1 if (abs(x) < 1.85 and 0.05 < y < 1.5) else 0.0
FLOAT_SINK = 0.8               # a floating cow's root sits this far under the surface (bloat lifts it)
def water_z(f):                # r6: one clear step down right after each gulp (RV.STEP each), a last small one at the swell
    return RV.Z0 - sum(RV.STEP * smooth(g - 12, g + 1, f) for g in GULPS) - 0.1 * smooth(190, 204, f)   # v9: drops WHILE he sucks
def bloat_of(f):               # r6: the belly jumps on each gulp, then swells to a barrel on "swelled up like barrels"
    return sum(0.3 * smooth(g - 12, g + 1, f) for g in GULPS) + 0.8 * smooth(190, 212, f)

class CowPlan:
    def __init__(self, nm, seed, lane, ft, xt, spot, apex):
        self.nm, self.seed = nm, seed; self.ft = ft
        self.p_t = Vector((xt, YT, 0.0)); self.land = Vector((spot[0], spot[1] + 0.25, RV.Z0)); self.spot = Vector((spot[0], spot[1], 0))
        # ground run: a straight line through the gate lane (if any) to the take-off point, at VR
        y1 = YT - VR * (ft - 1)
        if lane is None: self.g0 = Vector((xt + 0.25 * (xt - 0) * 0.0, y1, 0))
        else: self.g0 = Vector((lane, y1, 0))
        self.lane = lane
        d = (self.land - self.p_t); d.z = 0; self.dist = d.length
        self.T = max(20.0, self.dist / VR)                         # flight frames
        self.fi = ft + self.T                                      # impact frame
        self.vz = G * self.T / 2 + apex * 4.0 / self.T              # extra apex: a higher cartoon arc
        self.fsurf = self.fi + 15.0 + (seed % 3) * 2.0              # back up at the surface

    def ground_xy(self, f):
        """on the ground: through the gate lane (x = lane while y < 0.5), then easing over to the take-off x"""
        y = YT - VR * (self.ft - f)
        if self.lane is None: return Vector((self.p_t.x, y, 0))
        u = ease((y - 0.3) / (YT - 0.3)); return Vector((self.lane + (self.p_t.x - self.lane) * u, y, 0))
    def hurdle(self, y):
        """lane-less cows still behind the fence at f1 jump it (rails at 1.35 m): an arc over y = 0"""
        if self.lane is not None or self.g0.y > -0.5 or not (-2.3 < y < 2.3): return 0.0, 0.0
        u = (y + 2.3) / 4.6; return 1.75 * math.sin(math.pi * u), 1.75 * math.pi / 4.6 * math.cos(math.pi * u)
    def state(self, f):
        """-> (body centre world, yaw, pitch, phase name)"""
        if f <= self.ft:
            p = self.ground_xy(f); d = self.ground_xy(f + 0.5) - self.ground_xy(f - 0.5)
            h, dh = self.hurdle(p.y)
            z = RV.ground_z(p.x, p.y) + gate_board(p.x, p.y) + CZ + h
            return Vector((p.x, p.y, z)), math.atan2(d.y, d.x), math.atan(dh) * 0.8, "run"
        d = self.land - self.p_t; yaw0 = math.atan2(d.y, d.x)
        if f <= self.fi:
            t = f - self.ft; u = t / self.T
            xy = self.p_t.lerp(self.land, u)
            z0 = RV.ground_z(self.p_t.x, self.p_t.y) + CZ; zT = RV.Z0 - 0.4
            z = z0 + (zT - z0) * u + self.vz * t * (1 - u)
            vzz = (zT - z0) / self.T + self.vz * (1 - 2 * u)
            pitch = math.atan2(vzz, self.dist / self.T) * 0.85 * ease(t / 4.0)
            return Vector((xy.x, xy.y, z)), yaw0, pitch, "fly"
        p_end = math.atan2((RV.Z0 - 0.4 - (RV.ground_z(self.p_t.x, self.p_t.y) + CZ)) / self.T - self.vz, self.dist / self.T) * 0.85
        yaw_t = YAW_HERO if self.nm == HERO else -math.pi / 2 + 0.2 * math.sin(self.seed * 1.7)
        dyaw = (yaw_t - yaw0) % (2 * math.pi)
        if dyaw > math.pi: dyaw -= 2 * math.pi
        if f <= self.fsurf:   # under: plunges ~2 m, turns round down there (hidden), curls back up nose first
            t = (f - self.fi) / (self.fsurf - self.fi)
            depth = 2.1 * max(0.0, math.sin(math.pi * min(1.0, t))) ** 0.7
            yaw = yaw0 + dyaw * ease((t - 0.2) / 0.55)
            pitch = p_end * (1 - ease(t / 0.4)) + 0.55 * ease((t - 0.6) / 0.4)
            return Vector((self.land.x, self.land.y, RV.Z0 - 0.4 - depth)), yaw, pitch, "under"
        # floating at the spot, facing the near bank: bobbing, paddling, drinking
        xy = self.land.lerp(self.spot, ease((f - self.fsurf) / 30.0))
        yaw = yaw_t + 0.05 * math.sin(f * 0.07 + self.seed)
        wz = water_z(f); b = bloat_of(f)
        pop = 0.35 * math.exp(-(f - self.fsurf) / 6.0) * math.cos((f - self.fsurf) * 0.5)
        bob = 0.05 * math.sin(2 * math.pi * (f + self.seed * 7) / (30 + self.seed)) + 0.02 * math.sin(2 * math.pi * f / 11.0 + self.seed)
        cz = wz - FLOAT_SINK + 0.85 + (0.2 if self.nm == HERO else 0.3) * b + pop + bob + (-0.12 if self.nm == HERO else 0.0)   # v4: he swims IN the water at eye level (legs under), not stood on it   # r6: the hero rides higher: the belly shows
        rise = ease((f - self.fsurf + 6) / 6.0)
        cz = (RV.Z0 - 0.6) * (1 - rise) + cz * rise
        t = (f - self.fsurf) / 16.0
        pitch = 0.55 * (1 - ease(t)) + 0.05 * math.sin(2 * math.pi * (f + self.seed * 3) / 37.0)
        return Vector((xy.x, xy.y, cz)), yaw, pitch, "float"

PL = [CowPlan(*p) for p in PLAN]
IMPACTS = []
for c in PL:
    IMPACTS.append((c.land.x, c.land.y, c.fi, 1.0))
    IMPACTS.append((c.land.x, c.land.y, c.fsurf - 2, 0.55))
_hp = next(c for c in PL if c.nm == HERO); _HF = Vector((math.cos(YAW_HERO), math.sin(YAW_HERO), 0)); _HS = Vector((_HF.y, -_HF.x, 0))
PILES = [_hp.spot + _HF * 2.6 - _HS * 0.5, _hp.spot - _HF * 1.3 + _HS * 1.0]   # v4: pile1 right beside his flank, lens side, so the drop reads next to him
for g in GULPS:   # v4: the river's step down lands with a ripple at the waterline (at the pilings and round the hero)
    for pxy in PILES: IMPACTS.append((pxy.x, pxy.y, g - 6, 0.55))
    IMPACTS.append((_hp.spot.x, _hp.spot.y, g - 5, 0.45))
CHK["plan"] = {c.nm: dict(ft=c.ft, impact=round(c.fi, 1), surf=round(c.fsurf, 1), flight=round(c.T, 1), y1=round(c.g0.y, 2)) for c in PL}
log("plan", CHK["plan"])

# ================================================================ the set
bpy.ops.wm.read_factory_settings(use_empty=True)
RV.W_IMPACTS = IMPACTS; RV.N_FLOAT = len(PL); RV.N_STRAW = len(PL)
_h = hashlib.md5(open(os.path.join(HERE, "r5lib_river.py"), "rb").read() + repr(IMPACTS).encode()).hexdigest()[:8]
CACHE = R4.set_cache_path(HERE, "r5_river", "v1", _h)
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
if CACHED:
    key = bpy.data.objects.get(sc.get("r4_key", "")) or bpy.data.objects.get("fire_key")
else:
    Wset = RV.build_river_r5(cam); key = Wset["key"]; R4.save_set_cache(CACHE, key)
gz = RV.river_gz_r5
WOBJ = bpy.data.objects["river"]
WAT = RV.Water.bind(WOBJ.active_material)
def gz3(p): return Vector((p[0], p[1], RV.ground_z(p[0], p[1])))
CHK["light_ok"] = S.one_shadow_check()
log("set ready")

# ================================================================ the cows
COWS = {}
for c in PL:
    arm = TC.make_cow(seed=c.seed, at=(40 + 5 * len(COWS), -40, 0), yaw=math.pi / 2, action="Gallop", frame=1, skinny=0.35, scale=TC.COW_SCALE)
    top = R4.top_of(arm); bpy.context.view_layer.update()
    top.rotation_mode = "QUATERNION"; q0 = top.rotation_quaternion.copy()
    hd = (arm.matrix_world @ arm.pose.bones["Head"].tail); tl = (arm.matrix_world @ arm.pose.bones["Tail1"].head)
    h0 = math.atan2(hd.y - tl.y, hd.x - tl.x)
    COWS[c.nm] = dict(arm=arm, top=top, q0=q0, h0=h0, plan=c, body=L3.cow_body(arm), scale=top.scale.copy())
    COWS[c.nm]["ctl"] = R4.head_ctl(arm, c.seed)
ref = COWS["A"]
DISC = RC.cow_footprint(ref["arm"], ref["h0"])
log("cows built", len(COWS), "footprint", [(round(o, 2), round(r, 2)) for o, r in DISC])
def cow_xf(nm, f):
    """root location + rotation quaternion for frame f (the body centre follows the plan; the rig pivots round it)"""
    c = COWS[nm]; P_ = c["plan"]; ctr, yaw, pitch, ph = P_.state(f)
    side0 = Vector((math.cos(c["h0"]), math.sin(c["h0"]), 0)).cross(Vector((0, 0, 1)))
    R = Quaternion((0, 0, 1), yaw - c["h0"]) @ Quaternion(side0, pitch)
    return ctr - R @ Vector((0, 0, CZ)), R @ c["q0"], ph, yaw

GALLOP = R4.cow_act("Gallop"); IDLE = R4.cow_act("Idle")
for nm, c in COWS.items():
    arm, top = c["arm"], c["top"]; ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    R4._strip(ad, IDLE, 1, NF, 0, "base")
    tr = ad.nla_tracks.new(); st = tr.strips.new("gal", 1, GALLOP); st.repeat = 60; st.blend_in = 0; st.blend_out = 0
    st.use_animated_time = True
    af0, af1 = GALLOP.frame_range; Lc = af1 - af0; ph = (c["plan"].seed * 3.3) % Lc; prevq = None; prevp = None
    for f in range(1, NF + 1):
        p, q, phs, yaw = cow_xf(nm, f)
        if prevq is not None and q.dot(prevq) < 0: q.negate()
        top.location = p; top.rotation_quaternion = q
        top.keyframe_insert("location", frame=f); top.keyframe_insert("rotation_quaternion", frame=f); prevq = q.copy()
        if phs == "run": adv = (VR / 0.186)                       # feet planted at the gallop
        elif phs == "fly": adv = 1.1                              # legs keep churning in the air
        elif phs == "under": adv = 0.8
        else: adv = 0.45                                          # paddling
        st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
        nph = ph + adv
        if math.floor(nph / Lc) > math.floor(ph / Lc):
            tw = f + (math.floor(nph / Lc) * Lc - ph) / adv
            st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002); st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
        ph = nph
    for fc in ad.nla_tracks[-1].strips[0].fcurves:
        for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
    for fc in (top.animation_data.action.fcurves if hasattr(top.animation_data.action, "fcurves") else []):
        for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
# v9: he must NOT run in the water - once he is up his legs stop (the paddle strip fades to the idle stand), he just floats
_adh = COWS[HERO]["arm"].animation_data; _stg = next(st_ for tr_ in _adh.nla_tracks for st_ in tr_.strips if st_.name.startswith("gal"))
_fs = COWS[HERO]["plan"].fsurf; _stg.use_animated_influence = True
for f in range(1, NF + 1):
    _stg.influence = 1.0 - smooth(_fs + 2, _fs + 12, f); _stg.keyframe_insert("influence", frame=f)
CHK["hero_legs_still_from"] = _fs + 12
log("cow motion baked")

# ---- cow acting: heads, ears, bellies
def drank_pulse(f, nm):
    """1 at each gulp (the hero cows on the beat, the others a few frames off)"""
    off = {"C": 0, "D": 0, "G": 0}.get(nm, (COWS[nm]["plan"].seed % 5) - 2)
    return sum(bump(fb + off - 3, fb + off, fb + off + 5, f) for fb in GULPS)
for nm, c in COWS.items():
    ctl = c["ctl"]; ctl.rotation_mode = "XYZ"; P_ = c["plan"]; s_ = P_.seed
    for f in range(1, NF + 1):
        _, _, _, phs = P_.state(f)
        if phs == "run":
            pitch = -0.05 + 0.06 * math.sin(2 * math.pi * (f + s_ * 2) / 7.0); yaw = 0.04 * math.sin(f * 0.3 + s_); roll = 0.03 * math.sin(f * 0.21 + s_)
            ear = 0.3
        elif phs == "fly":
            u = (f - P_.ft) / P_.T; pitch = 0.25 - 0.6 * u; yaw = 0.0; roll = 0.0; ear = 0.6 + 0.3 * math.sin(f * 1.3)
        elif phs == "under":
            pitch = -0.2; yaw = 0; roll = 0; ear = 0.0
        else:
            t = f - P_.fsurf
            pitch = 0.35 * math.exp(-t / 10.0) + 0.14 * smooth(P_.fsurf + 8, P_.fsurf + 18, f) + 0.03 * math.sin(f * 0.23 + s_)
            yaw = 0.15 * math.sin(f * 0.11 + s_) * (1 - smooth(95, 100, f)) + 0.04 * math.sin(f * 0.17 + s_)
            roll = 0.04 * math.sin(f * 0.13 + s_ * 2)
            ear = 0.25 * bump(P_.fsurf, P_.fsurf + 2, P_.fsurf + 9, f) + 0.2 * math.sin(f * 0.5 + s_) * (0.5 + 0.5 * math.sin(f * 0.07))
            pitch -= (0.05 if nm == HERO else 0.06) * drank_pulse(f, nm)
            if nm == HERO: pitch += 0.22 * smooth(P_.fsurf + 8, P_.fsurf + 18, f) + 0.16 * sum(bump(g, g + 3, g + 9, f) for g in GULPS)   # GULP: the head jerks back, then settles
            if f > 186: pitch += 0.12 * smooth(186, 196, f); ear += 0.3 * bump(196, 200, 206, f)   # eyes up at the swell, ears flick
        ctl.location = (pitch, roll, yaw); ctl.keyframe_insert("location", frame=f)
        pump = 1.0 + (0.3 if nm == HERO else 0.12) * drank_pulse(f, nm) + (0.04 * math.sin(f * 0.9) if phs == "float" and 96 < f < 170 else 0.0)
        ctl.scale = (pump, 1, 1); ctl.keyframe_insert("scale", frame=f)
        ctl.rotation_euler = (ear, 0, 0); ctl.keyframe_insert("rotation_euler", frame=f)
    sk = c["body"].data.shape_keys.key_blocks
    sk["bloat"].slider_max = 2.0
    for f in range(1, NF + 1):
        b = bloat_of(f) + 0.06 * sum(bump(fk - 1, fk, fk + 6, f) for fk in (209, 214, 219)) * (1.0 if nm == HERO else 0.4)
        if nm == HERO: b += 0.12 * sum(bump(g, g + 4, g + 12, f) for g in GULPS)      # each gulp overshoots, then settles
        b += 0.03 * math.sin(f * 0.6 + s_) * smooth(100, 110, f)    # sloshing
        sk["bloat"].value = b; sk["bloat"].keyframe_insert("value", frame=f)
        sk["skinny"].value = (0.0 if nm == HERO else 0.35 * (1 - smooth(100, 140, f))); sk["skinny"].keyframe_insert("value", frame=f)
def add_barrel(nm, amt=0.6):
    """v4: a 'barrel_r6' shape key: the torso pushed straight out from the body's long axis (round, not sagging down),
    strongest mid-belly, fading to nothing at the neck, rump and down the legs. value 1 = +60% girth."""
    body = COWS[nm]["body"]; me = body.data; kb = me.shape_keys.key_blocks
    B = np.array([tuple(v.co) for v in kb["Basis"].data]); C0 = B.mean(0); C = B - C0
    sc.frame_set(1); upv = (body.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized(); up = np.array(tuple(upv))
    h = C @ up; Ch = C - np.outer(h, up)
    w_, V_ = np.linalg.eigh(Ch.T @ Ch); ax = V_[:, -1]; s_ = C @ ax
    lo, hi = np.percentile(s_, 2), np.percentile(s_, 98); L_ = hi - lo
    mid = (s_ > lo + 0.3 * L_) & (s_ < lo + 0.7 * L_)
    top = np.percentile(h[mid], 98); Ht = top - np.percentile(h, 1)
    zc = top - 0.24 * Ht; bb = top - 0.5 * Ht                      # torso centre height, belly bottom
    u = np.clip((s_ - lo) / L_, 0, 1)
    wa = np.clip((u - 0.1) / 0.25, 0, 1) * np.clip((0.88 - u) / 0.25, 0, 1); wa = wa * wa * (3 - 2 * wa)   # a barrel: flat-sided in the middle, eased at both ends
    wv = np.clip(1.0 - (bb - h) / (0.12 * Ht), 0, 1)              # legs below the belly stay put
    dv = C - np.outer(s_, ax) - zc * up; dv -= np.outer(dv @ ax, ax)
    k_ = me.shape_keys.key_blocks.get("barrel_r6") or body.shape_key_add(name="barrel_r6", from_mix=False)
    k_.data.foreach_set("co", (B + dv * (amt * wa * wv)[:, None]).astype(np.float32).ravel()); k_.slider_max = 2.0
    return k_
def barrel_of(f):   # v9: the belly fills WHILE he sucks (g-12 .. g), not after
    return sum(0.28 * smooth(g - 12, g + 1, f) for g in GULPS) + 0.56 * smooth(190, 212, f)
_bk = add_barrel(HERO, 0.62)
for f in range(1, NF + 1):
    _bk.value = barrel_of(f) + 0.04 * sum(bump(fk - 1, fk, fk + 6, f) for fk in (209, 214, 219)); _bk.keyframe_insert("value", frame=f)
    kbh = COWS[HERO]["body"].data.shape_keys.key_blocks["bloat"]; kbh.value = 0.2 * bloat_of(f); kbh.keyframe_insert("value", frame=f)   # the sack key, mostly off on him
log("cow acting keyed (hero barrel key)")
def fade_ribs(nm, f0, f1):
    """v9: his own copy of the coat, with the rib zone (bump + rib shading) faded out as he fills up"""
    body = COWS[nm]["body"]; n_ = 0
    for i_, m_ in enumerate(body.data.materials):
        if not (m_ and m_.name.startswith("coat_")): continue
        mc = m_.copy(); mc.name = m_.name + "_hero"; body.data.materials[i_] = mc; nt = mc.node_tree
        za = next((n for n in nt.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "ribzone"), None)
        if za is None: continue
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        for l_ in list(za.outputs["Fac"].links):
            to = l_.to_socket; nt.links.remove(l_); nt.links.new(mul.outputs[0], to)
        nt.links.new(za.outputs["Fac"], mul.inputs[0])
        for f in (1, f0, f1, NF):
            mul.inputs[1].default_value = 1.0 - smooth(f0, f1, f); mul.inputs[1].keyframe_insert("default_value", frame=f)
        n_ += 1
    return n_
CHK["ribs_faded"] = fade_ribs(HERO, 88, 112); log("hero ribs faded", CHK["ribs_faded"])
if "--dbgbarrel" in a:
    _b = COWS[HERO]["body"]; _kb = _b.data.shape_keys.key_blocks
    _B = np.array([tuple(v.co) for v in _kb["Basis"].data]); _K = np.array([tuple(v.co) for v in _kb["barrel_r6"].data])
    log("DBG mesh users", _b.data.users, "keys", [(k.name, round(k.value, 2), k.mute, k.relative_key.name) for k in _kb],
        "barrel disp max/mean", float(np.abs(_K - _B).max()), float(np.linalg.norm(_K - _B, axis=1).mean()), "bbox", _B.min(0).tolist(), _B.max(0).tolist(),
        "mods", [(m.type, m.name) for m in _b.modifiers], "scale", tuple(_b.matrix_world.to_scale()))
    for fq in (100, 212):
        sc.frame_set(fq); dg_ = bpy.context.evaluated_depsgraph_get(); eo = _b.evaluated_get(dg_)
        E = np.array([tuple(v.co) for v in eo.data.vertices]); log("DBG f", fq, "barrel val", round(_kb["barrel_r6"].value, 2), "bloat", round(_kb["bloat"].value, 2), "eval bbox", E.min(0).round(3).tolist(), E.max(0).round(3).tolist())
    sys.exit(0)

# ---- per-frame cow measures: the mouth (lowest-front muzzle point, carried in the Head bone's space) and the head axis
sc.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
for nm, c in COWS.items():
    arm, body = c["arm"], c["body"]; me = body.data
    mi = [i for i, m_ in enumerate(me.materials) if m_ and m_.name.startswith("muzzle_")]
    vs = set(v for p_ in me.polygons if p_.material_index in mi for v in p_.vertices)
    oe = body.evaluated_get(dg); em = oe.to_mesh(); mw = body.matrix_world
    pts = [mw @ em.vertices[i].co for i in vs]; oe.to_mesh_clear()
    pb = arm.pose.bones["Head"]; hh = arm.matrix_world @ pb.head; ht = arm.matrix_world @ pb.tail
    Fh = (ht - hh).normalized()
    pts = [p for p in pts if (p - hh).length < 1.2]          # the muzzle, not the udder
    mp = max(pts, key=lambda p: (p - hh).dot(Fh) - 0.6 * p.z) if pts else ht
    c["mouth_local"] = (arm.matrix_world @ pb.matrix).inverted() @ mp
    c["muzzle_n"] = len(pts)
CHK["muzzle_verts"] = {nm: c["muzzle_n"] for nm, c in COWS.items()}
PRE = {nm: {} for nm in COWS}
for f in range(1, NF + 1):
    sc.frame_set(f)
    for nm, c in COWS.items():
        arm = c["arm"]; pb = arm.pose.bones["Head"]; M_ = arm.matrix_world @ pb.matrix
        PRE[nm][f] = dict(head=arm.matrix_world @ pb.head, tip=arm.matrix_world @ pb.tail, mouth=M_ @ c["mouth_local"])
CHK["mouth_above_water"] = {nm: [round(PRE[nm][fq]["mouth"].z - water_z(fq), 2) for fq in (94, 100, 126, 153, 200, 230)] for nm in (HERO, "G", "J")}
log("cow measures", CHK["muzzle_verts"], CHK["mouth_above_water"])

# ================================================================ straws (one per cow, on from the surfacing)
STRAWS = {nm: RV.Straw("straw_" + nm, r=0.042 if nm == HERO else 0.028) for nm in COWS}
def straw_pts(nm, f):
    c = COWS[nm]; d = PRE[nm][min(NF, max(1, f))]; hh, ht = d["head"], d["tip"]
    F_ = (ht - hh); F_.z = 0; F_ = F_.normalized() if F_.length > 1e-4 else Vector((0, -1, 0))
    mouth = d["mouth"] - F_ * 0.03
    wz = water_z(f)
    p1 = mouth + F_ * 0.16 + Vector((0, 0, 0.05))
    p2 = p1 + F_ * 0.08 + Vector((0, 0, -0.05))
    tipz = wz - 0.32
    p3 = Vector((p2.x + F_.x * 0.18, p2.y + F_.y * 0.18, tipz))
    return [mouth, p1, p2, p3], Vector((p3.x, p3.y, wz))
def straw_on(nm, f): return f >= COWS[nm]["plan"].fsurf - 4
def gulp_bulge(nm, f):
    off = 0 if nm == HERO else (COWS[nm]["plan"].seed % 5) - 2
    n_ = 12.0 if nm == HERO else 8.0
    for fb in GULPS:
        t = (f - (fb + off - n_)) / n_
        if 0 <= t <= 1: return 1.0 - ease(t)
    return None
RING = RV.GulpRing()

# ================================================================ splashes
SPL = []
for i, c in enumerate(PL):
    SPL.append(RV.Splash("spl%d" % i, c.land.x, c.land.y, c.fi - 1, s=1.0 + 0.12 * (i % 3), seed=i + 3, ndrops=80))
    SPL.append(RV.Splash("pop%d" % i, c.land.x, c.land.y, c.fsurf - 3, s=0.4, seed=i + 40, ndrops=14))
log("splashes", len(SPL))

# ================================================================ camera
def straw_mid(nm, f): p, _ = straw_pts(nm, f); return p[0].lerp(p[3], 0.45)
def mouth(nm, f): return straw_pts(nm, f)[0][0]
HSPOT = COWS[HERO]["plan"].spot; HF = Vector((math.cos(YAW_HERO), math.sin(YAW_HERO), 0)); HSIDE = Vector((HF.y, -HF.x, 0))   # HSIDE: his right, toward the lens
def hero_pose(k, d, cz, az, lens):
    """the lens on the hero's side, square to him: aim k m forward of his centre, d m out, lens height cz, aim height az"""
    aim = Vector((HSPOT.x, HSPOT.y, az)) + HF * k
    loc = aim + HSIDE * d; loc.z = cz
    return loc, aim, lens
def hz(f): return COWS[HERO]["plan"].state(f)[0].z + 0.4      # aim at his middle (him centred, the jetty folk above)
PA = hero_pose(0.3, 9.4, 0.5, hz(98), 35.0)      # gulp 1: head, straw and belly centred, ~74% of the frame width
PB = hero_pose(0.25, 9.9, 0.5, hz(120), 34.0)    # a step out after each gulp (dolly back, lens held)
PC = hero_pose(0.2, 10.3, 0.5, hz(146), 34.0)
PD = hero_pose(0.15, 10.6, 0.5, hz(175), 34.0)
PE = hero_pose(0.05, 9.4, 0.5, hz(220), 34.0)   # "barrels": the whole barrel, still ~57% of the width
PE2 = hero_pose(0.05, 10.6, 0.5, hz(228), 34.0)  # settles in a touch on the end
PBo = hero_pose(0.25, 9.9 * 1.12, 0.5, hz(116), 34.0)   # v4: each step pulls out a little past its mark, then eases back in over the hold
PCo = hero_pose(0.2, 10.3 * 1.12, 0.5, hz(142), 34.0)
PDo = hero_pose(0.15, 10.6 * 1.12, 0.5, hz(169), 34.0)
def piling(name, xy):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=4.2, vertices=14, location=(xy.x, xy.y, -1.9)); o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(S.flat_mat("pile_wood_v4", "#8a6440", 0.75)); TC.add_ink(o, 0.012)   # v4: was near-black
    bpy.ops.mesh.primitive_cylinder_add(radius=0.116, depth=1.27, vertices=18, end_fill_type="NOTHING", location=(xy.x, xy.y, RV.Z0 - 1.2 + 0.635))
    m_ = bpy.context.active_object; m_.name = name + "_mark"; bpy.ops.object.shade_smooth(); m_.data.materials.append(RV.wet_mat()); m_.visible_shadow = False
for i_, pxy in enumerate(PILES): piling("pile%d" % i_, pxy)
# v9 (user): no extra lines - no wet bands / scum lines on the posts, pilings or banks; the drop reads from the posts and banks coming out
_hid = [o for o in bpy.data.objects if o.name.startswith(("wet_near", "wet_far", "postmark")) or o.name.endswith("_mark")]
for o in _hid: o.hide_render = True; o.hide_viewport = True
CHK["marks_hidden"] = len(_hid)
def face_pose(f, lens=28.0):
    """v9: r5's insert framing - his face and the straw close, a 3/4 front view from the lens side, tipped up 2 deg so HE shows"""
    m_ = mouth(HERO, f); tgt = m_.lerp(PRE[HERO][f]["head"], 0.45) + Vector((0, 0, -0.06))   # his whole face (eyes + snout) and the straw
    loc = tgt + HF * 0.85 + HSIDE * 2.0; loc.z = max(tgt.z + 0.3, water_z(f) + 0.35)
    hd = Vector((tgt.x - loc.x, tgt.y - loc.y, 0)); tgt = Vector((tgt.x, tgt.y, loc.z - 0.12 + hd.length * math.tan(math.radians(2.0))))
    return loc, tgt, lens
FACE = face_pose(100)
class CamPathR6(R4.CamPath):
    """CamPath with per-segment timing: True = ease in/out, False = linear, ("h", m0) = Hermite from slope m0 to a stop"""
    def at(self, f):
        K = self.k
        if f <= K[0][0]: return K[0][1].copy(), K[0][2].copy(), K[0][3]
        if f >= K[-1][0]: return K[-1][1].copy(), K[-1][2].copy(), K[-1][3]
        for i in range(len(K) - 1):
            if K[i][0] <= f <= K[i + 1][0]:
                u = (f - K[i][0]) / (K[i + 1][0] - K[i][0]); m = K[i + 1][4]
                if isinstance(m, tuple): ue = m[1] * u + (3 - 2 * m[1]) * u * u + (m[1] - 2) * u * u * u
                else: ue = ease(u) if m else u
                L = self._cr([k[1] for k in K], i, ue); A = self._cr([k[2] for k in K], i, ue)
                n = K[i][3] + (K[i + 1][3] - K[i][3]) * ue
                return L, A, n
KEYS = [(1, Vector((0.5, -9.0, 2.0)), Vector((0.2, 8.0, 1.0)), 24.0, True),
        (36, Vector((0.3, -1.6, 2.5)), Vector((-0.6, 12.0, 0.6)), 23.0, False),      # behind the herd, easy pace, to the bank
        (58, Vector((-0.6, 3.2, 3.6)), Vector((-1.5, 13.2, -0.1)), 22.0, False),     # up over the splash wall
        (100, FACE[0], FACE[1], FACE[2], ("h", 1.1)),                                # v12: ONE glide from the crane down onto his face (see LAND below)
        (196, PE[0], PE[1], PE[2], True),                                             # one slow pull-out while he drinks...
        (233, PE[0], PE[1], PE[2], True)]                                             # ...and it stays wide (no push-in)
class CamPathV12(CamPathR6):
    """v12 (user: the camera jerked landing on his face): f58 -> f100 is one cubic Hermite glide that leaves the crane with
    the crane's own velocity and settles on FACE with zero velocity (no overshoot, no reversal); f100 -> f196 is one eased
    straight pull-out to PE. The old 94/102 double key made the Catmull-Rom loop out and back (f96-97 showed only the straw)."""
    F0, F1, F2 = 58, 100, 196
    def at(self, f):
        if not (self.F0 < f < self.F2): return CamPathR6.at(self, f)
        if f <= self.F1:
            d = 0.05; a0 = CamPathR6.at(self, self.F0); am = CamPathR6.at(self, self.F0 - d)
            T = self.F1 - self.F0; u = (f - self.F0) / T
            h10 = u - 2 * u * u + u ** 3; h00 = 1 - 3 * u * u + 2 * u ** 3; h01 = 3 * u * u - 2 * u ** 3
            def H(p0, pm, p1):
                v0 = (p0 - pm) / d * T                      # the crane's velocity carried in (per unit u)
                ch = (p1 - p0).length
                if v0.length > 1.6 * ch: v0 = v0 * (1.6 * ch / v0.length)   # never long enough to overshoot
                return p0 * h00 + v0 * h10 + p1 * h01
            L = H(a0[0], am[0], FACE[0]); A = H(a0[1], am[1], FACE[1]); n = a0[2] * h00 + (a0[2] - am[2]) / d * T * h10 + FACE[2] * h01
            return L, A, n
        u = ease((f - self.F1) / (self.F2 - self.F1))
        return FACE[0].lerp(PE[0], u), FACE[1].lerp(PE[1], u), FACE[2] + (PE[2] - FACE[2]) * u
    R0 = 0.5   # start rate (x the average), about the crane's own image speed at f58
    def warp(self, t):
        """v12b: time -> curve parameter so the LOG distance to his face closes at an even, eased rate (the image speed of a
        dolly-in is d(ln dist)/dt, so a plain glide whips at the end). Rate: R0 at f58, broad middle, eases to 0 at f100."""
        if getattr(self, "_building", False): return t
        if not hasattr(self, "_tab"):
            self._building = True
            us = [i / 400.0 for i in range(401)]; Q = FACE[1]
            sv = [math.log(max(0.05, (self.at(self.F0 + u_ * (self.F1 - self.F0))[0] - Q).length)) for u_ in us]
            self._tab = (us, sv); self._building = False
        us, sv = self._tab; t = min(1.0, max(0.0, t))
        P = self.R0 * (t - 2 * t * t + t ** 3) + (3 * t * t - 2 * t ** 3)
        st = sv[0] + (sv[-1] - sv[0]) * P
        for i in range(400):
            if (sv[i] - st) * (sv[i + 1] - st) <= 0 and sv[i] != sv[i + 1]:
                return us[i] + (us[i + 1] - us[i]) * (sv[i] - st) / (sv[i] - sv[i + 1])
        return 1.0 if P > 0.5 else 0.0
PATH = CamPathV12(KEYS)
_cs = [PATH.at(f) for f in range(50, 200)]
_vl = [(_cs[i + 1][0] - _cs[i][0]).length for i in range(len(_cs) - 1)]; _va = [(_cs[i + 1][1] - _cs[i][1]).length for i in range(len(_cs) - 1)]
def _flips(v):
    acc = [v[i + 1] - v[i] for i in range(len(v) - 1)]; sg = [0 if abs(a_) < 1e-5 else (1 if a_ > 0 else -1) for a_ in acc]
    nz = [(i, x) for i, x in enumerate(sg) if x != 0]; fl = [nz[k][0] for k in range(1, len(nz)) if nz[k][1] != nz[k - 1][1]]
    return [50 + i for i in fl], [50 + fl[k] for k in range(1, len(fl)) if fl[k] - fl[k - 1] <= 3]
CHK["cam_v12"] = dict(loc_speed=[round(x, 4) for x in _vl], aim_speed=[round(x, 4) for x in _va], loc_flips=_flips(_vl), aim_flips=_flips(_va))
log("CAMV12 loc flips (all, within3)", _flips(_vl), "aim flips", _flips(_va), "max loc step", round(max(_vl), 3), "max aim step", round(max(_va), 3))
def _img_speed(f):
    l0, a0, n0 = PATH.at(f); l1, a1, n1 = PATH.at(f + 1); Q = FACE[1]
    zoom = 0.5 * abs(math.log((l1 - Q).length / (l0 - Q).length) + math.log(n1 / n0)) * 24
    d0 = (a0 - l0).normalized(); d1 = (a1 - l1).normalized(); ang = d0.angle(d1) if d0.dot(d1) < 0.999999 else 0.0
    fov = 2 * math.atan(10.125 / n0); return zoom + ang / fov * 24
log("CAMV12 est image fw/s f56-104", " ".join("%d:%.2f" % (f, _img_speed(f)) for f in range(56, 105, 2)))
log("CAMV12 loc speed f50-199", " ".join("%d:%.3f" % (50 + i, x) for i, x in enumerate(_vl) if i % 3 == 0))
PATH.key_camera(cam, range(1, NF + 1))
STRAY = set()
def _stray():
    from bpy_extras.object_utils import world_to_camera_view as _w2c
    out = set()
    for f in range(150, NF + 1):
        sc.frame_set(f)
        for nm in COWS:
            if nm == HERO or not straw_on(nm, f): continue
            P = [_w2c(sc, cam, q) for q in straw_pts(nm, f)[0]]
            inv = lambda q, m: -m <= q.x <= 1 + m and -m <= q.y <= 1 + m and q.z > 0
            if any(inv(q, 0.06) for q in P) and not inv(P[0], 0.0): out.add((nm, f))   # v11: straw in frame, its cow's mouth outside
    return out
def cam_q(f):
    l_, a_, n_ = PATH.at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
CHK["cam_keys"] = [[k[0], [round(v, 2) for v in k[1]], [round(v, 2) for v in k[2]], k[3]] for k in KEYS]
# r6: no dust mote ever sits on the lens (v1 f67: a big white blob) - drop every mote within 1.2 m of the camera's path
import bmesh as _bm
_mo = bpy.data.objects.get("motes")
if _mo:
    CP = np.array([tuple(PATH.at(f)[0]) for f in range(1, NF + 1)]); MW = _mo.matrix_world
    bm_ = _bm.new(); bm_.from_mesh(_mo.data); kill = []; hit = set()
    for v in bm_.verts:
        d_ = np.linalg.norm(CP - np.array(tuple(MW @ v.co)), axis=1)
        if d_.min() < 1.2: kill.append(v); hit.update((np.nonzero(d_ < 1.2)[0] + 1).tolist())
    _bm.ops.delete(bm_, geom=kill, context="VERTS"); bm_.to_mesh(_mo.data); bm_.free()
    CHK["motes_cleared_frames"] = sorted(hit); log("motes near the lens removed", len(kill), "frames", sorted(hit))
log("camera keyed")

# ================================================================ the people
HE_GATE = gz3((2.45, -1.15)); H2_AT = gz3((3.45, -1.7))
HE_JET = gz3((3.15, 14.0)); H1_AT = gz3((3.3, 15.0))
RUN0, RUN1 = 40.0, 96.0
HE_PATH = [Vector((2.45, -1.15, 0)), Vector((1.45, -0.3, 0)), Vector((1.45, 0.7, 0)), Vector((3.15, 2.9, 0)), Vector((3.15, 14.0, 0))]
_HL = [0.0]
for a_, b_ in zip(HE_PATH, HE_PATH[1:]): _HL.append(_HL[-1] + (b_ - a_).length)
def _he_s(f):   # distance run: 6-frame speed-up, steady sprint, 6-frame skid to a stop
    T = RUN1 - RUN0; ta = 6.0; vm = _HL[-1] / (T - ta); t = max(0.0, min(T, f - RUN0))
    if t < ta: return 0.5 * vm * t * t / ta
    if t > T - ta: return _HL[-1] - 0.5 * vm * (T - t) ** 2 / ta
    return 0.5 * vm * ta + vm * (t - ta)
def _he_xy(sd):
    k = 0
    while k < len(_HL) - 2 and _HL[k + 1] < sd: k += 1
    u = (sd - _HL[k]) / max(1e-6, _HL[k + 1] - _HL[k]); return HE_PATH[k].lerp(HE_PATH[k + 1], min(1.0, u)), (HE_PATH[k + 1] - HE_PATH[k]).normalized()
def he_root(f): return gz3(_he_xy(_he_s(f))[0])
def he_fwd(f): return _he_xy(_he_s(f))[1]
def run_steps(root_fn, fwd_fn, f0, f1, period=10.0, swing=5.0, lead=0.34, side=0.09):
    """footfalls only while running: planted beside the root before f0, a step every period/2 (alternating) while running,
    both feet settled beside the root after f1"""
    ev = {"L": [], "R": []}
    for s_, sg in (("L", 1), ("R", -1)):
        def foot(f, ld=0.0):
            r_ = root_fn(f); F_ = fwd_fn(f); Sd = Vector((F_.y, -F_.x, 0)) * (side * sg); return gz3(r_ + F_ * ld + Sd)
        ev[s_].append((-20.0, -19.0, None, foot(1.0), 0.0))
        fl = f0 + (0.0 if s_ == "L" else period / 2)
        while fl + swing < f1:
            ev[s_].append((fl, fl + swing, None, foot(fl + swing, lead), 0.16)); fl += period
        ev[s_].append((f1, f1 + 4, None, foot(f1 + 4), 0.08))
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
he = TR.Toon("he", "he", 1.9, key, cam, seed=3, root=he_root)
HSTEPS = run_steps(he_root, he_fwd, RUN0, RUN1)
he.plant["L"] = plant_fn(HSTEPS["L"]); he.plant["R"] = plant_fn(HSTEPS["R"])
K = he.key
K(1, dir=-1, turn=0.25, pL=1, pR=1, eL=1, eR=1, fL=0, fR=1, lean=-6, tilt=-8, eo=0.0, arc=1.0, mo_open=0.75, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0,
  aRx=-0.6, aRy=6.2, aLx=-1.0, aLy=3.4, brow=0.05)
for i, f in enumerate(range(1, 38, 3)):   # whooping, swinging his hat round over his head (rodeo), bouncing on his toes
    ang = i * 1.9
    K(f, aRx=-0.2 + 0.75 * math.cos(ang), aRy=6.1 + 0.35 * math.sin(ang), hop=0.06 if i % 2 else 0.0, squash=1.04 if i % 2 else 0.98,
      tilt=-8 + (4 if i % 2 else -3), mo_open=0.85 if i % 2 else 0.55, lean=-6 + (3 if i % 2 else 0))
K(26, look=0.6); K(32, look=-0.4)
HE_HAT_HAND = (1.0, 38.0)   # the hat rides his R hand f1-38, back on his head by f42
K(38, aRx=-0.6, aRy=5.0, hop=0.0, squash=1.0, look=0.0)
# the run (f40-96): after the herd and out along the jetty, whooping, arms pumping, a hop on every stride
K(40, dir=1, turn=0.55, lean=12, tilt=-4, eo=0.8, arc=0.3, mo_open=0.8, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, fL=1, fR=1)
for i, f in enumerate(range(42, 96, 5)):
    up = i % 2 == 0
    K(f, aLx=0.55 if up else -0.35, aLy=4.4 if up else 3.2, aRx=-0.35 if up else 0.55, aRy=3.2 if up else 4.4,
      hop=0.1 if up else 0.02, squash=1.05 if up else 0.96, mo_open=0.85 if up else 0.6, tilt=-6 if up else -2)
K(96, dir=1, lean=-12, squash=0.92, hop=0.0, aLx=0.6, aLy=3.8, aRx=-0.6, aRy=3.8, mo_open=0.4)          # skids to a stop
K(99, dir=-1, turn=0.5, lean=4, tilt=6, squash=1.0, eo=0.9, arc=0.0, ew=0.3, mo_open=0.15, mo_smile=0.7, mo_wide=1.1, mo_teeth=0.6,
  mo_asym=0.5, brow=0.05, aRx=-0.9, aRy=3.3, aLx=0.4, aLy=2.6, fL=0, fR=1, look=-0.6)                  # leans on the rail of the jetty, watching him
for g in GULPS:   # every gulp: eyes pop as the belly jumps and the river drops, then he cackles and points at it
    K(g - 4, eo=0.9, ew=0.3, look=-0.65, mo_open=0.15, mo_smile=0.6, tilt=6, lean=6, hop=0.0, squash=1.0, aLx=0.4, aLy=2.6)
    K(g + 2, eo=1.0, ew=0.9, arc=0.0, brow=0.2, brow_lift=0.15, mo_open=0.55, mo_smile=0.1, mo_wide=0.8, mo_teeth=0.3, hop=0.06, squash=1.05, tilt=10)
    K(g + 5, hop=0.0, squash=0.97)
    K(g + 9, eo=0.0, arc=1.0, ew=0.0, brow=0.05, brow_lift=0.0, mo_open=0.75, mo_smile=1.0, mo_teeth=1.0, mo_wide=1.2, tilt=-8, lean=-6,
      hop=0.07, squash=1.06, aLx=-1.1, aLy=4.3)
    K(g + 12, hop=0.0, squash=0.98, aLx=-0.4, aLy=2.8); K(g + 15, hop=0.05, squash=1.03, mo_open=0.5)
    K(g + 18, hop=0.0, squash=1.0, mo_open=0.65, tilt=-4, lean=0)
K(172, eo=0.6, arc=0.3, mo_open=0.15, mo_smile=0.9, mo_asym=0.7, brow=-0.05, look=-0.6)   # sly: picks up the pole
K(176, aRx=-0.5, aRy=2.4, aLx=0.2, aLy=2.4)
TOOL = dict(f0=178.0)   # the pole: in his hands from f178
K(180, gR=0.0, gL=0.0); K(184, gR=1.0, gL=1.0, lean=-4, tilt=4)
K(193, eo=1.0, ew=1.0, arc=0.0, mo_open=0.6, mo_smile=0.3, brow=0.25, brow_lift=0.18)   # "swelled up": the eyes go
K(200, lean=-8); K(206, lean=-12, tilt=8, eo=0.85, ew=0.3, mo_open=0.2, mo_smile=0.95, mo_teeth=1.0, brow=0.1, brow_lift=0.0)
for i, fk in enumerate((209, 214, 219)):   # knock knock knock on the barrel
    K(fk - 2, lean=-10, squash=1.0); K(fk, lean=-15, squash=0.97, mo_open=0.5); K(fk + 2, lean=-11, squash=1.0, mo_open=0.25)
K(224, eo=0.0, arc=1.0, mo_open=0.7, mo_smile=1.0, mo_wide=1.25, tilt=-8, lean=-5, look=0.3, brow=0.05)   # turns his grin to us
K(229, tilt=-3, mo_open=0.5); K(233, tilt=-6, mo_open=0.65)

h2 = TR.Toon("hand2", "hand2", 1.85, key, cam, seed=23, root=lambda f: H2_AT)
k = h2.key
k(1, dir=1, turn=0.2, pL=1, pR=1, eo=0.0, arc=1.0, mo_open=0.7, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, aLx=-1.4, aLy=6.4, aRx=1.3, aRy=6.5, fL=0, fR=0, tilt=-6)
for i, f in enumerate(range(1, 50, 4)):   # jumping, both fists pumping
    up = i % 2 == 0
    k(f, hop=0.12 if up else 0.0, squash=1.07 if up else 0.95, aLy=6.6 if up else 5.2, aRy=6.7 if up else 5.3, mo_open=0.85 if up else 0.5, tilt=-9 if up else -3, lLy=0.1 if up else 0.0)

h1 = TR.Toon("hand1", "hand1", 1.85, key, cam, seed=11, root=lambda f: H1_AT)
k = h1.key
k(1, dir=-1, turn=0.6, pL=1, pR=1, eo=0.6, mo_smile=0.3, aLx=0.45, aLy=2.4, aRx=-0.5, aRy=2.45, fL=0, fR=1, tilt=2, look=-0.3)
for i, f in enumerate(range(4, 40, 6)): k(f, tilt=2 + (3 if i % 2 else -1), aRy=2.45 + (0.1 if i % 2 else 0), look=-0.3 + (0.2 if i % 3 == 0 else 0))
k(40, eo=1.0, ew=0.9, brow=0.2, brow_lift=0.12, mo_open=0.5, mo_smile=-0.2, mo_wide=0.6, lean=6, tilt=6)          # sees them coming
k(46, aLx=0.5, aLy=5.4, aRx=-0.7, aRy=5.6, fL=1, fR=1, squash=0.92, lean=-6, eo=0.0, arc=-0.5, mo_open=0.4, mo_smile=-0.5, brow=-0.2)   # cowers
k(52, squash=0.9, lean=-9, tilt=-10, hdy=-0.06, sweat=1.0)
k(58, squash=0.93, lean=-4); k(64, squash=0.9, lean=-10)
k(70, squash=1.0, lean=0, aLx=0.45, aLy=2.6, aRx=-0.6, aRy=2.5, fL=0, fR=1, eo=0.7, ew=0.3, mo_open=0.3, mo_smile=-0.3, tilt=8, hdy=0.0, brow=-0.15)
for i, f in enumerate(range(72, 88, 2)): k(f, tilt=8 + (10 if i % 2 else -10), hdx=0.03 if i % 2 else -0.03, sweat=1.0)   # shakes the water off his head
k(89, tilt=0, hdx=0.0, eo=0.0, arc=1.0, mo_open=0.6, mo_smile=1.0, mo_teeth=1.0, mo_wide=1.15, brow=0.04, sweat=0.0)        # laughs it off
for i, f in enumerate(range(92, 96, 3)): k(f, mo_open=0.6 if i % 2 == 0 else 0.35, tilt=-6 if i % 2 == 0 else 0)
for g in GULPS:   # every gulp: the jaw drops, then he slaps his knee laughing
    k(g + 3, look=-0.5, eo=1.0, ew=0.8, arc=0.0, mo_open=0.6, mo_smile=0.0, mo_wide=0.6, brow=0.2, brow_lift=0.12, hop=0.04, squash=1.04, tilt=6)
    k(g + 8, eo=0.0, arc=1.0, ew=0.0, mo_open=0.75, mo_smile=1.0, mo_teeth=1.0, mo_wide=1.15, brow=0.04, brow_lift=0.0, hop=0.07, squash=1.06,
      tilt=-9, lean=8, aRx=-0.2, aRy=2.0)
    k(g + 11, hop=0.0, squash=0.97, lean=10, aRy=2.3); k(g + 14, hop=0.04, squash=1.03, lean=6, mo_open=0.5)
    k(g + 18, hop=0.0, squash=1.0, lean=0, tilt=-3, mo_open=0.6, aRx=-0.5, aRy=2.45)
for i, f in enumerate(range(172, 190, 6)): k(f, mo_open=0.55 if i % 2 else 0.35, tilt=-5 if i % 2 else -1, squash=1.03 if i % 2 else 0.99)
k(196, eo=1.0, ew=1.0, mo_open=0.8, mo_wide=0.6, brow=0.25, brow_lift=0.15, hop=0.1, squash=1.08)
k(200, hop=0.0, squash=0.96); k(212, eo=0.0, arc=1.0, ew=0.0, mo_open=0.7, mo_smile=1.0, mo_wide=1.2, brow=0.05, brow_lift=0.0)
# far bank folk (small, but always busy)
FISH_AT = gz3((-19.0, 26.9)); WASH_AT = gz3((-28.2, 31.9))
fx = TR.Toon("fisher", "hand3", 2.15, key, cam, seed=31, root=lambda f: FISH_AT)
wx = TR.Toon("washer", "e4", 2.1, key, cam, seed=37, root=lambda f: WASH_AT)
k = fx.key
k(1, dir=-1, turn=0.75, fL=0, fR=1, aRx=-0.75, aRy=3.2, aLx=-0.55, aLy=3.0, eo=0.5, mo_smile=0.25, look=-0.4, lean=4)
k(48, hop=0.0); k(52, hop=0.2, squash=1.1, eo=1.0, ew=1.0, mo_open=0.6, look=0.6); k(57, hop=0.0, squash=0.96)
for i, f in enumerate(range(60, 233, 9)): k(f, aRx=-0.75 + (0.5 if i % 2 else 0), aRy=3.2 + (2.6 if i % 2 else 0), mo_open=0.6 if i % 2 else 0.3, eo=0.0, arc=1.0, mo_smile=1.0)
k = wx.key
k(1, dir=1, turn=0.0, fL=1, fR=1, aLx=-0.5, aLy=5.1, aRx=0.55, aRy=5.2, eo=0.7, mo_smile=0.2, look=0.3)
for i, f in enumerate(range(4, 233, 8)): k(f, aRx=0.55 + (0.2 if i % 2 else 0.0), aRy=5.2 + (0.15 if i % 2 else 0.0), tilt=-2 if i % 2 else 2)
k(58, eo=1.0, ew=0.8, mo_open=0.5, look=-0.6); k(70, eo=0.0, arc=1.0, mo_smile=1.0, mo_open=0.5)
TOONS = [he, h2, h1, fx, wx]

# HE's pole (f178-233): his hands on it, the tip knocks the nearest barrel (cow D's flank) on "like barrels" (f209/214/219)
POLE = L3.tube_curve("he_pole", S.flat_mat("pole_wood", "#8a6440", 0.8), 0.022, 2)
def belly_pt(f):
    """the top of cow D's swollen flank on the jetty side (+x), from the evaluated mesh"""
    return BELLY.get(f) or BELLY[max(k_ for k_ in BELLY if k_ <= f)] if BELLY else Vector((2.0, 12.0, -0.2))
BELLY = {}
for f in range(170, NF + 1, 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    Pp = np.array([tuple(p) for p in R4.cow_points(COWS[HERO]["arm"], step=3, horns=False)])
    if not len(Pp): continue
    ctr = Pp.mean(0); Fv = np.array([HF.x, HF.y, 0.0]); u_ = np.array([HE_JET.x - ctr[0], HE_JET.y - ctr[1], 0.0]); u_ /= np.linalg.norm(u_)
    band = Pp[np.abs((Pp - ctr) @ Fv) < 0.3]
    i_ = int(np.argmax((band - ctr) @ u_ + 0.6 * band[:, 2])); BELLY[f] = Vector(band[i_])
def pole_ends(f):
    bp = belly_pt(f); tw = (he_root(f) - bp); tw.z = 0; tw.normalize()
    tip_rest = bp + tw * 0.35 + Vector((0, 0, 0.3))
    k_ = sum(bump(fk - 2, fk, fk + 2, f) for fk in (209, 214, 219))
    tip = tip_rest.lerp(bp + tw * 0.02 + Vector((0, 0, 0.01)), k_)
    hold = he_root(f) - tw * 0.25 + Vector((0, 0, 1.05))
    d = (tip - hold); top_ = hold - d.normalized() * 0.55
    return top_, tip
he.grab["R"] = lambda f: pole_ends(f)[0].lerp(pole_ends(f)[1], 0.12)
he.grab["L"] = lambda f: pole_ends(f)[0].lerp(pole_ends(f)[1], 0.38)
for t_ in TOONS: t_.solve(list(range(1, NF + 1)))
log("people keyed + solved")

def hat_in_hand(f):
    if not he.o_hat or not (HE_HAT_HAND[0] <= f <= HE_HAT_HAND[1] + 4): return
    w = 1.0 - smooth(HE_HAT_HAND[1], HE_HAT_HAND[1] + 4, f)
    q = cam.matrix_world.to_quaternion(); hp = he.hands["R"].matrix_world.translation
    held = hp + (q @ Vector((0, 1, 0))) * (0.08 * he.u)
    he.o_hat.location = he.o_hat.location.lerp(held, w)
    he.o_hat.rotation_quaternion = he.o_hat.rotation_quaternion.slerp(q @ Quaternion((0, 0, 1), math.radians(25 * math.sin(f * 0.9))), w)

# ================================================================ per-frame posing of the python-driven things
def wl_frac(pts, wz):
    """arc fraction (0 = mouth) where the straw meets the water"""
    Ls = [0.0]
    for a_, b_ in zip(pts, pts[1:]): Ls.append(Ls[-1] + (b_ - a_).length)
    for k in range(len(pts) - 1):
        za, zb = pts[k].z, pts[k + 1].z
        if (za - wz) * (zb - wz) <= 0 and za != zb:
            u = (za - wz) / (za - zb); return (Ls[k] + u * (Ls[k + 1] - Ls[k])) / max(1e-6, Ls[-1])
    return 1.0
def pose_props(f):
    if not straw_on(HERO, f): RING.show(False)
    wz = water_z(f)
    WOBJ.location.z = wz - RV.Z0
    floats = []; straws = []
    for nm, c in COWS.items():
        P_ = c["plan"]; on = straw_on(nm, f) and not (nm, f) in STRAY; STRAWS[nm].show(on)
        if on:
            pts, tipw = straw_pts(nm, f); bl = gulp_bulge(nm, f)
            if bl is not None and nm == HERO: bl *= wl_frac(pts, water_z(f))   # v4: from the waterline (not the hidden tip) up to the mouth
            STRAWS[nm].pose(pts, bulge=bl, bend_at=0.2, bamp=1.7 if nm == HERO else 0.85)
            if nm == HERO:
                RING.show(bl is not None)
                if bl is not None: RING.pose(pts, bl, 1.0 + 0.25 * math.sin(math.pi * min(1.0, f % 1.0 + 0.5)))
            straws.append((tipw, 0.5 + 0.6 * drank_pulse(f, nm)))
        _, _, _, phs = P_.state(f)
        if phs == "float":
            ctr = P_.state(f)[0]; floats.append((Vector((ctr.x, ctr.y, 0)), 0.35))
    calm = 0.35 + 0.65 * smooth(30, 46, f)
    WAT.set(f, calm, floats, straws)
    camp = cam.matrix_world.translation.copy()
    for s_ in SPL:
        s_.pose(f, wz)
        if not s_.dob.hide_render:   # r6: no drop ever flies into the lens (v1 f67: a big white blob)
            co = np.empty(len(s_.dob.data.vertices) * 3, dtype=np.float32); s_.dob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 6, 3)
            near = np.linalg.norm(co.mean(1) - np.array(camp), axis=1) < 1.6
            if near.any():
                co[near] = np.array([s_.x, s_.y, wz - 1.0], dtype=np.float32); s_.dob.data.vertices.foreach_set("co", co.ravel()); s_.dob.data.update()
    if f >= 176:
        tp, tip = pole_ends(f); L3.set_curve(POLE, [tp, tip]); POLE.hide_render = False
    else: POLE.hide_render = True
    hat_in_hand(f)

# ================================================================ checks
mins = dict(cow_cow=(9, None, 0), cam_cow=(9, None, 0), cow_person=(9, None, 0))
CW = list(COWS)
PEOPLE = {"HE": he_root, "hand2": lambda f: H2_AT, "hand1": lambda f: H1_AT}
for f in range(1, NF + 1):
    D = {}
    for nm in CW:
        ctr, yaw, pitch, phs = COWS[nm]["plan"].state(f)
        F_ = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
        D[nm] = [(ctr + F_ * o, r) for o, r in DISC]
    deep = {nm: (COWS[nm]["plan"].state(f)[3] == "under" and COWS[nm]["plan"].state(f)[0].z + 0.9 < water_z(f) - 0.6) for nm in CW}
    for i, n1 in enumerate(CW):
        for n2 in CW[i + 1:]:
            if deep[n1] or deep[n2]: continue
            g = min((c1 - c2).length - r1 - r2 for c1, r1 in D[n1] for c2, r2 in D[n2])
            if g < mins["cow_cow"][0]: mins["cow_cow"] = (round(g, 3), (n1, n2), f)
    l_, _, _ = cam_q(f)
    for nm in CW:
        g = min((l_ - c1).length - r1 for c1, r1 in D[nm])
        if g < mins["cam_cow"][0]: mins["cam_cow"] = (round(g, 3), nm, f)
    for pn, fn in PEOPLE.items():
        pv = fn(f) + Vector((0, 0, 0.9))
        for nm in CW:
            g = min((pv - c1).length - r1 - 0.3 for c1, r1 in D[nm])
            if g < mins["cow_person"][0]: mins["cow_person"] = (round(g, 3), (pn, nm), f)
CHK["gaps"] = mins
from bpy_extras.object_utils import world_to_camera_view
vis = {"he": 0, "hand1": 0}
for f in range(1, NF + 1):
    sc.frame_set(f)
    for nm_, fn_ in (("he", he_root), ("hand1", lambda f: H1_AT)):
        v_ = world_to_camera_view(sc, cam, fn_(f) + Vector((0, 0, 1.6)))
        if 0.02 < v_.x < 0.98 and 0.02 < v_.y < 0.98 and v_.z > 0: vis[nm_] += 1
CHK["people_in_frame"] = vis
fr_ = {}   # v4 framing check: the hero's projected width / centre, and the camera height above the ground
for f in (94, 100, 126, 153, 175, 196, 200, 212, 233):
    sc.frame_set(f); dg_ = bpy.context.evaluated_depsgraph_get(); bo_ = COWS[HERO]["body"].evaluated_get(dg_)
    mw_ = bo_.matrix_world; P_ = [world_to_camera_view(sc, cam, mw_ @ v.co) for v in list(bo_.data.vertices)[::7]]
    xs_ = [p.x for p in P_]; ys_ = [p.y for p in P_]; l_, _, _ = cam_q(f)
    fr_[f] = dict(w=round(max(xs_) - min(xs_), 2), cx=round((max(xs_) + min(xs_)) / 2, 2), y0=round(min(ys_), 2), y1=round(max(ys_), 2), cy_from_top=round(1 - (max(ys_) + min(ys_)) / 2, 2),
                  cam_above_ground=round(l_.z - RV.ground_z(l_.x, l_.y), 2), cam_above_water=round(l_.z - water_z(f), 2),
                  barrel=round(COWS[HERO]["body"].data.shape_keys.key_blocks["barrel_r6"].value, 2))
    co_ = [mw_ @ v.co for v in list(bo_.data.vertices)[::5]]
    fr_[f]["pile_gap"] = round(min(min(Vector((c.x - p.x, c.y - p.y)).length for c in co_ if c.z > water_z(f) - 1.0) - 0.12 for p in PILES), 2)
    fr_[f]["pile_x"] = [round(world_to_camera_view(sc, cam, Vector((p.x, p.y, water_z(f)))).x, 2) for p in PILES]
    fr_[f]["mouth_xy"] = tuple(round(v, 2) for v in world_to_camera_view(sc, cam, mouth(HERO, f))[:2]); fr_[f]["head_xy"] = tuple(round(v, 2) for v in world_to_camera_view(sc, cam, PRE[HERO][f]["head"])[:2])
    v_he = world_to_camera_view(sc, cam, he_root(f) + Vector((0, 0, 1.6))); fr_[f]["he_xy"] = (round(v_he.x, 2), round(v_he.y, 2))
CHK["framing"] = fr_
STRAY = _stray(); CHK["stray_straws"] = sorted(STRAY); log("STRAY", sorted(STRAY))
if "--dbgstraw" in a:
    for f in (180, 186, 190, 205, 233):
        sc.frame_set(f)
        for nm in COWS:
            if not straw_on(nm, f): continue
            pts, _ = straw_pts(nm, f); P = [world_to_camera_view(sc, cam, q) for q in pts]
            if any(0 <= q.x <= 1 and 0 <= q.y <= 1 and q.z > 0 for q in P):
                log("STRAW", f, nm, [(round(q.x, 2), round(q.y, 2)) for q in P])
    sys.exit(0)
for k_, v_ in fr_.items(): log("FRAME", k_, v_)
log("CHK gaps", mins, "people in frame", CHK["people_in_frame"])
json.dump(CHK, open(os.path.join(HERE, "dbg", "r5_river_checks_%s.json" % TAG), "w"), indent=1, default=str)
if "--simonly" in a:
    log("SIMONLY done"); sys.exit(0)

# ================================================================ render
FACEPNG = TR.paint_faces(TOONS, list(range(1, NF + 1)))
log("faces painted")
if "--facesonly" in a: log("FACESONLY done"); sys.exit(0)   # paint the faces outside the GPU lock
# r6: the sky ONE colour all round (the camera sky was peach toward the sun and blue the other way / overhead)
if sc.world and sc.world.use_nodes:
    for n_ in sc.world.node_tree.nodes:
        if n_.type == "VALTORGB":
            for el in n_.color_ramp.elements: el.color = S.lin("#ffd8b0") if el.position > 0.6 else el.color
        if n_.type == "HUE_SAT": n_.inputs["Saturation"].default_value = 0.55
if "--eevee" in a:   # r6: fast Eevee previews (finals stay on Cycles); volume fog renders as dots in Eevee - dropped
    R4.use_eevee(); sc.render.resolution_percentage = PCT
    if sc.world and sc.world.use_nodes:
        for n_ in sc.world.node_tree.nodes:
            if n_.type == "OUTPUT_WORLD":
                for l_ in list(n_.inputs["Volume"].links): sc.world.node_tree.links.remove(l_)
    for o_ in bpy.data.objects:
        if o_.name.startswith(("haze", "mist")): o_.hide_render = True
    log("EEVEE preview render", sc.render.engine)
def dof_at(f):
    if f <= 36: return Vector((0.2, cam_q(f)[0].y + 7.0, 1.0)), 8.0
    if f <= 80: return Vector((-1.0, 12.5, 0.0)), 8.0
    if f >= 190: return belly_pt(f), 6.0
    return mouth(HERO, f).lerp(Vector((HSPOT.x, HSPOT.y, mouth(HERO, f).z)), 0.4), 5.6
os.makedirs(OUT, exist_ok=True)
for f in FRAMES:
    sc.frame_set(f)
    foc, fst = dof_at(f); l_, q_, n_ = cam_q(f)
    cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.2, (foc - l_).dot(q_ @ Vector((0, 0, -1))))
    def pose_all(f_, sub):
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        pose_props(f_)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
    log("frame %d" % f)
log("DONE")
