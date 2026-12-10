"""01 salted cows: build and render the test frame of one shot.
blender -b --factory-startup -P build_shot.py -- --shot N --out PATH.png [--samples 160] [--pct 100]
Set from sets.py, camera + people cards + hero cows + fx from shots.py. Cards stand on the ground, exactly parallel to
the camera (cards-face-camera rule), shaded live from the set's key light (kit2/flatshade.card_material) and casting
real shadows. Flicker lock: fixed seed, no motion blur, no adaptive sampling."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
from shots import SHOTS
import flatshade

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
N = int(arg("--shot", "1")); OUT = os.path.abspath(arg("--out", os.path.join(HERE, "frames", "s%02d.png" % N)))
SPP = int(arg("--samples", "160")); PCT = int(arg("--pct", "100"))
sh = dict(SHOTS[N]); t0 = time.time()
if arg("--cam"):   # debug overview: --cam x,y,z,ax,ay,az,lens (no people cards with --nocards)
    v = [float(t) for t in arg("--cam").split(",")]; sh["cam"] = dict(loc=tuple(v[:3]), at=tuple(v[3:6]), lens=v[6], f=16.0)
if "--nocards" in a: sh["cards"] = []

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.resolution_percentage = PCT

# camera first (the sets keep grass off the lens and turn the fire to it)
cd = sh["cam"]; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = Vector(cd["loc"]); d = Vector(cd["at"]) - cam.location
cam.rotation_mode = "XYZ"; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.data.lens = cd["lens"]; cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
if cd.get("f"):
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = cd["f"]
    fp = Vector(cd.get("focus") or cd["at"]); cam.data.dof.focus_distance = (fp - cam.location).dot(d.normalized())
    cam.data.dof.aperture_blades = 7; cam.data.dof.aperture_ratio = 1.0
bpy.context.view_layer.update()

opt = dict(sh.get("opt", {}))
if sh["set"] in ("corral", "river", "market", "road", "belly"): opt["cam"] = cam
if sh["set"] == "corral" and opt.get("herd_mode") in ("bellow",): pass
W = S.SETS[sh["set"]](**opt); S.one_shadow_check()
gz = W["gz"]; key = W["key"] or S.empty("fire_key", (0, -20, 20))
print("set built %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- hero cows (live rigs, each held at its own frame)
heroes = []
for c in sh.get("cows", []):
    x, y = c["at"][:2]; z = c["at"][2] if len(c["at"]) > 2 else gz(x, y)
    arm = TC.make_cow(seed=c["seed"], at=(x, y, z), yaw=math.radians(c.get("yaw", 0)), action=c.get("action", "Idle"), frame=c.get("frame", 1),
                      bloat=c.get("bloat", 0.0), skinny=c.get("skinny", 0.0), tail_up=c.get("tail_up", 0.0), tongue=c.get("tongue", 0.0))
    top = arm
    while top.parent: top = top.parent
    if c.get("pitch"): top.rotation_euler.y += math.radians(c["pitch"])
    heroes.append((arm, c))
for arm, c in heroes:
    ad = arm.animation_data
    if ad and ad.action:
        act = ad.action; ad.action_extrapolation = "HOLD"; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, act); ad.action = None
        st.action_frame_start = st.action_frame_end = c.get("frame", 1); st.frame_end = 400
sc.frame_set(1)
print("heroes %d %.1fs" % (len(heroes), time.time() - t0), flush=True)

# ---------------------------------------------------------------- people cards
cam_rot = cam.matrix_world.to_quaternion()
for k, c in enumerate(sh.get("cards", [])):
    png = os.path.join(HERE, "cards", "s%02d_%d.png" % (N, k)); meta = json.load(open(png[:-4] + ".json"))
    u = c["h"] / 6.02   # metres per head unit: h is the STANDING height (measured head top to feet on the standing cards), so sitting cards keep their size
    mpp = u / meta["R"]                             # metres per pixel
    w, h = meta["w"] * mpp, meta["h"] * mpp
    fx, fy = meta["cx"] * mpp, (meta["h"] - meta["feet"]) * mpp   # feet point from the card's bottom-left
    me = bpy.data.meshes.new("card%d" % k)
    me.from_pydata([(-fx, -fy, 0), (w - fx, -fy, 0), (w - fx, h - fy, 0), (-fx, h - fy, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, cc in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = cc
    night = sh["set"] == "corral" and opt.get("time") in ("night", "campfire")
    m = flatshade.card_material("card%d" % k, png, png[:-4] + "_n.png", key, emit=0.8 if night else 1.05, lo=0.42, hi=1.25, lit=0.5, sat=1.3, val=1.04)
    me.materials.append(m)
    o = bpy.data.objects.new("card%d" % k, me); sc.collection.objects.link(o)
    x, y = c["at"]; o.location = (x, y, gz(x, y) + c.get("z", 0.0) - 0.02)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = cam_rot @ Quaternion((0, 0, 1), math.radians(c.get("roll", 0.0)))   # roll in the card plane: still parallel to the lens
    if c.get("flip"): o.scale.x = -1
    o.visible_glossy = True
print("cards %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- fx
for f in sh.get("fx", []):
    name, _, args = f.partition(":"); v = [float(t) for t in args.split(",")] if args else []
    if name == "salt_stream":
        tail = W["tail"]; sa = W["a"]["salt"]; tgt = Vector((sa.x, sa.y, sa.z + 0.45))
        def pour(r, tail=tail, tgt=tgt):
            t = r.random() ** 0.8; p = tail.lerp(tgt, t); p.z = tail.z + (tgt.z - tail.z) * t - 0.4 * t * t
            return (p.x + r.gauss(0, 0.3), p.y + r.gauss(0, 0.05 + 0.1 * t), p.z + r.gauss(0, 0.03 + 0.04 * t))
        S.grains("salt_pour", pour, 45000, (0.0025, 0.008), 4)
        # the avalanche spills off the pile toward the lens: a fan of grains skittering over the dirt
        cl = Vector((cam.location.x, cam.location.y, 0)); toward = (cl - Vector((sa.x, sa.y, 0))).normalized()
        def spill(r, sa=sa, toward=toward):
            t = r.random() ** 1.8; d = 0.8 + 0.9 * t; side = Vector((-toward.y, toward.x, 0)) * r.gauss(0, 0.2 + 0.35 * t)
            p = Vector((sa.x, sa.y, 0)) + toward * d + side
            return (p.x, p.y, gz(p.x, p.y) + abs(r.gauss(0, 0.04 + 0.08 * (1 - t))))
        S.grains("salt_spill", spill, 5000, (0.003, 0.009), 6)
        S.mist(((tail.x + tgt.x) / 2, (tail.y + tgt.y) / 2 + 0.3, tgt.z + 0.3), (2.2, 1.8, 1.4), 0.5, 1.2, color="#fff4e8", scale=1.6, aniso=0.5, name="salt_dust")
    elif name == "splash":
        S.splash((v[0], v[1], -0.55), v[2], n=int(900 * v[2]), seed=int(abs(v[0]) * 10 + v[1]))
    elif name == "bucket_tip":
        bx_, by_ = (v[0], v[1]) if v else (2.2, 3.3)
        r = S.bucket((bx_, by_, gz(bx_, by_)), 1.2); r.rotation_euler = (1.3, 0, 1.2); r.location.z += 0.16
    elif name == "coins_fg":
        rr = random.Random(3); cm = S.flat_mat("gold", "#d8a83a", 0.25, metal=1.0)
        import bmesh
        for k in range(9):
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.012, depth=0.0025, location=(-1.25 + rr.uniform(-0.05, 0.05), -0.62 + rr.uniform(-0.05, 0.05), 2.68 + k * 0.0026))
            bpy.context.active_object.data.materials.append(cm)
    elif name == "flying_bills":   # x,y,z, spread x,y,z, n
        S.flying_bills((v[0], v[1], v[2]), (v[3], v[4], v[5]), int(v[6]), seed=int(abs(v[0] * 13 + v[1] * 7)) + 1)
    elif name == "splash_at":   # x,y,size on the ground (the flood)
        S.splash((v[0], v[1], gz(v[0], v[1]) + 0.2), v[2], n=int(900 * v[2]), seed=int(abs(v[0]) * 10 + v[1]))
    elif name == "flying_hat":   # x,y,z: the buyer's top hat sailing off, tumbling
        hat = S.P.MB(); S.P.lathe(hat, [(0, 0.0), (0.2, 0.0), (0.2, 0.012), (0.115, 0.016), (0.11, 0.02), (0.1, 0.2), (0.105, 0.205), (0.0, 0.205)], 32)
        o = hat.build("fly_hat", [S.flat_mat("hat_black", "#18161c", 0.4, coat=0.4)], None); o.location = (v[0], v[1], v[2]); o.rotation_euler = (0.9, -0.5, 0.4)
        TC.add_ink(o, 0.008)
    elif name == "floating_hat":
        hat = S.P.MB(); S.P.lathe(hat, [(0, 0.0), (0.2, 0.0), (0.2, 0.012), (0.115, 0.016), (0.11, 0.02), (0.1, 0.2), (0.105, 0.205), (0.0, 0.205)], 32)
        o = hat.build("float_hat", [S.flat_mat("hat_black", "#18161c", 0.4, coat=0.4)], None); o.location = (v[0], v[1], gz(v[0], v[1]) + 0.07); o.rotation_euler = (0.25, 0.1, 0)
        TC.add_ink(o, 0.008)

# ---------------------------------------------------------------- render
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sc.render.filepath = OUT
print("render start %.1fs" % (time.time() - t0), flush=True)
bpy.ops.render.render(write_still=True)
print("DONE shot %d -> %s in %.1fs" % (N, OUT, time.time() - t0), flush=True)
