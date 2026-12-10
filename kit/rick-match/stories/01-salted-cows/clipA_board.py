"""Clip A storyboard stills (2026-12-02): the locked aerial at sunset (1a set) and at night (1b set), the same
composition, with the giant salt mounds and the herd standing around them. Opens saved sets (no rebuild).
blender -b -y --factory-startup -P clipA_board.py -- --set dbg/cache/X.blend --out DIR --tag sunset|night [--mound 1.0]"""
import bpy, os, sys, math, random, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
a = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(arg("--out")); os.makedirs(OUT, exist_ok=True); TAG = arg("--tag", "x"); MK = float(arg("--mound", "1.0"))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(arg("--set")))
import sets as S
sc = bpy.context.scene
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = True
sc.cycles.device = "GPU"; sc.cycles.samples = int(arg("--spp", "24")); sc.render.resolution_percentage = int(arg("--pct", "50"))
gz = S.corral_gz

# the giant mounds (shared by both layers: same spots, same seeds; MK scales them as the night goes)
MOUNDS = [(-1.0, 11.5, 3.4, 2.8, 41), (7.5, 7.0, 2.7, 2.2, 42), (-9.5, 8.0, 2.8, 2.3, 43)]
for i, (x, y, r, h, sd) in enumerate(MOUNDS):
    rm = random.Random(sd)
    for j, (dx, dy, kr, kh) in enumerate(((0, 0, 1.0, 1.0), (0.45, -0.35, 0.62, 0.55), (-0.5, -0.1, 0.55, 0.45))):
        ox, oy = x + dx * r, y + dy * r
        o = S.salt_pile((0, 0, -0.05), r * kr, h * kh, seed=sd * 10 + j, name="mound%d_%d" % (i, j)); o.location = (ox, oy, gz(ox, oy) - 0.08)
        o.scale = (MK ** 0.5, MK ** 0.5, MK); o.rotation_euler = (0, 0, rm.uniform(0, 6.28))
# the herd: every instanced cow moves to a ring round the nearest mound, head in, licking distance
inst = sorted([o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")], key=lambda o: o.name)
rr = random.Random(7); slots = []
for (x, y, r, h, sd) in MOUNDS:
    n = int(round(2 * math.pi * (r * MK ** 0.5 + 1.3) / 1.25))
    for k in range(n): slots.append((x, y, r * MK ** 0.5 + 1.25 + rr.uniform(-0.15, 0.25), 2 * math.pi * k / n + rr.uniform(-0.12, 0.12)))
rr.shuffle(slots)
# no interpenetration: each cow is a segment from 1.0 m behind its origin to 1.9 m ahead (head at +x); keep 0.85 m apart
def seg(px, py, yaw): f = Vector((math.cos(yaw), math.sin(yaw), 0)); o_ = Vector((px, py, 0)); return [o_ + f * (-1.0 + 2.9 * i / 6) for i in range(7)]
placed = []; ci = iter(inst)
for (x, y, rad, th) in slots:
    px, py = x + rad * math.cos(th), y + rad * math.sin(th); yaw = math.atan2(y - py, x - px); sg = seg(px, py, yaw)
    if any(min((p - q).length for p in sg for q in s2) < 0.85 for s2 in placed): continue
    tail = sg[0]
    if any(math.hypot(tail.x - mx, tail.y - my) < mr * MK ** 0.5 + 0.3 for (mx, my, mr, _h, _s) in MOUNDS): continue   # rump not in another mound
    o = next(ci, None)
    if o is None: break
    o.location = (px, py, gz(px, py)); o.rotation_euler = (0, 0, yaw); placed.append(sg)
for o in ci: o.hide_render = True
print("BOARD %d cows placed of %d (%d slots)" % (len(placed), len(inst), len(slots)), flush=True)
cam = sc.camera or bpy.data.objects.get("cam")
if cam is None: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
if cam.animation_data: cam.animation_data_clear()
if cam.data.animation_data: cam.data.animation_data_clear()
cam.rotation_mode = "QUATERNION"; cam.data.dof.use_dof = False; cam.data.clip_end = 5000
for nm, loc, at, lens in (("aerial", (0.5, -17.0, 14.0), (-0.5, 9.0, 5.5), 22.0),):
    cam.location = Vector(loc); cam.rotation_quaternion = (Vector(at) - cam.location).to_track_quat("-Z", "Y"); cam.data.lens = lens
    bpy.context.view_layer.update()
    R_ = cam.matrix_world.to_3x3(); tv = 18.0 / lens; th = tv * 9 / 16   # portrait, sensor fit AUTO = height
    def sky_pt(u, v, dist):   # u, v in 0..1 screen coords -> a world point dist m out along that ray
        d = (R_ @ Vector(((u - 0.5) * 2 * th, (v - 0.5) * 2 * tv, -1.0))).normalized(); return cam.location + d * dist
    md = bpy.data.objects.get("moon_disc")
    if md: md.location = sky_pt(float(arg("--moonu", "0.72")), float(arg("--moonv", "0.86")), 640.0)
    if TAG == "night":   # moonlit clouds: sprite cards far out, square to the lens
        for k, (sp, u, v, w_) in enumerate((("cloud_A.png", 0.25, 0.80, 260), ("cloud_B.png", 0.62, 0.92, 200), ("cloud_C.png", 0.40, 0.70, 170), ("cloud_D.png", 0.85, 0.74, 190))):
            img = bpy.data.images.load(os.path.join(ROOT, "sprites", sp)); ar = img.size[1] / img.size[0]
            me = bpy.data.meshes.new("cloud%d" % k); hw, hh = w_ / 2, w_ * ar / 2
            me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new()
            for li, uv in zip(me.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))): li.uv = uv
            mt = bpy.data.materials.new("cloudmat%d" % k); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
            ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial"); em.inputs["Strength"].default_value = float(arg("--cloudk", "0.9"))
            nt.links.new(ti.outputs["Color"], em.inputs["Color"]); nt.links.new(ti.outputs["Alpha"], mx.inputs["Fac"])
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
            me.materials.append(mt); o = bpy.data.objects.new("cloud%d" % k, me); sc.collection.objects.link(o)
            o.location = sky_pt(u, v, 560.0); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = cam.matrix_world.to_quaternion()
            o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    sc.render.filepath = os.path.join(OUT, "%s_%s_m%.2f.png" % (TAG, nm, MK)); t = time.time()
    bpy.ops.render.render(write_still=True); print("BOARD %s %.1fs" % (nm, time.time() - t), flush=True)
