"""cow motion proof: three cows (skinny walk, normal walk, bloated gallop) moving across the ground with
feet planted (body speed measured from the IK foot targets), camera tracking alongside at eye level.
blender -b --factory-startup -P cow_motion.py -- OUTDIR [samples] [frames]"""
import bpy, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon_cow as TC
a = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(a[0]); SPP = int(a[1]) if len(a) > 1 else 24; NF = int(a[2]) if len(a) > 2 else 72
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = True
sc.cycles.samples = SPP; sc.cycles.seed = 0; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = False
sc.render.use_motion_blur = False
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = NF
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(TC.ROOT, "assets", "dl_hdri", "kloofendal_48d_partly_cloudy_puresky_4k.hdr"))
nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 0.7
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 4.5; sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); sun.data.color = TC.lin("#fff0d8")[:3]
bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.active_object
gm = bpy.data.materials.new("ground"); gm.use_nodes = True; gn = gm.node_tree.nodes; gb = gn["Principled BSDF"]
ns = gn.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.2; ns.inputs["Detail"].default_value = 6
cr = gn.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = TC.lin("#a9894f"); cr.color_ramp.elements[1].color = TC.lin("#7f9a45")
gm.node_tree.links.new(ns.outputs["Fac"], cr.inputs[0]); gm.node_tree.links.new(cr.outputs[0], gb.inputs["Base Color"]); gb.inputs["Roughness"].default_value = 0.95
g.data.materials.append(gm)
# fence posts as a speed reference
for k in range(40):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-12 + k * 1.6, 3.2, 0.5)); p = bpy.context.active_object; p.scale = (0.08, 0.08, 0.5)


def foot_speed(arm, act_name):
    """metres per frame the body must travel so the planted IK foot target stays still in the world"""
    act = bpy.data.actions.get(act_name); ad = arm.animation_data; ad.action = act
    if getattr(ad, "action_slot", None) is None and len(getattr(act, "slots", [])): ad.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); best = 0.0
    for fb in ("FF.L", "FFB.L"):
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); pts.append(arm.matrix_world @ arm.pose.bones[fb].head)
        zmin = min(p.z for p in pts)
        for i in range(len(pts) - 1):
            if pts[i].z < zmin + 0.03 and pts[i + 1].z < zmin + 0.03:
                best = max(best, pts[i].x - pts[i + 1].x)
    return best


cows = [dict(seed=6, y=0.0, x0=-5.5, act="Walk", skinny=1.0, tongue=1.0),
        dict(seed=8, y=1.6, x0=-7.5, act="Walk", skinny=0.0),
        dict(seed=7, y=-1.6, x0=-11.0, act="Gallop", bloat=0.8, tongue=0.6)]
arms = []
for c in cows:
    arm = TC.make_cow(seed=c["seed"], at=(c["x0"], c["y"], 0), yaw=0.0, action=c["act"], frame=1,
                      skinny=c.get("skinny", 0.0), bloat=c.get("bloat", 0.0), tongue=c.get("tongue", 0.0))
    top = arm
    while top.parent: top = top.parent
    v = foot_speed(arm, c["act"]); print("SPEED", c["act"], v)
    ad = arm.animation_data; act = bpy.data.actions.get(c["act"]); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    tr = ad.nla_tracks.new(); st = tr.strips.new("cyc", 1, act)
    st.repeat = math.ceil(NF / max(1.0, act.frame_range[1] - act.frame_range[0])) + 1
    x0 = top.location.x
    top.location.x = x0; top.keyframe_insert("location", index=0, frame=1)
    top.location.x = x0 + v * (NF - 1); top.keyframe_insert("location", index=0, frame=NF)
    for fc in (top.animation_data.action.fcurves if hasattr(top.animation_data.action, "fcurves") else []):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    try:
        for lay in top.animation_data.action.layers:
            for strip in lay.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    except AttributeError:
        pass
    arms.append((arm, top, v))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 32
# camera tracks the skinny walker, eye level, slightly down
for f in (1, NF):
    sc.frame_set(f); tx = arms[0][1].matrix_world.translation.x + 0.6
    cam.location = (tx, -8.5, 1.7); tgt = Vector((tx, 0.0, 0.85))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
try:
    for lay in cam.animation_data.action.layers:
        for strip in lay.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
except AttributeError:
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
sc.render.filepath = os.path.join(OUT, "f####")
bpy.ops.render.render(animation=True)
print("WROTE", OUT)
