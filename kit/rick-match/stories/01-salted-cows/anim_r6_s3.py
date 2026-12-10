"""01 salted cows r4: SECTION 3 - "And these cows were skinny. Two hundred miles of walking skinny." (DIRECTION_S3_V1.md)
VO 18.20-23.70 s, 132 frames, ONE continuous camera on the night road:
  f1-38    pull back off Z's black ribs (texture start = the S2 push-in's other half)
  f38-98   sideways truck along the herd past the CITY 200 MI milepost (hand1 reads it, slumps)
  f98-110  HE leads Y on foot with a lantern; a vulture lands on Y's spine
  f110-132 HE swats it with his hat; the camera tilts up after it; its wing fills the lens (hand-off to S4)
blender -b --factory-startup -P anim_r4_s3.py -- --out DIR [--samples 8] [--pct 30] [--frames 1-132 | a,b,c] [--simonly] [--nocache]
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
from s3lib import rx, drx, VH, ease

FPS = 24; NF = 132
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "s3_test")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "30"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
TAG = os.path.basename(OUT.rstrip("/\\"))
t0 = time.time()
def log(*x): print("[s3 %.0fs]" % (time.time() - t0), *x, flush=True)
def smooth(x0, x1, f): return ease((f - x0) / max(1e-6, (x1 - x0)))
def bump(fa, fb, fc, f):   # 0 -> 1 (fa..fb) -> 0 (fb..fc)
    return smooth(fa, fb, f) * (1 - smooth(fb, fc, f))
CHK = dict(notes=[])

bpy.ops.wm.read_factory_settings(use_empty=True)
_h = hashlib.md5(open(os.path.join(HERE, "s3lib.py"), "rb").read().split(b"# ================================================================ milepost")[0]).hexdigest()[:8]
CACHE = R4.set_cache_path(HERE, "s3_road", "v1", _h)
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
cam.location = Vector((0.85, 8.25, 0.97)); cam.rotation_quaternion = (Vector((0.4, 8.25, 0.95)) - cam.location).to_track_quat("-Z", "Y")
if CACHED:
    key = bpy.data.objects.get(sc.get("r4_key", "")) or bpy.data.objects.get("moon_key"); gz = L3.ground_bvh()
else:
    Wset = L3.night_road(cam); key = Wset["key"]; R4.save_set_cache(CACHE, key); gz = L3.ground_bvh()
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
MOON = bpy.data.objects["moon"]; FILL = bpy.data.objects.get("sky_fill")
CHK["light_ok"] = S.one_shadow_check()
log("set ready")

# ================================================================ the herd (sheet s3): 6 skinny cows walking +y at 0.85 m/s
def tangent_yaw(y): return math.atan2(1.0, drx(y))
COWS = {}
def build_cow(nm, seed):
    arm = TC.make_cow(seed=seed, at=(rx(0) + 40 + len(COWS) * 4, -30, 0), yaw=math.pi / 2, action="Walk", frame=1, skinny=1.0, scale=TC.COW_SCALE)
    body = L3.cow_body(arm)
    L3.rib_relief(arm)
    COWS[nm] = dict(arm=arm, seed=seed, body=body)
    return arm
for nm, sd in (("Z", 2), ("Y", 8), ("W", 6), ("F1", 3), ("F2", 5), ("F3", 1)):
    build_cow(nm, sd)
CHK["z_flank_verts_blackened"] = L3.solid_flank(COWS["Z"]["arm"], 1.0)
bpy.context.view_layer.update()
ref = COWS["Z"]["arm"]; h0 = math.pi / 2
R4.top_of(ref).location = Vector((0, -30, 0)); bpy.context.view_layer.update()
DISC = RC.cow_footprint(ref, math.atan2(*(lambda hd, tl: (hd.y - tl.y, hd.x - tl.x))(ref.matrix_world @ ref.pose.bones["Head"].tail, ref.matrix_world @ ref.pose.bones["Tail1"].head)))
BACK = min(o - r for o, r in DISC); FRONT = max(o + r for o, r in DISC); LF = FRONT - BACK
log("cow footprint", [(round(o, 2), round(r, 2)) for o, r in DISC], "length %.2f" % LF)
GAP = 0.6
Y0 = {"Y": 10.6}
Y0["Z"] = min(8.0, Y0["Y"] - LF - GAP); Y0["W"] = Y0["Z"] - LF - GAP - 0.25
Y0["F3"] = 9.3; Y0["F1"] = Y0["F3"] + LF + GAP + 0.1; Y0["F2"] = Y0["F3"] - LF - GAP - 0.15
DX = {"Z": -0.2, "Y": -0.2, "W": -0.2, "F1": -2.0, "F2": -2.0, "F3": -2.0}
CHK["herd_y0"] = {k: round(v, 2) for k, v in Y0.items()}
log("herd y0", CHK["herd_y0"])

def stumble_d(f):   # F1 (f58-64): the front knee buckles - it loses 6 cm of ground, then catches up with a quick extra step
    return -0.06 * bump(57, 61, 66, f) * 1.0
def cow_ds(nm, f): return stumble_d(f) if nm == "F1" else 0.0
def cow_dz(nm, f):
    if nm == "F1": return -0.08 * bump(58.5, 60, 62.5, f)
    if nm == "Y": return -0.02 * smooth(103, 105, f) * (1 - smooth(111, 113, f))   # the vulture's weight
    return 0.0
def cow_pos(nm, f):
    y = Y0[nm] + VH * (f - 1) + cow_ds(nm, f); return Vector((rx(y) + DX[nm], y, 0.0))
# r6 v4 (user: "really jolty and jerky... no foot sliding"): the walk action's planted hooves do not travel at a constant
# speed through the cycle, so a constant play rate skates them. Measure the stance-hoof travel per action frame and WARP
# action time so the ground covered each frame always equals what the planted hooves sweep (feet stay planted).
def walk_profile(arm, act_name="Walk", bones=("FF.L", "FF.R", "BF.L", "BF.R")):
    act = R4.cow_act(act_name); ad = arm.animation_data
    keep = (ad.action, [(t, t.mute) for t in ad.nla_tracks])
    for t in ad.nla_tracks: t.mute = True
    ad.action = act
    if getattr(ad, "action_slot", None) is None and len(getattr(act, "slots", [])): ad.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); P = {}
    for fb in bones:
        if fb not in arm.pose.bones: continue
        P[fb] = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); bpy.context.view_layer.update(); P[fb].append(arm.matrix_world @ arm.pose.bones[fb].head)
    ad.action = keep[0]
    for t, m in keep[1]: t.mute = m
    n = f1 - f0; D = []
    for i in range(n):
        ds = []
        for fb, pts in P.items():
            zmin = min(q.z for q in pts)
            if pts[i].z < zmin + 0.02 and pts[i + 1].z < zmin + 0.02:
                d = pts[i] - pts[i + 1]; d.z = 0; ds.append(d.length)
        D.append(sum(ds) / len(ds) if ds else None)
    good = [d for d in D if d]; mean = sum(good) / len(good)
    D = [max(0.35 * mean, d if d else mean) for d in D]
    C = [0.0]
    for d in D: C.append(C[-1] + d)
    return C
def warp_t(C, s):   # ground distance s (m) -> action time from the cycle start (action frames)
    Ct = C[-1]; k = math.floor(s / Ct); r = s - k * Ct; n = len(C) - 1
    lo, hi = 0, n
    while hi - lo > 1:
        m = (lo + hi) // 2
        if C[m] <= r: lo = m
        else: hi = m
    return k * n + lo + (r - C[lo]) / max(1e-9, C[lo + 1] - C[lo])
def bake_walk_warp(arm, track, C, act="Walk", base_act="Idle", phase0=0.0):
    ag, ab = R4.cow_act(act), R4.cow_act(base_act)
    af0, af1 = ag.frame_range; Lc = af1 - af0
    top = R4.top_of(arm); R0 = top.rotation_euler.z; yaw0 = track[0][2]
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if ab: R4._strip(ad, ab, 1, NF, 0, "base")
    tr = ad.nla_tracks.new(); st = tr.strips.new("walk", 1, ag); st.repeat = max(1.0, NF / Lc + 4); st.blend_in = 0; st.blend_out = 0
    st.use_animated_time = True; st.use_animated_influence = True
    ph0 = phase0 % Lc; i0 = int(ph0); s_ = C[i0] + (C[i0 + 1] - C[i0]) * (ph0 - i0)
    prev = None; pph = warp_t(C, s_)
    for f, p, y, z in track:
        top.location = Vector((p.x, p.y, z)); top.keyframe_insert("location", frame=f)
        top.rotation_euler.z = R0 + (y - yaw0); top.keyframe_insert("rotation_euler", index=2, frame=f)
        if prev is not None: s_ += (p - prev).length
        ph = warp_t(C, s_)
        if prev is not None and math.floor(ph / Lc) > math.floor(pph / Lc):
            kL = math.floor(ph / Lc) * Lc; tw = f - 1 + (kL - pph) / max(1e-6, ph - pph)
            st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002)
            st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
        st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
        st.influence = 1.0; st.keyframe_insert("influence", frame=f)
        prev = p.copy(); pph = ph
    for fc in ad.nla_tracks[-1].strips[0].fcurves:
        if fc.data_path == "strip_time":
            for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
    return Lc
TRACK = {}
PH = {"Z": 0.0, "Y": 9.0, "W": 17.0, "F1": 5.0, "F2": 13.0, "F3": 21.0}   # gait phase offsets (action frames), all >= 4 apart
for nm, c in COWS.items():
    arm = c["arm"]; top = R4.top_of(arm)
    p1 = cow_pos(nm, 1); y1 = tangent_yaw(p1.y)
    hd = math.atan2(*(lambda hd, tl: (hd.y - tl.y, hd.x - tl.x))(arm.matrix_world @ arm.pose.bones["Head"].tail, arm.matrix_world @ arm.pose.bones["Tail1"].head))
    top.location = Vector((p1.x, p1.y, gz(p1.x, p1.y))); top.rotation_euler.z += y1 - hd; bpy.context.view_layer.update()
    gv, Dst = L3.walk_gait_v(arm, "Walk"); c["gait_v"] = gv
    if nm == "Z": CHK["walk_stance_steps_mm"] = sorted(round(d * 1000, 1) for d in Dst); log("walk stance steps (mm/action frame)", CHK["walk_stance_steps_mm"])
    tr = []
    for f in range(1, NF + 1):
        p = cow_pos(nm, f); tr.append((f, p, tangent_yaw(p.y), gz(p.x, p.y) + cow_dz(nm, f)))
    TRACK[nm] = tr
    c["Lc"] = bake_walk_warp(arm, tr, walk_profile(arm), phase0=PH[nm])
    c["ctl"] = R4.head_ctl(arm, c["seed"])
log("herd baked: gait v", {k: round(c["gait_v"], 4) for k, c in COWS.items()}, "-> play rate", round(VH / COWS["Z"]["gait_v"], 2))

# ---- cow acting (head_ctl: loc.x pitch + up, loc.y roll, loc.z neck yaw + = cow's left; rot.x ears)
for nm, c in COWS.items():
    ctl = c["ctl"]; ctl.rotation_mode = "XYZ"; ph = PH[nm] * 1.7 + 3.0
    step_T = c["Lc"] * c["gait_v"] / VH   # frames per gait cycle at herd speed
    for f in range(1, NF + 1):
        bob = 0.035 * math.sin(2 * math.pi * (f + ph) / max(8.0, step_T / 2))
        pitch = -0.13 + bob; roll = 0.02 * math.sin(2 * math.pi * (f + ph) / 53.0); yaw = 0.03 * math.sin(2 * math.pi * (f + 2 * ph) / 71.0)
        ear = 0.0
        if nm == "Z":
            pitch -= 0.06 * bump(28, 33, 44, f)                                     # the sigh: head droops
            yaw += 0.09 * math.sin((f - 46) * 1.6) * bump(45, 47, 51, f)            # one tired head shake
        if nm == "F1": pitch -= 0.12 * bump(57, 60, 64, f)
        if nm == "F2":                                                             # chewing cud: jaw side to side
            k_ = smooth(38, 42, f) * (1 - smooth(98, 102, f)); roll += 0.05 * math.sin(2 * math.pi * f / 9.0) * k_; yaw += 0.025 * math.sin(2 * math.pi * f / 9.0 + 1.2) * k_
        if nm == "F3": yaw += -0.42 * smooth(61, 66, f) * (1 - smooth(71, 77, f)); pitch += 0.08 * smooth(61, 66, f) * (1 - smooth(71, 77, f))   # looks at the lens as it passes
        if nm == "Y":
            ear = 0.35 * bump(99, 101, 105, f)                                     # the pat: ears perk
            pitch += 0.05 * bump(99, 101, 105, f)
            pitch -= 0.05 * bump(104, 107, 110, f); yaw += 0.18 * bump(104, 106, 110, f)   # eyes/head roll back toward the bird
            pitch -= 0.16 * bump(110, 111.5, 116, f); yaw += -0.12 * bump(110, 111.5, 116, f)  # the swat: it ducks
        ctl.location = (pitch, roll, yaw); ctl.keyframe_insert("location", frame=f)
        ctl.rotation_euler = (ear, 0, 0); ctl.keyframe_insert("rotation_euler", frame=f)
# Z breathing (f1-30, 30-frame cycle) + THE SIGH (f28-36): chest swells, then deflates and the belly sucks in
def shape_keys(arm):
    sk = L3.cow_body(arm).data.shape_keys; return sk.key_blocks if sk else None
kz = shape_keys(COWS["Z"]["arm"]); ky = shape_keys(COWS["Y"]["arm"])
if kz:
    kz["skinny"].slider_max = 1.3
    for f in range(1, NF + 1):
        br = 0.06 * (0.5 - 0.5 * math.cos(2 * math.pi * (f - 1) / 30.0))
        bl = br * (1 - smooth(24, 28, f)) + 0.15 * bump(26, 30, 34, f) + 0.03 * (0.5 - 0.5 * math.cos(2 * math.pi * (f - 1) / 34.0)) * smooth(40, 50, f)
        kz["bloat"].value = bl; kz["skinny"].value = (1.0 + 0.12 * bump(31, 34, 44, f)) * (1 - bl)
        kz["bloat"].keyframe_insert("value", frame=f); kz["skinny"].keyframe_insert("value", frame=f)
if ky:
    for f in range(1, NF + 1):
        bl = 0.025 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + 7) / 34.0)) + 0.08 * bump(105, 107, 110, f)
        ky["bloat"].value = bl; ky["skinny"].value = 1.0 - bl
        ky["bloat"].keyframe_insert("value", frame=f); ky["skinny"].keyframe_insert("value", frame=f)
log("cow acting keyed")

# ================================================================ the milepost, Y's halter
MILE_XY = Vector((rx(12.8) - 4.0, 12.8, 0))   # sheet: road_x - 3.7; 0.3 m further out so hand1 clears it by 0.5 m
MILE = L3.milepost((MILE_XY.x, MILE_XY.y), gz, "CITY  200 MI")
YARM = COWS["Y"]["arm"]
def bone_w(arm, b, tail=False):
    pb = arm.pose.bones[b]; return arm.matrix_world @ (pb.tail if tail else pb.head)
sc.frame_set(1); bpy.context.view_layer.update()
NECKB = "Neck2" if "Neck2" in YARM.pose.bones else ("Neck1" if "Neck1" in YARM.pose.bones else "Head")
bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.014, major_segments=20, minor_segments=6)
HALTER = bpy.context.active_object; HALTER.name = "y_halter"; HALTER.data.materials.append(S.flat_mat("halter_rope", "#7a5a3a", 0.85))
hb_h, hb_t = bone_w(YARM, "Head"), bone_w(YARM, "Head", True)
HALTER.location = hb_h.lerp(hb_t, 0.62); HALTER.rotation_mode = "QUATERNION"; HALTER.rotation_quaternion = (hb_t - hb_h).normalized().to_track_quat("Z", "Y")
HALTER.scale = (1.0, 1.25, 1.0); bpy.context.view_layer.update()   # t2: without this update matrix_world was still identity -> halter at the world origin
TC.parent_bone(HALTER, YARM, "Head")
log("milepost + halter")

# ================================================================ per-frame cow measures (after the bake): Y spine, Y neck surface, Z mouth, flank
def body_pts(arm):
    return np.array([tuple(p) for p in R4.cow_points(arm, step=1, horns=False)])
def rib_centre(arm):
    """camera-side (+x) centre of the coat's 'ribzone' (evaluated mesh), on the hide surface"""
    body = L3.cow_body(arm); dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); me = oe.to_mesh()
    try:
        at = me.attributes.get("ribzone")
        if at is None or len(at.data) != len(me.vertices): return None
        mw = body.matrix_world; P = np.array([tuple(mw @ v.co) for v in me.vertices]); w = np.array([d.value for d in at.data])
        cx = (P[:, 0].max() + P[:, 0].min()) / 2; sel = (w > 0.5) & (P[:, 0] > cx)
        if sel.sum() < 5: return None
        c = P[sel].mean(axis=0); near = P[sel][np.hypot(P[sel][:, 1] - c[1], P[sel][:, 2] - c[2]) < 0.12]
        x = float(near[:, 0].max()) if len(near) else float(P[sel][:, 0].max())
        return Vector((x, float(c[1]), float(c[2])))
    finally:
        oe.to_mesh_clear()
