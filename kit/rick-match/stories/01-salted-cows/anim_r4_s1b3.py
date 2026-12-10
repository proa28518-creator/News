"""01 salted cows - section 1b v3 (user 2026-12-01, after v2): "You should have a shot of the cows licking the salt, and then from
there pan over to the cowhand getting knocked down. The cow is on his right. He's facing the cow. He gets knocked on his butt, and
his hat falls off the other direction. So he should fall to the left while the cow is licking him... his arms should be normal or
behind him, holding him up. His legs should be in front of him... why does he need to be next to the wheelbarrow?"
Night pen, voice 9.00-13.45 s (107 f): "All night they bellowed and licked everything... even the cowhands."
  f1-40   two cows lick the 1a salt pile (tongues out only on contact, the approved 1a lick), a third (c4) stands off it, west
  f40-80  c4 walks west; the camera trucks with it (one continuous move, eye level) to the cowhand dozing on his feet in the
          open pen (no barrow near him), side-on, facing the cow
  f80-92  c4 lifts its head and licks his face twice - he smiles in his sleep; the second lick shoves him (f92)
  f92-100 he is knocked back onto his butt, falling to the LEFT (away from the cow); his hat flies off to the left
  f100-107 he sits: legs out in front of him toward the cow, arms behind him propping him up; the hat lands beside him, left
blender -b --factory-startup -P anim_r4_s1b3.py -- --out DIR [--samples 8] [--pct 30] [--frames a-b,c]"""
import bpy, os, sys, math, random, time, re, json
from mathutils import Vector, Quaternion, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import toonrig as TR
import r4lib as R4

