"""01 salted cows, full-short build (2026-11-30 overnight): one SECTION of the short (one set, one time of day) rendered as a
continuous clip. blender -b --factory-startup -P anim_section.py -- --sec B --out DIR [--samples 14] [--pct 30] [--frames a-b]

User (2026-11-30): "realistic motion blur, constant camera movement... entertaining. There should never be any hard cuts or
stops... only allowed 2 cuts in the whole video"; "when you change times... make the clouds zoom as it transitions".
- Every shot of shots.py in the section gets its own staging (its cards become rigged toons, its hero cows live rigs, its fx
  animated); only the active shot's things render.
- The camera never stops: inside a shot it pushes in and orbits at a steady rate; every shot change is a WHIP (a fast pan or
  tilt that smears under the real shutter blur, render_mblur) - the next shot whips in on the same spin, so there is no cut.
- The sky the CAMERA sees drifts all the time (a second sky texture on the camera-ray branch only, so the light never swings);
  a section that starts at a new time of day spins the clouds fast at its start (a time-lapse), easing to the drift."""
import bpy, os, sys, json, math, random, time
from mathutils import Vector, Quaternion, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, ROOT, os.path.join(ROOT, "kit2"), os.path.join(HERE, "cow3d"), os.path.join(HERE, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import sets as S
import toon_cow as TC
import toonrig as TR
from shots import SHOTS

FPS = 24
# voice: audio/vo.mp3 (77.0 s), word times in audio/vo_words.json. Sections A (s01) and F (s13) are the rigged clips.
# (shot, start second) in order; a section ends where the next starts.
SECTIONS = {
    "B": dict(shots=[(3, 5.00), (4, 5.40), (5, 7.70)], end=9.00, tlapse=True),                 # campfire: Salt? ... And he did.
    "C": dict(shots=[(6, 9.00), (7, 10.60), (8, 12.10)], end=13.45, tlapse=False),             # night pen: bellowed, licked, cowhands
    "D": dict(shots=[(9, 13.45), (10, 16.60)], end=18.15, tlapse=True),                         # market flash-forward: by the pound
    "E": dict(shots=[(11, 18.15), (12, 20.20)], end=23.67, tlapse=True),                        # night pen: skinny
    "G1": dict(shots=[(14, 26.20), (15, 28.70)], end=30.10, tlapse=False),                      # river: hit that water, cannonballs
    "G2": dict(shots=[(16, 30.10), (17, 33.45)], end=35.90, tlapse=False),                      # drank x3, bellies like barrels
    "H1": dict(shots=[(18, 35.90)], end=40.00, tlapse=True),                                    # waddled onto the scale
    "H2": dict(shots=[(19, 40.00), (20, 42.40), (21, 45.30)], end=46.80, tlapse=False),         # it broke, Fattest herd, paid, shook
    "I": dict(shots=[(22, 46.80)], end=49.40, tlapse=True),                                     # chased them down the road
    "J": dict(shots=[(23, 49.40), (24, 53.00)], end=56.50, tlapse=False),                       # inside a cow
    "K": dict(shots=[(25, 56.50)], end=60.60, tlapse=True),                                     # he'd sold water at beef prices
    "L": dict(shots=[(26, 60.60), (27, 64.90)], end=68.10, tlapse=True),                        # tails up, the flood
    "M": dict(shots=[(28, 68.10), (29, 70.60)], end=72.70, tlapse=False),                       # Wall Street, the pour
    "N": dict(shots=[(30, 72.70)], end=77.60, tlapse=False),                                    # watered stock (0.6 s hold)
}
# who speaks a quoted line (role in that shot, seconds)
TALK = {4: ("hand2", 5.40, 7.55), 20: ("buyer", 42.9, 44.6)}
# per-shot set overrides for the evolving story states (the set is built once per section from the first shot's opts)
SEC_OPT = {"G2": dict(water=0.4), "H2": dict(needle=2000.0, broken=True)}
WHIP = 5          # frames of whip on each side of a shot change
WHIP_DEG = 42.0   # how far the pan travels in those frames

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
SEC = arg("--sec", "B"); sd = SECTIONS[SEC]
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "clips", "full_v1", SEC)))
SPP = int(arg("--samples", "14")); PCT = int(arg("--pct", "30"))
T0 = sd["shots"][0][1]; NF = int(round((sd["end"] - T0) * FPS))
SHOT_F = []   # (shot, f0, f1) inclusive, section frames 1..NF
for i, (n, ts) in enumerate(sd["shots"]):
    te = sd["shots"][i + 1][1] if i + 1 < len(sd["shots"]) else sd["end"]
    SHOT_F.append((n, int(round((ts - T0) * FPS)) + 1, int(round((te - T0) * FPS))))
