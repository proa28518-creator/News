"""01 salted cows r5 - section `scale` (REBUILD_PLAN_V2 rows 35.9-41.6, 41.6-42.9, 42.9-46.8). VO 35.92-46.79 s, 261 frames
(section frame 1 = 35.92 s). Bright morning in the market town (the s2 town set, the BUYER toon).
  "Then they waddled, one by one, onto the big market scale."  f1-118: five barrel-bellied cows waddle single file out of the
      pen, up the ramp and onto the scale deck, the deck sagging and the needle climbing as each one steps on. The camera
      travels along the line of cows (townsfolk behind them pointing and laughing), rises onto the platform, turns and pushes
      into the dial.
  "The scale didn't just tip. It broke."  f118-150: tight on the dial: the needle runs past 2000 and spins round and round,
      the glass bursts - shards, springs, gears, bolts, numbers and the needle fly out past the lens; a big spring BOINGS out.
  "'Fattest herd in the state!' He paid every last cent, shook his hand,"  f150-261: whip left (no smear) to the BUYER going
      crazy (lip-synced), throwing fistfuls of money; he heaves the money sack into HE's arms, flings the last bills, and they
      shake hands over the sack (hands meet and pump) while the camera pulls out into the two-shot. Townsfolk cheer/grab bills.
blender -b --factory-startup -P anim_r5_scale.py -- --out DIR [--samples 8] [--pct 40] [--frames 1-261 | a,b,c] [--simonly]
Flicker lock: fixed seed, no motion blur, no adaptive sampling (sets.render_settings). Shared modules are only imported."""
import bpy, bmesh, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix, Euler
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import toonrig as TR
import r4lib as R4
import r4crowd as RC
import s2lib as L2
import s3lib as L3

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r5_scale_test")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "40"))
NF = 261; F0, F1 = 1, NF
fr = arg("--frames", "%d-%d" % (F0, F1))
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
FPS = 24; T0 = time.time(); TVO = 35.92
TF = list(range(F0, F1 + 1)); KF = list(range(F0 - 6, F1 + 6))
def vf(t): return (t - TVO) * FPS + 1.0
def log(*x): print("[scale %.0fs]" % (time.time() - T0), *x, flush=True)
ease, smoother, lerp = L2.ease, L2.smoother, L2.lerp
def sm(x0, x1, f): return smoother((f - x0) / max(1e-6, x1 - x0))
def bump(fa, fb, fc, f): return sm(fa, fb, f) * (1 - sm(fb, fc, f))
CHK = dict(notes=[])
F_BREAK = 141           # "it broke" (41.66 s = f141.0): the glass bursts
F_SPIN = 119            # "didn't just tip": the needle runs past 2000 and spins
F_WHIP0, F_WHIP1 = 147, 163

# ================================================================ 1. the set (the s2 town cache) and the camera
bpy.ops.wm.read_factory_settings(use_empty=True)
BUILD_CAM = (0.8, 5.5, 1.5)
CACHE = R4.set_cache_path(HERE, "s2_town_set", "v1", BUILD_CAM)
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.use_persistent_data = True; sc.render.resolution_percentage = PCT; sc.render.fps = FPS
sc.frame_start = F0; sc.frame_end = F1
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
cam.location = Vector(BUILD_CAM)
if CACHED: W = dict(key=bpy.data.objects.get(sc.get("r4_key", "")))
else: W = S.SETS["market"](cam=cam); S.one_shadow_check(); R4.save_set_cache(CACHE, W["key"])
key = W["key"] or bpy.data.objects.get("fire_key")
log("set ready")

_yd = bpy.data.objects.get("yard_detail")
_YB = BVHTree.FromPolygons([_yd.matrix_world @ v.co for v in _yd.data.vertices], [p.vertices[:] for p in _yd.data.polygons]) if _yd else None
def gz(x, y):
    if _YB is not None:
        h = _YB.ray_cast(Vector((x, y, 20.0)), Vector((0, 0, -1)), 40.0)
        if h[0] is not None: return h[0].z
    return S.market_gz(x, y) + 0.004
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))

# ---------------------------------------------------------------- the scale's anchors (sets.platform_scale at (0, 0))
SROOT = bpy.data.objects.get("scale"); SZ = SROOT.matrix_world.translation.z if SROOT else gz(0, 0)
HX = -2.2 - 0.9                                  # beam house x
DIAL_C = Vector((HX + 0.262, 0.0, SZ + 2.95))    # dial face centre (the glass dome sits on it, +x)
NEEDLE = bpy.data.objects.get("needle"); NCAP = bpy.data.objects.get("needle_cap")
GLASS = bpy.data.objects.get("dial_glass"); GLINTS = [o for o in bpy.data.objects if o.name.startswith("dial_glint")]
log("scale root z %.3f, dial %s, needle %s" % (SZ, tuple(round(v, 2) for v in DIAL_C), NEEDLE is not None))

# ================================================================ 2. set moves + dressing (our own code; sets.py untouched)
moved = []
arch = bpy.data.objects.get("arch")
if arch:   # the yard entrance arch would stand on the buyer's spot: back it off to the far side, its painted board toward us
    arch.location = Vector((-0.8, -11.0, gz(-0.8, -11.0))); arch.rotation_euler.z = math.pi; moved.append("arch")
for nm in ("tumbleweed1", "tumbleweed4", "tumbleweed6"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True); moved.append("-" + nm)
trough = bpy.data.objects.get("trough")
if trough: trough.location = Vector((-5.2, -8.2, gz(-5.2, -8.2))); trough.rotation_euler.z = 0.25; moved.append("trough")
S.wagon((4.6, -9.6, gz(4.6, -9.6)), rot_z=math.radians(200), load=0.0, name="r5_wagon", paint="#8a3a28")
for k, (bx, by) in enumerate(((-3.3, -8.6), (-2.7, -9.1), (2.6, -8.4))):
    S.asset("barrel_03", (bx, by, gz(bx, by)), k * 0.9, 1.0)
S.asset("dl_ph_models/wooden_crate_01", (3.3, -8.0, gz(3.3, -8.0)), 0.4, 0.6)
S.F.hay((-6.8, -10.5, gz(-6.8, -10.5)), 0.4)
# v2: the -y side of the yard was open desert behind the buyer (the whip and the two-shot looked onto nothing): a second
# row of false-front shops across the street, fronts toward the yard (the sun comes from -x+y, so they shade away from us)
_xs = -17.0
for k, (c, si, w_, h_) in enumerate((("#8a6a4a", 5, 6.5, 4.0), ("#c8a878", 2, 7.0, 4.6), ("#6a7a9a", 0, 6.0, 3.8),
                                       ("#a8584a", 4, 7.5, 5.0), ("#7a8a6a", 3, 6.5, 4.2), ("#d8ccb0", 1, 6.0, 3.6))):
    _cx = _xs + w_ / 2; _cy = -20.0 - (k % 2) * 0.5
    _r = S.facade(_cx, _cy, w_, h_, c, os.path.join(S.TEX, "shop_%d.png" % si), seed=40 + k, rot_z=math.pi, name="r5_shopS%d" % k)
    _r.location.z = gz(_cx, _cy) - 0.05; _xs += w_ + 0.6
moved.append("+6 shops at y -20")
# v3: mid-whip the lens sweeps the -x/-y corner (open desert past the pen fence): three more fronts there, facing +x/+y
for k, (cx, cy, rz, c, si, w_, h_) in enumerate(((-22.0, -9.5, math.pi / 2, "#a8584a", 1, 6.5, 4.4), (-22.4, -16.5, math.pi / 2, "#d8ccb0", 4, 6.0, 3.8),
                                               (-19.5, -21.0, math.pi * 0.75, "#7a8a6a", 0, 6.0, 4.0))):
    _r = S.facade(cx, cy, w_, h_, c, os.path.join(S.TEX, "shop_%d.png" % si), seed=60 + k, rot_z=rz, name="r5_shopW%d" % k)
    _r.location.z = gz(cx, cy) - 0.05
moved.append("+3 shops at -x")
log("set moves", moved)

# ---- the BIG market scale: the deck stretched 1.5x (cows are 3 m long with their barrels; two fit on it, the third on the
# ramp), the ramp and the cross beam slid along with it; the cattle pen moved 1 m back to make room
K_STR = 1.5
def deck_map(x): return K_STR * x + 2.25 * (K_STR - 1) if x <= 2.35 else x + 4.6 * (K_STR - 1)
for nm in ("scale_deck", "scale_iron"):
    o = bpy.data.objects.get(nm)
    if o:
        for v in o.data.vertices: v.co.x = deck_map(v.co.x)
        moved.append("stretch " + nm)
_sh = bpy.data.objects.get("scale_house")
if _sh:   # the cross-beam gantry over the old ramp end stood in front of the lens on the travel: taken off (kept: the beam house)
    _bm = bmesh.new(); _bm.from_mesh(_sh.data)
    bmesh.ops.delete(_bm, geom=[v for v in _bm.verts if v.co.x > 1.0], context="VERTS"); _bm.to_mesh(_sh.data); _bm.free(); moved.append("-gantry")
_fen = bpy.data.objects.get("fence")
if _fen: _fen.location.x += 1.0; moved.append("pen fence +1 m")
DECK_X0, DECK_X1, RAMP_X0, RAMP_X1 = -2.3, deck_map(2.3), deck_map(2.45), deck_map(3.82)
XC, XH = (-2.25 + deck_map(2.25)) / 2, (deck_map(2.25) + 2.25) / 2
log("deck x %.2f..%.2f, ramp %.2f..%.2f" % (DECK_X0, DECK_X1, RAMP_X0, RAMP_X1))
# ---- the deck sag shape key (planks only; the side and end beams hold)
DECK = bpy.data.objects.get("scale_deck")
SAG_MAX = 0.17
if DECK:
    if DECK.data.shape_keys is None: DECK.shape_key_add(name="Basis")
    kb = DECK.shape_key_add(name="sag", from_mix=False); kb.slider_max = 2.0
    for i, v in enumerate(DECK.data.vertices):
        c_ = v.co
        if c_.z >= 0.265 and -2.2 <= c_.x <= deck_map(2.21) and abs(c_.y) <= 1.305:
            u = (c_.x - XC) / XH; kb.data[i].co = c_ + Vector((0, 0, -SAG_MAX * max(0.0, 1 - u * u) ** 1.5))
    SAGK = kb