FPS = 24
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
SHOT = "C"
CFG = dict(t0=9.00, t1=13.45, time="night", herd_mode="bellow", tlapse=False)
NF = int(round((CFG["t1"] - CFG["t0"]) * FPS))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "dbg", "s1b3_out")))
SPP = int(arg("--samples", "8")); PCT = int(arg("--pct", "30"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
def vf(t): return int(round((t - CFG["t0"]) * FPS)) + 1
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
t0 = time.time(); T0S = t0

bpy.ops.wm.read_factory_settings(use_empty=True)
C_OPT = dict(time="night", campfire_on=False, barrow="anim", wagon_load=0.0, cart=(1.6, 3.6), cart_rot=-20.0, herd_n=24,
             herd_mode="bellow", lantern_at=(0.0, -3.72, 95.0))   # the same set (and cache) as 1b v1/v2
CACHE = R4.set_cache_path(HERE, "ranch_%s_set" % SHOT, SHOT, CFG, ("s1b_v2", sorted(C_OPT.items())))
CACHED = os.path.exists(CACHE) and "--nocache" not in a
if CACHED: bpy.ops.wm.open_mainfile(filepath=CACHE); print("set cache hit", os.path.basename(CACHE), flush=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.use_persistent_data = True; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
cam = bpy.data.objects.get("cam") if CACHED else None
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.03; cam.data.clip_end = 3000; cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
cam.location = Vector((-0.3, -1.45, 1.5)); cam.rotation_quaternion = (Vector((0.45, 1.9, 0.45)) - cam.location).to_track_quat("-Z", "Y"); cam.data.lens = 30
opt = dict(C_OPT, cam=cam)
if CACHED: W = dict(gz=S.corral_gz, key=bpy.data.objects.get(sc.get("r4_key", "")))
else: W = S.SETS["corral"](**opt); S.one_shadow_check(); R4.save_set_cache(CACHE, W["key"])
gz = W["gz"]; key = W["key"] or S.empty("fire_key", (0, -20, 20))
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
print("set built %.1fs" % (time.time() - t0), flush=True)

# ================================================================ relight + props (unchanged from 1b v2: moon key, navy sky, the 1a barrow, the licked pile)
def log(*x): print("[s1b %.0fs]" % (time.time() - T0S), *x, flush=True)
def dvec(az, el):
    return Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
CHK = dict(notes=[])
R4.KZMAX = float(arg("--kzmax", "1.5"))   # v2 note 2: a tongue never stretches past 1.5x

# ================================================================ 1. relight: ONE moon key at az 72 / el 15 (s4)
MOON_AZ, MOON_EL = 72.0, 15.0
MOON_E = float(arg("--moon", "4.2")); FILL_K = float(arg("--fill", "0.8"))   # v2: fill 0.42 -> 0.8 (note 8: lift the ground, no second hard light)
DM = dvec(MOON_AZ, MOON_EL)
moon = bpy.data.objects["moon"]; moon.rotation_mode = "QUATERNION"; moon.rotation_quaternion = (-DM).to_track_quat("-Z", "Y")
moon["dir_from"] = tuple(DM); moon.data.energy = MOON_E; moon.data.angle = math.radians(0.5); moon.data.color = S.lin("#b8ccff")[:3]; moon.data.use_shadow = True
md = bpy.data.objects.get("moon_disc")
if md: md.location = Vector((0, 10, 1.5)) + DM * 650.0; md.rotation_euler = (0, 0, math.radians(MOON_AZ) + math.pi)
fill = bpy.data.objects.get("sky_fill")   # the broad night fill becomes the bounce from the side AWAY from the moon (az 252)
if fill:
    fill.rotation_mode = "QUATERNION"; fill.rotation_quaternion = (-dvec(MOON_AZ + 180.0, 22.0)).to_track_quat("-Z", "Y")
    fill.data.energy = MOON_E * FILL_K; fill.data.color = S.lin("#8a9ad8")[:3]; fill.data.angle = math.radians(60.0)
if key is not None and key.name.startswith("fire_key"): key.location = Vector((0, 0, 1)) + DM * 60.0   # the cards' light direction
sc.view_settings.exposure = sc.view_settings.exposure + float(arg("--expo", "0.15"))   # test 2: f1 mean 74 vs full_v1 C 90
# v2 note 8: the SKY the camera sees becomes a deep navy gradient (no white sunlit cumulus); the HDRI still lights the scene
WN = bpy.context.scene.world.node_tree; SKY_LOG = []
bg_cam = WN.nodes.get("Background.001")
if bg_cam is not None:
    tc_ = WN.nodes.new("ShaderNodeTexCoord"); sp_ = WN.nodes.new("ShaderNodeSeparateXYZ"); WN.links.new(tc_.outputs["Generated"], sp_.inputs[0])
    mr_ = WN.nodes.new("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = -0.05; mr_.inputs["From Max"].default_value = 0.6
    WN.links.new(sp_.outputs["Z"], mr_.inputs["Value"])
    cr_ = WN.nodes.new("ShaderNodeValToRGB"); E_ = cr_.color_ramp.elements
    E_[0].position = 0.0; E_[0].color = tuple(S.lin(arg("--skylo", "#4a64b0"))[:3]) + (1.0,)
    E_[1].position = 1.0; E_[1].color = tuple(S.lin(arg("--skyhi", "#14246a"))[:3]) + (1.0,)
    WN.links.new(mr_.outputs["Result"], cr_.inputs["Fac"])
    for l_ in list(bg_cam.inputs["Color"].links): WN.links.remove(l_)
    WN.links.new(cr_.outputs["Color"], bg_cam.inputs["Color"]); bg_cam.inputs["Strength"].default_value = float(arg("--skyk", "1.0"))
    SKY_LOG.append("navy camera sky")
bg_amb = WN.nodes.get("Background")
if bg_amb is not None:
    bg_amb.inputs["Strength"].default_value = bg_amb.inputs["Strength"].default_value * float(arg("--amb", "1.6")); SKY_LOG.append("ambient x%s" % arg("--amb", "1.6"))
# v2 note 3: the lantern on a VISIBLE post top-left at f79-107: the post grows 0.5 m (scaled about its foot), arm + lantern + lights rise with it
LRAISE = float(arg("--lraise", "0.5")); LMOVED = []
def _near_lamp(o):   # world bounding-box centre within 1.5 m of the lamp post (meshes are built in world space, origins at 0)
    W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box] if o.type == "MESH" else [o.matrix_world.translation]
    m_ = sum(W_, Vector()) / len(W_); return (Vector((m_.x, m_.y)) - Vector(C_OPT["lantern_at"][:2])).length < 1.5
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.parent is not None: continue
    nm = o.name.lower()
    if nm.startswith("lamp_post_post"):
        W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; zb = min(w.z for w in W_); zt = max(w.z for w in W_); k_ = (zt - zb + LRAISE) / max(0.1, zt - zb)
        o.matrix_world = Matrix.Translation((0, 0, zb)) @ Matrix.Diagonal((1, 1, k_, 1)) @ Matrix.Translation((0, 0, -zb)) @ o.matrix_world; LMOVED.append(o.name)
    elif nm.startswith(("lamp_post_arm", "lamp_post_glow")) or (nm.startswith("lantern") and _near_lamp(o)):
        o.location.z += LRAISE; LMOVED.append(o.name)
LANT_GLOW = bpy.data.objects.get("lamp_post_glow"); LANT_IN = bpy.data.objects.get("lantern_light")
LG_E = float(arg("--lglow", "150"))
if LANT_GLOW: LANT_GLOW.data.energy = LG_E; LANT_GLOW.data.shadow_soft_size = 0.2; LANT_GLOW.data.color = S.lin("#ffae5c")[:3]
if LANT_IN: LANT_IN.data.energy = 25.0; LANT_IN.data.use_shadow = False
for o in bpy.data.objects:   # the glass + flame read LIT: emission x3
    if o.type == "MESH" and o.name.lower().startswith("lantern") and _near_lamp(o):
        for m in o.data.materials:
            b_ = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
            if b_ is not None and b_.inputs["Emission Strength"].default_value > 0 and not m.get("s1b_lit"):
                b_.inputs["Emission Strength"].default_value *= 3.0; m["s1b_lit"] = 1
def lantern_at(f):   # <= 3.7 % flicker, all components under 2 Hz (no blink filler)
    t = (f - 1) / FPS
    return LG_E * (1.0 + 0.025 * math.sin(2 * math.pi * 1.3 * t + 0.4) + 0.012 * math.sin(2 * math.pi * 0.55 * t + 1.9))
CHK["light_ok"] = S.one_shadow_check()
log("relit: moon az %.0f el %.0f E %.2f, fill %.2f, lantern %s; sky %s; lamp raised %s" % (MOON_AZ, MOON_EL, MOON_E, MOON_E * FILL_K, bool(LANT_GLOW), SKY_LOG, LMOVED))

# ================================================================ 2. props
# the farmer's 1a barrow, exactly as 1a leaves it (anim_r4_s1a.py: pitch 0, roll 96, wheel turned 5.6 m, load gone)
B_ROOT = bpy.data.objects["barrow"]
bpy.data.objects["barrow_pitch"].rotation_euler.y = 0.0
bpy.data.objects["barrow_pivot"].rotation_euler.x = math.radians(96.0)
bpy.data.objects["barrow_wheel"].rotation_euler.y = 5.6 / (0.24 * B_ROOT.scale.x)
if bpy.data.objects.get("barrow_load"): bpy.data.objects["barrow_load"].hide_render = True
PC = Vector((0.98, 1.95, 0.0)); PC.z = gz(PC.x, PC.y)
# the 1a pile, licked down overnight: R 0.9 / H 0.4, glossy wet crust with tongue grooves
PILE = S.salt_pile((0, 0, -0.05), 0.9, 0.4, seed=4, name="salt_pile_night"); PILE.location = (PC.x, PC.y, PC.z - 0.03)
def glossy_salt(o, nm):
    m = o.data.materials[0].copy(); m.name = nm; b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.55; b.inputs["Coat Roughness"].default_value = 0.08
    o.data.materials[0] = m
def groove(o, n=13, depth=0.014, seed=0):   # tongue grooves: shallow channels running up the slopes, slightly curved
    rr = random.Random(seed)
    ph = [rr.uniform(0, 6.28) for _ in range(3)]
    for v in o.data.vertices:
        x, y, z = v.co
        if z < -0.03: continue
        ang = math.atan2(y, x) + 0.25 * math.sin(math.hypot(x, y) * 3.0 + ph[0])
        g = max(0.0, math.cos(ang * n + ph[1])) ** 10 + 0.5 * max(0.0, math.cos(ang * (n + 4) + ph[2])) ** 14
        v.co.z = z - depth * g * min(1.0, (z + 0.05) / 0.12)
    o.data.update()
groove(PILE, seed=3); glossy_salt(PILE, "salt_licked")
SPARE = S.wheelbarrow(Vector((-1.1, 9.5, gz(-1.1, 9.5))), rot_z=math.radians(90.0), roll=0.0, load=0.55, name="spare_barrow")
if bpy.data.objects.get("spare_barrow_load"): groove(bpy.data.objects["spare_barrow_load"], 9, 0.01, 5); glossy_salt(bpy.data.objects["spare_barrow_load"], "salt_licked2")
FARP = Vector((1.8, 13.9, gz(1.8, 13.9)))
FAR = S.salt_pile((0, 0, -0.05), 0.95, 0.5, seed=21, name="salt_pile_far"); FAR.location = (FARP.x, FARP.y, FARP.z - 0.03); groove(FAR, 11, 0.014, 7); glossy_salt(FAR, "salt_licked3")
hid = []
for o in list(bpy.data.objects):   # 1a cleared round the pile + the dead trunk; the bucket at (3.8, 2.2) must go here too
    nm = o.name.lower()
    if nm.startswith("dead_tree_trunk"):
        for c in [o] + list(o.children_recursive): c.hide_render = True; c.hide_viewport = True
        hid.append(o.name)
    elif o.type == "MESH" and nm.startswith(("tree_stump", "wooden_barrels", "wooden_crate", "wooden_bucket")):
        W_ = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; m_ = sum(W_, Vector()) / 8
        if (Vector((m_.x, m_.y, 0)) - Vector((PC.x, PC.y, 0))).length < 3.6 or nm.startswith("wooden_bucket"):
            o.hide_render = True; o.hide_viewport = True; hid.append(o.name)
log("props: 1a barrow posed, night pile, spare barrow, far pile; hidden", hid)

# ================================================================ 1b v3 staging (user 2026-12-01)
log("v3 staging")
# v5 (user: "the cows are literally poking through the wheelbarrow"): the 1a barrow lies on its side right against the pile,
# so any cow licking the pile goes through it. The farmer wheeled it away for the night (1a -> 1b is the one cut).
_bh = [o for o in bpy.data.objects if o.name.startswith("barrow")]
for o_ in _bh: o_.hide_render = True; o_.hide_viewport = True
log("1a barrow hidden for the night (%d parts)" % len(_bh))
PILE_R, PILE_H = 0.9, 0.4                     # the licked-down 1a pile at PC (props block above)
def pile_surf(d): return PILE_H * max(0.0, 1 - d / PILE_R) ** 1.15
HX0 = Vector((float(arg("--hx", "-6.0")), float(arg("--hy", "1.95")), 0.0)); HX0.z = gz(HX0.x, HX0.y)   # the dozer: open pen, 5.9 m west of the pile, no barrow near him
HXx, HYy = HX0.x, HX0.y

# ---- the camera: ONE continuous move at eye level (FlowCamL: velocity never drops to zero at a key), pile -> truck west with c4 -> him
def ck(f, l, at, n): return (f, Vector((l[0], l[1], gz(l[0], l[1]) + l[2])), Vector((at[0], at[1], gz(at[0], at[1]) + at[2])), n)
CAMK = [ck(1, (0.80, -2.45, 1.50), (0.95, HYy + 0.15, 0.50), 26.0),     # both lickers at the pile, wide enough for both heads
        ck(20, (0.30, -2.40, 1.50), (0.35, HYy + 0.05, 0.55), 26.0),       # drifting left
        ck(45, (-1.70, -2.25, 1.48), (-1.80, HYy, 0.72), 26.5),            # trucks with c4 walking west, far enough to see all of it
        ck(62, (-3.60, -1.95, 1.47), (-3.75, HYy, 0.88), 27.0),            # pushing in on him
        ck(76, (HXx + 0.90, -1.30, 1.45), (HXx + 0.85, HYy, 0.98), 27.5),  # the dozing cowhand
        ck(86, (HXx + 0.40, -1.30, 1.45), (HXx + 0.38, HYy, 1.00), 27.0),
        ck(96, (HXx + 0.10, -1.32, 1.44), (HXx + 0.08, HYy, 0.85), 27.0),
        ck(NF, (HXx - 0.05, -1.35, 1.43), (HXx - 0.07, HYy, 0.75), 27.5)]
PATH = R4.FlowCamL(CAMK)
PATH.key_camera(cam, range(1, NF + 1))
sc.frame_set(1)

# ---- the sky drifts (camera-only env copy, as in the ranch shots)
SKYROT = None; w = sc.world
if w and w.use_nodes:
    N = w.node_tree.nodes; L = w.node_tree.links
    env = next((n for n in N if n.type == "TEX_ENVIRONMENT"), None)
    if env:
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc = next(n for n in N if n.type == "TEX_COORD"); L.new(tc.outputs["Generated"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: L.new(env2.outputs["Color"], lk.to_socket)
        R0s = mp2.inputs["Rotation"].default_value[2]
        def SKYROT(f): mp2.inputs["Rotation"].default_value[2] = R0s + math.radians(1.4) * (f - 1) / FPS

# ---- H, the dozing cowhand (hand3): side-on, FACING the cow (screen right), face front-on
H = TR.Toon("hand3", "hand3", 1.82, key, cam, seed=31, root=lambda f: HX0.copy())
H.plant["L"] = lambda f: Vector((HXx - 0.07, HYy, gz(HXx - 0.07, HYy)))
H.plant["R"] = lambda f: Vector((HXx + 0.09, HYy, gz(HXx + 0.09, HYy)))
HSIT = -(H.hips.y - 0.32)          # hips down on the ground
DXS = float(arg("--dxs", "-1.45"))  # how far LEFT (head units, 0.30 m each) the shove puts him
def ground_behind(dxu):            # a world point on the ground dxu head units right (+) / left (-) of his root in the card plane
    def fn(f):
        q_, X_, Y_, Z_ = H.frame_axes(f); Xh = Vector((X_.x, X_.y, 0)).normalized()
        P = HX0 + Xh * (dxu * H.u); P.z = gz(P.x, P.y) + 0.03; return P
    return fn
H.grab["L"] = ground_behind(DXS - 1.25); H.grab["R"] = ground_behind(DXS - 0.95); H.free_grab = True   # both palms on the ground behind him (left)
k = H.key
SLEEP = dict(eo=0.0, ew=0.0, arc=0.0, look=0.0, brow=0.05, brow_lift=0.0, mo_open=0.25, mo_smile=0.1, mo_wide=0.85, mo_asym=0.3, mo_teeth=0.0)
k(1, dir=1, turn=1.0, pL=1, pR=1, kL=0.0, kR=0.0, lean=-5, tilt=-12, hdy=-0.05, hat_lift=-0.22, hat_tilt=16,
  aLx=0.55, aLy=2.55, aRx=0.72, aRy=2.7, fL=0, fR=1, eL=1, eR=1, gL=0, gR=0, **SLEEP)
for i, f in enumerate(range(1, 80, 13)): k(f, squash=1.03 if i % 2 else 0.98, mo_open=0.38 if i % 2 else 0.14)        # snore breath
for f in (14, 46): k(f, tilt=-12, hdy=-0.05); k(f + 5, tilt=-19, hdy=-0.12); k(f + 9, tilt=-9, hdy=-0.02); k(f + 13, tilt=-12, hdy=-0.05)   # nods off, jerks up
k(80, tilt=-10, mo_smile=0.1)
k(85, tilt=-4, lean=-2, mo_smile=0.75, mo_open=0.12, mo_wide=1.05)                                            # dopey sleep smile as the tongue goes up his cheek
k(88, mo_smile=0.6, eo=0.0)
F_HIT = 91
k(F_HIT - 1, squash=0.97, lean=-4, tilt=-2, eo=0.15, hop=0.0, dx=0.0)
k(F_HIT + 1, squash=1.08, hop=0.05, lean=-16, tilt=8, eo=1.0, ew=1.0, arc=0.0, look=0.4, brow=0.3, brow_lift=0.2, mo_open=0.95, mo_smile=-0.3,
  mo_wide=0.75, mo_teeth=1.0, sweat=1, aLx=-0.4, aLy=5.6, aRx=0.9, aRy=5.9, pL=1, pR=1)                         # the shove: eyes snap open, arms fly up
k(F_HIT + 3, turn=1.0, hop=-0.35, dx=-0.45, lean=-26, squash=1.04, pL=0, pR=0, lLx=0.9, lLy=0.7, lRx=1.2, lRy=0.95)      # feet go out from under him, tipping back
k(F_HIT + 6, hop=HSIT * 0.7, dx=-1.15, lean=-36, lLx=DXS + 1.5, lLy=0.45, lRx=DXS + 1.9, lRy=0.6, gL=0, gR=0, aLx=-1.0, aLy=4.0, aRx=-0.6, aRy=4.6)
F_LAND = F_HIT + 8
k(F_LAND, turn=0.31, fL=1, fR=0, hop=HSIT, dx=DXS, lean=-26, squash=0.86, lLx=DXS + 1.63, lLy=0.06, lRx=DXS + 2.03, lRy=0.06, gL=1, gR=1, mo_open=0.7)   # THUMP on his butt, hands catch him behind
k(F_LAND + 2, squash=1.05, hop=HSIT + 0.08)
k(F_LAND + 3, eo=1.0, ew=0.6, brow=0.25, brow_lift=0.1, mo_open=0.55, mo_smile=-0.45, mo_wide=1.15, mo_asym=0.6, mo_teeth=1.0, look=0.5, tilt=-4, sweat=1)   # stunned grimace at the cow
k(F_LAND + 4, squash=1.0, hop=HSIT, lean=-24)
for i, f in enumerate(range(F_LAND + 4, NF + 1, 5)): k(f, tilt=-4 + (3 if i % 2 else -2))                       # v5: a slow dazed wobble (was a 2-frame jitter)
FR = list(range(1, NF + 1)); H.solve(FR)
log("H at", tuple(round(v, 2) for v in HX0), "u %.3f hips %.2f HSIT %.2f" % (H.u, H.hips.y, HSIT))
def face_pt(f, s, side=0.12, out=0.04):   # a point ON his face at frame f: s 0 = chin .. 1 = forehead, side + = screen right (toward the cow)
    sc.frame_set(int(f)); H.pose(int(f)); bpy.context.view_layer.update()
    lc = (H.hc - H.neck) + Vector((side, -0.78 + 1.45 * s))
    P = H.o_face.matrix_world @ Vector((lc.x, lc.y, 0.0))
    return P + (cam.matrix_world.translation - P).normalized() * out

# ---- the cows
COWS = {}
def mk_cow(nm, sd, xy, heading_deg, act, lick=True, off=None):
    arm = TC.make_cow(seed=sd, at=gz3(xy), yaw=math.radians(heading_deg), action=act, frame=1, skinny=1.0, tongue=1.0 if lick else 0.0, lick=lick)
    ad = arm.animation_data; ac = ad.action if ad else None
    if ac:
        ad.action = None
        for t_ in list(ad.nla_tracks): ad.nla_tracks.remove(t_)
        tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac); st.repeat = 40; st.frame_start = 1 - (random.Random(sd).uniform(0, 30) if off is None else off)
    bpy.context.view_layer.update()
    piv = R4.tongue_rig2(arm, sd) if lick else None
    c = dict(name=nm, arm=arm, seed=sd, piv=piv, tg=bpy.data.objects.get("cow%d_tongue" % sd), top=R4.top_of(arm), heading=heading_deg)
    c["yaw0"] = c["top"].rotation_euler.z
    COWS[nm] = c; return c
def mouth_w(c, f=None):
    if f is not None: sc.frame_set(int(f))
    bpy.context.view_layer.update(); return c["piv"].matrix_world.translation.copy()
# two lickers on the pile (NW + SW of it: we see their heads at the salt from the south)
LICK_R = float(arg("--lickr", "0.72"))
# v5 (user: "the cows are literally poking through the wheelbarrow"): every solid prop near the action goes in one BVH and
# every hero cow is placed so no part of it (head, horns, tongue excluded) ever comes within 4 cm of one, on any frame
_SKIP = ("ground", "terrain", "salt_pile_night", "sky", "grass", "dirt", "cow", "hand3_", "_tongue", "_mouth", "straw")
bpy.context.view_layer.update()
_SOLID = ("barrow", "lantern", "fence", "hay_heap", "lamp_post", "scarecrow", "trough", "crate", "bucket", "barrel", "wagon", "windmill", "tank")   # solid things (not grass tufts, twigs, stones, corn)
PROPS = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and not any(k in o.name.lower() for k in _SKIP)
         and any(k in o.name.lower() for k in _SOLID) and not o.name.lower().endswith("_ink")
         and min((o.matrix_world.translation - Vector((x_, y_, o.matrix_world.translation.z))).length for x_, y_ in ((PC.x, PC.y), (HXx, HYy), (-2.5, 2.0))) < 4.5]
PBVH = R4.bvh_world(PROPS)
log("props in the clearance check:", sorted(set(re.sub(r"[._]d+$", "", o.name) for o in PROPS)))
if "--props" in a: print("PROPS ONLY", flush=True); sys.exit(0)
def cow_clear(c, frames, step=8):
    best = (9.0, None)
    for f_ in frames:
        sc.frame_set(f_); bpy.context.view_layer.update()
        for p_ in R4.cow_points(c["arm"], c["seed"], step=step):
            d_ = R4.signed_near(PBVH, p_, 0.6) if PBVH else None
            if d_ is not None and d_ < best[0]:
                hit = PBVH.find_nearest(p_, 0.6); best = (d_, (f_, tuple(round(v, 2) for v in p_)))
    return best
CAND = {"L1": [float(v) for v in arg("--a1", "15,0,-15,30,-28,45").split(",")], "L2": [float(v) for v in arg("--a2", "150,140,160,130,170,120").split(",")]}
for nm, sd in (("L1", 401), ("L2", 402)):
    c = None
    for ang in CAND[nm]:
        d2 = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0))
        xy = Vector((PC.x, PC.y, 0)) + d2 * 2.6
        if c is None: c = mk_cow(nm, sd, (xy.x, xy.y), ang + 180.0, "Idle_Headlow")
        else: c["top"].location = Vector((xy.x, xy.y, gz(xy.x, xy.y))); c["top"].rotation_euler.z = c["yaw0"] + math.radians(ang + 180.0 - c["heading"])
        for it in range(3):
            ms = [mouth_w(c, f) for f in (5, 17, 29, 41)]; m = sum(ms, Vector()) / len(ms)
            rm = math.hypot(m.x - PC.x, m.y - PC.y); c["top"].location -= d2 * (rm - LICK_R)
            c["top"].location.z = gz(c["top"].location.x, c["top"].location.y)
        cl = cow_clear(c, range(1, NF + 1, 12))
        log(nm, "angle %.0f root %s mouth r %.2f up %.2f  prop clearance %.2f at %s" % (ang, tuple(round(v, 2) for v in c["top"].location), rm, m.z - gz(m.x, m.y), cl[0], cl[1]))
        if cl[0] >= 0.04: break
    c["angle"] = ang

# c4: stands off the pile, walks west to him, lifts its head and licks his face
c4 = mk_cow("c4", 403, (HXx + 1.6, HYy), 180.0, "Idle", off=7)
ctl4 = R4.head_ctl(c4["arm"], 403)
C4Z = float(arg("--c4z", "1.36"))            # mouth height at his cheek (his face centre is ~1.47 m)
best = None
for p_ in [i * 0.04 for i in range(0, 16)]:
    ctl4.location.x = p_; m = mouth_w(c4, 80); e_ = abs((m.z - gz(m.x, m.y)) - C4Z)
    if best is None or e_ < best[0]: best = (e_, p_)
P_UP = best[1]; ctl4.location.x = P_UP
Pf = face_pt(84, 0.35, 0.3, 0.0); q84, X84, Y84, Z84 = H.frame_axes(84); X84h = Vector((X84.x, X84.y, 0)).normalized()
MT = Pf + X84h * float(arg("--c4gap", "0.16"))           # its mouth just right of his cheek, in his card's plane
for it in range(3):
    m = mouth_w(c4, 84); dlt = Vector((MT.x - m.x, MT.y - m.y, 0)); c4["top"].location += dlt; c4["top"].location.z = gz(c4["top"].location.x, c4["top"].location.y)
END4 = c4["top"].location.copy(); m = mouth_w(c4, 84)
log("c4 pitch %.2f  end root %s  mouth %s  want %s" % (P_UP, tuple(round(v, 2) for v in END4), tuple(round(v, 2) for v in m), tuple(round(v, 2) for v in MT)))
ctl4.location.x = 0.0
vW, _cy = R4.cow_speed(c4["arm"], "Walk")
F_ARR = 78; F_GO = int(arg("--c4go", "45")); span = F_ARR - F_GO   # v5: one straight walk, no turns
START4 = Vector((END4.x + float(arg("--c4d", "1.9")), END4.y, 0.0)); START4.z = gz(START4.x, START4.y)   # v5 (user: "his walking changes direction"): due east of where it stops, walks dead straight west
c4["top"].location = START4.copy()
W4 = [(START4.x, START4.y), (END4.x, END4.y)]
D4 = sum(math.hypot(W4[i + 1][0] - W4[i][0], W4[i + 1][1] - W4[i][1]) for i in range(len(W4) - 1)); SPD = D4 / max(1e-4, vW * (span - 8))
f_arr = R4.cow_run(c4["arm"], W4, F_GO, gz, math.pi, act="Walk", end_act="Idle", base_act="Idle", accel=10, decel=12, NF=NF + 4, speed_mul=SPD)
log("c4 walk %.2f m, speed_mul %.2f, arrives f%.1f" % (D4, SPD, f_arr))
def _mz_err(p_):   # mouth height at his cheek over the lick frames, with the walk's end action actually playing
    ctl4.location.x = p_; return sum(abs((mouth_w(c4, f_).z - gz(HXx, HYy)) - C4Z) for f_ in (82, 85, 88, 91)) / 4
best = min((_mz_err(i * 0.03), i * 0.03) for i in range(-10, 21)); P_UP = best[1]; ctl4.location.x = P_UP
m84 = mouth_w(c4, 84); log("c4 refit pitch %.2f (err %.3f m) mouth f84 %s  want %s" % (P_UP, best[0], tuple(round(v, 2) for v in m84), tuple(round(v, 2) for v in MT)))
ctl4.location.x = 0.0
def kh(f, p, yaw=0.0, roll=0.0):
    ctl4.location = (p, roll, yaw); ctl4.keyframe_insert("location", frame=f)
# v5 (user: "fluid animation from everyone"): head keys at least 4 frames apart, every move eased - no 1-frame snaps
kh(1, 0.05); kh(14, 0.12, 0.05); kh(28, 0.03, -0.04); kh(F_GO - 2, 0.06, 0.0)          # idles, looks round at the lickers
kh(F_GO + 8, 0.0); kh(72, P_UP * 0.5, 0.0, 0.02); kh(79, P_UP, 0.0, 0.03)              # walks over, lifts its head to his face
kh(83, P_UP - 0.03, 0.03, -0.04); kh(87, P_UP + 0.05, -0.02, 0.05)                     # lick 1 rides up his cheek
kh(F_HIT, P_UP + 0.12, -0.03, 0.08); kh(F_HIT + 5, P_UP + 0.08, -0.04, 0.06)            # lick 2 to the brim and the shove
kh(F_HIT + 11, P_UP * 0.35, 0.04, -0.03); kh(NF, P_UP * 0.3, 0.06, -0.04)              # drops to look at him
# the shove: the whole cow lunges into him on the big lick and rocks back (keys on top of cow_run's walk)
TOP4 = c4["top"]; fwd = Vector((-1.0, 0.0, 0.0))
for f_ in range(82, NF + 6):   # v5: cow_run keyed every frame - its keys between the lunge keys made the lunge stutter
    try: TOP4.keyframe_delete("location", frame=f_)
    except Exception: pass
def kt(f, d):
    P = END4 + fwd * d; P.z = gz(P.x, P.y); TOP4.location = P; TOP4.keyframe_insert("location", frame=f)
kt(82, 0.0); kt(86, -0.03); kt(F_HIT - 1, -0.07); kt(F_HIT + 2, 0.10); kt(F_HIT + 6, 0.14); kt(F_HIT + 12, 0.08); kt(NF, 0.05)   # never into his face: he is already going over by f+3
for fc_ in (ctl4.animation_data.action.fcurves if ctl4.animation_data and ctl4.animation_data.action and hasattr(ctl4.animation_data.action, "fcurves") else []):
    for kp in fc_.keyframe_points: kp.interpolation = "BEZIER"
# its two face licks: chin -> cheek (he smiles in his sleep), then the big one from chin to brim that shoves him over
def face_t(fa, fb, s0, s1, side0, side1):
    def tf(f):
        u = min(1.0, max(0.0, (f - fa) / max(1, fb - fa))); u = u * u * (3 - 2 * u)
        return face_pt(f, s0 + (s1 - s0) * u, side0 + (side1 - side0) * u, 0.04)
    return tf
tip4 = R4.tongue_tip_rest(c4["piv"], c4["tg"])
_m4 = bpy.data.objects.get(c4["piv"].name.replace("_tpiv", "_mouth"))
for o_ in [c4["tg"]] + ([_m4] if _m4 else []) + list(c4["tg"].children):   # v3 render: hidden (not just un-keyed) until the first face lick
    for f_ in (1, 79): o_.hide_render = True; o_.keyframe_insert("hide_render", frame=f_)
S1 = R4.aim_stroke(c4["piv"], c4["tg"], 82, 87, face_t(82, 87, 0.12, 0.55, 0.28, 0.12), tip=tip4)
S2 = R4.aim_stroke(c4["piv"], c4["tg"], 88, F_HIT + 1, face_t(88, F_HIT + 1, 0.08, 0.95, 0.3, 0.05), tip=tip4)
log("c4 face strokes", S1, S2)

# pile licks (the approved 1a grammar: one stroke out-drag-in, only while the mouth is ON the salt)
MZ = {c["name"]: {} for c in COWS.values() if c["piv"] and c["name"] != "c4"}
for f in range(1, NF + 1):
    sc.frame_set(f)
    for c in COWS.values():
        if c["name"] in MZ: MZ[c["name"]][f] = c["piv"].matrix_world.translation.copy()
def contact_fn(nm):
    def c_(f):
        p = MZ[nm].get(int(min(max(f, 1), NF)))
        if p is None: return False
        d_ = math.hypot(p.x - PC.x, p.y - PC.y); hz_ = p.z - gz(p.x, p.y)
        return d_ < PILE_R * 1.15 and hz_ < pile_surf(d_) + 0.55
    return c_
NL = {}
for nm in MZ:
    c = COWS[nm]; cf = contact_fn(nm); rr = random.Random(c["seed"])
    R4.lick(c["piv"], 3, NF + 6, period=int(rr.uniform(10, 14)), reach=1.6, tg=c["tg"], seed=c["seed"], contact=cf)
    NL[nm] = sum(1 for f in range(3, NF + 1) if cf(f))
log("pile lick contact frames", NL)

# ---- the herd: live rigs near the camera, nothing near the action
herd = [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
cam_pts = [PATH.at(f)[0] for f in range(1, NF + 1, 4)]; hr = random.Random(11); live = 0; rem = 0
KEEP_OUT = [Vector((PC.x, PC.y, 0)), HX0, START4, END4, HX0 + Vector((-1.2, 0, 0))] + [c["top"].location.copy() for c in COWS.values()]
herd.sort(key=lambda e: min((Vector((e.location.x, e.location.y, 0)) - Vector((p.x, p.y, 0))).length for p in cam_pts))
for e in herd:
    x, y, z = e.location; pv = Vector((x, y, 0))
    parts = e.instance_collection.name.split("_")
    try: seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    except Exception: continue
    near_cam = min((pv - Vector((p.x, p.y, 0))).length for p in cam_pts)
    if near_cam < 2.6 or any((pv - Vector((h.x, h.y, 0))).length < 2.4 for h in KEEP_OUT):
        bpy.data.objects.remove(e, do_unlink=True); rem += 1; continue
    if live >= int(arg("--maxcows", "16")): continue
    yaw = e.rotation_euler.z; s_ = e.scale.x; bpy.data.objects.remove(e, do_unlink=True)
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=act, frame=frm, skinny=1.0, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        st.repeat = 40; st.frame_start = 1 - hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0]))
    live += 1