SHOT_F[-1] = (SHOT_F[-1][0], SHOT_F[-1][1], NF)
fr = arg("--frames", "1-%d" % NF)
FRAMES = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
def shot_at(f):
    for n, f0, f1 in SHOT_F:
        if f0 <= f <= f1: return n, f0, f1
    return SHOT_F[-1]
def sec_t(f): return T0 + (f - 1) / FPS   # voice seconds
t0 = time.time()
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a_, b_, t): return a_ + (b_ - a_) * t
print("section", SEC, "frames", NF, SHOT_F, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
S.render_settings(SPP)
sc = bpy.context.scene; sc.render.use_persistent_data = True; sc.render.resolution_percentage = PCT; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
n0 = SHOT_F[0][0]; sh0 = SHOTS[n0]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "AUTO"; cam.data.sensor_width = 36.0; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
cam.rotation_mode = "QUATERNION"; cam.location = Vector(sh0["cam"]["loc"]); cam.rotation_quaternion = (Vector(sh0["cam"]["at"]) - cam.location).to_track_quat("-Z", "Y")
cam.data.lens = sh0["cam"]["lens"]; cam.data.dof.use_dof = True; cam.data.dof.aperture_blades = 7
bpy.context.view_layer.update()

opt = dict(sh0.get("opt", {})); opt.update(SEC_OPT.get(SEC, {}))
if sh0["set"] in ("corral", "river", "market", "road", "belly"): opt["cam"] = cam
W = S.SETS[sh0["set"]](**opt); S.one_shadow_check()
gz = W["gz"]; key = W["key"] or S.empty("fire_key", (0, -20, 20))
def gz3(p): return Vector((p[0], p[1], gz(p[0], p[1])))
print("set built %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- the camera-only sky: drifting clouds, a time-lapse at the start
SKYROT = None
w = sc.world
if w and w.use_nodes:
    N = w.node_tree.nodes; L = w.node_tree.links
    env = next((n for n in N if n.type == "TEX_ENVIRONMENT"), None); lp = next((n for n in N if n.type == "LIGHT_PATH"), None)
    if env and lp:
        mp = env.inputs["Vector"].links[0].from_node if env.inputs["Vector"].is_linked else None
        env2 = N.new("ShaderNodeTexEnvironment"); env2.image = env.image; mp2 = N.new("ShaderNodeMapping")
        if mp: mp2.inputs["Rotation"].default_value = mp.inputs["Rotation"].default_value
        tc = next(n for n in N if n.type == "TEX_COORD"); L.new(tc.outputs["Generated"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        clampn = next((n for n in N if n.type == "VECT_MATH" and n.operation == "MINIMUM"), None)
        for lk in list(env.outputs["Color"].links):
            if lk.to_node != clampn: L.new(env2.outputs["Color"], lk.to_socket)   # the camera branch now reads the drifting copy
        if clampn is None:   # no clamp: find the camera background through the mix shader's camera input
            pass
        R0 = mp2.inputs["Rotation"].default_value[2]
        def SKYROT(f):
            t = (f - 1) / FPS
            r = math.radians(1.4) * t                                         # the steady drift
            if sd.get("tlapse"): r += math.radians(34.0) * (1 - (1 - ease(t / 1.6)) ** 1.0) - math.radians(34.0)   # clouds rush in, settle
            mp2.inputs["Rotation"].default_value[2] = R0 + r
print("sky drift", SKYROT is not None, flush=True)

# ---------------------------------------------------------------- cameras: steady push + orbit per shot, whips between shots
def base_cam(n, u, sgn):
    cd = SHOTS[n]["cam"]; ce = SHOTS[n].get("cam_end")
    loc = Vector(cd["loc"]); at = Vector(cd["at"])
    if ce:
        loc = loc.lerp(Vector(ce["loc"]), u); at = at.lerp(Vector(ce["at"]), u)
    else:
        d = loc - at; dist = d.length
        ang = math.radians(6.0) * sgn * (u - 0.5)
        d = Matrix.Rotation(ang, 3, "Z") @ d
        d = d * (1.0 - 0.13 * u)                                              # a steady push in
        loc = at + d + Vector((0, 0, 0.03 * dist * math.sin(u * math.pi)))
    return loc, at, cd["lens"], cd.get("f")
def whip_rot(q, deg, kind):
    ax = Vector((0, 0, 1)) if kind == "pan" else (q @ Vector((1, 0, 0)))
    return Quaternion(ax, math.radians(deg)) @ q
KINDS = ["pan"]   # tilts swung the lens into the dirt (test B f1)
def whip_deg(f):
    """signed pan offset (deg) of the whip at (fractional) frame f: quadratic out of the old shot, into the new one"""
    fi = int(math.floor(f)); n, f0, f1 = shot_at(max(1, min(NF, fi))); i = [s[0] for s in SHOT_F].index(n)
    wd = WHIP_DEG * (1 if (i + len(SEC)) % 2 else -1)
    if f > f1 - WHIP and (i + 1 < len(SHOT_F) or SEC != "N"):
        k = (f - (f1 - WHIP)) / WHIP; return wd * k * k
    if f < f0 + WHIP:
        k = (f0 + WHIP - f) / WHIP; return -wd * k * k
    return 0.0
def cam_at(f):
    n, f0, f1 = shot_at(f); i = [s[0] for s in SHOT_F].index(n)
    u = (f - f0) / max(1, f1 - f0); sgn = 1 if (i + ord(SEC[0])) % 2 else -1
    loc, at, lens, fst = base_cam(n, u, sgn)
    q = (at - loc).to_track_quat("-Z", "Y")
    q = whip_rot(q, whip_deg(f), "pan")
    return loc, q, lens, fst, at

FR = list(range(1, NF + 1))
for f in FR:
    l_, q_, lens, fst, at = cam_at(f)
    cam.location = l_; cam.rotation_quaternion = q_; cam.data.lens = lens
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
print("camera keyed %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- herd: live rigs (no frozen cows), each on its own cycle
SKIN = 1.0 if SEC in ("C", "E") else 0.0
BLOAT = 1.0 if SEC in ("G2", "H1", "H2", "I", "L") else 0.0
herd = [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("cowv_")]
hr = random.Random(11); live = 0
cam_pts = [cam_at(f)[0] for f in range(1, NF + 1, 6)]
people_pts = [Vector((c["at"][0], c["at"][1], 0)) for n, _, _ in SHOT_F for c in SHOTS[n].get("cards", [])]
MAXLIVE = int(arg("--maxcows", "20"))
herd.sort(key=lambda e: min((Vector((e.location.x, e.location.y, 0)) - Vector((p.x, p.y, 0))).length for p in cam_pts))
for e in herd:
    x, y, z = e.location; yaw = e.rotation_euler.z; s_ = e.scale.x
    parts = e.instance_collection.name.split("_")
    try: seed, act, frm = int(parts[1]), "_".join(parts[2:-2]), int(parts[-2])
    except Exception: continue
    pv = Vector((x, y, 0))
    near_cam = min((pv - Vector((p.x, p.y, 0))).length for p in cam_pts)
    if near_cam < 2.6 or any((pv - q).length < 1.2 for q in people_pts) or live >= MAXLIVE:
        if near_cam < 2.6 or any((pv - q).length < 1.2 for q in people_pts): bpy.data.objects.remove(e, do_unlink=True)
        continue   # far cows past the live budget stay as the set built them (instanced, tiny in frame)
    bpy.data.objects.remove(e, do_unlink=True)
    act = {"Walk": "Walk", "Gallop": "Gallop"}.get(act, act)
    arm = TC.make_cow(seed=seed, at=(x, y, z), yaw=yaw, action=act, frame=frm, skinny=SKIN, bloat=BLOAT, scale=TC.COW_SCALE * s_)
    ad = arm.animation_data
    if ad and ad.action:
        ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac)
        off = hr.uniform(0, max(1.0, ac.frame_range[1] - ac.frame_range[0])); st.repeat = 40; st.frame_start = 1 - off
    live += 1
print("herd live %d %.1fs" % (live, time.time() - t0), flush=True)

# ---------------------------------------------------------------- per-shot things: hero cows, fx (shown only in their shot)
OWN = {}   # shot -> objects that render only in that shot
def grab_new(before): return [o for o in bpy.data.objects if o not in before]
for n, f0, f1 in SHOT_F:
    sh = SHOTS[n]; before = set(bpy.data.objects)
    for c in sh.get("cows", []):
        x, y = c["at"][:2]; z = c["at"][2] if len(c["at"]) > 2 else gz(x, y)
        arm = TC.make_cow(seed=c["seed"], at=(x, y, z), yaw=math.radians(c.get("yaw", 0)), action=c.get("action", "Idle"), frame=c.get("frame", 1),
                          bloat=c.get("bloat", 0.0), skinny=c.get("skinny", 0.0), tail_up=c.get("tail_up", 0.0))
        top = arm
        while top.parent: top = top.parent
        if c.get("pitch"): top.rotation_euler.y += math.radians(c["pitch"])
        ad = arm.animation_data
        if ad and ad.action:
            ac = ad.action; ad.action = None; tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac); st.repeat = 40; st.frame_start = f0 - c.get("frame", 1)
    FXA = []
    for fxs in sh.get("fx", []):
        name, _, args = fxs.partition(":"); v = [float(t) for t in args.split(",")] if args else []
        b2 = set(bpy.data.objects)
        if name == "splash":
            S.splash((v[0], v[1], -0.55), v[2], n=int(700 * v[2]), seed=int(abs(v[0]) * 10 + v[1])); kind = "splash"
        elif name == "splash_at":
            S.splash((v[0], v[1], gz(v[0], v[1]) + 0.2), v[2], n=int(700 * v[2]), seed=int(abs(v[0]) * 10 + v[1])); kind = "splash"
        elif name == "flying_bills":
            S.flying_bills((v[0], v[1], v[2]), (v[3], v[4], v[5]), int(v[6]), seed=int(abs(v[0] * 13 + v[1] * 7)) + 1); kind = "bills"
        elif name == "bucket_tip":
            r = S.bucket((v[0], v[1], gz(v[0], v[1])), 1.2); r.rotation_euler = (1.3, 0, 1.2); r.location.z += 0.16; kind = "static"
        elif name in ("flying_hat", "floating_hat"):
            hat = S.P.MB(); S.P.lathe(hat, [(0, 0.0), (0.2, 0.0), (0.2, 0.012), (0.115, 0.016), (0.11, 0.02), (0.1, 0.2), (0.105, 0.205), (0.0, 0.205)], 32)
            o = hat.build("fly_hat", [S.flat_mat("hat_black", "#18161c", 0.4, coat=0.4)], None); o.location = (v[0], v[1], v[2] if name == "flying_hat" else gz(v[0], v[1]) + 0.07)
            TC.add_ink(o, 0.008); kind = "hat"
        else:
            continue
        objs = grab_new(b2)
        for o in objs:
            if o.parent is None: FXA.append((kind, o, o.location.copy(), o.rotation_euler.copy(), o.scale.copy(), random.Random(hash(o.name) & 0xffff).random()))
    OWN[n] = (grab_new(before), FXA)
def pose_fx(n, f):
    f0 = [s for s in SHOT_F if s[0] == n][0][1]; t = (f - f0) / FPS
    for kind, o, L0, R0, S0, ph in OWN[n][1]:
        if kind == "splash":   # the crown rises, peaks, sinks back; keeps boiling (no frozen spray)
            k = 0.55 + 0.5 * math.sin(min(math.pi * 0.95, t * 3.2 + ph)) + 0.06 * math.sin(t * 17 + ph * 9)
            o.scale = (S0.x * (0.9 + 0.15 * k), S0.y * (0.9 + 0.15 * k), S0.z * max(0.2, k))
        elif kind == "bills":  # flutter down and spin
            o.location = L0 + Vector((0.25 * math.sin(t * 3.1 + ph * 6), 0.2 * math.cos(t * 2.3 + ph * 5), -0.55 * t))
            o.rotation_euler = (R0.x + t * (2 + 3 * ph), R0.y + t * (1.5 - 2 * ph), R0.z + t * 2.2)
        elif kind == "hat":    # sails up and away, tumbling
            o.location = L0 + Vector((0.9 * t, 0.4 * t, 1.4 * t - 1.6 * t * t * 0.5))
            o.rotation_euler = (R0.x + 4.5 * t, R0.y - 2.5 * t, R0.z + 1.5 * t)
def show_only(n):
    for m, (objs, _) in OWN.items():
        for o in objs:
            hid = m != n
            if o.hide_render != hid: o.hide_render = hid
print("hero cows + fx %.1fs" % (time.time() - t0), flush=True)

# ---------------------------------------------------------------- people: one rigged toon per card, keyed from its pose + face
EXPR_K = {
    "laugh": dict(eo=0.0, arc=1.0, ew=0.0, mo_open=0.6, mo_smile=1.0, mo_wide=1.15, mo_teeth=1.0, brow=0.05),
    "grin": dict(eo=0.0, arc=1.0, ew=0.0, mo_open=0.2, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0, brow=0.03),
    "buckgrin": dict(eo=0.0, arc=1.0, ew=0.0, mo_open=0.25, mo_smile=1.0, mo_wide=1.2, mo_teeth=1.0),
    "smirk": dict(eo=0.75, mo_open=0.05, mo_smile=0.55, mo_wide=1.1, mo_teeth=0.6, mo_asym=0.4, brow=-0.05),
    "sly": dict(eo=0.55, mo_open=0.03, mo_smile=0.55, mo_wide=1.1, mo_teeth=0.6, mo_asym=0.45, brow=-0.08, look=0.5),
    "shout": dict(eo=1.0, ew=0.6, mo_open=0.85, mo_smile=-0.1, mo_wide=1.05, mo_teeth=0.0, brow=-0.2),
    "shock": dict(eo=1.0, ew=1.0, mo_open=0.55, mo_smile=0.0, mo_wide=0.55, brow=0.15, brow_lift=0.1),
    "horror": dict(eo=1.0, ew=1.0, mo_open=0.8, mo_smile=-0.2, mo_wide=0.7, brow=0.18, brow_lift=0.12),
    "rage": dict(eo=1.0, ew=0.25, mo_open=0.75, mo_smile=-0.2, mo_wide=1.0, brow=-0.25, red=0.4, vein=1.0),
    "panic": dict(eo=1.0, ew=1.0, mo_open=0.6, mo_smile=-0.1, mo_wide=0.7, brow=0.16, brow_lift=0.1, sweat=1.0),
    "proud": dict(eo=0.45, arc=0.3, mo_open=0.1, mo_smile=0.9, mo_wide=1.15, mo_teeth=0.8),
    "wink": dict(eo=0.6, mo_open=0.05, mo_smile=0.75, mo_asym=0.5, mo_teeth=0.6, brow=-0.04),
}
def expr_keys(e):
    if isinstance(e, dict):
        b = dict(EXPR_K["horror"] if e.get("mouth") in ("shout", "gasp", None) else EXPR_K["grin"])
        for k in ("eo", "ew", "brow", "brow_lift", "red"):
            if k in e: b[k] = float(e[k])
        return b
    return dict(EXPR_K.get(e, EXPR_K["smirk"]))
# pose: base arms (front-on: L on screen left), then a loop of beats (period, list of overrides) -> never still
POSE = {
    "stand":      (dict(aLx=-0.85, aLy=2.45, aRx=0.85, aRy=2.45), 18, [dict(aLy=2.55, tilt=2), dict(aRy=2.55, tilt=-2)]),
    "hands_hips": (dict(aLx=-0.98, aLy=2.75, aRx=0.98, aRy=2.75, eL=1, eR=1), 16, [dict(tilt=3, lean=2), dict(tilt=-3, lean=-2)]),
    "arms_up":    (dict(aLx=-1.35, aLy=6.3, aRx=1.35, aRy=6.4, fL=0, fR=0), 7, [dict(aLy=6.6, aRy=5.9, hop=0.1, squash=1.06), dict(aLy=5.9, aRy=6.6, hop=0.0, squash=0.97)]),
    "laugh_point":(dict(aLx=-0.55, aLy=3.1, aRx=1.7, aRy=4.4), 6, [dict(aRy=4.6, tilt=-7, squash=1.04, mo_open=0.7), dict(aRy=4.3, tilt=3, squash=0.98, mo_open=0.45)]),
    "slap_knee":  (dict(aLx=-0.6, aLy=3.0, aRx=0.85, aRy=2.0, lean=10), 6, [dict(aRy=1.6, lean=14, mo_open=0.7), dict(aRy=2.8, lean=6, mo_open=0.45)]),
    "belly_laugh":(dict(aLx=-0.5, aLy=3.05, aRx=0.5, aRy=3.05), 6, [dict(tilt=-12, hop=0.05, squash=1.05, mo_open=0.75), dict(tilt=-4, hop=0.0, squash=0.97, mo_open=0.5)]),
    "tap_count":  (dict(aLx=-0.6, aLy=3.3, aRx=1.1, aRy=3.6), 5, [dict(aRy=3.25, tilt=2), dict(aRy=3.65, tilt=-1)]),
    "shake_r":    (dict(aLx=-0.85, aLy=2.5, aRx=1.5, aRy=3.6), 4, [dict(aRy=3.25, hop=0.03), dict(aRy=3.75, hop=0.0)]),
    "shake_l":    (dict(aLx=-1.5, aLy=3.6, aRx=0.85, aRy=2.5), 4, [dict(aLy=3.25, hop=0.03), dict(aLy=3.75, hop=0.0)]),
    "shout_paper":(dict(aLx=-0.8, aLy=3.6, aRx=1.25, aRy=6.0, fR=0), 5, [dict(aRx=1.4, aRy=5.5, tilt=-6, mo_open=0.85), dict(aRx=1.15, aRy=6.2, tilt=4, mo_open=0.6)]),
    "point_can":  (dict(aLx=-0.6, aLy=3.2, aRx=1.8, aRy=4.6), 6, [dict(aRy=4.4, lean=6), dict(aRy=4.75, lean=2)]),
    "toothpick":  (dict(aLx=-0.98, aLy=2.75, aRx=0.98, aRy=2.75, eL=1, eR=1), 14, [dict(tilt=-5, mo_asym=0.6), dict(tilt=2, mo_asym=0.3)]),
    "sit_wake":   (dict(aLx=-1.4, aLy=5.6, aRx=1.4, aRy=5.8, fL=0, fR=0), 5, [dict(aLy=6.2, aRy=5.2, hop=0.06), dict(aLy=5.2, aRy=6.2, hop=0.0)]),
    "lead":       (dict(aLx=-0.85, aLy=2.6, aRx=1.5, aRy=5.6, fR=0), 6, [dict(aRy=6.2, hop=0.12, squash=1.06), dict(aRy=5.2, hop=0.0, squash=0.96)]),
    "bite_coin":  (dict(aLx=-0.98, aLy=2.75, aRx=0.5, aRy=4.4), 8, [dict(mo_open=0.45, tilt=-4), dict(mo_open=0.05, tilt=2)]),
    "stroll":     (dict(aLx=-0.85, aLy=2.45, aRx=0.85, aRy=2.45), 10, [dict(dx=0.08, aLy=2.7, tilt=3, hop=0.04), dict(dx=-0.08, aRy=2.7, tilt=-3, hop=0.0)]),
    "pour":       (dict(aLx=-0.85, aLy=2.5, aRx=1.5, aRy=4.0), 8, [dict(aRy=3.8, lean=6), dict(aRy=4.1, lean=3)]),
    "tip_hat":    (dict(aLx=-0.95, aLy=2.55, aRx=0.75, aRy=6.15, fR=0), 10, [dict(hat_tilt=-12, hat_lift=0.08, tilt=-8), dict(hat_tilt=0, hat_lift=0.0, tilt=-2)]),
    "heave":      (dict(aLx=-1.2, aLy=4.2, aRx=1.2, aRy=4.4, lean=-10), 8, [dict(lean=-14, squash=0.95), dict(lean=-8, squash=1.02)]),
    "kick":       (dict(aLx=-1.5, aLy=3.8, aRx=1.6, aRy=4.2), 8, [dict(lean=-8), dict(lean=-2)]),
}
TOONS = []; ACTIVE = {}   # shot -> toons
for n, f0, f1 in SHOT_F:
    ACTIVE[n] = []
    for k_, c in enumerate(SHOTS[n].get("cards", [])):
        role = c["role"]
        if not os.path.exists(os.path.join(HERE, "rig", "parts", role, "meta.json")): print("no parts for", role); continue
        P_ = gz3(c["at"]) + Vector((0, 0, c.get("z", 0.0)))
        t_ = TR.Toon("s%dc%d" % (n, k_), role, c["h"], key, cam, seed=n * 31 + k_ * 7 + 3, root=(lambda f, P_=P_: P_))
        rng = random.Random(n * 100 + k_)
        d_ = -1.0 if c.get("flip") else 1.0
        base, per, beats = POSE.get(c["pose"], POSE["stand"])
        ek = expr_keys(c["expr"])
        start = dict(dir=d_, turn=0.0, fL=1, fR=1, eL=1, eR=1); start.update(base); start.update(ek)
        if d_ < 0:   # mirrored card: swap the arm sides
            for ax in ("x", "y"):
                start["aL" + ax], start["aR" + ax] = start.get("aR" + ax), start.get("aL" + ax)
            start["aLx"], start["aRx"] = -start["aLx"], -start["aRx"]
        t_.key(f0, **start)
        ph = rng.randint(0, per - 1); i_ = 0
        for f in range(f0 + ph, f1 + per, per):   # the loop of beats
            b = dict(beats[i_ % len(beats)]); i_ += 1
            if d_ < 0:   # mirrored: left and right arms trade places (x flips)
                nb = {}
                for k2, v2 in b.items():
                    if k2[:2] in ("aL", "aR"): nb[("aR" if k2[:2] == "aL" else "aL") + k2[2:]] = -v2 if k2.endswith("x") else v2
                    else: nb[k2] = v2
                b = nb
            t_.key(min(f, f1 + 2), **b)
        if n in TALK and TALK[n][0] == role:   # lip flap on the voice line (quick open/close, ~syllable rate)
            ta, tb = TALK[n][1], TALK[n][2]
            fa = int(round((ta - T0) * FPS)) + 1; fb = int(round((tb - T0) * FPS)) + 1
            for j, f in enumerate(range(fa, fb, 3)): t_.key(f, mo_open=0.75 if j % 2 == 0 else 0.25, mo_wide=0.9 if j % 2 == 0 else 1.1)
            t_.key(fb + 2, mo_open=ek.get("mo_open", 0.1))
        t_.FR = list(range(f0, f1 + 1)); TOONS.append(t_); ACTIVE[n].append(t_)
TPARTS = {}
for t_ in TOONS:
    objs = [t_.o_body, t_.o_head, t_.o_face, t_.o_tails, t_.o_hat] + list(t_.limbs.values()) + list(t_.hands.values()) + list(t_.feet.values())
    TPARTS[t_.name] = [o for o in objs if o is not None]
for t_ in TOONS: t_.solve(t_.FR)
FACEPNG = {}
for n, f0, f1 in SHOT_F:
    if ACTIVE[n]: FACEPNG.update(TR.paint_faces(ACTIVE[n], list(range(f0, f1 + 1))))
print("toons %d + faces %.1fs" % (len(TOONS), time.time() - t0), flush=True)

# ---------------------------------------------------------------- render (real shutter blur, more instants on fast moves)
MB_SUBS = (-0.2, 0.0, 0.2) if arg("--mblur", "1") != "0" else (0.0,)
MB_SPP = SPP
os.makedirs(OUT, exist_ok=True)
for f in FRAMES:
    n, f0, f1 = shot_at(f); show_only(n)
    for t_ in TOONS:
        hid = t_ not in ACTIVE[n]
        for o in TPARTS[t_.name]:
            if o.hide_render != hid: o.hide_render = hid
    sc.frame_set(f)
    loc, q, lens, fst, at = cam_at(f)
    cd = SHOTS[n]["cam"]
    foc = Vector(cd.get("focus") or (gz3(SHOTS[n]["cards"][0]["at"]) + Vector((0, 0, 1.2)) if SHOTS[n].get("cards") else cd["at"]))
    cam.data.dof.use_dof = bool(fst); cam.data.dof.aperture_fstop = fst or 8.0
    cam.data.dof.focus_distance = max(0.3, (foc - loc).dot(q @ Vector((0, 0, -1))))
    def pose_all(f_, sub, n=n):
        if SKYROT: SKYROT(f_ + sub)
        pose_fx(n, f_ + sub)
        for t_ in ACTIVE[n]: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
    tt = TR.toon_track(ACTIVE[n]) if ACTIVE[n] else (lambda: [])
    AT = Vector(cd["at"])
    def trk(tt=tt, AT=AT):   # the people + fixed points of the set around the shot's target (camera moves count too)
        return tt() + [AT + Vector(o_) for o_ in ((0, 0, 0), (1.5, 0, 1), (-1.5, 0, 1), (0, 1.5, 0.5), (0, -1.5, 2))]
    rate = abs(whip_deg(f + 0.25) - whip_deg(f - 0.25))   # pan degrees across a 0.5-frame shutter
    path = os.path.join(OUT, "f%04d.png" % f)
    if rate > 1.5 and MB_SUBS != (0.0,):
        TR.render_mblur(sc, path, f, pose_all, (0.0,))
        Wpx = sc.render.resolution_x * PCT / 100.0; Hpx = sc.render.resolution_y * PCT / 100.0
        hfov = math.degrees(2 * math.atan((36.0 * Wpx / Hpx) / 2.0 / cam.data.lens)) if Hpx > Wpx else math.degrees(2 * math.atan(18.0 / cam.data.lens))
        TR.smear_x(path, rate / hfov * Wpx)
        print("  whip f%d %.1f deg -> smear %.0fpx" % (f, rate, rate / hfov * Wpx), flush=True)
    else:
        TR.render_mblur(sc, path, f, pose_all, MB_SUBS, MB_SPP, trk, step=0.01, n_max=4)
    print("frame %d shot %d  %.1fs" % (f, n, time.time() - t0), flush=True)
print("DONE", flush=True)
