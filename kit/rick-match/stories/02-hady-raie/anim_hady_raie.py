"""The Eye and the Road — 24-shot vertical short, 39.73 s / 954 frames.

Usage: blender -b -y --factory-startup -P anim_hady_raie.py -- --out DIR
       [--samples N] [--pct N] [--frames 1-954|1,24] [--simonly]
       [--facesonly] [--nocache] [--cpu]

The 24 compositions and cuts follow hady-raie-storyboard-proposal.md exactly.
The car continues through every gap; the tree never moves or collides with it.
"""
import math
import os
import random
import sys
import time

import bpy
from bpy_extras import anim_utils
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
RM = os.path.join(REPO, "kit", "rick-match")
STORY01 = os.path.join(RM, "stories", "01-salted-cows")
for _p in (HERE, os.path.join(HERE, "rig"), STORY01, RM, os.path.join(RM, "kit2"), os.path.join(STORY01, "rig")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Prefer this story's Arabic mouth shapes when the shared rig imports lipsync.
sys.path.insert(0, os.path.join(HERE, "rig"))
from motion_model import frame_at, hermite_value, shot_index, smoothstep
import sets as S
import toonrig as TR

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default

FPS = 24
NF = int(arg("--nf", "954"))
if "--nf" not in ARGS and NF != 954:
    raise ValueError("This production is locked to 954 frames unless --nf is explicitly supplied")
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "frames")))
SPP = int(arg("--samples", "24"))
PCT = int(arg("--pct", "100"))
FR_SPEC = arg("--frames", "1-%d" % NF)
FRAMES = []
for _part in FR_SPEC.split(","):
    if "-" in _part:
        _lo, _hi = (int(x) for x in _part.split("-", 1))
        FRAMES.extend(range(_lo, _hi + 1))
    else:
        FRAMES.append(int(_part))
if any(f < 1 or f > NF for f in FRAMES):
    raise ValueError("--frames must be within 1..%d" % NF)

# Storyboard timestamps in seconds. Each cut is the first frame at/after its
# approved in-point; composition index is therefore stable on every shard.
SHOT_TIMES = [
    (0.02, 0.84), (0.84, 1.70), (1.99, 2.83), (2.83, 3.93),
    (4.19, 6.39), (6.39, 7.67), (7.99, 10.20), (10.53, 12.31),
    (12.55, 13.79), (13.93, 15.74), (15.74, 17.07), (17.40, 19.54),
    (19.72, 21.89), (22.16, 23.70), (23.70, 24.78), (25.30, 27.14),
    (27.44, 29.12), (29.38, 30.98), (31.38, 31.84), (32.05, 33.62),
    (33.80, 35.72), (35.96, 36.73), (36.98, 38.49), (38.64, 39.73),
]