_hb = 0
for f_ in (80, 92, 100, NF):
    sc.frame_set(f_); H.pose(f_); bpy.context.view_layer.update()
    hs = world_to_camera_view(sc, cam, H.o_face.matrix_world.translation)
    for o_ in [o for o in bpy.data.objects if o.type == "ARMATURE" and "Head" in o.pose.bones]:
        if any(o_ is c["arm"] for c in COWS.values()): continue
        hb_ = o_.pose.bones["Head"]; h0_ = o_.matrix_world @ hb_.head; h1_ = o_.matrix_world @ hb_.tail
        pts_ = [h0_, h1_, h1_ + (h1_ - h0_) * 1.2]   # neck, head, muzzle
        near_ = False
        for q_ in pts_:
            ph = world_to_camera_view(sc, cam, q_)
            if ph.z > 0 and abs(ph.x - hs.x) < 0.16 and abs(ph.y - hs.y) < 0.12: near_ = True
        if near_:
            top_ = R4.top_of(o_)
            for ch_ in [top_] + list(top_.children_recursive): ch_.hide_render = True; ch_.hide_viewport = True
            _hb += 1
log("herd: %d live, %d removed near camera/action, %d hidden behind his head" % (live, rem, _hb))
_hid = 0
for _o in list(bpy.data.objects):   # any tongue (+ ink, open mouth) with no keyed strokes stays in the mouth
    if re.match(r"cow\d+_(tongue|tongue_ink|mouth)$", _o.name):
        ad_ = _o.animation_data
        if not (ad_ and ad_.action and any(fc_.data_path == "hide_render" for fc_ in getattr(ad_.action, "fcurves", []))) and not (_o.parent and _o.parent.name.endswith("_tongue") and _o.parent.animation_data):
            _o.hide_render = True; _hid += 1