else: SAGK = None
def floor_h(x):
    """deck/ramp top above the scale root at x (no sag)"""
    if x <= DECK_X1 + 0.05: return 0.33 if x >= DECK_X0 else 0.0
    if x <= RAMP_X1 + 0.12: return min(0.33, 0.33 - 0.045 * (x - RAMP_X0) / 0.25)
    return 0.0
def sag_at(x, s): u = (x - XC) / XH; return SAG_MAX * s * max(0.0, 1 - u * u) ** 1.5 if abs(u) < 1 else 0.0

# ================================================================ 3. the cows: five barrels, single file, heading -x
COWS = []
NAMES = ("A", "B", "C", "D", "E"); SEEDS = (3, 1, 6, 2, 8)
for nm, sd in zip(NAMES, SEEDS):
    arm = TC.make_cow(seed=sd, at=(30 + len(COWS) * 4, -40, 0), yaw=math.pi, action="Walk", frame=1, bloat=1.0, scale=TC.COW_SCALE)
    COWS.append(dict(name=nm, arm=arm, seed=sd, body=L3.cow_body(arm)))
bpy.context.view_layer.update()
def heading_of(arm):
    hd = arm.matrix_world @ arm.pose.bones["Head"].tail; tl = arm.matrix_world @ arm.pose.bones["Tail1"].head
    return math.atan2(hd.y - tl.y, hd.x - tl.x)
for c in COWS:   # face exactly -x
    top = R4.top_of(c["arm"]); top.rotation_euler.z += math.pi - heading_of(c["arm"]); bpy.context.view_layer.update()
    c["top"] = top; c["E0"] = top.rotation_euler.copy()
ref = COWS[0]["arm"]; R4.top_of(ref).location = Vector((0, -40, 0)); bpy.context.view_layer.update()
DISC = RC.cow_footprint(ref, math.pi)
BACK = min(o - r for o, r in DISC); FRONT = max(o + r for o, r in DISC); LF = FRONT - BACK
_bb = [c["body"].matrix_world @ Vector(b) for b in c["body"].bound_box] if False else None
body0 = COWS[0]["body"]; Wd = [body0.matrix_world @ Vector(b) for b in body0.bound_box]
CW = max(p.y for p in Wd) - min(p.y for p in Wd)
log("cow footprint front %.2f back %.2f length %.2f width %.2f" % (FRONT, BACK, LF, CW))
SP = LF + 0.2
XF = -2.10 + FRONT                     # the lead cow's muzzle stops 10 cm short of the deck's end beam
for i, c in enumerate(COWS):
    c["xe"] = XF + i * SP
# start offsets and walk windows: "one by one"
PLAN = {"A": (2.0, 1, 46), "B": (2.3, 8, 62), "C": (2.4, 20, 82), "D": (2.6, 36, 104), "E": (3.0, 58, 126)}
def walk_frac(u):   # trapezoid speed: 22 % ramps
    u = max(0.0, min(1.0, u)); r = 0.22; vmax = 1.0 / (1 - r)
    if u < r: return 0.5 * vmax * u * u / r
    if u > 1 - r: return 1.0 - 0.5 * vmax * (1 - u) ** 2 / r
    return 0.5 * vmax * r + vmax * (u - r)
def cow_x(c, f):
    D_, fs, fe = PLAN[c["name"]]; return c["xe"] + D_ * (1.0 - walk_frac((f - fs) / (fe - fs)))
QOK = True
for f in KF:
    for i in range(1, len(COWS)):
        if cow_x(COWS[i], f) - cow_x(COWS[i - 1], f) < SP - 1e-3: QOK = False; CHK["notes"].append("queue f%d %s" % (f, COWS[i]["name"]))
CHK["queue_ok"] = QOK; log("queue ok", QOK, "final x", [round(c["xe"], 2) for c in COWS])

# weight on the scale -> deck sag and needle
def on_scale(x):   # fraction of a cow's body over the deck/ramp (x = centre; body spans x+BACK..x+FRONT reversed since heading -x)
    lo, hi = x - FRONT, x - BACK; a_, b_ = max(lo, DECK_X0), min(hi, RAMP_X1 + 0.1); return max(0.0, b_ - a_) / (hi - lo)
def weight(f): return sum(on_scale(cow_x(c, f)) for c in COWS)
def spring_track(target, frames, k=0.22, d=0.68):
    out = {}; x = target(frames[0]); v = 0.0
    for f in frames:
        v = v * d + (target(f) - x) * k; x += v; out[f] = x
    return out
SAGT = spring_track(lambda f: 0.3 * weight(f) + (0.75 if f >= F_BREAK else 0.0), KF, 0.3, 0.6)
def sag_val(f): return SAGT[max(KF[0], min(KF[-1], int(round(f))))]
if SAGK:
    for f in KF: SAGK.value = sag_val(f); SAGK.keyframe_insert("value", frame=f)
def deck_z(x, f):
    s_ = sag_val(f); return SZ + (floor_h(x - 0.62) + floor_h(x + 0.62)) / 2 - (sag_at(x - 0.62, s_) + sag_at(x + 0.62, s_)) / 2
def deck_pitch(x, f):   # nose-up angle (heading -x: the front hooves at x - 0.62)
    s_ = 0.35 * sag_val(f); zf = floor_h(x - 0.62) - sag_at(x - 0.62, s_); zb = floor_h(x + 0.62) - sag_at(x + 0.62, s_)
    return math.atan2(zf - zb, 1.24)

# ---- bake: walk gait phase by distance, idle when stopped, full rotation (waddle roll + deck pitch)
def bake_cow(c, ph0):
    arm = c["arm"]; top = c["top"]; E0 = c["E0"]
    gv, _ = L3.walk_gait_v(arm, "Walk"); c["gv"] = gv
    ag, ab = R4.cow_act("Walk"), R4.cow_act("Idle"); af0, af1 = ag.frame_range; Lc = af1 - af0; c["Lc"] = Lc
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if ab:
        tb = ad.nla_tracks.new(); sb = tb.strips.new("base", 1, ab); sb.repeat = 40; sb.frame_start = 1 - (c["seed"] * 7) % 40
    tr = ad.nla_tracks.new(); st = tr.strips.new("walk", 1, ag); st.repeat = max(1.0, (NF + 20) / Lc + 4); st.blend_in = 0; st.blend_out = 0
    st.use_animated_time = True; st.use_animated_influence = True
    ph = ph0 % Lc; pph = ph; prev = None; dist = 0.0; stride = Lc * gv; wk = 0.0
    shp = c["body"].data.shape_keys; kbl = shp.key_blocks.get("bloat") if shp else None
    if kbl: kbl.slider_max = 1.4
    c["track"] = {}
    rr = random.Random(c["seed"])
    for f in KF:
        x = cow_x(c, f); spd = abs(cow_x(c, f + 1) - cow_x(c, f - 1)) / 2.0
        wk += (min(1.0, spd / 0.012) - wk) * 0.35
        dist += abs(x - (prev if prev is not None else x))
        sway = math.sin(2 * math.pi * dist / max(0.2, stride) + c["seed"])
        roll = 0.075 * wk * sway + 0.02 * (1 - wk) * math.sin(f / 9.0 + c["seed"])      # waddle
        yv = 0.035 * wk * sway + 0.01 * (1 - wk) * math.sin(f / 13.0 + c["seed"] * 2)
        yaw = 0.05 * wk * math.sin(2 * math.pi * dist / max(0.2, stride) + c["seed"] + 0.8) + 0.035 * (1 - wk) * math.sin(f / 17.0 + c["seed"])
        lurch = -0.05 * bump(F_BREAK - 1, F_BREAK + 1, F_BREAK + 6, f)
        z = deck_z(x, f) + 0.012 * wk * abs(math.cos(2 * math.pi * dist / max(0.2, stride) + c["seed"])) + lurch
        pitch = deck_pitch(x, f)
        top.location = Vector((x, yv, z)); top.keyframe_insert("location", frame=f)
        Mw = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-roll, 3, "X") @ Matrix.Rotation(pitch, 3, "Y") @ E0.to_matrix()
        top.rotation_euler = Mw.to_euler("XYZ", E0); top.keyframe_insert("rotation_euler", frame=f)
        if prev is not None:
            ph += abs(x - prev) / max(1e-4, gv)
            if math.floor(ph / Lc) > math.floor(pph / Lc):
                kL = math.floor(ph / Lc) * Lc; tw = f - 1 + (kL - pph) / max(1e-6, ph - pph)
                st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002)
                st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
        st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
        st.influence = min(1.0, wk * 1.3); st.keyframe_insert("influence", frame=f)
        if kbl:   # the barrel belly jiggles with each step, and slops at the break
            kbl.value = 1.0 + 0.07 * wk * math.sin(4 * math.pi * dist / max(0.2, stride) + c["seed"]) + 0.06 * bump(F_BREAK - 1, F_BREAK + 2, F_BREAK + 9, f) * math.cos((f - F_BREAK) * 1.3)
            kbl.keyframe_insert("value", frame=f)
        c["track"][f] = (Vector((x, yv, z)), wk)
        prev = x; pph = ph
    for fc in getattr(ad.nla_tracks[-1].strips[0], "fcurves", []):
        if fc.data_path == "strip_time":
            for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