PRE = {k: {} for k in ("spine", "neck", "halter", "zmouth", "ymouth", "zc", "zflank")}
for f in range(1, NF + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    yp = cow_pos("Y", f); P = body_pts(YARM)
    col_ = P[(np.abs(P[:, 0] - yp.x) < 0.09) & (np.abs(P[:, 1] - (yp.y - 0.25)) < 0.09)]
    sz = float(col_[:, 2].max()) if len(col_) else gz(yp.x, yp.y) + 1.42
    PRE["spine"][f] = Vector((yp.x, yp.y - 0.25, sz))
    nk = bone_w(YARM, NECKB); near = P[np.linalg.norm(P - np.array(nk), axis=1) < 0.3]
    PRE["neck"][f] = Vector(near[np.argmax(near[:, 0])]) if len(near) else nk
    PRE["halter"][f] = HALTER.matrix_world.translation.copy()
    PRE["ymouth"][f] = bone_w(YARM, "Head", True)
    PRE["zmouth"][f] = bone_w(COWS["Z"]["arm"], "Head", True)
    if f in (1, 12, 24, 38):
        Pz = body_pts(COWS["Z"]["arm"]); zp = cow_pos("Z", f); g_ = gz(zp.x, zp.y)
        PRE["zc"][f] = Vector(((Pz[:, 0].max() + Pz[:, 0].min()) / 2, (Pz[:, 1].max() + Pz[:, 1].min()) / 2, g_))
        band = Pz[(np.abs(Pz[:, 1] - (PRE["zc"][f].y + 0.2)) < 0.14) & (Pz[:, 2] > g_ + 0.75) & (Pz[:, 2] < g_ + 1.1)]
        PRE["zflank"][f] = Vector((float(band[:, 0].max()), PRE["zc"][f].y + 0.2, g_ + 0.93))
        rc = rib_centre(COWS["Z"]["arm"])   # t2: the bbox guess framed the hide in FRONT of the ribs; aim at the rib zone itself
        if rc is not None: PRE["zflank"][f] = rc
log("cow measures: Z flank f1 %s, Y spine f104 %s" % (tuple(round(v, 2) for v in PRE["zflank"][1]), tuple(round(v, 2) for v in PRE["spine"][104])))

# ================================================================ camera: ONE continuous FlowCamL move (sheet s2 keys, planner s3f)
def C3(y, dx, z): return Vector((rx(y) + dx, y, z))
FL1, FL12 = PRE["zflank"][1], PRE["zflank"][12]; ZC24, ZC38 = PRE["zc"][24], PRE["zc"][38]
KEYS = [(1, FL1 + Vector((0.45, 0, 0.02)), FL1.copy(), 32.0),
        (12, FL12 + Vector((1.10, 0.02, 0.08)), FL12 + Vector((0, -0.02, -0.02)), 30.0),
        (24, Vector((ZC24.x + 2.45, ZC24.y + 0.20, 1.22)), Vector((ZC24.x, ZC24.y + 0.10, 0.88)), 27.5),
        (38, Vector((ZC38.x + 3.35, ZC38.y + 0.30, 1.50)), Vector((ZC38.x - 0.1, ZC38.y + 0.15, 0.88)), 25.5),
        (52, C3(10.4, 3.40, 1.58), C3(10.4, -1.0, 0.95), 24.5),
        (66, C3(11.5, 3.35, 1.60), C3(11.9, -1.6, 1.15), 24.0),
        (82, C3(12.95, 3.35, 1.62), C3(13.4, -1.0, 1.10), 24.0),
        (98, C3(13.95, 3.30, 1.62), C3(14.1, -0.3, 1.24), 26.0),
        (110, C3(14.5, 3.25, 1.65), C3(14.6, -0.2, 1.48), 27.5)]
_c132 = C3(15.55, 3.10, 1.88); KEYS.append((132, _c132, _c132 + Vector((-0.94, 0.34, 0.215)) * 3.5, 26.0))   # v4: same end direction; the aim point 3.5 m out (10 m made the f110-132 aim spline lurch at f111)
# v4b (motion_check f2-3 ACCEL): from 0.45 m off the hide a constant dolly reads as a fast zoom that dies in 2 frames -
# start the pull-back at 40 % of the chord speed so it builds instead of braking (same keys, same path)
_v0l = (KEYS[1][1] - KEYS[0][1]) / (KEYS[1][0] - KEYS[0][0]) * 0.4; _v0a = (KEYS[1][2] - KEYS[0][2]) / (KEYS[1][0] - KEYS[0][0]) * 0.4
PATH = R4.FlowCamL(KEYS, v0=(_v0l, _v0a))
PATH.key_camera(cam, range(1, NF + 1))
def cam_q(f):
    l_, a_, n_ = PATH.at(f); return l_, (a_ - l_).to_track_quat("-Z", "Y"), n_
CHK["cam_keys"] = [[k[0], [round(v, 3) for v in k[1]], [round(v, 3) for v in k[2]], k[3]] for k in KEYS]
log("camera keyed")

# ================================================================ the people (rig/toonrig.py): HE, hand1, hand3
def walker(x_dx, y0):
    def fn(f):
        y = y0 + VH * (f - 1); return gz3((rx(y) + x_dx, y))
    return fn
def fwd_at(y): return Vector((drx(y), 1.0, 0)).normalized()
def make_steps(root_fn, period=30, swing=12, lead=0.2, side=0.085, phase=0.0):
    """footfalls for a walker on a straight-ish line: each foot lifts every `period` frames for `swing` frames and lands
    `lead` m ahead of the root at landing (both feet planted on the real ground in between)"""
    ev = {"L": [], "R": []}
    for k in range(-6, int(NF / period) + 6):
        for s_, off in (("L", 0.0), ("R", period / 2)):
            fl = phase + k * period + off; fd = fl + swing
            r_ = root_fn(fd); F_ = fwd_at(r_.y); Sd = Vector((F_.y, -F_.x, 0)) * (side if s_ == "L" else -side)
            ev[s_].append((fl, fd, None, gz3(r_ + F_ * lead + Sd), 0.11))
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
def hop_keys(t_, period, phase, amp=0.05, sq=0.025, skip=None):   # body rise on each passing step (two per gait cycle), never in lockstep
    for f in range(-4, NF + 6, 2):
        if skip and skip[0] <= f <= skip[1]: continue   # v4: no walk-bob keys fighting the swat's own squash/lean keys
        ph = 2 * math.pi * 2 * (f - phase) / period
        t_.key(f, hop=amp * (0.5 - 0.5 * math.cos(ph)), squash=1.0 + sq * math.cos(ph))

HE_X, HE_Y0 = 0.75, Y0["Y"] + 0.5
he_root = walker(HE_X, HE_Y0)
he = TR.Toon("he", "he", 1.9, key, cam, seed=3, root=he_root)
HSTEP = make_steps(he_root, period=30, swing=12, lead=0.22, phase=2.0)
he.plant["L"] = plant_fn(HSTEP["L"]); he.plant["R"] = plant_fn(HSTEP["R"])
he.grab["L"] = lambda f: PRE["neck"][max(1, min(NF, int(round(f))))] + Vector((0.03, 0, 0.0)) + Vector((0, 0, 0.035 * math.sin((f - 100) * 1.9))) * bump(100, 102, 105, f)
K = he.key
hop_keys(he, 30, 2.0, 0.045, 0.02, skip=(104, 120))
K(1, dir=1, turn=0.8, pL=1, pR=1, lean=7, tilt=-3, eL=1, eR=1, fL=1, fR=0,
  aLx=0.55, aLy=2.35, aRx=0.95, aRy=3.35,           # L (near): the rope down at his side; R: the lantern pole held forward and up
  eo=0.62, ew=0.0, arc=0.15, mo_open=0.04, mo_smile=0.45, mo_wide=1.0, mo_asym=0.6, brow=-0.05, look=0.15)
for i_, f in enumerate(range(6, 78, 9)):   # a tired trudge, chin up: small looks along the road, the rope arm swinging
    K(f, look=(0.25 if i_ % 2 else 0.05), tilt=(-4 if i_ % 2 else -1), aLx=0.55 + (0.12 if i_ % 2 else -0.08), aLy=2.35 + (0.06 if i_ % 2 else 0.0))
K(78, look=0.1, tilt=-2, mo_smile=0.45, mo_asym=0.6, brow=-0.05, brow_lift=0.0)
K(82, look=-0.95, tilt=7, hdx=-0.04, turn=0.7)                                          # glances back along the herd
K(85, mo_smile=0.85, mo_asym=0.95, eo=0.5, arc=0.25, brow_lift=0.22, mo_teeth=0.6)      # the sly half-grin: he has a plan
K(90, look=-0.85, tilt=8, hdx=-0.05); K(94, brow_lift=0.05)
K(97, look=0.2, tilt=-2, hdx=0.0, turn=0.8, mo_smile=0.6, mo_asym=0.7)
K(99, gL=0.0, aLx=0.55, aLy=2.35); K(101, gL=1.0, fL=1); K(105, gL=1.0); K(107, gL=0.0)   # pats Y's neck (hand contact f101-105)
K(103, look=-0.5, tilt=4)
K(105, look=-0.75, eo=0.85, ew=0.25, brow=-0.22, mo_smile=0.05, mo_asym=0.2, mo_open=0.1, tilt=6)   # notices the vulture: eyes slide over, brows down
# THE SWAT (v4, same beats and contact frame, animated with the principles): a small dip before he reaches for the hat
# (f106.5), hat off (f108), a slow WIND-UP that drops his weight back and holds a beat at the top (f109-110.6), a FAST
# swing through the bird (contact f111.3, 1 frame), FOLLOW-THROUGH past it with his whole body (f112.6), a recoil (f114)
# and a soft SETTLE (f116-118) before the fist-shaking.
K(105.5, squash=0.98, lean=2, aLx=0.5, aLy=2.9)                                  # anticipation starts: weight drops (f105.5-110.7 = 5 f)
K(106.5, squash=0.96, lean=4, aLx=0.45, aLy=3.4)
K(107.5, aLx=0.3, aLy=4.6, squash=1.0, lean=1, fL=1)                               # hand up to the hat
K(108.3, aLx=0.55, aLy=5.8, hat_lift=0.0, squash=1.04, lean=-3, brow=-0.3, mo_open=0.35, mo_smile=-0.3, mo_teeth=1.0, ew=0.5)   # hat off, already going back
K(109.2, aLx=0.95, aLy=6.15, lean=-8, squash=1.08, turn=0.6, tilt=-4)              # top of the wind-up...
K(110.7, aLx=1.03, aLy=6.25, lean=-9.5, squash=1.09, tilt=-5)                     # ...a 1.5 f MOVING hold (still coiling)
K(111.3, aLx=-0.45, aLy=5.3, lean=8, squash=0.95, mo_open=0.75, mo_wide=1.3, turn=0.55, tilt=4)   # SNAP: the swing, contact
K(112.6, aLx=-1.5, aLy=4.3, lean=14, squash=0.92)                                  # follow-through past the bird (~10 % overshoot)
K(114.5, aLx=-1.0, aLy=4.85, lean=7, squash=1.03, mo_open=0.45)                    # recoil
K(117.0, aLx=-0.5, aLy=5.2, lean=3, squash=0.99, tilt=-6)                          # settle (6 f, one decaying wobble)
K(118.5, aLx=0.05, aLy=5.5, turn=0.7, squash=1.0); K(119.5, aLx=0.0, aLy=5.4)
for i_, f in enumerate(range(120, NF + 3, 3)):   # shaking his fist up at the bird, yelling
    K(f, aLx=-0.35 + (0.22 if i_ % 2 else -0.08), aLy=5.25 + (0.18 if i_ % 2 else 0.0), mo_open=0.75 if i_ % 2 else 0.4, tilt=(-12 if i_ % 2 else -8), look=-0.6)
K(120, brow=-0.3, ew=0.7, eo=1.0, mo_wide=1.3, mo_smile=-0.35, mo_teeth=1.0, lean=-4, turn=0.65)
HAT = dict(off=(107.0, 109.0), on=(115.0, 118.0))

h1_root = walker(-3.1, 9.6)
h1 = TR.Toon("hand1", "hand1", 1.85, key, cam, seed=11, root=h1_root)
H1STEP = make_steps(h1_root, period=32, swing=13, lead=0.2, phase=11.0)
h1.plant["L"] = plant_fn(H1STEP["L"]); h1.plant["R"] = plant_fn(H1STEP["R"])
k = h1.key; hop_keys(h1, 32, 11.0, 0.04, 0.02)
THUMBS = dict(aLx=-0.45, aLy=2.25, aRx=0.6, aRy=2.25, eL=1, eR=1, fL=1, fR=0)
k(1, dir=1, turn=0.8, pL=1, pR=1, lean=9, tilt=6, eo=0.5, arc=0.0, mo_smile=0.15, mo_open=0.0, hat_tilt=6, **THUMBS)   # hat low, thumbs in his belt
for i_, f in enumerate(range(4, 58, 11)): k(f, tilt=6 + (3 if i_ % 2 else -1), lean=9 + (2 if i_ % 2 else 0))
k(59, look=0.2, tilt=4); k(64, look=0.85, tilt=-8, hdy=0.04, eo=0.75, lean=4, hat_tilt=0)   # lifts his head and reads the milepost
k(70, look=0.95, tilt=-10, hdy=0.05); k(75, look=0.9, tilt=-9)
k(77, ew=1.0, eo=1.0, brow=0.3, brow_lift=0.25, mo_open=0.45, mo_smile=-0.2, hop=0.08, squash=1.08)   # eyes go wide (3 frames)
k(80, ew=0.0, eo=0.35, arc=-0.3, brow=0.25, brow_lift=0.0, mo_open=0.12, mo_smile=-0.55)
k(81, squash=0.94, hop=-0.1, lean=16, tilt=12, hdy=-0.2, look=0.2, aLx=-0.35, aLy=1.55, aRx=0.45, aRy=1.5, fL=1, fR=0)   # SLUMP: shoulders drop, arms dangle, head hangs
for i_, f in enumerate(range(84, NF + 4, 8)): k(f, squash=0.94 + (0.015 if i_ % 2 else 0.0), lean=16 + (3 if i_ % 2 else 0), tilt=12 + (4 if i_ % 2 else -2), hdy=-0.2)

h3_root = walker(-3.1, 6.6)
h3 = TR.Toon("hand3", "hand3", 1.82, key, cam, seed=31, root=h3_root)
H3STEP = make_steps(h3_root, period=28, swing=12, lead=0.2, phase=19.0)
h3.plant["L"] = plant_fn(H3STEP["L"]); h3.plant["R"] = plant_fn(H3STEP["R"])
k = h3.key; hop_keys(h3, 28, 19.0, 0.04, 0.02)
k(1, dir=1, turn=0.8, pL=1, pR=1, lean=5, tilt=-3, eo=0.55, mo_smile=0.2, aLx=-0.5, aLy=2.0, aRx=0.7, aRy=2.0, fL=1, fR=0)
k(14, eo=0.0, arc=0.3, mo_open=0.15); k(18, mo_open=0.95, mo_wide=0.7, tilt=-14, hdy=0.06, aRx=0.5, aRy=4.7, fR=1)   # a huge yawn, hand to his mouth
k(28, mo_open=0.9, tilt=-12); k(33, mo_open=0.05, eo=0.45, arc=0.0, tilt=-3, hdy=0.0, aRx=0.7, aRy=2.0, fR=0)
k(44, aLx=-0.2, aLy=3.9, eL=-1); k(47, aLx=-0.1, aLy=3.8); k(50, aLx=-0.2, aLy=3.95); k(54, aLx=-0.5, aLy=2.0, eL=1)   # rubs the back of his neck
for i_, f in enumerate(range(58, NF + 4, 10)): k(f, tilt=-3 + (3 if i_ % 2 else 0), look=(0.3 if i_ % 3 == 0 else 0.0))
TOONS = [he, h1, h3]
for t_ in TOONS: t_.solve(list(range(1, NF + 1)))
log("people keyed + solved")

# ================================================================ props: lantern on a pole, rope, moths, breath puffs, fireflies, clouds
LANT = L3.lantern_card("he_lantern", 0.34)
POLE = L3.tube_curve("he_pole", TR.ink_mat(), 0.016, 2)
ROPE = L3.tube_curve("he_rope", S.flat_mat("lead_rope", "#8a6a44", 0.85), 0.009, 3)
LLIGHT = S.point((0, 0, 0), 50.0, "#ffae5c", radius=0.15, name="lantern_light")
POLE_LEN = 1.1; POLE_ANG = math.radians(52.0)
MOTHS = []
for i in range(3):
    me = bpy.data.meshes.new("moth%d" % i); me.from_pydata([(0, 0, 0), (0.012, 0.008, 0), (0.012, -0.008, 0), (-0.012, 0.008, 0), (-0.012, -0.008, 0)], [], [(0, 1, 2), (0, 3, 4)])
    me.materials.append(S.flat_mat("moth", "#d8c8a8", 0.8)); o = bpy.data.objects.new("moth%d" % i, me); sc.collection.objects.link(o); o.rotation_mode = "XYZ"; MOTHS.append(o)
def lantern_state(f):
    """pole base = HE's R hand; pole up-forward in the card plane; lantern swinging ~8 deg, phase-locked to his steps"""
    q = cam.matrix_world.to_quaternion(); X = q @ Vector((1, 0, 0)); Yv = q @ Vector((0, 1, 0))
    base = he.hands["R"].matrix_world.translation.copy()
    tip = base + (X * math.cos(POLE_ANG) + Yv * math.sin(POLE_ANG)) * POLE_LEN
    th = math.radians(8.0) * math.sin(2 * math.pi * 2 * (f - 2.0) / 30.0 + 0.6)
    return q, X, Yv, base, tip, th
def pose_props(f, sub=0.0):
    q, X, Yv, base, tip, th = lantern_state(f)
    L3.set_curve(POLE, [base, tip])
    LANT.location = tip; LANT.rotation_quaternion = q @ Quaternion((0, 0, 1), th)
    cen = tip + (q @ Quaternion((0, 0, 1), th)) @ Vector((0, -0.2, 0))
    LLIGHT.location = cen + (cam.matrix_world.translation - cen).normalized() * 0.06
    LLIGHT.data.energy = 50.0 * (1.0 + 0.02 * math.sin(2 * math.pi * 1.1 * f / FPS + 0.3) + 0.01 * math.sin(2 * math.pi * 0.45 * f / FPS + 1.7))
    for i, m_ in enumerate(MOTHS):   # moths circling the lantern (real motion; no flicker)
        ang = 2 * math.pi * (f / (14.0 + 3 * i)) + i * 2.1; rr = 0.13 + 0.05 * i
        m_.location = cen + Vector((rr * math.cos(ang), rr * math.sin(ang), 0.06 * math.sin(f * 0.37 + i)))
        m_.rotation_euler = (0.3 * math.sin(f * 0.9 + i), 0.2, ang + math.pi / 2); m_.scale = (1.0, 0.4 + 0.6 * abs(math.sin(f * 1.7 + i)), 1.0)
    hand = he.hands["L"].matrix_world.translation.copy(); hl = PRE["halter"][max(1, min(NF, f))]
    mid = hand.lerp(hl, 0.5); sag = max(0.0, 0.22 - 0.12 * max(0.0, (hand - hl).length - 1.0)); mid.z -= sag
    L3.set_curve(ROPE, [hand, mid, hl])
    hat_override(f)
def hat_override(f):
    """f107-118: the hat leaves his head for his L hand, swings, and goes back on (sheet: the swing stops 0.2 m short)"""
    if not he.o_hat: return
    w = smooth(*HAT["off"], f) * (1 - smooth(*HAT["on"], f))
    if w <= 0: return
    q = cam.matrix_world.to_quaternion(); hp = he.hands["L"].matrix_world.translation
    Yv = q @ Vector((0, 1, 0)); X = q @ Vector((1, 0, 0))
    held = hp + Yv * (0.06 * he.u) - X * (0.25 * he.u)
    he.o_hat.location = he.o_hat.location.lerp(held, w)
    # v4: the hat DRAGS behind the hand (tips back on the wind-up, trails through the swing, flips past on the follow-through, settles)
    ang = -25.0 + 80.0 * bump(108.0, 109.4, 111.5, f) + 6.0 * bump(109.2, 110.2, 111.0, f) - 55.0 * bump(110.9, 112.6, 115.5, f) + 12.0 * bump(113.5, 115.5, 118, f)
    he.o_hat.rotation_quaternion = he.o_hat.rotation_quaternion.slerp(q @ Quaternion((0, 0, 1), math.radians(ang)), w)
# breath puffs (Z's sigh f31-46; Y's sigh f107-112): pale, soft, drifting up and fading; parallel to the camera
PUFFS = []
for (who, f0, n) in (("Z", 31, 4), ("Y", 107, 2)):
    for i in range(n):
        m_, va = L3.soft_mat("puff_%s%d" % (who, i), "#dfe8ff", 0.6); o = L3.card("puff_%s%d" % (who, i), 1.0, 1.0, m_)
        cr = o.constraints.new("COPY_ROTATION"); cr.target = cam
        fs = f0 + i * 3; mz = PRE["zmouth" if who == "Z" else "ymouth"]
        rng = random.Random(i * 7 + (3 if who == "Y" else 0))
        dv = Vector((rng.uniform(-0.01, 0.02), rng.uniform(0.012, 0.022), rng.uniform(0.008, 0.016)))
        for f in range(max(1, fs - 1), min(NF, fs + 26) + 1):
            t = max(0, f - fs); m0 = mz[min(NF, fs)] + Vector((0, 0.06, -0.05))
            o.location = m0 + dv * t + Vector((0, 0, 0.004 * t)); s_ = 0.1 + 0.02 * t; o.scale = (s_, s_ * 0.75, 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        for f, al in ((max(1, fs - 1), 0.0), (fs + 2, 0.34), (fs + 12, 0.2), (fs + 25, 0.0)):
            va.outputs[0].default_value = al; va.outputs[0].keyframe_insert("default_value", frame=f)
        PUFFS.append(o)
# fireflies along the far verge: steady glow (no blinking), slow looping drift
FF_M = S.flat_mat("firefly", "#ffe890", 0.5, emit=4.0)
FIREFLIES = []
rng = random.Random(5)
for i in range(10):
    y_ = rng.uniform(6, 20); x_ = rx(y_) - rng.uniform(3.6, 4.4); z_ = rng.uniform(0.35, 1.1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=0.012, location=(x_, y_, gz(x_, y_) + z_)); o = bpy.context.active_object; o.name = "firefly%d" % i
    o.data.materials.append(FF_M); o.visible_shadow = False; FIREFLIES.append((o, Vector(o.location), rng.uniform(0, 6.28), rng.uniform(40, 70)))
    for f in range(1, NF + 1, 2):
        _, P0, ph, T = FIREFLIES[-1]; o.location = P0 + Vector((0.12 * math.sin(2 * math.pi * f / T + ph), 0.2 * math.sin(2 * math.pi * f / (T * 1.3) + ph), 0.08 * math.sin(2 * math.pi * f / (T * 0.7) + ph)))
        o.keyframe_insert("location", frame=f)
# the windmill turning; cloud wisps in the west sky; the sky time-lapse curve (fast f1 -> drift f40 -> racing f116-132)
hub = bpy.data.objects.get("w_windmill_hub")
if hub:
    for f in range(1, NF + 1): hub.rotation_euler.y = 0.4 + 0.05 * f; hub.keyframe_insert("rotation_euler", index=1, frame=f)
def sky_rate(f):   # degrees of sky rotation per frame
    return 1.6 * (1 - smooth(1, 40, f)) + 0.05 + 1.2 * smooth(112, 130, f)
SKYANG = [0.0]
for f in range(1, NF + 2): SKYANG.append(SKYANG[-1] + sky_rate(f))
SKYROT = None; w_ = sc.world
if w_ and w_.use_nodes:
    N_ = w_.node_tree.nodes; Lk = w_.node_tree.links
    env = next((n for n in N_ if n.type == "TEX_ENVIRONMENT"), None)
    if env:   # camera-only copy of the sky, rotated per frame (the lighting copy stays put: no light change)
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N_.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N_.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc_ = next(n for n in N_ if n.type == "TEX_COORD"); Lk.new(tc_.outputs["Generated"], mp2.inputs["Vector"]); Lk.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N_ if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: Lk.new(env2.outputs["Color"], lk.to_socket)
        R0 = mp2.inputs["Rotation"].default_value[2]
        def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0 + math.radians(SKYANG[max(0, min(NF + 1, int(f)))])
CLOUDS = []
CC = Vector((3.8, 14.0, 1.6))
for i, (png, az, el, dist, wdeg) in enumerate((("cloudsoft3_A.png", 175.0, 22.0, 420.0, 26.0), ("cloudsoft4_B.png", 158.0, 34.0, 380.0, 22.0),
                                                ("cloudsoft3_C.png", 196.0, 14.0, 440.0, 30.0), ("cloudsoft4_D.png", 140.0, 26.0, 400.0, 24.0))):
    fp = os.path.join(ROOT, "sprites", png)
    if not os.path.exists(fp): CHK["notes"].append("cloud sprite missing: " + png); continue
    img = bpy.data.images.load(fp, check_existing=True); iw, ih = img.size
    wd = 2 * dist * math.tan(math.radians(wdeg / 2)); ht = wd * ih / max(1, iw)
    m_, va = L3.soft_mat("wisp_%d" % i, "#ffffff", 0.32, img=img, tint="#3a4568"); va.outputs[0].default_value = 0.85   # S1b v2 note: dark blue-grey night wisps
    o = L3.card("wisp_%d" % i, wd, ht, m_)
    for f in range(1, NF + 1):
        azf = az - SKYANG[f] * 0.9; P0 = CC + L3.dvec(azf, el) * dist
        o.location = P0; o.rotation_quaternion = (CC - P0).to_track_quat("Z", "Y")
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    CLOUDS.append(o)
log("props: lantern, rope, %d moths, %d puffs, %d fireflies, %d cloud wisps" % (len(MOTHS), len(PUFFS), len(FIREFLIES), len(CLOUDS)))

# ================================================================ the vulture
VU = L3.vulture("vult"); VU["root"].scale = (0.9, 0.9, 0.9)
def spine(f): return PRE["spine"][max(1, min(NF, int(round(f))))]
def yaw_q(yaw, pitch=0.0, roll=0.0):
    return Quaternion((0, 0, 1), yaw) @ Quaternion((0, 1, 0), pitch) @ Quaternion((1, 0, 0), roll)
FLY_IN = R4.FlowCam([(84, Vector((-5.6, 21.5, 6.6)), Vector((0, 0, 0)), 1), (96, Vector((-2.6, 17.2, 4.2)), Vector((0, 0, 0)), 1),
                     (100, Vector((-0.9, 14.9, 2.4)), Vector((0, 0, 0)), 1), (104, spine(104), Vector((0, 0, 0)), 1)], v0=None)
TAKEOFF = R4.FlowCam([(112, spine(112), Vector((0, 0, 0)), 1), (118, Vector((0.2, 15.2, 2.6)), Vector((0, 0, 0)), 1),
                      (124, Vector((0.04, 16.4, 2.5)), Vector((0, 0, 0)), 1), (128, Vector((1.9, 16.0, 2.2)), Vector((0, 0, 0)), 1)],
                     v0=(Vector((0, 0.03, 0.12)), Vector((0, 0, 0))))
def vel(P_, f): return (P_.at(f + 0.5)[0] - P_.at(f - 0.5)[0])
CAMYAW = lambda f: math.atan2(*(lambda d: (d.y, d.x))(PATH.at(f)[1] - PATH.at(f)[0]))
# the hand-off pose, keyed in CAMERA space (sheet: camera-parented f126-132 so S4 can reproduce the wing-fill frame)
CS_END = dict(fwd=Vector((1.0, 0.0, 0.3)).normalized(), up=Vector((0, 1, 0)), centre=Vector((-0.04, 0.12, -0.47)), flap=-1.25)   # t2: 0.36 m clear left sky showing; closer
def cs_matrix(fwd, up, centre, s_=0.9):
    fwd = fwd.normalized(); left = up.cross(fwd).normalized(); up2 = fwd.cross(left)
    R = Matrix((fwd, left, up2)).transposed()
    org = centre - up2 * (0.38 * s_)
    return Matrix.Translation(org) @ R.to_4x4()
# r6 v4 (user: "the bird... jolty and jerky, not fluid"): same flight, same keys, same gag - but
#  * both paths re-timed by ARC LENGTH with an eased speed profile (the r5 keys were 12/4/4 frames apart: it lurched),
#    and the approach rides along with Y as it lands (it matches Y's walk instead of hitting a moving target);
#  * ONE flap phase integrated from a smoothly changing beat rate (r5 switched rate at f98 and f119: the wings snapped);
#  * flight / perch / take-off poses are BLENDED over 2-3 frames (r5 switched branches at f104/105 and f112: fold, pitch
#    and yaw jumped).
def _arc(P_, fa, fb, n=400):
    pts = [P_.at(fa + (fb - fa) * i / n)[0] for i in range(n + 1)]; L = [0.0]
    for a_, b_ in zip(pts, pts[1:]): L.append(L[-1] + (b_ - a_).length)
    return pts, L
def _at_len(pts, L, s_):
    s_ = max(0.0, min(L[-1], s_)); lo, hi = 0, len(L) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if L[m] <= s_: lo = m
        else: hi = m
    t = (s_ - L[lo]) / max(1e-9, L[lo + 1] - L[lo]); return pts[lo].lerp(pts[lo + 1], t)
FI_PTS, FI_L = _arc(FLY_IN, 84, 104)
TO_PTS, TO_L = _arc(TAKEOFF, 112, 128)
SP104 = spine(104).copy()
def fly_in_pos(f):   # eased to a soft landing: speed falls linearly to Y's walking speed at f104
    u = max(0.0, min(1.0, (f - 84) / 20.0)); s_ = FI_L[-1] * (1 - (1 - u) ** 1.7)
    ride = smooth(92, 104, f)
    return _at_len(FI_PTS, FI_L, s_) + (spine(min(f, 104)) - SP104) * ride
def _takeoff_raw(f):
    u = max(0.0, min(1.0, (f - 112) / 16.0)); s_ = TO_L[-1] * (0.35 * u + 0.65 * u * u)
    if f > 128:   # straight on past the r5 end point at the end speed
        e_ = _at_len(TO_PTS, TO_L, TO_L[-1]); t_ = (e_ - _at_len(TO_PTS, TO_L, TO_L[-1] - 0.05)) / 0.05
        return e_ + t_ * (TO_L[-1] * 1.65 / 16.0) * (f - 128)
    return _at_len(TO_PTS, TO_L, s_)
_TW = (1, 2, 3, 4, 5, 4, 3, 2, 1)
def takeoff_pos(f):  # knocked off: accelerates smoothly away (no lurch); the r5 path's corner at f124 rounded off (a 9-frame
    # weighted average that fades in after the first wing-beats, so it still leaves exactly from the spine at f112)
    w_ = smooth(112, 116, f)
    avg = sum((_takeoff_raw(f + (k - 4) * 1.0) * c for k, c in enumerate(_TW)), Vector()) / sum(_TW)
    return _takeoff_raw(f).lerp(avg, w_)
def _vel(fn, f): return fn(f + 0.5) - fn(f - 0.5)
# one continuous wing-beat phase: rate (rad/frame) glides 0.35 -> flare 1.4 (f97-101) -> folded -> take-off 1.25 -> 0.9
def _rate(f):
    r = 0.35 + (1.4 - 0.35) * smooth(96, 99, f)
    r = r + (1.25 - r) * smooth(110, 112, f)
    r = r + (0.9 - r) * smooth(116, 122, f)
    return r
_PH = [0.0]
for _i in range(1, (NF + 2) * 4 + 1): _PH.append(_PH[-1] + _rate(_i / 4.0) / 4.0)
def wing_ph(f): k_ = max(0.0, min(len(_PH) - 1.001, f * 4.0)); i_ = int(k_); return _PH[i_] + (_PH[i_ + 1] - _PH[i_]) * (k_ - i_)
def _amp(f):   # flap amplitude: glide 0.25, flare 0.9, folded 0 while perched, take-off 1.0 -> 0.55
    a_ = 0.25 + 0.65 * smooth(96, 99, f)
    a_ *= 1 - smooth(102.5, 105, f)
    a_ += 1.0 * smooth(111.5, 114, f) - 0.45 * smooth(116, 122, f) * smooth(111.5, 114, f)
    return a_
def _flight_yaw_pitch(fn, f, win=2):
    v = sum((_vel(fn, f + k) for k in range(-win, win + 1)), Vector()); return math.atan2(v.y, v.x), -math.atan2(v.z, max(1e-4, math.hypot(v.x, v.y)))
YAW_PERCH = math.pi / 2 - 0.5
def _wrap(a_): return (a_ + math.pi) % (2 * math.pi) - math.pi
def vult_world(f, world_only=False):
    """-> (world matrix of the root, pose kwargs, visible)"""
    if f < 84: return None, None, False
    if f <= 126 or world_only:
        perch = smooth(102.5, 105, f) * (1 - smooth(111.5, 113.5, f))    # 0 flying .. 1 standing on Y
        head_w = smooth(102.5, 105, f) * (1 - smooth(111.3, 115.5, f))   # heading eases out slower (no yaw snap at the hit)
        landed = smooth(103.5, 104.5, f); gone = smooth(111.5, 112.5, f)
        # position: the approach until it touches down, then Y's spine, then the take-off path (all continuous at the joins)
        if f <= 104: p = fly_in_pos(f)
        elif f < 112: p = spine(f)
        else: p = takeoff_pos(min(128.0, f)) + _vel(takeoff_pos, 127.5) * max(0.0, f - 128) * 0.6
        # heading + pitch: flight values faded into the perch values and back out
        if f <= 108:
            fy, fp = _flight_yaw_pitch(fly_in_pos, min(103.5, f)); fy = fy + _wrap(YAW_PERCH - fy) * smooth(95, 104.5, f); fp *= 0.6
        else:
            fy, fp = _flight_yaw_pitch(takeoff_pos, max(112.5, f)); fp *= 0.5
        py_ = YAW_PERCH + 0.15 * math.sin((f - 104) * 0.5) * smooth(104, 106, f)
        yaw = fy + _wrap(py_ - fy) * head_w
        flare = smooth(97, 101, f) * (1 - smooth(103, 105.5, f))
        prod = bump(105.5, 107, 108.5, f)
        bp = (fp - 0.7 * flare) * (1 - perch) + (0.15 + PROD_BP * prod + 0.1 * bump(110, 111, 112, f)) * perch
        hp = 0.1 * (1 - perch) + (0.2 * math.sin((f - 104) * 0.9) * (1 - prod) + PROD_HP * prod) * perch
        kw = dict(flap=_amp(f) * math.sin(wing_ph(f)), fold=perch, spread=1.0, body_pitch=bp, head_pitch=hp,
                  head_yaw=0.35 * math.sin((f - 104) * 0.6) * perch,
                  crouch=0.6 * bump(103, 104.5, 107, f) + 0.8 * bump(109, 111, 112.5, f),
                  leg_ang=math.radians(70) * (1 - smooth(97, 101, f)) - math.radians(35) * flare * (1 - landed) + math.radians(70) * smooth(113, 117, f))
        pitch_tilt = (fp * 0.3) * gone
        return Matrix.Translation(p) @ yaw_q(yaw, pitch_tilt).to_matrix().to_4x4(), kw, True
    # f126-132: camera space. The world flight (extrapolated past f128 straight at the lens) blends into the end pose
    l_, q_, _ = cam_q(f); Cm = Matrix.Translation(l_) @ q_.to_matrix().to_4x4()
    wp = takeoff_pos(min(128.0, f)) + _vel(takeoff_pos, 127.5) * max(0.0, f - 128) * 0.6
    cs_p = Cm.inverted() @ wp
    vv = (Cm.inverted().to_3x3() @ _vel(takeoff_pos, 127.5)).normalized()
    u = smooth(125, 135, f)   # v4b: still easing in at f132 (r5 finished at f131: the wing stopped dead in the lens)
    # v4: start the hand-off FROM the world flight pose (r5 started from a velocity frame: a twist at f126/127)
    Mw, _, _ = vult_world(f, world_only=True); Mc = Cm @ cs_matrix(CS_END["fwd"], CS_END["up"], CS_END["centre"])
    lw, rw, _ = Mw.decompose(); lc, rc, _ = Mc.decompose()
    M = Matrix.Translation(lw.lerp(lc, u)) @ rw.slerp(rc, u).to_matrix().to_4x4()
    flap = _amp(f) * math.sin(wing_ph(f)) * (1 - u) + CS_END["flap"] * u + 0.05 * math.sin(f * 2.0) * u
    kw = dict(flap=flap, fold=0.0, body_pitch=0.0, head_pitch=0.1, leg_ang=math.radians(70))
    return M, kw, True
PROD_BP, PROD_HP = 0.5, 0.9
def place_vult(f):
    M, kw, vis = vult_world(f)
    for o in [VU["root"]] + list(VU["root"].children_recursive): o.hide_render = not vis
    if not vis: return
    loc, rot, _ = M.decompose(); VU["root"].location = loc; VU["root"].rotation_quaternion = rot
    L3.vulture_pose(VU, **kw)
# the beak prod (f107): find the body/head pitch that puts the beak tip ON Y's spine skin
sc.frame_set(107); bpy.context.view_layer.update(); beak = bpy.data.objects["vult_beak"]
best = None; PY107 = body_pts(YARM)
for bp_ in [x * 0.1 for x in range(2, 9)]:
    for hp_ in [x * 0.1 for x in range(4, 16)]:
        PROD_BP, PROD_HP = bp_, hp_; place_vult(107); bpy.context.view_layer.update()
        tip = beak.matrix_world @ max((v.co for v in beak.data.vertices), key=lambda c: c.x)
        P = PY107; near = P[np.hypot(P[:, 0] - tip.x, P[:, 1] - tip.y) < 0.05]
        if not len(near): continue
        d = tip.z - float(near[:, 2].max())
        if best is None or abs(d - 0.005) < abs(best[0] - 0.005): best = (d, bp_, hp_)
if best: PROD_BP, PROD_HP = best[1], best[2]
CHK["beak_prod_f107_gap_m"] = round(best[0], 3) if best else None
log("vulture built; prod pitch body %.1f head %.1f, tip-to-hide %s" % (PROD_BP, PROD_HP, CHK["beak_prod_f107_gap_m"]))
CHK["vulture_camera_space_keys"] = {}
for f in range(126, NF + 1):
    M, kw, _ = vult_world(f); l_, q_, _ = cam_q(f); Cm = Matrix.Translation(l_) @ q_.to_matrix().to_4x4()
    CHK["vulture_camera_space_keys"][f] = dict(matrix=[[round(x, 5) for x in row] for row in (Cm.inverted() @ M)], pose={k_: round(v_, 4) for k_, v_ in kw.items()})

# ================================================================ DOF plan
def he_face(f): return he_root(f) + Vector((0, 0, 1.6))
def vult_c(f):
    M, _, vis = vult_world(f); return (M @ Vector((0, 0, 0.35))) if vis else None
def dof_at(f):
    if f <= 14: return PRE["zflank"][1].lerp(PRE["zflank"][12], (f - 1) / 11.0), 2.8
    zc = cow_pos("Z", f) + Vector((0, 0, 0.9)); yc = cow_pos("Y", f) + Vector((0, 0, 0.9))
    if f <= 24: return PRE["zflank"][12].lerp(zc, smooth(14, 24, f)), 2.8 + 2.8 * smooth(14, 30, f)
    if f <= 52: return zc, 5.6
    if f <= 88: return zc.lerp(yc, smooth(52, 70, f)), 5.6
    if f <= 110: return yc.lerp(he_face(f), smooth(88, 98, f)), 5.6
    vc = vult_c(f) or yc
    return he_face(f).lerp(vc, smooth(110, 116, f)), 5.6

# ================================================================ checks over every frame (positions, gaps, camera, cards, contact)
def wd(nm, f):
    _, p, yw, _ = TRACK[nm][f - 1]; return RC.wdiscs(Vector((p.x, p.y, 0)), yw, DISC)
PEOPLE = {"HE": he_root, "hand1": h1_root, "hand3": h3_root}
mins = dict(cow_cow=(9, None, 0), person_cow=(9, None, 0), he_card_y=(9, 0), hand1_post=(9, 0), cam_fence=(9, 0), cam_body=(9, None, 0), person_person=(9, None, 0))
CW = list(COWS)
for f in range(1, NF + 1):
    D = {nm: wd(nm, f) for nm in CW}
    for i, n1 in enumerate(CW):
        for n2 in CW[i + 1:]:
            g = min((c - q).length - r - rq for c, r in D[n1] for q, rq in D[n2])
            if g < mins["cow_cow"][0]: mins["cow_cow"] = (round(g, 3), (n1, n2), f)
    pp = {k_: Vector((fn(f).x, fn(f).y, 0)) for k_, fn in PEOPLE.items()}
    for pn, pv in pp.items():
        for nm in CW:
            g = min((pv - q).length - 0.28 - rq for q, rq in D[nm])
            if g < mins["person_cow"][0]: mins["person_cow"] = (round(g, 3), (pn, nm), f)
    l_, q_, _ = cam_q(f); X_ = q_ @ Vector((1, 0, 0)); X_.z = 0; X_.normalize()
    hc = pp["HE"]; seg = [hc + X_ * (0.3 * t / 4.0) for t in range(-4, 5)]   # HE's card footprint: a segment across the view
    g = min((s_ - q).length - rq for s_ in seg for q, rq in D["Y"])
    if g < mins["he_card_y"][0]: mins["he_card_y"] = (round(g, 3), f)
    g = (pp["hand1"] - MILE_XY).length - 0.28 - 0.065
    if g < mins["hand1_post"][0]: mins["hand1_post"] = (round(g, 3), f)
    ks_ = list(pp)
    for i, n1 in enumerate(ks_):
        for n2 in ks_[i + 1:]:
            g = (pp[n1] - pp[n2]).length - 0.56
            if g < mins["person_person"][0]: mins["person_person"] = (round(g, 3), (n1, n2), f)
    g = (rx(l_.y) + 4.6) - l_.x - 0.08
    if g < mins["cam_fence"][0]: mins["cam_fence"] = (round(g, 3), f)
    c2 = Vector((l_.x, l_.y, 0))
    for nm in CW:
        if f == 1 and nm == "Z": continue
        g = min((c2 - q).length - rq for q, rq in D[nm]) if l_.z < 1.7 else 9
        if g < mins["cam_body"][0]: mins["cam_body"] = (round(g, 3), nm, f)
    for pn, pv in pp.items():
        g = (c2 - pv).length - 0.3
        if g < mins["cam_body"][0]: mins["cam_body"] = (round(g, 3), pn, f)
CHK["gaps"] = mins
# camera: speed, rotation, top of frame
rows = []
for f in range(1, NF + 1):
    l_, q, n_ = cam_q(f); fw = q @ Vector((0, 0, -1)); half_v = math.atan(18.0 / n_); hfov = 2 * math.atan(10.125 / n_)
    top = q @ Vector((0, math.tan(half_v), -1)).normalized(); el_top = math.degrees(math.asin(max(-1, min(1, top.z))))
    pit = math.degrees(math.asin(max(-1, min(1, fw.z))))
    l2, q2, _ = cam_q(min(NF, f + 1) if f < NF else f); l0, q0, _ = cam_q(max(1, f - 1))
    fw2 = q2 @ Vector((0, 0, -1)); fw0 = q0 @ Vector((0, 0, -1)); span = (min(NF, f + 1) - max(1, f - 1))
    rot = math.acos(max(-1, min(1, fw0.dot(fw2)))) / hfov * FPS / max(1, span); tr_ = (l2 - l0).length * FPS / max(1, span)
    rows.append(dict(f=f, rot=round(rot, 3), mps=round(tr_, 3), top=round(el_top, 1), pitch=round(pit, 1), z=round(l_.z, 2)))
CHK["camera"] = dict(peak_rot_fws=max(r["rot"] for r in rows), peak_rot_f=max(rows, key=lambda r: r["rot"])["f"],
                     min_mps=min(r["mps"] for r in rows), min_mps_f=min(rows, key=lambda r: r["mps"])["f"], max_mps=max(r["mps"] for r in rows),
                     max_top_el_f1_108=max(r["top"] for r in rows if r["f"] <= 108), max_top_el=max(r["top"] for r in rows),
                     pitch_range_f1_108=[min(r["pitch"] for r in rows if r["f"] <= 108), max(r["pitch"] for r in rows if r["f"] <= 108)],
                     z_range=[min(r["z"] for r in rows), max(r["z"] for r in rows)],
                     stopped=[r["f"] for r in rows if r["rot"] < 0.005 and r["mps"] < 0.05])
# hoof slide (planted hooves over their stance frames) for Z f30-50, F1 f50-70, Y f90-110
def slide(nm, fa, fb):
    arm = COWS[nm]["arm"]; bones = L3.hoof_bones(arm)[:4]; H = {b: [] for b in bones}
    for f in range(fa, fb + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        for b in bones: H[b].append(bone_w(arm, b))
    worst = 0.0; tot = []
    for b, ps in H.items():
        zmin = min(p.z for p in ps)
        for p0, p1 in zip(ps, ps[1:]):
            if p0.z < zmin + 0.02 and p1.z < zmin + 0.02:
                d = math.hypot(p1.x - p0.x, p1.y - p0.y); worst = max(worst, d); tot.append(d)
    return dict(max_mm_per_f=round(worst * 1000, 1), mean_mm_per_f=round(1000 * sum(tot) / max(1, len(tot)), 1), stance_samples=len(tot))
CHK["hoof_slide"] = {"Z_f30_50": slide("Z", 30, 50), "F1_f50_70": slide("F1", 50, 70), "Y_f90_110": slide("Y", 90, 110)}
# cards parallel + vulture contact + lens clearance + pat contact (pose every frame)
CARDS = []
for t_ in TOONS:
    CARDS += [t_.o_body, t_.o_head, t_.o_face] + ([t_.o_hat] if t_.o_hat else []) + ([t_.o_tails] if t_.o_tails else [])
CARDS += [LANT] + PUFFS
card_worst = 0.0; vfeet = []; lens = (9.0, 0); pat = []; hatgap = (9.0, 0); vu_tops = []
from bpy_extras.object_utils import world_to_camera_view as w2c
legs = [o for o in VU["parts"] if "_leg" in o.name]
VTR = []
for f in range(1, NF + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for t_ in TOONS: t_.pose(f)
    pose_props(f); place_vult(f); bpy.context.view_layer.update()
    if f >= 84: VTR.append((f, VU["root"].matrix_world.translation.copy(), VU["root"].matrix_world.to_quaternion(), VU["W"]["L"][0].rotation_euler.x))
    cz = cam.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    for o in CARDS:
        zz = o.matrix_world.to_quaternion() @ Vector((0, 0, 1)); ang = math.degrees(math.acos(max(-1, min(1, abs(zz.dot(cz))))))
        card_worst = max(card_worst, ang)
    if 104 <= f < 112:
        feet = [lo.matrix_world @ min((v.co for v in lo.data.vertices), key=lambda c: c.z) for lo in legs]
        P = body_pts(YARM)
        for ft in feet:
            near = P[np.hypot(P[:, 0] - ft.x, P[:, 1] - ft.y) < 0.05]
            if len(near): vfeet.append((f, round(ft.z - float(near[:, 2].max()), 3)))
    if f >= 112:
        cl = cam.matrix_world.translation; vp = L3.vulture_points(VU, 2)
        d = min((p - cl).length for p in vp)
        if d < lens[0]: lens = (round(d, 3), f)
    if 101 <= f <= 105:
        hp = he.hands["L"].matrix_world.translation; P = body_pts(YARM); pat.append((f, round(float(np.min(np.linalg.norm(P - np.array(hp), axis=1))), 3)))
    if 110 <= f <= 114 and he.o_hat:
        vc = vult_c(f)
        if vc is not None:
            hv = w2c(sc, cam, he.o_hat.matrix_world.translation); vv = w2c(sc, cam, vc)
            hatgap = min(hatgap, (round(math.hypot((hv.x - vv.x) * 1080 / 1920 * 16 / 9, hv.y - vv.y), 3), f))
CHK["cards_parallel_worst_deg"] = round(card_worst, 4)
CHK["toon_screen"] = {}
for f in (12, 30, 52, 66, 76, 90, 104):
    sc.frame_set(f); bpy.context.view_layer.update()
    for t_ in TOONS:
        t_.pose(f); bpy.context.view_layer.update(); v = w2c(sc, cam, t_.o_head.matrix_world.translation)
        CHK["toon_screen"]["%s_f%d" % (t_.name, f)] = (round(v.x, 2), round(v.y, 2), round(v.z, 2), [round(x, 2) for x in t_.o_head.matrix_world.translation], tuple(round(x, 2) for x in t_.o_head.scale), t_.o_head.hide_render)
print("CHK toon_screen", CHK["toon_screen"], flush=True)
acc = [((VTR[i + 1][1] - 2 * VTR[i][1] + VTR[i - 1][1]).length, VTR[i][0]) for i in range(1, len(VTR) - 1) if VTR[i][0] < 126]
rot_ = [(math.degrees(VTR[i][2].rotation_difference(VTR[i + 1][2]).angle), VTR[i][0]) for i in range(len(VTR) - 1) if VTR[i][0] < 126]
wjump = [(abs((VTR[i + 1][3] - VTR[i][3]) - (VTR[i][3] - VTR[i - 1][3])), VTR[i][0]) for i in range(1, len(VTR) - 1)]
CHK["vulture_smooth"] = dict(max_accel_m_per_f2=tuple(round(x, 3) if isinstance(x, float) else x for x in max(acc)), max_turn_deg_per_f=tuple(round(x, 1) if isinstance(x, float) else x for x in max(rot_)),
                             max_wing_jerk=tuple(round(x, 3) if isinstance(x, float) else x for x in max(wjump)))
print("CHK vulture_smooth", CHK["vulture_smooth"], flush=True)
CHK["vulture_feet_to_spine_m"] = dict(min=min([d for _, d in vfeet] or [9]), max=max([d for _, d in vfeet] or [9]), n=len(vfeet))
CHK["vulture_lens_clearance"] = lens
CHK["pat_hand_to_neck_m"] = pat
CHK["hat_to_bird_screen_fh_f110_114"] = hatgap
for k_ in ("gaps", "camera", "hoof_slide", "cards_parallel_worst_deg", "vulture_feet_to_spine_m", "vulture_lens_clearance", "pat_hand_to_neck_m", "beak_prod_f107_gap_m", "light_ok"):
    print("CHK", k_, CHK[k_], flush=True)
json.dump(CHK, open(os.path.join(HERE, "dbg", "s3_checks_%s.json" % TAG), "w"), indent=1, default=str)
if "--simonly" in a:
    log("SIMONLY done"); sys.exit(0)

# ================================================================ render
FACEPNG = TR.paint_faces(TOONS, list(range(1, NF + 1)))
log("faces painted")
os.makedirs(OUT, exist_ok=True)
LOCK = os.path.join(HERE, "dbg", "gpu_lock"); HELD = [False]
def _free():
    if HELD[0] and os.path.isdir(LOCK): os.rmdir(LOCK)
    HELD[0] = False
if "--lock" in a:   # hold the shared GPU lock only for the render loop (setup + sim run without it)
    import atexit
    log("waiting for the GPU lock")
    while True:
        try: os.mkdir(LOCK); break
        except FileExistsError: time.sleep(10)
    HELD[0] = True; atexit.register(_free); log("GPU lock taken")
for f in FRAMES:
    sc.frame_set(f)
    foc, fst = dof_at(f); l_, q_, n_ = cam_q(f)
    cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.2, (foc - l_).dot(q_ @ Vector((0, 0, -1))))
    def pose_all(f_, sub):
        if SKYROT: SKYROT(f_)
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        pose_props(f_, sub); place_vult(f_)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
    log("frame %d" % f)
if HELD[0]: _free(); log("GPU lock released")
log("DONE")