log("idle tongues hidden", _hid)

# ---- the hat: knocked off at the shove, flies LEFT (away from the cow), one tumble, lands on its brim beside him, small bounce
HATD0 = float(arg("--hatd0", "0.27")); G_ = 13.0; VX, VY = float(arg("--hatvx", "-2.3")), float(arg("--hatvy", "0.9"))
HAT = H.o_hat
sc.frame_set(F_HIT); H.pose(F_HIT); bpy.context.view_layer.update()
P0h = HAT.matrix_world.translation.copy(); R0h = HAT.matrix_world.to_quaternion()
q0, X0, Y0, Z0 = H.frame_axes(F_HIT); X0h = Vector((X0.x, X0.y, 0)).normalized()
d_ = q0.inverted() @ R0h; A0 = 2 * math.atan2(d_.z, d_.w)
def hat_p(t): return P0h + X0h * (VX * t) + Vector((0, 0, VY * t - 0.5 * G_ * t * t))
TL = None
for i_ in range(1, 600):
    t_ = i_ / 240.0; p_ = hat_p(t_)
    if p_.z <= gz(p_.x, p_.y) + HATD0: TL = t_; break
F_HL = F_HIT + TL * FPS; PL = hat_p(TL)
log("hat leaves f%d, lands f%.1f at %s" % (F_HIT, F_HL, tuple(round(v, 2) for v in PL)))
def hat_fix(f):
    if f < F_HIT or HAT is None: return
    q_, X_, Y_, Z_ = H.frame_axes(int(round(f)))
    t = (f - F_HIT) / FPS
    if t < TL:
        u = t / TL; p = hat_p(t); th = A0 + (2 * math.pi - A0) * u
    else:
        g = f - F_HL; p = PL + Vector((0, 0, 0.035 * max(0.0, math.sin(math.pi * min(1.0, g / 4.0))) if g < 4 else 0.0))
        th = 2 * math.pi + math.radians(7.0) * math.exp(-g / 3.0) * math.cos(g * 1.4)
    HAT.location = p; HAT.rotation_mode = "QUATERNION"; HAT.rotation_quaternion = Quaternion(Z_, th) @ q_