for i, c in enumerate(COWS): bake_cow(c, (0.0, 9.0, 17.0, 5.0, 13.0)[i])
# head acting: every cow alive - bobbing with the waddle, chewing, looking round at the crowd, the startle at the break
for i, c in enumerate(COWS):
    top = c["top"]; top.location = c["track"][1][0]; bpy.context.view_layer.update()
    ctl = R4.head_ctl(c["arm"], c["seed"]); ctl.rotation_mode = "XYZ"; c["ctl"] = ctl
    for o in bpy.data.objects:
        if o.name.startswith("cow%d_" % c["seed"]) and "tongue" in o.name: o.hide_render = True
    rr = random.Random(c["seed"] * 3 + 1); ph = rr.uniform(0, 6.28)
    looks = sorted(rr.sample(range(10, NF, 6), 7))
    for f in KF:
        wk = c["track"][f][1]
        pitch = -0.06 + 0.04 * wk * math.sin(f * 0.75 + ph) + 0.02 * math.sin(f / 11.0 + ph)
        roll = 0.03 * math.sin(f / 7.0 + ph); yaw = 0.06 * math.sin(f / 19.0 + ph * 1.7)
        for lf in looks:   # head turns toward the townsfolk (+y = the cow's right when heading -x -> negative yaw)
            yaw += (-0.32 if (lf // 6) % 2 else 0.22) * bump(lf, lf + 4, lf + 14, f)
        yaw += 0.05 * math.sin(f * 0.9 + ph) * (1 - wk)          # chewing cud
        pitch += 0.32 * bump(F_BREAK - 1, F_BREAK + 2, F_BREAK + 16, f)   # the startle: heads up
        roll += 0.12 * math.sin((f - F_BREAK) * 1.1) * bump(F_BREAK, F_BREAK + 3, F_BREAK + 14, f)
        ear = 0.25 * bump(F_BREAK - 1, F_BREAK + 1, F_BREAK + 10, f) + 0.12 * max(0.0, math.sin(f / 5.0 + ph)) ** 8
        ctl.location = (pitch, roll, yaw); ctl.keyframe_insert("location", frame=f)
        ctl.rotation_euler = (ear, 0, 0); ctl.keyframe_insert("rotation_euler", frame=f)
log("cows baked: gait v %.4f, Lc %d" % (COWS[0]["gv"], COWS[0]["Lc"]))

# ================================================================ 4. the camera: one move per beat, then the whip and the two-shot
BUY_XY = Vector((-0.30, -4.85)); HE_XY = Vector((-1.45, -4.88))
SHAKE = Vector((-0.945, -4.78, 0.0))
def V(*x): return Vector(x)
# (frame, loc, at, lens, stop, slerp-into-this-key)
CK = [(1, V(6.10, -2.75, 2.55), V(4.40, 0.35, 0.95), 22.0, False, False),
      (40, V(4.30, -2.70, 2.58), V(2.60, 0.35, 1.00), 22.0, False, False),
      (78, V(2.10, -2.55, 2.62), V(0.40, 0.35, 1.10), 23.0, False, False),
      (98, V(0.70, -2.00, 2.60), V(-2.30, 0.00, 2.45), 27.5, False, False),
      (118, V(-0.80, 0.04, SZ + 2.95), DIAL_C + V(0, 0, 0), 30.0, True, False),
      (F_WHIP0, V(-0.92, 0.05, SZ + 2.95), DIAL_C + V(0, 0, 0), 30.0, True, False),
      (F_WHIP1, V(-0.50, -1.95, 1.95), V(-0.45, -4.85, 1.42), 30.0, True, True),
      (198, V(-0.40, -2.95, 1.62), V(-0.45, -4.85, 1.40), 34.0, True, False),
      (216, V(-0.78, -2.62, 1.66), V(-0.86, -4.85, 1.27), 29.0, False, False),   # v2: centred between the two men for the bag catch
      (238, V(-0.97, -2.02, 1.70), V(-0.97, -4.85, 1.10), 24.0, True, False),
      (NF + 6, V(-0.99, -1.97, 1.71), V(-0.97, -4.85, 1.10), 23.8, True, False)]
class Path5:
    """Hermite through keys (Catmull-Rom tangents; zero tangent on 'stop' keys = land and hold). Look direction from the
    Hermite at-point, except segments flagged slerp (the whip) turn at an eased even angular rate."""
    def __init__(self, K): self.K = K
    def _tan(self, j, c):
        K = self.K
        if K[j][4]: return (K[j][c] - K[j][c]) * 0.0 if c != 3 else 0.0
        if j == 0: return (K[1][c] - K[0][c]) / (K[1][0] - K[0][0])
        if j == len(K) - 1: return (K[j][c] - K[j - 1][c]) / (K[j][0] - K[j - 1][0])
        return (K[j + 1][c] - K[j - 1][c]) / (K[j + 1][0] - K[j - 1][0])
    def at(self, f):
        K = self.K
        if f <= K[0][0]: return K[0][1].copy(), K[0][2].copy(), K[0][3]
        if f >= K[-1][0]: return K[-1][1].copy(), K[-1][2].copy(), K[-1][3]
        i = max(j for j in range(len(K) - 1) if K[j][0] <= f)
        t0, t1 = K[i][0], K[i + 1][0]; h = t1 - t0; u = (f - t0) / h
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        o = [K[i][c] * h00 + self._tan(i, c) * (h10 * h) + K[i + 1][c] * h01 + self._tan(i + 1, c) * (h11 * h) for c in (1, 2, 3)]
        l_, a_, n_ = o
        if K[i + 1][5]:   # the whip: even angular sweep, eased both ends, no overshoot
            us = smoother(u); l_ = K[i][1].lerp(K[i + 1][1], us)
            q0 = (K[i][2] - K[i][1]).to_track_quat("-Z", "Y"); q1 = (K[i + 1][2] - K[i + 1][1]).to_track_quat("-Z", "Y")
            d0 = (K[i][2] - K[i][1]).length; d1 = (K[i + 1][2] - K[i + 1][1]).length
            a_ = l_ + (q0.slerp(q1, us) @ Vector((0, 0, -1))) * lerp(d0, d1, us); n_ = lerp(K[i][3], K[i + 1][3], us)
        return l_, a_, n_
PATH = Path5(CK)
def shake(f):   # the burst's impact jolt (a few cm, decaying - no smear)
    if f < F_BREAK or f > F_BREAK + 10: return Vector((0, 0, 0))
    k_ = math.exp(-(f - F_BREAK) / 3.0); return Vector((0, 0.025 * math.sin((f - F_BREAK) * 2.7), 0.02 * math.sin((f - F_BREAK) * 3.9 + 1))) * k_
def cam_at(f):
    l_, a_, n_ = PATH.at(f); s_ = shake(f); return l_ + s_, a_ + s_ * 0.6, n_
for f in KF:
    l_, a_, n_ = cam_at(f)
    cam.location = l_; cam.rotation_quaternion = (a_ - l_).to_track_quat("-Z", "Y"); cam.data.lens = n_
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
log("camera keyed")

# ================================================================ 5. sky time-lapse (dawn -> bright morning), DOF
SKYROT = None; w = sc.world
if w and w.use_nodes:
    N = w.node_tree.nodes; LKS = w.node_tree.links
    env = next((n for n in N if n.type == "TEX_ENVIRONMENT"), None)
    if env:
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc = next(n for n in N if n.type == "TEX_COORD"); LKS.new(tc.outputs["Generated"], mp2.inputs["Vector"]); LKS.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: LKS.new(env2.outputs["Color"], lk.to_socket)
        R0 = mp2.inputs["Rotation"].default_value[2]
        def rate(f): return 1.4 + (16.0 - 1.4) * (1.0 - smoother((f - 1.0) / 46.0))   # deg/s: the clouds settle after the glide
        def sky_angle(f):
            n = max(1, int(abs(f) * 2)); return sum(rate(f * (i + 0.5) / n) * f / n / FPS for i in range(n))
        def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0 + math.radians(sky_angle(f))
FOC = {}
def dof_at(f):
    l_, a_, n_ = cam_at(f); fwd = (a_ - l_).normalized()
    if f < 100: tgt = Vector((lerp(2.0, -0.6, sm(1, 98, f)), 0.0, SZ + 1.0)); fst = 8.0
    elif f < F_WHIP0 + 4: tgt = DIAL_C; fst = 5.6
    elif f < 205: tgt = Vector((BUY_XY.x, BUY_XY.y, 1.5)); fst = 6.0
    else: tgt = Vector((SHAKE.x, SHAKE.y, 1.3)); fst = 7.0
    return max(0.3, (tgt - l_).dot(fwd)), fst

# ================================================================ 6. the burst: needle, glass, springs, gears, numbers, sparks
def mat(name, hexc, rough=0.5, metal=0.0, emit=0.0, coat=0.0):
    return bpy.data.materials.get(name) or S.flat_mat(name, hexc, rough, emit=emit, metal=metal, coat=coat)
M_BRASS = mat("r5s_brass", "#c89a48", 0.28, 1.0, coat=0.4); M_STEEL = mat("r5s_steel", "#a0a2aa", 0.3, 1.0)
M_IRON = mat("r5s_iron", "#3a3634", 0.55, 0.6); M_SPARK = mat("r5s_spark", "#ffc060", 0.5, emit=14.0)
M_GLASS = bpy.data.materials.new("r5s_glass"); M_GLASS.use_nodes = True
_b = M_GLASS.node_tree.nodes["Principled BSDF"]; _b.inputs["Roughness"].default_value = 0.02; _b.inputs["Transmission Weight"].default_value = 0.85
_b.inputs["IOR"].default_value = 1.45; _b.inputs["Coat Weight"].default_value = 1.0; _b.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1)
def gear_obj(name, R, teeth, th):
    n = teeth * 4; pts = []
    for k in range(n):
        an = 2 * math.pi * k / n; r_ = R * (1.22 if k % 4 in (1, 2) else 1.0); pts.append((r_ * math.cos(an), r_ * math.sin(an)))
    hole = [(0.32 * R * math.cos(2 * math.pi * k / n), 0.32 * R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    vs = [(x, y, th / 2) for x, y in pts] + [(x, y, -th / 2) for x, y in pts] + [(x, y, th / 2) for x, y in hole] + [(x, y, -th / 2) for x, y in hole]
    fs = []
    for k in range(n):
        k2 = (k + 1) % n
        fs.append((k, k2, n + k2, n + k)); fs.append((2 * n + k, 3 * n + k, 3 * n + k2, 2 * n + k2))
        fs.append((k, 2 * n + k, 2 * n + k2, k2)); fs.append((n + k, n + k2, 3 * n + k2, 3 * n + k))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(M_BRASS)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); TC.add_ink(o, 0.006); return o
def spring_obj(name, r, L_, turns, wire, m=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = wire; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); N_ = int(turns * 16); sp.points.add(N_ - 1)
    for i in range(N_):
        t = i / (N_ - 1); an = t * 2 * math.pi * turns; sp.points[i].co = (r * math.cos(an), r * math.sin(an), t * L_, 1)
    cu.materials.append(m or M_STEEL); o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); return o
def shard_obj(name, rr):
    r_ = rr.uniform(0.035, 0.11); me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (r_, rr.uniform(-r_, r_) * 0.4, 0), (rr.uniform(0, r_), r_ * rr.uniform(0.6, 1.2), 0)], [], [(0, 1, 2)])
    me.materials.append(M_GLASS); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.visible_shadow = False; return o