# Twenty-four storyboard-specific compositions. Camera coordinates and targets are
# expressed relative to the moving car unless a shot explicitly targets the fixed tree.
# (camera offset, target offset, lens, target_tree, overhead)
CAM = [
	 ((-3.5,7.6,3.5),(0,0.1,0.9),30,False,False),       # 1 front tracking, full car and road
	 ((-5.8,-8.2,5.7),(0,3.5,0.8),30,False,False),      # 2 road reveal
	 ((-0.8,3.8,2.0),(2.7,15.8,3.2),44,True,False),     # 3 driver-facing tree reveal
	 ((-3.0,2.0,2.10),(-.43,.05,1.72),48,False,False),   # 4 side three-quarter face, safe margin
	 ((-4.0,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 5 hands and steering wheel
	 ((-2.8,1.9,2.20),(-.43,.04,1.75),50,False,False),   # 6 eyes, not extreme crop
	 ((-2.8,4.8,2.75),(2.7,15.8,3.1),42,True,False),    # 7 shoulder/tree relation
	 ((-1.4,7.0,2.1),(2.7,15.8,3.1),38,True,False),    # 8 tree grows ahead
	 ((-3.5,2.0,2.35),(-.43,.05,1.68),46,False,False),    # 9 driver profile, clear of body
	 ((-4.0,2.8,2.3),(-.43,.25,1.35),42,False,False),   # 10 eyes-to-wheel insert
	 ((-3.8,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 11 readable steering wheel
	 ((0,-2.0,11.5),(0,3.5,0),36,False,True),           # 12 overhead relation
	 ((-1.8,5.8,2.6),(2.7,15.8,3.0),46,True,False),     # 13 fixation / threat
	 ((-3.2,5.5,2.9),(-.47,.36,1.10),42,False,False),   # 14 shoulder-to-hands
	 ((0,-2.0,10.5),(0,3.5,0),40,False,True),           # 15 path bends away
	 ((-6.2,-9.0,6.0),(0,3.5,0.8),30,False,False),      # 16 exception wide
	 ((-1.6,6.8,2.1),(2.7,15.8,3.0),40,True,False),     # 17 danger returns
	 ((-4.1,2.8,2.35),(-.43,.20,1.55),42,False,False),  # 18 eye + hand composition
	 ((-3.0,2.0,2.10),(-.43,.05,1.72),48,False,False),   # 19 calm face
	 ((-3.0,2.0,2.10),(-.43,.05,1.68),48,False,False),   # 20 eyes leave tree
	 ((-0.8,5.2,2.0),(0,12,.8),38,False,False),         # 21 road POV open lane
	 ((-3.8,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 22 relaxed hands
	 ((-6.0,-8.7,6.2),(0,3.5,.8),30,False,False),       # 23 wide safe path
	 ((-3.6,7.8,3.7),(0,0.1,.9),30,False,False),         # 24 opening echo into clear road
]

random.seed(240954)
t0 = time.time()
def log(*x):
    print("[hady %.1fs]" % (time.time()-t0), *x, flush=True)

def mat(name, color, rough=0.7, metallic=0.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metallic
    return m

def assign(obj, material):
    obj.data.materials.append(material); return obj

def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o,material)
    if bevel:
        b=o.modifiers.new("soft hand-shaped edges","BEVEL"); b.width=bevel; b.segments=3
        o.modifiers.new("weighted corner normals","WEIGHTED_NORMAL")
    return o

def uv(name, loc, scale, material, seg=24, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; assign(o,material)
    bpy.ops.object.shade_smooth(); return o

def action_fcurves(obj):
    """Return F-curves across Blender 4/5 action layouts without assuming a slot."""
    ad = getattr(obj, "animation_data", None)
    action = getattr(ad, "action", None) if ad else None
    if not action:
        return []
    slot = getattr(ad, "action_slot", None)
    if slot is not None:
        try:
            bag = anim_utils.action_get_channelbag_for_slot(action, slot)
            if bag is not None:
                return list(bag.fcurves)
        except (AttributeError, TypeError, RuntimeError):
            pass
    try:  # Blender <= 4.x legacy actions
        return list(action.fcurves)
    except (AttributeError, TypeError, RuntimeError):
        return []

def key_linear(obj, data_path, frames, values, index=None):
    for f,v in zip(frames,values):
        if index is None:
            setattr(obj,data_path,v)
            obj.keyframe_insert(data_path,frame=f)
        else:
            getattr(obj,data_path)[index]=v
            obj.keyframe_insert(data_path,frame=f,index=index)
    if obj.animation_data and obj.animation_data.action:
        for fc in action_fcurves(obj):
            for kp in fc.keyframe_points:
                kp.interpolation="BEZIER"; kp.handle_left_type="AUTO_CLAMPED"; kp.handle_right_type="AUTO_CLAMPED"

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc=bpy.context.scene; sc.render.resolution_percentage=PCT; sc.render.fps=FPS
sc.frame_start=1; sc.frame_end=NF; sc.render.use_persistent_data=True
if "--cpu" in ARGS: sc.cycles.device="CPU"

# Blender 5.3 renamed Nishita to SINGLE_SCATTERING. Pick the available
# physically based variant without assigning an unsupported enum. Match sets.sky:
# clamp the world-lighting branch so the sky's bright disc cannot wash out the set;
# keep a separately controlled camera sky and the single key-light shadow direction.
world=bpy.data.worlds.new("clouded cobalt daylight sky"); sc.world=world; world.use_nodes=True
world.node_tree.nodes.clear(); sky=world.node_tree.nodes.new("ShaderNodeTexSky")
_sky_types = {item.identifier for item in sky.bl_rna.properties["sky_type"].enum_items}
sky.sky_type = "NISHITA" if "NISHITA" in _sky_types else "SINGLE_SCATTERING"
for _name, _value in (("sun_elevation", math.radians(38)), ("sun_rotation", math.radians(130)),
                      ("air_density", 1.0), ("dust_density", 1.2), ("ozone_density", 1.0)):
    if hasattr(sky, _name): setattr(sky, _name, _value)
bg=world.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value=0.85
clamp=world.node_tree.nodes.new("ShaderNodeVectorMath"); clamp.operation="MINIMUM"
clamp.inputs[1].default_value=(3.0,3.0,3.0); world.node_tree.links.new(sky.outputs["Color"],clamp.inputs[0]); world.node_tree.links.new(clamp.outputs[0],bg.inputs["Color"])
# Camera-only sky: a warm pale horizon, cooler upper atmosphere, and broad procedural cloud variation.
# The existing Nishita branch remains the lighting source (clamped above) and keeps the same one-shadow rig.
_texcoord=world.node_tree.nodes.new("ShaderNodeTexCoord")
_sep=world.node_tree.nodes.new("ShaderNodeSeparateXYZ")
world.node_tree.links.new(_texcoord.outputs["Generated"],_sep.inputs[0])
_grad=world.node_tree.nodes.new("ShaderNodeValToRGB")
_grad.color_ramp.elements[0].position=0.0; _grad.color_ramp.elements[0].color=(0.66,0.80,0.70,1)
_grad.color_ramp.elements[1].position=1.0; _grad.color_ramp.elements[1].color=(0.25,0.54,0.70,1)
_e=_grad.color_ramp.elements.new(0.24); _e.color=(0.91,0.87,0.71,1)
_e=_grad.color_ramp.elements.new(0.52); _e.color=(0.58,0.77,0.81,1)
world.node_tree.links.new(_sep.outputs["Z"],_grad.inputs["Fac"])
_cloud=world.node_tree.nodes.new("ShaderNodeTexNoise"); _cloud.inputs["Scale"].default_value=5.0
_cloud.inputs["Detail"].default_value=3.0; _cloud.inputs["Roughness"].default_value=0.68
world.node_tree.links.new(_texcoord.outputs["Generated"],_cloud.inputs["Vector"])
_cloudr=world.node_tree.nodes.new("ShaderNodeValToRGB")
_cloudr.color_ramp.elements[0].position=0.40; _cloudr.color_ramp.elements[0].color=(0.72,0.78,0.79,1)
_cloudr.color_ramp.elements[1].position=0.68; _cloudr.color_ramp.elements[1].color=(1.0,1.0,1.0,1)
world.node_tree.links.new(_cloud.outputs["Fac"],_cloudr.inputs["Fac"])
_sky_mix=world.node_tree.nodes.new("ShaderNodeMixRGB"); _sky_mix.blend_type="MULTIPLY"; _sky_mix.inputs[0].default_value=0.24
world.node_tree.links.new(_grad.outputs["Color"],_sky_mix.inputs[1]); world.node_tree.links.new(_cloudr.outputs["Color"],_sky_mix.inputs[2])
camera_bg=world.node_tree.nodes.new("ShaderNodeBackground"); camera_bg.inputs["Strength"].default_value=0.85
world.node_tree.links.new(_sky_mix.outputs["Color"],camera_bg.inputs["Color"])
light_path=world.node_tree.nodes.new("ShaderNodeLightPath"); world_mix=world.node_tree.nodes.new("ShaderNodeMixShader")
world.node_tree.links.new(light_path.outputs["Is Camera Ray"],world_mix.inputs[0]); world.node_tree.links.new(bg.outputs[0],world_mix.inputs[1]); world.node_tree.links.new(camera_bg.outputs[0],world_mix.inputs[2])
out=world.node_tree.nodes.new("ShaderNodeOutputWorld"); world.node_tree.links.new(world_mix.outputs[0],out.inputs["Surface"])
# Sun and broad, weak bounce satisfy the repo's one-shadow check.
sun=S.sun(az=-50,el=38,energy=8.0,color="#fff2dc",angle=S.KEY_ANGLE,name="sun_key",shadow=True)
S.bounce_fill(sun,frac=0.4,color="#fff4e4"); key_empty=S.key_from_sun(sun)
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=0.0

# Road centered on x=0, stretching beyond all shot viewpoints.
roadmat=mat("warm graphite road",(0.105,0.145,0.17),0.94)
grassmat=mat("fresh spring roadside",(0.23,0.48,0.21),0.96)
markmat=mat("sunlit ivory lane paint",(0.94,0.82,0.47),0.82)
hillmat=mat("distant teal hills",(0.20,0.40,0.47),0.98)
def procedural_surface(material, scale, bump_strength, bump_distance):
    """Deterministic, asset-free, subtle surface breakup; no emission or lighting changes."""
    nt=material.node_tree; bs=nt.nodes.get("Principled BSDF")
    tex=nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value=scale
    tex.inputs["Detail"].default_value=3.0; tex.inputs["Roughness"].default_value=0.72
    coord=nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"],tex.inputs["Vector"])
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=0.22; ramp.color_ramp.elements[0].color=(0.58,0.62,0.63,1)
    ramp.color_ramp.elements[1].position=0.78; ramp.color_ramp.elements[1].color=(1.0,1.0,1.0,1)
    nt.links.new(tex.outputs["Fac"],ramp.inputs["Fac"])
    tint=nt.nodes.new("ShaderNodeMixRGB"); tint.blend_type="MULTIPLY"; tint.inputs[0].default_value=1.0
    tint.inputs[1].default_value=tuple(bs.inputs["Base Color"].default_value)
    nt.links.new(ramp.outputs["Color"],tint.inputs[2]); nt.links.new(tint.outputs["Color"],bs.inputs["Base Color"])
    bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=bump_strength
    bump.inputs["Distance"].default_value=bump_distance
    nt.links.new(tex.outputs["Fac"],bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
procedural_surface(roadmat,3.0,0.10,0.018)
procedural_surface(grassmat,2.0,0.12,0.025)
procedural_surface(hillmat,0.4,0.08,0.035)
road=cube("continuous road",(0,400,-0.18),(12,1000,0.35),roadmat,0.12)
shoulder=cube("continuous meadow",(0,400,-0.38),(180,1000,0.20),grassmat)
for y in range(-20,830,8): cube("lane dash %03d"%y,(0,y,-0.001),(0.14,3.2,0.025),markmat,0.04)
# Layered distant ridges: deterministic irregular profiles, softened with smooth shading.
# Their staggered heights and overlaps provide a varied horizon without introducing lights or shadows beyond the sun.
for side in (-1,1):
    for i in range(8):
        y=32+i*72; cx=side*(42+i*2.4); base=0.45+(i%3)*0.16
        width=32+(i%3)*7; depth=54
        verts=[]; faces=[]; n=32
        phase=(i*1.73+side*0.41)
        for row,(yy,fac) in enumerate(((y-depth/2,0.10),(y-depth*0.22,0.72),(y+depth*0.16,1.0),(y+depth/2,0.08))):
            for j in range(n+1):
                u=-1.0+2.0*j/n
                ridge=max(0.0,1.0-u*u)**0.72
                und=0.76+0.18*math.sin(j*0.61+phase)+0.08*math.sin(j*1.37+phase*1.9)
                z=base+fac*(5.2+(i%4)*1.25)*ridge*und
                verts.append((cx+u*width/2,yy,z))
        for r in range(3):
            for j in range(n):
                a=r*(n+1)+j; b=a+1; c=b+n+1; d=a+n+1
                faces.append((a,b,c,d))
        mesh=bpy.data.meshes.new("procedural rolling ridge mesh"); mesh.from_pydata(verts,[],faces); mesh.update()
        hill=bpy.data.objects.new("layered irregular distant ridge",mesh); sc.collection.objects.link(hill); assign(hill,hillmat)
        for poly in mesh.polygons: poly.use_smooth=True

# Rounded, readable compact: soft enamel, restrained highlights, real side-mounted wheels.
carroot=bpy.data.objects.new("animated compact car", None); sc.collection.objects.link(carroot)
bodymat=mat("matte turquoise automotive paint",(0.035,0.43,0.50),0.68,0.015)
trim=mat("charcoal rubber and trim",(0.025,0.033,0.047),0.82)
glass=mat("soft blue glass",(0.14,0.31,0.37),0.58,0.0)
glass_bs=glass.node_tree.nodes.get("Principled BSDF")
if "Transmission Weight" in glass_bs.inputs: glass_bs.inputs["Transmission Weight"].default_value=0.25
# A tinted but mostly clear window should not hide the seated character.
glass_bs.inputs["Alpha"].default_value=0.18
chrome=mat("muted brass accents",(0.65,0.43,0.20),0.72,0.08)
def parent_car(o):
    o.parent=carroot
    return o
parent_car(cube("rounded lower body",(0,0,0.58),(2.05,4.0,0.78),bodymat,0.32))
parent_car(cube("sculpted hood",(0,1.27,0.94),(1.88,1.36,0.22),bodymat,0.19))
parent_car(cube("front bumper",(0,1.98,0.47),(1.90,0.16,0.19),trim,0.07))
parent_car(cube("rear bumper",(0,-1.98,0.47),(1.90,0.16,0.19),trim,0.07))
# Open-sided cabin keeps the driver visible; roof and narrow pillars define its shape.
parent_car(cube("cabin roof",(0,-0.24,1.77),(1.72,1.95,0.17),bodymat,0.13))
for _x in (-0.78,0.78):
    for _y in (-1.08,0.59):
        parent_car(cube("slim cabin pillar",(_x,_y,1.34),(0.105,0.13,0.82),bodymat,0.05))
parent_car(cube("front windshield",(0,0.69,1.39),(1.46,0.025,0.59),glass,0.06))
parent_car(cube("rear window",(0,-1.18,1.39),(1.35,0.025,0.49),glass,0.06))
# Grille, lamps and mirrors provide a recognizable silhouette without gloss.
parent_car(cube("front grille",(0,2.073,0.66),(0.64,0.025,0.19),trim,0.045))
for x in (-0.63,0.63):
    parent_car(uv("warm headlamp",(x,2.045,0.72),(0.20,0.045,0.13),chrome))
    parent_car(uv("red tail lamp",(x,-2.045,0.70),(0.16,0.045,0.12),mat("tail lamp red",(0.62,0.075,0.055),0.72)))
    parent_car(cube("side mirror",(x*1.13,0.48,1.38),(0.16,0.24,0.10),trim,0.06))
wheels=[]
for x in (-1.035,1.035):
    for y in (-1.25,1.25):
        # A parent pivot spins about the vehicle's X axle; the tire retains its YZ plane.
        pivot=bpy.data.objects.new("wheel axle pivot",None); sc.collection.objects.link(pivot)
        pivot.location=(x,y,0.39); parent_car(pivot); wheels.append(pivot)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.34,minor_radius=0.135,major_segments=32,minor_segments=12,location=(0,0,0),rotation=(0,math.pi/2,0))
        w=bpy.context.object; w.name="side-mounted rolling tire"; assign(w,trim); w.parent=pivot
        hub=uv("inset brass hub",((0.145 if x>0 else -0.145),0,0),(0.052,0.19,0.19),chrome); hub.parent=pivot
# Steering wheel remains close to the driver's visible hands.
bpy.ops.mesh.primitive_torus_add(major_radius=0.25,minor_radius=0.04,major_segments=32,minor_segments=10,location=(-0.47,0.36,1.05),rotation=(math.pi/2,0,0))
steer=bpy.context.object; steer.name="steering wheel"; assign(steer,trim); parent_car(steer)

# Large roadside tree: tapered trunk, visible branch structure, and an irregular multi-lobed canopy.
bark=mat("cinnamon bark",(0.37,0.19,0.10),0.94)
leaf1=mat("leaf green",(0.19,0.53,0.22),0.90); leaf2=mat("sunlit leaf",(0.35,0.68,0.25),0.90)
# Tapered mesh trunk with slight lean; geometry only, no new lights.
_tree_x,_tree_y=2.7,15.8
_tverts=[(-0.34,-0.30,0), (0.34,-0.30,0), (0.34,0.30,0), (-0.34,0.30,0),
         (-0.25,-0.23,4.5),(0.25,-0.23,4.5),(0.25,0.23,4.5),(-0.25,0.23,4.5)]
_tfaces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
_tm=bpy.data.meshes.new("tapered tree trunk mesh"); _tm.from_pydata(_tverts,[],_tfaces); _tm.update()
trunk=bpy.data.objects.new("roadside tree tapered trunk",_tm); sc.collection.objects.link(trunk); trunk.location=(_tree_x,_tree_y,0); trunk.rotation_euler[1]=0.07; assign(trunk,bark)
# Forked branches visually break the single pole silhouette.
for i,(a,b,r) in enumerate([((0,0,2.35),(-1.05,0,4.35),0.16),((0,0,2.6),(1.12,0.10,4.55),0.15),((0,0,3.15),(-0.12,-0.10,5.25),0.13)]):
    p1=Vector((_tree_x+a[0],_tree_y+a[1],a[2])); p2=Vector((_tree_x+b[0],_tree_y+b[1],b[2])); vec=p2-p1
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=r,radius2=r*0.50,depth=vec.length,location=(p1+p2)*0.5)
    branch=bpy.context.object; branch.name="tree fork branch %d"%i; branch.rotation_mode="QUATERNION"; branch.rotation_quaternion=vec.to_track_quat("Z","Y"); assign(branch,bark)
# Clustered, slightly varied ellipsoidal foliage reads as a broad natural canopy, not a single sphere.
_canopy=[(-1.20,0.0,4.85,(1.55,1.16,1.28)),(0.70,0.12,4.95,(1.48,1.20,1.22)),
         (-0.20,-0.18,5.85,(1.45,1.24,1.37)),(-1.05,-0.05,6.12,(1.13,0.98,1.03)),
         (0.93,-0.16,6.18,(1.08,1.0,1.13)),(0.02,0.20,6.72,(0.92,0.86,0.92))]
for i,(dx,dy,dz,sz) in enumerate(_canopy):
    crown=uv("irregular leafy crown %d"%i,(_tree_x+dx,_tree_y+dy,dz),sz,leaf1 if i%3 else leaf2,24,16)
    # Seeded vertex perturbation adds gentle asymmetry without changing the animation.
    _rng=random.Random(430+i); mesh=crown.data
    for v in mesh.vertices:
        f=1.0+_rng.uniform(-0.055,0.055); v.co.x*=f; v.co.y*=f
    mesh.update()

# Camera and driver use the repository's genuine flat-to-camera Toon rig and bundled face art.
cam_data=bpy.data.cameras.new("editorial camera"); cam=bpy.data.objects.new("editorial camera",cam_data); sc.collection.objects.link(cam); sc.camera=cam
cam.rotation_mode="QUATERNION"; cam.data.sensor_fit="AUTO"; cam.data.sensor_width=36
cam.data.dof.use_dof=True; cam.data.dof.aperture_blades=7; cam.data.dof.aperture_fstop=4.0
cam.location=(0.0,-4.0,1.0); cam.rotation_quaternion=(Vector((0.0,2.0,0.8))-cam.location).to_track_quat("-Z","Y")

def path_value(frame, values):
    # One C1 spline drives car, driver world-root and camera follow.
    return hermite_value(frame, root_keys, values)

driver=TR.Toon("driver","he",1.12,key_empty,cam,seed=24,
               root=lambda f: Vector((path_value(f,root_x)-0.43,path_value(f,root_y)+0.02,0.56)))
# Hand-keyed eye, brow and steering performance, tied to the storyboard beats.
for f,vals in [
 (1,dict(eo=.92,ew=.55,brow=.0,brow_lift=.05,look=0,lean=1,mo_teeth=0.0,aLx=-.55,aLy=1.6,aRx=.45,aRy=1.6)),
 (frame_at(2.1),dict(eo=1.0,ew=1.0,brow=.48,brow_lift=.55,look=.35,lean=-3)),
 (frame_at(4.15),dict(eo=.96,ew=.82,brow=.7,brow_lift=.65,look=.25,lean=-6,aLx=-.65,aLy=1.5,aRx=.55,aRy=1.4)),
 (frame_at(7.9),dict(look=.8,brow=.4,lean=2)),
 (frame_at(13.8),dict(look=.72,lean=4,aRx=.68,aRy=1.15)),
 (frame_at(25.25),dict(eo=.85,ew=.42,brow=.0,brow_lift=.0,look=-.55,lean=0)),
 (frame_at(31.3),dict(eo=.88,ew=.45,brow=.12,brow_lift=.05,look=.15,lean=1)),
 (frame_at(32.0),dict(look=-.45,brow=-.12,brow_lift=.12,lean=-1)),
 (frame_at(35.9),dict(look=-.3,lean=0,aLx=-.48,aLy=1.6,aRx=.46,aRy=1.6)),
 (NF,dict(look=-.25,lean=0,eo=.85,ew=.4)),
]: driver.key(f,**vals)
WORDS=os.path.join(HERE,"voice","words.json")
AUDIO=os.path.join(HERE,"voice","voice.wav")
if os.path.isfile(WORDS):
    driver.speak([(0.0,39.73)],0.0,WORDS,AUDIO if os.path.isfile(AUDIO) else None,fps=FPS,nf=NF,gain=1.15)
# Small steering correction away from the tree; lateral car path is smooth and
# deliberately stays clear of the trunk. There is no impact or crash animation.
root_keys=[1,frame_at(10.5),frame_at(17.4),frame_at(24.0),frame_at(32.0),NF]
root_x=[0.0,0.15,0.35,0.45,-1.12,-1.18]
root_y=[0.0,2.9,5.1,7.0,9.2,14.7]
for _f in range(1,NF+1):
    _cx=path_value(_f,root_x); _cy=path_value(_f,root_y)
    assert math.hypot(_cx-2.7,_cy-15.8)>3.2, "car/tree clearance violated at frame %d"%_f
for _f in range(1,NF+1):
    carroot.location=(path_value(_f,root_x),path_value(_f,root_y),0)
    carroot.keyframe_insert("location",frame=_f)
for fc in action_fcurves(carroot):
    for kp in fc.keyframe_points:
        # Dense samples of the same analytic path; don't let a second Bezier spline diverge.
        kp.interpolation="LINEAR"
# Rotate each axle according to arc length of the actual shared car path.
_travel=0.0; _last=(path_value(1,root_x),path_value(1,root_y))
for _f in range(1,NF+1):
    _current=(path_value(_f,root_x),path_value(_f,root_y))
    _travel += math.hypot(_current[0]-_last[0],_current[1]-_last[1]); _last=_current
    for wheel in wheels:
        wheel.rotation_mode="XYZ"; wheel.rotation_euler[0]=-_travel/0.475
        wheel.keyframe_insert("rotation_euler",frame=_f,index=0)
for wheel in wheels:
    for fc in action_fcurves(wheel):
        for kp in fc.keyframe_points:
            kp.interpolation="LINEAR"
for f,ang in [(1,0),(frame_at(4.18),0),(frame_at(5.0),-0.26),(frame_at(7.7),-0.18),(frame_at(12.3),-0.12),(frame_at(23.7),-0.04),(frame_at(30.9),0),(NF,0)]:
    steer.rotation_euler[1]=ang; steer.keyframe_insert("rotation_euler",frame=f,index=1)
for obj in (steer,):
    if obj.animation_data and obj.animation_data.action:
        for fc in action_fcurves(obj):
            for kp in fc.keyframe_points:
                kp.interpolation="BEZIER"; kp.handle_left_type="AUTO_CLAMPED"; kp.handle_right_type="AUTO_CLAMPED"

# One per-shot camera preset (hard cuts at storyboard in-points). During each
# shot, a subtle 12+ frame eased push changes composition without interrupting
# the car's continuous motion.
def camera_for_frame(frame):
    idx=shot_index(frame, SHOT_TIMES, FPS)
    coff,toff,lens,target_tree,overhead=CAM[idx]
    cx=path_value(frame,root_x); cy=path_value(frame,root_y)
    car=Vector((cx,cy,0))
    # Camera remains outside the opaque body and windshield; forward-facing
    # cabin shots see the driver through the windshield rather than from inside it.
    loc=car+Vector(coff)
    target=Vector((2.7,15.8,3.0)) if target_tree else car+Vector(toff)
    # One continuous, eased push/side drift per shot. Keep the subject/target
    # composed while the background and road visibly travel; no static camera holds.
    start_f=frame_at(SHOT_TIMES[idx][0])
    # Carry the active composition through VO gaps, drifting into the next cut.
    end_f=frame_at(SHOT_TIMES[idx+1][0]) if idx+1<len(SHOT_TIMES) else frame_at(SHOT_TIMES[idx][1])
    u=max(0.0,min(1.0,(frame-start_f)/max(1,end_f-start_f)))
    ease=smoothstep(u)
    drift=0.24*ease
    if overhead:
        loc.x += 0.12*ease; loc.y -= drift*0.5
    else:
        loc.x += 0.12*ease
        loc.y -= drift
        if not target_tree:
            target.y += 0.045*ease
    return loc,target,lens

# Resolve rig geometry/face expressions deterministically for every frame.
ALL=list(range(1,NF+1)); driver.solve(ALL)
if "--simonly" in ARGS:
    assert S.one_shadow_check(), "LIGHT RULE BROKEN"
    log("SIMONLY: 954-frame scene, road/car/tree clearance and rig built")
    sys.exit(0)
FACES=TR.paint_faces([driver],ALL)
if "--facesonly" in ARGS:
    assert S.one_shadow_check(), "LIGHT RULE BROKEN"
    log("FACESONLY: face atlas generated: %d"%len(FACES)); sys.exit(0)
assert S.one_shadow_check(), "LIGHT RULE BROKEN"
os.makedirs(OUT,exist_ok=True)

def pose_all(f_,sub):
    fi=max(1,min(NF,int(round(f_))))
    loc,target,lens=camera_for_frame(fi)
    cam.location=loc; cam.rotation_quaternion=(target-loc).to_track_quat("-Z","Y"); cam.data.lens=lens
    cam.data.dof.focus_distance=max(0.5,(target-loc).length)
    driver.pose(f_,FACES[(driver.name,fi)],sub)
    bpy.context.view_layer.update()

for f in FRAMES:
    sc.frame_set(f)
    # Camera/composition set once before the motion-blur shutter sample.
    pose_all(f,0.0)
    TR.render_mblur(sc,os.path.join(OUT,"f%04d.png"%f),f,pose_all,(0.0,),SPP,None)
    log("rendered frame %d/%d"%(f,NF))
log("DONE")