# ---- checks: camera clearance to the hero cows, c4 vs him
cmin = 9.0
for f in range(1, NF + 1, 3):
    sc.frame_set(f); bpy.context.view_layer.update(); cl = cam.matrix_world.translation
    for c in COWS.values():
        for p in R4.cow_points(c["arm"], c["seed"], step=25):
            d_ = (p - cl).length
            if d_ < cmin: cmin = d_; cwho = (c["name"], f, tuple(round(v, 2) for v in p))
log("CHK camera min distance to hero cows %.2f m" % cmin, cwho)
for c in COWS.values():
    sc.frame_set(1); bpy.context.view_layer.update(); ps = R4.cow_points(c["arm"], c["seed"], step=25)
    log("CHK %s bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f root %s" % (c["name"], min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps), min(p.z for p in ps), max(p.z for p in ps), tuple(round(v, 2) for v in c["top"].matrix_world.translation)))
gmin = (9.0, None)
for f in range(1, NF + 1, 2):   # no interpenetration: the walking cow vs the two lickers
    sc.frame_set(f); bpy.context.view_layer.update()
    P4 = R4.cow_points(c4["arm"], c4["seed"], step=12); kd = KDTree(len(P4))
    for i_, p_ in enumerate(P4): kd.insert(p_, i_)
    kd.balance()
    for c in (COWS["L1"], COWS["L2"]):
        for p_ in R4.cow_points(c["arm"], c["seed"], step=12):
            d_ = kd.find(p_)[2]
            if d_ < gmin[0]: gmin = (d_, (c["name"], f))