PARTS = []   # dict(o, p0, v0, w (axis*rad/s), q0, f0, s)
rb = random.Random(141)
CAM_B = cam_at(F_BREAK + 3)[0]
def aim_v(p0, miss, T_):
    """velocity that carries p0 to (camera + miss) in T_ seconds against gravity"""
    tgt = CAM_B + miss; return (tgt - p0) / T_ + Vector((0, 0, 4.905 * T_))
def add_part(o, p0, v0, f0, spin=8.0, s=1.0):
    ax = Vector((rb.uniform(-1, 1), rb.uniform(-1, 1), rb.uniform(-1, 1))).normalized()
    o.rotation_mode = "QUATERNION"; q0 = Quaternion(Vector((rb.uniform(-1, 1), rb.uniform(-1, 1), rb.uniform(-1, 1))).normalized(), rb.uniform(0, 6.28))
    PARTS.append(dict(o=o, p0=p0.copy(), v0=v0.copy(), w=ax * spin, q0=q0, f0=f0, s=s)); o.scale = (s, s, s); o.hide_render = True
def ring_pt(r_):
    an = rb.uniform(0, 6.28); return DIAL_C + Vector((0.06, r_ * math.cos(an), r_ * math.sin(an)))
def miss_vec(lo, hi):
    an = rb.uniform(0, 6.28); r_ = rb.uniform(lo, hi); return Vector((0, r_ * math.cos(an), r_ * math.sin(an) * 0.8))
for k in range(26):                              # glass shards
    p0 = ring_pt(rb.uniform(0.05, 0.68)); p0.x += 0.05
    add_part(shard_obj("r5s_shard%d" % k, rb), p0, aim_v(p0, miss_vec(0.25, 1.4), rb.uniform(0.22, 0.42)), F_BREAK + rb.choice((0, 0, 1)), rb.uniform(10, 22))
for k in range(5):                               # gears
    g = gear_obj("r5s_gear%d" % k, rb.uniform(0.05, 0.12), rb.choice((10, 12, 14)), 0.02); p0 = ring_pt(rb.uniform(0.0, 0.4))
    add_part(g, p0, aim_v(p0, miss_vec(0.3, 0.9), rb.uniform(0.28, 0.45)), F_BREAK + rb.choice((0, 1, 2)), rb.uniform(6, 14))
for k in range(4):                               # small coil springs
    s_ = spring_obj("r5s_spring%d" % k, 0.035, rb.uniform(0.12, 0.2), 6, 0.006); p0 = ring_pt(rb.uniform(0.0, 0.45))
    add_part(s_, p0, aim_v(p0, miss_vec(0.3, 1.0), rb.uniform(0.25, 0.4)), F_BREAK + rb.choice((0, 1, 2)), rb.uniform(6, 12))
NUMS = ("1200", "2000", "400", "LBS", "1600", "800", "600")
for k, t_ in enumerate(NUMS):                    # the painted numbers peel off the face and fly at the lens
    o = S.text_mesh(t_, 0.15 if t_ != "LBS" else 0.2, (0, 0, 0), (0, 0, 0), "#1a1410", 0.012); o.name = "r5s_num%d" % k
    an_ = 2 * math.pi * k / len(NUMS) + 0.4; p0 = DIAL_C + Vector((0.06, 0.48 * math.cos(an_), 0.48 * math.sin(an_)))
    add_part(o, p0, aim_v(p0, miss_vec(0.28, 0.75), rb.uniform(0.3, 0.5)), F_BREAK + 1 + k % 3, rb.uniform(2.5, 5.0))
    PARTS[-1]["face"] = True
for k in range(10):                              # bolts
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.014, depth=0.05); o = bpy.context.active_object; o.name = "r5s_bolt%d" % k; o.data.materials.append(M_IRON)
    p0 = ring_pt(rb.uniform(0.6, 0.78)); add_part(o, p0, aim_v(p0, miss_vec(0.4, 1.5), rb.uniform(0.2, 0.4)), F_BREAK + rb.choice((0, 1)), rb.uniform(10, 25))
for k in range(16):                              # sparks
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.01); o = bpy.context.active_object; o.name = "r5s_spark%d" % k; o.data.materials.append(M_SPARK)
    o.visible_shadow = False; p0 = ring_pt(rb.uniform(0.0, 0.3))
    add_part(o, p0, aim_v(p0, miss_vec(0.5, 1.6), rb.uniform(0.12, 0.25)), F_BREAK, 0.0)
# the needle itself and its brass cap leave the dial too
NEEDLE_P0 = (NEEDLE.matrix_world.translation.copy() if NEEDLE else DIAL_C)
NEEDLE_L0 = NEEDLE.location.copy() if NEEDLE else None
if NEEDLE:
    NEEDLE.rotation_mode = "XYZ"; NEEDLE_PART = dict(o=NEEDLE, p0=NEEDLE_P0, v0=aim_v(NEEDLE_P0, Vector((0, 0.35, 0.3)), 0.33), f0=F_BREAK, w=Vector((0.3, 1.0, 0.2)).normalized() * 30.0)
# the big boing spring that pops out of the dial's middle and stays, wobbling
BIG = spring_obj("r5s_bigspring", 0.075, 0.6, 9, 0.012)
BIG.rotation_mode = "QUATERNION"; BIG.hide_render = True
CRACK = S.plane("r5s_crack", 1.5, 1.5, S.image_mat("r5s_crack_m", os.path.join(HERE, "tex", "dial_crack.png"), 0.05, alpha=True, coat=1.0),
                (DIAL_C.x + 0.014, DIAL_C.y, DIAL_C.z), (0, 0, math.pi / 2))
CRACK.visible_shadow = False; CRACK.hide_render = True
# needle value: climbing with each cow, a spring wobble on each step-on, then past the stop and spinning
A0, A1 = math.radians(225), math.radians(-45)
NV = spring_track(lambda f: min(1950.0, 640.0 * weight(f)), KF, 0.25, 0.7)
def needle_angle(f):
    v = NV[max(KF[0], min(KF[-1], int(f)))]
    a_ = A0 + (A1 - A0) * v / 2000.0
    if f >= F_SPIN - 6:   # shoving past 2000, then round and round, faster and faster
        u = (f - (F_SPIN - 6)) / (F_BREAK - (F_SPIN - 6)); a_ -= (2 * math.pi * 4.2) * (u ** 2.2) + math.radians(18) * sm(F_SPIN - 6, F_SPIN, f)
    return a_
def part_state(P_, f):
    t = (f - P_["f0"]) / FPS; p = P_["p0"] + P_["v0"] * t; p.z -= 4.905 * t * t
    return p, t
def place_burst(f):
    on = f >= F_BREAK
    if GLASS: GLASS.hide_render = on
    for o in GLINTS: o.hide_render = on
    CRACK.hide_render = not on
    for P_ in PARTS:
        if f < P_["f0"]: P_["o"].hide_render = True; continue
        p, t = part_state(P_, f); P_["o"].hide_render = t > 1.5
        P_["o"].location = p
        if P_.get("face"):   # numbers stay roughly readable: they face the lens and tumble a little
            q_ = cam.matrix_world.to_quaternion() @ Quaternion((0, 0, 1), P_["w"].x * t * 0.4)
            P_["o"].rotation_quaternion = q_ @ Quaternion((1, 0, 0), 0.6 * math.sin(t * P_["w"].y))
        else:
            P_["o"].rotation_quaternion = Quaternion(P_["w"].normalized(), P_["w"].length * t) @ P_["q0"] if P_["w"].length > 0 else P_["q0"]
    if NEEDLE:
        if f < F_BREAK:
            NEEDLE.location = NEEDLE_L0; NEEDLE.rotation_euler = Euler((0, -needle_angle(f), math.pi / 2), "XYZ"); NEEDLE.hide_render = False
        else:
            t = (f - F_BREAK) / FPS; p = NEEDLE_P0 + NEEDLE_PART["v0"] * t; p.z -= 4.905 * t * t
            Mw = Matrix.Translation(p) @ Quaternion(NEEDLE_PART["w"].normalized(), NEEDLE_PART["w"].length * t).to_matrix().to_4x4() @ Euler((0, -needle_angle(F_BREAK - 0.01), math.pi / 2), "XYZ").to_matrix().to_4x4()
            NEEDLE.matrix_world = Mw; NEEDLE.hide_render = t > 1.2
    if NCAP: NCAP.hide_render = on
    # BOING: out in 3 frames (overshoot to 1.35 long), then a damped wobble and length bounce
    if f < F_BREAK: BIG.hide_render = True
    else:
        t = f - F_BREAK; BIG.hide_render = False
        ln = 1.0 + 0.35 * math.exp(-t / 9.0) * math.cos(t * 0.95) if t >= 3 else 1.35 * smoother(t / 3.0) + 0.02
        wy = 0.42 * math.exp(-t / 14.0) * math.sin(t * 0.62); wz = 0.3 * math.exp(-t / 16.0) * math.sin(t * 0.47 + 1.0)
        q_ = Quaternion((0, 0, 1), wz) @ Quaternion((0, 1, 0), math.pi / 2 + wy)
        BIG.location = DIAL_C + Vector((0.02, 0, 0)); BIG.rotation_quaternion = q_; BIG.scale = (1.0, 1.0, max(0.05, ln))
