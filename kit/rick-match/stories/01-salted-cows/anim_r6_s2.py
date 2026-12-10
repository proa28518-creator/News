"""r6 TOWN (user notes 2026-12-02): opens behind the wipe cow (r6lib_pen.py; the corral is anim_r6_s2a.py, cut at f32).
No cloud bank, no descent, no push into the sign: the camera holds the buyer at eye level and drifts slowly right with him
to a two-shot with the BY THE POUND sign in the background (lens fixed). The buyer's strut is slower and starts in frame.
Run: blender -b --factory-startup -P anim_r6_s2.py -- --out dbg/r6p_pen_v1 --pct 50 --eevee --frames 32-113
--- r4 notes follow ---
01 salted cows r4 - SECTION 2 (DIRECTION_S2_V1.md), the TOWN render: S2 frames 36-114 (VO 14.95-18.20 s), morning.
"You see, tomorrow a rich city buyer was paying for these cows by the pound."
The crane comes down out of the camera-only cloud bank (joined to the corral render at f38) into the market: the BUYER struts
in (cane twirl, nose up, hat tip, the fat bill wad fanned and slapped), two painter cows finish a sign lying face-up and flip it
up - SLAM - "PAY BY THE / POUND!" with a painted fat black cow; the buyer's take, two eager steps, the cane POKE into the wet
belly, the presenter pose, and the camera pushes on into the black paint until it fills the frame (f112-114).
blender -b --factory-startup -P anim_r4_s2.py -- --out DIR [--samples 8] [--pct 30] [--frames 36-114 | 40,60,80] [--simonly]
Flicker lock: fixed seed, no motion blur, no adaptive sampling. Nothing in r4lib/sets/toonrig is changed (s2lib.py)."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import toonrig as TR
import r4lib as R4
import s2lib as L2

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "r4_s2_town")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "30"))
F0, F1 = 28, 114   # v3: hard cut from the corral at f28 ("a rich...", right after "tomorrow")
OUTOFF = int(arg("--outoff", "27"))   # v4: the corral is gone (clip A runs to the cut); the town is the section: f28 -> f0001
fr = arg("--frames", "%d-%d" % (F0, F1 - 1))
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
FPS = 24; T0 = time.time()
TF = list(range(F0, F1 + 1)); KF = list(range(F0 - 6, F1 + 5))   # keyed a little past both ends
def log(*x): print("[s2 %.0fs]" % (time.time() - T0), *x, flush=True)
ease, smoother, lerp = L2.ease, L2.smoother, L2.lerp
CHK = dict(notes=[])

# ================================================================ 1. the set (cached) and the camera
bpy.ops.wm.read_factory_settings(use_empty=True)
BUILD_CAM = (0.8, 5.5, 1.5)   # the set's clear() rings keep grass, stones and hens off the push line
CACHE = R4.set_cache_path(HERE, "s2_town_set", "v1", BUILD_CAM)
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); log("set cache hit", os.path.basename(CACHE))
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.use_persistent_data = True; sc.render.resolution_percentage = PCT; sc.render.fps = FPS
sc.frame_start = F0; sc.frame_end = F1
if "--eevee" in a: R4.use_eevee(); log("EEVEE preview")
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

# the ground: ray down onto the fine yard patch (the set's gz is a closure that the cache does not keep)
_yd = bpy.data.objects.get("yard_detail")
_YB = BVHTree.FromPolygons([_yd.matrix_world @ v.co for v in _yd.data.vertices], [p.vertices[:] for p in _yd.data.polygons]) if _yd else None
def gz(x, y):
    if _YB is not None:
        h = _YB.ray_cast(Vector((x, y, 20.0)), Vector((0, 0, -1)), 40.0)
        if h[0] is not None: return h[0].z
    return S.market_gz(x, y) + 0.004
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
_dg = bpy.context.evaluated_depsgraph_get()
def floor_at(x, y, z0=2.2):   # the walkable floor (porch boards or the ground) under a point, before any rig exists
    hit, loc, nrm, idx, ob, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, z0)), Vector((0, 0, -1)), distance=5.0)
    if hit and loc.z > gz(x, y) - 0.05: return loc.z, ob.name
    return gz(x, y), "ground"

import r6lib_pen as P6
def _ck(f, l, at, n=25.0): return (f, Vector((l[0], l[1], gz(l[0], l[1]) + l[2])), Vector((at[0], at[1], gz(at[0], at[1]) + at[2])), n)
# r6: eye level, slow. f26-40 nearly still (the wipe cow covers f28-36, the buyer is revealed walking in by f37), then a slow
# drift right with his strut, landing on the buyer + sign two-shot by f84 and holding (tiny drift) to the end
TOWN6 = [_ck(22, (-0.46, 2.70, 1.42), (-0.42, 7.00, 1.12)),   # v3: no wipe cows, so eye level (1.42-1.46 m) from the first frame;
         _ck(28, (-0.45, 2.70, 1.42), (-0.40, 7.00, 1.12)),   # v2's one slow even drift right, then a hold on the grin + sign
         _ck(40, (-0.43, 2.71, 1.42), (-0.24, 7.02, 1.13)),
         _ck(70, (-0.29, 2.78, 1.44), (0.15, 7.11, 1.16)),
         _ck(100, (-0.15, 2.85, 1.46), (0.55, 7.20, 1.20)),
         _ck(126, (-0.13, 2.87, 1.46), (0.60, 7.21, 1.21))]
PATH = L2.S2Path(TOWN6)
log("camera: r6 town keys", [(k[0], tuple(round(v, 2) for v in k[1])) for k in TOWN6])
PATH.key_camera(cam, KF)

# ================================================================ 2. set moves (DIRECTION s5.2) - our own code, sets.py untouched
moved = []
for nm in ("hitch_e", "hitch_e_reins", "horse2", "horse3"):
    o = bpy.data.objects.get(nm)
    if o: o.location.x += 3.4; moved.append(nm)
for o in list(bpy.data.objects):   # the barrel at (8.5, 9.5) would stand in horse3's new spot
    if o.parent is None and o.name.startswith("barrel") and (Vector(o.location[:2]) - Vector((8.5, 9.5))).length < 0.4:
        o.location = Vector((7.55, 10.35, gz(7.55, 10.35))); moved.append(o.name)
for nm in ("tumbleweed5",):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True); moved.append("-" + nm)
log("set moves", moved)

# ================================================================ 3. the sign: board, hinge, legs, chocks, struts
HINGE = Vector((1.45, 7.4, 0.15)); BW, BH, BT = 2.2, 2.6, 0.06
TEX = os.path.join(HERE, "tex", "s2")
def img(fn, noncolor=False):
    im = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im
def sign_material():
    m = bpy.data.materials.new("s2_sign"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    b = N["Principled BSDF"]
    tb = N.new("ShaderNodeTexImage"); tb.image = img("sign_base.png")
    tf = N.new("ShaderNodeTexImage"); tf.image = img("sign_final.png")
    tt = N.new("ShaderNodeTexImage"); tt.image = img("sign_time.png", True); tt.interpolation = "Closest"
    tr = N.new("ShaderNodeTexImage"); tr.image = img("sign_rough.png", True)
    now = N.new("ShaderNodeValue"); now.name = "NOW"; now.outputs[0].default_value = 0.0
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; Lk(tt.outputs["Color"], lt.inputs[0]); Lk(now.outputs[0], lt.inputs[1])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; Lk(lt.outputs[0], mx.inputs["Factor"])
    Lk(tb.outputs["Color"], [x for x in mx.inputs if x.identifier == "A_Color"][0]); Lk(tf.outputs["Color"], [x for x in mx.inputs if x.identifier == "B_Color"][0])
    Lk(mx.outputs[2], b.inputs["Base Color"]); Lk(tr.outputs["Color"], b.inputs["Roughness"])
    bw = N.new("ShaderNodeRGBToBW"); Lk(mx.outputs[2], bw.inputs[0])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.002; Lk(bw.outputs[0], bp.inputs["Height"]); Lk(bp.outputs[0], b.inputs["Normal"])
    for k_, v_ in (("Specular IOR Level", 0.6),):
        if k_ in b.inputs: b.inputs[k_].default_value = v_
    return m, now
SIGN_M, NOW = sign_material()
WOOD = S.M_plank("#9a7a58", "s2_sign_back")
hinge = bpy.data.objects.new("s2_hinge", None); sc.collection.objects.link(hinge); hinge.location = HINGE; hinge.rotation_mode = "XYZ"
def box_mesh(name, x0, x1, y0, y1, z0, z1, front_uv=False):
    me = bpy.data.meshes.new(name)
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    Fc = [(4, 5, 6, 7), (0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(V, [], Fc); uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = V[me.loops[li].vertex_index]
            uv.data[li].uv = ((v[0] - x0) / (x1 - x0), (v[1] - y0) / (y1 - y0)) if poly.index == 0 else ((v[0] + v[2]) * 0.8, (v[1] + v[2]) * 0.8)
        poly.material_index = 0 if (poly.index == 0 and front_uv) else 1
    return me
bme = box_mesh("s2_board", -BW / 2, BW / 2, 0.0, BH, 0.0, BT, True); bme.materials.append(SIGN_M); bme.materials.append(WOOD)
BOARD = bpy.data.objects.new("s2_board", bme); sc.collection.objects.link(BOARD); BOARD.parent = hinge
for p in bme.polygons: p.use_smooth = False
# back battens (two cross planks on the back) - part of the board object family
for i, yy in enumerate((0.55, 1.95)):
    o = bpy.data.objects.new("s2_batten%d" % i, box_mesh("s2_batten%d" % i, -BW / 2 + 0.06, BW / 2 - 0.06, yy, yy + 0.14, -0.035, 0.0)); o.data.materials.append(WOOD); o.data.materials.append(WOOD)
    sc.collection.objects.link(o); o.parent = BOARD
# hinge legs (0.15 m blocks the bottom edge sits on) + the two chocks the top edge lay on
STATIC_NEW = []
for x in (0.55, 2.35):
    o = bpy.data.objects.new("s2_leg", box_mesh("s2_leg", x - 0.07, x + 0.07, 7.33, 7.47, gz(x, 7.4) - 0.02, 0.15)); o.data.materials.append(WOOD); o.data.materials.append(WOOD); sc.collection.objects.link(o); STATIC_NEW.append(o)
for x in (0.6, 1.92):
    o = bpy.data.objects.new("s2_chock", box_mesh("s2_chock", x - 0.13, x + 0.13, 9.58, 9.82, gz(x, 9.7) - 0.02, 0.15)); o.data.materials.append(WOOD); o.data.materials.append(WOOD); sc.collection.objects.link(o); STATIC_NEW.append(o)
# struts: hinged on the back at 1/3 height, stowed flat pointing up the back; they swing down and hit the ground at f80
ST_H, ST_L = 0.9, 1.62
STRUTS = []
for i, x in enumerate((-0.72, 0.72)):
    pv = bpy.data.objects.new("s2_strut_piv%d" % i, None); sc.collection.objects.link(pv); pv.parent = BOARD; pv.location = (x, ST_H, -0.035); pv.rotation_mode = "XYZ"
    o = bpy.data.objects.new("s2_strut%d" % i, box_mesh("s2_strut%d" % i, -0.035, 0.035, 0.0, ST_L, -0.05, 0.0)); o.data.materials.append(WOOD); o.data.materials.append(WOOD)
    sc.collection.objects.link(o); o.parent = pv; STRUTS.append((pv, o))

def pchip(keys, f):
    """monotone cubic through (f, v) keys (Fritsch-Carlson) - no overshoot, zero slope at the ends"""
    xs = [k[0] for k in keys]; ys = [k[1] for k in keys]
    if f <= xs[0]: return ys[0]
    if f >= xs[-1]: return ys[-1]
    n = len(xs); d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1): m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 3 * (xs[i + 1] - xs[i - 1]) / ((2 * xs[i + 1] - xs[i] - xs[i - 1]) / d[i - 1] + (xs[i + 1] + xs[i] - 2 * xs[i - 1]) / d[i])
    i = max(j for j in range(n - 1) if xs[j] <= f); h = xs[i + 1] - xs[i]; t = (f - xs[i]) / h
    return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]
TH_KEYS = [(60, 0.0), (69, 0.0), (71, 1.0), (72, 2.5), (75, 35.0), (78, 70.0), (80, 84.0)]
SHUD = [(80, 84.0), (81, 86.0), (82, 82.6), (83, 85.0), (84, 84.0)]   # the slam shudder: +-2 deg, two decaying bounces
def theta(f):
    if f >= 80: return pchip(SHUD, f) if f <= 84 else 84.0
    return pchip(TH_KEYS, f)
def board_M(f):
    return Matrix.Translation(HINGE) @ Matrix.Rotation(math.radians(theta(f)), 4, "X")
def board_pt(f, x, y, z=BT):   # board-local (x across, y up the board, z out of the face) -> world
    return board_M(f) @ Vector((x, y, z))
def strut_M(f, i, alpha):
    x = (-0.72, 0.72)[i]
    return board_M(f) @ Matrix.Translation((x, ST_H, -0.035)) @ Matrix.Rotation(math.radians(alpha), 4, "X")
def strut_foot(f, i, alpha): return strut_M(f, i, alpha) @ Vector((0, ST_L, -0.025))
# the deployed angle: the foot on the ground behind the standing board
_best = None
for al in np.linspace(-170, -60, 221):
    p = strut_foot(84, 0, al); g = p.z - gz(p.x, p.y)
    if g >= 0.0 and (_best is None or g < _best[1]): _best = (al, g)
ALPHA_DOWN = _best[0] if _best else -125.0
def alpha_want(f):
    if f < 74: return 0.0
    if f < 80: return ALPHA_DOWN * ((f - 74) / 6.0) ** 2           # gravity takes them as the board passes ~50 deg
    b = {80: 0.0, 81: 6.0, 82: 0.0, 83: 2.5, 84: 0.0}
    return ALPHA_DOWN + b.get(int(f), 0.0)
ALPHA = {}
for f in KF:
    for i in (0, 1):
        al = alpha_want(f)
        while al < -0.5 and strut_foot(f, i, al).z < gz(*strut_foot(f, i, al)[:2]) + 0.005: al += 1.0   # never into the ground
        ALPHA[(f, i)] = al
for f in KF:
    hinge.rotation_euler.x = math.radians(theta(f)); hinge.keyframe_insert("rotation_euler", index=0, frame=f)
    for i, (pv, o) in enumerate(STRUTS):
        pv.rotation_euler.x = math.radians(ALPHA[(f, i)]); pv.keyframe_insert("rotation_euler", index=0, frame=f)
log("board keyed; strut deployed angle %.1f, foot %s" % (ALPHA_DOWN, tuple(round(v, 2) for v in strut_foot(84, 0, ALPHA_DOWN))))
def board_local(f, p):   # world point -> board-local (x, y, z) at frame f
    return board_M(f).inverted() @ p
def box_sd(q, lo, hi):   # signed distance from a local point to an axis box
    d = Vector([max(lo[k] - q[k], q[k] - hi[k]) for k in range(3)])
    out = Vector([max(0.0, d[k]) for k in range(3)]).length
    return out if out > 0 else max(d)
BOARD_LO, BOARD_HI = Vector((-BW / 2, 0.0, -0.035)), Vector((BW / 2, BH, BT))
def board_gap(f, pts):
    Mi = board_M(f).inverted(); return min(box_sd(Mi @ p, BOARD_LO, BOARD_HI) for p in pts)
def strut_gap(f, pts):
    m = 9.0
    for i in (0, 1):
        Mi = strut_M(f, i, ALPHA[(int(f), i)]).inverted()
        m = min(m, min(box_sd(Mi @ p, Vector((-0.035, 0.0, -0.05)), Vector((0.035, ST_L, 0.0))) for p in pts))
    return m

# ================================================================ 4. foreground props: paint bucket, drips, dropped brush, flecks, dust
BUCKET_XY = (2.3, 6.6)
BUCKET = S.bucket((BUCKET_XY[0], BUCKET_XY[1], gz(*BUCKET_XY)), 0.6, 0.34)
red_m = S.flat_mat("s2_red_paint", "#c82a1e", 0.25); blk_m = S.flat_mat("s2_black_paint", "#141214", 0.15)
rr = random.Random(5)
for k in range(14):   # the trail of red drips from the bucket to the board's foot
    t = k / 13.0; x = lerp(2.28, 2.12, t) + rr.uniform(-0.05, 0.05); y = lerp(6.78, 7.28, t) + rr.uniform(-0.03, 0.03); r_ = rr.uniform(0.018, 0.045)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r_, depth=0.006, location=(x, y, gz(x, y) + 0.004)); o = bpy.context.active_object; o.name = "s2_drip%d" % k
    o.scale.y = rr.uniform(0.6, 1.0); o.rotation_euler.z = rr.uniform(0, 3); o.data.materials.append(red_m)
# the dropped brush (a real little 3D brush on the dirt)
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.016, depth=0.3, location=(2.62, 6.92, gz(2.62, 6.92) + 0.018), rotation=(0, math.radians(90), math.radians(25)))
bh = bpy.context.active_object; bh.name = "s2_dropbrush_handle"; bh.data.materials.append(S.flat_mat("s2_brush_wood", "#c49660", 0.6))
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.62 + 0.17 * math.cos(math.radians(25)), 6.92 + 0.17 * math.sin(math.radians(25)), gz(2.62, 6.92) + 0.025))
bb = bpy.context.active_object; bb.name = "s2_dropbrush_bristle"; bb.scale = (0.07, 0.05, 0.035); bb.rotation_euler.z = math.radians(25); bb.data.materials.append(red_m)
# paint flecks: thrown off the wet paint by the slam (f80), fall under gravity, land and stay
FLECKS = []
fr_ = random.Random(80)
for k in range(9):
    u = fr_.uniform(0.25, 2.0); v = fr_.uniform(0.5, 2.3); p0 = board_pt(80, u - BW / 2, v, BT + 0.01)
    v0 = Vector((fr_.uniform(-0.5, 0.5), fr_.uniform(-1.4, -0.6), fr_.uniform(0.3, 1.3))); r_ = fr_.uniform(0.01, 0.018)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=r_, location=p0); o = bpy.context.active_object; o.name = "s2_fleck%d" % k
    o.data.materials.append(red_m if (k % 3 == 0) else blk_m); FLECKS.append((o, p0, v0, r_))
def fleck_at(p0, v0, r_, f):
    if f < 80: return p0.copy(), False
    t = (f - 80) / FPS; p = p0 + v0 * t; p.z -= 4.905 * t * t; g = gz(p.x, p.y) + r_ * 0.4
    if p.z <= g:   # landed: solve the landing time, stay there
        tl = t
        for _ in range(30):
            tl *= 0.97; q = p0 + v0 * tl; q.z -= 4.905 * tl * tl
            if q.z > gz(q.x, q.y) + r_ * 0.4: break
        q = p0 + v0 * tl; q.z = gz(q.x, q.y) + r_ * 0.4; return q, True
    return p, False
for o, p0, v0, r_ in FLECKS:
    for f in KF:
        p, landed = fleck_at(p0, v0, r_, f); o.location = p; o.scale = (1.4, 1.4, 0.35) if landed else (1, 1, 1)
        o.hide_render = f < 80; o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f); o.keyframe_insert("hide_render", frame=f)

# ================================================================ 5. sky time-lapse (camera rays only), the cloud bank, DOF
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
        def rate(f): return 1.4   # r6: no rush, the wipe is the time change   # deg/s: the time-lapse rush eases out by f60
        _cum = {}
        def sky_angle(f):
            k_ = round(f, 3)
            if k_ not in _cum:
                n = max(1, int(abs(f - 30) * 4)); s_ = 0.0
                for i in range(n): ff = 30 + (f - 30) * (i + 0.5) / n; s_ += rate(ff) * (f - 30) / n / FPS
                _cum[k_] = s_
            return _cum[k_]
        def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0 + math.radians(sky_angle(f))
CB = None   # r6: no cloud bank
FOC_BOARD = Vector((1.45, 7.5, 1.3))
def dof_at(f):
    l_, a_, n_ = PATH.at(f)
    on = True; fst = 8.0   # r6: no push into the paint
    d = (a_ - l_).length
    return on, fst, max(0.4, d)

# ================================================================ 6. hens: v4 swaps sets.py's hens for the CC0 rigged hen (r6lib_pen)
# user 2026-12-02 on v3: the hens "are weird", their bodies aren't connected -> real asset hens with their own clips
# (Walk / Pecking / Eating / Idle), feet planted (the root advances at the walk clip's own foot speed). sets.py untouched.
OLDHEN = P6.swap_set_hens(["hen%d" % k for k in range(7)])
HENT = P6.hen_template(ROOT, log)
HEN = {}; HEN_T = {}; HEN_MPF = None
HEN_PLAN = {   # (xy, yaw deg, plan)  frames are scene frames; the render is f28-113
    4: ((-1.30, 6.20), -48.0, [(KF[0], 44, "peck", None), (44, 52, "idle", "Idle2"), (52, 88, "walk", (-0.78, 5.42)),
                              (88, 102, "eat", None), (102, KF[-1], "peck", None)]),              # wanders out of the buyer's way, toward us
    5: ((-2.60, 5.20), 150.0, [(KF[0], 60, "eat", None), (60, KF[-1], "peck", None)]),
    6: ((2.45, 7.12), 25.0, [(KF[0], 79, "peck", None), (79, 82, "idle", "Idle2"), (82, 104, "walk", (2.86, 7.36)),
                              (104, KF[-1], "peck", None)]),                                     # the slam (f80) moves her on
}
for k_, (xy0, yaw0) in OLDHEN.items():
    kk = int(k_[3:])
    xy, yaw, plan = HEN_PLAN.get(kk, ((xy0.x, xy0.y), yaw0, [(KF[0], 50 + 7 * kk, "peck", None), (50 + 7 * kk, KF[-1], "eat" if kk % 2 else "idle", None)]))
    h = P6.make_hen(HENT, "henA%d" % kk, xy, yaw, gz, height=0.46, TC=TC)
    if HEN_MPF is None: HEN_MPF = P6.hen_walk_speed(HENT, h)[0]   # once: the same clip and size for every hen
    P6.hen_drive(HENT, h, plan, KF, gz, walk_mpf=HEN_MPF, seed=kk, log=log)
    HEN[kk] = h; HEN_T[kk] = {f: Vector((pp.x, pp.y, 0)) for f, (pp, yy) in h["track"].items()}
TW = S.tumbleweed((7.5, 3.6, gz(7.5, 3.6)), 0.36, seed=5, name="s2_tumbleweed"); TW.rotation_mode = "QUATERNION"
_twr = Quaternion()
for f in KF:
    t = (f - KF[0]) / (KF[-1] - KF[0]); p = Vector((7.5, 3.6, 0)).lerp(Vector((3.4, 4.45, 0)), t); d = (Vector((3.4, 4.45, 0)) - Vector((7.5, 3.6, 0))).normalized()
    ax = Vector((0, 0, 1)).cross(d).normalized(); ang = (Vector((7.5, 3.6, 0)) - p).length / 0.36
    TW.location = Vector((p.x, p.y, gz(p.x, p.y) + 0.36 * 0.85 + 0.06 * abs(math.sin(f * 0.45)))); TW.rotation_quaternion = Quaternion(ax, ang)
    TW.keyframe_insert("location", frame=f); TW.keyframe_insert("rotation_quaternion", frame=f)
log("asset hens %s, tumbleweed keyed" % sorted(HEN_T))
# v4 (user: the birds in the sky "aren't moving at all"): the set's flying crows are one static merged mesh -> delete them
# (the perched ones on the cornices stay) and fly real ones: own body + hinged wings, 3-5 beats/s each, circling/drifting
# in the sky band above the false fronts (elevation ~25-31 deg from this camera), a bob on each downstroke, short glides
_nk = P6.remove_static_flyers("crows", -100.0)   # v4b: the PERCHED crows on the cornices went too - they read as frozen pale birds against the sky
_crow_m = bpy.data.materials.get("crow") or S.flat_mat("crow", "#24201e", 0.45)
# v4 test 1: 10 birds at crow-and-a-half size crowded the top left like geese -> 7, crow sized (0.7-1.0 m span), spread right
FLOCK = (P6.make_flock(_crow_m, 5, (1.5, 24.0), 8.0, 12.8, seed=11, name="flyerA", size=(0.22, 0.30))
         + P6.make_flock(_crow_m, 2, (2.0, 18.0), 4.0, 9.8, seed=12, name="flyerB", size=(0.22, 0.28)))
P6.fly_flock(FLOCK, KF, FPS)
log("birds: removed %d static flyer verts, %d flying birds keyed" % (_nk, len(FLOCK)))

# ================================================================ 7. the painter cows P1 / P2 (herd coats, brushes in their mouths)
COWS = []
def to_nla(arm, off):
    ad = arm.animation_data; idle = R4.cow_act("Idle") or ad.action; ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    tr = ad.nla_tracks.new(); st = tr.strips.new("idle", 1, idle); st.repeat = 40; st.frame_start = 1 - off
    strips = {}
    for nm in ("Idle_Headlow", "Walk", "Gallop"):
        ac = R4.cow_act(nm)
        if ac is None: continue
        t2 = ad.nla_tracks.new(); s2 = t2.strips.new(nm.lower(), 1, ac); s2.repeat = 60; s2.frame_start = 1 - off * 0.7
        s2.use_animated_influence = True; s2.influence = 0.0; strips["Low" if nm == "Idle_Headlow" else nm] = s2
    return strips
def mkcow(name, seed, xy, heading, off):
    arm = TC.make_cow(seed=seed, at=gz3(xy), yaw=math.radians(heading), action="Idle", frame=1, skinny=1.0, tongue=0.0, lick=False, scale=TC.COW_SCALE)
    strips = to_nla(arm, off); ctl = R4.head_ctl(arm, seed); top = R4.top_of(arm)
    nod = R4.head_nod(arm, seed)
    c = dict(name=name, arm=arm, seed=seed, top=top, ctl=ctl, nod=nod, strips=strips, heading0=heading, rz0=top.rotation_euler.z, keys=[])
    # the MUZZLE (front of the lower jaw) in the Head bone's rest frame, from the body's Head-weighted rest verts (rigid on Head)
    body = next(o for o in bpy.data.objects if o.type == "MESH" and not o.name.endswith("_ink") and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))
    gi = body.vertex_groups.get("Head"); hb = arm.data.bones["Head"]; Mh = arm.matrix_world @ hb.matrix_local
    Fw = (arm.matrix_world.to_3x3() @ (hb.tail_local - hb.head_local)); Fw.z = 0; Fw.normalize()
    pts = []
    for v in body.data.vertices:
        w = next((g.weight for g in v.groups if g.group == gi.index), 0.0) if gi else 0.0
        if w > 0.6: pts.append(body.matrix_world @ v.co)
    if pts:
        mf = max(pts, key=lambda q: q.dot(Fw)); ml = min(pts, key=lambda q: q.z)
        mz = Vector((mf.x, mf.y, ml.z)) - Fw * 0.03 + Vector((0, 0, 0.03))
        c["muz_l"] = Mh.inverted() @ mz
    log("%s muzzle %s (%d head verts)" % (name, tuple(round(v_, 2) for v_ in (c["muz_l"] if pts else (0, 0, 0))), len(pts)))
    COWS.append(c); return c
def head_w(c):
    pb = c["arm"].pose.bones["Head"]
    if c.get("muz_l") is not None: return c["arm"].matrix_world @ pb.matrix @ c["muz_l"]
    return c["arm"].matrix_world @ pb.tail
def head_fwd(c):
    pb = c["arm"].pose.bones["Head"]; return (c["arm"].matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
def set_pose(c, root_xy, hd, p, yaw=0.0, roll=0.0, pump=1.0, low=0.0, n=0.0):
    c["nod"].location.x = n
    if c["strips"].get("Low"):   # the grazing head-low pose blended in (painting / under the lip)
        c["strips"]["Low"].influence = low
        c["strips"]["Low"].keyframe_insert("influence", frame=sc.frame_current)   # v2: the animated influence's fcurve overrode the
        # value set here, so the solver never saw the head-low pose (painting solves missed by 0.5 m); key_cow re-keys every frame
    c["top"].rotation_euler.z = c["rz0"] + math.radians(hd - c["heading0"])
    c["top"].location = gz3(root_xy); c["ctl"].location = (p, roll, yaw); c["ctl"].scale.x = pump
def solve(c, f, hd, target, yaw=0.0, roll=0.0, pump=1.0, pitches=None, lows=(0.0,), nods=(0.0,), fix_xy=None):
    """the root (xy) + neck pitch (+ head-low blend, head nod) that put the MUZZLE on target at frame f, facing hd"""
    sc.frame_set(f); best = None
    for low in lows:
        for n in nods:
            for p in (pitches if pitches is not None else np.linspace(-0.95, 0.75, 35)):
                xy = Vector((target.x, target.y))
                if fix_xy is not None: xy = Vector(fix_xy)   # v2: feet planted (the heave lifts the neck, it doesn't slide the cow back)
                for _ in range(0 if fix_xy is not None else 3):
                    set_pose(c, xy, hd, p, yaw, roll, pump, low, n); bpy.context.view_layer.update(); h = head_w(c)
                    xy = xy + Vector((target.x - h.x, target.y - h.y))
                set_pose(c, xy, hd, p, yaw, roll, pump, low, n); bpy.context.view_layer.update(); h = head_w(c)
                err = (h - target).length + 0.002 * abs(n) + 0.002 * low     # prefer the plain pose on ties
                if best is None or err < best[0]: best = (err, float(p), xy.copy(), low, n)
    return dict(f=f, hd=hd, p=best[1], xy=best[2], yaw=yaw, roll=roll, pump=pump, low=best[3], n=best[4], err=round(best[0], 3), tgt=target.copy())
def edge_back(f, x, out=0.1, down=0.1):   # just behind/below the board's top edge (where a pushing muzzle sits), at frame f
    M = board_M(f); top = M @ Vector((x - HINGE.x, BH, 0.0)); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); nb = -(M.to_3x3() @ Vector((0, 0, 1))).normalized()
    return top + up * out + nb * down
P1 = mkcow("P1", 60, (1.45, 10.9), -95.0, 7.0)
P2 = mkcow("P2", 61, (2.38, 10.9), -90.0, 21.0)
# ---- key poses (solved): painting (BY dabs / the E of THE), the lip, the push, the toss, the scurry, the stacked peek
PK = {}
def kp(c, f, hd, tgt, **kw): s_ = solve(c, f, hd, Vector(tgt), **kw); PK.setdefault(c["name"], []).append(s_); return s_
# P1: dabs over "BY" (x 1.23-1.66, lying y 9.51-9.76) f38-56; P2: the E of THE (x 2.30-2.47) - spine f44-49, bars f49-58
LW = dict(lows=(0.0, 1.0), nods=(0.0, -0.3), pitches=np.linspace(-0.95, 0.45, 15))
kp(P1, 36, -72.0, (1.40, 9.70, 0.30), **LW); kp(P1, 47, -70.0, (1.46, 9.64, 0.30), **LW); kp(P1, 58, -69.0, (1.53, 9.66, 0.31), **LW)
kp(P2, 36, -90.0, (2.34, 9.80, 0.34), **LW); kp(P2, 44, -90.0, (2.31, 9.78, 0.30), **LW); kp(P2, 49, -90.0, (2.31, 9.53, 0.30), **LW); kp(P2, 58, -88.0, (2.47, 9.55, 0.30), **LW)
# f62-68 back up to the top edge, heads down (anticipation); f70-72 noses under the lip
kp(P1, 64, -38.0, (1.48, 10.12, 0.40), lows=(0.0,), nods=(0.0, -0.3), pitches=np.linspace(-0.7, 0.2, 10)); kp(P2, 64, -88.0, (2.36, 10.10, 0.32), **LW)
kp(P1, 70, -35.0, tuple(edge_back(70, 1.47, 0.10, -0.06)), **LW); kp(P2, 70, -88.0, tuple(edge_back(70, 2.36, 0.10, -0.06)), **LW)
HI = dict(lows=(0.0,), nods=(0.0,), pitches=np.linspace(0.25, 0.75, 11))   # (unused) ; v2: for the push P1 stands side-on (heading ~-35), its back along the shop2/shop3 porches, not into them
kp(P1, 72, -35.0, tuple(edge_back(72, 1.47, 0.20, 0.06)), **LW); kp(P2, 72, -88.0, tuple(edge_back(72, 2.36, 0.05, 0.03)), **LW)
_r72 = PK["P1"][-1]["xy"]; kp(P1, 74, -37.0, tuple(edge_back(74, 1.47, 0.13, 0.17)), fix_xy=(_r72.x - 0.03, _r72.y + 0.04), **LW); _r72b = PK["P2"][-1]["xy"]; kp(P2, 74, -89.0, tuple(edge_back(74, 2.36, 0.04, 0.02)), fix_xy=(_r72b.x, _r72b.y + 0.04), **LW)
# f75-77 the head toss (the board leaves their reach); then the scurry round behind it to the right edge
kp(P1, 77, -55.0, (1.60, 9.75, 1.75)); kp(P2, 77, -95.0, (2.45, 9.50, 1.85))
kp(P2, 80, -112.0, (2.62, 9.30, 1.05)); kp(P1, 80, -95.0, (1.35, 8.10, 1.10))   # v2: P2 (already on the right) peeks, P1 hides - their paths no longer cross
# the stacked peek round the right edge: P1 low, P2 above it (neck raised, pumped), f83-88; then they ease back behind
PEEK_X = float(arg("--peekx", "2.78"))
kp(P2, 84, -118.0, (PEEK_X, 7.70, 1.05)); kp(P1, 83, -90.0, (1.25, 7.88, 1.12))   # v2: P2 waits hidden behind the board (the stacked peek put its body in P1 and the horses)
kp(P2, 88, -118.0, (PEEK_X - 0.02, 7.69, 1.08)); kp(P1, 88, -91.0, (1.27, 7.90, 1.18))
kp(P2, 92, -112.0, (PEEK_X + 0.30, 8.02, 1.10)); kp(P1, 92, -90.0, (1.23, 7.92, 1.10))
for nm in ("P1", "P2"):
    for s_ in PK[nm]: log("solve %s f%d hd %.0f pitch %.2f low %.1f nod %.2f root (%.2f, %.2f) miss %.3f" % (nm, s_["f"], s_["hd"], s_["p"], s_["low"], s_["n"], s_["xy"].x, s_["xy"].y, s_["err"]))
def key_cow(c, keys, extra):
    """root/heading/pitch from the solved poses (Bezier between), extra(f) -> dict of offsets per frame (dabs, toss, blink...)"""
    ks = sorted(keys, key=lambda s_: s_["f"]); fs = [s_["f"] for s_ in ks]
    def at(f):
        if f <= fs[0]: return ks[0], ks[0], 0.0
        if f >= fs[-1]: return ks[-1], ks[-1], 0.0
        i = max(j for j in range(len(fs) - 1) if fs[j] <= f); u = (f - fs[i]) / (fs[i + 1] - fs[i]); return ks[i], ks[i + 1], smoother(u)
    track = {}
    for f in KF:
        A, B, u = at(f); xy = A["xy"].lerp(B["xy"], u); hd = lerp(A["hd"], B["hd"], u); p = lerp(A["p"], B["p"], u)
        yaw = lerp(A["yaw"], B["yaw"], u); roll = lerp(A["roll"], B["roll"], u); pump = lerp(A["pump"], B["pump"], u); low = lerp(A["low"], B["low"], u); nn = lerp(A["n"], B["n"], u)
        e = extra(f); p += e.get("p", 0.0); yaw += e.get("yaw", 0.0); roll += e.get("roll", 0.0); pump *= e.get("pump", 1.0)
        set_pose(c, xy, hd, p, yaw, roll, pump, low, nn); c["nod"].keyframe_insert("location", index=0, frame=f)
        if c["strips"].get("Low"): c["strips"]["Low"].keyframe_insert("influence", frame=f)
        c["top"].keyframe_insert("location", frame=f); c["top"].keyframe_insert("rotation_euler", index=2, frame=f)
        c["ctl"].keyframe_insert("location", frame=f); c["ctl"].keyframe_insert("scale", index=0, frame=f)
        track[f] = (xy.copy(), hd)
    # locomotion: Walk while the root moves at walking speed, Gallop for the scurry (influence keyed, eased)
    for f in KF:
        sp = (track[min(f + 1, KF[-1])][0] - track[max(f - 1, KF[0])][0]).length * FPS / 2.0
        wk = max(0.0, min(1.0, (sp - 0.15) / 0.5)) * (1.0 - max(0.0, min(1.0, (sp - 2.0) / 1.0)))
        gl = max(0.0, min(1.0, (sp - 2.0) / 1.0))
        for nm, v in (("Walk", wk), ("Gallop", gl)):
            st = c["strips"].get(nm)
            if st: st.influence = v; st.keyframe_insert("influence", frame=f)
    c["track"] = track
def dabs(f0, n, per, amp):
    def fn(f):
        for k in range(n):
            fa = f0 + per * k
            if fa - 1 <= f <= fa + 1: return -amp * (1.0 - abs(f - fa) / 1.5)
        return 0.0
    return fn
_d1 = dabs(38, 7, 3, 0.045)
def ex1(f):
    e = dict(p=_d1(f) if f <= 57 else 0.0, roll=0.03 * math.sin(f / 7.0))
    if 62 <= f <= 68: e["p"] = -0.06 * math.sin(math.pi * (f - 62) / 6.0)                      # the anticipation crouch
    if 75 <= f <= 78: e["p"] = 0.18 * math.sin(math.pi * (f - 75) / 3.0)                        # head TOSS
    if 84 <= f <= 90: e["roll"] = 0.08 * math.sin((f - 84) * 0.9); e["yaw"] = 0.04 * math.sin((f - 84) * 0.7)   # googly wobble
    if f > 92: e["p"] = 0.03 * math.sin(f / 9.0); e["roll"] = 0.04 * math.sin(f / 11.0)          # alive off screen
    return e
def ex2(f):
    e = dict(roll=0.03 * math.sin(f / 8.0 + 1))
    if 36 <= f <= 44: e["p"] = -0.02 * math.sin(f * 0.9)
    if 58 <= f <= 60: e["p"] = -0.05 * (1 - abs(f - 59))                                         # the final dab, f58
    if 62 <= f <= 68: e["p"] = -0.06 * math.sin(math.pi * (f - 62) / 6.0)
    if 75 <= f <= 78: e["p"] = 0.16 * math.sin(math.pi * (f - 75.5) / 3.0)
    if 83 <= f <= 90: e["roll"] = -0.08 * math.sin((f - 83) * 0.8); e["yaw"] = -0.04 * math.sin((f - 83) * 0.6)
    if f > 92: e["p"] = 0.03 * math.sin(f / 8.0 + 2); e["roll"] = 0.04 * math.sin(f / 10.0 + 1)
    return e
key_cow(P1, PK["P1"], ex1); key_cow(P2, PK["P2"], ex2)
for c in COWS:   # ear flicks / blink are in the cow rig's idle; tails swish with the idle strip
    for o in bpy.data.objects:
        if o.name.startswith("cow%d_" % c["seed"]) and ("tongue" in o.name or o.name.endswith("_mouth")): o.hide_render = True
log("painter cows keyed")
# v3: no lens-crossing cows (user: "doesn't look very good") - hard cuts at f28 and after f113
# brush cards at the mouths (camera-parallel), black for P1? no: P1 paints red letters, P2 too - red brushes; the black one lies by the bucket? (both red)
BR = {c["name"]: L2.PropCard("s2_brush_" + c["name"], os.path.join(TEX, "brush_red.png"), 0.46, key, pivot=(0.33, 0.5)) for c in COWS}

# ================================================================ 8. the people (rig/toonrig.py): the buyer + the town
TOONS = []
def toon(name, role, h, root, seed):
    t_ = TR.Toon(name, role, h, key, cam, seed=seed, root=root); TOONS.append(t_); return t_
def stand_feet(t_, xy, z, half=0.13, side=Vector((1, 0, 0))):
    P_ = Vector((xy[0], xy[1], z))
    t_.plant["L"] = (lambda f, P_=P_: P_ - side * half + Vector((0, 0, 0.0)))
    t_.plant["R"] = (lambda f, P_=P_: P_ + side * half)
    t_.key(F0 - 6, pL=1.0, pR=1.0)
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

# ---- THE BUYER: path (DIRECTION s3, x shifted +0.28 so his strut fits the f72-80 slow-down without a jump)
XS = -0.26     # v3: the strut path shifted left (his hat covered "PAY" f86-98)
BSPD = 0.026   # r6 strut speed, m/frame (v1 test 0.03 had him half out of frame f40-50)
def bpos_xy(f):
    if f <= 72: return Vector((XS - 0.032 - BSPD * (72 - f), 6.6))
    if f <= 80:   # Hermite: carries the strut speed in and slows to a stop at (0.24, 6.85)
        P0 = Vector((XS - 0.032, 6.6)); P1_ = Vector((XS + 0.24, 6.85)); v0 = Vector((BSPD * 8, 0)); u = (f - 72) / 8.0
        return P0 * (2 * u ** 3 - 3 * u ** 2 + 1) + v0 * (u ** 3 - 2 * u ** 2 + u) + P1_ * (-2 * u ** 3 + 3 * u ** 2)
    T0_ = Vector((XS + 0.24, 6.85)); PK_ = Vector((0.12, 7.05)); BK_ = Vector((-0.05, 6.80))   # v3: poke from the sign's left edge
    if f <= 84: return T0_ + Vector((-0.08, -0.02)) * math.sin(math.pi * (f - 80) / 4.0)   # the startle hop back
    if f <= 89: return T0_.lerp(PK_, smoother((f - 84) / 5.0))
    if f <= 95: return PK_.copy()
    if f <= 103: return PK_.lerp(BK_, smoother((f - 95) / 8.0))
    return BK_.lerp(Vector((-0.20, 6.62)), smoother((f - 103) / 11.0))
def buyer_root(f):
    f = max(KF[0], min(KF[-1] + 1, f)); fi = int(math.floor(f)); u = f - fi
    p = bpos_xy(fi).lerp(bpos_xy(fi + 1), u); return Vector((p.x, p.y, gz(p.x, p.y)))
BUY = toon("buyer", "buyer", 1.95, buyer_root, 7)
# v2 (ACTING_PLAN_V1 s2, 2026-12-01): a big bouncy strut, a step every 6 frames
STP = {"L": [], "R": []}
def foot(f, s): p = bpos_xy(f); return gz3((p.x + 0.0, p.y + (0.07 if s == "L" else -0.07)))
side = "L"
for fl in range(18, 72, 6):   # land at fl; swing 5 frames; the foot lands half a stride ahead of the hips
    STP[side].append((fl - 5, fl, foot(fl + 3, side), 0.11)); side = "R" if side == "L" else "L"
STP[side].append((70, 76, foot(78, side), 0.07)); side = "R" if side == "L" else "L"
STP[side].append((74, 79, foot(80, side), 0.05))
for s in ("L", "R"):   # the startle hop: both feet up, down 8 cm back
    STP[s].append((80, 83, foot(80, s) + Vector((-0.08, -0.02, 0)), 0.07))
STP["R"].append((84, 87, foot(86.5, "R"), 0.08)); STP["L"].append((86, 89, foot(89, "L"), 0.08))
STP["L"].append((95, 98, foot(97, "L"), 0.07)); STP["R"].append((97, 100, foot(100, "R"), 0.07)); STP["L"].append((100, 103, foot(103, "L"), 0.07))
STP["R"].append((104, 109, foot(108, "R"), 0.05)); STP["L"].append((109, 114, foot(114, "L"), 0.05))
BUY.plant["L"] = walker(STP["L"], foot(12, "L")); BUY.plant["R"] = walker(STP["R"], foot(16, "R"))
K = BUY.key
SMUG = dict(eo=0.55, ew=0.0, arc=0.15, mo_open=0.04, mo_smile=0.7, mo_wide=1.05, mo_teeth=0.4, mo_asym=0.4, brow=-0.08, brow_lift=0.06)
K(F0 - 6, pL=1, pR=1, dir=1, turn=0.75, fL=1, fR=0, eL=1, eR=1, lean=-9, squash=1.04, tilt=-6, look=0.3, **SMUG)
for fl in range(18, 72, 6):   # chin up, chest out: up mid-stride, squashed on each landing
    K(fl, hop=0.0, squash=0.96); K(fl + 3, hop=0.13, squash=1.08)
for f in range(18, 44, 6):    # the cane hand (L, front) swings with the stride; the free hand (R, back) swings opposite
    K(f, aLx=0.95, aLy=2.55); K(f + 3, aLx=0.7, aLy=2.75); K(f, aRx=0.2, aRy=2.4); K(f + 3, aRx=0.45, aRy=2.5)
# "rich" (aerial, f44-48): flips the cane up - it spins once in the air - and catches it without looking
K(42, aLx=0.95, aLy=2.6); K(44, aLx=0.85, aLy=3.7); K(46, aLx=0.95, aLy=4.0); K(48, aLx=0.9, aLy=3.4); K(50, aLx=0.95, aLy=2.6)
K(44, look=0.1, eo=0.6, arc=0.3, mo_smile=0.95, mo_teeth=0.7, brow_lift=0.12, tilt=-10); K(48, look=0.3, **SMUG)
# "city" f48-56: the gold pocket watch out of the waistcoat with a flourish, a glance, snapped away
K(48, aRx=0.3, aRy=2.5); K(50, aRx=0.55, aRy=3.05); K(52, aRx=1.0, aRy=3.95, fR=1); K(55, aRx=0.95, aRy=3.85); K(57, aRx=0.5, aRy=3.0); K(59, aRx=0.3, aRy=2.5, fR=0)
K(52, look=0.9, eo=0.5, arc=0.25, brow=-0.12, mo_smile=0.65, mo_teeth=0.2, tilt=-12); K(55, look=0.6, eo=0.45, tilt=-9)
# "buyer" f54-60: tips his top hat (cane hand) to the passing dandy, a big charming grin... ignored
K(54, aLx=0.95, aLy=2.7); K(56, aLx=0.35, aLy=4.7, fL=1); K(57, hat_lift=0.0, hat_tilt=0.0); K(58, hat_lift=0.18, hat_tilt=-15); K(59, hat_lift=0.17, hat_tilt=-13)
K(56, look=-0.8, eo=0.65, arc=0.3, mo_smile=1.0, mo_teeth=1.0, mo_wide=1.2, brow_lift=0.18)
K(60, hat_lift=0.0, hat_tilt=0.0, aLx=0.9, aLy=2.7); K(61, look=-0.6, eo=0.6, arc=0.0, brow=0.12, mo_smile=0.25, mo_teeth=0.0, mo_open=0.12, mo_asym=0.6)   # snubbed: "hmph"
# "was paying" f60-70: the fat wad out of his coat - and he FANS HIMSELF with it, eyes half shut in bliss
K(60, aRx=0.3, aRy=2.5); K(62, aRx=0.75, aRy=3.4, fR=1)
for i, f in enumerate(range(63, 70)): K(f, aRx=0.55 if i % 2 else 1.05, aRy=4.25 if i % 2 else 4.45)
K(64, look=0.2, eo=0.3, arc=0.6, mo_smile=1.0, mo_teeth=0.9, mo_wide=1.15, mo_open=0.06, brow=-0.1, brow_lift=0.05, tilt=-10, mo_asym=0.3)
# "for these" f70-79: slows, looks right at the rising board, brows up, "oh?", the wad forgotten
K(70, aRx=0.9, aRy=3.0); K(73, look=0.9, eo=0.85, ew=0.4, arc=0.0, brow=0.14, brow_lift=0.12, mo_open=0.28, mo_wide=0.55, mo_smile=0.05, mo_teeth=0.0, mo_asym=0.0, tilt=2)
K(74, aRx=0.6, aRy=2.45, aLx=0.8, aLy=2.6, lean=-2); K(79, look=1.0, brow_lift=0.2, mo_open=0.34, lean=2)
# "cows" f80 THE TAKE: hop back, hat 15 cm up, eyes huge + mouth O for 3 frames, a delighted grin by f84
K(79, hop=0.0, squash=1.0, hat_lift=0.0)
K(80, hop=0.2, squash=1.12, hat_lift=0.47, hat_tilt=8, eo=1.0, ew=1.0, arc=0.0, mo_open=0.9, mo_wide=0.5, mo_smile=-0.1, brow=0.3, brow_lift=0.35, lean=-12,
  aLx=0.5, aLy=4.0, aRx=1.0, aRy=4.1, fR=0)
K(82, hop=0.12, hat_lift=0.42, eo=1.0, ew=1.0, mo_open=0.85)
K(83, hop=-0.04, squash=0.92, hat_lift=0.1, hat_tilt=-4, eo=0.7, ew=0.3, arc=0.6, mo_open=0.35, mo_smile=1.0, mo_wide=1.25, mo_teeth=1.0, brow=0.1, brow_lift=0.12)
K(84, hop=0.0, squash=1.02, hat_lift=0.0, hat_tilt=0.0, lean=12)
K(85, aRx=0.9, aRy=3.9, fR=0, aLx=0.9, aLy=2.9, lean=16, look=1.0, eo=0.75, arc=0.4, mo_smile=1.0, mo_open=0.2)
# "by the" f89-93 THE POKE: the cane tip into the painted fat cow's belly
K(88, aLx=1.0, aLy=3.0); K(90, aLx=1.25, aLy=3.2, lean=12, eo=0.9, ew=0.5, mo_open=0.3, mo_wide=0.7, mo_smile=0.5); K(92, aLx=1.25, aLy=3.2); K(93, aLx=0.95, aLy=3.4, lean=10)
K(93, look=0.4, eo=0.6, arc=0.7, mo_open=0.45, mo_smile=1.0, mo_teeth=1.0, hdy=0.03); K(94, hdy=-0.03, mo_open=0.2)
# "pound" f95-105: one eyebrow up, the GREEDY grin (a brief peak f97-101), rubbing his hands, wad and all; then a pleased simmer
K(95, turn=0.75, lean=4, hdy=0.0)
K(97, eo=0.5, ew=0.0, arc=0.65, brow=-0.25, brow_lift=0.3, mo_open=0.12, mo_smile=1.0, mo_wide=1.35, mo_teeth=1.0, mo_asym=0.85, look=0.7, tilt=-6)
K(102, mo_asym=0.85, mo_wide=1.35); K(105, eo=0.55, arc=0.45, brow=-0.1, brow_lift=0.12, mo_wide=1.15, mo_asym=0.45, mo_teeth=0.7)
for i, f in enumerate(range(96, 118, 2)):
    K(f, aLx=0.75 if i % 2 else 0.9, aLy=3.3 if i % 2 else 3.4, aRx=1.05 if i % 2 else 0.9, aRy=3.4 if i % 2 else 3.3, fL=1, fR=1, hop=0.02 if (i % 4 == 0 and f < 106) else 0.0)
log("buyer keyed")

# ---- the town (every extra motivated and moving)
def const_root(xy, z):
    P_ = Vector((xy[0], xy[1], z)); return (lambda f, P_=P_: P_)
# SHOPKEEPER (x9, cap) sweeping the shop2 porch: the broom stops dead as the buyer passes, he gawps, BOWS far too low,
# nearly pitches off the porch (arms windmilling), saves himself, and sweeps on with one eye on the buyer
SK_XY = (-2.6, 12.45); SKz, SKon = floor_at(*SK_XY)
SK = toon("shopkeep", "x9", 1.8, const_root(SK_XY, SKz), 9); stand_feet(SK, SK_XY, SKz)
k = SK.key; k(F0 - 6, dir=1, turn=0.15, eo=0.6, mo_smile=0.2, look=0.4, fL=1, fR=1)
def sweep(t_, f0, f1, per=12):
    for i, f in enumerate(range(f0, f1 + 1, per // 2)):
        L_ = i % 2 == 0; t_.key(f, aLx=-0.2 if L_ else 0.35, aLy=3.1, aRx=0.05 if L_ else 0.6, aRy=2.5, lean=6 if L_ else 2, tilt=-3 if L_ else 2)
sweep(SK, F0 - 6, 42)
k(45, aLx=0.1, aLy=3.1, aRx=0.3, aRy=2.5, lean=4, tilt=0, eo=1.0, ew=0.8, look=0.9, mo_open=0.45, mo_wide=0.6, brow=0.25, brow_lift=0.2)   # FREEZE: broom dead
k(49, eo=0.9, ew=0.5, mo_open=0.3, hop=0.0); k(50, turn=0.15)
k(52, turn=0.75, dir=1, lean=6, mo_smile=0.8, mo_teeth=0.8, mo_open=0.1, eo=0.7, ew=0.0, arc=0.4, brow=-0.05)   # turns to him, oily smile
k(55, lean=58, hdy=-0.05, hat_lift=0.05, eo=0.0, arc=0.6)                     # the bow - far too low
k(57, lean=66, dx=0.18)
k(59, lean=74, dx=0.42, hop=0.05, eo=1.0, ew=1.0, arc=0.0, mo_open=0.85, mo_wide=0.6, mo_smile=-0.2, brow=0.3, brow_lift=0.3)   # tipping off the step
for i, f in enumerate(range(58, 65)): k(f, aLx=-1.3 if i % 2 else 0.9, aLy=5.2 if i % 2 else 4.6, aRx=1.6 if i % 2 else 0.2, aRy=4.4 if i % 2 else 5.3, fL=0, fR=0)   # windmilling
k(62, lean=40, dx=0.3, hop=0.0); k(64, lean=-8, dx=0.08); k(66, lean=4, dx=0.0, eo=0.8, ew=0.3, mo_open=0.2, mo_smile=0.3, brow=0.1)
k(67, turn=0.15, aLx=-0.2, aLy=3.1, aRx=0.05, aRy=2.5)
sweep(SK, 69, F1 + 4, 12); k(69, look=0.8, eo=0.65)
k(80, hop=0.06, eo=1.0, ew=0.6, mo_open=0.4); k(83, hop=0.0, eo=0.7, mo_open=0.15, mo_smile=0.6)
# THE OLD MAN ON THE BENCH (x8, bowler, beard) by the shop3 wall, side-on facing the street (left): reads; lowers the paper
# slowly to stare at the buyer's money; SLAMS it back up; flinches at the board's slam
NM_XY = (3.3, 13.86); NMz, NMon = floor_at(*NM_XY)
SEAT_H = 0.44
def bench_box(name, x0, x1, y0, y1, z0, z1):
    o = bpy.data.objects.new(name, box_mesh(name, x0, x1, y0, y1, z0, z1)); o.data.materials.append(WOOD); o.data.materials.append(WOOD); sc.collection.objects.link(o); STATIC_NEW.append(o); return o
BX0, BX1, BY0, BY1 = NM_XY[0] - 0.55, NM_XY[0] + 0.75, NM_XY[1] + 0.03, NM_XY[1] + 0.39   # the seat starts just behind his card
bench_box("s2_bench_seat", BX0, BX1, BY0, BY1, NMz + SEAT_H - 0.05, NMz + SEAT_H)
for xx in (BX0 + 0.07, BX1 - 0.07):
    for yy in (BY0 + 0.05, BY1 - 0.05): bench_box("s2_bench_leg", xx - 0.03, xx + 0.03, yy - 0.03, yy + 0.03, NMz - 0.01, NMz + SEAT_H - 0.05)
bench_box("s2_bench_back", BX0, BX1, BY1 - 0.04, BY1, NMz + SEAT_H + 0.08, NMz + SEAT_H + 0.48)
NM = toon("paperman", "x8", 1.82, const_root(NM_XY, NMz), 8)
NM_HOP = SEAT_H / NM.u - (NM.hips.y - 0.32)
NM.plant["L"] = (lambda f, P_=Vector((NM_XY[0] - 0.40, NM_XY[1], NMz)): P_); NM.plant["R"] = (lambda f, P_=Vector((NM_XY[0] - 0.50, NM_XY[1], NMz)): P_)
k = NM.key; k(F0 - 6, pL=1, pR=1, dir=-1, turn=0.75, hop=NM_HOP, kL=1, kR=1, aLx=0.95, aLy=3.75, aRx=1.15, aRy=3.8, fL=1, fR=1, eo=0.5, look=-0.4, mo_smile=0.0, tilt=4, lean=4)
for i, f in enumerate(range(F0 - 6, 60, 8)): k(f, tilt=4 + (2 if i % 2 else -1), look=-0.5 if i % 2 else -0.2, lean=4 if i % 2 else 6)   # reading, eyes along the lines
k(60, aLy=3.75, aRy=3.8, eo=0.5); k(68, aLy=3.05, aRy=3.1, eo=1.0, ew=0.7, look=-1.0, brow=0.25, brow_lift=0.25, mo_open=0.2, tilt=-4)   # the paper sinks... eyes on the cash
k(72, eo=1.0, ew=0.9, mo_open=0.35, mo_wide=0.7); k(76, aLy=3.05, aRy=3.1, eo=0.9, ew=0.6, hop=NM_HOP)
k(78, aLy=3.85, aRy=3.9, hop=NM_HOP + 0.05, squash=0.94, eo=0.5, ew=0.0, mo_open=0.0, brow=-0.2, brow_lift=0.0); k(79, hop=NM_HOP, squash=1.0)   # SLAM back up
k(80, hop=NM_HOP + 0.06, tilt=-6); k(82, hop=NM_HOP, tilt=2)
for i, f in enumerate(range(86, F1 + 6, 8)): k(f, tilt=3 + (2 if i % 2 else -2), look=-0.5 if i % 2 else -0.3)
# THE KID (x13, small, no hat) by the trough copies the buyer's strut behind him - chest puffed, nose up - until his PA
# (x11) marches over and hauls him back by the collar, legs still kicking
KID_P = [(36, (-2.95, 9.95)), (46, (-2.95, 9.92)), (68, (-1.55, 9.25)), (70, (-1.58, 9.27)), (82, (-2.55, 9.72)), (F1 + 6, (-2.62, 9.75))]
PA_P = [(36, (-3.35, 10.15)), (53, (-3.35, 10.15)), (69, (-1.98, 9.47)), (70, (-2.0, 9.48)), (82, (-2.97, 9.93)), (F1 + 6, (-3.02, 9.96))]
def path_xy(P, f):
    if f <= P[0][0]: return Vector(P[0][1])
    for (fa, pa), (fb, pb) in zip(P, P[1:]):
        if f <= fb: u = (f - fa) / (fb - fa); return Vector(pa).lerp(Vector(pb), u * u * (3 - 2 * u))
    return Vector(P[-1][1])
def kid_root(f): p = path_xy(KID_P, f); return gz3(p)
def pa_root(f): p = path_xy(PA_P, f); return gz3(p)
KID = toon("kid", "x13", 1.12, kid_root, 13); PA = toon("pa", "x11", 1.86, pa_root, 11)
def steps_on(t_, rootf, f0, f1, per, half, lift, side_v=Vector((0, 1, 0))):
    S_ = {"L": [], "R": []}; s_ = "L"
    for fl in range(f0, f1 + 1, per):
        p = rootf(min(fl + per // 2, f1 + per)); S_[s_].append((fl - per + 1, fl, p + side_v * (half if s_ == "L" else -half), lift)); s_ = "R" if s_ == "L" else "L"
    t_.plant["L"] = walker(S_["L"], rootf(f0 - per) + side_v * half); t_.plant["R"] = walker(S_["R"], rootf(f0 - per) - side_v * half)
steps_on(KID, kid_root, 52, 70, 6, 0.06, 0.09)      # strutting steps in time with the buyer's
k = KID.key; k(F0 - 6, pL=1, pR=1, dir=1, turn=0.3, eo=0.9, ew=0.5, mo_open=0.3, mo_smile=0.6, look=0.8, fL=1, fR=1)
k(40, aRx=1.6, aRy=4.2, fR=1, eR=1, hop=0.03); k(43, hop=0.0, aRx=0.4, aRy=2.4)   # points at the buyer
k(46, turn=0.75, dir=1, lean=-10, tilt=-12, eo=0.45, arc=0.4, mo_smile=0.9, mo_wide=1.15, mo_teeth=0.6, look=0.6, brow_lift=0.1)   # puffs up: chest out, nose up
for fl in range(52, 70, 6): k(fl, hop=0.0, squash=0.95); k(fl + 3, hop=0.12, squash=1.1)
for i, f in enumerate(range(48, 70, 3)): k(f, aLx=0.9 if i % 2 else 0.3, aLy=2.7 if i % 2 else 2.4, aRx=0.2 if i % 2 else 0.95, aRy=2.4 if i % 2 else 2.75)
k(69, hop=0.0); k(70, hop=0.14, lean=12, eo=1.0, ew=0.9, arc=0.0, mo_open=0.7, mo_wide=0.7, mo_smile=-0.3, brow=0.3)   # COLLARED: lifted, eyes pop
k(71, pL=0, pR=0)
for i, f in enumerate(range(72, 84, 2)): k(f, lLx=0.6 if i % 2 else -0.3, lLy=0.5 if i % 2 else 0.15, lRx=-0.2 if i % 2 else 0.7, lRy=0.1 if i % 2 else 0.55, aLx=1.4 if i % 2 else 1.1, aLy=3.6 if i % 2 else 3.2, aRx=1.5, aRy=3.4 if i % 2 else 3.8, hop=0.12)   # legs kicking, reaching after the buyer
k(76, mo_open=0.5, mo_smile=-0.5, brow=0.2, eo=0.8, ew=0.2, look=0.9)
k(84, pL=1, pR=1, hop=0.0, lean=0, turn=0.3, lLx=0.0, lLy=0.0, lRx=0.0, lRy=0.0, aLx=-0.3, aLy=2.4, aRx=0.4, aRy=2.4, mo_open=0.1, mo_smile=-0.6, brow=-0.2, eo=0.6, look=0.6)   # set down, sulking
k(85, hop=0.0)
for i, f in enumerate(range(88, F1 + 6, 6)): k(f, tilt=-3 if i % 2 else 2, mo_open=0.15 if i % 2 else 0.02)
steps_on(PA, pa_root, 56, 69, 4, 0.08, 0.08)          # marches over
k = PA.key; k(F0 - 6, pL=1, pR=1, dir=-1, turn=0.35, eo=0.5, mo_smile=0.1, look=0.5, aLx=-0.6, aLy=2.6, aRx=0.5, aRy=2.4)
for i, f in enumerate(range(F0 - 6, 52, 8)): k(f, tilt=3 if i % 2 else -2, look=0.6 if i % 2 else 0.3)
k(52, look=0.8, brow=-0.3, eo=0.7, mo_smile=-0.4, mo_open=0.15); k(54, dir=1, turn=0.75, lean=8)   # sees him, sets off
for i, f in enumerate(range(56, 70, 2)): k(f, mo_open=0.4 if i % 2 else 0.1, aLx=0.3 if i % 2 else 0.9, aLy=2.4, aRx=0.9 if i % 2 else 0.3, aRy=2.5)
k(68, aRx=1.3, aRy=3.9, fR=1, gR=0.0); k(70, gR=1.0, lean=-6)   # grabs the collar
PA.grab["R"] = lambda f: KID.o_body.matrix_world.translation + Vector((0, 0, 0.28))
for i, f in enumerate(range(70, 84, 4)): k(f, mo_open=0.5 if i % 2 else 0.15, brow=-0.35)
k(83, gR=1.0); k(86, gR=0.0, aRx=0.5, aRy=2.4, fR=0, lean=0, turn=0.35, dir=-1, mo_open=0.1)
PA_S = {"L": [], "R": []}
for i, (fa, fb) in enumerate(((71, 74), (74, 77), (77, 80), (80, 83))):   # backs away, hauling him
    p = pa_root(fb); PA_S["L" if i % 2 else "R"].append((fa, fb, p + Vector((0, 0.08 if i % 2 else -0.08, 0)), 0.06))
_plL, _plR = PA.plant["L"], PA.plant["R"]
PA.plant["L"] = (lambda f, w=walker(PA_S["L"], _plL(70)): _plL(f) if f < 71 else w(f)); PA.plant["R"] = (lambda f, w=walker(PA_S["R"], _plR(70)): _plR(f) if f < 71 else w(f))
k(80, hop=0.06, eo=1.0, ew=0.9, mo_open=0.55); k(84, hop=0.0, mo_open=0.2, mo_smile=0.0)
for i, f in enumerate(range(88, F1 + 6, 9)): k(f, tilt=4 if i % 2 else -3, mo_open=0.3 if i % 2 else 0.05)   # telling him off
# THE DANDY WITH THE PARASOL (x12, frock coat) strolls west across the street; the buyer tips his hat - nose up, ignored
LYy = 7.55
def lady_xy(f): return Vector((-0.35 - 0.06 * (f - 36), LYy))
def lady_root(f): p = lady_xy(f); return gz3(p)
LYz, LYon = gz(-1.0, LYy), "ground"
LADY = toon("lady", "x12", 1.74, lady_root, 12)
LS = {"L": [], "R": []}; s_ = "L"
for fl in range(KF[0] + 6, KF[-1] + 6, 9):
    p = lady_xy(fl + 4); LS[s_].append((fl - 6, fl, gz3((p.x, p.y + (0.06 if s_ == "L" else -0.06))), 0.06)); s_ = "R" if s_ == "L" else "L"
LADY.plant["L"] = walker(LS["L"], lady_root(KF[0]) + Vector((0.1, 0.06, 0))); LADY.plant["R"] = walker(LS["R"], lady_root(KF[0]) + Vector((-0.1, -0.06, 0)))
k = LADY.key; k(F0 - 6, pL=1, pR=1, dir=-1, turn=0.75, aRx=0.45, aRy=3.5, fR=1, aLx=-0.5, aLy=2.4, eo=0.55, arc=0.3, mo_smile=0.4, look=-0.4, tilt=3)
for i, f in enumerate(range(KF[0], KF[-1] + 4, 9)): k(f, hop=0.04 if i % 2 else 0.0, tilt=3 + (2 if i % 2 else -1))
k(52, look=0.5, eo=0.6); k(55, look=-1.0, eo=0.0, arc=0.7, tilt=-14, hdy=0.04, brow_lift=0.25, mo_open=0.1, mo_smile=-0.35, mo_asym=0.5)   # nose in the air
k(58, tilt=-15, hdy=0.05); k(63, tilt=2, hdy=0.0, eo=0.5, arc=0.3, mo_smile=0.3, mo_asym=0.0, look=-0.4, brow_lift=0.0)
k(80, look=0.6, eo=1.0, ew=0.7, mo_open=0.35, hop=0.0); k(86, look=-0.3, eo=0.6, mo_open=0.05)
# two men chatting in the street by shop2, a loafer at the well
def chatter(t_, f0, f1, per, ph, talk_first=True):
    for i, f in enumerate(range(f0, f1, per)):
        talk = (i + ph) % 4 < 2
        t_.key(f, mo_open=(0.55 if (i % 2 == 0) else 0.2) if talk else 0.05, tilt=(4 if i % 2 else -3), aRx=0.9 if talk and i % 2 else 0.55, aRy=3.4 if talk and i % 2 else 2.5, fR=1)
C1_XY, C2_XY = (-5.9, 11.55), (-5.15, 11.6)
C1z, _ = floor_at(*C1_XY); C2z, _ = floor_at(*C2_XY)
CH1 = toon("chat1", "x7", 1.83, const_root(C1_XY, C1z), 17); stand_feet(CH1, C1_XY, C1z)
CH2 = toon("chat2", "x10", 1.78, const_root(C2_XY, C2z), 19); stand_feet(CH2, C2_XY, C2z)
CH1.key(F0 - 6, dir=1, turn=0.5, eo=0.6, mo_smile=0.4); CH2.key(F0 - 6, dir=-1, turn=0.5, eo=0.6, mo_smile=0.3)
chatter(CH1, F0 - 6, 78, 7, 0); chatter(CH2, F0 - 6, 78, 8, 2)
for t_, s in ((CH1, 1), (CH2, -1)):
    t_.key(80, hop=0.05, eo=1.0, ew=0.8, mo_open=0.5, look=0.9 * s); t_.key(84, hop=0.0, mo_open=0.15)
    chatter(t_, 86, F1 + 6, 8, 1)
WL_XY = (-5.75, 7.45); WLz, _ = floor_at(*WL_XY)
WL = toon("loafer", "x17", 1.8, const_root(WL_XY, WLz), 21); stand_feet(WL, WL_XY, WLz)
WL.key(F0 - 6, dir=1, turn=0.3, eo=0.4, arc=0.3, mo_smile=0.3, aLx=-0.5, aLy=2.3, aRx=0.4, aRy=3.9, fR=1)   # a stalk of hay in his teeth
for i, f in enumerate(range(F0 - 6, F1 + 6, 6)): WL.key(f, mo_open=0.12 if i % 2 else 0.02, tilt=2 if i % 2 else -1, look=0.5 if (i // 4) % 2 else 0.1)
WL.key(80, eo=0.9, ew=0.5, look=0.8); WL.key(86, eo=0.5, ew=0.0)
WALKERS = {"buyer": buyer_root, "kid": kid_root, "pa": pa_root, "lady": lady_root}
log("floors:", dict(shop=(round(SKz, 2), SKon), paper=(round(NMz, 2), NMon), lady=(round(LYz, 2), LYon)), "bench hop %.2f" % NM_HOP)

# ---- held-prop cards
CANE = L2.PropCard("s2_cane", os.path.join(TEX, "cane.png"), 0.0855, key, pivot=(0.5, 0.963), alts=(("wet", os.path.join(TEX, "cane_wet.png")),))
WAD = L2.PropCard("s2_wad", os.path.join(TEX, "wad.png"), 0.17, key, pivot=(0.5, 0.5), alts=(("fan", os.path.join(TEX, "wad_fan.png")),))
BROOM = L2.PropCard("s2_broom", os.path.join(TEX, "broom.png"), 0.31, key, pivot=(0.5, 0.62))
PAPER = L2.PropCard("s2_paper", os.path.join(TEX, "newspaper.png"), 0.5, key, pivot=(0.5, 0.5))
PARASOL = L2.PropCard("s2_parasol", os.path.join(TEX, "parasol.png"), 0.95, key, pivot=(0.5, 0.03))
WATCH = L2.PropCard("s2_watch", os.path.join(TEX, "watch.png"), 0.085, key, pivot=(0.5, 0.97))
CARDS = [CANE, WAD, BROOM, PAPER, PARASOL, WATCH] + list(BR.values())
POKE = Vector((0.85, 7.48, 1.15))   # v3: the painted cow's rump (he pokes from the sign's left edge)
def cam_axes():
    q = cam.matrix_world.to_quaternion(); return q, q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), q @ Vector((0, 0, 1))
def screen_angle_to(p_from, p_to):   # the card rotation (deg) that points a card's local -Y from p_from toward p_to on screen
    q, X, Y, Z = cam_axes(); C = cam.matrix_world.translation
    def proj(P_):   # onto the plane through p_from facing the camera
        r = P_ - C; t = Z.dot(p_from - C) / Z.dot(r); return C + r * t
    d = proj(p_to) - p_from; dx, dy = d.dot(X), d.dot(Y)
    return math.degrees(math.atan2(dx, -dy)), math.hypot(dx, dy)
CANE_LEN = 0.95 * (0.963 - 0.01)
def place_props(f, sub=0.0):
    hL = BUY.hands["L"].location.copy(); hR = BUY.hands["R"].location.copy()
    q, X, Y, Z = cam_axes(); CANE.look("wet" if f >= 91 else "")
    mid_off = 0.95 * (0.963 - 0.5)
    def swing(ff): step = ((ff - 30) % 12) / 12.0; return 32.0 + 10.0 * math.sin(2 * math.pi * step)   # swings, tip taps every 2nd step
    if 44 <= f < 48:   # v2 the FLIP: off the hand, one spin high in the air (world up), back into the same grip
        t = (f - 44) / 4.0; a0 = lerp(swing(44), swing(48), t); ang = a0 + 360.0 * smoother(t)
        centre = hL + (q @ Quaternion((0, 0, 1), math.radians(a0))) @ Vector((0, -mid_off, 0)) + Vector((0, 0, 0.62 * 4 * t * (1 - t)))
        CANE.place(cam, centre + (q @ Quaternion((0, 0, 1), math.radians(ang))) @ Vector((0, mid_off, 0)), ang, toward=0.02)
    elif 88 <= f <= 94:
        ang, dist = screen_angle_to(hL, POKE); w_ = smoother((f - 88) / 2.0) * (1.0 - smoother((f - 92.5) / 1.5))
        base_ang = 40.0; ang = lerp(base_ang, ang, w_); sy = lerp(1.0, max(0.7, min(1.25, dist / CANE_LEN)), w_)
        CANE.place(cam, hL, ang, sy=sy, toward=0.02)
    elif f >= 95:      # rubbing his hands: the cane hangs from the left hand, swinging a little
        ang = lerp(40.0, 12.0 + 5.0 * math.sin(f * 0.7), smoother((f - 95) / 4.0)); CANE.place(cam, hL, ang, toward=0.02)
    else:
        CANE.place(cam, hL, swing(f) if f >= 18 else 32.0, toward=0.02)
    # the wad (right hand) from f61: fanned in front of his face f63-69, then held
    if f < 61: WAD.o.hide_render = True
    else:
        WAD.o.hide_render = False; WAD.look("fan" if 63 <= f <= 69 else "")
        ang = (22.0 if f % 2 else -22.0) if 63 <= f <= 69 else -10.0 + 6 * math.sin(f * 0.6)
        WAD.place(cam, hR + Y * 0.03, ang, toward=0.06)
    # the pocket watch on its chain (right hand) f51-56, swinging down to rest
    if 51 <= f <= 56:
        WATCH.o.hide_render = False; WATCH.place(cam, hR + Y * 0.02, 18.0 * math.sin((f - 51) * 1.3) * math.exp(-(f - 51) / 5.0), toward=0.07)
    else: WATCH.o.hide_render = True
    # the broom in the shopkeeper's hands (pivot on the handle between them); one-handed while he windmills
    hA, hB = SK.hands["L"].location.copy(), SK.hands["R"].location.copy()
    if 57 <= f <= 65: BROOM.place(cam, hB, -25.0 + 30.0 * math.sin((f - 57) * 1.1), toward=0.03)
    else:
        top_, bot_ = (hA, hB) if hA.z >= hB.z else (hB, hA)
        ang, _ = screen_angle_to(top_, bot_); BROOM.place(cam, top_.lerp(bot_, 0.5), max(-35.0, min(35.0, ang)), toward=0.03)
    PAPER.place(cam, NM.hands["L"].location.lerp(NM.hands["R"].location, 0.5) + Y * 0.12, 0.0, toward=0.05)
    tw = 7.0 * math.sin(f * 0.55); PARASOL.place(cam, LADY.hands["R"].location, -12.0 + tw, sx=1.0 + 0.06 * math.sin(f * 1.1), toward=0.0)
    for c in COWS:   # the brush across the mouth, bristles out to the cow's front (on screen)
        hdw = head_w(c); fw = head_fwd(c); ang, _ = screen_angle_to(hdw, hdw + fw * 0.3 + Vector((0, 0, -0.08)))
        BR[c["name"]].place(cam, hdw + Vector((0, 0, -0.01)), ang - 90.0, toward=0.04)

# ================================================================ 9. solve rigs, faces, checks
for t_ in TOONS: t_.solve(KF)
CAMROWS = L2.cam_rows(PATH.at, F0, F1)
pk_ = max(CAMROWS, key=lambda r: r["rot_fws"]); still = [r["f"] for r in CAMROWS if r["rot_fws"] < 1e-3 and r["trans_ms"] < 1e-3]
CHK["camera"] = dict(peak_rot_fws=pk_["rot_fws"], peak_f=pk_["f"], top_el_max=max(r["top_el"] for r in CAMROWS), still_frames=still,
                     min_z=min(r["z"] for r in CAMROWS))
log("CHK camera (town f36-114): peak rotation %.2f fw/s at f%d, top of frame max %.1f deg, still frames %s" % (pk_["rot_fws"], pk_["f"], CHK["camera"]["top_el_max"], still))
# gaps, every frame: board (swept) + struts vs both cows; board vs the buyer; cow vs cow; hens vs his feet; camera vs props/buyer
from bpy_extras.object_utils import world_to_camera_view
HEN_PROPS = [("bucket", BUCKET_XY, 0.2), ("brush", (2.62, 6.92), 0.06), ("brush_tip", (2.62 + 0.15 * math.cos(math.radians(25)), 6.92 + 0.15 * math.sin(math.radians(25))), 0.05),
             ("brush_end", (2.62 - 0.15 * math.cos(math.radians(25)), 6.92 - 0.15 * math.sin(math.radians(25))), 0.03),
             ("leg0", (0.55, 7.4), 0.08), ("leg1", (2.35, 7.4), 0.08)]
HEN_FEET_PREV = {}; HEN_SLIDE = []; BIRD_IN = {}; HEN_IN = {}
gaps = dict(hen_hen=(9.0, 0, ""), hen_cow=(9.0, 0, ""), hen_prop=(9.0, 0, ""), hen_foot_under=(9.0, 0, 0), board_cow=(9.0, 0, ""), strut_cow=(9.0, 0, ""), cow_cow=(9.0, 0), board_buyer=(9.0, 0), hen_feet=(9.0, 0, 0), cam_buyer=(9.0, 0), cam_static=(9.0, 0, ""), cow_static=(9.0, 0, ""), people=(9.0, 0, ""))
def _on_cam(o):
    while o is not None:
        if o == cam: return True
        o = o.parent
    return False
def inside(bv, p):
    """ray parity along 3 skewed directions; inside only if 2 of 3 say odd (open shells / inner faces fool the normal test)"""
    odd = 0
    for d in (Vector((0.31, 0.17, 1.0)), Vector((-0.6, 0.45, 0.2)), Vector((0.2, -0.8, -0.3))):
        d = d.normalized(); o_ = p.copy(); k = 0
        for _ in range(40):
            h = bv.ray_cast(o_, d, 50.0)
            if h[0] is None: break
            k += 1; o_ = h[0] + d * 1e-4
        odd += k % 2
    return odd >= 2
_stat = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_get() and not o.hide_render and not _on_cam(o) and not o.name.startswith(("s2_fleck", "cow", "Cow", "s2_board", "s2_batten", "s2_strut", "yard_detail", "ground", "hills", "motes"))]
_near = []
cp = [PATH.at(f)[0] for f in TF]
for o in _stat:
    bb = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; lo_ = Vector([min(p[k] for p in bb) for k in range(3)]); hi_ = Vector([max(p[k] for p in bb) for k in range(3)])
    if any(all(lo_[k] - 1.5 < c_[k] < hi_[k] + 1.5 for k in range(3)) for c_ in cp): _near.append(o)
BV_NEAR = {o.name: R4.bvh_world([o]) for o in _near}
COWSTAT = [o for o in _stat if o.name.startswith(("street_lamp", "s2_chock", "s2_leg", "hitch", "horse", "shop", "barrel", "wooden"))
           or (lambda bb: any((Vector((p.x, p.y)) - Vector((2.6, 9.4))).length < 3.2 for p in bb))([o.matrix_world @ Vector(b_) for b_ in o.bound_box])]
BV_CS = {o.name: R4.bvh_world([o]) for o in COWSTAT}; BV_CS = {k_: v for k_, v in BV_CS.items() if v is not None}
CLIPS = {}
for f in range(F0, F1 + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    pts = {c["name"]: R4.cow_points(c["arm"], c["seed"], 5) for c in COWS}
    if f >= 60:
        for nm, P_ in pts.items():
            g = board_gap(f, P_)
            if g < 0: CLIPS.setdefault(nm + ">board", []).append((f, round(g, 3)))
            if g < gaps["board_cow"][0]:
                _Mi = board_M(f).inverted(); _w = min(P_, key=lambda p: box_sd(_Mi @ p, BOARD_LO, BOARD_HI))
                gaps["board_cow"] = (g, f, nm, tuple(round(v, 2) for v in _w), tuple(round(v, 2) for v in (_Mi @ _w)))
            g = strut_gap(f, P_)
            if g < gaps["strut_cow"][0]: gaps["strut_cow"] = (g, f, nm)
    for nm, P_ in pts.items():
        for p in P_[::3]:
            for onm, bv in BV_CS.items():
                d = R4.signed_near(bv, p, 0.5)
                if d is not None and d < 0 and not inside(bv, p): d = -d
                if d is not None and d < gaps["cow_static"][0]: gaps["cow_static"] = (d, f, nm + ">" + onm, tuple(round(v, 2) for v in p))
                if d is not None and d < 0: CLIPS.setdefault(nm + ">" + onm, []).append((f, round(d, 3)))
    b2 = R4.bvh_world([o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == P2["arm"] for m in o.modifiers) and not o.name.endswith("_ink")])
    if b2:
        for p in pts["P1"]:
            d = R4.signed_near(b2, p, 0.6)
            if d is not None and d < 0 and not inside(b2, p): d = -d
            if d is not None and d < gaps["cow_cow"][0]: gaps["cow_cow"] = (d, f)
    br = buyer_root(f); feet = [BUY.plant["L"](f), BUY.plant["R"](f)]
    g = board_gap(f, [br + Vector((0, 0, z)) for z in (0.1, 0.6, 1.2, 1.7)] + feet)
    if g < gaps["board_buyer"][0]: gaps["board_buyer"] = (g, f)
    feet_all = feet + [t_.plant[s_](f) for t_ in (KID, PA, LADY) for s_ in ("L", "R")]
    for kk, tr_ in HEN_T.items():
        hp = tr_.get(f)
        if hp is None: continue
        d = min((Vector((p.x, p.y, 0)) - hp).length for p in feet_all) - 0.12
        if d < gaps["hen_feet"][0]: gaps["hen_feet"] = (d, f, kk)
    # v4 asset hens: hen/hen, hen/cow, hen/props (radius 0.17 m on the ground), feet planted, in-frame birds
    hk = sorted(HEN_T)
    for i_ in range(len(hk)):
        for j_ in range(i_ + 1, len(hk)):
            d = (HEN_T[hk[i_]][f] - HEN_T[hk[j_]][f]).length - 0.34
            if d < gaps["hen_hen"][0]: gaps["hen_hen"] = (d, f, "%d/%d" % (hk[i_], hk[j_]))
        hp = HEN_T[hk[i_]][f]
        for nm, P_ in pts.items():
            low = [p for p in P_ if p.z < gz(p.x, p.y) + 0.75]
            if low:
                d = min((Vector((p.x, p.y, 0)) - hp).length for p in low) - 0.17
                if d < gaps["hen_cow"][0]: gaps["hen_cow"] = (d, f, "%d/%s" % (hk[i_], nm))
        for nm, q, rr in HEN_PROPS:
            d = (Vector((q[0], q[1], 0)) - hp).length - rr - 0.17
            if d < gaps["hen_prop"][0]: gaps["hen_prop"] = (d, f, "%d/%s" % (hk[i_], nm))
        ft = P6.hen_feet(HEN[hk[i_]]); pv = HEN_FEET_PREV.get(hk[i_])
        if pv is not None:
            for a_, b_ in zip(pv, ft):
                if max(a_.z - gz(a_.x, a_.y), b_.z - gz(b_.x, b_.y)) < 0.02:
                    HEN_SLIDE.append((round((Vector((b_.x - a_.x, b_.y - a_.y))).length, 4), f, hk[i_]))
        HEN_FEET_PREV[hk[i_]] = ft
        gz_ = min(p.z - gz(p.x, p.y) for p in ft)
        if gz_ < gaps["hen_foot_under"][0]: gaps["hen_foot_under"] = (gz_, f, hk[i_])
    for b_ in FLOCK:
        v_ = world_to_camera_view(sc, cam, b_["root"].matrix_world.translation)
        BIRD_IN.setdefault(f, 0)
        if 0 < v_.x < 1 and 0 < v_.y < 1 and v_.z > 0: BIRD_IN[f] += 1
    for kk in hk:
        v_ = world_to_camera_view(sc, cam, HEN[kk]["root"].matrix_world.translation + Vector((0, 0, 0.2)))
        if 0 < v_.x < 1 and 0 < v_.y < 1: HEN_IN.setdefault(kk, []).append(f)
    # v2: people never walk into each other (root-to-root on the ground; the pa holds the kid's collar f70-83 at arm's length)
    rts = [(t_.name, Vector(t_.root_fn(f))) for t_ in TOONS]
    for i_ in range(len(rts)):
        for j_ in range(i_ + 1, len(rts)):
            (na, pa_), (nb, pb_) = rts[i_], rts[j_]; d = (Vector((pa_.x, pa_.y)) - Vector((pb_.x, pb_.y))).length
            if {na, nb} == {"kid", "pa"} and 66 <= f <= 86: d += 0.25
            if d < gaps["people"][0]: gaps["people"] = (d, f, na + "/" + nb)
    c_ = PATH.at(f)[0]; d = (Vector((c_.x, c_.y, 0)) - Vector((br.x, br.y, 0))).length
    if d < gaps["cam_buyer"][0]: gaps["cam_buyer"] = (d, f)
    for nm, bv in BV_NEAR.items():
        if bv is None: continue
        h = bv.find_nearest(c_, 2.0)
        if h[0] is not None and h[3] < gaps["cam_static"][0]: gaps["cam_static"] = (h[3], f, nm)
    gb = board_gap(f, [c_])
    if gb < gaps["cam_static"][0]: gaps["cam_static"] = (gb, f, "s2_board")
CHK["gaps"] = {k_: tuple(round(x, 3) if isinstance(x, float) else x for x in v) for k_, v in gaps.items()}
HEN_SLIDE.sort()
CHK["hen_feet_slide_m_per_f"] = dict(n=len(HEN_SLIDE), median=HEN_SLIDE[len(HEN_SLIDE) // 2] if HEN_SLIDE else None, p95=HEN_SLIDE[int(len(HEN_SLIDE) * 0.95)] if HEN_SLIDE else None, max=HEN_SLIDE[-1] if HEN_SLIDE else None)
CHK["birds_in_frame"] = dict(min=min(BIRD_IN.values()), max=max(BIRD_IN.values()), per_f={k_: BIRD_IN[k_] for k_ in sorted(BIRD_IN)[::6]})
CHK["hens_in_frame"] = {k_: (len(v), v[0], v[-1]) for k_, v in HEN_IN.items()}
CHK["hen_slide_max_by_hen"] = {k_: max([x for x in HEN_SLIDE if x[2] == k_] or [(0, 0, k_)]) for k_ in HEN_T}
log("CHK hen slide max by hen", CHK["hen_slide_max_by_hen"])
log("CHK hens: slide", CHK["hen_feet_slide_m_per_f"], "in frame", CHK["hens_in_frame"], "| birds in frame", CHK["birds_in_frame"]["min"], "-", CHK["birds_in_frame"]["max"])
log("CHK gaps (min, frame, who):", CHK["gaps"])
log("CHK all clips:", {k_: (len(v), min(v, key=lambda t: t[1]), v[0][0], v[-1][0]) for k_, v in CLIPS.items()})
if "--simonly" in a:
    json.dump(CHK, open(os.path.join(HERE, "dbg", "s2_town_checks_sim.json"), "w"), indent=1, default=str); log("SIMONLY done"); sys.exit(0)
FACEPNG = TR.paint_faces(TOONS, KF)
log("rigs + faces")

# ================================================================ 10. render
os.makedirs(OUT, exist_ok=True)
card_max = (0.0, 0, "")
_LOCK = P6.gpu_lock(HERE, log); _LOCK.__enter__()
try:
    for f in FRAMES:
        sc.frame_set(f)
        l_, a_, n_ = PATH.at(f); cam.data.lens = n_
        on, fst, fd = dof_at(f); cam.data.dof.use_dof = on; cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = fd
        NOW.outputs[0].default_value = (f - 36.0) / 80.0
        def pose_all(f_, sub):
            if SKYROT: SKYROT(f_ + sub)
            for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
            bpy.context.view_layer.update(); place_props(f_, sub)
        pose_all(f, 0.0); bpy.context.view_layer.update()
        for t_ in TOONS:
            for o in [t_.o_body, t_.o_head, t_.o_face, t_.o_hat, t_.o_tails]:
                if o is None: continue
                ang_ = L2.card_angle_deg(o, cam)
                if ang_ > card_max[0]: card_max = (ang_, f, o.name)
        for cd in CARDS:
            ang_ = L2.card_angle_deg(cd.o, cam)
            if ang_ > card_max[0]: card_max = (ang_, f, cd.o.name)
        TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % (f - OUTOFF)), f, pose_all, (0.0,), SPP, None)   # v4: f28 -> f0001
        log("frame %d" % f)
    if "--hencloseup" in a:   # v4: a close-up still of an asset hen in the set (for review), after the shot frames
        hk_, fh = int(arg("--henk", "4")), int(arg("--henf", "76"))
        sc.frame_set(fh); pose_all(fh, 0.0); bpy.context.view_layer.update()
        hr = HEN[hk_]["root"].matrix_world.translation; yw = HEN[hk_]["root"].matrix_world.to_euler().z
        side = Vector((-math.sin(yw), math.cos(yw), 0.0)); fw_ = Vector((math.cos(yw), math.sin(yw), 0.0))
        cam.animation_data_clear(); cam.data.animation_data_clear() if cam.data.animation_data else None
        cam.location = hr + side * -1.05 + fw_ * 0.55 + Vector((0, 0, 0.42)); tgt = hr + Vector((0, 0, 0.24))
        cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
        cam.data.lens = 50.0; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt - cam.location).length; cam.data.dof.aperture_fstop = 4.0
        sc.render.filepath = os.path.join(OUT, "hen_closeup_k%d_f%d.png" % (hk_, fh)); bpy.ops.render.render(write_still=True)
        log("hen close-up", sc.render.filepath)
finally:
    _LOCK.__exit__(None, None, None)
CHK["card_parallel_max_deg"] = (round(card_max[0], 4), card_max[1], card_max[2])
log("CHK card-parallel: max %.4f deg (f%d %s)" % card_max)
json.dump(CHK, open(os.path.join(OUT, "r6_town_checks.json"), "w"), indent=1, default=str)
log("DONE")