log("CHK c4 vs lickers min gap %.2f m" % gmin[0], gmin[1])
# v5 (user: "it needs to be fluid animation from everyone"): props clearance for every hero cow, then a jerk check on every
# moving thing - a smooth move has small, steady frame-to-frame acceleration; a pop/stutter/snap shows up as a spike
for c in COWS.values():
    cl = cow_clear(c, range(1, NF + 1, 3), step=6); log("CHK %s prop clearance %.2f m at %s" % (c["name"], cl[0], cl[1]))
TR_ = {k: [] for k in ("c4_root", "c4_head", "L1_head", "L2_head", "H_body", "H_face", "hat")}; YAW4 = []
for f in range(1, NF + 1):
    sc.frame_set(f); H.pose(f); hat_fix(f); bpy.context.view_layer.update()
    TR_["c4_root"].append(TOP4.matrix_world.translation.copy()); YAW4.append(math.degrees(TOP4.matrix_world.to_euler().z))
    for nm_, c in (("c4_head", c4), ("L1_head", COWS["L1"]), ("L2_head", COWS["L2"])):
        TR_[nm_].append(c["arm"].matrix_world @ c["arm"].pose.bones["Head"].tail)
    TR_["H_body"].append(H.o_body.matrix_world.translation.copy()); TR_["H_face"].append(H.o_face.matrix_world.translation.copy())
    TR_["hat"].append(HAT.matrix_world.translation.copy())