log("burst parts", len(PARTS))

# ================================================================ 7. the people
TOONS = []
def toon(name, role, h, root, seed):
    t_ = TR.Toon(name, role, h, key, cam, seed=seed, root=root); TOONS.append(t_); return t_
def const_root(xy):
    P_ = gz3(xy); return (lambda f, P_=P_: P_.copy())
def stand_feet(t_, rootf, half=0.13, side=Vector((1, 0, 0))):
    t_.plant["L"] = (lambda f, r=rootf: r(f) - side * half); t_.plant["R"] = (lambda f, r=rootf: r(f) + side * half)
def walker(steps, start):
    def fn(f):
        cur = start
        for (fl, fd, tgt, arc) in steps:
            if f < fl: return cur
            if f < fd:
                t = (f - fl) / (fd - fl); e = t * t * (3 - 2 * t); p = cur.lerp(tgt, e); p.z += arc * math.sin(math.pi * t); return p
            cur = tgt
        return cur
    return fn
def hops(t_, beats, amp=0.12, sq=0.08):
    for fb in beats:
        t_.key(fb - 3, hop=0.0, squash=1.0 - sq); t_.key(fb, hop=amp, squash=1.0 + sq); t_.key(fb + 3, hop=0.0, squash=1.0 - sq * 0.6); t_.key(fb + 5, squash=1.0)

# ---- THE BUYER (posh, top hat): the take, the yell, the money fistfuls, the sack, the last bills, the handshake
def buy_xy(f):
    if f <= 236: return BUY_XY.copy()
    return BUY_XY.lerp(Vector((-0.44, -4.83)), sm(236, 241, f))
def buyer_root(f): return gz3(buy_xy(f))
BUY = toon("buyer", "buyer", 1.95, buyer_root, 7)
BST = {"L": [], "R": []}
for s_, (fa, fb_) in (("R", (236, 239)), ("L", (238, 241))):
    p = buy_xy(fb_ + 1); BST[s_].append((fa, fb_, gz3((p.x + (-0.12 if s_ == "L" else 0.12), p.y)), 0.07))
BUY.plant["L"] = walker(BST["L"], gz3((BUY_XY.x - 0.12, BUY_XY.y))); BUY.plant["R"] = walker(BST["R"], gz3((BUY_XY.x + 0.12, BUY_XY.y)))
K = BUY.key
GLEE = dict(eo=0.6, ew=0.0, arc=0.6, mo_open=0.25, mo_smile=1.0, mo_wide=1.3, mo_teeth=1.0, mo_asym=0.2, brow=-0.05, brow_lift=0.3)
K(KF[0], pL=1, pR=1, dir=1, turn=0.3, fL=1, fR=1, eL=1, eR=1, aLx=-0.95, aLy=3.1, aRx=0.95, aRy=3.1, lean=0, look=0.6, tilt=-6,
  eo=0.7, arc=0.3, mo_smile=0.7, mo_wide=1.05, mo_teeth=0.4, mo_asym=0.4, brow=-0.08, brow_lift=0.1)
for i, f in enumerate(range(KF[0], 140, 5)):   # (off screen) on his toes, rubbing the wads, watching the dial climb
    K(f, hop=0.05 if i % 2 else 0.0, aLx=-0.7 if i % 2 else -0.95, aRx=0.7 if i % 2 else 0.95, tilt=-6 + (3 if i % 2 else -2))
K(140, aLx=-0.8, aLy=3.2, aRx=0.8, aRy=3.2, hop=0.0, squash=1.0)
# the BREAK (f141): the take - he leaps, hat pops, eyes huge, mouth an O; then explodes into glee
K(141, hop=0.06, squash=1.04, eo=1.0, ew=0.5, mo_open=0.3, brow=0.2); K(144, hop=0.0, squash=0.97)
K(151, hop=0.0, squash=0.92)
K(154, hop=0.32, squash=1.14, hat_lift=0.5, hat_tilt=10, eo=1.0, ew=1.0, arc=0.0, mo_open=0.95, mo_wide=0.5, mo_smile=-0.1, mo_teeth=0.0, brow=0.35,
  brow_lift=0.4, lean=-10, aLx=-1.5, aLy=4.6, aRx=1.5, aRy=4.6)
K(156, hop=0.2, hat_lift=0.4); K(158, hop=-0.03, squash=0.9, hat_lift=0.05, hat_tilt=-3)
K(159, hop=0.0, squash=1.02, hat_lift=0.0, hat_tilt=0.0, lean=6, aLx=-0.8, aLy=2.6, aRx=0.8, aRy=2.6)
K(160, **GLEE); K(160, red=0.125, look=0.2, tilt=-10)
# "Fattest herd in the state!" (f162-196, lip-synced): five fistful throws, alternating hands, a hop on each
THROWS = [(164, "R"), (171, "L"), (178, "R"), (185, "L"), (192, "R"), (222, "L"), (230, "L")]
for f, s_ in THROWS[:5]:
    sg = 1 if s_ == "R" else -1
    K(f - 3, **{"a%sx" % s_: 0.65 * sg, "a%sy" % s_: 2.45}); K(f, **{"a%sx" % s_: 1.35 * sg, "a%sy" % s_: 5.25}); K(f + 3, **{"a%sx" % s_: 1.1 * sg, "a%sy" % s_: 4.6})
hops(BUY, [164, 171, 185, 192], 0.12, 0.07)
K(175, hop=0.0, squash=0.9); K(178, hop=0.34, squash=1.16, hat_lift=0.42, hat_tilt=-12); K(181, hop=0.05, hat_lift=0.12); K(183, hop=0.0, squash=0.95, hat_lift=0.0, hat_tilt=0.0)
for i, f in enumerate(range(162, 198, 4)): K(f, lean=(-9 if i % 2 else 7), tilt=(-14 if i % 2 else -4), look=(0.5 if i % 2 else -0.3))
K(162, eo=1.0, ew=0.6, arc=0.0, brow=0.35, brow_lift=0.35, mo_smile=1.0, mo_wide=1.35, mo_teeth=1.0, red=0.20, vein=0.0)
K(176, eo=1.0, ew=1.0, arc=0.0, brow=0.4, brow_lift=0.45, red=0.25)
K(196, eo=0.6, ew=0.0, arc=0.6, mo_open=0.35, mo_smile=1.0, mo_wide=1.3, brow=-0.05, brow_lift=0.25, red=0.16)
# f198-216: turns to HE, heaves the money sack up off the ground and swings it into his arms
K(198, turn=0.3, dir=1, look=0.9, lean=4, tilt=-4, aLx=-0.8, aLy=3.0, aRx=0.8, aRy=3.0, hop=0.0, squash=1.0)
K(201, turn=0.6, lean=24, squash=0.94, gL=0.0, gR=0.0, aLx=0.5, aLy=1.9, aRx=0.9, aRy=1.9)   # bends to the sack
K(203, gL=1.0, gR=1.0, lean=30, mo_open=0.5, mo_smile=0.2, brow=0.25, eo=0.9, ew=0.3, arc=0.0, red=0.24)   # grips it - oof
K(207, lean=-8, squash=1.06, mo_open=0.15, mo_smile=1.0, arc=0.5, ew=0.0, brow=-0.05)                     # up!
K(211, lean=18, dx=0.15, squash=0.98, gL=1.0, gR=1.0); K(214, lean=22, dx=0.2, gL=0.0, gR=0.0)                            # swings it over
K(216, gL=0.0, gR=0.0, lean=6, dx=0.0, aLx=1.1, aLy=3.6, aRx=0.6, aRy=3.2, mo_open=0.4, mo_smile=1.0, red=0.12)
# "every last cent" (f218-238): two new wads out of his coat and flung over HE; then empty hands, a shrug, beaming
K(218, turn=0.35, aLx=-0.3, aLy=3.6, aRx=0.4, aRy=3.5, fL=1, fR=1)
for f, s_ in THROWS[5:]:
    K(f - 3, aLx=-0.5, aLy=2.7); K(f, aLx=1.0, aLy=5.3); K(f + 3, aLx=0.75, aLy=4.7)
K(224, aRx=0.9, aRy=3.0)
K(234, aLx=-0.95, aLy=3.4, aRx=0.95, aRy=3.4, look=0.2, tilt=-8, eo=0.55, arc=0.65, mo_open=0.1, mo_smile=1.0, brow_lift=0.4, brow=-0.1)   # the empty-handed shrug
K(236, hop=0.06, squash=1.04); K(238, hop=0.0, squash=1.0, turn=0.6, look=0.9)
# the HANDSHAKE (f241-259): his near (L) hand meets HE's, they pump - he pumps like a maniac
K(239, aLx=0.9, aLy=3.0, gL=0.0, fL=1); K(242, gL=1.0); K(259, gL=1.0)
for i, f in enumerate(range(243, 262, 3)):
    K(f, hop=0.06 if i % 2 else 0.0, squash=1.04 if i % 2 else 0.97, lean=8 if i % 2 else 3, tilt=-10 if i % 2 else -5)
