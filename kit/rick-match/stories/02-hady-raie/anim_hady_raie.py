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

def frame_at(sec):
    return max(1, min(NF, int(round(sec * FPS)) + 1))

# Twenty-four storyboard-specific compositions. Camera coordinates and targets are
# expressed relative to the moving car unless a shot explicitly targets the fixed tree.
# (camera offset, target offset, lens, target_tree, overhead)
CAM = [
	 ((-2.8,7.0,3.0),(0,2.0,0.8),42,False,False),       # 1 front tracking, full car and road
	 ((-4.8,-7.0,5.0),(0,7.0,0.8),32,False,False),      # 2 road reveal
	 ((-0.8,3.8,2.0),(2.7,15.8,3.2),44,True,False),     # 3 driver-facing tree reveal
	 ((-4.2,2.6,2.25),(-.43,.0,1.82),40,False,False),   # 4 side three-quarter face, safe margin
	 ((-4.0,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 5 hands and steering wheel
	 ((-4.0,2.8,2.35),(-.43,.0,1.83),44,False,False),   # 6 eyes, not extreme crop
	 ((-2.8,4.8,2.75),(2.7,15.8,3.1),42,True,False),    # 7 shoulder/tree relation
	 ((-1.4,7.0,2.1),(2.7,15.8,3.1),38,True,False),    # 8 tree grows ahead
	 ((-5.0,2.5,2.5),(-.43,.0,1.75),40,False,False),    # 9 driver profile, clear of body
	 ((-4.0,2.8,2.3),(-.43,.25,1.35),42,False,False),   # 10 eyes-to-wheel insert
	 ((-3.8,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 11 readable steering wheel
	 ((0,-2.0,11.5),(0,7.0,0),36,False,True),           # 12 overhead relation
	 ((-1.8,5.8,2.6),(2.7,15.8,3.0),46,True,False),     # 13 fixation / threat
	 ((-3.2,5.5,2.9),(-.47,.36,1.10),42,False,False),   # 14 shoulder-to-hands
	 ((0,-2.0,10.5),(0,7.0,0),40,False,True),           # 15 path bends away
	 ((-5.0,-8.0,5.3),(0,9.0,0.8),32,False,False),      # 16 exception wide
	 ((-1.6,6.8,2.1),(2.7,15.8,3.0),40,True,False),     # 17 danger returns
	 ((-4.1,2.8,2.35),(-.43,.20,1.55),42,False,False),  # 18 eye + hand composition
	 ((-4.2,2.6,2.25),(-.43,.0,1.82),40,False,False),   # 19 calm face
	 ((-4.2,2.6,2.25),(-.43,.0,1.75),40,False,False),   # 20 eyes leave tree
	 ((-0.8,5.2,2.0),(0,12,.8),38,False,False),         # 21 road POV open lane
	 ((-3.8,2.8,1.95),(-.47,.36,1.05),42,False,False),  # 22 relaxed hands
	 ((-5.0,-7.5,5.8),(0,12,.8),32,False,False),        # 23 wide safe path
	 ((-3.0,7.0,3.2),(0,10,.8),38,False,False),         # 24 opening echo into clear road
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
camera_bg=world.node_tree.nodes.new("ShaderNodeBackground"); camera_bg.inputs["Strength"].default_value=1.05
world.node_tree.links.new(sky.outputs["Color"],camera_bg.inputs["Color"])
light_path=world.node_tree.nodes.new("ShaderNodeLightPath"); world_mix=world.node_tree.nodes.new("ShaderNodeMixShader")
world.node_tree.links.new(light_path.outputs["Is Camera Ray"],world_mix.inputs[0]); world.node_tree.links.new(bg.outputs[0],world_mix.inputs[1]); world.node_tree.links.new(camera_bg.outputs[0],world_mix.inputs[2])
out=world.node_tree.nodes.new("ShaderNodeOutputWorld"); world.node_tree.links.new(world_mix.outputs[0],out.inputs["Surface"])
# Sun and broad, weak bounce satisfy the repo's one-shadow check.
sun=S.sun(az=-50,el=38,energy=8.0,color="#fff2dc",angle=S.KEY_ANGLE,name="sun_key",shadow=True)
S.bounce_fill(sun,frac=0.4,color="#fff4e4"); key_empty=S.key_from_sun(sun)
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=0.0

# Road centered on x=0, stretching beyond all shot viewpoints.
roadmat=mat("warm graphite road",(0.085,0.12,0.16),0.92)
grassmat=mat("fresh spring roadside",(0.23,0.48,0.21),0.9)
markmat=mat("sunlit ivory lane paint",(0.94,0.82,0.47),0.78)
hillmat=mat("distant teal hills",(0.20,0.40,0.47),0.95)
road=cube("continuous road",(0,400,-0.18),(12,1000,0.35),roadmat,0.12)
shoulder=cube("continuous meadow",(0,400,-0.38),(180,1000,0.20),grassmat)
for y in range(-20,830,8): cube("lane dash %03d"%y,(0,y,-0.001),(0.14,3.2,0.025),markmat,0.04)
# Layered low rolling silhouettes against the sky; shapes are fixed and deterministic.
for side in (-1,1):
    for i in range(9):
        y=18+i*58; x=side*(35+i*1.5)
        h=8+(i%4)*2.1
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(x,y,h-0.2))
        hill=bpy.context.object; hill.name="soft rolling distant hill"; hill.scale=(25+(i%3)*4, 38, h); bpy.ops.object.shade_smooth(); assign(hill,hillmat)

# Story car: rounded teal compact with broad wheel arches, matte glass and warm details.
carroot=bpy.data.objects.new("animated compact car", None); sc.collection.objects.link(carroot)
bodymat=mat("turquoise enamel",(0.035,0.52,0.60),0.30,0.12)
trim=mat("ink-dark rubber",(0.035,0.045,0.075),0.5)
glass=mat("smoky blue translucent windshield",(0.11,0.26,0.34),0.18,0.04)
glass_bs=glass.node_tree.nodes.get("Principled BSDF")
if "Transmission Weight" in glass_bs.inputs: glass_bs.inputs["Transmission Weight"].default_value=0.72
glass_bs.inputs["Alpha"].default_value=0.34
chrome=mat("warm chrome",(0.94,0.66,0.26),0.32,0.35)
# Parent helper retains world transform.
def parent_car(o):
    o.parent=carroot
    return o
parent_car(cube("rounded car body",(0,0,0.60),(2.15,4.1,0.85),bodymat,0.22))
parent_car(cube("hood",(0,1.27,0.98),(1.94,1.35,0.22),bodymat,0.15))
# Open cabin frame (not an opaque box) leaves the seated driver readable.
parent_car(cube("cabin roof",(0,-0.25,1.78),(1.78,1.95,0.16),bodymat,0.10))
for _x in (-0.80,0.80):
    for _y in (-1.08,0.58):
        parent_car(cube("cabin window pillar",(_x,_y,1.35),(0.13,0.14,0.82),bodymat,0.045))
parent_car(cube("front windshield",(0,0.68,1.40),(1.45,0.035,0.62),glass,0.04))
parent_car(cube("rear glass",(0,-1.18,1.40),(1.38,0.035,0.52),glass,0.04))
for x in (-0.56,0.56):
    parent_car(uv("round headlamp",(x,2.02,0.72),(0.27,0.09,0.17),chrome))
    parent_car(uv("red tail lamp",(x,-2.04,0.70),(0.22,0.08,0.14),mat("tail red",(0.75,0.10,0.07),0.4)))
wheels=[]
for x in (-1.08,1.08):
    for y in (-1.27,1.27):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.36,minor_radius=0.14,major_segments=24,minor_segments=12,location=(x,y,0.39),rotation=(math.pi/2,0,0))
        w=bpy.context.object; w.name="rolling black tire"; assign(w,trim); parent_car(w); wheels.append(w)
        parent_car(uv("gold wheel hub",(x, y+(0.145 if y>0 else -0.145),0.39),(0.20,0.055,0.20),chrome))
# Real steering rim, placed just ahead of the driver's card.
bpy.ops.mesh.primitive_torus_add(major_radius=0.28,minor_radius=0.045,major_segments=32,minor_segments=10,location=(-0.47,0.36,1.05),rotation=(math.pi/2,0,0))
steer=bpy.context.object; steer.name="steering wheel"; assign(steer,trim); parent_car(steer)

# Large roadside tree (independent of the car): lush crown and sculptural trunk.
bark=mat("cinnamon bark",(0.37,0.19,0.10),0.9)
leaf1=mat("leaf green",(0.19,0.53,0.22),0.82); leaf2=mat("sunlit leaf",(0.35,0.68,0.25),0.82)
bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=0.34,depth=4.7,location=(2.7,15.8,2.32))
trunk=bpy.context.object; trunk.name="roadside tree trunk"; assign(trunk,bark); trunk.rotation_euler[1]=0.07
for i,(dx,dy,dz,scal) in enumerate([(-1.0,0,4.7,1.8),(0.9,0.1,4.8,1.7),(0,0,5.8,1.85),(-0.25,-0.2,6.6,1.45),(1.25,-0.1,6.2,1.2)]):
    uv("rounded tree crown %d"%i,(2.7+dx,15.8+dy,dz),(scal,scal*0.88,scal*0.86),leaf1 if i%2 else leaf2,32,18)

# Camera and driver use the repository's genuine flat-to-camera Toon rig and bundled face art.
cam_data=bpy.data.cameras.new("editorial camera"); cam=bpy.data.objects.new("editorial camera",cam_data); sc.collection.objects.link(cam); sc.camera=cam
cam.rotation_mode="QUATERNION"; cam.data.sensor_fit="AUTO"; cam.data.sensor_width=36
cam.data.dof.use_dof=True; cam.data.dof.aperture_blades=7; cam.data.dof.aperture_fstop=4.0
cam.location=(0.0,-4.0,1.0); cam.rotation_quaternion=(Vector((0.0,2.0,0.8))-cam.location).to_track_quat("-Z","Y")

def path_value(frame, values):
    if frame <= root_keys[0]: return values[0]
    for i in range(len(root_keys)-1):
        if frame <= root_keys[i+1]:
            u=(frame-root_keys[i])/float(root_keys[i+1]-root_keys[i]); u=max(0,min(1,u)); u=u*u*(3-2*u)
            return values[i]+(values[i+1]-values[i])*u
    return values[-1]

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
root_x=[0.0,0.0,-0.10,-0.62,-1.12,-1.18]
root_y=[0.0,2.2,4.0,5.4,7.0,7.55]
for _f in range(1,NF+1):
    _cx=path_value(_f,root_x); _cy=path_value(_f,root_y)
    assert math.hypot(_cx-2.7,_cy-15.8)>3.2, "car/tree clearance violated at frame %d"%_f
for f,x,y in zip(root_keys,root_x,root_y):
    carroot.location=(x,y,0); carroot.keyframe_insert("location",frame=f)
for fc in action_fcurves(carroot):
    for kp in fc.keyframe_points:
        kp.interpolation="BEZIER"; kp.handle_left_type="AUTO_CLAMPED"; kp.handle_right_type="AUTO_CLAMPED"
# Continuous wheel spin, small suspension bob and steering angle.
for wheel in wheels:
    wheel.rotation_mode="XYZ"
    wheel.rotation_euler[1]=0
    wheel.keyframe_insert("rotation_euler",frame=1,index=1)
    wheel.rotation_euler[1]=math.tau*2.5
    wheel.keyframe_insert("rotation_euler",frame=NF,index=1)
for f,ang in [(1,0),(frame_at(4.18),0),(frame_at(5.0),-0.26),(frame_at(7.7),-0.18),(frame_at(12.3),-0.12),(frame_at(23.7),-0.04),(frame_at(30.9),0),(NF,0)]:
    steer.rotation_euler[1]=ang; steer.keyframe_insert("rotation_euler",frame=f,index=1)
for obj in (carroot,steer):
    if obj.animation_data and obj.animation_data.action:
        for fc in action_fcurves(obj):
            for kp in fc.keyframe_points:
                kp.interpolation="BEZIER"; kp.handle_left_type="AUTO_CLAMPED"; kp.handle_right_type="AUTO_CLAMPED"

# One per-shot camera preset (hard cuts at storyboard in-points). During each
# shot, a subtle 12+ frame eased push changes composition without interrupting
# the car's continuous motion.
def camera_for_frame(frame):
    sec=(frame-1)/FPS
    idx=0
    for i,(start,end) in enumerate(SHOT_TIMES):
        if start <= sec < end or (i==23 and sec<=end):
            idx=i; break
        if sec>=start: idx=i
    coff,toff,lens,target_tree,overhead=CAM[idx]
    cx=path_value(frame,root_x); cy=path_value(frame,root_y)
    car=Vector((cx,cy,0))
    # Camera remains outside the opaque body and windshield; forward-facing
    # cabin shots see the driver through the windshield rather than from inside it.
    loc=car+Vector(coff)
    target=Vector((2.7,15.8,3.0)) if target_tree else car+Vector(toff)
    # One continuous, eased push/side drift per shot. Keep the subject/target
    # composed while the background and road visibly travel; no static camera holds.
    start_f=frame_at(SHOT_TIMES[idx][0]); end_f=frame_at(SHOT_TIMES[idx][1])
    u=max(0.0,min(1.0,(frame-start_f)/max(1,end_f-start_f)))
    ease=u*u*(3.0-2.0*u)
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