IMPACT = set(range(F_HIT - 1, F_LAND + 3))   # the shove and the thump are meant to be sharp
for nm_, P_ in TR_.items():
    acc = [((P_[i + 1] - 2 * P_[i] + P_[i - 1]).length, i + 1) for i in range(1, len(P_) - 1)]
    calm = sorted(a for a, f in acc if f not in IMPACT); med = calm[len(calm) // 2] if calm else 0
    worst = sorted([(a, f) for a, f in acc if f not in IMPACT], reverse=True)[:3]
    log("SMOOTH %-8s median accel %.4f m/f2, worst outside the impact %s" % (nm_, med, [(round(a, 4), f) for a, f in worst]))
dy = [abs((YAW4[i] - YAW4[i - 1] + 180) % 360 - 180) for i in range(1, len(YAW4))]
log("SMOOTH c4 heading: max turn %.2f deg/frame at f%d" % (max(dy), dy.index(max(dy)) + 2))
for f in (60, 80, 90, 100, NF):
    l_, a_, n_ = PATH.at(f); log("CHK cam f%d at %s look %s lens %.1f" % (f, tuple(round(v, 2) for v in l_), tuple(round(v, 2) for v in a_), n_))

if "--dry" in a:
    for f_ in (84, 90):
        sc.frame_set(f_); H.pose(f_); bpy.context.view_layer.update()
        log("DBG f%d face obj %s head obj %s hat %s mouth4 %s" % (f_, tuple(round(v, 2) for v in H.o_face.matrix_world.translation), tuple(round(v, 2) for v in H.o_head.matrix_world.translation), tuple(round(v, 2) for v in H.o_hat.matrix_world.translation), tuple(round(v, 2) for v in mouth_w(c4, f_))))
        for s_ in (0.0, 0.5, 1.0): log("   face_pt s %.1f -> %s" % (s_, tuple(round(v, 2) for v in face_pt(f_, s_, 0.12, 0.0))))
    for f_ in (100, 107):
        sc.frame_set(f_); H.pose(f_); bpy.context.view_layer.update()
        log("ARMDBG f%d body %s handL %s handR %s grabL %s grabR %s hideL %s" % (f_, tuple(round(v, 2) for v in H.o_body.matrix_world.translation), tuple(round(v, 2) for v in H.hands["L"].matrix_world.translation), tuple(round(v, 2) for v in H.hands["R"].matrix_world.translation), tuple(round(v, 2) for v in H.grab["L"](f_)), tuple(round(v, 2) for v in H.grab["R"](f_)), H.hands["L"].hide_render))
        V_ = H.solved[f_]; log("   V", {k: round(V_[k], 2) for k in ("turn", "gL", "gR", "fL", "fR", "lean", "hop", "dx", "aLx", "aLy") if k in V_})
        for nm_ in ("armL_fill", "armR_fill"):
            bp_ = H.limbs[nm_].data.splines[0].bezier_points; log("   ", nm_, [tuple(round(v, 2) for v in (H.limbs[nm_].matrix_world @ b.co)) for b in bp_], H.limbs[nm_].hide_render)
    log("ARMATURES", sorted(o.name for o in bpy.data.objects if o.type == "ARMATURE")[:30])
    print("DRY DONE", flush=True); sys.exit(0)
FACEPNG = TR.paint_faces([H], FR)
log("faces painted")

# ================================================================ render
os.makedirs(OUT, exist_ok=True)
HERO = [(c["arm"], c["seed"]) for c in COWS.values()]
tt = TR.toon_track([H])
def trk():
    pts = tt() + [arm.matrix_world @ arm.pose.bones["Head"].head for arm, _ in HERO]
    l_, a_, _ = PATH.at(sc.frame_current); return pts + [a_ + Vector(o) for o in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 0.5))]
for f in FRAMES:
    sc.frame_set(f)
    l_, a_, n_ = PATH.at(f); cam.data.lens = n_
    cam.data.dof.aperture_fstop = 4.0; cam.data.dof.focus_distance = max(0.3, (a_ - l_).length)
    if LANT_GLOW: LANT_GLOW.data.energy = lantern_at(f)
    def pose_all(f_, sub):
        if SKYROT: SKYROT(f_ + sub)
        H.pose(f_, FACEPNG[(H.name, f_)], sub)
        hat_fix(f_ + sub)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, trk, step=0.01, n_max=3)
    print("frame %d  %.1fs" % (f, time.time() - t0), flush=True)
print("DONE", flush=True)
