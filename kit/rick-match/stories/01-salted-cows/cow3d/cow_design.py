"""cow design check: one cow in three views (front, 3/4, side) + options from env:
COW_SKINNY (0..1), COW_TONGUE (0..1), COW_ACTION, COW_FRAME, COW_HEADCAM=1 (close on the heads)
blender -b --factory-startup -P cow_design.py -- OUT.png [samples]"""
import bpy, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon_cow as TC
a = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(a[0]); SPP = int(a[1]) if len(a) > 1 else 64
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = True
sc.cycles.samples = SPP; sc.cycles.seed = 0; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(TC.ROOT, "assets", "dl_hdri", "kloofendal_48d_partly_cloudy_puresky_4k.hdr"))
nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 0.7
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 4.5; sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); sun.data.color = TC.lin("#fff0d8")[:3]
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.active_object
gm = bpy.data.materials.new("ground"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Base Color"].default_value = TC.lin("#b89a6a"); gb.inputs["Roughness"].default_value = 0.95
g.data.materials.append(gm)
sk = float(os.environ.get("COW_SKINNY", "0")); tg = float(os.environ.get("COW_TONGUE", "0"))
act = os.environ.get("COW_ACTION", "Idle"); fr = int(os.environ.get("COW_FRAME", "10")); seed = int(os.environ.get("COW_SEED", "6"))
cows = [dict(at=(-3.2, 0, 0), yaw=-math.pi / 2), dict(at=(0.0, 0, 0), yaw=-math.pi / 4 - math.pi / 2 + math.pi / 4 - 0.6), dict(at=(3.4, 0, 0), yaw=0.0)]
arms = []
for k, c in enumerate(cows):
    arm = TC.make_cow(seed=seed + (k if os.environ.get("COW_VARY") else 0), at=c["at"], yaw=c["yaw"], action=act, frame=fr, skinny=sk, tongue=tg)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action_extrapolation = "HOLD"; t = ad.nla_tracks.new(); st = t.strips.new("p", 1, ac); ad.action = None
        st.action_frame_start = st.action_frame_end = fr; st.frame_end = 400
    arms.append(arm)
sc.frame_set(1)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
if os.environ.get("COW_HEADCAM") == "1":
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    cam.location = (0.0, -7.2, 1.55); tgt = Vector((0.0, 0, 1.25)); cam.data.lens = 60
else:
    cam.location = (0.0, -10.5, 1.7); tgt = Vector((0.0, 0, 0.9)); cam.data.lens = 35
d = tgt - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("WROTE", OUT)
