"""Self-contained Rick-style smoke-test & 20-runner benchmark shot using the kit's real Blender modules.

Uses sets.render_settings, sets.sun, sets.bounce_fill, sets.key_from_sun, sets.one_shadow_check,
shotlib.EaseCam, and rig/toonrig.Toon + paint_faces + render_mblur, with bundled character parts
(rig/parts/he and rig/parts/buyer) and procedural ground/sky (zero external downloads needed).

CLI matches standard anim_rX_<slot>.py section scripts:
  blender -b -y --factory-startup -P ci/smoke_scene.py -- --out DIR [--samples 4] [--pct 25]
          [--nf 40] [--frames 1-40 | a,b,c] [--simonly] [--facesonly] [--cpu]
"""
import math
import os
import sys
import time
import bpy
from mathutils import Vector

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RM = os.path.join(REPO, "kit", "rick-match")
STORY01 = os.path.join(RM, "stories", "01-salted-cows")
for p in (STORY01, RM, os.path.join(RM, "kit2"), os.path.join(STORY01, "rig")):
    if p not in sys.path:
        sys.path.insert(0, p)

import sets as S
import shotlib as SL
import toonrig as TR

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(k, d=None):
    return a[a.index(k) + 1] if k in a else d


NF = int(arg("--nf", "40"))
OUT = os.path.abspath(arg("--out", os.path.join(REPO, "dbg_smoke")))
SPP = int(arg("--samples", "4"))
PCT = int(arg("--pct", "25"))
fr = arg("--frames", "1-%d" % NF)
FRAMES = [
    f
    for part in fr.split(",")
    for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])
]
t0 = time.time()


def log(*msg):
    print("[smoke %.1fs]" % (time.time() - t0), *msg, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
sc.render.fps = 24
sc.frame_start = 1
sc.frame_end = NF
sc.render.use_persistent_data = True
if "--cpu" in a:
    sc.cycles.device = "CPU"

# Sky background (soft daytime blue gradient so flat-area boil & lighting read realistically)
world = bpy.data.worlds.new("smoke_world")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.36, 0.56, 0.85, 1.0)
bg.inputs["Strength"].default_value = 0.85
wo = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs[0], wo.inputs["Surface"])

# Textured procedural ground plane + backdrop props
bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=40.0, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "smoke_ground"
gmat = bpy.data.materials.new("smoke_ground_mat")
gmat.use_nodes = True
gn = gmat.node_tree.nodes
gl = gmat.node_tree.links
bsdf = gn.get("Principled BSDF")
noise = gn.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 14.0
noise.inputs["Detail"].default_value = 6.0
ramp = gn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.18, 0.14, 0.09, 1.0)
ramp.color_ramp.elements[1].color = (0.30, 0.25, 0.15, 1.0)
gl.new(noise.outputs["Fac"], ramp.inputs["Fac"])
gl.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.88
ground.data.materials.append(gmat)

# Lighting: ONE hard sun key + opposite soft bounce fill (enforced by sets.one_shadow_check)
sun_key = S.sun(az=-52.0, el=34.0, energy=8.2, color="#fff3e0", angle=S.KEY_ANGLE, name="sun_key", shadow=True)
S.bounce_fill(sun_key, frac=0.4)
key_empty = S.key_from_sun(sun_key)
assert S.one_shadow_check(), "Smoke scene violated single-shadow light rule"

# Camera: EaseCam move -> land -> hold (eye-level 1.7m, vertical 9:16 framing)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "AUTO"
cam.data.sensor_width = 36.0
cam.rotation_mode = "QUATERNION"
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 7
cam.data.dof.aperture_fstop = 4.0

mid_f = max(2, int(round(NF * 0.65)))
PATH = SL.EaseCam([
    (1, Vector((0.15, -5.6, 1.72)), Vector((0.0, 0.0, 1.22)), 38.0),
    (mid_f, Vector((-0.10, -4.2, 1.68)), Vector((-0.15, 0.0, 1.28)), 42.0),
    (NF, Vector((-0.10, -4.2, 1.68)), Vector((-0.15, 0.0, 1.28)), 42.0),
])

for f in range(1, NF + 1):
    sc.frame_set(f)
    loc, at, lens = PATH.at(f)
    cam.location = loc
    cam.rotation_quaternion = (at - loc).to_track_quat("-Z", "Y")
    cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.5, (at - loc).length)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)

# Cast: two flat 2D character cards facing camera + casting real upright shadows
he = TR.Toon("he", "he", 1.85, key_empty, cam, seed=1, root=lambda f_: Vector((-0.42, 0.0, 0.0)))
buyer = TR.Toon("buyer", "buyer", 1.82, key_empty, cam, seed=2, root=lambda f_: Vector((0.52, 0.35, 0.0)))
TOONS = [he, buyer]

he.key(1, lean=-2.0, mo_smile=0.25, mo_open=0.05, aRx=0.55, aRy=1.8, fR=1.0)
he.key(max(2, NF // 2), lean=4.5, hop=0.06, mo_smile=0.85, mo_open=0.55, aRx=0.82, aRy=2.95, fR=1.0)
he.key(NF, lean=1.5, hop=0.0, mo_smile=0.65, mo_open=0.15, aRx=0.62, aRy=2.25, fR=1.0)

buyer.key(1, dir=-1.0, turn=0.25, brow=-0.3, mo_smile=-0.1)
buyer.key(max(2, NF // 2), dir=-1.0, turn=0.35, lean=-3.0, brow=0.4, eo=0.95, mo_open=0.35)
buyer.key(NF, dir=-1.0, turn=0.3, lean=-1.5, brow=0.2, eo=0.85, mo_open=0.05)

all_frames = list(range(1, NF + 1))
for t_ in TOONS:
    t_.solve(all_frames)

if "--simonly" in a:
    log("SIMONLY done")
    sys.exit(0)

FACEPNG = TR.paint_faces(TOONS, all_frames)
log("faces painted (%d entries)" % len(FACEPNG))
if "--facesonly" in a:
    log("FACESONLY done")
    sys.exit(0)

os.makedirs(OUT, exist_ok=True)


def pose_all(f_, sub):
    fi = max(1, min(NF, int(round(f_))))
    for t_ in TOONS:
        t_.pose(f_, FACEPNG[(t_.name, fi)], sub)
    bpy.context.view_layer.update()


for f in FRAMES:
    sc.frame_set(f)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, (0.0,), SPP, None)
    log("rendered frame %d/%d" % (f, NF))

log("DONE")