K(243, eo=0.6, arc=0.6, mo_open=0.35, mo_smile=1.0, mo_wide=1.35, mo_teeth=1.0, brow_lift=0.3, red=0.12)
BUY.speak([(42.55, 44.1)], TVO, os.path.join(HERE, "dbg", "r5_scale_buyer_words.json"), os.path.join(HERE, "audio", "vo.mp3"), fps=FPS, gain=1.8, nf=NF + 6)
log("buyer lip sync on %d frames" % len(BUY.talk))

# ---- HE (the farmer): sly grin, catches the sack, the handshake
HE = toon("he", "he", 1.9, const_root(HE_XY), 3); stand_feet(HE, const_root(HE_XY))
k = HE.key
k(KF[0], pL=1, pR=1, dir=-1, turn=0.35, fL=1, fR=1, eL=1, eR=1, aLx=-0.35, aLy=3.25, aRx=0.3, aRy=3.35, look=-0.4, tilt=4,
  eo=0.55, arc=0.25, mo_smile=0.75, mo_asym=0.85, mo_teeth=0.3, brow=-0.1, brow_lift=0.15, lean=-3)      # arms folded, smug
for i, f in enumerate(range(KF[0], 140, 9)): k(f, tilt=4 + (3 if i % 2 else -1), look=-0.4 if i % 2 else -0.1, lean=-3 + (2 if i % 2 else 0))
k(141, hop=0.0); k(143, hop=0.08, eo=0.9, ew=0.4); k(146, hop=0.0)
k(152, hop=0.0); k(155, hop=0.14, squash=1.08, eo=0.9, ew=0.6, arc=0.0, brow=0.2, brow_lift=0.25, mo_open=0.3, mo_smile=0.2, hat_lift=0.2)
k(158, hop=0.0, squash=0.96, hat_lift=0.0); k(161, eo=0.5, ew=0.0, arc=0.4, mo_open=0.05, mo_smile=0.95, mo_asym=0.9, mo_teeth=0.6, brow=-0.15, brow_lift=0.35)
for i, f in enumerate(range(160, 200, 4)):   # watching the money rain - head tipped back, rubbing his hands
    k(f, tilt=-6 + (4 if i % 2 else -3), look=-0.6 if (i // 3) % 2 else 0.3, aLx=-0.15 if i % 2 else -0.3, aLy=3.35, aRx=0.25 if i % 2 else 0.1, aRy=3.3)
k(176, brow_lift=0.45, mo_teeth=1.0, mo_smile=1.0); k(186, brow_lift=0.1); k(190, brow_lift=0.45)
k(200, look=-0.9, eo=0.8, ew=0.3, mo_open=0.2, aLx=-0.7, aLy=3.4, aRx=-0.5, aRy=3.5, turn=0.45)        # arms out for it
k(210, gL=0.0, gR=0.0); k(212, gL=1.0, gR=1.0, hop=0.0, squash=1.0)
k(215, squash=0.86, hop=-0.08, lean=-8, eo=1.0, ew=0.9, arc=0.0, mo_open=0.6, mo_wide=0.8, mo_smile=0.0, brow=0.3)   # OOF - it's heavy
k(219, squash=1.02, hop=0.0, lean=2, eo=0.5, ew=0.0, arc=0.45, mo_open=0.1, mo_smile=1.0, mo_asym=0.9, mo_teeth=0.8, brow=-0.1)
for i, f in enumerate(range(222, 237, 3)): k(f, brow_lift=0.45 if i % 2 else 0.05, tilt=6 if i % 2 else 1, hop=0.03 if i % 2 else 0.0)   # eyebrow wiggle
k(236, gL=1.0, gR=1.0); k(238, gL=0.0, gR=0.0, aLx=-0.6, aLy=2.6, aRx=-0.2, aRy=2.5, hop=0.02)          # drops it at his feet
k(240, aRx=-0.9, aRy=3.0, fR=1, gR=0.0, turn=0.6); k(242, gR=1.0); k(259, gR=1.0)
for i, f in enumerate(range(244, 262, 3)): k(f, hop=0.03 if i % 2 else 0.0, squash=1.02 if i % 2 else 0.99, tilt=5 if i % 2 else 2)
k(243, eo=0.5, arc=0.55, mo_open=0.15, mo_smile=1.0, mo_asym=0.85, mo_teeth=1.0, brow=-0.12, brow_lift=0.3, look=-0.8)

# ---- the money sack: on the ground by the buyer, heaved over, held by HE, dropped between them
BAG_S = 0.95; NECK = 0.58 * BAG_S
BAG = S.money_bag((0, 0, 0), BAG_S, 0.3, seed=5, name="r5_sack"); BAG.rotation_mode = "XYZ"
BAG0 = Vector((-0.74, -4.45)); BAG1 = Vector((-0.95, -4.45)); BAGH = Vector((-1.0, -4.45))
def bag_pos(f):
    g0 = gz3(BAG0); g1 = gz3(BAG1); up = Vector((-0.68, -4.45, gz(-0.68, -4.45) + 0.6)); held = Vector((BAGH.x, BAGH.y, gz(BAGH.x, BAGH.y) + 0.5))
    if f <= 203: return g0, 0.0
    if f <= 207: u = sm(203, 207, f); return g0.lerp(up, u), -0.12 * u
    if f <= 213:
        u = sm(207, 213, f); P_ = up.lerp(held, u); P_.z += 0.25 * math.sin(math.pi * u); return P_, -0.12 + 0.3 * math.sin(math.pi * u)
    if f <= 236:   # in HE's arms, bobbing with his eyebrow wiggles
        b = 0.03 * math.sin((f - 213) * 1.05) - 0.07 * bump(213, 215, 219, f); return held + Vector((0, 0, b)), 0.0
    if f <= 239:
        t = (f - 236) / FPS; P_ = held.lerp(g1, sm(236, 239, f)); P_.z = max(g1.z, held.z - 4.905 * t * t * 9); return P_, 0.0
    return g1, 0.0
def bag_squash(f):
    if 239 <= f <= 246: return 1.0 - 0.18 * math.exp(-(f - 239) / 2.0) * math.cos((f - 239) * 1.6)
    return 1.0
def bag_side(f, s):   # the grip points either side of the sack's belly/neck (screen x)
    P_, _ = bag_pos(f); q = cam.matrix_world.to_quaternion() if False else None
    return P_ + Vector((0.15 if s == "A" else -0.15, -0.04, NECK * 0.7))
BUY.grab["L"] = lambda f: bag_side(f, "A") if f < 230 else SHAKE_P(f)
BUY.grab["R"] = lambda f: bag_side(f, "B")
HE.grab["L"] = lambda f: bag_side(f, "A") + Vector((0, 0, -0.08))
HE.grab["R"] = lambda f: bag_side(f, "B") + Vector((0, 0, -0.08)) if f < 239 else SHAKE_P(f) + Vector((0, 0.02, 0))
def SHAKE_P(f):
    pump = 0.11 * math.sin(2 * math.pi * (f - 243) / 6.0) * sm(242, 244, f) * (1.0 - 0.3 * sm(250, 259, f))
    return Vector((SHAKE.x, SHAKE.y, gz(SHAKE.x, SHAKE.y) + 1.02 + pump))
BUY.grab["L"] = lambda f: bag_side(f, "A") if f < 225 else SHAKE_P(f) + Vector((0, -0.03, 0))

# ---- the townsfolk. +y side (seen behind the cows, f1-100) and -y side (behind the buyer, f150-261)
def chatter(t_, f0, f1, per, ph):
    for i, f in enumerate(range(f0, f1, per)):
        talk = (i + ph) % 4 < 2
        t_.key(f, mo_open=(0.55 if (i % 2 == 0) else 0.2) if talk else 0.05, tilt=(4 if i % 2 else -3))
def startle(t_, f, s=1):
    t_.key(f - 1, hop=0.0); t_.key(f + 1, hop=0.14, eo=1.0, ew=0.9, arc=0.0, mo_open=0.6, mo_wide=0.6, brow=0.3, brow_lift=0.3, lean=-6 * s)
    t_.key(f + 4, hop=0.0, squash=0.94, lean=0); t_.key(f + 6, squash=1.0)
PEOPLE = {}
def person(nm, role, h, xy, seed, dir_, turn=0.4):
    t_ = toon(nm, role, h, const_root(xy), seed); stand_feet(t_, const_root(xy)); PEOPLE[nm] = (t_, Vector(xy))
    t_.key(KF[0], pL=1, pR=1, dir=dir_, turn=turn, eo=0.65, mo_smile=0.4, look=0.5 * dir_); return t_
# +y side: looking at the line of cows (camera looks +y: screen right = +x)
P1 = person("laugh", "x7", 1.83, (4.4, 3.9), 17, -1)       # points at the fat cows, doubles up laughing, slaps his knee
k = P1.key; k(KF[0], aRx=1.4, aRy=4.0, fR=1, aLx=-0.5, aLy=2.5, mo_open=0.5, mo_smile=1.0, mo_teeth=0.8, arc=0.6, eo=0.5)
for i, f in enumerate(range(KF[0], NF + 6, 4)):
    lau = (i // 5) % 3 != 2
    k(f, lean=(14 if i % 2 else 5) if lau else 2, mo_open=(0.7 if i % 2 else 0.35) if lau else 0.1, hop=0.04 if (i % 2 and lau) else 0.0,
      aLx=-0.2 if (i % 2 and lau) else -0.5, aLy=1.9 if (i % 2 and lau) else 2.5)
P2 = person("gawp", "x10", 1.78, (2.3, 4.3), 19, -1)        # jaw drops at each cow, hat off, counting on his fingers
k = P2.key; k(KF[0], aRx=0.6, aRy=3.6, fR=1, aLx=-0.6, aLy=3.4, fL=1, eo=1.0, ew=0.6, mo_open=0.55, mo_smile=-0.1, brow=0.25)
for i, f in enumerate(range(KF[0], NF + 6, 6)): k(f, aRx=0.6 if i % 2 else 0.85, aRy=3.6 if i % 2 else 3.8, tilt=-4 if i % 2 else 3, look=0.7 if (i // 3) % 2 else -0.4)
for fb in (20, 46, 70, 96): k(fb, hop=0.0); k(fb + 2, hop=0.1, mo_open=0.85, eo=1.0, ew=1.0); k(fb + 5, hop=0.0, mo_open=0.5, ew=0.5)
P3 = person("cheer", "x17", 1.8, (0.2, 4.0), 21, 1)         # whoops, arms up, hat waving
k = P3.key; k(KF[0], aLx=-1.3, aLy=5.0, aRx=1.2, aRy=4.8, mo_open=0.6, mo_smile=1.0, mo_teeth=1.0, arc=0.5)
for i, f in enumerate(range(KF[0], NF + 6, 5)): k(f, aLx=-1.3 if i % 2 else -0.9, aLy=5.1 if i % 2 else 4.6, aRx=0.9 if i % 2 else 1.3, aRy=4.6 if i % 2 else 5.1, hop=0.08 if i % 2 else 0.0, mo_open=0.7 if i % 2 else 0.4)
P4 = person("lean", "x14", 1.76, (5.9, 4.5), 23, -1)          # the old timer shaking his head, chuckling
k = P4.key; k(KF[0], aLx=-0.3, aLy=3.2, aRx=0.4, aRy=3.0, fL=1, fR=1, eo=0.45, arc=0.4, mo_smile=0.7, mo_asym=0.8, turn=0.45)
for i, f in enumerate(range(KF[0], NF + 6, 4)): k(f, tilt=-9 if i % 2 else 9, mo_open=0.3 if (i // 2) % 2 else 0.05)
# -y side (camera looks -y: screen right = -x)
Q1 = person("grabber", "x9", 1.8, (1.25, -6.35), 9, -1)       # scrambles for the falling bills, jumping, both hands snatching
k = Q1.key; k(KF[0], aLx=-0.5, aLy=3.3, aRx=0.5, aRy=3.3, fL=1, fR=1, look=-0.6, eo=0.8, mo_smile=0.6)
startle(Q1, F_BREAK, -1)
for i, f in enumerate(range(166, NF + 6, 4)):
    k(f, aLx=-0.4 if i % 2 else -0.9, aLy=5.2 if i % 2 else 4.3, aRx=0.9 if i % 2 else 0.4, aRy=4.3 if i % 2 else 5.2, hop=0.1 if i % 2 else 0.0,
      squash=1.06 if i % 2 else 0.95, look=-0.3 if i % 2 else 0.4, eo=1.0, ew=0.4, mo_open=0.55 if i % 2 else 0.3, mo_smile=0.8, mo_teeth=0.8)
Q2 = person("kid", "x13", 1.12, (0.55, -6.05), 13, -1)        # the kid jumping for bills
k = Q2.key; k(KF[0], aLx=-0.4, aLy=2.4, aRx=0.6, aRy=3.2, eo=0.9, ew=0.3, mo_open=0.3, mo_smile=0.7, look=-0.5)
startle(Q2, F_BREAK + 1, -1)
for i, f in enumerate(range(168, NF + 6, 5)):
    k(f, hop=0.22 if i % 2 else 0.0, squash=1.1 if i % 2 else 0.92, aRx=1.0 if i % 2 else 0.5, aRy=5.4 if i % 2 else 3.6, aLx=-0.8 if i % 2 else -0.4, aLy=4.8 if i % 2 else 2.8, mo_open=0.7 if i % 2 else 0.3)
Q3 = person("lady", "x12", 1.74, (-2.85, -6.45), 12, 1)       # aghast, fanning herself, then swooning at the money
k = Q3.key; k(KF[0], aRx=0.45, aRy=3.6, fR=1, aLx=-0.5, aLy=2.6, eo=0.55, arc=0.3, mo_smile=0.4, look=0.6)
startle(Q3, F_BREAK, 1)
for i, f in enumerate(range(150, NF + 6, 2)): k(f, aRx=0.3 if i % 2 else 0.7, aRy=4.2 if i % 2 else 4.0)
k(175, lean=-14, tilt=-14, eo=0.0, arc=0.7, mo_open=0.4, mo_smile=0.5, brow_lift=0.4); k(186, lean=-4, tilt=-4, eo=0.7, arc=0.0, mo_open=0.2)
k(222, eo=1.0, ew=0.8, mo_open=0.6, mo_wide=0.6, brow=0.3, lean=-8); k(232, eo=0.6, ew=0.2, mo_open=0.2, lean=0)
Q4 = person("clapper", "x8", 1.82, (-3.55, -5.55), 8, 1)      # the old man applauding
k = Q4.key; k(KF[0], fL=1, fR=1, aLx=-0.2, aLy=3.3, aRx=0.2, aRy=3.3, eo=0.6, mo_smile=0.8, mo_teeth=0.5, arc=0.4, look=0.7)
startle(Q4, F_BREAK + 1, 1)
for i, f in enumerate(range(150, NF + 6, 3)): k(f, aLx=-0.45 if i % 2 else -0.05, aRx=0.45 if i % 2 else 0.05, mo_open=0.45 if i % 2 else 0.15, tilt=3 if i % 2 else -2)
Q5 = person("pointer", "x11", 1.86, (2.55, -7.25), 11, -1)    # points back at the wrecked scale, hollering
k = Q5.key; k(KF[0], aRx=-1.3, aRy=4.6, fR=1, aLx=-0.5, aLy=2.6, eo=0.9, ew=0.5, mo_open=0.5, mo_smile=0.9, mo_teeth=1.0, look=0.5)
startle(Q5, F_BREAK, -1)
for i, f in enumerate(range(150, NF + 6, 4)): k(f, mo_open=0.75 if i % 2 else 0.3, aRx=-1.3 if i % 2 else -1.1, aRy=4.6 if i % 2 else 4.9, hop=0.05 if i % 2 else 0.0, lean=-8 if i % 2 else -3)
for nm in ("laugh", "gawp", "cheer", "lean"):
    PEOPLE[nm][0].key(F_BREAK - 1, hop=0.0); PEOPLE[nm][0].key(F_BREAK + 1, hop=0.12, eo=1.0, ew=0.8); PEOPLE[nm][0].key(F_BREAK + 5, hop=0.0, ew=0.2)
log("people", [t_.name for t_ in TOONS])

# ---- held cards: the buyer's wads; flying bills (3D)
TEX2 = os.path.join(HERE, "tex", "s2")
WADL = L2.PropCard("r5s_wadL", os.path.join(TEX2, "wad.png"), 0.17, key, pivot=(0.5, 0.5), alts=(("fan", os.path.join(TEX2, "wad_fan.png")),))
WADR = L2.PropCard("r5s_wadR", os.path.join(TEX2, "wad.png"), 0.17, key, pivot=(0.5, 0.5), alts=(("fan", os.path.join(TEX2, "wad_fan.png")),))
CARDS = [WADL, WADR]
BILLM = S.bill_mat()
def bill_obj(name, rr):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=1, size=0.5); bend = rr.uniform(-0.3, 0.3)
    for v in bm.verts: v.co = Vector((v.co.x * 0.21, v.co.y * 0.09, bend * (v.co.x * 2) ** 2 * 0.05))
    uvl = bm.loops.layers.uv.new()
    for f_ in bm.faces:
        for l_ in f_.loops: l_[uvl].uv = (l_.vert.co.x / 0.21 + 0.5, l_.vert.co.y / 0.09 + 0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(BILLM)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.rotation_mode = "XYZ"; o.hide_render = True; return o
BILLS = []

# ================================================================ 8. pre-pass: hands (for the throws), then bills, solve
for t_ in TOONS: t_.solve(KF)
HANDS = {}
for f in KF:
    sc.frame_set(f); bpy.context.view_layer.update()
    BUY.pose(f, None, 0.0); HANDS[f] = {s_: BUY.hands[s_].location.copy() for s_ in ("L", "R")}
rbl = random.Random(77)
for (ft, s_) in THROWS:
    toward_he = ft >= 220
    for j in range(9):
        o = bill_obj("r5s_bill", rbl); p0 = HANDS[ft][s_] + Vector((rbl.uniform(-0.05, 0.05), rbl.uniform(-0.05, 0.05), rbl.uniform(0.0, 0.08)))
        if toward_he: v0 = Vector((rbl.uniform(-2.6, -1.4), rbl.uniform(-0.4, 0.5), rbl.uniform(2.6, 4.0)))
        else: v0 = Vector((rbl.uniform(0.4, 1.6) * (-1 if s_ == "R" else 1), rbl.uniform(-0.35, 0.6), rbl.uniform(3.0, 5.0)))
        BILLS.append(dict(o=o, f0=ft + rbl.uniform(-0.4, 0.6), p0=p0, v0=v0, ph=rbl.uniform(0, 6.28), w=rbl.uniform(5, 11), ax=rbl.uniform(0, 6.28), e0=Euler((rbl.uniform(0, 6.28), rbl.uniform(0, 6.28), rbl.uniform(0, 6.28)))))
for j in range(10):   # a few already spilled round the sack (on the ground from the start)
    o = bill_obj("r5s_bill_g", rbl); x, y = BAG0.x + rbl.uniform(-0.5, 0.5), BAG0.y + rbl.uniform(-0.35, 0.3)
    if (Vector((x, y)) - BUY_XY).length < 0.3: x += 0.35
    o.location = (x, y, gz(x, y) + 0.004); o.rotation_euler = (0, 0, rbl.uniform(0, 6.28)); o.hide_render = False
def bill_track(B, f_end):
    tr = {}; p = B["p0"].copy(); v = B["v0"].copy(); f = B["f0"]; land = None; sub = 4
    while f <= f_end:
        fi = int(math.ceil(f))
        for _ in range(sub):
            dt = 1.0 / FPS / sub; tt = (f - B["f0"]) / FPS
            if land is None:
                v.z -= 9.8 * dt; v = v * (1.0 - 2.2 * dt)
                fl = 0.9 * math.sin(tt * B["w"] * 0.6 + B["ph"])
                vt = Vector((math.cos(B["ax"]), math.sin(B["ax"]), 0)) * fl
                if v.z < -0.85: v.z = -0.85
                p = p + (v + vt * min(1.0, tt * 2)) * dt
                if p.z <= gz(p.x, p.y) + 0.004 and v.z < 0: p.z = gz(p.x, p.y) + 0.004; land = tt
            f += 1.0 / sub
        tr[fi] = (p.copy(), land, (fi - B["f0"]) / FPS)
    return tr
for B in BILLS: B["tr"] = bill_track(B, F1 + 6)
def place_bills(f):
    for B in BILLS:
        o = B["o"]
        if f < B["f0"] or f not in B["tr"]: o.hide_render = True; continue
        p, land, tt = B["tr"][f]; o.hide_render = False; o.location = p
        if land is not None and tt >= land: o.rotation_euler = (0.0, 0.0, B["e0"].z)
        else:
            e = B["e0"]; o.rotation_euler = (e.x + 0.9 * math.sin(tt * B["w"]), e.y + tt * B["w"] * 0.5, e.z + tt * 1.5)
log("bills", len(BILLS))

def place_props(f):
    place_burst(f); place_bills(f)
    P_, rz = bag_pos(f); BAG.location = P_; BAG.rotation_euler = (0.0, rz, 0.3); sq = bag_squash(f); BAG.scale = (1.0 / math.sqrt(sq), 1.0 / math.sqrt(sq), sq)
    hL, hR = BUY.hands["L"].location.copy(), BUY.hands["R"].location.copy(); Yc = cam.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    showL = f < 199 or 219 <= f <= THROWS[-1][0]; showR = f < 199
    WADL.o.hide_render = not showL; WADR.o.hide_render = not showR
    fanL = any(0 <= f - ft <= 2 for ft, s_ in THROWS if s_ == "L"); fanR = any(0 <= f - ft <= 2 for ft, s_ in THROWS if s_ == "R")
    WADL.look("fan" if fanL else ""); WADR.look("fan" if fanR else "")
    WADL.place(cam, hL + Yc * 0.02, -15.0 + 10 * math.sin(f * 0.7), toward=0.06); WADR.place(cam, hR + Yc * 0.02, 15.0 + 10 * math.sin(f * 0.6 + 1), toward=0.06)

# ================================================================ 9. checks
CAMROWS = L2.cam_rows(lambda f: cam_at(f), F0, F1)
pk_ = max(CAMROWS, key=lambda r: r["rot_fws"]); still = [r["f"] for r in CAMROWS if r["rot_fws"] < 1e-4 and r["trans_ms"] < 1e-4]
CHK["camera"] = dict(peak_rot_fws=pk_["rot_fws"], peak_f=pk_["f"], still_frames=len(still), min_z=min(r["z"] for r in CAMROWS))
log("CHK camera: peak rot %.2f fw/s at f%d, fully still frames %d" % (pk_["rot_fws"], pk_["f"], len(still)))
gaps = dict(cam_static=(9.0, 0, ""), cam_cow=(9.0, 0, ""), cow_cow=(9.0, 0, ""), cow_static=(9.0, 0, ""), part_cam=(9.0, 0, ""), people=(9.0, 0, ""), bag_feet=(9.0, 0))
def _on_cam(o):
    while o is not None:
        if o == cam: return True
        o = o.parent
    return False
_stat = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_get() and not o.hide_render and not _on_cam(o) and not o.name.startswith(("r5s_", "cow", "Cow", "yard_detail", "ground", "hills", "motes", "r5_sack"))
         and not any(m.type == "ARMATURE" for m in o.modifiers) and not any(t_.name + "_" in o.name for t_ in TOONS)]
cp = [cam_at(f)[0] for f in TF]
_near = []
for o in _stat:
    bb = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; lo_ = Vector([min(p[k] for p in bb) for k in range(3)]); hi_ = Vector([max(p[k] for p in bb) for k in range(3)])
    if any(all(lo_[k] - 1.2 < c_[k] < hi_[k] + 1.2 for k in range(3)) for c_ in cp): _near.append(o)
BV_NEAR = {o.name: R4.bvh_world([o]) for o in _near}; BV_NEAR = {k_: v for k_, v in BV_NEAR.items() if v is not None}
log("static near the camera path:", sorted(BV_NEAR))
BV_RAIL = {k_: v for k_, v in BV_NEAR.items() if k_.startswith(("scale", "dial"))}
CLIPS = {}
for f in range(F0, F1 + 1, 1):
    sc.frame_set(f); bpy.context.view_layer.update(); c_ = cam_at(f)[0]
    for nm, bv in BV_NEAR.items():
        h = bv.find_nearest(c_, 2.0)
        if h[0] is not None and h[3] < gaps["cam_static"][0]: gaps["cam_static"] = (h[3], f, nm)
    if f % 2 == 0 or F_BREAK - 2 <= f <= F_BREAK + 4:
        pts = {c["name"]: R4.cow_points(c["arm"], c["seed"], 7) for c in COWS}
        for nm, P_ in pts.items():
            d = min((p - c_).length for p in P_)
            if d < gaps["cam_cow"][0]: gaps["cam_cow"] = (d, f, nm)
        for i in range(1, len(COWS)):
            A_, B_ = COWS[i - 1], COWS[i]
            bv = R4.bvh_world([A_["body"]])
            if bv is None: continue
            for p in pts[B_["name"]][::2]:
                dd = R4.signed_near(bv, p, 0.5)
                if dd is not None and dd < gaps["cow_cow"][0]: gaps["cow_cow"] = (dd, f, A_["name"] + "/" + B_["name"])
        for nm, P_ in pts.items():
            dd = 1.29 - max(abs(p.y) for p in P_ if p.z > SZ + 0.45)
            if dd < gaps["cow_static"][0]: gaps["cow_static"] = (dd, f, nm + ">rail")
    for P_ in PARTS:
        if f >= P_["f0"]:
            p, t = part_state(P_, f)
            if t < 1.0:
                d = (p - c_).length
                if d < gaps["part_cam"][0]: gaps["part_cam"] = (d, f, P_["o"].name)
    rts = [(t_.name, Vector(t_.root_fn(f))) for t_ in TOONS]
    for i_ in range(len(rts)):
        for j_ in range(i_ + 1, len(rts)):
            (na, pa_), (nb, pb_) = rts[i_], rts[j_]; d = (pa_.to_2d() - pb_.to_2d()).length
            if d < gaps["people"][0]: gaps["people"] = (d, f, na + "/" + nb)
    bp, _ = bag_pos(f); fts = [BUY.plant[s_](f) for s_ in "LR"] + [HE.plant[s_](f) for s_ in "LR"]
    d = min((bp.to_2d() - q.to_2d()).length for q in fts) - 0.32 * BAG_S
    if bp.z - gz(bp.x, bp.y) < 0.3 and d < gaps["bag_feet"][0]: gaps["bag_feet"] = (d, f)
CHK["gaps"] = {k_: tuple(round(x, 3) if isinstance(x, float) else x for x in v) for k_, v in gaps.items()}
log("CHK gaps (min, frame, who):", CHK["gaps"])
os.makedirs(os.path.join(HERE, "dbg"), exist_ok=True)
if "--simonly" in a:
    json.dump(CHK, open(os.path.join(HERE, "dbg", "r5_scale_checks_sim.json"), "w"), indent=1, default=str); log("SIMONLY done"); sys.exit(0)
FACEPNG = TR.paint_faces(TOONS, KF)
log("rigs + faces")

# ================================================================ 10. render
os.makedirs(OUT, exist_ok=True)
card_max = (0.0, 0, "")
LOCK = os.path.join(HERE, "dbg", "gpu_lock")
if "--lock" in a:   # the machine-wide GPU lock is taken only for the render loop (the sim/rig/faces above run on the CPU)
    while True:
        try: os.mkdir(LOCK); break
        except FileExistsError: time.sleep(3)
    log("GPU lock taken")
try:
  for f in FRAMES:
      sc.frame_set(f)
      l_, a_, n_ = cam_at(f); cam.data.lens = n_
      fd, fst = dof_at(f); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = fd
      if SAGK: SAGK.value = sag_val(f)
      def pose_all(f_, sub):
          if SKYROT: SKYROT(f_ + sub)
          for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
          bpy.context.view_layer.update(); place_props(f_)
      pose_all(f, 0.0); bpy.context.view_layer.update()
      for t_ in TOONS:
          for o in [t_.o_body, t_.o_head, t_.o_face, t_.o_hat, t_.o_tails]:
              if o is None: continue
              ang_ = L2.card_angle_deg(o, cam)
              if ang_ > card_max[0]: card_max = (ang_, f, o.name)
      TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
      log("frame %d" % f)
finally:
    if "--lock" in a:
        try: os.rmdir(LOCK)
        except Exception: pass
        log("GPU lock released")
CHK["card_parallel_max_deg"] = (round(card_max[0], 4), card_max[1], card_max[2])
json.dump(CHK, open(os.path.join(OUT, "r5_scale_checks.json"), "w"), indent=1, default=str)
log("DONE")
